import asyncio
import os
import signal
import subprocess
from starlette.concurrency import run_in_threadpool
from collections.abc import Awaitable, Callable
from pathlib import Path

from config import get_python_executable
from project_manager import read_overlay
from settings_manager import overlay_to_scrapy_args

_active_jobs: dict[str, asyncio.subprocess.Process] = {}


async def stream_crawl(
    job_id: str,
    project_path: Path,
    spider_name: str,
    log_level: str,
    on_line: Callable[[str], Awaitable[None]],
    extra_scrapy_args: list[str] | None = None,
) -> int:
    overlay = read_overlay(project_path)
    cmd: list[str] = [
        get_python_executable(),
        "-m",
        "scrapy",
        "crawl",
        spider_name,
        "-L",
        log_level,
        *overlay_to_scrapy_args(overlay),
        *(extra_scrapy_args or []),
    ]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=str(project_path),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0,
    )
    
    _active_jobs[job_id] = proc
    
    full_log = []
    try:
        assert proc.stdout is not None
        while True:
            line = await proc.stdout.readline()
            if not line:
                break
            text = line.decode("utf-8", errors="replace")
            full_log.append(text)
            await on_line(text)
            
        code = await proc.wait()
        if code != 0:
            # TRIGGER AI AGENT IF ERROR DETECTED
            error_text = "".join(full_log[-50:]) # Last 50 lines
            if "Traceback" in error_text or "Error" in error_text:
                await on_line("\n[AI AGENT] 🧠 Failure detected! Launching self-healing sequence...\n")
                try:
                    from agent.self_healer import healer
                    # Find the spider file
                    spider_file = project_path / "spiders" / f"{spider_name}.py"
                    if spider_file.exists():
                        await on_line(f"[AI AGENT] 🔍 Analyzing {spider_file.name} against traceback...\n")
                        success, fixed_code = await run_in_threadpool(healer.attempt_fix, error_text, spider_file)
                        if success:
                            await on_line(f"[AI AGENT] ✨ SUCCESS! Found a fix for {spider_file.name}. Applying change...\n")
                            healer.apply_fix(spider_file, fixed_code)
                            await on_line("[AI AGENT] ✅ Fix applied. You can now try running the spider again.\n")
                        else:
                            await on_line("[AI AGENT] ❌ Could not find a reliable fix automatically. Please check the logs.\n")
                    else:
                        await on_line(f"[AI AGENT] ⚠️ Could not locate spider file at {spider_file}.\n")
                except Exception as e:
                    await on_line(f"[AI AGENT] 💥 Healer system error: {e}\n")
        return code
    finally:
        _active_jobs.pop(job_id, None)

def stop_crawl(job_id: str) -> bool:
    proc = _active_jobs.get(job_id)
    if proc:
        try:
            if os.name == 'nt':
                import signal
                os.kill(proc.pid, signal.CTRL_C_EVENT)
            else:
                proc.terminate()
            return True
        except ProcessLookupError:
            return False
    return False
