# Implementation Status

Updated: 2026-12-04

## Milestone 1 — Foundation

Status: Implemented and reviewed. Automated checks, live local smoke checks, and desktop/mobile viewport review passed.

### Implemented

- Separate `frontend/` Next.js and `backend/` FastAPI projects.
- Responsive prototype landing page with MediSense AI branding, planned module labels, and a persistent research limitation notice.
- Backend `GET /api/health` endpoint with a typed response.
- `.env.example`, root `.gitignore`, and setup/run documentation.
- Backend health unit test using Python's built-in `unittest`.

### Prototype

- The landing page is a visual project foundation. Its roadmap cards do not provide the listed product features.
- The health endpoint confirms API process health only; it does not establish clinical or production readiness.

### Planned

- At the time of Milestone 1, Milestones 2–9 were pending and would be implemented in the order set by `MEDISENSE_AI_MASTER_PLAN.md`.
- Authentication and authorization before multi-user or remote use.

### Blocked

- None for Milestone 1.

The inspected workspace did not contain Git repository metadata, so Git status/diff output was unavailable. The workspace initially contained only the master plan; no existing application code was overwritten.

### Verification

- `npm install` (frontend): passed; installed 363 packages.
- `npm run lint` (frontend): passed.
- `npm run build` (frontend): passed; Next.js 16.5.0 compiled and statically rendered `/` and `/_not-found`.
- `python -m unittest discover -s tests -v` (backend): passed; 1 test.
- Live backend smoke check: `GET /api/health` returned HTTP 200 and `{"prototype": true, "service": "medisense-api", "status": "ok"}`.
- Live frontend smoke check: `GET /` returned HTTP 200 and included MediSense branding and the prototype disclaimer.
- Responsive browser review in headless Chrome at 1440px and 390px widths: passed. Document width matched each viewport (no horizontal overflow); the roadmap rendered four columns on desktop and two on mobile, with all eight cards present.

## Milestone 2 — Symptom checker foundation

Status: Implemented and verified. The user approved proceeding through the remaining milestones without a separate review gate.

### Implemented

- Multi-step intake and review-before-save flow with age band, original symptom wording, onset, duration, user-reported severity/progression, optional health history/medicines, and optional user-entered temperature.
- Limited deterministic phrase extraction with explicit matched text, English/Hindi/Marathi phrase tags, negated/uncertain/conflicting states, original wording, and an unsupported-text fallback.
- Versioned, bounded follow-up configuration. The API always offers six configured warning questions and at most two additional configured clarification questions; previously asked questions are excluded on follow-up requests. Asked, answered, unknown, and skipped states are preserved.
- Independent backend warning engine for the configured breathing, chest pain/pressure, unconsciousness, sudden stroke-sign, severe uncontrolled bleeding, and ongoing seizure examples. Missing/unknown answers remain unresolved. Positive text and answer evidence is retained when sources conflict; multiple alerts remain in the report.
- Typed Pydantic request/response models and routes for extraction, follow-up, safety evaluation, assessment create/read/list/delete.
- Explainable report with UUID, UTC timestamp, user-reported fields, phrase matches and limitations, follow-up states, trigger evidence, immediate action, uncertainty list, empty sources when nothing was retrieved, and non-diagnostic limitations.
- Consent-gated SQLite persistence. The backend recomputes safety and extraction; client-supplied safety/report overrides are rejected. Data can be retrieved or deleted through local API routes.
- Responsive checker UI with progress, validation, loading/retry states, explicit unknown/skip handling, immediate alert display, local-save consent, and honest dashboard status labels.

### Prototype

- Phrase vocabulary and safety rules are incomplete software examples, not a complete triage protocol and not clinically validated. They require qualified clinical review before clinical use.
- English/Hindi/Marathi coverage is limited to phrase matching. The UI, follow-up questions, safety messages, and report are English-only pending the localization milestone.
- The local SQLite database is unauthenticated. Use synthetic, licensed, or properly de-identified data only; keep the API on loopback.
- No AI provider, RAG, diagnosis, prescription, treatment guidance, risk score, provider listings, or external sources are included.

### Planned

- Milestones 3–9 in order: AI/RAG; health records; prescription OCR; medicine reminders; doctor finder; Family SOS; localization and hardening.

