const { app, BrowserWindow, dialog, ipcMain, shell } = require("electron");
const path = require("node:path");
const fs = require("node:fs");
const os = require("node:os");
const http = require("node:http");
const https = require("node:https");
const { pathToFileURL } = require("node:url");
const { execFile, execFileSync, spawn, spawnSync } = require("node:child_process");
const { promisify } = require("node:util");
const crypto = require("node:crypto");

const execFileAsync = promisify(execFile);

/**
 * Optional dev-only: userData + Chromium cache under LocalAppData (helps some "cache move denied" cases).
 * Off by default so first-run matches stock Electron. Enable with SCRAPY_GUI_LOCAL_APPDATA_USERDATA=1.
 */
function configureWindowsDevUserData() {
  try {
    if (process.env.SCRAPY_GUI_LOCAL_APPDATA_USERDATA !== "1") return;
    if (app.isPackaged) return;
    if (process.platform !== "win32") return;
    const base = process.env.LOCALAPPDATA;
    if (!base) return;
    const repoRoot = path.resolve(__dirname, "..");
    const id = crypto.createHash("sha256").update(repoRoot).digest("hex").slice(0, 14);
    const userData = path.join(base, "ScrapyGUI", "electron-dev", id);
    fs.mkdirSync(userData, { recursive: true });
    app.setPath("userData", userData);
  } catch {
    /* keep default */
  }
}
configureWindowsDevUserData();

function crashLogPath() {
  try {
    const d = process.env.TEMP || os.tmpdir();
    return path.join(d, "scrapy-gui-electron-crash.log");
  } catch {
    return "scrapy-gui-electron-crash.log";
  }
}

function appendCrashLog(line) {
  try {
    fs.appendFileSync(crashLogPath(), `[${new Date().toISOString()}] ${line}\n`, "utf8");
  } catch {
    /* ignore */
  }
}

function showFatal(title, body) {
  appendCrashLog(`${title}: ${body}`);
  try {
    dialog.showErrorBox(title, body);
  } catch {
    /* eslint-disable no-console */
    console.error(title, body);
  }
}

process.on("uncaughtException", (err) => {
  const msg = err instanceof Error ? `${err.stack || err.message}` : String(err);
  showFatal("Scrapy GUI (Electron) — uncaught error", msg.slice(0, 4000));
});

process.on("unhandledRejection", (reason) => {
  const msg = reason instanceof Error ? reason.stack || reason.message : String(reason);
  appendCrashLog(`unhandledRejection: ${msg}`);
});

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function waitForFile(filePath, timeoutMs = 90000, intervalMs = 400) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    if (fs.existsSync(filePath)) return true;
    await sleep(intervalMs);
  }
  return fs.existsSync(filePath);
}

function cmdQuoteWin(p) {
  return `"${String(p).replace(/"/g, '""')}"`;
}

function winLauncherCwd() {
  return process.platform === "win32" ? process.env.TEMP || os.tmpdir() : undefined;
}

/** Prefer absolute python.exe so we never rely on `py` + shell quoting for venv. */
function resolveWindowsPythonExecutable() {
  const cwd = process.env.TEMP || os.tmpdir();
  const tries = [
    { cmd: "py", args: ["-3", "-c", "import sys; print(sys.executable)"] },
    { cmd: "py", args: ["-c", "import sys; print(sys.executable)"] },
    { cmd: "python", args: ["-c", "import sys; print(sys.executable)"] },
  ];
  for (const { cmd, args } of tries) {
    const r = spawnSync(cmd, args, {
      encoding: "utf-8",
      shell: true,
      windowsHide: true,
      timeout: 25000,
      cwd,
    });
    if (r.error || r.status !== 0) continue;
    const lines = (r.stdout || "")
      .trim()
      .split(/\r?\n/)
      .map((s) => s.trim())
      .filter(Boolean);
    const candidate = lines[lines.length - 1];
    if (candidate && fs.existsSync(candidate)) return candidate;
  }
  return null;
}

