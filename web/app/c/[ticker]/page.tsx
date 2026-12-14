import Viewer from "../../viewer"
export default async function Page({params}:{params:Promise<{ticker:string}>}){
 const {ticker}=await params
 return <Viewer key={ticker} ticker={ticker.toUpperCase()}/>
}
