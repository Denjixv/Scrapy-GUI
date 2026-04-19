import { Calendar, CheckCircle, Clock, ExternalLink, Loader2, XCircle } from "lucide-react";
import { useEffect, useState } from "react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useI18n } from "@/i18n/I18nContext";
import { fetchJobs } from "@/lib/api";

type Job = {
  id: string;
  project_id: string;
  project_name: string;
  spider_name: string;
  status: string;
  started_at: string;
  ended_at: string | null;
  stats: Record<string, unknown>;
};

export function JobHistory() {
  const { t } = useI18n();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    void (async () => {
      try {
        const data = await fetchJobs();
        setJobs(data as Job[]);
      } catch (err) {
        console.error("Failed to fetch jobs:", err);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center gap-2 text-muted">
        <Loader2 className="h-5 w-5 animate-spin" />
        {t("common.loading")}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">{t("nav.roadmap.jobs")}</h1>
        <p className="text-sm text-muted">History of all crawl sessions initiated through this GUI.</p>
      </div>

      <div className="grid gap-4">
        {jobs.length === 0 && (
          <Card>
            <CardContent className="py-12 text-center text-muted">
              No jobs found.
            </CardContent>
          </Card>
        )}
        {jobs.map((job) => (
          <Card key={job.id} className="overflow-hidden">
            <CardHeader className="flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-base font-medium">
                {job.project_name} / <span className="text-accent">{job.spider_name}</span>
              </CardTitle>
              <div className="flex items-center gap-2">
                {job.status === "finished" ? (
                  <span className="flex items-center gap-1 text-xs font-semibold text-green-400">
                    <CheckCircle className="h-3 w-3" />
                    Finished
                  </span>
                ) : job.status === "running" ? (
                  <span className="flex items-center gap-1 text-xs font-semibold text-blue-400">
                    <Loader2 className="h-3 w-3 animate-spin" />
                    Running
                  </span>
                ) : (
                  <span className="flex items-center gap-1 text-xs font-semibold text-red-400">
                    <XCircle className="h-3 w-3" />
                    {job.status}
                  </span>
                )}
              </div>
            </CardHeader>
            <CardContent>
              <div className="flex flex-wrap gap-x-6 gap-y-2 text-xs text-muted">
                <div className="flex items-center gap-1">
                  <Clock className="h-3 w-3" />
                  ID: {job.id.slice(0, 8)}
                </div>
                <div className="flex items-center gap-1">
                  <Calendar className="h-3 w-3" />
                  {new Date(job.started_at).toLocaleString()}
                </div>
                {job.ended_at && (
                  <div className="flex items-center gap-1">
                    <ExternalLink className="h-3 w-3" />
                    Runtime: {Math.round((new Date(job.ended_at).getTime() - new Date(job.started_at).getTime()) / 1000)}s
                  </div>
                )}
              </div>
              
              {job.stats && Object.keys(job.stats).length > 0 && (
                <div className="mt-4 grid grid-cols-2 gap-2 rounded-md bg-white/5 p-3 sm:grid-cols-4">
                  <StatItem label="Items" value={String(job.stats["item_scraped_count"] || 0)} />
                  <StatItem label="Requests" value={String(job.stats["downloader/request_count"] || 0)} />
                  <StatItem label="Errors" value={String(job.stats["log_count/ERROR"] || 0)} />
                  <StatItem label="Pages/min" value={String(job.stats["downloader/response_count"] ? Math.round((Number(job.stats["downloader/response_count"]) / ((new Date(job.ended_at || Date.now()).getTime() - new Date(job.started_at).getTime()) / 60000)) * 10) / 10 : 0)} />
                </div>
              )}
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}

function StatItem({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-[10px] uppercase tracking-wider text-muted">{label}</div>
      <div className="text-sm font-semibold">{value}</div>
    </div>
  );
}