function describeVenvDiagnostic(venvPy) {
  const venvDir = venvDirectoryPath();
  const scripts = process.platform === "win32" ? path.join(venvDir, "Scripts") : path.join(venvDir, "bin");
  const parts = [`Expected interpreter: ${venvPy}`, `Venv directory: ${venvDir}`];
  if (useExternalVenvLayout()) {
    parts.push(
      "External venv layout is active (OneDrive, '+' in repo path, or SCRAPY_GUI_EXTERNAL_VENV=1).",
    );
  }
  if (fs.existsSync(venvDir)) {
    parts.push("Virtual environment directory exists.");
    try {
      const cfg = path.join(venvDir, "pyvenv.cfg");
      if (fs.existsSync(cfg)) {
        parts.push(`pyvenv.cfg (truncated):\n${fs.readFileSync(cfg, "utf8").slice(0, 800)}`);
      }
    } catch {
      /* ignore */
    }
    if (fs.existsSync(scripts)) {
      try {
        const names = fs.readdirSync(scripts).slice(0, 40).join(", ") || "(empty)";
        parts.push(`${path.basename(scripts)} entries (first 40): ${names}`);
      } catch (e) {
        parts.push(`${path.basename(scripts)} unreadable: ${e instanceof Error ? e.message : String(e)}`);
      }
    } else {
      parts.push(`${path.basename(scripts)} folder is missing.`);
    }
  } else {
    parts.push("Virtual environment directory does not exist after venv command.");
  }
  return parts.join("\n");
}

/**
 * `cwd` for venv creation must not sit under repo paths with `+` / OneDrive quirks — even when the
 * venv target is already under LocalAppData, some `py` / cmd flows still inherit fragile behavior.
 */
function venvCreationCwd(root, venvDir) {
  if (process.platform !== "win32") return root;
  const venvParent = path.dirname(path.resolve(venvDir));
  try {
    if (!fs.existsSync(venvParent)) fs.mkdirSync(venvParent, { recursive: true });
  } catch {
    /* ignore */
  }
  if (fs.existsSync(venvParent) && !pathSuggestsWinVenvQuirk(venvParent) && !pathSuggestsOneDrive(venvParent)) {
    return venvParent;
  }
  return process.env.TEMP || os.tmpdir() || root;
}

/**
 * Windows-only: `execFile("py", …, { shell: true })` can exit 0 without creating `.venv`
 * when the path has spaces/`+`. Prefer absolute `python.exe -m venv` from a safe cwd, then cmd + py.
 */
async function createVenvWindows(root, venvDir, venvPy, log) {
  const cwd = venvCreationCwd(root, venvDir);
  log.push(`venv working directory: ${cwd}`);

  const pyExe = resolveWindowsPythonExecutable();
  if (pyExe) {
    log.push(`venv (absolute interpreter): ${pyExe}`);
    try {
      await runCmd(cwd, pyExe, ["-m", "venv", venvDir]);
      if (await waitForFile(venvPy, 12000, 250)) return;
    } catch (e) {
      log.push(e instanceof Error ? e.message : String(e));
    }
  } else {
    log.push("Could not resolve a Windows python.exe (py / python). Install Python or add py to PATH.");
  }

  const comspec = process.env.ComSpec || "cmd.exe";
  const q = cmdQuoteWin(venvDir);
  const cmdLines = [`py -3 -m venv ${q}`, `py -m venv ${q}`];

  for (const line of cmdLines) {
    log.push(`venv (cmd): ${line.replace(venvDir, "<.venv>")}`);
    try {
      const { stdout, stderr } = await execFileAsync(comspec, ["/d", "/s", "/c", line], {
        cwd,
        windowsHide: true,
        maxBuffer: 50 * 1024 * 1024,
      });
      const out = `${stdout || ""}${stderr || ""}`.trim();
      if (out) log.push(out.slice(-2000));
    } catch (e) {
      const out = `${e.stdout || ""}${e.stderr || ""}`.trim();
      if (out) log.push(out.slice(-2000));
      log.push(`venv cmd failed: ${e instanceof Error ? e.message : String(e)}`);
    }
    if (fs.existsSync(venvDir) && (await waitForFile(venvPy, 12000, 250))) return;
  }
}

/**
 * Create `.venv` under repo root, or under LocalAppData when OneDrive / problematic paths apply.
 */
