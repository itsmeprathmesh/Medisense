"use client";

import Link from "next/link";
import LanguageSelector from "@/components/LanguageSelector";
import PrimaryNavigation from "@/components/PrimaryNavigation";
import { useLocale } from "@/lib/locale";

export default function SettingsPage() {
  const { locale, t } = useLocale();
  return (
    <main className="app-shell">
      <header className="app-topbar">
        <Link className="brand" href="/" lang="en"><span className="brand-mark" aria-hidden="true">M</span><span>MediSense <b>AI</b></span></Link>
        <PrimaryNavigation />
      </header>
      <div className="prototype-ribbon" role="note" lang="en">Research prototype · Local unauthenticated storage</div>
      <section className="settings-wrap" aria-labelledby="settings-title" lang={locale}>
        <p className="eyebrow">MediSense AI</p>
        <h1 id="settings-title">{t("settingsTitle")}</h1>
        <p className="settings-intro">{t("settingsIntro")}</p>
        <section className="checker-card settings-card" aria-labelledby="language-setting-title">
          <h2 id="language-setting-title">{t("language")}</h2>
          <LanguageSelector />
        </section>
        <section className="checker-card settings-card" aria-labelledby="local-data-title">
          <h2 id="local-data-title">{t("localDataTitle")}</h2>
          <p>{t("localDataText")}</p>
          <Link className="secondary-button" href="/health-records">{t("recordsLink")}</Link>
        </section>
      </section>
    </main>
  );
}
