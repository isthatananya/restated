"use client"
import {useEffect,useState} from "react"
import {ArrowRight} from "lucide-react"
import {Company,fmt,at} from "./data"

type Pair={question:string;rag:string;graph:string;versions:Record<string,number>;sources:{date:string;form:string;url:string}[]}

export default function Ask({c,day}:{c:Company;day:number}){
 const [demos,set]=useState<Pair[]>([]),[question,edit]=useState(""),[pair,answer]=useState<Pair>(),[message,show]=useState("")
 const [busy,wait]=useState(false)
 useEffect(()=>{if(c.meta.ticker==="JNJ")fetch("/data/demos.json").then(r=>r.json()).then(set).catch(()=>set([]))},[c.meta.ticker])
 async function submit(q:string){
  edit(q);show("")
  const saved=demos.find(d=>d.question===q)
  answer(saved)
  if(saved)return
  if(process.env.NEXT_PUBLIC_API_URL){
   wait(true)
   try{
    const r=await fetch(process.env.NEXT_PUBLIC_API_URL+"/compare",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({ticker:c.meta.ticker,question:q,known_at:c.filings[day].date}),signal:AbortSignal.timeout(20000)})
    if(r.ok){const data=await r.json();if(data.rag&&data.graph){answer(data);return}}
   }catch{}finally{wait(false)}
  }
  const text=q.toLowerCase().replace(/sales/g,"revenue")
  const found=c.lines.filter(l=>c.tags[l[0]].core&&text.includes(c.tags[l[0]].label.toLowerCase())&&at(l,day).now)
  .sort((a,b)=>c.tags[b[0]].label.length-c.tags[a[0]].label.length||b[3].localeCompare(a[3]))
  const match=found[0]
  if(!match||/\d{4}/.test(q)){show("Live comparison unavailable. Try a saved question or enter a line name without a year for the latest known value.");return}
  const v=at(match,day).now!
  show("Local lookup · "+c.tags[match[0]].label+" · "+(match[2]?match[2]+" to ":"")+match[3]+" · "+fmt(v[1],match[1])+" · "+c.filings[v[0]].form+" filed "+c.filings[v[0]].date)
 }
 return <section className="ask"><small>Ask / {c.meta.ticker}</small><h2>Compare the evidence.</h2>
 <form onSubmit={e=>{e.preventDefault();submit(question)}}><input aria-label="Ask a filing question" placeholder="Ask about a figure or type a line name" value={question} onChange={e=>edit(e.target.value)} required maxLength={350}/><button disabled={busy}>{busy?"Reading…":"Ask"} <ArrowRight size={16}/></button></form>
 {demos.length>0&&<><p>Saved comparisons · FY2022 · Two annual filings</p><div className="chips">{demos.map(d=><button key={d.question} onClick={()=>submit(d.question)}>{d.question.split("FY2022 ")[1].split(",")[0]}</button>)}</div></>}
 {message&&<p role="status">{message}</p>}
 {pair&&<><div className="pair"><div><small>Vector RAG / unverified output</small><p>{pair.rag}</p></div><div><small>Restated / graph context</small><p>{pair.graph}</p>{Object.entries(pair.versions||{}).map(([date,v])=><div key={date}>{date} · {fmt(v,"USD")}</div>)}</div></div>
 <p>Sources {pair.sources?.map(s=><a className="ml-3" key={s.url} href={s.url} target="_blank" rel="noreferrer">{s.form} {s.date} ↗</a>)}</p>
 <p>Both answers use GPT-4o-mini and the same eight TF-IDF passages. Restated also sees graph versions. This demo uses a separate index from FinanceBench.</p></>}
 </section>
}