async function createProjectVenv(root, venvPy, log) {
  const venvDir = path.resolve(venvDirectoryPath());
  if (useExternalVenvLayout()) {
    const par = externalVenvParentDir();
    if (par) fs.mkdirSync(par, { recursive: true });
    log.push(
      "Using external virtual environment under LocalAppData (OneDrive, '+' in the repo path, or SCRAPY_GUI_EXTERNAL_VENV=1), not inside the repo folder.",
    );
    log.push(`Target: ${venvDir}`);
  }
  if (fs.existsSync(venvDir) && !fs.existsSync(venvPy)) {
    log.push("Removing incomplete virtual environment (no python.exe) …");
    fs.rmSync(venvDir, { recursive: true, force: true });
    await sleep(400);
  }

  log.push(`Creating virtual environment under ${venvDir} …`);

  if (process.platform === "win32") {
    await createVenvWindows(root, venvDir, venvPy, log);
  } else {
    await runCmd(root, launcherPython(), ["-m", "venv", venvDir]);
  }

  let ready = await waitForFile(venvPy, 90000, 400);
  if (!ready && fs.existsSync(venvDir)) {
    log.push("Interpreter still not visible (common with slow disk). Clearing venv folder and retrying once …");
    fs.rmSync(venvDir, { recursive: true, force: true });
    await sleep(500);
    if (process.platform === "win32") {
      await createVenvWindows(root, venvDir, venvPy, log);
    } else {
      await runCmd(root, launcherPython(), ["-m", "venv", venvDir]);
    }
    ready = await waitForFile(venvPy, 60000, 400);
  }

  if (!fs.existsSync(venvPy)) {
    throw new Error(
      `Venv interpreter still missing: ${venvPy}\n\n${describeVenvDiagnostic(venvPy)}\n\n` +
        "Try: install Python for the current user; if the repo path contains '+', keep the default external venv or rename the folder; or move the repo to e.g. C:\\dev\\scrapy-gui. Use SCRAPY_GUI_FORCE_PROJECT_VENV=1 only when a local .venv is known to work.",
    );
  }
}

let backendProc = null;
let mainWindow = null;

function getRepoRoot() {
  if (app.isPackaged) {
    return path.join(process.resourcesPath, "..");
  }
  return path.join(__dirname, "..");
}

function backendDir() {
  if (app.isPackaged) {
    return path.join(process.resourcesPath, "backend");
  }
  return path.join(__dirname, "..", "backend");
}

function pathSuggestsOneDrive(p) {
  return /onedrive/i.test(String(p));
}

/** `+` in the repo path breaks `python -m venv` / launcher flows on some old Windows setups, but modern Python handles it fine. */
function pathSuggestsWinVenvQuirk(p) {
  return false;
}

/** Keep the venv off synced trees or paths where Windows venv creation fails (OneDrive, '+' in path, …). */
function useExternalVenvLayout() {
  if (process.env.SCRAPY_GUI_FORCE_PROJECT_VENV === "1") return false;
  if (process.env.SCRAPY_GUI_EXTERNAL_VENV === "1") return true;
  if (process.platform !== "win32") return false;
  const root = getRepoRoot();
  return pathSuggestsOneDrive(root) || pathSuggestsWinVenvQuirk(root);
}

/** Why the venv is outside the repo (for UI copy); null when layout is in-repo. */
function venvExternalLayoutReason() {
  if (!useExternalVenvLayout()) return null;
  if (process.env.SCRAPY_GUI_EXTERNAL_VENV === "1") return "forced";
  const root = getRepoRoot();
  if (pathSuggestsOneDrive(root)) return "onedrive";
  if (pathSuggestsWinVenvQuirk(root)) return "plus";
  return "other";
}

function externalVenvParentDir() {
  const base = process.env.LOCALAPPDATA || process.env.USERPROFILE;
  if (!base) return null;
  return path.join(base, "ScrapyGUI", "venvs");
}

function venvDirectoryPath() {
  const root = getRepoRoot();
  if (useExternalVenvLayout()) {
    const parent = externalVenvParentDir();
    if (!parent) return path.join(root, ".venv");
    const id = crypto.createHash("sha256").update(path.resolve(root)).digest("hex").slice(0, 20);
    return path.join(parent, `repo-${id}`);
  }
  return path.join(root, ".venv");
}

function venvPythonPath() {
  const dir = venvDirectoryPath();
  if (process.platform === "win32") {
    return path.join(dir, "Scripts", "python.exe");
  }
  return path.join(dir, "bin", "python");
}

function launcherPython() {
  return process.platform === "win32" ? "py" : "python3";
}

function requirementsPath() {
  return path.join(backendDir(), "requirements.txt");
}

