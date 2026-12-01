"""Tests for secure store onboarding."""

from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.dependencies.auth import get_verified_identity


client = TestClient(app)


def test_onboarding_requires_authentication():
    with patch(
        "app.dependencies.auth.get_settings",
        return_value=SimpleNamespace(supabase_configured=True),
    ):
        response = client.post(
            "/api/onboarding/store",
            json={"store_name": "Test Store"},
        )

    assert response.status_code == 401


def test_onboarding_success(monkeypatch):
    app.dependency_overrides[get_verified_identity] = lambda: {
        "user_id": "test-user-id",
        "access_token": "test-token",
    }

    def fake_create_store(store_name, access_token):
        assert store_name == "Test Store"
        assert access_token == "test-token"
        return "test-store-id"

    monkeypatch.setattr(
        "app.main.create_store_for_user",
        fake_create_store,
    )

    try:
        response = client.post(
            "/api/onboarding/store",
            json={"store_name": "Test Store"},
        )

        assert response.status_code == 201
        assert response.json() == {
            "store_id": "test-store-id",
            "store_name": "Test Store",
            "role": "owner",
        }
    finally:
        app.dependency_overrides.clear()


def test_onboarding_rejects_short_store_name():
    app.dependency_overrides[get_verified_identity] = lambda: {
        "user_id": "test-user-id",
        "access_token": "test-token",
    }

    try:
        response = client.post(
            "/api/onboarding/store",
            json={"store_name": " "},
        )

        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_onboarding_handles_duplicate_profile(monkeypatch):
    app.dependency_overrides[get_verified_identity] = lambda: {
        "user_id": "test-user-id",
        "access_token": "test-token",
    }

    def fake_create_store(store_name, access_token):
        from httpx import Request, Response, HTTPStatusError

        request = Request("POST", "http://test/api/onboarding/store")
        response = Response(400, request=request)
        raise HTTPStatusError(
            "Duplicate onboarding",
            request=request,
            response=response,
        )

    monkeypatch.setattr(
        "app.main.create_store_for_user",
        fake_create_store,
    )

    try:
        response = client.post(
            "/api/onboarding/store",
            json={"store_name": "Test Store"},
        )

        assert response.status_code == 409
    finally:
        app.dependency_overrides.clear()
