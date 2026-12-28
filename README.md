<p align="center">
  <img src="https://www.buildathon.studio1hq.com/brand-kit/readme-banner.jpg" alt="Buildathon 2026 by Studio1" width="100%" />
</p>

<h1 align="center">
  <img src="frontend/public/swasthyasetu-logo.png" alt="SwasthyaSetu Logo" width="42" height="42" align="absmiddle" />
  &nbsp;SwasthyaSetu
</h1>

<p align="center">Bilingual (English / বাংলা) OPD booking and patient-controlled clinical continuity across West Bengal government hospitals — so the next hospital never starts from zero.</p>

<p align="center">
  <strong>🏆 2nd Prize · Track Winner — Best Impact</strong> · Studio1 Buildathon 2026 Grand Finale
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Buildathon-2026-2f8cff?style=flat-square" alt="Buildathon 2026" />
  <img src="https://img.shields.io/badge/Award-2nd%20Prize%20%C2%B7%20Best%20Impact-F59E0B?style=flat-square" alt="2nd Prize Best Impact" />
  <img src="https://img.shields.io/badge/Track-Healthcare-f26a1b?style=flat-square" alt="Healthcare Track" />
  <img src="https://img.shields.io/badge/Memory-Geniffy-17b26a?style=flat-square" alt="Built with Geniffy" />
  <img src="https://img.shields.io/badge/Privacy-Zero--PII%20%2B%20Consent%20Gate-087E83?style=flat-square" alt="Zero-PII and Consent Gate" />
  <img src="https://img.shields.io/badge/License-MIT-blue?style=flat-square" alt="MIT License" />
</p>

<p align="center">
  <a href="#demo">Demo</a> ·
  <a href="#the-problem">Problem</a> ·
  <a href="#how-geniffy-is-used">Geniffy</a> ·
  <a href="#privacy--security-architecture">Privacy</a> ·
  <a href="#run-it-locally">Run it</a> ·
  <a href="#team">Team</a>
</p>

---

## Demo

