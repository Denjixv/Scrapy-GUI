import { Pause, Play, Trash2 } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { useI18n } from "@/i18n/I18nContext";
import { logsWebSocketUrl } from "@/lib/api";
import { cn } from "@/lib/utils";

type Props = {
  jobId: string | null;
};

function colorForLine(line: string): string {
  if (line.includes(" ERROR ")) return "text-red-400";
  if (line.includes(" WARNING ")) return "text-amber-300";
  if (line.includes(" DEBUG ")) return "text-zinc-500";
  if (line.includes(" INFO ")) return "text-sky-300";
  return "text-zinc-200";
}

export function LiveLogPanel({ jobId }: Props) {
  const { t } = useI18n();
  const [lines, setLines] = useState<string[]>([]);
  const [pauseScroll, setPauseScroll] = useState(false);
  const buffer = useRef<string[]>([]);
  const raf = useRef<number | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    setLines([]);
    buffer.current = [];
    if (!jobId) return;

    const ws = new WebSocket(logsWebSocketUrl());

    ws.addEventListener("open", () => {
      ws.send(JSON.stringify({ job_id: jobId }));
    });

    ws.addEventListener("message", (ev) => {
      buffer.current.push(String(ev.data));
      if (raf.current != null) return;
      raf.current = window.requestAnimationFrame(() => {
        raf.current = null;
        const chunk = buffer.current.splice(0, buffer.current.length);
        if (chunk.length) setLines((prev) => [...prev, ...chunk].slice(-5000));
      });
    });

    return () => {
      ws.close();
      if (raf.current != null) cancelAnimationFrame(raf.current);
    };
  }, [jobId]);

  useEffect(() => {
    if (!pauseScroll) bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [lines.length, pauseScroll]);

  const header = useMemo(
    () => (jobId ? t("liveLog.job", { id: jobId.slice(0, 8) }) : t("liveLog.no_job")),
    [jobId, t],
  );

  return (
    <div className="flex h-full min-h-[320px] flex-col rounded-lg border border-white/10 bg-black/30">
      <div className="flex items-center justify-between gap-2 border-b border-white/10 px-3 py-2">
        <div className="text-sm font-medium text-foreground">{t("liveLog.title")}</div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-muted">{header}</span>
          <Button
            type="button"
            variant="secondary"
            size="icon"
            onClick={() => setPauseScroll((p) => !p)}
            title={pauseScroll ? t("liveLog.resume") : t("liveLog.pause")}
          >
            {pauseScroll ? <Play className="h-4 w-4" /> : <Pause className="h-4 w-4" />}
          </Button>
          <Button type="button" variant="secondary" size="icon" onClick={() => setLines([])} title={t("liveLog.clear")}>
            <Trash2 className="h-4 w-4" />
          </Button>
        </div>
      </div>
      <pre className="flex-1 overflow-auto p-3 font-mono text-xs leading-relaxed">
        {lines.map((ln, i) => (
          <div key={`${i}-${ln.slice(0, 24)}`} className={cn("whitespace-pre-wrap break-all", colorForLine(ln))}>
            {ln}
          </div>
        ))}
        <div ref={bottomRef} />
      </pre>
    </div>
  );
}
