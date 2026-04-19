import asyncio
import json
import os
import subprocess
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from config import settings
from db import finish_job, get_project, init_db, insert_job, insert_project, list_jobs, list_projects
from project_manager import (
    genspider,
    list_spiders,
    read_overlay,
    read_spider,
    start_project,
    write_overlay,
    write_spider,
)
from scrapy_runner import stop_crawl, stream_crawl
from settings_manager import read_settings_py, write_settings_py

# --- Models & Schemas ---

class CreateProjectBody(BaseModel):
    name: str = Field(min_length=1, max_length=128)

class CreateSpiderBody(BaseModel):
    name: str
    domain: str
    template: str = "basic"

class CrawlBody(BaseModel):
    spider_name: str
    log_level: str = "INFO"

class StopCrawlBody(BaseModel):
    job_id: str

class SettingsOverlayBody(BaseModel):
    overlay: dict[str, Any]

class SettingsFileBody(BaseModel):
    content: str

class SpiderCodeBody(BaseModel):
    code: str

class ZainTechLaunchBody(BaseModel):
    url: str
    show_browser: bool = True

class ChatMessage(BaseModel):
    message: str
    context: str | None = None

# --- App Lifecycle ---

import logging
from logging.handlers import RotatingFileHandler

# --- Centralized Logging for Self-Healing ---
log_file = Path(__file__).resolve().parent / "system_debug.log"
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        RotatingFileHandler(log_file, maxBytes=10*1024*1024, backupCount=5, encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("ScrapyGUI")
logger.info(">>> SYSTEM STARTING - PORT 8899 <<<")

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title="Scrapy GUI API", version="2.2", lifespan=lifespan)

# --- Middleware ---

@app.middleware("http")
async def log_requests(request, call_next):
    logger.debug(f"Request: {request.method} {request.url.path}")
    response = await call_next(request)
    logger.debug(f"Response: {response.status_code}")
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/debug/env")
async def api_debug_env():
    import sys
    return {
        "executable": sys.executable,
        "prefix": sys.prefix,
        "path": sys.path,
        "cwd": os.getcwd()
    }

_log_subscribers: dict[str, set[WebSocket]] = {}

async def _broadcast(job_id: str, message: str) -> None:
    dead: list[WebSocket] = []
    for ws in _log_subscribers.get(job_id, set()):
        try:
            await ws.send_text(message)
        except Exception:
            dead.append(ws)
    for ws in dead:
        _log_subscribers.get(job_id, set()).discard(ws)

# --- Core Routes ---

@app.get("/")
async def api_root():
    return {"status": "running", "version": "2.1", "info": "Scrapy GUI Backend"}

@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

@app.get("/api/test-connection")
async def test_connection():
    return {"status": "ok", "message": "Connection to backend successful"}

# --- Project Management ---

@app.get("/api/projects")
def api_list_projects() -> list[dict[str, Any]]:
    return list_projects()

