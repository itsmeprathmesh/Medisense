# MediSense AI

MediSense AI is a local research prototype for explainable symptom information and safety-aware healthcare decision support. It is not a medical device, clinician, emergency dispatch service, or substitute for professional care. It does not diagnose or prescribe, and no clinical validation is claimed.

The project uses an independently runnable Next.js frontend and FastAPI backend. A backend-only OpenAI adapter is available for an optional, consent-gated source-grounded explanation; it is disabled by default, and no API key is required to run the core workflow.

## Requirements

- Node.js and npm
- Python 3.10 or newer

## Configure

Copy `.env.example` to `.env` to configure the backend host/port, local SQLite file, and allowed development origins; the backend runner loads the root `.env` file. `NEXT_PUBLIC_API_BASE_URL` can be set in `frontend/.env.local` to override the local API URL. Never commit real environment files or credentials. Defaults are `127.0.0.1:8000` for the API and `http://127.0.0.1:8000` for the frontend.

## Run the backend

From the repository root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m app
```

The API health endpoint is [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health), and interactive API documentation is at `/docs`.

For the optional prescription OCR feature, install its local model dependencies in the active backend environment with `python -m pip install -r requirements-ocr.txt`. OCR runs locally with RapidOCR and ONNX Runtime; the models are downloaded as Python package assets during installation. Without these optional dependencies, other backend features continue to work, while the OCR route reports that local OCR is unavailable.

## Run the frontend

In a second terminal from the repository root:

```powershell
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). The frontend can run independently. The symptom checker needs the backend running as well.

Assessment reports are saved to a local SQLite database only after the user checks the explicit save-consent box. The local prototype has no authentication; keep the API on loopback and do not use real patient data or expose it to a network. The sample phrase vocabulary and warning rules are incomplete, unvalidated, and require qualified clinical review before any clinical use.

## Checks

```powershell
# Frontend, from frontend/
npm run lint
npm run build

# Backend, from backend/
python -m unittest discover -s tests -v
```

## Symptom checker prototype

The checker asks for a free-text description, optional age band/history/medicines and measured temperature, onset/duration, user-reported severity, and progression. It presents configured warning questions, bounded follow-up prompts, and a review screen before saving. English, Hindi, and Marathi phrases have a small deterministic vocabulary. The symptom-checker forms, follow-up questions, warning/report details, and checker-specific safety prompts are currently English-only.

The backend independently performs phrase matching and warning evaluation. The browser cannot submit a safety result or report override. A positive warning appears immediately and is kept in the saved report even if another answer conflicts. Unknown and skipped answers remain unresolved. No risk score, diagnosis, prescription, or unsupported source is generated.

Available Milestone 2 routes:

- `POST /api/symptoms/extract`
- `POST /api/symptoms/follow-up`
- `POST /api/safety/evaluate`
- `POST /api/assessment` (requires `consent_to_save: true`)
- `GET /api/assessment/{assessment_id}`
- `GET /api/assessments`
- `DELETE /api/assessment/{assessment_id}`

SQLite defaults to `backend/data/medisense.sqlite3`. Assessment data is stored only after explicit save consent. Use only synthetic, licensed, or properly de-identified data. The API has no authentication and must stay bound to loopback; it is not suitable for real patient data, multi-user use, or remote deployment. The configured warning examples are incomplete and require qualified clinician review before clinical use.

## Optional AI and source lookup prototype

Milestone 3 adds a small local retrieval index and a backend-only provider adapter. The provider is disabled unless `AI_PROVIDER=openai` and the backend `.env` contains an API key. Keep `OPENAI_API_KEY` out of frontend variables. Review [docs/AI_PROVIDER_DECISION.md](docs/AI_PROVIDER_DECISION.md) before enabling it. The user must provide a separate per-request consent; only the symptom description, user-reported severity, and progression are sent. The provider call is skipped when any configured safety warning is present, no indexed source matches, consent is absent, or provider settings are missing. The deterministic report remains usable without AI.

