"""Local reference catalog search and structured lab-result behavior."""

import medical_catalog
import main
from fastapi.testclient import TestClient


client = TestClient(main.app)


def _patient_token():
    response = client.post(
        "/api/auth/login",
        json={"phone": "9000000001", "password": "demo123"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_reference_catalogs_cover_minimum_inventory_and_common_aliases():
    assert len(medical_catalog.MEDICINES) >= 120
    assert len(medical_catalog.TESTS) >= 60
    assert len(medical_catalog.DISEASES) >= 100
    assert medical_catalog.suggest("medicine", "Dolo 650", 1)[0]["name"] == "Paracetamol"
    assert medical_catalog.suggest("test", "LFT", 1)[0]["code"] == "LFT"
    assert medical_catalog.suggest("disease", "diabetis", 1)[0]["icd10"] == "E11.9"


def test_reference_endpoints_return_suggestions_and_verified_template_disclaimer():
    headers = {"Authorization": "Bearer {}".format(_patient_token())}
    suggestions = client.get(
        "/api/reference/suggest?kind=medicine&q=amoxicillin&limit=3",
        headers=headers,
    )
    assert suggestions.status_code == 200
    assert suggestions.json()["items"][0]["name"] == "Amoxicillin"

    template = client.get(
        "/api/reference/test-template?name=CBC",
        headers=headers,
    )
    assert template.status_code == 200
    assert template.json()["template"]["report_type"] == "panel"
    assert template.json()["template"]["parameters"][0]["name"] == "Hemoglobin (Hb)"
    assert "illustrative" in template.json()["disclaimer"].lower()


def test_clinical_catalog_flags_numeric_and_qualitative_results():
    assert medical_catalog.compute_flag("3.1", {"low": 4.0, "high": 10.0}) == "low"
    assert medical_catalog.compute_flag("12", {"low": 4.0, "high": 10.0}) == "high"
    assert medical_catalog.compute_flag("7", {"low": 4.0, "high": 10.0}) == "normal"
    assert medical_catalog.compute_flag("positive") == "abnormal"
    assert medical_catalog.compute_flag("not recorded") == "info"

