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
    "nurse_burdwan": "9000000021",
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
    sync = response.json()["memory_sync"]
    assert sync["status"] == "synced"
    assert main.db.list_memory_sync_items("9000000002") == []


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


def test_doctor_completion_saves_upload_without_running_ocr(monkeypatch):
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
        lambda *args: (_ for _ in ()).throw(AssertionError("OCR must not run on submit")),
    )
    response = client.post(
        "/api/appointments/{}/complete".format(appointment["id"]),
        headers={"Authorization": "Bearer {}".format(_token("dr_burdwan"))},
        data={"consent": "true", "visit_notes": "Reviewed report."},
        files={"file": ("report.png", b"sample image", "image/png")},
    )
    assert response.status_code == 200
    assert response.json()["memory_sync_status"] == "synced"
    documents = response.json()["appointment"]["documents"]
    assert len(documents) == 1
    assert documents[0]["filename"] == "report.png"
    assert documents[0]["doc_type"] == "prescription"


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


def test_pathlab_order_completion_syncs_patient_and_next_doctor_visit(monkeypatch):
    memory_writes = []
    monkeypatch.setattr(
        main,
        "remember",
        lambda space_id, payload: memory_writes.append((space_id, payload)),
    )
    patient_headers = {"Authorization": "Bearer {}".format(_token("rahul_das"))}
    appointment = client.post(
        "/api/appointments",
        headers=patient_headers,
        json={
            "hospital": "Burdwan District Hospital",
            "department": "General Medicine",
            "symptoms_raw": "Routine follow-up",
            "extracted_keywords": ["follow-up"],
            "triage_summary": "General medicine review.",
        },
    ).json()
    doctor_headers = {"Authorization": "Bearer {}".format(_token("dr_burdwan"))}
    completed_visit = client.post(
        "/api/appointments/{}/complete".format(appointment["id"]),
        headers=doctor_headers,
        json={
            "consent": True,
            "tests_ordered": True,
            "ordered_tests": [
                {"name": "CBC", "instructions": "Morning sample"},
                {"name": "Blood Sugar", "instructions": "Fasting"},
            ],
        },
    )
    assert completed_visit.status_code == 200

    nurse_headers = {"Authorization": "Bearer {}".format(_token("nurse_burdwan"))}
    pending = client.get(
        "/api/lab-orders?hospital=Burdwan%20District%20Hospital&status=pending",
        headers=nurse_headers,
    )
    assert pending.status_code == 200
    order = next(
        row for row in pending.json()["lab_orders"]
        if row["appointment_id"] == appointment["id"]
    )
    assert order["patient_phone"] == "9000000001"
    assert order["status"] == "pending"
    response = client.post(
        "/api/lab-orders/{}/complete".format(order["id"]),
        headers=nurse_headers,
        json={
            "checked_tests": ["CBC", "Blood Sugar"],
            "result_summary": "Values within the supplied reference ranges.",
            "result_details": [
                {
                    "test_name": "CBC",
                    "value": "13.2",
                    "unit": "g/dL",
                    "reference_range": "12-16",
                    "findings": "Hemoglobin",
                }
            ],
        },
    )
    assert response.status_code == 200
    assert response.json()["lab_order"]["status"] == "completed"
    assert response.json()["memory_sync_status"] == "synced"
    assert len(memory_writes) == 2
    lab_memory = memory_writes[-1][1]
    assert "Hemoglobin" in lab_memory
    assert memory_writes[-1][0] == "user_rahul_das"
    duplicate_test_warnings = main.ai._ensure_supported_alerts(
        [], lab_memory, "CBC", "test"
    )
    assert duplicate_test_warnings[0]["severity"] == "amber"


