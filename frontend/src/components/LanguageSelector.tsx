"use client";

import { useLocale, type Locale } from "@/lib/locale";
import { StyledSelect } from "@/components/ui/styled-select";

export default function LanguageSelector() {
  const { locale, setLocale, t } = useLocale();
  return <div className="language-control">
    <span>{t("language")}</span>
    <StyledSelect className="language-select" value={locale} onChange={(value) => setLocale(value as Locale)} aria-label={t("language")} options={[
      { value: "en", label: "English" }, { value: "hi", label: "हिन्दी" }, { value: "mr", label: "मराठी" },
    ]} />
  </div>;
}
