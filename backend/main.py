"""FastAPI application for the SwasthyaSetu clinical continuity MVP."""

import logging
import json
import os
from contextlib import asynccontextmanager
from datetime import date as Date
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ValidationError, model_validator

load_dotenv(Path(__file__).with_name(".env"))

import ai  # noqa: E402
import db  # noqa: E402
from auth import (  # noqa: E402
    authenticate,
    current_user,
    hash_password,
    issue_token,
    normalize_phone_number,
)
from memory import (  # noqa: E402
    MemoryServiceError,
    correct_medication,
    correct_memory,
    forget,
    get_context,
    remember,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("swasthyasetu.api")

@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.initialize_database()
    yield


app = FastAPI(title="SwasthyaSetu API", version="1.0.0", lifespan=lifespan)
allowed_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[allowed_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

HOSPITALS = [
    "Burdwan District Hospital",
    "SSKM Hospital Kolkata",
    "NRS Medical College",
    "Medical College Kolkata",
]
DEPARTMENTS = list(ai.OPD_DEPARTMENTS)


class LoginRequest(BaseModel):
    phone: str = Field(min_length=1, max_length=30)
    password: str = Field(min_length=1, max_length=200)


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    phone: str = Field(min_length=1, max_length=30)
    password: str = Field(min_length=8, max_length=200)
    role: Literal["patient", "doctor"]
    hospital: Optional[str] = Field(default=None, max_length=200)
    department: Optional[str] = Field(default=None, max_length=100)
    doctor_reg_no: Optional[str] = Field(default=None, max_length=100)
    admin_code: Optional[str] = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def doctor_requires_clinic(self) -> "RegisterRequest":
        if self.role == "doctor" and (
            not all(
                value and value.strip()
                for value in (self.hospital, self.department, self.doctor_reg_no)
            )
        ):
            raise ValueError("Doctors must provide registration number, hospital, and department.")
        if self.role == "patient" and (
            self.hospital or self.department or self.doctor_reg_no
        ):
            raise ValueError("Patient accounts cannot specify doctor details.")
        return self


class TriageRequest(BaseModel):
    symptoms: str = Field(min_length=2, max_length=4000)
    language: Literal["en", "bn"] = "en"


class AppointmentRequest(BaseModel):
    hospital: str = Field(min_length=1, max_length=200)
    department: str = Field(min_length=1, max_length=100)
    symptoms_raw: str = Field(min_length=2, max_length=4000)
    extracted_keywords: List[str] = Field(default_factory=list, max_length=12)
    triage_summary: str = Field(min_length=1, max_length=1000)


class PrescriptionMedicine(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    dose: str = Field(default="", max_length=200)
    timing: str = Field(default="", max_length=200)
    duration: str = Field(default="", max_length=200)

    @model_validator(mode="before")
    @classmethod
    def parse_line(cls, value: Any) -> Any:
        if not isinstance(value, str):
            return value
        parts = [part.strip() for part in value.split("|")]
        return {
            "name": parts[0] if parts else "",
            "dose": parts[1] if len(parts) > 1 else "",
            "timing": parts[2] if len(parts) > 2 else "",
            "duration": parts[3] if len(parts) > 3 else "",
        }


class OrderedTest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    instructions: str = Field(default="", max_length=500)

    @model_validator(mode="before")
    @classmethod
    def parse_line(cls, value: Any) -> Any:
        if not isinstance(value, str):
            return value
        parts = [part.strip() for part in value.split("|", 1)]
        return {"name": parts[0], "instructions": parts[1] if len(parts) > 1 else ""}


class CompleteAppointmentRequest(BaseModel):
    consent: bool
    doctor_notes: str = Field(default="", max_length=4000)
    visit_notes: str = Field(default="", max_length=4000)
    medicines: List[PrescriptionMedicine] = Field(default_factory=list, max_length=30)
    tests_ordered: bool = False
    ordered_tests: List[OrderedTest] = Field(default_factory=list, max_length=30)
    referred: bool = False
    referral_hospital: Optional[str] = Field(default=None, max_length=200)
    referral_department: Optional[str] = Field(default=None, max_length=100)
    referral_reason: Optional[str] = Field(default=None, max_length=1000)
    prescribed_meds: List[str] = Field(default_factory=list, max_length=30)
    allergies: List[str] = Field(default_factory=list, max_length=30)
    report_text: str = Field(default="", max_length=8000)

    @model_validator(mode="after")
    def validate_order_and_referral(self) -> "CompleteAppointmentRequest":
        if self.tests_ordered and not self.ordered_tests:
            raise ValueError("Add at least one test when tests are ordered.")
        if self.referred and not all(
            (
                self.referral_hospital and self.referral_hospital.strip(),
                self.referral_department and self.referral_department.strip(),
                self.referral_reason and self.referral_reason.strip(),
            )
        ):
            raise ValueError("A referral requires a hospital, department, and reason.")
        return self


class Medicine(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    dose: str = Field(default="", max_length=100)


class LabTest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    date: Optional[Date] = None
    result: str = Field(default="", max_length=500)


class VisitRequest(BaseModel):
    consent: bool
    hospital: str = Field(min_length=1, max_length=200)
    visit_date: Date
    diagnosis: str = Field(default="", max_length=1000)
    medicines: List[Medicine] = Field(default_factory=list, max_length=30)
    allergies: List[str] = Field(default_factory=list, max_length=30)
    tests: List[LabTest] = Field(default_factory=list, max_length=30)


class BriefRequest(BaseModel):
    reason: str = Field(min_length=2, max_length=1000)
    hospital: str = Field(min_length=1, max_length=200)
    language: Literal["en", "bn"] = "en"
    patient_username: Optional[str] = None
    appointment_id: Optional[int] = None


class ProposalRequest(BaseModel):
    proposal: str = Field(min_length=2, max_length=300)
    kind: Literal["medicine", "test"]
    reason: str = Field(default="", max_length=1000)
    language: Literal["en", "bn"] = "en"
    patient_username: Optional[str] = None
    appointment_id: Optional[int] = None


class ContinueRequest(ProposalRequest):
    consent: bool
    hospital: str = Field(min_length=1, max_length=200)
    visit_date: Date


class CorrectionRequest(BaseModel):
    consent: bool
    corrected_text: str = Field(min_length=2, max_length=1000)


class ForgetRequest(BaseModel):
    confirmation: Literal["FORGET"]


def _require_consent(consent: bool) -> None:
    if not consent:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Explicit consent is required before writing to patient memory.",
        )


def _memory_failure(exc: MemoryServiceError) -> HTTPException:
    logger.error("Patient memory operation failed: %s", exc)
    return HTTPException(status_code=503, detail=str(exc))


def _require_role(user: Dict[str, Any], role: str) -> None:
    if user.get("role") != role:
        raise HTTPException(status_code=403, detail="This action is not available for your account role.")


def _memory_id(user: Dict[str, Any]) -> str:
    return str(user.get("geniffy_space_id") or user["user_id"])


def _appointment_response(appointment: Dict[str, Any]) -> Dict[str, Any]:
    result = dict(appointment)
    for field in ("extracted_keywords", "prescription_medicines", "ordered_tests"):
        try:
            result[field] = json.loads(result.get(field) or "[]")
        except (TypeError, json.JSONDecodeError):
            result[field] = []
    result["tests_ordered"] = bool(result.get("tests_ordered"))
    result["referred"] = bool(result.get("referred"))
    created_at = result.get("created_at")
    if hasattr(created_at, "isoformat"):
        result["created_at"] = created_at.isoformat()
    return result


def _parse_form_list(value: Any) -> List[str]:
    if not value:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value).strip()
    if not text:
        return []
    try:
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return [str(item).strip() for item in parsed if str(item).strip()]
    except json.JSONDecodeError:
        pass
    return [item.strip() for item in text.replace("\r", "\n").replace(",", "\n").split("\n") if item.strip()]


def _parse_form_json(value: Any) -> Any:
    if not value:
        return []
    if not isinstance(value, str):
        return value
    try:
        return json.loads(value)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=422, detail="Invalid structured form data.") from exc


def _form_bool(value: Any) -> bool:
    return str(value).strip().lower() in ("true", "1", "on", "yes")


def _authorized_doctor_patient(
    user: Dict[str, Any], patient_username: Optional[str], appointment_id: Optional[int]
) -> Dict[str, Any]:
    _require_role(user, "doctor")
    if not patient_username or not appointment_id:
        raise HTTPException(status_code=422, detail="Select a patient appointment first.")
    appointment = db.get_appointment(appointment_id)
    if (
        not appointment
        or appointment["patient_username"] != patient_username
        or appointment["hospital"] != user.get("hospital")
        or appointment["status"] != "booked"
    ):
        raise HTTPException(status_code=403, detail="This patient is outside your care queue.")
    patient = db.get_user(patient_username)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient account not found.")
    return patient


def _record_text(
    hospital: str,
    visit_date: Date,
    diagnosis: str,
    medicines: List[Medicine],
    allergies: List[str],
    tests: List[LabTest],
) -> str:
    lines = [
        "Clinician-verified visit record.",
        "Hospital: {}.".format(hospital.strip()),
        "Visit date: {}.".format(visit_date.isoformat()),
    ]
    if diagnosis.strip():
        lines.append("Diagnosis recorded by clinician: {}.".format(diagnosis.strip()))
    if medicines:
        lines.append(
            "Medicines recorded: {}.".format(
                "; ".join(
                    "{}{}".format(medicine.name.strip(), " — " + medicine.dose.strip() if medicine.dose.strip() else "")
                    for medicine in medicines
                )
            )
        )
    if allergies:
        lines.append("Known allergies recorded: {}.".format("; ".join(allergies)))
    elif allergies == []:
        lines.append("Known allergies: not provided for this visit.")
    for test in tests:
        result = " Result: {}.".format(test.result.strip()) if test.result.strip() else ""
        test_date = test.date.isoformat() if test.date else visit_date.isoformat()
        lines.append(
            "Lab test: {} on {} at {}.{}".format(
                test.name.strip(),
                test_date,
                hospital.strip(),
                result,
            )
        )
    return "\n".join(lines)


def _check_record_content(request: VisitRequest) -> bool:
    return bool(
        request.diagnosis.strip()
        or request.medicines
        or request.allergies
        or request.tests
    )


@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/api/auth/login")
def login(request: LoginRequest) -> Dict[str, Any]:
    account = authenticate(request.phone, request.password)
    if not account:
        raise HTTPException(status_code=401, detail="Invalid username or password.")
    return {
        "access_token": issue_token(account["user_id"]),
        "token_type": "bearer",
        "user_id": account["user_id"],
        "display_name": account["display_name"],
        "role": account["role"],
        "hospital": account.get("hospital"),
        "department": account.get("department"),
    }


@app.post("/api/auth/register", status_code=201)
def register(request: RegisterRequest) -> Dict[str, Any]:
    try:
        phone = normalize_phone_number(request.phone)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if request.role == "doctor" and request.admin_code != os.getenv(
        "DOCTOR_ADMIN_CODE", "SWASTHYA-DOC-2026"
    ):
        raise HTTPException(status_code=403, detail="Doctor registration code is invalid.")
    if db.get_user_by_phone(phone):
        raise HTTPException(status_code=409, detail="That phone number is already registered.")
    username = "phone_{}".format(phone)
    try:
        account = db.create_user(
            username=username,
            full_name=request.full_name.strip(),
            password_hash=hash_password(request.password),
            role=request.role,
            hospital=request.hospital.strip() if request.hospital else None,
            department=request.department.strip() if request.department else None,
            phone=phone,
            doctor_reg_no=(
                request.doctor_reg_no.strip()
                if request.role == "doctor" and request.doctor_reg_no
                else None
            ),
            geniffy_space_id="phone_{}".format(phone),
        )
    except db.UsernameAlreadyExists as exc:
        raise HTTPException(status_code=409, detail="That phone number is already registered.") from exc
    return {
        "access_token": issue_token(account["username"]),
        "token_type": "bearer",
        "user_id": account["username"],
        "display_name": account["full_name"],
        "role": account["role"],
        "hospital": account.get("hospital"),
        "department": account.get("department"),
    }


@app.get("/api/auth/me")
def me(user: Dict[str, Any] = Depends(current_user)) -> Dict[str, Any]:
    return user


@app.post("/api/triage")
def triage(request: TriageRequest, user: Dict[str, Any] = Depends(current_user)) -> Dict[str, Any]:
    _require_role(user, "patient")
    try:
        return ai.triage_symptoms(request.symptoms, request.language)
    except ai.AIServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.post("/api/appointments", status_code=201)
def book_appointment(
    request: AppointmentRequest, user: Dict[str, Any] = Depends(current_user)
) -> Dict[str, Any]:
    _require_role(user, "patient")
    if request.hospital not in HOSPITALS:
        raise HTTPException(status_code=422, detail="Choose a supported hospital.")
    if request.department not in DEPARTMENTS:
        raise HTTPException(status_code=422, detail="Choose a supported OPD department.")
    appointment = db.create_appointment(
        {
            "patient_username": user["user_id"],
            "patient_name": user["display_name"],
            "hospital": request.hospital,
            "department": request.department,
            "symptoms_raw": request.symptoms_raw.strip(),
            "extracted_keywords": json.dumps(request.extracted_keywords, ensure_ascii=False),
            "triage_summary": request.triage_summary.strip(),
        }
    )
    return _appointment_response(appointment)


@app.get("/api/appointments")
def appointments(
    hospital: Optional[str] = None,
    user: Dict[str, Any] = Depends(current_user),
) -> Dict[str, List[Dict[str, Any]]]:
    if user["role"] == "patient":
        rows = db.list_appointments(patient_username=user["user_id"])
    else:
        selected_hospital = hospital
        if selected_hospital == "all":
            selected_hospital = None
        elif not selected_hospital:
            selected_hospital = user.get("hospital")
        elif selected_hospital not in HOSPITALS:
            raise HTTPException(status_code=422, detail="Choose a supported hospital filter.")
        rows = db.list_appointments(hospital=selected_hospital, status="booked")
    return {"appointments": [_appointment_response(row) for row in rows]}


@app.post("/api/appointments/{appointment_id}/complete")
async def finish_appointment(
    appointment_id: int,
    request: Request,
    user: Dict[str, Any] = Depends(current_user),
) -> Dict[str, Any]:
    _require_role(user, "doctor")
    appointment = db.get_appointment(appointment_id)
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    if appointment["hospital"] != user.get("hospital"):
        raise HTTPException(status_code=403, detail="This appointment is outside your hospital.")
    if appointment["status"] != "booked":
        raise HTTPException(status_code=409, detail="This appointment is already completed.")

    upload: Optional[UploadFile] = None
    if request.headers.get("content-type", "").startswith("multipart/form-data"):
        form = await request.form()
        try:
            payload = CompleteAppointmentRequest(
                consent=_form_bool(form.get("consent")),
                doctor_notes=str(form.get("doctor_notes") or form.get("visit_notes") or ""),
                visit_notes=str(form.get("visit_notes") or ""),
                medicines=_parse_form_json(form.get("medicines")),
                tests_ordered=_form_bool(form.get("tests_ordered")),
                ordered_tests=_parse_form_json(form.get("ordered_tests")),
                referred=_form_bool(form.get("referred")),
                referral_hospital=str(form.get("referral_hospital") or "") or None,
                referral_department=str(form.get("referral_department") or "") or None,
                referral_reason=str(form.get("referral_reason") or "") or None,
                prescribed_meds=_parse_form_list(form.get("prescribed_meds")),
                allergies=_parse_form_list(form.get("allergies")),
                report_text=str(form.get("report_text") or ""),
            )
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail="Invalid visit completion details.") from exc
        supplied_file = form.get("file")
        if supplied_file and hasattr(supplied_file, "read") and getattr(supplied_file, "filename", None):
            upload = supplied_file
    else:
        try:
            payload = CompleteAppointmentRequest.model_validate(await request.json())
        except (ValidationError, json.JSONDecodeError) as exc:
            raise HTTPException(status_code=422, detail="Invalid visit completion details.") from exc

    _require_consent(payload.consent)
    report_details = payload.report_text.strip()
    medicines = list(payload.medicines)
    medicines.extend(
        PrescriptionMedicine(name=item.strip())
        for item in payload.prescribed_meds
        if item.strip()
    )
    if payload.tests_ordered and not payload.ordered_tests:
        raise HTTPException(status_code=422, detail="Add at least one test when tests are ordered.")
    if payload.referred:
        if payload.referral_hospital not in HOSPITALS:
            raise HTTPException(status_code=422, detail="Choose a supported referral hospital.")
        if payload.referral_department not in DEPARTMENTS:
            raise HTTPException(status_code=422, detail="Choose a supported referral department.")
    if upload:
        allowed_types = {"image/jpeg", "image/png", "image/webp"}
        if upload.content_type not in allowed_types:
            raise HTTPException(status_code=415, detail="Upload a JPEG, PNG or WebP report.")
        image_bytes = await upload.read(8 * 1024 * 1024 + 1)
        if len(image_bytes) > 8 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Report image must be 8 MB or smaller.")
        if not image_bytes:
            raise HTTPException(status_code=400, detail="The uploaded report is empty.")
        try:
            extracted = ai.extract_prescription(
                db.get_user(appointment["patient_username"])["geniffy_space_id"],
                image_bytes,
                upload.content_type,
            )
        except MemoryServiceError as exc:
            raise _memory_failure(exc)
        except ai.AIServiceError as exc:
            raise HTTPException(status_code=503, detail=str(exc))
        extracted_lines = []
        if extracted.get("diagnosis"):
            extracted_lines.append("Report diagnosis: {}".format(extracted["diagnosis"]))
        for item in extracted.get("medicines", []):
            if isinstance(item, dict) and item.get("name"):
                medicines.append(
                    PrescriptionMedicine(
                        name=item["name"],
                        dose=str(item.get("dose") or ""),
                    )
                )
        payload.allergies.extend(
            item for item in extracted.get("allergies", []) if isinstance(item, str)
        )
        for item in extracted.get("tests", []):
            if isinstance(item, dict) and item.get("name"):
                extracted_lines.append(
                    "Report lab test: {} {} {}".format(
                        item["name"], item.get("date") or "", item.get("result") or ""
                    ).strip()
                )
        if extracted.get("notes"):
            extracted_lines.append(str(extracted["notes"]))
        report_details = "\n".join(part for part in [report_details, *extracted_lines] if part)

    facts = [
        "Clinician-submitted OPD visit record.",
        "Hospital: {}.".format(appointment["hospital"]),
        "Department: {}.".format(appointment["department"]),
        "Visit date: {}.".format(appointment["created_at"]),
    ]
    doctor_notes = (payload.doctor_notes or payload.visit_notes).strip()
    if doctor_notes:
        facts.append("Doctor notes: {}.".format(doctor_notes))
    for medicine in medicines:
        details = [
            "Medicine: {}".format(medicine.name.strip()),
            "dose: {}".format(medicine.dose.strip()) if medicine.dose.strip() else "",
            "timing: {}".format(medicine.timing.strip()) if medicine.timing.strip() else "",
            "duration: {}".format(medicine.duration.strip()) if medicine.duration.strip() else "",
        ]
        facts.append("; ".join(item for item in details if item))
    if payload.allergies:
        facts.append("Allergies recorded: {}.".format("; ".join(payload.allergies)))
    if payload.tests_ordered:
        facts.append(
            "Diagnostic tests ordered: {}.".format(
                "; ".join(
                    "{}{}".format(
                        test.name.strip(),
                        " — {}".format(test.instructions.strip())
                        if test.instructions.strip()
                        else "",
                    )
                    for test in payload.ordered_tests
                )
            )
        )
    if payload.referred:
        facts.append(
            "Active referral: {} / {}. Reason: {}.".format(
                payload.referral_hospital,
                payload.referral_department,
                payload.referral_reason.strip(),
            )
        )
    if report_details:
        facts.append("Uploaded report details reviewed for this visit: {}.".format(report_details))
    try:
        remember(
            db.get_user(appointment["patient_username"])["geniffy_space_id"],
            "\n".join(facts),
        )
    except MemoryServiceError as exc:
        raise _memory_failure(exc)

    completion = {
        "prescription_medicines": json.dumps(
            [medicine.model_dump() for medicine in medicines], ensure_ascii=False
        ),
        "tests_ordered": payload.tests_ordered,
        "ordered_tests": json.dumps(
            [test.model_dump() for test in payload.ordered_tests], ensure_ascii=False
        ),
        "referred": payload.referred,
        "referral_hospital": payload.referral_hospital if payload.referred else None,
        "referral_department": payload.referral_department if payload.referred else None,
        "referral_reason": payload.referral_reason.strip() if payload.referred else None,
        "doctor_notes": doctor_notes or None,
        "completed_by_doctor": user["user_id"],
    }
    completed = db.complete_appointment(appointment_id, completion)
    if not completed:
        raise HTTPException(status_code=409, detail="Appointment is no longer booked.")
    return {
        "appointment": _appointment_response(completed),
        "status": "completed",
        "message": "Visit facts saved to the patient's Geniffy memory.",
    }


