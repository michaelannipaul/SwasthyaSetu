"""FastAPI application for the SwasthyaSetu clinical continuity MVP."""

import logging
import os
from datetime import date as Date
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).with_name(".env"))

import ai  # noqa: E402
from auth import authenticate, current_user, issue_token  # noqa: E402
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

app = FastAPI(title="SwasthyaSetu API", version="1.0.0")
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


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=200)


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


class ProposalRequest(BaseModel):
    proposal: str = Field(min_length=2, max_length=300)
    kind: Literal["medicine", "test"]
    reason: str = Field(default="", max_length=1000)
    language: Literal["en", "bn"] = "en"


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
def login(request: LoginRequest) -> Dict[str, str]:
    account = authenticate(request.username.strip(), request.password)
    if not account:
        raise HTTPException(status_code=401, detail="Invalid username or password.")
    return {
        "access_token": issue_token(account["user_id"]),
        "token_type": "bearer",
        "user_id": account["user_id"],
        "display_name": account["display_name"],
    }


@app.get("/api/auth/me")
def me(user: Dict[str, str] = Depends(current_user)) -> Dict[str, str]:
    return user


@app.get("/api/hospitals")
def hospitals(user: Dict[str, str] = Depends(current_user)) -> Dict[str, List[str]]:
    return {"hospitals": HOSPITALS}


@app.post("/api/visits")
def save_visit(
    request: VisitRequest, user: Dict[str, str] = Depends(current_user)
) -> Dict[str, str]:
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
        source = remember(user["user_id"], note)
    except MemoryServiceError as exc:
        raise _memory_failure(exc)
    source_id = getattr(source, "id", None)
    return {"status": "saved", "message": "Verified visit saved to private patient memory.", "source_id": str(source_id or "")}


@app.post("/api/brief")
def load_brief(
    request: BriefRequest, user: Dict[str, str] = Depends(current_user)
) -> Dict[str, Any]:
    try:
        return ai.generate_brief(
            user["user_id"], request.reason, request.hospital, request.language
        )
    except MemoryServiceError as exc:
        raise _memory_failure(exc)
    except ai.AIServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.post("/api/check-proposal")
@app.post("/api/check")
def check_proposal(
    request: ProposalRequest, user: Dict[str, str] = Depends(current_user)
) -> Dict[str, Any]:
    try:
        return ai.check_proposal(
            user["user_id"],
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
    _require_consent(request.consent)
    try:
        review = ai.check_proposal(
            user["user_id"],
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
        remember(user["user_id"], note)
    except MemoryServiceError as exc:
        raise _memory_failure(exc)
    return {"status": "saved", "message": "The reviewed item was added to patient memory."}


@app.post("/api/prescription/ocr")
async def prescription_ocr(
    file: UploadFile = File(...), user: Dict[str, str] = Depends(current_user)
) -> Dict[str, Any]:
    allowed_types = {"image/jpeg", "image/png", "image/webp"}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=415, detail="Upload a JPEG, PNG or WebP image.")
    image_bytes = await file.read(8 * 1024 * 1024 + 1)
    if len(image_bytes) > 8 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image must be 8 MB or smaller.")
    if not image_bytes:
        raise HTTPException(status_code=400, detail="The uploaded image is empty.")
    try:
        return ai.extract_prescription(user["user_id"], image_bytes, file.content_type)
    except MemoryServiceError as exc:
        raise _memory_failure(exc)
    except ai.AIServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.get("/api/memory")
def memory_vault(user: Dict[str, str] = Depends(current_user)) -> Dict[str, Any]:
    try:
        return {"memories": get_context(user["user_id"])}
    except MemoryServiceError as exc:
        raise _memory_failure(exc)


@app.patch("/api/memory/{memory_id}")
def update_memory(
    memory_id: str,
    request: CorrectionRequest,
    user: Dict[str, str] = Depends(current_user),
) -> Dict[str, str]:
    _require_consent(request.consent)
    try:
        correct_memory(user["user_id"], memory_id, request.corrected_text)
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
    _require_consent(request.consent)
    try:
        correct_medication(user["user_id"], request.medication, request.corrected_text)
        return {"status": "corrected", "message": "Medication correction sent to patient memory."}
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except MemoryServiceError as exc:
        raise _memory_failure(exc)


@app.delete("/api/memory")
def delete_history(
    request: ForgetRequest, user: Dict[str, str] = Depends(current_user)
) -> Dict[str, str]:
    try:
        forget(user["user_id"])
        return {"status": "forgotten", "message": "Patient memory history was deleted."}
    except MemoryServiceError as exc:
        raise _memory_failure(exc)
