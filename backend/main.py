"""FastAPI application for the SwasthyaSetu clinical continuity MVP."""

import asyncio
import inspect
import logging
import json
import os
import re
import threading
import uuid
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import asynccontextmanager
from datetime import date as Date
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional
from urllib.parse import quote

from dotenv import load_dotenv
from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

load_dotenv(Path(__file__).with_name(".env"))

import ai  # noqa: E402
import db  # noqa: E402
import medical_catalog  # noqa: E402
from auth import (  # noqa: E402
    authenticate,
    current_user,
    hash_password,
    issue_token,
    normalize_abha_id,
    normalize_phone_number,
)
from memory import (  # noqa: E402
    MemoryServiceError,
    correct_medication,
    correct_memory,
    forget,
    get_context,
    operation_lock as memory_operation_lock,
    remember,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("swasthyasetu.api")
_memory_sync_executor = ThreadPoolExecutor(max_workers=8)
_memory_sync_futures: Dict[str, Future] = {}
_synced_memory_sync_keys = set()
_memory_sync_futures_lock = threading.Lock()
_MEMORY_SYNC_TIMEOUT_SECONDS = 4.0
_MEMORY_SYNC_RETRY_PAUSE_SECONDS = 0.5


def _memory_sync_future(
    idempotency_key: str, geniffy_space_id: str, payload_text: str
) -> tuple[Future, bool]:
    with _memory_sync_futures_lock:
        if idempotency_key in _synced_memory_sync_keys:
            completed = Future()
            completed.set_result(None)
            return completed, False
        future = _memory_sync_futures.get(idempotency_key)
        if future is not None:
            if not future.done():
                return future, False
            try:
                future.result()
                return future, False
            except Exception:
                pass
        future = _memory_sync_executor.submit(
            remember, geniffy_space_id, payload_text
        )
        _memory_sync_futures[idempotency_key] = future
        return future, True


def _remember_memory_sync_success(idempotency_key: str, future: Future) -> None:
    with _memory_sync_futures_lock:
        _synced_memory_sync_keys.add(idempotency_key)
        if _memory_sync_futures.get(idempotency_key) is future:
            _memory_sync_futures.pop(idempotency_key, None)


async def _try_geniffy_sync(
    idempotency_key: str,
    geniffy_space_id: str,
    payload_text: str,
    timeout_seconds: float = _MEMORY_SYNC_TIMEOUT_SECONDS,
    retries: int = 1,
) -> tuple[bool, int, str, bool]:
    attempts = 0
    last_error = "MemoryServiceError"
    for attempt in range(retries + 1):
        future, started = _memory_sync_future(
            idempotency_key, geniffy_space_id, payload_text
        )
        attempts += int(started)
        try:
            await asyncio.wait_for(
                asyncio.shield(asyncio.wrap_future(future)),
                timeout=max(0.01, timeout_seconds),
            )
            _remember_memory_sync_success(idempotency_key, future)
            return True, attempts, "", False
        except asyncio.TimeoutError:
            if future.done():
                try:
                    future.result()
                    _remember_memory_sync_success(idempotency_key, future)
                    return True, attempts, "", False
                except Exception as exc:
                    last_error = type(exc).__name__
            else:
                logger.warning(
                    "Geniffy sync timed out for event %s; retaining its in-flight request.",
                    idempotency_key,
                )
                return False, attempts, "TimeoutError", True
        except Exception as exc:
            last_error = type(exc).__name__
        logger.warning(
            "Geniffy sync attempt failed for event %s (%s).",
            idempotency_key,
            last_error,
        )
        if attempt < retries:
            await asyncio.sleep(_MEMORY_SYNC_RETRY_PAUSE_SECONDS)
    return False, attempts, last_error, False


async def _sync_outbox_item(
    item: Dict[str, Any], timeout_seconds: float
) -> str:
    if item["status"] != "pending":
        return item["status"]
    synced, attempts, error, in_flight = await _try_geniffy_sync(
        item["idempotency_key"],
        item["geniffy_space_id"],
        item["payload_text"],
        timeout_seconds=timeout_seconds,
        retries=0,
    )
    if synced:
        db.mark_memory_sync_synced(item["id"], attempts)
        with _memory_sync_futures_lock:
            _synced_memory_sync_keys.add(item["idempotency_key"])
        return "synced"
    db.mark_memory_sync_failed(
        item["id"], error, attempts, keep_pending=in_flight
    )
    return "pending" if in_flight else "failed"


async def _retry_memory_sync_item(item_id: int) -> None:
    item = db.get_memory_sync_item(item_id)
    if not item or item["status"] != "pending":
        return
    try:
        await _sync_outbox_item(item, _MEMORY_SYNC_TIMEOUT_SECONDS)
    except Exception as exc:
        logger.error(
            "Background Geniffy retry failed for outbox item %s (%s).",
            item_id,
            type(exc).__name__,
        )


async def _flush_patient_memory_sync(
    patient_phone: str, timeout_seconds: float = 3.0
) -> Dict[str, int]:
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout_seconds
    items = await asyncio.to_thread(
        db.list_memory_sync_items, patient_phone, "pending"
    )
    synced = 0
    failed = 0
    for item in items:
        remaining = deadline - loop.time()
        if remaining <= 0:
            break
        try:
            result = await asyncio.wait_for(
                _sync_outbox_item(item, remaining),
                timeout=remaining,
            )
        except asyncio.TimeoutError:
            break
        if result == "synced":
            synced += 1
        elif result == "failed":
            failed += 1
    return {"synced": synced, "failed": failed}


async def _persist_memory_sync_fallback(
    background_tasks: BackgroundTasks,
    patient_phone: str,
    geniffy_space_id: str,
    source_type: str,
    source_id: str,
    payload_text: str,
    attempts: int,
    error: str,
) -> Dict[str, Any]:
    item_id = await asyncio.to_thread(
        db.enqueue_memory_sync,
        patient_phone,
        geniffy_space_id,
        payload_text,
        source_type,
        source_id,
        attempts,
    )
    await asyncio.to_thread(
        db.mark_memory_sync_failed,
        item_id,
        error,
        0,
        True,
    )
    item = await asyncio.to_thread(db.get_memory_sync_item, item_id)
    if item and item["status"] == "pending":
        background_tasks.add_task(_retry_memory_sync_item, item_id)
        return {"id": item_id, "status": "queued"}
    return {
        "id": item_id,
        "status": "synced" if item and item["status"] == "synced" else "failed",
    }


async def _sync_or_queue_memory(
    background_tasks: BackgroundTasks,
    patient_phone: str,
    geniffy_space_id: str,
    source_type: str,
    source_id: str,
    payload_text: str,
) -> Dict[str, Any]:
    idempotency_key = "{}:{}".format(source_type, source_id)
    synced, attempts, error, _in_flight = await _try_geniffy_sync(
        idempotency_key,
        geniffy_space_id,
        payload_text,
    )
    if synced:
        return {"id": None, "status": "synced"}
    return await _persist_memory_sync_fallback(
        background_tasks,
        patient_phone,
        geniffy_space_id,
        source_type,
        source_id,
        payload_text,
        attempts,
        error,
    )


def _startup_db_init_and_seed() -> None:
    try:
        db.initialize_database()
        import seed_doctors

        removed = (
            db.remove_legacy_user_by_name("Sulekha Mitra")
            + db.remove_legacy_user_by_name("Nurse Example")
        )
        if (
            removed > 0
            or len(db.list_doctor_profiles()) < len(seed_doctors.DOCTOR_ROSTER)
            or len(db.list_pathlab_nurses()) < len(seed_doctors.PATHLAB_ROSTER)
        ):
            seed_doctors.seed_doctors()
    except Exception:
        logger.exception("Background startup DB init/seed failed")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    threading.Thread(
        target=_startup_db_init_and_seed,
        name="startup-db-init",
        daemon=True,
    ).start()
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
ALLOWED_DEPARTMENTS = set(DEPARTMENTS) | {"Pulmonology"}
ANCHOR_HOSPITALS = {
    "9000000011": "Burdwan District Hospital",
    "9000000012": "SSKM Hospital Kolkata",
}
MAX_SPECIALIST_EXAM_BYTES = 16 * 1024
MAX_CLINICAL_DOCUMENT_BYTES = 5 * 1024 * 1024


def _departments_match(left: Optional[str], right: Optional[str]) -> bool:
    norm_left = ai.normalize_department_name(left)
    norm_right = ai.normalize_department_name(right)
    return bool(norm_left and norm_right and norm_left.casefold() == norm_right.casefold())


def _format_specialist_exam_summary(exam: Optional[Dict[str, Any]]) -> str:
    if not isinstance(exam, dict) or not exam:
        return ""
    parts: List[str] = []
    for key, value in exam.items():
        if value is None or value == "" or value is False:
            continue
        label = str(key).replace("_", " ").strip()
        if isinstance(value, bool):
            parts.append(f"{label}: yes")
        else:
            parts.append(f"{label}: {value}")
    return "; ".join(parts[:16])
MAX_CLINICAL_DOCUMENT_COUNT = 6
ALLOWED_CLINICAL_DOCUMENT_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "application/pdf",
}
ALLOWED_AUDIO_TYPES = {
    "audio/webm",
    "audio/ogg",
    "audio/mp4",
    "audio/mpeg",
    "audio/mp3",
    "audio/wav",
    "audio/x-wav",
    "audio/aac",
    "audio/x-m4a",
    "video/webm",
}
MAX_AUDIO_BYTES = 10 * 1024 * 1024


