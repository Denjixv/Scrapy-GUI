"""
Dependency audit (background-friendly), report with direct download links, optional install UI.
"""

from __future__ import annotations

import importlib.util
import os
import queue
import shutil
import subprocess
import sys
import threading
import webbrowser
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import messagebox, scrolledtext, ttk


def _app_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


APP_DIR = _app_dir()
REQUIREMENTS_FILE = APP_DIR / "requirements.txt"
IS_FROZEN = bool(getattr(sys, "frozen", False))

COLORS = {
    "bg_dark": "#0d1117",
    "bg_panel": "#161b22",
    "bg_card": "#1c2128",
    "accent": "#00d4aa",
    "accent2": "#0ea5e9",
    "warning": "#f59e0b",
    "danger": "#ef4444",
    "success": "#10b981",
    "text": "#e6edf3",
    "text_dim": "#7d8590",
    "border": "#30363d",
    "link": "#58a6ff",
}

# Direct / official download & doc URLs
URL_PYTHON_WINDOWS = "https://www.python.org/downloads/windows/"
URL_VC_REDIST_X64 = "https://aka.ms/vs/17/release/vc_redist.x64.exe"
URL_PLAYWRIGHT_INSTALL = "https://playwright.dev/python/docs/intro#installing-playwright"


def pypi_project_url(package_name: str) -> str:
    return f"https://pypi.org/project/{package_name}/"


