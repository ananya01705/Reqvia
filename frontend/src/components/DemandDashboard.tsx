import { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CheckCircle2, Flame, MessageSquareQuote, ShoppingBag } from "lucide-react";
import type { DemandGroupItem, DemandSummaryResponse } from "../types/reqvia";

interface DemandDashboardProps {
  summary: DemandSummaryResponse;
}

export function DemandDashboard({ summary }: DemandDashboardProps) {
  const [urgencyFilter, setUrgencyFilter] = useState<"all" | "high" | "medium" | "low">("all");
  const [selectedId, setSelectedId] = useState<string>(summary.groups[0]?.id ?? "");
  const [statuses, setStatuses] = useState<Record<string, "open" | "ordered" | "stocked">>({});

  const filteredGroups = summary.groups.filter((g) =>
    urgencyFilter === "all" ? true : g.urgency === urgencyFilter
  );

  const selectedGroup: DemandGroupItem | undefined =
    filteredGroups.find((g) => g.id === selectedId) ?? filteredGroups[0];

  const cycleStatus = (id: string) => {
    const current = statuses[id] ?? "open";
    const next = current === "open" ? "ordered" : current === "ordered" ? "stocked" : "open";
    setStatuses((prev) => ({ ...prev, [id]: next }));
  };

  const chartData = filteredGroups.map((g) => ({
    id: g.id,
    shortName: g.product_name.split("(")[0].trim().slice(0, 18),
    requests: g.request_count,
    urgency: g.urgency,
  }));

  return (
    <div className="space-y-6">
      {/* Top Banner + Filter */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#E4DDD0] bg-white p-5 shadow-sm">
        <div>
          <div className="flex items-center gap-2">
            <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-bold text-amber-800">
              Sample Foundation Data
            </span>
            <span className="text-xs text-[#57635E]">{summary.store_name}</span>
          </div>
          <h2 className="mt-1.5 text-lg font-bold text-[#17231E]">
            Unmet Customer Demand Groups ({summary.total_unmet_requests} total asks)
          </h2>
        </div>

        <div className="flex items-center gap-1.5 rounded-xl bg-[#FAF8F4] p-1 border border-[#E4DDD0]">
          {(["all", "high", "medium", "low"] as const).map((level) => (
            <button
              key={level}
              type="button"
              onClick={() => setUrgencyFilter(level)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold capitalize transition cursor-pointer ${
                urgencyFilter === level
                  ? "bg-[#0E3B2E] text-white shadow-sm"
                  : "text-[#57635E] hover:text-[#17231E]"
              }`}
            >
              {level}
            </button>
          ))}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Interactive Recharts BarChart */}
        <div className="lg:col-span-7 rounded-2xl border border-[#E4DDD0] bg-white p-5 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-bold text-[#17231E]">
                Most Requested Out-of-Stock Products
              </h3>
              <p className="text-xs text-[#57635E]">
                Click any bar to inspect grouped multilingual phrases
              </p>
            </div>
            <Flame className="h-4 w-4 text-[#E88D14]" />
          </div>

          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 10, right: 16, left: -12, bottom: 10 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#EFEAE0" vertical={false} />
                <XAxis
                  dataKey="shortName"
                  tick={{ fontSize: 11, fill: "#4B5853" }}
                  axisLine={{ stroke: "#E4DDD0" }}
                  tickLine={false}
                />
                <YAxis
                  tick={{ fontSize: 11, fill: "#4B5853" }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  cursor={{ fill: "#FAF8F4" }}
                  contentStyle={{
                    borderRadius: "12px",
                    border: "1px solid #E4DDD0",
                    fontSize: "12px",
                  }}
                />
                <Bar
                  dataKey="requests"
                  radius={[8, 8, 0, 0]}
                  onClick={(entry) => {
                    if (entry?.id) setSelectedId(entry.id);
                  }}
                  className="cursor-pointer"
                >
                  {chartData.map((entry) => (
                    <Cell
                      key={entry.id}
                      fill={
                        entry.id === selectedGroup?.id
                          ? "#E88D14"
                          : entry.urgency === "high"
                          ? "#0E3B2E"
                          : "#4A7C6A"
                      }
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Selected Group Inspector */}
        <div className="lg:col-span-5 rounded-2xl border border-[#E4DDD0] bg-white p-5 shadow-sm flex flex-col justify-between">
          {selectedGroup ? (
            <div>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <span className="text-[11px] font-bold uppercase tracking-wider text-[#E88D14]">
                    {selectedGroup.category}
                  </span>
                  <h3 className="mt-1 text-base font-bold text-[#17231E]">
                    {selectedGroup.product_name}
                  </h3>
                </div>
                <span className="rounded-xl bg-[#0E3B2E] px-3 py-1.5 text-xs font-bold text-white">
                  {selectedGroup.request_count} asks
                </span>
              </div>

              <div className="mt-4 flex items-center gap-2 text-xs text-[#57635E]">
                <span className="rounded-md bg-[#FAF8F4] px-2 py-1 font-mono border border-[#E4DDD0]">
                  top lang: {selectedGroup.top_language}
                </span>
                <span className="rounded-md bg-[#FAF8F4] px-2 py-1 font-mono border border-[#E4DDD0]">
                  urgency: {selectedGroup.urgency}
                </span>
              </div>

              <div className="mt-5">
                <div className="flex items-center gap-1.5 text-xs font-bold text-[#17231E]">
                  <MessageSquareQuote className="h-4 w-4 text-[#0E3B2E]" />
                  <span>Grouped Customer Phrases</span>
                </div>
                <ul className="mt-2.5 space-y-2">
                  {selectedGroup.sample_phrases.map((phrase, idx) => (
                    <li
                      key={idx}
                      className="rounded-xl border border-[#E4DDD0] bg-[#FAF8F4] px-3.5 py-2.5 text-xs font-medium text-[#2D3B35]"
                    >
                      “{phrase}”
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          ) : (
            <p className="text-sm text-[#57635E]">No demand groups match this filter.</p>
          )}

          {selectedGroup && (
            <div className="mt-6 border-t border-[#EFEAE0] pt-4 flex items-center justify-between">
              <div className="text-xs text-[#57635E]">
                Action status:{" "}
                <span className="font-bold uppercase text-[#17231E]">
                  {statuses[selectedGroup.id] ?? "open"}
                </span>
              </div>
              <button
                type="button"
                onClick={() => cycleStatus(selectedGroup.id)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#0E3B2E] px-3.5 py-2 text-xs font-bold text-white transition hover:bg-[#14513F] cursor-pointer"
              >
                {(statuses[selectedGroup.id] ?? "open") === "stocked" ? (
                  <CheckCircle2 className="h-3.5 w-3.5 text-[#F5B041]" />
                ) : (
                  <ShoppingBag className="h-3.5 w-3.5 text-[#F5B041]" />
                )}
                Cycle Status (Open → Ordered → Stocked)
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
