"""Facts -> SelfGraph, one insert per filing, strictly in filing-date order (see schema.py).

Every extracted row is stored under its printed line item ("3M Net sales FY"). A row mapped to the
metric vocabulary is also stored under the vocabulary key ("3M Revenue FY"). When several rows in one
filing map to the same (vocabulary metric, period), the vocabulary key goes to the row whose printed
label best matches the metric name and synonyms (e.g. "Total operating expenses" over "SG&A" for
OperatingExpenses); the others keep only their printed-label key.
"""

from __future__ import annotations

import re

from selfgraph import entity_id

from .schema import METRIC_SYNONYMS, cm_name, metric_key

_WORD = re.compile(r"[a-z]+")


def _words(s: str) -> set[str]:
    return set(_WORD.findall(s.lower()))


def _metric_words(metric: str) -> set[str]:
    base = _words(re.sub(r"(?<!^)(?=[A-Z])", " ", metric))
    for syn in METRIC_SYNONYMS.get(metric, []):
        base |= _words(syn)
    return base


def label_key(f: dict) -> str:
    return metric_key({"metric": "OTHER", "metric_raw_label": f["metric_raw_label"]})


def _norm(s: str) -> str:
    return " ".join(_WORD.findall(s.lower()))


# Multi-word synonym phrases, longest first: a label that STARTS with one is that metric.
_SYN_PREFIX = sorted(((_norm(s), m) for m, syns in METRIC_SYNONYMS.items() for s in syns if len(s.split()) >= 2),
                     key=lambda t: -len(t[0]))
_GUARD = re.compile(r"noncontrolling|attributable|per share|current portion|due within|beginning|end of|"
                    r"change|increase|decrease|proceeds|sale of|disposal")


def remap_other(f: dict) -> dict:
    """Deterministic fix for rows the LLM left as OTHER (e.g. 'Purchases of property, plant and equipment')."""
    if f["metric"] != "OTHER":
        return f
    lab = _norm(f["metric_raw_label"])
    if _GUARD.search(lab):
        return f
    for phrase, m in _SYN_PREFIX:
        if lab.startswith(phrase):
            return {**f, "metric": m, "remapped": True}
    return f


def assign_keys(facts: list[dict]) -> tuple[list[tuple[dict, list[str]]], dict]:
    """Return [(fact, keys)] and stats. Label keys: first row per (label, period) wins (earliest page)."""
    facts = sorted((remap_other(f) for f in facts), key=lambda f: f["page"])
    out: list[tuple[dict, list[str]]] = []
    seen_label: set = set()
    vocab_best: dict = {}
    stats = {"label_dupes": 0, "vocab_conflicts": 0}
    for i, f in enumerate(facts):
        lk = (label_key(f), f["period_type"], f["fiscal_period_end"])
        if lk in seen_label:
            stats["label_dupes"] += 1
            continue
        seen_label.add(lk)
        out.append((f, [label_key(f)]))
        if f["metric"] != "OTHER":
            vk = (f["metric"], f["period_type"], f["fiscal_period_end"])
            score = len(_words(f["metric_raw_label"]) & _metric_words(f["metric"]))
            prev = vocab_best.get(vk)
            if prev is not None:
                stats["vocab_conflicts"] += abs(out[prev[0]][0]["value"] - f["value"]) > 1e-9
            if prev is None or score > prev[1]:
                vocab_best[vk] = (len(out) - 1, score)
    for idx, _ in vocab_best.values():
        f, keys = out[idx]
        if f["metric"] not in keys:
            keys.append(f["metric"])
    return out, stats


def filing_facts(doc: str, filing: dict, keyed: list[tuple[dict, list[str]]]) -> dict:
    company = filing["company"]
    ents = {
        ("Company", company): {"type": "Company", "name": company},
        ("Filing", doc): {"type": "Filing", "name": doc,
                          "properties": {"filing_date": filing["filing_date"], "doc_type": filing["doc_type"]}},
    }
    rels = [{"from_entity": {"type": "Company", "name": company}, "type": "FILED",
             "to_entity": {"type": "Filing", "name": doc}}]
    seen_cm = set()
    for f, keys in keyed:
        vname = f"{company} {keys[0]} {f['period_type']} {f['fiscal_period_end']} {f['value']:g} {doc} p{f['page']}"
        props = {"value": f["value"], "usd_value": f["scale_applied_value"], "unit": f["unit"],
                 "scale": f["scale"], "raw_label": f["metric_raw_label"], "doc_name": doc, "page": f["page"],
                 "filing_date": filing["filing_date"], "fiscal_period_end": f["fiscal_period_end"],
                 "period_type": f["period_type"]}
        ents[("Value", vname)] = {"type": "Value", "name": vname, "properties": props}
        for key in keys:
            cm = cm_name(company, key, f["period_type"])
            if cm not in seen_cm:
                seen_cm.add(cm)
                aliases = [f"{company} {s}" for s in METRIC_SYNONYMS.get(key, [])][:8]
                ents[("CompanyMetric", cm)] = {"type": "CompanyMetric", "name": cm, "aliases": aliases}
                rels.append({"from_entity": {"type": "Company", "name": company}, "type": "REPORTS",
                             "to_entity": {"type": "CompanyMetric", "name": cm}})
                if key in METRIC_SYNONYMS or key == f["metric"]:
                    ents[("Metric", key)] = {"type": "Metric", "name": key,
                                             "aliases": METRIC_SYNONYMS.get(key, [])}
                    rels.append({"from_entity": {"type": "CompanyMetric", "name": cm}, "type": "MEASURES",
                                 "to_entity": {"type": "Metric", "name": key}})
            rels.append({"from_entity": {"type": "CompanyMetric", "name": cm}, "type": "HAS_VALUE",
                         "to_entity": {"type": "Value", "name": vname}, "event_time": f["fiscal_period_end"],
                         "properties": props})
    # Within one insert, supersede resolves by effective time then input order: sort by period so the
    # newest period of each CompanyMetric is current after the write.
    rels.sort(key=lambda r: r.get("event_time", ""))
    return {"entities": list(ents.values()), "relations": rels}


def cm_id(company: str, key: str, ptype: str) -> str:
    return entity_id("CompanyMetric", cm_name(company, key, ptype))
