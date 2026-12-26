"""Persistence for accounts, OPD appointments, and Pathlab orders."""

import os
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
_sqlite_connection = sqlite3.connect(":memory:", check_same_thread=False)
_sqlite_connection.row_factory = sqlite3.Row
_database_lock = threading.RLock()
_initialization_lock = threading.RLock()
_initialized = False


class UsernameAlreadyExists(RuntimeError):
    """Raised when a new account conflicts with an existing username."""


@contextmanager
def _connection() -> Iterator[Any]:
    if DATABASE_URL:
        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as exc:
            raise RuntimeError(
                "PostgreSQL is configured but psycopg is not installed. "
                "Install backend/requirements.txt."
            ) from exc
        with psycopg.connect(
            DATABASE_URL, row_factory=dict_row, connect_timeout=10
        ) as connection:
            yield connection
        return

    with _database_lock:
        try:
            yield _sqlite_connection
            _sqlite_connection.commit()
        except Exception:
            _sqlite_connection.rollback()
            raise


def _sql(statement: str) -> str:
    return statement.replace("?", "%s") if DATABASE_URL else statement


def _row_dict(row: Any) -> Optional[Dict[str, Any]]:
    if row is None:
        return None
    return dict(row)


def fetch_one(statement: str, params: tuple = ()) -> Optional[Dict[str, Any]]:
    if not _initialized:
        initialize_database()
    with _connection() as connection:
        cursor = connection.execute(_sql(statement), params)
        return _row_dict(cursor.fetchone())


def fetch_all(statement: str, params: tuple = ()) -> List[Dict[str, Any]]:
    if not _initialized:
        initialize_database()
    with _connection() as connection:
        cursor = connection.execute(_sql(statement), params)
        return [dict(row) for row in cursor.fetchall()]


def execute(statement: str, params: tuple = ()) -> int:
    if not _initialized:
        initialize_database()
    with _connection() as connection:
        cursor = connection.execute(_sql(statement), params)
        return cursor.rowcount


def initialize_database() -> None:
    global _initialized
    with _initialization_lock:
        if _initialized:
            return
        _initialize_database()


def _migrate_sqlite_memory_outbox(connection: Any) -> None:
    schema_row = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'memory_sync_outbox'"
    ).fetchone()
    schema = schema_row["sql"] if schema_row else ""
    columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(memory_sync_outbox)").fetchall()
    }
    required = {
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
    }
    if required <= columns and "'failed'" in schema:
        return

    old_rows = [
        dict(row)
        for row in connection.execute("SELECT * FROM memory_sync_outbox").fetchall()
    ]
    connection.execute("DROP TABLE IF EXISTS memory_sync_outbox_new")
    connection.execute(
        """CREATE TABLE memory_sync_outbox_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            idempotency_key TEXT NOT NULL,
            patient_phone TEXT,
            geniffy_space_id TEXT NOT NULL,
            payload_text TEXT NOT NULL,
            source_type TEXT NOT NULL,
            source_id TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending', 'synced', 'failed')),
            attempts INTEGER NOT NULL DEFAULT 0,
            last_error TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            synced_at TEXT
        )"""
    )
    used_keys = set()
    for row in old_rows:
        item_id = row["id"]
        idempotency_key = row.get("idempotency_key") or "legacy:{}".format(item_id)
        if idempotency_key in used_keys:
            idempotency_key = "legacy:{}".format(item_id)
        used_keys.add(idempotency_key)
        patient_phone = row.get("patient_phone")
        if not patient_phone:
            account = connection.execute(
                "SELECT phone FROM users WHERE geniffy_space_id = ?",
                (row.get("geniffy_space_id"),),
            ).fetchone()
            patient_phone = account["phone"] if account else None
        source_id = row.get("source_id") or "legacy:{}".format(item_id)
        old_status = row.get("status")
        status_value = (
            "synced"
            if old_status == "synced"
            else "failed"
            if old_status in ("failed", "cancelled")
            else "pending"
        )
        payload = row.get("payload_text") or row.get("record_text") or ""
        if status_value == "synced":
            payload = ""
        connection.execute(
            """INSERT INTO memory_sync_outbox_new
               (id, idempotency_key, patient_phone, geniffy_space_id, payload_text,
                source_type, source_id, status, attempts, last_error, created_at, synced_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE(?, CURRENT_TIMESTAMP), ?)""",
            (
                item_id,
                idempotency_key,
                patient_phone,
                row["geniffy_space_id"],
                payload,
                row.get("source_type") or "appointment",
                source_id,
                status_value,
                row.get("attempts") or 0,
                row.get("last_error"),
                row.get("created_at"),
                row.get("synced_at"),
            ),
        )
    connection.execute("DROP TABLE memory_sync_outbox")
    connection.execute(
        "ALTER TABLE memory_sync_outbox_new RENAME TO memory_sync_outbox"
    )


