import { Activity, CheckCircle2, Clock, RefreshCw, ShieldAlert } from "lucide-react";
import type { HealthResponse } from "../types/reqvia";

interface ReadinessPanelProps {
  apiBaseUrl: string;
  health: HealthResponse | null;
  backendOnline: boolean;
  onRefreshHealth: () => void;
}

export function ReadinessPanel({
  apiBaseUrl,
  health,
  backendOnline,
  onRefreshHealth,
}: ReadinessPanelProps) {
  return (
    <div className="grid gap-6 lg:grid-cols-12">
      {/* Live Health Card */}
      <div className="lg:col-span-5 rounded-2xl border border-[#E4DDD0] bg-white p-5 shadow-sm">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-[#0E3B2E]" />
            <h3 className="text-sm font-bold text-[#17231E]">FastAPI Backend Connectivity</h3>
          </div>
          <button
            type="button"
            onClick={onRefreshHealth}
            className="inline-flex items-center gap-1 rounded-lg border border-[#D8D0C2] px-2.5 py-1 text-xs font-semibold text-[#17231E] hover:bg-[#FAF8F4] cursor-pointer"
          >
            <RefreshCw className="h-3 w-3" />
            Ping
          </button>
        </div>

        <p className="mt-2 font-mono text-xs text-[#57635E]">Target: {apiBaseUrl}/api/health</p>

        <div className="mt-4 rounded-xl border border-[#E4DDD0] bg-[#FAF8F4] p-4 text-xs">
          {backendOnline && health ? (
            <div className="space-y-1.5 font-mono text-[#17231E]">
              <p className="font-bold text-emerald-700">STATUS: CONNECTED (200 OK)</p>
              <p>service: {health.service}</p>
              <p>environment: {health.environment}</p>
              <p>speech_provider: {health.active_speech_provider}</p>
              <p>supabase_configured: {String(health.supabase_configured)}</p>
            </div>
          ) : (
            <div className="space-y-1.5 text-[#57635E]">
              <p className="font-bold text-amber-700">STATUS: BACKEND NOT RUNNING LOCALLY</p>
              <p>
                Start FastAPI with{" "}
                <code className="rounded bg-white px-1.5 py-0.5 text-[#0E3B2E]">
                  uvicorn app.main:app --reload --port 8000
                </code>{" "}
                to test live API calls.
              </p>
            </div>
          )}
        </div>

        <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50/70 p-3.5 text-xs text-rose-900">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" />
          <div>
            <p className="font-bold">Security Guardrail</p>
            <p className="mt-0.5">
              Only <code className="font-mono">VITE_SUPABASE_ANON_KEY</code> is allowed in{" "}
              <code className="font-mono">frontend/</code>. Never expose{" "}
              <code className="font-mono">SUPABASE_SERVICE_ROLE_KEY</code> to browser code.
            </p>
          </div>
        </div>
      </div>

      {/* Implemented vs Planned Matrix */}
      <div className="lg:col-span-7 rounded-2xl border border-[#E4DDD0] bg-white p-5 shadow-sm">
        <h3 className="text-sm font-bold text-[#17231E]">
          Foundation Status: Implemented vs. Planned
        </h3>
        <p className="mt-1 text-xs text-[#57635E]">
          Clear separation between verified local foundation and next-phase integrations.
        </p>

        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-4">
            <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-emerald-800">
              <CheckCircle2 className="h-4 w-4" />
              Implemented (Foundation)
            </p>
            <ul className="mt-3 space-y-2 text-xs text-[#17231E]">
              <li>• React + Vite + TypeScript + Tailwind + Recharts UI</li>
              <li>• FastAPI + Pydantic v2 backend & CORS setup</li>
              <li>• Provider-independent STT abstraction + mock simulator</li>
              <li>• PostgreSQL + RLS SQL schema in docs/schema.sql</li>
              <li>• Speech evaluation & setup documentation</li>
            </ul>
          </div>

          <div className="rounded-xl border border-amber-200 bg-amber-50/50 p-4">
            <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-amber-800">
              <Clock className="h-4 w-4" />
              Planned (Next Phases)
            </p>
            <ul className="mt-3 space-y-2 text-xs text-[#17231E]">
              <li>• Live Supabase Auth & PostgreSQL connection</li>
              <li>• Audio upload to private Supabase Storage bucket</li>
              <li>• Whisper / AI4Bharat / Bhashini sample benchmarking</li>
              <li>• Fuzzy/semantic demand grouping engine</li>
              <li>• Prometheus & Grafana monitoring</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
