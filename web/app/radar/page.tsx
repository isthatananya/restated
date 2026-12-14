import index from "../../public/data/index.json"
import Link from "next/link"
export default function Radar(){return <><small>01 / Market radar</small><h1>Revision events</h1><p>Core figures changed / all revised figures across SEC filings.</p>
{index.map(m=><Link key={m.ticker} href={"/c/"+m.ticker} className="radar"><b>{m.ticker}</b><span>{m.name}</span><span>{m.events} events</span><strong>{m.core} / {m.all}</strong></Link>)}</>}
