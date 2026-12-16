"""Verify legacy SQLite schemas migrate idempotently."""

import sqlite3

import db


def test_legacy_sqlite_tables_gain_new_columns_idempotently(monkeypatch):
    connection = sqlite3.connect(":memory:", check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK (role IN ('patient', 'doctor')),
            hospital TEXT,
            department TEXT,
            geniffy_space_id TEXT NOT NULL
        )"""
    )
    connection.execute(
        """CREATE TABLE appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_username TEXT NOT NULL,
            patient_name TEXT NOT NULL,
            hospital TEXT NOT NULL,
            department TEXT NOT NULL,
            symptoms_raw TEXT NOT NULL,
            extracted_keywords TEXT NOT NULL,
            triage_summary TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'booked',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    monkeypatch.setattr(db, "DATABASE_URL", "")
    monkeypatch.setattr(db, "_sqlite_connection", connection)
    monkeypatch.setattr(db, "_initialized", False)

    db.initialize_database()
    monkeypatch.setattr(db, "_initialized", False)
    db.initialize_database()

    user_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(users)")
    }
    appointment_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(appointments)")
    }
    assert {"phone", "reg_no", "doctor_reg_no"} <= user_columns
    assert {
        "prescription_medicines",
        "tests_ordered",
        "ordered_tests",
        "referred",
        "referral_hospital",
        "referral_department",
        "referral_reason",
        "diagnosis",
        "doctor_notes",
        "completed_by_doctor",
        "completed_at",
        "patient_phone",
        "referred_from_appointment_id",
    } <= appointment_columns
    assert connection.execute(
        "SELECT phone FROM users WHERE username = 'rahul_das'"
    ).fetchone()["phone"] == "9000000001"
    assert connection.execute(
        "SELECT role FROM users WHERE username = 'nurse_burdwan'"
    ).fetchone()["role"] == "nurse"
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'users_three_roles'"
    ).fetchone() is None
    lab_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(lab_orders)")
    }
    assert {
        "appointment_id",
        "patient_phone",
        "patient_name",
        "hospital",
        "ordered_by_doctor",
        "tests_requested",
        "instructions",
        "status",
        "result_summary",
        "result_details",
        "report_image_name",
        "completed_by_nurse",
        "created_at",
        "completed_at",
    } <= lab_columns
    document_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(clinical_documents)")
    }
    assert {
        "patient_phone",
        "doc_type",
        "appointment_id",
        "lab_order_id",
        "hospital",
        "uploaded_by_name",
        "uploaded_by_role",
        "filename",
        "content_type",
        "file_data",
        "created_at",
    } <= document_columns
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'index' AND name = 'clinical_documents_patient_phone_idx'"
    ).fetchone() is not None
    outbox_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(memory_sync_outbox)")
    }
    assert {
        "id",
        "idempotency_key",
        "patient_phone",
        "geniffy_space_id",
        "payload_text",
        "source_type",
        "source_id",
        "status",
        "attempts",
        "last_error",
        "created_at",
        "synced_at",
    } <= outbox_columns
    assert {"record_text", "next_attempt_at", "updated_at"}.isdisjoint(outbox_columns)
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'index' AND name = 'memory_sync_outbox_ready_idx'"
    ).fetchone() is not None
    connection.close()
