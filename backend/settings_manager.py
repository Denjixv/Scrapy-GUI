"""MVP: expose settings.py as text + JSON overlay merged at crawl time via -s flags."""

from pathlib import Path


def _package_dir(project_path: Path) -> Path:
    for child in project_path.iterdir():
        if child.is_dir() and (child / "settings.py").is_file():
            return child
    raise FileNotFoundError("settings.py not found under project root")


def read_settings_py(project_path: Path) -> str:
    return (_package_dir(project_path) / "settings.py").read_text(encoding="utf-8")


def write_settings_py(project_path: Path, content: str) -> None:
    (_package_dir(project_path) / "settings.py").write_text(content, encoding="utf-8")


def overlay_to_scrapy_args(overlay: dict) -> list[str]:
    args: list[str] = []
    for k, v in overlay.items():
        if v is None:
            continue
        if isinstance(v, bool):
            val = str(v)
        elif isinstance(v, (int, float)):
            val = str(v)
        else:
            val = str(v)
        args.extend(["-s", f"{k}={val}"])
    return args
