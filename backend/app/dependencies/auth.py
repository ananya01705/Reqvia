"""Verified Supabase identity and store membership dependencies."""

from typing import Annotated

import httpx
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import get_settings
from app.services.supabase_client import get_supabase_headers

bearer_scheme = HTTPBearer(auto_error=False)


def get_verified_identity(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
) -> dict:
    """Verify a Supabase access token without requiring store membership."""

    settings = get_settings()

    if not settings.supabase_configured:
        raise HTTPException(status_code=503, detail="Authentication unavailable")

    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")

    token = credentials.credentials

    try:
        response = httpx.get(
            f"{settings.supabase_url.rstrip('/')}/auth/v1/user",
            headers={
                "apikey": settings.supabase_service_role_key,
                "Authorization": f"Bearer {token}",
            },
            timeout=5.0,
        )
    except httpx.HTTPError:
        raise HTTPException(
            status_code=503,
            detail="Authentication service unavailable",
        )

    if response.status_code != 200:
        raise HTTPException(status_code=401, detail="Invalid access token")

    user_data = response.json()
    user_id = user_data.get("id")

    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid identity")

    return {"user_id": user_id, "access_token": token}


def get_verified_membership(
    identity: Annotated[dict, Depends(get_verified_identity)],
) -> dict:
    """Resolve a verified identity to an existing store membership."""

    settings = get_settings()
    user_id = identity["user_id"]

    try:
        profile_response = httpx.get(
            f"{settings.supabase_url.rstrip('/')}/rest/v1/user_profiles",
            headers=get_supabase_headers(),
            params={
                "select": "id,store_id,role",
                "id": f"eq.{user_id}",
                "limit": "1",
            },
            timeout=5.0,
        )
    except httpx.HTTPError:
        raise HTTPException(
            status_code=503,
            detail="Membership service unavailable",
        )

    if profile_response.status_code != 200:
        raise HTTPException(status_code=503, detail="Membership lookup failed")

    profiles = profile_response.json()

    if not profiles or not profiles[0].get("store_id"):
        raise HTTPException(status_code=403, detail="Store membership required")

    profile = profiles[0]

    return {
        "user_id": user_id,
        "store_id": profile["store_id"],
        "role": profile["role"],
    }
