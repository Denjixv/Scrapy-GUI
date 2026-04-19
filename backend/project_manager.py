import asyncio
import os
import re
from pathlib import Path

from config import get_python_executable, settings


def _sanitize_name(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_]", "_", name.strip())
    if not cleaned or cleaned[0].isdigit():
        cleaned = f"p_{cleaned}"
    return cleaned[:64]


async def _run(cmd: list[str], cwd: Path) -> tuple[int, str, str]:
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=str(cwd),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env={**os.environ, "PYTHONUNBUFFERED": "1"},
    )
    out_b, err_b = await proc.communicate()
    return proc.returncode or 0, out_b.decode(errors="replace"), err_b.decode(errors="replace")


async def start_project(display_name: str) -> Path:
    slug = _sanitize_name(display_name)
    target = settings.projects_dir / slug
    if target.exists():
        raise FileExistsError(f"Project path already exists: {target}")
    code, out, err = await _run(
        [get_python_executable(), "-m", "scrapy", "startproject", slug],
        cwd=str(settings.projects_dir),
    )
    if code != 0:
        raise RuntimeError(f"startproject failed ({code}): {err or out}")
    project_path = settings.projects_dir / slug
    if not (project_path / "scrapy.cfg").is_file():
        raise RuntimeError("scrapy.cfg not found after startproject")
    overlay_dir = project_path / ".scrapy_gui"
    overlay_dir.mkdir(parents=True, exist_ok=True)
    (overlay_dir / "overlay.json").write_text("{}", encoding="utf-8")
    return project_path


async def list_spiders(project_path: Path) -> list[str]:
    code, out, err = await _run(
        [get_python_executable(), "-m", "scrapy", "list"],
        cwd=str(project_path),
    )
    if code != 0:
        raise RuntimeError(f"scrapy list failed: {err or out}")
    lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
    return lines


async def genspider(project_path: Path, spider_name: str, domain: str, template: str = "basic") -> tuple[str, str]:
    name = _sanitize_name(spider_name)
    tpl = {"basic": "basic", "crawl": "crawl", "xmlfeed": "xmlfeed", "csvfeed": "csvfeed"}.get(template, "basic")
    code, out, err = await _run(
        [get_python_executable(), "-m", "scrapy", "genspider", "-t", tpl, name, domain],
        cwd=str(project_path),
    )
    if code != 0:
        raise RuntimeError(f"genspider failed: {err or out}")
    pkg = _find_package_dir(project_path)
    module = pkg / "spiders" / f"{name}.py"
    if not module.is_file():
        candidates = sorted((pkg / "spiders").glob("*.py"), key=lambda p: p.stat().st_mtime, reverse=True)
        module = next((p for p in candidates if p.name != "__init__.py"), module)
    text = module.read_text(encoding="utf-8") if module.is_file() else ""
    return str(module.relative_to(project_path)), text


def _find_package_dir(project_path: Path) -> Path:
    for child in project_path.iterdir():
        if child.is_dir() and (child / "settings.py").is_file():
            return child
    raise FileNotFoundError("Scrapy package directory not found (settings.py)")

def read_spider(project_path: Path, spider_name: str) -> tuple[str, str]:
    pkg = _find_package_dir(project_path)
    name = _sanitize_name(spider_name)
    module = pkg / "spiders" / f"{name}.py"
    if not module.is_file():
        raise FileNotFoundError(f"Spider file not found: {module.name}")
    return str(module.relative_to(project_path)), module.read_text(encoding="utf-8")

def write_spider(project_path: Path, spider_name: str, code: str) -> None:
    pkg = _find_package_dir(project_path)
    name = _sanitize_name(spider_name)
    module = pkg / "spiders" / f"{name}.py"
    if not module.is_file():
        raise FileNotFoundError(f"Spider file not found: {module.name}")
    module.write_text(code, encoding="utf-8")


def read_overlay(project_path: Path) -> dict:
    p = project_path / ".scrapy_gui" / "overlay.json"
    if not p.is_file():
        return {}
    import json

    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def write_overlay(project_path: Path, data: dict) -> None:
    import json

    d = project_path / ".scrapy_gui"
    d.mkdir(parents=True, exist_ok=True)
    (d / "overlay.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
