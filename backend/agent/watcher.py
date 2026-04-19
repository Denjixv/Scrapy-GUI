"""
Polls GitHub for latest Scrapy release; stores changelog in Chroma + optional analysis file.
"""

from __future__ import annotations

import json
import threading
import time
from datetime import datetime
from pathlib import Path

import requests

from agent.brain import get_brain
from agent.memory import memory

ROOT = Path(__file__).resolve().parent.parent
STATE_FILE = ROOT / "config" / "watcher_state.json"


class ScrapyWatcher:
    def __init__(self) -> None:
        self._state = self._load_state()
        self._running = False
        self._thread: threading.Thread | None = None

    def _load_state(self) -> dict:
        if STATE_FILE.exists():
            with STATE_FILE.open(encoding="utf-8") as f:
                return json.load(f)
        return {"last_known_version": None, "last_check": None}

    def _save_state(self) -> None:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with STATE_FILE.open("w", encoding="utf-8") as f:
            json.dump(self._state, f, indent=2)

    def get_latest_scrapy_release(self) -> dict | None:
        try:
            resp = requests.get(
                "https://api.github.com/repos/scrapy/scrapy/releases/latest",
                timeout=15,
                headers={"User-Agent": "ScrapyGUI-portable/0.1"},
            )
            resp.raise_for_status()
            data = resp.json()
            return {
                "version": data.get("tag_name", ""),
                "changelog": data.get("body") or "",
                "published_at": data.get("published_at"),
                "url": data.get("html_url"),
            }
        except Exception as e:
            print(f"[WATCHER] GitHub: {e}", flush=True)
            return None

    def process_new_version(self, release: dict) -> None:
        version = release["version"]
        changelog = release["changelog"] or ""
        print(f"[WATCHER] New Scrapy: {version}", flush=True)
        memory.remember_scrapy_update(version, changelog)

        brain = get_brain()
        if brain.is_ready():
            analysis = brain.ask_for_analysis(
                question=f"Scrapy {version} released. Summarize breaking changes and settings for a GUI maintainer.",
                context=changelog[:12000],
            )
            out = ROOT / "knowledge" / "changelogs" / f"scrapy_{version}_analysis.txt"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(
                f"Scrapy {version} - analysis\n{datetime.now().isoformat()}\n{'=' * 40}\n\n{analysis}",
                encoding="utf-8",
            )

        self._state["last_known_version"] = version
        self._state["last_check"] = datetime.now().isoformat()
        self._save_state()

    def check_once(self) -> None:
        release = self.get_latest_scrapy_release()
        if not release:
            return
        if release["version"] and release["version"] != self._state.get("last_known_version"):
            self.process_new_version(release)
        else:
            print(f"[WATCHER] up to date: {release['version']}", flush=True)
        self._state["last_check"] = datetime.now().isoformat()
        self._save_state()

    def start_background(self, interval_hours: int = 24) -> None:
        self._running = True

        def loop() -> None:
            self.check_once()
            while self._running:
                time.sleep(max(60, interval_hours * 3600))
                if self._running:
                    self.check_once()

        self._thread = threading.Thread(target=loop, daemon=True)
        self._thread.start()
        print(f"[WATCHER] background every {interval_hours}h", flush=True)

    def stop(self) -> None:
        self._running = False


watcher = ScrapyWatcher()
