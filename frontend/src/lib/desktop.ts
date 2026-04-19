export type ScrapyVersionCheck = {
  checked: boolean;
  noPython: boolean;
  notInstalled: boolean;
  installedVersion: string | null;
  latestVersion: string | null;
  updateAvailable: boolean;
  checkError: string | null;
};

export type BootstrapCheck = {
  repoRoot: string;
  backendDir: string;
  requirementsPath: string;
  hasRequirementsFile: boolean;
  venvPython: string;
  venvExists: boolean;
  launcherPython: string;
  launcherOk: boolean;
  runtimeReady: boolean;
  superWebScrapper: { resolved: string; exists: boolean };
  scrapy: ScrapyVersionCheck;
  /** True when venv lives under LocalAppData instead of repo `.venv` (OneDrive). */
  venvExternalLayout?: boolean;
  /** When `venvExternalLayout`: why (UI hint). */
  venvExternalReason?: "forced" | "onedrive" | "plus" | "other" | null;
  /** If false, Environment page will not auto-run install (set `SCRAPY_GUI_NO_AUTO_BOOTSTRAP=1`). */
  autoBootstrapWanted?: boolean;
};

export type SuperInfo = {
  folder: string;
  distribution: string;
  exists: boolean;
  distExists: boolean;
  runPs1: string;
  runBat: string;
};

export type ScrapyGuiDesktop = {
  checkRuntime: () => Promise<BootstrapCheck>;
  ensureRuntime: () => Promise<{ ok: boolean; log: string }>;
  installPythonWinget: () => Promise<{ ok: boolean; message: string }>;
  startBackend: () => Promise<{ ok: boolean; message?: string }>;
  stopBackend: () => Promise<{ ok: boolean }>;
  getSuperWebScrapperInfo: () => Promise<SuperInfo>;
  openSuperFolder: () => Promise<{ ok: boolean }>;
  openSuperDistribution: () => Promise<{ ok: boolean }>;
  runSuperWebScrapper: () => Promise<{ ok: boolean; message?: string }>;
};

export function isDesktop(): boolean {
  return typeof window !== "undefined" && Boolean((window as unknown as { scrapyGui?: ScrapyGuiDesktop }).scrapyGui);
}

export function desktop(): ScrapyGuiDesktop | null {
  if (!isDesktop()) return null;
  return (window as unknown as { scrapyGui: ScrapyGuiDesktop }).scrapyGui;
}

declare global {
  interface Window {
    scrapyGui?: ScrapyGuiDesktop;
  }
}
