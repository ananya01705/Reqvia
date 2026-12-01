"""Reqvia API: authenticated retail demand capture and intelligence."""
import httpx
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi import Request, Response
from prometheus_client import Counter, Histogram, CONTENT_TYPE_LATEST, generate_latest

from app.core.config import get_settings
from app.dependencies.auth import get_verified_identity, get_verified_membership
from app.schemas.foundation import HealthResponse, SimulateTranscriptRequest, SimulateTranscriptResponse
from app.schemas.intelligence import AudioTranscriptionResponse, DemandIntelligenceResponse
from app.schemas.assistant import AssistantQueryRequest, AssistantQueryResponse
from app.schemas.onboarding import CreateStoreRequest, CreateStoreResponse
from app.schemas.requests import CreateCustomerRequest, CustomerRequestResponse, ProcessTranscriptRequest, ProcessTranscriptResponse
from app.services.demand_intelligence import build_demand_summary
from app.services.demand_assistant import answer_demand_question
from app.services.extraction import extract_product_preview
from app.services.onboarding_store import create_store_for_user
from app.services.request_store import insert_customer_request, list_customer_requests, update_customer_request, upsert_store_product
from app.services.speech_audio import transcribe_audio
from app.services.speech_base import get_provider_registry
from app.services.supabase_client import check_supabase_connection

settings = get_settings()
app = FastAPI(title=settings.app_name, version=settings.app_version,
              description="Multilingual retail demand capture and explainable demand intelligence API.")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list,
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

HTTP_REQUESTS = Counter("reqvia_http_requests_total", "HTTP requests", ["method", "route", "status"])
HTTP_LATENCY = Histogram("reqvia_http_request_duration_seconds", "HTTP request latency", ["method", "route"])

@app.middleware("http")
async def observe_http_requests(request: Request, call_next):
    import time
    started = time.perf_counter()
    response = await call_next(request)
    route = getattr(request.scope.get("route"), "path", "unmatched")
    HTTP_REQUESTS.labels(request.method, route, str(response.status_code)).inc()
    HTTP_LATENCY.labels(request.method, route).observe(time.perf_counter() - started)
    return response

@app.get("/metrics", include_in_schema=False)
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/health", response_model=HealthResponse, tags=["System"])
def health_check():
    connected = check_supabase_connection()
    return HealthResponse(status="degraded" if settings.supabase_configured and not connected else "ok",
        service=settings.app_name, environment=settings.app_env, version=settings.app_version,
        active_speech_provider=settings.speech_provider, supabase_configured=settings.supabase_configured,
        supabase_connected=connected)


@app.get("/api/speech/providers", tags=["Speech"])
def list_speech_providers():
    return [
        {"id": "browser", "name": "Browser speech recognition", "status": "browser_fallback",
         "configured": True, "cost_model": "Browser-dependent", "languages": ["en-IN", "hi-IN", "kn-IN"],
         "notes": "Runs in supported browsers; availability and quality vary by browser."},
        {"id": "sarvam", "name": "Sarvam Saaras", "status": "ready" if settings.sarvam_api_key else "needs_api_key",
         "configured": bool(settings.sarvam_api_key), "cost_model": "Provider plan / usage limits apply",
         "languages": ["hi", "kn", "ta", "te", "en", "code-mixed"], "notes": "Backend adapter; API key required."},
        {"id": "groq", "name": "Groq Whisper", "status": "ready" if settings.groq_api_key else "needs_api_key",
         "configured": bool(settings.groq_api_key), "cost_model": "Provider plan / usage limits apply",
         "languages": ["en", "hi", "kn (model dependent)"], "notes": f"Model: {settings.groq_stt_model}; benchmark language accuracy before choosing a default."},
        {"id": "manual", "name": "Manual transcript", "status": "ready", "configured": True,
         "cost_model": "Free", "languages": ["any"], "notes": "Always available fallback."},
    ]


@app.post("/api/speech/transcribe", response_model=AudioTranscriptionResponse, tags=["Speech"])
async def transcribe_customer_audio(
    audio: UploadFile = File(...),
    provider: str = Form("sarvam"),
    language_hint: str = Form("auto"),
    membership: dict = Depends(get_verified_membership),
):
    result = await transcribe_audio(audio, provider, language_hint)
    confidence = max(0.0, min(1.0, float(result["confidence"])))
    return AudioTranscriptionResponse(transcript=result["transcript"], provider=result["provider"],
        detected_language=result["detected_language"], confidence=confidence,
        needs_review=confidence < 0.70, provider_request_id=result.get("provider_request_id"))


@app.post("/api/speech/simulate", response_model=SimulateTranscriptResponse, tags=["Speech"])
def simulate_speech_pipeline(payload: SimulateTranscriptRequest):
    registry = get_provider_registry()
    provider = registry.get(payload.provider_id, registry["mock"])
    result = provider.transcribe_text_preview(payload.text, payload.language_hint, payload.simulate_low_confidence)
    extracted = extract_product_preview(result.transcript)
    return SimulateTranscriptResponse(provider_used=result.provider_id,
        provider_status="fallback_manual" if result.fallback_used else "ok",
        detected_language=result.detected_language, original_transcript=result.transcript,
        stt_confidence=result.confidence, needs_review=result.confidence < 0.70 or result.fallback_used,
        extracted_product=extracted, warning_message=result.warning)