def _spec_import(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def _check_playwright_browsers() -> tuple[bool, str]:
    if not _spec_import("playwright"):
        return False, "playwright package is not installed"
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            browser.close()
        return True, "Ready"
    except Exception as e:
        return False, str(e)[:220]


# pip_name, import_name, human label, required_for_core
PIP_CHECKS: list[tuple[str, str, str, bool]] = [
    ("requests", "requests", "requests — HTTP requests", True),
    ("beautifulsoup4", "bs4", "BeautifulSoup — HTML parsing", True),
    ("lxml", "lxml", "lxml — faster parser (optional)", False),
    ("openpyxl", "openpyxl", "openpyxl — Excel export", False),
    ("urllib3", "urllib3", "urllib3 — networking", True),
    ("playwright", "playwright", "playwright — browser automation", False),
]


@dataclass
class DepRow:
    key: str
    label: str
    ok: bool
    required: bool
    note: str
    install_hint: str
    link_url: str | None
    link_caption: str


def audit_dependency_rows() -> list[DepRow]:
    """CPU/import checks only — safe to call from a background thread (no Tk)."""
    rows: list[DepRow] = []
    for pip_name, imp, label, req in PIP_CHECKS:
        ok = _spec_import(imp)
        rows.append(
            DepRow(
                key=pip_name,
                label=label,
                ok=ok,
                required=req,
                note="Installed" if ok else "Not installed",
                install_hint=f"pip install {pip_name}",
                link_url=None if ok else pypi_project_url(pip_name),
                link_caption="PyPI (download / package info)",
            )
        )

    if _spec_import("playwright"):
        ok_b, msg = _check_playwright_browsers()
        rows.append(
            DepRow(
                key="pw_chromium",
                label="Playwright — run Chromium (test)",
                ok=ok_b,
                required=False,
                note=msg,
                install_hint="python -m playwright install chromium",
                link_url=None if ok_b else URL_PLAYWRIGHT_INSTALL,
                link_caption="Playwright docs — install browsers",
            )
        )
    return rows


def core_dependencies_satisfied(rows: list[DepRow]) -> bool:
    return all(r.ok for r in rows if r.required)


def missing_rows(rows: list[DepRow]) -> list[DepRow]:
    return [r for r in rows if not r.ok]


def pip_command_prefix() -> list[str]:
    if not IS_FROZEN:
        return [sys.executable]
    py = shutil.which("py")
    if py:
        return [py, "-3"]
    p = shutil.which("python") or shutil.which("python3")
    if p:
        return [p]
    return [sys.executable]


def run_pip_install_packages(log_fn, extra_args: list[str] | None = None) -> int:
    cmd = pip_command_prefix() + ["-m", "pip", "install", "-U"]
    if extra_args:
        cmd.extend(extra_args)
    else:
        if not REQUIREMENTS_FILE.is_file():
            log_fn(f"File not found: {REQUIREMENTS_FILE}\n")
            return 1
        cmd.extend(["-r", str(REQUIREMENTS_FILE)])
    log_fn(" ".join(cmd) + "\n")
    p = subprocess.run(
        cmd,
        cwd=str(APP_DIR),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if p.stdout:
        log_fn(p.stdout)
    if p.stderr:
        log_fn(p.stderr)
    return p.returncode


def run_playwright_install(log_fn, browser: str = "chromium") -> int:
    cmd = pip_command_prefix() + ["-m", "playwright", "install", browser]
    log_fn(" ".join(cmd) + "\n")
    p = subprocess.run(
        cmd,
        cwd=str(APP_DIR),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if p.stdout:
        log_fn(p.stdout)
    if p.stderr:
        log_fn(p.stderr)
    return p.returncode


def _bind_link(widget: tk.Widget, url: str) -> None:
    def _go(_e=None):
        if url:
            webbrowser.open(url)

    widget.bind("<Button-1>", _go)
    widget.bind("<Enter>", lambda e: widget.config(fg=COLORS["accent"]))
    widget.bind("<Leave>", lambda e: widget.config(fg=COLORS["link"]))


def show_dependency_report_dialog(master: tk.Tk, rows: list[DepRow]) -> None:
    """Non-modal report for missing items + direct links."""
    bad = missing_rows(rows)
    if not bad:
        return

    win = tk.Toplevel(master)
    win.title("Requirements report — missing items & links")
    win.configure(bg=COLORS["bg_dark"])
    win.transient(master)
    win.geometry("720x520")
    win.minsize(560, 400)

    tk.Label(
        win,
        text="Background check results",
        font=("Segoe UI Semibold", 13),
        fg=COLORS["accent"],
        bg=COLORS["bg_dark"],
    ).pack(anchor="w", padx=14, pady=(12, 4))

    tk.Label(
        win,
        text=f"Missing items: {len(bad)} — click links to open in browser",
        font=("Segoe UI", 9),
        fg=COLORS["text_dim"],
        bg=COLORS["bg_dark"],
    ).pack(anchor="w", padx=14, pady=(0, 8))

    canvas = tk.Canvas(win, bg=COLORS["bg_dark"], highlightthickness=0)
    sb = ttk.Scrollbar(win, orient="vertical", command=canvas.yview)
    inner = tk.Frame(canvas, bg=COLORS["bg_dark"])
    inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=inner, anchor="nw")
    canvas.configure(yscrollcommand=sb.set)
    canvas.pack(side="left", fill="both", expand=True, padx=(14, 0), pady=4)
    sb.pack(side="right", fill="y", padx=(0, 14), pady=4)

    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    canvas.bind("<MouseWheel>", _on_mousewheel)

    for r in bad:
        box = tk.Frame(inner, bg=COLORS["bg_card"], padx=10, pady=8)
        box.pack(fill="x", pady=4)
        tag = "[Required]" if r.required else "[Optional]"
        color = COLORS["danger"] if r.required else COLORS["warning"]
        tk.Label(
            box,
            text=f"{tag} {r.label}",
            font=("Segoe UI Semibold", 10),
            fg=color,
            bg=COLORS["bg_card"],
            anchor="w",
        ).pack(anchor="w")
        tk.Label(
            box,
            text=r.note,
            font=("Segoe UI", 9),
            fg=COLORS["text_dim"],
            bg=COLORS["bg_card"],
            anchor="w",
            wraplength=640,
            justify="left",
        ).pack(anchor="w", pady=(2, 0))
        tk.Label(
            box,
            text=f"Command: {r.install_hint}",
            font=("Consolas", 9),
            fg=COLORS["text"],
            bg=COLORS["bg_card"],
            anchor="w",
        ).pack(anchor="w", pady=(4, 0))
        if r.link_url:
            lk = tk.Label(
                box,
                text=f"↗ {r.link_caption}",
                font=("Segoe UI", 9, "underline"),
                fg=COLORS["link"],
                bg=COLORS["bg_card"],
                cursor="hand2",
            )
            lk.pack(anchor="w", pady=(6, 0))
            _bind_link(lk, r.link_url)

    extra = tk.Frame(inner, bg=COLORS["bg_dark"])
    extra.pack(fill="x", pady=(12, 4))
    tk.Label(
        extra,
        text="Common Windows fix links:",
        font=("Segoe UI", 9),
        fg=COLORS["text_dim"],
        bg=COLORS["bg_dark"],
    ).pack(anchor="w")
    for cap, u in (
        ("Python for Windows", URL_PYTHON_WINDOWS),
        ("Visual C++ Redistributable (x64)", URL_VC_REDIST_X64),
        ("Playwright — install browsers", URL_PLAYWRIGHT_INSTALL),
    ):
        lk = tk.Label(
            extra,
            text=f"↗ {cap}",
            font=("Segoe UI", 9, "underline"),
            fg=COLORS["link"],
            bg=COLORS["bg_dark"],
            cursor="hand2",
        )
        lk.pack(anchor="w", pady=2)
        _bind_link(lk, u)

    btnf = tk.Frame(win, bg=COLORS["bg_dark"])
    btnf.pack(fill="x", padx=14, pady=12)
    tk.Button(
        btnf,
        text="Installer window (pip / Playwright)",
        command=lambda: DependencyManagerWindow(master),
        font=("Segoe UI", 10, "bold"),
        fg=COLORS["bg_dark"],
        bg=COLORS["accent"],
        relief="flat",
        cursor="hand2",
        padx=12,
        pady=6,
    ).pack(side="left", padx=(0, 8))
    tk.Button(
        btnf,
        text="Close report",
        command=win.destroy,
        font=("Segoe UI", 10),
        fg=COLORS["text"],
        bg=COLORS["bg_panel"],
        relief="flat",
        cursor="hand2",
        padx=12,
        pady=6,
    ).pack(side="left")


class DependencyManagerWindow(tk.Toplevel):
    """Full install UI (pip log, re-check) — open from report or header."""

    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master)
        self.title("Requirements — install")
        self.configure(bg=COLORS["bg_dark"])
        self.transient(master)
        self.geometry("720x560")
        self.minsize(640, 480)
        self._log_q: queue.Queue[str] = queue.Queue()
        self._build()
        self.after(150, self._drain_log)
        self.after(80, self.refresh_checks)

    def _build(self) -> None:
        pad = {"padx": 12, "pady": 6}
        tk.Label(
            self,
            text="Install and re-check requirements",
            font=("Segoe UI Semibold", 14),
            fg=COLORS["accent"],
            bg=COLORS["bg_dark"],
        ).pack(anchor="w", **pad)

        hint = (
            "From PowerShell: run install_requirements.ps1 then install_playwright_browser.ps1 "
            "in the app folder."
        )
        if IS_FROZEN:
            hint += " [EXE] pip relies on Python on PATH if available."
        tk.Label(
            self,
            text=hint,
            font=("Segoe UI", 9),
            fg=COLORS["text_dim"],
            bg=COLORS["bg_dark"],
            wraplength=680,
            justify="left",
        ).pack(anchor="w", padx=12, pady=(0, 8))

        tree_frame = tk.Frame(self, bg=COLORS["bg_dark"])
        tree_frame.pack(fill="both", expand=True, padx=12, pady=4)
        cols = ("item", "import_ok", "note")
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=8)
        self.tree.heading("item", text="Component")
        self.tree.heading("import_ok", text="Status")
        self.tree.heading("note", text="Note")
        self.tree.column("item", width=320)
        self.tree.column("import_ok", width=80)
        self.tree.column("note", width=260)
        sb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        btn_row = tk.Frame(self, bg=COLORS["bg_dark"])
        btn_row.pack(fill="x", padx=8, pady=8)
        tk.Button(
            btn_row,
            text="Re-check",
            command=self.refresh_checks,
            font=("Segoe UI", 10),
            fg=COLORS["text"],
            bg=COLORS["bg_panel"],
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=4)
        tk.Button(
            btn_row,
            text="Install packages (pip -r requirements.txt)",
            command=self._thread_pip_all,
            font=("Segoe UI", 10, "bold"),
            fg=COLORS["bg_dark"],
            bg=COLORS["accent"],
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=4)
        tk.Button(
            btn_row,
            text="Install Playwright Chromium",
            command=self._thread_playwright,
            font=("Segoe UI", 10, "bold"),
            fg=COLORS["bg_dark"],
            bg=COLORS["accent2"],
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=4)

        tk.Label(self, text="Install log:", font=("Segoe UI", 9), fg=COLORS["text_dim"], bg=COLORS["bg_dark"]).pack(
            anchor="w", padx=12
        )
        self.log_text = scrolledtext.ScrolledText(
            self,
            height=8,
            font=("Consolas", 9),
            bg=COLORS["bg_card"],
            fg=COLORS["text"],
            insertbackground=COLORS["accent"],
            relief="flat",
        )
        self.log_text.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        tk.Button(
            self,
            text="Close",
            command=self.destroy,
            font=("Segoe UI", 10),
            fg=COLORS["text"],
            bg=COLORS["bg_panel"],
            relief="flat",
            cursor="hand2",
            padx=16,
            pady=6,
        ).pack(pady=(0, 12))

    def _append_log(self, s: str) -> None:
        self.log_text.insert("end", s)
        self.log_text.see("end")

    def _drain_log(self) -> None:
        try:
            while True:
                self._append_log(self._log_q.get_nowait())
        except queue.Empty:
            pass
        self.after(150, self._drain_log)

    def _log(self, s: str) -> None:
        self._log_q.put(s)

    def refresh_checks(self) -> None:
        for row in self.tree.get_children():
            self.tree.delete(row)
        rows = audit_dependency_rows()
        for r in rows:
            self.tree.insert(
                "",
                "end",
                iid=f"row_{r.key}",
                values=(r.label, "✓" if r.ok else "✗", r.note[:120]),
            )

    def _thread_pip_all(self) -> None:
        def work():
            self._log("\n--- pip install ---\n")
            if IS_FROZEN and pip_command_prefix() == [sys.executable]:
                self._log("EXE note: try Python on PATH or run from source.\n")
            rc = run_pip_install_packages(self._log)
            self.after(0, self.refresh_checks)
            self._log(f"\nFinished with exit code: {rc}\n")

        threading.Thread(target=work, daemon=True).start()

    def _thread_playwright(self) -> None:
        def work():
            self._log("\n--- playwright install chromium ---\n")
            rc = run_playwright_install(self._log, "chromium")
            self.after(0, self.refresh_checks)
            self._log(f"\nFinished with exit code: {rc}\n")

        threading.Thread(target=work, daemon=True).start()


def run_startup_dependency_flow() -> bool:
    """Legacy hook: main app always starts; preflight runs in background on the main window."""
    return True
