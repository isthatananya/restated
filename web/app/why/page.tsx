import Link from "next/link"
import index from "../../public/data/index.json"

export const metadata={title:"Restated | Who pays and why"}

const buyers=[
 ["Equity research","Models are built on the latest 10-K. When a company recasts last year, the growth rate, margin and multiple in the model quietly change. Analysts need to see which figure moved, by how much, and the filing that explains it."],
 ["Audit and forensic accounting","Revisions, reclassifications and restatements are leads. Reviewers want every changed figure for a company, grouped by the filing that changed it, with the quote that explains the change."],
 ["Quant funds","Backtests need the number investors could actually see on a date. Using today's restated history leaks the future into the past. That requires point-in-time fundamentals with both the period and the filing date."],
 ["Data vendors and AI builders","Financial copilots answer from whichever copy of a number retrieval finds. A point-in-time graph gives them the right version with a citation, through an API or MCP tool."],
]
const tiers=[
 ["Free","Radar, company time machine, share cards, cited memos for 50 large caps.","Acquisition"],
 ["Pro","Alerts when a new filing revises a figure you follow, CSV export, full coverage.","Per seat, monthly"],
 ["API","Point-in-time reads (as_of, known_at), revision events and causes, MCP tools for agents.","Usage based"],
 ["Data license","Bulk revision history and version timelines for research and vendors.","Annual"],
]

export default function Why(){return <article>
<small>05 / Market</small><h1>Who needs the first number?</h1>
<p>Built on HydraDB and SelfGraph. Every figure in a filing has two dates: the period it describes and the day investors could see it. Most tools keep only the latest value. Restated keeps every version.</p>

<h2>The pain</h2>
<p>Companies recast prior years after spin-offs, discontinued operations, accounting changes and corrections. Johnson &amp; Johnson's FY2022 sales went from $94.9B to $80.0B in a later filing after the Kenvue separation. A model, backtest or chatbot that reads the wrong copy is wrong without any warning. Across {index.length} large caps Restated finds {index.reduce((n,m)=>n+m.events,0)} filing events that changed core statement figures.</p>

<h2>Buyers</h2>
<div className="scroll"><table><tbody>{buyers.map(([b,p])=><tr key={b}><td><b>{b}</b></td><td>{p}</td></tr>)}</tbody></table></div>

<h2>Wedge</h2>
<p>Free and shareable first: the radar, the company time machine and share cards that cite both SEC accessions. They travel on social and in research notes. Then paid alerts the moment a new filing revises a figure someone follows, a point-in-time API, and MCP tools so agents get the version that was known on a date.</p>

<h2>Pricing sketch</h2>
<div className="scroll"><table><thead><tr><th>Tier</th><th>What</th><th>Model</th></tr></thead><tbody>{tiers.map(([t,w,m])=><tr key={t}><td>{t}</td><td>{w}</td><td>{m}</td></tr>)}</tbody></table></div>
<p>A sketch for discussion, not validated with customers.</p>

<h2>Competition</h2>
<p>Bloomberg and FactSet sell point-in-time fundamentals inside terminal and data-feed subscriptions. Audit Analytics tracks restatements and non-reliance disclosures. They are strong and expensive, and they rarely show the figure-level diff with the filing that caused it. Restated is open about method, cites every value to an SEC accession, and starts free.</p>

<h2>Why a bitemporal graph wins</h2>
<p>A versioned figure is a graph problem with two clocks. In SelfGraph each reported value is an edge with <code>event_time</code> set to the fiscal period. A later filing that restates the period supersedes the edge and keeps the old one in history. <code>as_of</code> picks the period and <code>known_at</code> picks what was known on a date. Diffs between filings come from the graph directly. A vector store has no notion of either clock. On FinanceBench, adding these graph reads to the same retrieved passages raised strict accuracy by 16.7 points (95% CI 10.0 to 23.3). <Link href="/proof">See the evidence.</Link></p>
</article>}