def _initialize_database() -> None:
    global _initialized
    if DATABASE_URL:
        statements = [
            """CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username TEXT NOT NULL UNIQUE,
                full_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('patient', 'doctor', 'nurse')),
                hospital TEXT,
                department TEXT,
                phone TEXT,
                reg_no TEXT,
                doctor_reg_no TEXT,
                abha_id VARCHAR(14),
                geniffy_space_id TEXT NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS appointments (
                id SERIAL PRIMARY KEY,
                patient_username TEXT NOT NULL,
                patient_name TEXT NOT NULL,
                hospital TEXT NOT NULL,
                department TEXT NOT NULL,
                symptoms_raw TEXT NOT NULL,
                extracted_keywords TEXT NOT NULL,
                triage_summary TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'booked'
                    CHECK (status IN ('booked', 'completed')),
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                prescription_medicines TEXT NOT NULL DEFAULT '[]',
                tests_ordered BOOLEAN NOT NULL DEFAULT FALSE,
                ordered_tests TEXT NOT NULL DEFAULT '[]',
                referred BOOLEAN NOT NULL DEFAULT FALSE,
                referral_hospital TEXT,
                referral_department TEXT,
                referral_reason TEXT,
                diagnosis TEXT,
                doctor_notes TEXT,
                completed_by_doctor TEXT,
                completed_at TIMESTAMPTZ,
                referred_from_appointment_id INTEGER,
                assigned_doctor_phone VARCHAR(15),
                referred_to_department TEXT,
                referred_to_doctor_phone VARCHAR(15),
                specialist_exam_json JSONB,
                history_access_consent BOOLEAN NOT NULL DEFAULT TRUE
            )""",
            """CREATE TABLE IF NOT EXISTS clinical_audit_logs (
                id SERIAL PRIMARY KEY,
                patient_phone TEXT NOT NULL,
                actor_user_id TEXT NOT NULL,
                actor_name TEXT NOT NULL,
                actor_role TEXT NOT NULL,
                hospital TEXT,
                action TEXT NOT NULL,
                allowed BOOLEAN NOT NULL DEFAULT TRUE,
                detail TEXT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""",
            """CREATE TABLE IF NOT EXISTS doctor_profiles (
                phone VARCHAR(15) PRIMARY KEY,
                full_name TEXT NOT NULL,
                hospital TEXT NOT NULL,
                department TEXT NOT NULL,
                qualifications TEXT NOT NULL,
                registration_no TEXT NOT NULL UNIQUE,
                council TEXT NOT NULL DEFAULT 'WBMC (Demo)',
                designation TEXT NOT NULL,
                experience_years INTEGER NOT NULL DEFAULT 0,
                opd_schedule TEXT NOT NULL,
                room_label TEXT NOT NULL,
                sub_specialty TEXT NOT NULL,
                languages TEXT NOT NULL DEFAULT 'EN, BN',
                is_specialist BOOLEAN NOT NULL DEFAULT TRUE,
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""",
            """CREATE TABLE IF NOT EXISTS lab_orders (
                id SERIAL PRIMARY KEY,
                appointment_id INTEGER NOT NULL,
                patient_phone TEXT NOT NULL,
                patient_name TEXT NOT NULL,
                hospital TEXT NOT NULL,
                ordered_by_doctor TEXT NOT NULL,
                tests_requested TEXT NOT NULL,
                instructions TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'completed')),
                result_summary TEXT NOT NULL DEFAULT '',
                result_details TEXT NOT NULL DEFAULT '[]',
                report_image_name TEXT,
                completed_by_nurse TEXT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMPTZ
            )""",
            """CREATE TABLE IF NOT EXISTS clinical_documents (
                id SERIAL PRIMARY KEY,
                patient_phone TEXT NOT NULL,
                doc_type TEXT NOT NULL CHECK (doc_type IN ('prescription', 'lab_report')),
                appointment_id INTEGER,
                lab_order_id INTEGER,
                hospital TEXT NOT NULL,
                uploaded_by_name TEXT NOT NULL,
                uploaded_by_role TEXT NOT NULL CHECK (uploaded_by_role IN ('doctor', 'nurse')),
                filename TEXT NOT NULL,
                content_type TEXT NOT NULL,
                file_data BYTEA NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""",
            """CREATE TABLE IF NOT EXISTS memory_sync_outbox (
                id SERIAL PRIMARY KEY,
                idempotency_key TEXT NOT NULL,
                patient_phone TEXT,
                geniffy_space_id TEXT NOT NULL,
                payload_text TEXT NOT NULL,
                source_type TEXT NOT NULL,
                source_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'synced', 'failed')),
                attempts INTEGER NOT NULL DEFAULT 0,
                last_error TEXT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                synced_at TIMESTAMPTZ
            )""",
        ]
    else:
        statements = [
            """CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                full_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('patient', 'doctor', 'nurse')),
                hospital TEXT,
                department TEXT,
                phone TEXT,
                reg_no TEXT,
                doctor_reg_no TEXT,
                abha_id TEXT,
                geniffy_space_id TEXT NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_username TEXT NOT NULL,
                patient_name TEXT NOT NULL,
                hospital TEXT NOT NULL,
                department TEXT NOT NULL,
                symptoms_raw TEXT NOT NULL,
                extracted_keywords TEXT NOT NULL,
                triage_summary TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'booked'
                    CHECK (status IN ('booked', 'completed')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                prescription_medicines TEXT NOT NULL DEFAULT '[]',
                tests_ordered INTEGER NOT NULL DEFAULT 0,
                ordered_tests TEXT NOT NULL DEFAULT '[]',
                referred INTEGER NOT NULL DEFAULT 0,
                referral_hospital TEXT,
                referral_department TEXT,
                referral_reason TEXT,
                diagnosis TEXT,
                doctor_notes TEXT,
                completed_by_doctor TEXT,
                completed_at TEXT,
                referred_from_appointment_id INTEGER,
                assigned_doctor_phone TEXT,
                referred_to_department TEXT,
                referred_to_doctor_phone TEXT,
                specialist_exam_json TEXT,
                history_access_consent INTEGER NOT NULL DEFAULT 1
            )""",
            """CREATE TABLE IF NOT EXISTS clinical_audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_phone TEXT NOT NULL,
                actor_user_id TEXT NOT NULL,
                actor_name TEXT NOT NULL,
                actor_role TEXT NOT NULL,
                hospital TEXT,
                action TEXT NOT NULL,
                allowed INTEGER NOT NULL DEFAULT 1,
                detail TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""",
            """CREATE TABLE IF NOT EXISTS doctor_profiles (
                phone TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                hospital TEXT NOT NULL,
                department TEXT NOT NULL,
                qualifications TEXT NOT NULL,
                registration_no TEXT NOT NULL UNIQUE,
                council TEXT NOT NULL DEFAULT 'WBMC (Demo)',
                designation TEXT NOT NULL,
                experience_years INTEGER NOT NULL DEFAULT 0,
                opd_schedule TEXT NOT NULL,
                room_label TEXT NOT NULL,
                sub_specialty TEXT NOT NULL,
                languages TEXT NOT NULL DEFAULT 'EN, BN',
                is_specialist INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""",
            """CREATE TABLE IF NOT EXISTS lab_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                appointment_id INTEGER NOT NULL,
                patient_phone TEXT NOT NULL,
                patient_name TEXT NOT NULL,
                hospital TEXT NOT NULL,
                ordered_by_doctor TEXT NOT NULL,
                tests_requested TEXT NOT NULL,
                instructions TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'completed')),
                result_summary TEXT NOT NULL DEFAULT '',
                result_details TEXT NOT NULL DEFAULT '[]',
                report_image_name TEXT,
                completed_by_nurse TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                completed_at TEXT
            )""",
            """CREATE TABLE IF NOT EXISTS clinical_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_phone TEXT NOT NULL,
                doc_type TEXT NOT NULL CHECK (doc_type IN ('prescription', 'lab_report')),
                appointment_id INTEGER,
                lab_order_id INTEGER,
                hospital TEXT NOT NULL,
                uploaded_by_name TEXT NOT NULL,
                uploaded_by_role TEXT NOT NULL CHECK (uploaded_by_role IN ('doctor', 'nurse')),
                filename TEXT NOT NULL,
                content_type TEXT NOT NULL,
                file_data BLOB NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""",
            """CREATE TABLE IF NOT EXISTS memory_sync_outbox (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                idempotency_key TEXT NOT NULL,
                patient_phone TEXT,
                geniffy_space_id TEXT NOT NULL,
                payload_text TEXT NOT NULL,
                source_type TEXT NOT NULL,
                source_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'synced', 'failed')),
                attempts INTEGER NOT NULL DEFAULT 0,
                last_error TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                synced_at TEXT
            )""",
        ]
    with _connection() as connection:
        for statement in statements:
            connection.execute(statement)
        if DATABASE_URL:
            migrations = [
                ("users", "phone", "TEXT"),
                ("users", "reg_no", "TEXT"),
                ("users", "doctor_reg_no", "TEXT"),
                ("users", "abha_id", "VARCHAR(14)"),
                ("appointments", "patient_phone", "TEXT"),
                ("appointments", "prescription_medicines", "TEXT NOT NULL DEFAULT '[]'"),
                ("appointments", "tests_ordered", "BOOLEAN NOT NULL DEFAULT FALSE"),
                ("appointments", "ordered_tests", "TEXT NOT NULL DEFAULT '[]'"),
                ("appointments", "referred", "BOOLEAN NOT NULL DEFAULT FALSE"),
                ("appointments", "referral_hospital", "TEXT"),
                ("appointments", "referral_department", "TEXT"),
                ("appointments", "referral_reason", "TEXT"),
                ("appointments", "diagnosis", "TEXT"),
                ("appointments", "doctor_notes", "TEXT"),
                ("appointments", "completed_by_doctor", "TEXT"),
                ("appointments", "completed_at", "TIMESTAMPTZ"),
                ("appointments", "referred_from_appointment_id", "INTEGER"),
                ("appointments", "assigned_doctor_phone", "VARCHAR(15)"),
                ("appointments", "referred_to_department", "TEXT"),
                ("appointments", "referred_to_doctor_phone", "VARCHAR(15)"),
                ("appointments", "specialist_exam_json", "JSONB"),
                ("appointments", "history_access_consent", "BOOLEAN NOT NULL DEFAULT TRUE"),
                ("memory_sync_outbox", "idempotency_key", "TEXT"),
                ("memory_sync_outbox", "patient_phone", "TEXT"),
                ("memory_sync_outbox", "geniffy_space_id", "TEXT"),
                ("memory_sync_outbox", "payload_text", "TEXT"),
                ("memory_sync_outbox", "record_text", "TEXT"),
                ("memory_sync_outbox", "source_type", "TEXT"),
                ("memory_sync_outbox", "source_id", "TEXT"),
                ("memory_sync_outbox", "status", "TEXT NOT NULL DEFAULT 'pending'"),
                ("memory_sync_outbox", "attempts", "INTEGER NOT NULL DEFAULT 0"),
                ("memory_sync_outbox", "last_error", "TEXT"),
                ("memory_sync_outbox", "created_at", "TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP"),
                ("memory_sync_outbox", "synced_at", "TIMESTAMPTZ"),
                ("memory_sync_outbox", "next_attempt_at", "TIMESTAMPTZ"),
                ("memory_sync_outbox", "updated_at", "TIMESTAMPTZ"),
            ]
            for table, column, declaration in migrations:
                connection.execute(
                    "ALTER TABLE {} ADD COLUMN IF NOT EXISTS {} {}".format(
                        table, column, declaration
                    )
                )
            connection.execute(
                "UPDATE users SET reg_no = doctor_reg_no "
                "WHERE reg_no IS NULL AND doctor_reg_no IS NOT NULL"
            )
            connection.execute(
                """UPDATE memory_sync_outbox
                   SET idempotency_key = 'legacy:' || id::text
                   WHERE idempotency_key IS NULL"""
            )
            connection.execute(
                """UPDATE memory_sync_outbox
                   SET payload_text = record_text
                   WHERE payload_text IS NULL AND record_text IS NOT NULL"""
            )
            connection.execute(
                """UPDATE memory_sync_outbox
                   SET payload_text = ''
                   WHERE payload_text IS NULL"""
            )
            connection.execute(
                """UPDATE memory_sync_outbox
                   SET source_type = 'appointment'
                   WHERE source_type IS NULL OR source_type = ''"""
            )
            connection.execute(
                """UPDATE memory_sync_outbox
                   SET source_id = 'legacy:' || id::text
                   WHERE source_id IS NULL OR source_id = ''"""
            )
            connection.execute(
                """UPDATE memory_sync_outbox AS item
                   SET patient_phone = account.phone
                   FROM users AS account
                   WHERE item.patient_phone IS NULL
                     AND item.geniffy_space_id = account.geniffy_space_id"""
            )
            connection.execute(
                "ALTER TABLE memory_sync_outbox "
                "DROP CONSTRAINT IF EXISTS memory_sync_outbox_status_check"
            )
            connection.execute(
                """UPDATE memory_sync_outbox
                   SET status = CASE
                       WHEN status = 'synced' THEN 'synced'
                       WHEN status IN ('failed', 'cancelled') THEN 'failed'
                       ELSE 'pending'
                   END"""
            )
            connection.execute(
                "ALTER TABLE memory_sync_outbox "
                "ALTER COLUMN idempotency_key SET NOT NULL"
            )
            connection.execute(
                "ALTER TABLE memory_sync_outbox ALTER COLUMN payload_text SET NOT NULL"
            )
            connection.execute(
                "UPDATE memory_sync_outbox SET payload_text = '' WHERE status = 'synced'"
            )
            connection.execute(
                "ALTER TABLE users DROP CONSTRAINT IF EXISTS users_role_check"
            )
            connection.execute(
                """ALTER TABLE users ADD CONSTRAINT users_role_check
                   CHECK (role IN ('patient', 'doctor', 'nurse'))"""
            )
            connection.execute(
                """ALTER TABLE memory_sync_outbox
                   ADD CONSTRAINT memory_sync_outbox_status_check
                   CHECK (status IN ('pending', 'synced', 'failed'))"""
            )
            connection.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS users_phone_unique_idx ON users(phone)"
            )
            connection.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS users_abha_id_unique_idx "
                "ON users(abha_id) WHERE abha_id IS NOT NULL"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS lab_orders_patient_phone_idx ON lab_orders(patient_phone)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS lab_orders_hospital_status_idx ON lab_orders(hospital, status)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS clinical_documents_patient_phone_idx "
                "ON clinical_documents(patient_phone)"
            )
            connection.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS memory_sync_outbox_idempotency_idx "
                "ON memory_sync_outbox(idempotency_key)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS memory_sync_outbox_patient_status_idx "
                "ON memory_sync_outbox(patient_phone, status, created_at)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS memory_sync_outbox_ready_idx "
                "ON memory_sync_outbox(status, created_at)"
            )
            connection.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS appointments_referred_from_unique_idx "
                "ON appointments(referred_from_appointment_id) "
                "WHERE referred_from_appointment_id IS NOT NULL"
            )
        else:
            migrations = {
                "users": {
                    "phone": "TEXT",
                    "reg_no": "TEXT",
                    "doctor_reg_no": "TEXT",
                    "abha_id": "TEXT",
                },
                "appointments": {
                    "patient_phone": "TEXT",
                    "prescription_medicines": "TEXT NOT NULL DEFAULT '[]'",
                    "tests_ordered": "INTEGER NOT NULL DEFAULT 0",
                    "ordered_tests": "TEXT NOT NULL DEFAULT '[]'",
                    "referred": "INTEGER NOT NULL DEFAULT 0",
                    "referral_hospital": "TEXT",
                    "referral_department": "TEXT",
                    "referral_reason": "TEXT",
                    "diagnosis": "TEXT",
                    "doctor_notes": "TEXT",
                    "completed_by_doctor": "TEXT",
                    "completed_at": "TEXT",
                    "referred_from_appointment_id": "INTEGER",
                    "assigned_doctor_phone": "TEXT",
                    "referred_to_department": "TEXT",
                    "referred_to_doctor_phone": "TEXT",
                    "specialist_exam_json": "TEXT",
                    "history_access_consent": "INTEGER NOT NULL DEFAULT 1",
                },
            }
            for table, columns in migrations.items():
                existing_columns = {
                    row["name"]
                    for row in connection.execute(
                        "PRAGMA table_info({})".format(table)
                    ).fetchall()
                }
                for column, declaration in columns.items():
                    if column not in existing_columns:
                        connection.execute(
                            "ALTER TABLE {} ADD COLUMN {} {}".format(
                                table, column, declaration
                            )
                        )
            connection.execute(
                "UPDATE users SET reg_no = doctor_reg_no "
                "WHERE reg_no IS NULL AND doctor_reg_no IS NOT NULL"
            )
            user_schema = connection.execute(
                "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'users'"
            ).fetchone()["sql"]
            if "nurse" not in user_schema.lower():
                connection.execute(
                    """CREATE TABLE users_three_roles (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            username TEXT NOT NULL UNIQUE,
                            full_name TEXT NOT NULL,
                            password_hash TEXT NOT NULL,
                            role TEXT NOT NULL CHECK (role IN ('patient', 'doctor', 'nurse')),
                            hospital TEXT,
                            department TEXT,
                            phone TEXT,
                            reg_no TEXT,
                            doctor_reg_no TEXT,
                            abha_id TEXT,
                            geniffy_space_id TEXT NOT NULL
                        )"""
                    )
                connection.execute(
                    """INSERT INTO users_three_roles
                           (id, username, full_name, password_hash, role, hospital, department,
                            phone, reg_no, doctor_reg_no, abha_id, geniffy_space_id)
                           SELECT id, username, full_name, password_hash, role, hospital, department,
                                  phone, reg_no, doctor_reg_no, abha_id, geniffy_space_id FROM users"""
                )
                connection.execute("DROP TABLE users")
                connection.execute("ALTER TABLE users_three_roles RENAME TO users")
            _migrate_sqlite_memory_outbox(connection)
            connection.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS users_phone_unique_idx ON users(phone)"
            )
            connection.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS users_abha_id_unique_idx "
                "ON users(abha_id) WHERE abha_id IS NOT NULL"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS lab_orders_patient_phone_idx ON lab_orders(patient_phone)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS lab_orders_hospital_status_idx ON lab_orders(hospital, status)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS clinical_documents_patient_phone_idx "
                "ON clinical_documents(patient_phone)"
            )
            connection.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS memory_sync_outbox_idempotency_idx "
                "ON memory_sync_outbox(idempotency_key)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS memory_sync_outbox_patient_status_idx "
                "ON memory_sync_outbox(patient_phone, status, created_at)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS memory_sync_outbox_ready_idx "
                "ON memory_sync_outbox(status, created_at)"
            )
            connection.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS appointments_referred_from_unique_idx "
                "ON appointments(referred_from_appointment_id) "
                "WHERE referred_from_appointment_id IS NOT NULL"
            )

    _initialized = True
    from auth import hash_password

    try:
        demo_accounts = [
            ("rahul_das", "Rahul Das", "patient", None, None, "9000000001", None, "user_rahul_das"),
            ("anita_roy", "Anita Roy", "patient", None, None, "9000000002", None, "phone_9000000002"),
            (
                "dr_burdwan",
                "Dr. Sen",
                "doctor",
                "Burdwan District Hospital",
                "General Medicine",
                "9000000011",
                "WBMC-10241",
                "phone_9000000011",
            ),
            (
                "dr_sskm",
                "Dr. Chatterjee",
                "doctor",
                "SSKM Hospital Kolkata",
                "Pulmonology",
                "9000000012",
                "WBMC-20489",
                "phone_9000000012",
            ),
            (
                "nurse_burdwan",
                "Priya Das",
                "nurse",
                "Burdwan District Hospital",
                "Pathology Lab",
                "9000000021",
                "WBN-5012",
                "phone_9000000021",
            ),
        ]
        for (
            username,
            full_name,
            role,
            hospital,
            department,
            phone,
            reg_no,
            geniffy_space_id,
        ) in demo_accounts:
            password_hash = hash_password("demo123")
            if fetch_one("SELECT id FROM users WHERE username = ?", (username,)):
                update_user(
                    username=username,
                    full_name=full_name,
                    password_hash=password_hash,
                    role=role,
                    hospital=hospital,
                    department=department,
                    phone=phone,
                    reg_no=reg_no,
                    geniffy_space_id=geniffy_space_id,
                )
            else:
                create_user(
                    username=username,
                    full_name=full_name,
                    password_hash=password_hash,
                    role=role,
                    hospital=hospital,
                    department=department,
                    phone=phone,
                    reg_no=reg_no,
                    geniffy_space_id=geniffy_space_id,
                )
    except Exception:
        _initialized = False
        raise
    execute(
        """UPDATE appointments SET patient_phone = (
               SELECT phone FROM users WHERE users.username = appointments.patient_username
           ) WHERE patient_phone IS NULL"""
    )