class ConsentToggleRequest(BaseModel):
    granted: bool


class LinkAbhaRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    abha_id: str = Field(min_length=1, max_length=30)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    phone: str = Field(min_length=1, max_length=30)
    password: str = Field(min_length=1, max_length=200)


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    phone: str = Field(min_length=1, max_length=30)
    password: str = Field(min_length=8, max_length=200)
    role: Literal["patient", "doctor", "nurse"]
    hospital: Optional[str] = Field(default=None, max_length=200)
    department: Optional[str] = Field(default=None, max_length=100)
    reg_no: Optional[str] = Field(default=None, max_length=100)
    admin_code: Optional[str] = Field(default=None, max_length=200)
    abha_id: Optional[str] = Field(default=None, max_length=30)

    @model_validator(mode="after")
    def validate_role_details(self) -> "RegisterRequest":
        if self.role == "nurse" and not (self.department or "").strip():
            self.department = "Pathology Lab"
        required = (self.hospital, self.reg_no)
        if self.role == "doctor":
            required += (self.department,)
        if self.role in ("doctor", "nurse") and not all(
            value and value.strip() for value in required
        ):
            raise ValueError(
                "Clinical staff must provide a registration number and hospital; "
                "doctors must also provide a department."
            )
        if self.role == "patient" and any(
            value for value in (self.hospital, self.department, self.reg_no)
        ):
            raise ValueError("Patient accounts cannot specify clinical staff details.")
        if self.role in ("doctor", "nurse") and self.hospital not in HOSPITALS:
            raise ValueError("Choose a supported hospital for clinical staff registration.")
        if self.role == "doctor" and self.department not in DEPARTMENTS:
            raise ValueError("Choose a supported department for doctor registration.")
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
    referred_from_appointment_id: Optional[int] = Field(default=None, ge=1)
    assigned_doctor_phone: Optional[str] = Field(default=None, max_length=15)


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
    diagnosis: str = Field(default="", max_length=500)
    medicines: List[PrescriptionMedicine] = Field(default_factory=list, max_length=30)
    tests_ordered: bool = False
    ordered_tests: List[OrderedTest] = Field(default_factory=list, max_length=30)
    referred: bool = False
    referral_hospital: Optional[str] = Field(default=None, max_length=200)
    referral_department: Optional[str] = Field(default=None, max_length=100)
    referral_reason: Optional[str] = Field(default=None, max_length=1000)
    referred_to_department: Optional[str] = Field(default=None, max_length=100)
    referred_to_doctor_phone: Optional[str] = Field(default=None, max_length=15)
    specialist_exam_json: Optional[Dict[str, Any]] = None
    prescribed_meds: List[str] = Field(default_factory=list, max_length=30)
    allergies: List[str] = Field(default_factory=list, max_length=30)
    report_text: str = Field(default="", max_length=8000)

    @model_validator(mode="after")
    def validate_order_and_referral(self) -> "CompleteAppointmentRequest":
        if self.tests_ordered and not self.ordered_tests:
            raise ValueError("Add at least one test when tests are ordered.")
        test_names = [test.name.strip().casefold() for test in self.ordered_tests]
        if len(test_names) != len(set(test_names)):
            raise ValueError("Each diagnostic test can only be ordered once.")
        if self.referred and not all(
            (
                self.referral_hospital and self.referral_hospital.strip(),
                (self.referral_department or self.referred_to_department or "").strip(),
                self.referral_reason and self.referral_reason.strip(),
            )
        ):
            raise ValueError("A referral requires a hospital, department, and reason.")
        if self.specialist_exam_json is not None:
            encoded = json.dumps(self.specialist_exam_json, ensure_ascii=False)
            if len(encoded.encode("utf-8")) > MAX_SPECIALIST_EXAM_BYTES:
                raise ValueError("Specialist examination payload is too large.")
        return self


