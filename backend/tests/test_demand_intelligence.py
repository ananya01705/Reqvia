from datetime import datetime, timedelta, timezone

from app.services.demand_intelligence import build_demand_summary


def test_empty_store_returns_no_data_not_demo_metrics():
    result = build_demand_summary([])
    assert result["source"] == "no_data"
    assert result["total_requests"] == 0
    assert result["groups"] == []


def test_groups_product_variants_and_calculates_recent_counts():
    now = datetime.now(timezone.utc)
    records = [
        {"transcript": "Amul milk 1 litre", "quantity": 1, "customer_count": 3, "created_at": now.isoformat(),
         "extracted_payload": {"canonical_name": "Amul Milk", "category": "Dairy & Beverages"}},
        {"transcript": "Amul full cream milk", "quantity": 2, "customer_count": 2, "created_at": (now-timedelta(days=2)).isoformat(),
         "extracted_payload": {"canonical_name": "Amul Milk", "category": "Dairy & Beverages"}},
        {"transcript": "Amul milk", "quantity": 1, "created_at": (now-timedelta(days=10)).isoformat(),
         "extracted_payload": {"canonical_name": "Amul Milk", "category": "Dairy & Beverages"}},
    ]
    result = build_demand_summary(records)
    assert result["source"] == "live_store_requests"
    assert result["total_requests"] == 3
    assert result["unique_products"] == 1
    group = result["groups"][0]
    assert group["request_count"] == 3
    assert group["quantity_total"] == 4
    assert group["customer_count_total"] == 6
    assert group["recent_7d"] == 2
    assert group["previous_7d"] == 1
    assert group["trend"] == "rising"
