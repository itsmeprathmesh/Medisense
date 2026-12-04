"use client";

import { useLocale } from "@/lib/locale";

export default function LocaleCoverageNotice() {
  const { locale, t } = useLocale();
  if (locale === "en") return null;
  return <p className="locale-coverage-note" role="note" lang={locale}>{t("englishFallbackNotice")}</p>;
}
