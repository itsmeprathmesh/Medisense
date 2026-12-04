# MediSense AI --- Codex Build Guide

> **Purpose:** This is the project's source-of-truth specification. Give
> Codex the command in `CODEX_START_HERE.md` (or the command below) and
> ask it to read this file fully, inspect the repository, then implement
> the project in safe, testable milestones.

## 1. Project overview

**Product:** MediSense AI\
**Research title:** *A Hybrid AI Framework for Explainable Symptom
Assessment and Safety-Aware Healthcare Decision Support.*

MediSense AI is a web-based healthcare research prototype. It helps
users organize symptom information, understand general health
information, identify reported emergency warning signs, find healthcare
providers, maintain personal health records, and manage reminders.

It is **not** a medical device, clinician, emergency dispatch service,
or substitute for professional care. It must not claim to diagnose,
prescribe, or autonomously make treatment decisions. It must not claim
clinical validation unless a properly designed validation study has
actually been completed.

### Product goals

1.  AI-assisted symptom intake.
2.  Adaptive follow-up questions.
3.  Independent deterministic safety-warning engine.
4.  Explainable assessment report.
5.  Nearby doctor and clinic finder.
6.  Prescription image OCR for transcription only.
7.  Medicine reminders based on user-confirmed instructions.
8.  Family SOS with explicit user confirmation before every alert.
9.  Personal health records and assessment history.
10. English, Hindi, and Marathi support.
11. India emergency contact panel, with region-specific details clearly
    labelled and verified.

## 2. Confirmed decisions

  Area                 Decision
  -------------------- --------------------------------------------
  Frontend             Next.js, React, TypeScript
  UI                   Tailwind CSS; shadcn/ui where useful
  Backend              Python, FastAPI, Pydantic
  Database             SQLite for MVP
  AI provider          Undecided; provider-independent interface
  Family SOS           User must confirm each alert
  Initial deployment   Local development first
  Languages            English, Hindi, Marathi
  Audience             Research prototype / faculty demonstration

Do not add an external AI provider until the core workflow and safety
boundary are implemented and tested. Keep the AI service behind an
interface so Gemini, OpenAI, or a local model can be added later without
rewriting the app. Never expose provider API keys in the browser.

## 3. Core safety and privacy principles

These requirements override feature requests and convenience:

-   The safety engine is deterministic, independent, and executed by the
    backend.
-   The LLM must never override, suppress, downgrade, or rewrite away a
    positive safety alert.
-   Evaluate safety before ordinary AI assessment generation.
-   Emergency instructions must be displayed immediately when a
    configured emergency warning is triggered; do not wait for an LLM.
-   Missing information is **unknown**, not "no" and not "safe."
-   Do not create an unvalidated numerical medical risk score.
-   Do not invent clinical evidence, sources, confidence percentages, or
    validation results.
-   Do not generate definitive diagnoses or prescribe medicines/doses.
-   Prescription OCR only transcribes visible text. It must not
    validate, infer, alter, or recommend a dose. Mark uncertain text for
    confirmation with the original prescription and a
    pharmacist/prescriber.
-   Medicine schedules must be entered or confirmed by the user from
    their clinician/pharmacy instructions. Never derive a schedule from
    OCR alone.
-   Do not send a Family SOS alert without explicit confirmation for
    that particular alert.
-   Do not claim a message was delivered unless the messaging provider
    confirms delivery.
-   Location sharing must be optional and consent-based.
-   Use synthetic, licensed, or properly de-identified data for
    development and research.
-   Minimize personal data. Do not log symptoms, prescriptions, contact
    details, tokens, or other sensitive information.
-   Add authentication and authorization before any real multi-user or
    remote deployment. Do not present an unauthenticated local prototype
    as production-ready.
-   Explain prototype limitations in the UI and reports.

## 4. Proposed repository structure

Inspect the existing workspace first. Preserve working files and adapt
this structure if the repository already has a sound equivalent.

