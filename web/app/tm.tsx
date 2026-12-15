"use client"
import {useState} from "react"

type Row={label:string;versions:[string,number][]}
const fmt=(v:number)=>"$"+(v/1e9).toFixed(3)+"B"

export function TimeMachine({rows,dates}:{rows:Row[];dates:string[]}){
 const [i,set]=useState(0)
 const at=dates[i]
 const value=(r:Row)=>{const k=r.versions.filter(([d])=>d<=at);return k.length?k[k.length-1]:null}
 return <div className="tm">
  <div className="tmhead"><small>Johnson &amp; Johnson · FY2022 income statement · as known on</small><b>{at}</b></div>
  <input type="range" min={0} max={dates.length-1} value={i} onChange={e=>set(Number(e.target.value))} aria-label="Date the figures were known"/>
  <div className="tmaxis"><span>{dates[0]}</span><span>{dates[dates.length-1]}</span></div>
  <table><tbody>{rows.map(r=>{const v=value(r),changed=!!v&&v[0]!==r.versions[0][0]
   return <tr key={r.label} className={changed?"changed":""}><td>{r.label}</td><td>{v?fmt(v[1]):"..."}</td><td>{changed?"was "+fmt(r.versions[0][1]):"first reported "+r.versions[0][0]}</td></tr>})}</tbody></table>
 </div>
}
