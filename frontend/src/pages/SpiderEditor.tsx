import { Editor } from "@monaco-editor/react";
import { ArrowLeft, Loader2, Save } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { useI18n } from "@/i18n/I18nContext";
import { fetchSpider, saveSpider } from "@/lib/api";

export function SpiderEditor() {
  const { id } = useParams(); // project id
  const [searchParams] = useSearchParams();
  const spiderName = searchParams.get("name") || "";
  const { t } = useI18n();

  const [code, setCode] = useState("");
  const [path, setPath] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id || !spiderName) return;
    void (async () => {
      setLoading(true);
      try {
        const res = await fetchSpider(id, spiderName);
        setCode(res.code);
        setPath(res.path);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load spider");
      } finally {
        setLoading(false);
      }
    })();
  }, [id, spiderName]);

  async function onSave() {
    if (!id || !spiderName || saving) return;
    setSaving(true);
    setError(null);
    try {
      await saveSpider(id, spiderName, code);
      // Optional: show toast
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save spider");
    } finally {
      setSaving(false);
    }
  }

  if (!id || !spiderName) return <div className="p-8 text-muted">Missing params</div>;

  return (
    <div className="flex h-[calc(100vh-8rem)] flex-col gap-4">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Button asChild variant="secondary" size="icon">
            <Link to={`/project/${id}`} title={t("common.back")}>
              <ArrowLeft className="h-4 w-4" />
            </Link>
          </Button>
          <div>
            <h1 className="text-xl font-semibold tracking-tight">
              {spiderName}.py
            </h1>
            <p className="font-mono text-[10px] text-muted">{path}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button onClick={onSave} disabled={loading || saving}>
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            {t("common.save")}
          </Button>
        </div>
      </div>

      {error && (
        <div className="rounded-md border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-200">
          {error}
        </div>
      )}

      <div className="min-h-0 flex-1 overflow-hidden rounded-lg border border-white/10 bg-black/20">
        {loading ? (
          <div className="flex h-full items-center justify-center gap-2 text-muted">
            <Loader2 className="h-5 w-5 animate-spin" />
            {t("common.loading")}
          </div>
        ) : (
          <Editor
            height="100%"
            defaultLanguage="python"
            theme="vs-dark"
            value={code}
            onChange={(val) => setCode(val || "")}
            options={{
              minimap: { enabled: false },
              fontSize: 13,
              fontFamily: "var(--font-mono)",
              automaticLayout: true,
              scrollBeyondLastLine: false,
              padding: { top: 16, bottom: 16 },
            }}
          />
        )}
      </div>
    </div>
  );
}
