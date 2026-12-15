"""Public read-only API. No model credentials or paid inference required."""
import json
import time
from collections import deque
from threading import Lock
import re
import sys
from datetime import date
from functools import lru_cache
from pathlib import Path
from runpy import run_path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from restated import xbrl, product_store

DATA = ROOT/"web/public/data"
project = run_path(str(ROOT/"scripts/80_export_static.py"))["project"]
app = FastAPI(title="Restated", version="1.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["GET","POST"],allow_headers=["Content-Type"])


requests_by_ip = {}
rate_lock = Lock()


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    if request.method != "OPTIONS":
        ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        with rate_lock:
            if len(requests_by_ip) >= 2048:
                for address in list(requests_by_ip):
                    if requests_by_ip[address][-1] <= now - 60:
                        del requests_by_ip[address]
            hits = requests_by_ip.setdefault(ip, deque())
            while hits and hits[0] <= now-60:
                hits.popleft()
            if len(hits) >= 10:
                return JSONResponse({"detail":"Request limit reached. Try again in one minute."},429,
                                    headers={"Retry-After":"60","Access-Control-Allow-Origin":"*"})
            hits.append(now)
    return await call_next(request)


def symbol(t):
    t = t.strip().upper()
    if not re.fullmatch(r"[A-Z][A-Z0-9.-]{0,9}",t):
        raise HTTPException(400,"Invalid ticker")
    return t


@lru_cache(12)
def company(t, cache_day):
    path = DATA / (t+".json")
    if path.exists():
        return json.loads(path.read_bytes())
    try:
        with xbrl._lock:
            xbrl.CACHE.mkdir(exist_ok=True,parents=True)
            symbols=json.loads(xbrl.fetch("https://www.sec.gov/files/company_tickers.json",xbrl.CACHE/"tickers.json"))
            cik=next((int(r["cik_str"]) for r in symbols.values() if r["ticker"]==t),None)
            if not cik:
                raise ValueError("Unknown ticker")
            name=f"CIK{cik:010}.json"
            payload=json.loads(xbrl.fetch("https://data.sec.gov/api/xbrl/companyfacts/"+name,xbrl.CACHE/name))
            return project(t,dict(name=payload["entityName"],cik=cik,metrics=xbrl.histories(payload)))
    except ValueError:
        raise HTTPException(404,"No eligible filings available") from None
    except Exception:
        raise HTTPException(503,"SEC data unavailable") from None


@app.get("/ticker/{t}")
def ticker(t:str):
    return company(symbol(t), date.today())


class Question(BaseModel):
    ticker:str
    question:str=Field(min_length=2,max_length=350)
    known_at:date|None=None
    concept:str|None=None
    start:date|None=None
    end:date|None=None


def resolve(q):
    c=ticker(q.ticker)
    cutoff=str(q.known_at or date.today())
    query=q.question.lower().replace("sales","revenue").replace("revenues","revenue")
    year=re.search(r"(?:19|20)\d{2}",query)
    candidates=[]
    for line in c["lines"]:
        tag,unit,start,end,versions=line
        info=c["tags"][tag]
        if q.concept and q.concept!=tag:
            continue
        if not q.concept and (not info["core"] or info["label"].lower() not in query):
            continue
        if q.end and end!=str(q.end) or q.start and start!=str(q.start):
            continue
        if not q.end and year and end[:4]!=year.group() and not (start and end[:7]==str(int(year.group())+1)+"-01"):
            continue
        known=[v for v in versions if c["filings"][v[0]]["date"]<=cutoff]
        if not known:
            continue
        annual=bool(start and 350<=(date.fromisoformat(end)-date.fromisoformat(start)).days+1<=380)
        candidates.append(((len(info["label"]),annual if year else False,end,annual),line,known))
    if not candidates:
        raise HTTPException(404,"Specify a headline figure and an available fiscal period")
    _,line,known=max(candidates,key=lambda row:row[0])
    return c,line,known


@app.post("/ask")
def ask(q:Question):
    c,line,known=resolve(q)
    try:
        value,store=product_store.read(c["meta"]["ticker"],line,c["filings"],str(q.known_at or date.today()))
    except Exception:
        raise HTTPException(503,"Live graph unavailable; exported statements remain available") from None
    return dict(observation=value,store=store,ticker=c["meta"]["ticker"],concept=line[0],unit=line[1],start=line[2],end=line[3],
                history=[dict(c["filings"][i],value=value) for i,value in known])


@app.post("/compare")
def compare(q:Question):
    if symbol(q.ticker)=="JNJ" and (not q.known_at or str(q.known_at)>="2024-02-16"):
        for pair in json.loads((DATA/"demos.json").read_bytes()):
            if pair["question"]==q.question:
                return pair
    raise HTTPException(404,"Only saved comparisons are public")


@app.get("/health")
def health():
    result=ask(Question(ticker="JNJ",question="revenue 2022",known_at=date(2023,2,17)))
    return dict(status="ok",store=result["store"],selfgraph=True,
                check=dict(ticker="JNJ",end=result["end"],value=result["observation"]["value"]))