function superWebScrapperCandidates() {
  const root = getRepoRoot();
  const envPath = process.env.SCRAPY_GUI_SUPER_WEB_SCRAPPER_PATH;
  const internal = path.join(root, "backend", "zaintech_scraper");
  const sibling = path.join(path.dirname(root), "Super Web Scrapper");
  const out = [];
  
  if (process.env.SCRAPY_GUI_DISABLE_ZAINTECH === "1") return [];
  
  if (envPath && String(envPath).trim()) out.push(path.resolve(String(envPath).trim()));
  out.push(internal);
  out.push(sibling);
  return out;
}

function resolveSuperWebScrapperFolder() {
  for (const p of superWebScrapperCandidates()) {
    if (fs.existsSync(p) && fs.statSync(p).isDirectory()) return p;
  }
  return superWebScrapperCandidates()[0];
}

function tryPythonImport(pythonRef) {
  if (path.isAbsolute(pythonRef) && !fs.existsSync(pythonRef)) return false;
  const shell = process.platform === "win32" && !path.isAbsolute(pythonRef);
  try {
    execFileSync(pythonRef, ["-c", "import fastapi, uvicorn, scrapy"], {
      encoding: "utf-8",
      windowsHide: true,
      stdio: ["ignore", "pipe", "pipe"],
      timeout: 120000,
      shell,
      cwd: winLauncherCwd(),
    });
    return true;
  } catch {
    return false;
  }
}

/** True when imports succeed (used for first screen + auto-start backend). */
function strictRuntimeReady() {
  const v = venvPythonPath();
  if (fs.existsSync(v) && tryPythonImport(v)) return true;
  const py = launcherPython();
  const r = spawnSync(py, ["-c", "import fastapi, uvicorn, scrapy"], {
    encoding: "utf-8",
    windowsHide: true,
    shell: process.platform === "win32",
    cwd: winLauncherCwd(),
  });
  return r.status === 0;
}

/**
 * Interpreter to run uvicorn. Prefer project venv if the executable exists (even if a quick
 * import probe failed — e.g. slow disk, OneDrive sync) so backend:start works after bootstrap.
 */
function pythonForUvicorn() {
  const v = venvPythonPath();
  if (fs.existsSync(v)) return v;
  const py = launcherPython();
  const r = spawnSync(py, ["-c", "import fastapi, uvicorn, scrapy"], {
    encoding: "utf-8",
    windowsHide: true,
    shell: process.platform === "win32",
    cwd: winLauncherCwd(),
  });
  if (r.status === 0) return py;
  return null;
}

function versionTokensFromLabel(s) {
  const m = String(s).match(/\d+/g);
  return m ? m.map((x) => parseInt(x, 10)) : [];
}

/** Returns 1 if `latest` is newer than `installed`, -1 if older, 0 if equal / incomparable. */
function compareReleaseVersions(installed, latest) {
  const a = versionTokensFromLabel(installed);
  const b = versionTokensFromLabel(latest);
  if (a.length === 0 || b.length === 0) return 0;
  const len = Math.max(a.length, b.length);
  for (let i = 0; i < len; i++) {
    const d = (b[i] ?? 0) - (a[i] ?? 0);
    if (d !== 0) return d > 0 ? 1 : -1;
  }
  return 0;
}

function fetchPypiScrapyLatestVersion(timeoutMs = 12000) {
  return new Promise((resolve, reject) => {
    const req = https.get(
      "https://pypi.org/pypi/scrapy/json",
      {
        timeout: timeoutMs,
        headers: { "User-Agent": "ScrapyGUI-desktop/1.0 (scrapy version check)" },
      },
      (res) => {
        let raw = "";
        res.setEncoding("utf8");
        res.on("data", (c) => (raw += c));
        res.on("end", () => {
          if (res.statusCode !== 200) {
            reject(new Error(`HTTP ${res.statusCode}`));
            return;
          }
          try {
            const j = JSON.parse(raw);
            const v = j?.info?.version;
            if (!v) reject(new Error("missing_version"));
            else resolve(String(v));
          } catch (e) {
            reject(e instanceof Error ? e : new Error(String(e)));
          }
        });
      },
    );
    req.on("error", reject);
    req.on("timeout", () => {
      req.destroy();
      reject(new Error("timeout"));
    });
  });
}

