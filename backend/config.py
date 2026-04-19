import os
import shutil
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).resolve().parent.parent


def get_python_executable() -> str:
    """Python used for `scrapy` subprocesses (must match venv where Scrapy is installed)."""
    override = (os.environ.get("SCRAPY_GUI_PYTHON") or "").strip()
    if override and Path(override).is_file():
        return override
    win = _REPO_ROOT / ".venv" / "Scripts" / "python.exe"
    if win.is_file():
        return str(win)
    nix = _REPO_ROOT / ".venv" / "bin" / "python"
    if nix.is_file():
        return str(nix)
    return shutil.which("py") or shutil.which("python3") or shutil.which("python") or "python"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SCRAPY_GUI_", env_file=".env", extra="ignore")

    app_host: str = "127.0.0.1"
    app_port: int = 8899
    data_dir: Path = _REPO_ROOT / "data"
    projects_dir: Path = _REPO_ROOT / "projects"
    backend_dir: Path = _REPO_ROOT / "backend"
    disable_zaintech: bool = False

    def __init__(self, **values):
        super().__init__(**values)
        import json
        config_path = _REPO_ROOT / "BUILD_CONFIG.json"
        if config_path.exists():
            try:
                with open(config_path, "r") as f:
                    cfg = json.load(f)
                    if "app_port" in cfg:
                        self.app_port = cfg["app_port"]
                    if "disable_zaintech" in cfg:
                        self.disable_zaintech = cfg["disable_zaintech"]
            except Exception:
                pass


settings = Settings()
settings.data_dir.mkdir(parents=True, exist_ok=True)
settings.projects_dir.mkdir(parents=True, exist_ok=True)
