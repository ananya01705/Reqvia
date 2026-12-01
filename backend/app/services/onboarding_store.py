"""Secure store creation through the authenticated Supabase RPC."""

import httpx

from app.core.config import get_settings


def create_store_for_user(store_name: str, access_token: str) -> str:
    settings = get_settings()

    if not settings.supabase_configured:
        raise RuntimeError("Supabase is not configured.")

    api_key = settings.supabase_anon_key or settings.supabase_service_role_key

    response = httpx.post(
        f"{settings.supabase_url.rstrip('/')}/rest/v1/rpc/create_store_for_current_user",
        headers={
            "apikey": api_key,
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        json={"store_name": store_name},
        timeout=10.0,
    )

    response.raise_for_status()
    store_id = response.json()

    if not store_id:
        raise RuntimeError("Store creation returned no ID.")

    return str(store_id)