async function probeScrapyAgainstPyPI() {
  const pythonRef = pythonForUvicorn();
  if (!pythonRef) {
    return {
      checked: true,
      noPython: true,
      notInstalled: false,
      installedVersion: null,
      latestVersion: null,
      updateAvailable: false,
      checkError: null,
    };
  }
  const shell = process.platform === "win32" && !path.isAbsolute(pythonRef);
  let installed = null;
  try {
    const { stdout } = await execFileAsync(pythonRef, ["-m", "pip", "show", "scrapy"], {
      encoding: "utf-8",
      windowsHide: true,
      maxBuffer: 2 * 1024 * 1024,
      timeout: 45000,
      shell,
    });
    const m = /^Version:\s*(.+)$/m.exec(stdout);
    if (m) installed = m[1].trim();
  } catch {
    return {
      checked: true,
      noPython: false,
      notInstalled: true,
      installedVersion: null,
      latestVersion: null,
      updateAvailable: false,
      checkError: null,
    };
  }
  if (!installed) {
    return {
      checked: true,
      noPython: false,
      notInstalled: true,
      installedVersion: null,
      latestVersion: null,
      updateAvailable: false,
      checkError: null,
    };
  }
  let latest = null;
  try {
    latest = await fetchPypiScrapyLatestVersion();
  } catch (e) {
    const msg = e instanceof Error ? e.message : String(e);
    return {
      checked: true,
      noPython: false,
      notInstalled: false,
      installedVersion: installed,
      latestVersion: null,
      updateAvailable: false,
      checkError: msg,
    };
  }
  const cmp = compareReleaseVersions(installed, latest);
  return {
    checked: true,
    noPython: false,
    notInstalled: false,
    installedVersion: installed,
    latestVersion: latest,
    updateAvailable: cmp > 0,
    checkError: null,
  };
}

/**
 * Run a subprocess with argv (no shell). Uses execFile so Windows paths with spaces / "+" work.
 */
async function runCmd(cwd, exe, args) {
  const maxBuffer = 50 * 1024 * 1024;
  const shell = process.platform === "win32" && !path.isAbsolute(exe);
  try {
    const { stdout, stderr } = await execFileAsync(exe, args, {
      cwd,
      windowsHide: true,
      maxBuffer,
      shell,
    });
    return `${stdout || ""}${stderr || ""}`;
  } catch (e) {
    const out = `${e.stdout || ""}${e.stderr || ""}${e.message || ""}`;
    throw new Error(`exit ${e.code ?? "?"}: ${out.slice(-4000)}`);
  }
}

function waitForHealth(timeoutMs = 25000) {
  return new Promise((resolve, reject) => {
    const deadline = Date.now() + timeoutMs;
    const tick = () => {
      const req = http.get("http://127.0.0.1:8899/api/health", (res) => {
        res.resume();
        if (res.statusCode === 200) resolve(true);
        else retry();
      });
      req.on("error", () => retry());
      function retry() {
        if (Date.now() > deadline) reject(new Error("API did not become ready in time"));
        else setTimeout(tick, 350);
      }
    };
    tick();
  });
}

function killBackend() {
  if (backendProc && !backendProc.killed) {
    try {
      if (process.platform === "win32" && backendProc.pid) {
        spawn("taskkill", ["/pid", String(backendProc.pid), "/T", "/F"], { shell: true, windowsHide: true });
      } else {
        backendProc.kill("SIGTERM");
      }
    } catch {
      /* ignore */
    }
    backendProc = null;
  }
  // Also kill any orphaned/zombie Python process holding port 8765
  if (process.platform === "win32") {
    try {
      const result = spawnSync("cmd.exe", ["/c", 'for /f "tokens=5" %a in (\'netstat -ano ^| findstr ":8899" ^| findstr "LISTENING"\') do taskkill /PID %a /T /F'], {
        windowsHide: true,
        shell: false,
        encoding: "utf-8",
        timeout: 5000,
      });
      if (result.stdout) console.log("[killBackend] Cleaned zombie on 8765:", result.stdout.trim());
    } catch {
      /* ignore */
    }
  }
}

function startBackend() {
  const python = pythonForUvicorn();
  if (!python) {
    throw new Error("Python runtime is not ready (install step required).");
  }
  killBackend();
  const cwd = backendDir();
  const env = {
    ...process.env,
    SCRAPY_GUI_PYTHON: python,
    PYTHONUNBUFFERED: "1",
  };
  const args = ["-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8899"];
  const winNeedsCmdLine =
    process.platform === "win32" && path.isAbsolute(python) && /[\s+]/.test(python);
  if (winNeedsCmdLine) {
    const quoted = `"${String(python).replace(/"/g, '""')}"`;
    const line = `${quoted} ${args.join(" ")}`;
    backendProc = spawn(line, [], {
      cwd,
      env,
      stdio: "inherit",
      windowsHide: true,
      shell: true,
    });
  } else {
    backendProc = spawn(python, args, {
      cwd,
      env,
      stdio: "inherit",
      windowsHide: true,
      shell: process.platform === "win32" && python === "py",
    });
  }
}

