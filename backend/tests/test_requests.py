"""Tests for authenticated customer request endpoints."""

from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app, list_store_customer_requests
from app.dependencies.auth import get_verified_membership

client = TestClient(app)


def fake_membership():
    return {
        "user_id": "test-user-001",
        "store_id": "test-store-001",
        "role": "staff",
    }


def test_requests_require_authentication():
    with patch(
        "app.dependencies.auth.get_settings",
        return_value=SimpleNamespace(supabase_configured=True),
    ):
        response = client.get("/api/requests")

    assert response.status_code == 401


def test_process_transcript_infers_customer_count_and_flags_low_stt_confidence(monkeypatch):
    app.dependency_overrides[get_verified_membership] = fake_membership
    inserted = {}

    def fake_upsert(store_id, extracted):
        return "prod-001"

    def fake_insert(data):
        inserted.update(data)
        return {
            "id": "req-001",
            "store_id": data["store_id"],
            "recorded_by": data["recorded_by"],
            "product_id": data["product_id"],
            "demand_group_id": None,
            "transcript": data["transcript"],
            "quantity": data["quantity"],
            "customer_count": data["customer_count"],
            "source": data["source"],
            "created_at": "2026-12-01T10:00:00Z",
            "needs_review": data["needs_review"],
            "extracted_payload": data["extracted_payload"],
        }

    monkeypatch.setattr("app.main.upsert_store_product", fake_upsert)
    monkeypatch.setattr("app.main.insert_customer_request", fake_insert)

    try:
        response = client.post(
            "/api/requests/process-transcript",
            json={
                "transcript": "3 customers asked for Amul butter, 500 g pack",
                "quantity": 1,
                "source": "voice",
                "stt_provider": "sarvam",
                "detected_language": "en",
                "stt_confidence": 0.55,
            },
        )
        assert response.status_code == 201
        body = response.json()
        assert body["saved_request"]["customer_count"] == 3
        assert body["saved_request"]["quantity"] == 1
        assert body["needs_review"] is True
        assert inserted["store_id"] == "test-store-001"
    finally:
        app.dependency_overrides.clear()


def test_correct_customer_request_is_store_scoped(monkeypatch):
    app.dependency_overrides[get_verified_membership] = fake_membership

    def fake_update(store_id, request_id, corrected, extracted_payload, needs_review):
        if store_id != "test-store-001" or request_id != "req-001":
            return None
        return {
            "id": request_id,
            "store_id": store_id,
            "recorded_by": "test-user-001",
            "product_id": "prod-001",
            "demand_group_id": None,
            "transcript": corrected,
            "corrected_transcript": corrected,
            "quantity": 1,
            "customer_count": extracted_payload["customer_count"],
            "source": "voice",
            "created_at": "2026-12-01T10:00:00Z",
            "needs_review": needs_review,
            "extracted_payload": extracted_payload,
        }

    monkeypatch.setattr("app.main.update_customer_request", fake_update)

    try:
        ok = client.patch("/api/requests/req-001/correct", data={"corrected_transcript": "Amul milk 1 litre"})
        assert ok.status_code == 200
        assert ok.json()["corrected_transcript"] == "Amul milk 1 litre"

        missing = client.patch("/api/requests/other-store-req/correct", data={"corrected_transcript": "Amul milk 1 litre"})
        assert missing.status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_requests_are_store_scoped(monkeypatch):
    app.dependency_overrides[get_verified_membership] = fake_membership

    captured = {}

    def fake_list_requests(store_id, limit=50):
        captured["store_id"] = store_id
        captured["limit"] = limit
        return []

    monkeypatch.setattr(
        "app.main.list_customer_requests",
        fake_list_requests,
    )

    try:
        response = client.get("/api/requests?limit=20")

        assert response.status_code == 200
        assert response.json() == []
        assert captured["store_id"] == "test-store-001"
        assert captured["limit"] == 20
    finally:
        app.dependency_overrides.clear()


def test_requests_reject_invalid_limit():
    app.dependency_overrides[get_verified_membership] = fake_membership

    try:
        response = client.get("/api/requests?limit=101")
        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_create_request_requires_authentication():
    with patch(
        "app.dependencies.auth.get_settings",
        return_value=SimpleNamespace(supabase_configured=True),
    ):
        response = client.post(
            "/api/requests",
            json={
                "transcript": "Customer wants rice",
                "quantity": 2,
            },
        )

    assert response.status_code == 401