### Blocked

- Clinical use is blocked pending qualified clinician review of the rules, prompts, and translations. Remote or multi-user use is blocked pending authentication and authorization. These are outside the local Milestone 2 prototype scope.

### Verification

- `python -m unittest discover -s tests -v`: passed, 32 tests covering extraction variations/negation/ambiguity/multilingual terms, follow-up bounds/deduplication, safety positive/negative/unknown/missing/conflicting/multiple cases, alert preservation, API validation, consent, and SQLite retrieval/deletion.
- `npm run lint` (frontend): passed.
- `npm run build` (frontend): passed; Next.js 16.5.0 prerendered `/`, `/_not-found`, and `/symptom-checker`.
- Full-stack headless Chrome flow with synthetic text: passed. A positive breathing warning appeared before save, remained after a contradictory “no” answer, and was preserved in the stored report. Database count was 0 before consent and 1 after confirmed save; no risk score was present.
- Desktop/mobile report review at 1440px and 390px: passed. Document width matched viewport at both sizes, warning remained visible, and the prototype banner no longer overlays long reports. No browser page errors were observed.
- No credential-like patterns found in project source; no real user data used.

## Milestone 3 — AI and RAG

Status: Implemented and locally verified. The optional external provider remains disabled by default. No real provider request was made.

### Implemented

- Compared OpenAI, Google Gemini, and Anthropic on current published cost/access, privacy/data handling, and integration characteristics. Decision and official links are in `docs/AI_PROVIDER_DECISION.md`.
- Added a provider interface and backend-only OpenAI Responses adapter with strict JSON Schema output, bounded response size, refusal/incomplete handling, citation allow-list checks, and no provider-controlled safety output. The backend configures `store: false` and holds credentials only in backend environment variables.
- Added a separately consent-gated `POST /api/ai/explain` endpoint. It loads a saved report, recomputes the deterministic safety result from original report text and saved warning/follow-up answers, and does not call the provider when a configured warning is present.
- Provider payload contains only the original symptom description and user-reported severity/progression. Age, health history, current medicines, temperature, and follow-up details are excluded.
- Added a local, version-controlled retrieval index with stable source IDs, title, publisher, source URL, checked date, summary, and keywords. A no-match response produces no AI answer; generated source IDs must be among retrieved documents.
- Added output validation that withholds unsupported schema, source IDs, and clearly non-advisory-rule-breaking output. Reports and warnings remain independently available without a provider.
- Added an optional source-grounded explanation UI with separate per-request external-sharing consent, provider/source status, and source links.

### Prototype

- AI is disabled unless `AI_PROVIDER=openai` and a backend key is configured. OpenAI API privacy terms still allow default abuse-monitoring retention for up to 30 days. Only synthetic, licensed, or properly de-identified information may be used.
- The local retrieval index contains one MedlinePlus source, a U.S. general emergency reference. It is not comprehensive, India-specific, or a validated clinical knowledge base. Retrieval uses simple lexical overlap.
- No live model call, clinical accuracy evaluation, evidence support evaluation, cost benchmark, latency benchmark, or language-specific evaluation was performed. Strict schema adherence does not establish medical correctness.
- AI generation is skipped for reports with configured warnings; absence of an alert is not an all-clear. AI output never changes stored assessment reports or safety results.

### Planned

- Milestones 4–9 in order: health records; prescription OCR; medicine reminders; doctor finder; Family SOS; localization, accessibility/security hardening, regression, and demo preparation.

### Blocked

- Clinical or public use remains blocked pending qualified clinician review, a broader reviewed source set, security/privacy review, and any required ethics/legal assessment. Remote or multi-user use remains blocked pending authentication and authorization.

### Verification

- `python -m unittest discover -s tests -v`: passed, 44 tests. New tests cover provider request/schema/refusal/citation handling, consent, missing source fallback, minimal payload, unsupported output rejection, backend safety re-evaluation, and alert-preserving provider suppression.
- `npm run lint` (frontend): passed.
- `npm run build` (frontend): passed; `/`, `/_not-found`, and `/symptom-checker` prerendered.
- Full-stack headless Chrome run with a synthetic report and provider disabled: separate external-sharing checkbox started unchecked and disabled the request button; after consent, the API withheld generated prose and returned the matching MedlinePlus source metadata. No live provider request occurred.
- Desktop/mobile review at 1440px and 390px: document width matched viewport at both sizes, source metadata and limitations rendered, and no JavaScript page errors were observed.
- No real user data or live provider credentials were used.

