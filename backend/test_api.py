"""Offline tests for authentication and the consent boundary."""

from fastapi.testclient import TestClient

import main
from main import app

client = TestClient(app)
DEMO_PHONES = {
    "rahul_das": "9000000001",
    "anita_roy": "9000000002",
    "dr_burdwan": "9000000011",
    "dr_sskm": "9000000012",
}


def _token(identity="rahul_das", password="demo123"):
    response = client.post(
        "/api/auth/login",
        json={"phone": DEMO_PHONES.get(identity, identity), "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_login_issues_identity_bound_to_verified_token():
    token = _token()
    response = client.get(
        "/api/auth/me?user_id=anita_roy",
        headers={"Authorization": "Bearer {}".format(token)},
    )
    assert response.status_code == 200
    assert response.json()["user_id"] == "rahul_das"


def test_invalid_credentials_are_rejected():
    response = client.post(
        "/api/auth/login",
        json={"phone": "9000000001", "password": "not-the-demo-password"},
    )
    assert response.status_code == 401


def test_visit_write_requires_explicit_consent():
    response = client.post(
        "/api/visits",
        headers={"Authorization": "Bearer {}".format(_token())},
        json={
            "consent": False,
            "hospital": "Burdwan District Hospital",
            "visit_date": "2026-12-13",
            "diagnosis": "Clinician-entered demo diagnosis",
            "medicines": [],
            "allergies": [],
            "tests": [],
        },
    )
    assert response.status_code == 403


def test_visit_payload_accepts_iso_dates_optional_dose_and_tests(monkeypatch):
    response = client.post(
        "/api/visits",
        headers={"Authorization": "Bearer {}".format(_token())},
        json={
            "consent": True,
            "hospital": "Burdwan District Hospital",
            "visit_date": "2026-12-13",
            "diagnosis": "Clinician-entered demo diagnosis",
            "medicines": [{"name": "Example medicine"}],
            "allergies": ["Penicillin"],
            "tests": [
                {
                    "name": "CBC",
                    "date": "2026-12-13",
                    "result": "Clinician-entered demo result",
                }
            ],
        },
    )
    assert response.status_code == 200
    memory_sync = response.json()["memory_sync"]
    assert memory_sync["status"] == "synced"
    assert main.db.list_memory_sync_items("9000000001") == []


def test_forgetting_memory_cancels_queued_geniffy_writes(monkeypatch):
    space_id = "user_rahul_das"
    outbox_id = main.db.enqueue_memory_sync(
        "9000000001",
        space_id,
        "A pending clinical note.",
        "appointment",
        "forget-check",
    )
    monkeypatch.setattr(main, "forget", lambda _space_id: None)
    response = client.request(
        "DELETE",
        "/api/memory",
        headers={"Authorization": "Bearer {}".format(_token())},
        json={"confirmation": "FORGET"},
    )
    assert response.status_code == 200
    cancelled = main.db.get_memory_sync_item(outbox_id)
    assert cancelled["status"] == "failed"
    assert cancelled["payload_text"] == ""


def test_clash_check_route_alias_uses_proposal_checker(monkeypatch):
    monkeypatch.setattr(
        main.ai,
        "check_proposal",
        lambda *args: {
            "alerts": [],
            "safe_to_proceed": True,
            "rationale": "No conflict found in the supplied test memory.",
            "memory_text": "Nothing is known about this patient yet.",
        },
    )
    response = client.post(
        "/api/check-proposal",
        headers={"Authorization": "Bearer {}".format(_token())},
        json={
            "proposal": "Example medicine",
            "kind": "medicine",
            "reason": "Routine follow-up",
            "language": "en",
        },
    )
    assert response.status_code == 200
    assert response.json()["safe_to_proceed"] is True


def test_brief_route_uses_brief_generator(monkeypatch):
    monkeypatch.setattr(
        main.ai,
        "generate_brief",
        lambda *args: {
            "allergies": [],
            "medications": [],
            "recent_tests": [],
            "summary": "No verified history is available. Confirm details with the patient.",
            "source_notes": "No known facts.",
            "memory_text": "Nothing is known about this patient yet.",
        },
    )
    response = client.post(
        "/api/brief",
        headers={"Authorization": "Bearer {}".format(_token())},
        json={
            "reason": "Routine follow-up",
            "hospital": "Burdwan District Hospital",
            "language": "en",
        },
    )
    assert response.status_code == 200
    assert isinstance(response.json()["summary"], str)


def test_brief_route_exposes_rate_limit_message(monkeypatch):
    def raise_rate_limit(*args):
        raise main.ai.AIServiceError("Rate limit reached, wait a few seconds")

    monkeypatch.setattr(main.ai, "generate_brief", raise_rate_limit)
    response = client.post(
        "/api/brief",
        headers={"Authorization": "Bearer {}".format(_token())},
        json={
            "reason": "Routine follow-up",
            "hospital": "Burdwan District Hospital",
            "language": "bn",
        },
    )
    assert response.status_code == 503
    assert response.json()["detail"] == "Rate limit reached, wait a few seconds"


def test_triage_transcribe_accepts_audio_and_returns_transcript(monkeypatch):
    monkeypatch.setattr(
        main.ai,
        "transcribe_symptoms_audio",
        lambda audio_bytes, mime_type, language: {
            "transcript": "তিন দিন ধরে জ্বর এবং বুকে কফ জমেছে।",
            "detected_language": "bn",
        },
    )
    headers = {"Authorization": "Bearer {}".format(_token())}

    bad_type = client.post(
        "/api/triage/transcribe",
        headers=headers,
        data={"language": "bn"},
        files={"audio": ("notes.txt", b"hello", "text/plain")},
    )
    assert bad_type.status_code == 400

    ok = client.post(
        "/api/triage/transcribe",
        headers=headers,
        data={"language": "bn"},
        files={"audio": ("symptoms.webm", b"webm-audio-bytes", "audio/webm;codecs=opus")},
    )
    assert ok.status_code == 200
    assert ok.json()["transcript"] == "তিন দিন ধরে জ্বর এবং বুকে কফ জমেছে।"
    assert ok.json()["detected_language"] == "bn"