@app.get("/api/demand/summary", response_model=DemandIntelligenceResponse, tags=["Demand"])
def demand_summary(membership: dict = Depends(get_verified_membership)):
    try:
        records = list_customer_requests(membership["store_id"], limit=100)
        return build_demand_summary(records)
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Could not load store demand analytics.")


@app.get("/api/demand/intelligence", response_model=DemandIntelligenceResponse, tags=["Demand"])
def demand_intelligence(membership: dict = Depends(get_verified_membership)):
    return demand_summary(membership)


@app.post("/api/requests", response_model=CustomerRequestResponse, status_code=201, tags=["Demand"])
def create_customer_request(payload: CreateCustomerRequest, membership: dict = Depends(get_verified_membership)):
    extracted = extract_product_preview(payload.transcript)
    data = {"store_id": membership["store_id"], "recorded_by": membership["user_id"],
        "product_id": payload.product_id, "demand_group_id": payload.demand_group_id,
        "transcript": payload.transcript.strip(), "quantity": payload.quantity, "customer_count": payload.customer_count if payload.customer_count is not None else extracted.customer_count, "source": payload.source,
        "detected_language": "unknown", "stt_provider": "manual",
        "needs_review": extracted.extraction_confidence < 0.70,
        "extracted_payload": extracted.model_dump()}
    return _insert_request(data)


@app.get("/api/requests", response_model=list[CustomerRequestResponse], tags=["Demand"])
def list_store_customer_requests(limit: int = 50, membership: dict = Depends(get_verified_membership)):
    if not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail="Limit must be between 1 and 100.")
    try:
        return list_customer_requests(membership["store_id"], limit)
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Database service unavailable.")


@app.post("/api/requests/process-transcript", response_model=ProcessTranscriptResponse, status_code=201, tags=["Demand"])
def process_transcript_into_request(payload: ProcessTranscriptRequest, membership: dict = Depends(get_verified_membership)):
    transcript = payload.transcript.strip()
    extracted = extract_product_preview(transcript)
    needs_review = extracted.extraction_confidence < 0.70 or (
        payload.stt_confidence is not None and payload.stt_confidence < 0.70
    )
    data = {"store_id": membership["store_id"], "recorded_by": membership["user_id"],
        "product_id": None, "demand_group_id": None, "transcript": transcript,
        "quantity": payload.quantity, "customer_count": payload.customer_count if payload.customer_count is not None else extracted.customer_count, "source": payload.source, "detected_language": payload.detected_language,
        "stt_provider": payload.stt_provider, "stt_confidence": payload.stt_confidence,
        "needs_review": needs_review,
        "extracted_payload": extracted.model_dump()}
    record = _insert_request(data)
    return ProcessTranscriptResponse(saved_request=record, extracted_product=extracted.canonical_name,
        category=extracted.category, extraction_confidence=extracted.extraction_confidence,
        needs_review=needs_review)


@app.patch("/api/requests/{request_id}/correct", response_model=CustomerRequestResponse, tags=["Demand"])
def correct_customer_request(request_id: str, corrected_transcript: str = Form(...),
                             membership: dict = Depends(get_verified_membership)):
    corrected = corrected_transcript.strip()
    if len(corrected) < 2 or len(corrected) > 2000:
        raise HTTPException(status_code=422, detail="Corrected transcript must be 2–2000 characters.")
    extracted = extract_product_preview(corrected)
    try:
        record = update_customer_request(membership["store_id"], request_id, corrected,
            extracted.model_dump(), extracted.extraction_confidence < 0.70)
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Could not update the request.")
    if not record:
        raise HTTPException(status_code=404, detail="Request not found.")
    return record


@app.post("/api/assistant/query", response_model=AssistantQueryResponse, tags=["Assistant"])
def query_demand_assistant(payload: AssistantQueryRequest, membership: dict = Depends(get_verified_membership)):
    try:
        records = list_customer_requests(membership["store_id"], limit=100)
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Could not load store demand data.")
    return answer_demand_question(payload.question, build_demand_summary(records))


@app.post("/api/onboarding/store", response_model=CreateStoreResponse, status_code=201, tags=["Onboarding"])
def onboard_store(payload: CreateStoreRequest, identity: dict = Depends(get_verified_identity)):
    try:
        store_id = create_store_for_user(payload.store_name.strip(), identity["access_token"])
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in (400, 409, 422):
            raise HTTPException(status_code=409, detail="Store onboarding failed. A profile may already exist.")
        raise HTTPException(status_code=502, detail="Store creation service failed.")
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Store creation service unavailable.")
    except RuntimeError:
        raise HTTPException(status_code=503, detail="Supabase is not configured.")
    return CreateStoreResponse(store_id=store_id, store_name=payload.store_name.strip(), role="owner")


def _insert_request(data: dict):
    try:
        if not data.get("product_id") and data.get("extracted_payload"):
            data["product_id"] = upsert_store_product(data["store_id"], data["extracted_payload"])
        return insert_customer_request(data)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=422 if exc.response.status_code in (400, 404, 409) else 502,
                            detail="Database rejected the request." if exc.response.status_code in (400,404,409) else "Database request failed.")
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Database service unavailable.")
    except RuntimeError:
        raise HTTPException(status_code=503, detail="Supabase is not configured.")
