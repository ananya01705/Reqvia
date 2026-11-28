"""Reqvia FastAPI application entrypoint (Technical Foundation)."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.schemas.foundation import (
    DemandSummaryResponse,
    HealthResponse,
    SimulateTranscriptRequest,
    SimulateTranscriptResponse,
    SpeechProviderInfo,
)
from app.services.extraction import extract_product_preview, get_sample_demand_summary
from app.services.speech_base import get_provider_registry

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Multilingual voice-first customer-demand intelligence API (Technical Foundation).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.app_env,
        version=settings.app_version,
        active_speech_provider=settings.speech_provider,
        supabase_configured=settings.supabase_configured,
    )


@app.get("/api/speech/providers", response_model=list[SpeechProviderInfo], tags=["Speech"])
def list_speech_providers() -> list[SpeechProviderInfo]:
    registry = get_provider_registry()
    return [provider.info() for provider in registry.values()]


@app.post("/api/speech/simulate", response_model=SimulateTranscriptResponse, tags=["Speech"])
def simulate_speech_pipeline(payload: SimulateTranscriptRequest) -> SimulateTranscriptResponse:
    registry = get_provider_registry()
    provider = registry.get(payload.provider_id, registry["mock"])
    result = provider.transcribe_text_preview(
        text=payload.text,
        language_hint=payload.language_hint,
        simulate_low_confidence=payload.simulate_low_confidence,
    )
    extracted = extract_product_preview(result.transcript)
    needs_review = result.confidence < 0.70 or result.fallback_used

    return SimulateTranscriptResponse(
        provider_used=result.provider_id,
        provider_status="fallback_manual" if result.fallback_used else "ok",
        detected_language=result.detected_language,
        original_transcript=result.transcript,
        stt_confidence=result.confidence,
        needs_review=needs_review,
        extracted_product=extracted,
        warning_message=result.warning,
    )


@app.get("/api/demand/summary", response_model=DemandSummaryResponse, tags=["Demand"])
def demand_summary() -> DemandSummaryResponse:
    return get_sample_demand_summary()
