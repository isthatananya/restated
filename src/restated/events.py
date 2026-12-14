"""One accession per event, one transition per revised metric within it."""
from collections import defaultdict
from . import feed


def edgar(cik, accn):
    return f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accn.replace('-', '')}/"


def events(company):
    grouped = defaultdict(list)
    changes = []
    for key, m in company["metrics"].items():
        for a, b in zip(m["versions"], m["versions"][1:]):
            delta = b["val"] - a["val"]
            pct = 100 * delta / abs(a["val"]) if a["val"] else None
            item = dict(m, key=key, original=a, latest=b, percent=pct, delta=delta,
                        core=m["concept"] in feed.LINES, statement=feed.section(m["concept"]))
            item["material"] = feed.material(item)
            changes.append(item)
            grouped[b["accn"]].append(item)
    feed.flag_overlaps(company["metrics"], changes)
    result = []
    for accn, rows in grouped.items():
        rows.sort(key=lambda r: (r["core"], r["material"], abs(r["percent"] or 0)), reverse=True)
        filing = rows[0]["latest"]
        result.append(dict(accn=accn, form=filing["form"], filed=filing["filed"],
                           url=edgar(company["cik"], accn), rows=rows))
    return sorted(result, key=lambda e: (e["filed"], e["accn"]), reverse=True)


def visible(events, show_all=False):
    result = []
    for event in events:
        rows = [r for r in event["rows"] if show_all or (r["core"] and r["material"])]
        if not rows:
            continue
        peak = max((r for r in rows if r["unit"] == "USD"), key=lambda r: abs(r["delta"]), default=None)
        pct = max((r for r in rows if r["percent"] is not None),
                  key=lambda r: abs(r["percent"]), default=None)
        result.append(dict(event, rows=rows, peak=peak, pct=pct,
                           statements=sorted({r["statement"] for r in rows})))
    return result


def counts(events):
    core = visible(events)
    return dict(events=len(core), allEvents=len(events),
                core=len({r["key"] for e in core for r in e["rows"]}),
                all=len({r["key"] for e in events for r in e["rows"]}))


def opening(events):
    candidates = [e["peak"] for e in visible(events) if e["peak"]]
    return max((r for r in candidates if r["original"]["filed"] < r["latest"]["filed"]),
               key=lambda r: abs(r["delta"]), default=None)
