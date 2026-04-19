# Scrapy + GUI

Desktop app (**Electron**) that loads the built React UI (`frontend/dist`) and runs a local **FastAPI** server on `127.0.0.1:8765`. Normal use is not “open in Chrome as a website”: double-click **`START.cmd`** from the repo root (or run **`npm run start:desktop`**). If `npm` is missing, `START.cmd` falls back to the portable Python stack (`start_portable.py`).

The UI supports **English** and **Arabic**; language is stored in `localStorage` (`scrapy_gui_locale`).

## Repository layout

| Path | Role |
|------|------|
| `backend/` | Python + FastAPI, Scrapy via subprocess, WebSocket logs, SQLite under `data/` |
| `frontend/` | React + TypeScript + Tailwind + Radix |
| `electron/` | `main.cjs` + `preload.cjs` — start API, environment checks, Scrapy companion (Super Web Scrapper) shortcuts |
| `.venv/` | Usually created under the repo; if the path is on **OneDrive** or contains **`+`**, the venv is placed under `%LOCALAPPDATA%\ScrapyGUI\venvs\` instead (Windows). |
| `projects/` | Scrapy projects created from the UI |

## First run

1. Install **Node.js 20+** (for build + Electron) — optional if you only use the portable stack.
2. From the repo root, run **`START.cmd`** (one launcher). Example:

```bat
cd /d "C:\path\to\Scrapy + GUI"
START.cmd
```

- **`START.cmd`** skips root `npm install` when `node_modules\electron` is already present (reduces **EBUSY** / file locks while another Electron window is open). To force a full update: `START.cmd deps`, or set `SCRAPY_GUI_START_NPM_UPDATE=1` before `START.cmd`.
- If npm reports **EBUSY** on `electron\dist\icudtl.dat`: close Scrapy GUI, VS Code, and any Electron app using this repo, then run **`START.cmd deps`**.
- **`START.cmd check`** prints whether `electron`, `frontend/dist`, etc. exist, then **pauses** (good for debugging “window closes instantly”).

3. On first Electron launch, **Environment check** creates/refreshes the Python venv (see `.venv/` row above), runs `pip install -r backend/requirements.txt` from **your copy of the repo**, and optionally tries **winget** for Python. This is separate from `START.cmd`, which only installs Node dependencies and builds `frontend/dist`.
4. **Scrapy companion** welcome screen: Scrapy GUI plus **Super Web Scrapper** (folder next to this repo, or `SCRAPY_GUI_SUPER_WEB_SCRAPPER_PATH`).

## Manual run (no root script)

```powershell
Set-Location -LiteralPath "C:\path\to\Scrapy + GUI"
npm install
Set-Location -LiteralPath ".\frontend"
npm install
npm run build
Set-Location ..
Remove-Item Env:SCRAPY_GUI_DEV -ErrorAction SilentlyContinue
npx electron .
```

## Development (optional)

```powershell
# Terminal 1
Set-Location .\backend
py -m uvicorn main:app --host 127.0.0.1 --port 8765

# Terminal 2
Set-Location .\frontend
npm run dev

# Terminal 3 — repo root
$env:SCRAPY_GUI_DEV="1"
npx electron electron\main.cjs
```

## Roadmap stubs in the UI

The sidebar lists **Phase 2–4** scaffold routes (Shell, Fetch, full settings, …). Each page describes planned work; core flows stay on **Dashboard** and **Project**.

## Environment variables

| Variable | Meaning |
|----------|---------|
| `SCRAPY_GUI_APP_HOST` | API bind host (default `127.0.0.1`) |
| `SCRAPY_GUI_APP_PORT` | API port (default `8765`) |
| `SCRAPY_GUI_DATA_DIR` | SQLite + app data folder |
| `SCRAPY_GUI_PROJECTS_DIR` | Where new Scrapy projects are created |
| `SCRAPY_GUI_PYTHON` | `python.exe` used for uvicorn and `scrapy` (set by Electron when `.venv` exists) |
| `SCRAPY_GUI_SUPER_WEB_SCRAPPER_PATH` | Optional absolute path to **Super Web Scrapper** when it is not beside the repo folder |
| `SCRAPY_GUI_EXTERNAL_VENV` | Set to `1` to force the venv under LocalAppData (even off OneDrive / no `+` in path) |
| `SCRAPY_GUI_FORCE_PROJECT_VENV` | Set to `1` to force `.venv` inside the repo (only if venv creation there works on your machine) |
| `SCRAPY_GUI_NO_AUTO_BOOTSTRAP` | Set to `1` to disable the one-time automatic Python install when the Environment screen opens |
| `SCRAPY_GUI_START_NPM_UPDATE` | Set to `1` so `START.cmd` always runs root `npm install` (default is skip when Electron is already installed) |
| `SCRAPY_GUI_LOCAL_APPDATA_USERDATA` | Set to `1` (dev-from-source, Windows) to store Electron `userData` under `%LOCALAPPDATA%\ScrapyGUI\electron-dev\…` if you hit cache / permission issues |

## Windows portable `.exe`

```powershell
npm run build:win
```

Output under `dist-electron\`. The bundle includes backend **source**; Python on the machine (or the in-app setup flow) is still expected for crawls.

## Limits of “auto-install everything”

- **Python packages** into `.venv` are fully driven from the UI.
- **Python itself** via `winget` may require admin / policy approval.
- **Node.js** is required once to build and run Electron from source; this repo does not silently install Node inside the app.
