"""Server-side speech-to-text adapters for Sarvam Saaras v4 and Groq Whisper.

API keys are read only from backend environment variables. Audio is never sent
from the browser directly to a speech vendor.
"""
from __future__ import annotations

import httpx
from fastapi import HTTPException, UploadFile

from app.core.config import get_settings

MAX_AUDIO_BYTES = 10 * 1024 * 1024
ALLOWED_AUDIO_TYPES = {
    "audio/wav", "audio/x-wav", "audio/mpeg", "audio/mp3",
    "audio/mp4", "audio/m4a", "audio/aac", "audio/ogg",
    "audio/webm", "audio/flac", "audio/x-flac",
    "application/octet-stream",
}


def _language_code(hint: str) -> str | None:
    return {"en": "en", "hi": "hi", "kn": "kn", "ta": "ta", "te": "te"}.get(hint)


async def transcribe_audio(upload: UploadFile, provider: str, language_hint: str = "auto") -> dict:
    settings = get_settings()
    content_type = (upload.content_type or "application/octet-stream").split(";")[0].lower()
    if content_type not in ALLOWED_AUDIO_TYPES:
        raise HTTPException(status_code=415, detail="Unsupported audio type. Use WAV, MP3, M4A, OGG, FLAC or WebM.")
    audio = await upload.read(MAX_AUDIO_BYTES + 1)
    if not audio:
        raise HTTPException(status_code=400, detail="Audio file is empty.")
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="Audio exceeds the 10 MB upload limit.")
    filename = (upload.filename or "recording.webm").replace("/", "_").replace("\\", "_")[:100]

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(45.0, connect=10.0)) as client:
            if provider == "sarvam":
                if not settings.sarvam_api_key:
                    raise HTTPException(status_code=503, detail="Sarvam is not configured. Add SARVAM_API_KEY to backend environment.")
                response = await client.post(
                    "https://api.sarvam.ai/speech-to-text",
                    headers={"api-subscription-key": settings.sarvam_api_key},
                    data={"model": "saaras:v4", "mode": "codemix"},
                    files={"file": (filename, audio, content_type)},
                )
                response.raise_for_status()
                payload = response.json()
                transcript = (payload.get("transcript") or "").strip()
                if not transcript:
                    raise HTTPException(status_code=502, detail="Sarvam returned an empty transcript.")
                language = payload.get("language_code") or "unknown"
                confidence = payload.get("language_probability")
                return {"transcript": transcript, "provider": "sarvam", "detected_language": language,
                        "confidence": float(confidence) if confidence is not None else 0.75,
                        "provider_request_id": payload.get("request_id")}

            if provider == "groq":
                if not settings.groq_api_key:
                    raise HTTPException(status_code=503, detail="Groq is not configured. Add GROQ_API_KEY to backend environment.")
                data = {"model": settings.groq_stt_model, "response_format": "verbose_json", "temperature": "0"}
                lang = _language_code(language_hint)
                if lang:
                    data["language"] = lang
                response = await client.post(
                    "https://api.groq.com/openai/v1/audio/transcriptions",
                    headers={"Authorization": f"Bearer {settings.groq_api_key}"},
                    data=data,
                    files={"file": (filename, audio, content_type)},
                )
                response.raise_for_status()
                payload = response.json()
                transcript = (payload.get("text") or "").strip()
                if not transcript:
                    raise HTTPException(status_code=502, detail="Groq returned an empty transcript.")
                return {"transcript": transcript, "provider": "groq",
                        "detected_language": payload.get("language") or language_hint,
                        "confidence": 0.75, "provider_request_id": None}

            raise HTTPException(status_code=422, detail="Provider must be 'sarvam' or 'groq'.")
    except HTTPException:
        raise
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        if status in (401, 403):
            raise HTTPException(status_code=502, detail=f"{provider.title()} rejected the configured API key.")
        if status == 429:
            raise HTTPException(status_code=503, detail=f"{provider.title()} rate limit reached. Try again or use manual entry.")
        raise HTTPException(status_code=502, detail=f"{provider.title()} transcription request failed (HTTP {status}).")
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail=f"{provider.title()} transcription timed out. Use manual entry or retry.")
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail=f"Could not reach {provider.title()} speech service.")
    except (ValueError, TypeError):
        raise HTTPException(status_code=502, detail=f"{provider.title()} returned an invalid response.")