## Milestone 4 — Health records

Status: Implemented and locally verified.

### Implemented

- Added an assessment-history page listing saved report summaries, warning counts, expandable report details, and deletion controls. Existing assessment APIs support list/read/delete.
- Added a document library with upload, metadata listing/read, file view, and deletion. PDF, PNG, and JPEG file signatures are checked; the maximum upload is 10 MB.
- Upload requires explicit local-save consent in both the UI and API. A document may optionally link to an existing assessment; deleting that assessment detaches the document without removing it.
- Files are stored under a generated UUID filename outside the frontend public directory. Original filenames are not persisted. API listings omit storage paths and filenames.
- File responses are private/no-store, use `nosniff`, and receive a sandbox Content Security Policy. File routes resolve paths under the configured private directory.
- Added a responsive health-records page, empty/loading/error states, upload validation, file view links, and separate deletion actions.
- Added local search filters for report descriptions and uploaded document titles/formats.
- Added the `python-multipart` backend dependency, private storage environment configuration, and ignore rules for stored documents.

### Prototype

- Storage and metadata are local and unauthenticated. The API must remain on loopback, and only synthetic, licensed, or properly de-identified files may be used.
- Accepted file types are PDF, PNG, and JPEG. The backend checks signatures and size, but does not scan files for malware or OCR their contents.
- Deleting a record removes its metadata and file; deleting an assessment preserves separately uploaded documents and clears their assessment link.

### Planned

- Milestones 5–9 in order: prescription OCR; user-confirmed medicine reminders; doctor finder; confirmed Family SOS; localization, accessibility/security hardening, regression, and demo preparation.

### Blocked

- Remote or multi-user record storage remains blocked pending authentication, authorization, protected storage, and a security/privacy review. Clinical use remains blocked pending qualified clinician review.

### Verification

- `python -m unittest discover -s tests -v`: passed, 49 tests. New record tests cover consent, file signatures, 10 MB size limit, metadata privacy, view headers, delete cleanup, assessment link validation, and detaching links when assessments are deleted.
- `npm run lint` (frontend): passed.
- `npm run build` (frontend): passed; `/`, `/_not-found`, `/health-records`, and `/symptom-checker` prerendered.
- Full-stack headless Chrome flow with synthetic report and file: passed. The report appeared in assessment history; a PDF was consented, uploaded, linked, viewed through its private endpoint, then deleted; the assessment report was separately deleted.
- Browser verification with uniquely named synthetic records: report-description and document-title/format filters showed the matching record, then showed a no-match state for a different query. The temporary report and PDF were deleted after the check.
- Private file endpoint returned HTTP 200, `private, no-store`, `nosniff`, and the sandbox Content Security Policy. A synthetic PNG opened in the browser's image viewer.
- Health-records layout checked at 1440px and 390px; document width matched the viewport. No JavaScript page errors were observed.
- No real personal health data or credentials were used.

## Milestone 5 — Prescription OCR

Status: Implemented and locally verified with synthetic printed text. OCR output is provisional and requires user correction/confirmation; this milestone does not establish clinical accuracy.

### Implemented

- Added optional local RapidOCR and ONNX Runtime dependencies in `backend/requirements-ocr.txt`; the core backend remains usable without installing them. The OCR engine is initialized lazily and runs locally.
- Added PNG/JPEG validation, a 10 MB request limit, a 40-megapixel image limit, and handling for missing OCR dependencies or model failures.
- Added `/prescriptions` with a local image preview, per-request processing consent, OCR confidence and detected-line display, editable raw text, explicit user confirmation, separate consent to save, and confirmed-history list/delete controls.
- OCR response includes detected text, confidence, bounding boxes, low-confidence review flags, engine/version, and limitations. OCR alone persists nothing.
- Save endpoint accepts raw user-confirmed text and optionally the original image only after separate confirmation and save consent. Private files use generated names outside public assets; stored text is preserved as entered and is not interpreted as medication fields.
- Added private/no-store image viewing with content sandbox headers and delete cleanup; linked dashboard and health-record navigation to the feature.
- Documented optional model installation, routes, behavior, and limitations in the README.

