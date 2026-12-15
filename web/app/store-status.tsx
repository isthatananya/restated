"use client"
import {useEffect,useState} from "react"
export default function StoreStatus(){
 const [status,set]=useState("Checking live graph...")
 useEffect(()=>{
  const api=process.env.NEXT_PUBLIC_API_URL
  if(!api){set("Live API not configured. The time machine uses the exported snapshot.");return}
  fetch(api+"/health",{signal:AbortSignal.timeout(45000)}).then(async r=>{
   if(!r.ok)throw new Error()
   const d=await r.json()
   set("Live API: store="+d.store+" / SelfGraph / JNJ revenue check: $"+d.check.value.toLocaleString("en-US"))
  }).catch(()=>set("Live API temporarily unavailable. The exported time machine remains available."))
 },[])
 return <p role="status">{status}</p>
}