The current local index has one source, MedlinePlus's U.S. general reference on [recognizing medical emergencies](https://medlineplus.gov/ency/article/001927.htm). It is not a comprehensive or India-specific clinical knowledge base. AI explanations must use retrieved source IDs and pass schema and output validation; failed or unsupported output is withheld. Provider data-retention terms still apply. OpenAI API content is not used for training by default, but abuse-monitoring logs may be retained for up to 30 days. Use synthetic, licensed, or properly de-identified data only. No live provider call was made as part of project verification.

Additional route: `POST /api/ai/explain` (`assessment_id` and `consent_to_send: true` required).

## Health records prototype

The `/health-records` page shows saved assessment history and consented user-uploaded documents. Filter assessment reports by their user-reported description and documents by title or format. Uploads accept PDF, PNG, or JPEG files up to 10 MB. The backend validates file signatures, assigns generated filenames, and stores files outside the frontend's public directory. Document metadata and files can be viewed and deleted locally; removing an assessment detaches linked documents without deleting them. The database path defaults to `backend/data/medisense.sqlite3`, and uploaded files default to `backend/data/health-records/`; `MEDISENSE_RECORDS_DIR` can override the storage directory.

Available records routes: `POST /api/health-records` (multipart with `consent_to_save=true`), `GET /api/health-records`, `GET /api/health-records/{record_id}`, `GET /api/health-records/{record_id}/file`, and `DELETE /api/health-records/{record_id}`. Assessment history uses the assessment list/read/delete routes above. Storage has no authentication or access controls, so use only synthetic, licensed, or properly de-identified documents and keep the service on loopback.

## Prescription transcription prototype

The `/prescriptions` page accepts PNG and JPEG images up to 10 MB. Each OCR request requires consent to local processing; the provisional result includes detected text lines, bounding boxes, recognition confidence, and a manual-review warning. Nothing is stored from OCR automatically. Users can correct the raw text, explicitly confirm it, and separately consent to saving the transcription and original image. Saved items can be viewed and deleted locally through `GET /api/prescriptions`, `GET /api/prescriptions/{prescription_id}`, `GET /api/prescriptions/{prescription_id}/file`, and `DELETE /api/prescriptions/{prescription_id}`. The OCR route is `POST /api/prescriptions/ocr` (multipart with `consent_to_process=true`); save uses `POST /api/prescriptions` (multipart with `user_confirmed=true` and `consent_to_save=true`).

OCR copies visible characters only. It does not identify or verify medicines, interpret strength or directions, check doses, or suggest schedules. The configured RapidOCR model is intended for printed English; handwriting and Hindi/Marathi text are not validated. Recognition confidence is not confidence in medical correctness. Compare every character with the source and ask a pharmacist or prescriber about unclear text. Local unauthenticated storage is for synthetic, licensed, or properly de-identified material only; keep the API on loopback.

## Medicine reminder prototype

The `/reminders` page stores a user-entered medicine label, optional note, selected 24-hour times, date range, and IANA time zone after explicit schedule confirmation and local-save consent. Schedules can be edited, paused, and deleted. No medicine or dose is inferred from the prescription reader. Routes are `POST /api/medicine-reminders`, `GET /api/medicine-reminders`, `GET /api/medicine-reminders/{reminder_id}`, `PUT /api/medicine-reminders/{reminder_id}`, and `DELETE /api/medicine-reminders/{reminder_id}`.

The page checks due times only while open and can show in-page reminders. Generic browser notifications are optional and require the browser's permission. Delivery may be delayed or missed if the page, browser, or device is closed, suspended, offline, or restricted; no server, SMS, or email reminders are sent. Do not rely on this prototype for time-critical doses. Locally stored schedules have no authentication; use synthetic, licensed, or properly de-identified information and keep the API on loopback.

## Doctor and clinic finder prototype

The `/doctors` page can query Google Places API (New) Text Search when `GOOGLE_MAPS_API_KEY` is set in the root `.env` used by the backend. The key stays on the backend. Browser location is optional and is requested only after the user clicks the location button; a separate checkbox is required before a provider query sends the selected search terms and area/coordinates to Google. Results are shown with Google Maps links, provider attribution, and a MediSense checked-at timestamp. Place listings are not persisted. If no key is configured or the provider fails, a clearly labelled manual Google Maps search link remains available.

