"use client"
import {useEffect,useRef,useState} from "react"

const still=()=>typeof window!=="undefined"&&window.matchMedia("(prefers-reduced-motion: reduce)").matches

export function Progress(){
 const [p,set]=useState(0)
 useEffect(()=>{const on=()=>{const h=document.documentElement;set(h.scrollTop/Math.max(1,h.scrollHeight-h.clientHeight))};on();addEventListener("scroll",on,{passive:true});return()=>removeEventListener("scroll",on)},[])
 return <div className="progress" style={{transform:`scaleX(${p})`}}/>
}

export function Cursor(){
 const ref=useRef<HTMLDivElement>(null)
 useEffect(()=>{
  if(matchMedia("(hover: none), (pointer: coarse)").matches)return
  const el=ref.current!;el.style.display="block"
  const on=(e:PointerEvent)=>{el.style.transform=`translate(${e.clientX-14}px,${e.clientY-14}px)`}
  addEventListener("pointermove",on,{passive:true});return()=>removeEventListener("pointermove",on)
 },[])
 return <div ref={ref} className="cursor" aria-hidden="true"><svg width="28" height="28" viewBox="0 0 28 28" fill="none" stroke="rgba(255,255,255,.75)" strokeWidth="1.5">
  <path d="M1 8V1h7M20 1h7v7M27 20v7h-7M8 27H1v-7"/><circle cx="14" cy="14" r="2" fill="#c6ff1a" stroke="none"/></svg></div>
}

export function PixelField(){
 const ref=useRef<HTMLCanvasElement>(null)
 useEffect(()=>{
  const cv=ref.current!,ctx=cv.getContext("2d")!
  let w=0,h=0,dpr=1,raf=0,mx=-9999,my=-9999
  const size=()=>{const r=cv.getBoundingClientRect();dpr=Math.min(devicePixelRatio||1,2);w=r.width;h=r.height;cv.width=w*dpr;cv.height=h*dpr;ctx.setTransform(dpr,0,0,dpr,0,0)}
  const move=(e:PointerEvent)=>{const r=cv.getBoundingClientRect();mx=e.clientX-r.left;my=e.clientY-r.top}
  const draw=(t:number)=>{
   t/=1000;ctx.clearRect(0,0,w,h)
   for(let y=6;y<h;y+=12)for(let x=6;x<w;x+=12){
    const d=Math.hypot(x-mx,y-my)
    if(d<180){const k=1-d/180,f=.55+.45*Math.sin(t*6+x*.31+y*.17),s=1.5+1.5*k
     ctx.fillStyle=`rgba(198,255,26,${.75*k*k*f})`;ctx.fillRect(x-s/2,y-s/2,s,s)}
    else{ctx.fillStyle="rgba(255,255,255,.05)";ctx.fillRect(x-.75,y-.75,1.5,1.5)}
   }
   if(!still())raf=requestAnimationFrame(draw)
  }
  size();addEventListener("resize",size);addEventListener("pointermove",move,{passive:true})
  raf=requestAnimationFrame(draw)
  return()=>{cancelAnimationFrame(raf);removeEventListener("resize",size);removeEventListener("pointermove",move)}
 },[])
 return <canvas ref={ref} className="pixels" aria-hidden="true"/>
}

export function Flip({a,b,da,db}:{a:string;b:string;da:string;db:string}){
 const [i,set]=useState(0)
 useEffect(()=>{if(still())return;const id=setInterval(()=>set(x=>1-x),2400);return()=>clearInterval(id)},[])
 return <div className="vcard">
  <div className="vtop"><small>JNJ · FY2022 sales</small><span className={i?"tag lime":"tag"}>{i?"Recast":"Original"}</span></div>
  <div className="vnum" key={i}>{i?b:a}</div>
  <div className="vmeta"><span>Known on {i?db:da}</span><span>{i?"10-K · after Kenvue separation":"10-K · as first reported"}</span></div>
  <div className="vbar"><i key={i}/></div>
 </div>
}
