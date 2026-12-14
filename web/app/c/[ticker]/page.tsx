import Viewer from "../../viewer"
import index from "../../../public/data/index.json"
export async function generateMetadata({params}:{params:Promise<{ticker:string}>}){
 const {ticker}=await params
 const meta=index.find(m=>m.ticker===ticker.toUpperCase())
 if(!meta)return {title:"Restated | Live lookup",openGraph:{images:[]},twitter:{images:[]}}
 const images=["/cards/"+meta.ticker+".png"]
 const title=meta.name+" | Restated"
 return {title,openGraph:{title,images},twitter:{card:"summary_large_image",title,images}}
}
export default async function Page({params}:{params:Promise<{ticker:string}>}){
 const {ticker}=await params
 return <Viewer key={ticker} ticker={ticker.toUpperCase()}/>
}
