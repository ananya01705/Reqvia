"""Provider-independent Speech-to-Text (STT) abstraction."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from app.schemas.foundation import SpeechProviderInfo


@dataclass
class ProviderTranscript:
    transcript: str
    detected_language: str
    confidence: float
    provider_id: str
    fallback_used: bool = False
    warning: str | None = None


class SpeechProvider(ABC):
    """Abstract contract all STT providers (Whisper, AI4Bharat, Bhashini) must implement."""

    provider_id: str

    @abstractmethod
    def info(self) -> SpeechProviderInfo:
        """Return provider metadata and readiness."""

    @abstractmethod
    def transcribe_text_preview(
        self,
        text: str,
        language_hint: str = "auto",
        simulate_low_confidence: bool = False,
    ) -> ProviderTranscript:
        """Simulate or execute transcription while preserving confidence & fallback semantics."""


class MockLocalSpeechProvider(SpeechProvider):
    """Zero-cost local mock provider for architecture testing without paid APIs."""

    provider_id = "mock"

    def info(self) -> SpeechProviderInfo:
        return SpeechProviderInfo(
            id="mock",
            name="Local Foundation Simulator",
            status="ready_mock",
            languages_priority=["en", "hi", "kn", "mixed"],
            cost_model="Free (Local/Offline)",
            notes="Used during foundation phase to validate pipeline contracts without paid APIs.",
        )

    def transcribe_text_preview(
        self,
        text: str,
        language_hint: str = "auto",
        simulate_low_confidence: bool = False,
    ) -> ProviderTranscript:
        detected = _detect_language_heuristic(text) if language_hint == "auto" else language_hint
        confidence = 0.54 if simulate_low_confidence else 0.91
        return ProviderTranscript(
            transcript=text.strip(),
            detected_language=detected,
            confidence=confidence,
            provider_id=self.provider_id,
        )


class PlannedStubProvider(SpeechProvider):
    """Graceful fallback stub for external STT providers until evaluated and configured."""

    def __init__(self, provider_id: str, name: str, languages: list[str], cost_model: str, notes: str):
        self.provider_id = provider_id
        self._info = SpeechProviderInfo(
            id=provider_id,
            name=name,
            status="unconfigured_planned",
            languages_priority=languages,
            cost_model=cost_model,
            notes=notes,
        )

    def info(self) -> SpeechProviderInfo:
        return self._info

    def transcribe_text_preview(
        self,
        text: str,
        language_hint: str = "auto",
        simulate_low_confidence: bool = False,
    ) -> ProviderTranscript:
        detected = _detect_language_heuristic(text) if language_hint == "auto" else language_hint
        return ProviderTranscript(
            transcript=text.strip(),
            detected_language=detected,
            confidence=0.62 if simulate_low_confidence else 0.85,
            provider_id=self.provider_id,
            fallback_used=True,
            warning=(
                f"{self._info.name} is not configured in this foundation phase. "
                "Fell back to local simulator preview without calling external paid APIs."
            ),
        )


def _detect_language_heuristic(text: str) -> str:
    has_devanagari = any("\u0900" <= ch <= "\u097f" for ch in text)
    has_kannada = any("\u0c80" <= ch <= "\u0cff" for ch in text)
    has_latin = any("a" <= ch.lower() <= "z" for ch in text)

    if has_devanagari and has_latin:
        return "mixed"
    if has_kannada and has_latin:
        return "mixed"
    if has_devanagari:
        return "hi"
    if has_kannada:
        return "kn"
    hinglish_markers = {"kya", "chahiye", "bhaiya", "wala", "hai", "kilo", "milega", "ondu", "kodi", "ideya"}
    words = {w.strip(".,?!").lower() for w in text.split()}
    if words & hinglish_markers:
        return "mixed"
    return "en"


def get_provider_registry() -> dict[str, SpeechProvider]:
    return {
        "mock": MockLocalSpeechProvider(),
        "whisper": PlannedStubProvider(
            provider_id="whisper",
            name="OpenAI Whisper",
            languages=["en", "hi", "kn (verify)"],
            cost_model="Paid per-minute API or GPU self-host",
            notes="Strong English/Hindi; Kannada & code-mixing require benchmark evaluation.",
        ),
        "ai4bharat": PlannedStubProvider(
            provider_id="ai4bharat",
            name="AI4Bharat (IndicWhisper)",
            languages=["hi", "kn", "ta", "te", "ml", "en-IN"],
            cost_model="Open-weights (requires GPU/high-RAM hosting)",
            notes="Purpose-built for Indian languages; requires ML compute hosting.",
        ),
        "bhashini": PlannedStubProvider(
            provider_id="bhashini",
            name="Bhashini (ULCA)",
            languages=["hi", "kn", "ta", "te", "ml", "en"],
            cost_model="Free/subsidized API tier (registration & rate limits)",
            notes="Lightweight REST integration; uptime and code-mixing accuracy must be evaluated.",
        ),
    }