### Prototype

- The installed model was exercised on a synthetic printed English label only. Handwriting, Hindi/Marathi, and real prescription recognition have not been evaluated. Confidence measures text recognition only, not medical correctness.
- The feature transcribes visible characters only. It does not identify or validate medicines, infer missing text, check doses, or suggest medication schedules. Users must compare all text with the original and consult a pharmacist or prescriber about unclear writing.
- Saved content is unauthenticated local data. Keep the service on loopback and use only synthetic, licensed, or properly de-identified information.

### Planned

- Milestones 6–9 in order: user-confirmed medicine reminders; doctor finder; confirmed Family SOS; localization, accessibility/security hardening, regression, and demo preparation.

### Blocked

- Clinical use remains blocked pending qualified clinician review, appropriate recognition and safety evaluation, security/privacy review, and any required ethics/legal assessment. Remote or multi-user use remains blocked pending authentication and authorization.

### Verification

- `python -m unittest discover -s tests -v`: passed, 54 tests. Prescription tests cover image validation, OCR output and confidence, local-processing consent, no persistence from OCR, explicit confirmation and save consent, exact text preservation, private original-image view, and deletion.
- `npm run lint` (frontend): passed with no errors; two initial Next.js `<img>` warnings were removed by using unoptimized `next/image` for local blob/private API images.
- `npm run build` (frontend): passed; `/`, `/_not-found`, `/health-records`, `/prescriptions`, and `/symptom-checker` prerendered.
- Actual full-stack browser flow used only a synthetic printed image: local OCR returned `SAMPLE LABEL 123` at one detected line; user-edited text was saved with both confirmation and save consent, the private image preview loaded, and the saved item and image were deleted. The API returned 200/201/204 as expected; no browser errors occurred.
- Responsive browser review at 390px showed no horizontal overflow (390px document width). No real prescription or personal health information was used.

## Milestone 6 — Medicine reminders

Status: Implemented and locally verified. Reminders are user-entered local schedules with limited browser-session delivery.

### Implemented

- Added a local SQLite schedule table and validated create/list/read/update/delete API routes. Requests require both confirmation of the user-entered schedule and consent to local storage.
- Schedule fields include a user-supplied medicine label, optional verbatim note, one to eight unique 24-hour times, start/end dates, an IANA time zone, and an enabled/paused state. The API validates times, date ordering, time-zone names, field bounds, and rejects unexpected/inferred fields.
- Added `/reminders` with create, edit, pause, delete, schedule display, explicit confirmation and save consent, and browser notification permission controls.
- In-page delivery checks due schedule times while the page remains open, using the schedule time zone. Duplicate occurrences are suppressed with a bounded local browser storage key. Optional browser notification text is generic to reduce lock-screen disclosure.
- Added a reminder link to dashboard and feature navigation. CORS now permits the `PUT` method required for browser schedule edits.

### Prototype

- Schedules are not derived from prescription text; no medicine, strength, dose, frequency, or instruction is interpreted or recommended. Users must enter and confirm a schedule they already received from a prescriber or pharmacist.
- In-page reminders and browser notifications run only while the page is open; browser notifications also require permission. Delivery can be delayed or missed if the page/browser/device is closed, suspended, offline, or restricted. No service worker, server delivery, SMS, or email reminders are provided. Do not depend on this prototype for time-critical doses.
- Stored schedules are unauthenticated local health information. Keep the API on loopback and use synthetic, licensed, or properly de-identified data only.

### Planned

- Milestones 7–9 in order: doctor finder with manual search fallback and source timestamps; confirmed Family SOS; localization, accessibility/security hardening, regression, and demo preparation.

### Blocked

- Reliable background or time-critical delivery remains blocked pending a secure notification architecture and delivery testing. Remote or multi-user schedule storage remains blocked pending authentication and authorization. Clinical use remains blocked pending qualified review.

### Verification

