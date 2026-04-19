#!/usr/bin/env python3
"""
Universal Web Scraper - Mohamed's Tool
Full-featured GUI web scraper with structure analysis, data extraction, and multi-format export
"""

import sys
import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import threading
import requests
print(f">>> DEBUG: Using Python: {sys.executable}")
try:
    from bs4 import BeautifulSoup
except ImportError:
    print("\n" + "!"*50)
    print("ERROR: 'beautifulsoup4' is not installed in this environment.")
    print(f"Current Environment: {sys.prefix}")
    print("Please run: pip install beautifulsoup4")
    print("!"*50 + "\n")
    input("Press ENTER to close...")
    sys.exit(1)
import json
import csv
import sqlite3
import os
import subprocess
import sys
import re
import hashlib
import time
import random
from datetime import datetime
from collections import defaultdict, deque
from urllib.parse import urljoin, urlparse, urlunparse, parse_qs, urlencode
from typing import Callable, Optional
import queue

# Playwright (JS-rendered pages) — run once: playwright install chromium
try:
    from playwright.sync_api import sync_playwright

    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    sync_playwright = None  # type: ignore
    PLAYWRIGHT_AVAILABLE = False

try:
    import openpyxl
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False

from enterprise_archiver import SiteArchiver


# ─────────────────────────── Color Palette ────────────────────────────
COLORS = {
    "bg_dark":    "#0d1117",
    "bg_panel":   "#161b22",
    "bg_card":    "#1c2128",
    "accent":     "#00d4aa",
    "accent2":    "#0ea5e9",
    "warning":    "#f59e0b",
    "danger":     "#ef4444",
    "success":    "#10b981",
    "text":       "#e6edf3",
    "text_dim":   "#7d8590",
    "border":     "#30363d",
    "highlight":  "#1f6feb",
}

FONT_MONO  = ("Consolas", 10)
FONT_MAIN  = ("Segoe UI", 10)
FONT_TITLE = ("Segoe UI Semibold", 11)
FONT_BIG   = ("Segoe UI Semibold", 14)


def _distribution_target_file_path() -> str:
    if getattr(sys, "frozen", False):
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        folder = os.path.join(base, "UniversalWebScraper")
        try:
            os.makedirs(folder, exist_ok=True)
        except OSError:
            folder = os.path.expanduser("~")
        return os.path.join(folder, "distribution_target.txt")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "distribution_target.txt")


def _read_distribution_target() -> str:
    p = _distribution_target_file_path()
    if os.path.isfile(p):
        try:
            with open(p, encoding="utf-8") as f:
                s = f.read().strip().lower()
                if s:
                    return s
        except Exception:
            pass
    return "general"


def _write_distribution_target(mode: str) -> None:
    """Persist zaintech | general for next launch and for _scraper_dist_badge()."""
    m = (mode or "general").strip().lower()
    if m not in ("zaintech", "general"):
        m = "general"
    try:
        with open(_distribution_target_file_path(), "w", encoding="utf-8") as f:
            f.write(m + "\n")
    except OSError:
        pass


CREDITS_CONTACT_EMAIL = "mohamed.a.mahmoud90@gmail.com"
CREDITS_CONTACT_PHONE = "+01111351109"


def _scraper_appdata_dir() -> str:
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    folder = os.path.join(base, "UniversalWebScraper")
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        folder = os.path.expanduser("~")
    return folder


def _url_history_file_path() -> str:
    return os.path.join(_scraper_appdata_dir(), "url_history.json")


def _scraper_dist_badge() -> str:
    v = _read_distribution_target()
    if v == "zaintech":
        return "Distribution: ZainTech"
    if v == "general":
        return "Distribution: General (public)"
    if v.startswith("custom:"):
        lab = v.split(":", 1)[1].strip()
        return f"Distribution: {lab or 'Custom'}"
    return f"Distribution: {v}"


# Playwright: engine key → sidebar label (JS mode only)
# Bundled = downloaded by `playwright install …`; system = uses your installed Chrome/Edge
PLAYWRIGHT_BROWSER_OPTIONS = [
    ("chromium", "Chromium (bundled)"),
    ("chrome", "Google Chrome (system)"),
    ("msedge", "Microsoft Edge (system)"),
    ("firefox", "Firefox (bundled)"),
    ("webkit", "WebKit — Safari engine (bundled)"),
]


def _default_edge_user_data_dir() -> str:
    """Windows: %LOCALAPPDATA%\\Microsoft\\Edge\\User Data"""
    return os.path.join(
        os.environ.get("LOCALAPPDATA", ""),
        "Microsoft",
        "Edge",
        "User Data",
    )


def list_edge_user_profiles(user_data_dir: str) -> list[tuple[str, str]]:
    """
    Scan Chromium/Edge User Data for profile folders.
    Returns [(folder_name, friendly_name), ...] e.g. ("Profile 1", "Work").
    """
    if not user_data_dir or not os.path.isdir(user_data_dir):
        return []
    name_map: dict[str, str] = {}
    local_state = os.path.join(user_data_dir, "Local State")
    if os.path.isfile(local_state):
        try:
            with open(local_state, encoding="utf-8") as f:
                data = json.load(f)
            ic = data.get("profile", {}).get("info_cache", {})
            if isinstance(ic, dict):
                for folder, info in ic.items():
                    if not isinstance(info, dict):
                        continue
                    nm = (info.get("name") or info.get("gaia_name") or "").strip()
                    if nm:
                        name_map[folder] = nm
        except (OSError, json.JSONDecodeError, TypeError):
            pass

    skip_dirs = {
        "System Profile",
        "Crash Reports",
        "ShaderCache",
        "GrShaderCache",
        "GraphiteDawnCache",
        "VideoDecodeStats",
        "segmentation_platform",
        "optimization_guide_model_store",
        "BrowserMetrics",
        "Safe Browsing",
        "SSLErrorAssistant",
        "Subresource Filter",
        "TrustTokenKeyCommitments",
        "WidevineCdm",
        "hyphen-data",
        "ZxcvbnData",
    }
    found: list[tuple[str, str]] = []
    try:
        for name in os.listdir(user_data_dir):
            if name in skip_dirs:
                continue
            p = os.path.join(user_data_dir, name)
            if not os.path.isdir(p):
                continue
            if not os.path.isfile(os.path.join(p, "Preferences")):
                continue
            friendly = name_map.get(name, name)
            found.append((name, friendly))
    except OSError:
        return []

    def _sort_key(item: tuple[str, str]) -> tuple:
        folder, _ = item
        if folder == "Default":
            return (0, 0, folder)
        if folder.startswith("Profile "):
            rest = folder[8:].strip()
            if rest.isdigit():
                return (1, int(rest), folder)
        return (2, 0, folder)

    found.sort(key=_sort_key)
    return found


def _windows_edge_executable():
    """Return msedge.exe path, preferring 64-bit install over Program Files (x86)."""
    candidates = []
    for base in (
        os.environ.get("PROGRAMFILES", r"C:\Program Files"),
        os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
    ):
        p = os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe")
        if os.path.isfile(p):
            candidates.append(p)
    if not candidates:
        return None
    for p in candidates:
        if "program files (x86)" not in p.lower().replace("/", "\\"):
            return p
    return candidates[0]


def _subprocess_no_window_kwargs():
    if sys.platform == "win32":
        return {"creationflags": subprocess.CREATE_NO_WINDOW}
    return {}


def _windows_edge_process_running() -> bool:
    """True if any msedge.exe process exists (Windows)."""
    if sys.platform != "win32":
        return False
    try:
        r = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq msedge.exe", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            timeout=20,
            **_subprocess_no_window_kwargs(),
        )
        out = (r.stdout or "").strip().lower()
        return "msedge.exe" in out
    except Exception:
        return False


def _windows_kill_edge_processes(log_fn) -> None:
    """End Edge processes so the real profile is not locked (required for launch_persistent)."""
    if sys.platform != "win32":
        return
    for image in ("msedge.exe", "msedgewebview2.exe"):
        try:
            subprocess.run(
                ["taskkill", "/IM", image, "/F", "/T"],
                capture_output=True,
                timeout=45,
                **_subprocess_no_window_kwargs(),
            )
        except Exception:
            pass
    time.sleep(2.0)
    log_fn(
        "[INFO] Edge processes were closed so your profile can open (Task Manager should show no msedge.exe).",
        "info",
    )


def _remove_stale_singleton_locks(user_data_dir: str, profile_name: str, log_fn) -> None:
    """Remove Chromium/Edge singleton lock files after Edge is fully quit (fixes exit code 21)."""
    prof = (profile_name or "Default").strip() or "Default"
    targets = [
        os.path.join(user_data_dir, "SingletonLock"),
        os.path.join(user_data_dir, "SingletonCookie"),
        os.path.join(user_data_dir, "SingletonSocket"),
        os.path.join(user_data_dir, prof, "SingletonLock"),
        os.path.join(user_data_dir, prof, "SingletonCookie"),
    ]
    for p in targets:
        if os.path.isfile(p):
            try:
                os.remove(p)
                log_fn(f"[INFO] Removed stale lock file: {os.path.basename(p)}", "info")
            except OSError as e:
                log_fn(f"[WARN] Could not remove lock {p}: {e}", "warning")


def _normalize_cdp_endpoint(raw: str) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    if s.startswith("http://") or s.startswith("https://"):
        return s.rstrip("/")
    if s.isdigit():
        return f"http://127.0.0.1:{s}"
    if "://" not in s:
        return f"http://{s}"
    return s.rstrip("/")


def normalize_site_url(url: str) -> str:
    """Canonical form for de-duplicating URLs in a crawl."""
    STRIP_PARAMS = {
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "utm_content",
        "utm_term",
        "_ga",
        "fbclid",
        "gclid",
        "ref",
        "source",
    }
    try:
        p = urlparse((url or "").strip())
        qs = parse_qs(p.query, keep_blank_values=True)
        clean_qs = {k: v for k, v in qs.items() if k not in STRIP_PARAMS}
        clean_query = urlencode(clean_qs, doseq=True)
        path = p.path or "/"
        if len(path) > 1 and path.endswith("/"):
            path = path[:-1]
        netloc = (p.netloc or "").lower()
        return urlunparse((p.scheme, netloc, path, p.params, clean_query, ""))
    except Exception:
        return (url or "").strip()


def entity_bucket_key(url: str) -> str:
    """Group pages (e.g. companies/orgs) by first path segments — not one flat list."""
    try:
        p = urlparse(url)
        parts = [x for x in p.path.split("/") if x][:3]
        if len(parts) >= 2:
            return f"{parts[0]}/{parts[1]}"
        if len(parts) == 1:
            return parts[0]
        return (p.netloc or "site").lower()
    except Exception:
        return "unknown"


def should_skip_action_crawl_link(url: str, link_text: str) -> bool:
    """
    Do not follow links that look like Save / Edit / Add actions — read-only crawl
    (HTML at the URL only; no form-submit navigation).
    """
    lt = (link_text or "").strip().lower()
    if not lt:
        lt = ""
    action_words = (
        "save",
        "edit",
        "add",
        "delete",
        "update",
        "remove",
        "submit",
        "cancel",
        "apply",
        "create",
    )
    if lt in action_words:
        return True
    parts = lt.split()
    if parts and parts[0] in action_words and len(parts) <= 4:
        return True
    try:
        p = urlparse(url or "")
        path = (p.path or "").lower()
        qs = (p.query or "").lower()
    except Exception:
        path, qs = "", ""
    for seg in (
        "/save",
        "/edit",
        "/add",
        "/delete",
        "/update",
        "/submit",
        "/remove",
        "/create",
        "/new",
    ):
        if seg in path:
            return True
    for needle in (
        "action=save",
        "action=edit",
        "action=add",
        "action=delete",
        "mode=edit",
        "operation=save",
        "btn=save",
    ):
        if needle in qs:
            return True
    return False


