"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import LanguageSelector from "@/components/LanguageSelector";
import { listAssessments, listFamilyContacts, listHealthRecords, listMedicineReminders } from "@/lib/api";

type Profile = { name: string };
type Metric = { label: string; value: string; detail: string; icon: string; tone: string };

const features = [
  { title: "Symptom checker", description: "Organize what you’re experiencing and review configured safety questions.", href: "/symptom-checker", icon: "✳", tone: "violet", status: "Available" },
  { title: "Safety alerts", description: "Review reported warning signs and the immediate guidance they trigger.", href: "/symptom-checker#safety", icon: "◇", tone: "coral", status: "Prototype" },
  { title: "Assessment reports", description: "View and manage saved reports from this local prototype.", href: "/health-records#assessments", icon: "▤", tone: "blue", status: "Prototype" },
  { title: "Find doctors", description: "Search provider listings or open a manual map search.", href: "/doctors", icon: "⌖", tone: "mint", status: "Prototype" },
  { title: "Prescription reader", description: "Transcribe visible text for your own review; nothing is inferred.", href: "/prescriptions", icon: "▧", tone: "amber", status: "Prototype" },
  { title: "Medicine reminders", description: "Keep user-confirmed schedules in this prototype.", href: "/reminders", icon: "◷", tone: "blue", status: "Prototype" },
  { title: "Health records", description: "Review documents and assessment history saved to the local prototype.", href: "/health-records", icon: "▣", tone: "mint", status: "Prototype" },
  { title: "Family SOS", description: "Prepare a message preview; demo mode does not send real alerts.", href: "/family-sos", icon: "♡", tone: "coral", status: "Prototype" },
  { title: "AI explanation", description: "Optional source-grounded explanation with separate consent controls.", href: "/symptom-checker", icon: "✧", tone: "violet", status: "Optional" },
  { title: "Settings", description: "Choose display language and review local-data limitations.", href: "/settings", icon: "⚙", tone: "slate", status: "Available" },
];

const navigation = [
  { label: "Overview", href: "/", icon: "⌂" },
  { label: "Symptom checker", href: "/symptom-checker", icon: "✳" },
  { label: "Safety alerts", href: "/symptom-checker#safety", icon: "◇" },
  { label: "Assessment reports", href: "/health-records#assessments", icon: "▤" },
  { label: "Find doctors", href: "/doctors", icon: "⌖" },
  { label: "Prescription reader", href: "/prescriptions", icon: "▧" },
  { label: "Medicine reminders", href: "/reminders", icon: "◷" },
  { label: "Health records", href: "/health-records", icon: "▣" },
  { label: "Family SOS", href: "/family-sos", icon: "♡" },
];

function readProfile(): Profile | null {
  try {
    const value = localStorage.getItem("medisense-demo-profile");
    return value ? JSON.parse(value) as Profile : null;
  } catch { return null; }
}