``` text
medisense-ai/
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   ├── features/
│   │   │   ├── symptom-checker/
│   │   │   ├── safety/
│   │   │   ├── assessment/
│   │   │   ├── doctors/
│   │   │   ├── prescription/
│   │   │   ├── reminders/
│   │   │   ├── family-sos/
│   │   │   └── health-records/
│   │   ├── lib/
│   │   └── i18n/
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   │       ├── symptom_engine/
│   │       ├── followup_engine/
│   │       ├── safety_engine/
│   │       ├── ai_engine/
│   │       ├── report_engine/
│   │       ├── ocr_engine/
│   │       ├── sos_engine/
│   │       └── reminder_engine/
│   ├── tests/
│   └── requirements.txt
├── docs/
├── .env.example
├── .gitignore
└── README.md
```

Keep frontend and backend independently runnable. Use environment
variables for configuration. Commit `.env.example`, never real `.env`
files or secrets.

## 5. User-facing modules

### 5.1 Dashboard

-   Premium, accessible, responsive healthcare technology interface.
-   Dark navy, medical teal, white, subtle cyan.
-   Clear MediSense AI branding.
-   Navigation: Overview, Symptom Checker, Safety Alerts, Assessment
    Reports, Find Doctors, Prescription Reader, Medicine Reminders,
    Family SOS, Health Records, Settings.
-   Show feature status accurately: Implemented, Prototype, or Planned.
-   Include a persistent research-prototype disclaimer and emergency
    access.

### 5.2 Symptom checker

Collect only information needed for the workflow: - Age or age band,
with appropriate privacy handling. - User's own symptom description. -
Symptom onset and duration. - User-reported severity. - Progression
(improving, unchanged, worsening, unsure). - Relevant medical history
and current medicines if the user chooses to provide them. - Optional
measured observations such as temperature, clearly identified as
user-entered.

Requirements: - Multi-step form with progress indicator. - Accessible
labels, validation, helpful error messages, loading and retry states. -
Review before submit. - Preserve original user wording. - Distinguish
user-reported data from machine-extracted data. - Do not infer a symptom
from ambiguous wording without marking uncertainty.

### 5.3 Symptom extraction

Start with transparent deterministic phrase/keyword matching. It is
acceptable for the initial MVP to support a limited reviewed vocabulary.

-   Normalize common English, Hindi, and Marathi terms where feasible.
-   Return structured symptom candidates, matched text, language if
    known, and a clear match/uncertainty status.
-   Preserve the original text.
-   Unknown or unsupported phrases remain unclassified.
-   Do not call this advanced NLP or a clinically validated model.
-   Add tests for spelling variations, negation, ambiguity, and
    multilingual phrases.

### 5.4 Adaptive follow-up questions

-   Use reviewed, versioned configuration rather than unconstrained
    LLM-generated medical questions in the first version.
-   Select questions relevant to reported symptoms and missing
    information.
-   Avoid duplicate questions.
-   Support yes, no, unknown, and free-text answers as appropriate.
-   Track asked, answered, skipped, and unknown states.
-   Never interpret skipped/unknown as negative.
-   Limit question count and provide a clear stop condition.
-   Questions and translations require appropriate clinical review
    before real-world use.

### 5.5 Independent safety-warning engine

This is a separate backend service, not a prompt to the LLM.

Build an extensible, reviewed rule framework for explicitly reported
warning signs. Initial software tests may include examples such as: -
Severe difficulty breathing. - Severe chest pain or pressure. -
Unconsciousness or inability to wake. - Sudden facial drooping, arm
weakness, or speech difficulty. - Severe uncontrolled bleeding. -
Ongoing seizure or another explicitly reported immediately
life-threatening event.

These examples are not a complete triage protocol. Do not imply that
absence of these rules means the user is safe.

For every rule: - Define its exact trigger conditions and required
data. - Treat unknown/missing values as unknown. - Return rule ID,
warning text, trigger evidence, and recommended immediate action. -
Preserve all positive alerts in the final report. - Test positive,
negative, unknown, conflicting, and multiple-alert cases. - Do not
calculate a medical risk score. - Do not downgrade urgency through an
LLM or report formatter. - Add clear "call emergency services now"
guidance for configured emergency triggers. - Have the rules reviewed by
qualified clinicians before any clinical use.

### 5.6 Explainable assessment report

Report should include: - Unique assessment ID and timestamp. -
User-reported information. - Extracted symptom candidates and their
limitations. - Follow-up questions and answers, including
unknown/skipped. - Safety warnings and the exact reasons they
triggered. - Missing and uncertain information. - General next-step
guidance only when supported by reviewed rules. - Sources/evidence only
when actually retrieved and verified. - Limitations and non-diagnostic
disclaimer.

