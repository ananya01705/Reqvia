"""Store-scoped customer request persistence."""

import httpx

from app.services.supabase_client import get_supabase_headers
from app.services.supabase_store import get_supabase_url


def insert_customer_request(payload: dict) -> dict:
    """Insert a request and return the database-created record."""

    response = httpx.post(
        get_supabase_url("customer_requests"),
        headers={
            **get_supabase_headers(),
            "Prefer": "return=representation",
        },
        json=payload,
        timeout=10.0,
    )

    response.raise_for_status()

    records = response.json()

    if not records:
        raise RuntimeError("Request insert returned no record.")

    return records[0]


def list_customer_requests(store_id: str, limit: int = 50) -> list[dict]:
    """Retrieve recent customer requests for a single store."""

    response = httpx.get(
        get_supabase_url("customer_requests"),
        headers=get_supabase_headers(),
        params={
            "select": "id,store_id,recorded_by,product_id,demand_group_id,transcript,quantity,source,created_at",
            "store_id": f"eq.{store_id}",
            "order": "created_at.desc",
            "limit": str(limit),
        },
        timeout=10.0,
    )

    response.raise_for_status()
    return response.json()