export default function Dashboard() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [profileOpen, setProfileOpen] = useState(false);
  const [nameDraft, setNameDraft] = useState("");
  const [backend, setBackend] = useState<"checking" | "online" | "offline">("checking");
  const [metrics, setMetrics] = useState<Metric[]>([
    { label: "Saved assessments", value: "—", detail: "Loading local data", icon: "▤", tone: "violet" },
    { label: "Health records", value: "—", detail: "Loading local data", icon: "▣", tone: "blue" },
    { label: "Active reminders", value: "—", detail: "Loading local data", icon: "◷", tone: "mint" },
    { label: "Trusted contacts", value: "—", detail: "Loading local data", icon: "♡", tone: "amber" },
  ]);

  useEffect(() => {
    const existing = readProfile();
    const profileFrame = window.requestAnimationFrame(() => {
      setProfile(existing);
      setNameDraft(existing?.name ?? "");
      if (!existing) setProfileOpen(true);
    });
    let active = true;
    const configuredApi = process.env.NEXT_PUBLIC_API_BASE_URL;
    const api = configuredApi !== undefined
      ? configuredApi.replace(/\/$/, "")
      : ["localhost", "127.0.0.1"].includes(window.location.hostname)
        ? "http://127.0.0.1:8000"
        : "";
    void fetch(`${api}/api/health`, { cache: "no-store" }).then((response) => {
      if (!response.ok) throw new Error("Backend not healthy");
      return response.json();
    }).then((result: { status?: string }) => { if (active) setBackend(result.status === "ok" ? "online" : "offline"); })
      .catch(() => { if (active) setBackend("offline"); });

    void Promise.allSettled([listAssessments(), listHealthRecords(), listMedicineReminders(), listFamilyContacts()]).then((results) => {
      if (!active) return;
      const values = results.map((result) => result.status === "fulfilled" ? result.value.count : null);
      setMetrics([
        { label: "Saved assessments", value: values[0] === null ? "—" : String(values[0]), detail: values[0] === null ? "Unavailable" : "Saved in this prototype", icon: "▤", tone: "violet" },
        { label: "Health records", value: values[1] === null ? "—" : String(values[1]), detail: values[1] === null ? "Unavailable" : "Saved in this prototype", icon: "▣", tone: "blue" },
        { label: "Active reminders", value: values[2] === null ? "—" : String(values[2]), detail: values[2] === null ? "Unavailable" : "User-entered schedules", icon: "◷", tone: "mint" },
        { label: "Trusted contacts", value: values[3] === null ? "—" : String(values[3]), detail: values[3] === null ? "Unavailable" : "Stored in this prototype", icon: "♡", tone: "amber" },
      ]);
    });
    return () => { active = false; window.cancelAnimationFrame(profileFrame); };
  }, []);

  function saveProfile(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const next = { name: nameDraft.trim() || "Guest" };
    localStorage.setItem("medisense-demo-profile", JSON.stringify(next));
    setProfile(next);
    setProfileOpen(false);
  }

  const greeting = profile?.name ? `Welcome back, ${profile.name}` : "Welcome to MediSense";

  return <div className="dashboard-shell">
    <aside className="dashboard-sidebar" aria-label="Dashboard sidebar">
      <Link className="dashboard-brand" href="/"><span className="dashboard-brand-mark">M</span><span>MediSense<small>AI HEALTH WORKSPACE</small></span></Link>
      <div className="sidebar-profile"><span className="avatar">{profile?.name?.charAt(0).toUpperCase() || "G"}</span><span><strong>{profile?.name || "Guest profile"}</strong><small>Local demo profile</small></span><button aria-label="Edit profile" className="profile-edit" onClick={() => { setNameDraft(profile?.name ?? ""); setProfileOpen(true); }}>⌄</button></div>
      <p className="sidebar-label">WORKSPACE</p>
      <nav className="dashboard-nav" aria-label="Main navigation">{navigation.map((item, index) => <Link className={index === 0 ? "selected" : ""} href={item.href} key={item.href}><span aria-hidden="true">{item.icon}</span>{item.label}{item.label === "Safety alerts" && <i>!</i>}</Link>)}</nav>
      <div className="sidebar-bottom"><Link href="/settings" className="sidebar-settings"><span>⚙</span> Settings</Link><div className="sidebar-note"><span>ⓘ</span><p>Research prototype<br/>No clinical validation claimed</p></div></div>
    </aside>

    <main className="dashboard-main">
      <header className="dashboard-topbar"><div className="dashboard-search"><span>⌕</span><input aria-label="Search tools" placeholder="Search tools and features…" onKeyDown={(event) => { if (event.key === "Enter") { const match = features.find((feature) => feature.title.toLowerCase().includes(event.currentTarget.value.toLowerCase())); if (match) window.location.href = match.href; } }} /></div><div className="topbar-actions"><span className={`backend-pill backend-${backend}`}><i/> {backend === "checking" ? "Checking services" : backend === "online" ? "Backend connected" : "Backend unavailable"}</span><LanguageSelector/><button className="profile-chip" onClick={() => { setNameDraft(profile?.name ?? ""); setProfileOpen(true); }}><span className="avatar avatar-small">{profile?.name?.charAt(0).toUpperCase() || "G"}</span><span>{profile?.name || "Set profile"}</span><span>⌄</span></button></div></header>

      <div className="dashboard-content">
        {backend === "offline" && <div className="backend-error" role="status"><strong>Backend is not responding.</strong> Dashboard totals and interactive tools may be unavailable. Try refreshing, or open Settings to review local configuration.</div>}
        <section className="dashboard-welcome"><div><p className="dashboard-kicker">MONDAY · YOUR PERSONAL HEALTH WORKSPACE</p><h1>{greeting} <span>✦</span></h1><p>Keep your health information organized and find the right tool for what you need today.</p><div className="welcome-actions"><Link href="/symptom-checker" className="dashboard-primary">Start a symptom check <span>→</span></Link><Link href="/health-records" className="dashboard-secondary">View my records</Link></div></div><div className="welcome-art" aria-hidden="true"><div className="art-orbit orbit-one"/><div className="art-orbit orbit-two"/><div className="art-cross">✚</div><div className="art-center">M</div><span className="art-spark spark-one">✦</span><span className="art-spark spark-two">✧</span><span className="art-caption">A calmer way<br/>to stay informed</span></div></section>

        <section className="metric-grid" aria-label="Your workspace summary">{metrics.map((metric) => <article className="metric-card" key={metric.label}><span className={`metric-icon tone-${metric.tone}`}>{metric.icon}</span><span className="metric-value">{metric.value}</span><span className="metric-label">{metric.label}</span><span className="metric-detail">{metric.detail}</span></article>)}</section>

        <section className="dashboard-section"><div className="dashboard-section-heading"><div><p className="dashboard-kicker">YOUR TOOLKIT</p><h2>Explore MediSense</h2><p>Each feature has its own workspace. Prototype features are labeled clearly.</p></div><span className="feature-count">10 FEATURES</span></div><div className="feature-grid">{features.map((feature) => <Link className="feature-card" href={feature.href} key={feature.title}><span className={`feature-icon tone-${feature.tone}`}>{feature.icon}</span><span className={`feature-status status-${feature.status.toLowerCase()}`}>{feature.status}</span><h3>{feature.title}<span>↗</span></h3><p>{feature.description}</p><span className="feature-open">Open workspace <b>→</b></span></Link>)}</div></section>

        <footer className="dashboard-footer"><span>MEDISENSE AI · RESEARCH PROTOTYPE</span><span>Does not diagnose or replace professional care · For emergencies, contact local emergency services</span></footer>
      </div>
    </main>

    {profileOpen && <div className="profile-modal-backdrop"><section className="profile-modal" aria-labelledby="profile-title" role="dialog" aria-modal="true"><span className="profile-modal-mark">M</span><p className="dashboard-kicker">PERSONALIZE YOUR WORKSPACE</p><h2 id="profile-title">{profile ? "Your demo profile" : "Welcome to MediSense"}</h2><p>Choose a name to display on this device. This creates a local demo profile only; it is not a sign-in and does not protect saved health information.</p><form onSubmit={saveProfile}><label htmlFor="profile-name">What should we call you?</label><input id="profile-name" autoFocus maxLength={48} value={nameDraft} onChange={(event) => setNameDraft(event.target.value)} placeholder="Your name"/><button type="submit" className="dashboard-primary">{profile ? "Save profile" : "Continue to dashboard"} <span>→</span></button></form><button className="profile-later" onClick={() => setProfileOpen(false)}>Maybe later</button></section></div>}
  </div>;
}