- `python -m unittest discover -s tests -v`: passed, 59 tests. Reminder tests cover consent, time/time-zone/date validation, exact user values, read/update/pause/delete behavior, and a CORS preflight for browser `PUT`.
- `npm run lint` (frontend): passed with no errors.
- `npm run build` (frontend): passed; `/`, `/_not-found`, `/health-records`, `/prescriptions`, `/reminders`, and `/symptom-checker` prerendered.
- Full-stack browser run with a synthetic schedule: creation, due in-page reminder, pause via reconfirmed edit, and deletion passed. Browser permission was blocked in headless mode; the UI showed the blocked-permission fallback, so OS notification delivery was not tested. No JavaScript errors occurred.
- Responsive review at 390px showed a 390px document width (no horizontal overflow).

## Milestone 7 — Doctor and clinic finder

Status: Implemented as an optional Google Places integration with manual Maps fallback. The provider key is not configured in this workspace, so no live result was retrieved.

### Implemented

- Added an optional backend-only Google Places API (New) Text Search adapter, a provider-configuration status endpoint, and a consent-gated search endpoint. Provider keys are not returned to the client.
- Search accepts a short provider/specialty query plus a typed area, optionally paired with browser coordinates. It validates coordinate bounds, requires explicit external-sharing consent, bounds result count, and uses a specific field mask instead of requesting all fields.
- The page requests browser location only after a user action. Location remains in page state, and an independent consent checkbox is required before an API request sends the selected search and location to Google.
- Added a manual Google Maps search link whether or not the API key is configured, including typed-area fallback when geolocation is not allowed.
- Results include provider name, address, specialty, phone when returned, source name, checked-at time, Google Maps attribution, and a direct Maps link. No ratings, opening hours, appointments, credentials, or availability are inferred or displayed.
- Places result responses are marked `Cache-Control: no-store`; the implementation does not save or browser-cache provider data. Added [docs/DOCTOR_FINDER_PROVIDER.md](DOCTOR_FINDER_PROVIDER.md) with provider flow, field-mask/cost notes, and usage limits.
- Added `GOOGLE_MAPS_API_KEY` as an optional root backend environment setting. Dashboard and feature navigation link to `/doctors`.

### Prototype

- The phone field requested from Places is a billable higher-tier field; Google Cloud billing can apply when searches are enabled. No API key was configured and no live request or charge was made during this milestone.
- Automated provider tests use mock responses only. The returned `checked_at` value is the time MediSense received the provider response; it is not a statement about when a provider last updated a listing.
- The manual fallback opens Google Maps only after the user clicks it; the query and typed area or coordinates are included in that external URL.
- Listings are provider data, not endorsements. Users must call to verify contact details, availability, and suitability. Results do not establish licensure or clinical quality.

### Planned

- Milestones 8–9 in order: confirmed Family SOS; localization, accessibility/security hardening, regression, and demo preparation.

### Blocked

- Public or hosted use of the Places API is blocked until publicly accessible Terms of Use and Privacy Policy pages, Google Cloud key restrictions/billing review, and applicable provider terms are addressed. The local prototype has no public legal pages. Current Google Places policies require attribution and restrict caching; the implementation does not persist results. Clinical endorsement or suitability is not established.

### Verification

- `python -m unittest discover -s tests -v`: passed, 66 tests. Doctor-finder tests use synthetic mocked provider payloads to verify backend-only key handling, field mask, query/location shaping, timestamps, no-results handling, consent, configuration fallback, provider failure, no-store headers, and validation. No live Google request occurred.
- `npm run lint` (frontend): passed with no errors.
- `npm run build` (frontend): passed; `/`, `/_not-found`, `/doctors`, `/health-records`, `/prescriptions`, `/reminders`, and `/symptom-checker` prerendered.
- Browser verification with no provider key confirmed the manual-link URL, external-link protections, typed-location search wording, explicit location-button flow using synthetic browser coordinates, and no request to `/api/doctors/search`. The mobile document width is 390px at a 390px viewport; no overflow or JavaScript errors were observed.

## Milestone 8 — Family SOS

Status: Implemented and verified in default no-send demo mode. No real SMS was sent.

### Implemented

