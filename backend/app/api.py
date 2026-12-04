"""Versionable HTTP routes for deterministic symptom assessment."""

from __future__ import annotations

from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile, status
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel

from app import db
from app.schemas.assessment import (
    AssessmentCreateRequest,
    AssessmentReportResponse,
    AIExplanation,
    ExplainAssessmentRequest,
    HealthRecordListResponse,
    HealthRecordResponse,
    PrescriptionListResponse,
    PrescriptionOCRResponse,
    PrescriptionResponse,
    MedicineReminderInput,
    MedicineReminderListResponse,
    MedicineReminderResponse,
    DoctorSearchRequest,
    DoctorSearchResponse,
    DoctorProviderStatusResponse,
    FamilyContactInput,
    FamilyContactListResponse,
    FamilyContactResponse,
    FamilySOSPreviewInput,
    FamilySOSPreviewResponse,
    FamilySOSSendInput,
    FamilySOSAlertResponse,
    FamilySOSProviderStatusResponse,
    EmergencyContactListResponse,
    FollowUpRequest,
    FollowUpSelectionResponse,
    SafetyEvaluateRequest,
    SafetyEvaluationResponse,
    SymptomExtractionResponse,
    SymptomExtractionRequest,
)
from app.services.followups import select_follow_up_questions
from app.services.explanations import explain_report
from app.services import health_records
from app.services import prescriptions
from app.services import medicine_reminders
from app.services import doctors
from app.services import family_sos
from app.services.reports import build_report
from app.services.safety import SAFETY_QUESTIONS, SAFETY_RULES, evaluate_safety
from app.services.symptoms import VOCABULARY, extract_symptoms

router = APIRouter()


class AssessmentListResponse(BaseModel):
    assessments: list[dict]
    count: int


@router.post("/ai/explain", response_model=AIExplanation)
def ai_explain(request: ExplainAssessmentRequest) -> AIExplanation:
    if not request.consent_to_send:
        raise HTTPException(status_code=400, detail="Explicit consent is required before sending report data to an external AI provider.")
    report = db.get_assessment(request.assessment_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    return explain_report(report)


@router.post("/symptoms/extract", response_model=SymptomExtractionResponse)
def extract(request: SymptomExtractionRequest) -> dict:
    return extract_symptoms(request.description)


@router.post("/symptoms/follow-up", response_model=FollowUpSelectionResponse)
def follow_up(request: FollowUpRequest) -> dict:
    adaptive = select_follow_up_questions(
        [symptom_id for symptom_id in request.symptom_ids if symptom_id in {term.id for term in VOCABULARY}],
        request.missing_fields,
        request.previous_question_ids,
    )
    already_asked = set(request.previous_question_ids)
    safety_questions = [question for question in SAFETY_QUESTIONS if question["id"] not in already_asked]
    questions = safety_questions + adaptive["questions"]
    return {
        **adaptive,
        "questions": questions,
        "safety_ruleset_version": "safety-rules-1.0",
        "stop_condition": "At most six configured safety questions and two adaptive clarification questions are selected; previously asked questions are not repeated.",
    }


@router.post("/safety/evaluate", response_model=SafetyEvaluationResponse)
def safety_evaluate(request: SafetyEvaluateRequest) -> dict:
    allowed_ids = {rule.id for rule in SAFETY_RULES}
    for answer in request.answers:
        if answer.question_id not in allowed_ids:
            raise HTTPException(status_code=422, detail="Unknown safety question id.")
    return evaluate_safety(
        request.description,
        [answer.model_dump() for answer in request.answers],
        request.follow_up_details,
    )


@router.post(
    "/assessment",
    status_code=status.HTTP_201_CREATED,
    response_model=AssessmentReportResponse,
)
def create_assessment(request: AssessmentCreateRequest) -> dict:
    if not request.consent_to_save:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit consent is required before saving this assessment locally.",
        )

    safety_ids = {rule.id for rule in SAFETY_RULES}
    for answer in request.safety_answers:
        if answer.question_id not in safety_ids:
            raise HTTPException(status_code=422, detail="Unknown safety question id.")

    # Evaluate deterministic safety before extraction/report construction.
    follow_up_details = [
        answer.value
        for answer in request.follow_up_answers
        if answer.value and answer.question_id.startswith("detail_")
    ]
    safety_evaluation = evaluate_safety(
        request.intake.description,
        [answer.model_dump() for answer in request.safety_answers],
        follow_up_details,
    )
    extraction = extract_symptoms(request.intake.description)

    missing_fields = [
        field_name
        for field_name in ("onset", "duration", "severity", "progression")
        if getattr(request.intake, field_name) in (None, "")
    ]
    selected = select_follow_up_questions(
        [candidate["id"] for candidate in extraction["candidates"]], missing_fields
    )
    allowed_followup_ids = {question["id"] for question in selected["questions"]}
    allowed_followup_ids.update(rule.id for rule in SAFETY_RULES)
    supplied_answers = {
        answer.question_id: answer.model_dump()
        for answer in request.follow_up_answers
        if answer.question_id in allowed_followup_ids
    }
    follow_up_answers = []
    for question in [*SAFETY_QUESTIONS, *selected["questions"]]:
        saved = supplied_answers.get(question["id"])
        if question["purpose"] == "safety_screen":
            raw_answer = next(
                (item.answer for item in request.safety_answers if item.question_id == question["id"]),
                "unknown",
            )
            state = "answered" if raw_answer in {"yes", "no"} else "skipped" if raw_answer == "skipped" else "unknown"
            follow_up_answers.append({
                "question_id": question["id"],
                "prompt": question["prompt"],
                "status": state,
                "value": raw_answer,
            })
            continue
        follow_up_answers.append({
            "question_id": question["id"],
            "prompt": question["prompt"],
            "status": saved["status"] if saved else "asked",
            "value": saved["value"] if saved else None,
        })

    user_report = request.intake.model_dump()
    for field_name in ("onset", "duration", "severity", "progression"):
        if user_report.get(field_name):
            continue
        answer = supplied_answers.get(field_name)
        if answer and answer["status"] == "answered" and answer["value"]:
            user_report[field_name] = answer["value"]

    report = build_report(
        user_report,
        extraction,
        follow_up_answers,
        safety_evaluation,
    )
    db.save_assessment(report)
    return report


