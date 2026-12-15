import Link from "next/link"
import {ArrowRight} from "lucide-react"
import {SearchBox} from "./search"
import {PixelField, Flip} from "./fx"
import {TimeMachine} from "./tm"
import index from "../public/data/index.json"
import jnj from "../public/data/JNJ.json"

const events=index.reduce((n,m)=>n+m.events,0)
const top=[...index].sort((a,b)=>b.events-a.events||b.core-a.core)

function fy2022(){
 const want=["Revenue","Cost of revenue","Gross profit","Selling and administration","Pretax income","Income tax expense","Net income"]
 const c=jnj as unknown as {filings:{date:string;form:string}[];tags:Record<string,{label:string;core:boolean}>;lines:[string,string,string|null,string,[number,number][]][]}
 const rows=want.flatMap(label=>c.lines.filter(([t,u,s,e])=>c.tags[t].label===label&&u==="USD"&&s==="2022-01-03"&&e==="2023-01-01").slice(0,1)
  .map(([,,,,v])=>({label,versions:v.map(([i,x])=>[c.filings[i].date,x] as [string,number])})))
 const dates=Array.from(new Set(c.filings.map(f=>f.date).filter(d=>d>="2023-02-16"&&d<="2024-04-30"))).sort()
 return {rows,dates}
}

