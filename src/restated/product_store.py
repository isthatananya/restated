"""On-demand SelfGraph index for a single immutable company/period history."""
import hashlib
import json
import os
from threading import Lock
from uuid import uuid4

from selfgraph import HydraDBStore, SQLiteStore, SyncSelfGraph
from selfgraph._serde import now
from selfgraph.stores._local import LocalHydraDBStore

from .xbrl import ROOT, SCHEMA

from pathlib import Path
CACHE=Path(os.getenv("RESTATED_PRODUCT_CACHE",str(ROOT/"data/product")))
LOCK=Lock()


def backend(remote, path):
    if remote and not os.getenv("HYDRADB_URI"):
        return LocalHydraDBStore(os.getenv("RESTATED_GRAPH_DIR",str(ROOT/"data/hydradb")), start=True)
    if remote:
        return HydraDBStore(os.environ["HYDRADB_URI"],auth=os.getenv("HYDRADB_TOKEN"),
                            database=os.getenv("HYDRADB_DATABASE"),connection_timeout=5)
    return SQLiteStore(str(path))


def read(ticker, line, filings, cutoff):
    """Use the same temporal contract on both stores. Report the actual backend."""
    series=[dict(filings[i],value=v) for i,v in line[4]]
    source=json.dumps([ticker,line[:4],series],sort_keys=True)
    with LOCK:
        CACHE.mkdir(exist_ok=True,parents=True)
        remote=os.getenv("RESTATED_STORE","hydradb") != "sqlite"
        try:
            return query(source,line,series,cutoff,remote),"hydradb" if remote else "sqlite"
        except Exception:
            if not remote or os.getenv("RESTATED_ALLOW_SQLITE_FALLBACK")!="1":
                raise
            return query(source,line,series,cutoff,False),"sqlite"



def query(source,line,series,cutoff,remote):
    identity=[os.getenv("HYDRADB_URI"),os.getenv("HYDRADB_DATABASE")] if remote else ["sqlite"]
    key=hashlib.sha256((json.dumps(identity)+source).encode()).hexdigest()
    path=CACHE/(key+".sqlite")
    meta=CACHE/(key+".json")
    info=json.loads(meta.read_bytes()) if meta.exists() and (remote or path.exists()) else None
    with SyncSelfGraph(store=backend(remote,path),schema=SCHEMA,resolver="exact",
                       contradiction="supersede") as graph:
        if not info:
            # Each generation is isolated, even if a prior import was interrupted.
            ident=uuid4().hex
            metric={"type":"Metric","name":ident}
            info={"id":ident,"clock":{}}
            for i,v in enumerate(series):
                obs={"type":"Observation","name":f"{ident}v{i}"}
                graph.insert.facts({"entities":[metric,obs] if not i else [obs],
                    "relations":[dict(type="HAS_VALUE",from_entity=metric,to_entity=obs,
                                      event_time=line[3],properties=v)]})
                info["clock"][v["date"]]=str(now())
            tmp=meta.with_suffix(".tmp")
            tmp.write_text(json.dumps(info))
            tmp.replace(meta)
        available=[d for d in info["clock"] if d<=cutoff]
        if not available:
            return None
        rows=graph.neighbors("metric:"+info["id"],direction="out",types=["HAS_VALUE"],
                             as_of=line[3],known_at=info["clock"][max(available)]).relations
        if len(rows)!=1:
            raise RuntimeError("No unique graph observation")
        result=rows[0].properties
        expected=[s for s in series if s["date"]<=cutoff][-1]
        if result["accn"]!=expected["accn"] or result["value"]!=expected["value"]:
            raise RuntimeError("Graph history mismatch")
        return result
