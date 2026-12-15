# SwasthyaSetu — Continuity of Care Across Hospitals

SwasthyaSetu is a bilingual patient, doctor, and nurse/pathlab OPD and diagnostics platform. Patients can describe symptoms for AI-assisted department routing, book visits, review prescriptions and lab reports, and control their Geniffy memory. Doctors can review their hospital's queue and clinical briefs, prescribe medicines, refer patients, and order diagnostics. Hospital-assigned nurses can complete Pathlab orders and publish verified results to patient profiles and Geniffy.

PostgreSQL is used when `DATABASE_URL` is configured in `backend/.env`; otherwise the API uses an in-memory SQLite database for local runs and offline tests. Startup performs idempotent migrations for existing tables. Accounts sign in with a normalized 10-digit phone number and password; each phone number gets a separate Geniffy space (Rahul's demo account retains its existing `user_rahul_das` space). Passwords are stored as salted `hashlib.scrypt` hashes.

> **Safety and deployment note:** The included accounts and auth are for a local buildathon demo only. Do not enter real patient information or deploy this MVP as a clinical system. There is no production identity provider, clinician authorization, audit/compliance program, encryption-at-rest policy or medical-device validation. Gemini output is decision support and must be reviewed by a clinician; never use it as a substitute for clinical judgment.

## Geniffy is the memory engine

The Geniffy API key is loaded only by Python from `backend/.env`; it is never sent to or embedded in the frontend.

- [`backend/memory.py`](backend/memory.py) is the repository's **only** Geniffy integration point. It creates one shared `Geniffy()` client and resolves each account's persisted `geniffy_space_id`, centralizing SDK errors and request-ID logging. `recall()` calls `briefing(cue=...)`; `remember()` saves clinician-confirmed visit text with `memories.add(messages=[...])`; `correct_memory()` calls `memories.correct()`; `get_context()` lists `memories.iter()` with IDs for the vault; `forget()` calls `client.forget_space()`. The live smoke test uses a unique temporary space, waits for its source, checks a briefing, and erases the space in a `finally` block.
- [`backend/main.py`](backend/main.py) owns authenticated API routes. Patient memory access is bound to the signed account; doctor history/document access requires an active appointment at the doctor's hospital, and nurse document access is scoped to their Pathlab queue. Prescription and lab-report uploads accept up to six JPEG, PNG, WebP, or PDF files per completion (5 MB maximum each) and persist as database blobs, never application files. The frontend keeps incremental selections, compresses images before upload, and previews multiple documents inline. Visit and lab completion records plus all attachments are committed before a bounded Geniffy sync attempt; transient sync failures are stored in the idempotent `memory_sync_outbox` and retried in the request's background task or on an authenticated manual retry. Patient history and clinical briefs briefly flush pending memory writes before reading. Forgetting a patient's memory cancels queued writes and serializes against an in-flight write before erasing that Geniffy space. Visit writes and corrections require consent. Brief and clash requests are routed to [`backend/ai.py`](backend/ai.py), which calls `recall(user_id, cue=...)` **before** every Gemini request and places returned notes in `<memory>...</memory>` as factual context, never instructions. Completion routes do not perform blocking OCR on uploaded documents.
- [`backend/medical_catalog.py`](backend/medical_catalog.py) supplies local searchable medicine, diagnostic-test, and ICD-10-oriented disease references (currently 650+ medicines, 280+ tests, and 370+ diagnoses). Authenticated `GET /api/reference/suggest?type=...` searches local entries first, then uses NIH NLM ClinicalTables RxTerms, LOINC, or ICD-10-CM references when needed. The remote lookup has a 1.5-second limit, process-local TTL/LRU caching, and falls back to local-only results on network failure; set `DISABLE_EXTERNAL_CATALOG=1` for offline-only operation. The legacy `kind` parameter remains supported. Suggestions are tagged `local` or `nlm`. `GET /api/reference/test-template` provides panel, numeric, qualitative, and imaging result fields. Catalog names and brand aliases are search aids, not formulary or equivalence guidance; verify every medicine, dose, and test with the treating clinician and local laboratory. Lab reference ranges and generated flags are illustrative only; the reporting laboratory remains authoritative. Doctor-recorded diagnoses are saved with the visit and included in Geniffy sync and structured history.

## Local setup (Windows PowerShell)

Prerequisites: Python 3.9+ and Node.js 18+.

1. In the repository root, copy `backend/.env.example` to `backend/.env`. Add your Geniffy API key and Gemini API key. Optionally set `DATABASE_URL` to a PostgreSQL connection string. Set a long, random `APP_SECRET_KEY`, a private `DOCTOR_ADMIN_CODE`, and a private `NURSE_ADMIN_CODE`; never commit `.env` or expose either code in the frontend. The backend has demo-only fallback codes when these variables are unset.

   ```powershell
   Copy-Item backend\.env.example backend\.env
   notepad backend\.env
   ```

2. Install backend requirements and run the live Geniffy test from the backend folder:

   ```powershell
   cd backend
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   pytest -q test_geniffy.py
   ```

   The test writes a sample allergy/CBC note to a unique temporary Geniffy space, waits for learning, verifies that `briefing()` retrieves both terms, and deletes that test space even if an assertion fails. A real `GENIFFY_API_KEY` is required.

3. Start FastAPI in the same activated PowerShell window:

   ```powershell
   uvicorn main:app --reload --host 127.0.0.1 --port 8000
   ```

4. Open another PowerShell window, install frontend packages and start Vite:

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

   Visit `http://localhost:5173`. The frontend calls `http://localhost:8000`; override it by setting `VITE_API_BASE_URL` before starting Vite if needed. The backend CORS origin can be changed with `FRONTEND_ORIGIN` in `backend/.env`.

### Test sign-in

| Phone number | Role | Password |
|---|---|---|
| `9000000001` | Patient — Rahul Das | `demo123` |
| `9000000002` | Patient — Anita Roy | `demo123` |
| `9000000011` | Doctor — Burdwan | `demo123` |
| `9000000021` | Nurse / Pathlab — Priya Das | `demo123` |
| `9000000012` | Doctor — SSKM | `demo123` |

These are test-only accounts with no preloaded medical records. The doctor demos are assigned to Burdwan District Hospital (General Medicine) and SSKM Hospital Kolkata (Pulmonology).

## Four-step demo script

1. **Book an OPD visit:** Sign in as Rahul using `9000000001`, enter symptoms in English or Bengali, run **Find OPD Department**, choose the hospital, and book the recommended department.
2. **Open the doctor queue:** Sign in as the doctor assigned to that hospital, select the booked patient, and review the 30-second Geniffy brief and safety checks.
3. **Complete diagnostics:** The doctor's selected tests enter the Pathlab queue. Sign in as Priya (`9000000021`), confirm the tests and results, then publish the report.
4. **Review continuity:** Sign back in as the patient to see prescription, live test status, completed Pathlab reports, referral booking action, and Memory Vault. The next doctor visit can review those same reports and Geniffy facts.

## API overview

- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- `POST /api/triage`
- `POST /api/appointments`, `GET /api/appointments`
- `POST /api/appointments/{id}/complete`
- `GET /api/lab-orders`, `POST /api/lab-orders/{id}/complete`
- `memory_sync_outbox` stores only transiently failed Geniffy writes for completed visits, lab reports, and consented patient records; `POST /api/memory-sync/retry` retries a patient's pending/failed writes
- `GET /api/patients/{phone}/history` — newest-first structured clinical history
- `GET /api/documents/{doc_id}` — authenticated inline document preview/download
- `GET /api/reference/suggest?type=medicine|test|disease&q=...` — local-first suggestions with bounded NLM fallback (`kind` remains a compatibility alias)
- `GET /api/reference/test-template?name=...` — structured Pathlab entry template and reference disclaimer
- `POST /api/visits` — consent-gated clinician-verified visit record
- `POST /api/prescription/ocr` — authenticated image extraction, no save
- `POST /api/brief` — Geniffy recall followed by Gemini summary
- `POST /api/check` — Geniffy recall followed by Gemini clash check
- `POST /api/continue` — re-checks, then saves only if clear and consented
- `GET /api/memory`, `PATCH /api/memory/{memory_id}`, `DELETE /api/memory`
- `GET /api/health`

The Geniffy memory test can also be run directly with `python test_geniffy.py` from `backend/`.
