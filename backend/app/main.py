"""Reqvia FastAPI application entrypoint (Technical Foundation)."""

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.services.supabase_client import check_supabase_connection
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
from app.dependencies.auth import get_verified_membership, get_verified_identity
from app.schemas.onboarding import CreateStoreRequest, CreateStoreResponse
from app.services.onboarding_store import create_store_for_user
from app.schemas.requests import (
    CreateCustomerRequest,
    CustomerRequestResponse,
    ProcessTranscriptRequest,
    ProcessTranscriptResponse,
)
from app.services.request_store import insert_customer_request, list_customer_requests
import httpx
from app.services.wisprflow_mcp import discover_wisprflow_tools
from app.services.wisprflow_oauth import begin_oauth, finish_oauth, token_for, disconnect as disconnect_wisprflow
from fastapi.responses import HTMLResponse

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
    supabase_connected = check_supabase_connection()

    return HealthResponse(
        status=(
            "degraded"
            if settings.supabase_configured and not supabase_connected
            else "ok"
        ),
        service=settings.app_name,
        environment=settings.app_env,
        version=settings.app_version,
        active_speech_provider=settings.speech_provider,
        supabase_configured=settings.supabase_configured,
        supabase_connected=supabase_connected,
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


@app.post(
    "/api/requests",
    response_model=CustomerRequestResponse,
    status_code=201,
    tags=["Demand"],
)
def create_customer_request(
    payload: CreateCustomerRequest,
    membership: dict = Depends(get_verified_membership),
):
    """Save a customer request under the authenticated user's store."""

    data = {
        "store_id": membership["store_id"],
        "recorded_by": membership["user_id"],
        "product_id": payload.product_id,
        "demand_group_id": payload.demand_group_id,
        "transcript": payload.transcript.strip(),
        "quantity": payload.quantity,
        "source": payload.source,
    }

    try:
        record = insert_customer_request(data)
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code

        if status in (400, 404, 409):
            raise HTTPException(
                status_code=422,
                detail="Invalid product or demand group for this store.",
            )

        raise HTTPException(
            status_code=502,
            detail="Database request failed.",
        )
    except httpx.HTTPError:
        raise HTTPException(
            status_code=503,
            detail="Database service unavailable.",
        )
    except RuntimeError:
        raise HTTPException(
            status_code=502,
            detail="Database returned an unexpected response.",
        )

    return record


@app.get(
    "/api/requests",
    response_model=list[CustomerRequestResponse],
    tags=["Demand"],
)
def list_store_customer_requests(
    limit: int = 50,
    membership: dict = Depends(get_verified_membership),
):
    """Retrieve requests belonging only to the authenticated user\'s store."""

    if not 1 <= limit <= 100:
        raise HTTPException(
            status_code=422,
            detail="Limit must be between 1 and 100.",
        )

    try:
        return list_customer_requests(
            store_id=membership["store_id"],
            limit=limit,
        )
    except httpx.HTTPStatusError:
        raise HTTPException(
            status_code=502,
            detail="Database request failed.",
        )
    except httpx.HTTPError:
        raise HTTPException(
            status_code=503,
            detail="Database service unavailable.",
        )


@app.post(
    "/api/requests/process-transcript",
    response_model=ProcessTranscriptResponse,
    status_code=201,
    tags=["Demand"],
)
def process_transcript_into_request(
    payload: ProcessTranscriptRequest,
    membership: dict = Depends(get_verified_membership),
):
    """Extract product information and save the authenticated request."""

    transcript = payload.transcript.strip()
    extracted = extract_product_preview(transcript)

    data = {
        "store_id": membership["store_id"],
        "recorded_by": membership["user_id"],
        "product_id": None,
        "demand_group_id": None,
        "transcript": transcript,
        "quantity": payload.quantity,
        "source": payload.source,
    }

    try:
        record = insert_customer_request(data)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail="Database request failed.",
        )
    except httpx.HTTPError:
        raise HTTPException(
            status_code=503,
            detail="Database service unavailable.",
        )
    except RuntimeError:
        raise HTTPException(
            status_code=502,
            detail="Database returned an unexpected response.",
        )

    return ProcessTranscriptResponse(
        saved_request=record,
        extracted_product=extracted.canonical_name,
        category=extracted.category,
        extraction_confidence=extracted.extraction_confidence,
        needs_review=extracted.extraction_confidence < 0.70,
    )


@app.post(
    "/api/onboarding/store",
    response_model=CreateStoreResponse,
    status_code=201,
    tags=["Onboarding"],
)
def onboard_store(
    payload: CreateStoreRequest,
    identity: dict = Depends(get_verified_identity),
):
    """Create a store for the verified user through the database RPC."""

    store_name = payload.store_name.strip()

    if len(store_name) < 2:
        raise HTTPException(status_code=422, detail="Invalid store name.")

    try:
        store_id = create_store_for_user(
            store_name=store_name,
            access_token=identity["access_token"],
        )
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in (400, 409, 422):
            raise HTTPException(
                status_code=409,
                detail="Store onboarding failed. A profile may already exist.",
            )
        raise HTTPException(status_code=502, detail="Store creation service failed.")
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Store creation service unavailable.")
    except RuntimeError:
        raise HTTPException(status_code=502, detail="Unexpected store creation response.")

    return CreateStoreResponse(
        store_id=store_id,
        store_name=store_name,
        role="owner",
    )



@app.get("/api/integrations/wisprflow", tags=["Integrations"])
def wisprflow_mcp_status(membership: dict = Depends(get_verified_membership)):
    """Authenticated diagnostic: initialize MCP and discover tools."""
    return discover_wisprflow_tools()


@app.get('/api/integrations/wisprflow/oauth/start', tags=['Integrations'])
def wisprflow_oauth_start(membership: dict = Depends(get_verified_membership)):
    try: return {'authorization_url': begin_oauth(membership['user_id']), 'expires_in_seconds': 600}
    except ValueError as exc: raise HTTPException(status_code=503, detail=str(exc))

@app.get('/api/integrations/wisprflow/oauth/callback', tags=['Integrations'], response_class=HTMLResponse)
def wisprflow_oauth_callback(code: str = '', state: str = '', error: str = ''):
    if error: return HTMLResponse('<h2>Authorization was not completed.</h2>', status_code=400)
    if not code or not state: return HTMLResponse('<h2>Missing OAuth callback parameters.</h2>', status_code=400)
    try: finish_oauth(state, code)
    except (ValueError, httpx.HTTPError): return HTMLResponse('<h2>Authorization failed. Return to Reqvia and try again.</h2>', status_code=400)
    return HTMLResponse('<h2>Wispr Flow authorization completed.</h2><p>You may return to Reqvia.</p>')

@app.get('/api/integrations/wisprflow/oauth/status', tags=['Integrations'])
def wisprflow_oauth_status(membership: dict = Depends(get_verified_membership)):
    return {'authorized': bool(token_for(membership['user_id'])), 'storage': 'process-memory (experimental; lost on restart)'}

@app.delete('/api/integrations/wisprflow/oauth', tags=['Integrations'])
def wisprflow_oauth_disconnect(membership: dict = Depends(get_verified_membership)):
    disconnect_wisprflow(membership['user_id']); return {'disconnected': True}
