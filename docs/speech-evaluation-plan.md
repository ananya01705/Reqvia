# Speech provider evaluation

Reqvia has server-side adapters for Sarvam Saaras v4 and Groq Whisper, plus browser speech recognition and manual entry fallbacks.

## Current integration details
- **Sarvam:** `POST https://api.sarvam.ai/speech-to-text`, model `saaras:v4`, mode `codemix`, header `api-subscription-key`. Saaras v4 supports native transcription, translation, verbatim, transliteration and code-mixed output. The synchronous REST API is for short clips (under 30 seconds).
- **Groq:** `POST https://api.groq.com/openai/v1/audio/transcriptions`, default model `whisper-large-v3-turbo`, bearer API key. Available Whisper model choices and language support can change; verify against current provider documentation.
- **Browser:** Web Speech API where supported by the browser/device. This is a convenience fallback, not a uniform cross-browser guarantee.
- **Manual:** Always available and does not require an external provider.

## Evaluation protocol
Use the same labelled set for every provider:
- 10 English Indian-accent clips
- 10 Hindi clips
- 10 Kannada clips
- 10 code-mixed Hindi/English and Kannada/English clips
- A subset recorded with realistic shop background noise, with consent

Record human-verified reference transcripts and calculate:
1. Word Error Rate (WER) and Character Error Rate (CER)
2. Exact brand/product-name accuracy
3. Pack-size and quantity extraction accuracy
4. Median and p95 end-to-end latency
5. Empty/failure rate
6. Actual cost per 1,000 short clips using the provider account's current pricing

Do not claim one provider is more accurate until the same labelled clips have been evaluated. Language probability returned by Sarvam is a language-identification confidence, not necessarily transcript correctness. Groq adapter uses a conservative review flag because the endpoint response does not provide a directly comparable calibrated transcript-confidence score.

## Security and privacy
- Keep API keys in backend environment variables only.
- Do not commit audio samples containing identifiable people or private customer information.
- Obtain consent before recording real customers.
- Reqvia processes audio in memory and does not store uploaded audio in Supabase.
- Manual transcript correction is preserved separately from the original transcript.
