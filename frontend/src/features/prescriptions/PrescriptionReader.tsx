"use client";

import { ChangeEvent, useCallback, useEffect, useRef, useState } from "react";
import Image from "next/image";
import {
  ConfirmedPrescription,
  PrescriptionOCRResult,
  deletePrescription,
  listPrescriptions,
  prescriptionFileUrl,
  savePrescription,
  transcribePrescription,
} from "@/lib/api";

const MAX_BYTES = 10 * 1024 * 1024;

function readableDate(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.valueOf()) ? value : date.toLocaleString();
}

export default function PrescriptionReader() {
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const previewUrlRef = useRef("");
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [processConsent, setProcessConsent] = useState(false);
  const [saveConsent, setSaveConsent] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [ocrResult, setOcrResult] = useState<PrescriptionOCRResult | null>(null);
  const [editedText, setEditedText] = useState("");
  const [saved, setSaved] = useState<ConfirmedPrescription[]>([]);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const result = await listPrescriptions();
      setSaved(result.prescriptions);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load saved transcriptions.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    listPrescriptions().then((result) => {
      if (active) setSaved(result.prescriptions);
    }).catch((cause: unknown) => {
      if (active) setError(cause instanceof Error ? cause.message : "Could not load saved transcriptions.");
    }).finally(() => {
      if (active) setLoading(false);
    });
    return () => { active = false; };
  }, []);

  useEffect(() => () => {
    if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
  }, []);

  const chooseFile = (event: ChangeEvent<HTMLInputElement>) => {
    const selected = event.target.files?.[0] ?? null;
    if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
    previewUrlRef.current = selected ? URL.createObjectURL(selected) : "";
    setPreviewUrl(previewUrlRef.current);
    setFile(selected);
    setProcessConsent(false);
    setOcrResult(null);
    setEditedText("");
    setConfirmed(false);
    setSaveConsent(false);
    setError(selected && selected.size > MAX_BYTES ? "Images must be 10 MB or smaller." : "");
  };

  const transcribe = async () => {
    if (!file || !processConsent) return;
    setBusy(true);
    setError("");
    try {
      const result = await transcribePrescription(file);
      setOcrResult(result);
      setEditedText(result.extracted_text);
      setConfirmed(false);
      setSaveConsent(false);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Local OCR could not process the image. You may enter a transcription manually.");
    } finally {
      setBusy(false);
    }
  };

  const saveTranscription = async () => {
    if (!confirmed || !saveConsent || !editedText.trim()) return;
    setBusy(true);
    setError("");
    try {
      await savePrescription(editedText, file);
      if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
      previewUrlRef.current = "";
      setPreviewUrl("");
      setFile(null);
      setOcrResult(null);
      setEditedText("");
      setConfirmed(false);
      setSaveConsent(false);
      setProcessConsent(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The transcription could not be saved.");
    } finally {
      setBusy(false);
    }
  };

  const removeTranscription = async (prescription: ConfirmedPrescription) => {
    if (!window.confirm("Delete this saved transcription and its original image?")) return;
    setBusy(true);
    setError("");
    try {
      await deletePrescription(prescription.prescription_id);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The transcription could not be deleted.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="prescription-wrap" aria-labelledby="prescription-title" lang="en">
      <div className="prescription-heading">
        <p className="eyebrow">Prescription reader · Prototype</p>
        <h1 id="prescription-title">Transcribe visible text</h1>
        <p>OCR may misread names, strengths, and instructions. Compare each character with the original before confirming.</p>
      </div>

      <aside className="records-privacy" role="note"><strong>Transcription only.</strong> MediSense does not identify medicines, fill in missing text, check doses, or recommend schedules. Ask a pharmacist or prescriber about anything unclear. Use synthetic, licensed, or properly de-identified information only.</aside>
      {error && <p className="form-alert form-alert-error" role="alert">{error}</p>}

      <div className="prescription-workspace">
        <section className="checker-card prescription-input" aria-labelledby="upload-prescription-title">
          <div className="card-heading"><span className="card-step">01</span><div><h2 id="upload-prescription-title">Choose an image</h2><p>PNG or JPEG up to 10 MB. The image is processed locally and is not saved until you confirm.</p></div></div>
          <label className="field" htmlFor="prescription-image">Prescription image
            <input id="prescription-image" ref={fileInputRef} type="file" accept="image/png,image/jpeg,.png,.jpg,.jpeg" onChange={chooseFile} />
          </label>
          {previewUrl && <div className="prescription-preview"><Image unoptimized width={600} height={400} src={previewUrl} alt="Selected prescription image for manual comparison" /><span>Selected image preview</span></div>}
          <label className="record-consent"><input type="checkbox" checked={processConsent} onChange={(event) => setProcessConsent(event.target.checked)} /><span>I consent to processing this image with local OCR. The OCR result will be provisional and requires my review.</span></label>
          <button type="button" className="primary-button" disabled={!file || !processConsent || file.size > MAX_BYTES || busy} onClick={() => void transcribe()}>{busy ? "Reading visible text…" : "Transcribe locally"}</button>
          <p className="field-help">RapidOCR text detection is tuned for clear printed English. Handwriting and Hindi/Marathi text may be missed or misread.</p>
        </section>

        <section className="checker-card transcription-panel" aria-labelledby="transcription-title">
          <div className="card-heading"><span className="card-step">02</span><div><h2 id="transcription-title">Review and correct</h2><p>Nothing is saved from OCR. Edit the text below against the original image.</p></div></div>
          {ocrResult && <div className={ocrResult.status === "no_text_detected" ? "ocr-status ocr-status-empty" : "ocr-status"} role="status">{ocrResult.status === "no_text_detected" ? "No text was detected. You can enter a transcription manually." : `Provisional OCR output · ${ocrResult.engine} · manual review required`}</div>}
          {ocrResult && ocrResult.lines.length > 0 && <div className="ocr-lines" aria-label="OCR lines and recognition confidence">{ocrResult.lines.map((line, index) => <div className={line.low_confidence ? "ocr-line ocr-line-low" : "ocr-line"} key={`${index}-${line.text}`}><span>{line.text}</span><strong>{line.low_confidence ? "Review carefully" : "OCR signal"} · {Math.round(line.ocr_confidence * 100)}%</strong></div>)}</div>}
          {ocrResult && <ul className="ocr-limitations">{ocrResult.limitations.map((limitation) => <li key={limitation}>{limitation}</li>)}</ul>}
          <label className="field" htmlFor="confirmed-transcription">Transcribed text <span className="required">Review required</span>
            <textarea id="confirmed-transcription" value={editedText} onChange={(event) => { setEditedText(event.target.value); setConfirmed(false); }} maxLength={10_000} rows={9} placeholder="The OCR result appears here. You can also type visible text manually." />
            <span className="field-help">{editedText.length}/10,000 characters. Text remains raw; no medication fields or schedule are inferred.</span>
          </label>
          <label className="record-consent"><input type="checkbox" checked={confirmed} onChange={(event) => setConfirmed(event.target.checked)} /><span>I compared this text with the original image and confirm it is my transcription. I will verify unclear writing with a pharmacist or prescriber.</span></label>
          <label className="record-consent"><input type="checkbox" checked={saveConsent} onChange={(event) => setSaveConsent(event.target.checked)} /><span>I consent to saving this confirmed transcription and the original image locally on this device.</span></label>
          <button type="button" className="primary-button" disabled={!editedText.trim() || !confirmed || !saveConsent || busy} onClick={() => void saveTranscription()}>{busy ? "Saving…" : "Confirm and save transcription"}</button>
        </section>
      </div>

      <section className="prescription-history" aria-labelledby="prescription-history-title">
        <div className="records-panel-heading"><div><p className="eyebrow">User-confirmed records</p><h2 id="prescription-history-title">Saved transcriptions <span className="count-badge">{saved.length}</span></h2></div></div>
        {loading ? <p className="records-empty" role="status">Loading saved transcriptions…</p> : saved.length === 0 ? <p className="records-empty">No confirmed transcriptions have been saved.</p> : <ul className="records-list prescription-list">{saved.map((item) => <li className="prescription-record" key={item.prescription_id}>
          <div className="record-card-heading"><div><span className="record-kind">User-confirmed transcription</span><h3>{readableDate(item.created_at)}</h3></div><button type="button" className="record-delete" disabled={busy} onClick={() => void removeTranscription(item)}>Delete</button></div>
          <div className={item.image_mime_type ? "prescription-saved-content" : ""}>
            {item.image_mime_type && <a href={prescriptionFileUrl(item.prescription_id)} target="_blank" rel="noreferrer"><Image unoptimized width={600} height={400} src={prescriptionFileUrl(item.prescription_id)} alt="Original prescription image saved with the confirmed transcription" /></a>}
            <pre>{item.confirmed_text}</pre>
          </div>
          <p className="field-help">Visible text copied by the user. No medicine validation or schedule inference was performed.</p>
        </li>)}</ul>}
      </section>
      <p className="checker-disclaimer">The saved text is marked user-confirmed; this does not certify that it matches the prescription. Follow the original clinician or pharmacy instructions.</p>
    </section>
  );
}
