# Reqvia — Multilingual Speech Architecture & Evaluation Plan

## 1. Design Goals

Kirana stores operate in noisy environments with **code-mixed speech** (e.g., Hinglish: *"Bhaiya Aashirvaad atta 5 kilo hai kya?"*, Kanglish: *"Ondu Nandini half-litre packet kodi"*). No single speech provider is guaranteed to be best or cheapest across all languages.

Therefore, Reqvia uses a **Provider-Independent Speech Abstraction** (`backend/app/services/speech_base.py`):
- The rest of the backend never calls a vendor SDK directly.
- Every provider implements `SpeechProvider.transcribe(audio_bytes, language_hint)` and returns a unified `TranscriptResult`.

---

## 2. Candidate Providers to Evaluate

| Dimension | OpenAI Whisper | AI4Bharat (IndicWhisper / Conformer) | Bhashini (Govt. of India ULCA) |
| :--- | :--- | :--- | :--- |
| **Language Coverage** | Strong English & Hindi; Kannada support exists but needs accuracy verification | Purpose-built for Indian languages (Hindi, Kannada, Tamil, Telugu, Malayalam) | Built for 22 scheduled Indian languages including Hindi, Kannada, Tamil, Telugu, Malayalam |
| **Code-Mixing** | Generally handles English+Hindi well; mixed South Indian + English brands must be tested | Designed for Indian accents; brand-name English mixing needs testing | Varies by pipeline model selected on ULCA |
| **Pricing / Cost** | Hosted API is paid per minute; self-hosted open-weights require GPU/CPU | Open-source models (free weights), but requires self-hosting (GPU/CPU) or HF inference | Free/subsidized tier via Bhashini developer registration (rate limits & approval apply) |
| **Deployment** | Easiest via API; heavy to self-host | Requires Python ML hosting (heavy RAM/GPU) | REST API call (lightweight backend, depends on external uptime) |

> **Important:** Do **not** integrate multiple paid speech APIs at once. Evaluate on sample clips first and pick one primary + one fallback (e.g., manual text entry).

---

## 3. Architectural Safeguards

1. **Language Detection:** Record `detected_language` (`en`, `hi`, `kn`, `mixed`, `unknown`) alongside `language_hint`.
2. **Mixed-Language Speech:** Never force strict single-language stripping; preserve Latin + Devanagari/Kannada script or transliterated brand names in `original_transcript`.
3. **Original Transcript Preservation:** `customer_requests.original_transcript` is immutable.
4. **Manual Transcript Correction:** Shopkeepers can edit the transcript inline, stored in `corrected_transcript` so we can measure Word Error Rate (WER) improvements over time.
5. **Confidence & Uncertainty Handling:** Every result includes `stt_confidence` (`0.0`–`1.0`). Below `0.70`, `needs_review` is automatically set to `true` and highlighted in the UI.
6. **Provider Errors & Outages:** If a provider times out or returns HTTP 5xx, the API returns a structured fallback state (`provider_unavailable`) prompting quick manual text entry so the shopkeeper never loses a customer request.

---

## 4. Provider Evaluation Plan (Same Sample Recordings)

Before choosing a production STT provider, run the **same 15–30 real/simulated recordings** through each candidate:

### Sample Set Matrix
- **5 English (Indian accent):** e.g., *"Do you have Amul Taaza 1 litre tetra pack?"*
- **5 Hindi:** e.g., *"भैया 5 किलो आशीर्वाद आटा मिलेगा क्या?"*
- **5 Kannada:** e.g., *"ನಂದಿನಿ ಹಾಲು ಅರ್ಧ ಲೀಟರ್ ಪ್ಯಾಕೆಟ್ ಇದೆಯಾ?"*
- **5–10 Code-Mixed (Hinglish / Kanglish):** e.g., *"Maggi 12 rupees wala pack aur Bru instant coffee chahiye"*
- **Background noise variants:** Fan noise, street traffic, counter chatter.

### Metrics to Record
1. **Product-Name Accuracy (%):** Did the transcript preserve the exact brand/item name? (More important than grammar!)
2. **WER / CER:** Standard Word/Character Error Rate against human ground truth.
3. **Median & p95 Latency (ms):** Must feel responsive (< 2.5s for short 5s clips).
4. **Failure Rate:** Timeouts, empty transcripts, or wrong script output.
5. **Estimated Cost per 1,000 Requests:** API fees or server compute cost.