@router.get("/assessments", response_model=AssessmentListResponse)
def list_assessments() -> AssessmentListResponse:
    records = db.list_assessments()
    return AssessmentListResponse(assessments=records, count=len(records))


@router.get("/assessment/{assessment_id}", response_model=AssessmentReportResponse)
def get_assessment(assessment_id: str) -> dict:
    report = db.get_assessment(assessment_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    return report


@router.delete("/assessment/{assessment_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_assessment(assessment_id: str) -> None:
    if not db.delete_assessment(assessment_id):
        raise HTTPException(status_code=404, detail="Assessment not found.")
    return None


@router.post("/health-records", status_code=status.HTTP_201_CREATED, response_model=HealthRecordResponse)
async def upload_health_record(
    file: UploadFile = File(...),
    consent_to_save: bool = Form(False),
    title: str | None = Form(default=None, max_length=120),
    assessment_id: str | None = Form(default=None, max_length=80),
) -> dict:
    try:
        return await health_records.save_upload(
            file, title=title, assessment_id=assessment_id, consent_to_save=consent_to_save
        )
    finally:
        await file.close()


@router.get("/health-records", response_model=HealthRecordListResponse)
def list_health_records() -> HealthRecordListResponse:
    records = db.list_health_records()
    return HealthRecordListResponse(records=records, count=len(records))


@router.get("/health-records/{record_id}", response_model=HealthRecordResponse)
def get_health_record(record_id: str) -> dict:
    record = db.get_health_record(record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Health record not found.")
    return {key: record[key] for key in ("record_id", "title", "mime_type", "size_bytes", "created_at", "assessment_id")}


@router.get("/health-records/{record_id}/file", response_class=FileResponse)
def view_health_record_file(record_id: str) -> FileResponse:
    record = db.get_health_record(record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Health record not found.")
    path = health_records.private_file_path(record)
    if path is None:
        raise HTTPException(status_code=404, detail="Health record file not found.")
    return FileResponse(
        path,
        media_type=record["mime_type"],
        filename=f"{record_id}{path.suffix}",
        content_disposition_type="inline",
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "sandbox; default-src 'none'; img-src 'self' data:",
        },
    )


@router.delete("/health-records/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_health_record(record_id: str) -> None:
    if not health_records.delete_record_file(record_id):
        raise HTTPException(status_code=404, detail="Health record not found.")
    return None


@router.post("/prescriptions/ocr", response_model=PrescriptionOCRResponse)
async def transcribe_prescription(
    file: UploadFile = File(...),
    consent_to_process: bool = Form(False),
) -> dict:
    if not consent_to_process:
        await file.close()
        raise HTTPException(status_code=400, detail="Explicit consent is required before processing this image locally.")
    try:
        content = await file.read(health_records.MAX_RECORD_SIZE + 1)
        if len(content) > health_records.MAX_RECORD_SIZE:
            raise HTTPException(status_code=413, detail="Images must be 10 MB or smaller.")
        try:
            return await run_in_threadpool(prescriptions.transcribe_image, content)
        except prescriptions.InvalidPrescriptionImage as error:
            code = 413 if "too large" in str(error).lower() else 415
            raise HTTPException(status_code=code, detail=str(error)) from error
        except prescriptions.OCRUnavailable as error:
            raise HTTPException(status_code=503, detail=str(error)) from error
    finally:
        await file.close()


@router.post("/prescriptions", status_code=status.HTTP_201_CREATED, response_model=PrescriptionResponse)
async def save_prescription(
    confirmed_text: str = Form(..., min_length=1, max_length=10_000),
    user_confirmed: bool = Form(False),
    consent_to_save: bool = Form(False),
    file: UploadFile | None = File(default=None),
) -> dict:
    if not user_confirmed or not consent_to_save:
        if file is not None:
            await file.close()
        raise HTTPException(status_code=400, detail="Confirm the reviewed transcription and consent to local storage before saving.")
    try:
        image_bytes = await file.read(health_records.MAX_RECORD_SIZE + 1) if file is not None else None
        if image_bytes is not None and len(image_bytes) > health_records.MAX_RECORD_SIZE:
            raise HTTPException(status_code=413, detail="Images must be 10 MB or smaller.")
        try:
            return await run_in_threadpool(prescriptions.save_confirmed, confirmed_text, image_bytes)
        except prescriptions.InvalidPrescriptionImage as error:
            raise HTTPException(status_code=415, detail=str(error)) from error
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
    finally:
        if file is not None:
            await file.close()


@router.get("/prescriptions", response_model=PrescriptionListResponse)
def list_prescriptions() -> PrescriptionListResponse:
    rows = prescriptions.list_public_prescriptions()
    return PrescriptionListResponse(prescriptions=rows, count=len(rows))


@router.get("/prescriptions/{prescription_id}", response_model=PrescriptionResponse)
def get_prescription(prescription_id: str) -> dict:
    result = prescriptions.public_prescription(prescription_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Prescription transcription not found.")
    return result


@router.get("/prescriptions/{prescription_id}/file", response_class=FileResponse)
def view_prescription_file(prescription_id: str) -> FileResponse:
    record = db.get_prescription(prescription_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Prescription transcription not found.")
    path = prescriptions.prescription_file_path(record)
    if path is None:
        raise HTTPException(status_code=404, detail="Original image was not saved or is unavailable.")
    return FileResponse(
        path, media_type=record["mime_type"], filename=f"{prescription_id}{path.suffix}",
        content_disposition_type="inline",
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "sandbox; default-src 'none'; img-src 'self' data:",
        },
    )


@router.delete("/prescriptions/{prescription_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_prescription(prescription_id: str) -> None:
    if not prescriptions.delete_prescription(prescription_id):
        raise HTTPException(status_code=404, detail="Prescription transcription not found.")
    return None


@router.post("/medicine-reminders", status_code=status.HTTP_201_CREATED, response_model=MedicineReminderResponse)
def create_medicine_reminder(request: MedicineReminderInput) -> dict:
    if not request.user_confirmed_schedule or not request.consent_to_save:
        raise HTTPException(status_code=400, detail="Confirm the user-entered schedule and consent to save it locally.")
    data = request.model_dump(exclude={"user_confirmed_schedule", "consent_to_save"})
    return medicine_reminders.create_schedule(data)


@router.get("/medicine-reminders", response_model=MedicineReminderListResponse)
def list_medicine_reminders() -> MedicineReminderListResponse:
    reminders = medicine_reminders.list_schedules()
    return MedicineReminderListResponse(reminders=reminders, count=len(reminders))


@router.get("/medicine-reminders/{reminder_id}", response_model=MedicineReminderResponse)
def get_medicine_reminder(reminder_id: str) -> dict:
    reminder = medicine_reminders.get_schedule(reminder_id)
    if reminder is None:
        raise HTTPException(status_code=404, detail="Medicine reminder not found.")
    return reminder


@router.put("/medicine-reminders/{reminder_id}", response_model=MedicineReminderResponse)
def update_medicine_reminder(reminder_id: str, request: MedicineReminderInput) -> dict:
    if not request.user_confirmed_schedule or not request.consent_to_save:
        raise HTTPException(status_code=400, detail="Confirm the user-entered schedule and consent to save it locally.")
    data = request.model_dump(exclude={"user_confirmed_schedule", "consent_to_save"})
    reminder = medicine_reminders.update_schedule(reminder_id, data)
    if reminder is None:
        raise HTTPException(status_code=404, detail="Medicine reminder not found.")
    return reminder


@router.delete("/medicine-reminders/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_medicine_reminder(reminder_id: str) -> None:
    if not medicine_reminders.delete_schedule(reminder_id):
        raise HTTPException(status_code=404, detail="Medicine reminder not found.")
    return None


@router.get("/doctors/provider", response_model=DoctorProviderStatusResponse)
def doctor_provider_status() -> dict:
    return {
        "provider_configured": doctors.configured(),
        "provider": doctors.PROVIDER_NAME if doctors.configured() else "Google Maps manual search",
    }


@router.post("/doctors/search", response_model=DoctorSearchResponse)
def search_doctors(request: DoctorSearchRequest, response: Response) -> dict:
    response.headers["Cache-Control"] = "no-store"
    if not request.consent_to_send:
        raise HTTPException(status_code=400, detail="Consent is required before sending search terms and location to Google Places.")
    if not doctors.configured():
        raise HTTPException(status_code=503, detail="Google Places is not configured. Use the manual Google Maps search instead.")
    try:
        return doctors.search_places(
            query=request.query,
            location_text=request.location_text,
            latitude=request.latitude,
            longitude=request.longitude,
        )
    except doctors.PlacesUnavailable as error:
        raise HTTPException(status_code=502, detail=str(error)) from error


@router.get("/family-sos/provider", response_model=FamilySOSProviderStatusResponse)
def family_sos_provider_status() -> dict:
    return family_sos.provider_status()


@router.get("/family-sos/emergency-contacts", response_model=EmergencyContactListResponse)
def list_emergency_contacts() -> dict:
    contacts = family_sos.emergency_contacts()
    return {"contacts": contacts, "count": len(contacts)}


@router.post("/family-sos/contacts", status_code=status.HTTP_201_CREATED, response_model=FamilyContactResponse)
def create_family_contact(request: FamilyContactInput) -> dict:
    if not request.user_confirmed_trusted_contact or not request.consent_to_save:
        raise HTTPException(status_code=400, detail="Confirm this trusted contact and consent to local storage.")
    try:
        return family_sos.create_contact(request.model_dump(exclude={"user_confirmed_trusted_contact", "consent_to_save"}))
    except family_sos.DuplicateFamilyContact as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.get("/family-sos/contacts", response_model=FamilyContactListResponse)
def list_family_contacts() -> FamilyContactListResponse:
    contacts = family_sos.list_contacts()
    return FamilyContactListResponse(contacts=contacts, count=len(contacts))


@router.put("/family-sos/contacts/{contact_id}", response_model=FamilyContactResponse)
def update_family_contact(contact_id: str, request: FamilyContactInput) -> dict:
    if not request.user_confirmed_trusted_contact or not request.consent_to_save:
        raise HTTPException(status_code=400, detail="Reconfirm this trusted contact and consent to local storage.")
    try:
        return family_sos.update_contact(contact_id, request.model_dump(exclude={"user_confirmed_trusted_contact", "consent_to_save"}))
    except family_sos.DuplicateFamilyContact as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except family_sos.FamilyContactNotFound as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.delete("/family-sos/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_family_contact(contact_id: str) -> None:
    if not family_sos.delete_contact(contact_id):
        raise HTTPException(status_code=404, detail="Trusted contact not found.")
    return None


@router.post("/family-sos/preview", response_model=FamilySOSPreviewResponse)
def preview_family_sos(request: FamilySOSPreviewInput) -> dict:
    try:
        return family_sos.create_preview(
            contact_id=request.contact_id,
            sender_name=request.sender_name,
            share_location=request.share_location,
            latitude=request.latitude,
            longitude=request.longitude,
        )
    except family_sos.FamilyContactNotFound as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except family_sos.InvalidFamilyPreview as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except family_sos.MessagingProviderUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@router.post("/family-sos/alerts", response_model=FamilySOSAlertResponse)
def send_family_sos_alert(request: FamilySOSSendInput) -> dict:
    if not request.confirm_send:
        raise HTTPException(status_code=400, detail="Explicitly confirm this exact alert before sending.")
    try:
        return family_sos.send_preview(request.preview_id)
    except family_sos.InvalidFamilyPreview as error:
        raise HTTPException(status_code=410, detail=str(error)) from error
    except family_sos.FamilyContactNotFound as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except family_sos.MessagingProviderUnavailable as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
