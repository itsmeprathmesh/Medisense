"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useLocale } from "@/lib/locale";
import LanguageSelector from "@/components/LanguageSelector";

const items = [
  ["/", "overview"], ["/symptom-checker", "symptoms"], ["/symptom-checker#safety", "safetyAlerts"],
  ["/health-records#assessments", "reports"], ["/health-records", "records"], ["/prescriptions", "prescription"],
  ["/reminders", "reminders"], ["/doctors", "doctors"], ["/family-sos", "sos"], ["/settings", "settings"],
] as const;

export default function PrimaryNavigation() {
  const pathname = usePathname();
  const { t } = useLocale();
  return <>
    <nav aria-label={t("navigation")} className="primary-navigation">
      {items.map(([href, key]) => pathname === href && !href.includes("#")
        ? <span aria-current="page" key={href}>{t(key)}</span>
        : <Link href={href} key={href}>{t(key)}</Link>)}
    </nav>
    <LanguageSelector />
  </>;
}
