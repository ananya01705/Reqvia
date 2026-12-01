"""Foundation verification tests for Reqvia FastAPI backend."""

from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.dependencies.auth import get_verified_membership
from app.main import app
from app.core.config import get_settings
client = TestClient(app)


def test_health_check_returns_ok():
    with patch("app.main.check_supabase_connection", return_value=True):
        response = client.get("/api/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["phase"] == "foundation"
    assert data["active_speech_provider"] == get_settings().speech_provider
    assert data["supabase_connected"] is True


def test_speech_providers_lists_current_candidates():
    response = client.get("/api/speech/providers")

    assert response.status_code == 200
    providers = {item["id"]: item for item in response.json()}

    assert set(providers) == {"browser", "sarvam", "groq", "manual"}
    assert providers["browser"]["configured"] is True
    assert providers["manual"]["configured"] is True
    assert providers["sarvam"]["status"] in {"ready", "needs_api_key"}
    assert providers["groq"]["status"] in {"ready", "needs_api_key"}


def test_simulate_transcript_preserves_original_and_flags_low_confidence():
    response = client.post(
        "/api/speech/simulate",
        json={
            "text": "Bhaiya Aashirvaad atta 5kg hai kya?",
            "language_hint": "auto",
            "provider_id": "mock",
            "simulate_low_confidence": True,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["original_transcript"] == "Bhaiya Aashirvaad atta 5kg hai kya?"
    assert data["detected_language"] == "mixed"
    assert data["needs_review"] is True
    assert data["extracted_product"]["brand"] == "Aashirvaad"
    assert data["extracted_product"]["pack_size"] == "5kg"


def test_demand_summary_requires_authentication():
    with patch(
        "app.dependencies.auth.get_settings",
        return_value=SimpleNamespace(supabase_configured=True),
    ):
        response = client.get("/api/demand/summary")

    assert response.status_code == 401


def test_demand_summary_returns_authenticated_store_data():
    app.dependency_overrides[get_verified_membership] = lambda: {
        "user_id": "test-user",
        "store_id": "test-store",
        "role": "owner",
    }

    try:
        with patch("app.main.list_customer_requests", return_value=[]) as mock_list:
            response = client.get("/api/demand/summary")

        assert response.status_code == 200
        mock_list.assert_called_once_with("test-store", limit=100)
        data = response.json()
        assert data["source"] == "no_data"
        assert data["total_requests"] == 0
        assert data["groups"] == []
    finally:
        app.dependency_overrides.pop(get_verified_membership, None)
