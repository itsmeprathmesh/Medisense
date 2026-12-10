"use client";

import { FormEvent, useEffect, useState } from "react";
import { StyledSelect } from "@/components/ui/styled-select";
import { useLocale } from "@/lib/locale";
import {
  EmergencyContact,
  FamilyContact,
  FamilySOSAlertResult,
  FamilySOSPreview,
  confirmFamilySOSAlert,
  createFamilyContact,
  createFamilySOSPreview,
  deleteFamilyContact,
  getFamilySOSProviderStatus,
  listEmergencyContacts,
  listFamilyContacts,
  updateFamilyContact,
} from "@/lib/api";

type Coordinates = { latitude: number; longitude: number };

export default function FamilySOS() {
  const { locale, t } = useLocale();
  const [contacts, setContacts] = useState<FamilyContact[]>([]);
  const [emergencyContacts, setEmergencyContacts] = useState<EmergencyContact[]>([]);
  const [providerMode, setProviderMode] = useState<"demo" | "twilio" | "misconfigured" | "loading">("loading");
  const [providerName, setProviderName] = useState("");
  const [contactName, setContactName] = useState("");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [editingId, setEditingId] = useState("");
  const [contactTrustConfirmed, setContactTrustConfirmed] = useState(false);
  const [contactSaveConsent, setContactSaveConsent] = useState(false);
  const [selectedContactId, setSelectedContactId] = useState("");
  const [senderName, setSenderName] = useState("");
  const [shareLocation, setShareLocation] = useState(false);
  const [coordinates, setCoordinates] = useState<Coordinates | null>(null);
  const [preview, setPreview] = useState<FamilySOSPreview | null>(null);
  const [confirmAlert, setConfirmAlert] = useState(false);
  const [alertResult, setAlertResult] = useState<FamilySOSAlertResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [locating, setLocating] = useState(false);
  const [error, setError] = useState("");

  const refresh = async () => {
    const result = await listFamilyContacts();
    setContacts(result.contacts);
    setSelectedContactId((current) => result.contacts.some((contact) => contact.contact_id === current)
      ? current : result.contacts[0]?.contact_id ?? "");
  };

  useEffect(() => {
    let active = true;
    Promise.all([listFamilyContacts(), listEmergencyContacts(), getFamilySOSProviderStatus()]).then(([contactResult, emergencyResult, providerResult]) => {
      if (!active) return;
      setContacts(contactResult.contacts);
      setSelectedContactId(contactResult.contacts[0]?.contact_id ?? "");
      setEmergencyContacts(emergencyResult.contacts);
      setProviderMode(providerResult.mode);
      setProviderName(providerResult.provider);
    }).catch((cause: unknown) => {
      if (active) setError(cause instanceof Error ? cause.message : "Could not load Family SOS settings.");
    }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  const resetPreview = () => { setPreview(null); setConfirmAlert(false); setAlertResult(null); };

  const submitContact = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!contactTrustConfirmed || !contactSaveConsent) return;
    setBusy(true); setError(""); resetPreview();
    try {
      const payload = {
        name: contactName,
        phone_number: phoneNumber,
        user_confirmed_trusted_contact: true as const,
        consent_to_save: true as const,
      };
      const contact = editingId
        ? await updateFamilyContact(editingId, payload)
        : await createFamilyContact(payload);
      await refresh();
      setSelectedContactId(contact.contact_id);
      setContactName(""); setPhoneNumber(""); setEditingId("");
      setContactTrustConfirmed(false); setContactSaveConsent(false);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "The trusted contact could not be saved."); }
    finally { setBusy(false); }
  };

  const editContact = (contact: FamilyContact) => {
    setContactName(contact.name); setPhoneNumber(contact.phone_number); setEditingId(contact.contact_id);
    setContactTrustConfirmed(false); setContactSaveConsent(false); resetPreview();
    document.getElementById("family-contact-form-title")?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  const cancelEdit = () => {
    setContactName(""); setPhoneNumber(""); setEditingId("");
    setContactTrustConfirmed(false); setContactSaveConsent(false);
  };

  const removeContact = async (contact: FamilyContact) => {
    if (!window.confirm(`Delete trusted contact ${contact.name}?`)) return;
    setBusy(true); setError(""); resetPreview();
    try { await deleteFamilyContact(contact.contact_id); await refresh(); if (editingId === contact.contact_id) cancelEdit(); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "The trusted contact could not be deleted."); }
    finally { setBusy(false); }
  };

  const requestLocation = () => {
    if (!navigator.geolocation) { setError("Location is not available in this browser. You can send an alert without location."); return; }
    setLocating(true); setError(""); resetPreview();
    navigator.geolocation.getCurrentPosition(
      (position) => { setCoordinates({ latitude: position.coords.latitude, longitude: position.coords.longitude }); setLocating(false); },
      (cause) => {
        setLocating(false);
        setError(cause.code === cause.PERMISSION_DENIED ? "Location permission was not granted. You can still send an alert without location." : "Could not read your location. You can still send an alert without location.");
      },
      { enableHighAccuracy: false, maximumAge: 30_000, timeout: 10_000 },
    );
  };

  const preparePreview = async () => {
    if (!selectedContactId || !senderName.trim() || (shareLocation && !coordinates)) return;
    setBusy(true); setError(""); setPreview(null); setConfirmAlert(false); setAlertResult(null);
    try {
      const data = await createFamilySOSPreview({
        contact_id: selectedContactId,
        sender_name: senderName.trim(),
        share_location: shareLocation,
        consent_to_share_location: shareLocation,
        latitude: shareLocation ? coordinates?.latitude ?? null : null,
        longitude: shareLocation ? coordinates?.longitude ?? null : null,
      });
      setPreview(data);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "The preview could not be prepared."); }
    finally { setBusy(false); }
  };

  const confirmAndSend = async () => {
    if (!preview || !confirmAlert) return;
    setBusy(true); setError("");
    try {
      const result = await confirmFamilySOSAlert(preview.preview_id);
      setAlertResult(result); setPreview(null); setConfirmAlert(false);
    } catch (cause) { setError(cause instanceof Error ? cause.message : "No provider status was received. Check before retrying."); }
    finally { setBusy(false); }
  };

  return (
    <section className="family-sos-wrap" aria-labelledby="family-sos-title" lang="en">
      <div className="family-sos-heading">
        <p className="eyebrow">Family SOS · Prototype</p>
        <h1 id="family-sos-title">Reach a trusted contact</h1>
        <p>Family SOS prepares a message for one contact at a time. Every alert needs a preview and your explicit confirmation.</p>
      </div>

      <aside className="sos-emergency-panel" aria-labelledby="direct-emergency-title">
        <div lang={locale}><p className="eyebrow">{t("emergency")}</p><h2 id="direct-emergency-title">{t("callEmergency")}</h2><p>{t("sosLimit")}</p><p lang="en"><strong>{t("direct112")}</strong></p></div>
        {emergencyContacts.map((contact) => <div className="sos-emergency-number" key={`${contact.country}-${contact.number}`}><span>{contact.country} · {contact.label}</span><a href={`tel:${contact.number}`}>Call {contact.number}</a><a className="sos-emergency-source" href={contact.source_url} target="_blank" rel="noopener noreferrer">{contact.source_name} · checked {contact.checked_at}</a></div>)}
        <p className="sos-emergency-outside">Outside India? Call the emergency number for your current location.</p>
      </aside>

      <aside className={`sos-mode sos-mode-${providerMode}`} role="status">
        <strong>{providerMode === "demo" ? "Demo mode — no message will be sent" : providerMode === "twilio" ? "Twilio SMS is configured" : providerMode === "misconfigured" ? "SMS provider setup is incomplete" : "Checking message mode…"}</strong>
        <span>{providerMode === "demo" ? "The confirm button simulates the flow only. No text is transmitted." : providerMode === "twilio" ? "Confirming sends an SMS to the exact number shown in your preview. The provider may charge. Its returned status is displayed; this app does not claim delivery without provider confirmation." : providerMode === "misconfigured" ? "No alert can be sent until backend-only Twilio settings are corrected." : providerName}</span>
      </aside>

      {error && <p className="form-alert form-alert-error" role="alert">{error}</p>}

      <div className="sos-columns">
        <section className="checker-card sos-contact-panel" aria-labelledby="family-contact-form-title">
          <div className="card-heading"><span className="card-step">01</span><div><h2 id="family-contact-form-title">{editingId ? "Review contact details" : "Add a trusted contact"}</h2><p>Save only a person who agreed to be contacted through this feature.</p></div></div>
          <form className="sos-contact-form" onSubmit={(event) => void submitContact(event)}>
            <label className="field" htmlFor="family-contact-name">Contact name
              <input id="family-contact-name" value={contactName} onChange={(event) => { setContactName(event.target.value); resetPreview(); }} required minLength={2} maxLength={80} />
            </label>
            <label className="field" htmlFor="family-contact-phone">Phone number (E.164 format)
              <input id="family-contact-phone" type="tel" value={phoneNumber} onChange={(event) => { setPhoneNumber(event.target.value); resetPreview(); }} required pattern="\+[1-9][0-9]{7,14}" placeholder="+919876543210" />
              <span className="field-help">Include the + country code. The number is saved locally without independent verification.</span>
            </label>
            <label className="record-consent"><input type="checkbox" checked={contactTrustConfirmed} onChange={(event) => setContactTrustConfirmed(event.target.checked)} /><span>I have checked this person’s name and number with them, trust them, and have their agreement to receive a Family SOS message.</span></label>
            <label className="record-consent"><input type="checkbox" checked={contactSaveConsent} onChange={(event) => setContactSaveConsent(event.target.checked)} /><span>I consent to saving this contact on this device. The local prototype has no sign-in or multi-user protection.</span></label>
            <div className="form-actions"><button type="submit" className="primary-button" disabled={busy || !contactTrustConfirmed || !contactSaveConsent}>{busy ? "Saving…" : editingId ? "Confirm and update contact" : "Confirm and save contact"}</button>{editingId && <button type="button" className="secondary-button" onClick={cancelEdit}>Cancel edit</button>}</div>
          </form>
          <p className="sos-confirmation-note">“Confirmed” means you confirmed the details and permission. MediSense does not independently verify contact identity or phone ownership.</p>
          <div className="sos-saved-contacts"><div className="records-panel-heading"><div><p className="eyebrow">Private local list</p><h3>Trusted contacts <span className="count-badge">{contacts.length}</span></h3></div></div>
            {loading ? <p className="records-empty" role="status">Loading trusted contacts…</p> : contacts.length === 0 ? <p className="records-empty">No trusted contacts saved.</p> : <ul>{contacts.map((contact) => <li key={contact.contact_id}>
              <div><strong>{contact.name}</strong><span>{contact.phone_number}</span><small>Confirmed by you · not independently verified</small></div>
              <div className="sos-contact-actions"><button type="button" className="secondary-button" disabled={busy} onClick={() => editContact(contact)}>Edit</button><button type="button" className="record-delete" disabled={busy} onClick={() => void removeContact(contact)}>Delete</button></div>
            </li>)}</ul>}
          </div>
        </section>

        <section className="checker-card sos-alert-panel" aria-labelledby="sos-alert-title">
          <div className="card-heading"><span className="card-step">02</span><div><h2 id="sos-alert-title">Prepare an alert</h2><p>The preview shows the exact recipient and message before each simulated send or SMS.</p></div></div>
          <label className="field" htmlFor="sos-recipient">Recipient
            <StyledSelect id="sos-recipient" value={selectedContactId} onChange={(value) => { setSelectedContactId(value); resetPreview(); }} disabled={contacts.length === 0} options={contacts.length === 0
              ? [{ value: "", label: "Add a trusted contact first" }]
              : contacts.map((contact) => ({ value: contact.contact_id, label: `${contact.name} · ${contact.phone_number}` }))} />
          </label>
          <label className="field" htmlFor="sos-sender-name">Your name for the message
            <input id="sos-sender-name" value={senderName} onChange={(event) => { setSenderName(event.target.value); resetPreview(); }} required minLength={2} maxLength={80} />
          </label>
          <div className="sos-location-box">
            <button type="button" className="secondary-button" disabled={locating} onClick={requestLocation}>{locating ? "Requesting location…" : coordinates ? "Refresh current location" : "Get my location (optional)"}</button>
            {coordinates && <p role="status">Location is held in this page only ({coordinates.latitude.toFixed(3)}, {coordinates.longitude.toFixed(3)}).</p>}
            <label className="record-consent"><input type="checkbox" checked={shareLocation} disabled={!coordinates} onChange={(event) => { setShareLocation(event.target.checked); resetPreview(); }} /><span>Separately consent to include this location in this alert. It will be visible in the preview.</span></label>
          </div>
          <p className="sos-message-scope">The message says you are asking for help and requests a call back. It includes no symptoms or health-record details. Location is omitted unless you separately enable it.</p>
          <button type="button" className="primary-button" disabled={busy || !selectedContactId || senderName.trim().length < 2 || (shareLocation && !coordinates) || providerMode === "misconfigured" || providerMode === "loading"} onClick={() => void preparePreview()}>{busy ? "Preparing preview…" : "Preview this alert"}</button>

          {preview && <section className="sos-preview" aria-labelledby="sos-preview-title">
            <p className="eyebrow">Check before confirming</p><h3 id="sos-preview-title">Message preview</h3>
            <dl><div><dt>To</dt><dd>{preview.recipient_name} · {preview.recipient_phone}</dd></div><div><dt>Mode</dt><dd>{preview.mode === "demo" ? "Demo only — no SMS" : "Twilio — sends an SMS on confirmation"}</dd></div><div><dt>Location</dt><dd>{preview.location_included ? "Included by separate consent" : "Not included"}</dd></div></dl>
            <pre>{preview.message_body}</pre>
            <p className="field-help">This preview expires at {new Date(preview.expires_at).toLocaleTimeString()} (local time). Any changes require a new preview.</p>
            <label className="record-consent"><input type="checkbox" checked={confirmAlert} onChange={(event) => setConfirmAlert(event.target.checked)} /><span>{preview.mode === "demo" ? "I reviewed this exact recipient and message and confirm a demo simulation. No message will be sent." : `I reviewed this exact recipient and message and confirm sending this SMS to ${preview.recipient_phone} now.`}</span></label>
            <button type="button" className="primary-button sos-confirm-button" disabled={!confirmAlert || busy} onClick={() => void confirmAndSend()}>{busy ? "Confirming…" : preview.mode === "demo" ? "Simulate alert (no SMS sent)" : "Send this SMS now"}</button>
          </section>}

          {alertResult && <section className="sos-send-result" role="status" aria-live="polite">
            <h3>{alertResult.provider === "demo" ? "Demo complete — nothing was sent" : "Provider response received"}</h3>
            <p>{alertResult.provider === "demo" ? "This was only a local simulation." : `Provider status: ${alertResult.status}. MediSense reports only the status returned by Twilio; “sent” does not mean the recipient received or read it.`}</p>
            <p>Recipient: {alertResult.recipient_name} · {alertResult.recipient_phone}</p>
            {alertResult.message_id && <p>Provider message ID: {alertResult.message_id}</p>}
          </section>}
        </section>
      </div>
      <p className="checker-disclaimer">Use this feature only with contacts who agreed to be listed. Emergency response is not provided through this app. For immediate danger, call the emergency service for your location directly.</p>
    </section>
  );
}
