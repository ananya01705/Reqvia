import { useCallback, useEffect, useState } from "react";
import { BarChart3, Database, Mic, ShieldCheck, Store } from "lucide-react";
import { DemandDashboard } from "./components/DemandDashboard";
import { ReadinessPanel } from "./components/ReadinessPanel";
import { SchemaExplorer } from "./components/SchemaExplorer";
import { VoiceSandbox } from "./components/VoiceSandbox";
import { AuthGate } from "./components/AuthGate";
import { FALLBACK_DEMAND_SUMMARY, FALLBACK_PROVIDERS } from "./data/foundationData";
import type { DemandSummaryResponse, HealthResponse, SpeechProviderInfo } from "./types/reqvia";

type TabId = "sandbox" | "demand" | "schema" | "readiness";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export default function App() {
  const [activeTab, setActiveTab] = useState<TabId>("sandbox");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [backendOnline, setBackendOnline] = useState(false);
  const [providers, setProviders] = useState<SpeechProviderInfo[]>(FALLBACK_PROVIDERS);
  const [demandSummary, setDemandSummary] =
    useState<DemandSummaryResponse>(FALLBACK_DEMAND_SUMMARY);

  const checkBackend = useCallback(async () => {
    try {
      const [healthRes, provRes, demandRes] = await Promise.all([
        fetch(`${API_BASE_URL}/api/health`),
        fetch(`${API_BASE_URL}/api/speech/providers`),
        fetch(`${API_BASE_URL}/api/demand/summary`),
      ]);
      if (healthRes.ok) {
        setHealth(await healthRes.json());
        setBackendOnline(true);
      } else {
        setBackendOnline(false);
      }
      if (provRes.ok) setProviders(await provRes.json());
      if (demandRes.ok) setDemandSummary(await demandRes.json());
    } catch {
      setBackendOnline(false);
      setHealth(null);
    }
  }, []);

  useEffect(() => {
    checkBackend();
  }, [checkBackend]);

  const tabs: { id: TabId; label: string; icon: typeof Mic }[] = [
    { id: "sandbox", label: "Voice Sandbox", icon: Mic },
    { id: "demand", label: "Demand Insights", icon: BarChart3 },
    { id: "schema", label: "Database & RLS", icon: Database },
    { id: "readiness", label: "System Readiness", icon: ShieldCheck },
  ];

  return (
    <AuthGate>
      <div className="min-h-screen bg-[#F7F4EE] text-[#17231E]">
      {/* Top Studio Header */}
      <header className="border-b border-[#E4DDD0] bg-white/90 backdrop-blur sticky top-0 z-20">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#0E3B2E] text-[#F5B041] shadow-sm">
              <Store className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-base font-extrabold tracking-tight text-[#17231E]">Reqvia</h1>
                <span className="rounded-md bg-[#E88D14]/15 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-[#9A5B06]">
                  Foundation Studio
                </span>
              </div>
              <p className="text-xs text-[#57635E]">
                Multilingual Voice-First Demand Intelligence for Indian Retailers
              </p>
            </div>
          </div>

          {/* Live Backend Pill */}
          <div className="flex items-center gap-2 rounded-full border border-[#E4DDD0] bg-[#FAF8F4] px-3 py-1.5 text-xs font-semibold">
            <span
              className={`h-2 w-2 rounded-full ${
                backendOnline ? "bg-emerald-500" : "bg-amber-500"
              }`}
            />
            <span className="text-[#2D3B35]">
              {backendOnline ? "FastAPI Connected" : "Local Preview Mode"}
            </span>
          </div>
        </div>

        {/* Interactive Mode Switcher */}
        <div className="mx-auto max-w-7xl px-4 pb-3 sm:px-6">
          <nav className="flex flex-wrap gap-2">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              const active = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setActiveTab(tab.id)}
                  className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition cursor-pointer ${
                    active
                      ? "bg-[#0E3B2E] text-white shadow-sm"
                      : "bg-[#FAF8F4] text-[#4B5853] hover:bg-[#EFEAE0] hover:text-[#17231E]"
                  }`}
                >
                  <Icon className={`h-3.5 w-3.5 ${active ? "text-[#F5B041]" : ""}`} />
                  {tab.label}
                </button>
              );
            })}
          </nav>
        </div>
      </header>

      {/* Main Interactive Workspace */}
      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {activeTab === "sandbox" && (
          <VoiceSandbox
            apiBaseUrl={API_BASE_URL}
            backendOnline={backendOnline}
            providers={providers}
          />
        )}
        {activeTab === "demand" && <DemandDashboard summary={demandSummary} />}
        {activeTab === "schema" && <SchemaExplorer />}
        {activeTab === "readiness" && (
          <ReadinessPanel
            apiBaseUrl={API_BASE_URL}
            health={health}
            backendOnline={backendOnline}
            onRefreshHealth={checkBackend}
          />
        )}
      </main>
      </div>
    </AuthGate>
  );
}
