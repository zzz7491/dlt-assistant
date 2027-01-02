"""Observe rear pairs without voting in production."""
from collections import Counter
from datetime import datetime, timezone
from itertools import combinations
import json


def predict(rows):
    """Use only settled draws. Keep every tie to score fractional hits."""
    if len(rows) < 51:
        return {}
    result = {}
    for mode in ("front", "joint"):
        def distance(j):
            total = 0
            for i in range(1, 11):
                a, b = rows[-i], rows[j-i]
                total += 288 * sum((x-y)**2 for x,y in zip(a[0], b[0]))
                if mode == "joint":
                    total += 6125 * sum((x-y)**2 for x,y in zip(a[1], b[1]))
            return total

        nearest = sorted(range(10, len(rows)-10), key=distance)[:30]
        votes = Counter(n for j in nearest for n in rows[j][1])
        pairs = list(combinations(range(1, 13), 2))
        scores = [votes[a]+votes[b] for a,b in pairs]
        best = max(scores)
        result[mode] = [p for p,s in zip(pairs,scores) if s == best]
    return result


def observe(history, target, folder):
    ordered = sorted(history, key=lambda r: int(r["issue"]))
    rows = [(sorted(r["front"]), sorted(r["back"])) for r in ordered]
    last = str(ordered[-1]["issue"])
    prior = folder / (last + ".json")
    settled = {}
    if prior.exists():
        prev = json.loads(prior.read_text(encoding="utf-8"))
        saved = prev.get("back_shadow") or {}
        if (saved.get("version") == 1 and str(prev.get("target")) == last
                and len(ordered) > 1 and saved.get("cutoff") == str(ordered[-2]["issue"])
                and datetime.fromisoformat(saved["created_at"]) < datetime.fromisoformat(
                    ordered[-1]["date"] + "T20:00:00+08:00")):
            for mode, pairs in saved["pairs"].items():
                hits = [len(set(pair).intersection(rows[-1][1])) for pair in pairs]
                settled[mode] = {"hits": sum(hits)/len(hits),
                                 "both": hits.count(2)/len(hits)}
    pairs = {mode: [list(pair) for pair in choices]
             for mode, choices in predict(rows).items()}
    return dict(version=1, cutoff=last, target=str(target), settled=settled,
                pairs=pairs, created_at=datetime.now(timezone.utc).isoformat())
