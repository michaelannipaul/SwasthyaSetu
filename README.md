# SwasthyaSetu — Continuity of Care Across Hospitals

SwasthyaSetu is a consent-first clinical handoff for patients who move between hospitals. A patient can carry clinician-verified diagnoses, medicines, allergies and lab history into the next OPD visit, instead of relying on paper prescriptions or memory. A private Geniffy space is the only persistent clinical history store; each signed-in test patient gets a separate `user_<user_id>` space.

The MVP includes a two-account demo sign-in, explicit consent before writes, a structured visit form, optional Gemini prescription-image extraction, a 30-second doctor brief, a prescription/recent-test clash check, a reviewable memory vault, corrections, and permanent "Forget Me". English and বাংলা are supported.

> **Safety and deployment note:** The included accounts and auth are for a local buildathon demo only. Do not enter real patient information or deploy this MVP as a clinical system. There is no production identity provider, clinician authorization, audit/compliance program, encryption-at-rest policy or medical-device validation. Gemini output is decision support and must be reviewed by a clinician; never use it as a substitute for clinical judgment.

## Geniffy is the memory engine

The Geniffy API key is loaded only by Python from `backend/.env`; it is never sent to or embedded in the frontend.

- [`backend/memory.py`](backend/memory.py) is the repository's **only** Geniffy integration point. It creates one shared `Geniffy()` client, maps each verified user to `client.space(f"user_{user_id}")`, and centralizes SDK errors and request-ID logging. `recall()` calls `briefing(cue=...)`; `remember()` saves clinician-confirmed visit text with `memories.add(messages=[...])`; `correct_memory()` calls `memories.correct()`; `get_context()` lists `memories.iter()` with IDs for the vault; `forget()` calls `client.forget_space()`. The live smoke test uses a unique temporary space, waits for its source, checks a briefing, and erases the space in a `finally` block.
- [`backend/main.py`](backend/main.py) owns authenticated API routes. It never accepts a patient ID from a request body or query string: the patient identity comes from a signed, verified bearer token. Visit writes and corrections require explicit consent. Brief and clash requests are routed to [`backend/ai.py`](backend/ai.py), which calls `recall(user_id, cue=...)` **before** every Gemini request and places returned notes in `<memory>...</memory>` as factual context, never instructions. OCR output is only prefilled for clinician review; it is not saved until the clinician submits the consent-gated visit form.

## Local setup (Windows PowerShell)

Prerequisites: Python 3.9+ and Node.js 18+.

1. In the repository root, copy `backend/.env.example` to `backend/.env`. Add your Geniffy API key and Gemini API key. Set a long, random `APP_SECRET_KEY`; do not commit `.env`.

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

| Username | Password |
|---|---|
| `rahul_das` | `demo123` |
| `anita_roy` | `demo123` |

These are test-only accounts with no preloaded medical records. Select either account and enter the demo notes during the walkthrough.

## Four-step demo script

1. **Save at Burdwan:** Sign in as `rahul_das`. Keep **Burdwan District Hospital** selected. In **Record visit**, enter a clinician-verified diagnosis, `Penicillin` in known allergies, an appropriate test such as `CBC`, its date and an optional result; add a medicine if desired. Check the explicit Geniffy consent box and click **Save to patient memory**.
2. **Switch to SSKM:** Change the top **Current hospital** selector to **SSKM Hospital Kolkata**. The patient identity remains the signed-in token's identity and the underlying memory space stays the same.
3. **Retrieve 30s Brief:** Open **Doctor brief**, enter a reason such as `Fever and throat infection`, and click **Load 30-second brief**. Show the red allergy banner, medication/test history and two-sentence summary sourced from the recalled Geniffy notes.
4. **Flag Clashing Prescription:** Set the proposal type to **Medicine**, enter `Amoxicillin 500mg`, and click **Check & prescribe**. Review the red allergy warning. Edit the proposal or choose a non-conflicting demo item and re-check; only a clear result plus explicit consent enables saving the reviewed action to the same patient memory.

## API overview

- `POST /api/auth/login`, `GET /api/auth/me`
- `POST /api/visits` — consent-gated clinician-verified visit record
- `POST /api/prescription/ocr` — authenticated image extraction, no save
- `POST /api/brief` — Geniffy recall followed by Gemini summary
- `POST /api/check` — Geniffy recall followed by Gemini clash check
- `POST /api/continue` — re-checks, then saves only if clear and consented
- `GET /api/memory`, `PATCH /api/memory/{memory_id}`, `DELETE /api/memory`
- `GET /api/health`

The Geniffy memory test can also be run directly with `python test_geniffy.py` from `backend/`.
