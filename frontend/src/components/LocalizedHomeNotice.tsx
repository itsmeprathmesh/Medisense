"use client";

import { useLocale } from "@/lib/locale";

export default function LocalizedHomeNotice() {
  const { locale, t } = useLocale();
  return <>
    <span className="prototype-badge">{t("prototype")}</span>
    <aside className="notice" aria-label={t("disclaimer")} lang={locale}>
      <span className="notice-icon" aria-hidden="true">i</span>
      <div><p><strong>{t("disclaimer")}</strong> {t("disclaimerText")}</p><p>{t("untranslated")}</p></div>
    </aside>
  </>;
}
