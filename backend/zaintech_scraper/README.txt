Super Web Scrapper — Universal Web Scraper (GUI)
================================================

Location: Me\super web scrapper\ (personal workspace; not the Zerto distribution.)

What it does
------------
- Fetches a URL with Fast mode (HTTP) or JavaScript mode (headless Chrome + Selenium).
- Analyzes HTML: structure, frameworks (heuristic), links, text, images, tables,
  forms, meta/SEO, emails, phones, scripts, social hints.
- Exports to JSON, CSV, Excel (multi-sheet), SQLite, or all at once.

Run (prefer PowerShell on locked-down Windows)
-----------------------------------------------
Install / download dependencies (all logic in .ps1, not cmd):
  powershell -NoProfile -ExecutionPolicy Bypass -File .\setup_dev_environment.ps1
Or step by step:
  .\install_requirements.ps1
  .\install_playwright_browser.ps1        (Chromium only)
  .\install_playwright_browser.ps1 -All   (Chromium + Firefox + WebKit)

Start the app:
  powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1
  (run.bat only launches run.ps1 via PowerShell)

Rebuild the single-file EXE:
  powershell -NoProfile -ExecutionPolicy Bypass -File .\build_exe.ps1

Edge CDP helper (MFA / attach to open Edge):
  powershell -NoProfile -ExecutionPolicy Bypass -File .\start_edge_cdp.ps1

You can still use:  python run_app.py   or   python web_scraper.py

After the Distribution dialog, a dependency audit runs in the background. If anything
is missing, a report opens with direct download links (PyPI, Playwright docs, Python,
VC++ Redistributable). Use the header "Requirements" anytime for the pip / Playwright install UI.
To skip the background audit only:
  set SCRAPER_SKIP_PREFLIGHT=1

Windows EXE (single file)
-------------------------
From this folder, run:  .\build_exe.ps1   (build_exe.bat only calls PowerShell)
Output: dist\UniversalWebScraper.exe  (copy this file only to another PC)

First launch unpacks to a temp folder (can take a few seconds). Some antivirus tools
slow this down the first time.

If the exe fails on a clean Windows PC with a DLL error, install:
  Microsoft Visual C++ Redistributable x64 — https://aka.ms/vs/17/release/vc_redist.x64.exe

JS / Playwright: use the app’s first-run dependency window to install Chromium, or install
Python on the target PC and run playwright install (browsers are not inside the exe).

HTTPS: "Verify TLS certificates" should stay ON. Turn it OFF only for broken
or corporate proxies that intercept TLS (insecure).

JS mode (Playwright): pick engine in the app —
  • Chromium / Firefox / WebKit — Playwright downloads these (step 2).
  • Google Chrome / Microsoft Edge — uses the browser already installed on Windows.
  Opera, Brave, etc. are not separate Playwright targets; use Chromium or install Chrome.

Internal / MFA (Duo): enable "Internal site — use my Edge profile".
  • Uses your real Edge User Data folder (default: Local AppData … Edge User Data).
  • Profile name is usually Default (or Profile 1, etc. — see edge://version).
  • Close all Edge windows before scraping — same profile cannot be open twice.
  • Keep "Show Edge window" on if Duo must prompt you.
  • If launch fails (exit code 21): run start_edge_cdp.ps1, sign in, then set
    CDP URL to http://127.0.0.1:9222 and scrape (Edge stays open).

Optional CLI (quick fetch / parse)
----------------------------------
  PowerShell:  $env:PYTHONPATH = (Get-Location).Path; python -m super_web_scrapper https://example.com --json
  cmd:         set PYTHONPATH=%CD%  &  python -m super_web_scrapper https://example.com --json

Legal / ethics
--------------
Only scrape sites you are allowed to access; respect robots.txt and terms of use.
This tool is for authorized testing and data you own or have permission to collect.