ipcMain.handle("bootstrap:check", async () => {
  const root = getRepoRoot();
  const venvPy = venvPythonPath();
  const req = requirementsPath();
  const hasReq = fs.existsSync(req);
  const venvExists = fs.existsSync(venvPy);
  const pyLauncher = launcherPython();
  const launcherOk =
    spawnSync(pyLauncher, ["-V"], {
      encoding: "utf-8",
      shell: true,
      windowsHide: true,
      cwd: winLauncherCwd(),
    }).status === 0;
  const venvImports = venvExists ? tryPythonImport(venvPy) : false;
  const systemImports = launcherOk ? tryPythonImport(pyLauncher) : false;
  const ready = venvImports || systemImports;
  const scrapy = await probeScrapyAgainstPyPI();
  return {
    repoRoot: root,
    backendDir: backendDir(),
    requirementsPath: req,
    hasRequirementsFile: hasReq,
    venvPython: venvPy,
    venvExists,
    launcherPython: pyLauncher,
    launcherOk,
    runtimeReady: ready,
    superWebScrapper: {
      resolved: resolveSuperWebScrapperFolder(),
      exists: fs.existsSync(resolveSuperWebScrapperFolder()),
    },
    scrapy,
    venvExternalLayout: useExternalVenvLayout(),
    venvExternalReason: venvExternalLayoutReason(),
    autoBootstrapWanted: process.env.SCRAPY_GUI_NO_AUTO_BOOTSTRAP !== "1",
  };
});

ipcMain.handle("bootstrap:ensure", async () => {
  const root = getRepoRoot();
  const venvPy = venvPythonPath();
  const req = requirementsPath();
  const log = [];
  if (!fs.existsSync(req)) {
    throw new Error(`requirements.txt not found at ${req}`);
  }
  if (!fs.existsSync(venvPy)) {
    await createProjectVenv(root, venvPy, log);
  }
  if (!fs.existsSync(venvPy)) {
    throw new Error(
      `Venv interpreter still missing: ${venvPy}\n\n${describeVenvDiagnostic(venvPy)}\n\n` +
        "Try: install Python for the current user; if the repo path contains '+', keep the default external venv or rename the folder; or move the repo to e.g. C:\\dev\\scrapy-gui. Use SCRAPY_GUI_FORCE_PROJECT_VENV=1 only when a local .venv is known to work.",
    );
  }
  log.push("Upgrading pip …");
  await runCmd(root, venvPy, ["-m", "pip", "install", "--upgrade", "pip"]);
  log.push("Installing backend requirements (FastAPI, Scrapy, …) …");
  await runCmd(root, venvPy, ["-m", "pip", "install", "-r", req]);
  log.push("Done.");
  return { ok: true, log: log.join("\n") };
});

ipcMain.handle("bootstrap:wingetPython", async () => {
  if (process.platform !== "win32") {
    return { ok: false, message: "Automatic Python install is only wired for Windows (winget)." };
  }
  try {
    await runCmd(getRepoRoot(), "winget", [
      "install",
      "--id",
      "Python.Python.3.12",
      "-e",
      "--accept-package-agreements",
      "--accept-source-agreements",
    ]);
    return { ok: true, message: "winget finished. You may need to restart the app for py to appear on PATH." };
  } catch (e) {
    return { ok: false, message: e instanceof Error ? e.message : String(e) };
  }
});

ipcMain.handle("backend:start", async () => {
  const python = pythonForUvicorn();
  if (!python) {
    const v = venvPythonPath();
    const hint = fs.existsSync(v)
      ? "Project .venv exists but no working Python was found. Re-run Install from Environment, or move the folder off OneDrive if imports keep failing."
      : "No .venv yet and system Python does not have fastapi, uvicorn, and scrapy. Run Environment setup to create the venv and install requirements.";
    return { ok: false, message: `Runtime not ready. ${hint}` };
  }
  try {
    startBackend();
    await waitForHealth();
    return { ok: true };
  } catch (e) {
    killBackend();
    return { ok: false, message: e instanceof Error ? e.message : String(e) };
  }
});

