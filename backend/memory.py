"""The only Geniffy integration point. All patient data is isolated by user space."""

import logging
import os
import re
import threading
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Union

from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

from geniffy import Geniffy  # noqa: E402

logger = logging.getLogger("swasthyasetu.memory")

_client_error: Optional[Exception] = None
try:
    client = Geniffy()
except Exception as exc:  # Keep the API bootable so setup errors surface on use.
    client = None
    _client_error = exc
    logger.error("Geniffy client initialization failed: %s", exc)
_identified_spaces = set()
_identity_lock = threading.Lock()
operation_lock = threading.RLock()


class MemoryServiceError(RuntimeError):
    """A Geniffy operation failed; the API translates this to a safe response."""


def _ready_client() -> Any:
    if client is None:
        raise MemoryServiceError(
            "Geniffy is not configured. Add GENIFFY_API_KEY to backend/.env and restart."
        ) from _client_error
    return client


def _call(operation: str, callback: Any) -> Any:
    try:
        return callback()
    except Exception as exc:
        request_id = getattr(exc, "request_id", None)
        if request_id:
            logger.error("Geniffy %s failed; X-Request-ID=%s", operation, request_id)
        else:
            logger.error("Geniffy %s failed (%s)", operation, type(exc).__name__)
        raise MemoryServiceError(
            "Patient memory could not be accessed. Check the Geniffy configuration and try again."
        ) from exc


def space_for(user_id: str) -> Any:
    space_name = (
        user_id
        if user_id.startswith(("user_", "phone_"))
        else "user_{}".format(user_id)
    )
    patient_memory = _call("space lookup", lambda: _ready_client().space(space_name))
    with _identity_lock:
        if space_name not in _identified_spaces:
            patient_name = user_id.replace("_", " ").strip().title()
            _call(
                "identify patient space",
                lambda: patient_memory.set_person(
                    patient_name,
                    about="Patient whose clinician-verified continuity-of-care notes are held in this private space.",
                ),
            )
            _identified_spaces.add(space_name)
    return patient_memory


def recall(user_id: str, cue: str) -> str:
    result = _call(
        "briefing",
        lambda: space_for(user_id).briefing(cue=cue),
    )
    text = result if isinstance(result, str) else str(result or "")
    return text.strip() or "Nothing is known about this patient yet."


def scrub_pii_for_memory(text: str) -> str:
    """Strip phone numbers, 14-digit ABHA IDs, and emails before sending clinical notes to Geniffy."""
    cleaned = re.sub(
        r"\b\d{2}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b",
        "[REDACTED-ABHA]",
        text,
    )
    cleaned = re.sub(
        r"(?:\+?91[-\s]?)?\b[6-9]\d{9}\b",
        "[REDACTED-PHONE]",
        cleaned,
    )
    cleaned = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "[REDACTED-EMAIL]",
        cleaned,
    )
    return cleaned


def remember(user_id: str, record_text: str) -> Any:
    if not record_text.strip():
        raise ValueError("A verified clinical record is required.")
    scrubbed_text = scrub_pii_for_memory(record_text)
    with operation_lock:
        return _call(
            "add memory",
            lambda: space_for(user_id).memories.add(
                messages=[{"role": "user", "content": scrubbed_text}]
            ),
        )


def correct_memory(user_id: str, memory_id: str, corrected_text: str) -> Any:
    if not corrected_text.strip():
        raise ValueError("A correction is required.")
    scrubbed_text = scrub_pii_for_memory(corrected_text)
    try:
        normalized_id: Union[int, str] = int(memory_id)
    except (TypeError, ValueError):
        normalized_id = memory_id
    return _call(
        "correct memory",
        lambda: space_for(user_id).memories.correct(normalized_id, scrubbed_text),
    )


def _as_value(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(key): _as_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_as_value(item) for item in value]
    if hasattr(value, "model_dump"):
        return _as_value(value.model_dump())
    if hasattr(value, "__dict__"):
        return {
            key: _as_value(item)
            for key, item in vars(value).items()
            if not key.startswith("_")
        }
    return str(value)


def get_context(user_id: str) -> List[Dict[str, Any]]:
    def list_memories() -> List[Dict[str, Any]]:
        memories: Iterable[Any] = space_for(user_id).memories.iter()
        return [_as_value(item) for item in memories]

    return _call("list memories", list_memories)


def correct_medication(user_id: str, medication: str, corrected_text: str) -> Any:
    """Resolve a medicine mention to a stored memory, then correct that fact."""
    memories = get_context(user_id)
    target = medication.casefold().strip()
    matches = []
    for item in memories:
        item_text = " ".join(
            str(value)
            for key, value in item.items()
            if key.lower() in ("text", "content", "fact", "statement", "quote", "name")
        )
        if target and target in item_text.casefold():
            memory_id = item.get("id", item.get("memory_id", item.get("memoryId")))
            if memory_id is not None:
                matches.append(memory_id)
    if not matches:
        raise LookupError("No matching stored medication memory was found to correct.")
    if len(matches) > 1:
        raise LookupError("More than one matching medication memory was found; use the Memory Vault.")
    return correct_memory(user_id, str(matches[0]), corrected_text)


def forget(user_id: str) -> Any:
    space_name = (
        user_id
        if user_id.startswith(("user_", "phone_"))
        else "user_{}".format(user_id)
    )
    with operation_lock:
        result = _call("forget space", lambda: _ready_client().forget_space(space_name))
        with _identity_lock:
            _identified_spaces.discard(space_name)
        return result


def run_geniffy_smoke_test() -> str:
    """Run the live SDK smoke test in an isolated, automatically-erased space."""
    import uuid

    test_space = "swasthyasetu_test_{}".format(uuid.uuid4().hex)
    test_client = _ready_client()
    mem = _call("smoke-test space", lambda: test_client.space(test_space))
    _call(
        "smoke-test patient identity",
        lambda: mem.set_person("SwasthyaSetu Smoke Test Patient"),
    )
    note = (
        "Clinical test record: patient has a Penicillin allergy. "
        "A Complete Blood Count (CBC) was performed at Burdwan District Hospital."
    )
    try:
        source = _call(
            "smoke-test add",
            lambda: mem.memories.add(messages=[{"role": "user", "content": note}]),
        )
        completed_source = _call("smoke-test source wait", lambda: mem.sources.wait(source.id))
        if completed_source.status != "learned":
            raise AssertionError(
                "Geniffy did not finish learning the sample note (status: {}).".format(
                    completed_source.status
                )
            )
        briefing = _call(
            "smoke-test briefing",
            lambda: mem.briefing(cue="Penicillin allergy and recent CBC"),
        )
        normalized = str(briefing).lower()
        if "penicillin" not in normalized or "cbc" not in normalized:
            raise AssertionError("Geniffy briefing did not retrieve the allergy and CBC.")
        return str(briefing)
    finally:
        _call("smoke-test cleanup", lambda: test_client.forget_space(test_space))
