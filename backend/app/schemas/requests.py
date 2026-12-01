"""Schemas for customer request persistence."""

from typing import Literal
from pydantic import BaseModel, Field


class CreateCustomerRequest(BaseModel):
    transcript: str = Field(..., min_length=2, max_length=2000)
    quantity: int = Field(default=1, ge=1, le=10000)
    customer_count: int | None = Field(default=None, ge=1, le=10000)
    product_id: str | None = None
    demand_group_id: str | None = None
    source: Literal["voice", "manual"] = "voice"


class CustomerRequestResponse(BaseModel):
    id: str
    store_id: str
    recorded_by: str
    product_id: str | None
    demand_group_id: str | None
    transcript: str
    quantity: int
    customer_count: int = 1
    source: str
    created_at: str
    corrected_transcript: str | None = None
    detected_language: str = "unknown"
    stt_provider: str = "manual"
    stt_confidence: float | None = None
    needs_review: bool = False
    extracted_payload: dict = Field(default_factory=dict)


class ProcessTranscriptRequest(BaseModel):
    transcript: str = Field(..., min_length=2, max_length=2000)
    quantity: int = Field(default=1, ge=1, le=10000)
    customer_count: int | None = Field(default=None, ge=1, le=10000)
    source: Literal["voice", "manual"] = "manual"
    stt_provider: Literal["manual", "browser", "sarvam", "groq"] = "manual"
    detected_language: str = Field(default="unknown", max_length=32)
    stt_confidence: float | None = Field(default=None, ge=0.0, le=1.0)


class ProcessTranscriptResponse(BaseModel):
    saved_request: CustomerRequestResponse
    extracted_product: str
    category: str
    extraction_confidence: float
    needs_review: bool
