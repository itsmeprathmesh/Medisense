import Link from "next/link";
import HealthRecords from "@/features/health-records/HealthRecords";
import PrimaryNavigation from "@/components/PrimaryNavigation";
import LocaleCoverageNotice from "@/components/LocaleCoverageNotice";

export default function HealthRecordsPage() {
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
        Research prototype · Local unauthenticated storage · Synthetic or de-identified data only
      </div>
      <HealthRecords />
    </main>
  );
}
