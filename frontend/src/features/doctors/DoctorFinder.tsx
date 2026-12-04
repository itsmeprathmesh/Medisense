"use client";

import { FormEvent, useEffect, useState } from "react";
import { DoctorSearchResult, getDoctorProviderStatus, searchDoctors } from "@/lib/api";

type Coordinates = { latitude: number; longitude: number };

function checkedLabel(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.valueOf()) ? value : date.toLocaleString();
}

export default function DoctorFinder() {
  const [query, setQuery] = useState("");
  const [locationText, setLocationText] = useState("");
  const [coordinates, setCoordinates] = useState<Coordinates | null>(null);
  const [providerConfigured, setProviderConfigured] = useState(false);
  const [providerReady, setProviderReady] = useState(false);
  const [provider, setProvider] = useState("Google Maps manual search");
  const [shareConsent, setShareConsent] = useState(false);
  const [result, setResult] = useState<DoctorSearchResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [locating, setLocating] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    getDoctorProviderStatus().then((status) => {
      if (!active) return;
      setProviderConfigured(status.provider_configured);
      setProvider(status.provider);
    }).catch(() => {
      if (active) { setProviderConfigured(false); setProvider("Google Maps manual search"); }
    }).finally(() => { if (active) setProviderReady(true); });
    return () => { active = false; };
  }, []);

  const requestLocation = () => {
    if (!navigator.geolocation) { setError("Location is not available in this browser. Enter a city, postal code, or area instead."); return; }
    setLocating(true);
    setError("");
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setCoordinates({ latitude: position.coords.latitude, longitude: position.coords.longitude });
        setLocating(false);
      },
      (cause) => {
        setLocating(false);
        setError(cause.code === cause.PERMISSION_DENIED
          ? "Location permission was not granted. Enter a city, postal code, or area instead."
          : "Could not read your location. Enter a city, postal code, or area instead.");
      },
      { enableHighAccuracy: false, maximumAge: 60_000, timeout: 10_000 },
    );
  };

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!providerConfigured || !shareConsent) return;
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const data = await searchDoctors({
        query: query.trim(),
        location_text: locationText.trim() || null,
        latitude: coordinates?.latitude ?? null,
        longitude: coordinates?.longitude ?? null,
        consent_to_send: true,
      });
      setResult(data);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The provider search failed. Use manual Google Maps search instead.");
    } finally { setBusy(false); }
  };

  const manualSearchUrl = () => {
    const area = locationText.trim() || (coordinates ? `${coordinates.latitude},${coordinates.longitude}` : "");
    if (!query.trim() || !area) return "";
    const search = `${query.trim()} near ${area}`;
    return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(search)}`;
  };

  return (
    <section className="doctor-wrap" aria-labelledby="doctors-title" lang="en">
      <div className="doctor-heading">
        <p className="eyebrow">Doctor and clinic finder · Prototype</p>
        <h1 id="doctors-title">Find a provider near you</h1>
        <p>Search for a specialty or provider type in a city or area. You can also ask the browser for your location. Nothing is searched until you choose a provider and consent.</p>
      </div>

      <aside className="doctor-limits" role="note">
        <strong>Listings are not endorsements.</strong> Results and contact details come from Google Maps when its optional Places API is configured. Call the provider to verify the details, availability, and suitability. The search does not check appointments, clinical credentials, or opening status.
      </aside>

      <form className="checker-card doctor-search-form" onSubmit={(event) => void submit(event)}>
        <div className="card-heading"><span className="card-step">01</span><div><h2>Choose a search</h2><p>Search only for provider information. Do not include symptoms or other health details.</p></div></div>
        <div className="form-grid">
          <label className="field" htmlFor="doctor-query">Provider type or specialty
            <input id="doctor-query" value={query} onChange={(event) => setQuery(event.target.value)} maxLength={100} minLength={2} placeholder="For example, family doctor or cardiologist" required />
          </label>
          <label className="field" htmlFor="doctor-location">City, postal code, or area
            <input id="doctor-location" value={locationText} onChange={(event) => setLocationText(event.target.value)} maxLength={160} minLength={2} placeholder="For example, Pune or 411001" />
          </label>
          <div className="field field-wide doctor-location-row">
            <button type="button" className="secondary-button" disabled={locating} onClick={requestLocation}>{locating ? "Requesting location…" : "Use my current location"}</button>
            {coordinates && <span role="status">Browser location received ({coordinates.latitude.toFixed(3)}, {coordinates.longitude.toFixed(3)}). It stays in this page until you search or leave.</span>}
          </div>
        </div>

        {providerConfigured ? <label className="record-consent"><input type="checkbox" checked={shareConsent} onChange={(event) => setShareConsent(event.target.checked)} /><span>I consent to sending the search term and the location I selected (typed area and/or browser coordinates) to Google Places for this search. MediSense will not save the results or location.</span></label> : <p className="doctor-provider-state" role="status">{providerReady ? "Google Places API is not configured. The manual Google Maps search below is available without this app's provider integration." : "Checking provider setup…"}</p>}

        <div className="form-actions">
          {providerConfigured && <button type="submit" className="primary-button" disabled={busy || !shareConsent || !query.trim() || (!locationText.trim() && !coordinates)}>{busy ? "Searching…" : "Search provider listings"}</button>}
          {manualSearchUrl() && <a className="secondary-button doctor-manual-link" href={manualSearchUrl()} target="_blank" rel="noopener noreferrer">Open manual search in Google Maps ↗</a>}
        </div>
        {!providerConfigured && providerReady && <p className="field-help">Manual Maps opens an external site and sends the terms shown in the link when you click it. The external site has its own privacy and availability terms.</p>}
        {providerConfigured && <p className="field-help">Provider: {provider}. Search requests are not cached. The Google Places API may incur charges according to the configured Google Cloud project.</p>}
      </form>

      {error && <p className="form-alert form-alert-error" role="alert">{error}</p>}
      {result && <section className="doctor-results" aria-labelledby="doctor-results-title" aria-live="polite">
        <div className="doctor-results-meta"><div><p className="eyebrow">Source-checked results</p><h2 id="doctor-results-title">{result.status === "results" ? `${result.results.length} provider listing${result.results.length === 1 ? "" : "s"}` : "No provider listings returned"}</h2></div><p>Checked {checkedLabel(result.checked_at)}</p></div>
        <div className="google-attribution" translate="no"><a href="https://maps.google.com/" target="_blank" rel="noopener noreferrer">Google Maps</a></div>
        {result.status === "no_results" ? <p className="records-empty">No listings matched this search at the time checked. Try a broader provider term or use the manual Maps search.</p> : <ul className="doctor-list">{result.results.map((listing) => <li key={listing.place_id}>
          <div className="doctor-listing-head"><div><h3>{listing.provider_name}</h3>{listing.specialty && <p className="doctor-specialty">{listing.specialty}</p>}</div><a className="doctor-map-link" href={listing.maps_url} target="_blank" rel="noopener noreferrer">View in Google Maps ↗</a></div>
          {listing.address && <p className="doctor-address">{listing.address}</p>}
          {listing.phone && <p className="doctor-phone"><span>Contact</span> <a href={`tel:${encodeURIComponent(listing.phone)}`}>{listing.phone}</a></p>}
          {!listing.address && !listing.phone && <p className="doctor-address">No address or phone number was returned by the provider.</p>}
        </li>)}</ul>}
        <ul className="doctor-limitations">{result.limitations.map((limitation) => <li key={limitation}>{limitation}</li>)}</ul>
        <p className="doctor-source">Source: {result.provider} · Search result metadata is shown only for this page session and is not saved by MediSense.</p>
      </section>}
      <p className="checker-disclaimer">If you need urgent help, contact local emergency services directly. This directory does not assess symptoms or recommend a provider.</p>
    </section>
  );
}
