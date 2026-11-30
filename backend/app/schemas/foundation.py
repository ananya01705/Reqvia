"""Pydantic schemas for Reqvia foundation endpoints."""

from typing import Literal
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    service: str
    environment: str
    version: str
    active_speech_provider: str
    supabase_configured: bool
    phase: str = "foundation"
    supabase_connected: bool


class SpeechProviderInfo(BaseModel):
    id: str
    name: str
    status: Literal["ready_mock", "unconfigured_planned"]
    languages_priority: list[str]
    cost_model: str
    notes: str


class SimulateTranscriptRequest(BaseModel):
    text: str = Field(..., min_length=2, max_length=500, description="Sample customer request text")
    language_hint: Literal["auto", "en", "hi", "kn", "mixed"] = "auto"
    provider_id: Literal["mock", "whisper", "ai4bharat", "bhashini"] = "mock"
    simulate_low_confidence: bool = False


class ExtractedProduct(BaseModel):
    canonical_name: str
    brand: str | None = None
    pack_size: str | None = None
    quantity: int = 1
    customer_count: int = Field(default=1, ge=1, le=10000)
    category: str = "Grocery & Kirana"
    extraction_confidence: float = Field(..., ge=0.0, le=1.0)


class SimulateTranscriptResponse(BaseModel):
    provider_used: str
    provider_status: Literal["ok", "fallback_manual"]
    detected_language: str
    original_transcript: str
    stt_confidence: float = Field(..., ge=0.0, le=1.0)
    needs_review: bool
    extracted_product: ExtractedProduct
    warning_message: str | None = None


class DemandGroupItem(BaseModel):
    id: str
    product_name: str
    category: str
    request_count: int
    top_language: str
    urgency: Literal["high", "medium", "low"]
    sample_phrases: list[str]


class DemandSummaryResponse(BaseModel):
    source: Literal["sample_foundation_data"]
    store_name: str
    total_unmet_requests: int
    groups: list[DemandGroupItem]