def test_multiple_documents_round_trip_across_patient_doctor_and_nurse(monkeypatch):
    memory_writes = []
    monkeypatch.setattr(
        main,
        "remember",
        lambda space_id, payload: memory_writes.append((space_id, payload)),
    )
    monkeypatch.setattr(main, "get_context", lambda _space_id: [])
    patient_headers = {"Authorization": "Bearer {}".format(_token("rahul_das"))}
    doctor_headers = {"Authorization": "Bearer {}".format(_token("dr_burdwan"))}
    nurse_headers = {"Authorization": "Bearer {}".format(_token("nurse_burdwan"))}
    appointment = client.post(
        "/api/appointments",
        headers=patient_headers,
        json={
            "hospital": "Burdwan District Hospital",
            "department": "General Medicine",
            "symptoms_raw": "Follow-up symptoms",
            "extracted_keywords": ["follow-up"],
            "triage_summary": "General medicine review.",
        },
    ).json()
    visit_files = [
        ("files", ("prescription-1.png", b"image-one", "image/png")),
        ("files", ("prescription-2.webp", b"image-two", "image/webp")),
        ("files", ("prescription.pdf", b"%PDF-1.7 rx", "application/pdf")),
    ]
    completed = client.post(
        "/api/appointments/{}/complete".format(appointment["id"]),
        headers=doctor_headers,
        data={
            "consent": "true",
            "doctor_notes": "Monitor symptoms.",
            "medicines": '[{"name":"Example medicine","dose":"10 mg","timing":"daily","duration":"5 days"}]',
            "tests_ordered": "true",
            "ordered_tests": '[{"name":"CBC","instructions":"Morning sample"}]',
        },
        files=visit_files,
    )
    assert completed.status_code == 200
    prescriptions = completed.json()["appointment"]["documents"]
    assert len(prescriptions) == 3
    assert {item["doc_type"] for item in prescriptions} == {"prescription"}
    assert completed.json()["memory_sync_status"] == "synced"

    patient_appointments = client.get("/api/appointments", headers=patient_headers).json()["appointments"]
    visit = next(item for item in patient_appointments if item["id"] == appointment["id"])
    assert len(visit["documents"]) == 3
    assert all("file_data" not in item for item in visit["documents"])

    queued_orders = client.get("/api/lab-orders", headers=nurse_headers).json()["lab_orders"]
    order = next(item for item in queued_orders if item["appointment_id"] == appointment["id"])
    assert len(order["documents"]) == 3

    # Keep an active visit so the treating doctor remains authorized for history and files.
    active_visit = client.post(
        "/api/appointments",
        headers=patient_headers,
        json={
            "hospital": "Burdwan District Hospital",
            "department": "General Medicine",
            "symptoms_raw": "Review completed report",
            "extracted_keywords": ["review"],
            "triage_summary": "Follow-up review.",
        },
    )
    assert active_visit.status_code == 201

    lab_files = [
        ("files", ("lab-1.jpg", b"lab-one", "image/jpeg")),
        ("files", ("lab-2.png", b"lab-two", "image/png")),
        ("files", ("lab-report.pdf", b"%PDF-1.7 lab", "application/pdf")),
    ]
    lab_completion = client.post(
        "/api/lab-orders/{}/complete".format(order["id"]),
        headers=nurse_headers,
        data={
            "checked_tests": '["CBC"]',
            "result_summary": "Within reference range.",
            "result_details": '[{"test_name":"CBC","value":"13","unit":"g/dL","reference_range":"12-16","findings":"Normal"}]',
        },
        files=lab_files,
    )
    assert lab_completion.status_code == 200
    assert len(lab_completion.json()["lab_order"]["documents"]) == 6
    assert lab_completion.json()["memory_sync_status"] == "synced"
    assert len(memory_writes) == 2
    assert memory_writes[0][0] == memory_writes[1][0] == "user_rahul_das"

    patient_reports = client.get("/api/lab-orders", headers=patient_headers).json()["lab_orders"]
    report = next(item for item in patient_reports if item["id"] == order["id"])
    assert len([item for item in report["documents"] if item["doc_type"] == "lab_report"]) == 3
    pdf = next(item for item in report["documents"] if item["content_type"] == "application/pdf")
    fetched = client.get("/api/documents/{}".format(pdf["id"]), headers=patient_headers)
    assert fetched.status_code == 200
    assert fetched.headers["content-type"] == "application/pdf"
    assert fetched.headers["content-disposition"].startswith("inline; filename=")
    assert fetched.content == b"%PDF-1.7 lab"
    unauthorized = client.get(
        "/api/documents/{}".format(pdf["id"]),
        headers={"Authorization": "Bearer {}".format(_token("anita_roy"))},
    )
    assert unauthorized.status_code == 403
    assert client.get(
        "/api/documents/{}".format(pdf["id"]), headers=doctor_headers
    ).status_code == 200
    assert client.get(
        "/api/documents/{}".format(pdf["id"]), headers=nurse_headers
    ).status_code == 200

    history = client.get(
        "/api/patients/9000000001/history", headers=doctor_headers
    )
    assert history.status_code == 200
    history_data = history.json()
    latest = next(item for item in history_data["recent_visits"] if item["appointment_id"] == appointment["id"])
    assert latest["doctor_notes"] == "Monitor symptoms."
    assert latest["prescription_medicines"][0]["name"] == "Example medicine"
    assert len(latest["documents"]) == 6
    assert history_data["lab_reports"][0]["status"] == "completed"
    assert len(history_data["lab_reports"][0]["documents"]) == 6

    patient_reports = client.get("/api/lab-orders", headers=patient_headers)
    completed_report = next(
        row for row in patient_reports.json()["lab_orders"] if row["id"] == order["id"]
    )
    assert completed_report["result_summary"].startswith("Within reference")
    assert completed_report["result_details"]["checked_tests"] == ["CBC"]

    next_visit = client.post(
        "/api/appointments",
        headers=patient_headers,
        json={
            "hospital": "Burdwan District Hospital",
            "department": "General Medicine",
            "symptoms_raw": "Follow-up after lab tests",
            "extracted_keywords": ["follow-up"],
            "triage_summary": "Review recent lab report.",
        },
    )
    assert next_visit.status_code == 201
    doctor_reports = client.get(
        "/api/lab-orders?patient_phone=%2B91%2090000-00001",
        headers=doctor_headers,
    )
    assert doctor_reports.status_code == 200
    assert order["id"] in [row["id"] for row in doctor_reports.json()["lab_orders"]]