@app.post("/api/projects/create")
async def api_create_project(body: CreateProjectBody) -> dict[str, Any]:
    try:
        path = await start_project(body.name)
        row = insert_project(body.name, path)
        return row
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/projects/{project_id}/spiders")
async def api_list_spiders(project_id: str) -> dict[str, list[str]]:
    p = get_project(project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    try:
        spiders = await list_spiders(Path(p["path"]))
        return {"spiders": spiders}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/projects/{project_id}/spiders")
async def api_genspider(project_id: str, body: CreateSpiderBody) -> dict[str, str]:
    p = get_project(project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    try:
        rel, code = await genspider(Path(p["path"]), body.name, body.domain, body.template)
        return {"path": rel, "code": code}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/projects/{project_id}/spiders/{spider_name}")
async def api_get_spider(project_id: str, spider_name: str) -> dict[str, str]:
    p = get_project(project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    try:
        rel, code = read_spider(Path(p["path"]), spider_name)
        return {"path": rel, "code": code}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.put("/api/projects/{project_id}/spiders/{spider_name}")
async def api_put_spider(project_id: str, spider_name: str, body: SpiderCodeBody) -> dict[str, str]:
    p = get_project(project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    try:
        write_spider(Path(p["path"]), spider_name, body.code)
        return {"status": "saved"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# --- AI & Automation ---

@app.post("/api/ai/init")
async def api_ai_init():
    from agent.brain import AgentBrain
    AgentBrain()._ensure_loaded()
    return {"status": "loading"}

@app.get("/api/ai/status")
async def api_ai_status():
    from agent.brain import AgentBrain
    brain = AgentBrain()
    return {
        "ready": brain._llm is not None,
        "helper_mode": brain._helper_mode,
        "load_attempted": brain._load_attempted
    }

@app.post("/api/ai/chat")
async def ai_chat(body: ChatMessage):
    from agent.brain import get_brain
    brain = get_brain()
    if not brain.is_ready():
        return {"reply": "AI Agent is offline"}
    reply = await run_in_threadpool(brain.ask, body.message)
    return {"reply": reply}

@app.post("/api/ai/chat/stream")
async def ai_chat_stream(body: ChatMessage):
    from agent.brain import get_brain
    brain = get_brain()
    if not brain.is_ready():
        raise HTTPException(status_code=503, detail="AI Agent is offline")
    def generate():
        for chunk in brain.stream_ask(body.message):
            yield chunk
    return StreamingResponse(generate(), media_type="text/plain")

@app.get("/api/ai/test")
async def ai_test():
    return {"status": "AI Route is alive"}

# --- ZainTech Engine ---

@app.post("/api/zaintech/launch")
async def api_launch_zaintech(body: ZainTechLaunchBody) -> dict[str, str]:
    if settings.disable_zaintech:
        raise HTTPException(status_code=403, detail="ZainTech module is disabled in this build")
    
    from config import get_python_executable
    # Use __file__ to ensure path is relative to main.py, not process cwd
    backend_root = Path(__file__).resolve().parent
    script_path = backend_root / "zaintech_scraper" / "web_scraper.py"
    
    if not script_path.is_file():
        raise HTTPException(status_code=404, detail=f"ZainTech scraper script not found at {script_path}")
    try:
        python_exe = get_python_executable()
        temp_bat = script_path.parent / "temp_launcher.bat"
        
        # Create a bat file that handles the spaces and paths correctly
        with open(temp_bat, "w", encoding="utf-8") as f:
            f.write("@echo off\n")
            f.write(f'"{python_exe}" "{script_path}" "{body.url}"\n')
            f.write("pause\n")
            
        subprocess.Popen(
            ["cmd", "/c", str(temp_bat)],
            cwd=str(script_path.parent),
            creationflags=subprocess.CREATE_NEW_CONSOLE
        )
        return {"status": "launched"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Interactive Tools ---

@app.post("/api/shell/init")
async def api_shell_init(body: dict):
    # Simply validate URL and return a session state
    url = body.get("url")
    if not url:
        raise HTTPException(status_code=400, detail="URL is required")
    return {
        "session_id": f"shell_{os.urandom(4).hex()}",
        "status": "initialized",
        "url": url,
        "message": f"Shell session created for {url}. Ready for commands."
    }

@app.post("/api/shell/exec")
async def api_shell_exec(body: dict):
    from config import get_python_executable
    cmd = body.get("command", "")
    # In a real shell we'd need a persistent process, but for now 
    # we simulate the Scrapy Shell environment for the specific command.
    try:
        # Note: This is a simplified execution for the web console
        result = subprocess.run(
            [get_python_executable(), "-m", "scrapy", "shell", "-s", "LOG_LEVEL=ERROR", "--nolog"],
            input=f"fetch('{body.get('url', '')}')\n{cmd}\nexit()",
            capture_output=True,
            text=True,
            timeout=15
        )
        output = result.stdout + result.stderr
        return {"output": output or "Command executed (no output)."}
    except Exception as e:
        return {"output": f"Execution error: {str(e)}"}

@app.post("/api/playground/test")
async def api_playground_test(body: dict):
    from config import get_python_executable
    url = body.get("url")
    selector = body.get("selector")
    sel_type = body.get("type", "css")
    
    # We use a helper script to perform the selection
    code = f"""
import scrapy
from scrapy.selector import Selector
import requests
r = requests.get('{url}')
sel = Selector(text=r.text)
results = sel.{sel_type}('{selector}').getall()
print('|||'.join(results))
"""
    try:
        res = subprocess.run(
            [get_python_executable(), "-c", code],
            capture_output=True,
            text=True,
            timeout=20
        )
        if res.returncode != 0:
            raise Exception(res.stderr)
        matches = res.stdout.strip().split('|||') if res.stdout.strip() else []
        return {"results": matches, "count": len(matches)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Selection failed: {str(e)}")

@app.post("/api/bench/run")
async def api_run_bench() -> dict[str, str]:
    from config import get_python_executable
    try:
        res = subprocess.run([get_python_executable(), "-m", "scrapy", "bench"], capture_output=True, text=True, timeout=60)
        return {"output": res.stdout + res.stderr}
    except Exception as e:
        return {"output": f"Benchmark failed: {e}"}

# --- Settings ---

@app.get("/api/projects/{project_id}/settings")
def api_get_settings(project_id: str) -> dict[str, Any]:
    p = get_project(project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    path = Path(p["path"])
    return {"settings_py": read_settings_py(path), "overlay": read_overlay(path)}

@app.put("/api/projects/{project_id}/settings/overlay")
def api_put_overlay(project_id: str, body: SettingsOverlayBody) -> dict[str, str]:
    p = get_project(project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    write_overlay(Path(p["path"]), body.overlay)
    return {"status": "saved"}

@app.put("/api/projects/{project_id}/settings/file")
def api_put_settings_file(project_id: str, body: SettingsFileBody) -> dict[str, str]:
    p = get_project(project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    try:
        write_settings_py(Path(p["path"]), body.content)
        return {"status": "saved"}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

# --- Job Execution ---

@app.post("/api/projects/{project_id}/crawl/start")
async def api_crawl_start(project_id: str, body: CrawlBody) -> dict[str, str]:
    p = get_project(project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    job_id = insert_job(project_id, body.spider_name)
    path = Path(p["path"])

    async def run() -> None:
        async def on_line(line: str) -> None:
            await _broadcast(job_id, line)
        code = await stream_crawl(job_id, path, body.spider_name, body.log_level, on_line)
        finish_job(job_id, "finished" if code == 0 else f"exit_{code}", {"exit_code": code})

    asyncio.create_task(run())
    return {"job_id": job_id}

@app.post("/api/crawl/stop")
async def api_crawl_stop(body: StopCrawlBody) -> dict[str, str]:
    if not stop_crawl(body.job_id):
        raise HTTPException(status_code=404, detail="Job not found or already stopped")
    finish_job(body.job_id, "stopped")
    return {"status": "stopped", "job_id": body.job_id}

@app.get("/api/jobs")
def api_jobs() -> list[dict[str, Any]]:
    rows = list_jobs()
    for r in rows:
        try:
            r["stats"] = json.loads(r.get("stats_json", "{}"))
        except:
            r["stats"] = {}
    return rows

@app.websocket("/ws/logs")
async def ws_logs(ws: WebSocket) -> None:
    await ws.accept()
    try:
        first = await ws.receive_text()
        data = json.loads(first)
        job_id = data.get("job_id")
        if job_id:
            _log_subscribers.setdefault(job_id, set()).add(ws)
            while True:
                await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        for subs in _log_subscribers.values():
            subs.discard(ws)

# --- Entrypoint ---

def main() -> None:
    import uvicorn
    uvicorn.run("main:app", host=settings.app_host, port=settings.app_port, reload=False)

if __name__ == "__main__":
    main()
