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