def test_clinical_documents_are_stored_visible_and_in_structured_history(monkeypatch):
    patient_headers = {"Authorization": "Bearer {}".format(_token("rahul_das"))}
    doctor_headers = {"Authorization": "Bearer {}".format(_token("dr_burdwan"))}
    nurse_headers = {"Authorization": "Bearer {}".format(_token("nurse_burdwan"))}
    appointment = client.post(
        "/api/appointments",
        headers=patient_headers,
        json={
            "hospital": "Burdwan District Hospital",
            "department": "General Medicine",
            "symptoms_raw": "Recurring cough",
            "extracted_keywords": ["cough"],
            "triage_summary": "General medicine review.",
        },
    ).json()
    monkeypatch.setattr(
        main.ai,
        "extract_prescription",
        lambda *args: {"medicines": [], "allergies": [], "tests": [], "notes": ""},
    )
    completion = client.post(
        "/api/appointments/{}/complete".format(appointment["id"]),
        headers=doctor_headers,
        data={
            "consent": "true",
            "diagnosis": "Acute bronchitis",
            "doctor_notes": "Continue medicine and return in one week.",
            "medicines": '[{"name":"Sample tablet","dose":"10 mg","timing":"nightly","duration":"7 days"}]',
            "tests_ordered": "true",
            "ordered_tests": '[{"name":"CBC","instructions":"Morning sample"}]',
        },
        files=[
            ("files", ("visit-prescription.png", b"sample image", "image/png")),
            ("files", ("visit-notes.pdf", b"%PDF visit notes", "application/pdf")),
        ],
    )
    assert completion.status_code == 200
    assert completion.json()["appointment"]["diagnosis"] == "Acute bronchitis"
    prescription = completion.json()["appointment"]["documents"][0]
    assert prescription["doc_type"] == "prescription"
    assert "file_data" not in prescription
    assert len(completion.json()["appointment"]["documents"]) == 2

    patient_bookings = client.get("/api/appointments", headers=patient_headers).json()["appointments"]
    stored_appointment = next(item for item in patient_bookings if item["id"] == appointment["id"])
    assert {item["filename"] for item in stored_appointment["documents"]} == {
        "visit-prescription.png",
        "visit-notes.pdf",
    }

    nurse_queue = client.get(
        "/api/lab-orders?hospital=Burdwan%20District%20Hospital&status=pending",
        headers=nurse_headers,
    ).json()["lab_orders"]
    order = next(item for item in nurse_queue if item["appointment_id"] == appointment["id"])
    assert [item["doc_type"] for item in order["documents"]] == [
        "prescription",
        "prescription",
    ]
    assert "file_data" not in order["documents"][0]

    lab_completion = client.post(
        "/api/lab-orders/{}/complete".format(order["id"]),
        headers=nurse_headers,
        data={
            "checked_tests": '["CBC"]',
            "result_summary": "CBC within expected limits.",
            "result_details": '[{"test_name":"CBC","value":"Normal","findings":"No abnormality noted"}]',
        },
        files=[
            ("files", ("cbc-report.pdf", b"%PDF sample", "application/pdf")),
            ("files", ("cbc-values.png", b"sample lab image", "image/png")),
        ],
    )
    assert lab_completion.status_code == 200
    published_details = lab_completion.json()["lab_order"]["result_details"]
    assert published_details["results"][0]["report_type"] == "panel"
    assert published_details["results"][0]["parameters"][0]["name"] == "Hemoglobin (Hb)"
    assert published_details["results"][0]["parameters"][0]["flag"] == "info"
    lab_document = next(
        item for item in lab_completion.json()["lab_order"]["documents"]
        if item["doc_type"] == "lab_report"
    )
    lab_documents = [
        item for item in lab_completion.json()["lab_order"]["documents"]
        if item["doc_type"] == "lab_report"
    ]
    assert len(lab_documents) == 2

    follow_up = client.post(
        "/api/appointments",
        headers=patient_headers,
        json={
            "hospital": "Burdwan District Hospital",
            "department": "General Medicine",
            "symptoms_raw": "Follow-up after tests",
            "extracted_keywords": ["follow-up"],
            "triage_summary": "Review the latest test results.",
        },
    ).json()
    latest_visit = client.post(
        "/api/appointments/{}/complete".format(follow_up["id"]),
        headers=doctor_headers,
        json={"consent": True, "doctor_notes": "Latest follow-up note."},
    )
    assert latest_visit.status_code == 200
    active_visit = client.post(
        "/api/appointments",
        headers=patient_headers,
        json={
            "hospital": "Burdwan District Hospital",
            "department": "General Medicine",
            "symptoms_raw": "Current review",
            "extracted_keywords": ["review"],
            "triage_summary": "Continue care.",
        },
    )
    assert active_visit.status_code == 201

    for role_headers, document in (
        (patient_headers, prescription),
        (patient_headers, lab_document),
        (doctor_headers, prescription),
        (doctor_headers, lab_document),
        (nurse_headers, prescription),
        (nurse_headers, lab_document),
    ):
        fetched = client.get(
            "/api/documents/{}".format(document["id"]),
            headers=role_headers,
        )
        assert fetched.status_code == 200
        assert fetched.content in (
            b"sample image",
            b"%PDF sample",
            b"%PDF visit notes",
            b"sample lab image",
        )
        assert fetched.headers["content-type"] == document["content_type"]
        assert "inline" in fetched.headers["content-disposition"]

    other_patient = {"Authorization": "Bearer {}".format(_token("anita_roy"))}
    denied = client.get(
        "/api/documents/{}".format(prescription["id"]),
        headers=other_patient,
    )
    assert denied.status_code == 403

    monkeypatch.setattr(
        main,
        "get_context",
        lambda _space: [{"text": "Allergies recorded: Latex."}],
    )
    history = client.get(
        "/api/patients/9000000001/history",
        headers=doctor_headers,
    )
    assert history.status_code == 200
    payload = history.json()
    assert payload["latest_highlights"]["allergies"] == ["Latex"]
    assert payload["latest_highlights"]["recent_medicines"][0]["name"] == "Sample tablet"
    assert payload["latest_highlights"]["latest_lab_report"]["result_summary"] == "CBC within expected limits."
    assert payload["recent_visits"][0]["appointment_id"] == follow_up["id"]
    assert payload["recent_visits"][0]["doctor_notes"] == "Latest follow-up note."
    assert payload["recent_visits"][1]["doctor_notes"] == "Continue medicine and return in one week."
    assert payload["recent_visits"][1]["diagnosis"] == "Acute bronchitis"
    assert payload["recent_visits"][1]["prescription_medicines"][0]["name"] == "Sample tablet"
    assert payload["lab_reports"][0]["nurse_name"] == "Priya Das"
    assert {item["doc_type"] for item in payload["documents"]} == {"prescription", "lab_report"}


