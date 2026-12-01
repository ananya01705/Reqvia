"""Tests for speech audio transcription contracts and Prometheus metrics."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

from app.dependencies.auth import get_verified_membership
from app.main import app

client = TestClient(app)


def fake_membership():
    return {"user_id": "test-user-001", "store_id": "test-store-001", "role": "owner"}


def test_metrics_endpoint_exposes_prometheus_metrics():
    client.get("/api/health")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "reqvia_http_requests_total" in response.text
    assert "reqvia_http_request_duration_seconds" in response.text


def test_transcribe_requires_authentication():
    with patch(
        "app.dependencies.auth.get_settings",
        return_value=SimpleNamespace(supabase_configured=True),
    ):
        response = client.post(
            "/api/speech/transcribe",
            data={"provider": "sarvam", "language_hint": "auto"},
            files={"audio": ("clip.webm", b"dummy-audio", "audio/webm")},
        )
    assert response.status_code == 401


def test_transcribe_sarvam_unconfigured_returns_503():
    app.dependency_overrides[get_verified_membership] = fake_membership
    try:
        with patch(
            "app.services.speech_audio.get_settings",
            return_value=SimpleNamespace(sarvam_api_key="", groq_api_key="", groq_stt_model="whisper-large-v3-turbo"),
        ):
            response = client.post(
                "/api/speech/transcribe",
                data={"provider": "sarvam", "language_hint": "hi"},
                files={"audio": ("clip.webm", b"dummy-audio", "audio/webm")},
            )
        assert response.status_code == 503
        assert "SARVAM_API_KEY" in response.json()["detail"]
    finally:
        app.dependency_overrides.clear()


def test_transcribe_groq_mocked_success():
    app.dependency_overrides[get_verified_membership] = fake_membership
    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = {"text": "3 customers asked for Amul butter 500g", "language": "en"}

    mock_client = AsyncMock()
    mock_client.__aenter__.return_value.post = AsyncMock(return_value=mock_resp)

    try:
        with (
            patch(
                "app.services.speech_audio.get_settings",
                return_value=SimpleNamespace(sarvam_api_key="", groq_api_key="test-key", groq_stt_model="whisper-large-v3-turbo"),
            ),
            patch("app.services.speech_audio.httpx.AsyncClient", return_value=mock_client),
        ):
            response = client.post(
                "/api/speech/transcribe",
                data={"provider": "groq", "language_hint": "en"},
                files={"audio": ("clip.webm", b"dummy-audio", "audio/webm")},
            )
        assert response.status_code == 200
        data = response.json()
        assert data["provider"] == "groq"
        assert data["detected_language"] == "en"
        assert data["needs_review"] is True  # confidence defaults to 0.50 (< 0.70)
    finally:
        app.dependency_overrides.clear()