class LabParameterResult(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    value: str = Field(default="", max_length=300)
    unit: str = Field(default="", max_length=80)
    reference_range: str = Field(default="", max_length=160)
    low: Optional[float] = None
    high: Optional[float] = None


class LabResultDetail(BaseModel):
    test_name: str = Field(min_length=1, max_length=200)
    report_type: Optional[
        Literal["panel", "single_numeric", "qualitative", "imaging"]
    ] = None
    parameters: List[LabParameterResult] = Field(default_factory=list, max_length=100)
    value: str = Field(default="", max_length=300)
    unit: str = Field(default="", max_length=80)
    reference_range: str = Field(default="", max_length=160)
    findings: str = Field(default="", max_length=1000)
    impression: str = Field(default="", max_length=1000)
    recommendation: str = Field(default="", max_length=1000)

    @model_validator(mode="before")
    @classmethod
    def parse_line(cls, value: Any) -> Any:
        if not isinstance(value, str):
            return value
        parts = [part.strip() for part in value.split("|")]
        return {
            "test_name": parts[0] if parts else "",
            "value": parts[1] if len(parts) > 1 else "",
            "findings": parts[2] if len(parts) > 2 else "",
        }


class CompleteLabOrderRequest(BaseModel):
    checked_tests: List[str] = Field(min_length=1, max_length=30)
    result_summary: str = Field(default="", max_length=4000)
    result_details: List[LabResultDetail] = Field(default_factory=list, max_length=60)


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


def _appointment_response(
    appointment: Dict[str, Any],
    referral_bookings: Optional[Dict[int, int]] = None,
) -> Dict[str, Any]:
    result = dict(appointment)
    for field in ("extracted_keywords", "prescription_medicines", "ordered_tests"):
        try:
            result[field] = json.loads(result.get(field) or "[]")
        except (TypeError, json.JSONDecodeError):
            result[field] = []
    result["tests_ordered"] = bool(result.get("tests_ordered"))
    result["referred"] = bool(result.get("referred"))
    result["history_access_consent"] = bool(
        result.get("history_access_consent")
        if result.get("history_access_consent") is not None
        else True
    )
    raw_exam = result.get("specialist_exam_json")
    if isinstance(raw_exam, str):
        try:
            parsed_exam = json.loads(raw_exam)
            result["specialist_exam_json"] = parsed_exam if isinstance(parsed_exam, dict) else None
        except (TypeError, json.JSONDecodeError):
            result["specialist_exam_json"] = None
    elif not isinstance(raw_exam, dict):
        result["specialist_exam_json"] = None
    if result.get("assigned_doctor_phone"):
        assigned_profile = db.get_doctor_profile(str(result["assigned_doctor_phone"]))
        if assigned_profile:
            result["assigned_doctor_profile"] = assigned_profile
    if result.get("referred_to_doctor_phone"):
        referred_profile = db.get_doctor_profile(str(result["referred_to_doctor_phone"]))
        if referred_profile:
            result["referred_to_doctor_profile"] = referred_profile
    if result.get("completed_by_doctor"):
        completing_user = db.get_user(str(result["completed_by_doctor"]))
        if completing_user and completing_user.get("phone"):
            completing_profile = db.get_doctor_profile(str(completing_user["phone"]))
            if completing_profile:
                result["completed_by_doctor_profile"] = completing_profile
    appointment_id = result.get("id")
    if referral_bookings is not None and appointment_id is not None:
        booked_id = referral_bookings.get(int(appointment_id))
    elif result["referred"] and appointment_id is not None:
        booked_row = db.get_referral_booking(int(appointment_id))
        booked_id = int(booked_row["id"]) if booked_row else None
    else:
        booked_id = None
    result["referral_booked"] = booked_id is not None
    result["referral_booked_appointment_id"] = booked_id
    created_at = result.get("created_at")
    if hasattr(created_at, "isoformat"):
        result["created_at"] = created_at.isoformat()
    return result


def _document_response(document: Dict[str, Any]) -> Dict[str, Any]:
    result = {
        key: document.get(key)
        for key in (
            "id", "doc_type", "filename", "content_type", "hospital",
            "uploaded_by_name", "uploaded_by_role", "created_at",
        )
    }
    created_at = result.get("created_at")
    if hasattr(created_at, "isoformat"):
        result["created_at"] = created_at.isoformat()
    return result


def _iso_value(value: Any) -> str:
    return value.isoformat() if hasattr(value, "isoformat") else str(value or "")


def _appointment_with_documents(
    appointment: Dict[str, Any],
    referral_bookings: Optional[Dict[int, int]] = None,
) -> Dict[str, Any]:
    result = _appointment_response(appointment, referral_bookings=referral_bookings)
    documents = db.list_clinical_documents(appointment_id=appointment["id"])
    result["documents"] = [_document_response(item) for item in documents]
    return result


def _lab_order_with_documents(order: Dict[str, Any]) -> Dict[str, Any]:
    result = _lab_order_response(order)
    documents_by_id = {
        item["id"]: item
        for item in db.list_clinical_documents(lab_order_id=order["id"])
    }
    if order.get("appointment_id") is not None:
        documents_by_id.update(
            {
                item["id"]: item
                for item in db.list_clinical_documents(
                    appointment_id=order["appointment_id"]
                )
            }
        )
    documents = sorted(
        documents_by_id.values(),
        key=lambda item: (
            item.get("created_at").isoformat()
            if hasattr(item.get("created_at"), "isoformat")
            else str(item.get("created_at") or ""),
            item["id"],
        ),
        reverse=True,
    )
    result["documents"] = [_document_response(item) for item in documents]
    return result


def _lab_order_response(order: Dict[str, Any]) -> Dict[str, Any]:
    result = dict(order)
    for field in ("tests_requested", "result_details"):
        try:
            result[field] = json.loads(result.get(field) or "[]")
        except (TypeError, json.JSONDecodeError):
            result[field] = []
    for field in ("created_at", "completed_at"):
        value = result.get(field)
        if hasattr(value, "isoformat"):
            result[field] = value.isoformat()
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


async def _read_clinical_uploads(
    uploads: List[UploadFile],
) -> List[Dict[str, Any]]:
    if len(uploads) > MAX_CLINICAL_DOCUMENT_COUNT:
        raise HTTPException(
            status_code=400,
            detail="Upload no more than {} documents at a time.".format(
                MAX_CLINICAL_DOCUMENT_COUNT
            ),
        )
    documents = []
    for upload in uploads:
        content_type = upload.content_type or ""
        if content_type not in ALLOWED_CLINICAL_DOCUMENT_TYPES:
            raise HTTPException(
                status_code=400,
                detail="Upload a JPEG, PNG, WebP image or PDF.",
            )
        file_data = await upload.read(MAX_CLINICAL_DOCUMENT_BYTES + 1)
        if len(file_data) > MAX_CLINICAL_DOCUMENT_BYTES:
            raise HTTPException(
                status_code=400,
                detail="Each uploaded document must be 5 MB or smaller.",
            )
        if not file_data:
            raise HTTPException(status_code=400, detail="An uploaded document is empty.")
        raw_filename = (
            (upload.filename or "clinical-document")
            .replace("\\", "/")
            .rsplit("/", 1)[-1]
        )
        filename = re.sub(r"[^A-Za-z0-9._ -]", "_", raw_filename).strip(" .")[:150]
        documents.append(
            {
                "filename": filename or "clinical-document",
                "content_type": content_type,
                "file_data": file_data,
            }
        )
    return documents


async def _read_clinical_upload(
    upload: Optional[UploadFile],
) -> Optional[Dict[str, Any]]:
    if upload is None:
        return None
    documents = await _read_clinical_uploads([upload])
    return documents[0] if documents else None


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
    consent_granted = bool(
        appointment.get("history_access_consent")
        if appointment.get("history_access_consent") is not None
        else True
    )
    if not consent_granted:
        db.record_audit_log(
            patient_phone=patient["phone"],
            actor_user_id=user["user_id"],
            actor_name=user["display_name"],
            actor_role=user["role"],
            hospital=user.get("hospital"),
            action="brief_view",
            allowed=False,
            detail=f"Blocked: consent revoked for appointment #{appointment_id}",
        )
        raise HTTPException(
            status_code=403,
            detail="Patient has not consented to share past records for this visit.",
        )
    db.record_audit_log(
        patient_phone=patient["phone"],
        actor_user_id=user["user_id"],
        actor_name=user["display_name"],
        actor_role=user["role"],
        hospital=user.get("hospital"),
        action="brief_view",
        allowed=True,
        detail=f"Viewed 30s brief for appointment #{appointment_id}",
    )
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


def _normalized_lab_results(
    results: List[LabResultDetail],
) -> List[Dict[str, Any]]:
    normalized: List[Dict[str, Any]] = []
    for result in results:
        template = medical_catalog.get_test_template(result.test_name)
        report_type = result.report_type or (
            template["report_type"] if template else "panel"
        )
        definitions = template.get("parameters", []) if template else []
        parameters = []
        for index, parameter in enumerate(result.parameters):
            definition = next(
                (
                    item
                    for item in definitions
                    if item["name"].casefold() == parameter.name.casefold()
                ),
                definitions[index] if len(definitions) == 1 and index == 0 else None,
            )
            unit = parameter.unit or (definition["unit"] if definition else "")
            reference_range = parameter.reference_range or (
                definition["reference_range"] if definition else ""
            )
            low = parameter.low if parameter.low is not None else (
                definition.get("low") if definition else None
            )
            high = parameter.high if parameter.high is not None else (
                definition.get("high") if definition else None
            )
            reference = {"low": low, "high": high} if low is not None or high is not None else None
            flag = medical_catalog.compute_flag(
                parameter.value,
                reference,
            )
            parameters.append(
                {
                    "name": parameter.name.strip(),
                    "value": parameter.value.strip(),
                    "unit": unit,
                    "reference_range": reference_range,
                    "flag": flag,
                }
            )

        # Older clients submit one value/findings tuple per test; map it onto
        # the template's first parameter while retaining the legacy fields.
        if not parameters and (result.value.strip() or result.findings.strip()):
            definition = definitions[0] if definitions else None
            value = result.value.strip() or result.findings.strip()
            unit = result.unit or (definition["unit"] if definition else "")
            reference_range = result.reference_range or (
                definition["reference_range"] if definition else ""
            )
            parameters.append(
                {
                    "name": definition["name"] if definition else result.test_name,
                    "value": value,
                    "unit": unit,
                    "reference_range": reference_range,
                    "flag": medical_catalog.compute_flag(
                        result.value or result.findings,
                        (
                            {
                                "low": definition.get("low"),
                                "high": definition.get("high"),
                            }
                            if definition and (
                                definition.get("low") is not None
                                or definition.get("high") is not None
                            )
                            else None
                        ),
                    ),
                }
            )
        normalized.append(
            {
                "test_name": result.test_name.strip(),
                "report_type": report_type,
                "parameters": parameters,
                "findings": result.findings.strip(),
                "impression": result.impression.strip(),
                "recommendation": result.recommendation.strip(),
                "value": result.value.strip(),
                "unit": result.unit.strip(),
                "reference_range": result.reference_range.strip(),
            }
        )
    return normalized


@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/api/doctors")
def doctors(
    hospital: Optional[str] = Query(default=None, max_length=200),
    department: Optional[str] = Query(default=None, max_length=100),
) -> Dict[str, List[Dict[str, Any]]]:
    hospital_filter = hospital.strip() if hospital else None
    rows = db.list_doctor_profiles(
        hospital=hospital_filter,
        department=department.strip() if department else None,
    )
    pathlabs = db.list_pathlab_nurses(hospital=hospital_filter)
    public_fields = (
        "phone",
        "full_name",
        "hospital",
        "department",
        "qualifications",
        "registration_no",
        "council",
        "designation",
        "experience_years",
        "opd_schedule",
        "room_label",
        "sub_specialty",
        "languages",
        "is_specialist",
    )
    return {
        "doctors": [
            {key: row.get(key) for key in public_fields}
            for row in rows
        ],
        "pathlabs": pathlabs,
    }


@app.get("/api/reference/suggest")
async def reference_suggestions(
    type: Optional[Literal["medicine", "test", "disease"]] = Query(default=None),
    kind: Optional[Literal["medicine", "test", "disease"]] = Query(default=None),
    q: str = Query(default="", max_length=100),
    limit: int = Query(default=10, ge=1, le=20),
    department: Optional[str] = Query(default=None, max_length=100),
    user: Dict[str, Any] = Depends(current_user),
) -> Dict[str, Any]:
    del user
    if type and kind and type != kind:
        raise HTTPException(status_code=422, detail="type and kind must match")
    catalog_type = type or kind
    if not catalog_type:
        raise HTTPException(status_code=422, detail="type is required")
    return {
        "kind": catalog_type,
        "query": q,
        "items": await medical_catalog.suggest_with_fallback(
            catalog_type, q, limit=limit, department=department
        ),
    }


@app.get("/api/reference/test-template")
def reference_test_template(
    name: str = Query(min_length=1, max_length=100),
    user: Dict[str, Any] = Depends(current_user),
) -> Dict[str, Any]:
    del user
    template = medical_catalog.get_test_template(name)
    if not template:
        raise HTTPException(status_code=404, detail="No reference template found.")
    return {
        "template": template,
        "disclaimer": (
            "Reference ranges are illustrative and can vary by laboratory, method, "
            "age, sex, pregnancy status, and clinical context. A qualified clinician "
            "must verify each result before use."
        ),
    }


@app.post("/api/auth/login")
def login(request: LoginRequest) -> Dict[str, Any]:
    account = authenticate(request.phone, request.password)
    if not account:
        raise HTTPException(status_code=401, detail="Invalid phone number or password.")
    response: Dict[str, Any] = {
        "access_token": issue_token(account["user_id"]),
        "token_type": "bearer",
        "user_id": account["user_id"],
        "display_name": account["display_name"],
        "role": account["role"],
        "phone": account["phone"],
        "abha_id": account.get("abha_id"),
        "hospital": account.get("hospital"),
        "department": account.get("department"),
    }
    if account["role"] == "doctor" and account.get("phone"):
        doctor_profile = db.get_doctor_profile(account["phone"])
        if doctor_profile:
            response["doctor_profile"] = doctor_profile
    return response


@app.post("/api/auth/register", status_code=201)
def register(request: RegisterRequest) -> Dict[str, Any]:
    try:
        phone = normalize_phone_number(request.phone)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if request.role in ("doctor", "nurse"):
        code_variable = "DOCTOR_ADMIN_CODE" if request.role == "doctor" else "NURSE_ADMIN_CODE"
        fallback_code = (
            "SWASTHYA-DOC-2026"
            if request.role == "doctor"
            else "SWASTHYA-NURSE-2026"
        )
        if request.admin_code != (os.getenv(code_variable) or fallback_code):
            raise HTTPException(status_code=403, detail="Clinical staff registration code is invalid.")
    if db.get_user_by_phone(phone):
        raise HTTPException(status_code=409, detail="That phone number is already registered.")
    normalized_abha: Optional[str] = None
    if request.role == "patient" and request.abha_id and request.abha_id.strip():
        try:
            normalized_abha = normalize_abha_id(request.abha_id)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if db.get_user_by_abha(normalized_abha):
            raise HTTPException(status_code=409, detail="That ABHA ID is already linked to another account.")
    username = "phone_{}".format(phone)
    try:
        account = db.create_user(
            username=username,
            full_name=request.full_name.strip(),
            password_hash=hash_password(request.password),
            role=request.role,
            hospital=request.hospital.strip() if request.hospital else None,
            department=(
                request.department.strip()
                if request.department
                else "Pathology Lab" if request.role == "nurse" else None
            ),
            phone=phone,
            reg_no=(
                request.reg_no.strip()
                if request.role in ("doctor", "nurse") and request.reg_no
                else None
            ),
            geniffy_space_id="phone_{}".format(phone),
            abha_id=normalized_abha,
        )
    except db.UsernameAlreadyExists as exc:
        raise HTTPException(status_code=409, detail="That phone number is already registered.") from exc
    return {
        "access_token": issue_token(account["username"]),
        "token_type": "bearer",
        "user_id": account["username"],
        "display_name": account["full_name"],
        "role": account["role"],
        "phone": account["phone"],
        "abha_id": account.get("abha_id"),
        "hospital": account.get("hospital"),
        "department": account.get("department"),
    }


@app.post("/api/auth/abha")
def link_abha(
    request: LinkAbhaRequest, user: Dict[str, Any] = Depends(current_user)
) -> Dict[str, Any]:
    _require_role(user, "patient")
    try:
        normalized_abha = normalize_abha_id(request.abha_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    existing = db.get_user_by_abha(normalized_abha)
    if existing and existing["username"] != user["user_id"]:
        raise HTTPException(status_code=409, detail="That ABHA ID is already linked to another account.")
    updated = db.update_user_abha_id(user["user_id"], normalized_abha)
    return {
        "status": "linked",
        "abha_id": updated.get("abha_id") if updated else normalized_abha,
    }


@app.get("/api/auth/me")
def me(user: Dict[str, Any] = Depends(current_user)) -> Dict[str, Any]:
    result = dict(user)
    if result.get("role") == "doctor" and result.get("phone"):
        doctor_profile = db.get_doctor_profile(result["phone"])
        if doctor_profile:
            result["doctor_profile"] = doctor_profile
    return result


@app.post("/api/triage")
def triage(request: TriageRequest, user: Dict[str, Any] = Depends(current_user)) -> Dict[str, Any]:
    _require_role(user, "patient")
    try:
        return ai.triage_symptoms(request.symptoms, request.language)
    except ai.AIServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.post("/api/triage/transcribe")
async def transcribe_symptoms(
    audio: UploadFile = File(...),
    language: str = Form(default="en"),
    user: Dict[str, Any] = Depends(current_user),
) -> Dict[str, Any]:
    _require_role(user, "patient")
    base_mime = (audio.content_type or "audio/webm").split(";", 1)[0].strip().lower()
    if base_mime not in ALLOWED_AUDIO_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported audio format. Record with your microphone or upload WebM/WAV/MP3/M4A.",
        )
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Audio recording was empty.")
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=400, detail="Audio recording exceeds 10 MB limit.")
    try:
        return ai.transcribe_symptoms_audio(audio_bytes, base_mime, language)
    except ai.AIServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.post("/api/appointments", status_code=201)
