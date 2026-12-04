"use client";

import { FormEvent, useRef, useState } from "react";
import {
  AssessmentReport,
  AIExplanation,
  FollowUpAnswer,
  FollowUpQuestion,
  IntakeData,
  SafetyAnswer,
  SafetyEvaluation,
  SymptomExtraction,
  createAssessment,
  evaluateSafety,
  extractSymptoms,
  selectFollowUps,
  requestAIExplanation,
} from "@/lib/api";

type IntakeForm = {
  age_band: string;
  description: string;
  onset: string;
  duration: string;
  severity: string;
  progression: string;
  medical_history: string;
  current_medicines: string;
  temperature_c: string;
};

const EMPTY_INTAKE: IntakeForm = {
  age_band: "",
  description: "",
  onset: "",
  duration: "",
  severity: "",
  progression: "",
  medical_history: "",
  current_medicines: "",
  temperature_c: "",
};

const STEP_LABELS = ["Your information", "Follow-up", "Review"];

function makeIntake(form: IntakeForm): IntakeData {
  const value: IntakeData = {
    description: form.description,
    age_band: form.age_band ? (form.age_band as IntakeData["age_band"]) : undefined,
    onset: form.onset || undefined,
    duration: form.duration || undefined,
    severity: form.severity ? (form.severity as IntakeData["severity"]) : undefined,
    progression: form.progression ? (form.progression as IntakeData["progression"]) : undefined,
    medical_history: form.medical_history || undefined,
    current_medicines: form.current_medicines || undefined,
  };
  if (form.temperature_c) {
    const temperature = Number(form.temperature_c);
    if (Number.isFinite(temperature)) value.temperature_c = temperature;
  }
  return value;
}

