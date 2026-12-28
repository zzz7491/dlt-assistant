"""DLT: scores for the last ten settled issues; never use future tickets."""
import json
from pathlib import Path

from .dlt_structure import hits, ticket

ZONES = ("front", "back")
SIZES = (5, 2)
BASE = (5/35, 2/12)
WINDOW = 10


def read(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def scorecard(draws, folder):
    """Merge lagging D1 export with the just-settled stored candidates by issue."""
    ids = sorted(draws)[-WINDOW:]
    latest = ids[-1]
    records = {k: {} for k in "ABCDEF"}
    saved = read(folder / "strategy_reviews.json", {})
    pending = read(folder / "recommendations.json", [])
    for s in (saved.get("strategies") or []) if isinstance(saved, dict) else []:
        if not isinstance(s, dict) or "纯随机" in str(s.get("strategy")):
            continue
        k = str(s.get("strategy")).split("-")[0]
        if k not in records or not isinstance(s.get("recent"), list):
            continue
        for row in s["recent"]:
            try:
                i = int(row["issue"])
                scores = [float(row["hits"]), float(row["hits_sub"])]
                if i in ids and all(0 <= v <= n for v, n in zip(scores, SIZES)):
                    records[k][i] = scores
            except (KeyError, TypeError, ValueError):
                continue
    for row in pending if isinstance(pending, list) else []:
        try:
            k = row["strategy"].split("-")[0]
            if k in records and int(row["target_issue"]) == latest and not int(row["idx"]):
                if "纯随机" not in row["strategy"]:
                    records[k][latest] = hits(ticket(row), draws[latest])
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    result = {}
    for k, series in records.items():
        n = len(series)
        rates = [sum(v[z] for v in series.values()) / size for z, size in enumerate(SIZES)]
        result[k] = {"n": n, "latest_hits": series.get(latest),
                     "accuracy": [v/n if n else None for v in rates],
                     "adjusted": [(v + WINDOW * base) / (n + WINDOW)
                                  for v, base in zip(rates, BASE)]}
    return result


def blend(views, proposal, scores):
    """Each family votes once. AI receives one average vote, F never votes for itself."""
    offers = {}
    for row in views:
        k = row["strategy"].split("-")[0]
        if k in tuple("ABCDE"):
            offers.setdefault(k, ticket(row))
    if len(offers) < 2:
        raise ValueError("insufficient strategies")
    model = ticket(proposal)
    result, evidence = {}, {}
    for z, zone in enumerate(ZONES):
        total = sum(scores[k]["adjusted"][z] for k in offers)
        weights = {k: scores[k]["adjusted"][z]/total for k in offers}
        # An AI proposal can reinforce any number. It cannot fabricate a second vote.
        support = {}
        for k, pair in offers.items():
            for number in pair[z]:
                support[number] = support.get(number, 0) + weights[k]
        for number in model[z]:
            support[number] = support.get(number, 0) + 1/len(offers)
        ranked = sorted(support, key=lambda x: (-support[x], x not in model[z], x))
        kept = sorted(ranked[:SIZES[z]])
        result[zone] = kept
        evidence[zone] = {"weights": weights, "support": {str(n): s for n, s in support.items()},
                          "overlap": {k: len(set(kept) & set(v[z])) for k, v in offers.items()}}
    return result, evidence
