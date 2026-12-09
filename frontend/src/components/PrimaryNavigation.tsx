"use client";

import { usePathname } from "next/navigation";
import { Activity, Ambulance, BookHeart, ClipboardList, FileHeart, Languages, MapPinned, Pill, ShieldAlert } from "lucide-react";
import { useLocale } from "@/lib/locale";
import LanguageSelector from "@/components/LanguageSelector";
import { DropdownNavigation, type DropdownNavItem } from "@/components/ui/dropdown-navigation";

export default function PrimaryNavigation() {
  const pathname = usePathname();
  const { t } = useLocale();
  const navItems: DropdownNavItem[] = [
    { id: 1, label: t("overview"), href: "/" },
    {
      id: 2,
      label: "Care tools",
      subMenus: [{ title: "Health tools", items: [
        { label: t("symptoms"), description: "Organize a symptom report", href: "/symptom-checker", icon: Activity },
        { label: t("safetyAlerts"), description: "Review configured warning guidance", href: "/symptom-checker#safety", icon: ShieldAlert },
        { label: t("doctors"), description: "Find providers or search a map", href: "/doctors", icon: MapPinned },
        { label: t("prescription"), description: "Transcribe visible prescription text", href: "/prescriptions", icon: Pill },
        { label: t("reminders"), description: "Manage user-confirmed schedules", href: "/reminders", icon: ClipboardList },
      ] }],
    },
    {
      id: 3,
      label: "My health",
      subMenus: [{ title: "Records and support", items: [
        { label: t("reports"), description: "Review saved assessment reports", href: "/health-records#assessments", icon: FileHeart },
        { label: t("records"), description: "Manage uploaded health documents", href: "/health-records", icon: BookHeart },
        { label: t("sos"), description: "Prepare a confirmed family alert", href: "/family-sos", icon: Ambulance },
      ] }],
    },
    { id: 4, label: "AI explanation", href: "/symptom-checker" },
    { id: 5, label: t("settings"), href: "/settings" },
  ];

  const activeLabel = pathname === "/" ? t("overview")
    : pathname === "/settings" ? t("settings")
    : pathname === "/symptom-checker" ? t("symptoms")
    : pathname === "/doctors" ? t("doctors")
    : pathname === "/prescriptions" ? t("prescription")
    : pathname === "/reminders" ? t("reminders")
    : pathname === "/family-sos" ? t("sos")
    : pathname === "/health-records" ? t("records") : "";

  return (
    <>
      <DropdownNavigation ariaLabel={t("navigation")} navItems={navItems} />
      <span className="sr-only" aria-live="polite">{activeLabel ? `${activeLabel} page` : ""}</span>
      <span className="navigation-language-icon" aria-hidden="true"><Languages /></span>
      <LanguageSelector />
    </>
  );
}