export default function SymptomChecker() {
  const [form, setForm] = useState<IntakeForm>(EMPTY_INTAKE);
  const [step, setStep] = useState(0);
  const [extraction, setExtraction] = useState<SymptomExtraction | null>(null);
  const [questions, setQuestions] = useState<FollowUpQuestion[]>([]);
  const [followUpAnswers, setFollowUpAnswers] = useState<Record<string, FollowUpAnswer>>({});
  const [safetyAnswers, setSafetyAnswers] = useState<Record<string, SafetyAnswer["answer"]>>({});
  const [safety, setSafety] = useState<SafetyEvaluation | null>(null);
  const [report, setReport] = useState<AssessmentReport | null>(null);
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [safetyBusy, setSafetyBusy] = useState(false);
  const [error, setError] = useState("");
  const [safetyError, setSafetyError] = useState("");
  const safetyRequestSequence = useRef(0);

  const setField = (name: keyof IntakeForm, value: string) => {
    setForm((current) => ({ ...current, [name]: value }));
  };

  const currentSafetyAnswers = (next = safetyAnswers): SafetyAnswer[] =>
    questions
      .filter((question) => question.purpose === "safety_screen")
      .map((question) => ({
        question_id: question.id,
        answer: next[question.id] ?? "unknown",
      }));

  const currentDetails = (next = followUpAnswers) =>
    Object.values(next)
      .filter((answer) => answer.question_id.startsWith("detail_") && answer.value?.trim())
      .map((answer) => answer.value!.trim());

  const refreshSafety = async (
    answers = currentSafetyAnswers(),
    details = currentDetails(),
  ) => {
    const requestId = ++safetyRequestSequence.current;
    setSafetyBusy(true);
    setSafetyError("");
    try {
      const result = await evaluateSafety(form.description, answers, details);
      if (requestId === safetyRequestSequence.current) setSafety(result);
      return result;
    } catch (cause) {
      if (requestId === safetyRequestSequence.current) {
        setSafetyError(cause instanceof Error ? cause.message : "Safety check failed. Please retry.");
      }
      throw cause;
    } finally {
      if (requestId === safetyRequestSequence.current) setSafetyBusy(false);
    }
  };

  const startFollowUp = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const intake = makeIntake(form);
      const initialSafety = await evaluateSafety(intake.description, []);
      const extracted = await extractSymptoms(intake.description);
      const missingFields = (["onset", "duration", "severity", "progression"] as const)
        .filter((field) => !intake[field]);
      const configured = await selectFollowUps(
        extracted.candidates.map((candidate) => candidate.id),
        [...missingFields],
      );
      setExtraction(extracted);
      setQuestions(configured.questions);
      setSafety(initialSafety);
      setFollowUpAnswers(Object.fromEntries(configured.questions
        .filter((question) => question.purpose === "clarification")
        .map((question) => [question.id, { question_id: question.id, status: "asked" as const }])));
      setSafetyAnswers({});
      setReport(null);
      setStep(1);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not prepare this assessment. Please retry.");
    } finally {
      setBusy(false);
    }
  };

  const chooseSafetyAnswer = (questionId: string, answer: SafetyAnswer["answer"]) => {
    const next = { ...safetyAnswers, [questionId]: answer };
    setSafetyAnswers(next);
    void refreshSafety(currentSafetyAnswers(next)).catch(() => undefined);
  };

  const updateFollowUp = (question: FollowUpQuestion, value: string, status: FollowUpAnswer["status"]) => {
    const next = {
      ...followUpAnswers,
      [question.id]: { question_id: question.id, status, value: value || undefined },
    };
    setFollowUpAnswers(next);
    if (question.id.startsWith("detail_") && value.trim()) {
      void refreshSafety(currentSafetyAnswers(), currentDetails(next)).catch(() => undefined);
    }
  };

  const reviewAssessment = async () => {
    setError("");
    try {
      await refreshSafety();
      setStep(2);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch {
      setError("The backend safety check could not be completed. Retry before reviewing or saving.");
    }
  };

  const saveAssessment = async () => {
    if (!consent) return;
    setBusy(true);
    setError("");
    try {
      const result = await createAssessment(
        makeIntake(form),
        Object.values(followUpAnswers),
        currentSafetyAnswers(),
      );
      setReport(result);
      setStep(3);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not save the assessment. Please retry.");
    } finally {
      setBusy(false);
    }
  };

  const restart = () => {
    setForm(EMPTY_INTAKE);
    setStep(0);
    setExtraction(null);
    setQuestions([]);
    setFollowUpAnswers({});
    setSafetyAnswers({});
    setSafety(null);
    setReport(null);
    setConsent(false);
    setError("");
    setSafetyError("");
  };

  const safetyQuestions = questions.filter((question) => question.purpose === "safety_screen");
  const clarificationQuestions = questions.filter((question) => question.purpose === "clarification");

  return (
    <section className="checker-wrap" id="safety" aria-labelledby="checker-title" lang="en">
      <div className="checker-heading">
        <p className="eyebrow">Symptom checker · Prototype</p>
        <h1 id="checker-title">Organize what you’re experiencing</h1>
        <p>Share only what you choose. Your own words are kept with the report; phrase matching is limited and may not recognize your wording.</p>
      </div>

      {step < 3 && (
        <ol className="stepper" aria-label="Assessment steps">
          {STEP_LABELS.map((label, index) => (
            <li key={label} className={index === step ? "step-active" : index < step ? "step-complete" : ""} aria-current={index === step ? "step" : undefined}>
              <span className="step-number">{index + 1}</span><span>{label}</span>
            </li>
          ))}
        </ol>
      )}

      {error && <div className="form-alert form-alert-error" role="alert">{error}</div>}

      {step === 0 && (
        <form className="checker-card" onSubmit={startFollowUp}>
          <div className="card-heading"><span className="card-step">01</span><div><h2>Your information</h2><p>Describe the concern in your own words. No name or precise location is requested.</p></div></div>
          <div className="form-grid">
            <label className="field">
              <span>Age band <span className="optional">Optional</span></span>
              <select value={form.age_band} onChange={(event) => setField("age_band", event.target.value)}>
                <option value="">Prefer not to say / not provided</option>
                <option value="under_18">Under 18</option><option value="18_39">18–39</option><option value="40_64">40–64</option><option value="65_plus">65+</option>
              </select>
            </label>
            <div className="field field-wide">
              <label htmlFor="symptom-description">What are you experiencing? <span className="required">Required</span></label>
              <textarea id="symptom-description" value={form.description} onChange={(event) => setField("description", event.target.value)} maxLength={3000} rows={5} placeholder="Use your own words. For example, ‘I have had a cough since yesterday.’" required />
              <span className="field-help">{form.description.length}/3000 characters. This wording is retained in your report.</span>
            </div>
            <label className="field"><span>When did it begin? <span className="optional">Optional</span></span><input value={form.onset} onChange={(event) => setField("onset", event.target.value)} maxLength={120} placeholder="For example, this morning" /></label>
            <label className="field"><span>How long has it lasted? <span className="optional">Optional</span></span><input value={form.duration} onChange={(event) => setField("duration", event.target.value)} maxLength={120} placeholder="For example, about two days" /></label>
            <label className="field"><span>How would you describe its severity? <span className="optional">Optional</span></span><select value={form.severity} onChange={(event) => setField("severity", event.target.value)}><option value="">Not provided</option><option value="mild">Mild</option><option value="moderate">Moderate</option><option value="severe">Severe</option><option value="unsure">Unsure</option></select></label>
            <label className="field"><span>How has it changed? <span className="optional">Optional</span></span><select value={form.progression} onChange={(event) => setField("progression", event.target.value)}><option value="">Not provided</option><option value="improving">Improving</option><option value="unchanged">Unchanged</option><option value="worsening">Worsening</option><option value="unsure">Unsure</option></select></label>
            <label className="field"><span>Temperature in °C <span className="optional">Optional · user-entered</span></span><input type="number" min="25" max="50" step="0.1" value={form.temperature_c} onChange={(event) => setField("temperature_c", event.target.value)} placeholder="If measured" /></label>
            <label className="field"><span>Relevant health history <span className="optional">Optional</span></span><textarea value={form.medical_history} onChange={(event) => setField("medical_history", event.target.value)} maxLength={1000} rows={3} placeholder="Only if you choose to share" /></label>
            <label className="field"><span>Current medicines <span className="optional">Optional</span></span><textarea value={form.current_medicines} onChange={(event) => setField("current_medicines", event.target.value)} maxLength={1000} rows={3} placeholder="Only if you choose to share" /></label>
          </div>
          <div className="form-actions"><span className="field-help">The next step checks configured warning signs and asks limited follow-up questions.</span><button className="primary-button" type="submit" disabled={busy || !form.description.trim()}>{busy ? "Preparing…" : "Continue to follow-up"}<span aria-hidden="true">→</span></button></div>
        </form>
      )}

      {step === 1 && extraction && (
        <div className="checker-card">
          <div className="card-heading"><span className="card-step">02</span><div><h2>Warning signs and follow-up</h2><p>Unknown and skipped responses stay unresolved; they are not treated as “no.”</p></div></div>

          {safety?.alerts.map((alert) => (
            <div className="emergency-alert" role="alert" key={alert.rule_id}>
              <span className="emergency-icon" aria-hidden="true">!</span>
              <div><p className="alert-eyebrow">Immediate action</p><h3>{alert.warning_text}</h3><p>{alert.recommended_action}</p>{alert.conflicting_evidence && <p className="conflict-note">Your answers contain conflicting information. This warning is retained.</p>}</div>
            </div>
          ))}
          {safetyBusy && <p className="inline-status" role="status">The backend safety rules are checking your reported answers…</p>}
          {safetyError && <div className="form-alert form-alert-error" role="alert">{safetyError}<button type="button" className="text-button" onClick={() => void refreshSafety().catch(() => undefined)}>Retry safety check</button></div>}

          <div className="question-section">
            <div className="question-section-heading"><h3>Configured warning-sign questions</h3><p>This limited list is not a complete safety check. If you may be experiencing an emergency, contact local emergency services directly.</p></div>
            <div className="question-list">
              {safetyQuestions.map((question, index) => (
                <label className="question-row" key={question.id}>
                  <span className="question-index">{String(index + 1).padStart(2, "0")}</span>
                  <span className="question-copy"><strong>{question.prompt}</strong><small>{question.reason}</small></span>
                  <select aria-label={question.prompt} value={safetyAnswers[question.id] ?? ""} onChange={(event) => event.target.value && chooseSafetyAnswer(question.id, event.target.value as SafetyAnswer["answer"])}>
                    <option value="">Choose / not answered</option><option value="yes">Yes</option><option value="no">No</option><option value="unknown">I’m unsure</option><option value="skipped">Skip</option>
                  </select>
                </label>
              ))}
            </div>
          </div>

          {clarificationQuestions.length > 0 && (
            <div className="question-section">
              <div className="question-section-heading"><h3>Details that may help organize your report</h3><p>These questions come from a small versioned configuration. You may leave any answer unknown or skip it.</p></div>
              <div className="clarification-list">
                {clarificationQuestions.map((question) => {
                  const answer = followUpAnswers[question.id] ?? { question_id: question.id, status: "asked" as const };
                  return <div className="clarification-card" key={question.id}>
                    <label htmlFor={`followup-${question.id}`}>{question.prompt}</label>
                    <p>{question.reason}</p>
                    {question.response_type === "free_text" || question.response_type === "free_text_optional" ? (
                      <textarea id={`followup-${question.id}`} value={answer.value ?? ""} maxLength={1000} rows={2} onChange={(event) => updateFollowUp(question, event.target.value, event.target.value.trim() ? "answered" : "asked")} />
                    ) : (
                      <select id={`followup-${question.id}`} value={answer.value ?? ""} onChange={(event) => updateFollowUp(question, event.target.value, event.target.value ? event.target.value === "unknown" ? "unknown" : event.target.value === "skipped" ? "skipped" : "answered" : "asked")}>
                        <option value="">Choose / not answered</option>{question.choices.map((choice) => <option value={choice} key={choice}>{choice}</option>)}<option value="unknown">Unknown</option><option value="skipped">Skip</option>
                      </select>
                    )}
                    {(question.response_type === "free_text" || question.response_type === "free_text_optional") && (
                      <div className="answer-state-actions"><button type="button" aria-pressed={answer.status === "unknown"} className={answer.status === "unknown" ? "answer-state selected" : "answer-state"} onClick={() => updateFollowUp(question, "", "unknown")}>Mark unknown</button><button type="button" aria-pressed={answer.status === "skipped"} className={answer.status === "skipped" ? "answer-state selected" : "answer-state"} onClick={() => updateFollowUp(question, "", "skipped")}>Skip question</button></div>
                    )}
                    <span className="answer-status">Response status: {answer.status}</span>
                  </div>;
                })}
              </div>
            </div>
          )}

          <div className="extraction-preview"><div className="section-kicker">Deterministic phrase matching · {extraction.vocabulary_version}</div><p className="original-quote">“{extraction.original_text}”</p><p className="field-help">{extraction.limitations}</p>{extraction.candidates.length > 0 ? <ul className="candidate-list">{extraction.candidates.map((candidate) => <li key={candidate.id}><span>{candidate.label}</span><span className={`candidate-state candidate-${candidate.status}`}>{candidate.status}</span></li>)}</ul> : <p className="unclassified-note">No phrase from the supported vocabulary was matched. The wording remains unclassified.</p>}</div>

          <div className="form-actions"><button type="button" className="secondary-button" onClick={() => setStep(0)}>Back to your information</button><button type="button" className="primary-button" disabled={safetyBusy} onClick={() => void reviewAssessment()}>{safetyBusy ? "Checking…" : "Review before saving"}<span aria-hidden="true">→</span></button></div>
        </div>
      )}

      {step === 2 && extraction && (
        <div className="checker-card">
          <div className="card-heading"><span className="card-step">03</span><div><h2>Review your information</h2><p>Check the information and warning results below. Saving requires your explicit consent.</p></div></div>
          {safety?.alerts.map((alert) => <div className="emergency-alert" role="alert" key={alert.rule_id}><span className="emergency-icon" aria-hidden="true">!</span><div><p className="alert-eyebrow">Immediate action</p><h3>{alert.warning_text}</h3><p>{alert.recommended_action}</p>{alert.conflicting_evidence && <p className="conflict-note">Conflicting responses were reported; the warning remains in this report.</p>}</div></div>)}
          <section className="review-block"><h3>Your report</h3><dl className="review-grid"><div><dt>Original description</dt><dd>{form.description}</dd></div><div><dt>Age band</dt><dd>{form.age_band || "Not provided"}</dd></div><div><dt>Onset</dt><dd>{form.onset || followUpAnswers.onset?.value || "Unknown / not provided"}</dd></div><div><dt>Duration</dt><dd>{form.duration || followUpAnswers.duration?.value || "Unknown / not provided"}</dd></div><div><dt>User-reported severity</dt><dd>{form.severity || followUpAnswers.severity?.value || "Unknown / not provided"}</dd></div><div><dt>Progression</dt><dd>{form.progression || followUpAnswers.progression?.value || "Unknown / not provided"}</dd></div><div><dt>User-entered temperature</dt><dd>{form.temperature_c ? `${form.temperature_c} °C` : "Not provided"}</dd></div><div><dt>Medical history provided</dt><dd>{form.medical_history || "Not provided"}</dd></div><div><dt>Current medicines provided</dt><dd>{form.current_medicines || "Not provided"}</dd></div></dl></section>
          <section className="review-block"><h3>Phrase matches and uncertainty</h3><p className="original-quote">“{extraction.original_text}”</p>{extraction.candidates.length ? <ul className="candidate-list">{extraction.candidates.map((candidate) => <li key={candidate.id}><span>{candidate.label} · “{candidate.matches.map((match) => match.matched_text).join("; ") }”</span><span className={`candidate-state candidate-${candidate.status}`}>{candidate.status}</span></li>)}</ul> : <p className="unclassified-note">No supported phrase matched; nothing was inferred.</p>}</section>
          <section className="review-block"><h3>Warning-sign responses</h3>{safety?.status === "incomplete" && <p className="uncertainty-callout">Some warning-sign responses are missing, unknown, or skipped. That is not a “no” and does not mean safe.</p>}{safety?.status === "no_configured_warning_reported" && <p className="uncertainty-callout">No configured warning sign was reported in the answers. This is not an all-clear; the configured examples are incomplete.</p>}<ul className="answer-review">{safetyQuestions.map((question) => <li key={question.id}><span>{question.prompt}</span><strong>{safetyAnswers[question.id] ?? "unknown (not answered)"}</strong></li>)}</ul></section>
          <section className="review-block"><h3>Follow-up responses</h3><ul className="answer-review">{clarificationQuestions.map((question) => {const answer=followUpAnswers[question.id]??{status:"asked" as const};return <li key={question.id}><span>{question.prompt}</span><strong>{answer.value || answer.status}</strong></li>;})}</ul></section>
          <div className="consent-box"><label><input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} /><span>I consent to saving this report to the local MediSense AI database on this device. I understand this is an unauthenticated research prototype and not for real multi-user or remote use.</span></label></div>
          <div className="form-actions"><button type="button" className="secondary-button" onClick={() => setStep(1)}>Back to follow-up</button><button type="button" className="primary-button" disabled={!consent || busy} onClick={() => void saveAssessment()}>{busy ? "Saving…" : "Confirm consent and save report"}</button></div>
        </div>
      )}

      {step === 3 && report && <AssessmentResult report={report} onRestart={restart} />}
      <p className="checker-disclaimer">This prototype does not diagnose, prescribe, or establish that you are safe. If you may be experiencing an emergency, contact local emergency services directly.</p>
    </section>
  );
}

