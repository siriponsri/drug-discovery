"""Bounded local portfolio arithmetic. No user code or network."""
import hashlib
import json
import sys

VERSION = "sensitivity-v1"
OPTIONS = [
    ("A", "Portfolio extension", 95, 80, 32, "Strategy desk", "A portfolio extension fits the current mandate. Two partner records disagree on rights coverage.", "Confirm territory and rights with counsel.", 2),
    ("B", "Partner review", 75, 88, 18, "Alliance desk", "The partner index is ready for desk review. Access to the underlying files remains unconfirmed.", "Request documented access terms.", 3),
    ("C", "Archive review", 58, 72, 8, "Records desk", "The archive is small enough for an initial screen. Date coverage is incomplete.", "Resolve missing periods and ownership.", 1)
]


def sources():
    return [dict(id=k, title=t, fit=f, readiness=r, days=d, owner=o, gap=g,
                 coverage=n, required=4, version="1", issued="2026-12-30",
                 verified="2026-12-31", rights="Synthetic, local demo and reproduction",
                 locator=f"Portfolio memo {k}, section 1",
                 excerpt=f"{e} Fit {f}/100, file readiness {r}/100, effort {d} analyst days. {n} of 4 evidence checks documented.",
                 checks=["Brief","Index","Effort record","Rights review"][:n],
                 state="Disputed" if k=="A" else "Unverified")
            for k,t,f,r,d,o,e,g,n in OPTIONS]


def digest(value):
    # JSON exported through the browser spells integral scores without a decimal.
    def canonical(x):
        if isinstance(x,dict):
            return {k:canonical(v) for k,v in x.items()}
        if isinstance(x,list):
            return [canonical(v) for v in x]
        return int(x) if isinstance(x,float) and x.is_integer() else x
    raw = json.dumps(canonical(value), sort_keys=True, separators=(",",":"),ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def numerator(row, d, f, r):
    capacity = max(0, 100 - 5 * max(0, row["days"] - d))
    return f*row["fit"] + r*row["readiness"] + (100-f-r)*capacity


def compare(rows, p):
    return sorted([dict(id=x["id"], score=numerator(x,p["days"],p["fit"],p["ready"])/100)
                   for x in rows],key=lambda x:-x["score"])


def calculate(snapshot):
    rows = snapshot["sources"]
    p = snapshot["profile"]
    by_day, sweep = [], []
    for d in range(41):
        counts = [0]*4
        for f in range(51):
            for r in range(51):
                scores = [numerator(x,d,f,r) for x in rows]
                high = max(scores)
                counts[scores.index(high) if scores.count(high)==1 else 3] += 1
        by_day.append(counts)
        sweep.append(compare(rows, {**p, "days":d}))
    return dict(baseline=compare(rows,p), by_day=by_day, sweep=sweep,
                totals=list(map(sum, zip(*by_day))), scenarios=106641)


if __name__ == "__main__":
    data = json.load(sys.stdin)
    if data["tool"] != VERSION or data["snapshot"]["sources"] != sources():
        raise ValueError("unsupported input")
    print(json.dumps(calculate(data["snapshot"])))