def test_clinical_document_upload_rejects_unsafe_type_and_files_over_five_mb():
    patient_headers = {"Authorization": "Bearer {}".format(_token("rahul_das"))}
    doctor_headers = {"Authorization": "Bearer {}".format(_token("dr_burdwan"))}
    for filename, body, content_type, expected_status in (
        ("report.txt", b"not allowed", "text/plain", 400),
        ("large.pdf", b"x" * (5 * 1024 * 1024 + 1), "application/pdf", 400),
    ):
        appointment = client.post(
            "/api/appointments",
            headers=patient_headers,
            json={
                "hospital": "Burdwan District Hospital",
                "department": "General Medicine",
                "symptoms_raw": "Check upload validation",
                "extracted_keywords": ["review"],
                "triage_summary": "General medicine review.",
            },
        ).json()
        response = client.post(
            "/api/appointments/{}/complete".format(appointment["id"]),
            headers=doctor_headers,
            data={"consent": "true"},
            files={"file": (filename, body, content_type)},
        )
        assert response.status_code == expected_status

    appointment = client.post(
        "/api/appointments",
        headers=patient_headers,
        json={
            "hospital": "Burdwan District Hospital",
            "department": "General Medicine",
            "symptoms_raw": "Check upload count",
            "extracted_keywords": ["review"],
            "triage_summary": "General medicine review.",
        },
    ).json()
    too_many = client.post(
        "/api/appointments/{}/complete".format(appointment["id"]),
        headers=doctor_headers,
        data={"consent": "true"},
        files=[
            ("files", ("report-{}.png".format(index), b"image", "image/png"))
            for index in range(7)
        ],
    )
    assert too_many.status_code == 400
    assert main.db.get_appointment(appointment["id"])["status"] == "booked"


