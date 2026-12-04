import Link from "next/link";
import PrimaryNavigation from "@/components/PrimaryNavigation";
import LocalizedHomeNotice from "@/components/LocalizedHomeNotice";

const modules = [
  { name: "Symptom checker", status: "Implemented", href: "/symptom-checker" },
  { name: "Safety alerts", status: "Prototype", href: "/symptom-checker#safety" },
  { name: "Assessment reports", status: "Prototype", href: "/health-records#assessments" },
  { name: "Source-grounded explanation", status: "Prototype", href: "/symptom-checker" },
  { name: "Find doctors", status: "Prototype", href: "/doctors" },
  { name: "Prescription reader", status: "Prototype", href: "/prescriptions" },
  { name: "Medicine reminders", status: "Prototype", href: "/reminders" },
  { name: "Health records", status: "Prototype", href: "/health-records" },
  { name: "Family SOS", status: "Prototype", href: "/family-sos" },
  { name: "Settings", status: "Implemented", href: "/settings" },
];

export default function Home() {
  return (
    <main className="shell">
      <header className="topbar">
        <Link className="brand" href="/" lang="en">
          <span className="brand-mark" aria-hidden="true">M</span>
          <span>MediSense <b>AI</b></span>
        </Link>
        <PrimaryNavigation />
      </header>

      <section className="hero" aria-labelledby="welcome-title" lang="en">
        <p className="eyebrow">A clearer starting point for health information</p>
        <h1 id="welcome-title">Your health, <span>in context.</span></h1>
        <p className="hero-copy">
          MediSense AI is being built to help organize symptom information and make
          general health resources easier to understand.
        </p>
        <div className="foundation-card">
          <span className="pulse-dot" aria-hidden="true" />
          <div>
            <strong>Symptom checker prototype is available</strong>
            <p>Organize a symptom report with deterministic phrase matching and configured warning questions.</p>
          </div>
        </div>
        <Link className="primary-button hero-action" href="/symptom-checker">Open symptom checker <span aria-hidden="true">→</span></Link>
      </section>

      <section className="module-section" aria-labelledby="modules-title" lang="en">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Product roadmap</p>
            <h2 id="modules-title">Tools designed around your care</h2>
          </div>
          <span className="section-note">Availability shown honestly</span>
        </div>
        <ul className="module-grid">
          {modules.map((module) => (
            <li className={module.href ? "module-card module-card-linked" : "module-card"} key={module.name}>
              {module.href ? <Link className="module-card-link" href={module.href}><span className="module-icon" aria-hidden="true">＋</span><span className="module-name">{module.name}</span><span className={`status-pill status-${module.status.toLowerCase()}`}>{module.status}</span></Link> : <><span className="module-icon" aria-hidden="true">＋</span><span className="module-name">{module.name}</span><span className="status-pill">{module.status}</span></>}
            </li>
          ))}
        </ul>
      </section>

      <LocalizedHomeNotice />

      <footer lang="en">Built as a research prototype <span>·</span> No clinical validation claimed</footer>
    </main>
  );
}