def book_appointment(
    request: AppointmentRequest, user: Dict[str, Any] = Depends(current_user)
) -> Dict[str, Any]:
    _require_role(user, "patient")
    if request.hospital not in HOSPITALS:
        raise HTTPException(status_code=422, detail="Choose a supported hospital.")
    if request.department not in ALLOWED_DEPARTMENTS:
        raise HTTPException(status_code=422, detail="Choose a supported OPD department.")
    target_department = request.department
    assigned_doctor_phone = (
        request.assigned_doctor_phone.strip() if request.assigned_doctor_phone else None
    )
    if request.referred_from_appointment_id is not None:
        source = db.get_appointment(request.referred_from_appointment_id)
        if not source:
            raise HTTPException(status_code=404, detail="Source appointment not found.")
        if source["patient_username"] != user["user_id"]:
            raise HTTPException(
                status_code=403,
                detail="You can only book referrals from your own appointments.",
            )
        if not (
            source.get("referred")
            and (
                source.get("referral_hospital")
                or source.get("referral_department")
                or source.get("referred_to_department")
            )
        ):
            raise HTTPException(
                status_code=422,
                detail="The selected appointment does not have an active referral.",
            )
        if db.get_referral_booking(request.referred_from_appointment_id):
            raise HTTPException(
                status_code=409,
                detail="This referral OPD has already been booked.",
            )
        source_dept = source.get("referred_to_department") or source.get("referral_department")
        if source_dept in ALLOWED_DEPARTMENTS:
            target_department = source_dept
        if not assigned_doctor_phone and source.get("referred_to_doctor_phone"):
            assigned_doctor_phone = str(source["referred_to_doctor_phone"]).strip()
    try:
        appointment = db.create_appointment(
            {
                "patient_phone": user["phone"],
                "patient_username": user["user_id"],
                "patient_name": user["display_name"],
                "hospital": request.hospital,
                "department": target_department,
                "symptoms_raw": request.symptoms_raw.strip(),
                "extracted_keywords": json.dumps(request.extracted_keywords, ensure_ascii=False),
                "triage_summary": request.triage_summary.strip(),
                "referred_from_appointment_id": request.referred_from_appointment_id,
                "assigned_doctor_phone": assigned_doctor_phone,
            }
        )
    except Exception as exc:
        if (
            request.referred_from_appointment_id is not None
            and ("unique" in str(exc).lower() or "appointments_referred_from_unique_idx" in str(exc).lower())
        ):
            raise HTTPException(
                status_code=409,
                detail="This referral OPD has already been booked.",
            ) from exc
        raise
    return _appointment_response(appointment)