Google Places use can incur billing. The requested phone field is in a higher-priced field tier; review [Google Maps Platform pricing](https://developers.google.com/maps/billing-and-pricing/pricing) and [Places API policies](https://developers.google.com/maps/documentation/places/web-service/policies) before configuring a key. The local prototype has no public Terms of Use or Privacy Policy pages; hosted/public Places API use remains blocked until those requirements and Google Cloud billing/key restrictions are addressed. No live provider request was made during verification. See [docs/DOCTOR_FINDER_PROVIDER.md](docs/DOCTOR_FINDER_PROVIDER.md).

## Family SOS prototype

The `/family-sos` page stores user-confirmed trusted contacts locally and prepares a one-use, five-minute message preview. Each alert requires a fresh preview and explicit confirmation. Location is optional and needs its own consent; symptom details are not included. With empty Twilio settings, demo mode returns a simulation result and sends nothing. Optional Twilio configuration can send real SMS and may incur charges; it is not enabled in the included `.env.example`. A provider status such as `queued` or `sent` is not proof that a person received or acted on the message. In India, call 112 directly for emergency assistance; Family SOS is not dispatch. Contact trust/permission is user-confirmed and is not independently verified. Local contacts are unauthenticated and for synthetic demo data only.

## Localization and accessibility

The language selector offers English, Hindi, and Marathi for shared navigation and the home disclaimer. `/settings` provides language selection and explains local data boundaries. English-only feature pages show a per-page language fallback notice. The Family SOS panel gives a clearly labeled English emergency instruction when Hindi or Marathi is selected because a reviewed safety translation is not available. Most forms, reports, provider content, and feature-specific details remain in English; this is not a complete translated interface or clinician-reviewed translation. Test urgent wording with qualified local-language reviewers before any clinical use. Responsive layouts and automated axe checks were run across all routes at 390px and 1440px; see `docs/IMPLEMENTATION_STATUS.md` for scope and results.

## Demo

See [docs/DEMO_GUIDE.md](docs/DEMO_GUIDE.md) for local startup, a safe walkthrough, and integration boundaries.

## Vercel multi-service configuration

The repository includes a root `vercel.json` that defines a `backend` FastAPI service rooted at `backend/` and a `frontend` Next.js service rooted at `frontend/`. Requests under `/api/` are routed to FastAPI with the `/api` prefix preserved; all other paths go to Next.js. The browser uses same-origin `/api` requests on Vercel and keeps the `127.0.0.1:8000` fallback for local development. The current services do not make server-to-server calls, so no service bindings are configured. In Vercel project settings, choose the Services framework preset for this repository.

This is deployment configuration only; it does not make the prototype safe for public use. Both services are public through these rewrites, and the backend has no authentication or per-user authorization. On Vercel the SQLite database and uploaded files use writable `/tmp` scratch space so demo API routes can run; relative local storage paths are ignored, and absolute `MEDISENSE_DB_PATH`/`MEDISENSE_RECORDS_DIR` settings can override the defaults. Scratch storage is ephemeral and may differ between function instances. Do not use real personal health information or rely on saved data persisting. Persistent database/file storage and access controls are still required before real multi-user use. See [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md) for the current security and deployment limits.

The overview dashboard shows live backend status and real API-backed counts for saved assessments, health records, reminders, and trusted contacts. On a first visit it offers a display-name profile stored only in the browser's local storage. This is for presentation personalization only; it is not authentication, an account, or access control. Each current feature has its own dashboard link and its implementation status is labeled.

## Current scope

Milestones 1–9 are implemented as local research prototypes, with translation, authentication, clinical validation, and provider limitations listed in [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md). Provider choice and source details are documented in [docs/AI_PROVIDER_DECISION.md](docs/AI_PROVIDER_DECISION.md), [docs/DOCTOR_FINDER_PROVIDER.md](docs/DOCTOR_FINDER_PROVIDER.md), and [docs/KNOWLEDGE_SOURCES.md](docs/KNOWLEDGE_SOURCES.md).

Use synthetic, licensed, or properly de-identified information during research and development. Do not submit real health information to this unauthenticated local prototype.
