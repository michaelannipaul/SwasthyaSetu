"""Offline tests for OPD booking, role boundaries and visit completion."""

import main
from main import app
from fastapi.testclient import TestClient

client = TestClient(app)
DEMO_PHONES = {
    "rahul_das": "9000000001",
    "anita_roy": "9000000002",
    "dr_burdwan": "9000000011",
    "dr_sskm": "9000000012",
}


def _token(username, password="demo123"):
    response = client.post(
        "/api/auth/login",
        json={"phone": DEMO_PHONES.get(username, username), "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_registration_and_login_use_persisted_role():
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "New Patient",
            "phone": "9000000099",
            "password": "secure-demo-password",
            "role": "patient",
        },
    )
    assert response.status_code == 201
    profile = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer {}".format(response.json()["access_token"])},
    )
    assert profile.json()["role"] == "patient"
    assert profile.json()["display_name"] == "New Patient"


def test_patient_triage_and_booking_appear_to_the_assigned_doctor(monkeypatch):
    monkeypatch.setattr(
        main.ai,
        "triage_symptoms",
        lambda symptoms, language: {
            "keywords": ["cough", "fever"],
            "department": "Pulmonology",
            "reason": "Symptoms concern the respiratory system.",
            "disclaimer": "OPD routing only.",
        },
    )
    patient_token = _token("rahul_das")
    headers = {"Authorization": "Bearer {}".format(patient_token)}
    triage = client.post(
        "/api/triage",
        headers=headers,
        json={"symptoms": "Cough and fever", "language": "en"},
    )
    assert triage.status_code == 200
    appointment = client.post(
        "/api/appointments",
        headers=headers,
        json={
            "hospital": "SSKM Hospital Kolkata",
            "department": "Pulmonology",
            "symptoms_raw": "Cough and fever",
            "extracted_keywords": triage.json()["keywords"],
            "triage_summary": triage.json()["reason"],
        },
    )
    assert appointment.status_code == 201
    assert appointment.json()["status"] == "booked"
    doctor = client.get(
        "/api/appointments",
        headers={"Authorization": "Bearer {}".format(_token("dr_sskm"))},
    )
    assert appointment.json()["id"] in [row["id"] for row in doctor.json()["appointments"]]


def test_doctor_completion_saves_patient_memory_before_marking_complete(monkeypatch):
    appointment = client.post(
        "/api/appointments",
        headers={"Authorization": "Bearer {}".format(_token("anita_roy"))},
        json={
            "hospital": "Burdwan District Hospital",
            "department": "General Medicine",
            "symptoms_raw": "Follow-up symptoms",
            "extracted_keywords": ["fatigue"],
            "triage_summary": "General medicine review.",
        },
    )
    assert appointment.status_code == 201
    saved = []
    monkeypatch.setattr(
        main,
        "remember",
        lambda space_id, note: saved.append((space_id, note)),
    )
    response = client.post(
        "/api/appointments/{}/complete".format(appointment.json()["id"]),
        headers={"Authorization": "Bearer {}".format(_token("dr_burdwan"))},
        json={
            "consent": True,
            "doctor_notes": "Patient reviewed.",
            "medicines": [
                {
                    "name": "Example medicine",
                    "dose": "500 mg",
                    "timing": "twice daily",
                    "duration": "5 days",
                }
            ],
            "allergies": ["Latex"],
            "tests_ordered": True,
            "ordered_tests": [{"name": "CBC", "instructions": "Fasting not required"}],
            "referred": True,
            "referral_hospital": "SSKM Hospital Kolkata",
            "referral_department": "Pulmonology",
            "referral_reason": "Persistent respiratory symptoms.",
        },
    )
    assert response.status_code == 200
    result = response.json()["appointment"]
    assert result["status"] == "completed"
    assert result["prescription_medicines"] == [
        {
            "name": "Example medicine",
            "dose": "500 mg",
            "timing": "twice daily",
            "duration": "5 days",
        }
    ]
    assert result["tests_ordered"] is True
    assert result["ordered_tests"] == [
        {"name": "CBC", "instructions": "Fasting not required"}
    ]
    assert result["referred"] is True
    assert result["referral_hospital"] == "SSKM Hospital Kolkata"
    assert result["completed_by_doctor"] == "dr_burdwan"
    assert saved[0][0] == "phone_9000000002"
    assert "Example medicine" in saved[0][1]
    assert "Persistent respiratory symptoms" in saved[0][1]


def test_doctor_brief_uses_the_selected_patients_geniffy_space(monkeypatch):
    appointment = client.post(
        "/api/appointments",
        headers={"Authorization": "Bearer {}".format(_token("rahul_das"))},
        json={
            "hospital": "Burdwan District Hospital",
            "department": "General Medicine",
            "symptoms_raw": "Fever",
            "extracted_keywords": ["fever"],
            "triage_summary": "General medicine review.",
        },
    ).json()
    brief_args = []
    monkeypatch.setattr(
        main.ai,
        "generate_brief",
        lambda *args: brief_args.append(args) or {"allergies": [], "summary": "Brief"},
    )
    response = client.post(
        "/api/brief",
        headers={"Authorization": "Bearer {}".format(_token("dr_burdwan"))},
        json={
            "reason": "Fever",
            "hospital": "Burdwan District Hospital",
            "language": "en",
            "patient_username": "rahul_das",
            "appointment_id": appointment["id"],
        },
    )
    assert response.status_code == 200
    assert brief_args[0][0] == "user_rahul_das"
    assert brief_args[0][2] == "Burdwan District Hospital"


def test_doctor_can_complete_a_visit_with_an_uploaded_report(monkeypatch):
    appointment = client.post(
        "/api/appointments",
        headers={"Authorization": "Bearer {}".format(_token("anita_roy"))},
        json={
            "hospital": "Burdwan District Hospital",
            "department": "General Medicine",
            "symptoms_raw": "Follow-up",
            "extracted_keywords": ["follow-up"],
            "triage_summary": "General medicine review.",
        },
    ).json()
    monkeypatch.setattr(
        main.ai,
        "extract_prescription",
        lambda *args: {
            "medicines": [{"name": "Report medicine", "dose": "as written"}],
            "allergies": [],
            "tests": [{"name": "CBC", "date": "2026-12-15", "result": "Report result"}],
            "notes": "",
        },
    )
    saved = []
    monkeypatch.setattr(main, "remember", lambda space_id, note: saved.append(note))
    response = client.post(
        "/api/appointments/{}/complete".format(appointment["id"]),
        headers={"Authorization": "Bearer {}".format(_token("dr_burdwan"))},
        data={"consent": "true", "visit_notes": "Reviewed report."},
        files={"file": ("report.png", b"sample image", "image/png")},
    )
    assert response.status_code == 200
    assert "Medicine: Report medicine; dose: as written" in saved[0]
    assert "CBC" in saved[0]


def test_doctor_cannot_complete_appointment_at_another_hospital():
    appointment = client.post(
        "/api/appointments",
        headers={"Authorization": "Bearer {}".format(_token("rahul_das"))},
        json={
            "hospital": "SSKM Hospital Kolkata",
            "department": "Pulmonology",
            "symptoms_raw": "Shortness of breath",
            "extracted_keywords": ["breathing"],
            "triage_summary": "Pulmonology review.",
        },
    )
    response = client.post(
        "/api/appointments/{}/complete".format(appointment.json()["id"]),
        headers={"Authorization": "Bearer {}".format(_token("dr_burdwan"))},
        json={"consent": True},
    )
    assert response.status_code == 403