@app.get("/api/hospitals")
def hospitals(user: Dict[str, str] = Depends(current_user)) -> Dict[str, List[str]]:
    return {"hospitals": HOSPITALS}


@app.post("/api/visits")
def save_visit(
    request: VisitRequest, user: Dict[str, str] = Depends(current_user)
) -> Dict[str, str]:
    _require_role(user, "patient")
    _require_consent(request.consent)
    if not _check_record_content(request):
        raise HTTPException(status_code=422, detail="Add at least one clinical fact before saving.")
    note = _record_text(
        request.hospital,
        request.visit_date,
        request.diagnosis,
        request.medicines,
        request.allergies,
        request.tests,
    )
    try:
        source = remember(_memory_id(user), note)
    except MemoryServiceError as exc:
        raise _memory_failure(exc)
    source_id = getattr(source, "id", None)
    return {"status": "saved", "message": "Verified visit saved to private patient memory.", "source_id": str(source_id or "")}


@app.post("/api/brief")
def load_brief(
    request: BriefRequest, user: Dict[str, Any] = Depends(current_user)
) -> Dict[str, Any]:
    if user["role"] == "doctor":
        patient = _authorized_doctor_patient(
            user, request.patient_username, request.appointment_id
        )
        appointment = db.get_appointment(request.appointment_id)
        if request.hospital != appointment["hospital"]:
            raise HTTPException(status_code=422, detail="Use the hospital on the selected appointment.")
        memory_id = patient["geniffy_space_id"]
        brief_hospital = appointment["hospital"]
    else:
        _require_role(user, "patient")
        memory_id = _memory_id(user)
        brief_hospital = request.hospital
    try:
        return ai.generate_brief(
            memory_id, request.reason, brief_hospital, request.language
        )
    except MemoryServiceError as exc:
        raise _memory_failure(exc)
    except ai.AIServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.post("/api/check-proposal")
