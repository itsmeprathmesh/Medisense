export type CandidateStatus =
  | "present"
  | "negated"
  | "uncertain"
  | "conflicting";
export type IntakeSeverity = "mild" | "moderate" | "severe" | "unsure";
export type IntakeProgression =
  | "improving"
  | "unchanged"
  | "worsening"
  | "unsure";

export interface IntakeData {
  age_band?: "under_18" | "18_39" | "40_64" | "65_plus" | "prefer_not_to_say";
  description: string;
  onset?: string;
  duration?: string;
  severity?: IntakeSeverity;
  progression?: IntakeProgression;
  medical_history?: string;
  current_medicines?: string;
  temperature_c?: number;
}

export interface SymptomCandidate {
  id: string;
  label: string;
  status: CandidateStatus;
  matches: Array<{ matched_text: string; language: string; status: string }>;
}

export interface SymptomExtraction {
  original_text: string;
  language: string;
  languages_detected: string[];
  candidates: SymptomCandidate[];
  unclassified_text: string | null;
  vocabulary_version: string;
  limitations: string;
}

export interface FollowUpQuestion {
  id: string;
  prompt: string;
  purpose: "safety_screen" | "clarification";
  response_type:
    | "yes_no_unknown"
    | "choice"
    | "free_text"
    | "free_text_optional";
  choices: string[];
  reason: string;
  state: "asked";
}

export interface FollowUpAnswer {
  question_id: string;
  status: "asked" | "answered" | "unknown" | "skipped";
  value?: string;
}

export interface SafetyAnswer {
  question_id: string;
  answer: "yes" | "no" | "unknown" | "skipped";
}

export interface SafetyAlert {
  rule_id: string;
  warning_text: string;
  evidence: Array<{ source: string; matched_text: string; state: string }>;
  recommended_action: string;
  conflicting_evidence: boolean;
}

export interface SafetyEvaluation {
  status: "warnings_present" | "incomplete" | "no_configured_warning_reported";
  ruleset_version: string;
  clinical_review_status: string;
  alerts: SafetyAlert[];
  unresolved_rule_ids: string[];
  limitations: string;
}

export interface AssessmentReport {
  assessment_id: string;
  created_at: string;
  user_report: IntakeData;
  symptom_extraction: SymptomExtraction;
  follow_up_answers: FollowUpAnswer[];
  safety_evaluation: SafetyEvaluation;
  uncertainties: string[];
  next_steps: string[];
  sources: string[];
  limitations: string[];
}

export interface AIExplanation {
  status:
    | "generated"
    | "safety_warning_present"
    | "provider_unavailable"
    | "no_sources";
  explanation: string | null;
  sources: Array<{
    id: string;
    title: string;
    publisher: string;
    url: string;
    checked_at: string;
  }>;
  model: string | null;
  limitations: string[];
  safety_evaluation: SafetyEvaluation;
}

export interface HealthRecord {
  record_id: string;
  title: string;
  mime_type: "application/pdf" | "image/png" | "image/jpeg";
  size_bytes: number;
  created_at: string;
  assessment_id: string | null;
}

export interface PrescriptionOCRResult {
  status: "needs_manual_review" | "no_text_detected";
  engine: string;
  lines: Array<{
    text: string;
    ocr_confidence: number;
    low_confidence: boolean;
    box: number[][];
  }>;
  extracted_text: string;
  limitations: string[];
}

export interface ConfirmedPrescription {
  prescription_id: string;
  created_at: string;
  confirmed_text: string;
  user_confirmed: true;
  image_mime_type: "image/png" | "image/jpeg" | null;
  image_size_bytes: number | null;
}

export interface MedicineReminder {
  reminder_id: string;
  created_at: string;
  medicine_name: string;
  instructions: string;
  times: string[];
  start_date: string;
  end_date: string | null;
  timezone_name: string;
  enabled: boolean;
}

export interface MedicineReminderInput {
  medicine_name: string;
  instructions: string;
  times: string[];
  start_date: string;
  end_date: string | null;
  timezone_name: string;
  enabled: boolean;
  user_confirmed_schedule: true;
  consent_to_save: true;
}

export interface DoctorListing {
  place_id: string;
  provider_name: string;
  address: string | null;
  specialty: string | null;
  phone: string | null;
  maps_url: string;
}

export interface DoctorSearchResult {
  status: "results" | "no_results";
  provider: string;
  checked_at: string;
  results: DoctorListing[];
  limitations: string[];
}

