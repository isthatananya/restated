import Link from "next/link"
import "@fontsource-variable/inter/index.css"
import "@fontsource/ibm-plex-mono/latin-400.css"
import "./style.css"
import "./landing.css"
export const metadata={metadataBase:new URL("https://restated-filings.vercel.app"),openGraph:{images:["/cards/JNJ.png"]},twitter:{card:"summary_large_image",images:["/cards/JNJ.png"]},title:"Restated | The filing record",description:"See what companies reported then and what changed later."}
export default function Layout({children}:{children:React.ReactNode}){
 return <html lang="en"><body><header><nav><Link className="brand" href="/"><i/>Restated</Link>
 <Link href="/radar">Radar</Link><Link href="/c/JNJ">Company</Link><Link href="/proof">Proof</Link><Link href="/method">Method</Link><Link href="/why">Why</Link></nav></header>
 <main>{children}</main><footer>Restated · SEC filings · Built on HydraDB and SelfGraph</footer></body></html>
}
