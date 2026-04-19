import { useMemo } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ROADMAP_BULLET_COUNT, roadmapSlugToKeyPart } from "@/i18n/dictionaries";
import { useI18n } from "@/i18n/I18nContext";

export function RoadmapPage() {
  const { slug = "" } = useParams();
  const navigate = useNavigate();
  const { t } = useI18n();

  const meta = useMemo(() => {
    const raw = slug?.trim() ?? "";
    const part = raw ? roadmapSlugToKeyPart(raw) : "";
    if (!part) {
      return {
        title: t("roadmap.default.title"),
        phase: t("roadmap.default.phase"),
        bullets: [t("roadmap.default.b0"), t("roadmap.default.b1")],
      };
    }
    const count = ROADMAP_BULLET_COUNT[part] ?? 2;
    const titleKey = `roadmap.${part}.title`;
    const titleProbe = t(titleKey);
    const useDefault = titleProbe === titleKey;
    const base = useDefault ? "default" : part;
    const n = useDefault ? 2 : count;
    const bullets: string[] = [];
    for (let i = 0; i < n; i += 1) {
      bullets.push(t(`roadmap.${base}.b${i}`));
    }
    return {
      title: t(`roadmap.${base}.title`),
      phase: t(`roadmap.${base}.phase`),
      bullets,
    };
  }, [slug, t]);

  return (
    <div className="mx-auto max-w-2xl space-y-6 py-8">
      <div className="flex items-center justify-between gap-3">
        <div>
          <div className="text-xs text-muted">{meta.phase}</div>
          <h1 className="text-2xl font-semibold tracking-tight">{meta.title}</h1>
        </div>
        <Button type="button" variant="secondary" onClick={() => navigate(-1)}>
          {t("roadmap.back")}
        </Button>
      </div>
      <Card>
        <CardHeader>
          <CardTitle className="text-base">{t("roadmap.outline")}</CardTitle>
        </CardHeader>
        <CardContent>
          <ul className="list-disc space-y-2 ps-5 text-sm text-muted">
            {meta.bullets.map((b) => (
              <li key={b}>{b}</li>
            ))}
          </ul>
        </CardContent>
      </Card>
    </div>
  );
}