export interface DoctorSearchInput {
  query: string;
  location_text: string | null;
  latitude: number | null;
  longitude: number | null;
  consent_to_send: true;
}

export interface FamilyContact {
  contact_id: string;
  created_at: string;
  name: string;
  phone_number: string;
  user_confirmed_trusted_contact: true;
}

export interface FamilyContactInput {
  name: string;
  phone_number: string;
  user_confirmed_trusted_contact: true;
  consent_to_save: true;
}

export interface FamilySOSPreviewInput {
  contact_id: string;
  sender_name: string;
  share_location: boolean;
  consent_to_share_location: boolean;
  latitude: number | null;
  longitude: number | null;
}

export interface FamilySOSPreview {
  preview_id: string;
  expires_at: string;
  recipient_name: string;
  recipient_phone: string;
  message_body: string;
  location_included: boolean;
  mode: "demo" | "twilio";
}

export interface FamilySOSAlertResult {
  status:
    | "demo_not_sent"
    | "accepted"
    | "queued"
    | "sending"
    | "sent"
    | "delivered"
    | "undelivered"
    | "failed"
    | "canceled"
    | "scheduled";
  provider: "demo" | "twilio";
  message_id: string | null;
  recipient_name: string;
  recipient_phone: string;
  message_body: string;
  location_included: boolean;
  limitations: string[];
}

export interface EmergencyContact {
  country: string;
  number: string;
  label: string;
  source_name: string;
  source_url: string;
  checked_at: string;
}