export default function Landing(){
 const tm=fy2022()
 return <div className="home">
 <section className="hero2">
  <div className="mesh"/><PixelField/>
  <div className="balls" aria-hidden="true"><i className="b1"/><i className="b2"/><i className="b3"/></div>
  <div className="shade"/>
  <div className="herogrid">
   <div>
    <span className="labelpill"><i/>SEC filings · {index.length} companies · {events} revisions</span>
    <h1 className="h1">Every number<br/><em>has a past.</em></h1>
    <p className="sub">Companies quietly rewrite last year's figures. Restated shows what was reported first, what changed later and the filing that explains it.</p>
    <SearchBox/>
    <div className="chips">{["JNJ","AAPL","AMZN","MSFT","META"].filter(t=>index.some(m=>m.ticker===t)).map(t=><Link key={t} href={"/c/"+t}>{t}</Link>)}</div>
   </div>
   <div className="haze"><Flip a="$94.9B" b="$80.0B" da="16 Feb 2023" db="16 Feb 2024"/></div>
  </div>
  <div className="tape" aria-label="Largest revisions"><div>{[...top,...top].map((m,i)=><span key={i}><b>{m.ticker}</b> {m.events} revision events <em>{m.core} core figures</em></span>)}</div></div>
 </section>

 <section className="sec reveal" id="case">
  <small className="label">01 / The case</small>
  <div className="two"><div><h2 className="h2">94.9B, then 80.0B.</h2>
   <p>Johnson &amp; Johnson first reported FY2022 sales of $94.943B. A year later, after the Kenvue separation, the same year read $79.990B. Both are correct. Which one you need depends on the date.</p>
   <Link className="btn" href="/c/JNJ">Open the revision <ArrowRight size={16}/></Link></div>
   <div className="card quote"><small>10-K filed 16 Feb 2024 · discontinued operations</small>
    <blockquote>"historical results of the Consumer Health business (which previously represented the Consumer Health business segment) are reflected as discontinued operations"</blockquote>
    <div className="pair"><div><span>Originally</span><b>$94.943B</b></div><div><span>Recast</span><b className="lime">$79.990B</b></div></div></div></div>
 </section>

 <section className="sec reveal radarbox" id="radar">
  <small className="label">02 / Radar</small>
  <h2 className="h2">{events} revisions. {index.length} companies.</h2>
  <div className="tiles">{top.slice(0,8).map(m=><Link key={m.ticker} href={"/c/"+m.ticker} className="card tile"><div><b>{m.ticker}</b><small>{m.sector}</small></div><p>{m.name}</p><strong>{m.events}</strong><span>revision events · {m.core} core figures changed</span></Link>)}</div>
  <Link className="btn ghost" href="/radar">All {index.length} companies <ArrowRight size={16}/></Link>
 </section>

 <section className="sec reveal" id="time">
  <small className="label">03 / Time machine</small>
  <h2 className="h2">Drag the date. Watch the books change.</h2>
  <TimeMachine rows={tm.rows} dates={tm.dates}/>
 </section>

 <section className="sec reveal">
  <small className="label">04 / vs RAG</small>
  <h2 className="h2">Similarity finds a number. Time finds the right one.</h2>
  <div className="two">
   <div className="card answer"><small>Vector RAG</small><p>"What were J&amp;J's FY2022 sales?"</p><b>Whichever chunk looks closest.</b><span>Two filings print two different FY2022 totals. Retrieval has no notion of which one was known when, so it returns one of them without saying which.</span></div>
   <div className="card answer on"><small>Restated</small><p>"What were J&amp;J's FY2022 sales?"</p><b>$94.943B as first reported (16 Feb 2023). $79.990B as recast (16 Feb 2024).</b><span>Read from a bitemporal graph: as_of picks the period, known_at picks the date. Both versions cite their SEC accession.</span></div>
  </div>
 </section>

 <section className="proofband reveal" id="proof">
  <div className="inner"><small className="label">05 / Proof</small>
   <h2 className="h2">Measured, not claimed.</h2>
   <div className="stats">
    <div><strong>13/16</strong><span>originally reported figures correct on hand-confirmed restatements, vs 4/16 for vector RAG</span></div>
    <div><strong>16.7 pp</strong><span>more FinanceBench answers correct in strict mode (95% CI 10.0 to 23.3), same model and passages</span></div>
    <div><strong>150/150</strong><span>FinanceBench graph reads identical on HydraDB and SQLite</span></div>
   </div>
   <div className="bars3">{[["FinanceBench correct / 150","Vector RAG",48,150,"Restated",73],["As originally reported / 16","Vector RAG",4,16,"Restated",13],["As currently reported / 16","Vector RAG",4,16,"Restated",10]].map(([t,a,x,n,b,y])=><div key={String(t)}><small>{t}</small>
    {[[a,x],[b,y]].map(([name,v])=><p key={String(name)}><span>{name}</span><code>{"█".repeat(Math.round(Number(v)/Number(n)*20)).padEnd(20,"░")}</code><b>{v}</b></p>)}</div>)}</div>
   <Link className="btn dark" href="/proof">Read the evaluation <ArrowRight size={16}/></Link>
  </div>
 </section>

 <section className="sec reveal">
  <small className="label">06 / Who pays</small>
  <h2 className="h2">Who needs the first number?</h2>
  <div className="tiles four">{[["Equity research","Models built on the latest 10-K silently change when last year is recast."],["Audit and forensic","Every revision, grouped by the filing that made it, is a lead."],["Quant funds","Backtests need what investors could see on the day, without look-ahead."],["Data vendors and AI","Copilots need the right version with a citation, through an API or MCP."]].map(([b,p])=><div key={b} className="card buyer"><b>{b}</b><p>{p}</p></div>)}</div>
  <Link className="btn ghost" href="/why">Pricing and competition <ArrowRight size={16}/></Link>
 </section>

 <section className="sec reveal" id="try">
  <small className="label">07 / Try it yourself</small>
  <div className="two"><div><h2 className="h2">Every number reproduces.</h2>
   <p>Clone the repo and one command regenerates every result on this page, and fails if any number changes.</p>
   <div className="ctas"><a className="btn" href="https://github.com/isthatananya/restated">View on GitHub <ArrowRight size={16}/></a><Link className="btn ghost" href="/radar">Explore {index.length} companies</Link></div></div>
   <pre className="term"><code><i>$</i> git clone https://github.com/isthatananya/restated{"\n"}<i>$</i> cd restated && cp secrets.example .env{"\n"}<i>$</i> make setup{"\n"}<i>$</i> make eval{"\n"}<em>OK: every committed number reproduced</em>{"\n"}<i>$</i> make app</code></pre></div>
 </section>
 </div>
}
