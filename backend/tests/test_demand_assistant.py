from app.services.demand_assistant import answer_demand_question


def test_assistant_reports_no_data_without_inventing_products():
    result = answer_demand_question("What should I stock?", {"source": "no_data", "groups": []})
    assert result["evidence"] == []
    assert "no saved customer requests" in result["answer"].lower()


def test_assistant_answers_from_actual_demand_evidence():
    summary = {"source": "live_store_requests", "groups": [
        {"product_name": "Amul Milk", "request_count": 4, "recent_7d": 3, "previous_7d": 1,
         "trend": "rising", "unmet_demand_score": 52, "needs_review_count": 0}
    ]}
    result = answer_demand_question("Which products have rising demand?", summary)
    assert "Amul Milk" in result["answer"]
    assert result["evidence"][0]["product_name"] == "Amul Milk"
