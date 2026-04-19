import { Languages } from "lucide-react";

import { useI18n } from "@/i18n/I18nContext";
import type { Locale } from "@/i18n/dictionaries";
import { cn } from "@/lib/utils";

type Props = {
  className?: string;
};

export function LanguageSwitcher({ className }: Props) {
  const { locale, setLocale, t } = useI18n();

  return (
    <label className={cn("flex items-center gap-2 text-xs text-muted", className)}>
      <Languages className="h-3.5 w-3.5 shrink-0" aria-hidden />
      <span className="whitespace-nowrap">{t("common.language")}</span>
      <select
        className="h-8 max-w-[140px] rounded-md border border-white/10 bg-card px-2 text-xs text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
        value={locale}
        onChange={(e) => setLocale(e.target.value as Locale)}
      >
        <option value="en">English</option>
        <option value="ar">العربية</option>
      </select>
    </label>
  );
}
