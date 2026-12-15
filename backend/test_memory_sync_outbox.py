"""Verify bounded Geniffy writes fall back to an idempotent retry queue."""

import asyncio

from fastapi import BackgroundTasks

import main
from fastapi.testclient import TestClient


client = TestClient(main.app)


def test_transient_geniffy_failure_queues_then_flushes_once(monkeypatch):
    writes = []

    def fail_write(_space_id, payload):
        writes.append(payload)
        raise RuntimeError("Geniffy unavailable")

    monkeypatch.setattr(main, "remember", fail_write)
    background = BackgroundTasks()
    result = asyncio.run(
        main._sync_or_queue_memory(
            background,
            "9000000001",
            "user_rahul_das",
            "appointment",
            "visit-123",
            "Verified clinical note.",
        )
    )
    assert result["status"] == "queued"
    assert len(background.tasks) == 1
    item = main.db.get_memory_sync_item(result["id"])
    assert item["status"] == "pending"
    assert item["payload_text"] == "Verified clinical note."
    assert item["idempotency_key"] == "appointment:visit-123"
    assert len(writes) == 2

    monkeypatch.setattr(main, "remember", lambda _space_id, payload: writes.append(payload))
    flushed = asyncio.run(main._flush_patient_memory_sync("9000000001", 1.0))
    assert flushed == {"synced": 1, "failed": 0}
    item = main.db.get_memory_sync_item(result["id"])
    assert item["status"] == "synced"
    assert item["payload_text"] == ""
    assert writes[-1] == "Verified clinical note."


def test_successful_geniffy_write_does_not_create_outbox_item(monkeypatch):
    monkeypatch.setattr(main, "remember", lambda *_args: None)
    result = asyncio.run(
        main._sync_or_queue_memory(
            BackgroundTasks(),
            "9000000001",
            "user_rahul_das",
            "lab_order",
            "order-456",
            "Verified CBC report.",
        )
    )
    assert result["status"] == "synced"
    assert result["id"] is None
    assert main.db.get_memory_sync_item_by_key("lab_order:order-456") is None


def test_duplicate_outbox_enqueue_returns_existing_id():
    first = main.db.enqueue_memory_sync(
        "9000000001",
        "user_rahul_das",
        "Verified clinical note.",
        "appointment",
        "visit-789",
    )
    second = main.db.enqueue_memory_sync(
        "9000000001",
        "user_rahul_das",
        "Different retry payload.",
        "appointment",
        "visit-789",
    )
    assert first == second
    assert len(main.db.list_memory_sync_items("9000000001")) == 1


def test_visit_and_upload_survive_geniffy_failure_and_manual_retry(monkeypatch):
    failed_writes = []

    def fail_write(_space_id, payload):
        failed_writes.append(payload)
        raise RuntimeError("Geniffy unavailable")

    monkeypatch.setattr(main, "remember", fail_write)
    patient_token = client.post(
        "/api/auth/login",
        json={"phone": "9000000001", "password": "demo123"},
    ).json()["access_token"]
    doctor_token = client.post(
        "/api/auth/login",
        json={"phone": "9000000011", "password": "demo123"},
    ).json()["access_token"]
    patient_headers = {"Authorization": "Bearer {}".format(patient_token)}
    appointment = client.post(
        "/api/appointments",
        headers=patient_headers,
        json={
            "hospital": "Burdwan District Hospital",
            "department": "General Medicine",
            "symptoms_raw": "Fever",
            "extracted_keywords": ["fever"],
            "triage_summary": "General medicine review.",
        },
    ).json()
    response = client.post(
        "/api/appointments/{}/complete".format(appointment["id"]),
        headers={"Authorization": "Bearer {}".format(doctor_token)},
        data={"consent": "true", "doctor_notes": "Hydration and follow-up."},
        files=[("files", ("prescription.pdf", b"%PDF visit", "application/pdf"))],
    )
    assert response.status_code == 200
    assert response.json()["memory_sync_status"] == "queued"
    assert response.json()["appointment"]["status"] == "completed"
    assert len(response.json()["appointment"]["documents"]) == 1
    item = main.db.get_memory_sync_item(response.json()["memory_sync"]["id"])
    assert item["status"] in {"pending", "failed"}
    assert "Hydration and follow-up" in item["payload_text"]
    assert len(failed_writes) >= 2

    successful_writes = []
    monkeypatch.setattr(
        main,
        "remember",
        lambda space_id, payload: successful_writes.append((space_id, payload)),
    )
    retry = client.post("/api/memory-sync/retry", headers=patient_headers)
    assert retry.status_code == 200
    assert retry.json()["status"] == "synced"
    synced_item = main.db.get_memory_sync_item(item["id"])
    assert synced_item["status"] == "synced"
    assert synced_item["payload_text"] == ""
    assert len(successful_writes) == 1
