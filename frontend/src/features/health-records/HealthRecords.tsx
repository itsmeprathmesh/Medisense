"use client";

import { ChangeEvent, FormEvent, useCallback, useEffect, useState } from "react";
import {
  AssessmentReport,
  HealthRecord,
  deleteAssessment,
  deleteHealthRecord,
  healthRecordFileUrl,
  listAssessments,
  listHealthRecords,
  uploadHealthRecord,
} from "@/lib/api";
import { StyledSelect } from "@/components/ui/styled-select";

const MAX_BYTES = 10 * 1024 * 1024;

function readableDate(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.valueOf()) ? value : date.toLocaleString();
}

function readableSize(bytes: number) {
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function HealthRecords() {
  const [records, setRecords] = useState<HealthRecord[]>([]);
  const [assessments, setAssessments] = useState<AssessmentReport[]>([]);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [linkedAssessment, setLinkedAssessment] = useState("");
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reportFilter, setReportFilter] = useState("");
  const [documentFilter, setDocumentFilter] = useState("");
  const normalizedReportFilter = reportFilter.trim().toLocaleLowerCase();
  const normalizedDocumentFilter = documentFilter.trim().toLocaleLowerCase();
  const filteredAssessments = assessments.filter((assessment) =>
    !normalizedReportFilter || assessment.user_report.description.toLocaleLowerCase().includes(normalizedReportFilter),
  );
  const filteredRecords = records.filter((record) =>
    !normalizedDocumentFilter || `${record.title} ${record.mime_type}`.toLocaleLowerCase().includes(normalizedDocumentFilter),
  );

  const refresh = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [recordResponse, assessmentResponse] = await Promise.all([listHealthRecords(), listAssessments()]);
      setRecords(recordResponse.records);
      setAssessments(assessmentResponse.assessments);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load local health records.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    Promise.all([listHealthRecords(), listAssessments()])
      .then(([recordResponse, assessmentResponse]) => {
        if (!active) return;
        setRecords(recordResponse.records);
        setAssessments(assessmentResponse.assessments);
      })
      .catch((cause: unknown) => {
        if (active) setError(cause instanceof Error ? cause.message : "Could not load local health records.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, []);

  const chooseFile = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0] ?? null;
    setSelectedFile(file);
    setError(file && file.size > MAX_BYTES ? "Files must be 10 MB or smaller." : "");
  };

  const saveRecord = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!consent || !selectedFile) return;
    if (selectedFile.size > MAX_BYTES) {
      setError("Files must be 10 MB or smaller.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await uploadHealthRecord(selectedFile, title, linkedAssessment);
      setSelectedFile(null);
      setTitle("");
      setLinkedAssessment("");
      setConsent(false);
      const input = document.getElementById("health-record-file") as HTMLInputElement | null;
      if (input) input.value = "";
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The health record could not be saved.");
    } finally {
      setBusy(false);
    }
  };

  const removeRecord = async (record: HealthRecord) => {
    if (!window.confirm(`Delete “${record.title}” and its local file?`)) return;
    setBusy(true);
    setError("");
    try {
      await deleteHealthRecord(record.record_id);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The document could not be deleted.");
    } finally {
      setBusy(false);
    }
  };

  const removeAssessment = async (assessment: AssessmentReport) => {
    if (!window.confirm("Delete this saved assessment report? Linked documents will remain in the library.")) return;
    setBusy(true);
    setError("");
    try {
      await deleteAssessment(assessment.assessment_id);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The assessment could not be deleted.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="records-wrap" aria-labelledby="records-title" lang="en">
      <div className="records-heading">
        <p className="eyebrow">Health records · Prototype</p>
        <h1 id="records-title">Your local records</h1>
        <p>View and delete assessment reports, or add a document you choose to keep on this device.</p>
      </div>

      <aside className="records-privacy" role="note">
        <strong>Local storage only.</strong> The app has no sign-in or access controls. Keep the API on loopback and use synthetic, licensed, or properly de-identified data. Uploaded documents are stored outside the public web directory and are not sent to the AI provider.
      </aside>

      {error && <p className="form-alert form-alert-error" role="alert">{error}</p>}

      <form className="checker-card record-upload" onSubmit={saveRecord}>
        <div className="card-heading"><span className="card-step">＋</span><div><h2>Add a health document</h2><p>Supported formats: PDF, PNG, or JPEG. Maximum size: 10 MB.</p></div></div>
        <div className="form-grid">
          <label className="field field-wide" htmlFor="health-record-file">Choose a file <span className="required">Required</span>
            <input id="health-record-file" type="file" accept="application/pdf,image/png,image/jpeg,.pdf,.png,.jpg,.jpeg" required onChange={chooseFile} />
            <span className="field-help">The server checks file signatures and stores the file under a generated name.</span>
          </label>
          <label className="field">Record label <span className="optional">Optional</span>
            <input value={title} onChange={(event) => setTitle(event.target.value)} maxLength={120} placeholder="For example, lab report" />
          </label>
          <label className="field">Link to an assessment <span className="optional">Optional</span>
            <StyledSelect value={linkedAssessment} onChange={setLinkedAssessment} options={[
              { value: "", label: "No linked assessment" },
              ...assessments.map((item) => ({ value: item.assessment_id, label: `${readableDate(item.created_at)} · ${item.user_report.description.slice(0, 50)}` })),
            ]} />
          </label>
        </div>
        <label className="record-consent"><input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} /><span>I consent to saving this document locally on this device. I understand this unauthenticated prototype is not for real patient data or remote use.</span></label>
        <div className="form-actions"><span className="field-help">{selectedFile ? `${selectedFile.name} · ${readableSize(selectedFile.size)}` : "No document selected"}</span><button className="primary-button" type="submit" disabled={!consent || !selectedFile || busy || selectedFile.size > MAX_BYTES}>{busy ? "Saving…" : "Save document"}</button></div>
      </form>

      <div className="records-columns">
        <section className="records-panel" id="assessments" aria-labelledby="assessments-title">
          <div className="records-panel-heading"><div><p className="eyebrow">Assessment history</p><h2 id="assessments-title">Saved reports <span className="count-badge">{assessments.length}</span></h2></div></div>
          <label className="records-filter" htmlFor="assessment-filter">Filter reports by description<input id="assessment-filter" type="search" value={reportFilter} onChange={(event) => setReportFilter(event.target.value)} placeholder="Search saved reports" /></label>
          {loading ? <p className="records-empty" role="status">Loading local records…</p> : assessments.length === 0 ? <p className="records-empty">No saved assessments yet. A report appears here after you choose to save it.</p> : filteredAssessments.length === 0 ? <p className="records-empty" role="status">No reports match this search.</p> : <ul className="records-list">{filteredAssessments.map((assessment) => {
            const alerts = assessment.safety_evaluation.alerts;
            return <li className="record-card" id={`assessment-${assessment.assessment_id}`} key={assessment.assessment_id}>
              <div className="record-card-heading"><div><span className="record-kind">Assessment report</span><h3>{readableDate(assessment.created_at)}</h3></div><span className={alerts.length ? "record-status record-status-warning" : "record-status"}>{alerts.length ? `${alerts.length} warning${alerts.length === 1 ? "" : "s"}` : "Saved"}</span></div>
              <p className="record-description">{assessment.user_report.description}</p>
              {alerts.length > 0 && <ul className="record-alerts">{alerts.map((alert) => <li key={alert.rule_id}>{alert.warning_text}</li>)}</ul>}
              <details><summary>Report details</summary><p>Assessment ID: {assessment.assessment_id}</p><p>Phrase matches: {assessment.symptom_extraction.candidates.map((candidate) => candidate.label).join(", ") || "No supported phrase matched"}</p><p>Uncertainty count: {assessment.uncertainties.length}</p><p>{assessment.limitations.join(" ")}</p></details>
              <button type="button" className="record-delete" disabled={busy} onClick={() => void removeAssessment(assessment)}>Delete report</button>
            </li>;
          })}</ul>}
        </section>

        <section className="records-panel" aria-labelledby="documents-title">
          <div className="records-panel-heading"><div><p className="eyebrow">User-uploaded documents</p><h2 id="documents-title">Your documents <span className="count-badge">{records.length}</span></h2></div></div>
          <label className="records-filter" htmlFor="document-filter">Filter documents by title or format<input id="document-filter" type="search" value={documentFilter} onChange={(event) => setDocumentFilter(event.target.value)} placeholder="Search local documents" /></label>
          {loading ? <p className="records-empty" role="status">Loading local documents…</p> : records.length === 0 ? <p className="records-empty">No documents have been added.</p> : filteredRecords.length === 0 ? <p className="records-empty" role="status">No documents match this search.</p> : <ul className="records-list">{filteredRecords.map((record) => <li className="record-card" key={record.record_id}>
            <div className="record-card-heading"><div><span className="record-kind">{record.mime_type.replace("image/", "").toUpperCase()}</span><h3>{record.title}</h3></div><span className="record-status">{readableSize(record.size_bytes)}</span></div>
            <p className="record-description">Added {readableDate(record.created_at)}</p>
            {record.assessment_id && <a className="record-linked" href={`#assessment-${record.assessment_id}`}>View linked assessment</a>}
            <div className="record-actions"><a className="secondary-button" href={healthRecordFileUrl(record.record_id)} target="_blank" rel="noreferrer">View document</a><button type="button" className="record-delete" disabled={busy} onClick={() => void removeRecord(record)}>Delete document</button></div>
          </li>)}</ul>}
        </section>
      </div>
      <p className="checker-disclaimer">Deleting an assessment removes its saved report. Any linked uploaded document remains separate and can be deleted from the documents list.</p>
    </section>
  );
}
