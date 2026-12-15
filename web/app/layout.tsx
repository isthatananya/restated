import Link from "next/link"
import {Instrument_Sans, JetBrains_Mono} from "next/font/google"
import "./style.css"
import "./landing.css"
import "./home.css"
import {Cursor, Progress} from "./fx"

const sans=Instrument_Sans({subsets:["latin"],weight:["400","500","600","700"],variable:"--font-sans"})
const mono=JetBrains_Mono({subsets:["latin"],weight:["400","500"],variable:"--font-mono"})

export const metadata={metadataBase:new URL("https://restated-filings.vercel.app"),openGraph:{images:["/cards/JNJ.png"]},twitter:{card:"summary_large_image",images:["/cards/JNJ.png"]},title:"Restated | Every number has a past",description:"See what companies reported then and what changed later."}

function GitHub(){return <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 .5a11.5 11.5 0 0 0-3.64 22.41c.58.1.79-.25.79-.56v-2c-3.2.7-3.88-1.37-3.88-1.37-.52-1.33-1.28-1.69-1.28-1.69-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.77 2.7 1.26 3.36.96.1-.75.4-1.26.73-1.55-2.55-.29-5.24-1.28-5.24-5.68 0-1.26.45-2.28 1.19-3.09-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.77 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.59.23 2.76.11 3.05.74.81 1.19 1.83 1.19 3.09 0 4.41-2.69 5.38-5.26 5.67.41.36.78 1.06.78 2.14v3.17c0 .31.21.67.8.56A11.5 11.5 0 0 0 12 .5Z"/></svg>}

export default function Layout({children}:{children:React.ReactNode}){
 return <html lang="en" className={sans.variable+" "+mono.variable}><body>
 <Progress/><Cursor/>
 <header className="pillnav"><div className="pill">
  <Link className="wordmark" href="/">Re<span>stated</span></Link>
  <nav className="links"><Link href="/method">How it works</Link><Link href="/c/JNJ?demo=sales">Time machine</Link><Link href="/radar">Radar</Link><Link href="/proof">Proof</Link><Link href="/#try">Try it</Link></nav>
  <a className="gh" href="https://github.com/isthatananya/restated" aria-label="GitHub repository"><GitHub/></a>
  <Link className="searchpill" href="/radar">Search a ticker</Link>
 </div></header>
 <main>{children}</main>
 <footer className="foot"><div className="cols">
  <div><Link className="wordmark" href="/">Re<span>stated</span></Link><p>What a company reported first, what changed later and the filing that explains it. Built on HydraDB and SelfGraph.</p></div>
  <div><b>Product</b><Link href="/radar">Radar</Link><Link href="/c/JNJ?demo=sales">Time machine</Link><Link href="/c/JNJ">JNJ revisions</Link><Link href="/why">Who pays</Link></div>
  <div><b>Project</b><Link href="/proof">Proof</Link><Link href="/method">Method</Link><a href="https://github.com/isthatananya/restated">GitHub</a><a href="https://github.com/isthatananya/restated/blob/main/results/report.md">Full report</a></div>
  <div><b>Sources</b><a href="https://www.sec.gov/edgar">SEC EDGAR</a><a href="https://www.sec.gov/search-filings/edgar-application-programming-interfaces">SEC companyfacts</a><a href="https://github.com/hydra-db/selfgraph">HydraDB SelfGraph</a><a href="https://github.com/patronus-ai/financebench">FinanceBench</a></div>
 </div><div className="bottom"><span>Designed and built by Ananya Bhattacharya.</span><code>as_of ≠ known_at</code></div></footer>
 </body></html>
}
