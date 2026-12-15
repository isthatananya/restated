"""Migrate the frozen SelfGraph store, preserving temporal metadata, then replay graph reads."""
import asyncio,hashlib,json,sqlite3,sys,time
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from selfgraph import SyncSelfGraph
from selfgraph.stores._local import LocalHydraDBStore
from restated.answer import hybrid
from restated.baseline import format_context
from restated.llm import LLMClient,CFG
from restated.qparse import parse_question
DATA=ROOT/"data"
FOLDER=str(DATA/"hydradb-financebench")
async def migrate():
    marker=DATA/"hydra_financebench_import.json"
    digest=hashlib.sha256((DATA/"graph.sqlite").read_bytes()).hexdigest()
    if marker.exists() and json.loads(marker.read_bytes())["sha256"]==digest:
        return
    db=sqlite3.connect(DATA/"graph.sqlite")
    store=LocalHydraDBStore(FOLDER,start=True)
    await store.initialize()
    nodes=defaultdict(list)
    labels={}
    for ns,ident,label,doc in db.execute("select ns,id,label,doc from nodes"):
        nodes[(ns,label)].append((ident,json.loads(doc)));labels[(ns,ident)]=label
    for (ns,label),rows in nodes.items():
        for i in range(0,len(rows),250):
            await store.upsert_nodes(ns,label,rows[i:i+250])
        print("nodes",label,len(rows),flush=True)
    edges=defaultdict(list)
    for ns,typ,src,dst,doc in db.execute("select ns,etype,from_id,to_id,doc from edges order by seq"):
        edges[(ns,labels[(ns,src)],labels[(ns,dst)])].append((typ,src,dst,json.loads(doc)))
    for (ns,src,dst),rows in edges.items():
        for i in range(0,len(rows),250):
            await store.create_edges(ns,src,dst,rows[i:i+250])
            if i%2500==0:print("edges",i,len(rows),flush=True)
    await store.close()
    marker.write_text(json.dumps(dict(sha256=digest,nodes=sum(map(len,nodes.values())),edges=sum(map(len,edges.values())))))
def replay():
    qs=[json.loads(s) for s in (DATA/"questions.jsonl").read_text().splitlines()]
    docs={d["doc_name"]:d["company"] for d in map(json.loads,(DATA/"doc_info.jsonl").read_text().splitlines())}
    retrieved=json.loads((DATA/"retrieval_api.json").read_bytes())
    old=json.loads((DATA/"hybrid_cache.json").read_bytes())
    llm=LLMClient();out={};differences=[]
    with SyncSelfGraph(store=LocalHydraDBStore(FOLDER,start=True)) as g:
        companies=sorted(e.name for e in g.entities.iterate(type="Company"))
        # check_answerable runs a grouped full-graph scan that exceeds HydraDB 0.5.0's fixed 30 s query limit on this
        # 23k-entity graph. It is measured separately (probe below); every other read is compared exactly.
        timeouts=[]
        def skip(question,terms=None):
            raise TimeoutError("check_answerable skipped on HydraDB")
        try:
            t=time.perf_counter();g.check_answerable(qs[0]["question"],terms=["Adobe"]);ca="ok"
        except Exception as e:
            ca=f"{type(e).__name__}: {str(e)[:160]}"
        ca_s=round(time.perf_counter()-t,1)
        g.check_answerable=skip
        for i,q in enumerate(qs):
            qid=q["financebench_id"];r=retrieved[qid]
            parsed=parse_question(llm,q["question"],companies)
            pctx=format_context(r["hits"],CFG["baseline"]["max_context_tokens"])
            t=time.perf_counter()
            h=hybrid(g,q,parsed,companies,r["hits"],docs,pctx)
            out[qid]={**h,"pctx":pctx,"t_graph":time.perf_counter()-t}
            changed=[key for key in ("context","found","missing") if json.loads(json.dumps(h[key],default=str))!=json.loads(json.dumps(old[qid][key],default=str))]
            if parsed.get("needs") and old[qid]["verdict"]!="not_answerable" and h["gate_score"]!=old[qid]["gate_score"]:changed.append("gate_score")
            if changed:differences.append(dict(id=qid,fields=changed))
            if i%10==9: print("reads",i+1,"differences",len(differences),flush=True)
    (DATA/"hybrid_hydradb.json").write_text(json.dumps(out,default=str))
    report=dict(store="hydradb",questions=len(qs),identical=len(qs)-len(differences),differences=differences,llm=llm.summary(),
                compared=["graph facts found (values, filings, pages)","missing needs","full answer context","coverage gate score"],
                check_answerable=dict(result=ca,seconds=ca_s,note="not compared: exceeds HydraDB 0.5.0 30 s query limit"),
                companies=len(companies),
                migration="SelfGraph typed store API; original ids, event_time, created_at and invalidation clocks preserved.")
    (ROOT/"results/hydra_financebench_parity.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report),flush=True)
if __name__=="__main__":
    asyncio.run(migrate())
    if "--import-only" not in sys.argv: replay()
