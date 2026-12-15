"""Point-in-time reads over an exported company history: the value of every figure as known on a date."""
import csv
import io


def snapshot(c: dict, known_at: str, core_only: bool = True) -> list[dict]:
    rows = []
    for tag, unit, start, end, versions in c["lines"]:
        info = c["tags"][tag]
        if core_only and not info["core"]:
            continue
        known = [(i, v) for i, v in versions if c["filings"][i]["date"] <= known_at]
        if not known:
            continue
        i, v = known[-1]
        f = c["filings"][i]
        first = c["filings"][known[0][0]]
        rows.append(dict(ticker=c["meta"]["ticker"], concept=tag, label=info["label"], statement=info["group"],
                         unit=unit, period_start=start or "", period_end=end, value=v, form=f["form"],
                         filed=f["date"], accession=f["accn"], versions_known=len(known),
                         originally_reported=known[0][1], original_accession=first["accn"]))
    return rows


def to_csv(rows: list[dict]) -> str:
    out = io.StringIO()
    if rows:
        w = csv.DictWriter(out, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return out.getvalue()


def events(c: dict, since: str = "", limit: int = 10) -> list[dict]:
    out = []
    for e in c["events"]:
        f = c["filings"][e["filing"]]
        if f["date"] < since:
            continue
        changes = []
        for li, prev, note in e["rows"]:
            tag, unit, start, end, versions = c["lines"][li]
            new = next((v for i, v in versions if i == e["filing"]), None)
            old = next((v for i, v in versions if i == prev), None)
            changes.append(dict(label=c["tags"][tag]["label"], concept=tag, unit=unit, period_end=end, before=old,
                                after=new, before_accession=c["filings"][prev]["accn"], note=note))
        out.append(dict(filed=f["date"], form=f["form"], accession=f["accn"], url=f["url"], cause=e["cause"]["label"],
                        quote=e["cause"].get("quote") or "", evidence_url=e["cause"].get("url"), changes=changes))
    return sorted(out, key=lambda x: x["filed"], reverse=True)[:limit]
