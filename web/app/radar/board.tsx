"use client"
import {useState} from "react"
import index from "../../public/data/index.json"
import Link from "next/link"
import {money} from "../data"
import {SearchBox} from "../search"
export default function Board(){
 const [sector,pick]=useState("All sectors"),[sort,order]=useState("Most events")
 const rows=index.filter(m=>sector==="All sectors"||m.sector===sector).sort((a,b)=>sort==="Biggest change"?b.biggest-a.biggest:sort==="Most core figures"?b.core-a.core:b.events-a.events)
 return <><small>01 / Market radar</small><h1>Revision events</h1><p>Explore {index.length} companies. Counts cover all available filing dates. The largest move is the absolute change in a core USD figure.</p>
 <SearchBox/><div className="controls my-8"><select aria-label="Sector" onChange={e=>pick(e.target.value)}>{["All sectors",...Array.from(new Set(index.map(m=>m.sector))).sort()].map(x=><option key={x}>{x}</option>)}</select>
 <select aria-label="Sort" onChange={e=>order(e.target.value)}>{["Most events","Biggest change","Most core figures"].map(x=><option key={x}>{x}</option>)}</select></div>
 <div className="board"><small>Ticker</small><small>Company</small><small>Events</small><small>Core / all</small><small>Largest</small></div>
 {rows.map(m=><Link key={m.ticker} href={"/c/"+m.ticker} className="board"><b>{m.ticker}</b><span>{m.name}<sub>{m.sector}</sub></span><span>{m.events}</span><span>{m.core} / {m.all}</span><strong>{m.biggest?money(m.biggest):"N/A"}</strong></Link>)}</>
}