@app.get("/api/appointments")
def appointments(
    hospital: Optional[str] = None,
    user: Dict[str, Any] = Depends(current_user),
) -> Dict[str, List[Dict[str, Any]]]:
    if user["role"] == "patient":
        rows = db.list_appointments(patient_username=user["user_id"])
    elif user["role"] == "doctor":
        assigned_hospital = user.get("hospital")
        if hospital and hospital != assigned_hospital:
            raise HTTPException(
                status_code=403,
                detail="You can only view appointments at your assigned hospital.",
            )
        selected_hospital = assigned_hospital
        all_rows = db.list_appointments(hospital=selected_hospital, status="booked")
        doctor_phone = user.get("phone")
        doctor_profile = db.get_doctor_profile(doctor_phone) if doctor_phone else None
        doctor_department = (
            (doctor_profile or {}).get("department") or user.get("department")
        )
        is_anchor = bool(
            doctor_phone
            and ANCHOR_HOSPITALS.get(doctor_phone) == (selected_hospital or user.get("hospital"))
        )
        rows = []
        for row in all_rows:
            assigned_phone = row.get("assigned_doctor_phone")
            row_dept = row.get("department")
            if assigned_phone:
                if doctor_phone and assigned_phone == doctor_phone:
                    rows.append(row)
            elif row_dept:
                if _departments_match(row_dept, doctor_department):
                    rows.append(row)
            elif is_anchor:
                rows.append(row)
    else:
        raise HTTPException(status_code=403, detail="This action is not available for your account role.")
    referral_bookings = db.list_referral_bookings([row["id"] for row in rows])
    return {
        "appointments": [
            _appointment_with_documents(row, referral_bookings=referral_bookings)
            for row in rows
        ]
    }


@app.patch("/api/appointments/{appointment_id}/consent")
def update_appointment_consent(
    appointment_id: int,
    request: ConsentToggleRequest,
    user: Dict[str, Any] = Depends(current_user),
) -> Dict[str, Any]:
    _require_role(user, "patient")
    appointment = db.get_appointment(appointment_id)
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    if appointment["patient_username"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="You can only manage consent for your own visits.")
    updated = db.set_appointment_consent(appointment_id, request.granted)
    db.record_audit_log(
        patient_phone=user["phone"],
        actor_user_id=user["user_id"],
        actor_name=user["display_name"],
        actor_role=user["role"],
        hospital=appointment["hospital"],
        action="consent_granted" if request.granted else "consent_revoked",
        allowed=request.granted,
        detail=f"Appointment #{appointment_id} ({appointment['department']})",
    )
    return _appointment_response(updated or appointment)


@app.get("/api/audit-logs")
def audit_logs(user: Dict[str, Any] = Depends(current_user)) -> Dict[str, List[Dict[str, Any]]]:
    _require_role(user, "patient")
    return {"audit_logs": db.list_audit_logs(user["phone"], limit=30)}