export function getApiBase() {
  const isLocalBrowser =
    typeof window !== "undefined" &&
    ["localhost", "127.0.0.1"].includes(window.location.hostname);
  if (typeof window !== "undefined" && !isLocalBrowser) return "";

  const configuredBase = process.env.NEXT_PUBLIC_API_BASE_URL;
  if (configuredBase !== undefined) return configuredBase.replace(/\/$/, "");

  if (isLocalBrowser) return "http://127.0.0.1:8000";

  // On Vercel, the browser and backend share a domain; the public /api rewrite
  // routes these requests without exposing a service URL to the client bundle.
  return "";
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${getApiBase()}${path}`, {
    ...init,
    cache: "no-store",
    headers:
      init?.body instanceof FormData
        ? { ...init?.headers }
        : { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    let message = `Request failed (${response.status}).`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) message = body.detail;
    } catch {
      // Keep the generic status when an error body is not JSON.
    }
    throw new Error(message);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export function extractSymptoms(description: string) {
  return request<SymptomExtraction>("/api/symptoms/extract", {
    method: "POST",
    body: JSON.stringify({ description }),
  });
}

export function selectFollowUps(symptomIds: string[], missingFields: string[]) {
  return request<{
    questions: FollowUpQuestion[];
    configuration_version: string;
    stop_condition: string;
  }>("/api/symptoms/follow-up", {
    method: "POST",
    body: JSON.stringify({
      symptom_ids: symptomIds,
      missing_fields: missingFields,
    }),
  });
}

export function evaluateSafety(
  description: string,
  answers: SafetyAnswer[],
  followUpDetails: string[] = [],
) {
  return request<SafetyEvaluation>("/api/safety/evaluate", {
    method: "POST",
    body: JSON.stringify({
      description,
      answers,
      follow_up_details: followUpDetails,
    }),
  });
}

export function createAssessment(
  intake: IntakeData,
  followUpAnswers: FollowUpAnswer[],
  safetyAnswers: SafetyAnswer[],
) {
  return request<AssessmentReport>("/api/assessment", {
    method: "POST",
    body: JSON.stringify({
      intake,
      follow_up_answers: followUpAnswers,
      safety_answers: safetyAnswers,
      consent_to_save: true,
    }),
  });
}

export function requestAIExplanation(assessmentId: string) {
  return request<AIExplanation>("/api/ai/explain", {
    method: "POST",
    body: JSON.stringify({
      assessment_id: assessmentId,
      consent_to_send: true,
    }),
  });
}

export function listHealthRecords() {
  return request<{ records: HealthRecord[]; count: number }>(
    "/api/health-records",
  );
}

export function listAssessments() {
  return request<{ assessments: AssessmentReport[]; count: number }>(
    "/api/assessments",
  );
}

export function uploadHealthRecord(
  file: File,
  title: string,
  assessmentId: string,
) {
  const form = new FormData();
  form.set("file", file);
  form.set("consent_to_save", "true");
  if (title.trim()) form.set("title", title.trim());
  if (assessmentId) form.set("assessment_id", assessmentId);
  return request<HealthRecord>("/api/health-records", {
    method: "POST",
    body: form,
  });
}

export function deleteHealthRecord(recordId: string) {
  return request<void>(`/api/health-records/${encodeURIComponent(recordId)}`, {
    method: "DELETE",
  });
}

export function deleteAssessment(assessmentId: string) {
  return request<void>(`/api/assessment/${encodeURIComponent(assessmentId)}`, {
    method: "DELETE",
  });
}

export function healthRecordFileUrl(recordId: string) {
  return `${getApiBase()}/api/health-records/${encodeURIComponent(recordId)}/file`;
}

export function transcribePrescription(file: File) {
  const form = new FormData();
  form.set("file", file);
  form.set("consent_to_process", "true");
  return request<PrescriptionOCRResult>("/api/prescriptions/ocr", {
    method: "POST",
    body: form,
  });
}

export function savePrescription(confirmedText: string, file: File | null) {
  const form = new FormData();
  form.set("confirmed_text", confirmedText);
  form.set("user_confirmed", "true");
  form.set("consent_to_save", "true");
  if (file) form.set("file", file);
  return request<ConfirmedPrescription>("/api/prescriptions", {
    method: "POST",
    body: form,
  });
}

export function listPrescriptions() {
  return request<{ prescriptions: ConfirmedPrescription[]; count: number }>(
    "/api/prescriptions",
  );
}

export function deletePrescription(prescriptionId: string) {
  return request<void>(
    `/api/prescriptions/${encodeURIComponent(prescriptionId)}`,
    { method: "DELETE" },
  );
}

export function prescriptionFileUrl(prescriptionId: string) {
  return `${getApiBase()}/api/prescriptions/${encodeURIComponent(prescriptionId)}/file`;
}

export function listMedicineReminders() {
  return request<{ reminders: MedicineReminder[]; count: number }>(
    "/api/medicine-reminders",
  );
}

export function createMedicineReminder(reminder: MedicineReminderInput) {
  return request<MedicineReminder>("/api/medicine-reminders", {
    method: "POST",
    body: JSON.stringify(reminder),
  });
}

export function updateMedicineReminder(
  reminderId: string,
  reminder: MedicineReminderInput,
) {
  return request<MedicineReminder>(
    `/api/medicine-reminders/${encodeURIComponent(reminderId)}`,
    { method: "PUT", body: JSON.stringify(reminder) },
  );
}

export function deleteMedicineReminder(reminderId: string) {
  return request<void>(
    `/api/medicine-reminders/${encodeURIComponent(reminderId)}`,
    { method: "DELETE" },
  );
}

export function getDoctorProviderStatus() {
  return request<{ provider_configured: boolean; provider: string }>(
    "/api/doctors/provider",
  );
}

export function searchDoctors(input: DoctorSearchInput) {
  return request<DoctorSearchResult>("/api/doctors/search", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function getFamilySOSProviderStatus() {
  return request<{
    mode: "demo" | "twilio" | "misconfigured";
    provider: string;
    sends_real_messages: boolean;
  }>("/api/family-sos/provider");
}

export function listFamilyContacts() {
  return request<{ contacts: FamilyContact[]; count: number }>(
    "/api/family-sos/contacts",
  );
}

export function createFamilyContact(contact: FamilyContactInput) {
  return request<FamilyContact>("/api/family-sos/contacts", {
    method: "POST",
    body: JSON.stringify(contact),
  });
}

export function updateFamilyContact(
  contactId: string,
  contact: FamilyContactInput,
) {
  return request<FamilyContact>(
    `/api/family-sos/contacts/${encodeURIComponent(contactId)}`,
    { method: "PUT", body: JSON.stringify(contact) },
  );
}

export function deleteFamilyContact(contactId: string) {
  return request<void>(
    `/api/family-sos/contacts/${encodeURIComponent(contactId)}`,
    { method: "DELETE" },
  );
}

export function listEmergencyContacts() {
  return request<{ contacts: EmergencyContact[]; count: number }>(
    "/api/family-sos/emergency-contacts",
  );
}

export function createFamilySOSPreview(input: FamilySOSPreviewInput) {
  return request<FamilySOSPreview>("/api/family-sos/preview", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function confirmFamilySOSAlert(previewId: string) {
  return request<FamilySOSAlertResult>("/api/family-sos/alerts", {
    method: "POST",
    body: JSON.stringify({ preview_id: previewId, confirm_send: true }),
  });
}
