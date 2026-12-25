<div align="center">

<img src="frontend/public/swasthyasetu-logo.png" alt="SwasthyaSetu Logo" width="84" />

# SwasthyaSetu — Care, Carried Forward
### *The next hospital shouldn't start from zero.*

**Studio1 Buildathon 2026 Finale** · Bilingual (`English` / `বাংলা`) Patient, Doctor & Pathlab Continuity Platform

[![React](https://img.shields.io/badge/React-18.3-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-6.0-646CFF?style=for-the-badge&logo=vite&logoColor=white)](https://vite.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4.0-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/Neon_PostgreSQL-SQLite_Fallback-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://neon.tech/)
[![Gemini](https://img.shields.io/badge/Google_Gemini-AI_Triage_%26_Briefs-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![Geniffy](https://img.shields.io/badge/Geniffy-Patient_Memory_Engine-087E83?style=for-the-badge)](https://geniffy.com/)

</div>

---

## 💡 Why SwasthyaSetu?

In public healthcare networks, patients frequently move from district hospitals (e.g., **Burdwan District Hospital**) to tertiary referral centers (e.g., **SSKM Hospital Kolkata**, **NRS Medical College**, **Medical College Kolkata**). When they arrive at the next OPD, prescriptions are lost, allergies aren't flagged, duplicate lab tests are ordered, and specialists spend precious minutes reconstructing history from scratch.

**SwasthyaSetu** bridges this gap with **patient-controlled clinical continuity**, **AI-assisted bilingual triage**, **department-isolated specialist queues**, and a **30-second specialty-lens handoff brief**.

---

## ✨ Key Features

| Module | What It Delivers |
|---|---|
| 🌐 **Bilingual Experience (`EN` / `বাংলা`)** | Full English & Bengali UI, AI symptom triage, clinical summaries, and specialist examination labels. |
| 🤖 **Voice + AI Symptom Triage & Slot Choice** | Speak (🎙️ **EN / বাংলা** via Gemini audio transcription) or type symptoms to route across **13 OPD departments**, then pick **Hospital**, **Doctor**, and **OPD Shift Timings** (`Mon/Wed/Fri` vs. `Tue/Thu/Sat`). |
| 🏥 **4 Hospitals · 57 Doctors · 4 Pathlabs** | Auto-seeded roster covering **Burdwan District Hospital**, **SSKM Hospital Kolkata**, **NRS Medical College**, and **Medical College Kolkata**—every hospital has all 13 departments and a dedicated **Pathology Lab** nurse. |
| 🔒 **Hospital & Dept-Isolated Queues** | Doctors see only patients at their assigned hospital & department (or assigned to them); Pathlabs see only their own hospital's orders (`403` on cross-hospital queries). |
| 🪪 **14-Digit ABHA ID (ABDM Ready)** | Patients can link an optional **14-digit ABHA Health ID** at signup or in **History & memory**, surfaced to receiving doctors in clinical history. |
| 🧠 **30-Second Specialty-Lens Geniffy Brief** | `recall()` pulls patient history into `<memory>...</memory>` before Gemini synthesizes a 2-sentence brief tailored to the doctor's specialty (e.g., **Pulmonary**, **Cardiology**, **Endocrinology**, **Neurology**, **OBG**, **Pediatrics**). |
| 📋 **Config-Driven Specialist Examination** | Dynamic bedside exam panels keyed by department—including a **live CURB-65 Pneumonia Severity Score (0–5)** with risk tiers in Pulmonary Medicine, NYHA/LVEF in Cardiology, HbA1c/eGFR in Endocrinology, GCS in Neurology, weight-dosing cautions in Pediatrics, and preeclampsia checks in OBG. |
| 🔀 **3-Step Cascading Referrals (Strictly One-Time)** | Doctors refer via `Hospital → Department → Specialist` (with room & schedule preview). Patients book with one click; `referred_from_appointment_id` + a partial unique index enforce **strict one-time booking** (`409` on duplicates, button locks to **OPD booked** across reloads). |
| 💊 **Local-First Catalog + Clash Safety Checks** | **1,320+ local entries** (650+ medicines, 280+ tests, 370+ ICD-10 diagnoses) with department-boosted autocomplete and bounded NIH NLM ClinicalTables fallback, plus allergy/duplicate-test safety checks via Geniffy. |
| 🧪 **Pathlab Diagnostics & Document Vault** | Doctor-ordered tests flow directly to that hospital's Pathlab nurse queue. Nurses publish structured numeric/qualitative/imaging results + up to **6 JPEG/PNG/WebP/PDF attachments** (5 MB max each, stored as DB blobs). |
| 🛡️ **Outbox Reliability & Patient Memory Control** | Transient Geniffy failures are queued in `memory_sync_outbox` for automatic/manual retry. Patients can inspect, correct, or **Forget All Memory** at any time. |

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    subgraph Client["Frontend (React 18 + Vite 6 + Tailwind v4)"]
        UI["Patient · Doctor · Nurse Portals<br/>EN / বাংলা · Staff Side Menu"]
        Exam["Specialist Exam Config<br/>(Live CURB-65 & Dept Panels)"]
    end

    subgraph API["Backend (FastAPI + Python)"]
        Auth["Scrypt Phone Auth + HMAC Bearer"]
        Routes["REST API<br/>Triage · Queue · Referrals · Labs · Docs"]
        Catalog["Medical Catalog<br/>(1,320+ Local + NIH NLM Fallback)"]
        Outbox["memory_sync_outbox<br/>Idempotent Retry Queue"]
    end

    subgraph Data["Persistence & Intelligence"]
        DB[("Neon PostgreSQL<br/>(or SQLite Fallback)")]
        Geniffy["Geniffy Memory Engine<br/>(Per-Patient Isolated Spaces)"]
        Gemini["Google Gemini<br/>(Triage · Brief · Clash Check · OCR)"]
    end

    UI <--> Routes
    Exam --> Routes
    Routes --> Auth
    Routes --> Catalog
    Routes --> DB
    Routes --> Outbox
    Outbox --> Geniffy
    Routes <--> Geniffy
    Routes <--> Gemini
```

---

## 🧰 Tech Stack

- **Frontend:** React `18.3`, Vite `6.0`, Tailwind CSS `v4`, Lucide React icons, Node native test runner (`node --test` + `@babel/parser` + `renderToStaticMarkup`)
- **Backend:** FastAPI, Uvicorn, Pydantic v2, `psycopg` v3 (Neon PostgreSQL) with automatic in-memory SQLite fallback, `hashlib.scrypt` + HMAC-SHA256 tokens, `pytest`
- **AI & Clinical Memory:** `google-genai` (Gemini), `geniffy` SDK (`backend/memory.py` as single integration point), NIH NLM ClinicalTables API (RxTerms, LOINC, ICD-10-CM)

---

## 🚀 Quick Local Setup (Windows PowerShell)

**Prerequisites:** Python `3.9+` and Node.js `18+`

1. **Configure environment:**
   ```powershell
   Copy-Item backend\.env.example backend\.env
   notepad backend\.env
   ```
   Add your `GENIFFY_API_KEY`, `GEMINI_API_KEY`, and optionally `DATABASE_URL` (Neon PostgreSQL), `APP_SECRET_KEY`, `DOCTOR_ADMIN_CODE`, and `NURSE_ADMIN_CODE`.

2. **Install backend dependencies & seed the multi-hospital roster:**
   ```powershell
   cd backend
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   python seed_doctors.py --dry-run
   python seed_doctors.py
   ```

3. **Start the FastAPI server:**
   ```powershell
   uvicorn main:app --reload --host 127.0.0.1 --port 8000
   ```

4. **Start the Vite frontend (in a second PowerShell window):**
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
   Open **http://localhost:5173** in your browser.

---

## 🔑 Demo Accounts (`password: demo123`)

Use the quick-login cards on the sign-in page or click **`☰ Doctors & Pathlabs`** in the top-right corner to browse every doctor and pathlab by hospital:

| Role | Phone | Account / Hospital |
|---|---|---|
| **Patient** | `9000000001` | Rahul Das *(demo patient)* |
| **Patient** | `9000000002` | Anita Roy *(demo patient)* |
| **Doctor (Anchor)** | `9000000011` | Dr. Arindam Sen · Burdwan District Hospital (`General Medicine`) |
| **Doctor (Cardio)** | `9000000042` / `9000000043` | Dr. Supratim Basu / Dr. Madhumita Sengupta · Burdwan (`Cardiology`) |
| **Doctor (Anchor)** | `9000000012` | Dr. Subhajit Chatterjee · SSKM Hospital Kolkata (`Pulmonary Medicine`) |
| **Doctor (Cardio)** | `9000000031` | Dr. Indranil Mukherjee · SSKM Hospital Kolkata (`Cardiology`) |
| **Pathlab Nurse** | `9000000021` | Priya Das · Burdwan District Hospital (`Pathology Lab`) |
| **Pathlab Nurse** | `9000000022` | Riya Sen · SSKM Hospital Kolkata (`Pathology Lab`) |
| **Pathlab Nurse** | `9000000023` | Sutapa Mondal · NRS Medical College (`Pathology Lab`) |
| **Pathlab Nurse** | `9000000024` | Anindita Ghosh · Medical College Kolkata (`Pathology Lab`) |

---

## 🧪 Automated Test Suite

```powershell
# Backend unit & API tests (isolated in-memory SQLite + mocked Geniffy/NLM)
.\backend\.venv\Scripts\python.exe -m pytest backend -v --ignore=backend\test_geniffy.py

# Live Geniffy integration smoke test (requires GENIFFY_API_KEY in backend/.env)
.\backend\.venv\Scripts\python.exe -m pytest -q backend\test_geniffy.py

# Frontend unit tests + production build
Push-Location frontend; npm test; npm run build; Pop-Location
```

---

## 📡 API Overview

- **Auth & Directory:** `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`, `POST /api/auth/abha`, `GET /api/doctors`, `GET /api/hospitals`, `GET /api/health`
- **Triage & OPD Flow:** `POST /api/triage`, `POST /api/triage/transcribe`, `POST /api/appointments`, `GET /api/appointments`, `POST /api/appointments/{id}/complete`
- **Pathlab & Documents:** `GET /api/lab-orders`, `POST /api/lab-orders/{id}/complete`, `GET /api/documents/{doc_id}`
- **Continuity & AI:** `GET /api/patients/{phone}/history`, `POST /api/brief`, `POST /api/check`, `POST /api/continue`, `POST /api/prescription/ocr`, `POST /api/visits`
- **Memory Vault & Sync:** `GET /api/memory`, `PATCH /api/memory/{memory_id}`, `DELETE /api/memory`, `POST /api/memory-sync/retry`
- **Medical Reference:** `GET /api/reference/suggest?type=medicine|test|disease&q=...&department=...`, `GET /api/reference/test-template?name=...`

---

> **Safety & Deployment Note:** The included accounts, `WBMC-DEMO-*` registration IDs, and auth setup are for a local buildathon demo only. Do not enter real patient information or deploy this MVP as a clinical system. Gemini output and `CURB-65` / catalog references are decision support only and must always be verified by a licensed clinician and authoritative reporting laboratory.