Do not label possible explanations as diagnoses. Do not invent citations
or confidence values. A positive emergency warning must remain prominent
and immutable in the report.

### 5.7 Doctor and clinic finder

-   Use a legitimate maps/places provider or a clearly labelled demo
    dataset.
-   Ask permission before accessing location.
-   Allow manual location search if location permission is denied.
-   Show provider name, address, specialty, contact details, source, and
    last-checked time when available.
-   Do not fabricate doctors, clinic details, ratings, opening hours, or
    availability.
-   Clearly state that users should call to verify availability and
    suitability.
-   Do not imply that a listing is an endorsement.

### 5.8 Prescription OCR

-   Accept common image formats with file size/type validation.
-   Use PaddleOCR or another replaceable OCR adapter.
-   Extract visible text only.
-   Display original image beside extracted text where practical.
-   Mark uncertain/low-quality portions for manual review.
-   Require user confirmation before saving extracted information.
-   Do not infer missing drug names, strengths, frequencies, or doses.
-   Do not change or validate prescriptions.
-   Warn users to confirm unclear handwriting with a pharmacist or
    prescriber.
-   Protect uploaded files; use safe storage, access controls, and
    deletion capability.

### 5.9 Medicine reminders

-   User enters or confirms medicine name and schedule from their
    existing prescription/clinician instructions.
-   Store reminder time, timezone, start/end date if supplied, and
    user-selected reminder preferences.
-   Do not recommend a medicine, dose, or frequency.
-   Do not infer schedules from OCR.
-   MVP can use in-app reminders and browser notifications, with clear
    permission handling.
-   Browser notifications are not guaranteed delivery; explain this
    limitation.
-   Never claim a reminder was sent if the browser/device did not
    confirm it.

### 5.10 Family SOS

-   User can add trusted contacts and verify contact details.
-   Explain exactly what information an alert contains.
-   Every alert requires an explicit user action and confirmation.
-   Show the recipient and message preview before sending.
-   Share location only if separately enabled and consented to.
-   Use a messaging provider adapter; do not hardcode credentials.
-   Provide a demo mode that does not send real messages.
-   Show delivery status only from actual provider responses.
-   Emergency screen must tell the user to call emergency services
    directly; an SOS message is not an emergency dispatch.
-   Never let the LLM initiate a message.

### 5.11 Health records

-   Save assessment reports and user-uploaded records only with consent.
-   Allow viewing, filtering, and deletion.
-   Distinguish user-uploaded documents from generated summaries.
-   Use secure file handling and avoid exposing private records through
    public URLs.
-   Do not claim compliance with any healthcare privacy law without a
    legal/security assessment.

### 5.12 Languages

Support English, Hindi, and Marathi across: - Navigation and forms. -
Symptom prompts and follow-up questions. - Safety messages and emergency
screens. - Assessment report labels and disclaimers. - Validation and
error messages. - Reminder and SOS confirmation flows.

Do not translate medical safety content with an unchecked machine
translation at runtime. Keep reviewed translations in locale files. If a
translation is not yet reviewed, show a clear fallback rather than
silently presenting potentially misleading content.

## 6. Emergency numbers --- India configuration

Use a configurable emergency contacts registry, not hardcoded
assumptions scattered throughout the app.

Initial suggested entries to verify against current official sources
before release: - **112** --- India's unified emergency response
number. - **108** --- ambulance service in participating states,
including Maharashtra. - **104** --- health advice/support service
listed by Maharashtra; not a general national emergency number. -
**102** --- ambulance/patient transport service; availability and
eligibility vary. - **14416** --- Tele-MANAS mental health support; not
a general ambulance/emergency number.

Requirements: - Label each service precisely. - Display region and last
verification date/source. - Do not imply every service is available in
every district. - Verify current official details before public
deployment. - Provide click-to-call links on supported devices. - Do not
delay emergency guidance while checking a number.

## 7. API design (initial proposal)

Use versionable REST endpoints and Pydantic schemas. Exact route names
may be refined consistently.

