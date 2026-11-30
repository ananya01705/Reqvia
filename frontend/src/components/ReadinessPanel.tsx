import { Activity, CheckCircle2, Clock, RefreshCw, ShieldAlert } from "lucide-react";
import type { HealthResponse } from "../types/reqvia";

interface ReadinessPanelProps { apiBaseUrl:string; health:HealthResponse|null; backendOnline:boolean; onRefreshHealth:()=>void; }
export function ReadinessPanel({apiBaseUrl,health,backendOnline,onRefreshHealth}:ReadinessPanelProps){
 return <div className="grid gap-6 lg:grid-cols-12">
  <div className="lg:col-span-5 rounded-2xl border border-[#E4DDD0] bg-white p-5 shadow-sm">
   <div className="flex items-center justify-between"><div className="flex items-center gap-2"><Activity className="h-4 w-4 text-[#0E3B2E]"/><h3 className="text-sm font-bold">FastAPI connectivity</h3></div><button onClick={onRefreshHealth} className="inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-xs font-semibold"><RefreshCw className="h-3 w-3"/>Refresh</button></div>
   <p className="mt-2 font-mono text-xs text-[#57635E]">Target: {apiBaseUrl}/api/health</p>
   <div className="mt-4 rounded-xl border bg-[#FAF8F4] p-4 text-xs">{backendOnline&&health?<div className="space-y-1.5 font-mono"><p className="font-bold text-emerald-700">STATUS: {health.status.toUpperCase()}</p><p>service: {health.service}</p><p>environment: {health.environment}</p><p>speech_provider: {health.active_speech_provider}</p><p>supabase_configured: {String(health.supabase_configured)}</p><p>supabase_connected: {String(health.supabase_connected)}</p></div>:<p className="text-amber-800">Backend is unreachable. Confirm the API process and VITE_API_BASE_URL.</p>}</div>
   <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50/70 p-3.5 text-xs text-rose-900"><ShieldAlert className="mt-0.5 h-4 w-4 shrink-0"/><div><p className="font-bold">Secret handling</p><p>Only the Supabase anon key belongs in frontend environment variables. Keep Supabase service-role, Sarvam and Groq keys on the backend.</p></div></div>
  </div>
  <div className="lg:col-span-7 rounded-2xl border border-[#E4DDD0] bg-white p-5 shadow-sm"><h3 className="text-sm font-bold">Implementation status</h3><p className="mt-1 text-xs text-[#57635E]">Code is committed on the working branch; live credentials, database migration and deployment still require environment setup and verification.</p>
   <div className="mt-4 grid gap-4 sm:grid-cols-2">
    <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-4"><p className="flex items-center gap-1.5 text-xs font-bold uppercase text-emerald-800"><CheckCircle2 className="h-4 w-4"/>Implemented in code</p><ul className="mt-3 space-y-2 text-xs"><li>• FastAPI + React app foundations</li><li>• Authenticated, store-scoped request routes</li><li>• Sarvam and Groq server-side STT adapters</li><li>• Manual capture, transcript correction and review flags</li><li>• Rule-based product alias normalization</li><li>• Real request aggregation and demand scoring</li><li>• Prometheus /metrics endpoint and unit tests</li></ul></div>
    <div className="rounded-xl border border-amber-200 bg-amber-50/50 p-4"><p className="flex items-center gap-1.5 text-xs font-bold uppercase text-amber-800"><Clock className="h-4 w-4"/>Needs external verification</p><ul className="mt-3 space-y-2 text-xs"><li>• Apply Supabase migration 002</li><li>• Configure and verify speech API keys</li><li>• Run backend tests and frontend production build</li><li>• Test two-store isolation with separate accounts</li><li>• Configure hosted environment and deploy</li><li>• Benchmark speech quality on labelled clips</li></ul></div>
   </div>
  </div>
 </div>;
}