- Added local trusted-contact create/list/update/delete flows with explicit confirmation, local-save consent, E.164 number validation, duplicate prevention, and clear wording that trust and permission are not independently verified.
- Added exact recipient/message previews bound to a five-minute one-use token. A contact change/deletion invalidates a preview; every send/simulation requires explicit per-alert confirmation.
- Added optional location retrieval initiated by the user and a separate consent before including the coordinates in the preview/message. Symptoms and assessment content are never included.
- Default demo mode reports a simulation and sends nothing. Optional backend-only Twilio integration validates configuration and returns its actual API status; provider errors do not claim delivery. No live Twilio request was made.
- Added an emergency registry with India 112 and its Ministry of Home Affairs source. The page instructs users in immediate danger to contact emergency services directly.

### Prototype limits

- Contacts are stored in unauthenticated local SQLite. User confirmation does not establish number ownership or independently establish permission.
- Preview tokens are held in bounded process memory and expire after five minutes. There is no durable send ledger, authentication/ownership model, abuse control, or provider delivery callback. Do not expose this prototype to the public or use it for real emergencies.
- Real Twilio sending requires explicit backend configuration and may incur charges. A provider status does not prove receipt or response. Configuration is blank by default.

### Verification

- `python -m unittest discover -s tests -v`: passed, 73 tests. SOS coverage includes consent, contact CRUD/duplicate handling, exact preview, demo no-send behavior, per-alert confirmation, one-use tokens, optional-location consent, invalidation after deletion, India 112 source metadata, and mocked Twilio response. No live SMS was sent.
- Frontend lint and production build passed; `/family-sos` is included in static route output.
- Synthetic browser flow verified contact save, preview, confirmed simulation with no SMS, separately consented synthetic geolocation, deletion, and 390px no-overflow layout. No browser errors observed.

## Milestone 9 — Localization and hardening

Status: Implemented and verified for the master-plan scope, with explicit limits on translation breadth and security readiness.

### Implemented

- Added a session-level English/Hindi/Marathi selector. It updates shared navigation, home-page research disclaimer, and the HTML document language. English-only feature pages show a language fallback notice. Family SOS uses an English emergency instruction with an explicit Hindi/Marathi fallback notice because those safety translations have not been qualified-reviewer approved. English remains the default; most feature forms, reports, provider text, and detailed explanations remain English and are marked as such. This is not a complete localized product.
- Added required navigation destinations for Safety Alerts and Assessment Reports, fixed their anchors so they remain available before any assessment interaction, and added a Settings page for language selection and local-data limitations.
- Reviewed supported English/Hindi/Marathi symptom phrase cases through the regression suite. These are limited deterministic examples and do not establish translation quality or clinical safety.
- Checked all eight application routes at 390px and 1440px. Each had matching viewport/document width, and no browser page errors were observed.
- Ran axe WCAG 2.1 A/AA automated checks on all eight routes at both viewports. Initial contrast and accessible-name findings were corrected; the final scan returned no axe violations. This automated scan is not a substitute for assistive-technology testing.
- Reviewed CORS defaults (loopback web origins, no credentialed CORS), backend-only provider secrets, local/private file handling, consent boundaries, no-store responses, and provider configuration. A source scan found no live credential values; test fixtures include visibly synthetic credentials.
- Added [docs/DEMO_GUIDE.md](DEMO_GUIDE.md) with local startup, a safe synthetic-data walkthrough, and provider limits. Updated README scope and feature instructions.

### Security, privacy, and localization limits

- This project has no sign-in, authorization, per-user ownership, encrypted database, or production deployment controls. SQLite health records, reminders, OCR text, and SOS contacts are local unauthenticated information. Bind the API to loopback and use synthetic, licensed, or properly de-identified data only.
- Do not configure external providers for real health data. Google Places public use remains blocked pending provider/legal requirements; optional OpenAI and Twilio use needs separate privacy, security, billing, and operational review.
- Hindi and Marathi wording is a prototype translation and has not received qualified clinical translation or cultural review. Most feature UI is English-only. Do not use translated safety wording for clinical decisions.
- The automated accessibility run checked axe's WCAG 2.1 A/AA rules and responsive widths; no screen-reader, real-device, browser-zoom, or formal conformance audit was performed.

