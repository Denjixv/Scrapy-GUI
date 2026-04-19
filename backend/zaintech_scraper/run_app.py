"""
Entry point for PyInstaller EXE and recommended launcher.
Main window opens immediately; dependency audit runs in the background.
"""

from __future__ import annotations


def main() -> int:
    from web_scraper import WebScraperApp

    app = WebScraperApp()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
