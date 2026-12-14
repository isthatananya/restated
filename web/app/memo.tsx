"use client"
import {useEffect,useState} from "react"
import {Company,fmt} from "./data"

type Source={value:number;date:string;form:string;accn:string;url:string}
type Report={accn:string;uncited:number;facts:{label:string;concept:string;start:string|null;end:string;review:string;before:Source;after:Source}[]}

function Cite({v}:{v:Source}){
 return <a href={v.url} target="_blank" rel="noreferrer" title={v.accn}>{fmt(v.value,"USD")} [{v.form} · {v.date}] ↗</a>
}

export default function Memo({c}:{c:Company}){
 const [memo,set]=useState<Report>(),[failed,fail]=useState(false)
 useEffect(()=>{fetch("/memos/"+c.meta.ticker+".json").then(r=>r.json()).then(set).catch(()=>fail(true))},[c.meta.ticker])
 if(failed||memo?.uncited)return <p>No verified memo is available.</p>
 if(!memo)return <p>Checking the record…</p>
 const event=c.events.find(e=>c.filings[e.filing].accn===memo.accn)
 const reason=event?.cause
 return <article className="memo"><small>Forensic memo / {c.meta.ticker}</small>
 <h2>What changed in the largest filing event?</h2>
 <p>The largest core movement concerned {memo.facts[0].label.toLowerCase()}. Each linked amount was checked against its filing date and accession in the graph.</p>
 {memo.facts.map(f=><section key={f.concept+f.end+f.start}><h3>{f.label}</h3>
 <p>For {f.start?f.start+" to ":"the balance on "}{f.end}, the company {f.after.value>f.before.value?"raised":"lowered"} the reported figure from <Cite v={f.before}/> to <Cite v={f.after}/>.</p>
 {f.review&&<p>Check the source tables before interpreting the change. Review flag: {f.review}.</p>}</section>)}
 <h3>Filing context</h3>{reason?.quote?<blockquote>{reason.quote}<p><a href={reason.url} target="_blank" rel="noreferrer">Read the primary document ↗</a></p></blockquote>:<p>No clear supporting explanation is available for this filing.</p>}
 <p>Check whether the earlier and later numbers cover the same business activities. The event label cannot establish the cause of every line or imply wrongdoing.</p>
 <small>{memo.facts.length*2} figures cited · {memo.uncited} uncited</small></article>
}