@app.post("/api/check")
def check_proposal(
    request: ProposalRequest, user: Dict[str, Any] = Depends(current_user)
) -> Dict[str, Any]:
    if user["role"] == "doctor":
        patient = _authorized_doctor_patient(
            user, request.patient_username, request.appointment_id
        )
        memory_id = patient["geniffy_space_id"]
    else:
        _require_role(user, "patient")
        memory_id = _memory_id(user)
    try:
        return ai.check_proposal(
            memory_id,
            request.proposal,
            request.kind,
            request.reason,
            request.language,
        )
    except MemoryServiceError as exc:
        raise _memory_failure(exc)
    except ai.AIServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.post("/api/continue")
def continue_care(
    request: ContinueRequest, user: Dict[str, str] = Depends(current_user)
) -> Dict[str, Any]:
    _require_role(user, "patient")
    _require_consent(request.consent)
    try:
        review = ai.check_proposal(
            _memory_id(user),
            request.proposal,
            request.kind,
            request.reason,
            request.language,
        )
    except MemoryServiceError as exc:
        raise _memory_failure(exc)
    except ai.AIServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    if not review["safe_to_proceed"]:
        return {"status": "review_required", "review": review}

    if request.kind == "medicine":
        medicines = [Medicine(name=request.proposal.strip())]
        tests: List[LabTest] = []
    else:
        medicines = []
        tests = [LabTest(name=request.proposal.strip(), date=request.visit_date)]
    note = _record_text(
        request.hospital,
        request.visit_date,
        "",
        medicines,
        [],
        tests,
    )
    try:
        remember(_memory_id(user), note)
    except MemoryServiceError as exc:
        raise _memory_failure(exc)
    return {"status": "saved", "message": "The reviewed item was added to patient memory."}


