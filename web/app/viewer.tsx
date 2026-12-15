"use client"
import {useEffect,useState} from "react"
import Memo from "./memo"
import Ask from "./ask"
import Link from "next/link"
import {ArrowUpRight,ChevronDown,ArrowDownWideNarrow,Clock3} from "lucide-react"
import index from "../public/data/index.json"
import {apiUrl,Company,revisions,at,fmt,money,period} from "./data"

export default function Viewer({ticker}:{ticker:string}){
 const [company,set]=useState<Company>(),[error,fail]=useState(false)
 useEffect(()=>{const ctrl=new AbortController()
 const local=index.some(m=>m.ticker===ticker)
 if(!local&&(!apiUrl||!/^[A-Z][A-Z0-9.-]{0,9}$/.test(ticker))){fail(true);return}
 const url=local?"/data/"+ticker+".json":apiUrl+"/ticker/"+ticker
 fetch(url,{signal:AbortSignal.any([ctrl.signal,AbortSignal.timeout(65000)])}).then(r=>{
  if(!r.ok)throw Error()
  return r.json()
 }).then(set).catch(()=>{if(!ctrl.signal.aborted)fail(true)})
 return ()=>ctrl.abort()},[ticker])
 if(error)return <><h2>Company unavailable</h2><Link href="/radar">Browse the radar →</Link></>
 return company?<RecordView c={company}/>:<p>Loading {ticker} filings…</p>
}
function RecordView({c}:{c:Company}){
 const m=c.meta
 const [tab,setTab]=useState("Revision events"),[all,setAll]=useState(false),[big,setBig]=useState(true)
 const core=c.lines.map((l,i)=>i).filter(i=>c.tags[c.lines[i][0]].core)
 const first=c.focus??[core[0],c.filings.length-1]
 const [line,setLine]=useState(first[0]),[day,setDay]=useState(first[1])
 const [filter,choose]=useState("")
 const available=revisions(c,all)
 const causes=Array.from(new Set(available.map(e=>e.cause?.label||"Pending")))
 useEffect(()=>{
  if(new URLSearchParams(window.location.search).get("demo")==="sales"&&m.ticker==="JNJ"){
   const i=c.lines.findIndex(l=>c.tags[l[0]].label==="Revenue"&&l[2]==="2022-01-03"&&l[3]==="2023-01-01")
   if(i>=0){setLine(i);setDay(c.lines[i][4][0][0]);setTab("Time machine")}
  }
 },[c,m.ticker])
 const list=available.filter(e=>!filter||(e.cause?.label||"Pending")===filter)
 const describe=(s:string)=>s.replaceAll("_"," ").replace("discontinued ops","discontinued operations")

 const rank=(label?:string)=>!label||label==="other/unclear"?1:0
 list.sort((a,b)=>rank(a.cause?.label)-rank(b.cause?.label)||
   (big?Math.abs(b.peak?.delta||0)-Math.abs(a.peak?.delta||0):b.filing-a.filing))
 function jump(i:number,d:number){setLine(i);setDay(d);setTab("Time machine")}
 function pitCsv(){
  const at=c.filings[day].date,q=(x:unknown)=>{const t=String(x??"");return /[",\n]/.test(t)?'"'+t.replaceAll('"','""')+'"':t}
  const rows:(string|number|null)[][]=[["ticker","concept","label","statement","unit","period_start","period_end","value","form","filed","accession","originally_reported","original_accession"]]
  for(const [tag,unit,start,end,versions] of c.lines){
   const info=c.tags[tag]
   const known=versions.filter(([i])=>c.filings[i].date<=at)
   if(!info.core||!known.length)continue
   const [i,v]=known[known.length-1],f=c.filings[i]
   rows.push([m.ticker,tag,info.label,info.group,unit,start??"",end,v,f.form,f.date,f.accn,known[0][1],c.filings[known[0][0]].accn])
  }
  const a=document.createElement("a")
  a.href=URL.createObjectURL(new Blob([rows.map(r=>r.map(q).join(",")).join("\n")+"\n"],{type:"text/csv"}))
  a.download=m.ticker+"_as_known_"+at+".csv";a.click()
 }
 return <><small><Link href="/radar">Radar</Link> / {m.ticker} / {m.sector}</small>
 {index.some(x=>x.ticker===m.ticker)&&<a download href={"/cards/"+m.ticker+".png"} className="block text-xs text-neutral-400 mt-2 sm:float-right">Download share card</a>}
 <button onClick={pitCsv} className="block text-xs text-neutral-400 mt-2 sm:float-right sm:mr-4" title="Every core figure as known on the selected filing date">Download CSV as known {c.filings[day].date}</button>
 <h1>{m.name}</h1><p className="summary"><b>{m.events} revision events</b> · {m.core} core figures changed</p>
 {m.ticker==="XOM"&&<p>Includes Exxon Mobil Corp and ExxonMobil Holdings. Revisions are calculated within each issuer separately.</p>}
 <div className="badges">{causes.map(key=><span key={key}>{available.filter(e=>(e.cause?.label||"Pending")===key).length} {describe(key)}</span>)}</div>
 <div className="tabs">{["Revision events","Time machine",...(index.some(v=>v.ticker===m.ticker)?["Memo"]:[])].map(t=><button key={t} aria-pressed={tab===t} onClick={()=>setTab(t)}>{t}</button>)}</div>
 {tab==="Revision events"?<>
 <div className="controls"><label><input type="checkbox" checked={all} onChange={()=>{setAll(!all);choose("")}}/> Show all revisions</label>
 <select aria-label="Filter by cause" value={filter} onChange={e=>choose(e.target.value)}><option value="">All causes</option>{causes.map(key=><option key={key} value={key}>{describe(key)} ({available.filter(e=>(e.cause?.label||"Pending")===key).length})</option>)}</select>
 <button onClick={()=>setBig(!big)} aria-pressed={big}><ArrowDownWideNarrow size={16}/> {big?"Largest first":"Newest first"}</button></div>
 <p>{all?"Includes notes, smaller changes and non-dollar units.":"Core figures only · More than 0.5% and $1M in either direction."} Classified filings appear first.</p>
 {!list.length&&<p>No matching filings. Try showing all revisions.</p>}
 {list.map(({source:s,rows,peak,percent,cause},index)=><details key={s.accn+big+filter+all} open={index===0}>
 <summary><span className="date">{s.date} <em>{s.form}</em></span><span className="eventLabel"><b>{rows.length} {rows.length===1?"figure":"figures"} revised</b>{cause&&<em className={cause.label}>{describe(cause.label)}</em>}<sub>{[...new Set(rows.map(r=>r.tag.group))].join(" · ")}</sub></span>
 <span className="right">{peak&&<><strong>{peak.delta>0?"+":""}{money(peak.delta)}</strong><sub>{peak.tag.label}</sub></>}</span><ChevronDown size={17}/></summary>
 <div className="inside">
 {m.ticker==="JNJ"&&s.date==="2024-02-16"&&cause?.label==="discontinued_ops"&&<h3>Kenvue separation / FY2022 sales recast</h3>}
 <a href={s.url} target="_blank" rel="noreferrer">View {s.form} on EDGAR <ArrowUpRight size={14}/></a>
 {percent&&<p>Largest percentage move · {percent.tag.label} {percent.pct!.toFixed(2)}%</p>}
 {cause?.quote?<blockquote>{cause.quote}<p><a href={cause.url} target="_blank" rel="noreferrer">Filing evidence</a> / {cause.confidence===null?cause.source:"Model confidence "+Math.round(cause.confidence*100)+"%"} / Event-level interpretation</p></blockquote>:<p>{cause?"No clear explanation found in the selected passages.":"No classification available."}</p>}
 <div className="scroll"><table><thead><tr><th>Figure</th><th>Period</th><th>Prior filing</th><th>Revised</th><th>Move</th></tr></thead><tbody>
 {rows.map(r=><tr key={r.i}><td>{r.tag.core?<button onClick={()=>jump(r.i,r.prev)}><Clock3 size={13}/>{r.tag.label}</button>:r.tag.label}<sub>{r.review}</sub></td>
 <td>{r.line[2]&&r.line[2]+" → "}{r.line[3]}</td><td><a href={c.filings[r.prev].url} target="_blank" rel="noreferrer">{fmt(r.before,r.line[1])} ↗</a><sub>{c.filings[r.prev].date}</sub></td>
 <td>{fmt(r.after,r.line[1])}</td><td>{r.pct===null?"N/A":r.pct.toFixed(2)+"%"}</td></tr>)}
 </tbody></table></div></div></details>)}</>:tab==="Memo"?<Memo c={c}/>:core.length?<Machine {...{c,core,line,day,jump,setDay}}/>:<p>No core statements available.</p>}
 <Ask c={c} day={day}/>
 </>
}

function Machine({c,core,line,day,jump,setDay}:{c:Company;core:number[];line:number;day:number;jump:(i:number,d:number)=>void;setDay:(d:number)=>void}){
 const {lines,filings,tags}=c
 const active=lines[line], periods=[...new Set(core.map(i=>period(lines[i])))].sort().reverse()
 const rows=core.filter(i=>lines[i][3]===active[3]&&(!lines[i][2]||lines[i][2]===active[2])).sort((i,j)=>tags[lines[i][0]].rank-tags[lines[j][0]].rank)
 const start=Math.min(...rows.map(i=>lines[i][4][0][0]))
 const f=filings[day]
 return <><div className="controls"><label>Period <select value={period(active)} onChange={e=>{
 const ids=core.filter(i=>period(lines[i])===e.target.value)
 jump(ids[0],Math.min(...ids.map(i=>lines[i][4][0][0])))}}>
 {periods.map(p=>{const [end,begin]=p.split("|");return <option key={p} value={p}>{begin?begin+" → ":"As of "}{end}</option>})}</select></label>
 <a href={f.url} target="_blank" rel="noreferrer">Known on {f.date} · {f.form} ↗</a></div>
 <div className="timeline">{filings.slice(start).map((v,i)=><button key={v.accn} aria-label={v.date+" "+v.form} title={v.date+" "+v.form} onClick={()=>setDay(i+start)} className={(v.form.startsWith("10-K")?"year ":"")+(i+start===day?"active":"")}/>)}</div>
 <input aria-label="Filing date" type="range" min={start} max={filings.length-1} value={day} onChange={e=>setDay(Number(e.target.value))}/>
 <div className="axis"><span>{filings[start].date}</span><span>{filings.at(-1)!.date}</span></div>
 <p>Red figures changed later. Focus or hover for the next reported value.</p>
 {["Income statement","Balance sheet","Cash flow"].map(group=>{
 const items=rows.filter(i=>tags[lines[i][0]].group===group&&at(lines[i],day).now)
 return !items.length?null:<section key={group}><h2>{group}</h2>{items.map(i=>{
 const l=lines[i],{now,later}=at(l,day),source=filings[now![0]]
 const tip=later?"Later changed to "+fmt(later[1],l[1])+" in "+filings[later[0]].form+" filed "+filings[later[0]].date:undefined
 return <div className="figure" key={i}><span title={l[0]}>{tags[l[0]].label}</span><b tabIndex={later?0:undefined} data-tip={tip} aria-label={tip}>{fmt(now![1],l[1])}</b><a href={source.url} target="_blank" rel="noreferrer">{source.date} ↗</a></div>})}</section>
 })}</>
}