``` text
GET    /api/health
POST   /api/symptoms/extract
POST   /api/symptoms/follow-up
POST   /api/safety/evaluate
POST   /api/assessment
GET    /api/assessment/{assessment_id}
GET    /api/assessments
DELETE /api/assessment/{assessment_id}

GET    /api/emergency-contacts
GET    /api/doctors/search

POST   /api/prescriptions/ocr
GET    /api/prescriptions/{prescription_id}
DELETE /api/prescriptions/{prescription_id}

POST   /api/reminders
GET    /api/reminders
PATCH  /api/reminders/{reminder_id}
DELETE /api/reminders/{reminder_id}

POST   /api/family/contacts
GET    /api/family/contacts
DELETE /api/family/contacts/{contact_id}
POST   /api/family/sos/preview
POST   /api/family/sos/send   # must require explicit confirmed action

GET    /api/health-records
POST   /api/health-records
DELETE /api/health-records/{record_id}
```

Validate all input on the backend. Never trust a frontend-supplied
safety result. Add authentication/authorization before exposing private
data to multiple users or the internet.

## 8. Data model (initial proposal)

Use SQLite for the MVP with SQLAlchemy or another maintainable ORM. Add
migrations if practical.

Suggested entities: - `assessments` - `symptom_observations` -
`follow_up_questions` - `follow_up_answers` - `safety_evaluations` -
`assessment_reports` - `health_records` - `prescription_documents` -
`medicine_reminders` - `family_contacts` - `sos_events`

Use UUIDs or similarly non-guessable IDs. Store timestamps in UTC and
render in the user's local timezone. Avoid retaining unnecessary data.
Do not store raw API secrets in the database.

## 9. Research design

The research contribution is a hybrid framework, not merely a chatbot.

Compare three configurations: - **Model A:** standalone LLM. - **Model
B:** LLM + retrieval-augmented generation (RAG). - **Model C:** hybrid
pipeline: structured symptom extraction + independent deterministic
safety rules + RAG + LLM explanation + output validation.

Potential metrics: - Symptom extraction precision, recall, and F1. -
Safety-rule test sensitivity and false-negative rate on the defined test
set. - Retrieval Recall@K and Precision@K. - Evidence/citation support
rate. - Repeat-run consistency. - Schema validity. - Latency and
estimated cost. - Language-specific performance.

Dataset planning targets previously discussed: - 300 feasibility cases
distributed across age groups. - 100 adversarial/edge-case scenarios.

These are **planned targets only**, not completed experiments or
statistically powered clinical validation. Use synthetic, licensed, or
properly de-identified data. Obtain ethics and clinical review where
required. Report actual results only after experiments have been run.

## 10. Milestone plan

Do not implement everything in one giant change. Complete, test, and
summarize one milestone at a time.

### Milestone 1 --- Foundation

-   Inspect workspace.
-   Initialize or repair Next.js frontend and FastAPI backend.
-   Create project structure, `.env.example`, `.gitignore`, README.
-   Add `/api/health`.
-   Confirm both apps run independently.

### Milestone 2 --- Symptom checker foundation

-   Symptom intake form.
-   Structured extraction prototype.
-   Config-driven adaptive questions.
-   Independent safety engine.
-   Structured explainable report.
-   SQLite persistence.
-   Unit and integration tests.

### Milestone 3 --- AI and RAG

-   Select provider only after comparing cost, availability, privacy,
    and ease.
-   Add backend-only provider adapter.
-   Add vetted knowledge retrieval and source metadata.
-   Validate LLM output against schema.
-   Preserve safety warnings regardless of LLM output.
-   Do not claim medical correctness from fluent output.

### Milestone 4 --- Health records

-   Assessment history.
-   Upload/view/delete records.
-   Consent and privacy controls.

### Milestone 5 --- Prescription OCR

-   Secure upload.
-   OCR adapter.
-   Confidence/uncertainty display.
-   User correction and confirmation.
-   No dose inference or prescribing.

### Milestone 6 --- Medicine reminders

-   User-confirmed schedules.
-   In-app reminders/browser notifications.
-   Permission and delivery limitations.

### Milestone 7 --- Doctor finder

-   Maps/places integration.
-   Manual search fallback.
-   Real provider data and source timestamps.

