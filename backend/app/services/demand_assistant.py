"""Small deterministic assistant grounded only in the authenticated store's demand data."""
def answer_demand_question(question: str, summary: dict) -> dict:
    groups = summary.get("groups", [])
    q = question.lower()
    if not groups:
        return {"answer": "There are no saved customer requests for this store yet. Capture a few requests first; I will only answer from recorded store data.",
                "evidence": [], "source": summary.get("source", "no_data")}
    if any(word in q for word in ("rising", "increase", "increasing", "trend", "trending")):
        selected = [g for g in groups if g["trend"] == "rising"][:5]
        answer = ("These products have more requests in the latest 7 days than in the preceding 7 days: " +
                  ", ".join(f'{g["product_name"]} ({g["recent_7d"]} vs {g["previous_7d"]})' for g in selected) + ".") if selected else "I don't see any product group with rising demand in the latest 7-day comparison."
    elif any(word in q for word in ("review", "uncertain", "check", "correct")):
        selected = [g for g in groups if g["needs_review_count"] > 0][:5]
        answer = ("Requests needing transcript review: " + ", ".join(f'{g["product_name"]} ({g["needs_review_count"]})' for g in selected) + ".") if selected else "No saved product group is currently flagged for transcript review."
    elif any(word in q for word in ("recent", "week", "last 7", "this week")):
        selected = sorted(groups, key=lambda g: g["recent_7d"], reverse=True)[:5]
        answer = "Most requested in the latest 7 days: " + ", ".join(f'{g["product_name"]} ({g["recent_7d"]})' for g in selected) + "."
    else:
        selected = groups[:5]
        answer = "Highest current demand-priority groups: " + ", ".join(f'{g["product_name"]} ({g["request_count"]} requests, score {g["unmet_demand_score"]}/100)' for g in selected) + "."
    return {"answer": answer,
            "evidence": [{"product_name": g["product_name"], "request_count": g["request_count"],
                          "trend": g["trend"], "unmet_demand_score": g["unmet_demand_score"]} for g in selected],
            "source": summary.get("source", "live_store_requests")}
