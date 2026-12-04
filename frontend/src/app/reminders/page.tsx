import Link from "next/link";
import MedicineReminders from "@/features/reminders/MedicineReminders";
import PrimaryNavigation from "@/components/PrimaryNavigation";
import LocaleCoverageNotice from "@/components/LocaleCoverageNotice";

export default function RemindersPage() {
  return (
    <main className="app-shell">
      <header className="app-topbar">
        <Link className="brand" href="/" lang="en">
          <span className="brand-mark" aria-hidden="true">M</span>
          <span>MediSense <b>AI</b></span>
        </Link>
        <PrimaryNavigation />
      </header>
      <LocaleCoverageNotice />
      <div className="prototype-ribbon" role="note" lang="en">
        Research prototype · Local unauthenticated storage · User-entered schedules only
      </div>
      <MedicineReminders />
    </main>
  );
}
