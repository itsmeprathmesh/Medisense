# MediSense AI demo guide

## Purpose and boundaries

This is a local research prototype, not a medical device, clinical triage service, or emergency dispatch system. Use synthetic information only. Do not enter real patient details, use the app for care decisions, or expose the unauthenticated backend to a network. Each feature page contains additional limits; this guide does not replace them.

## Start locally

1. Copy `.env.example` to `.env` in the repository root. Keep provider credentials blank for the default demo.
2. In one terminal from `backend/`, activate the project environment, install `requirements-dev.txt` if needed, and run `python -m app`.
3. In another terminal from `frontend/`, run `npm install` if needed, then `npm run dev`.
4. Open `http://localhost:3000`. The backend health check is `http://127.0.0.1:8000/api/health`.

## Suggested walkthrough

1. Open the overview. Use the language selector or Settings page to view shared navigation and the home disclaimer in English, Hindi, or Marathi. Language selection lasts for the current app session; English-only feature pages display a local-language fallback note. In Family SOS, unreviewed Hindi/Marathi emergency guidance falls back to an explicitly labeled English instruction.
2. Open Symptom checker and enter an invented, non-personal example. Show that the app preserves original wording, asks configured follow-up questions, treats unknown answers as unresolved, and requires separate consent before local saving. Do not present the example rules as clinical guidance.
3. Open Health records to show consent, report/document search, and deletion. Open Prescription reader to show consent, correction, and deletion using a generated placeholder file only. OCR availability depends on optional local packages; do not represent text extraction as medicine identification.
4. Open Medicine reminders and use an invented schedule. Explain that in-page reminders work only while the page remains open and should not be relied on for time-critical doses.
5. Open Find doctors. With no API key, demonstrate the clearly labeled manual Google Maps fallback. Do not imply the app has verified provider availability or suitability.
6. Open Family SOS. Show the India emergency number panel and explain that a person in immediate danger should contact emergency services directly. Add a synthetic trusted contact, review the exact preview, and use the default demo mode. The demo mode sends no SMS. Never enable real Twilio sending during a public or recorded demo.

## Optional integrations

- The AI provider, Google Places, and Twilio are disabled unless backend environment variables are configured. Provider calls can disclose data or incur charges. Keep these integrations disabled for demonstrations and never use real health information.
- A successful Twilio API response is a provider status, not proof that a person received or acted on an SMS. This prototype has no authenticated users, ownership model, delivery callback, abuse controls, or retry-safe durable send ledger.
- Google Places listings are third-party data. Hosted use requires the provider-policy, billing, key restriction, terms, and privacy work documented in `DOCTOR_FINDER_PROVIDER.md`.

## Verification commands

From `frontend/`: `npm run lint` and `npm run build`.

From `backend/`: `python -m unittest discover -s tests -v`.