def test_referral_opd_booking_is_strictly_one_time():
    patient_headers = {"Authorization": "Bearer {}".format(_token("rahul_das"))}
    doctor_headers = {"Authorization": "Bearer {}".format(_token("dr_burdwan"))}

    source = client.post(
        "/api/appointments",
        headers=patient_headers,
        json={
            "hospital": "Burdwan District Hospital",
            "department": "General Medicine",
            "symptoms_raw": "Persistent cough and wheezing",
            "extracted_keywords": ["cough", "wheezing"],
            "triage_summary": "General medicine assessment.",
        },
    )
    assert source.status_code == 201
    source_id = source.json()["id"]

    completed = client.post(
        "/api/appointments/{}/complete".format(source_id),
        headers=doctor_headers,
        json={
            "referred": True,
            "referral_hospital": "SSKM Hospital Kolkata",
            "referral_department": "Pulmonology",
            "referral_reason": "Specialist chest evaluation",
            "consent": True,
        },
    )
    assert completed.status_code == 200
    assert completed.json()["appointment"]["referral_booked"] is False
    assert completed.json()["appointment"]["referral_booked_appointment_id"] is None

    first_booking = client.post(
        "/api/appointments",
        headers=patient_headers,
        json={
            "hospital": "SSKM Hospital Kolkata",
            "department": "Pulmonology",
            "symptoms_raw": "Persistent cough and wheezing",
            "extracted_keywords": ["cough", "wheezing"],
            "triage_summary": "Referral: Specialist chest evaluation",
            "referred_from_appointment_id": source_id,
        },
    )
    assert first_booking.status_code == 201
    booked_id = first_booking.json()["id"]

    listing = client.get("/api/appointments", headers=patient_headers)
    assert listing.status_code == 200
    listed_by_id = {item["id"]: item for item in listing.json()["appointments"]}
    assert listed_by_id[source_id]["referral_booked"] is True
    assert listed_by_id[source_id]["referral_booked_appointment_id"] == booked_id

    duplicate = client.post(
        "/api/appointments",
        headers=patient_headers,
        json={
            "hospital": "SSKM Hospital Kolkata",
            "department": "Pulmonology",
            "symptoms_raw": "Persistent cough and wheezing",
            "extracted_keywords": ["cough", "wheezing"],
            "triage_summary": "Referral: Specialist chest evaluation",
            "referred_from_appointment_id": source_id,
        },
    )
    assert duplicate.status_code == 409
    assert "already been booked" in duplicate.json()["detail"].lower()

    after_duplicate = client.get("/api/appointments", headers=patient_headers)
    assert len(after_duplicate.json()["appointments"]) == 2


