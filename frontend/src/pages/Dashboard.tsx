import { FolderPlus, LayoutGrid, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useI18n } from "@/i18n/I18nContext";
import { createProject, fetchProjects, type Project } from "@/lib/api";

export function Dashboard() {
  const { t, locale } = useI18n();
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const dateLocale = locale === "ar" ? "ar-EG" : "en-US";

  async function refresh() {
    setLoading(true);
    setError(null);
    try {
      setProjects(await fetchProjects());
    } catch (e) {
      setError(e instanceof Error ? e.message : t("dashboard.load_failed"));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  async function onCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await createProject(name.trim());
      setName("");
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : t("dashboard.create_failed"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">{t("dashboard.title")}</h1>
          <p className="mt-1 text-sm text-muted">{t("dashboard.subtitle")}</p>
        </div>
        <Button type="button" variant="secondary" onClick={() => void refresh()} disabled={loading}>
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : t("common.refresh")}
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <FolderPlus className="h-4 w-4 text-accent" />
            {t("dashboard.new_project")}
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form className="flex flex-col gap-3 sm:flex-row sm:items-end" onSubmit={onCreate}>
            <div className="flex-1 space-y-2">
              <Label htmlFor="pname">{t("dashboard.project_name")}</Label>
              <Input id="pname" value={name} onChange={(e) => setName(e.target.value)} placeholder={t("dashboard.placeholder")} />
            </div>
            <Button type="submit" disabled={busy}>
              {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : t("dashboard.create_btn")}
            </Button>
          </form>
          {error ? <p className="mt-3 text-sm text-red-400">{error}</p> : null}
        </CardContent>
      </Card>

      <div>
        <div className="mb-3 flex items-center gap-2 text-sm font-medium text-muted">
          <LayoutGrid className="h-4 w-4" />
          {t("dashboard.recent")}
        </div>
        {loading ? (
          <div className="flex items-center gap-2 text-sm text-muted">
            <Loader2 className="h-4 w-4 animate-spin" />
            {t("common.loading")}
          </div>
        ) : projects.length === 0 ? (
          <p className="text-sm text-muted">{t("dashboard.empty")}</p>
        ) : (
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {projects.map((p) => (
              <Link key={p.id} to={`/project/${p.id}`} className="group rounded-lg border border-white/10 bg-card p-4 transition hover:border-accent/40 hover:bg-white/[0.03]">
                <div className="text-sm font-semibold text-foreground group-hover:text-accent">{p.name}</div>
                <div className="mt-1 truncate font-mono text-xs text-muted">{p.path}</div>
                <div className="mt-3 text-xs text-muted">
                  {t("common.created")} {new Date(p.created_at).toLocaleString(dateLocale)}
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
