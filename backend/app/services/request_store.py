"""Store-scoped customer request persistence through the backend-only Supabase key."""
import httpx
import re
from app.services.supabase_client import get_supabase_headers
from app.services.supabase_store import get_supabase_url


def upsert_store_product(store_id: str, extracted: dict) -> str | None:
    canonical = (extracted.get("canonical_name") or "").strip()
    if not canonical:
        return None
    pack_size = extracted.get("pack_size")
    normalized = re.sub(r"\s+", " ", f"{canonical} {pack_size or ''}".lower()).strip()
    response = httpx.post(
        get_supabase_url("products"),
        headers={**get_supabase_headers(), "Prefer": "resolution=merge-duplicates,return=representation"},
        params={"on_conflict": "store_id,normalized_key"},
       json={
    "store_id": store_id,
    "name": canonical,
    "normalized_name": re.sub(r"\s+", " ", canonical.lower()).strip(),
    "canonical_name": canonical,
    "brand": extracted.get("brand"),
    "category": extracted.get("category"),
    "pack_size": pack_size,
    "normalized_key": normalized,
},
        timeout=10.0,
    )
    response.raise_for_status()
    rows = response.json()
    return rows[0]["id"] if rows else None


def insert_customer_request(payload: dict) -> dict:
    data = dict(payload)
    transcript = data.get("transcript") or data.get("original_transcript")
    if transcript:
        data["transcript"] = transcript
        data["original_transcript"] = transcript
    response = httpx.post(
        get_supabase_url("customer_requests"),
        headers={**get_supabase_headers(), "Prefer": "return=representation"},
        json=data,
        timeout=10.0,
    )
    response.raise_for_status()
    records = response.json()
    if not records:
        raise RuntimeError("Request insert returned no record.")
    record = records[0]
    record.setdefault("transcript", record.get("corrected_transcript") or record.get("original_transcript", ""))
    record.setdefault("quantity", 1)
    record.setdefault("customer_count", 1)
    record.setdefault("source", "manual")
    return record


def list_customer_requests(store_id: str, limit: int = 50) -> list[dict]:
    response = httpx.get(
        get_supabase_url("customer_requests"),
        headers=get_supabase_headers(),
        params={
            "select": "id,store_id,recorded_by,product_id,demand_group_id,transcript,original_transcript,corrected_transcript,quantity,customer_count,source,detected_language,stt_provider,stt_confidence,needs_review,extracted_payload,created_at",
            "store_id": f"eq.{store_id}",
            "order": "created_at.desc",
            "limit": str(limit),
        },
        timeout=10.0,
    )
    response.raise_for_status()
    records = response.json()
    for record in records:
        record.setdefault("transcript", record.get("corrected_transcript") or record.get("original_transcript", ""))
        record.setdefault("quantity", 1)
        record.setdefault("customer_count", 1)
        record.setdefault("source", "manual")
        record.setdefault("extracted_payload", {})
    return records


def update_customer_request(store_id: str, request_id: str, corrected_transcript: str, extracted_payload: dict, needs_review: bool) -> dict | None:
    product_id = upsert_store_product(store_id, extracted_payload)
    response = httpx.patch(
        get_supabase_url("customer_requests"),
        headers={**get_supabase_headers(), "Prefer": "return=representation"},
        params={"id": f"eq.{request_id}", "store_id": f"eq.{store_id}"},
        json={"corrected_transcript": corrected_transcript, "transcript": corrected_transcript,
              "extracted_payload": extracted_payload, "needs_review": needs_review, "product_id": product_id, "customer_count": extracted_payload.get("customer_count", 1)},
        timeout=10.0,
    )
    response.raise_for_status()
    records = response.json()
    if not records:
        return None
    record = records[0]
    record.setdefault("transcript", record.get("corrected_transcript") or record.get("original_transcript", ""))
    record.setdefault("quantity", 1)
    record.setdefault("customer_count", 1)
    record.setdefault("source", "manual")
    record.setdefault("extracted_payload", {})
    return record