@app.post("/api/prescription/ocr")
async def prescription_ocr(
    file: UploadFile = File(...), user: Dict[str, str] = Depends(current_user)
) -> Dict[str, Any]:
    _require_role(user, "patient")
    allowed_types = {"image/jpeg", "image/png", "image/webp"}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=415, detail="Upload a JPEG, PNG or WebP image.")
    image_bytes = await file.read(8 * 1024 * 1024 + 1)
    if len(image_bytes) > 8 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image must be 8 MB or smaller.")
    if not image_bytes:
        raise HTTPException(status_code=400, detail="The uploaded image is empty.")
    try:
        return ai.extract_prescription(_memory_id(user), image_bytes, file.content_type)
    except MemoryServiceError as exc:
        raise _memory_failure(exc)
    except ai.AIServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.get("/api/memory")
def memory_vault(user: Dict[str, str] = Depends(current_user)) -> Dict[str, Any]:
    _require_role(user, "patient")
    try:
        return {"memories": get_context(_memory_id(user))}
    except MemoryServiceError as exc:
        raise _memory_failure(exc)


@app.patch("/api/memory/{memory_id}")
def update_memory(
    memory_id: str,
    request: CorrectionRequest,
    user: Dict[str, str] = Depends(current_user),
) -> Dict[str, str]:
    _require_role(user, "patient")
    _require_consent(request.consent)
    try:
        correct_memory(_memory_id(user), memory_id, request.corrected_text)
        return {"status": "corrected", "message": "Correction sent to patient memory."}
    except MemoryServiceError as exc:
        raise _memory_failure(exc)


class MedicationCorrectionRequest(BaseModel):
    consent: bool
    medication: str = Field(min_length=1, max_length=200)
    corrected_text: str = Field(min_length=2, max_length=1000)


@app.post("/api/memory/medication-correction")
def update_medication_memory(
    request: MedicationCorrectionRequest,
    user: Dict[str, str] = Depends(current_user),
) -> Dict[str, str]:
    _require_role(user, "patient")
    _require_consent(request.consent)
    try:
        correct_medication(_memory_id(user), request.medication, request.corrected_text)
        return {"status": "corrected", "message": "Medication correction sent to patient memory."}
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except MemoryServiceError as exc:
        raise _memory_failure(exc)


@app.delete("/api/memory")
def delete_history(
    request: ForgetRequest, user: Dict[str, str] = Depends(current_user)
) -> Dict[str, str]:
    _require_role(user, "patient")
    try:
        forget(_memory_id(user))
        return {"status": "forgotten", "message": "Patient memory history was deleted."}
    except MemoryServiceError as exc:
        raise _memory_failure(exc)
