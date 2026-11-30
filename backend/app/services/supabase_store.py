"""Supabase REST service utilities."""

from app.services.supabase_client import get_supabase_headers
from app.core.config import get_settings


def get_supabase_url(table: str) -> str:
    settings = get_settings()

    if not settings.supabase_configured:
        raise RuntimeError("Supabase is not configured.")

    return f"{settings.supabase_url.rstrip('/')}/rest/v1/{table}"