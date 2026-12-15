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
            role TEXT NOT NULL,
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
    db.initialize_database()

    user_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(users)")
    }
    appointment_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(appointments)")
    }
    assert {"phone", "doctor_reg_no"} <= user_columns
    assert {
        "prescription_medicines",
        "tests_ordered",
        "ordered_tests",
        "referred",
        "referral_hospital",
        "referral_department",
        "referral_reason",
        "doctor_notes",
        "completed_by_doctor",
        "completed_at",
    } <= appointment_columns
    assert connection.execute(
        "SELECT phone FROM users WHERE username = 'rahul_das'"
    ).fetchone()["phone"] == "9000000001"
    connection.close()
