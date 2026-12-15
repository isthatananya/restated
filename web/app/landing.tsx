import Link from "next/link"
import {ArrowRight, ArrowDownRight} from "lucide-react"
import {SearchBox} from "./search"
import index from "../public/data/index.json"

export default function Landing(){return <>
<div className="lead"><div className="hero">
 <div className="eyebrow"><i/> SEC filings · {index.length} companies</div>
 <h1>What did they report <span>the first time?</span></h1>
 <p>Find the number in the original filing. See when it changed, by how much, and what the company said about it.</p>
 <SearchBox/>
 <div className="quick">{["JNJ","AAPL","AMZN","MSFT"].filter(t=>index.some(m=>m.ticker===t)).map(t=><Link href={"/c/"+t} key={t}>{t}</Link>)}<Link href="/radar">All companies →</Link></div>
</div>
<div className="case"><div className="flex justify-between"><small>JNJ / FY2022</small><span>Sales · USD</span></div>
 <h3>Johnson &amp; Johnson</h3>
 <div className="casevalue">$94.9B <ArrowDownRight size={28}/> <b>$80.0B</b></div>
 <svg viewBox="0 0 490 125" role="img" aria-label="Sales dropped by 14.953 billion dollars between annual filings">
 {Array.from({length:6},(_,i)=><path key={i} d={"M0 "+(10+i*21)+"h490"} stroke="#343539" strokeDasharray="3 5"/>)}
 <path d="M8 19H225l45 87H482" stroke="#ff6159" strokeWidth="2.5" fill="none"/>
 <circle cx="8" cy="19" r="5" fill="#fff"/><circle cx="482" cy="106" r="5" fill="#ff6159"/>
 <text x="335" y="74" fill="#ff766e" fontSize="16">−$14.953B</text></svg>
 <div className="flex justify-between"><span>16 FEB 2023</span><span>16 FEB 2024</span></div><div className="why"><small>Discontinued operations</small><p>After the Kenvue separation, J&amp;J recast FY2022 sales to exclude its Consumer Health business.</p>
 <Link href="/c/JNJ">Open the revision <ArrowRight size={16}/></Link>
 <Link href="/c/JNJ?demo=sales">Move through time <ArrowRight size={16}/></Link>
 <a download href="/cards/JNJ.png">Download card</a></div></div>
</div>
<div className="numbers">
 {[[String(index.reduce((n,m)=>n+m.events,0)),"Core revision events"],["16.7 pp","Strict accuracy gain"],["13 / 16","Original figures correct"]].map(([n,label])=><div key={label}><strong>{n}</strong><sub>{label}</sub></div>)}
</div>

<section className="chapter"><div><small>02 / FinanceBench</small><h2>Which answer holds up?</h2><p>150 public questions. The same answer model and retrieved passages. Adding dated graph facts yielded 25 more correct answers under strict instructions.</p>
<Link href="/proof">Read the evaluation <ArrowRight size={17}/></Link></div>
<div className="bars"><span>CORRECT / 150 · STRICT</span>{[["Vector RAG",48],["Restated",73]].map(([name,n])=><div key={name}><div className="flex justify-between">{name} <b>{n}</b></div><div className="ascii"><b style={{width:(Number(n)/150*100)+"%"}}/></div></div>)}<span>95% CI for gain · 10.0 to 23.3 pp</span></div></section>
<section className="engine"><small>03 / Method</small><h2>Built on HydraDB and SelfGraph</h2>
<div>{[["SEC filings","Match the concept, unit and exact period."],["SelfGraph","Keep each version and its filing date."],["Time machine","Read the value known on the selected date."]].map(([name,line])=><div key={name}><b>{name}</b><p>{line}</p></div>)}</div><Link href="/method">See how it works <ArrowRight size={17}/></Link></section></>}
