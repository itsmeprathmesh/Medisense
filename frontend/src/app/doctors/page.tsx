import Link from "next/link";
import DoctorFinder from "@/features/doctors/DoctorFinder";
import PrimaryNavigation from "@/components/PrimaryNavigation";
import LocaleCoverageNotice from "@/components/LocaleCoverageNotice";

export default function DoctorsPage() {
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
        Research prototype · Listings are not endorsements · Call to verify details
      </div>
      <DoctorFinder />
    </main>
  );
}
