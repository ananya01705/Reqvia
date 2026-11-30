import { useCallback, useEffect, useState } from "react";
import { Mic, RefreshCw, Save, BarChart3, Database, ShieldCheck, Store } from "lucide-react";
import { AuthGate } from "./components/AuthGate";
import { ReadinessPanel } from "./components/ReadinessPanel";
import { SchemaExplorer } from "./components/SchemaExplorer";
import { supabase } from "./lib/supabase";
import type { HealthResponse } from "./types/reqvia";

const API = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
type RequestRow = { id:string; transcript:string; quantity:number; source:string; created_at:string };
function Workspace(){
 const [tab,setTab]=useState<"requests"|"schema"|"readiness">("requests");
 const [health,setHealth]=useState<HealthResponse|null>(null);
 const [online,setOnline]=useState(false);
 const [text,setText]=useState("");
 const [qty,setQty]=useState(1);
 const [rows,setRows]=useState<RequestRow[]>([]);
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState("");
 const [note,setNote]=useState("");
 const [listening,setListening]=useState(false);
 const refresh=useCallback(async()=>{
  const {data}=await supabase.auth.getSession(); const token=data.session?.access_token;
  if(!token){setRows([]);return;}
  try { const r=await fetch(API+"/api/requests",{headers:{Authorization:"Bearer "+token}});
   if(!r.ok) throw new Error(r.status===401?"Session expired. Please log in again.":"Request list unavailable.");
   setRows(await r.json()); setOnline(true);
  }catch(e){setError(e instanceof Error?e.message:"Unable to load requests.");setOnline(false);}
 },[]);
 const ping=useCallback(async()=>{try{const r=await fetch(API+"/api/health");if(r.ok){setHealth(await r.json());setOnline(true)}else setOnline(false)}catch{setOnline(false)}},[]);
 useEffect(()=>{refresh();ping()},[refresh,ping]);
 async function save(){
  if(text.trim().length<2)return;
  setBusy(true);setError("");setNote("");
  try{const {data}=await supabase.auth.getSession();const token=data.session?.access_token;if(!token)throw new Error("Please sign in again.");
   const r=await fetch(API+"/api/requests/process-transcript",{method:"POST",headers:{Authorization:"Bearer "+token,"Content-Type":"application/json"},body:JSON.stringify({transcript:text.trim(),quantity:qty,source:listening?"voice":"manual"})});
   if(!r.ok){const body=await r.json().catch(()=>({}));throw new Error(body.detail||"Save failed.");}
   const data2=await r.json();setNote("Saved request: "+data2.extracted_product+" ("+Math.round(data2.extraction_confidence*100)+"% extraction confidence"+(data2.needs_review?", review recommended":"")+")");setText("");setQty(1);await refresh();
  }catch(e){setError(e instanceof Error?e.message:"Save failed.");}finally{setBusy(false);}
 }
 function startSpeech(){
  const w=window as any; const C=w.SpeechRecognition||w.webkitSpeechRecognition;
  if(!C){setError("Speech recognition is not supported in this browser. Try Chrome or enter text manually.");return;}
  const recognition=new C(); recognition.lang="en-IN"; recognition.interimResults=false; recognition.continuous=false;
  recognition.onstart=()=>setListening(true); recognition.onerror=(e:any)=>{setError("Speech recognition: "+e.error);setListening(false)}; recognition.onend=()=>setListening(false);
  recognition.onresult=(e:any)=>{setText(e.results[0][0].transcript);setListening(false);setNote("Browser speech recognition produced a transcript. Review before saving.")}; recognition.start();
 }
 const total=rows.length; const distinct=new Set(rows.map(r=>r.transcript.trim().toLowerCase())).size;
 return <div className="min-h-screen bg-[#F7F4EE] text-[#17231E]"><header className="sticky top-0 z-10 border-b bg-white px-4 py-3"><div className="mx-auto max-w-6xl flex flex-wrap items-center justify-between gap-3"><div className="flex items-center gap-3"><Store className="text-emerald-800"/><div><h1 className="font-bold text-xl">Reqvia</h1><p className="text-xs text-gray-500">Voice-first retail demand capture</p></div></div><span className="text-xs rounded-full border px-3 py-1">{online?"API connected":"Connection unavailable"}</span></div><nav className="mx-auto max-w-6xl flex gap-2 pt-3">{(["requests","schema","readiness"] as const).map(t=><button key={t} onClick={()=>setTab(t)} className={"rounded-xl px-3 py-2 text-sm "+(tab===t?"bg-emerald-900 text-white":"bg-gray-100")}>{t==="requests"?"Live Requests":t==="schema"?"Database & RLS":"Readiness"}</button>)}</nav></header>
 <main className="mx-auto max-w-6xl p-4 sm:p-6 space-y-5">{tab==="requests"?<>
 <div className="grid sm:grid-cols-3 gap-3"><div className="rounded-2xl bg-white border p-4"><p className="text-xs text-gray-500">Saved requests</p><strong className="text-3xl">{total}</strong></div><div className="rounded-2xl bg-white border p-4"><p className="text-xs text-gray-500">Unique transcript labels</p><strong className="text-3xl">{distinct}</strong></div><div className="rounded-2xl bg-white border p-4"><p className="text-xs text-gray-500">Storage</p><strong className="text-lg">Authenticated store</strong></div></div>
 <section className="rounded-2xl border bg-white p-5 space-y-3"><h2 className="font-bold text-lg">Capture customer demand</h2><p className="text-sm text-gray-500">Use browser speech recognition or type a transcript. Check the text before saving.</p><button onClick={startSpeech} disabled={listening} className="rounded-xl bg-emerald-900 text-white px-4 py-2"><Mic className="inline mr-2 h-4 w-4"/>{listening?"Listening…":"Start speech recognition"}</button><textarea value={text} onChange={e=>setText(e.target.value)} rows={3} placeholder="Example: Bhaiya, Amul milk 1 litre chahiye" className="w-full rounded-xl border p-3"/><div className="flex flex-wrap items-center gap-3"><label className="text-sm">Quantity <input type="number" min="1" max="10000" value={qty} onChange={e=>setQty(Math.max(1,Number(e.target.value)||1))} className="ml-2 w-24 border rounded-lg p-2"/></label><button disabled={busy||text.trim().length<2} onClick={save} className="rounded-xl bg-emerald-900 text-white px-4 py-2 disabled:opacity-50"><Save className="inline h-4 w-4 mr-2"/>{busy?"Saving…":"Review & save"}</button><button onClick={refresh} className="rounded-xl border px-3 py-2"><RefreshCw className="inline h-4 w-4 mr-1"/>Refresh</button></div>{error&&<p className="text-sm text-red-700">{error}</p>}{note&&<p className="text-sm text-emerald-800">{note}</p>}</section>
 <section className="rounded-2xl border bg-white p-5"><div className="flex items-center justify-between"><h2 className="font-bold">Store request history</h2><span className="text-xs text-gray-500">Newest first</span></div>{rows.length===0?<p className="text-sm text-gray-500 py-6">No saved requests yet. Capture a transcript above to start.</p>:<div className="mt-3 space-y-2">{rows.map(r=><article key={r.id} className="border rounded-xl p-3"><div className="flex justify-between gap-3"><p className="font-medium">{r.transcript}</p><span className="text-sm font-semibold">×{r.quantity}</span></div><p className="text-xs text-gray-500 mt-1">{r.source} · {new Date(r.created_at).toLocaleString()}</p></article>)}</div>}</section>
 </>:tab==="schema"?<SchemaExplorer/>:<ReadinessPanel apiBaseUrl={API} health={health} backendOnline={online} onRefreshHealth={ping}/>}</main></div>;
}
export default function App(){return <AuthGate><Workspace/></AuthGate>}
