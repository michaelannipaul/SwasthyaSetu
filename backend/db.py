"""Persistence for accounts and OPD appointments."""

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
                role TEXT NOT NULL CHECK (role IN ('patient', 'doctor')),
                hospital TEXT,
                department TEXT,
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
                role TEXT NOT NULL CHECK (role IN ('patient', 'doctor')),
                hospital TEXT,
                department TEXT,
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
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""",
        ]
    with _connection() as connection:
        for statement in statements:
            connection.execute(statement)

    _initialized = True
    from auth import hash_password

    try:
        demo_accounts = [
            ("rahul_das", "Rahul Das", "patient", None, None),
            ("anita_roy", "Anita Roy", "patient", None, None),
            (
                "dr_burdwan",
                "Dr. Sen",
                "doctor",
                "Burdwan District Hospital",
                "General Medicine",
            ),
            (
                "dr_sskm",
                "Dr. Chatterjee",
                "doctor",
                "SSKM Hospital Kolkata",
                "Pulmonology",
            ),
        ]
        for username, full_name, role, hospital, department in demo_accounts:
            if not fetch_one("SELECT id FROM users WHERE username = ?", (username,)):
                create_user(
                    username=username,
                    full_name=full_name,
                    password_hash=hash_password("demo123"),
                    role=role,
                    hospital=hospital,
                    department=department,
                    geniffy_space_id="user_{}".format(username),
                )
    except Exception:
        _initialized = False
        raise


def get_user(username: str) -> Optional[Dict[str, Any]]:
    return fetch_one("SELECT * FROM users WHERE username = ?", (username,))


def create_user(
    username: str,
    full_name: str,
    password_hash: str,
    role: str,
    hospital: Optional[str],
    department: Optional[str],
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
                       (username, full_name, password_hash, role, hospital, department, geniffy_space_id)
                       VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id""",
                    (
                        username,
                        full_name,
                        password_hash,
                        role,
                        hospital,
                        department,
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
                   (username, full_name, password_hash, role, hospital, department, geniffy_space_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    username,
                    full_name,
                    password_hash,
                    role,
                    hospital,
                    department,
                    geniffy_space_id,
                ),
            )
            return dict(
                connection.execute(
                    "SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)
                ).fetchone()
            )
    except tuple(unique_errors) as exc:
        raise UsernameAlreadyExists("That username is already registered.") from exc


def create_appointment(values: Dict[str, Any]) -> Dict[str, Any]:
    if not _initialized:
        initialize_database()
    columns = (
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
                   (patient_username, patient_name, hospital, department, symptoms_raw,
                    extracted_keywords, triage_summary)
                   VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id""",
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
               (patient_username, patient_name, hospital, department, symptoms_raw,
                extracted_keywords, triage_summary)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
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
    hospital: Optional[str] = None,
    status: Optional[str] = None,
) -> List[Dict[str, Any]]:
    conditions = []
    params: List[Any] = []
    if patient_username:
        conditions.append("patient_username = ?")
        params.append(patient_username)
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


def complete_appointment(appointment_id: int) -> Optional[Dict[str, Any]]:
    if not _initialized:
        initialize_database()
    with _connection() as connection:
        if DATABASE_URL:
            cursor = connection.execute(
                """UPDATE appointments SET status = 'completed'
                   WHERE id = %s RETURNING id""",
                (appointment_id,),
            )
            row = cursor.fetchone()
            if row is None:
                return None
            return _row_dict(
                connection.execute(
                    "SELECT * FROM appointments WHERE id = %s", (row["id"],)
                ).fetchone()
            )
        connection.execute(
            "UPDATE appointments SET status = 'completed' WHERE id = ?",
            (appointment_id,),
        )
        return _row_dict(
            connection.execute(
                "SELECT * FROM appointments WHERE id = ?", (appointment_id,)
            ).fetchone()
        )