def get_user(username: str) -> Optional[Dict[str, Any]]:
    return fetch_one("SELECT * FROM users WHERE username = ?", (username,))


def get_user_by_phone(phone: str) -> Optional[Dict[str, Any]]:
    return fetch_one("SELECT * FROM users WHERE phone = ?", (phone,))


def get_user_by_abha(abha_id: str) -> Optional[Dict[str, Any]]:
    return fetch_one("SELECT * FROM users WHERE abha_id = ?", (abha_id,))


def update_user_abha_id(username: str, abha_id: Optional[str]) -> Optional[Dict[str, Any]]:
    execute(
        "UPDATE users SET abha_id = ? WHERE username = ?",
        (abha_id, username),
    )
    return get_user(username)


def create_user(
    username: str,
    full_name: str,
    password_hash: str,
    role: str,
    hospital: Optional[str],
    department: Optional[str],
    phone: str,
    reg_no: Optional[str],
    geniffy_space_id: str,
    abha_id: Optional[str] = None,
) -> Dict[str, Any]:
    if not _initialized:
        initialize_database()
    unique_errors = [sqlite3.IntegrityError]
    if DATABASE_URL:
        from psycopg.errors import UniqueViolation

        unique_errors.append(UniqueViolation)
    try:
        with _connection() as connection:
            if DATABASE_URL:
                cursor = connection.execute(
                    """INSERT INTO users
                       (username, full_name, password_hash, role, hospital, department,
                        phone, reg_no, doctor_reg_no, abha_id, geniffy_space_id)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
                    (
                        username,
                        full_name,
                        password_hash,
                        role,
                        hospital,
                        department,
                        phone,
                        reg_no,
                        reg_no,
                        abha_id,
                        geniffy_space_id,
                    ),
                )
                user_id = cursor.fetchone()["id"]
                return dict(
                    connection.execute(
                        "SELECT * FROM users WHERE id = %s", (user_id,)
                    ).fetchone()
                )
            cursor = connection.execute(
                """INSERT INTO users
                   (username, full_name, password_hash, role, hospital, department,
                    phone, reg_no, doctor_reg_no, abha_id, geniffy_space_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    username,
                    full_name,
                    password_hash,
                    role,
                    hospital,
                    department,
                    phone,
                    reg_no,
                    reg_no,
                    abha_id,
                    geniffy_space_id,
                ),
            )
            return dict(
                connection.execute(
                    "SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)
                ).fetchone()
            )
    except tuple(unique_errors) as exc:
        raise UsernameAlreadyExists("That phone number is already registered.") from exc