### Milestone 8 --- Family SOS

-   Trusted contact management.
-   Per-alert confirmation.
-   Message preview.
-   Demo mode first, then provider integration.
-   Delivery status from provider only.

### Milestone 9 --- Localization and hardening

-   English/Hindi/Marathi review.
-   Accessibility and mobile testing.
-   Security/privacy review.
-   Full regression tests.
-   Demo preparation and documentation.

## 11. Quality gates

A milestone is not complete just because code was generated. Codex must
run relevant checks and report actual output.

Minimum expectations: - Frontend lint and production build. - Backend
unit tests. - API integration tests. - Safety engine positive, negative,
unknown, conflicting, and multiple-trigger tests. - Persistence and
retrieval tests. - Multilingual input tests for supported phrases. -
Manual responsive UI check. - No secrets in repository. - No fabricated
data presented as real. - Clear list of implemented, prototype, planned,
and blocked features.

For the safety engine, test at least: 1. Explicit positive trigger. 2.
Explicit negative response. 3. Unknown response. 4. Missing answer. 5.
Conflicting answers. 6. Multiple positive triggers. 7. LLM response
attempting to suppress a warning. 8. Report generation preserving the
warning.

## 12. Design direction

Visual identity: - Dark navy base. - Medical teal as primary accent. -
White/light neutral surfaces for readable content. - Subtle cyan
highlights. - Modern, calm typography. - Clear hierarchy and generous
spacing. - Accessible contrast and keyboard navigation. - Responsive
desktop, tablet, and mobile layouts. - Avoid frightening graphics or
alarmist copy except where an immediate emergency instruction is
necessary.

The interface should feel trustworthy, calm, and professional---not like
a generic chatbot.

## 13. Instructions to Codex

Follow these rules throughout development:

1.  Read this entire document before changing files.
2.  Inspect the current repository and summarize what exists.
3.  Do not delete, replace, or recreate working code without a clear
    reason.
4.  Work on only one milestone at a time.
5.  Before coding, state the intended file changes and implementation
    plan.
6.  Use small, reviewable changes.
7.  Keep frontend and backend independently runnable.
8.  Add or update tests with every backend feature.
9.  Run tests, lint, and build checks relevant to the milestone.
10. Fix failures before claiming completion.
11. Never invent test results or say a command passed if it was not run.
12. Never invent medical sources, providers, phone numbers, clinical
    outcomes, or metrics.
13. Keep AI provider configuration optional and server-side.
14. Preserve all safety and privacy constraints in this document.
15. Update `README.md` and `docs/IMPLEMENTATION_STATUS.md` after each
    milestone.
16. In the status document, separate **Implemented**, **Prototype**,
    **Planned**, and **Blocked**.
17. Stop after the requested milestone and wait for approval.
18. If a requirement is ambiguous or unsafe, explain the issue and
    propose the safest implementation rather than guessing.

## 14. First command to give Codex

Paste this command/instruction into Codex after placing this file at the
repository root as `MEDISENSE_AI_MASTER_PLAN.md`:

``` text
Read MEDISENSE_AI_MASTER_PLAN.md completely before doing anything.

Inspect the current repository and compare it with the plan. Do not overwrite existing work. First report:
1. Current project structure and status.
2. Which parts of Milestone 1 are already complete.
3. Missing prerequisites or risks.
4. The exact files you propose to create or modify.

Then implement ONLY Milestone 1 (Foundation). Initialize or repair the Next.js frontend and FastAPI backend, add the health endpoint, environment examples, ignore files, README, and implementation status document. Run the frontend and backend checks and report actual results.

Follow every safety, privacy, and development rule in MEDISENSE_AI_MASTER_PLAN.md. Do not implement Milestone 2 or later until I approve.
```

### Subsequent Codex commands

After reviewing the prior milestone, use:

``` text
Read MEDISENSE_AI_MASTER_PLAN.md and docs/IMPLEMENTATION_STATUS.md.
Implement ONLY Milestone 2. Preserve all existing working code, follow the safety requirements, add tests, run the checks, update implementation status, and stop for my review.
```

For later milestones, replace `Milestone 2` with the next milestone
number and title. Always review the diff and test output before
approving.

------------------------------------------------------------------------

**End of master plan.**
