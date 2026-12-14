"""Probe SelfGraph's bitemporal behaviour on a toy restatement before building the real schema.

Question it answers (PRD 7.4): can as_of pick the fiscal period, can supersede retire an
older filing's value for the same period, and can known_at be a past filing date or only a
real write time (created_at)?
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from selfgraph import SQLiteStore, SyncSelfGraph
from selfgraph._serde import now  # noqa: PLC2701 -- only to stamp the load-time map, same clock as created_at

SCHEMA = {
    "entities": [
        {"name": "Company"}, {"name": "CompanyMetric"},
        {"name": "Value", "properties": [{"name": "value", "type": "float"}]},
    ],
    "relations": [
        {"type": "REPORTS", "from": {"types": ["Company"]}, "to": {"types": ["CompanyMetric"]}},
        {"type": "HAS_VALUE", "from": {"types": ["CompanyMetric"], "max_count": 1}, "to": {"types": ["Value"]}},
    ],
}


def filing(doc: str, filed: str, vals: dict[str, float]) -> dict:
    ents = [{"type": "Company", "name": "Acme"}, {"type": "CompanyMetric", "name": "Acme Revenue FY"}]
    rels = [{"from_entity": "company:acme", "type": "REPORTS", "to_entity": "companymetric:acme-revenue-fy"}]
    for period_end, v in vals.items():
        name = f"Acme Revenue FY{period_end[:4]} {v} ({doc})"
        ents.append({"type": "Value", "name": name, "properties": {"value": v, "doc_name": doc, "filing_date": filed}})
        rels.append({"from_entity": "companymetric:acme-revenue-fy", "type": "HAS_VALUE",
                     "to_entity": {"type": "Value", "name": name}, "event_time": period_end,
                     "properties": {"value": v, "doc_name": doc, "filing_date": filed}})
    return {"entities": ents, "relations": rels}


def read(g, **kw):
    r = g.neighbors("companymetric:acme-revenue-fy", direction="out", types=["HAS_VALUE"], **kw)
    return [(rel.properties.get("value"), rel.properties.get("doc_name")) for rel in r.relations]


def main() -> None:
    out = {}
    with tempfile.TemporaryDirectory() as d:
        with SyncSelfGraph(store=SQLiteStore(str(Path(d) / "g.sqlite")), schema=SCHEMA,
                           contradiction="supersede") as g:
            # Load strictly in filing-date order; capture the write clock after each filing.
            ra = g.insert.facts(filing("ACME_2021_10K", "2022-02-10", {"2020-12-31": 90.0, "2021-12-31": 100.0}))
            t_a = now()
            rb = g.insert.facts(filing("ACME_2022_10K", "2023-02-10", {"2021-12-31": 105.0, "2022-12-31": 120.0}))
            t_b = now()
            out["warnings_b"] = sorted({w.code for w in rb.warnings})
            out["asof_fy2021_current"] = read(g, as_of="2021-12-31")
            out["asof_fy2021_known_at_filingA"] = read(g, as_of="2021-12-31", known_at=t_a)
            out["asof_fy2022"] = read(g, as_of="2022-12-31")
            out["asof_fy2020"] = read(g, as_of="2020-12-31")
            out["known_at_real_past_date_2022-02-11"] = read(g, as_of="2021-12-31", known_at="2022-02-11")
            vers = g.relations.list(from_entity="companymetric:acme-revenue-fy", type="HAS_VALUE",
                                    include_invalidated=True)
            out["all_versions"] = [(r.properties.get("value"), r.properties.get("doc_name"),
                                    str(r.event_time)[:10], r.invalidated_at is not None
                                    if hasattr(r, "invalidated_at") else None) for r in vers.items]
            ca = g.check_answerable("What was Acme revenue in FY2021?")
            out["check_answerable"] = {"verdict": ca.verdict, "missing": ca.missing}
            diff = g.diff(t_a, t_b)
            out["diff_timeline"] = [(e.change, e.record.id) for e in diff.timeline()][:8]
            out["load_times"] = [str(t_a), str(t_b)]
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
