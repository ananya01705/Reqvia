"""Supabase REST client helper."""

import httpx

from app.core.config import get_settings


def get_supabase_headers() -> dict[str, str]:
    settings = get_settings()

    if not settings.supabase_configured:
        raise RuntimeError("Supabase is not configured.")

    return {
        "apikey": settings.supabase_service_role_key,
        "Authorization": f"Bearer {settings.supabase_service_role_key}",
        "Content-Type": "application/json",
    }


def get_supabase_client() -> httpx.Client:
    settings = get_settings()

    if not settings.supabase_configured:
        raise RuntimeError("Supabase is not configured.")

    return httpx.Client(
        base_url=f"{settings.supabase_url.rstrip('/')}/rest/v1/",
        headers=get_supabase_headers(),
        timeout=10.0,
    )


def check_supabase_connection() -> bool:
    settings = get_settings()

    if not settings.supabase_configured:
        return False

    url = f"{settings.supabase_url.rstrip('/')}/rest/v1/"

    try:
        with httpx.Client(timeout=5.0) as client:
            response = client.get(
                url,
                headers={"apikey": settings.supabase_service_role_key},
            )
            response.raise_for_status()
            return True
    except httpx.HTTPError:
        return False
