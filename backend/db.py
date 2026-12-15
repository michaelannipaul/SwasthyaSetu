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
        with psycopg.connect(DATABASE_URL, row_factory=dict_row) as connection:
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
                doctor_notes TEXT,
                completed_by_doctor TEXT,
                completed_at TIMESTAMPTZ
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
                doctor_notes TEXT,
                completed_by_doctor TEXT,
                completed_at TEXT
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
        ]
    with _connection() as connection:
        for statement in statements:
            connection.execute(statement)
        if DATABASE_URL:
            migrations = [
                ("users", "phone", "TEXT"),
                ("users", "reg_no", "TEXT"),
                ("users", "doctor_reg_no", "TEXT"),
                ("appointments", "patient_phone", "TEXT"),
                ("appointments", "prescription_medicines", "TEXT NOT NULL DEFAULT '[]'"),
                ("appointments", "tests_ordered", "BOOLEAN NOT NULL DEFAULT FALSE"),
                ("appointments", "ordered_tests", "TEXT NOT NULL DEFAULT '[]'"),
                ("appointments", "referred", "BOOLEAN NOT NULL DEFAULT FALSE"),
                ("appointments", "referral_hospital", "TEXT"),
                ("appointments", "referral_department", "TEXT"),
                ("appointments", "referral_reason", "TEXT"),
                ("appointments", "doctor_notes", "TEXT"),
                ("appointments", "completed_by_doctor", "TEXT"),
                ("appointments", "completed_at", "TIMESTAMPTZ"),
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
                "ALTER TABLE users DROP CONSTRAINT IF EXISTS users_role_check"
            )
            connection.execute(
                """ALTER TABLE users ADD CONSTRAINT users_role_check
                   CHECK (role IN ('patient', 'doctor', 'nurse'))"""
            )
            connection.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS users_phone_unique_idx ON users(phone)"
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
        else:
            migrations = {
                "users": {
                    "phone": "TEXT",
                    "reg_no": "TEXT",
                    "doctor_reg_no": "TEXT",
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
                    "doctor_notes": "TEXT",
                    "completed_by_doctor": "TEXT",
                    "completed_at": "TEXT",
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
                            geniffy_space_id TEXT NOT NULL
                        )"""
                    )
                connection.execute(
                    """INSERT INTO users_three_roles
                           (id, username, full_name, password_hash, role, hospital, department,
                            phone, reg_no, doctor_reg_no, geniffy_space_id)
                           SELECT id, username, full_name, password_hash, role, hospital, department,
                                  phone, reg_no, doctor_reg_no, geniffy_space_id FROM users"""
                )
                connection.execute("DROP TABLE users")
                connection.execute("ALTER TABLE users_three_roles RENAME TO users")
            connection.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS users_phone_unique_idx ON users(phone)"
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
                        phone, reg_no, doctor_reg_no, geniffy_space_id)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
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
                    phone, reg_no, doctor_reg_no, geniffy_space_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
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
    )
    params = tuple(values[column] for column in columns)
    with _connection() as connection:
        if DATABASE_URL:
            cursor = connection.execute(
                """INSERT INTO appointments
                   (patient_phone, patient_username, patient_name, hospital, department, symptoms_raw,
                    extracted_keywords, triage_summary)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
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
                extracted_keywords, triage_summary)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            params,
        )
        return dict(
            connection.execute(
                "SELECT * FROM appointments WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        )


def get_appointment(appointment_id: int) -> Optional[Dict[str, Any]]:
    return fetch_one("SELECT * FROM appointments WHERE id = ?", (appointment_id,))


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
                   referral_reason = %s, doctor_notes = %s, completed_by_doctor = %s,
                   completed_at = CURRENT_TIMESTAMP
                   WHERE id = %s AND status = 'booked' RETURNING id""",
                values,
            )
            row = cursor.fetchone()
            if row is None:
                return None
            if completion.get("lab_order"):
                _insert_lab_order(connection, completion["lab_order"])
            if completion.get("document"):
                _insert_clinical_document(connection, completion["document"])
            return _row_dict(
                connection.execute(
                    "SELECT * FROM appointments WHERE id = %s", (row["id"],)
                ).fetchone()
            )
        cursor = connection.execute(
            """UPDATE appointments SET status = 'completed',
               prescription_medicines = ?, tests_ordered = ?, ordered_tests = ?,
               referred = ?, referral_hospital = ?, referral_department = ?,
               referral_reason = ?, doctor_notes = ?, completed_by_doctor = ?,
               completed_at = CURRENT_TIMESTAMP
               WHERE id = ? AND status = 'booked'""",
            values,
        )
        if cursor.rowcount and completion.get("lab_order"):
            _insert_lab_order(connection, completion["lab_order"])
        if cursor.rowcount and completion.get("document"):
            _insert_clinical_document(connection, completion["document"])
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
            if completion.get("document"):
                _insert_clinical_document(connection, completion["document"])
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
        if completion.get("document"):
            _insert_clinical_document(connection, completion["document"])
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
