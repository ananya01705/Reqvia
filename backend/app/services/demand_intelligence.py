"""Deterministic, explainable demand analytics over a store's real request history."""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import datetime, timedelta, timezone


def normalize_key(name: str) -> str:
    value = re.sub(r"[^a-z0-9]+", " ", (name or "").lower()).strip()
    return re.sub(r"\s+", " ", value)


def build_demand_summary(records: list[dict], store_name: str = "Your store") -> dict:
    """Aggregate actual request records; no demo rows or synthetic metrics."""
    groups: dict[str, dict] = {}
    now = datetime.now(timezone.utc)
    for row in records:
        transcript = row.get("corrected_transcript") or row.get("transcript") or row.get("original_transcript") or ""
        extracted = row.get("extracted_payload") or {}
        name = extracted.get("canonical_name") or row.get("product_name") or transcript
        key = normalize_key(name)
        if not key:
            continue
        created = row.get("created_at")
        try:
            stamp = datetime.fromisoformat(str(created).replace("Z", "+00:00"))
            if stamp.tzinfo is None:
                stamp = stamp.replace(tzinfo=timezone.utc)
        except (TypeError, ValueError):
            stamp = now
        group = groups.setdefault(key, {
            "product_name": name, "category": extracted.get("category", "Uncategorised"),
            "request_count": 0, "customer_count_total": 0, "quantity_total": 0, "last_requested_at": stamp,
            "recent_count": 0, "previous_count": 0, "needs_review_count": 0,
            "sample_phrases": [], "brand": extracted.get("brand"),
        })
        group["request_count"] += 1
        group["customer_count_total"] += int(row.get("customer_count") or 1)\n        group["quantity_total"] += int(row.get("quantity") or 1)
        group["last_requested_at"] = max(group["last_requested_at"], stamp)
        if stamp >= now - timedelta(days=7):
            group["recent_count"] += 1
        elif stamp >= now - timedelta(days=14):
            group["previous_count"] += 1
        if row.get("needs_review"):
            group["needs_review_count"] += 1
        if transcript and len(group["sample_phrases"]) < 3:
            group["sample_phrases"].append(transcript[:180])

    output = []
    for key, item in groups.items():
        recent, previous = item["recent_count"], item["previous_count"]
        trend = "rising" if recent > previous else "declining" if recent < previous else "steady"
        score = min(100, item["request_count"] * 8 + recent * 4 + (12 if trend == "rising" else 0))
        urgency = "high" if score >= 65 else "medium" if score >= 30 else "low"
        last = item["last_requested_at"]
        output.append({
            "id": key.replace(" ", "-")[:64], "product_name": item["product_name"],
            "category": item["category"], "request_count": item["request_count"],
            "quantity_total": item["quantity_total"], "customer_count_total": item["customer_count_total"], "recent_7d": recent,
            "previous_7d": previous, "trend": trend, "unmet_demand_score": score,
            "urgency": urgency, "needs_review_count": item["needs_review_count"],
            "last_requested_at": last.isoformat(), "sample_phrases": item["sample_phrases"],
            "recommendation": (
                "Review stocking this item: repeat requests and recent demand are elevated."
                if urgency == "high" else
                "Monitor demand and consider a small trial order."
                if urgency == "medium" else
                "Keep tracking; current recorded demand is relatively low."
            ),
        })
    output.sort(key=lambda item: (item["unmet_demand_score"], item["request_count"]), reverse=True)
    return {
        "source": "live_store_requests" if records else "no_data",
        "store_name": store_name, "total_requests": len(records),
        "unique_products": len(output), "groups": output,
        "message": "Based on this store's saved requests." if records else "No real requests yet. Capture customer requests to generate store-specific insights.",
    }
