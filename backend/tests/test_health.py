"""Foundation verification tests for Reqvia FastAPI backend."""

from fastapi.testclient import TestClient
from app.main import app
from unittest.mock import patch
client = TestClient(app)


def test_health_check_returns_ok():
    with patch("app.main.check_supabase_connection", return_value=True):
        response = client.get("/api/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["phase"] == "foundation"
    assert data["active_speech_provider"] == "mock"
    assert data["supabase_connected"] is True
def test_speech_providers_lists_candidates():
    response = client.get("/api/speech/providers")
    assert response.status_code == 200
    ids = {item["id"] for item in response.json()}
    assert {"mock", "whisper", "ai4bharat", "bhashini"}.issubset(ids)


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


def test_demand_summary_returns_sample_data():
    response = client.get("/api/demand/summary")
    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "sample_foundation_data"
    assert len(data["groups"]) >= 3