def test_doctors_directory_filters_and_excludes_sensitive_fields():
    import seed_doctors

    seed_doctors.seed_doctors()

    all_docs = client.get("/api/doctors")
    assert all_docs.status_code == 200
    doctors = all_docs.json()["doctors"]
    assert len(doctors) >= 52
    for doc in doctors:
        assert "password_hash" not in doc
        assert "access_token" not in doc

    covered_pairs = {(doc["hospital"], doc["department"]) for doc in doctors}
    for hospital in main.HOSPITALS:
        for department in main.DEPARTMENTS:
            assert (hospital, department) in covered_pairs, (
                f"Missing doctor for {hospital} / {department}"
            )

    pathlabs = all_docs.json()["pathlabs"]
    assert len(pathlabs) == 4
    assert {item["hospital"] for item in pathlabs} == set(main.HOSPITALS)
    for item in pathlabs:
        assert "password_hash" not in item

    sskm_cardio = client.get(
        "/api/doctors",
        params={"hospital": "SSKM Hospital Kolkata", "department": "Cardiology"},
    )
    assert sskm_cardio.status_code == 200
    cardio_docs = sskm_cardio.json()["doctors"]
    assert len(cardio_docs) == 2
    assert {doc["phone"] for doc in cardio_docs} == {"9000000031", "9000000032"}