| | |
| --- | --- |
| Video (3 minutes) | https://youtu.be/tc3t4XnJOx0 |
| Live app | https://swasthya-setu-eta.vercel.app |
| Code repository | https://github.com/michaelannipaul/SwasthyaSetu |
| Track / Statement | Healthcare · [Buildathon 2026 Problem Statements](https://www.buildathon.studio1hq.com/problem-statements) |
| Demo password | `demo123` (use the quick-login cards or `☰ Doctors & Pathlabs` drawer on Sign In) |

## The problem

In public healthcare networks, patients frequently travel from district hospitals (e.g., **Burdwan District Hospital**) to tertiary referral centers (e.g., **SSKM Hospital Kolkata**, **NRS Medical College**, **Medical College Kolkata**). When they reach the next OPD, prior prescriptions are lost, drug allergies aren't flagged, duplicate lab tests get ordered, and specialists spend precious consultation time reconstructing history from scratch. Meanwhile, healthcare data is deeply sensitive — doctors should never access past records without patient consent, and third-party memory stores must never hold login credentials or raw PII.

## What we built

**SwasthyaSetu** is a bilingual (`English` / `বাংলা`) platform connecting **Patients**, **Doctors**, and **Pathlab Nurses** across **4 government hospitals, 57 doctors, 13 departments, and 4 Pathlabs**:

- **Voice & AI Symptom Triage + Slot Choice:** Patients describe symptoms via text or 🎙️ **Bengali/English voice-to-text** (Gemini multimodal). The app recommends a department and lets patients choose the exact **Hospital**, **Doctor**, and **OPD Shift Timings** (`Mon/Wed/Fri` vs. `Tue/Thu/Sat`), plus link an optional **14-digit ABHA Health ID**.
- **Specialist Consultation & 30-Second Brief:** Doctors get **department-isolated queues**, a **30-second specialty-lens clinical brief** powered by Geniffy + Gemini, config-driven **Specialist Examination panels** (including a **live CURB-65 Pneumonia Severity Score 0–5** in Pulmonary Medicine), department-boosted autocomplete (`1,320+` local medicines/tests/ICD-10 codes + NIH NLM fallback), and allergy/duplicate-test clash checks.
- **One-Time Cascading Referrals, Pathlab & Printable Templates:** Doctors refer via `Hospital → Department → Specialist` (strictly **one-time booking** enforced by a DB unique index + HTTP `409`). Pathlab nurses upload structured auto-flagged reports with up to 6 image/PDF attachments (plus softcopy notes for physical X-ray plates). Patients and clinicians get **single-page A4 self-printable Government OPD Prescriptions (`RX-*`) & Pathlab Reports (`LAB-*`)**.

## How Geniffy is used

| Step | What happens | Code |
| --- | --- | --- |
| **Save** | After a doctor completes a visit (with explicit consent) or a Pathlab nurse publishes a report, `remember()` strips PII via `scrub_pii_for_memory()` and writes verified clinical continuity notes into the patient's isolated Geniffy space. Transient failures queue in `memory_sync_outbox` for automatic/manual retry. | [backend/memory.py](backend/memory.py) · [backend/main.py](backend/main.py) |
| **Return** | The patient returns for a follow-up visit or books a referred OPD at another hospital (e.g., Burdwan District Hospital → SSKM Hospital Kolkata Pulmonary Medicine). | [frontend/src/App.jsx](frontend/src/App.jsx) · [backend/main.py](backend/main.py) |
| **Retrieve** | When visit consent is granted, `recall()` calls `space_for(user_id).briefing(cue=...)` for the 30-second specialty-lens brief and allergy/duplicate-test clash checks; `get_context()` powers the structured **History & memory** view. | [backend/memory.py](backend/memory.py) · [backend/ai.py](backend/ai.py) |
| **Continue** | The receiving specialist instantly sees prioritized allergies, recent lab results, prior antibiotics, and saved specialist exam findings (e.g., `SpO2`, `CURB-65`), avoiding repeat tests and unsafe prescriptions. | [backend/ai.py](backend/ai.py) · [backend/main.py](backend/main.py) |

- **Spaces:** Strictly one isolated Geniffy space per patient (`user_<id>`).
- **Data:** Synthetic demo data only (`WBMC-DEMO-*` IDs). Login credentials (`phone`, `password_hash`, `abha_id`) **never leave PostgreSQL/SQLite**. Patients can inspect, edit, or **Forget All Memory** (`forget()`) at any time.

## Privacy & security architecture

- **Zero-PII Geniffy Scrubber (`backend/memory.py`):** Redacts 14-digit ABHA IDs (`[REDACTED-ABHA]`), Indian phone numbers (`[REDACTED-PHONE]`), and emails (`[REDACTED-EMAIL]`) before sending clinical notes to Geniffy in `remember()` and `correct_memory()`.
- **Patient-Controlled Read Consent Gate (`backend/db.py`, `backend/main.py`):** Per-appointment `history_access_consent` flag controlled exclusively by the patient via `PATCH /api/appointments/{id}/consent` (**Lock records / Allow access**). Revoking consent immediately blocks doctor calls to `POST /api/brief` and `GET /api/patients/{phone}/history` with **HTTP `403`**.
- **Append-Only Clinical Access Audit Log (`clinical_audit_logs`):** Records every `consent_revoked`, `consent_granted`, `brief_view`, and `history_view` event with `ALLOWED` / `BLOCKED` status. Viewable exclusively by the patient via `GET /api/audit-logs` (doctors receive `403`).
- **Strict Hospital & Department Isolation:** Doctors and Pathlab nurses cannot query or mutate records belonging to another hospital (`403` on cross-hospital or `hospital=all` queries).

## Impact

- **Zero restarted histories on referral:** A receiving tertiary-hospital specialist reads a **30-second specialty-lens brief** instead of spending 5–10 minutes deciphering paper prescriptions.
- **Zero duplicate referral bookings:** Database-enforced `referred_from_appointment_id` unique constraint locks every referral OPD to strictly **one booking** (`409` on duplicates).
- **Full patient transparency & consent:** Patients control record sharing **per visit** and see every `ALLOWED` and `BLOCKED` clinician read in an immutable audit log.
- **Self-printable A4 records:** Patients can print official-format OPD prescriptions and Pathlab reports directly from their phone or computer without queueing again for hard copies.

## How it works

```mermaid
flowchart LR
    subgraph Client["Frontend (React 18 + Vite 6 + Tailwind v4)"]
        UI["Patient · Doctor · Pathlab Portals<br/>EN / বাংলা · A4 Print Templates"]
        Exam["Specialist Exam Config<br/>(Live CURB-65 & Dept Panels)"]
    end

    subgraph API["Backend (FastAPI + Python)"]
        Auth["Scrypt Auth + HMAC Bearer<br/>Hospital & Consent Gate (403)"]
        Scrub["Zero-PII Scrubber<br/>(ABHA / Phone / Email)"]
        Outbox["memory_sync_outbox<br/>Idempotent Retry Queue"]
        Catalog["Medical Catalog<br/>(1,320+ Local + NIH NLM Fallback)"]
    end

    subgraph Data["Persistence & Intelligence"]
        DB[("Neon PostgreSQL<br/>(Auth · Consent · Audit Logs)")]
        Geniffy["Geniffy Memory Engine<br/>(Per-Patient Zero-PII Spaces)"]
        Gemini["Google Gemini<br/>(Triage · Voice · Specialty Briefs)"]
    end

    UI <--> Auth
    Exam --> Auth
    Auth --> DB
    Auth --> Catalog
    Auth --> Scrub
    Scrub --> Outbox
    Outbox --> Geniffy
    Auth <--> Geniffy
    Auth <--> Gemini
```

1. **Frontend** renders role-scoped portals for Patients, Doctors, and Pathlab Nurses with bilingual `EN / বাংলা` support, a corner `☰ Doctors & Pathlabs` switcher, live `CURB-65` exam panels, consent controls, audit log view, and single-page A4 print sheets.
2. **Backend** enforces `scrypt` phone auth, HMAC bearer tokens, strict hospital/department scoping, per-visit patient consent gates, append-only audit logging, one-time referral locks, and medical catalog autocomplete.
3. **Gemini** powers bilingual symptom triage, multimodal Bengali/English voice-to-text transcription, clash safety checks, and specialty-lens 30-second clinical briefs.
4. **Geniffy** (`backend/memory.py`) acts as the isolated, zero-PII clinical continuity memory layer with an idempotent DB-backed outbox retry queue.

## Project structure

```text
.
├── README.md                    # this file
├── .gitignore                   # excludes .env and local artifacts
├── backend/
│   ├── .env.example             # required keys (no secret values)
│   ├── memory.py                # the ONLY module that talks to Geniffy (+ Zero-PII scrubber)
│   ├── main.py                  # FastAPI routes, consent gate, audit logs, outbox sync
│   ├── db.py                    # Neon PostgreSQL + SQLite schema & idempotent migrations
│   ├── ai.py                    # Gemini triage, voice transcription, specialty briefs
│   ├── auth.py                  # Scrypt password hashing & HMAC bearer tokens
│   ├── seed_doctors.py          # Idempotent seed for 4 hospitals, 57 doctors, 4 Pathlabs
│   ├── medical_catalog.py       # 1,320+ local catalog + NIH NLM ClinicalTables fallback
│   └── test_*.py                # 55 automated backend tests (pytest)
└── frontend/
    └── src/
        ├── App.jsx              # Patient, Doctor & Pathlab portals, consent & audit UI
        ├── config/              # Config-driven specialist exams & live CURB-65 calculator
        ├── style.css            # Teal clinical UI & A4 @media print stylesheets
        └── *.test.js            # 9 automated frontend unit tests (node --test)
```

## Run it locally

```powershell
git clone https://github.com/michaelannipaul/SwasthyaSetu.git
cd SwasthyaSetu

# 1. Configure backend environment
Copy-Item backend\.env.example backend\.env   # add GENIFFY_API_KEY, GEMINI_API_KEY, optional DATABASE_URL

# 2. Install backend deps & start API
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python seed_doctors.py
uvicorn main:app --reload --host 127.0.0.1 --port 8000

# 3. In a second terminal, start frontend
cd frontend
npm install
npm run dev
```

Never commit `.env`. Keep `GENIFFY_API_KEY` and `GEMINI_API_KEY` in server code only.

### Run automated tests

```powershell
# Backend (55 offline pytest tests)
.\backend\.venv\Scripts\python.exe -m pytest backend -v --ignore=backend\test_geniffy.py

# Frontend (9 unit tests + production build)
Push-Location frontend; npm test; npm run build; Pop-Location
```

## Tech stack

| Layer | Choice |
| --- | --- |
| Frontend | React 18, Vite 6, Tailwind CSS v4, Lucide React (deployed on Vercel) |
| Backend | FastAPI, Uvicorn, Pydantic v2, `psycopg` v3 (deployed on Render) |
| Database | Neon PostgreSQL (with SQLite fallback for local dev & tests) |
| AI model | Google Gemini (`google-genai`) — triage, voice-to-text, specialty briefs |
| Memory | Geniffy (`backend/memory.py`) with Zero-PII scrubber & outbox retry queue |
| Catalog | Local 1,320+ entries + NIH NLM ClinicalTables API (RxTerms, LOINC, ICD-10-CM) |

## Demo accounts (`password: demo123`)

| Role | Phone | Hospital / Account |
| --- | --- | --- |
| Patient | `9000000001` | Rahul Das |
| Patient | `9000000002` | Anita Roy |
| Doctor (Anchor) | `9000000011` | Dr. Arindam Sen · Burdwan District Hospital (`General Medicine`) |
| Doctor (Anchor) | `9000000012` | Dr. Subhajit Chatterjee · SSKM Hospital Kolkata (`Pulmonary Medicine`) |
| Doctor (Cardio) | `9000000031` | Dr. Indranil Mukherjee · SSKM Hospital Kolkata (`Cardiology`) |
| Pathlab Nurse | `9000000021`–`9000000024` | Burdwan (`21`), SSKM (`22`), NRS (`23`), Medical College Kolkata (`24`) |

## Team

| Name | Role | GitHub |
| --- | --- | --- |
| Aniruddha Paul | Full-Stack, AI & Architecture | [@michaelannipaul](https://github.com/michaelannipaul) |

## Submission checklist

- [x] The demo shows save, return, retrieve and continue
- [x] Geniffy is used in the core flow, with links to the files above
- [x] The 3-minute video and live app are linked
- [x] `backend/.env.example` is included and no keys are committed
- [x] Zero-PII scrubber, patient consent gate, and append-only audit log implemented and tested
- [ ] Add `docs/slides.pdf` if required by your track
- [ ] Confirm developer feedback form is submitted

---

<p align="center">Built at <a href="https://www.buildathon.studio1hq.com">Buildathon 2026</a> by Studio1 · Memory by <a href="https://geniffy.com">Geniffy</a></p>
