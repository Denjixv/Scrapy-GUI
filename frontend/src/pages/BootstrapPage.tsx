import { AlertTriangle, CheckCircle2, Loader2, Package, Terminal } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { desktop, isDesktop, type BootstrapCheck } from "@/lib/desktop";
import { useI18n } from "@/i18n/I18nContext";

export function BootstrapPage() {
  const navigate = useNavigate();
  const { t } = useI18n();
  const [check, setCheck] = useState<BootstrapCheck | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [log, setLog] = useState("");

  async function refresh() {
    setErr(null);
    if (!isDesktop() || !desktop()) {
      setCheck(null);
      return;
    }
    try {
      setCheck(await desktop()!.checkRuntime());
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  /**
   * First time this Environment screen sees missing Python deps: same as pressing Ensure.
   * Uses a window-scoped guard so React Strict Mode remounts do not start two installs for the same repo path.
   */
  useEffect(() => {
    if (!check || busy) return;
    if (check.runtimeReady) return;
    if (check.autoBootstrapWanted === false) return;
    if (!check.hasRequirementsFile || !check.launcherOk) return;
    const w = window as unknown as { __scrapyGuiAutoEnsureFor?: string };
    if (w.__scrapyGuiAutoEnsureFor === check.repoRoot) return;
    w.__scrapyGuiAutoEnsureFor = check.repoRoot;
    void onEnsure();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [check, busy]);

  async function onRuntimeReadyContinue() {
    const d = desktop();
    if (!d) return;
    setBusy(true);
    setErr(null);
    try {
      const st = await d.startBackend();
      if (!st.ok) throw new Error(st.message || "startBackend failed");
      const welcomeDone = localStorage.getItem("scrapy_gui_welcome_v1");
      navigate(welcomeDone ? "/" : "/welcome", { replace: true });
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  async function onEnsure() {
    const d = desktop();
    if (!d) return;
    setBusy(true);
    setErr(null);
    setLog("");
    try {
      await d.stopBackend();
      const r = await d.ensureRuntime();
      setLog(r.log);
      await refresh();
      const st = await d.startBackend();
      if (!st.ok) throw new Error(st.message || "startBackend failed");
      const welcomeDone = localStorage.getItem("scrapy_gui_welcome_v1");
      navigate(welcomeDone ? "/" : "/welcome", { replace: true });
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  async function onWinget() {
    const d = desktop();
    if (!d) return;
    setBusy(true);
    setErr(null);
    try {
      const r = await d.installPythonWinget();
      setLog((prev) => `${prev}\n${r.message}`);
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  if (!isDesktop()) {
    return (
      <div className="mx-auto max-w-xl space-y-4 px-4 py-16">
        <div className="flex justify-end">
          <LanguageSwitcher />
        </div>
        <h1 className="text-xl font-semibold">{t("bootstrap.browser_title")}</h1>
        <p className="text-sm text-muted">{t("bootstrap.browser_body")}</p>
        <pre className="rounded-md border border-white/10 bg-black/30 p-3 font-mono text-xs text-zinc-200">
          py -m venv .venv{"\n"}
          .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt{"\n"}
          py -m uvicorn main:app --host 127.0.0.1 --port 8899
        </pre>
        <Button type="button" variant="secondary" onClick={() => navigate("/", { replace: true })}>
          {t("bootstrap.browser_continue")}
        </Button>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6 px-4 py-12">
      <div className="flex justify-end">
        <LanguageSwitcher />
      </div>
      <div className="flex items-start gap-3">
        <Package className="mt-1 h-6 w-6 text-accent" />
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">{t("bootstrap.title")}</h1>
          <p className="mt-1 text-sm text-muted">{t("bootstrap.intro")}</p>
        </div>
      </div>

      {err ? (
        <div className="flex items-start gap-2 rounded-md border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-200">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{err}</span>
        </div>
      ) : null}

      <Card>
        <CardHeader>
          <CardTitle className="text-base">{t("bootstrap.status")}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3 text-sm">
          {!check ? (
            <div className="flex items-center gap-2 text-muted">
              <Loader2 className="h-4 w-4 animate-spin" />
              {t("bootstrap.scanning")}
            </div>
          ) : (
            <ul className="space-y-2">
              <li className="flex items-center gap-2">
                {check.launcherOk ? <CheckCircle2 className="h-4 w-4 text-accent" /> : <AlertTriangle className="h-4 w-4 text-amber-400" />}
                <span>{t("bootstrap.launcher", { py: check.launcherPython })}</span>
              </li>
              <li className="flex items-center gap-2">
                {check.venvExists ? <CheckCircle2 className="h-4 w-4 text-accent" /> : <AlertTriangle className="h-4 w-4 text-amber-400" />}
                <span>{t("bootstrap.venv")}</span>
              </li>
              <li className="flex items-center gap-2">
                {check.runtimeReady ? <CheckCircle2 className="h-4 w-4 text-accent" /> : <AlertTriangle className="h-4 w-4 text-amber-400" />}
                <span>{t("bootstrap.packages")}</span>
              </li>
              {check.scrapy?.checked ? (
                <li className="flex items-start gap-2 border-t border-white/10 pt-2">
                  {check.scrapy.noPython ? (
                    <>
                      <AlertTriangle className="mt-0.5 h-4 w-4 text-muted" />
                      <span className="text-muted">{t("bootstrap.scrapy_skipped")}</span>
                    </>
                  ) : check.scrapy.notInstalled ? (
                    <>
                      <AlertTriangle className="mt-0.5 h-4 w-4 text-amber-400" />
                      <span>{t("bootstrap.scrapy_none")}</span>
                    </>
                  ) : check.scrapy.checkError ? (
                    <>
                      <AlertTriangle className="mt-0.5 h-4 w-4 text-amber-400" />
                      <span>{t("bootstrap.scrapy_pypi_failed", { err: check.scrapy.checkError })}</span>
                    </>
                  ) : check.scrapy.updateAvailable ? (
                    <>
                      <AlertTriangle className="mt-0.5 h-4 w-4 text-amber-400" />
                      <span>
                        {t("bootstrap.scrapy_outdated", {
                          installed: check.scrapy.installedVersion ?? "?",
                          latest: check.scrapy.latestVersion ?? "?",
                        })}
                      </span>
                    </>
                  ) : (
                    <>
                      <CheckCircle2 className="mt-0.5 h-4 w-4 text-accent" />
                      <span>
                        {t("bootstrap.scrapy_ok", {
                          version: check.scrapy.installedVersion ?? "?",
                          latest: check.scrapy.latestVersion ?? "?",
                        })}
                      </span>
                    </>
                  )}
                </li>
              ) : null}
              <li className="mt-3 rounded-md border border-white/10 bg-black/20 p-2 font-mono text-xs text-zinc-300">
                <div>
                  {t("bootstrap.path_repo")} {check.repoRoot}
                </div>
                <div>
                  {t("bootstrap.path_venv")} {check.venvPython}
                </div>
                {check.venvExternalLayout ? (
                  <div className="text-xs text-muted">
                    {t(
                      check.venvExternalReason === "plus"
                        ? "bootstrap.venv_ext_plus"
                        : check.venvExternalReason === "onedrive"
                          ? "bootstrap.venv_ext_onedrive"
                          : check.venvExternalReason === "forced"
                            ? "bootstrap.venv_ext_forced"
                            : "bootstrap.venv_ext_other",
                    )}
                  </div>
                ) : null}
              </li>
            </ul>
          )}
        </CardContent>
      </Card>

      {check && !check.runtimeReady && check.autoBootstrapWanted !== false ? (
        <p className="text-xs text-muted">{t("bootstrap.auto_note")}</p>
      ) : null}

      <div className="flex flex-wrap gap-3">
        {check?.runtimeReady ? (
          <Button type="button" onClick={() => void onRuntimeReadyContinue()} disabled={busy}>
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle2 className="h-4 w-4" />}
            {t("bootstrap.ready_continue")}
          </Button>
        ) : null}
        <Button type="button" onClick={() => void onEnsure()} disabled={busy || !check?.hasRequirementsFile}>
          {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Terminal className="h-4 w-4" />}
          {t("bootstrap.ensure")}
        </Button>
        <Button type="button" variant="secondary" onClick={() => void onWinget()} disabled={busy}>
          {t("bootstrap.winget")}
        </Button>
        <Button type="button" variant="secondary" onClick={() => void refresh()} disabled={busy}>
          {t("bootstrap.rescan")}
        </Button>
      </div>

      {log ? (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">{t("bootstrap.last_log")}</CardTitle>
          </CardHeader>
          <CardContent>
            <pre className="max-h-64 overflow-auto whitespace-pre-wrap rounded-md bg-black/30 p-3 font-mono text-xs text-zinc-200">{log}</pre>
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
