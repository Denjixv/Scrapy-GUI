import { ArrowLeft, Loader2, Play, Plus, Square } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { LiveLogPanel } from "@/components/LiveLogPanel";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useI18n } from "@/i18n/I18nContext";
import {
  fetchProjects,
  fetchSettings,
  genspider,
  listSpiders,
  saveOverlay,
  startCrawl,
  stopCrawl,
  type Project,
} from "@/lib/api";

const OVERLAY_KEYS = [
  { key: "CONCURRENT_REQUESTS", label: "CONCURRENT_REQUESTS", type: "number" as const },
  { key: "DOWNLOAD_DELAY", label: "DOWNLOAD_DELAY", type: "number" as const },
  { key: "ROBOTSTXT_OBEY", label: "ROBOTSTXT_OBEY", type: "bool" as const },
  { key: "USER_AGENT", label: "USER_AGENT", type: "text" as const },
];

export function ProjectView() {
  const { id } = useParams();
  const { t } = useI18n();
  const [project, setProject] = useState<Project | null>(null);
  const [spiders, setSpiders] = useState<string[]>([]);
  const [spider, setSpider] = useState("");
  const [logLevel, setLogLevel] = useState("INFO");
  const [jobId, setJobId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [gsName, setGsName] = useState("");
  const [gsDomain, setGsDomain] = useState("example.com");
  const [gsTpl, setGsTpl] = useState("basic");

  const [settingsPy, setSettingsPy] = useState("");
  const [overlay, setOverlay] = useState<Record<string, string>>({});

  const title = useMemo(() => project?.name ?? t("project.default_title"), [project, t]);

  useEffect(() => {
    if (!id) return;
    void (async () => {
      const all = await fetchProjects();
      const p = all.find((x) => x.id === id) ?? null;
      setProject(p);
    })();
  }, [id]);

  useEffect(() => {
    if (!id) return;
    void (async () => {
      try {
        setSpiders(await listSpiders(id));
      } catch {
        setSpiders([]);
      }
    })();
  }, [id, project]);

  useEffect(() => {
    if (!id) return;
    void (async () => {
      try {
        const s = await fetchSettings(id);
        setSettingsPy(s.settings_py);
        const o: Record<string, string> = {};
        for (const row of OVERLAY_KEYS) {
          const v = s.overlay[row.key];
          o[row.key] = v === undefined || v === null ? "" : String(v);
        }
        setOverlay(o);
      } catch {
        setSettingsPy("");
      }
    })();
  }, [id]);

  async function onRun() {
    if (!id || !spider) return;
    setBusy(true);
    setError(null);
    try {
      const { job_id } = await startCrawl(id, spider, logLevel);
      setJobId(job_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : t("project.run_failed"));
    } finally {
      setBusy(false);
    }
  }

  async function onStop() {
    if (!jobId) return;
    setBusy(true);
    try {
      await stopCrawl(jobId);
    } catch (e) {
      setError(e instanceof Error ? e.message : t("project.stop_failed"));
    } finally {
      setBusy(false);
    }
  }

  async function onGenSpider(e: React.FormEvent) {
    e.preventDefault();
    if (!id || !gsName.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await genspider(id, gsName.trim(), gsDomain.trim() || "example.com", gsTpl);
      setGsName("");
      setSpiders(await listSpiders(id));
    } catch (err) {
      setError(err instanceof Error ? err.message : t("project.gen_failed"));
    } finally {
      setBusy(false);
    }
  }

  async function onSaveOverlay(e: React.FormEvent) {
    e.preventDefault();
    if (!id) return;
    setBusy(true);
    setError(null);
    try {
      const payload: Record<string, unknown> = {};
      for (const row of OVERLAY_KEYS) {
        const raw = overlay[row.key]?.trim() ?? "";
        if (!raw) continue;
        if (row.type === "number") payload[row.key] = Number(raw);
        else if (row.type === "bool") payload[row.key] = raw === "true" || raw === "1" || raw === "True";
        else payload[row.key] = raw;
      }
      await saveOverlay(id, payload);
    } catch (err) {
      setError(err instanceof Error ? err.message : t("project.save_failed"));
    } finally {
      setBusy(false);
    }
  }

  if (!id) return <p className="text-sm text-muted">{t("project.missing_id")}</p>;
  if (!project) {
    return (
      <div className="flex items-center gap-2 text-sm text-muted">
        <Loader2 className="h-4 w-4 animate-spin" />
        {t("project.loading")}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Button asChild variant="secondary" size="icon">
            <Link to="/" title={t("project.back_title")}>
              <ArrowLeft className="h-4 w-4" />
            </Link>
          </Button>
          <div>
            <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
            <p className="mt-1 truncate font-mono text-xs text-muted">{project.path}</p>
          </div>
        </div>
      </div>

      {error ? <div className="rounded-md border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-200">{error}</div> : null}

      <div className="grid gap-6 xl:grid-cols-[1fr_420px]">
        <Tabs defaultValue="run">
          <TabsList>
            <TabsTrigger value="run">{t("project.run")}</TabsTrigger>
            <TabsTrigger value="spiders">{t("project.spiders")}</TabsTrigger>
            <TabsTrigger value="settings">{t("project.settings")}</TabsTrigger>
          </TabsList>

          <TabsContent value="run">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">{t("project.crawl")}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-2">
                    <Label>{t("project.spider")}</Label>
                    <select
                      className="flex h-9 w-full rounded-md border border-white/10 bg-card px-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                      value={spider}
                      onChange={(e) => setSpider(e.target.value)}
                    >
                      <option value="">{t("project.select_spider")}</option>
                      {spiders.map((s) => (
                        <option key={s} value={s}>
                          {s}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-2">
                    <Label>{t("project.log_level")}</Label>
                    <select
                      className="flex h-9 w-full rounded-md border border-white/10 bg-card px-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                      value={logLevel}
                      onChange={(e) => setLogLevel(e.target.value)}
                    >
                      {["DEBUG", "INFO", "WARNING", "ERROR"].map((l) => (
                        <option key={l} value={l}>
                          {l}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
                <div className="flex gap-2">
                  <Button type="button" onClick={() => void onRun()} disabled={busy || !spider}>
                    {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
                    {t("project.run_spider")}
                  </Button>
                  {jobId && (
                    <Button type="button" variant="destructive" onClick={() => void onStop()} disabled={busy}>
                      <Square className="h-4 w-4" />
                      Stop
                    </Button>
                  )}
                </div>
                <p className="text-xs text-muted">{t("project.run_hint")}</p>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="spiders">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">{t("project.gen_spider")}</CardTitle>
              </CardHeader>
              <CardContent>
                <form className="grid gap-4 md:grid-cols-2" onSubmit={onGenSpider}>
                  <div className="space-y-2">
                    <Label>{t("project.name")}</Label>
                    <Input value={gsName} onChange={(e) => setGsName(e.target.value)} placeholder="my_spider" />
                  </div>
                  <div className="space-y-2">
                    <Label>{t("project.domain")}</Label>
                    <Input value={gsDomain} onChange={(e) => setGsDomain(e.target.value)} placeholder="example.com" />
                  </div>
                  <div className="space-y-2">
                    <Label>{t("project.template")}</Label>
                    <select
                      className="flex h-9 w-full rounded-md border border-white/10 bg-card px-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                      value={gsTpl}
                      onChange={(e) => setGsTpl(e.target.value)}
                    >
                      <option value="basic">basic</option>
                      <option value="crawl">crawl</option>
                      <option value="xmlfeed">xmlfeed</option>
                      <option value="csvfeed">csvfeed</option>
                    </select>
                  </div>
                  <div className="flex items-end">
                    <Button type="submit" disabled={busy}>
                      <Plus className="h-4 w-4" />
                      {t("project.genspider")}
                    </Button>
                  </div>
                </form>

                <div className="mt-8 space-y-3">
                  <Label>{t("project.existing_spiders")}</Label>
                  <div className="grid gap-2">
                    {spiders.map((s) => (
                      <div
                        key={s}
                        className="flex items-center justify-between rounded-md border border-white/5 bg-white/5 px-3 py-2"
                      >
                        <span className="text-sm font-medium">{s}</span>
                        <Button asChild variant="ghost" size="sm">
                          <Link to={`/project/${id}/editor?name=${s}`}>{t("project.edit")}</Link>
                        </Button>
                      </div>
                    ))}
                    {spiders.length === 0 && (
                      <p className="py-4 text-center text-xs text-muted">{t("project.no_spiders")}</p>
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="settings">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">{t("project.overlay_title")}</CardTitle>
              </CardHeader>
              <CardContent>
                <form className="space-y-4" onSubmit={onSaveOverlay}>
                  <div className="grid gap-4 md:grid-cols-2">
                    {OVERLAY_KEYS.map((row) => (
                      <div key={row.key} className="space-y-2">
                        <Label htmlFor={row.key}>{row.label}</Label>
                        {row.type === "bool" ? (
                          <select
                            id={row.key}
                            className="flex h-9 w-full rounded-md border border-white/10 bg-card px-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                            value={overlay[row.key] ?? ""}
                            onChange={(e) => setOverlay((o) => ({ ...o, [row.key]: e.target.value }))}
                          >
                            <option value="">{t("project.omit")}</option>
                            <option value="true">true</option>
                            <option value="false">false</option>
                          </select>
                        ) : (
                          <Input
                            id={row.key}
                            value={overlay[row.key] ?? ""}
                            onChange={(e) => setOverlay((o) => ({ ...o, [row.key]: e.target.value }))}
                            placeholder={row.type === "number" ? t("project.number_placeholder") : ""}
                          />
                        )}
                      </div>
                    ))}
                  </div>
                  <Button type="submit" variant="secondary" disabled={busy}>
                    {t("project.save_overlay")}
                  </Button>
                </form>
                <div className="mt-8 space-y-2">
                  <Label>{t("project.settings_readonly")}</Label>
                  <textarea
                    className="h-56 w-full resize-y rounded-md border border-white/10 bg-black/20 p-3 font-mono text-xs text-zinc-200"
                    readOnly
                    value={settingsPy}
                  />
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>

        <div className="min-h-[420px]">
          <LiveLogPanel jobId={jobId} />
        </div>
      </div>
    </div>
  );
}
