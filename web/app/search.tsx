"use client"
import {useState} from "react"
import {Search, ArrowUpRight} from "lucide-react"
import Link from "next/link"
import {useRouter} from "next/navigation"
import {apiUrl} from "./data"
import index from "../public/data/index.json"

export function SearchBox(){
 const [input,edit]=useState("")
 const router=useRouter()
 const term=input.trim().toUpperCase()
 const matched=index.filter(m=>(m.ticker+" "+m.name).toUpperCase().includes(term)).slice(0,5)
 const lookup=apiUrl&&/^[A-Z.-]{1,8}$/.test(term)
 return <div className="lookup">
 <form onSubmit={e=>{e.preventDefault();if(term&&(matched[0]||lookup)) router.push("/c/"+(matched[0]?.ticker||term))}}>
 <Search size={19}/><input maxLength={65} placeholder="Search by company or ticker" aria-label="Search companies" autoComplete="off" value={input} onKeyDown={e=>{if(e.key==="Escape")edit("")}} onChange={e=>edit(e.target.value)}/><button aria-label="Open company"><ArrowUpRight size={20}/></button></form>
 {term&&<div className="matches">{matched.map(m=><Link key={m.ticker} href={"/c/"+m.ticker}><b>{m.ticker}</b> {m.name}</Link>)}
 {!matched.length&&(lookup?<Link href={"/c/"+term}>Look up {term} live</Link>:<p>No match in the current coverage.</p>)}</div>}
 </div>
}
