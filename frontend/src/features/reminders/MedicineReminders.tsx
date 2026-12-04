"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import {
  MedicineReminder,
  MedicineReminderInput,
  createMedicineReminder,
  deleteMedicineReminder,
  listMedicineReminders,
  updateMedicineReminder,
} from "@/lib/api";

type ReminderForm = Omit<MedicineReminderInput, "user_confirmed_schedule" | "consent_to_save">;
type DueReminder = { key: string; medicine_name: string; instructions: string; time: string };
const DELIVERY_KEY = "medisense-reminder-delivery-v1";

function localDate(timeZone: string) {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone, year: "numeric", month: "2-digit", day: "2-digit",
  }).formatToParts(new Date());
  const part = (type: string) => parts.find((item) => item.type === type)?.value ?? "";
  return `${part("year")}-${part("month")}-${part("day")}`;
}

function currentLocalDateAndTime(timeZone: string) {
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone, year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", hourCycle: "h23",
  }).formatToParts(new Date());
  const part = (type: string) => parts.find((item) => item.type === type)?.value ?? "";
  return { date: `${part("year")}-${part("month")}-${part("day")}`, time: `${part("hour")}:${part("minute")}` };
}

function localTimeZone() {
  try { return Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC"; } catch { return "UTC"; }
}

function blankForm(): ReminderForm {
  const timezone_name = localTimeZone();
  return {
    medicine_name: "", instructions: "", times: ["08:00"], start_date: localDate(timezone_name),
    end_date: null, timezone_name, enabled: true,
  };
}

function dayLabel(date: string) {
  const parsed = new Date(`${date}T12:00:00`);
  return Number.isNaN(parsed.valueOf()) ? date : parsed.toLocaleDateString();
}

function getDeliveredKeys(): string[] {
  try {
    const stored = JSON.parse(localStorage.getItem(DELIVERY_KEY) ?? "[]") as unknown;
    return Array.isArray(stored) ? stored.filter((item): item is string => typeof item === "string") : [];
  } catch { return []; }
}

export default function MedicineReminders() {
  const [reminders, setReminders] = useState<MedicineReminder[]>([]);
  const [form, setForm] = useState<ReminderForm>({ medicine_name: "", instructions: "", times: ["08:00"], start_date: "", end_date: null, timezone_name: "UTC", enabled: true });
  const [editingId, setEditingId] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [saveConsent, setSaveConsent] = useState(false);
  const [notificationPermission, setNotificationPermission] = useState<NotificationPermission | "unsupported">("unsupported");
  const [due, setDue] = useState<DueReminder[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const firedRef = useRef<Set<string>>(new Set());

  const refresh = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const result = await listMedicineReminders();
      setReminders(result.reminders);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load saved reminder schedules.");
    } finally { setLoading(false); }
  }, []);

  useEffect(() => {
    let active = true;
    listMedicineReminders().then((result) => {
      if (active) setReminders(result.reminders);
    }).catch((cause: unknown) => {
      if (active) setError(cause instanceof Error ? cause.message : "Could not load saved reminder schedules.");
    }).finally(() => { if (active) setLoading(false); });
    Promise.resolve().then(() => { if (active) setForm(blankForm()); });
    Promise.resolve().then(() => {
      if (active && typeof window !== "undefined" && "Notification" in window) setNotificationPermission(Notification.permission);
    });
    firedRef.current = new Set(getDeliveredKeys());
    return () => { active = false; };
  }, []);

  useEffect(() => {
    const checkDue = () => {
      const newlyDue: DueReminder[] = [];
      for (const reminder of reminders) {
        if (!reminder.enabled) continue;
        const current = currentLocalDateAndTime(reminder.timezone_name);
        if (current.date < reminder.start_date || (reminder.end_date && current.date > reminder.end_date)) continue;
        for (const time of reminder.times) {
          if (current.time !== time) continue;
          const key = `${reminder.reminder_id}:${current.date}:${time}`;
          if (firedRef.current.has(key)) continue;
          firedRef.current.add(key);
          newlyDue.push({ key, medicine_name: reminder.medicine_name, instructions: reminder.instructions, time });
        }
      }
      if (newlyDue.length === 0) return;
      const retained = Array.from(firedRef.current).slice(-400);
      firedRef.current = new Set(retained);
      try { localStorage.setItem(DELIVERY_KEY, JSON.stringify(retained)); } catch { /* Session memory still prevents duplicate notices. */ }
      setDue((current) => [...newlyDue, ...current]);
      if (typeof window !== "undefined" && "Notification" in window && Notification.permission === "granted") {
        for (const reminder of newlyDue) {
          new Notification("MediSense reminder", {
            body: "A scheduled reminder is due. Open MediSense to view the saved details.",
            tag: reminder.key,
          });
        }
      }
    };
    checkDue();
    const timer = window.setInterval(checkDue, 15_000);
    return () => window.clearInterval(timer);
  }, [reminders]);

  const updateForm = <K extends keyof ReminderForm>(key: K, value: ReminderForm[K]) => {
    setForm((current) => ({ ...current, [key]: value }));
  };

  const save = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!confirmed || !saveConsent || !form.times.length) return;
    setBusy(true);
    setError("");
    const input: MedicineReminderInput = {
      ...form,
      end_date: form.end_date || null,
      user_confirmed_schedule: true,
      consent_to_save: true,
    };
    try {
      if (editingId) await updateMedicineReminder(editingId, input);
      else await createMedicineReminder(input);
      setForm(blankForm());
      setEditingId("");
      setConfirmed(false);
      setSaveConsent(false);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The reminder could not be saved.");
    } finally { setBusy(false); }
  };

  const edit = (reminder: MedicineReminder) => {
    setForm({
      medicine_name: reminder.medicine_name,
      instructions: reminder.instructions,
      times: [...reminder.times],
      start_date: reminder.start_date,
      end_date: reminder.end_date,
      timezone_name: reminder.timezone_name,
      enabled: reminder.enabled,
    });
    setEditingId(reminder.reminder_id);
    setConfirmed(false);
    setSaveConsent(false);
    setError("");
    document.getElementById("reminder-form-title")?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  const remove = async (reminder: MedicineReminder) => {
    if (!window.confirm(`Delete the reminder schedule for ${reminder.medicine_name}?`)) return;
    setBusy(true);
    setError("");
    try {
      await deleteMedicineReminder(reminder.reminder_id);
      await refresh();
      if (editingId === reminder.reminder_id) cancelEdit();
    } catch (cause) { setError(cause instanceof Error ? cause.message : "The reminder could not be deleted."); }
    finally { setBusy(false); }
  };

  const cancelEdit = () => {
    setForm(blankForm()); setEditingId(""); setConfirmed(false); setSaveConsent(false);
  };

  const requestNotifications = async () => {
    if (!("Notification" in window)) { setNotificationPermission("unsupported"); return; }
    try { setNotificationPermission(await Notification.requestPermission()); }
    catch { setNotificationPermission(Notification.permission); }
  };

  return (
    <section className="reminder-wrap" aria-labelledby="reminders-title" lang="en">
      <div className="reminder-heading">
        <p className="eyebrow">Medicine reminders · Prototype</p>
        <h1 id="reminders-title">A reminder on your schedule</h1>
        <p>Enter the schedule you already received from your prescriber or pharmacist. MediSense will not create, change, or validate medicine instructions.</p>
      </div>

      <aside className="reminder-limits" role="note">
        <strong>Delivery is limited.</strong> In-app and browser reminders run only while this page is open. Browser notifications require permission and may be delayed or missed if the page, browser, or device is closed, suspended, offline, or restricted. Do not rely on this prototype for time-critical doses. No server, SMS, or email reminders are sent.
      </aside>
      <div className="reminder-permission">
        <div><strong>Browser notification permission</strong><p>{notificationPermission === "granted" ? "Allowed on this browser. The notification text is generic to reduce lock-screen disclosure." : notificationPermission === "denied" ? "Blocked by this browser. You can still see in-app reminders while this page is open." : notificationPermission === "unsupported" ? "Not available in this browser. In-app reminders still work while this page is open." : "Optional. You can allow generic browser notifications for this device."}</p></div>
        {notificationPermission === "default" && <button type="button" className="secondary-button" onClick={() => void requestNotifications()}>Allow browser notifications</button>}
      </div>

      {due.length > 0 && <section className="due-reminders" aria-labelledby="due-title" aria-live="polite">
        <div className="records-panel-heading"><div><p className="eyebrow">Scheduled time reached</p><h2 id="due-title">Reminder due</h2></div><button type="button" className="secondary-button" onClick={() => setDue([])}>Dismiss all</button></div>
        <ul>{due.map((item) => <li key={item.key}><div><strong>{item.medicine_name}</strong><span>{item.time}</span>{item.instructions && <p>{item.instructions}</p>}</div><button type="button" className="record-delete" aria-label={`Dismiss reminder for ${item.medicine_name}`} onClick={() => setDue((current) => current.filter((entry) => entry.key !== item.key))}>Dismiss</button></li>)}</ul>
      </section>}

      {error && <p className="form-alert form-alert-error" role="alert">{error}</p>}
      <form className="checker-card reminder-form" onSubmit={(event) => void save(event)} aria-labelledby="reminder-form-title">
        <div className="card-heading"><span className="card-step">01</span><div><h2 id="reminder-form-title">{editingId ? "Review schedule changes" : "Enter a schedule"}</h2><p>Use the exact schedule supplied to you. This form does not recommend a medicine or dose.</p></div></div>
        <div className="form-grid">
          <label className="field" htmlFor="reminder-name">Medicine name or private label
            <input id="reminder-name" value={form.medicine_name} onChange={(event) => updateForm("medicine_name", event.target.value)} required maxLength={120} />
          </label>
          <label className="field" htmlFor="reminder-timezone">Time zone
            <input id="reminder-timezone" value={form.timezone_name} onChange={(event) => updateForm("timezone_name", event.target.value)} required maxLength={80} />
            <span className="field-help">Use an IANA name such as Asia/Kolkata or America/New_York.</span>
          </label>
          <label className="field field-wide" htmlFor="reminder-instructions">Optional note exactly as you want it shown
            <textarea id="reminder-instructions" value={form.instructions} onChange={(event) => updateForm("instructions", event.target.value)} rows={2} maxLength={300} />
          </label>
          <fieldset className="field field-wide reminder-times"><legend>Times in the selected time zone</legend>
            {form.times.map((time, index) => <div className="reminder-time-row" key={index}>
              <label htmlFor={`reminder-time-${index}`}>Reminder time {index + 1}</label>
              <input id={`reminder-time-${index}`} type="time" value={time} onChange={(event) => updateForm("times", form.times.map((item, itemIndex) => itemIndex === index ? event.target.value : item))} required />
              {form.times.length > 1 && <button type="button" className="record-delete" onClick={() => updateForm("times", form.times.filter((_, itemIndex) => itemIndex !== index))}>Remove time</button>}
            </div>)}
            <button type="button" className="secondary-button" disabled={form.times.length >= 8} onClick={() => updateForm("times", [...form.times, "12:00"])}>Add a time</button>
          </fieldset>
          <label className="field" htmlFor="reminder-start">Start date
            <input id="reminder-start" type="date" value={form.start_date} onChange={(event) => updateForm("start_date", event.target.value)} required />
          </label>
          <label className="field" htmlFor="reminder-end">End date (optional)
            <input id="reminder-end" type="date" min={form.start_date} value={form.end_date ?? ""} onChange={(event) => updateForm("end_date", event.target.value || null)} />
          </label>
          <label className="record-consent field-wide"><input type="checkbox" checked={form.enabled} onChange={(event) => updateForm("enabled", event.target.checked)} /><span>Enable this schedule</span></label>
        </div>
        <label className="record-consent"><input type="checkbox" checked={confirmed} onChange={(event) => setConfirmed(event.target.checked)} /><span>I checked the schedule against instructions from my prescriber or pharmacist and confirm that the times and notes above are what I want to use.</span></label>
        <label className="record-consent"><input type="checkbox" checked={saveConsent} onChange={(event) => setSaveConsent(event.target.checked)} /><span>I consent to saving this schedule on this device. This local prototype has no sign-in or multi-user protection.</span></label>
        <div className="form-actions"><button type="submit" className="primary-button" disabled={busy || !confirmed || !saveConsent}>{busy ? "Saving…" : editingId ? "Confirm and update schedule" : "Confirm and save schedule"}</button>{editingId && <button type="button" className="secondary-button" onClick={cancelEdit}>Cancel edit</button>}</div>
      </form>

      <section className="reminder-history" aria-labelledby="saved-reminders-title">
        <div className="records-panel-heading"><div><p className="eyebrow">User-confirmed schedules</p><h2 id="saved-reminders-title">Saved reminders <span className="count-badge">{reminders.length}</span></h2></div></div>
        {loading ? <p className="records-empty" role="status">Loading saved schedules…</p> : reminders.length === 0 ? <p className="records-empty">No reminder schedules saved.</p> : <ul className="reminder-list">{reminders.map((reminder) => <li key={reminder.reminder_id}>
          <div className="reminder-item-title"><span className={reminder.enabled ? "status-pill status-implemented" : "status-pill"}>{reminder.enabled ? "Enabled" : "Paused"}</span><h3>{reminder.medicine_name}</h3></div>
          <p className="reminder-schedule">{reminder.times.join(" · ")} · {reminder.timezone_name}</p>
          <p className="reminder-dates">{dayLabel(reminder.start_date)}{reminder.end_date ? ` – ${dayLabel(reminder.end_date)}` : " · no end date set"}</p>
          {reminder.instructions && <p className="reminder-note">{reminder.instructions}</p>}
          <div className="reminder-actions"><button type="button" className="secondary-button" disabled={busy} onClick={() => edit(reminder)}>Edit schedule</button><button type="button" className="record-delete" disabled={busy} onClick={() => void remove(reminder)}>Delete</button></div>
        </li>)}</ul>}
      </section>
      <p className="checker-disclaimer">These are user-entered reminders, not medication advice. Verify the original instructions and contact your prescriber or pharmacist if the schedule is unclear or changes.</p>
    </section>
  );
}
