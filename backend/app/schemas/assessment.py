"""Pydantic contracts for symptom intake and assessment reports."""

from datetime import date
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

AgeBand = Literal["under_18", "18_39", "40_64", "65_plus", "prefer_not_to_say"]
Severity = Literal["mild", "moderate", "severe", "unsure"]
Progression = Literal["improving", "unchanged", "worsening", "unsure"]
SafetyAnswerValue = Literal["yes", "no", "unknown", "skipped"]
FollowUpStatus = Literal["asked", "answered", "unknown", "skipped"]


class IntakeData(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=False, extra="forbid")

    age_band: AgeBand | None = None
    description: str = Field(min_length=1, max_length=3000)
    onset: str | None = Field(default=None, max_length=120)
    duration: str | None = Field(default=None, max_length=120)
    severity: Severity | None = None
    progression: Progression | None = None
    medical_history: str | None = Field(default=None, max_length=1000)
    current_medicines: str | None = Field(default=None, max_length=1000)
    temperature_c: float | None = Field(default=None, ge=25, le=50)

    @field_validator("description")
    @classmethod
    def description_must_contain_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Describe at least one symptom or concern.")
        return value


class SymptomExtractionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str = Field(min_length=1, max_length=3000)

    @field_validator("description")
    @classmethod
    def description_must_contain_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Describe at least one symptom or concern.")
        return value


class FollowUpRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    symptom_ids: list[str] = Field(default_factory=list, max_length=12)
    missing_fields: list[Literal["onset", "duration", "severity", "progression"]] = Field(
        default_factory=list, max_length=4
    )
    previous_question_ids: list[str] = Field(default_factory=list, max_length=20)


class FollowUpAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_id: str = Field(min_length=1, max_length=80)
    status: FollowUpStatus
    value: str | None = Field(default=None, max_length=1000)


class SafetyAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_id: str = Field(min_length=1, max_length=80)
    answer: SafetyAnswerValue


class SafetyEvaluateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str = Field(default="", max_length=3000)
    follow_up_details: list[str] = Field(default_factory=list, max_length=12)
    answers: list[SafetyAnswer] = Field(default_factory=list, max_length=24)


class AssessmentCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    intake: IntakeData
    follow_up_answers: list[FollowUpAnswer] = Field(default_factory=list, max_length=20)
    safety_answers: list[SafetyAnswer] = Field(default_factory=list, max_length=24)
    consent_to_save: bool = False


class SymptomMatch(BaseModel):
    matched_text: str
    language: str
    status: Literal["present", "negated", "uncertain"]


class SymptomCandidate(BaseModel):
    id: str
    label: str
    status: Literal["present", "negated", "uncertain", "conflicting"]
    matches: list[SymptomMatch]


class SymptomExtractionResponse(BaseModel):
    original_text: str
    language: str
    languages_detected: list[str]
    candidates: list[SymptomCandidate]
    unclassified_text: str | None
    vocabulary_version: str
    limitations: str


class FollowUpQuestionResponse(BaseModel):
    id: str
    prompt: str
    purpose: Literal["safety_screen", "clarification"]
    response_type: Literal["yes_no_unknown", "choice", "free_text", "free_text_optional"]
    choices: list[str]
    reason: str
    state: Literal["asked"]


class FollowUpSelectionResponse(BaseModel):
    configuration_version: str
    questions: list[FollowUpQuestionResponse]
    safety_ruleset_version: str
    stop_condition: str
    limitations: str


class SafetyEvidence(BaseModel):
    source: str
    matched_text: str
    state: Literal["present", "negated", "uncertain"]


class SafetyAlert(BaseModel):
    rule_id: str
    warning_text: str
    evidence: list[SafetyEvidence]
    recommended_action: str
    conflicting_evidence: bool


class SafetyEvaluationResponse(BaseModel):
    status: Literal["warnings_present", "incomplete", "no_configured_warning_reported"]
    ruleset_version: str
    clinical_review_status: str
    alerts: list[SafetyAlert]
    unresolved_rule_ids: list[str]
    limitations: str


