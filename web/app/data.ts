export type Meta={ticker:string;name:string;cik:number;sector:string;core:number;all:number;events:number;allEvents:number;latest:string;biggest:number}
export type Filing={date:string;form:string;accn:string;url:string}
export type Line=[string,string,string|null,string,[number,number][]]
export type Cause={label:string;quote:string;confidence:number|null;source?:string;url:string}
export type Company={meta:Meta;filings:Filing[];tags:Record<string,{label:string;rank:number;group:string;core:boolean}>;lines:Line[];focus:[number,number]|null;events:{filing:number;cause:Cause|null;rows:[number,number,string][]}[]}
export const money=(v:number)=>new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",notation:"compact",maximumFractionDigits:2}).format(v)
export const fmt=(v:number,u:string)=>(u.startsWith("USD")?"$":"")+v.toLocaleString("en-US",{maximumFractionDigits:6})+(u==="USD"?"":u==="USD/shares"?" / share":" "+u)
export function at(line:Line,day:number){
 const known=line[4].filter(([f])=>f<=day)
 return {now:known.at(-1),later:line[4][known.length]}
}
export const period=(l:Line)=>l[3]+"|"+(l[2]||"")
export function revisions(c:Company,all:boolean){
 return c.events.flatMap(e=>{
  const rows=e.rows.flatMap(([i,prev,review])=>{
   const line=c.lines[i],tag=c.tags[line[0]],before=line[4].find(v=>v[0]===prev)![1],after=line[4].find(v=>v[0]===e.filing)![1]
   const delta=after-before,pct=before?100*delta/Math.abs(before):null
   if(!all&&(!tag.core||line[1]!=="USD"||Math.abs(delta)<=1e6||Math.abs(pct||0)<=.5))return []
   return [{i,line,tag,prev,before,after,delta,pct,review}]
  })
  if(!rows.length)return []
  const peak=rows.filter(r=>r.line[1]==="USD").sort((a,b)=>Math.abs(b.delta)-Math.abs(a.delta))[0]
  const percent=rows.filter(r=>r.pct!==null).sort((a,b)=>Math.abs(b.pct!)-Math.abs(a.pct!))[0]
  return [{...e,rows,peak,percent,source:c.filings[e.filing]}]
 })
}

const configured=process.env.NEXT_PUBLIC_API_URL?.trim()
export const apiUrl=configured&&/^https?:\/\//i.test(configured)?configured.replace(/\/+$/,""):""
