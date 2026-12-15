"""Local reference catalog search and structured lab-result behavior."""

import asyncio
import json
import time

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
    assert len(medical_catalog.MEDICINES) >= 450
    assert len(medical_catalog.TESTS) >= 150
    assert len(medical_catalog.DISEASES) >= 250
    assert len({item["name"].casefold() for item in medical_catalog.MEDICINES}) >= 450
    assert len({item["code"].casefold() for item in medical_catalog.TESTS}) >= 150
    assert len({
        (item["icd10"].casefold(), item["name"].casefold())
        for item in medical_catalog.DISEASES
    }) >= 250
    assert medical_catalog.suggest("medicine", "Dolo 650", 1)[0]["name"] == "Paracetamol"
    assert medical_catalog.suggest("test", "LFT", 1)[0]["code"] == "LFT"
    assert medical_catalog.suggest("disease", "diabetis", 1)[0]["icd10"] == "E11.9"
    assert medical_catalog.suggest("medicine", "tirzepatide", 5)
    for query in ("NT-proBNP", "D-Dimer", "HRCT", "anti-TPO", "Iron Studies"):
        assert medical_catalog.suggest("test", query, 1), query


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


def test_reference_suggestions_accept_type_and_cache_nlm_results(monkeypatch):
    medical_catalog.clear_external_cache()
    monkeypatch.delenv("DISABLE_EXTERNAL_CATALOG", raising=False)
    calls = []

    def fake_fetch(kind, query, limit):
        calls.append((kind, query, limit))
        return [{
            "name": "NLM-only catalog item",
            "brands": [],
            "category": "NIH NLM RxTerms",
            "drug_class": "",
        }]

    monkeypatch.setattr(medical_catalog, "_fetch_nlm", fake_fetch)
    headers = {"Authorization": "Bearer {}".format(_patient_token())}
    path = "/api/reference/suggest?type=medicine&q=NLM-only-catalog-item&limit=5"
    first = client.get(path, headers=headers)
    second = client.get(path, headers=headers)

    assert first.status_code == second.status_code == 200
    assert first.json()["items"][0]["source"] == "nlm"
    assert second.json()["items"][0]["source"] == "nlm"
    assert len(calls) == 1
    medical_catalog.clear_external_cache()


def test_reference_suggestions_keep_legacy_kind_parameter(monkeypatch):
    monkeypatch.setenv("DISABLE_EXTERNAL_CATALOG", "1")
    headers = {"Authorization": "Bearer {}".format(_patient_token())}
    response = client.get(
        "/api/reference/suggest?kind=test&q=NT-proBNP&limit=2",
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["items"][0]["source"] == "local"


def test_nlm_response_shapes_are_normalized(monkeypatch):
    class MockResponse:
        def __init__(self, payload):
            self.payload = payload

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self, _max_bytes):
            return json.dumps(self.payload).encode("utf-8")

    def fake_urlopen(request, timeout):
        assert timeout == 1.25
        if "/rxterms/" in request.full_url:
            return MockResponse([
                1,
                ["metFORMIN (Oral Pill)"],
                {"STRENGTHS_AND_FORMS": [["500 mg Tab"]]},
                [["metFORMIN (Oral Pill)"]],
            ])
        if "/icd10cm/" in request.full_url:
            return MockResponse([
                1, ["E11.9"], None, [["E11.9", "Type 2 diabetes mellitus"]],
            ])
        return MockResponse([
            1, ["58410-2"], None, [["CBC panel", "58410-2"]],
        ])

    monkeypatch.setattr(medical_catalog, "urlopen", fake_urlopen)
    medicine = medical_catalog._fetch_nlm("medicine", "metformin", 5)
    disease = medical_catalog._fetch_nlm("disease", "diabetes", 5)
    test_record = medical_catalog._fetch_nlm("test", "cbc", 5)

    assert medicine[0]["strengths_and_forms"] == ["500 mg Tab"]
    assert disease[0]["icd10"] == "E11.9"
    assert test_record[0]["code"] == "58410-2"


def test_nlm_timeout_falls_back_to_local_without_waiting(monkeypatch):
    medical_catalog.clear_external_cache()
    monkeypatch.delenv("DISABLE_EXTERNAL_CATALOG", raising=False)
    monkeypatch.setattr(medical_catalog, "_EXTERNAL_TIMEOUT_SECONDS", 0.01)
    monkeypatch.setattr(medical_catalog, "suggest", lambda *_args, **_kwargs: [])

    async def slow_thread(*_args):
        await asyncio.sleep(0.5)
        return []

    monkeypatch.setattr(medical_catalog.asyncio, "to_thread", slow_thread)
    started = time.monotonic()
    result = asyncio.run(
        medical_catalog.suggest_with_fallback("medicine", "unmatched nlm timeout query", 5)
    )

    assert time.monotonic() - started < 0.2
    assert result == []
    medical_catalog.clear_external_cache()

