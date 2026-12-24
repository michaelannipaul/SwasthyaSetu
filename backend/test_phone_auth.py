"""Phone identity, signup verification and account-isolation tests."""

import pytest

import main
from auth import normalize_phone_number
from db import get_user_by_phone
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def _register_patient(name, phone):
    return client.post(
        "/api/auth/register",
        json={
            "full_name": name,
            "phone": phone,
            "password": "secure-password",
            "role": "patient",
        },
    )


def test_phone_normalization_accepts_indian_prefix_and_separators():
    assert normalize_phone_number("+91 90000-00001") == "9000000001"
    assert normalize_phone_number("91-90000-00001") == "9000000001"
    with pytest.raises(ValueError):
        normalize_phone_number("९००००००००१")


def test_login_uses_phone_and_password_only():
    response = client.post(
        "/api/auth/login",
        json={"phone": "+91 90000-00001", "password": "demo123"},
    )
    assert response.status_code == 200
    profile = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer {}".format(response.json()["access_token"])},
    )
    assert profile.json()["user_id"] == "rahul_das"
    assert profile.json()["role"] == "patient"
    extra_identity = client.post(
        "/api/auth/login",
        json={"phone": "9000000001", "password": "demo123", "username": "rahul_das"},
    )
    assert extra_identity.status_code == 422


def test_duplicate_normalized_phone_is_rejected():
    first = _register_patient("Phone Owner", "+91 90000-00123")
    second = _register_patient("Another Owner", "900-000-0123")
    assert first.status_code == 201
    assert second.status_code == 409


def test_same_name_with_different_phones_gets_isolated_memory_spaces():
    first = _register_patient("Same Full Name", "9000000131")
    second = _register_patient("Same Full Name", "9000000132")
    assert first.status_code == 201
    assert second.status_code == 201
    first_user = get_user_by_phone("9000000131")
    second_user = get_user_by_phone("9000000132")
    assert first_user["full_name"] == second_user["full_name"]
    assert first_user["geniffy_space_id"] == "phone_9000000131"
    assert second_user["geniffy_space_id"] == "phone_9000000132"
    assert first_user["geniffy_space_id"] != second_user["geniffy_space_id"]


def test_demo_phone_seeds_preserve_rahuls_existing_geniffy_space():
    rahul = get_user_by_phone("9000000001")
    anita = get_user_by_phone("9000000002")
    assert rahul["geniffy_space_id"] == "user_rahul_das"
    assert anita["geniffy_space_id"] == "phone_9000000002"


def test_doctor_signup_requires_registration_number_and_admin_code(monkeypatch):
    monkeypatch.setenv("DOCTOR_ADMIN_CODE", "private-test-code")
    base = {
        "full_name": "Doctor Example",
        "phone": "9000000141",
        "password": "secure-password",
        "role": "doctor",
        "hospital": "Burdwan District Hospital",
        "department": "General Medicine",
        "reg_no": "WBMC-TEST",
    }
    no_registration = dict(base)
    no_registration.pop("reg_no")
    assert client.post("/api/auth/register", json=no_registration).status_code == 422

    invalid_code = client.post(
        "/api/auth/register",
        json={**base, "admin_code": "wrong-code"},
    )
    missing_code = client.post("/api/auth/register", json=base)
    assert invalid_code.status_code == 403
    assert missing_code.status_code == 403

    registered = client.post(
        "/api/auth/register",
        json={**base, "admin_code": "private-test-code"},
    )
    assert registered.status_code == 201
    assert "admin_code" not in registered.json()
    account = get_user_by_phone("9000000141")
    assert account["reg_no"] == "WBMC-TEST"
    assert account["role"] == "doctor"


def test_nurse_signup_requires_its_code_and_seeds_pathlab_department(monkeypatch):
    monkeypatch.setenv("NURSE_ADMIN_CODE", "private-nurse-code")
    data = {
        "full_name": "Nurse Example",
        "phone": "9000000142",
        "password": "secure-password",
        "role": "nurse",
        "hospital": "Burdwan District Hospital",
        "reg_no": "WBN-TEST",
    }
    assert client.post("/api/auth/register", json=data).status_code == 403
    response = client.post(
        "/api/auth/register",
        json={**data, "admin_code": "private-nurse-code"},
    )
    assert response.status_code == 201
    assert response.json()["role"] == "nurse"
    assert "admin_code" not in response.json()
    account = get_user_by_phone("9000000142")
    assert account["reg_no"] == "WBN-TEST"
    assert account["department"] == "Pathology Lab"


def test_nurse_demo_account_is_seeded():
    nurse = get_user_by_phone("9000000021")
    assert nurse["role"] == "nurse"
    assert nurse["reg_no"] == "WBN-5012"
    assert nurse["department"] == "Pathology Lab"
    assert nurse["geniffy_space_id"] == "phone_9000000021"


def test_patient_can_link_14_digit_abha_id():
    login = client.post(
        "/api/auth/login",
        json={"phone": "9000000001", "password": "demo123"},
    )
    assert login.status_code == 200
    headers = {"Authorization": "Bearer {}".format(login.json()["access_token"])}

    invalid = client.post("/api/auth/abha", headers=headers, json={"abha_id": "12345"})
    assert invalid.status_code == 422

    linked = client.post(
        "/api/auth/abha",
        headers=headers,
        json={"abha_id": "91-1234-5678-9012"},
    )
    assert linked.status_code == 200
    assert linked.json()["abha_id"] == "91123456789012"

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["abha_id"] == "91123456789012"

    other_login = client.post(
        "/api/auth/login",
        json={"phone": "9000000002", "password": "demo123"},
    )
    other_headers = {"Authorization": "Bearer {}".format(other_login.json()["access_token"])}
    duplicate = client.post(
        "/api/auth/abha",
        headers=other_headers,
        json={"abha_id": "91123456789012"},
    )
    assert duplicate.status_code == 409
