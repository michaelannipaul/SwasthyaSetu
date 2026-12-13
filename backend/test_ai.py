"""Focused tests for safety guardrails around the model's clash result."""

from datetime import date, timedelta

import ai
import pytest
from ai import AIServiceError, _ensure_supported_alerts, _parse_json_response


def test_json_parser_accepts_markdown_fenced_response():
    assert _parse_json_response('```json\n{"ok": true}\n```') == {"ok": True}


def test_gemini_client_is_cached_for_the_process(monkeypatch):
    class FakeClient:
        def close(self):
            pass

    created = []

    def create_client(**kwargs):
        created.append(kwargs)
        return FakeClient()

    monkeypatch.setattr(ai, "_gemini_client", None)
    monkeypatch.setattr(ai.genai, "Client", create_client)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    first = ai._client()
    second = ai._client()

    assert first is second
    assert created == [{"api_key": "test-key"}]


def test_unavailable_primary_model_falls_back_to_supported_model(monkeypatch):
    class ModelUnavailable(Exception):
        code = 404

    class FakeModels:
        def __init__(self):
            self.models_used = []

        def generate_content(self, **kwargs):
            self.models_used.append(kwargs["model"])
            if kwargs["model"] == ai.MODEL_NAME:
                raise ModelUnavailable("Model is no longer available.")
            return type("Response", (), {"text": '{"ok": true}'})()

    class FakeClient:
        def __init__(self):
            self.models = FakeModels()

    fake_client = FakeClient()
    monkeypatch.setattr(ai, "_gemini_client", fake_client)
    monkeypatch.setattr(ai, "_active_model", ai.MODEL_NAME)

    assert ai._generate_json("System instructions", "Test prompt") == {"ok": True}
    assert fake_client.models.models_used == [
        ai.MODEL_NAME,
        ai.FALLBACK_MODEL_NAME,
    ]


def test_generation_requests_json_with_2048_output_tokens(monkeypatch):
    class FakeModels:
        def generate_content(self, **kwargs):
            self.kwargs = kwargs
            return type("Response", (), {"text": '{"ok": true}'})()

    class FakeClient:
        def __init__(self):
            self.models = FakeModels()

    client = FakeClient()
    ai._request_content(client, "test-model", "instructions", "prompt")

    config = client.models.kwargs["config"]
    assert config.response_mime_type == "application/json"
    assert config.max_output_tokens == 2048


def test_rate_limit_has_clear_service_message(monkeypatch):
    class RateLimited(Exception):
        code = 429

    class FakeModels:
        def generate_content(self, **kwargs):
            raise RateLimited("Resource exhausted.")

    class FakeClient:
        models = FakeModels()

    monkeypatch.setattr(ai, "_gemini_client", FakeClient())
    monkeypatch.setattr(ai, "_active_model", ai.FALLBACK_MODEL_NAME)

    with pytest.raises(AIServiceError, match="Rate limit reached, wait a few seconds"):
        ai._generate_json("System instructions", "Test prompt")


def test_bengali_language_instruction_requires_bengali_values():
    instruction = ai._language_instruction("bn")
    assert "Bengali" in instruction
    assert "JSON keys in English" in instruction


def test_brief_joins_summary_lines_without_list_representation(monkeypatch):
    monkeypatch.setattr(ai, "recall", lambda user_id, cue: "Verified note")
    monkeypatch.setattr(
        ai,
        "_generate_json",
        lambda *args: {
            "summary": ["  line 1  ", "line 2"],
            "source_notes": "Verified note",
        },
    )

    result = ai.generate_brief("test-user", "follow-up", "Test Hospital", "en")

    assert result["summary"] == "line 1 line 2"


def test_penicillin_allergy_flags_amoxicillin():
    alerts = _ensure_supported_alerts(
        [],
        "Known allergies recorded: Penicillin.",
        "Amoxicillin 500mg",
        "medicine",
    )
    assert alerts
    assert alerts[0]["severity"] == "red"
    assert "Penicillin" in alerts[0]["detail"]


def test_recent_cbc_flags_date_and_hospital():
    test_date = (date.today() - timedelta(days=10)).isoformat()
    alerts = _ensure_supported_alerts(
        [],
        "Lab test: CBC on {} at Burdwan District Hospital.".format(test_date),
        "Complete Blood Count (CBC)",
        "test",
    )
    assert alerts
    assert alerts[0]["severity"] == "amber"
    assert test_date in alerts[0]["detail"]
    assert "Burdwan District Hospital" in alerts[0]["detail"]
