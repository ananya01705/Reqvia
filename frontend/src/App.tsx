import { useCallback, useEffect, useRef, useState } from "react";
import { BarChart3, Mic, RefreshCw, Save, Store, Square, TrendingUp, AlertCircle } from "lucide-react";
import { AuthGate } from "./components/AuthGate";
import { ReadinessPanel } from "./components/ReadinessPanel";
import { SchemaExplorer } from "./components/SchemaExplorer";
import { supabase } from "./lib/supabase";
import type { HealthResponse } from "./types/reqvia";

const API = import.meta.env.VITE_API_BASE_URL || "";
type RequestRow = { id:string; transcript:string; quantity:number; customer_count:number; source:string; created_at:string; needs_review?:boolean; extracted_payload?:{canonical_name?:string}; corrected_transcript?:string };
type Insight = { id:string; product_name:string; category:string; request_count:number; customer_count_total:number; quantity_total:number; recent_7d:number; previous_7d:number; trend:"rising"|"steady"|"declining"; unmet_demand_score:number; urgency:"high"|"medium"|"low"; needs_review_count:number; recommendation:string };
type Demand = { source:"live_store_requests"|"no_data"; store_name:string; total_requests:number; unique_products:number; groups:Insight[]; message:string };
type Provider = {id:string;name:string;status:string;configured:boolean;cost_model:string;languages:string[];notes:string};
function Workspace(){
 const [tab,setTab]=useState<"capture"|"insights"|"schema"|"readiness">("capture");
 const [health,setHealth]=useState<HealthResponse|null>(null);
 const [online,setOnline]=useState(false);
 const [text,setText]=useState("");
 const [qty,setQty]=useState(1);
 const [rows,setRows]=useState<RequestRow[]>([]);
 const [demand,setDemand]=useState<Demand|null>(null);
 const [providers,setProviders]=useState<Provider[]>([]);
 const [provider,setProvider]=useState("browser");
 const [language,setLanguage]=useState("auto");
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState("");
 const [note,setNote]=useState("");
 const [question,setQuestion]=useState("");
 const [assistantAnswer,setAssistantAnswer]=useState("");
 const [assistantBusy,setAssistantBusy]=useState(false);
 const [transcriptionProvider,setTranscriptionProvider]=useState<"manual"|"browser"|"sarvam"|"groq">("manual");
 const [detectedLanguage,setDetectedLanguage]=useState("unknown");
 const [speechConfidence,setSpeechConfidence]=useState<number|null>(null);
 const [recording,setRecording]=useState(false);
 const mediaRef=useRef<MediaRecorder|null>(null);
 const speechRecognitionRef=useRef<any>(null);
 const recordingTimerRef=useRef<number|null>(null);
 const chunksRef=useRef<Blob[]>([]);
 const token=useCallback(async()=>{const {data}=await supabase.auth.getSession();if(!data.session)throw new Error("Please sign in again.");return data.session.access_token;},[]);
 const refresh=useCallback(async()=>{
  try{const t=await token();const r=await fetch(API+"/api/requests?limit=100",{headers:{Authorization:"Bearer "+t}});if(!r.ok)throw new Error("Request history unavailable.");setRows(await r.json());setOnline(true);}
  catch(e){setError(e instanceof Error?e.message:"Unable to load requests.");setOnline(false);}
 },[token]);
 const loadDemand=useCallback(async()=>{
  try{const t=await token();const r=await fetch(API+"/api/demand/intelligence",{headers:{Authorization:"Bearer "+t}});if(!r.ok)throw new Error("Demand analytics unavailable.");setDemand(await r.json());}
  catch(e){setError(e instanceof Error?e.message:"Unable to load demand insights.");}
 },[token]);
 const ping=useCallback(async()=>{try{const r=await fetch(API+"/api/health");if(r.ok){setHealth(await r.json());setOnline(true)}else setOnline(false)}catch{setOnline(false)}},[]);
 useEffect(()=>{refresh();loadDemand();ping();fetch(API+"/api/speech/providers").then(r=>r.ok?r.json():[]).then((items)=>setProviders(items.filter((item:Provider)=>item.id!=="manual"))).catch(()=>{});},[refresh,loadDemand,ping]);
 async function save(){
  if(text.trim().length<2)return;
  setBusy(true);setError("");setNote("");
  try{const t=await token();const r=await fetch(API+"/api/requests/process-transcript",{method:"POST",headers:{Authorization:"Bearer "+t,"Content-Type":"application/json"},body:JSON.stringify({transcript:text.trim(),quantity:qty,source:transcriptionProvider==="manual"?"manual":"voice",stt_provider:transcriptionProvider,detected_language:detectedLanguage,stt_confidence:speechConfidence})});
   const body=await r.json().catch(()=>({}));if(!r.ok)throw new Error(body.detail||"Save failed.");
   setNote("Saved: "+body.extracted_product+" · extraction confidence "+Math.round(body.extraction_confidence*100)+"%"+(body.needs_review?" · review recommended":""));setText("");setQty(1);setTranscriptionProvider("manual");setDetectedLanguage("unknown");setSpeechConfidence(null);await refresh();await loadDemand();
  }catch(e){setError(e instanceof Error?e.message:"Save failed.");}finally{setBusy(false);}
 }
 async function startRecording(){
  setError("");setNote("");
  if(provider==="browser"){
   const w=window as any;const Recognition=w.SpeechRecognition||w.webkitSpeechRecognition;
   if(!Recognition){setError("Browser speech recognition is unavailable here. Select Sarvam/Groq or type the request.");return;}
   const recognition=new Recognition();speechRecognitionRef.current=recognition;
   recognition.lang=language==="hi"?"hi-IN":language==="kn"?"kn-IN":"en-IN";
   recognition.interimResults=false;recognition.continuous=false;
   recognition.onresult=(event:any)=>{const transcript=event.results?.[0]?.[0]?.transcript||"";setText(transcript);setTranscriptionProvider("browser");setDetectedLanguage(language);setSpeechConfidence(null);setNote("Browser transcript captured. Review it before saving.");};
   recognition.onerror=(event:any)=>setError("Browser speech recognition: "+event.error);
   recognition.onend=()=>setRecording(false);
   recognition.start();setRecording(true);return;
  }
  if(!navigator.mediaDevices?.getUserMedia||typeof MediaRecorder === "undefined"){setError("Audio recording is unavailable in this browser. You can type the request instead.");return;}
  try{const stream=await navigator.mediaDevices.getUserMedia({audio:true});const recorder=new MediaRecorder(stream);mediaRef.current=recorder;chunksRef.current=[];
   recorder.ondataavailable=e=>{if(e.data.size)chunksRef.current.push(e.data);};
   recorder.onerror=()=>{setError("Recording failed. Please try again or enter text manually.");setRecording(false);stream.getTracks().forEach(t=>t.stop());};
   recorder.onstop=async()=>{if(recordingTimerRef.current!==null)window.clearTimeout(recordingTimerRef.current);stream.getTracks().forEach(t=>t.stop());setRecording(false);const blob=new Blob(chunksRef.current,{type:recorder.mimeType||"audio/webm"});
    if(provider==="browser"){setNote("Audio recorded. Select Sarvam or Groq to transcribe it, or enter the transcript manually.");return;}
    setBusy(true);try{const t=await token();const fd=new FormData();fd.append("audio",blob,"reqvia-recording.webm");fd.append("provider",provider);fd.append("language_hint",language);
     const r=await fetch(API+"/api/speech/transcribe",{method:"POST",headers:{Authorization:"Bearer "+t},body:fd});const body=await r.json().catch(()=>({}));
     if(!r.ok)throw new Error(body.detail||"Transcription failed.");setText(body.transcript);setTranscriptionProvider(body.provider);setDetectedLanguage(body.detected_language);setSpeechConfidence(body.confidence);setNote("Transcribed with "+body.provider+" · "+body.detected_language+". Review the transcript before saving.");
    }catch(e){setError(e instanceof Error?e.message:"Transcription failed.");}finally{setBusy(false);}
   };recorder.start();setRecording(true);recordingTimerRef.current=window.setTimeout(()=>{if(recorder.state==="recording")recorder.stop();},25000);
  }catch{setError("Microphone permission was not granted or no microphone is available.");}
 }
 function stopRecording(){if(mediaRef.current?.state==="recording")mediaRef.current.stop();speechRecognitionRef.current?.stop();}
 async function askReqvia(){
  if(question.trim().length<3)return;setAssistantBusy(true);setAssistantAnswer("");setError("");
  try{const t=await token();const r=await fetch(API+"/api/assistant/query",{method:"POST",headers:{Authorization:"Bearer "+t,"Content-Type":"application/json"},body:JSON.stringify({question:question.trim()})});const body=await r.json().catch(()=>({}));if(!r.ok)throw new Error(body.detail||"Assistant query failed.");setAssistantAnswer(body.answer);}
  catch(e){setError(e instanceof Error?e.message:"Assistant query failed.");}finally{setAssistantBusy(false);}
 }
 async function correct(row:RequestRow){
  const revised=window.prompt("Review or correct this transcript:",row.corrected_transcript||row.transcript);if(revised===null||revised.trim().length<2)return;
  try{const t=await token();const fd=new FormData();fd.append("corrected_transcript",revised.trim());const r=await fetch(API+"/api/requests/"+row.id+"/correct",{method:"PATCH",headers:{Authorization:"Bearer "+t},body:fd});const body=await r.json().catch(()=>({}));if(!r.ok)throw new Error(body.detail||"Correction failed.");setNote("Transcript correction saved.");await refresh();await loadDemand();}
  catch(e){setError(e instanceof Error?e.message:"Correction failed.");}
 }
 const total=rows.length;const distinct=demand?.unique_products??0;
 return <div className="min-h-screen bg-[#F7F4EE] text-[#17231E]"><header className="sticky top-0 z-10 border-b bg-white px-4 py-3"><div className="mx-auto max-w-6xl flex flex-wrap items-center justify-between gap-3"><div className="flex items-center gap-3"><Store className="text-emerald-800"/><div><h1 className="font-bold text-xl">Reqvia</h1><p className="text-xs text-gray-500">Multilingual retail demand intelligence</p></div></div><span className="text-xs rounded-full border px-3 py-1">{online?"API connected":"Connection unavailable"}</span></div><nav className="mx-auto max-w-6xl flex flex-wrap gap-2 pt-3">{(["capture","insights","schema","readiness"] as const).map(t=><button key={t} onClick={()=>setTab(t)} className={"rounded-xl px-3 py-2 text-sm "+(tab===t?"bg-emerald-900 text-white":"bg-gray-100")}>{t==="capture"?"Capture & History":t==="insights"?"Demand Intelligence":t==="schema"?"Database & RLS":"System Readiness"}</button>)}</nav></header>
 <main className="mx-auto max-w-6xl p-4 sm:p-6 space-y-5">{tab==="capture"?<>
 <div className="grid sm:grid-cols-3 gap-3"><div className="rounded-2xl bg-white border p-4"><p className="text-xs text-gray-500">Real saved requests</p><strong className="text-3xl">{total}</strong></div><div className="rounded-2xl bg-white border p-4"><p className="text-xs text-gray-500">Detected product groups</p><strong className="text-3xl">{distinct}</strong></div><div className="rounded-2xl bg-white border p-4"><p className="text-xs text-gray-500">Review queue</p><strong className="text-3xl">{rows.filter(r=>r.needs_review).length}</strong></div></div>
 <section className="rounded-2xl border bg-white p-5 space-y-3"><h2 className="font-bold text-lg">Capture a customer request</h2><p className="text-sm text-gray-500">Record a short request or type it manually. Always review speech output before saving.</p>
 <div className="grid sm:grid-cols-2 gap-3"><label className="text-sm">Speech provider<select value={provider} onChange={e=>setProvider(e.target.value)} className="mt-1 w-full rounded-xl border p-2">{providers.map(p=><option key={p.id} value={p.id}>{p.name}{p.configured?" · configured":p.id==="browser"?" · fallback":" · API key needed"}</option>)}</select></label><label className="text-sm">Language hint<select value={language} onChange={e=>setLanguage(e.target.value)} className="mt-1 w-full rounded-xl border p-2"><option value="auto">Auto detect</option><option value="en">English</option><option value="hi">Hindi</option><option value="kn">Kannada</option></select></label></div>
 <div className="flex flex-wrap gap-2"><button onClick={recording?stopRecording:startRecording} disabled={busy} className="rounded-xl bg-emerald-900 text-white px-4 py-2 disabled:opacity-50">{recording?<><Square className="inline mr-2 h-4 w-4"/>Stop recording</>:<><Mic className="inline mr-2 h-4 w-4"/>Record audio</>}</button><span className="text-xs self-center text-gray-500">{recording?"Recording on this device…":provider==="browser"?"Uses the browser speech recognition engine where supported.":"Audio is sent to the selected provider through Reqvia's backend (maximum 25 seconds)."}</span></div>
 <textarea value={text} onChange={e=>{setText(e.target.value);setTranscriptionProvider("manual");setDetectedLanguage("unknown");setSpeechConfidence(null);}} rows={3} placeholder="Example: Bhaiya, Amul milk 1 litre chahiye" className="w-full rounded-xl border p-3"/><div className="flex flex-wrap items-center gap-3"><label className="text-sm">Quantity <input type="number" min="1" max="10000" value={qty} onChange={e=>setQty(Math.max(1,Number(e.target.value)||1))} className="ml-2 w-24 border rounded-lg p-2"/></label><button disabled={busy||recording||text.trim().length<2} onClick={save} className="rounded-xl bg-emerald-900 text-white px-4 py-2 disabled:opacity-50"><Save className="inline h-4 w-4 mr-2"/>{busy?"Working…":"Review & save"}</button><button onClick={()=>{refresh();loadDemand()}} className="rounded-xl border px-3 py-2"><RefreshCw className="inline h-4 w-4 mr-1"/>Refresh</button></div>{error&&<p className="text-sm text-red-700">{error}</p>}{note&&<p className="text-sm text-emerald-800">{note}</p>}</section>
 <section className="rounded-2xl border bg-white p-5"><div className="flex items-center justify-between"><h2 className="font-bold">Store request history</h2><span className="text-xs text-gray-500">Newest first · {total} records</span></div>{rows.length===0?<p className="text-sm text-gray-500 py-6">No saved requests yet. Capture a request to start building real demand insights.</p>:<div className="mt-3 space-y-2">{rows.map(r=><article key={r.id} className="border rounded-xl p-3"><div className="flex justify-between gap-3"><p className="font-medium">{r.corrected_transcript||r.transcript}</p><span className="text-sm font-semibold">{r.customer_count} customers · ×{r.quantity} units</span></div><div className="flex justify-between items-center gap-2 mt-2"><p className="text-xs text-gray-500">{r.source} · {new Date(r.created_at).toLocaleString()} {r.needs_review?"· Needs review":""}</p><button onClick={()=>correct(r)} className="text-xs underline">Correct transcript</button></div></article>)}</div>}</section>
 </>:tab==="insights"?<><div className="grid sm:grid-cols-3 gap-3"><div className="rounded-2xl bg-white border p-4"><p className="text-xs text-gray-500">Requests analyzed</p><strong className="text-3xl">{demand?.total_requests??0}</strong></div><div className="rounded-2xl bg-white border p-4"><p className="text-xs text-gray-500">Unique product groups</p><strong className="text-3xl">{demand?.unique_products??0}</strong></div><div className="rounded-2xl bg-white border p-4"><p className="text-xs text-gray-500">Source</p><strong className="text-lg">{demand?.source==="live_store_requests"?"Live store data":"No data yet"}</strong></div></div><section className="rounded-2xl border bg-white p-5"><div className="flex items-center justify-between gap-2"><h2 className="font-bold text-lg">Unmet demand ranking</h2><button onClick={loadDemand} className="rounded-lg border px-3 py-2 text-sm"><RefreshCw className="inline h-4 w-4 mr-1"/>Refresh</button></div><p className="text-sm text-gray-500 mt-1">{demand?.message||"Loading store insights…"}</p>{!demand?.groups.length?<div className="py-10 text-center text-sm text-gray-500"><BarChart3 className="mx-auto mb-2"/>Capture real customer requests to populate this dashboard. Demo numbers are not substituted for store data.</div>:<div className="mt-4 space-y-3">{demand.groups.map(g=><article key={g.id} className="rounded-xl border p-4"><div className="flex flex-wrap justify-between gap-2"><div><h3 className="font-semibold">{g.product_name}</h3><p className="text-xs text-gray-500">{g.category} · {g.customer_count_total} customers · {g.request_count} requests · quantity {g.quantity_total}</p></div><div className="text-right"><span className={"rounded-full px-2 py-1 text-xs "+(g.urgency==="high"?"bg-rose-100 text-rose-800":g.urgency==="medium"?"bg-amber-100 text-amber-800":"bg-gray-100")}>{g.urgency} priority</span><p className="text-xs mt-2">Score {g.unmet_demand_score}/100</p></div></div><div className="grid grid-cols-3 gap-2 mt-3 text-xs"><p>Last 7 days: <b>{g.recent_7d}</b></p><p>Previous: <b>{g.previous_7d}</b></p><p>Trend: <b className="inline-flex items-center gap-1">{g.trend==="rising"?<TrendingUp size={13}/>:null}{g.trend}</b></p></div><p className="text-sm mt-3">{g.recommendation}</p>{g.needs_review_count>0&&<p className="text-xs text-amber-700 mt-1"><AlertCircle className="inline h-3 w-3 mr-1"/>{g.needs_review_count} request(s) need review</p>}</article>)}</div>}</section><section className="rounded-2xl border bg-white p-5 space-y-3"><div><h2 className="font-bold text-lg">Ask Reqvia</h2><p className="text-sm text-gray-500">Answers are grounded in this store's saved requests, not generated demo statistics.</p></div><div className="flex flex-wrap gap-2"><input value={question} onChange={e=>setQuestion(e.target.value)} onKeyDown={e=>{if(e.key==="Enter")askReqvia();}} placeholder="Which products have rising demand?" className="min-w-0 flex-1 rounded-xl border p-3"/><button disabled={assistantBusy||question.trim().length<3} onClick={askReqvia} className="rounded-xl bg-emerald-900 px-4 py-2 text-white disabled:opacity-50">{assistantBusy?"Thinking…":"Ask"}</button></div>{assistantAnswer&&<p className="rounded-xl bg-[#F7F4EE] p-4 text-sm">{assistantAnswer}</p>}</section></>:tab==="schema"?<SchemaExplorer/>:<ReadinessPanel apiBaseUrl={API} health={health} backendOnline={online} onRefreshHealth={ping}/>}</main></div>;
}
export default function App(){return <AuthGate><Workspace/></AuthGate>}
