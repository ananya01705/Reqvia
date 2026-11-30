"""API contracts for real demand intelligence and audio transcription."""
from typing import Literal
from pydantic import BaseModel, Field


class AudioTranscriptionResponse(BaseModel):
    transcript: str
    provider: Literal["sarvam", "groq"]
    detected_language: str
    confidence: float = Field(ge=0, le=1)
    needs_review: bool
    provider_request_id: str | None = None


class DemandInsight(BaseModel):
    id: str
    product_name: str
    category: str
    request_count: int
    quantity_total: int
    customer_count_total: int = 0
    recent_7d: int
    previous_7d: int
    trend: Literal["rising", "steady", "declining"]
    unmet_demand_score: int
    urgency: Literal["high", "medium", "low"]
    needs_review_count: int
    last_requested_at: str
    sample_phrases: list[str]
    recommendation: str


class DemandIntelligenceResponse(BaseModel):
    source: Literal["live_store_requests", "no_data"]
    store_name: str
    total_requests: int
    unique_products: int
    groups: list[DemandInsight]
    message: str
