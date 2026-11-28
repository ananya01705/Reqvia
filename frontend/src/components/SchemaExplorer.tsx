import { useState } from "react";
import { Database, KeyRound, Lock, ShieldCheck } from "lucide-react";
import { SCHEMA_TABLES } from "../data/foundationData";

export function SchemaExplorer() {
  const [selectedTableName, setSelectedTableName] = useState(SCHEMA_TABLES[0].name);
  const [activeStoreSim, setActiveStoreSim] = useState<"store_a" | "store_b">("store_a");

  const table = SCHEMA_TABLES.find((t) => t.name === selectedTableName) ?? SCHEMA_TABLES[0];

  return (
    <div className="grid gap-6 lg:grid-cols-12">
      {/* Table Selector List */}
      <div className="lg:col-span-4 space-y-3">
        <div className="rounded-2xl border border-[#E4DDD0] bg-white p-4 shadow-sm">
          <div className="flex items-center gap-2 text-sm font-bold text-[#17231E]">
            <Database className="h-4 w-4 text-[#0E3B2E]" />
            <span>Supabase PostgreSQL Tables</span>
          </div>
          <p className="mt-1 text-xs text-[#57635E]">
            Defined in <code className="text-[#0E3B2E]">docs/schema.sql</code> with strict Row Level Security.
          </p>

          <div className="mt-4 space-y-2">
            {SCHEMA_TABLES.map((t) => {
              const active = t.name === table.name;
              return (
                <button
                  key={t.name}
                  type="button"
                  onClick={() => setSelectedTableName(t.name)}
                  className={`w-full rounded-xl border p-3 text-left transition cursor-pointer ${
                    active
                      ? "border-[#0E3B2E] bg-[#0E3B2E] text-white shadow-sm"
                      : "border-[#E4DDD0] bg-[#FAF8F4] text-[#17231E] hover:border-[#0E3B2E]/40"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs font-bold">{t.name}</span>
                    <Lock className={`h-3.5 w-3.5 ${active ? "text-[#F5B041]" : "text-[#6B726E]"}`} />
                  </div>
                  <p className={`mt-1 text-[11px] ${active ? "text-white/80" : "text-[#57635E]"}`}>
                    {t.purpose}
                  </p>
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Table Details + Interactive RLS Simulator */}
      <div className="lg:col-span-8 space-y-5">
        <div className="rounded-2xl border border-[#E4DDD0] bg-white p-5 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="text-[11px] font-bold uppercase tracking-wider text-[#E88D14]">
                Table Specification
              </span>
              <h3 className="font-mono text-lg font-bold text-[#17231E]">public.{table.name}</h3>
            </div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-100 px-3 py-1 text-xs font-bold text-emerald-800">
              <ShieldCheck className="h-3.5 w-3.5" />
              RLS Enabled
            </span>
          </div>

          <p className="mt-2 text-sm text-[#57635E]">{table.purpose}</p>

          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <div className="rounded-xl border border-[#E4DDD0] bg-[#FAF8F4] p-3">
              <p className="flex items-center gap-1.5 text-[11px] font-bold uppercase text-[#57635E]">
                <KeyRound className="h-3.5 w-3.5 text-[#0E3B2E]" />
                Primary Key
              </p>
              <p className="mt-1 font-mono text-xs font-semibold text-[#17231E]">
                {table.primaryKey}
              </p>
            </div>
            <div className="rounded-xl border border-[#E4DDD0] bg-[#FAF8F4] p-3">
              <p className="text-[11px] font-bold uppercase text-[#57635E]">Foreign Keys</p>
              <ul className="mt-1 space-y-0.5 font-mono text-xs text-[#17231E]">
                {table.foreignKeys.map((fk, i) => (
                  <li key={i}>{fk}</li>
                ))}
              </ul>
            </div>
          </div>

          {/* Columns */}
          <div className="mt-4 overflow-hidden rounded-xl border border-[#E4DDD0]">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#FAF8F4] text-[#57635E]">
                <tr>
                  <th className="px-3 py-2 font-semibold">Column</th>
                  <th className="px-3 py-2 font-semibold">Type</th>
                  <th className="px-3 py-2 font-semibold">Notes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EFEAE0]">
                {table.columns.map((col) => (
                  <tr key={col.name}>
                    <td className="px-3 py-2 font-mono font-semibold text-[#0E3B2E]">{col.name}</td>
                    <td className="px-3 py-2 font-mono text-[#57635E]">{col.type}</td>
                    <td className="px-3 py-2 text-[#2D3B35]">{col.note}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mt-4 rounded-xl border border-[#0E3B2E]/20 bg-[#EEF4F1] p-3.5 text-xs text-[#0E3B2E]">
            <p className="font-bold">RLS Policy & Indexes</p>
            <p className="mt-1">{table.rlsPolicy}</p>
            <p className="mt-1 font-mono text-[11px] text-[#2D3B35]">
              Indexes: {table.indexes.join(" • ")}
            </p>
          </div>
        </div>

        {/* Interactive Store Isolation Demo */}
        <div className="rounded-2xl border border-[#E4DDD0] bg-white p-5 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h4 className="text-sm font-bold text-[#17231E]">
                Interactive Store Isolation Check (RLS)
              </h4>
              <p className="text-xs text-[#57635E]">
                Switch active shopkeeper JWT to see how PostgreSQL isolates private rows.
              </p>
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setActiveStoreSim("store_a")}
                className={`rounded-lg px-3 py-1.5 text-xs font-bold cursor-pointer ${
                  activeStoreSim === "store_a"
                    ? "bg-[#0E3B2E] text-white"
                    : "bg-[#FAF8F4] text-[#57635E] border border-[#E4DDD0]"
                }`}
              >
                Lakshmi Kirana (Store A)
              </button>
              <button
                type="button"
                onClick={() => setActiveStoreSim("store_b")}
                className={`rounded-lg px-3 py-1.5 text-xs font-bold cursor-pointer ${
                  activeStoreSim === "store_b"
                    ? "bg-[#E88D14] text-white"
                    : "bg-[#FAF8F4] text-[#57635E] border border-[#E4DDD0]"
                }`}
              >
                Balaji Mart (Store B)
              </button>
            </div>
          </div>

          <div className="mt-3 grid gap-3 sm:grid-cols-2 text-xs">
            <div
              className={`rounded-xl border p-3 ${
                activeStoreSim === "store_a"
                  ? "border-emerald-300 bg-emerald-50/70"
                  : "border-rose-200 bg-rose-50/50 opacity-75"
              }`}
            >
              <p className="font-bold text-[#17231E]">Store A Rows (Lakshmi Kirana)</p>
              <p className="mt-1 font-mono text-[11px]">
                {activeStoreSim === "store_a"
                  ? "ALLOW: auth.uid() -> store_a matches row.store_id"
                  : "BLOCKED BY RLS: 0 rows returned"}
              </p>
            </div>
            <div
              className={`rounded-xl border p-3 ${
                activeStoreSim === "store_b"
                  ? "border-emerald-300 bg-emerald-50/70"
                  : "border-rose-200 bg-rose-50/50 opacity-75"
              }`}
            >
              <p className="font-bold text-[#17231E]">Store B Rows (Balaji Mart)</p>
              <p className="mt-1 font-mono text-[11px]">
                {activeStoreSim === "store_b"
                  ? "ALLOW: auth.uid() -> store_b matches row.store_id"
                  : "BLOCKED BY RLS: 0 rows returned"}
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