@app.get("/api/patients/{patient_phone}/history")
async def patient_history(
    patient_phone: str,
    user: Dict[str, Any] = Depends(current_user),
) -> Dict[str, Any]:
    try:
        normalized_phone = normalize_phone_number(patient_phone)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    patient = db.get_user_by_phone(normalized_phone)
    if not patient or patient["role"] != "patient":
        raise HTTPException(status_code=404, detail="Patient account not found.")
    if user["role"] == "patient":
        if user["phone"] != normalized_phone:
            raise HTTPException(status_code=403, detail="You can only view your own clinical history.")
    elif user["role"] == "doctor":
        visits_at_hospital = db.list_appointments(
            patient_phone=normalized_phone,
            hospital=user.get("hospital"),
            status="booked",
        )
        if not visits_at_hospital:
            raise HTTPException(status_code=403, detail="This patient is outside your care.")
        has_consent = any(
            bool(
                visit.get("history_access_consent")
                if visit.get("history_access_consent") is not None
                else True
            )
            for visit in visits_at_hospital
        )
        if not has_consent:
            db.record_audit_log(
                patient_phone=normalized_phone,
                actor_user_id=user["user_id"],
                actor_name=user["display_name"],
                actor_role=user["role"],
                hospital=user.get("hospital"),
                action="history_view",
                allowed=False,
                detail="Blocked: patient revoked past-record consent",
            )
            raise HTTPException(
                status_code=403,
                detail="Patient has not consented to share past records for this visit.",
            )
        db.record_audit_log(
            patient_phone=normalized_phone,
            actor_user_id=user["user_id"],
            actor_name=user["display_name"],
            actor_role=user["role"],
            hospital=user.get("hospital"),
            action="history_view",
            allowed=True,
            detail="Viewed clinical history",
        )
    else:
        raise HTTPException(status_code=403, detail="This action is not available for your account role.")

    await _flush_patient_memory_sync(normalized_phone, timeout_seconds=3.0)
    appointments = db.list_appointments(
        patient_phone=normalized_phone,
        status="completed",
    )
    appointments.sort(
        key=lambda item: _iso_value(item.get("completed_at") or item.get("created_at")),
        reverse=True,
    )
    lab_orders = db.list_lab_orders(patient_phone=normalized_phone)
    lab_orders.sort(
        key=lambda item: _iso_value(item.get("completed_at") or item.get("created_at")),
        reverse=True,
    )
    all_documents = db.list_clinical_documents(patient_phone=normalized_phone)
    all_documents.sort(
        key=lambda item: (_iso_value(item.get("created_at")), item["id"]),
        reverse=True,
    )
    documents_by_appointment: Dict[int, List[Dict[str, Any]]] = {}
    documents_by_lab_order: Dict[int, List[Dict[str, Any]]] = {}
    for document in all_documents:
        if document.get("appointment_id") is not None:
            documents_by_appointment.setdefault(document["appointment_id"], []).append(document)
        if document.get("lab_order_id") is not None:
            documents_by_lab_order.setdefault(document["lab_order_id"], []).append(document)

    referral_bookings = db.list_referral_bookings([item["id"] for item in appointments])
    recent_visits = []
    for appointment in appointments:
        response = _appointment_response(appointment, referral_bookings=referral_bookings)
        doctor = db.get_user(appointment.get("completed_by_doctor") or "")
        recent_visits.append(
            {
                "appointment_id": appointment["id"],
                "hospital": appointment["hospital"],
                "department": appointment["department"],
                "doctor_name": doctor["full_name"] if doctor else appointment.get("completed_by_doctor"),
                "date": _iso_value(appointment.get("completed_at") or appointment.get("created_at")),
                "symptoms": appointment["symptoms_raw"],
                "diagnosis": appointment.get("diagnosis") or "",
                "doctor_notes": appointment.get("doctor_notes") or "",
                "specialist_exam_json": response.get("specialist_exam_json"),
                "prescription_medicines": response["prescription_medicines"],
                "ordered_tests": response["ordered_tests"],
                "referral": {
                    "referred": response["referred"],
                    "hospital": response.get("referral_hospital"),
                    "department": response.get("referral_department"),
                    "reason": response.get("referral_reason"),
                    "referral_booked": response["referral_booked"],
                    "referral_booked_appointment_id": response["referral_booked_appointment_id"],
                }
                if response["referred"]
                else None,
                "documents": [
                    _document_response(item)
                    for item in documents_by_appointment.get(appointment["id"], [])
                ],
            }
        )

    lab_reports = []
    for order in lab_orders:
        response = _lab_order_response(order)
        linked_documents = {
            item["id"]: item
            for item in documents_by_lab_order.get(order["id"], [])
        }
        linked_documents.update(
            {
                item["id"]: item
                for item in documents_by_appointment.get(order["appointment_id"], [])
            }
        )
        lab_reports.append(
            {
                "lab_order_id": order["id"],
                "appointment_id": order["appointment_id"],
                "status": order["status"],
                "tests": response["tests_requested"],
                "result_summary": order.get("result_summary") or "",
                "result_details": response["result_details"],
                "nurse_name": (
                    (db.get_user(order["completed_by_nurse"]) or {}).get("full_name")
                    if order.get("completed_by_nurse")
                    else None
                ),
                "hospital": order["hospital"],
                "date": _iso_value(order.get("completed_at") or order.get("created_at")),
                "documents": [
                    _document_response(item)
                    for item in sorted(
                        linked_documents.values(),
                        key=lambda item: _iso_value(item.get("created_at")),
                        reverse=True,
                    )
                ],
            }
        )

    memory_facts: List[Dict[str, Any]] = []
    try:
        memory_facts = get_context(patient["geniffy_space_id"])
    except MemoryServiceError as exc:
        raise _memory_failure(exc)
    allergy_values = []
    for fact in memory_facts:
        if isinstance(fact, str):
            fact_text = fact
        elif isinstance(fact, dict):
            fact_text = " ".join(
                str(fact[key])
                for key in ("text", "content", "fact", "statement", "quote")
                if fact.get(key)
            )
        else:
            fact_text = str(fact)
        for pattern in (
            r"(?:allergies recorded|known allergies recorded|allergies)\s*:\s*([^.\n]+)",
            r"(?:allergic to|allergy to)\s+([^.\n]+)",
        ):
            for match in re.finditer(pattern, fact_text, re.IGNORECASE):
                value = match.group(1).strip(" ;,")
                if value and not re.search(r"\b(not provided|none|no known)\b", value, re.I):
                    allergy_values.extend(part.strip() for part in re.split(r"[,;]", value) if part.strip())
    allergies = list(dict.fromkeys(allergy_values))

    recent_medicines = []
    seen_medicines = set()
    for visit in recent_visits:
        for medicine in visit["prescription_medicines"]:
            key = medicine.get("name", "").casefold().strip()
            if key and key not in seen_medicines:
                recent_medicines.append(medicine)
                seen_medicines.add(key)
            if len(recent_medicines) >= 10:
                break
        if len(recent_medicines) >= 10:
            break
    latest_visit = recent_visits[0] if recent_visits else None
    latest_completed_lab = next(
        (item for item in lab_reports if item["status"] == "completed"),
        None,
    )
    latest_referral = next(
        (item for item in recent_visits if item["referral"]),
        None,
    )
    highlights = {
        "allergies": allergies,
        "active_referral": (
            {
                "source_hospital": latest_referral["hospital"],
                "source_doctor": latest_referral["doctor_name"],
                **latest_referral["referral"],
            }
            if latest_referral
            else None
        ),
        "most_recent_visit": (
            {
                "date": latest_visit["date"],
                "hospital": latest_visit["hospital"],
                "department": latest_visit["department"],
                "doctor_name": latest_visit["doctor_name"],
                "diagnosis": latest_visit["diagnosis"],
                "doctor_notes": latest_visit["doctor_notes"],
            }
            if latest_visit
            else None
        ),
        "recent_medicines": recent_medicines,
        "latest_lab_report": latest_completed_lab,
    }
    return {
        "patient": {
            "phone": normalized_phone,
            "full_name": patient["full_name"],
            "abha_id": patient.get("abha_id"),
        },
        "latest_highlights": highlights,
        "recent_visits": recent_visits,
        "lab_reports": lab_reports,
        "documents": [_document_response(item) for item in all_documents],
        "geniffy_facts": memory_facts,
    }


