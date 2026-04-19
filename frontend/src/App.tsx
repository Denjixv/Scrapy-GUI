import {
  Bug,
  LayoutDashboard,
  Package,
  Sparkles,
} from "lucide-react";
import { useEffect } from "react";
import { NavLink, Outlet, Route, Routes, useNavigate } from "react-router-dom";

import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { ScrapyUpdateBanner } from "@/components/ScrapyUpdateBanner";
import { cn } from "@/lib/utils";
import { useI18n } from "@/i18n/I18nContext";
import { AiChat } from "@/pages/AiChat";
import { BootstrapPage } from "@/pages/BootstrapPage";
import { Dashboard } from "@/pages/Dashboard";
import { JobHistory } from "@/pages/JobHistory";
import { ProjectView } from "@/pages/ProjectView";
import { RoadmapPage } from "@/pages/RoadmapPage";
import { SpiderEditor } from "@/pages/SpiderEditor";
import { ZainTechScraper } from "@/pages/ZainTechScraper";
import { SelectorsPlayground } from "@/pages/SelectorsPlayground";
import { ScrapyShell } from "@/pages/ScrapyShell";
import { GlobalSettings } from "@/pages/GlobalSettings";
import { ScrapydManager } from "@/pages/ScrapydManager";
import { CrawlScheduler } from "@/pages/CrawlScheduler";
import { PipelinesManager } from "@/pages/PipelinesManager";
import { Benchmarking } from "@/pages/Benchmarking";
import { RequestInspector } from "@/pages/RequestInspector";
import { TelnetBridge } from "@/pages/TelnetBridge";
import { DistributedCrawl } from "@/pages/DistributedCrawl";
import { RenderingSettings } from "@/pages/RenderingSettings";

const ROADMAP_LINKS: { to: string; labelKey: string }[] = [
  { to: "/scrapy-shell", labelKey: "nav.roadmap.shell" },
  { to: "/ai-assistant", labelKey: "nav.ai_assistant" },
  { to: "/selectors-playground", labelKey: "nav.playground" },
  { to: "/global-settings", labelKey: "nav.roadmap.settings_full" },
  { to: "/jobs", labelKey: "nav.roadmap.jobs" },
  { to: "/benchmarking", labelKey: "nav.roadmap.bench" },
  { to: "/pipelines", labelKey: "nav.roadmap.pipelines" },
  { to: "/telnet-bridge", labelKey: "nav.roadmap.telnet" },
  { to: "/scheduler", labelKey: "nav.roadmap.schedule" },
  { to: "/scrapyd-manager", labelKey: "nav.roadmap.scrapyd" },
  { to: "/request-inspector", labelKey: "nav.roadmap.requests" },
  { to: "/rendering-settings", labelKey: "nav.roadmap.rendering" },
  { to: "/distributed-crawl", labelKey: "nav.roadmap.distributed" },
];

function ShellLayout() {
  const navigate = useNavigate();
  const { t } = useI18n();

  useEffect(() => {
    // Companion removed in favor of ZainTech MFA
  }, [navigate]);

  return (
    <div className="min-h-screen bg-background">
      <div className="mx-auto flex max-w-[1600px] gap-6 px-4 py-6 lg:px-8">
        <aside className="hidden w-60 shrink-0 lg:block">
          <div className="sticky top-6 max-h-[calc(100vh-3rem)] space-y-6 overflow-y-auto pr-1">
            <div className="flex items-center gap-2 px-2">
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-accent/15 text-accent">
                <Bug className="h-5 w-5" />
              </div>
              <div className="min-w-0 flex-1">
                <div className="text-sm font-semibold leading-none">Scrapy GUI</div>
                <div className="mt-1 text-xs text-muted">{t("app.subtitle")}</div>
              </div>
            </div>
            <LanguageSwitcher className="px-2" />
            <nav className="space-y-1">
              <NavLink
                to="/dashboard"
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-2 rounded-md px-3 py-2 text-sm transition hover:bg-white/5",
                    isActive ? "bg-white/5 text-accent" : "text-muted",
                  )
                }
              >
                <LayoutDashboard className="h-4 w-4" />
                {t("nav.dashboard")}
              </NavLink>
              <NavLink
                to="/zaintech-scraper"
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-2 rounded-md px-3 py-2 text-sm transition hover:bg-white/5",
                    isActive ? "bg-white/5 text-accent" : "text-muted",
                  )
                }
              >
                <Sparkles className="h-4 w-4" />
                {t("nav.zaintech_engine")}
              </NavLink>
              <NavLink
                to="/bootstrap"
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-2 rounded-md px-3 py-2 text-sm transition hover:bg-white/5",
                    isActive ? "bg-white/5 text-accent" : "text-muted",
                  )
                }
              >
                <Package className="h-4 w-4" />
                {t("nav.environment")}
              </NavLink>
            </nav>
            <div className="space-y-2 px-2">
              <div className="text-xs font-semibold uppercase tracking-wide text-muted">{t("nav.roadmap_group")}</div>
              <div className="space-y-0.5 border-s border-white/10 ps-2">
                {ROADMAP_LINKS.map((l) => (
                  <NavLink
                    key={l.to}
                    to={l.to}
                    className={({ isActive }) =>
                      cn(
                        "block rounded px-2 py-1 text-xs transition hover:bg-white/5",
                        isActive ? "text-accent" : "text-muted",
                      )
                    }
                  >
                    {t(l.labelKey)}
                  </NavLink>
                ))}
              </div>
            </div>
            <div className="px-2 text-xs text-muted">
              <span className="font-mono text-accent">#00A651</span> — {t("app.accent")}
            </div>
          </div>
        </aside>
        <main className="min-w-0 flex-1">
          <div className="mb-4 flex justify-end lg:hidden">
            <LanguageSwitcher />
          </div>
          <ScrapyUpdateBanner />
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/bootstrap" element={<BootstrapPage />} />

      <Route element={<ShellLayout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/project/:id" element={<ProjectView />} />
        <Route path="/project/:id/editor" element={<SpiderEditor />} />
        <Route path="/scrapy-shell" element={<ScrapyShell />} />
        <Route path="/ai-assistant" element={<AiChat />} />
        <Route path="/selectors-playground" element={<SelectorsPlayground />} />
        <Route path="/global-settings" element={<GlobalSettings />} />
        <Route path="/scrapyd-manager" element={<ScrapydManager />} />
        <Route path="/scheduler" element={<CrawlScheduler />} />
        <Route path="/pipelines" element={<PipelinesManager />} />
        <Route path="/benchmarking" element={<Benchmarking />} />
        <Route path="/request-inspector" element={<RequestInspector />} />
        <Route path="/telnet-bridge" element={<TelnetBridge />} />
        <Route path="/distributed-crawl" element={<DistributedCrawl />} />
        <Route path="/rendering-settings" element={<RenderingSettings />} />
        <Route path="/jobs" element={<JobHistory />} />
        <Route path="/zaintech-scraper" element={<ZainTechScraper />} />
        <Route path="/roadmap/:slug" element={<RoadmapPage />} />
      </Route>
    </Routes>
  );
}