# ─────────────────────────── Scraper Engine ───────────────────────────
class ScraperEngine:
    def __init__(self, log_callback=None, progress_callback=None):
        self.log = log_callback or print
        self.progress = progress_callback or (lambda v, t: None)
        self.cancel_event = threading.Event()
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9,ar;q=0.8",
        })
        self.verify_tls = True
        self.results = {}

    CHECKPOINT_SCHEMA = """
    CREATE TABLE IF NOT EXISTS visited_urls (
        normalized_url TEXT PRIMARY KEY,
        url TEXT NOT NULL,
        depth INTEGER NOT NULL DEFAULT 0,
        scraped_at TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'ok'
    );

    CREATE TABLE IF NOT EXISTS queued_urls (
        normalized_url TEXT PRIMARY KEY,
        url TEXT NOT NULL,
        depth INTEGER NOT NULL DEFAULT 0,
        parent_url TEXT,
        queued_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS crawl_meta (
        key TEXT PRIMARY KEY,
        value TEXT
    );
    """

    def _init_checkpoint_db(self, db_path: str) -> None:
        try:
            os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        except Exception:
            pass
        con = sqlite3.connect(db_path)
        try:
            con.execute("PRAGMA journal_mode=WAL;")
            con.executescript(self.CHECKPOINT_SCHEMA)
            con.commit()
        finally:
            con.close()

    def _checkpoint_db_path_for_url(self, start_url: str) -> str:
        """Deterministic checkpoint path for a given root URL (per machine)."""
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        folder = os.path.join(base, "UniversalWebScraper", "checkpoints")
        try:
            os.makedirs(folder, exist_ok=True)
        except OSError:
            folder = os.path.expanduser("~")
        root = normalize_site_url(start_url)
        h = hashlib.md5(root.encode("utf-8", errors="ignore")).hexdigest()[:16]
        host = urlparse(root).netloc.lower() or "site"
        safe_host = re.sub(r"[^\w.\-]+", "_", host)[:60]
        return os.path.join(folder, f"{safe_host}_{h}.checkpoint.sqlite")

    def fetch_page(
        self,
        url,
        use_playwright=False,
        js_wait=3,
        playwright_browser: str = "chromium",
        *,
        use_edge_profile: bool = False,
        edge_user_data_dir: str = "",
        edge_profile_name: str = "Default",
        edge_show_window: bool = True,
        edge_cdp_url: str = "",
        edge_auto_close_before_profile: bool = True,
        mfa_block_after_load: Optional[Callable[[], None]] = None,
    ):
        """Fetch page HTML via requests or Playwright (browser chosen in GUI)."""
        if self.cancel_event.is_set():
            return None
        if use_playwright and PLAYWRIGHT_AVAILABLE:
            return self._fetch_playwright(
                url,
                js_wait,
                playwright_browser,
                use_edge_profile=use_edge_profile,
                edge_user_data_dir=edge_user_data_dir,
                edge_profile_name=edge_profile_name,
                edge_show_window=edge_show_window,
                edge_cdp_url=edge_cdp_url,
                edge_auto_close_before_profile=edge_auto_close_before_profile,
                mfa_block_after_load=mfa_block_after_load,
            )
        if use_playwright and not PLAYWRIGHT_AVAILABLE:
            self.log("[ERROR] Playwright is not installed. pip install playwright && playwright install chromium", "danger")
            return None
        else:
            try:
                if self.cancel_event.is_set():
                    return None
                if not self.verify_tls:
                    import urllib3
                    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
                r = self.session.get(url, timeout=30, verify=self.verify_tls)
                r.raise_for_status()
                r.encoding = r.apparent_encoding
                return r.text
            except Exception as e:
                self.log(f"[ERROR] Fetch failed: {e}", "danger")
                return None

    @staticmethod
    def _user_agent_for_browser(browser_key: str) -> str:
        k = (browser_key or "chromium").lower().strip()
        if k == "firefox":
            return (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:128.0) "
                "Gecko/20100101 Firefox/128.0"
            )
        if k == "webkit":
            return (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/605.1.15 "
                "(KHTML, like Gecko) Version/17.0 Safari/605.1.15"
            )
        return (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )

    def _launch_playwright_browser(self, p, browser_key: str):
        """Return a launched Browser instance (Playwright sync API)."""
        k = (browser_key or "chromium").lower().strip()
        if k == "chrome":
            return p.chromium.launch(headless=True, channel="chrome")
        if k in ("msedge", "edge"):
            return p.chromium.launch(headless=True, channel="msedge")
        if k == "firefox":
            return p.firefox.launch(headless=True)
        if k == "webkit":
            return p.webkit.launch(headless=True)
        # chromium (bundled) and unknown → default engine
        return p.chromium.launch(headless=True)

    def _playwright_install_hint(self, browser_key: str) -> str:
        k = (browser_key or "chromium").lower().strip()
        if k in ("chrome", "msedge", "edge"):
            return "playwright install chromium   (then ensure Chrome or Edge is installed on this PC)"
        if k == "firefox":
            return "playwright install firefox"
        if k == "webkit":
            return "playwright install webkit"
        return "playwright install chromium"

    def _safe_playwright_page_content(self, page, *, tag: str = "") -> str:
        """
        SPAs (IT Glue, Angular, etc.) may still be navigating when page.content() runs.
        Retry with load-state waits when Playwright reports 'navigating / changing content'.
        """
        last_exc: Optional[Exception] = None
        for attempt in range(16):
            if self.cancel_event.is_set():
                return ""
            try:
                if attempt:
                    time.sleep(min(0.45 + 0.38 * attempt, 4.0))
                for state, tmo in (
                    ("domcontentloaded", 15000),
                    ("load", 25000),
                    ("networkidle", 22000),
                ):
                    try:
                        page.wait_for_load_state(state, timeout=tmo)
                    except Exception:
                        pass
                return page.content()
            except Exception as e:
                last_exc = e
                el = str(e).lower()
                if "navigating" in el or "changing the content" in el:
                    if attempt > 0:
                        self.log(
                            f"[INFO] Page still settling ({tag or 'capture'}) — retry {attempt + 1}/16",
                            "info",
                        )
                    continue
                raise
        self.log(
            f"[ERROR] Could not capture HTML after retries ({tag or 'capture'}): {last_exc}",
            "danger",
        )
        return ""

    def _check_page_validity(self, page, url: str) -> str:
        """
        Returns: 'ok' | 'rate_limited' | 'login_redirect' | 'empty'
        Call this after page content is captured.
        """
        try:
            current_url = (getattr(page, "url", None) or "") if page is not None else ""
            login_signals = ["login", "signin", "auth", "sso", "duo"]
            if any(s in current_url.lower() for s in login_signals):
                if (url or "") and (url not in current_url):
                    return "login_redirect"
            text_length = page.evaluate("document.body.innerText.length")
            if int(text_length or 0) < 200:
                return "empty"
            title = page.evaluate("document.title") or ""
            if "429" in str(title) or "too many" in str(title).lower():
                return "rate_limited"
        except Exception:
            pass
        return "ok"

    def _wait_for_spa_content(self, page, *, tag: str = "", timeout_ms: int = 12000) -> None:
        """
        Wait for SPA main content to render after network idle.
        Tries Angular-specific selectors first, then falls back to generic content checks.
        Designed for IT Glue (Angular) but works for other SPAs.
        """
        angular_selectors = [
            "[data-testid]",
            "app-root > *:not(router-outlet)",
            ".main-content",
            ".content-wrapper",
            "main",
            "[class*='content']",
            "article",
        ]
        for sel in angular_selectors:
            if self.cancel_event.is_set():
                return
            try:
                page.wait_for_selector(sel, timeout=timeout_ms, state="visible")
                return
            except Exception:
                continue
        for _ in range(10):
            if self.cancel_event.is_set():
                return
            try:
                length = page.evaluate("document.body.innerText.length")
                if int(length or 0) > 500:
                    return
            except Exception:
                pass
            time.sleep(0.5)

    def _playwright_edge_capture_after_goto(
        self,
        page,
        url: str,
        wait_sec: float,
        mfa_block_after_load: Optional[Callable[[], None]],
    ) -> str:
        """Navigate, optional MFA pause (user clicks Continue), then settle and return HTML."""
        if self.cancel_event.is_set():
            return ""
        page.goto(url, wait_until="domcontentloaded", timeout=180000)
        if mfa_block_after_load:
            self.log(
                "[INFO] In Edge: finish Duo / login until the real site content is visible. "
                "Then click Continue in the scraper window.",
                "info",
            )
            mfa_block_after_load()
            time.sleep(max(0.0, float(wait_sec)))
            try:
                page.wait_for_load_state("networkidle", timeout=30000)
            except Exception:
                pass
            self._wait_for_spa_content(page, tag="edge", timeout_ms=12000)
        else:
            time.sleep(max(0.0, float(wait_sec)))
            try:
                page.wait_for_load_state("networkidle", timeout=30000)
            except Exception:
                pass
            self._wait_for_spa_content(page, tag="edge", timeout_ms=12000)
        return self._safe_playwright_page_content(page, tag="edge")

    def _fetch_playwright(
        self,
        url,
        wait_sec=3,
        browser_key: str = "chromium",
        *,
        use_edge_profile: bool = False,
        edge_user_data_dir: str = "",
        edge_profile_name: str = "Default",
        edge_show_window: bool = True,
        edge_cdp_url: str = "",
        edge_auto_close_before_profile: bool = True,
        mfa_block_after_load: Optional[Callable[[], None]] = None,
    ):
        """Render page in Playwright. Internal/MFA mode uses your real Edge profile."""
        if self.cancel_event.is_set():
            return None
        if use_edge_profile:
            return self._fetch_playwright_edge_persistent(
                url,
                wait_sec,
                edge_user_data_dir.strip(),
                (edge_profile_name or "Default").strip(),
                edge_show_window,
                (edge_cdp_url or "").strip(),
                auto_close_edge=edge_auto_close_before_profile,
                mfa_block_after_load=mfa_block_after_load,
            )

        ua = self._user_agent_for_browser(browser_key)
        try:
            with sync_playwright() as p:  # type: ignore[misc]
                browser = self._launch_playwright_browser(p, browser_key)
                try:
                    context = browser.new_context(
                        user_agent=ua,
                        ignore_https_errors=not self.verify_tls,
                        locale="en-US",
                    )
                    page = context.new_page()
                    if self.cancel_event.is_set():
                        context.close()
                        return None
                    page.goto(url, wait_until="domcontentloaded", timeout=60000)
                    time.sleep(max(0.0, float(wait_sec)))
                    html = self._safe_playwright_page_content(page, tag="playwright")
                    context.close()
                    return html
                finally:
                    browser.close()
        except Exception as e:
            err = str(e).lower()
            self.log(f"[ERROR] Playwright failed: {e}", "danger")
            if any(
                x in err
                for x in ("executable", "browser", "chromium", "firefox", "webkit", "channel")
            ):
                self.log(f'[HINT] {self._playwright_install_hint(browser_key)}', "warning")
            return None

    def _fetch_edge_via_cdp(
        self,
        url: str,
        wait_sec: float,
        endpoint: str,
        *,
        mfa_block_after_load: Optional[Callable[[], None]] = None,
    ):
        """Attach to an already running Edge started with --remote-debugging-port=…"""
        ep = _normalize_cdp_endpoint(endpoint)
        if not ep:
            return None
        self.log(f"[INFO] Connecting to Edge via CDP: {ep}", "info")
        try:
            with sync_playwright() as p:  # type: ignore[misc]
                browser = p.chromium.connect_over_cdp(ep)
                try:
                    for _ in range(40):
                        if browser.contexts:
                            break
                        time.sleep(0.1)
                    if not browser.contexts:
                        self.log("[ERROR] CDP: no browser contexts.", "danger")
                        return None
                    ctx = browser.contexts[0]
                    page = ctx.pages[0] if ctx.pages else ctx.new_page()
                    return self._playwright_edge_capture_after_goto(
                        page, url, wait_sec, mfa_block_after_load
                    )
                finally:
                    browser.close()
        except Exception as e:
            self.log(f"[ERROR] CDP connect failed: {e}", "danger")
            self.log(
                "[HINT] Start Edge first with remote debugging, e.g. run "
                "start_edge_cdp.ps1 in this folder (PowerShell), then set CDP URL to http://127.0.0.1:9222",
                "warning",
            )
            return None

    def _fetch_playwright_edge_persistent(
        self,
        url: str,
        wait_sec: float,
        user_data_dir: str,
        profile_name: str,
        show_window: bool,
        cdp_url: str = "",
        *,
        auto_close_edge: bool = True,
        mfa_block_after_load: Optional[Callable[[], None]] = None,
    ):
        """
        Launch Microsoft Edge with your Windows profile (cookies, Duo/MFA session).
        If cdp_url is set, skips launch and attaches to running Edge (most reliable).
        """
        if (cdp_url or "").strip():
            return self._fetch_edge_via_cdp(
                url, wait_sec, cdp_url, mfa_block_after_load=mfa_block_after_load
            )

        if not user_data_dir or not os.path.isdir(user_data_dir):
            self.log(
                f"[ERROR] Edge user data folder not found:\n  {user_data_dir}",
                "danger",
            )
            return None

        prof = (profile_name or "Default").strip() or "Default"

        if sys.platform == "win32":
            if auto_close_edge:
                self.log(
                    "[INFO] Closing Edge processes before opening your profile "
                    "(avoids profile lock / exit code 21).",
                    "info",
                )
                _windows_kill_edge_processes(self.log)
            elif _windows_edge_process_running():
                self.log(
                    "[ERROR] Edge is still running. Turn on \"Auto-close Edge before profile\" "
                    "or quit every msedge.exe in Task Manager, then retry.",
                    "danger",
                )
                return None

        # Use channel=msedge only — do not pass executable_path (wrong arch/path → exit 21).
        launch_kw: dict = {
            "channel": "msedge",
            "headless": not show_window,
            "args": [f"--profile-directory={prof}"],
            "ignore_https_errors": not self.verify_tls,
            "locale": "en-US",
            "no_viewport": True,
            "ignore_default_args": [
                "--disable-sync",
                "--disable-extensions",
            ],
        }

        self.log(
            "[INFO] Launching Edge via Playwright (channel=msedge) with your User Data folder.",
            "info",
        )
        exe_hint = _windows_edge_executable()
        if exe_hint:
            self.log(f"[INFO] System Edge binary (reference): {exe_hint}", "info")

        last_err = None
        for attempt in range(2):
            try:
                with sync_playwright() as p:  # type: ignore[misc]
                    context = p.chromium.launch_persistent_context(
                        user_data_dir,
                        **launch_kw,
                    )
                    try:
                        for _ in range(50):
                            if context.pages:
                                break
                            time.sleep(0.1)
                        page = context.pages[0] if context.pages else context.new_page()
                        return self._playwright_edge_capture_after_goto(
                            page, url, wait_sec, mfa_block_after_load
                        )
                    finally:
                        context.close()
            except Exception as e:
                last_err = e
                if attempt == 0 and sys.platform == "win32":
                    self.log(
                        f"[WARN] Edge launch failed ({e}); clearing stale locks and retrying once…",
                        "warning",
                    )
                    _remove_stale_singleton_locks(user_data_dir, prof, self.log)
                    _windows_kill_edge_processes(self.log)
                    continue
                break

        if last_err is not None:
            e = last_err
            err = str(e).lower()
            self.log(f"[ERROR] Edge profile mode failed: {e}", "danger")
            if "being used" in err or "lock" in err or "in use" in err:
                self.log(
                    "[HINT] Quit Edge completely (Task Manager → end all msedge.exe), then retry.",
                    "warning",
                )
            if "closed" in err or "exitcode" in err or "21" in str(e):
                self.log(
                    "[HINT] If launch keeps failing: run start_edge_cdp.ps1, set CDP URL to "
                    "http://127.0.0.1:9222, sign in, then scrape (leave Edge open).",
                    "warning",
                )
        return None

    def analyze(self, url, html, opts):
        """Run all selected analyses on the page."""
        try:
            soup = BeautifulSoup(html, "lxml")
        except Exception:
            soup = BeautifulSoup(html, "html.parser")
        base = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
        res = {"url": url, "timestamp": datetime.now().isoformat()}

        if opts.get("structure"):
            res["structure"] = self._get_structure(soup)

        if opts.get("links"):
            res["links"] = self._get_links(soup, base, url)

        if opts.get("text"):
            res["text"] = self._get_text(soup)

        if opts.get("images"):
            res["images"] = self._get_images(soup, base)

        if opts.get("tables"):
            res["tables"] = self._get_tables(soup)

        if opts.get("forms"):
            res["forms"] = self._get_forms(soup)

        if opts.get("meta"):
            res["meta"] = self._get_meta(soup)

        if opts.get("emails"):
            res["emails"] = self._get_emails(html)

        if opts.get("phones"):
            res["phones"] = self._get_phones(html)

        if opts.get("scripts"):
            res["scripts"] = self._get_scripts(soup, base)

        if opts.get("social"):
            res["social"] = self._get_social(soup, html)

        if opts.get("ai_full_harvest", True):
            res["videos_embeds"] = self._get_videos_embeds(soup, base, url)
            res["download_links"] = self._get_download_links(soup, base, url)
            res["hidden_inputs"] = self._get_hidden_inputs(soup)
            res["password_fields_meta"] = self._get_password_fields_meta(soup)
            res["json_ld"] = self._get_json_ld_snippets(soup)
            res["data_attributes_sample"] = self._get_data_attributes_sample(soup)

        self.results = res
        return res

    def _get_videos_embeds(self, soup, base, current_url):
        out = []
        seen = set()
        for v in soup.find_all("video"):
            for tag in v.find_all("source"):
                s = tag.get("src")
                if s:
                    u = urljoin(base, s)
                    if u not in seen:
                        seen.add(u)
                        out.append({"kind": "video/source", "url": u})
            if v.get("src"):
                u = urljoin(base, v["src"])
                if u not in seen:
                    seen.add(u)
                    out.append({"kind": "video", "url": u})
        for ifr in soup.find_all("iframe"):
            src = ifr.get("src") or ""
            if not src:
                continue
            full = urljoin(current_url, src)
            low = full.lower()
            if any(x in low for x in ("youtube", "youtu.be", "vimeo", "video", "embed", "player")):
                if full not in seen:
                    seen.add(full)
                    out.append({"kind": "iframe", "url": full})
        for obj in soup.find_all("object", data=True):
            u = urljoin(base, obj["data"])
            if u not in seen:
                seen.add(u)
                out.append({"kind": "object", "url": u})
        return out[:300]

    def _get_download_links(self, soup, base, current_url):
        ext_re = re.compile(
            r"\.(pdf|zip|rar|7z|tar|gz|docx?|xlsx?|pptx?|csv|tsv|txt|json|xml|sqlite|db|"
            r"apk|ipa|exe|msi|deb|iso|pkg|dmg)(?:[\?#].*)?$",
            re.I,
        )
        out = []
        seen = set()
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            full = urljoin(current_url, href)
            if full in seen:
                continue
            if ext_re.search(href) or ext_re.search(full):
                seen.add(full)
                out.append(
                    {
                        "url": full,
                        "text": a.get_text(strip=True)[:120],
                    }
                )
        return out[:400]

    def _get_hidden_inputs(self, soup):
        rows = []
        for inp in soup.find_all("input", type="hidden"):
            rows.append(
                {
                    "name": inp.get("name", ""),
                    "id": inp.get("id", ""),
                    "value_preview": (inp.get("value") or "")[:800],
                }
            )
        return rows[:500]

    def _get_password_fields_meta(self, soup):
        rows = []
        for inp in soup.find_all("input", type="password"):
            rows.append(
                {
                    "name": inp.get("name", ""),
                    "id": inp.get("id", ""),
                    "autocomplete": inp.get("autocomplete", ""),
                    "placeholder": inp.get("placeholder", ""),
                }
            )
        return rows[:200]

    def _get_json_ld_snippets(self, soup):
        blocks = []
        for sc in soup.find_all("script"):
            t = (sc.get("type") or "").lower()
            if "ld+json" in t:
                txt = sc.string or sc.get_text() or ""
                if txt.strip():
                    blocks.append(txt.strip()[:50000])
        return blocks[:50]

    def _get_data_attributes_sample(self, soup):
        """Sample data-* attributes for AI / structure hints (not full DOM)."""
        sample = []
        for tag in soup.find_all(True, limit=400):
            if not hasattr(tag, "attrs"):
                continue
            dattrs = {k: str(v)[:500] for k, v in tag.attrs.items() if k.startswith("data-")}
            if dattrs:
                sample.append({"tag": tag.name, "data": dattrs})
        return sample[:200]

    def _page_title_hint(self, html: str, res: dict) -> str:
        t = (res.get("meta") or {}).get("title") or ""
        if t:
            return t[:220]
        try:
            soup = BeautifulSoup(html, "lxml")
        except Exception:
            soup = BeautifulSoup(html, "html.parser")
        h1 = soup.find("h1")
        if h1:
            return h1.get_text(strip=True)[:220]
        t2 = soup.find("title")
        return (t2.get_text(strip=True)[:220] if t2 else "")

    def _crawl_bfs_loop(
        self,
        start_url: str,
        analyze_opts: dict,
        *,
        max_pages: int,
        max_depth: int,
        same_domain: bool,
        delay_sec: float,
        root_host: str,
        html_getter,
        checkpoint_db_path: Optional[str] = None,
    ) -> dict:
        q = deque([(start_url, None, 0)])
        enq = {normalize_site_url(start_url)}
        visited_done: set[str] = set()
        nodes = {}
        edges_out = []
        visited_order: list[str] = []

        ck_path = (checkpoint_db_path or "").strip() or None
        ck_enabled = bool(ck_path)
        ck_last_flush = 0

        def _ck_flush(*, final: bool = False) -> None:
            nonlocal ck_last_flush
            if not ck_enabled or not ck_path:
                return
            try:
                con = sqlite3.connect(ck_path)
                try:
                    con.execute("PRAGMA journal_mode=WAL;")
                    now = datetime.now().isoformat()
                    con.execute(
                        "INSERT OR REPLACE INTO crawl_meta(key, value) VALUES(?, ?)",
                        ("last_flush_at", now),
                    )
                    if final:
                        con.execute(
                            "INSERT OR REPLACE INTO crawl_meta(key, value) VALUES(?, ?)",
                            ("finished_at", now),
                        )
                    con.execute("DELETE FROM queued_urls")
                    for url0, parent0, depth0 in list(q):
                        nu0 = normalize_site_url(url0)
                        con.execute(
                            "INSERT OR REPLACE INTO queued_urls(normalized_url, url, depth, parent_url, queued_at) "
                            "VALUES(?, ?, ?, ?, ?)",
                            (nu0, url0, int(depth0), parent0, now),
                        )
                    con.commit()
                    ck_last_flush = len(visited_order)
                finally:
                    con.close()
            except Exception as ex:
                try:
                    self.log(f"[WARN] Checkpoint flush failed: {ex}", "warning")
                except Exception:
                    pass

        def _ck_mark_visited(nu0: str, url0: str, depth0: int, status: str) -> None:
            if not ck_enabled or not ck_path:
                return
            try:
                con = sqlite3.connect(ck_path)
                try:
                    con.execute("PRAGMA journal_mode=WAL;")
                    con.execute(
                        "INSERT OR REPLACE INTO visited_urls(normalized_url, url, depth, scraped_at, status) "
                        "VALUES(?, ?, ?, ?, ?)",
                        (nu0, url0, int(depth0), datetime.now().isoformat(), status),
                    )
                    con.commit()
                finally:
                    con.close()
            except Exception:
                pass

        if ck_enabled and ck_path:
            try:
                existed = os.path.isfile(ck_path)
                self._init_checkpoint_db(ck_path)
                con = sqlite3.connect(ck_path)
                try:
                    con.row_factory = sqlite3.Row
                    if existed:
                        rows_v = con.execute(
                            "SELECT normalized_url, url, depth, status, scraped_at FROM visited_urls"
                        ).fetchall()
                        for r in rows_v:
                            visited_done.add(str(r["normalized_url"]))
                        # Resume queue
                        rows_q = con.execute(
                            "SELECT normalized_url, url, depth, parent_url, queued_at "
                            "FROM queued_urls ORDER BY queued_at ASC"
                        ).fetchall()
                        q.clear()
                        for r in rows_q:
                            q.append((str(r["url"]), str(r["parent_url"]) if r["parent_url"] else None, int(r["depth"])))
                        enq = set(visited_done) | {str(r["normalized_url"]) for r in rows_q}
                        visited_order = [str(r["normalized_url"]) for r in rows_v]
                        self.log(f"[RESUME] Resuming from {len(visited_done)} visited pages", "info")
                        # Safety: if a checkpoint exists but has an empty queue (common if a previous run
                        # flushed at the end), seed with the start URL so the crawl can proceed.
                        if not q:
                            q.append((start_url, None, 0))
                            enq.add(normalize_site_url(start_url))
                    con.execute(
                        "INSERT OR REPLACE INTO crawl_meta(key, value) VALUES(?, ?)",
                        ("root_url", normalize_site_url(start_url)),
                    )
                    con.execute(
                        "INSERT OR REPLACE INTO crawl_meta(key, value) VALUES(?, ?)",
                        ("started_at", datetime.now().isoformat()),
                    )
                    con.commit()
                finally:
                    con.close()
            except Exception as ex:
                self.log(f"[WARN] Checkpoint init/resume failed — continuing without resume: {ex}", "warning")
                ck_enabled = False
                ck_path = None

        while q and len(visited_order) < max_pages:
            if self.cancel_event.is_set():
                self.log("[CRAWL] Stopped by user.", "warning")
                break
            url, parent_n, depth = q.popleft()
            nu = normalize_site_url(url)
            if nu in visited_done:
                continue
            if depth > max_depth:
                visited_done.add(nu)
                _ck_mark_visited(nu, url, depth, "skipped")
                continue
            if same_domain and urlparse(url).netloc.lower() != root_host:
                visited_done.add(nu)
                _ck_mark_visited(nu, url, depth, "skipped")
                continue

            is_first = len(visited_order) == 0
            self.progress(
                5 + min(90, int(85 * len(visited_order) / max(1, max_pages))),
                f"Crawl {len(visited_order) + 1}/{max_pages} depth {depth}",
            )
            if self.cancel_event.is_set():
                break
            time.sleep(max(0.0, float(delay_sec)))
            if self.cancel_event.is_set():
                break
            html = html_getter(url, is_first)
            if not html:
                self.log(f"[CRAWL] No HTML: {url}", "warning")
                visited_done.add(nu)
                _ck_mark_visited(nu, url, depth, "error")
                continue

            res = self.analyze(url, html, analyze_opts)
            title = self._page_title_hint(html, res)
            ek = entity_bucket_key(url)
            nodes[nu] = {
                "url": url,
                "normalized_url": nu,
                "parent": parent_n,
                "depth": depth,
                "title": title,
                "entity_key": ek,
                "analysis": res,
            }
            visited_order.append(nu)
            visited_done.add(nu)
            _ck_mark_visited(nu, url, depth, "ok")

            if ck_enabled and (len(visited_order) - ck_last_flush) >= 25:
                _ck_flush()

            if depth >= max_depth:
                continue

            for item in res.get("links", {}).get("internal", []):
                child = (item.get("url") or "").strip()
                if not child:
                    continue
                if should_skip_action_crawl_link(child, item.get("text") or ""):
                    continue
                if same_domain and urlparse(child).netloc.lower() != root_host:
                    continue
                cn = normalize_site_url(child)
                if cn in visited_done or cn in enq:
                    continue
                enq.add(cn)
                edges_out.append(
                    {
                        "from_url": nu,
                        "to_url": cn,
                        "link_text": (item.get("text") or "")[:200],
                    }
                )
                q.append((child, nu, depth + 1))

        # Final flush on finish/cancel
        _ck_flush(final=True)

        by_entity = defaultdict(list)
        for nu, nd in nodes.items():
            by_entity[nd["entity_key"]].append(nu)

        return {
            "nodes": nodes,
            "edges": edges_out,
            "root": normalize_site_url(start_url),
            "visited_order": visited_order,
            "pages_by_entity": {k: list(v) for k, v in by_entity.items()},
            "stats": {
                "pages_visited": len(visited_order),
                "edges_recorded": len(edges_out),
                "max_pages_cap": max_pages,
                "max_depth_cap": max_depth,
                "max_depth_unlimited": max_depth >= 999000,
                "cancelled": self.cancel_event.is_set(),
            },
        }

    def _apply_crawl_results(self, start_url: str, cmap: dict) -> None:
        """Merge every crawled page analysis into top-level results for UI + JSON export."""
        nodes = cmap.get("nodes") or {}
        visited = list(cmap.get("visited_order") or [])
        if not visited and nodes:
            visited = list(nodes.keys())

        root = cmap.get("root")
        first_key = root if root in nodes else (visited[0] if visited else None)
        first_analysis = (nodes.get(first_key) or {}).get("analysis") if first_key else {}

        agg_emails = set()
        agg_phones = set()
        agg_images = []
        seen_img: set[str] = set()
        agg_tables = []
        agg_scripts = []
        agg_forms = []
        agg_ve = []
        agg_dl = []
        agg_hi = []
        agg_pm = []
        agg_jld = []
        agg_das = []
        internal_links_map: dict[str, str] = {}
        external_links_map: dict[str, str] = {}
        social_merged = defaultdict(set)
        total_words = 0
        total_chars = 0
        fw_set = set()
        pages_index = []
        per_page_structures = []

        for nu in visited:
            nd = nodes.get(nu) or {}
            a = nd.get("analysis") or {}
            url = (nd.get("url") or nu or "").strip()
            depth = int(nd.get("depth") or 0)
            title = (nd.get("title") or "")[:500]
            td = a.get("text") or {}
            try:
                tw = int(td.get("word_count") or 0)
            except (TypeError, ValueError):
                tw = 0
            try:
                tc = int(td.get("char_count") or 0)
            except (TypeError, ValueError):
                tc = 0
            total_words += tw
            total_chars += tc
            pages_index.append(
                {
                    "url": url,
                    "normalized_url": nu,
                    "depth": depth,
                    "title": title,
                    "word_count": tw,
                    "char_count": tc,
                }
            )
            st_local = a.get("structure") or {}
            per_page_structures.append(
                {
                    "url": url,
                    "depth": depth,
                    "title": title,
                    "structure": st_local,
                }
            )
            for fw in st_local.get("frameworks_detected", []) or []:
                fw_set.add(fw)

            for e in a.get("emails") or []:
                if e:
                    agg_emails.add(e)
            for p in a.get("phones") or []:
                if p:
                    agg_phones.add(p)
            for img in a.get("images") or []:
                src = (img.get("src") or "").strip()
                if src and src not in seen_img:
                    seen_img.add(src)
                    row = dict(img)
                    row["page_url"] = url
                    agg_images.append(row)
            for t in a.get("tables") or []:
                row = dict(t)
                row["page_url"] = url
                agg_tables.append(row)
            for s in a.get("scripts") or []:
                row = dict(s)
                row["page_url"] = url
                agg_scripts.append(row)
            for f in a.get("forms") or []:
                row = dict(f)
                row["page_url"] = url
                agg_forms.append(row)
            for item in a.get("videos_embeds") or []:
                row = dict(item)
                row["page_url"] = url
                agg_ve.append(row)
            for item in a.get("download_links") or []:
                row = dict(item)
                row["page_url"] = url
                agg_dl.append(row)
            for item in a.get("hidden_inputs") or []:
                row = dict(item)
                row["page_url"] = url
                agg_hi.append(row)
            for item in a.get("password_fields_meta") or []:
                row = dict(item)
                row["page_url"] = url
                agg_pm.append(row)
            for j, block in enumerate(a.get("json_ld") or []):
                if block:
                    agg_jld.append(
                        {
                            "page_url": url,
                            "block_index": j,
                            "body": (block[:100000] + "…") if len(block) > 100000 else block,
                        }
                    )
            for item in a.get("data_attributes_sample") or []:
                row = dict(item)
                row["page_url"] = url
                agg_das.append(row)

            soc = a.get("social") or {}
            for plat, handles in soc.items():
                for h in handles or []:
                    social_merged[str(plat)].add(h)

            links = a.get("links") or {}
            for li in links.get("internal", []) or []:
                u = (li.get("url") or "").strip()
                if u and u not in internal_links_map:
                    internal_links_map[u] = (li.get("text") or "")[:300]
            for li in links.get("external", []) or []:
                u = (li.get("url") or "").strip()
                if u and u not in external_links_map:
                    external_links_map[u] = (li.get("text") or "")[:300]

        social_out = {k: sorted(list(v)) for k, v in social_merged.items()}

        merged_structure = {
            "crawl_mode": True,
            "pages_visited": len(visited),
            "frameworks_detected_site_wide": sorted(fw_set),
            "frameworks_detected": sorted(fw_set),
            "headings": (first_analysis.get("structure") or {}).get("headings", {}),
            "tag_counts": (first_analysis.get("structure") or {}).get("tag_counts", {}),
            "has_nav": (first_analysis.get("structure") or {}).get("has_nav"),
            "has_footer": (first_analysis.get("structure") or {}).get("has_footer"),
        }

        self.results = {
            "url": start_url,
            "timestamp": datetime.now().isoformat(),
            "crawl_mode": True,
            "crawl_map": cmap,
            "crawl_stats": cmap.get("stats", {}),
            "pages_by_entity": cmap.get("pages_by_entity", {}),
            "pages_index": pages_index,
            "per_page_structures": per_page_structures,
            "crawl_aggregate": {
                "pages_visited": len(visited),
                "total_words_site": total_words,
                "total_chars_site": total_chars,
                "unique_emails": len(agg_emails),
                "unique_phones": len(agg_phones),
                "unique_images": len(agg_images),
                "tables_rows_total": len(agg_tables),
                "scripts_rows_total": len(agg_scripts),
                "forms_rows_total": len(agg_forms),
                "internal_links_unique": len(internal_links_map),
                "external_links_unique": len(external_links_map),
                "videos_embeds_total": len(agg_ve),
                "download_links_total": len(agg_dl),
            },
            "links": {
                "internal": [
                    {"url": u, "text": internal_links_map[u]}
                    for u in sorted(internal_links_map.keys())
                ],
                "external": [
                    {"url": u, "text": external_links_map[u]}
                    for u in sorted(external_links_map.keys())
                ],
            },
            "meta": first_analysis.get("meta", {}),
            "text": {
                "word_count": total_words,
                "char_count": total_chars,
                "note": "Aggregated across all crawled pages (deep scan).",
            },
            "structure": merged_structure,
            "emails": sorted(agg_emails),
            "phones": sorted(agg_phones),
            "images": agg_images[:50000],
            "tables": agg_tables,
            "scripts": agg_scripts,
            "forms": agg_forms,
            "social": social_out,
            "videos_embeds": agg_ve,
            "download_links": agg_dl,
            "hidden_inputs": agg_hi,
            "password_fields_meta": agg_pm,
            "json_ld": agg_jld,
            "data_attributes_sample": agg_das,
        }

    def crawl_site(
        self,
        start_url: str,
        analyze_opts: dict,
        *,
        max_pages: int = 30,
        max_depth: int = 2,
        same_domain: bool = True,
        delay_sec: float = 0.35,
        fetch_kw: Optional[dict] = None,
        mfa_block_after_load: Optional[Callable[[], None]] = None,
        resume: bool = True,
    ) -> Optional[dict]:
        """BFS crawl with graph edges + entity grouping. Returns crawl_map or None."""
        fetch_kw = fetch_kw or {}
        if not (start_url or "").strip().lower().startswith(("http://", "https://")):
            self.log("[ERROR] Crawl needs a full http(s) URL.", "danger")
            return None
        if (fetch_kw.get("edge_cdp_url") or "").strip():
            self.log("[ERROR] Site crawl does not support CDP. Clear CDP URL.", "danger")
            return None

        try:
            mp = int(max_pages)
        except (TypeError, ValueError):
            mp = 5000
        try:
            md_in = int(max_depth)
        except (TypeError, ValueError):
            md_in = 0
        # 0 = unlimited depth (very large cap). Pages still capped by max_pages.
        md_eff = md_in if md_in > 0 else 999999
        checkpoint_db_path = self._checkpoint_db_path_for_url(start_url) if bool(resume) else None
        crawl_params = {
            "max_pages": max(1, min(200000, mp)),
            "max_depth": max(0, min(999999, md_eff)),
            "max_depth_user": md_in,
            "same_domain": bool(same_domain),
            "delay_sec": float(delay_sec),
            "checkpoint_db_path": checkpoint_db_path,
        }
        use_pw = bool(fetch_kw.get("use_playwright")) and PLAYWRIGHT_AVAILABLE
        use_edge = bool(fetch_kw.get("use_edge_profile"))

        dep_note = "unlimited" if md_in <= 0 else str(crawl_params["max_depth"])
        self.log(
            f"[CRAWL] Deep BFS max_pages={crawl_params['max_pages']} max_depth={dep_note} "
            f"same_domain={same_domain}",
            "info",
        )
        if crawl_params["max_pages"] > 20000:
            self.log(
                "[CRAWL] Very large crawl — disk and time will grow; export JSON may be huge.",
                "warning",
            )

        if use_pw and use_edge:
            n_tabs = int(fetch_kw.get("num_tabs") or 4)
            # Playwright sync API is not thread-safe (greenlet bound to one thread).
            # Our "parallel" implementation uses threads, so protect users by falling back.
            if n_tabs > 1:
                self.log(
                    "[WARN] Parallel tabs (threads) are not supported with Playwright Sync on this build — "
                    "falling back to 1 tab to avoid crashes.",
                    "warning",
                )
                n_tabs = 1
            return self._crawl_with_edge_persistent(
                start_url, analyze_opts, crawl_params, fetch_kw, mfa_block_after_load
            )
        if use_pw:
            return self._crawl_with_playwright_session(start_url, analyze_opts, crawl_params, fetch_kw)
        return self._crawl_with_requests_only(start_url, analyze_opts, crawl_params, fetch_kw)

    def _crawl_with_requests_only(self, start_url, analyze_opts, crawl_params, fetch_kw):
        def html_getter(url: str, is_first: bool):
            return self.fetch_page(
                url,
                use_playwright=False,
                js_wait=3,
                playwright_browser="chromium",
                use_edge_profile=False,
                edge_user_data_dir="",
                edge_profile_name="Default",
                edge_show_window=True,
                edge_cdp_url="",
                edge_auto_close_before_profile=True,
                mfa_block_after_load=None,
            )

        rh = urlparse(start_url).netloc.lower()
        cmap = self._crawl_bfs_loop(
            start_url,
            analyze_opts,
            max_pages=crawl_params["max_pages"],
            max_depth=crawl_params["max_depth"],
            same_domain=crawl_params["same_domain"],
            delay_sec=crawl_params["delay_sec"],
            root_host=rh,
            html_getter=html_getter,
            checkpoint_db_path=crawl_params.get("checkpoint_db_path"),
        )
        self._apply_crawl_results(start_url, cmap)
        return cmap

    def _crawl_with_playwright_session(self, start_url, analyze_opts, crawl_params, fetch_kw):
        bkey = (fetch_kw.get("playwright_browser") or "chromium").strip()
        js_wait = float(fetch_kw.get("js_wait") or 2)
        ua = self._user_agent_for_browser(bkey)
        rh = urlparse(start_url).netloc.lower()
        cmap_out: dict = {}

        with sync_playwright() as p:  # type: ignore[misc]
            browser = self._launch_playwright_browser(p, bkey)
            try:
                context = browser.new_context(
                    user_agent=ua,
                    ignore_https_errors=not self.verify_tls,
                    locale="en-US",
                )
                page = context.new_page()

                def html_getter(url: str, is_first: bool):
                    if self.cancel_event.is_set():
                        return None
                    page.goto(url, wait_until="domcontentloaded", timeout=90000)
                    time.sleep(max(0.0, js_wait))
                    try:
                        page.wait_for_load_state("networkidle", timeout=25000)
                    except Exception:
                        pass
                    self._wait_for_spa_content(page, tag="crawl-pw", timeout_ms=12000)
                    html = self._safe_playwright_page_content(page, tag="crawl-pw")
                    st = self._check_page_validity(page, url)
                    if st == "rate_limited":
                        self.log("[WARN] Rate limited (429/Too Many) — waiting 30s then retry once", "warning")
                        time.sleep(30)
                        page.goto(url, wait_until="domcontentloaded", timeout=90000)
                        time.sleep(max(0.0, js_wait))
                        html = self._safe_playwright_page_content(page, tag="crawl-pw-retry")
                        st = self._check_page_validity(page, url)
                    if st == "login_redirect":
                        self.cancel_event.set()
                        self.log(
                            "[ERROR] Session expired — login redirect detected. Re-authenticate and restart crawl.",
                            "danger",
                        )
                        return None
                    if st == "empty":
                        self.log(f"[WARN] Empty/minimal content captured — skipping may be needed: {url}", "warning")
                    return html

                cmap_out = self._crawl_bfs_loop(
                    start_url,
                    analyze_opts,
                    max_pages=crawl_params["max_pages"],
                    max_depth=crawl_params["max_depth"],
                    same_domain=crawl_params["same_domain"],
                    delay_sec=crawl_params["delay_sec"],
                    root_host=rh,
                    html_getter=html_getter,
                    checkpoint_db_path=crawl_params.get("checkpoint_db_path"),
                )
            finally:
                browser.close()
        self._apply_crawl_results(start_url, cmap_out)
        return cmap_out

    def _crawl_with_edge_persistent(self, start_url, analyze_opts, crawl_params, fetch_kw, mfa_block):
        user_data_dir = (fetch_kw.get("edge_user_data_dir") or "").strip()
        prof = (fetch_kw.get("edge_profile_name") or "Default").strip()
        show_window = bool(fetch_kw.get("edge_show_window", True))
        auto_close = bool(fetch_kw.get("edge_auto_close_before_profile", True))
        js_wait = float(fetch_kw.get("js_wait") or 2)

        if not user_data_dir or not os.path.isdir(user_data_dir):
            self.log("[ERROR] Crawl (Edge): User Data folder missing.", "danger")
            return None
        if sys.platform == "win32" and auto_close:
            _windows_kill_edge_processes(self.log)

        launch_kw = {
            "channel": "msedge",
            "headless": not show_window,
            "args": [f"--profile-directory={prof}"],
            "ignore_https_errors": not self.verify_tls,
            "locale": "en-US",
            "no_viewport": True,
            "ignore_default_args": ["--disable-sync", "--disable-extensions"],
        }
        rh = urlparse(start_url).netloc.lower()
        cmap_out: dict = {}

        with sync_playwright() as p:  # type: ignore[misc]
            context = p.chromium.launch_persistent_context(user_data_dir, **launch_kw)
            try:
                for _ in range(50):
                    if context.pages:
                        break
                    time.sleep(0.1)
                page = context.pages[0] if context.pages else context.new_page()
                mfa_used = False

                def html_getter(url: str, is_first: bool):
                    nonlocal mfa_used
                    if self.cancel_event.is_set():
                        return None
                    # domcontentloaded first — SPAs like IT Glue keep navigating after "load"
                    page.goto(url, wait_until="domcontentloaded", timeout=180000)
                    if is_first and mfa_block and not mfa_used:
                        self.log("[CRAWL] MFA: finish prompts, then Continue in the app.", "info")
                        mfa_block()
                        mfa_used = True
                    time.sleep(max(0.0, js_wait))
                    try:
                        page.wait_for_load_state("networkidle", timeout=25000)
                    except Exception:
                        pass
                    self._wait_for_spa_content(page, tag="crawl-edge", timeout_ms=12000)
                    html = self._safe_playwright_page_content(page, tag="crawl-edge")
                    st = self._check_page_validity(page, url)
                    if st == "rate_limited":
                        self.log("[WARN] Rate limited (429/Too Many) — waiting 30s then retry once", "warning")
                        time.sleep(30)
                        page.goto(url, wait_until="domcontentloaded", timeout=180000)
                        time.sleep(max(0.0, js_wait))
                        try:
                            page.wait_for_load_state("networkidle", timeout=25000)
                        except Exception:
                            pass
                        html = self._safe_playwright_page_content(page, tag="crawl-edge-retry")
                        st = self._check_page_validity(page, url)
                    if st == "login_redirect":
                        self.cancel_event.set()
                        self.log(
                            "[ERROR] Session expired — login redirect detected. Re-authenticate and restart crawl.",
                            "danger",
                        )
                        return None
                    if st == "empty":
                        self.log(f"[WARN] Empty/minimal content captured — skipping may be needed: {url}", "warning")
                    return html

                cmap_out = self._crawl_bfs_loop(
                    start_url,
                    analyze_opts,
                    max_pages=crawl_params["max_pages"],
                    max_depth=crawl_params["max_depth"],
                    same_domain=crawl_params["same_domain"],
                    delay_sec=crawl_params["delay_sec"],
                    root_host=rh,
                    html_getter=html_getter,
                    checkpoint_db_path=crawl_params.get("checkpoint_db_path"),
                )
            finally:
                context.close()
        self._apply_crawl_results(start_url, cmap_out)
        return cmap_out

    def _crawl_with_edge_persistent_parallel(
        self,
        start_url: str,
        analyze_opts: dict,
        crawl_params: dict,
        fetch_kw: dict,
        mfa_block,
        *,
        num_tabs: int = 4,
    ) -> Optional[dict]:
        """
        Parallel BFS crawl using N browser tabs in the same Edge context.
        Shares cookies/session. Uses a thread-safe queue for URL distribution.
        MFA is handled only on the FIRST tab before workers start.
        """
        num_tabs = max(1, min(8, int(num_tabs or 1)))
        if num_tabs <= 1:
            return self._crawl_with_edge_persistent(start_url, analyze_opts, crawl_params, fetch_kw, mfa_block)

        user_data_dir = (fetch_kw.get("edge_user_data_dir") or "").strip()
        prof = (fetch_kw.get("edge_profile_name") or "Default").strip()
        show_window = bool(fetch_kw.get("edge_show_window", True))
        auto_close = bool(fetch_kw.get("edge_auto_close_before_profile", True))
        js_wait = float(fetch_kw.get("js_wait") or 2)

        if not user_data_dir or not os.path.isdir(user_data_dir):
            self.log("[ERROR] Crawl (Edge): User Data folder missing.", "danger")
            return None
        if sys.platform == "win32" and auto_close:
            _windows_kill_edge_processes(self.log)

        launch_kw = {
            "channel": "msedge",
            "headless": not show_window,
            "args": [f"--profile-directory={prof}"],
            "ignore_https_errors": not self.verify_tls,
            "locale": "en-US",
            "no_viewport": True,
            "ignore_default_args": ["--disable-sync", "--disable-extensions"],
        }

        root_host = urlparse(start_url).netloc.lower()
        same_domain = bool(crawl_params.get("same_domain", True))
        max_pages = int(crawl_params.get("max_pages") or 5000)
        max_depth = int(crawl_params.get("max_depth") or 2)
        delay_sec = float(crawl_params.get("delay_sec") or 0.35)

        nodes: dict[str, dict] = {}
        edges_out: list[dict] = []
        visited_order: list[str] = []
        visited_done: set[str] = set()
        enq: set[str] = set()
        queued_state: dict[str, tuple[str, Optional[str], int, str]] = {}

        ck_path = (crawl_params.get("checkpoint_db_path") or "").strip() or None
        ck_enabled = bool(ck_path)
        ck_last_flush = 0

        work_q: "queue.Queue[tuple[str, Optional[str], int]]" = queue.Queue()
        start_nu = normalize_site_url(start_url)
        work_q.put((start_url, None, 0))
        enq.add(start_nu)
        if ck_enabled and ck_path:
            queued_state[start_nu] = (start_url, None, 0, datetime.now().isoformat())

        lock = threading.Lock()

        def _ck_flush(*, final: bool = False) -> None:
            nonlocal ck_last_flush
            if not ck_enabled or not ck_path:
                return
            try:
                con = sqlite3.connect(ck_path)
                try:
                    con.execute("PRAGMA journal_mode=WAL;")
                    now = datetime.now().isoformat()
                    con.execute(
                        "INSERT OR REPLACE INTO crawl_meta(key, value) VALUES(?, ?)",
                        ("last_flush_at", now),
                    )
                    if final:
                        con.execute(
                            "INSERT OR REPLACE INTO crawl_meta(key, value) VALUES(?, ?)",
                            ("finished_at", now),
                        )
                    con.execute("DELETE FROM queued_urls")
                    with lock:
                        items = list(queued_state.items())
                    for nu0, (url0, parent0, depth0, queued_at0) in items:
                        con.execute(
                            "INSERT OR REPLACE INTO queued_urls(normalized_url, url, depth, parent_url, queued_at) "
                            "VALUES(?, ?, ?, ?, ?)",
                            (nu0, url0, int(depth0), parent0, queued_at0 or now),
                        )
                    con.commit()
                    ck_last_flush = len(visited_order)
                finally:
                    con.close()
            except Exception as ex:
                try:
                    self.log(f"[WARN] Checkpoint flush failed: {ex}", "warning")
                except Exception:
                    pass

        def _ck_mark_visited(nu0: str, url0: str, depth0: int, status: str) -> None:
            if not ck_enabled or not ck_path:
                return
            try:
                con = sqlite3.connect(ck_path)
                try:
                    con.execute("PRAGMA journal_mode=WAL;")
                    con.execute(
                        "INSERT OR REPLACE INTO visited_urls(normalized_url, url, depth, scraped_at, status) "
                        "VALUES(?, ?, ?, ?, ?)",
                        (nu0, url0, int(depth0), datetime.now().isoformat(), status),
                    )
                    con.commit()
                finally:
                    con.close()
            except Exception:
                pass

        def _push_child(parent_nu: str, child_url: str, link_text: str, depth: int) -> None:
            if not child_url:
                return
            if should_skip_action_crawl_link(child_url, link_text or ""):
                return
            if same_domain and urlparse(child_url).netloc.lower() != root_host:
                return
            cn = normalize_site_url(child_url)
            with lock:
                if cn in visited_done or cn in enq:
                    return
                if len(visited_order) >= max_pages:
                    return
                enq.add(cn)
                if ck_enabled:
                    queued_state[cn] = (child_url, parent_nu, int(depth), datetime.now().isoformat())
                edges_out.append(
                    {
                        "from_url": parent_nu,
                        "to_url": cn,
                        "link_text": (link_text or "")[:200],
                    }
                )
            work_q.put((child_url, parent_nu, depth))

        def _worker(page, worker_id: int) -> None:
            while not self.cancel_event.is_set():
                try:
                    url, parent_nu, depth = work_q.get(timeout=0.8)
                except Exception:
                    # If queue stays empty and we're not adding more, workers will naturally stop.
                    with lock:
                        if work_q.empty():
                            return
                    continue

                nu = normalize_site_url(url)
                with lock:
                    if ck_enabled:
                        queued_state.pop(nu, None)
                with lock:
                    if nu in visited_done:
                        work_q.task_done()
                        continue
                    if len(visited_order) >= max_pages:
                        work_q.task_done()
                        return

                if depth > max_depth:
                    with lock:
                        visited_done.add(nu)
                        visited_order.append(nu)
                    _ck_mark_visited(nu, url, depth, "skipped")
                    work_q.task_done()
                    continue
                if same_domain and urlparse(url).netloc.lower() != root_host:
                    with lock:
                        visited_done.add(nu)
                        visited_order.append(nu)
                    _ck_mark_visited(nu, url, depth, "skipped")
                    work_q.task_done()
                    continue

                try:
                    if self.cancel_event.is_set():
                        work_q.task_done()
                        return
                    time.sleep(max(0.0, delay_sec))
                    page.goto(url, wait_until="domcontentloaded", timeout=180000)
                    time.sleep(max(0.0, js_wait))
                    try:
                        page.wait_for_load_state("networkidle", timeout=25000)
                    except Exception:
                        pass
                    self._wait_for_spa_content(page, tag=f"crawl-edge-w{worker_id}", timeout_ms=12000)
                    html = self._safe_playwright_page_content(page, tag=f"crawl-edge-w{worker_id}")

                    st = self._check_page_validity(page, url)
                    if st == "rate_limited":
                        self.log(
                            f"[WARN] Rate limited (worker {worker_id}) — waiting 30s then retry once",
                            "warning",
                        )
                        time.sleep(30)
                        page.goto(url, wait_until="domcontentloaded", timeout=180000)
                        time.sleep(max(0.0, js_wait))
                        try:
                            page.wait_for_load_state("networkidle", timeout=25000)
                        except Exception:
                            pass
                        self._wait_for_spa_content(page, tag=f"crawl-edge-w{worker_id}-retry", timeout_ms=12000)
                        html = self._safe_playwright_page_content(page, tag=f"crawl-edge-w{worker_id}-retry")
                        st = self._check_page_validity(page, url)
                    if st == "login_redirect":
                        self.cancel_event.set()
                        self.log(
                            "[ERROR] Session expired — login redirect detected. Re-authenticate and restart crawl.",
                            "danger",
                        )
                        _ck_mark_visited(nu, url, depth, "error")
                        work_q.task_done()
                        return
                    if not html:
                        self.log(f"[CRAWL] No HTML (worker {worker_id}): {url}", "warning")
                        with lock:
                            visited_done.add(nu)
                            visited_order.append(nu)
                        _ck_mark_visited(nu, url, depth, "error")
                        work_q.task_done()
                        continue

                    res = self.analyze(url, html, analyze_opts)
                    title = self._page_title_hint(html, res)
                    ek = entity_bucket_key(url)

                    with lock:
                        nodes[nu] = {
                            "url": url,
                            "normalized_url": nu,
                            "parent": parent_nu,
                            "depth": depth,
                            "title": title,
                            "entity_key": ek,
                            "analysis": res,
                        }
                        visited_order.append(nu)
                        visited_done.add(nu)
                        self.progress(
                            5 + min(90, int(85 * len(visited_order) / max(1, max_pages))),
                            f"Crawl {len(visited_order)}/{max_pages} (parallel) depth {depth}",
                        )

                    if depth < max_depth:
                        for item in res.get("links", {}).get("internal", []):
                            child = (item.get("url") or "").strip()
                            if not child:
                                continue
                            _push_child(nu, child, str(item.get("text") or ""), depth + 1)

                    time.sleep(random.uniform(0.2, 0.6))
                    _ck_mark_visited(nu, url, depth, "ok")
                    if ck_enabled and (len(visited_order) - ck_last_flush) >= 25:
                        _ck_flush()
                except Exception as ex:
                    self.log(f"[WARN] Worker {worker_id} error: {ex}", "warning")
                    with lock:
                        visited_done.add(nu)
                        visited_order.append(nu)
                    _ck_mark_visited(nu, url, depth, "error")
                finally:
                    work_q.task_done()

        rh = root_host
        cmap_out: dict = {}

        with sync_playwright() as p:  # type: ignore[misc]
            context = p.chromium.launch_persistent_context(user_data_dir, **launch_kw)
            try:
                for _ in range(50):
                    if context.pages:
                        break
                    time.sleep(0.1)
                first_page = context.pages[0] if context.pages else context.new_page()

                # Checkpoint resume (load visited + queue) before workers start.
                if ck_enabled and ck_path:
                    try:
                        existed = os.path.isfile(ck_path)
                        self._init_checkpoint_db(ck_path)
                        if existed:
                            con = sqlite3.connect(ck_path)
                            try:
                                con.row_factory = sqlite3.Row
                                rows_v = con.execute("SELECT normalized_url, url, depth, status FROM visited_urls").fetchall()
                                with lock:
                                    for r in rows_v:
                                        visited_done.add(str(r["normalized_url"]))
                                        visited_order.append(str(r["normalized_url"]))
                                    rows_q = con.execute(
                                        "SELECT normalized_url, url, depth, parent_url, queued_at FROM queued_urls ORDER BY queued_at ASC"
                                    ).fetchall()
                                    # reset queue
                                    while not work_q.empty():
                                        try:
                                            work_q.get_nowait()
                                            work_q.task_done()
                                        except Exception:
                                            break
                                    enq.clear()
                                    queued_state.clear()
                                    for r in rows_q:
                                        nu0 = str(r["normalized_url"])
                                        url0 = str(r["url"])
                                        parent0 = str(r["parent_url"]) if r["parent_url"] else None
                                        depth0 = int(r["depth"] or 0)
                                        qa0 = str(r["queued_at"] or "")
                                        enq.add(nu0)
                                        queued_state[nu0] = (url0, parent0, depth0, qa0)
                                        work_q.put((url0, parent0, depth0))
                                    # ensure visited in enq too
                                    for nu0 in visited_done:
                                        enq.add(nu0)
                                self.log(f"[RESUME] Resuming from {len(visited_done)} visited pages", "info")
                            finally:
                                con.close()
                    except Exception as ex:
                        self.log(f"[WARN] Checkpoint init/resume failed (parallel): {ex}", "warning")

                # MFA only on first tab before starting worker threads.
                if mfa_block:
                    try:
                        first_page.goto(start_url, wait_until="domcontentloaded", timeout=180000)
                        self.log("[CRAWL] MFA: finish prompts, then Continue in the app.", "info")
                        mfa_block()
                        time.sleep(max(0.0, js_wait))
                        try:
                            first_page.wait_for_load_state("networkidle", timeout=25000)
                        except Exception:
                            pass
                        self._wait_for_spa_content(first_page, tag="crawl-edge-mfa", timeout_ms=12000)
                    except Exception:
                        pass

                pages = [first_page] + [context.new_page() for _ in range(max(0, num_tabs - 1))]
                threads: list[threading.Thread] = []
                for i, pg in enumerate(pages, start=1):
                    t = threading.Thread(target=_worker, args=(pg, i), daemon=True)
                    threads.append(t)
                    t.start()

                # Wait until queue is processed or user cancels.
                while any(t.is_alive() for t in threads):
                    if self.cancel_event.is_set():
                        break
                    time.sleep(0.25)
                    with lock:
                        if len(visited_order) >= max_pages:
                            break

                # best-effort join
                for t in threads:
                    t.join(timeout=1.0)
            finally:
                try:
                    context.close()
                except Exception:
                    pass
        _ck_flush(final=True)

        by_entity = defaultdict(list)
        for nu, nd in nodes.items():
            by_entity[nd["entity_key"]].append(nu)
        cmap_out = {
            "nodes": nodes,
            "edges": edges_out,
            "root": normalize_site_url(start_url),
            "visited_order": visited_order,
            "pages_by_entity": {k: list(v) for k, v in by_entity.items()},
            "stats": {
                "pages_visited": len(visited_order),
                "edges_recorded": len(edges_out),
                "max_pages_cap": max_pages,
                "max_depth_cap": max_depth,
                "max_depth_unlimited": max_depth >= 999000,
                "cancelled": self.cancel_event.is_set(),
                "parallel_tabs": num_tabs,
            },
        }
        self._apply_crawl_results(start_url, cmap_out)
        return cmap_out

    def _get_structure(self, soup):
        tags = defaultdict(int)
        for tag in soup.find_all(True):
            tags[tag.name] += 1
        headings = {}
        for h in ["h1","h2","h3","h4","h5","h6"]:
            hs = [t.get_text(strip=True) for t in soup.find_all(h)]
            if hs:
                headings[h] = hs
        return {
            "tag_counts": dict(sorted(tags.items(), key=lambda x: -x[1])),
            "headings": headings,
            "has_nav": bool(soup.find("nav")),
            "has_footer": bool(soup.find("footer")),
            "has_header": bool(soup.find("header")),
            "has_sidebar": bool(soup.find(["aside", "sidebar"])),
            "frameworks_detected": self._detect_frameworks(soup),
        }

    def _detect_frameworks(self, soup):
        detected = []
        html_str = str(soup)
        fw_map = {
            "React": ["react", "__REACT", "data-reactroot"],
            "Vue.js": ["vue", "__vue__", "v-bind", "v-model"],
            "Angular": ["ng-version", "angular", "ng-app"],
            "Bootstrap": ["bootstrap", "navbar-toggler"],
            "jQuery": ["jquery", "jQuery"],
            "Next.js": ["__NEXT_DATA__", "_next"],
            "Nuxt.js": ["__NUXT__"],
            "WordPress": ["wp-content", "wordpress"],
            "Shopify": ["shopify", "cdn.shopify"],
            "Drupal": ["drupal"],
            "Joomla": ["joomla"],
        }
        for fw, patterns in fw_map.items():
            if any(p.lower() in html_str.lower() for p in patterns):
                detected.append(fw)
        return detected

    def _get_links(self, soup, base, current_url):
        internal, external, resources = [], [], []
        seen = set()
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if not href or href.startswith(("#","javascript:","mailto:","tel:")):
                continue
            full = urljoin(current_url, href)
            if full in seen:
                continue
            seen.add(full)
            parsed = urlparse(full)
            item = {"text": a.get_text(strip=True)[:80], "url": full}
            if parsed.netloc == urlparse(current_url).netloc:
                internal.append(item)
            else:
                external.append(item)
        for tag, attr in [("link","href"),("script","src"),("img","src")]:
            for t in soup.find_all(tag, **{attr: True}):
                val = t[attr].strip()
                if val:
                    resources.append({"tag": tag, "url": urljoin(current_url, val)})
        return {"internal": internal, "external": external, "resources": resources}

    def _get_text(self, soup):
        # Remove boilerplate elements
        for tag in soup(["script", "style", "noscript", "iframe", "nav", "footer", "header", "aside"]):
            tag.decompose()

        # Try to find main content area first (priority order)
        content_selectors = [
            "main",
            "article",
            "[role='main']",
            ".main-content",
            ".content-wrapper",
            "#content",
            "#main",
            ".page-content",
        ]
        main_el = None
        for sel in content_selectors:
            main_el = soup.select_one(sel)
            if main_el:
                break

        target = main_el if main_el else soup

        text = target.get_text(separator="\n", strip=True)
        lines = [l.strip() for l in text.splitlines() if len(l.strip()) > 3]
        clean_text = "\n".join(lines)

        paras = [
            p.get_text(strip=True)
            for p in target.find_all("p")
            if len(p.get_text(strip=True)) > 20
        ]
        return {
            "full_text": clean_text[:50000],
            "paragraphs": paras,
            "word_count": len(clean_text.split()),
            "char_count": len(clean_text),
            "extracted_from": "main_content" if main_el else "full_body",
        }

    def _get_images(self, soup, base):
        imgs = []
        for img in soup.find_all("img"):
            src = img.get("src") or img.get("data-src") or img.get("data-lazy-src", "")
            if src:
                imgs.append({
                    "src": urljoin(base, src),
                    "alt": img.get("alt",""),
                    "width": img.get("width",""),
                    "height": img.get("height",""),
                })
        return imgs

    def _get_tables(self, soup):
        tables = []
        for i, tbl in enumerate(soup.find_all("table")):
            rows = []
            for tr in tbl.find_all("tr"):
                row = [td.get_text(strip=True) for td in tr.find_all(["td","th"])]
                if row:
                    rows.append(row)
            tables.append({"table_index": i, "rows": rows, "row_count": len(rows)})
        return tables

    def _get_forms(self, soup):
        forms = []
        for i, form in enumerate(soup.find_all("form")):
            fields = []
            for inp in form.find_all(["input","textarea","select","button"]):
                fields.append({
                    "tag": inp.name,
                    "type": inp.get("type",""),
                    "name": inp.get("name",""),
                    "id": inp.get("id",""),
                    "placeholder": inp.get("placeholder",""),
                })
            forms.append({
                "form_index": i,
                "action": form.get("action",""),
                "method": form.get("method","GET"),
                "fields": fields,
            })
        return forms

    def _get_meta(self, soup):
        meta = {}
        title = soup.find("title")
        if title:
            meta["title"] = title.get_text(strip=True)
        desc = soup.find("meta", attrs={"name": "description"})
        if desc:
            meta["description"] = desc.get("content","")
        kw = soup.find("meta", attrs={"name": "keywords"})
        if kw:
            meta["keywords"] = kw.get("content","")
        # OG tags
        og = {}
        for tag in soup.find_all("meta", property=re.compile("^og:")):
            og[tag.get("property","").replace("og:","")] = tag.get("content","")
        if og:
            meta["og"] = og
        # Twitter card
        tc = {}
        for tag in soup.find_all("meta", attrs={"name": re.compile("^twitter:")}):
            tc[tag.get("name","").replace("twitter:","")] = tag.get("content","")
        if tc:
            meta["twitter_card"] = tc
        # Canonical
        canon = soup.find("link", rel="canonical")
        if canon:
            meta["canonical"] = canon.get("href","")
        return meta

    def _get_emails(self, html):
        pattern = r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}'
        return list(set(re.findall(pattern, html)))

    def _get_phones(self, html):
        pattern = r'[\+]?[(]?[0-9]{1,4}[)]?[-\s\.]?[0-9]{1,4}[-\s\.]?[0-9]{2,6}[-\s\.]?[0-9]{0,6}'
        phones = re.findall(pattern, html)
        return list(set([p.strip() for p in phones if len(p.replace(" ","").replace("-","")) >= 7]))

    def _get_scripts(self, soup, base):
        scripts = []
        for s in soup.find_all("script"):
            src = s.get("src","")
            scripts.append({
                "src": urljoin(base, src) if src else "[inline]",
                "type": s.get("type","text/javascript"),
                "inline_length": len(s.get_text()) if not src else 0,
            })
        return scripts

    def _get_social(self, soup, html):
        social = {}
        platforms = {
            "facebook": r'facebook\.com/([A-Za-z0-9_.]+)',
            "twitter": r'twitter\.com/([A-Za-z0-9_]+)',
            "instagram": r'instagram\.com/([A-Za-z0-9_.]+)',
            "linkedin": r'linkedin\.com/(in|company)/([A-Za-z0-9_\-]+)',
            "youtube": r'youtube\.com/(channel|user|c)/([A-Za-z0-9_\-]+)',
            "tiktok": r'tiktok\.com/@([A-Za-z0-9_.]+)',
            "telegram": r't\.me/([A-Za-z0-9_]+)',
            "whatsapp": r'wa\.me/([0-9]+)',
        }
        for platform, pattern in platforms.items():
            matches = re.findall(pattern, html, re.IGNORECASE)
            if matches:
                social[platform] = list(set([m if isinstance(m,str) else "/".join(m) for m in matches]))
        return social

    # ────── Export ──────
    def export_json(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.results, f, ensure_ascii=False, indent=2)
        return path

    def export_csv(self, path):
        rows = []
        def flatten(obj, prefix=""):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    flatten(v, f"{prefix}{k}.")
            elif isinstance(obj, list):
                for i, v in enumerate(obj):
                    flatten(v, f"{prefix}{i}.")
            else:
                rows.append((prefix.rstrip("."), str(obj)))
        flatten(self.results)
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["Key", "Value"])
            w.writerows(rows)
        return path

    def export_excel(self, path):
        if not EXCEL_AVAILABLE:
            raise ImportError("openpyxl not installed")
        wb = openpyxl.Workbook()

        # Summary sheet
        ws = wb.active
        ws.title = "Summary"
        ws.append(["Field", "Value"])
        ws.append(["URL", self.results.get("url","")])
        ws.append(["Timestamp", self.results.get("timestamp","")])
        meta = self.results.get("meta",{})
        ws.append(["Title", meta.get("title","")])
        ws.append(["Description", meta.get("description","")])
        text = self.results.get("text",{})
        ws.append(["Word Count", text.get("word_count","")])
        ws.append(["Char Count", text.get("char_count","")])

        # Links sheet
        links = self.results.get("links",{})
        if links:
            wsl = wb.create_sheet("Links")
            wsl.append(["Type","Text","URL"])
            for item in links.get("internal",[]):
                wsl.append(["Internal", item.get("text",""), item.get("url","")])
            for item in links.get("external",[]):
                wsl.append(["External", item.get("text",""), item.get("url","")])

        # Images sheet
        imgs = self.results.get("images",[])
        if imgs:
            wsi = wb.create_sheet("Images")
            wsi.append(["Src","Alt","Width","Height"])
            for img in imgs:
                wsi.append([img.get("src",""), img.get("alt",""), img.get("width",""), img.get("height","")])

        # Tables sheet
        for i, tbl in enumerate(self.results.get("tables",[])):
            wst = wb.create_sheet(f"Table_{i+1}")
            for row in tbl.get("rows",[]):
                wst.append(row)

        # Emails & Phones
        if self.results.get("emails") or self.results.get("phones"):
            wsc = wb.create_sheet("Contacts")
            wsc.append(["Type","Value"])
            for e in self.results.get("emails",[]):
                wsc.append(["Email", e])
            for p in self.results.get("phones",[]):
                wsc.append(["Phone", p])

        # Social
        social = self.results.get("social",{})
        if social:
            wss = wb.create_sheet("Social")
            wss.append(["Platform","Handle"])
            for plat, handles in social.items():
                for h in handles:
                    wss.append([plat, h])

        wb.save(path)
        return path

    def _init_hierarchical_db(self, c) -> None:
        """Normalized hierarchy: scrape → entities → pages + extracted content tables + edges."""
        c.execute("PRAGMA foreign_keys = ON")
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS db_meta (
                key TEXT PRIMARY KEY,
                value TEXT
            );
            INSERT OR REPLACE INTO db_meta (key, value) VALUES ('schema_version', '3_normalized');

            CREATE TABLE IF NOT EXISTS scrapes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                root_url TEXT NOT NULL,
                started_at TEXT,
                crawl_mode INTEGER NOT NULL DEFAULT 0,
                host TEXT,
                stats_json TEXT
            );

            CREATE TABLE IF NOT EXISTS entities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scrape_id INTEGER NOT NULL REFERENCES scrapes(id) ON DELETE CASCADE,
                entity_key TEXT NOT NULL,
                sort_index INTEGER NOT NULL DEFAULT 0,
                UNIQUE (scrape_id, entity_key)
            );
            CREATE INDEX IF NOT EXISTS idx_entities_scrape ON entities(scrape_id);

            CREATE TABLE IF NOT EXISTS pages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entity_id INTEGER NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
                normalized_url TEXT NOT NULL,
                url TEXT NOT NULL,
                parent_normalized_url TEXT,
                depth INTEGER NOT NULL DEFAULT 0,
                title TEXT,
                UNIQUE (entity_id, normalized_url)
            );
            CREATE INDEX IF NOT EXISTS idx_pages_entity ON pages(entity_id);
            CREATE INDEX IF NOT EXISTS idx_pages_norm ON pages(normalized_url);

            CREATE TABLE IF NOT EXISTS crawl_edges (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scrape_id INTEGER NOT NULL REFERENCES scrapes(id) ON DELETE CASCADE,
                from_normalized_url TEXT,
                to_normalized_url TEXT,
                link_text TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_edges_scrape ON crawl_edges(scrape_id);

            CREATE TABLE IF NOT EXISTS page_headings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_id INTEGER NOT NULL REFERENCES pages(id) ON DELETE CASCADE,
                tag TEXT NOT NULL,
                text TEXT NOT NULL,
                position INTEGER NOT NULL DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_headings_page ON page_headings(page_id);

            CREATE TABLE IF NOT EXISTS page_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_id INTEGER NOT NULL REFERENCES pages(id) ON DELETE CASCADE,
                link_type TEXT NOT NULL,
                url TEXT NOT NULL,
                link_text TEXT,
                UNIQUE(page_id, url, link_type)
            );
            CREATE INDEX IF NOT EXISTS idx_links_page ON page_links(page_id);
            CREATE INDEX IF NOT EXISTS idx_links_url  ON page_links(url);

            CREATE TABLE IF NOT EXISTS page_images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_id INTEGER NOT NULL REFERENCES pages(id) ON DELETE CASCADE,
                src TEXT NOT NULL,
                alt TEXT,
                width TEXT,
                height TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_images_page ON page_images(page_id);

            CREATE TABLE IF NOT EXISTS page_forms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_id INTEGER NOT NULL REFERENCES pages(id) ON DELETE CASCADE,
                form_index INTEGER NOT NULL DEFAULT 0,
                action TEXT,
                method TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_forms_page ON page_forms(page_id);

            CREATE TABLE IF NOT EXISTS form_fields (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                form_id INTEGER NOT NULL REFERENCES page_forms(id) ON DELETE CASCADE,
                tag TEXT,
                field_type TEXT,
                name TEXT,
                field_id TEXT,
                placeholder TEXT
            );

            CREATE TABLE IF NOT EXISTS page_tables (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_id INTEGER NOT NULL REFERENCES pages(id) ON DELETE CASCADE,
                table_index INTEGER NOT NULL DEFAULT 0,
                row_count INTEGER NOT NULL DEFAULT 0,
                rows_json TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_tables_page ON page_tables(page_id);

            CREATE TABLE IF NOT EXISTS page_emails (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_id INTEGER NOT NULL REFERENCES pages(id) ON DELETE CASCADE,
                email TEXT NOT NULL,
                UNIQUE(page_id, email)
            );

            CREATE TABLE IF NOT EXISTS page_phones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_id INTEGER NOT NULL REFERENCES pages(id) ON DELETE CASCADE,
                phone TEXT NOT NULL,
                UNIQUE(page_id, phone)
            );

            CREATE TABLE IF NOT EXISTS page_text (
                page_id INTEGER PRIMARY KEY REFERENCES pages(id) ON DELETE CASCADE,
                full_text TEXT,
                word_count INTEGER,
                char_count INTEGER,
                extracted_from TEXT DEFAULT 'full_body'
            );

            CREATE TABLE IF NOT EXISTS page_meta (
                page_id INTEGER PRIMARY KEY REFERENCES pages(id) ON DELETE CASCADE,
                meta_title TEXT,
                meta_description TEXT,
                meta_keywords TEXT,
                canonical TEXT,
                og_json TEXT,
                frameworks_json TEXT
            );

            CREATE TABLE IF NOT EXISTS page_scripts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_id INTEGER NOT NULL REFERENCES pages(id) ON DELETE CASCADE,
                src TEXT,
                script_type TEXT,
                inline_length INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS page_social (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_id INTEGER NOT NULL REFERENCES pages(id) ON DELETE CASCADE,
                platform TEXT NOT NULL,
                handle TEXT NOT NULL,
                UNIQUE(page_id, platform, handle)
            );

            CREATE TABLE IF NOT EXISTS page_download_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_id INTEGER NOT NULL REFERENCES pages(id) ON DELETE CASCADE,
                url TEXT NOT NULL,
                link_text TEXT
            );

            CREATE TABLE IF NOT EXISTS page_json_ld (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_id INTEGER NOT NULL REFERENCES pages(id) ON DELETE CASCADE,
                block_index INTEGER NOT NULL DEFAULT 0,
                body TEXT NOT NULL
            );

            CREATE VIEW IF NOT EXISTS v_page_summary AS
            SELECT
                s.id AS scrape_id,
                s.root_url,
                e.entity_key,
                p.id AS page_id,
                p.normalized_url,
                p.url,
                p.depth,
                p.title,
                pt.word_count,
                pt.char_count,
                pm.meta_title,
                pm.meta_description,
                pm.frameworks_json
            FROM pages p
            JOIN entities e ON p.entity_id = e.id
            JOIN scrapes s ON e.scrape_id = s.id
            LEFT JOIN page_text pt ON pt.page_id = p.id
            LEFT JOIN page_meta pm ON pm.page_id = p.id;
            """
        )

    def export_sqlite(self, path):
        """
        Hierarchical SQLite: each scrape has many entities (entity_key = path bucket / “company” group),
        each entity has many pages; normalized tables store extracted content. Crawl edges stored for graph.
        """
        conn = sqlite3.connect(path)
        c = conn.cursor()
        self._init_hierarchical_db(c)

        r = self.results
        if not r:
            conn.commit()
            conn.close()
            return path

        root = (r.get("url") or "").strip()
        host = ""
        try:
            host = urlparse(root).netloc.lower()
        except Exception:
            pass
        crawl = bool(r.get("crawl_mode"))
        stats_blob = json.dumps(
            r.get("crawl_stats") or r.get("crawl_aggregate") or {},
            ensure_ascii=False,
        )

        c.execute(
            "INSERT INTO scrapes (root_url, started_at, crawl_mode, host, stats_json) VALUES (?,?,?,?,?)",
            (
                root,
                r.get("timestamp") or "",
                1 if crawl else 0,
                host,
                stats_blob,
            ),
        )
        scrape_id = c.lastrowid

        entity_ids: dict[str, int] = {}

        def ensure_entity(ek: str, sort_idx: int) -> int:
            ek = (ek or "default").strip() or "default"
            if ek in entity_ids:
                return entity_ids[ek]
            c.execute(
                "INSERT INTO entities (scrape_id, entity_key, sort_index) VALUES (?,?,?)",
                (scrape_id, ek, sort_idx),
            )
            eid = c.lastrowid
            entity_ids[ek] = eid
            return eid

        def _insert_page_and_content(
            *,
            eid: int,
            nu: str,
            url: str,
            parent_nu: Optional[str],
            depth: int,
            title: str,
            analysis: dict,
        ) -> None:
            # Page row first → page_id
            c.execute(
                "INSERT OR IGNORE INTO pages(entity_id, normalized_url, url, parent_normalized_url, depth, title) "
                "VALUES(?,?,?,?,?,?)",
                (eid, nu, url, parent_nu, int(depth), (title or "")[:500]),
            )
            c.execute(
                "UPDATE pages SET url=?, parent_normalized_url=?, depth=?, title=? "
                "WHERE entity_id=? AND normalized_url=?",
                (url, parent_nu, int(depth), (title or "")[:500], eid, nu),
            )
            c.execute("SELECT id FROM pages WHERE entity_id=? AND normalized_url=?", (eid, nu))
            row = c.fetchone()
            if not row:
                return
            page_id = int(row[0])

            # Headings
            headings = (analysis.get("structure") or {}).get("headings") or {}
            if isinstance(headings, dict):
                for tag, items in headings.items():
                    if not items:
                        continue
                    for pos, txt in enumerate(items):
                        t = str(txt or "").strip()
                        if not t:
                            continue
                        c.execute(
                            "INSERT INTO page_headings(page_id, tag, text, position) VALUES(?,?,?,?)",
                            (page_id, str(tag), t[:2000], int(pos)),
                        )

            # Links
            links = analysis.get("links") or {}
            for lt in ("internal", "external"):
                for item in (links.get(lt) or []):
                    u = str((item or {}).get("url") or "").strip()
                    if not u:
                        continue
                    c.execute(
                        "INSERT OR IGNORE INTO page_links(page_id, link_type, url, link_text) VALUES(?,?,?,?)",
                        (page_id, lt, u[:4000], str((item or {}).get("text") or "")[:800]),
                    )
            for item in (links.get("resources") or []):
                u = str((item or {}).get("url") or "").strip()
                if not u:
                    continue
                c.execute(
                    "INSERT OR IGNORE INTO page_links(page_id, link_type, url, link_text) VALUES(?,?,?,?)",
                    (page_id, "resource", u[:4000], str((item or {}).get("tag") or "")[:200]),
                )

            # Images
            for img in (analysis.get("images") or []):
                src = str((img or {}).get("src") or "").strip()
                if not src:
                    continue
                c.execute(
                    "INSERT INTO page_images(page_id, src, alt, width, height) VALUES(?,?,?,?,?)",
                    (
                        page_id,
                        src[:4000],
                        str((img or {}).get("alt") or "")[:2000],
                        str((img or {}).get("width") or "")[:50],
                        str((img or {}).get("height") or "")[:50],
                    ),
                )

            # Forms + fields
            for f in (analysis.get("forms") or []):
                c.execute(
                    "INSERT INTO page_forms(page_id, form_index, action, method) VALUES(?,?,?,?)",
                    (
                        page_id,
                        int((f or {}).get("form_index") or 0),
                        str((f or {}).get("action") or "")[:2000] or None,
                        str((f or {}).get("method") or "")[:50] or None,
                    ),
                )
                form_id = int(c.lastrowid or 0)
                for fld in ((f or {}).get("fields") or []):
                    c.execute(
                        "INSERT INTO form_fields(form_id, tag, field_type, name, field_id, placeholder) "
                        "VALUES(?,?,?,?,?,?)",
                        (
                            form_id,
                            str((fld or {}).get("tag") or "")[:30] or None,
                            str((fld or {}).get("type") or "")[:80] or None,
                            str((fld or {}).get("name") or "")[:200] or None,
                            str((fld or {}).get("id") or "")[:200] or None,
                            str((fld or {}).get("placeholder") or "")[:500] or None,
                        ),
                    )

            # Tables
            for t in (analysis.get("tables") or []):
                rows = (t or {}).get("rows") or []
                try:
                    rows_json = json.dumps(rows, ensure_ascii=False)
                except Exception:
                    rows_json = "[]"
                c.execute(
                    "INSERT INTO page_tables(page_id, table_index, row_count, rows_json) VALUES(?,?,?,?)",
                    (
                        page_id,
                        int((t or {}).get("table_index") or 0),
                        int((t or {}).get("row_count") or len(rows) or 0),
                        rows_json,
                    ),
                )

            # Emails / phones
            for e in (analysis.get("emails") or []):
                em = str(e or "").strip()
                if em:
                    c.execute(
                        "INSERT OR IGNORE INTO page_emails(page_id, email) VALUES(?,?)",
                        (page_id, em[:320]),
                    )
            for ph in (analysis.get("phones") or []):
                pv = str(ph or "").strip()
                if pv:
                    c.execute(
                        "INSERT OR IGNORE INTO page_phones(page_id, phone) VALUES(?,?)",
                        (page_id, pv[:120]),
                    )

            # Text
            td = analysis.get("text") or {}
            full_text = str(td.get("full_text") or "")
            wc = td.get("word_count")
            cc = td.get("char_count")
            try:
                wc = int(wc) if wc is not None else None
            except Exception:
                wc = None
            try:
                cc = int(cc) if cc is not None else None
            except Exception:
                cc = None
            extracted_from = str(td.get("extracted_from") or "full_body")[:40]
            c.execute(
                "INSERT OR REPLACE INTO page_text(page_id, full_text, word_count, char_count, extracted_from) "
                "VALUES(?,?,?,?,?)",
                (page_id, full_text, wc, cc, extracted_from),
            )

            # Meta
            md = analysis.get("meta") or {}
            og = md.get("og") or {}
            frameworks = (analysis.get("structure") or {}).get("frameworks_detected") or []
            try:
                og_json = json.dumps(og, ensure_ascii=False)
            except Exception:
                og_json = "{}"
            try:
                fw_json = json.dumps(frameworks, ensure_ascii=False)
            except Exception:
                fw_json = "[]"
            c.execute(
                "INSERT OR REPLACE INTO page_meta(page_id, meta_title, meta_description, meta_keywords, canonical, og_json, frameworks_json) "
                "VALUES(?,?,?,?,?,?,?)",
                (
                    page_id,
                    str(md.get("title") or "")[:2000] or None,
                    str(md.get("description") or "")[:4000] or None,
                    str(md.get("keywords") or "")[:2000] or None,
                    str(md.get("canonical") or "")[:4000] or None,
                    og_json,
                    fw_json,
                ),
            )

            # Scripts
            for sc in (analysis.get("scripts") or []):
                c.execute(
                    "INSERT INTO page_scripts(page_id, src, script_type, inline_length) VALUES(?,?,?,?)",
                    (
                        page_id,
                        str((sc or {}).get("src") or "")[:4000] or None,
                        str((sc or {}).get("type") or "")[:120] or None,
                        int((sc or {}).get("inline_length") or 0),
                    ),
                )

            # Social
            soc = analysis.get("social") or {}
            if isinstance(soc, dict):
                for plat, handles in soc.items():
                    for h in (handles or []):
                        hv = str(h or "").strip()
                        if not hv:
                            continue
                        c.execute(
                            "INSERT OR IGNORE INTO page_social(page_id, platform, handle) VALUES(?,?,?)",
                            (page_id, str(plat or "")[:60], hv[:300]),
                        )

            # Download links
            for dl in (analysis.get("download_links") or []):
                u = str((dl or {}).get("url") or "").strip()
                if not u:
                    continue
                c.execute(
                    "INSERT INTO page_download_links(page_id, url, link_text) VALUES(?,?,?)",
                    (page_id, u[:4000], str((dl or {}).get("text") or "")[:800] or None),
                )

            # JSON-LD
            for j, block in enumerate(analysis.get("json_ld") or []):
                body = str(block or "").strip()
                if not body:
                    continue
                c.execute(
                    "INSERT INTO page_json_ld(page_id, block_index, body) VALUES(?,?,?)",
                    (page_id, int(j), body),
                )

        if crawl:
            cmap = r.get("crawl_map") or {}
            nodes = cmap.get("nodes") or {}
            pbe = r.get("pages_by_entity") or cmap.get("pages_by_entity") or {}
            visited = list(cmap.get("visited_order") or [])

            for idx, ek in enumerate(sorted(pbe.keys())):
                ensure_entity(str(ek), idx)

            for nu in visited:
                nd = nodes.get(nu) or {}
                ek = (nd.get("entity_key") or "").strip() or entity_bucket_key(nd.get("url") or nu)
                if ek not in entity_ids:
                    ensure_entity(ek, len(entity_ids))
                eid = entity_ids[ek]
                analysis = nd.get("analysis") or {}
                par = nd.get("parent")
                parent_nu = str(par) if par is not None else None
                _insert_page_and_content(
                    eid=eid,
                    nu=str(nu),
                    url=(nd.get("url") or nu or "").strip(),
                    parent_nu=parent_nu,
                    depth=int(nd.get("depth") or 0),
                    title=(nd.get("title") or "")[:500],
                    analysis=analysis if isinstance(analysis, dict) else {},
                )

            for edge in cmap.get("edges") or []:
                c.execute(
                    """
                    INSERT INTO crawl_edges (scrape_id, from_normalized_url, to_normalized_url, link_text)
                    VALUES (?,?,?,?)
                    """,
                    (
                        scrape_id,
                        str(edge.get("from_url") or ""),
                        str(edge.get("to_url") or ""),
                        (edge.get("link_text") or "")[:500],
                    ),
                )
        else:
            ek = entity_bucket_key(root)
            ensure_entity(ek, 0)
            eid = entity_ids[ek]
            nu = normalize_site_url(root)
            analysis = {
                k: v
                for k, v in r.items()
                if k
                not in (
                    "crawl_map",
                    "crawl_stats",
                    "pages_by_entity",
                    "pages_index",
                    "per_page_structures",
                    "crawl_aggregate",
                )
            }
            _insert_page_and_content(
                eid=eid,
                nu=nu,
                url=root,
                parent_nu=None,
                depth=0,
                title=(r.get("meta") or {}).get("title") or "",
                analysis=analysis if isinstance(analysis, dict) else {},
            )

        conn.commit()
        conn.close()
        return path


# ─────────────────────────── Main GUI ─────────────────────────────────
class WebScraperApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Universal Web Scraper")
        self.geometry("1560x920")
        self.minsize(1180, 760)
        self.configure(bg=COLORS["bg_dark"])
        try:
            self.state("zoomed")
        except tk.TclError:
            pass
        self.engine = ScraperEngine(
            log_callback=self._log,
            progress_callback=self._set_progress,
        )
        self.scrape_thread = None
        self.archive_thread = None
        self.archive_cancel = threading.Event()
        self.log_queue = queue.Queue()
        self.edge_profile_var = tk.StringVar(value="Default")
        self.distribution_target = _read_distribution_target()
        self._url_history: list[str] = self._load_url_history()
        self._build_ui()
        self.after(120, self._show_distribution_startup_dialog)
        self._poll_log()

    def _refresh_header_distribution_badge(self) -> None:
        if hasattr(self, "_header_dist_label"):
            self._header_dist_label.config(text=_scraper_dist_badge())

    def _load_url_history(self) -> list[str]:
        p = _url_history_file_path()
        try:
            if os.path.isfile(p):
                with open(p, encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    out = []
                    for x in data:
                        s = str(x or "").strip()
                        if s and s.lower().startswith(("http://", "https://")):
                            out.append(s)
                    # de-dup keep order
                    seen = set()
                    dedup = []
                    for u in out:
                        if u in seen:
                            continue
                        seen.add(u)
                        dedup.append(u)
                    return dedup[:100]
        except Exception:
            pass
        return []

    def _save_url_history(self) -> None:
        try:
            with open(_url_history_file_path(), "w", encoding="utf-8") as f:
                json.dump(self._url_history[:100], f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _remember_url(self, url: str) -> None:
        u = (url or "").strip()
        if not u.lower().startswith(("http://", "https://")):
            return
        # put newest first
        try:
            self._url_history = [x for x in self._url_history if x != u]
        except Exception:
            self._url_history = []
        self._url_history.insert(0, u)
        self._url_history = self._url_history[:100]
        self._save_url_history()
        try:
            if hasattr(self, "url_combo"):
                self.url_combo["values"] = self._url_history
        except Exception:
            pass

    def _update_checkpoint_status(self) -> None:
        try:
            if not hasattr(self, "checkpoint_status_label"):
                return
            if not hasattr(self, "crawl_resume_var"):
                return
            url = str(getattr(self, "url_var", tk.StringVar()).get() or "").strip()
            if not url or not url.lower().startswith(("http://", "https://")):
                self.checkpoint_status_label.config(text="No checkpoint found")
                return
            ck = self.engine._checkpoint_db_path_for_url(url)
            if not bool(self.crawl_resume_var.get()):
                self.checkpoint_status_label.config(text="Resume disabled")
                return
            if os.path.isfile(ck):
                self.checkpoint_status_label.config(text=f"Checkpoint found: {ck}")
            else:
                self.checkpoint_status_label.config(text=f"No checkpoint found (will create): {ck}")
        except Exception:
            pass

    def _show_distribution_startup_dialog(self) -> None:
        """First screen: user picks ZainTech or General; choice is saved to distribution_target.txt."""
        saved = _read_distribution_target()
        if saved not in ("zaintech", "general"):
            saved = "general"
        win = tk.Toplevel(self)
        win.title("Distribution — choose mode")
        win.configure(bg=COLORS["bg_panel"])
        win.transient(self)
        win.grab_set()
        win.resizable(False, False)

        tk.Label(
            win,
            text="Universal Web Scraper",
            font=("Segoe UI Semibold", 13),
            fg=COLORS["accent"],
            bg=COLORS["bg_panel"],
        ).pack(padx=20, pady=(18, 6))
        tk.Label(
            win,
            text="Choose distribution mode",
            font=("Segoe UI", 10),
            fg=COLORS["text_dim"],
            bg=COLORS["bg_panel"],
        ).pack(padx=20, pady=(0, 12))

        choice_var = tk.StringVar(value=saved)
        rf = tk.Frame(win, bg=COLORS["bg_panel"])
        rf.pack(fill="x", padx=22, pady=(0, 8))

        tk.Radiobutton(
            rf,
            text="ZainTech — Edge + Duo, simplified UI, Edge user profile",
            variable=choice_var,
            value="zaintech",
            font=("Segoe UI", 10),
            fg=COLORS["text"],
            bg=COLORS["bg_panel"],
            selectcolor=COLORS["bg_card"],
            activebackground=COLORS["bg_panel"],
            activeforeground=COLORS["accent"],
            anchor="w",
            wraplength=520,
            justify="left",
            highlightthickness=0,
        ).pack(fill="x", pady=4)

        tk.Radiobutton(
            rf,
            text="General — full options, any browser, any MFA",
            variable=choice_var,
            value="general",
            font=("Segoe UI", 10),
            fg=COLORS["text"],
            bg=COLORS["bg_panel"],
            selectcolor=COLORS["bg_card"],
            activebackground=COLORS["bg_panel"],
            activeforeground=COLORS["accent"],
            anchor="w",
            wraplength=520,
            justify="left",
            highlightthickness=0,
        ).pack(fill="x", pady=4)

        detail = tk.Label(
            win,
            text="",
            font=("Segoe UI", 9),
            fg=COLORS["text_dim"],
            bg=COLORS["bg_panel"],
            justify="left",
            wraplength=520,
        )
        detail.pack(padx=22, pady=(4, 12))

        def _update_detail(*_a):
            if choice_var.get() == "zaintech":
                detail.config(
                    text=(
                        "ZainTech: Playwright and Microsoft Edge only, Edge profile and Duo. "
                        "Extraction toggles are hidden (full harvest on). Deep crawl is available."
                    )
                )
            else:
                detail.config(
                    text=(
                        "General: choose browser, extraction options, multi-page crawl, "
                        "and optional extra wait after MFA."
                    )
                )

        choice_var.trace("w", lambda *_a: _update_detail())
        _update_detail()

        def _confirm():
            picked = (choice_var.get() or "general").strip().lower()
            if picked not in ("zaintech", "general"):
                picked = "general"
            _write_distribution_target(picked)
            self.distribution_target = picked
            win.destroy()

        def _cancel_to_general():
            _write_distribution_target("general")
            self.distribution_target = "general"
            win.destroy()

        bf = tk.Frame(win, bg=COLORS["bg_panel"])
        bf.pack(pady=(0, 18))
        tk.Button(
            bf,
            text="Continue",
            command=_confirm,
            font=("Segoe UI", 10, "bold"),
            fg=COLORS["bg_dark"],
            bg=COLORS["accent"],
            relief="flat",
            cursor="hand2",
            padx=20,
            pady=8,
        ).pack()

        win.protocol("WM_DELETE_WINDOW", _cancel_to_general)
        win.update_idletasks()
        win.update()
        ww = max(win.winfo_reqwidth(), 520)
        wh = max(win.winfo_reqheight(), 200)
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        win.geometry(f"{ww}x{wh}+{max(0, (sw - ww) // 2)}+{max(0, (sh - wh) // 2)}")
        self.wait_window(win)

        self._refresh_header_distribution_badge()
        self._apply_distribution_ui_mode()
        self._schedule_post_startup_dependency_audit()

    def _schedule_post_startup_dependency_audit(self) -> None:
        if os.environ.get("SCRAPER_SKIP_PREFLIGHT", "").strip().lower() in ("1", "true", "yes"):
            return
        self.after(200, self._start_background_dependency_audit)

    def _start_background_dependency_audit(self) -> None:
        try:
            self.status_label.config(
                text="Checking requirements in background…",
                fg=COLORS["accent2"],
            )
        except tk.TclError:
            pass

        def work():
            from deps_setup import audit_dependency_rows

            rows = audit_dependency_rows()
            self.after(0, lambda r=rows: self._on_dependency_audit_complete(r))

        threading.Thread(target=work, daemon=True).start()

    def _on_dependency_audit_complete(self, rows) -> None:
        from deps_setup import core_dependencies_satisfied, missing_rows, show_dependency_report_dialog

        miss = missing_rows(rows)
        if not miss:
            self.status_label.config(text="Ready — requirements OK ✓", fg=COLORS["success"])
            self._log("Requirements check (background): no missing items.", "success")
            return
        if not core_dependencies_satisfied(rows):
            self.status_label.config(
                text="⚠ Missing core requirements — see report window",
                fg=COLORS["danger"],
            )
            self._log(
                "Requirements check (background): core requirements missing. A report window will open with download links.",
                "danger",
            )
        else:
            self.status_label.config(
                text="⚠ Some optional items are missing — see report",
                fg=COLORS["warning"],
            )
            self._log(
                "Requirements check (background): optional items missing (e.g., lxml or Playwright Chromium).",
                "warning",
            )
        show_dependency_report_dialog(self, rows)

    def _open_dependency_tools(self) -> None:
        from deps_setup import DependencyManagerWindow

        DependencyManagerWindow(self)

    def _apply_distribution_ui_mode(self) -> None:
        """Hide or relabel controls for ZainTech vs General (reads self.distribution_target)."""
        zt = self.distribution_target == "zaintech"
        if zt:
            self._opts_container.pack_forget()
            self._render_browser_container.pack_forget()
            self._general_mfa_extra_frame.pack_forget()
            self._cdp_block.pack_forget()
            self.js_mode.set(True)
            for lbl, key in PLAYWRIGHT_BROWSER_OPTIONS:
                if key == "msedge":
                    self.browser_display_var.set(lbl)
                    break
            self.internal_edge_var.set(True)
            self._internal_edge_cb.config(state="disabled")
            self._internal_edge_cb.config(
                text="ZainTech — Edge profile + Duo (required)",
            )
            self._internal_mfa_hint.config(
                text="ZainTech: Microsoft Edge with your profile and Duo only. No other browser options.",
            )
            self._edge_show_cb.config(text="Show Edge window (Duo prompts)")
            self._edge_mfa_cb.config(
                text="Wait for Duo — click Continue when the page is ready",
            )
            if hasattr(self, "_browser_hint_lbl"):
                self._browser_hint_lbl.config(
                    text="ZainTech: browser is fixed to Microsoft Edge (system).",
                )
        else:
            self._internal_edge_cb.config(state="normal")
            self._internal_edge_cb.config(
                text="Internal site — use my Edge profile (MFA / SSO)",
            )
            self._internal_mfa_hint.config(
                text="Uses your Edge cookies / SSO. Choose browser above for JS mode; "
                "Internal/MFA launches Edge with the profile you pick on Start.",
            )
            self._edge_show_cb.config(text="Show Edge window (any MFA / SSO prompts)")
            self._edge_mfa_cb.config(
                text="Pause for MFA — click Continue when the real page is visible (recommended)",
            )

    # ── Build UI ──
    def _build_ui(self):
        self._build_header()
        self._build_footer()
        main = tk.Frame(self, bg=COLORS["bg_dark"])
        main.pack(fill="both", expand=True, padx=14, pady=(0, 0))
        main.columnconfigure(0, minsize=400)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)
        self._build_sidebar(main)
        self._build_content(main)

    def _build_header(self):
        hdr = tk.Frame(self, bg=COLORS["bg_panel"], height=54)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="🕷  Universal Web Scraper",
                 font=("Segoe UI Semibold", 15), fg=COLORS["accent"],
                 bg=COLORS["bg_panel"]).pack(side="left", padx=20, pady=12)
        tk.Frame(hdr, bg=COLORS["bg_panel"]).pack(side="left", fill="x", expand=True)
        tk.Button(
            hdr,
            text="📦 Requirements",
            font=("Segoe UI", 9),
            fg=COLORS["text"],
            bg=COLORS["bg_card"],
            activebackground=COLORS["bg_dark"],
            activeforeground=COLORS["accent"],
            relief="flat",
            cursor="hand2",
            command=self._open_dependency_tools,
        ).pack(side="right", padx=(0, 6), pady=10)
        self._header_dist_label = tk.Label(
            hdr,
            text=_scraper_dist_badge(),
            font=("Segoe UI", 9),
            fg=COLORS["accent2"],
            bg=COLORS["bg_panel"],
            anchor="e",
        )
        self._header_dist_label.pack(side="right", padx=20, pady=12)

    def _show_credits_contact_window(self):
        win = tk.Toplevel(self)
        win.title("Credits — contact")
        win.configure(bg=COLORS["bg_panel"])
        win.resizable(False, False)
        win.transient(self)
        tk.Label(
            win,
            text=CREDITS_CONTACT_EMAIL,
            font=("Segoe UI", 11),
            fg=COLORS["text"],
            bg=COLORS["bg_panel"],
        ).pack(padx=24, pady=(18, 10))
        tk.Label(
            win,
            text=CREDITS_CONTACT_PHONE,
            font=("Segoe UI", 11),
            fg=COLORS["text"],
            bg=COLORS["bg_panel"],
        ).pack(padx=24, pady=(0, 18))
        win.update_idletasks()
        win.update()
        ww = max(win.winfo_width(), win.winfo_reqwidth(), 320)
        wh = max(win.winfo_height(), win.winfo_reqheight(), 90)
        sw = win.winfo_screenwidth()
        sh = win.winfo_screenheight()
        x = max(0, (sw - ww) // 2)
        y = max(0, (sh - wh) // 2)
        win.geometry(f"{ww}x{wh}+{x}+{y}")

    def _prompt_profile_choice_if_many(
        self, rows: list[tuple[str, str]]
    ) -> Optional[str]:
        """If multiple profiles, show modal picker. Returns folder name, or None if cancelled."""
        if not rows:
            return "Default"
        if len(rows) == 1:
            return rows[0][0]
        dlg = tk.Toplevel(self)
        dlg.title("Choose profile")
        dlg.configure(bg=COLORS["bg_panel"])
        dlg.transient(self)
        dlg.grab_set()
        dlg.resizable(False, False)
        tk.Label(
            dlg,
            text="More than one profile — pick one:",
            font=("Segoe UI", 10),
            bg=COLORS["bg_panel"],
            fg=COLORS["text"],
            justify="center",
        ).pack(padx=20, pady=(16, 10))
        var = tk.StringVar(value=rows[0][0])
        for folder, disp in rows:
            label = f"{disp}  ({folder})" if disp and disp != folder else folder
            tk.Radiobutton(
                dlg,
                text=label,
                variable=var,
                value=folder,
                font=("Segoe UI", 9),
                bg=COLORS["bg_panel"],
                fg=COLORS["text"],
                selectcolor=COLORS["bg_card"],
                activebackground=COLORS["bg_panel"],
                anchor="w",
                relief="flat",
            ).pack(anchor="w", padx=24, pady=2)
        picked: list[Optional[str]] = [None]
        bf = tk.Frame(dlg, bg=COLORS["bg_panel"])
        bf.pack(pady=14)

        def _ok():
            picked[0] = var.get()
            dlg.destroy()

        def _cancel():
            dlg.destroy()

        tk.Button(
            bf,
            text="OK",
            command=_ok,
            font=("Segoe UI", 9, "bold"),
            fg=COLORS["bg_dark"],
            bg=COLORS["accent"],
            relief="flat",
            cursor="hand2",
            padx=16,
            pady=4,
        ).pack(side="left", padx=6)
        tk.Button(
            bf,
            text="Cancel",
            command=_cancel,
            font=("Segoe UI", 9),
            fg=COLORS["text"],
            bg=COLORS["bg_card"],
            relief="flat",
            cursor="hand2",
            padx=12,
            pady=4,
        ).pack(side="left", padx=6)
        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        dlg.update_idletasks()
        dlg.update()
        ww = max(dlg.winfo_width(), 380)
        wh = max(dlg.winfo_height(), 120)
        sw = dlg.winfo_screenwidth()
        sh = dlg.winfo_screenheight()
        dlg.geometry(f"{ww}x{wh}+{max(0, (sw - ww) // 2)}+{max(0, (sh - wh) // 2)}")
        dlg.wait_window()
        return picked[0]

    def _build_footer(self):
        foot = tk.Frame(self, bg=COLORS["bg_panel"], highlightthickness=1, highlightbackground=COLORS["border"])
        foot.pack(side="bottom", fill="x", padx=14, pady=(0, 12))
        inner = tk.Frame(foot, bg=COLORS["bg_panel"])
        inner.pack(fill="x", padx=14, pady=10)
        cred = tk.Label(
            inner,
            text="Credits: Mohamed Mostafa",
            font=("Segoe UI", 10, "underline"),
            fg="#7dd3fc",
            bg=COLORS["bg_panel"],
            cursor="hand2",
        )
        cred.pack(anchor="w")
        cred.bind("<Button-1>", lambda _e: self._show_credits_contact_window())

    def _build_sidebar(self, parent):
        outer = tk.Frame(parent, bg=COLORS["bg_panel"])
        outer.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        outer.rowconfigure(0, weight=1)
        outer.columnconfigure(0, weight=1)

        canvas = tk.Canvas(outer, bg=COLORS["bg_panel"], highlightthickness=0, bd=0)
        vscroll = tk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vscroll.set)

        side = tk.Frame(canvas, bg=COLORS["bg_panel"])
        _win = canvas.create_window((0, 0), window=side, anchor="nw")

        def _canvas_width(event):
            canvas.itemconfig(_win, width=max(event.width, 360))

        def _side_scroll(_event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        canvas.bind("<Configure>", _canvas_width)
        side.bind("<Configure>", _side_scroll)

        canvas.grid(row=0, column=0, sticky="nsew")
        vscroll.grid(row=0, column=1, sticky="ns")

        def _wheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind("<Enter>", lambda _e: canvas.bind_all("<MouseWheel>", _wheel))
        canvas.bind("<Leave>", lambda _e: canvas.unbind_all("<MouseWheel>"))

        # URL input
        self._card(side, "🌐  Target URL")
        self.url_var = tk.StringVar()
        url_frame = tk.Frame(side, bg=COLORS["bg_panel"])
        url_frame.pack(fill="x", padx=12, pady=(0,10))
        self.url_combo = ttk.Combobox(
            url_frame,
            textvariable=self.url_var,
            values=self._url_history,
            font=FONT_MONO,
        )
        self.url_combo.pack(fill="x", ipady=6, padx=2)
        if self._url_history:
            self.url_combo.set(self._url_history[0])
        else:
            self.url_combo.set("https://example.com")
        try:
            self.url_var.trace("w", lambda *_a: self._update_checkpoint_status())
        except Exception:
            pass
        self._sep(side)

        self._crawl_outer = tk.Frame(side, bg=COLORS["bg_panel"])
        self._crawl_outer.pack(fill="x")
        self._crawl_container = tk.Frame(self._crawl_outer, bg=COLORS["bg_panel"])
        self._crawl_container.pack(fill="x")
        self._card(self._crawl_container, "🗺  Deep scan — Site crawl")
        self.crawl_enable_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            self._crawl_container,
            text="Deep scan: follow internal links, collect every page (BFS)",
            variable=self.crawl_enable_var,
            font=("Segoe UI", 9),
            fg=COLORS["text"],
            bg=COLORS["bg_panel"],
            selectcolor=COLORS["bg_card"],
            activebackground=COLORS["bg_panel"],
            activeforeground=COLORS["accent"],
            relief="flat",
            anchor="w",
            highlightthickness=0,
        ).pack(fill="x", padx=14, pady=(0, 4))
        crf = tk.Frame(self._crawl_container, bg=COLORS["bg_panel"])
        crf.pack(fill="x", padx=12, pady=(0, 4))
        tk.Label(crf, text="Max pages", font=("Segoe UI", 8), fg=COLORS["text_dim"], bg=COLORS["bg_panel"]).pack(side="left")
        self.crawl_max_pages_sb = tk.Spinbox(
            crf, from_=1, to=200000, width=8, font=FONT_MAIN,
            bg=COLORS["bg_card"], fg=COLORS["text"], relief="flat", buttonbackground=COLORS["bg_card"],
        )
        self.crawl_max_pages_sb.pack(side="left", padx=6)
        self.crawl_max_pages_sb.delete(0, "end")
        # Default differs by distribution: ZainTech uses safer smaller crawl caps.
        try:
            dist = (getattr(self, "distribution_target", "") or "").strip().lower()
        except Exception:
            dist = ""
        self.crawl_max_pages_sb.insert(0, "5000" if dist == "zaintech" else "50000")
        tk.Label(crf, text="Max depth", font=("Segoe UI", 8), fg=COLORS["text_dim"], bg=COLORS["bg_panel"]).pack(side="left", padx=(10, 0))
        self.crawl_max_depth_sb = tk.Spinbox(
            crf, from_=0, to=500, width=4, font=FONT_MAIN,
            bg=COLORS["bg_card"], fg=COLORS["text"], relief="flat", buttonbackground=COLORS["bg_card"],
        )
        self.crawl_max_depth_sb.pack(side="left", padx=6)
        self.crawl_max_depth_sb.delete(0, "end")
        self.crawl_max_depth_sb.insert(0, "0")

        # Parallel tabs control (Edge crawl only)
        tabs_frame = tk.Frame(self._crawl_container, bg=COLORS["bg_panel"])
        tabs_frame.pack(fill="x", padx=12, pady=(0, 4))
        tk.Label(
            tabs_frame,
            text="Parallel tabs",
            font=("Segoe UI", 8),
            fg=COLORS["text_dim"],
            bg=COLORS["bg_panel"],
        ).pack(side="left")
        self.crawl_num_tabs_sb = tk.Spinbox(
            tabs_frame,
            from_=1,
            to=8,
            width=3,
            font=FONT_MAIN,
            bg=COLORS["bg_card"],
            fg=COLORS["text"],
            relief="flat",
            buttonbackground=COLORS["bg_card"],
        )
        self.crawl_num_tabs_sb.pack(side="left", padx=6)
        self.crawl_num_tabs_sb.delete(0, "end")
        try:
            dist = (getattr(self, "distribution_target", "") or "").strip().lower()
        except Exception:
            dist = ""
        # ZainTech: keep it conservative due to Duo/SSO; General: allow faster parallel planning.
        self.crawl_num_tabs_sb.insert(0, "1" if dist == "zaintech" else "4")
        tk.Label(
            tabs_frame,
            text="(Edge crawl only)",
            font=("Segoe UI", 8),
            fg=COLORS["text_dim"],
            bg=COLORS["bg_panel"],
        ).pack(side="left")

        # Checkpoint / Resume control
        self.crawl_resume_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            self._crawl_container,
            text="Resume last crawl if checkpoint exists",
            variable=self.crawl_resume_var,
            font=("Segoe UI", 9),
            fg=COLORS["text"],
            bg=COLORS["bg_panel"],
            selectcolor=COLORS["bg_card"],
            activebackground=COLORS["bg_panel"],
            activeforeground=COLORS["accent"],
            relief="flat",
            anchor="w",
            highlightthickness=0,
        ).pack(fill="x", padx=14, pady=(0, 4))

        self.checkpoint_status_label = tk.Label(
            self._crawl_container,
            text="No checkpoint found",
            font=("Segoe UI", 8),
            fg=COLORS["text_dim"],
            bg=COLORS["bg_panel"],
            anchor="w",
        )
        self.checkpoint_status_label.pack(fill="x", padx=14, pady=(0, 6))
        try:
            self.crawl_resume_var.trace("w", lambda *_a: self._update_checkpoint_status())
        except Exception:
            pass
        self._update_checkpoint_status()
        self.crawl_same_domain_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            self._crawl_container,
            text="Same domain only",
            variable=self.crawl_same_domain_var,
            font=("Segoe UI", 9),
            fg=COLORS["text"],
            bg=COLORS["bg_panel"],
            selectcolor=COLORS["bg_card"],
            activebackground=COLORS["bg_panel"],
            activeforeground=COLORS["accent"],
            relief="flat",
            anchor="w",
            highlightthickness=0,
        ).pack(fill="x", padx=14, pady=(0, 4))
        tk.Label(
            self._crawl_container,
            text="Depth 0 = unlimited link depth (still stops at Max pages). "
                 "Does not enqueue Save/Edit/Add-style links (read-only). "
                 "Use JS mode for SPAs. JSON export = full crawl_map + merged fields per page.",
            font=("Segoe UI", 8),
            fg=COLORS["text_dim"],
            bg=COLORS["bg_panel"],
            justify="left",
            wraplength=360,
        ).pack(anchor="w", padx=14, pady=(0, 8))
        self._sep(self._crawl_outer)

        self._opts_container = tk.Frame(side, bg=COLORS["bg_panel"])
        self._opts_container.pack(fill="x")
        # Options (two columns to save vertical space)
        self._card(self._opts_container, "⚙️  Extraction Options")
        self.opts = {}
        options = [
            ("structure",  "🏗  Structure & framework"),
            ("links",      "🔗  Links (internal + external)"),
            ("text",       "📝  Text & paragraphs"),
            ("images",     "🖼  Images"),
            ("tables",     "📊  Tables"),
            ("forms",      "📋  Forms & inputs"),
            ("meta",       "🏷  Meta / SEO"),
            ("emails",     "📧  Emails"),
            ("phones",     "📞  Phones"),
            ("social",     "💬  Social links"),
            ("scripts",    "⚡  Scripts / assets"),
            ("ai_full_harvest", "🔎 Full harvest: video, files, hidden fields, JSON-LD, sensitive field metadata"),
        ]
        opt_grid = tk.Frame(self._opts_container, bg=COLORS["bg_panel"])
        opt_grid.pack(fill="x", padx=10, pady=(0, 6))
        for i, (key, label) in enumerate(options):
            var = tk.BooleanVar(value=True)
            self.opts[key] = var
            row, col = divmod(i, 2)
            cb = tk.Checkbutton(
                opt_grid,
                text=label,
                variable=var,
                font=("Segoe UI", 9),
                fg=COLORS["text"],
                bg=COLORS["bg_panel"],
                selectcolor=COLORS["bg_card"],
                activebackground=COLORS["bg_panel"],
                activeforeground=COLORS["accent"],
                relief="flat",
                anchor="w",
                highlightthickness=0,
            )
            cb.grid(row=row, column=col, sticky="nw", padx=(2, 10), pady=1)
        opt_grid.columnconfigure(0, weight=1)
        opt_grid.columnconfigure(1, weight=1)
        self._sep(self._opts_container)

        self._render_browser_container = tk.Frame(side, bg=COLORS["bg_panel"])
        self._render_browser_container.pack(fill="x")
        # JS Mode
        self._card(self._render_browser_container, "🚀  Render Mode")
        self.js_mode = tk.BooleanVar(value=False)
        self._js_frame = tk.Frame(self._render_browser_container, bg=COLORS["bg_panel"])
        self._js_frame.pack(fill="x", padx=12, pady=(0, 4))
        self._js_fast_rb = tk.Radiobutton(
            self._js_frame,
            text="Fast (Requests)",
            variable=self.js_mode,
            value=False,
            bg=COLORS["bg_panel"],
            fg=COLORS["text"],
            selectcolor=COLORS["bg_card"],
            activebackground=COLORS["bg_panel"],
            font=FONT_MAIN,
        )
        self._js_fast_rb.pack(anchor="w")
        self._js_play_rb = tk.Radiobutton(
            self._js_frame,
            text="JavaScript (Playwright)",
            variable=self.js_mode,
            value=True,
            bg=COLORS["bg_panel"],
            fg=COLORS["text"] if PLAYWRIGHT_AVAILABLE else COLORS["text_dim"],
            selectcolor=COLORS["bg_card"],
            activebackground=COLORS["bg_panel"],
            font=FONT_MAIN,
            state="normal" if PLAYWRIGHT_AVAILABLE else "disabled",
        )
        self._js_play_rb.pack(anchor="w")
        if not PLAYWRIGHT_AVAILABLE:
            tk.Label(
                self._render_browser_container,
                text="⚠ pip install playwright  →  playwright install chromium",
                font=("Segoe UI", 9),
                fg=COLORS["warning"],
                bg=COLORS["bg_panel"],
            ).pack(anchor="w", padx=14)

        self._card(self._render_browser_container, "🌐  Browser (JS mode)")
        self._browser_label_to_key = {label: k for k, label in PLAYWRIGHT_BROWSER_OPTIONS}
        self.browser_display_var = tk.StringVar(value=PLAYWRIGHT_BROWSER_OPTIONS[0][1])
        bf = tk.Frame(self._render_browser_container, bg=COLORS["bg_panel"])
        bf.pack(fill="x", padx=12, pady=(0, 6))
        self.browser_combo = ttk.Combobox(
            bf,
            textvariable=self.browser_display_var,
            values=[lbl for _, lbl in PLAYWRIGHT_BROWSER_OPTIONS],
            state="readonly",
            width=44,
            font=FONT_MAIN,
        )
        self.browser_combo.pack(fill="x")
        self._browser_hint_lbl = tk.Label(
            self._render_browser_container,
            text="Chromium / Chrome / Edge / Firefox / WebKit. "
                 "Chrome & Edge use the copy installed on this PC.",
            font=("Segoe UI", 8),
            fg=COLORS["text_dim"],
            bg=COLORS["bg_panel"],
            justify="left",
            wraplength=360,
        )
        self._browser_hint_lbl.pack(anchor="w", padx=14, pady=(0, 8))

        self._card(side, "🏢  Internal / MFA (Edge profile)")
        self.internal_edge_var = tk.BooleanVar(value=False)
        self._internal_edge_cb = tk.Checkbutton(
            side,
            text="Internal site — use my Edge profile (MFA / SSO)",
            variable=self.internal_edge_var,
            command=self._on_internal_edge_toggle,
            font=FONT_MAIN,
            fg=COLORS["text"],
            bg=COLORS["bg_panel"],
            selectcolor=COLORS["bg_card"],
            activebackground=COLORS["bg_panel"],
            activeforeground=COLORS["accent"],
            relief="flat",
            anchor="w",
            highlightthickness=0,
        )
        self._internal_edge_cb.pack(fill="x", padx=14, pady=(0, 4))
        self.edge_auto_close_var = tk.BooleanVar(value=True)
        self._edge_auto_close_cb = tk.Checkbutton(
            side,
            text="Auto-close Edge before profile (recommended — avoids lock / exit 21)",
            variable=self.edge_auto_close_var,
            font=("Segoe UI", 9),
            fg=COLORS["text"],
            bg=COLORS["bg_panel"],
            selectcolor=COLORS["bg_card"],
            activebackground=COLORS["bg_panel"],
            activeforeground=COLORS["accent"],
            relief="flat",
            anchor="w",
            highlightthickness=0,
        )
        self._edge_auto_close_cb.pack(fill="x", padx=14, pady=(0, 4))
        self._internal_mfa_hint = tk.Label(
            side,
            text="Uses your Edge cookies / SSO session. If auto-close is on, Edge is closed for you. "
                 "Choose browser above for JS mode; Internal/MFA launches Edge with the profile you pick on Start.",
            font=("Segoe UI", 8),
            fg=COLORS["text_dim"],
            bg=COLORS["bg_panel"],
            justify="left",
            wraplength=360,
        )
        self._internal_mfa_hint.pack(anchor="w", padx=14, pady=(0, 6))
        edf = tk.Frame(side, bg=COLORS["bg_panel"])
        edf.pack(fill="x", padx=12, pady=(0, 4))
        tk.Label(edf, text="User Data folder:", font=("Segoe UI", 8),
                 fg=COLORS["text_dim"], bg=COLORS["bg_panel"]).pack(anchor="w")
        self.edge_user_data_var = tk.StringVar(value=_default_edge_user_data_dir())
        self._edge_user_data_entry = tk.Entry(
            edf,
            textvariable=self.edge_user_data_var,
            font=("Consolas", 9),
            bg=COLORS["bg_card"],
            fg=COLORS["text"],
            insertbackground=COLORS["accent"],
            relief="flat",
        )
        self._edge_user_data_entry.pack(fill="x", ipady=4)
        tk.Label(
            side,
            text="If several profiles exist under this folder, you will choose one when you press Start.",
            font=("Segoe UI", 8),
            fg=COLORS["text_dim"],
            bg=COLORS["bg_panel"],
            justify="left",
            wraplength=360,
        ).pack(anchor="w", padx=14, pady=(0, 6))
        self.edge_show_window_var = tk.BooleanVar(value=True)
        self._edge_show_cb = tk.Checkbutton(
            side,
            text="Show Edge window (MFA / SSO prompts)",
            variable=self.edge_show_window_var,
            font=("Segoe UI", 9),
            fg=COLORS["text"],
            bg=COLORS["bg_panel"],
            selectcolor=COLORS["bg_card"],
            activebackground=COLORS["bg_panel"],
            activeforeground=COLORS["accent"],
            relief="flat",
            anchor="w",
            highlightthickness=0,
        )
        self._edge_show_cb.pack(fill="x", padx=14, pady=(0, 4))
        self.edge_mfa_pause_var = tk.BooleanVar(value=True)
        self._edge_mfa_cb = tk.Checkbutton(
            side,
            text="Pause for MFA — click Continue when the real page is visible (recommended)",
            variable=self.edge_mfa_pause_var,
            font=("Segoe UI", 9),
            fg=COLORS["text"],
            bg=COLORS["bg_panel"],
            selectcolor=COLORS["bg_card"],
            activebackground=COLORS["bg_panel"],
            activeforeground=COLORS["accent"],
            relief="flat",
            anchor="w",
            highlightthickness=0,
        )
        self._edge_mfa_cb.pack(fill="x", padx=14, pady=(0, 4))

        self._general_mfa_extra_frame = tk.Frame(side, bg=COLORS["bg_panel"])
        mfx = tk.Frame(self._general_mfa_extra_frame, bg=COLORS["bg_panel"])
        mfx.pack(fill="x", padx=14, pady=(0, 6))
        tk.Label(
            mfx,
            text="Extra wait after MFA (sec, any provider):",
            font=("Segoe UI", 9),
            fg=COLORS["text_dim"],
            bg=COLORS["bg_panel"],
        ).pack(side="left")
        self.mfa_extra_post_sb = tk.Spinbox(
            mfx,
            from_=0,
            to=300,
            width=5,
            font=FONT_MAIN,
            bg=COLORS["bg_card"],
            fg=COLORS["text"],
            relief="flat",
            buttonbackground=COLORS["bg_card"],
        )
        self.mfa_extra_post_sb.pack(side="left", padx=8)
        self.mfa_extra_post_sb.delete(0, "end")
        self.mfa_extra_post_sb.insert(0, "0")
        tk.Label(
            self._general_mfa_extra_frame,
            text="Adds to «JS Wait» after you click Continue — useful if the page still loads SSO widgets.",
            font=("Segoe UI", 8),
            fg=COLORS["text_dim"],
            bg=COLORS["bg_panel"],
            justify="left",
            wraplength=360,
        ).pack(anchor="w", padx=14, pady=(0, 4))
        self._general_mfa_extra_frame.pack(fill="x")

        self._cdp_block = tk.Frame(side, bg=COLORS["bg_panel"])
        tk.Label(
            self._cdp_block,
            text="CDP URL (if launch fails — connect to Edge you started with debugging):",
            font=("Segoe UI", 8),
            fg=COLORS["text_dim"],
            bg=COLORS["bg_panel"],
            justify="left",
            wraplength=360,
        ).pack(anchor="w", padx=14, pady=(0, 2))
        self.edge_cdp_url_var = tk.StringVar(value="")
        tk.Entry(
            self._cdp_block,
            textvariable=self.edge_cdp_url_var,
            font=("Consolas", 9),
            bg=COLORS["bg_card"],
            fg=COLORS["text"],
            insertbackground=COLORS["accent"],
            relief="flat",
        ).pack(fill="x", padx=12, pady=(0, 8), ipady=3)
        tk.Label(
            self._cdp_block,
            text="Example: http://127.0.0.1:9222  —  run start_edge_cdp.ps1 first, sign in, then scrape.",
            font=("Segoe UI", 8),
            fg=COLORS["warning"],
            bg=COLORS["bg_panel"],
            justify="left",
            wraplength=360,
        ).pack(anchor="w", padx=14, pady=(0, 8))
        self._cdp_block.pack(fill="x")

        # JS Wait
        wait_frame = tk.Frame(side, bg=COLORS["bg_panel"])
        wait_frame.pack(fill="x", padx=14, pady=(4,10))
        tk.Label(
            wait_frame,
            text="JS Wait (sec after Continue):",
            font=FONT_MAIN,
            fg=COLORS["text_dim"],
            bg=COLORS["bg_panel"],
        ).pack(side="left")
        self.js_wait = tk.Spinbox(wait_frame, from_=0, to=180, width=4,
                                   font=FONT_MAIN, bg=COLORS["bg_card"], fg=COLORS["text"],
                                   relief="flat", bd=0, buttonbackground=COLORS["bg_card"])
        self.js_wait.pack(side="left", padx=8)
        self.js_wait.delete(0,"end")
        self.js_wait.insert(0, "5" if _read_distribution_target() == "zaintech" else "3")
        tk.Label(
            side,
            text="Use 5–30 for slow pages (IT Glue, etc.). Set 0 if you only rely on network idle.",
            font=("Segoe UI", 8),
            fg=COLORS["text_dim"],
            bg=COLORS["bg_panel"],
            justify="left",
            wraplength=360,
        ).pack(anchor="w", padx=14, pady=(0, 4))
        self._sep(side)

        self._card(side, "🔒  HTTPS")
        self.verify_tls_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            side,
            text="Verify TLS certificates (recommended)",
            variable=self.verify_tls_var,
            font=FONT_MAIN,
            fg=COLORS["text"],
            bg=COLORS["bg_panel"],
            selectcolor=COLORS["bg_card"],
            activebackground=COLORS["bg_panel"],
            activeforeground=COLORS["accent"],
            relief="flat",
            anchor="w",
            highlightthickness=0,
        ).pack(fill="x", padx=14, pady=(0, 10))
        self._sep(side)

        # Start / Stop
        scrape_row = tk.Frame(side, bg=COLORS["bg_panel"])
        scrape_row.pack(fill="x", padx=12, pady=8)
        self.scrape_btn = tk.Button(
            scrape_row,
            text="Start",
            font=("Segoe UI Semibold", 12),
            fg=COLORS["bg_dark"],
            bg=COLORS["accent"],
            activebackground="#00b894",
            activeforeground=COLORS["bg_dark"],
            relief="flat",
            bd=0,
            cursor="hand2",
            command=self._start_scrape,
        )
        self.scrape_btn.pack(side="left", fill="x", expand=True, padx=(0, 6), ipady=10)
        self.stop_btn = tk.Button(
            scrape_row,
            text="Stop",
            font=("Segoe UI Semibold", 12),
            fg="#ffffff",
            bg=COLORS["danger"],
            activebackground="#dc2626",
            activeforeground="#ffffff",
            relief="flat",
            bd=0,
            cursor="hand2",
            state="disabled",
            command=self._stop_scrape,
        )
        self.stop_btn.pack(side="left", fill="x", expand=True, padx=(6, 0), ipady=10)

        # Progress bar
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("green.Horizontal.TProgressbar",
                        background=COLORS["accent"],
                        troughcolor=COLORS["bg_card"],
                        bordercolor=COLORS["bg_card"],
                        lightcolor=COLORS["accent"],
                        darkcolor=COLORS["accent"])
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(side, variable=self.progress_var,
                                             maximum=100,
                                             style="green.Horizontal.TProgressbar")
        self.progress_bar.pack(fill="x", padx=12, pady=(0,8))
        self.status_label = tk.Label(side, text="Ready", font=("Segoe UI",9),
                                      fg=COLORS["text_dim"], bg=COLORS["bg_panel"])
        self.status_label.pack()

    def _build_content(self, parent):
        content = tk.Frame(parent, bg=COLORS["bg_dark"])
        content.grid(row=0, column=1, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(0, weight=1)

        # Notebook (tabs)
        style = ttk.Style()
        style.configure("Dark.TNotebook", background=COLORS["bg_dark"], borderwidth=0)
        style.configure("Dark.TNotebook.Tab",
                        background=COLORS["bg_panel"],
                        foreground=COLORS["text_dim"],
                        padding=[14, 6],
                        font=FONT_TITLE)
        style.map("Dark.TNotebook.Tab",
                  background=[("selected", COLORS["bg_card"])],
                  foreground=[("selected", COLORS["accent"])])

        self.notebook = ttk.Notebook(content, style="Dark.TNotebook")
        self.notebook.grid(row=0, column=0, sticky="nsew")

        # Tab frames
        self.tab_overview  = tk.Frame(self.notebook, bg=COLORS["bg_card"])
        self.tab_structure = tk.Frame(self.notebook, bg=COLORS["bg_card"])
        self.tab_links     = tk.Frame(self.notebook, bg=COLORS["bg_card"])
        self.tab_data      = tk.Frame(self.notebook, bg=COLORS["bg_card"])
        self.tab_contacts  = tk.Frame(self.notebook, bg=COLORS["bg_card"])
        self.tab_raw       = tk.Frame(self.notebook, bg=COLORS["bg_card"])
        self.tab_sitemap   = tk.Frame(self.notebook, bg=COLORS["bg_card"])
        self.tab_export    = tk.Frame(self.notebook, bg=COLORS["bg_card"])
        self.tab_log       = tk.Frame(self.notebook, bg=COLORS["bg_card"])

        self.notebook.add(self.tab_overview,  text="📊 Overview")
        self.notebook.add(self.tab_structure, text="🏗 Structure")
        self.notebook.add(self.tab_links,     text="🔗 Links")
        self.notebook.add(self.tab_data,      text="📝 Data")
        self.notebook.add(self.tab_contacts,  text="📧 Contacts")
        self.notebook.add(self.tab_sitemap,   text="🗺 Map")
        self.notebook.add(self.tab_raw,       text="⚡ Raw JSON")
        self.notebook.add(self.tab_export,    text="💾 Export")
        self.notebook.add(self.tab_log,       text="📋 Log")

        self._build_overview_tab()
        self._build_structure_tab()
        self._build_links_tab()
        self._build_data_tab()
        self._build_contacts_tab()
        self._build_sitemap_tab()
        self._build_raw_tab()
        self._build_export_tab()
        self._build_log_tab()

    # ── Tab Builders ──
    def _build_overview_tab(self):
        f = self.tab_overview
        f.columnconfigure((0, 1, 2, 3), weight=1)
        f.rowconfigure(2, weight=1)
        # Stats cards
        self.stat_vars = {}
        stats = [
            ("🔗 Links",      "links_count",   COLORS["accent2"]),
            ("🖼 Images",     "images_count",  COLORS["success"]),
            ("📊 Tables",     "tables_count",  COLORS["warning"]),
            ("📧 Emails",     "emails_count",  COLORS["accent"]),
            ("📞 Phones",     "phones_count",  COLORS["danger"]),
            ("⚡ Scripts",    "scripts_count", COLORS["text_dim"]),
            ("📝 Words",      "word_count",    COLORS["accent2"]),
            ("💬 Social",     "social_count",  COLORS["success"]),
        ]
        for i, (label, key, color) in enumerate(stats):
            card = tk.Frame(f, bg=COLORS["bg_panel"], relief="flat", bd=0)
            card.grid(row=i//4, column=i%4, sticky="nsew", padx=6, pady=6, ipadx=10, ipady=10)
            var = tk.StringVar(value="—")
            self.stat_vars[key] = var
            tk.Label(card, text=label, font=FONT_MAIN, fg=COLORS["text_dim"], bg=COLORS["bg_panel"]).pack()
            tk.Label(card, textvariable=var, font=("Segoe UI Semibold",22), fg=color, bg=COLORS["bg_panel"]).pack()

        # Meta info
        meta_frame = tk.LabelFrame(f, text=" Page Info ", font=FONT_TITLE,
                                    fg=COLORS["accent"], bg=COLORS["bg_card"],
                                    bd=1, relief="groove")
        meta_frame.grid(row=2, column=0, columnspan=4, sticky="nsew", padx=6, pady=6)
        self.meta_text = scrolledtext.ScrolledText(meta_frame, height=10, font=FONT_MONO,
                                                    bg=COLORS["bg_dark"], fg=COLORS["text"],
                                                    insertbackground=COLORS["accent"],
                                                    relief="flat", bd=0)
        self.meta_text.pack(fill="both", expand=True, padx=4, pady=4)

    def _build_structure_tab(self):
        f = self.tab_structure
        f.columnconfigure(0, weight=1)
        f.rowconfigure(0, weight=1)
        self.structure_text = scrolledtext.ScrolledText(f, font=FONT_MONO,
                                                         bg=COLORS["bg_dark"], fg=COLORS["text"],
                                                         insertbackground=COLORS["accent"],
                                                         relief="flat", bd=0)
        self.structure_text.pack(fill="both", expand=True, padx=4, pady=4)

    def _build_links_tab(self):
        f = self.tab_links
        f.columnconfigure(0, weight=1)
        f.rowconfigure(1, weight=1)

        ctrl = tk.Frame(f, bg=COLORS["bg_card"])
        ctrl.pack(fill="x", padx=4, pady=4)
        self.link_filter = tk.StringVar(value="all")
        for val, lbl in [("all","All"), ("internal","Internal"), ("external","External")]:
            tk.Radiobutton(ctrl, text=lbl, variable=self.link_filter, value=val,
                           bg=COLORS["bg_card"], fg=COLORS["text"],
                           selectcolor=COLORS["bg_panel"],
                           activebackground=COLORS["bg_card"], font=FONT_MAIN,
                           command=self._refresh_links).pack(side="left", padx=8)

        cols = ("type","text","url")
        self.links_tree = ttk.Treeview(f, columns=cols, show="headings")
        self.links_tree.heading("type", text="Type")
        self.links_tree.heading("text", text="Link Text")
        self.links_tree.heading("url",  text="URL")
        self.links_tree.column("type", width=90)
        self.links_tree.column("text", width=240)
        self.links_tree.column("url",  width=720)

        style = ttk.Style()
        style.configure("Treeview", background=COLORS["bg_dark"], foreground=COLORS["text"],
                         fieldbackground=COLORS["bg_dark"], rowheight=24)
        style.configure("Treeview.Heading", background=COLORS["bg_panel"],
                         foreground=COLORS["accent"], font=FONT_TITLE)

        sb = ttk.Scrollbar(f, orient="vertical", command=self.links_tree.yview)
        self.links_tree.configure(yscrollcommand=sb.set)
        self.links_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def _build_data_tab(self):
        f = self.tab_data
        f.columnconfigure(0, weight=1)
        f.rowconfigure(0, weight=1)
        self.data_text = scrolledtext.ScrolledText(f, font=FONT_MONO,
                                                    bg=COLORS["bg_dark"], fg=COLORS["text"],
                                                    insertbackground=COLORS["accent"],
                                                    relief="flat", bd=0)
        self.data_text.pack(fill="both", expand=True, padx=4, pady=4)

    def _build_contacts_tab(self):
        f = self.tab_contacts
        f.columnconfigure(0, weight=1)
        f.rowconfigure(0, weight=1)
        self.contacts_text = scrolledtext.ScrolledText(f, font=FONT_MONO,
                                                        bg=COLORS["bg_dark"], fg=COLORS["text"],
                                                        insertbackground=COLORS["accent"],
                                                        relief="flat", bd=0)
        self.contacts_text.pack(fill="both", expand=True, padx=4, pady=4)

    def _build_sitemap_tab(self):
        f = self.tab_sitemap
        f.columnconfigure(0, weight=1)
        f.rowconfigure(1, weight=1)
        tk.Label(
            f,
            text="Each row links to a parent URL; entity_key groups paths (e.g. company/org). Full detail is in JSON → crawl_map",
            font=("Segoe UI", 9),
            fg=COLORS["text_dim"],
            bg=COLORS["bg_card"],
            wraplength=900,
            justify="left",
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=8, pady=6)
        cols = ("depth", "entity", "title", "parent", "url")
        self.sitemap_tree = ttk.Treeview(f, columns=cols, show="headings", height=20)
        spec = [
            ("depth", 40, "D"),
            ("entity", 160, "Entity / group"),
            ("title", 240, "Title"),
            ("parent", 200, "Came from (parent)"),
            ("url", 520, "URL"),
        ]
        for c, w, lbl in spec:
            self.sitemap_tree.heading(c, text=lbl)
            self.sitemap_tree.column(c, width=w)
        sty = ttk.Style()
        sty.configure("Treeview", background=COLORS["bg_dark"], foreground=COLORS["text"],
                      fieldbackground=COLORS["bg_dark"], rowheight=22)
        sty.configure("Treeview.Heading", background=COLORS["bg_panel"],
                      foreground=COLORS["accent"], font=FONT_TITLE)
        sb = ttk.Scrollbar(f, orient="vertical", command=self.sitemap_tree.yview)
        self.sitemap_tree.configure(yscrollcommand=sb.set)
        self.sitemap_tree.grid(row=1, column=0, sticky="nsew", padx=4, pady=4)
        sb.grid(row=1, column=1, sticky="ns")

    def _build_raw_tab(self):
        f = self.tab_raw
        f.columnconfigure(0, weight=1)
        f.rowconfigure(0, weight=1)
        self.raw_text = scrolledtext.ScrolledText(f, font=FONT_MONO,
                                                   bg=COLORS["bg_dark"], fg="#7ee787",
                                                   insertbackground=COLORS["accent"],
                                                   relief="flat", bd=0)
        self.raw_text.pack(fill="both", expand=True, padx=4, pady=4)

    def _build_export_tab(self):
        f = self.tab_export
        center = tk.Frame(f, bg=COLORS["bg_card"])
        center.pack(expand=True)

        tk.Label(center, text="💾  Export Scraped Data",
                 font=FONT_BIG, fg=COLORS["accent"], bg=COLORS["bg_card"]).pack(pady=(30,20))

        exports = [
            ("📄 Export JSON",   self._export_json,   COLORS["success"]),
            ("📊 Export Excel",  self._export_excel,  COLORS["accent2"]),
            ("📋 Export CSV",    self._export_csv,    COLORS["warning"]),
            ("🗄  Export SQLite (hierarchy)", self._export_sqlite, COLORS["accent"]),
            ("📦 Export ALL",    self._export_all,    COLORS["danger"]),
        ]
        for label, cmd, color in exports:
            btn = tk.Button(center, text=label, font=("Segoe UI Semibold", 12),
                            fg="white", bg=color, activebackground=color,
                            relief="flat", bd=0, cursor="hand2", command=cmd,
                            width=24)
            btn.pack(pady=6, ipady=10)

        mirror_row = tk.Frame(center, bg=COLORS["bg_card"])
        mirror_row.pack(pady=(18, 4))
        tk.Label(
            mirror_row,
            text="Offline mirror (requests + BeautifulSoup — no browser session)",
            font=("Segoe UI", 9),
            fg=COLORS["text_dim"],
            bg=COLORS["bg_card"],
        ).pack()
        mirror_btns = tk.Frame(center, bg=COLORS["bg_card"])
        mirror_btns.pack(pady=6)
        self.mirror_start_btn = tk.Button(
            mirror_btns,
            text="🌐 Mirror site (HTML + assets)…",
            font=("Segoe UI Semibold", 11),
            fg="white",
            bg=COLORS["highlight"],
            activebackground=COLORS["highlight"],
            relief="flat",
            bd=0,
            cursor="hand2",
            command=self._mirror_site_dialog,
            width=28,
        )
        self.mirror_start_btn.pack(side="left", padx=4, ipady=8)
        self.mirror_stop_btn = tk.Button(
            mirror_btns,
            text="Stop mirror",
            font=("Segoe UI Semibold", 11),
            fg="white",
            bg=COLORS["danger"],
            activebackground=COLORS["danger"],
            relief="flat",
            bd=0,
            cursor="hand2",
            command=self._stop_mirror,
            state="disabled",
            width=14,
        )
        self.mirror_stop_btn.pack(side="left", padx=4, ipady=8)

        self.export_status = tk.Label(center, text="", font=FONT_MAIN,
                                       fg=COLORS["success"], bg=COLORS["bg_card"])
        self.export_status.pack(pady=10)

    def _build_log_tab(self):
        f = self.tab_log
        f.columnconfigure(0, weight=1)
        f.rowconfigure(0, weight=1)
        self.log_text = scrolledtext.ScrolledText(f, font=FONT_MONO,
                                                   bg=COLORS["bg_dark"], fg=COLORS["text"],
                                                   insertbackground=COLORS["accent"],
                                                   relief="flat", bd=0)
        self.log_text.pack(fill="both", expand=True, padx=4, pady=4)
        self.log_text.tag_configure("danger",  foreground=COLORS["danger"])
        self.log_text.tag_configure("success", foreground=COLORS["success"])
        self.log_text.tag_configure("warning", foreground=COLORS["warning"])
        self.log_text.tag_configure("info",    foreground=COLORS["accent2"])
        tk.Button(f, text="Clear Log", font=FONT_MAIN,
                  fg=COLORS["text_dim"], bg=COLORS["bg_panel"],
                  relief="flat", bd=0, cursor="hand2",
                  command=lambda: self.log_text.delete("1.0","end")).pack(pady=4)

    # ── Helpers ──
    def _card(self, parent, title):
        tk.Label(parent, text=title, font=FONT_TITLE,
                 fg=COLORS["accent"], bg=COLORS["bg_panel"]).pack(anchor="w", padx=12, pady=(10,4))

    def _sep(self, parent):
        tk.Frame(parent, bg=COLORS["border"], height=1).pack(fill="x", padx=8, pady=4)

    def _on_internal_edge_toggle(self):
        if self.internal_edge_var.get():
            self.js_mode.set(True)
            self._log(
                "Internal/MFA: Playwright + Edge profile. Start → pick profile if asked → complete MFA if needed.",
                "warning",
            )

    def _mfa_continue_dialog_block(self) -> None:
        """Block worker thread until user clicks Continue (main-thread dialog)."""
        done = threading.Event()
        zt = getattr(self, "distribution_target", "") == "zaintech"
        if zt:
            msg = (
                "In Edge: complete Duo, then wait until the target page is visible.\n\n"
                "Then click Continue to capture HTML for the scraper."
            )
        else:
            msg = (
                "In Edge: complete MFA / SSO, then wait until the real page is visible.\n\n"
                "Then click Continue to capture HTML for the scraper."
            )

        def _ui():
            win = tk.Toplevel(self)
            win.title("MFA — Duo" if zt else "MFA / SSO")
            win.configure(bg=COLORS["bg_panel"])
            try:
                win.transient(self)
            except Exception:
                pass
            try:
                win.grab_set()
            except Exception:
                pass
            try:
                win.attributes("-topmost", True)
            except Exception:
                pass
            win.resizable(False, False)
            tk.Label(
                win,
                text=msg,
                font=("Segoe UI", 10),
                justify="center",
                wraplength=440,
                bg=COLORS["bg_panel"],
                fg=COLORS["text"],
            ).pack(padx=18, pady=16)

            def _finish():
                try:
                    self._log("[INFO] Continue clicked — capturing page now…", "info")
                except Exception:
                    pass
                done.set()
                try:
                    win.destroy()
                except Exception:
                    pass

            btn = tk.Button(
                win,
                text="Continue — capture page now",
                command=_finish,
                font=("Segoe UI", 10, "bold"),
                fg=COLORS["bg_dark"],
                bg=COLORS["accent"],
                relief="flat",
                cursor="hand2",
            )
            btn.pack(pady=(0, 14))

            def _finish_once():
                try:
                    btn.config(text="Capturing…", state="disabled")
                except Exception:
                    pass
                _finish()

            btn.config(command=_finish_once)
            win.protocol("WM_DELETE_WINDOW", _finish_once)

            try:
                win.update_idletasks()
                sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
                ww, wh = win.winfo_reqwidth(), win.winfo_reqheight()
                win.geometry(f"+{max(0, (sw - ww) // 2)}+{max(0, (sh - wh) // 2)}")
            except Exception:
                pass

        self.after(0, _ui)
        done.wait(timeout=900)

    def _log(self, msg, level="info"):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_queue.put((f"[{ts}] {msg}\n", level))

    def _poll_log(self):
        try:
            while True:
                msg, level = self.log_queue.get_nowait()
                self.log_text.insert("end", msg, level)
                self.log_text.see("end")
        except queue.Empty:
            pass
        self.after(100, self._poll_log)

    def _set_progress(self, value, status=""):
        self.progress_var.set(value)
        if status:
            self.status_label.config(text=status)

    def _set_status(self, text, color=None):
        self.status_label.config(text=text, fg=color or COLORS["text_dim"])

    # ── Scrape ──
    def _scrape_ui_running(self) -> None:
        self.scrape_btn.config(state="disabled", text="Working…")
        self.stop_btn.config(state="normal")

    def _scrape_ui_idle(self) -> None:
        self.scrape_btn.config(state="normal", text="Start")
        self.stop_btn.config(state="disabled")

    def _stop_scrape(self) -> None:
        self.engine.cancel_event.set()
        self._log("Stop requested — cancelling after the current step.", "warning")

    def _stop_mirror(self) -> None:
        self.archive_cancel.set()
        self._log("Mirror stop requested — finishing current request.", "warning")

    def _mirror_site_dialog(self) -> None:
        if self.archive_thread and self.archive_thread.is_alive():
            messagebox.showinfo("Mirror", "A mirror job is already running.")
            return
        win = tk.Toplevel(self)
        win.title("Mirror site")
        win.configure(bg=COLORS["bg_panel"])
        win.transient(self)
        win.grab_set()
        win.resizable(False, False)

        folder_var = tk.StringVar(value="")
        url_m_var = tk.StringVar(value=self.url_var.get().strip() or "https://example.com")
        depth_var = tk.StringVar(value="4")
        pages_var = tk.StringVar(value="2000")
        domains_var = tk.StringVar(value="")

        pad = {"padx": 14, "pady": 4}
        tk.Label(win, text="Start URL", font=FONT_MAIN, fg=COLORS["text"], bg=COLORS["bg_panel"]).grid(row=0, column=0, sticky="w", **pad)
        tk.Entry(win, textvariable=url_m_var, width=56, font=FONT_MAIN).grid(row=0, column=1, columnspan=2, sticky="ew", **pad)

        tk.Label(win, text="Output folder", font=FONT_MAIN, fg=COLORS["text"], bg=COLORS["bg_panel"]).grid(row=1, column=0, sticky="nw", **pad)

        def _pick_folder():
            d = filedialog.askdirectory(title="Mirror output folder")
            if d:
                folder_var.set(d)

        ff = tk.Frame(win, bg=COLORS["bg_panel"])
        ff.grid(row=1, column=1, columnspan=2, sticky="ew", **pad)
        tk.Entry(ff, textvariable=folder_var, width=44, font=FONT_MAIN).pack(side="left", fill="x", expand=True)
        tk.Button(ff, text="Browse…", command=_pick_folder, font=FONT_MAIN, fg=COLORS["text"], bg=COLORS["bg_card"], relief="flat").pack(side="left", padx=(6, 0))

        tk.Label(win, text="Max depth", font=FONT_MAIN, fg=COLORS["text"], bg=COLORS["bg_panel"]).grid(row=2, column=0, sticky="w", **pad)
        tk.Entry(win, textvariable=depth_var, width=8, font=FONT_MAIN).grid(row=2, column=1, sticky="w", **pad)

        tk.Label(win, text="Max HTML pages", font=FONT_MAIN, fg=COLORS["text"], bg=COLORS["bg_panel"]).grid(row=3, column=0, sticky="w", **pad)
        tk.Entry(win, textvariable=pages_var, width=12, font=FONT_MAIN).grid(row=3, column=1, sticky="w", **pad)

        tk.Label(
            win,
            text="Extra allowed hosts (optional, comma-separated)",
            font=FONT_MAIN,
            fg=COLORS["text"],
            bg=COLORS["bg_panel"],
        ).grid(row=4, column=0, sticky="nw", **pad)
        tk.Entry(win, textvariable=domains_var, width=56, font=FONT_MAIN).grid(row=4, column=1, columnspan=2, sticky="ew", **pad)

        tls_chk = tk.Checkbutton(
            win,
            text="Verify TLS certificates",
            variable=self.verify_tls_var,
            font=FONT_MAIN,
            fg=COLORS["text"],
            bg=COLORS["bg_panel"],
            selectcolor=COLORS["bg_card"],
            activebackground=COLORS["bg_panel"],
            highlightthickness=0,
        )
        tls_chk.grid(row=5, column=1, sticky="w", **pad)

        def _start():
            u = url_m_var.get().strip()
            if not u:
                messagebox.showwarning("Mirror", "Enter a URL.", parent=win)
                return
            if not u.startswith(("http://", "https://")):
                u = "https://" + u
                url_m_var.set(u)
            out = folder_var.get().strip()
            if not out:
                messagebox.showwarning("Mirror", "Choose an output folder.", parent=win)
                return
            try:
                md = int(depth_var.get().strip() or "4")
            except ValueError:
                messagebox.showwarning("Mirror", "Max depth must be a number.", parent=win)
                return
            try:
                mp = int(pages_var.get().strip() or "2000")
            except ValueError:
                messagebox.showwarning("Mirror", "Max pages must be a number.", parent=win)
                return
            extra = [x.strip().lower() for x in domains_var.get().split(",") if x.strip()]
            win.destroy()
            self._mirror_start_thread(u, out, md, mp, extra, self.verify_tls_var.get())

        def _cancel():
            win.destroy()

        btns = tk.Frame(win, bg=COLORS["bg_panel"])
        btns.grid(row=6, column=0, columnspan=3, pady=(16, 14))
        tk.Button(btns, text="Start mirror", command=_start, font=FONT_TITLE, fg=COLORS["bg_dark"], bg=COLORS["accent"], relief="flat", cursor="hand2", padx=16, pady=6).pack(side="left", padx=6)
        tk.Button(btns, text="Cancel", command=_cancel, font=FONT_MAIN, fg=COLORS["text"], bg=COLORS["bg_card"], relief="flat", cursor="hand2", padx=16, pady=6).pack(side="left", padx=6)
        win.columnconfigure(1, weight=1)
        win.protocol("WM_DELETE_WINDOW", _cancel)

    def _mirror_start_thread(
        self,
        start_url: str,
        output_dir: str,
        max_depth: int,
        max_pages: int,
        extra_domains: list,
        verify_tls: bool,
    ) -> None:
        if self.archive_thread and self.archive_thread.is_alive():
            return
        self.archive_cancel.clear()
        self.mirror_start_btn.config(state="disabled")
        self.mirror_stop_btn.config(state="normal")
        self.export_status.config(text="Mirroring…")
        self._log(f"Mirror starting: {start_url} → {output_dir}", "info")

        def _work():
            err = None
            stats = None
            try:
                arch = SiteArchiver(
                    start_url,
                    output_dir,
                    max_depth=max_depth,
                    max_pages=max_pages,
                    allowed_domains=extra_domains if extra_domains else None,
                    log=self._log,
                    cancel_event=self.archive_cancel,
                    verify_tls=verify_tls,
                )
                stats = arch.run()
            except Exception as e:
                err = e
            self.after(0, lambda e=err, s=stats: self._mirror_finished(e, s))

        self.archive_thread = threading.Thread(target=_work, daemon=True)
        self.archive_thread.start()

    def _mirror_finished(self, err: Optional[BaseException], stats: Optional[dict]) -> None:
        self.mirror_start_btn.config(state="normal")
        self.mirror_stop_btn.config(state="disabled")
        self.archive_thread = None
        if err is not None:
            self.export_status.config(text="Mirror failed.")
            self._log(f"Mirror error: {err}", "danger")
            messagebox.showerror("Mirror failed", str(err))
            return
        if not stats:
            self.export_status.config(text="Mirror finished.")
            return
        pg = stats.get("pages", 0)
        self.export_status.config(
            text=f"Mirror done: {pg} page(s), {stats.get('errors', 0)} error(s). See folder for index.json."
        )
        self._log(
            f"Mirror finished: {pg} pages, assets saved, manifests written.",
            "success",
        )
        messagebox.showinfo(
            "Mirror complete",
            f"Pages: {pg}\nErrors: {stats.get('errors', 0)}\n\n"
            f"Output:\n{stats.get('finished_at', '')}\n\nOpen the folder for hierarchy_tree.json and index.json.",
        )

    def _start_scrape(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("No URL", "Please enter a URL.")
            return
        if not url.startswith(("http://","https://")):
            url = "https://" + url
            self.url_var.set(url)
        if self.scrape_thread and self.scrape_thread.is_alive():
            messagebox.showinfo("Running", "Scraping in progress...")
            return
        if self.crawl_enable_var.get() and self.edge_cdp_url_var.get().strip():
            messagebox.showwarning(
                "Crawl",
                "Multi-page crawl does not work with CDP. Clear the CDP URL or disable Site crawl.",
            )
            return
        if self.internal_edge_var.get():
            if not PLAYWRIGHT_AVAILABLE:
                messagebox.showerror(
                    "Playwright required",
                    "Internal / MFA mode needs Playwright.\n"
                    "pip install playwright",
                )
                return
            self.js_mode.set(True)
            cdp_try = self.edge_cdp_url_var.get().strip()
            if not cdp_try:
                ud = self.edge_user_data_var.get().strip()
                if not ud or not os.path.isdir(ud):
                    messagebox.showerror(
                        "Edge profile",
                        "Edge User Data folder not found. Check the path:\n\n"
                        + (ud or "(empty)")
                        + "\n\nOr set a CDP URL if you started Edge with remote debugging.",
                    )
                    return
                if (
                    not self.edge_auto_close_var.get()
                    and _windows_edge_process_running()
                ):
                    messagebox.showwarning(
                        "Edge is running",
                        "Persistent profile cannot open while Edge is running.\n\n"
                        "Enable \"Auto-close Edge before profile\" or close every Edge process "
                        "(Task Manager → end msedge.exe), then try again.\n\n"
                        "Or set a CDP URL and use start_edge_cdp.ps1 with Edge already open.",
                    )
                    return
                rows = list_edge_user_profiles(ud)
                if len(rows) > 1:
                    pick = self._prompt_profile_choice_if_many(rows)
                    if pick is None:
                        return
                    self.edge_profile_var.set(pick)
                elif len(rows) == 1:
                    self.edge_profile_var.set(rows[0][0])
                else:
                    self.edge_profile_var.set("Default")
        self.engine.cancel_event.clear()
        self._scrape_ui_running()
        self._clear_results()
        self.scrape_thread = threading.Thread(target=self._do_scrape, args=(url,), daemon=True)
        self.scrape_thread.start()

    def _do_scrape(self, url):
        try:
            self._log(f"Starting scrape: {url}", "info")
            self._remember_url(url)
            self._set_progress(5, "Working...")
            self.engine.verify_tls = self.verify_tls_var.get()
            bkey = self._browser_label_to_key.get(
                self.browser_display_var.get(), "chromium"
            )
            opts = {k: v.get() for k, v in self.opts.items()}
            if getattr(self, "distribution_target", "") == "zaintech":
                opts = {k: True for k in opts}
            js_wait_base = int(self.js_wait.get() or 0)
            if (
                getattr(self, "distribution_target", "") != "zaintech"
                and self.internal_edge_var.get()
            ):
                try:
                    js_wait_base += int(str(self.mfa_extra_post_sb.get()).strip() or "0")
                except ValueError:
                    pass
            mfa_cb = None
            if self.internal_edge_var.get() and self.edge_mfa_pause_var.get():
                mfa_cb = self._mfa_continue_dialog_block

            fetch_kw = dict(
                use_playwright=self.js_mode.get(),
                js_wait=js_wait_base,
                playwright_browser=bkey,
                use_edge_profile=self.internal_edge_var.get(),
                edge_user_data_dir=self.edge_user_data_var.get().strip(),
                edge_profile_name=self.edge_profile_var.get().strip() or "Default",
                edge_show_window=self.edge_show_window_var.get(),
                edge_cdp_url=self.edge_cdp_url_var.get().strip(),
                edge_auto_close_before_profile=self.edge_auto_close_var.get(),
            )
            if hasattr(self, "crawl_num_tabs_sb"):
                try:
                    fetch_kw["num_tabs"] = int(self.crawl_num_tabs_sb.get() or 4)
                except Exception:
                    fetch_kw["num_tabs"] = 4

            if self.internal_edge_var.get():
                if self.edge_cdp_url_var.get().strip():
                    self._log("Mode: Edge via CDP (attach to running Edge).", "info")
                elif getattr(self, "distribution_target", "") == "zaintech":
                    self._log(
                        "Mode: Edge persistent profile (ZainTech — Duo / internal).",
                        "info",
                    )
                else:
                    self._log(
                        "Mode: Edge persistent profile (internal / MFA / SSO).",
                        "info",
                    )
            else:
                self._log(f"Browser engine: {bkey}", "info")

            if self.crawl_enable_var.get():
                self._log("Site crawl (BFS) — linked pages & entity groups…", "info")
                cmap = self.engine.crawl_site(
                    url,
                    opts,
                    max_pages=int(self.crawl_max_pages_sb.get() or 30),
                    max_depth=int(self.crawl_max_depth_sb.get() or 2),
                    same_domain=self.crawl_same_domain_var.get(),
                    delay_sec=0.35,
                    fetch_kw=fetch_kw,
                    mfa_block_after_load=mfa_cb,
                    resume=bool(getattr(self, "crawl_resume_var", tk.BooleanVar(value=True)).get()),
                )
                if not cmap:
                    self._log("Crawl failed or was cancelled.", "danger")
                    self._set_progress(0, "Failed")
                    return
                st = (cmap.get("stats") or {}) if isinstance(cmap, dict) else {}
                if st.get("cancelled"):
                    self._log(
                        "Crawl stopped by user — partial results kept if any pages were visited.",
                        "warning",
                    )
                self._log(
                    f"Crawl finished: {st.get('pages_visited', 0)} pages, "
                    f"{st.get('edges_recorded', 0)} edges (from→to).",
                    "success",
                )
                self._set_progress(95, "Rendering map…")
                self.after(0, lambda: self._render_results(self.engine.results))
                self._set_progress(100, "Done ✓")
                self._log("Export JSON to get full crawl_map + pages_by_entity.", "success")
                return

            self._set_progress(10, "Fetching page...")
            html = self.engine.fetch_page(
                url,
                use_playwright=fetch_kw["use_playwright"],
                js_wait=fetch_kw["js_wait"],
                playwright_browser=fetch_kw["playwright_browser"],
                use_edge_profile=fetch_kw["use_edge_profile"],
                edge_user_data_dir=fetch_kw["edge_user_data_dir"],
                edge_profile_name=fetch_kw["edge_profile_name"],
                edge_show_window=fetch_kw["edge_show_window"],
                edge_cdp_url=fetch_kw["edge_cdp_url"],
                edge_auto_close_before_profile=fetch_kw["edge_auto_close_before_profile"],
                mfa_block_after_load=mfa_cb,
            )
            if not html:
                if self.engine.cancel_event.is_set():
                    self._log("Fetch cancelled or failed.", "warning")
                else:
                    self._log("Failed to fetch page.", "danger")
                self._set_progress(0, "Failed")
                return

            if self.engine.cancel_event.is_set():
                self._log("Stopped by user before analysis.", "warning")
                self._set_progress(0, "Stopped")
                return

            self._log(f"Page fetched ({len(html):,} bytes)", "success")
            self._set_progress(30, "Analyzing...")
            results = self.engine.analyze(url, html, opts)
            self._log("Analysis complete!", "success")
            self._set_progress(80, "Rendering results...")
            self.after(0, lambda: self._render_results(results))
            self._set_progress(100, "Done ✓")
            self._log("Scraping completed successfully.", "success")
        except Exception as e:
            self._log(f"Error: {e}", "danger")
            self._set_progress(0, "Error")
        finally:
            self.after(0, self._scrape_ui_idle)

    def _clear_results(self):
        for text_widget in [self.structure_text, self.data_text,
                             self.contacts_text, self.raw_text, self.meta_text]:
            text_widget.delete("1.0","end")
        for item in self.links_tree.get_children():
            self.links_tree.delete(item)
        if hasattr(self, "sitemap_tree"):
            for item in self.sitemap_tree.get_children():
                self.sitemap_tree.delete(item)
        for key in self.stat_vars:
            self.stat_vars[key].set("—")

    def _render_results(self, r):
        # Overview stats
        links = r.get("links", {})
        total_links = len(links.get("internal",[])) + len(links.get("external",[]))
        self.stat_vars["links_count"].set(str(total_links))
        self.stat_vars["images_count"].set(str(len(r.get("images",[]))))
        self.stat_vars["tables_count"].set(str(len(r.get("tables",[]))))
        self.stat_vars["emails_count"].set(str(len(r.get("emails",[]))))
        self.stat_vars["phones_count"].set(str(len(r.get("phones",[]))))
        self.stat_vars["scripts_count"].set(str(len(r.get("scripts",[]))))
        self.stat_vars["word_count"].set(str(r.get("text",{}).get("word_count","—")))
        self.stat_vars["social_count"].set(str(len(r.get("social",{}))))

        # Meta info
        meta = r.get("meta", {})
        struct = r.get("structure", {})
        self.meta_text.delete("1.0","end")
        if r.get("crawl_mode"):
            ca = r.get("crawl_aggregate") or {}
            cs = r.get("crawl_stats") or {}
            self.meta_text.insert("end", "═══ DEEP SCAN (multi-page) ═══\n\n")
            self.meta_text.insert("end", f"Pages visited:     {ca.get('pages_visited', cs.get('pages_visited', '?'))}\n")
            self.meta_text.insert("end", f"Total words (site): {ca.get('total_words_site', '—')}\n")
            self.meta_text.insert("end", f"Total chars (site):  {ca.get('total_chars_site', '—')}\n")
            self.meta_text.insert("end", f"Unique images:       {ca.get('unique_images', '—')}\n")
            self.meta_text.insert("end", f"Tables (all pages):  {ca.get('tables_rows_total', '—')}\n")
            self.meta_text.insert("end", f"Scripts (all pages): {ca.get('scripts_rows_total', '—')}\n")
            self.meta_text.insert("end", f"Internal links (unique): {ca.get('internal_links_unique', '—')}\n")
            self.meta_text.insert("end", f"External links (unique): {ca.get('external_links_unique', '—')}\n")
            self.meta_text.insert("end", "\n── First page (start URL) meta ──\n")
        self.meta_text.insert("end", f"Title:       {meta.get('title','N/A')}\n")
        self.meta_text.insert("end", f"Description: {meta.get('description','N/A')}\n")
        self.meta_text.insert("end", f"Keywords:    {meta.get('keywords','N/A')}\n")
        self.meta_text.insert("end", f"Canonical:   {meta.get('canonical','N/A')}\n")
        fws = struct.get("frameworks_detected", []) or struct.get("frameworks_detected_site_wide", [])
        self.meta_text.insert("end", f"Frameworks (site-wide): {', '.join(fws) if fws else 'None detected'}\n")
        self.meta_text.insert("end", f"Has Nav:     {struct.get('has_nav','')}\n")
        self.meta_text.insert("end", f"Has Footer:  {struct.get('has_footer','')}\n")
        og = meta.get("og", {})
        if og:
            self.meta_text.insert("end", "\n── Open Graph (first page) ──\n")
            for k, v in og.items():
                self.meta_text.insert("end", f"  og:{k}: {v}\n")

        # Structure tab
        self.structure_text.delete("1.0","end")
        if r.get("crawl_mode"):
            pps = r.get("per_page_structures") or []
            self.structure_text.insert(
                "end",
                f"═══ SITE STRUCTURE — {len(pps)} page(s) (deep scan) ═══\n\n",
            )
            max_show = 500
            for i, p in enumerate(pps[:max_show]):
                stp = p.get("structure") or {}
                self.structure_text.insert("end", f"── Page {i + 1} | depth {p.get('depth', '?')} ──\n")
                self.structure_text.insert("end", f"URL: {p.get('url', '')}\n")
                if p.get("title"):
                    self.structure_text.insert("end", f"Title hint: {p.get('title')}\n")
                self.structure_text.insert("end", "Frameworks: ")
                fwl = stp.get("frameworks_detected", [])
                self.structure_text.insert("end", f"{', '.join(fwl) if fwl else 'None'}\n")
                self.structure_text.insert("end", "── Headings ──\n")
                for tag, texts in (stp.get("headings") or {}).items():
                    for t in texts[:80]:
                        self.structure_text.insert("end", f"  [{str(tag).upper()}] {t}\n")
                self.structure_text.insert("end", "── Tag frequency (top 25) ──\n")
                for tag, count in list((stp.get("tag_counts") or {}).items())[:25]:
                    self.structure_text.insert("end", f"  {str(tag):<22} {count}\n")
                self.structure_text.insert("end", "\n")
            if len(pps) > max_show:
                self.structure_text.insert(
                    "end",
                    f"\n… {len(pps) - max_show} more page(s) — open Raw JSON or export JSON for full crawl_map.\n",
                )
        else:
            self.structure_text.insert("end", "═══ PAGE STRUCTURE ═══\n\n")
            self.structure_text.insert("end", "── Frameworks Detected ──\n")
            fws2 = struct.get("frameworks_detected", [])
            self.structure_text.insert("end", f"  {', '.join(fws2) if fws2 else 'None'}\n\n")
            self.structure_text.insert("end", "── Headings ──\n")
            for tag, texts in struct.get("headings", {}).items():
                for t in texts:
                    self.structure_text.insert("end", f"  [{tag.upper()}] {t}\n")
            self.structure_text.insert("end", "\n── Tag Frequency ──\n")
            for tag, count in list(struct.get("tag_counts", {}).items())[:30]:
                self.structure_text.insert("end", f"  {tag:<20} {count}\n")

        # Links tab
        self._render_links(r.get("links",{}))

        # Data tab
        self.data_text.delete("1.0","end")
        text_data = r.get("text",{})
        if r.get("crawl_mode"):
            self.data_text.insert(
                "end",
                "═══ AGGREGATED TEXT STATS (all crawled pages) ═══\n",
            )
        self.data_text.insert("end", f"Word Count: {text_data.get('word_count',0)}\n")
        self.data_text.insert("end", f"Char Count: {text_data.get('char_count',0)}\n")
        if text_data.get("note"):
            self.data_text.insert("end", f"Note: {text_data.get('note')}\n")
        self.data_text.insert("end", "\n")
        tables = r.get("tables",[])
        if tables:
            self.data_text.insert("end", f"═══ TABLES ({len(tables)} found) ═══\n\n")
            for i, tbl in enumerate(tables):
                self.data_text.insert("end", f"── Table {i+1} ({tbl['row_count']} rows) ──\n")
                for row in tbl.get("rows",[])[:20]:
                    self.data_text.insert("end", "  " + " | ".join(str(c)[:40] for c in row) + "\n")
                self.data_text.insert("end", "\n")
        imgs = r.get("images",[])
        if imgs:
            self.data_text.insert("end", f"═══ IMAGES ({len(imgs)} found) ═══\n\n")
            for img in imgs[:30]:
                self.data_text.insert("end", f"  {img.get('src','')[:80]}\n  Alt: {img.get('alt','')}\n\n")

        ve = r.get("videos_embeds") or []
        dl = r.get("download_links") or []
        hi = r.get("hidden_inputs") or []
        pm = r.get("password_fields_meta") or []
        jld = r.get("json_ld") or []
        das = r.get("data_attributes_sample") or []
        if ve or dl or hi or pm or jld or das:
            self.data_text.insert("end", "\n═══ AI / FULL HARVEST (structured for training & Q&A) ═══\n\n")
            if ve:
                self.data_text.insert("end", f"── Videos / embeds ({len(ve)}) ──\n")
                for item in ve[:40]:
                    self.data_text.insert(
                        "end",
                        f"  [{item.get('kind','')}] {item.get('url','')[:200]}\n",
                    )
                self.data_text.insert("end", "\n")
            if dl:
                self.data_text.insert("end", f"── Download links ({len(dl)}) ──\n")
                for item in dl[:40]:
                    self.data_text.insert(
                        "end",
                        f"  {item.get('url','')[:200]}  |  {item.get('text','')[:80]}\n",
                    )
                self.data_text.insert("end", "\n")
            if hi:
                self.data_text.insert("end", f"── Hidden inputs ({len(hi)}) ──\n")
                for item in hi[:40]:
                    self.data_text.insert(
                        "end",
                        f"  name={item.get('name','')!r} id={item.get('id','')!r} "
                        f"preview={str(item.get('value_preview',''))[:120]!r}\n",
                    )
                self.data_text.insert("end", "\n")
            if pm:
                self.data_text.insert("end", f"── Password fields (metadata only, no values) ({len(pm)}) ──\n")
                for item in pm[:40]:
                    self.data_text.insert(
                        "end",
                        f"  name={item.get('name','')!r} id={item.get('id','')!r} "
                        f"autocomplete={item.get('autocomplete','')!r}\n",
                    )
                self.data_text.insert("end", "\n")
            if jld:
                self.data_text.insert("end", f"── JSON-LD blocks ({len(jld)}) ──\n")
                for i, block in enumerate(jld[:8]):
                    if isinstance(block, dict):
                        preview = (block.get("body") or "")[:600]
                        if len(block.get("body") or "") > 600:
                            preview += "…"
                        self.data_text.insert(
                            "end",
                            f"  [{i+1}] {block.get('page_url','')}\n{preview}\n\n",
                        )
                    else:
                        preview = (str(block)[:600] + "…") if len(str(block)) > 600 else str(block)
                        self.data_text.insert("end", f"  Block {i+1}:\n{preview}\n\n")
            if das:
                self.data_text.insert("end", f"── data-* sample ({len(das)} nodes) ──\n")
                for item in das[:25]:
                    self.data_text.insert("end", f"  <{item.get('tag','')}> {item.get('data',{})}\n")

        # Contacts tab
        self.contacts_text.delete("1.0","end")
        emails = r.get("emails",[])
        phones = r.get("phones",[])
        social = r.get("social",{})
        if emails:
            self.contacts_text.insert("end", f"══ EMAILS ({len(emails)}) ══\n")
            for e in emails:
                self.contacts_text.insert("end", f"  📧 {e}\n")
        if phones:
            self.contacts_text.insert("end", f"\n══ PHONES ({len(phones)}) ══\n")
            for p in phones:
                self.contacts_text.insert("end", f"  📞 {p}\n")
        if social:
            self.contacts_text.insert("end", "\n══ SOCIAL MEDIA ══\n")
            for platform, handles in social.items():
                for h in handles:
                    self.contacts_text.insert("end", f"  💬 {platform}: {h}\n")

        # Raw JSON tab
        self.raw_text.delete("1.0","end")
        self.raw_text.insert("end", json.dumps(r, ensure_ascii=False, indent=2))

        self._render_sitemap(r)
        if r.get("crawl_mode"):
            self.notebook.select(self.tab_sitemap)
        else:
            self.notebook.select(0)

    def _render_sitemap(self, r):
        if not hasattr(self, "sitemap_tree"):
            return
        for item in self.sitemap_tree.get_children():
            self.sitemap_tree.delete(item)
        if not r.get("crawl_mode"):
            return
        cmap = r.get("crawl_map") or {}
        nodes = cmap.get("nodes") or {}
        for nu in cmap.get("visited_order") or []:
            nd = nodes.get(nu) or {}
            par = nd.get("parent") or "—"
            ps = str(par)
            if len(ps) > 72:
                ps = ps[:69] + "…"
            u = (nd.get("url") or nu) or ""
            if len(u) > 120:
                u = u[:117] + "…"
            self.sitemap_tree.insert(
                "",
                "end",
                values=(
                    str(nd.get("depth", "")),
                    nd.get("entity_key", ""),
                    (nd.get("title") or "")[:100],
                    ps,
                    u,
                ),
            )

    def _render_links(self, links_data):
        for item in self.links_tree.get_children():
            self.links_tree.delete(item)
        filt = self.link_filter.get()
        for link in links_data.get("internal",[]):
            if filt in ("all","internal"):
                self.links_tree.insert("","end", values=("internal", link.get("text",""), link.get("url","")))
        for link in links_data.get("external",[]):
            if filt in ("all","external"):
                self.links_tree.insert("","end", values=("external", link.get("text",""), link.get("url","")))

    def _refresh_links(self):
        links = self.engine.results.get("links",{})
        self._render_links(links)

    # ── Export ──
    def _check_data(self):
        if not self.engine.results:
            messagebox.showwarning("No Data", "Please scrape a website first.")
            return False
        return True

    def _get_save_path(self, title, ext, filetypes):
        default = f"scrape_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}"
        return filedialog.asksaveasfilename(title=title, defaultextension=ext,
                                            filetypes=filetypes,
                                            initialfile=default)

    def _export_json(self):
        if not self._check_data(): return
        path = self._get_save_path("Save JSON", ".json", [("JSON","*.json")])
        if path:
            self.engine.export_json(path)
            self.export_status.config(text=f"✓ JSON saved: {os.path.basename(path)}")
            self._log(f"Exported JSON: {path}", "success")

    def _export_csv(self):
        if not self._check_data(): return
        path = self._get_save_path("Save CSV", ".csv", [("CSV","*.csv")])
        if path:
            self.engine.export_csv(path)
            self.export_status.config(text=f"✓ CSV saved: {os.path.basename(path)}")
            self._log(f"Exported CSV: {path}", "success")

    def _export_excel(self):
        if not self._check_data(): return
        if not EXCEL_AVAILABLE:
            messagebox.showerror("Missing Library", "Install openpyxl: pip install openpyxl")
            return
        path = self._get_save_path("Save Excel", ".xlsx", [("Excel","*.xlsx")])
        if path:
            self.engine.export_excel(path)
            self.export_status.config(text=f"✓ Excel saved: {os.path.basename(path)}")
            self._log(f"Exported Excel: {path}", "success")

    def _export_sqlite(self):
        if not self._check_data(): return
        path = self._get_save_path("Save SQLite DB", ".db", [("SQLite","*.db")])
        if path:
            self.engine.export_sqlite(path)
            self.export_status.config(text=f"✓ SQLite saved: {os.path.basename(path)}")
            self._log(f"Exported SQLite: {path}", "success")

    def _export_all(self):
        if not self._check_data(): return
        folder = filedialog.askdirectory(title="Choose Export Folder")
        if not folder:
            return
        base = os.path.join(folder, f"scrape_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
        results = []
        try:
            self.engine.export_json(base + ".json")
            results.append("JSON ✓")
        except Exception as e:
            results.append(f"JSON ✗ ({e})")
        try:
            self.engine.export_csv(base + ".csv")
            results.append("CSV ✓")
        except Exception as e:
            results.append(f"CSV ✗ ({e})")
        if EXCEL_AVAILABLE:
            try:
                self.engine.export_excel(base + ".xlsx")
                results.append("Excel ✓")
            except Exception as e:
                results.append(f"Excel ✗ ({e})")
        try:
            self.engine.export_sqlite(base + ".db")
            results.append("SQLite ✓")
        except Exception as e:
            results.append(f"SQLite ✗ ({e})")
        msg = "  |  ".join(results)
        self.export_status.config(text=msg)
        self._log(f"Export ALL to: {folder} → {msg}", "success")
        messagebox.showinfo("Export Complete", f"Files saved to:\n{folder}\n\n{msg}")


if __name__ == "__main__":
    import traceback
    try:
        print(">>> ZainTech Engine Starting...")
        app = WebScraperApp()
        # If a URL was passed as an argument, set it automatically
        if len(sys.argv) > 1:
            target_url = sys.argv[1]
            print(f">>> Auto-targeting: {target_url}")
            # Try to find the URL entry and set it
            # (Requires accessing internal app state, but let's just log it for now)
            
        app.mainloop()
        print(">>> ZainTech Engine Closed Safely.")
    except Exception as e:
        error_log = os.path.join(os.path.dirname(os.path.abspath(__file__)), "crash_error.log")
        with open(error_log, "w", encoding="utf-8") as f:
            f.write(f"Crash Time: {datetime.now()}\n")
            f.write(traceback.format_exc())
        
        print("\n" + "="*50)
        print("CRITICAL ERROR IN ZAINTECH ENGINE")
        print("="*50)
        traceback.print_exc()
        print("\n" + "="*50)
        print(f"Error logged to: {error_log}")
        input("\nPress ENTER to close this window...")