class ReportFollowUpAnswer(BaseModel):
    question_id: str
    prompt: str
    status: FollowUpStatus
    value: str | None


class AssessmentReportResponse(BaseModel):
    assessment_id: str
    created_at: str
    user_report: IntakeData
    symptom_extraction: SymptomExtractionResponse
    follow_up_answers: list[ReportFollowUpAnswer]
    safety_evaluation: SafetyEvaluationResponse
    uncertainties: list[str]
    next_steps: list[str]
    sources: list[str]
    limitations: list[str]


class ExplainAssessmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assessment_id: str = Field(min_length=1, max_length=80)
    consent_to_send: bool = False


class AIExplanation(BaseModel):
    status: Literal["generated", "safety_warning_present", "provider_unavailable", "no_sources"]
    explanation: str | None
    sources: list["SourceCitation"]
    model: str | None
    limitations: list[str]
    safety_evaluation: SafetyEvaluationResponse


class SourceCitation(BaseModel):
    id: str
    title: str
    publisher: str
    url: str
    checked_at: str


class HealthRecordResponse(BaseModel):
    record_id: str
    title: str
    mime_type: Literal["application/pdf", "image/png", "image/jpeg"]
    size_bytes: int
    created_at: str
    assessment_id: str | None


class HealthRecordListResponse(BaseModel):
    records: list[HealthRecordResponse]
    count: int


class PrescriptionOCRLine(BaseModel):
    text: str
    ocr_confidence: float = Field(ge=0, le=1)
    low_confidence: bool
    box: list[list[float]]


class PrescriptionOCRResponse(BaseModel):
    status: Literal["needs_manual_review", "no_text_detected"]
    engine: str
    lines: list[PrescriptionOCRLine]
    extracted_text: str
    limitations: list[str]


class PrescriptionResponse(BaseModel):
    prescription_id: str
    created_at: str
    confirmed_text: str
    user_confirmed: Literal[True]
    image_mime_type: Literal["image/png", "image/jpeg"] | None
    image_size_bytes: int | None


class PrescriptionListResponse(BaseModel):
    prescriptions: list[PrescriptionResponse]
    count: int


class MedicineReminderInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    medicine_name: str = Field(min_length=1, max_length=120)
    instructions: str = Field(default="", max_length=300)
    times: list[str] = Field(min_length=1, max_length=8)
    start_date: date
    end_date: date | None = None
    timezone_name: str = Field(min_length=1, max_length=80)
    enabled: bool = True
    user_confirmed_schedule: bool = False
    consent_to_save: bool = False

    @field_validator("medicine_name")
    @classmethod
    def name_must_contain_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Enter the medicine name or a private label.")
        return value.strip()

    @field_validator("times")
    @classmethod
    def times_must_be_valid_and_unique(cls, value: list[str]) -> list[str]:
        for item in value:
            if len(item) != 5 or item[2] != ":" or not item[:2].isdigit() or not item[3:].isdigit():
                raise ValueError("Reminder times must use 24-hour HH:MM format.")
            hour, minute = int(item[:2]), int(item[3:])
            if hour > 23 or minute > 59:
                raise ValueError("Reminder times must use 24-hour HH:MM format.")
        if len(set(value)) != len(value):
            raise ValueError("Reminder times must be unique.")
        return sorted(value)

    @field_validator("timezone_name")
    @classmethod
    def timezone_must_be_known(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as error:
            raise ValueError("Select a valid time zone.") from error
        return value

    @model_validator(mode="after")
    def date_range_must_be_valid(self):
        if self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("End date cannot be before start date.")
        return self


class MedicineReminderResponse(BaseModel):
    reminder_id: str
    created_at: str
    medicine_name: str
    instructions: str
    times: list[str]
    start_date: date
    end_date: date | None
    timezone_name: str
    enabled: bool


class MedicineReminderListResponse(BaseModel):
    reminders: list[MedicineReminderResponse]
    count: int


class DoctorSearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=2, max_length=100)
    location_text: str | None = Field(default=None, min_length=2, max_length=160)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    consent_to_send: bool = False

    @field_validator("query", "location_text")
    @classmethod
    def values_must_contain_text(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("Enter a search term or location.")
        return value.strip() if value is not None else None

    @model_validator(mode="after")
    def require_one_location_method(self):
        has_latitude = self.latitude is not None
        has_longitude = self.longitude is not None
        if has_latitude != has_longitude:
            raise ValueError("Provide both location coordinates or neither.")
        if not self.location_text and not has_latitude:
            raise ValueError("Enter a location or allow location access.")
        return self


class DoctorResultResponse(BaseModel):
    place_id: str
    provider_name: str
    address: str | None
    specialty: str | None
    phone: str | None
    maps_url: str


class DoctorSearchResponse(BaseModel):
    status: Literal["results", "no_results"]
    provider: str
    checked_at: str
    results: list[DoctorResultResponse]
    limitations: list[str]


class DoctorProviderStatusResponse(BaseModel):
    provider_configured: bool
    provider: str


class FamilyContactInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=80)
    phone_number: str = Field(pattern=r"^\+[1-9][0-9]{7,14}$")
    user_confirmed_trusted_contact: bool = False
    consent_to_save: bool = False

    @field_validator("name")
    @classmethod
    def clean_contact_name(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2 or any(ord(character) < 32 for character in value):
            raise ValueError("Enter a contact name without control characters.")
        return value


class FamilyContactResponse(BaseModel):
    contact_id: str
    created_at: str
    name: str
    phone_number: str
    user_confirmed_trusted_contact: Literal[True]


class FamilyContactListResponse(BaseModel):
    contacts: list[FamilyContactResponse]
    count: int


class FamilySOSPreviewInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    contact_id: str = Field(min_length=1, max_length=80)
    sender_name: str = Field(min_length=2, max_length=80)
    share_location: bool = False
    consent_to_share_location: bool = False
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    @field_validator("sender_name")
    @classmethod
    def clean_sender_name(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2 or any(ord(character) < 32 for character in value):
            raise ValueError("Enter a sender name without control characters.")
        return value

    @model_validator(mode="after")
    def location_requires_separate_consent(self):
        has_latitude = self.latitude is not None
        has_longitude = self.longitude is not None
        if has_latitude != has_longitude:
            raise ValueError("Provide both location coordinates or neither.")
        if self.share_location:
            if not self.consent_to_share_location or not has_latitude:
                raise ValueError("Separate location consent and browser coordinates are required to include location.")
        elif self.consent_to_share_location or has_latitude:
            raise ValueError("Do not send coordinates unless location sharing is enabled and separately consented to.")
        return self


class FamilySOSSendInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    preview_id: str = Field(min_length=32, max_length=100)
    confirm_send: bool = False


class FamilySOSPreviewResponse(BaseModel):
    preview_id: str
    expires_at: str
    recipient_name: str
    recipient_phone: str
    message_body: str
    location_included: bool
    mode: Literal["demo", "twilio"]


class FamilySOSAlertResponse(BaseModel):
    status: Literal["demo_not_sent", "accepted", "queued", "sending", "sent", "delivered", "undelivered", "failed", "canceled", "scheduled"]
    provider: Literal["demo", "twilio"]
    message_id: str | None
    recipient_name: str
    recipient_phone: str
    message_body: str
    location_included: bool
    limitations: list[str]


class FamilySOSProviderStatusResponse(BaseModel):
    mode: Literal["demo", "twilio", "misconfigured"]
    provider: str
    sends_real_messages: bool


class EmergencyContactResponse(BaseModel):
    country: str
    number: str
    label: str
    source_name: str
    source_url: str
    checked_at: str


class EmergencyContactListResponse(BaseModel):
    contacts: list[EmergencyContactResponse]
    count: int