@app.post("/api/appointments/{appointment_id}/complete")
async def finish_appointment(
    appointment_id: int,
    request: Request,
    background_tasks: BackgroundTasks,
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
    patient_account = db.get_user(appointment["patient_username"])
    if not patient_account:
        raise HTTPException(status_code=404, detail="Patient account not found.")

    uploads: List[UploadFile] = []
    if request.headers.get("content-type", "").startswith("multipart/form-data"):
        form = await request.form()
        raw_specialist_exam = form.get("specialist_exam_json")
        parsed_specialist_exam = (
            _parse_form_json(raw_specialist_exam) if raw_specialist_exam else None
        )
        if parsed_specialist_exam is not None and not isinstance(parsed_specialist_exam, dict):
            raise HTTPException(status_code=422, detail="Invalid specialist examination data.")
        try:
            payload = CompleteAppointmentRequest(
                consent=_form_bool(form.get("consent")),
                doctor_notes=str(form.get("doctor_notes") or form.get("visit_notes") or ""),
                visit_notes=str(form.get("visit_notes") or ""),
                diagnosis=str(form.get("diagnosis") or ""),
                medicines=_parse_form_json(form.get("medicines")),
                tests_ordered=_form_bool(form.get("tests_ordered")),
                ordered_tests=_parse_form_json(form.get("ordered_tests")),
                referred=_form_bool(form.get("referred")),
                referral_hospital=str(form.get("referral_hospital") or "") or None,
                referral_department=str(form.get("referral_department") or "") or None,
                referral_reason=str(form.get("referral_reason") or "") or None,
                referred_to_department=str(form.get("referred_to_department") or "") or None,
                referred_to_doctor_phone=str(form.get("referred_to_doctor_phone") or "") or None,
                specialist_exam_json=parsed_specialist_exam,
                prescribed_meds=_parse_form_list(form.get("prescribed_meds")),
                allergies=_parse_form_list(form.get("allergies")),
                report_text=str(form.get("report_text") or ""),
            )
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail="Invalid visit completion details.") from exc
        supplied_files = list(form.getlist("files")) + list(form.getlist("file"))
        uploads = [
            item
            for item in supplied_files
            if hasattr(item, "read") and getattr(item, "filename", None)
        ]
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
    referred_dept = (
        payload.referred_to_department or payload.referral_department or ""
    ).strip() or None
    referred_doc_phone = (payload.referred_to_doctor_phone or "").strip() or None
    if payload.referred:
        if payload.referral_hospital not in HOSPITALS:
            raise HTTPException(status_code=422, detail="Choose a supported referral hospital.")
        if referred_dept not in ALLOWED_DEPARTMENTS:
            raise HTTPException(status_code=422, detail="Choose a supported referral department.")
        if referred_doc_phone:
            target_doc = db.get_doctor_profile(referred_doc_phone)
            if not target_doc or target_doc["hospital"] != payload.referral_hospital:
                raise HTTPException(
                    status_code=422,
                    detail="Selected specialist does not match the referral hospital.",
                )
    upload_data = await _read_clinical_uploads(uploads)

    facts = [
        "Clinician-submitted OPD visit record.",
        "Hospital: {}.".format(appointment["hospital"]),
        "Department: {}.".format(appointment["department"]),
        "Visit date: {}.".format(appointment["created_at"]),
    ]
    diagnosis = payload.diagnosis.strip()
    if diagnosis:
        facts.append("Clinician-recorded diagnosis: {}.".format(diagnosis))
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
            "Diagnostic tests ordered to Pathlab at {}: {}.".format(
                appointment["hospital"],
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
            "Active referral: {} / {}{}. Reason: {}.".format(
                payload.referral_hospital,
                referred_dept,
                f" (Specialist phone: {referred_doc_phone})" if referred_doc_phone else "",
                payload.referral_reason.strip(),
            )
        )
    specialist_summary = _format_specialist_exam_summary(payload.specialist_exam_json)
    if specialist_summary:
        facts.append("Specialist examination findings: {}.".format(specialist_summary))
    if report_details:
        facts.append("Uploaded report details reviewed for this visit: {}.".format(report_details))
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
        "referral_department": referred_dept if payload.referred else None,
        "referral_reason": payload.referral_reason.strip() if payload.referred else None,
        "referred_to_department": referred_dept if payload.referred else None,
        "referred_to_doctor_phone": referred_doc_phone if payload.referred else None,
        "specialist_exam_json": (
            json.dumps(payload.specialist_exam_json, ensure_ascii=False)
            if payload.specialist_exam_json is not None
            else None
        ),
        "diagnosis": diagnosis or None,
        "doctor_notes": doctor_notes or None,
        "completed_by_doctor": user["user_id"],
    }
    if payload.tests_ordered and payload.ordered_tests:
        completion["lab_order"] = {
            "appointment_id": appointment_id,
            "patient_phone": appointment.get("patient_phone") or patient_account["phone"],
            "patient_name": appointment["patient_name"],
            "hospital": appointment["hospital"],
            "ordered_by_doctor": user["display_name"],
            "tests_requested": json.dumps(
                [test.model_dump() for test in payload.ordered_tests],
                ensure_ascii=False,
            ),
            "instructions": "; ".join(
                "{}: {}".format(test.name.strip(), test.instructions.strip())
                for test in payload.ordered_tests
                if test.instructions.strip()
            ),
        }
    if upload_data:
        completion["documents"] = [
            {
                "patient_phone": appointment.get("patient_phone") or patient_account["phone"],
                "doc_type": "prescription",
                "appointment_id": appointment_id,
                "lab_order_id": None,
                "hospital": appointment["hospital"],
                "uploaded_by_name": user["display_name"],
                "uploaded_by_role": "doctor",
                **item,
            }
            for item in upload_data
        ]
    completed = db.complete_appointment(appointment_id, completion)
    if not completed:
        raise HTTPException(status_code=409, detail="Appointment is no longer booked.")
    memory_sync = await _sync_or_queue_memory(
        background_tasks,
        appointment.get("patient_phone") or patient_account["phone"],
        patient_account["geniffy_space_id"],
        "appointment",
        str(appointment_id),
        "\n".join(facts),
    )
    return {
        "appointment": _appointment_with_documents(completed),
        "status": "completed",
        "memory_sync_status": memory_sync["status"],
        "memory_sync": memory_sync,
        "message": (
            "Visit facts saved and synced to Geniffy."
            if memory_sync["status"] == "synced"
            else "Visit saved; Geniffy memory is syncing in the background."
        ),
    }


@app.get("/api/lab-orders")
def lab_orders(
    hospital: Optional[str] = None,
    status: Optional[Literal["pending", "completed"]] = None,
    patient_phone: Optional[str] = None,
    user: Dict[str, Any] = Depends(current_user),
) -> Dict[str, List[Dict[str, Any]]]:
    if user["role"] == "patient":
        rows = db.list_lab_orders(patient_phone=user["phone"])
    elif user["role"] == "nurse":
        assigned_hospital = user.get("hospital")
        if hospital and hospital != assigned_hospital:
            raise HTTPException(
                status_code=403,
                detail="You can only view lab orders at your assigned hospital.",
            )
        rows = db.list_lab_orders(hospital=assigned_hospital, status=status)
    elif user["role"] == "doctor":
        if not patient_phone:
            raise HTTPException(status_code=422, detail="Provide the patient's phone number.")
        try:
            normalized_phone = normalize_phone_number(patient_phone)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        active_visits = db.list_appointments(
            patient_phone=normalized_phone,
            hospital=user.get("hospital"),
            status="booked",
        )
        if not active_visits:
            raise HTTPException(status_code=403, detail="This patient is outside your care queue.")
        rows = db.list_lab_orders(patient_phone=normalized_phone)
    else:
        raise HTTPException(status_code=403, detail="This action is not available for your account role.")
    return {"lab_orders": [_lab_order_with_documents(row) for row in rows]}