def update_user(
    username: str,
    full_name: str,
    password_hash: str,
    role: str,
    hospital: Optional[str],
    department: Optional[str],
    phone: str,
    reg_no: Optional[str],
    geniffy_space_id: str,
) -> None:
    execute(
        """UPDATE users SET full_name = ?, password_hash = ?, role = ?, hospital = ?,
           department = ?, phone = ?, reg_no = ?, doctor_reg_no = ?, geniffy_space_id = ?
           WHERE username = ?""",
        (
            full_name,
            password_hash,
            role,
            hospital,
            department,
            phone,
            reg_no,
            reg_no,
            geniffy_space_id,
            username,
        ),
    )


def create_appointment(values: Dict[str, Any]) -> Dict[str, Any]:
    if not _initialized:
        initialize_database()
    columns = (
        "patient_phone",
        "patient_username",
        "patient_name",
        "hospital",
        "department",
        "symptoms_raw",
        "extracted_keywords",
        "triage_summary",
        "referred_from_appointment_id",
        "assigned_doctor_phone",
    )
    params = tuple(values.get(column) for column in columns)
    with _connection() as connection:
        if DATABASE_URL:
            cursor = connection.execute(
                """INSERT INTO appointments
                   (patient_phone, patient_username, patient_name, hospital, department, symptoms_raw,
                    extracted_keywords, triage_summary, referred_from_appointment_id, assigned_doctor_phone)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
                params,
            )
            appointment_id = cursor.fetchone()["id"]
            return dict(
                connection.execute(
                    "SELECT * FROM appointments WHERE id = %s", (appointment_id,)
                ).fetchone()
            )
        cursor = connection.execute(
            """INSERT INTO appointments
               (patient_phone, patient_username, patient_name, hospital, department, symptoms_raw,
                extracted_keywords, triage_summary, referred_from_appointment_id, assigned_doctor_phone)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            params,
        )
        return dict(
            connection.execute(
                "SELECT * FROM appointments WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        )


def get_appointment(appointment_id: int) -> Optional[Dict[str, Any]]:
    return fetch_one("SELECT * FROM appointments WHERE id = ?", (appointment_id,))


def get_referral_booking(source_appointment_id: int) -> Optional[Dict[str, Any]]:
    """Return the booked appointment created from a given source referral appointment."""
    return fetch_one(
        "SELECT * FROM appointments WHERE referred_from_appointment_id = ?",
        (source_appointment_id,),
    )


def list_referral_bookings(source_ids: List[int]) -> Dict[int, int]:
    """Map source appointment IDs to the appointment IDs booked from their referrals."""
    unique_ids = [int(item) for item in dict.fromkeys(source_ids) if item is not None]
    if not unique_ids:
        return {}
    placeholders = ", ".join("?" for _ in unique_ids)
    rows = fetch_all(
        "SELECT id, referred_from_appointment_id FROM appointments "
        "WHERE referred_from_appointment_id IN ({})".format(placeholders),
        tuple(unique_ids),
    )
    return {
        int(row["referred_from_appointment_id"]): int(row["id"])
        for row in rows
        if row.get("referred_from_appointment_id") is not None
    }


def list_appointments(
    patient_username: Optional[str] = None,
    patient_phone: Optional[str] = None,
    hospital: Optional[str] = None,
    status: Optional[str] = None,
) -> List[Dict[str, Any]]:
    conditions = []
    params: List[Any] = []
    if patient_username:
        conditions.append("patient_username = ?")
        params.append(patient_username)
    if patient_phone:
        conditions.append("patient_phone = ?")
        params.append(patient_phone)
    if hospital:
        conditions.append("hospital = ?")
        params.append(hospital)
    if status:
        conditions.append("status = ?")
        params.append(status)
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    return fetch_all(
        "SELECT * FROM appointments{} ORDER BY created_at DESC, id DESC".format(where),
        tuple(params),
    )


def complete_appointment(
    appointment_id: int, completion: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    if not _initialized:
        initialize_database()
    values = (
        completion["prescription_medicines"],
        completion["tests_ordered"],
        completion["ordered_tests"],
        completion["referred"],
        completion.get("referral_hospital"),
        completion.get("referral_department"),
        completion.get("referral_reason"),
        completion.get("referred_to_department"),
        completion.get("referred_to_doctor_phone"),
        completion.get("specialist_exam_json"),
        completion.get("diagnosis"),
        completion.get("doctor_notes"),
        completion.get("completed_by_doctor"),
        appointment_id,
    )
    with _connection() as connection:
        if DATABASE_URL:
            cursor = connection.execute(
                """UPDATE appointments SET status = 'completed',
                   prescription_medicines = %s, tests_ordered = %s, ordered_tests = %s,
                   referred = %s, referral_hospital = %s, referral_department = %s,
                   referral_reason = %s, referred_to_department = %s,
                   referred_to_doctor_phone = %s, specialist_exam_json = %s,
                   diagnosis = %s, doctor_notes = %s,
                   completed_by_doctor = %s,
                   completed_at = CURRENT_TIMESTAMP
                   WHERE id = %s AND status = 'booked' RETURNING id""",
                values,
            )
            row = cursor.fetchone()
            if row is None:
                return None
            if completion.get("lab_order"):
                _insert_lab_order(connection, completion["lab_order"])
            documents = completion.get("documents")
            if documents is None and completion.get("document"):
                documents = [completion["document"]]
            for document in documents or []:
                _insert_clinical_document(connection, document)
            return _row_dict(
                connection.execute(
                    "SELECT * FROM appointments WHERE id = %s", (row["id"],)
                ).fetchone()
            )
        cursor = connection.execute(
            """UPDATE appointments SET status = 'completed',
               prescription_medicines = ?, tests_ordered = ?, ordered_tests = ?,
               referred = ?, referral_hospital = ?, referral_department = ?,
               referral_reason = ?, referred_to_department = ?,
               referred_to_doctor_phone = ?, specialist_exam_json = ?,
               diagnosis = ?, doctor_notes = ?,
               completed_by_doctor = ?,
               completed_at = CURRENT_TIMESTAMP
               WHERE id = ? AND status = 'booked'""",
            values,
        )
        if cursor.rowcount and completion.get("lab_order"):
            _insert_lab_order(connection, completion["lab_order"])
        if cursor.rowcount:
            documents = completion.get("documents")
            if documents is None and completion.get("document"):
                documents = [completion["document"]]
            for document in documents or []:
                _insert_clinical_document(connection, document)
        return _row_dict(
            connection.execute(
                "SELECT * FROM appointments WHERE id = ?", (appointment_id,)
            ).fetchone()
        )


def _insert_lab_order(connection: Any, values: Dict[str, Any]) -> int:
    if DATABASE_URL:
        cursor = connection.execute(
            """INSERT INTO lab_orders
               (appointment_id, patient_phone, patient_name, hospital, ordered_by_doctor,
                tests_requested, instructions)
               VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id""",
            (
                values["appointment_id"],
                values["patient_phone"],
                values["patient_name"],
                values["hospital"],
                values["ordered_by_doctor"],
                values["tests_requested"],
                values.get("instructions", ""),
            ),
        )
        return cursor.fetchone()["id"]
    cursor = connection.execute(
        """INSERT INTO lab_orders
           (appointment_id, patient_phone, patient_name, hospital, ordered_by_doctor,
            tests_requested, instructions)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            values["appointment_id"],
            values["patient_phone"],
            values["patient_name"],
            values["hospital"],
            values["ordered_by_doctor"],
            values["tests_requested"],
            values.get("instructions", ""),
        ),
    )
    return cursor.lastrowid


def _insert_clinical_document(connection: Any, values: Dict[str, Any]) -> int:
    columns = (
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
    )
    params = tuple(values.get(column) for column in columns)
    if DATABASE_URL:
        cursor = connection.execute(
            """INSERT INTO clinical_documents
               (patient_phone, doc_type, appointment_id, lab_order_id, hospital,
                uploaded_by_name, uploaded_by_role, filename, content_type, file_data)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
            params,
        )
        return cursor.fetchone()["id"]
    cursor = connection.execute(
        """INSERT INTO clinical_documents
           (patient_phone, doc_type, appointment_id, lab_order_id, hospital,
            uploaded_by_name, uploaded_by_role, filename, content_type, file_data)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        params,
    )
    return cursor.lastrowid


def _insert_memory_sync(connection: Any, values: Dict[str, Any]) -> int:
    params = (
        values["idempotency_key"],
        values["patient_phone"],
        values["geniffy_space_id"],
        values["payload_text"],
        values["source_type"],
        str(values["source_id"]),
        values.get("attempts", 0),
    )
    if DATABASE_URL:
        cursor = connection.execute(
            """INSERT INTO memory_sync_outbox
               (idempotency_key, patient_phone, geniffy_space_id, payload_text,
                source_type, source_id, attempts)
               VALUES (%s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (idempotency_key) DO NOTHING RETURNING id""",
            params,
        )
        row = cursor.fetchone()
        if row:
            return row["id"]
        row = connection.execute(
            "SELECT id FROM memory_sync_outbox WHERE idempotency_key = %s",
            (values["idempotency_key"],),
        ).fetchone()
        return row["id"]
    cursor = connection.execute(
        """INSERT INTO memory_sync_outbox
           (idempotency_key, patient_phone, geniffy_space_id, payload_text,
            source_type, source_id, attempts)
           VALUES (?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(idempotency_key) DO NOTHING""",
        params,
    )
    row = connection.execute(
        "SELECT id FROM memory_sync_outbox WHERE idempotency_key = ?",
        (values["idempotency_key"],),
    ).fetchone()
    return row["id"]


def get_lab_order(order_id: int) -> Optional[Dict[str, Any]]:
    return fetch_one("SELECT * FROM lab_orders WHERE id = ?", (order_id,))


def list_lab_orders(
    patient_phone: Optional[str] = None,
    hospital: Optional[str] = None,
    status: Optional[str] = None,
) -> List[Dict[str, Any]]:
    conditions = []
    params: List[Any] = []
    if patient_phone:
        conditions.append("patient_phone = ?")
        params.append(patient_phone)
    if hospital:
        conditions.append("hospital = ?")
        params.append(hospital)
    if status:
        conditions.append("status = ?")
        params.append(status)
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    return fetch_all(
        "SELECT * FROM lab_orders{} ORDER BY created_at DESC, id DESC".format(where),
        tuple(params),
    )


def complete_lab_order(
    order_id: int, completion: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    if not _initialized:
        initialize_database()
    values = (
        completion["result_summary"],
        completion["result_details"],
        completion.get("report_image_name"),
        completion["completed_by_nurse"],
        order_id,
    )
    with _connection() as connection:
        if DATABASE_URL:
            cursor = connection.execute(
                """UPDATE lab_orders SET status = 'completed', result_summary = %s,
                   result_details = %s, report_image_name = %s, completed_by_nurse = %s,
                   completed_at = CURRENT_TIMESTAMP
                   WHERE id = %s AND status = 'pending' RETURNING id""",
                values,
            )
            row = cursor.fetchone()
            if row is None:
                return None
            documents = completion.get("documents")
            if documents is None and completion.get("document"):
                documents = [completion["document"]]
            for document in documents or []:
                _insert_clinical_document(connection, document)
            return _row_dict(
                connection.execute(
                    "SELECT * FROM lab_orders WHERE id = %s", (row["id"],)
                ).fetchone()
            )
        cursor = connection.execute(
            """UPDATE lab_orders SET status = 'completed', result_summary = ?,
               result_details = ?, report_image_name = ?, completed_by_nurse = ?,
               completed_at = CURRENT_TIMESTAMP
               WHERE id = ? AND status = 'pending'""",
            values,
        )
        if not cursor.rowcount:
            return None
        documents = completion.get("documents")
        if documents is None and completion.get("document"):
            documents = [completion["document"]]
        for document in documents or []:
            _insert_clinical_document(connection, document)
        return _row_dict(
            connection.execute(
                "SELECT * FROM lab_orders WHERE id = ?", (order_id,)
            ).fetchone()
        )


def get_clinical_document(document_id: int) -> Optional[Dict[str, Any]]:
    return fetch_one(
        "SELECT * FROM clinical_documents WHERE id = ?", (document_id,)
    )


def list_clinical_documents(
    patient_phone: Optional[str] = None,
    appointment_id: Optional[int] = None,
    lab_order_id: Optional[int] = None,
) -> List[Dict[str, Any]]:
    conditions = []
    params: List[Any] = []
    if patient_phone:
        conditions.append("patient_phone = ?")
        params.append(patient_phone)
    if appointment_id is not None:
        conditions.append("appointment_id = ?")
        params.append(appointment_id)
    if lab_order_id is not None:
        conditions.append("lab_order_id = ?")
        params.append(lab_order_id)
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    return fetch_all(
        """SELECT id, patient_phone, doc_type, appointment_id, lab_order_id,
                  hospital, uploaded_by_name, uploaded_by_role, filename,
                  content_type, created_at
           FROM clinical_documents{} ORDER BY created_at DESC, id DESC""".format(where),
        tuple(params),
    )


def enqueue_memory_sync(
    patient_phone: str,
    geniffy_space_id: str,
    payload_text: str,
    source_type: str,
    source_id: str,
    attempts: int = 0,
) -> int:
    if not payload_text.strip():
        raise ValueError("A clinical memory record is required.")
    if not _initialized:
        initialize_database()
    idempotency_key = "{}:{}".format(source_type, source_id)
    with _connection() as connection:
        return _insert_memory_sync(
            connection,
            {
                "idempotency_key": idempotency_key,
                "patient_phone": patient_phone,
                "geniffy_space_id": geniffy_space_id,
                "payload_text": payload_text,
                "source_type": source_type,
                "source_id": source_id,
                "attempts": attempts,
            },
        )


def list_memory_sync_items(
    patient_phone: str, status: Optional[str] = None
) -> List[Dict[str, Any]]:
    conditions = ["patient_phone = ?"]
    params: List[Any] = [patient_phone]
    if status:
        conditions.append("status = ?")
        params.append(status)
    return fetch_all(
        "SELECT * FROM memory_sync_outbox WHERE {} ORDER BY created_at, id".format(
            " AND ".join(conditions)
        ),
        tuple(params),
    )


def mark_memory_sync_synced(item_id: int, attempts: int = 0) -> None:
    execute(
        """UPDATE memory_sync_outbox
           SET status = 'synced', payload_text = '', last_error = NULL,
               attempts = attempts + ?, synced_at = CURRENT_TIMESTAMP
           WHERE id = ? AND status != 'synced'""",
        (attempts, item_id),
    )


def cancel_memory_sync_for_space(geniffy_space_id: str) -> None:
    execute(
        """UPDATE memory_sync_outbox
           SET status = 'failed', payload_text = '', last_error = 'cancelled'
           WHERE geniffy_space_id = ?
             AND status = 'pending'""",
        (geniffy_space_id,),
    )


def mark_memory_sync_failed(
    item_id: int, error_code: str, attempts: int = 0, keep_pending: bool = False
) -> None:
    new_status = "pending" if keep_pending else "failed"
    execute(
        """UPDATE memory_sync_outbox
           SET status = ?, last_error = ?, attempts = attempts + ?
           WHERE id = ? AND status != 'synced'""",
        (new_status, error_code[:80], attempts, item_id),
    )


def retry_failed_memory_sync(patient_phone: str) -> int:
    return execute(
        """UPDATE memory_sync_outbox
           SET status = 'pending', last_error = NULL
           WHERE patient_phone = ? AND status = 'failed'
             AND last_error != 'cancelled'""",
        (patient_phone,),
    )


def get_memory_sync_item(item_id: int) -> Optional[Dict[str, Any]]:
    return fetch_one(
        "SELECT * FROM memory_sync_outbox WHERE id = ?", (item_id,)
    )


def get_memory_sync_item_by_key(
    idempotency_key: str,
) -> Optional[Dict[str, Any]]:
    return fetch_one(
        "SELECT * FROM memory_sync_outbox WHERE idempotency_key = ?",
        (idempotency_key,),
    )


def _normalize_doctor_profile(row: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not row:
        return None
    result = dict(row)
    result["is_specialist"] = bool(result.get("is_specialist"))
    result["experience_years"] = int(result.get("experience_years") or 0)
    created_at = result.get("created_at")
    if hasattr(created_at, "isoformat"):
        result["created_at"] = created_at.isoformat()
    return result


def upsert_doctor_profile(profile: Dict[str, Any]) -> Dict[str, Any]:
    """Insert or update a doctor profile row idempotently by phone."""
    if not _initialized:
        initialize_database()
    is_specialist_value = (
        bool(profile.get("is_specialist", True))
        if DATABASE_URL
        else int(bool(profile.get("is_specialist", True)))
    )
    params = (
        profile["phone"],
        profile["full_name"],
        profile["hospital"],
        profile["department"],
        profile["qualifications"],
        profile["registration_no"],
        profile.get("council", "WBMC (Demo)"),
        profile["designation"],
        int(profile.get("experience_years", 0)),
        profile["opd_schedule"],
        profile["room_label"],
        profile["sub_specialty"],
        profile.get("languages", "EN, BN"),
        is_specialist_value,
    )
    with _connection() as connection:
        if DATABASE_URL:
            connection.execute(
                """INSERT INTO doctor_profiles
                   (phone, full_name, hospital, department, qualifications, registration_no,
                    council, designation, experience_years, opd_schedule, room_label,
                    sub_specialty, languages, is_specialist)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                   ON CONFLICT (phone) DO UPDATE SET
                    full_name = EXCLUDED.full_name,
                    hospital = EXCLUDED.hospital,
                    department = EXCLUDED.department,
                    qualifications = EXCLUDED.qualifications,
                    registration_no = EXCLUDED.registration_no,
                    council = EXCLUDED.council,
                    designation = EXCLUDED.designation,
                    experience_years = EXCLUDED.experience_years,
                    opd_schedule = EXCLUDED.opd_schedule,
                    room_label = EXCLUDED.room_label,
                    sub_specialty = EXCLUDED.sub_specialty,
                    languages = EXCLUDED.languages,
                    is_specialist = EXCLUDED.is_specialist""",
                params,
            )
            row = connection.execute(
                "SELECT * FROM doctor_profiles WHERE phone = %s",
                (profile["phone"],),
            ).fetchone()
            return _normalize_doctor_profile(dict(row))
        connection.execute(
            """INSERT INTO doctor_profiles
               (phone, full_name, hospital, department, qualifications, registration_no,
                council, designation, experience_years, opd_schedule, room_label,
                sub_specialty, languages, is_specialist)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT (phone) DO UPDATE SET
                full_name = excluded.full_name,
                hospital = excluded.hospital,
                department = excluded.department,
                qualifications = excluded.qualifications,
                registration_no = excluded.registration_no,
                council = excluded.council,
                designation = excluded.designation,
                experience_years = excluded.experience_years,
                opd_schedule = excluded.opd_schedule,
                room_label = excluded.room_label,
                sub_specialty = excluded.sub_specialty,
                languages = excluded.languages,
                is_specialist = excluded.is_specialist""",
            params,
        )
        row = connection.execute(
            "SELECT * FROM doctor_profiles WHERE phone = ?",
            (profile["phone"],),
        ).fetchone()
        return _normalize_doctor_profile(dict(row))


def get_doctor_profile(phone: str) -> Optional[Dict[str, Any]]:
    row = fetch_one("SELECT * FROM doctor_profiles WHERE phone = ?", (phone,))
    return _normalize_doctor_profile(row)


def list_doctor_profiles(
    hospital: Optional[str] = None,
    department: Optional[str] = None,
) -> List[Dict[str, Any]]:
    conditions = []
    params: List[Any] = []
    if hospital:
        conditions.append("hospital = ?")
        params.append(hospital)
    if department:
        if department in ("Pulmonary Medicine", "Pulmonology"):
            conditions.append("department IN (?, ?)")
            params.extend(["Pulmonary Medicine", "Pulmonology"])
        else:
            conditions.append("department = ?")
            params.append(department)
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    rows = fetch_all(
        "SELECT * FROM doctor_profiles{} ORDER BY hospital ASC, is_specialist ASC, full_name ASC".format(
            where
        ),
        tuple(params),
    )
    return [_normalize_doctor_profile(row) for row in rows if row]


def list_pathlab_nurses(hospital: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return public non-sensitive Pathlab nurse accounts, optionally filtered by hospital."""
    if hospital:
        rows = fetch_all(
            "SELECT phone, full_name, hospital, department, reg_no "
            "FROM users WHERE role = 'nurse' AND hospital = ? "
            "ORDER BY hospital ASC, full_name ASC",
            (hospital,),
        )
    else:
        rows = fetch_all(
            "SELECT phone, full_name, hospital, department, reg_no "
            "FROM users WHERE role = 'nurse' "
            "ORDER BY hospital ASC, full_name ASC"
        )
    return [dict(row) for row in rows]


def remove_legacy_user_by_name(full_name: str) -> int:
    """Remove a specific legacy user by case-insensitive full_name."""
    target = full_name.strip().casefold()
    if not target:
        return 0
    removed = execute(
        "DELETE FROM users WHERE LOWER(TRIM(full_name)) = ?",
        (target,),
    )
    execute(
        "DELETE FROM doctor_profiles WHERE LOWER(TRIM(full_name)) = ?",
        (target,),
    )
    return removed


def set_appointment_consent(appointment_id: int, granted: bool) -> Optional[Dict[str, Any]]:
    """Update patient read-consent flag for a booked appointment."""
    value = bool(granted) if DATABASE_URL else int(bool(granted))
    execute(
        "UPDATE appointments SET history_access_consent = ? WHERE id = ?",
        (value, appointment_id),
    )
    return get_appointment(appointment_id)


def record_audit_log(
    patient_phone: str,
    actor_user_id: str,
    actor_name: str,
    actor_role: str,
    hospital: Optional[str],
    action: str,
    allowed: bool,
    detail: Optional[str] = None,
) -> None:
    """Append an access audit entry for patient transparency."""
    if not _initialized:
        initialize_database()
    allowed_value = bool(allowed) if DATABASE_URL else int(bool(allowed))
    execute(
        """INSERT INTO clinical_audit_logs
           (patient_phone, actor_user_id, actor_name, actor_role, hospital, action, allowed, detail)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            patient_phone,
            actor_user_id,
            actor_name,
            actor_role,
            hospital,
            action,
            allowed_value,
            detail,
        ),
    )


def list_audit_logs(patient_phone: str, limit: int = 30) -> List[Dict[str, Any]]:
    rows = fetch_all(
        "SELECT id, patient_phone, actor_user_id, actor_name, actor_role, hospital, "
        "action, allowed, detail, created_at FROM clinical_audit_logs "
        "WHERE patient_phone = ? ORDER BY id DESC LIMIT ?",
        (patient_phone, max(1, min(int(limit), 100))),
    )
    result = []
    for row in rows:
        item = dict(row)
        item["allowed"] = bool(item.get("allowed"))
        created_at = item.get("created_at")
        if hasattr(created_at, "isoformat"):
            item["created_at"] = created_at.isoformat()
        result.append(item)
    return result
