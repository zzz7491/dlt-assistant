"""DLT structure diagnostics and one-ticket walk-forward simulation."""
import json
import random
from contextvars import ContextVar
from contextlib import contextmanager
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

SNAPSHOTS = Path(__file__).resolve().parents[1] / "public/data/published_recommendations.json"
POLICY = ("允许前区全小、全大、全奇、全偶、同区集中、同尾、两组连号、二连、三连、四连、五连及后区连号。禁止按区分配名额。"
          "依据给出的统计证据选取，不得纯随机。不得因间距小而拆散候选，不要求均匀分布，也不强制凑连号或补齐历史比例。"
          "结构频率仅用于检查选择偏差，不能推断下一期。")


def ticket(row):
    result = []
    for zone, size, limit in (("front", 5, 35), ("back", 2, 12)):
        nums = row[zone]
        if isinstance(nums, str):
            nums = json.loads(nums)
        if (len(nums) != size or len(set(nums)) != size
                or any(type(n) is not int or not 1 <= n <= limit for n in nums)):
            raise ValueError(zone)
        result.append(tuple(sorted(nums)))
    return tuple(result)


def features(pair, previous=()):
    front, back = pair
    runs = Counter(n - i for i, n in enumerate(front))
    longest = max(runs.values())
    return {
        "run2": longest >= 2, "run3": longest >= 3, "run4": longest >= 4,
        "run5": longest == 5, "two_groups": sum(v >= 2 for v in runs.values()) >= 2,
        "back_run": back[1] == back[0] + 1,
        "same_tail": len({n % 10 for n in front}) < 5,
        "odd": sum(n % 2 for n in front), "large": sum(n >= 18 for n in front),
        "sum": sum(front), "span": front[-1] - front[0],
        "cluster": max(Counter((n-1)//12 for n in front).values()),
        "repeat": len(set(front) & set(previous)) if previous else None,
        "neighbor": sum(any(abs(n-p) == 1 for p in previous) for n in front) if previous else None,
    }


def profile(rows):
    counts = defaultdict(Counter)
    for row in rows:
        for key, value in row.items():
            if value is not None:
                counts[key][str(int(value))] += 1
    return {"n": len(rows), "histogram": dict(counts)}


ACTIVE_REVIEW = ContextVar("dlt_review", default=None)


def preflight(history, target, path=SNAPSHOTS):
    """Use verified frozen picks and the latest settled draw, before any candidate."""
    from .publisher import snapshot_hash

    draws = {int(d["issue"]): ticket(d) for d in history}
    latest = max(draws)
    from .recommendations import next_issue
    if int(history[-1]["issue"]) != latest or int(target) != next_issue(latest, history[-1].get("date")):
        raise ValueError("not the next DLT issue")
    for prior, current in zip(history, history[1:]):
        if (int(prior["issue"]) >= int(current["issue"]) or
                prior.get("date") and current.get("date") and prior["date"] >= current["date"]):
            raise ValueError("unordered DLT history")
    if latest >= int(target) or len(draws) != len(history):
        raise ValueError("DLT target/history mismatch")
    frozen = {}
    for s in json.loads(path.read_text(encoding="utf-8"))["items"]:
        i = int(s["issue"])
        if i not in draws:
            continue
        if i in frozen or snapshot_hash(s) != s.get("snapshot_hash"):
            raise ValueError(f"invalid DLT snapshot {i}")
        frozen[i] = s
    snapshot = frozen.get(latest)
    if snapshot is None:
        # The writeback failure prevented any official 27001 publication.
        # Resume at 27002 without fabricating a settled pick or relaxing future gates.
        if (latest, int(target)) != (27001, 27002) or 26150 not in frozen:
            raise ValueError(f"missing DLT snapshot {latest}")
        fh = bh = None
        distances = {}
        summary = ["第27001期漏发正式推荐，无锁定单注可结算。"]
    else:
        single = ticket(snapshot["numbers"])
        actual = draws[latest]
        fh, bh = hits(single, actual)
        distances = {str(n): min(abs(n-m) for m in single[0]) for n in actual[0]}
        summary = [f"第{latest}期锁定主推前区命中{fh}个，后区命中{bh}个。"]
    ids = sorted(i for i in frozen if frozen[i]["primary_strategy"].startswith("F-"))[-30:]
    picks = [features(ticket(frozen[i]["numbers"])) for i in ids]
    results = [features(draws[i]) for i in ids]
    if ids:
        summary.append(f"近{len(ids)}期已结算F主推与同期实际对照（期数）：")
        for key, label in (("run2", "前区连号"), ("run3", "三连及以上"),
                           ("same_tail", "同尾"), ("back_run", "后区连号")):
            a, b = (sum(row[key] for row in rows) for rows in (picks, results))
            summary.append(f"{label}推荐{a}、实际{b}。")
    summary.append("只检查选择偏差，不根据上期得失追补或排斥号码。")
    from .dlt_weights import scorecard
    scored_draws = draws if snapshot else {i: draw for i, draw in draws.items() if i != latest}
    scores = scorecard(scored_draws, path.parent)
    return {"scorecard": scores, "version": "math-v2", "issue": str(latest), "target": str(target),
            "snapshot_hash": snapshot["snapshot_hash"] if snapshot else None, "front_hits": fh,
            "back_hits": bh, "distances": distances, "text": "".join(summary)}


@contextmanager
def reviewed(history, target, folder=Path("reports/dlt_reviews"), path=SNAPSHOTS):
    review = preflight(history, target, path)
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / (str(int(target)) + ".json")
    locked = any(str(s["issue"]) == str(target) for s in
                 json.loads(path.read_text(encoding="utf-8"))["items"])
    if not locked:
        try:
            from .dlt_back_shadow import observe
            review["back_shadow"] = observe(history, target, folder)
        except Exception as exc:
            print("::warning::DLT rear shadow unavailable", type(exc).__name__)
        atomic_json(review, dest)
    print("DLT review before selection", review["text"])
    token = ACTIVE_REVIEW.set(review)
    try:
        yield review
        if not locked:
            atomic_json(review, dest)
    finally:
        ACTIVE_REVIEW.reset(token)


def hits(pair, draw):
    return [len(set(a).intersection(b)) for a, b in zip(pair, draw)]


def weight(results):
    # Shrink the latest 30 equal-stake hit totals toward the random expectation.
    recent = results[-30:]
    baseline = 25/35 + 4/12
    return (sum(map(sum, recent)) + 20 * baseline) / (len(recent) + 20)


def shadow_leader(rounds):
    """Select from prior rounds only. Reversible, never changes production."""
    if len(rounds) < 100:
        return "F"
    recent = rounds[-100:]
    for sample in (recent[:50], recent[50:]):
        scores = {k: sum(sum(r[k]) for r in sample) for k in ("challenger", "F", "random")}
        if scores["challenger"] <= max(scores["F"], scores["random"]):
            return "F"
    return "challenger"


def experiment(draws, recs):
    """Only idx 0, strictly earlier dates. Learn AFTER scoring each round."""
    actual = {}
    for d in draws:
        issue = int(d["issue"])
        if issue in actual:
            raise ValueError("duplicate draw")
        actual[issue] = (date.fromisoformat(d["date"]), ticket({
            k: [int(d[f"{k}{i+1}"]) for i in range(n)]
            for k, n in (("front", 5), ("back", 2))}))
    candidates = defaultdict(dict)
    skipped = 0
    for r in recs:
        try:
            i = int(r["target_issue"])
            k = r["strategy"].split("-")[0]
            if i not in actual or int(r["idx"]) or k not in tuple("ABCDEF") or "纯随机" in r["strategy"]:
                continue
            if date.fromisoformat(r["date"]) >= actual[i][0]:
                skipped += 1
                continue
            pair = ticket(r)
        except (ValueError, TypeError, KeyError, AttributeError):
            skipped += 1
            continue
        if k in candidates[i]:
            raise ValueError("duplicate candidate")
        candidates[i][k] = pair

    history, shapes, matched = defaultdict(list), defaultdict(list), defaultdict(list)
    rounds, all_shapes = [], []
    previous = ()
    last_date = date.min
    for i, (day, draw) in sorted(actual.items()):
        if day <= last_date:
            raise ValueError("non-monotone dates")
        last_date = day
        current = features(draw, previous)
        all_shapes.append(current)
        pool = candidates.get(i, {})
        if "F" in pool and len(pool) > 1:
            weights = {k: weight(history[k]) for k in sorted(pool)}
            chosen = max(weights, key=lambda k: (weights[k], k == "F"))
            rng = random.Random(f"dlt-v2/{i}")
            control = (rng.sample(range(1, 36), 5), rng.sample(range(1, 13), 2))
            leader = shadow_leader(rounds)
            rounds.append({"issue": str(i), "shadow_leader": leader,
                           "shadow_hits": hits(pool[chosen if leader == "challenger" else "F"], draw), "weights": weights, "chosen": chosen,
                           "challenger": hits(pool[chosen], draw), "F": hits(pool["F"], draw),
                           "random": hits(control, draw)})
            shapes["challenger"].append(features(pool[chosen], previous))
            matched["challenger"].append(current)
        for k, pair in pool.items():
            history[k].append(hits(pair, draw))
            shapes[k].append(features(pair, previous))
            matched[k].append(current)
        previous = draw[0]
    totals = {k: [sum(r[k][z] for r in rounds) for z in (0, 1)]
              for k in ("challenger", "F", "random")}
    leader = shadow_leader(rounds)
    status = "observe" if len(rounds) < 100 else ("review_only" if leader == "challenger" else "reject")
    board = performance(actual, candidates, skipped)
    return {"performance": board, "version": "structure-v2", "production_write": False,
            "next_shadow_leader": leader, "through": str(max(actual)), "excluded": skipped,
            "all": profile(all_shapes), "recent100": profile(all_shapes[-100:]),
            "strategies": {k: {"picks": profile(v), "draws": profile(matched[k]),
                               "recent30": profile(v[-30:]), "matched30": profile(matched[k][-30:])}
                           for k, v in shapes.items()},
            "rounds": rounds, "totals": totals, "status": status}


def performance(actual, candidates, skipped):
    ids = sorted(actual)
    ledger = {i: {k: hits(p, actual[i][1]) for k, p in candidates[i].items()}
              for i in sorted(candidates) if candidates[i]}

    def summary(window):
        result = {}
        for k in "ABCDEF":
            rows = [ledger[i][k] for i in window if k in ledger.get(i, {})]
            result[k] = [len(rows), sum(t[0] for t in rows), sum(t[1] for t in rows)]
        return result

    windows = {str(w): summary(ids[-w:]) for w in (10, 30, 50, 100)}
    # A block starts with the first eligible forecast, not the first historical draw.
    observed = ids[ids.index(min(ledger)):] if ledger else []
    blocks = [{"start": str(observed[j]), "end": str(observed[j+29]),
               "scores": summary(observed[j:j+30])}
              for j in range(0, len(observed)-29, 30)]
    missing = [k for k in "ABCDEF" if k not in ledger.get(ids[-1], {})]
    silent = [k for k,v in windows["10"].items() if v == [10, 0, 0]]
    return {"through": str(ids[-1]), "windows": windows, "blocks": blocks, "silent": silent,
            "ledger": {str(i): row for i, row in ledger.items()}, "missing": missing, "excluded": skipped,
            "automatic_promotion": False}


def diagnose(report):
    alerts = []
    for name, data in report["strategies"].items():
        picks, draws = data["recent30"], data["matched30"]
        n = picks["n"]
        if n < 15:
            continue
        for feature in ("run2", "back_run", "same_tail", "two_groups", "run3"):
            a, b = [p["histogram"][feature].get("1", 0) for p in (picks, draws)]
            if abs(a-b) >= 0.25*n or (a == 0 and b >= 4):
                alerts.append({"strategy": name, "feature": feature,
                               "periods": n, "picks": a, "draws": b})
    return alerts


def refresh(draws, recs, path):
    """Rebuild from source, validate before atomic replacement. No D1 writes."""

    report = experiment(draws, recs)
    rounds = report["rounds"]
    if not rounds:
        raise ValueError("incomplete replay")
    report["alerts"] = diagnose(report)
    # Structural checks against malformed state; keep the last known good report.
    if path.exists():
        try:
            prior = json.loads(path.read_text(encoding="utf-8"))
            last, count = int(prior["through"]), len(prior["rounds"])
        except (ValueError, KeyError, TypeError):
            print("::warning::Rebuilding unreadable DLT structure report")
        else:
            if last > int(report["through"]) or count > len(rounds):
                raise ValueError("source regression")
    board = report["performance"]
    board["alerts"] = report["alerts"]
    board["upgrade"] = "hold"
    if (len(rounds) >= 100 and report["status"] == "review_only" and not board["missing"]
            and not board["alerts"] and not board["silent"]):
        board["upgrade"] = "manual_review"
    atomic_json(report, path)
    return {"performance": board, "status": report["status"], "rounds": len(rounds),
            "excluded": report["excluded"], "alerts": report["alerts"]}


def atomic_json(report, path):
    from tempfile import NamedTemporaryFile

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
            tmp = Path(f.name)
            json.dump(report, f, ensure_ascii=False, sort_keys=True, indent=2)
        if json.loads(tmp.read_text(encoding="utf-8")) != report:
            raise ValueError("report verification failed")
        tmp.replace(path)
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)