### Final regression verification

- `python -m unittest discover -s tests -v`: passed, 73 tests across health, symptom extraction (including Hindi/Marathi phrase examples), safety positives/negatives/unknown/conflicting/multiple alerts, persistence, provider mocks, records, OCR, reminders, doctor finder, and Family SOS.
- `npm run lint` (frontend): passed.
- `npm run build` (frontend): passed; routes `/`, `/doctors`, `/family-sos`, `/health-records`, `/prescriptions`, `/reminders`, `/settings`, and `/symptom-checker` built.
- Axe scans on all eight routes at 390px and 1440px: zero violations. All routes had zero horizontal overflow and no page errors. Locale selection, explicit English emergency fallback in Hindi/Marathi modes, and `html lang` behavior were browser-checked.
- Provider tests use mocks; no real AI request, Google Places lookup, Twilio SMS, or real personal health data was used.

## Overall status

All nine milestones have implementation work and local verification. This does not mean the application is clinically validated, production-secure, or ready for public/multi-user use. Keep it local and synthetic-data-only until the blocked clinical, authentication, privacy, accessibility, provider, and legal work is completed.

## Vercel multi-service preparation

- Added root `vercel.json` with a FastAPI backend service (`backend/`, `app.main:app`) and Next.js frontend service (`frontend/`). `/api/(.*)` routes to the backend before the catch-all frontend route, preserving the API's existing `/api` route prefix.
- The browser API client uses the same-origin `/api` paths on hosted domains and retains the local `127.0.0.1:8000` development fallback. Direct uploaded-file links use the same API base.
- No service bindings are configured: frontend API calls originate in the user's browser and use the public `/api` rewrite; the backend does not call the frontend or another service.
- This is configuration preparation, not a deployment. Both services are public through the rewrites. The backend still uses unauthenticated SQLite and filesystem storage, which are not durable Vercel storage. Authentication/authorization and persistent data/file storage remain prerequisites before exposing real user data or using this as a public multi-user application.
- Vercel dashboard setup, service deployment, and hosted runtime verification have not been performed. Vercel Services are currently documented as beta; configure the project framework as Services before deploying.

## Presentation dashboard update

- Replaced the simple landing page with a responsive workspace dashboard inspired by the supplied dark-sidebar product dashboard reference, using a MediSense violet, teal, and light-surface palette.
- Added separate dashboard links for the symptom checker, safety alerts, assessment reports, doctor finder, prescription reader, reminders, health records, Family SOS, optional AI explanation, and settings. Availability is labeled per feature.
- Added real backend health status and counts loaded from existing API list routes; unavailable services display an error state rather than fabricated counts.
- Added first-visit display-name setup and profile editing. The profile is stored in this browser's local storage only; it is not authentication or a user account and does not protect the backend's saved data.
- Verification: local backend started on `127.0.0.1:8000`; `GET /api/health` returned healthy and the dashboard rendered backend status and counts. The deployed API was also checked: `/api/health` and `POST /api/symptoms/extract` returned HTTP 200 at verification time.
- Verification: backend test suite passed (73 tests); frontend lint and production build passed. Browser review confirmed the profile save flow and no horizontal overflow at 390px viewport width.
- Deployment is not confirmed by these local checks. Continue to use synthetic data only; the unauthenticated SQLite/filesystem backend remains unsuitable for real personal health data or public multi-user operation.

### Vercel runtime storage correction

- Production browser verification found `GET /api/health` returned HTTP 200 while the dashboard's database-backed APIs returned HTTP 500. The cause was the SQLite default path under the read-only deployed project directory.
- The backend now selects `/tmp/medisense.sqlite3` on Vercel even when the deployment contains a relative local `MEDISENSE_DB_PATH`; an absolute custom path still takes precedence. Uploaded-file storage defaults beside that database, under `/tmp/health-records`; relative local upload paths are ignored on Vercel.
- `/tmp` allows prototype routes to run but is ephemeral and may differ across function instances. This does not provide durable or per-user storage. Use synthetic presentation data only; this is not production-safe for health information.
- Added unit coverage for the Vercel path and explicit override. Re-deploy and verify all API routes after this correction before considering the backend restored.
