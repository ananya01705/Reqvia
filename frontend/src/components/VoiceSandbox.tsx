import { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Edit3,
  Languages,
  Mic,
  Package,
  RotateCcw,
  Sparkles,
  Volume2,
} from "lucide-react";
import { VOICE_PRESETS } from "../data/foundationData";
import type {
  ProviderId,
  SimulateTranscriptResponse,
  SpeechProviderInfo,
} from "../types/reqvia";

interface VoiceSandboxProps {
  apiBaseUrl: string;
  backendOnline: boolean;
  providers: SpeechProviderInfo[];
}

export function VoiceSandbox({ apiBaseUrl, backendOnline, providers }: VoiceSandboxProps) {
  const [inputText, setInputText] = useState(VOICE_PRESETS[0].text);
  const [selectedProvider, setSelectedProvider] = useState<ProviderId>("mock");
  const [lowConfidenceMode, setLowConfidenceMode] = useState(false);
  const [isRecordingSim, setIsRecordingSim] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [result, setResult] = useState<SimulateTranscriptResponse | null>(null);
  const [correctedText, setCorrectedText] = useState("");
  const [isEditingCorrection, setIsEditingCorrection] = useState(false);
  const [correctionSaved, setCorrectionSaved] = useState(false);

  const runLocalFallbackSimulation = (
    text: string,
    providerId: ProviderId,
    lowConf: boolean
  ): SimulateTranscriptResponse => {
    const lower = text.toLowerCase();
    const isDevanagari = /[\u0900-\u097f]/.test(text);
    const detected = isDevanagari
      ? "hi"
      : /bhaiya|kya|kodi|ondu|chahiye|milega/.test(lower)
      ? "mixed"
      : "en";

    const packMatch = lower.match(/(\d+\s*(?:kg|kilo|ml|l|litre|rupees|rs))/);
    const brandMatch = ["Aashirvaad", "Nandini", "Amul", "Tata", "Bru", "Surf Excel"].find((b) =>
      lower.includes(b.toLowerCase())
    );

    const conf = lowConf ? 0.54 : providerId === "mock" ? 0.91 : 0.85;
    return {
      provider_used: providerId,
      provider_status: providerId === "mock" ? "ok" : "fallback_manual",
      detected_language: detected,
      original_transcript: text,
      stt_confidence: conf,
      needs_review: conf < 0.7 || providerId !== "mock",
      extracted_product: {
        canonical_name: text.replace(/bhaiya|hai kya\?|kodi|do you have/gi, "").trim().slice(0, 40),
        brand: brandMatch ?? null,
        pack_size: packMatch ? packMatch[1] : null,
        quantity: 1,
        category: lower.includes("milk") || lower.includes("coffee") ? "Dairy & Beverages" : "Staples & Grains",
        extraction_confidence: brandMatch || packMatch ? 0.88 : 0.68,
      },
      warning_message:
        providerId !== "mock"
          ? `${providerId.toUpperCase()} is unconfigured in foundation mode — previewed locally without paid API calls.`
          : null,
    };
  };

  const handleSimulate = async (overrideText?: string, forceLowConf?: boolean) => {
    const textToUse = (overrideText ?? inputText).trim();
    if (!textToUse) return;
    const lowConf = forceLowConf ?? lowConfidenceMode;

    setIsRecordingSim(true);
    setCorrectionSaved(false);
    setIsEditingCorrection(false);

    setTimeout(async () => {
      setIsRecordingSim(false);
      setIsProcessing(true);
      try {
        if (backendOnline) {
          const res = await fetch(`${apiBaseUrl}/api/speech/simulate`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              text: textToUse,
              language_hint: "auto",
              provider_id: selectedProvider,
              simulate_low_confidence: lowConf,
            }),
          });
          if (res.ok) {
            const data: SimulateTranscriptResponse = await res.json();
            setResult(data);
            setCorrectedText(data.original_transcript);
            setIsProcessing(false);
            return;
          }
        }
        const fallback = runLocalFallbackSimulation(textToUse, selectedProvider, lowConf);
        setResult(fallback);
        setCorrectedText(fallback.original_transcript);
      } catch {
        const fallback = runLocalFallbackSimulation(textToUse, selectedProvider, lowConf);
        setResult(fallback);
        setCorrectedText(fallback.original_transcript);
      } finally {
        setIsProcessing(false);
      }
    }, 550);
  };

  return (
    <div className="grid gap-6 lg:grid-cols-12">
      {/* Left Column: Interactive Voice Counter */}
      <div className="lg:col-span-5 space-y-5">
        <div className="rounded-2xl border border-[#E4DDD0] bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#0E3B2E]/10 px-3 py-1 text-xs font-semibold text-[#0E3B2E]">
              <Volume2 className="h-3.5 w-3.5" />
              Counter Capture Simulator
            </span>
            <span className="text-xs font-medium text-[#6B726E]">Zero-cost sandbox</span>
          </div>

          <h2 className="mt-3 text-lg font-bold text-[#17231E]">
            Test a Multilingual Customer Ask
          </h2>
          <p className="mt-1 text-sm text-[#57635E]">
            Pick a sample kirana request or type your own in English, Hindi, Kannada, or mixed speech.
          </p>

          {/* Preset Pills */}
          <div className="mt-4 flex flex-wrap gap-2">
            {VOICE_PRESETS.map((preset) => {
              const active = inputText === preset.text;
              return (
                <button
                  key={preset.id}
                  type="button"
                  onClick={() => {
                    setInputText(preset.text);
                    const isLow = preset.id === "noisy";
                    setLowConfidenceMode(isLow);
                    handleSimulate(preset.text, isLow);
                  }}
                  className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition cursor-pointer ${
                    active
                      ? "border-[#0E3B2E] bg-[#0E3B2E] text-white shadow-sm"
                      : "border-[#E4DDD0] bg-[#FAF8F4] text-[#2D3B35] hover:border-[#0E3B2E]/40"
                  }`}
                >
                  <span>{preset.label}</span>
                  <span
                    className={`rounded px-1.5 py-0.5 text-[10px] ${
                      active ? "bg-white/20 text-white" : "bg-[#E4DDD0]/70 text-[#4B5853]"
                    }`}
                  >
                    {preset.badge}
                  </span>
                </button>
              );
            })}
          </div>

          {/* Input Box */}
          <div className="mt-4">
            <label className="block text-xs font-semibold uppercase tracking-wider text-[#57635E]">
              Spoken Request Transcript
            </label>
            <textarea
              rows={3}
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              placeholder="e.g. Bhaiya Aashirvaad atta 5kg hai kya?"
              className="mt-1.5 w-full rounded-xl border border-[#D8D0C2] bg-[#FAF8F4] px-3.5 py-2.5 text-sm text-[#17231E] outline-none transition focus:border-[#0E3B2E] focus:bg-white"
            />
          </div>

          {/* Provider Selector */}
          <div className="mt-4">
            <label className="block text-xs font-semibold uppercase tracking-wider text-[#57635E]">
              Speech Provider Adapter
            </label>
            <div className="mt-1.5 grid grid-cols-2 gap-2">
              {providers.map((p) => {
                const selected = selectedProvider === p.id;
                return (
                  <button
                    key={p.id}
                    type="button"
                    onClick={() => setSelectedProvider(p.id)}
                    className={`rounded-xl border p-2.5 text-left transition cursor-pointer ${
                      selected
                        ? "border-[#E88D14] bg-[#FFF8EB] ring-1 ring-[#E88D14]"
                        : "border-[#E4DDD0] bg-white hover:bg-[#FAF8F4]"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-[#17231E]">{p.name}</span>
                    </div>
                    <span className="mt-1 inline-block text-[11px] text-[#57635E]">
                      {p.status === "ready_mock" ? "Active (Free Mock)" : "Planned Stub"}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Low Confidence Toggle */}
          <label className="mt-4 flex cursor-pointer items-center justify-between rounded-xl border border-[#E4DDD0] bg-[#FAF8F4] px-3.5 py-2.5">
            <div>
              <p className="text-xs font-semibold text-[#17231E]">Simulate Background Noise</p>
              <p className="text-[11px] text-[#57635E]">
                Drops STT confidence below 0.70 to test review queue
              </p>
            </div>
            <input
              type="checkbox"
              checked={lowConfidenceMode}
              onChange={(e) => setLowConfidenceMode(e.target.checked)}
              className="h-4 w-4 accent-[#E88D14]"
            />
          </label>

          {/* Action Button with Animated Waveform */}
          <button
            type="button"
            onClick={() => handleSimulate()}
            disabled={isRecordingSim || isProcessing}
            className="mt-5 flex w-full items-center justify-center gap-3 rounded-xl bg-[#0E3B2E] px-5 py-3.5 text-sm font-bold text-white shadow-sm transition hover:bg-[#14513F] disabled:opacity-70 cursor-pointer"
          >
            {isRecordingSim ? (
              <>
                <div className="flex h-4 items-center gap-1">
                  {[0, 1, 2, 3, 4].map((bar) => (
                    <span
                      key={bar}
                      style={{ animationDelay: `${bar * 110}ms` }}
                      className="animate-wave h-4 w-1 rounded-full bg-[#F5B041]"
                    />
                  ))}
                </div>
                <span>Listening & Detecting Language...</span>
              </>
            ) : (
              <>
                <Mic className="h-4 w-4 text-[#F5B041]" />
                <span>{isProcessing ? "Running Pipeline..." : "Simulate Voice-to-Demand"}</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Right Column: Live 4-Stage Pipeline Output */}
      <div className="lg:col-span-7 space-y-4">
        {!result ? (
          <div className="flex h-full min-h-[380px] flex-col items-center justify-center rounded-2xl border border-dashed border-[#D3CBB9] bg-white/60 p-8 text-center">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#0E3B2E]/10 text-[#0E3B2E]">
              <Sparkles className="h-7 w-7" />
            </div>
            <h3 className="mt-4 text-base font-bold text-[#17231E]">
              Ready to Trace the Speech-to-Demand Pipeline
            </h3>
            <p className="mt-1.5 max-w-md text-sm text-[#57635E]">
              Click any language preset on the left or press{" "}
              <span className="font-semibold text-[#0E3B2E]">Simulate Voice-to-Demand</span> to see
              language detection, original transcript preservation, manual correction, and product extraction.
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            {result.warning_message && (
              <div className="flex items-start gap-3 rounded-2xl border border-[#F5B041] bg-[#FFF8EB] p-4 text-sm text-[#7A4B06]">
                <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-[#E88D14]" />
                <div>
                  <p className="font-bold">Graceful Provider Fallback Triggered</p>
                  <p className="mt-0.5 text-xs">{result.warning_message}</p>
                </div>
              </div>
            )}

            {/* Stage 1 & 2: Language + Transcript Preservation */}
            <div className="rounded-2xl border border-[#E4DDD0] bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Languages className="h-4 w-4 text-[#0E3B2E]" />
                  <h3 className="text-sm font-bold text-[#17231E]">
                    1. Speech & Language Detection
                  </h3>
                </div>
                <div className="flex items-center gap-2">
                  <span className="rounded-full bg-[#EEF4F1] px-2.5 py-1 font-mono text-xs font-semibold text-[#0E3B2E]">
                    lang: {result.detected_language}
                  </span>
                  <span
                    className={`rounded-full px-2.5 py-1 font-mono text-xs font-semibold ${
                      result.needs_review
                        ? "bg-amber-100 text-amber-800"
                        : "bg-emerald-100 text-emerald-800"
                    }`}
                  >
                    conf: {Math.round(result.stt_confidence * 100)}%
                  </span>
                </div>
              </div>

              <div className="mt-4 rounded-xl border border-[#E4DDD0] bg-[#FAF8F4] p-3.5">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-[#57635E]">
                    Original Transcript (Immutable)
                  </span>
                  <span className="font-mono text-[11px] text-[#6B726E]">
                    provider: {result.provider_used}
                  </span>
                </div>
                <p className="mt-1.5 text-sm font-medium text-[#17231E]">
                  “{result.original_transcript}”
                </p>
              </div>

              {/* Manual Correction Flow */}
              <div className="mt-3">
                {!isEditingCorrection ? (
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2 text-xs">
                      {result.needs_review ? (
                        <span className="inline-flex items-center gap-1 font-semibold text-amber-700">
                          <AlertTriangle className="h-3.5 w-3.5" />
                          Flagged for shopkeeper review
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 font-semibold text-emerald-700">
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          High confidence — ready for grouping
                        </span>
                      )}
                      {correctionSaved && (
                        <span className="rounded bg-emerald-100 px-2 py-0.5 text-[11px] font-semibold text-emerald-800">
                          Manual correction saved: “{correctedText}”
                        </span>
                      )}
                    </div>
                    <button
                      type="button"
                      onClick={() => setIsEditingCorrection(true)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-[#D8D0C2] bg-white px-3 py-1.5 text-xs font-semibold text-[#17231E] hover:bg-[#FAF8F4] cursor-pointer"
                    >
                      <Edit3 className="h-3.5 w-3.5" />
                      Correct Transcript
                    </button>
                  </div>
                ) : (
                  <div className="space-y-2 rounded-xl border border-[#0E3B2E]/30 bg-[#EEF4F1]/50 p-3">
                    <label className="block text-xs font-semibold text-[#0E3B2E]">
                      Shopkeeper Manual Correction (`corrected_transcript`)
                    </label>
                    <input
                      type="text"
                      value={correctedText}
                      onChange={(e) => setCorrectedText(e.target.value)}
                      className="w-full rounded-lg border border-[#D8D0C2] bg-white px-3 py-2 text-sm text-[#17231E] outline-none focus:border-[#0E3B2E]"
                    />
                    <div className="flex justify-end gap-2">
                      <button
                        type="button"
                        onClick={() => setIsEditingCorrection(false)}
                        className="inline-flex items-center gap-1 rounded-lg px-3 py-1.5 text-xs font-semibold text-[#57635E] hover:bg-white cursor-pointer"
                      >
                        <RotateCcw className="h-3 w-3" />
                        Cancel
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setIsEditingCorrection(false);
                          setCorrectionSaved(true);
                        }}
                        className="rounded-lg bg-[#0E3B2E] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#14513F] cursor-pointer"
                      >
                        Save Correction
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Stage 3 & 4: Product Extraction */}
            <div className="rounded-2xl border border-[#E4DDD0] bg-white p-5 shadow-sm">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Package className="h-4 w-4 text-[#E88D14]" />
                  <h3 className="text-sm font-bold text-[#17231E]">
                    2. Extracted Product & Demand Group Preview
                  </h3>
                </div>
                <span className="font-mono text-xs font-semibold text-[#57635E]">
                  extract conf: {Math.round(result.extracted_product.extraction_confidence * 100)}%
                </span>
              </div>

              <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-xl bg-[#FAF8F4] p-3">
                  <p className="text-[11px] font-semibold uppercase text-[#6B726E]">Product</p>
                  <p className="mt-1 text-sm font-bold text-[#17231E]">
                    {result.extracted_product.canonical_name}
                  </p>
                </div>
                <div className="rounded-xl bg-[#FAF8F4] p-3">
                  <p className="text-[11px] font-semibold uppercase text-[#6B726E]">Brand</p>
                  <p className="mt-1 text-sm font-bold text-[#17231E]">
                    {result.extracted_product.brand ?? "Generic / Unspecified"}
                  </p>
                </div>
                <div className="rounded-xl bg-[#FAF8F4] p-3">
                  <p className="text-[11px] font-semibold uppercase text-[#6B726E]">Pack Size</p>
                  <p className="mt-1 text-sm font-bold text-[#17231E]">
                    {result.extracted_product.pack_size ?? "Standard"}
                  </p>
                </div>
                <div className="rounded-xl bg-[#FAF8F4] p-3">
                  <p className="text-[11px] font-semibold uppercase text-[#6B726E]">Category</p>
                  <p className="mt-1 text-sm font-bold text-[#0E3B2E]">
                    {result.extracted_product.category}
                  </p>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