function AssessmentResult({ report, onRestart }: { report: AssessmentReport; onRestart: () => void }) {
  const [shareConsent, setShareConsent] = useState(false);
  const [aiBusy, setAiBusy] = useState(false);
  const [aiError, setAiError] = useState("");
  const [aiExplanation, setAiExplanation] = useState<AIExplanation | null>(null);
  const hasAlerts = report.safety_evaluation.alerts.length > 0;
  const generateExplanation = async () => {
    setAiBusy(true);
    setAiError("");
    try {
      setAiExplanation(await requestAIExplanation(report.assessment_id));
    } catch (cause) {
      setAiError(cause instanceof Error ? cause.message : "Could not request a source-grounded explanation.");
    } finally {
      setAiBusy(false);
    }
  };
  return (
    <article className="checker-card report-card" aria-labelledby="report-title">
      {hasAlerts && report.safety_evaluation.alerts.map((alert) => <div className="emergency-alert" role="alert" key={alert.rule_id}><span className="emergency-icon" aria-hidden="true">!</span><div><p className="alert-eyebrow">Immediate action · preserved warning</p><h2>{alert.warning_text}</h2><p>{alert.recommended_action}</p>{alert.conflicting_evidence && <p className="conflict-note">Conflicting evidence is retained alongside this warning.</p>}</div></div>)}
      <p className="eyebrow">Saved assessment · Research prototype</p>
      <h2 id="report-title">Your report is ready</h2>
      <p className="report-meta">ID {report.assessment_id} · {new Date(report.created_at).toLocaleString()}</p>
      <section className="review-block"><h3>User-reported information</h3><p className="original-quote">“{report.user_report.description}”</p><dl className="review-grid"><div><dt>Onset</dt><dd>{report.user_report.onset || "Not provided"}</dd></div><div><dt>Duration</dt><dd>{report.user_report.duration || "Not provided"}</dd></div><div><dt>Severity (user-reported)</dt><dd>{report.user_report.severity || "Not provided"}</dd></div><div><dt>Progression</dt><dd>{report.user_report.progression || "Not provided"}</dd></div></dl></section>
      <section className="review-block"><h3>Phrase matches</h3>{report.symptom_extraction.candidates.length ? <ul className="candidate-list">{report.symptom_extraction.candidates.map((candidate) => <li key={candidate.id}><span>{candidate.label} · {candidate.matches.map((match) => `“${match.matched_text}”`).join(", ")}</span><span className={`candidate-state candidate-${candidate.status}`}>{candidate.status}</span></li>)}</ul> : <p className="unclassified-note">No supported phrase was matched. Unsupported wording remains unclassified.</p>}<p className="field-help">{report.symptom_extraction.limitations}</p></section>
      <section className="review-block"><h3>Missing and uncertain information</h3>{report.uncertainties.length ? <ul className="answer-review">{report.uncertainties.map((item) => <li key={item}><span>{item.replaceAll("_", " ").replaceAll(":", " · ")}</span><strong>Not resolved</strong></li>)}</ul> : <p className="field-help">No configured missing or uncertain field was recorded. This does not establish that you are safe.</p>}</section>
      <section className="review-block"><h3>Warning evaluation</h3>{hasAlerts ? <ul className="alert-list">{report.safety_evaluation.alerts.map((alert) => <li key={alert.rule_id}><strong>{alert.warning_text}</strong><p>Trigger evidence: {alert.evidence.map((item) => `${item.source}: “${item.matched_text}”`).join("; ")}</p>{alert.conflicting_evidence && <p>Conflicting information was also reported; this alert was not removed.</p>}<p>{alert.recommended_action}</p></li>)}</ul> : <p className="uncertainty-callout">{report.safety_evaluation.status === "incomplete" ? "Some warning information is unknown, missing, or skipped. The prototype cannot treat it as negative." : "No configured warning was reported. This is not an all-clear; the configured examples are incomplete."}</p>}</section>
      <section className="review-block"><h3>Follow-up states</h3><ul className="answer-review">{report.follow_up_answers.map((answer) => <li key={answer.question_id}><span>{answer.question_id.replaceAll("_", " ")}</span><strong>{answer.value || answer.status}</strong></li>)}</ul></section>
      <section className="review-block ai-explanation" aria-labelledby="ai-explanation-title">
        <h3 id="ai-explanation-title">Optional source-grounded explanation</h3>
        <p>Only your symptom description and user-reported severity/progression will be sent to the configured external AI provider. Your age, history, medicines, temperature, and contact details are excluded. Use synthetic or de-identified information only.</p>
        <label className="ai-consent"><input type="checkbox" checked={shareConsent} onChange={(event) => setShareConsent(event.target.checked)} /><span>I consent to sending those limited report details to the external AI provider for this request.</span></label>
        <button type="button" className="secondary-button" disabled={!shareConsent || aiBusy || hasAlerts} onClick={() => void generateExplanation()}>{aiBusy ? "Preparing explanation…" : "Request explanation"}</button>
        {hasAlerts && <p className="uncertainty-callout">AI generation is disabled because this report has a configured warning. The warning and immediate action remain authoritative.</p>}
        {aiError && <p className="form-alert form-alert-error" role="alert">{aiError}</p>}
        {aiExplanation && <div className="ai-output" aria-live="polite">
          {aiExplanation.status === "generated" && <><h4>Source-grounded information</h4><p>{aiExplanation.explanation}</p></>}
          {aiExplanation.status === "safety_warning_present" && <p className="uncertainty-callout">AI generation was skipped because a configured safety warning is present.</p>}
          {aiExplanation.status === "no_sources" && <p>No matching source was found in the local index. No AI answer was generated.</p>}
          {aiExplanation.status === "provider_unavailable" && <p>AI output was not generated. The provider may be unconfigured, unavailable, or its response did not pass validation.</p>}
          {aiExplanation.sources.length > 0 && <ul className="source-list">{aiExplanation.sources.map((source) => <li key={source.id}><a href={source.url} target="_blank" rel="noreferrer">{source.title}</a><span>{source.publisher} · checked {source.checked_at}</span></li>)}</ul>}
          <ul className="field-help">{aiExplanation.limitations.map((limitation) => <li key={limitation}>{limitation}</li>)}</ul>
        </div>}
      </section>
      <section className="limitations-panel"><h3>Limitations</h3><ul>{report.limitations.map((limitation) => <li key={limitation}>{limitation}</li>)}</ul><p>The saved symptom report contains no embedded sources. Any source metadata shown above comes from the optional local retrieval step. No diagnosis, numerical risk score, or treatment recommendation is generated.</p></section>
      <div className="form-actions"><button type="button" className="secondary-button" onClick={onRestart}>Start another assessment</button></div>
    </article>
  );
}
