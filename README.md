# SwasthyaSetu — Continuity of Care Across Hospitals

SwasthyaSetu is a bilingual patient-and-doctor OPD booking and continuity platform. Patients can describe symptoms for AI-assisted department routing, book at a supported hospital, review their bookings, and control their Geniffy memory. Doctors can review their hospital's queue, open a 30-second Geniffy clinical brief, and add visit notes, medicines, allergies, or report details to the patient's history.

PostgreSQL is used when `DATABASE_URL` is configured in `backend/.env`; otherwise the API uses an in-memory SQLite database for local runs and offline tests. Startup performs idempotent migrations for existing tables. Accounts sign in with a normalized 10-digit phone number and password; each phone number gets a separate Geniffy space (Rahul's demo account retains its existing `user_rahul_das` space). Passwords are stored as salted `hashlib.scrypt` hashes.

> **Safety and deployment note:** The included accounts and auth are for a local buildathon demo only. Do not enter real patient information or deploy this MVP as a clinical system. There is no production identity provider, clinician authorization, audit/compliance program, encryption-at-rest policy or medical-device validation. Gemini output is decision support and must be reviewed by a clinician; never use it as a substitute for clinical judgment.

## Geniffy is the memory engine

The Geniffy API key is loaded only by Python from `backend/.env`; it is never sent to or embedded in the frontend.

- [`backend/memory.py`](backend/memory.py) is the repository's **only** Geniffy integration point. It creates one shared `Geniffy()` client and resolves each account's persisted `geniffy_space_id`, centralizing SDK errors and request-ID logging. `recall()` calls `briefing(cue=...)`; `remember()` saves clinician-confirmed visit text with `memories.add(messages=[...])`; `correct_memory()` calls `memories.correct()`; `get_context()` lists `memories.iter()` with IDs for the vault; `forget()` calls `client.forget_space()`. The live smoke test uses a unique temporary space, waits for its source, checks a briefing, and erases the space in a `finally` block.
- [`backend/main.py`](backend/main.py) owns authenticated API routes. It never accepts a patient ID from a request body or query string: the patient identity comes from a signed, verified bearer token. Visit writes and corrections require explicit consent. Brief and clash requests are routed to [`backend/ai.py`](backend/ai.py), which calls `recall(user_id, cue=...)` **before** every Gemini request and places returned notes in `<memory>...</memory>` as factual context, never instructions. OCR output is only prefilled for clinician review; it is not saved until the clinician submits the consent-gated visit form.

## Local setup (Windows PowerShell)

Prerequisites: Python 3.9+ and Node.js 18+.

1. In the repository root, copy `backend/.env.example` to `backend/.env`. Add your Geniffy API key and Gemini API key. Optionally set `DATABASE_URL` to a PostgreSQL connection string. Set a long, random `APP_SECRET_KEY` and a private `DOCTOR_ADMIN_CODE` for doctor self-registration; never commit `.env` or expose this code in the frontend. The backend has a demo-only fallback code when `DOCTOR_ADMIN_CODE` is unset.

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
|---|---|---|---|
| `9000000001` | Patient — Rahul Das | `demo123` |
| `9000000002` | Patient — Anita Roy | `demo123` |
| `9000000011` | Doctor — Burdwan | `demo123` |
| `9000000012` | Doctor — SSKM | `demo123` |

These are test-only accounts with no preloaded medical records. The doctor demos are assigned to Burdwan District Hospital (General Medicine) and SSKM Hospital Kolkata (Pulmonology).

## Four-step demo script

1. **Book an OPD visit:** Sign in as Rahul using `9000000001`, enter symptoms in English or Bengali, run **Find OPD Department**, choose the hospital, and book the recommended department.
2. **Open the doctor queue:** Sign in as the doctor assigned to that hospital, select the booked patient, and review the 30-second Geniffy brief and safety checks.
3. **Continue care:** Enter visit notes, medicines, allergies, diagnostic tests, and referral details, or upload a report; confirm patient consent to save the facts to their Geniffy history and complete the visit.
4. **Review patient continuity:** Sign back in as the patient to see the completed appointment, prescription, test checklist, referral booking action, and Memory Vault. Patients can refresh or permanently forget their Geniffy history.

## API overview

- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- `POST /api/triage`
- `POST /api/appointments`, `GET /api/appointments`
- `POST /api/appointments/{id}/complete`
- `POST /api/visits` — consent-gated clinician-verified visit record
- `POST /api/prescription/ocr` — authenticated image extraction, no save
- `POST /api/brief` — Geniffy recall followed by Gemini summary
- `POST /api/check` — Geniffy recall followed by Gemini clash check
- `POST /api/continue` — re-checks, then saves only if clear and consented
- `GET /api/memory`, `PATCH /api/memory/{memory_id}`, `DELETE /api/memory`
- `GET /api/health`

The Geniffy memory test can also be run directly with `python test_geniffy.py` from `backend/`.
