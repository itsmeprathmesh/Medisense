"use client";

import { useLocale, type Locale } from "@/lib/locale";

export default function LanguageSelector() {
  const { locale, setLocale, t } = useLocale();
  return <label className="language-control">
    <span>{t("language")}</span>
    <select value={locale} onChange={(event) => setLocale(event.target.value as Locale)} aria-label={t("language")}>
      <option value="en">English</option><option value="hi">हिन्दी</option><option value="mr">मराठी</option>
    </select>
  </label>;
}
