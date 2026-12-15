"""Verify PostgreSQL statements use psycopg placeholders with matching parameters."""

from contextlib import contextmanager

import db


def test_postgres_queries_have_matching_placeholders(monkeypatch):
    executed = []
    user = {
        "id": 3,
        "username": "sample_patient",
        "full_name": "Sample Patient",
        "password_hash": "scrypt$hash",
        "role": "patient",
        "hospital": None,
        "department": None,
        "phone": "9000000000",
        "reg_no": None,
        "geniffy_space_id": "user_sample_patient",
    }
    appointment = {
        "id": 7,
        "patient_username": "sample_patient",
        "patient_name": "Sample Patient",
        "hospital": "Burdwan District Hospital",
        "department": "General Medicine",
        "symptoms_raw": "Fever",
        "extracted_keywords": '["fever"]',
        "triage_summary": "General medicine review.",
        "status": "completed",
        "created_at": "2026-12-15 12:00:00",
    }
    lab_order = {
        "id": 8,
        "appointment_id": 7,
        "patient_phone": "9000000000",
        "patient_name": "Sample Patient",
        "hospital": "Burdwan District Hospital",
        "ordered_by_doctor": "Dr. Example",
        "tests_requested": '[{"name":"CBC"}]',
        "instructions": "",
        "status": "completed",
        "result_summary": "Normal",
        "result_details": '{"checked_tests":["CBC"],"results":[]}',
        "completed_by_nurse": "nurse_burdwan",
    }
    document = {
        "id": 9,
        "patient_phone": "9000000000",
        "doc_type": "prescription",
        "appointment_id": 7,
        "lab_order_id": None,
        "hospital": "Burdwan District Hospital",
        "uploaded_by_name": "Dr. Example",
        "uploaded_by_role": "doctor",
        "filename": "visit.pdf",
        "content_type": "application/pdf",
        "file_data": b"%PDF sample",
        "created_at": "2026-12-15 12:00:00",
    }

    class Cursor:
        def __init__(self, row=None, rows=None):
            self.row = row
            self.rows = rows or []
            self.rowcount = 1

        def fetchone(self):
            return self.row

        def fetchall(self):
            return self.rows

    class Connection:
        def execute(self, query, params=()):
            executed.append((query, params))
            assert "?" not in query
            assert query.count("%s") == len(params)
            if "INSERT INTO users" in query or "UPDATE appointments" in query:
                return Cursor({"id": 7})
            if "INSERT INTO clinical_documents" in query:
                return Cursor({"id": 9})
            if "INSERT INTO memory_sync_outbox" in query:
                return Cursor({"id": 13})
            if "FROM memory_sync_outbox WHERE idempotency_key" in query:
                return Cursor({"id": 13})
            if "FROM memory_sync_outbox WHERE id =" in query:
                return Cursor(
                    {
                        "id": 13,
                        "idempotency_key": "appointment:7",
                        "patient_phone": "9000000000",
                        "geniffy_space_id": "phone_9000000000",
                        "payload_text": "Verified visit.",
                        "source_type": "appointment",
                        "source_id": "7",
                        "status": "pending",
                        "attempts": 1,
                    }
                )
            if "INSERT INTO appointments" in query:
                return Cursor({"id": 7})
            if "INSERT INTO lab_orders" in query or "UPDATE lab_orders" in query:
                return Cursor({"id": 8})
            if "FROM clinical_documents" in query:
                return Cursor(document, [document])
            if "FROM lab_orders" in query:
                return Cursor(lab_order, [lab_order])
            if "FROM users" in query:
                return Cursor(user)
            if "FROM appointments" in query:
                return Cursor(appointment, [appointment])
            return Cursor()

    connection = Connection()

    @contextmanager
    def fake_connection():
        yield connection

    monkeypatch.setattr(db, "DATABASE_URL", "postgresql://unit-test")
    monkeypatch.setattr(db, "_initialized", True)
    monkeypatch.setattr(db, "_connection", fake_connection)

    created_user = db.create_user(
        "sample_patient", "Sample Patient", "scrypt$hash", "patient", None, None,
        "9000000000", None, "phone_9000000000",
    )
    created_appointment = db.create_appointment(
        {
            "patient_phone": "9000000000",
            "patient_username": "sample_patient",
            "patient_name": "Sample Patient",
            "hospital": "Burdwan District Hospital",
            "department": "General Medicine",
            "symptoms_raw": "Fever",
            "extracted_keywords": '["fever"]',
            "triage_summary": "General medicine review.",
        }
    )
    assert db.get_user("sample_patient")["username"] == "sample_patient"
    assert db.get_appointment(7)["id"] == 7
    assert db.list_appointments(
        patient_username="sample_patient",
        hospital="Burdwan District Hospital",
        status="booked",
    )
    completed_appointment = db.complete_appointment(
        7,
        {
            "prescription_medicines": "[]",
            "tests_ordered": False,
            "ordered_tests": "[]",
            "referred": False,
            "referral_hospital": None,
            "referral_department": None,
            "referral_reason": None,
            "doctor_notes": None,
            "completed_by_doctor": "phone_9000000011",
            "document": document,
            "documents": [document],
            "lab_order": {
                "appointment_id": 7,
                "patient_phone": "9000000000",
                "patient_name": "Sample Patient",
                "hospital": "Burdwan District Hospital",
                "ordered_by_doctor": "Dr. Example",
                "tests_requested": '[{"name":"CBC"}]',
            },
        },
    )
    assert completed_appointment["id"] == 7
    assert db.get_lab_order(8)["id"] == 8
    assert db.list_lab_orders(patient_phone="9000000000")[0]["id"] == 8
    completed_lab_order = db.complete_lab_order(
        8,
        {
            "result_summary": "Normal",
            "result_details": '{"checked_tests":["CBC"],"results":[]}',
            "completed_by_nurse": "nurse_burdwan",
            "documents": [{
                **document,
                "doc_type": "lab_report",
                "lab_order_id": 8,
                "uploaded_by_role": "nurse",
            }],
        },
    )
    assert completed_lab_order["id"] == 8
    sync_id = db.enqueue_memory_sync(
        "9000000000", "phone_9000000000", "Verified visit.", "appointment", "7"
    )
    assert sync_id == 13
    db.mark_memory_sync_failed(13, "MemoryServiceError", 1, keep_pending=True)
    db.mark_memory_sync_synced(13)
    assert db.get_clinical_document(9)["file_data"] == b"%PDF sample"
    assert db.list_clinical_documents(patient_phone="9000000000")[0]["id"] == 9
    assert created_user["id"] == 3
    assert created_appointment["id"] == 7
    assert len(executed) >= 18
