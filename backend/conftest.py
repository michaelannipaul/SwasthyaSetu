"""Isolate API tests from configured production databases and Geniffy credentials."""

import sqlite3

import pytest

import db
import main


@pytest.fixture(autouse=True)
def isolate_database_and_memory(monkeypatch):
    connection = sqlite3.connect(":memory:", check_same_thread=False)
    connection.row_factory = sqlite3.Row
    monkeypatch.setenv("DISABLE_EXTERNAL_CATALOG", "1")
    monkeypatch.setattr(db, "DATABASE_URL", "")
    monkeypatch.setattr(db, "_sqlite_connection", connection)
    monkeypatch.setattr(db, "_initialized", False)
    db.initialize_database()
    monkeypatch.setattr(main, "remember", lambda *_args: None)
    with main._memory_sync_futures_lock:
        main._memory_sync_futures.clear()
        main._synced_memory_sync_keys.clear()
    yield
    connection.close()