def test_department_isolated_queue_specialist_exam_and_brief_lens(monkeypatch):
    import seed_doctors

    seed_doctors.seed_doctors()

    recorded_memories = []
    monkeypatch.setattr(
        main,
        "remember",
        lambda space_id, text: recorded_memories.append((space_id, text)),
    )
    brief_calls = []

    def fake_brief(user_id, reason, hospital, language, department=None):
        brief_calls.append({"department": department, "hospital": hospital})
        return {
            "allergies": [],
            "medications": [],
            "recent_tests": [],
            "summary": "Pulmonary handoff summary.",
            "source_notes": "",
            "memory_text": "",
            "brief_department": department or "General",
            "specialty_lens": department or "General",
        }

    monkeypatch.setattr(main.ai, "generate_brief", fake_brief)

    patient_headers = {"Authorization": "Bearer {}".format(_token("rahul_das"))}
    sen_headers = {"Authorization": "Bearer {}".format(_token("dr_burdwan"))}
    chatterjee_headers = {"Authorization": "Bearer {}".format(_token("dr_sskm"))}
    mukherjee_login = client.post(
        "/api/auth/login",
        json={"phone": "9000000031", "password": "demo123"},
    )
    assert mukherjee_login.status_code == 200
    assert mukherjee_login.json()["doctor_profile"]["department"] == "Cardiology"
    mukherjee_headers = {"Authorization": "Bearer {}".format(mukherjee_login.json()["access_token"])}

    source = client.post(
        "/api/appointments",
        headers=patient_headers,
        json={
            "hospital": "Burdwan District Hospital",
            "department": "General Medicine",
            "symptoms_raw": "High fever and productive cough",
            "extracted_keywords": ["fever", "cough"],
            "triage_summary": "General medicine assessment.",
        },
    )
    assert source.status_code == 201
    source_id = source.json()["id"]

    completed = client.post(
        "/api/appointments/{}/complete".format(source_id),
        headers=sen_headers,
        json={
            "referred": True,
            "referral_hospital": "SSKM Hospital Kolkata",
            "referral_department": "Pulmonary Medicine",
            "referred_to_department": "Pulmonary Medicine",
            "referred_to_doctor_phone": "9000000012",
            "referral_reason": "Suspected community-acquired pneumonia",
            "consent": True,
        },
    )
    assert completed.status_code == 200

    referral_booking = client.post(
        "/api/appointments",
        headers=patient_headers,
        json={
            "hospital": "SSKM Hospital Kolkata",
            "department": "Pulmonary Medicine",
            "symptoms_raw": "High fever and productive cough",
            "extracted_keywords": ["fever", "cough"],
            "triage_summary": "Referral: Suspected community-acquired pneumonia",
            "referred_from_appointment_id": source_id,
            "assigned_doctor_phone": "9000000012",
        },
    )
    assert referral_booking.status_code == 201
    referral_id = referral_booking.json()["id"]

    # Cardiology queue at SSKM must remain isolated (must NOT see Pulmonary referral).
    cardio_queue = client.get("/api/appointments", headers=mukherjee_headers)
    assert cardio_queue.status_code == 200
    assert all(item["id"] != referral_id for item in cardio_queue.json()["appointments"])

    # Pulmonary anchor Dr. Chatterjee sees the referral in his queue.
    pulm_queue = client.get("/api/appointments", headers=chatterjee_headers)
    assert pulm_queue.status_code == 200
    assert any(item["id"] == referral_id for item in pulm_queue.json()["appointments"])

    # Specialty-lens brief receives Dr. Chatterjee's department.
    brief = client.post(
        "/api/brief",
        headers=chatterjee_headers,
        json={
            "reason": "High fever and productive cough",
            "hospital": "SSKM Hospital Kolkata",
            "language": "en",
            "patient_username": "rahul_das",
            "appointment_id": referral_id,
        },
    )
    assert brief.status_code == 200
    assert brief_calls[-1]["department"] == "Pulmonary Medicine"
    assert brief.json()["specialty_lens"] == "Pulmonary Medicine"

    # Specialist exam persistence & Geniffy outbox sync summary.
    exam_payload = {
        "spo2_pct": 92,
        "respiratory_rate": 32,
        "auscultation": "Crepitations",
        "confusion": True,
        "curb65_score": 2,
    }
    pulm_complete = client.post(
        "/api/appointments/{}/complete".format(referral_id),
        headers=chatterjee_headers,
        json={
            "diagnosis": "Community-acquired pneumonia",
            "doctor_notes": "Admit for IV antibiotics.",
            "specialist_exam_json": exam_payload,
            "consent": True,
        },
    )
    assert pulm_complete.status_code == 200
    assert pulm_complete.json()["appointment"]["specialist_exam_json"] == exam_payload
    assert any("spo2 pct: 92" in text.lower() and "curb65 score: 2" in text.lower() for _, text in recorded_memories)

    # Duplicate one-time referral booking remains locked (409).
    dup = client.post(
        "/api/appointments",
        headers=patient_headers,
        json={
            "hospital": "SSKM Hospital Kolkata",
            "department": "Pulmonary Medicine",
            "symptoms_raw": "High fever and productive cough",
            "extracted_keywords": ["fever"],
            "triage_summary": "Duplicate referral",
            "referred_from_appointment_id": source_id,
        },
    )
    assert dup.status_code == 409

    # Hospital isolation: doctors and Pathlab nurses cannot query other hospitals or "all".
    assert client.get("/api/appointments?hospital=all", headers=sen_headers).status_code == 403
    assert client.get(
        "/api/appointments",
        headers=sen_headers,
        params={"hospital": "SSKM Hospital Kolkata"},
    ).status_code == 403
    nurse_headers = {"Authorization": "Bearer {}".format(_token("nurse_burdwan"))}
    assert client.get("/api/lab-orders?hospital=all", headers=nurse_headers).status_code == 403
    assert client.get(
        "/api/lab-orders",
        headers=nurse_headers,
        params={"hospital": "SSKM Hospital Kolkata"},
    ).status_code == 403