@app.post("/api/lab-orders/{order_id}/complete")
async def finish_lab_order(
    order_id: int,
    request: Request,
    background_tasks: BackgroundTasks,
    user: Dict[str, Any] = Depends(current_user),
) -> Dict[str, Any]:
    _require_role(user, "nurse")
    order = db.get_lab_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Lab order not found.")
    if order["hospital"] != user.get("hospital"):
        raise HTTPException(status_code=403, detail="This order is outside your Pathlab.")
    if order["status"] != "pending":
        raise HTTPException(status_code=409, detail="This lab order is already completed.")

    uploads: List[UploadFile] = []
    if request.headers.get("content-type", "").startswith("multipart/form-data"):
        form = await request.form()
        try:
            payload = CompleteLabOrderRequest(
                checked_tests=_parse_form_list(form.get("checked_tests")),
                result_summary=str(form.get("result_summary") or ""),
                result_details=_parse_form_json(form.get("result_details")),
            )
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail="Invalid lab result details.") from exc
        supplied_files = list(form.getlist("files")) + list(form.getlist("file"))
        uploads = [
            item
            for item in supplied_files
            if hasattr(item, "read") and getattr(item, "filename", None)
        ]
    else:
        try:
            payload = CompleteLabOrderRequest.model_validate(await request.json())
        except (ValidationError, json.JSONDecodeError) as exc:
            raise HTTPException(status_code=422, detail="Invalid lab result details.") from exc

    try:
        requested = json.loads(order["tests_requested"] or "[]")
    except (TypeError, json.JSONDecodeError):
        requested = []
    requested_names = [
        item.get("name", "").strip() if isinstance(item, dict) else str(item).strip()
        for item in requested
    ]
    requested_by_case = {name.casefold(): name for name in requested_names if name}
    confirmed = [name.strip() for name in payload.checked_tests if name.strip()]
    if (
        len(confirmed) != len(requested_by_case)
        or {name.casefold() for name in confirmed} != set(requested_by_case)
    ):
        raise HTTPException(status_code=422, detail="Confirm every requested test before publishing.")
    allowed_names = set(requested_by_case)
    if any(item.test_name.strip().casefold() not in allowed_names for item in payload.result_details):
        raise HTTPException(status_code=422, detail="Result details must match an ordered test.")

    details = list(payload.result_details)
    summary = payload.result_summary.strip()
    patient = db.get_user_by_phone(order["patient_phone"])
    if not patient:
        raise HTTPException(status_code=404, detail="Patient account not found.")
    upload_data = await _read_clinical_uploads(uploads)

    if not summary and not any(
        item.value.strip() or item.findings.strip()
        for item in details
    ) and not upload_data:
        raise HTTPException(
            status_code=422,
            detail="Provide a result summary or at least one result value/finding.",
        )
    normalized_results = _normalized_lab_results(details)
    detail_payload = {
        "checked_tests": [requested_by_case[name.casefold()] for name in confirmed],
        "results": normalized_results,
    }
    report_lines = [
        "Verified Pathlab report.",
        "Hospital: {}.".format(order["hospital"]),
        "Report date: {}.".format(Date.today().isoformat()),
        "Completed tests: {}.".format(", ".join(detail_payload["checked_tests"])),
    ]
    if summary:
        report_lines.append("Result summary: {}.".format(summary))
    for test_name in detail_payload["checked_tests"]:
        matching_details = [
            item for item in details
            if item.test_name.strip().casefold() == test_name.casefold()
        ]
        matching_normalized = [
            item
            for item in normalized_results
            if item["test_name"].casefold() == test_name.casefold()
        ]
        result_text_parts = []
        for item in matching_normalized:
            for parameter in item["parameters"]:
                result_text_parts.append(
                    "{}: {}{} (reference {}; {})".format(
                        parameter["name"],
                        parameter["value"],
                        " " + parameter["unit"] if parameter["unit"] else "",
                        parameter["reference_range"] or "not specified",
                        parameter["flag"],
                    )
                )
            for key, label in (
                ("findings", "Findings"),
                ("impression", "Impression"),
                ("recommendation", "Recommendation"),
            ):
                if item[key]:
                    result_text_parts.append("{}: {}".format(label, item[key]))
        for item in matching_details:
            if item.findings.strip() and not any(
                normalized_item["findings"] for normalized_item in matching_normalized
            ):
                result_text_parts.append("Findings: {}".format(item.findings.strip()))
        result_text = "; ".join(result_text_parts)
        report_lines.append(
            "Lab test: {} on {} at {}.{}".format(
                test_name,
                Date.today().isoformat(),
                order["hospital"],
                " " + result_text if result_text else "",
            )
        )
    completed = db.complete_lab_order(
        order_id,
        {
            "result_summary": summary,
            "result_details": json.dumps(detail_payload, ensure_ascii=False),
            "report_image_name": ", ".join(item["filename"] for item in upload_data) or None,
            "completed_by_nurse": user["user_id"],
            **(
                {
                    "documents": [
                        {
                            "patient_phone": order["patient_phone"],
                            "doc_type": "lab_report",
                            "appointment_id": order["appointment_id"],
                            "lab_order_id": order_id,
                            "hospital": order["hospital"],
                            "uploaded_by_name": user["display_name"],
                            "uploaded_by_role": "nurse",
                            **item,
                        }
                        for item in upload_data
                    ]
                }
                if upload_data
                else {}
            ),
        },
    )
    if not completed:
        raise HTTPException(status_code=409, detail="Lab order is no longer pending.")
    memory_sync = await _sync_or_queue_memory(
        background_tasks,
        order["patient_phone"],
        patient["geniffy_space_id"],
        "lab_order",
        str(order_id),
        "\n".join(report_lines),
    )
    return {
        "lab_order": _lab_order_with_documents(completed),
        "status": "completed",
        "memory_sync_status": memory_sync["status"],
        "memory_sync": memory_sync,
        "message": (
            "Verified report saved and synced to Geniffy."
            if memory_sync["status"] == "synced"
            else "Report saved to the patient profile; Geniffy memory is syncing in the background."
        ),
    }


@app.get("/api/documents/{doc_id}")
def get_clinical_document(
    doc_id: int,
    user: Dict[str, Any] = Depends(current_user),
) -> Response:
    document = db.get_clinical_document(doc_id)
    if not document:
        raise HTTPException(status_code=404, detail="Clinical document not found.")
    if user["role"] == "patient":
        authorized = document["patient_phone"] == user["phone"]
    elif user["role"] == "doctor":
        authorized = bool(
            db.list_appointments(
                patient_phone=document["patient_phone"],
                hospital=user.get("hospital"),
                status="booked",
            )
        )
    elif user["role"] == "nurse":
        orders = db.list_lab_orders(
            patient_phone=document["patient_phone"],
            hospital=user.get("hospital"),
        )
        authorized = any(
            order["id"] == document.get("lab_order_id")
            or order["appointment_id"] == document.get("appointment_id")
            for order in orders
        )
    else:
        authorized = False
    if not authorized:
        raise HTTPException(status_code=403, detail="You are not authorized to view this document.")
    filename = document["filename"]
    disposition = "inline; filename=\"{}\"; filename*=UTF-8''{}".format(
        filename.replace('"', "_"),
        quote(filename, safe=""),
    )
    return Response(
        content=bytes(document["file_data"]),
        media_type=document["content_type"],
        headers={"Content-Disposition": disposition},
    )


@app.get("/api/hospitals")
def hospitals(user: Dict[str, str] = Depends(current_user)) -> Dict[str, List[str]]:
    return {"hospitals": HOSPITALS}


@app.post("/api/visits")
async def save_visit(
    request: VisitRequest,
    background_tasks: BackgroundTasks,
    user: Dict[str, str] = Depends(current_user),
) -> Dict[str, Any]:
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
    memory_sync = await _sync_or_queue_memory(
        background_tasks,
        user["phone"],
        _memory_id(user),
        "appointment",
        "patient-visit:{}".format(uuid.uuid4().hex),
        note,
    )
    return {
        "status": "saved",
        "message": "Verified visit saved to private patient memory.",
        "memory_sync_status": memory_sync["status"],
        "memory_sync": memory_sync,
    }


@app.post("/api/memory-sync/retry")
async def retry_memory_sync(
    user: Dict[str, Any] = Depends(current_user),
) -> Dict[str, Any]:
    _require_role(user, "patient")
    patient_phone = user["phone"]
    await asyncio.to_thread(db.retry_failed_memory_sync, patient_phone)
    result = await _flush_patient_memory_sync(patient_phone, timeout_seconds=3.0)
    pending = await asyncio.to_thread(
        db.list_memory_sync_items, patient_phone, "pending"
    )
    return {
        "status": "queued" if pending else "synced",
        "synced": result["synced"],
        "pending": len(pending),
    }


@app.post("/api/brief")
async def load_brief(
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
        patient_phone = user["phone"]
        brief_hospital = request.hospital
    if user["role"] == "doctor":
        patient_phone = patient["phone"]
        doctor_profile = db.get_doctor_profile(user.get("phone") or "") if user.get("phone") else None
        brief_department = (doctor_profile or {}).get("department") or user.get("department")
    else:
        brief_department = None
    await _flush_patient_memory_sync(patient_phone, timeout_seconds=3.0)
    try:
        sig = inspect.signature(ai.generate_brief)
        if "department" in sig.parameters:
            result = ai.generate_brief(
                memory_id,
                request.reason,
                brief_hospital,
                request.language,
                department=brief_department,
            )
        else:
            result = ai.generate_brief(
                memory_id, request.reason, brief_hospital, request.language
            )
        if isinstance(result, dict) and "specialty_lens" not in result:
            normalized_lens = ai.normalize_department_name(brief_department) or "General"
            result = {
                **result,
                "brief_department": normalized_lens,
                "specialty_lens": normalized_lens,
            }
        return result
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
async def continue_care(
    request: ContinueRequest,
    background_tasks: BackgroundTasks,
    user: Dict[str, str] = Depends(current_user),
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
    memory_sync = await _sync_or_queue_memory(
        background_tasks,
        user["phone"],
        _memory_id(user),
        "appointment",
        "patient-continue:{}".format(uuid.uuid4().hex),
        note,
    )
    return {
        "status": "saved",
        "message": "The reviewed item was added to patient memory.",
        "memory_sync_status": memory_sync["status"],
        "memory_sync": memory_sync,
    }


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
        memory_id = _memory_id(user)
        with memory_operation_lock:
            db.cancel_memory_sync_for_space(memory_id)
            forget(memory_id)
        return {"status": "forgotten", "message": "Patient memory history was deleted."}
    except MemoryServiceError as exc:
        raise _memory_failure(exc)
