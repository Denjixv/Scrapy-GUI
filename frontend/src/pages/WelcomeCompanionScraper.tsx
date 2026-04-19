import { ExternalLink, FolderOpen, LayoutDashboard, Loader2, Play, Sparkles } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { ScrapyUpdateBanner } from "@/components/ScrapyUpdateBanner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { desktop, isDesktop, type SuperInfo } from "@/lib/desktop";
import { useI18n } from "@/i18n/I18nContext";

export function WelcomeCompanionScraper() {
  const navigate = useNavigate();
  const { t } = useI18n();
  const [info, setInfo] = useState<SuperInfo | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const alreadyOnboarded = typeof localStorage !== "undefined" && Boolean(localStorage.getItem("scrapy_gui_welcome_v1"));

  useEffect(() => {
    if (!isDesktop() || !desktop()) return;
    void (async () => {
      try {
        setInfo(await desktop()!.getSuperWebScrapperInfo());
      } catch {
        setInfo(null);
      }
    })();
  }, []);

  function enterGui() {
    localStorage.setItem("scrapy_gui_welcome_v1", "1");
    navigate("/dashboard", { replace: true });
  }

  async function openFolder(kind: "root" | "dist") {
    const d = desktop();
    if (!d) return;
    setBusy(true);
    setMsg(null);
    try {
      if (kind === "root") await d.openSuperFolder();
      else await d.openSuperDistribution();
    } catch (e) {
      setMsg(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  async function runSuper() {
    const d = desktop();
    if (!d) return;
    setBusy(true);
    setMsg(null);
    try {
      const r = await d.runSuperWebScrapper();
      if (!r.ok) setMsg(r.message || t("welcome.run_failed"));
      else setMsg(t("welcome.run_ok"));
    } catch (e) {
      setMsg(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-8 px-4 py-12">
      <div className="flex justify-end">
        <LanguageSwitcher />
      </div>
      <div className="flex items-start gap-3">
        <Sparkles className="mt-1 h-7 w-7 text-accent" />
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">{t("welcome.title")}</h1>
          <p className="mt-2 text-sm text-muted">{t("welcome.intro")}</p>
        </div>
      </div>

      <ScrapyUpdateBanner />

      {msg ? <div className="rounded-md border border-white/10 bg-white/[0.04] px-3 py-2 text-sm text-zinc-200">{msg}</div> : null}

      <div className="grid gap-4 md:grid-cols-2">
        <Card className="border-accent/25 bg-accent/[0.04]">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <LayoutDashboard className="h-4 w-4 text-accent" />
              {t("welcome.scrapy_card_title")}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm text-muted">
            <p>{t("welcome.scrapy_card_body")}</p>
            <Button type="button" onClick={enterGui} disabled={busy}>
              {t("welcome.enter_app")}
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <ExternalLink className="h-4 w-4 text-sky-300" />
              {t("welcome.super_title")}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm text-muted">
            {!isDesktop() ? (
              <p>{t("welcome.super_browser")}</p>
            ) : !info ? (
              <div className="flex items-center gap-2">
                <Loader2 className="h-4 w-4 animate-spin" />
                {t("welcome.resolving")}
              </div>
            ) : (
              <>
                <p className="font-mono text-xs text-zinc-300">{info.folder}</p>
                <div className="flex flex-wrap gap-2">
                  <Button type="button" variant="secondary" size="sm" onClick={() => void openFolder("root")} disabled={busy}>
                    <FolderOpen className="h-4 w-4" />
                    {t("welcome.open_folder")}
                  </Button>
                  <Button type="button" variant="secondary" size="sm" onClick={() => void openFolder("dist")} disabled={busy}>
                    {t("welcome.open_dist")}
                  </Button>
                  <Button type="button" size="sm" onClick={() => navigate("/zaintech-scraper")} disabled={busy}>
                    <Sparkles className="h-4 w-4" />
                    Open Integrated ZainTech Engine
                  </Button>
                </div>
              </>
            )}
          </CardContent>
        </Card>
      </div>

      {alreadyOnboarded ? (
        <div className="flex justify-center">
          <Button type="button" variant="secondary" onClick={() => navigate("/", { replace: true })}>
            {t("welcome.back_dashboard")}
          </Button>
        </div>
      ) : null}
      <p className="text-center text-xs text-muted">{t("welcome.footer")}</p>
    </div>
  );
}