def test_zero_pii_scrubber_redacts_abha_phone_and_email():
    import memory

    raw = (
        "Patient ABHA 12-3456-7890-1234, phone +91 9876543210, alt 9000000001, "
        "email rahul.das@example.com presented with fever and cough."
    )
    scrubbed = memory.scrub_pii_for_memory(raw)
    assert "12-3456-7890-1234" not in scrubbed
    assert "9876543210" not in scrubbed
    assert "9000000001" not in scrubbed
    assert "rahul.das@example.com" not in scrubbed
    assert "[REDACTED-ABHA]" in scrubbed
    assert "[REDACTED-PHONE]" in scrubbed
    assert "[REDACTED-EMAIL]" in scrubbed
    assert "fever and cough" in scrubbed


def test_patient_consent_gate_blocks_doctor_reads_and_logs_audit_trail(monkeypatch):
    monkeypatch.setattr(
        main.ai,
        "generate_brief",
        lambda *args, **kwargs: {"allergies": [], "summary": "Brief"},
    )
    monkeypatch.setattr(main, "get_context", lambda space_id: [])
    patient_headers = {"Authorization": "Bearer {}".format(_token("rahul_das"))}
    doctor_headers = {"Authorization": "Bearer {}".format(_token("dr_burdwan"))}

    appointment = client.post(
        "/api/appointments",
        headers=patient_headers,
        json={
            "hospital": "Burdwan District Hospital",
            "department": "General Medicine",
            "symptoms_raw": "Persistent headache",
            "extracted_keywords": ["headache"],
            "triage_summary": "General medicine review.",
        },
    )
    assert appointment.status_code == 201
    appt_id = appointment.json()["id"]
    assert appointment.json()["history_access_consent"] is True

    # Patient revokes read consent for this appointment.
    revoke = client.patch(
        "/api/appointments/{}/consent".format(appt_id),
        headers=patient_headers,
        json={"granted": False},
    )
    assert revoke.status_code == 200
    assert revoke.json()["history_access_consent"] is False

    # Doctor is blocked (403) from both brief and history.
    blocked_brief = client.post(
        "/api/brief",
        headers=doctor_headers,
        json={
            "reason": "Persistent headache",
            "hospital": "Burdwan District Hospital",
            "language": "en",
            "patient_username": "rahul_das",
            "appointment_id": appt_id,
        },
    )
    assert blocked_brief.status_code == 403
    assert "consent" in blocked_brief.json()["detail"].lower()

    blocked_history = client.get(
        "/api/patients/9000000001/history",
        headers=doctor_headers,
    )
    assert blocked_history.status_code == 403

    # Patient restores consent; doctor reads succeed again.
    grant = client.patch(
        "/api/appointments/{}/consent".format(appt_id),
        headers=patient_headers,
        json={"granted": True},
    )
    assert grant.status_code == 200
    assert grant.json()["history_access_consent"] is True

    allowed_brief = client.post(
        "/api/brief",
        headers=doctor_headers,
        json={
            "reason": "Persistent headache",
            "hospital": "Burdwan District Hospital",
            "language": "en",
            "patient_username": "rahul_das",
            "appointment_id": appt_id,
        },
    )
    assert allowed_brief.status_code == 200

    allowed_history = client.get(
        "/api/patients/9000000001/history",
        headers=doctor_headers,
    )
    assert allowed_history.status_code == 200

    # Doctor cannot view patient's private audit log.
    assert client.get("/api/audit-logs", headers=doctor_headers).status_code == 403

    # Patient audit log records consent changes and both blocked and allowed reads.
    audit_res = client.get("/api/audit-logs", headers=patient_headers)
    assert audit_res.status_code == 200
    logs = audit_res.json()["audit_logs"]
    actions = {entry["action"] for entry in logs}
    assert {"consent_revoked", "consent_granted", "brief_view", "history_view"}.issubset(actions)
    assert any(entry["action"] == "brief_view" and bool(entry["allowed"]) is False for entry in logs)
    assert any(entry["action"] == "brief_view" and bool(entry["allowed"]) is True for entry in logs)
    assert any(entry["action"] == "history_view" and bool(entry["allowed"]) is False for entry in logs)
    assert any(entry["action"] == "history_view" and bool(entry["allowed"]) is True for entry in logs)