ipcMain.handle("backend:stop", async () => {
  killBackend();
  return { ok: true };
});

ipcMain.handle("scrapyCompanion:superInfo", async () => {
  const folder = resolveSuperWebScrapperFolder();
  const dist = path.join(folder, "distribution");
  return {
    folder,
    distribution: dist,
    exists: fs.existsSync(folder),
    distExists: fs.existsSync(dist),
    runPs1: path.join(dist, "run.ps1"),
    runBat: path.join(dist, "run.bat"),
  };
});

ipcMain.handle("scrapyCompanion:openFolder", async () => {
  const folder = resolveSuperWebScrapperFolder();
  await shell.openPath(folder);
  return { ok: true };
});

ipcMain.handle("scrapyCompanion:openDistribution", async () => {
  const folder = resolveSuperWebScrapperFolder();
  const dist = path.join(folder, "distribution");
  await shell.openPath(dist);
  return { ok: true };
});

ipcMain.handle("scrapyCompanion:run", async () => {
  const folder = resolveSuperWebScrapperFolder();
  const dist = path.join(folder, "distribution");
  const ps1 = path.join(dist, "run.ps1");
  if (!fs.existsSync(ps1)) {
    return { ok: false, message: `run.ps1 not found: ${ps1}` };
  }
  spawn("powershell.exe", ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1], {
    cwd: dist,
    detached: true,
    stdio: "ignore",
    shell: false,
  }).unref();
  return { ok: true };
});

function initialRoute() {
  return strictRuntimeReady() ? "/" : "/bootstrap";
}

function toHashFragment(route) {
  if (route === "/" || route === "") return "#/";
  const clean = route.startsWith("/") ? route.slice(1) : route;
  return `#/${clean}`;
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1280,
    height: 800,
    minWidth: 1100,
    minHeight: 700,
    backgroundColor: "#0b0f14",
    webPreferences: {
      contextIsolation: true,
      preload: path.join(__dirname, "preload.cjs"),
    },
  });

  const devUrl = process.env.SCRAPY_GUI_VITE_URL || "http://127.0.0.1:5173";
  const indexHtml = path.join(__dirname, "..", "frontend", "dist", "index.html");
  const route = initialRoute();
  const frag = toHashFragment(route);

  mainWindow.webContents.on("did-fail-load", (_e, code, desc, url, isMainFrame) => {
    if (!isMainFrame || code === -3) return;
    showFatal(
      "Scrapy GUI — failed to load page",
      `Code ${code}: ${desc}\n${url}\n\nBuild the UI first: cd frontend && npm run build\n\nLog: ${crashLogPath()}`,
    );
  });

  mainWindow.webContents.on("render-process-gone", (_e, details) => {
    const r = details?.reason || "";
    if (r === "clean-exit") return;
    appendCrashLog(`render-process-gone: ${JSON.stringify(details)}`);
    showFatal("Scrapy GUI — renderer stopped", `Reason: ${r}\nExit: ${details?.exitCode}\n\nLog: ${crashLogPath()}`);
  });

  if (process.env.SCRAPY_GUI_DEV === "1") {
    const base = devUrl.replace(/\/$/, "");
    mainWindow.loadURL(`${base}/${frag}`);
    mainWindow.webContents.openDevTools({ mode: "detach" });
  } else {
    if (!fs.existsSync(indexHtml)) {
      showFatal(
        "Scrapy GUI — missing build",
        `Not found:\n${indexHtml}\n\nFrom the repo root run:\n  cd frontend\n  npm install\n  npm run build\n\nOr run START.cmd (it builds frontend before Electron).`,
      );
      return;
    }
    const fileUrl = pathToFileURL(indexHtml).href;
    mainWindow.loadURL(`${fileUrl}${frag}`);
  }

  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url);
    return { action: "deny" };
  });
}

app.whenReady().then(() => {
  try {
    if (strictRuntimeReady()) {
      startBackend();
    }
  } catch {
    /* backend starts after bootstrap */
  }
  try {
    createWindow();
  } catch (e) {
    showFatal("Scrapy GUI — startup failed", e instanceof Error ? e.stack || e.message : String(e));
  }
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});

app.on("before-quit", () => {
  killBackend();
});
