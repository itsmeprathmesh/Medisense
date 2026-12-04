import Link from "next/link";
import SymptomChecker from "@/features/symptom-checker/SymptomChecker";
import PrimaryNavigation from "@/components/PrimaryNavigation";
import LocaleCoverageNotice from "@/components/LocaleCoverageNotice";

export default function SymptomCheckerPage() {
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
        Research prototype · Not a diagnosis or substitute for professional care
      </div>
      <SymptomChecker />
    </main>
  );
}
