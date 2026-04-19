import { AlertTriangle, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { desktop, isDesktop, type ScrapyVersionCheck } from "@/lib/desktop";
import { useI18n } from "@/i18n/I18nContext";

/** On mount, compares installed Scrapy to PyPI and shows a banner when an update exists (desktop only). */
export function ScrapyUpdateBanner() {
  const { t } = useI18n();
  const [scrapy, setScrapy] = useState<ScrapyVersionCheck | null>(null);
  const [dismissed, setDismissed] = useState(false);

  useEffect(() => {
    if (!isDesktop()) return;
    let cancelled = false;
    void (async () => {
      try {
        const c = await desktop()!.checkRuntime();
        if (!cancelled) setScrapy(c.scrapy ?? null);
      } catch {
        /* ignore */
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  if (!scrapy?.updateAvailable || dismissed) return null;

  return (
    <div
      className="mb-4 flex flex-wrap items-center gap-3 rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-sm text-amber-100"
      role="status"
    >
      <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden />
      <span className="min-w-0 flex-1">
        {t("scrapyUpdate.banner", {
          installed: scrapy.installedVersion ?? "?",
          latest: scrapy.latestVersion ?? "?",
        })}
      </span>
      <Button type="button" variant="secondary" size="sm" asChild>
        <Link to="/bootstrap">{t("scrapyUpdate.open_env")}</Link>
      </Button>
      <Button
        type="button"
        variant="ghost"
        size="sm"
        className="shrink-0"
        onClick={() => setDismissed(true)}
        aria-label={t("scrapyUpdate.dismiss")}
      >
        <X className="h-4 w-4" />
      </Button>
    </div>
  );
}
