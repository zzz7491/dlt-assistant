"""大乐透统计候选与 AI 综合。形态仅供描述，不强制分区、奇偶或大小比例。"""
from __future__ import annotations

import random
from typing import Any

# 策略标识 -> 中文标签（供报告与推荐记录使用）
STRATEGY_LABELS: dict[str, str] = {
    "A": "均衡统计型",
    "B": "冷热组合型",
    "C": "AI智能型",
    "D": "综合评分型",
    "E": "走势AI型",
    "F": "综合AI型",
}


def _norm(d: dict[int, float]) -> dict[int, float]:
    s = sum(d.values()) or 1.0
    return {k: v / s for k, v in d.items()}


def _ranked(analysis, zone, count, cold=False):
    """Rank all numbers by evidence. No quotas or randomized tie breaking."""
    overall = _norm(analysis[zone + "_freq"])
    recent = _norm(analysis[zone + "_recent_freq"])
    omission = _norm(analysis[zone + "_cur_omit"])
    def score(n):
        if cold:
            # A number can rank highly by recent activity OR long absence.
            return (0.6 * recent[n] + 0.4 * omission[n], overall[n])
        return (0.5 * overall[n] + 0.5 * recent[n], recent[n])
    return sorted(sorted(overall, key=score, reverse=True)[:count])


def _strategy_balanced(analysis, cfg, rng):
    """A balances long and short observations, never the shape of the ticket."""
    return {"front": _ranked(analysis, "front", 5), "back": _ranked(analysis, "back", 2)}


def _strategy_hotcold(analysis, cfg, rng):
    """B combines short-term activity and current omission without quotas."""
    return {"front": _ranked(analysis, "front", 5, True),
            "back": _ranked(analysis, "back", 2, True)}


def _top_items(d: dict, n: int) -> list[dict[str, Any]]:
    items = [(k, v) for k, v in (d or {}).items() if isinstance(k, int)]
    return [
        {"number": k, "value": v}
        for k, v in sorted(items, key=lambda kv: (-kv[1], kv[0]))[:n]
    ]


def _strategy_ai(analysis: dict[str, Any], cfg: dict[str, Any],
                 recent_issues: list[dict[str, Any]] | None = None,
                 target_issue: str | None = None) -> dict[str, Any] | None:
    """C AI智能型：LLM 基于与 A/B 相同的统计口径直接出号。

    统计口径与 _strategy_balanced/_strategy_hotcold 同源：
    analyzer.analyze() 的 hot/cold + *_recent_freq
    （config/settings.yaml recent_window: 50，即近50期）+ 遗漏。
    无密钥或调用失败 → None（调用方跳过 C，不出号）。
    """
    from .common import ai_pick

    summary = {
        "game": "dlt",
        "front_hot": [k for k, _ in analysis.get("front_hot", [])][:10],
        "front_cold": [k for k, _ in analysis.get("front_cold", [])][:8],
        "back_hot": [k for k, _ in analysis.get("back_hot", [])][:5],
        "back_cold": [k for k, _ in analysis.get("back_cold", [])][:4],
        "front_recent_freq_top10": _top_items(analysis.get("front_recent_freq"), 10),
        "back_recent_freq_top5": _top_items(analysis.get("back_recent_freq"), 5),
        "front_omit_top10": _top_items(analysis.get("front_cur_omit"), 10),
        "back_omit_top5": _top_items(analysis.get("back_cur_omit"), 5),
        "last_10": [
            {
                "issue": str(it.get("issue")),
                "front": list(it.get("front") or []),
                "back": list(it.get("back") or []),
            }
            for it in (recent_issues or [])[-10:]
        ],
    }
    numbers = ai_pick.pick("dlt", target_issue, summary)
    if numbers is None:
        return None
    return {"front": numbers["front"], "back": numbers["back"]}


def _strategy_trend(recent_issues: list[dict[str, Any]] | None = None,
                    target_issue: str | None = None) -> dict[str, Any] | None:
    """E 走势AI型：AI 看最近30期走势图数据直接研判出号（2026-10-22 用户指令）。

    输入为 src/common/trend_data.ball_trend 的走势图文本形态（逐期开奖、
    和值/跨度曲线、前后区出号条），不用热冷/遗漏统计口径。
    无密钥或调用失败 → None（调用方跳过 E，失败则跳过该策略）。
    """
    from .common import ai_pick, trend_data

    rows = [it for it in (recent_issues or []) if it.get("front")]
    if len(rows) < 10:
        return None
    trend = trend_data.ball_trend(
        [(list(it["front"]), list(it["back"])) for it in rows],
        range(1, 36), range(1, 13),
    )
    numbers = ai_pick.pick_trend("dlt", target_issue, trend)
    if numbers is None:
        return None
    return {"front": numbers["front"], "back": numbers["back"]}


def _strategy_scored(analysis: dict[str, Any], cfg: dict[str, Any], rng: random.Random,
                     stats: dict[str, Any] | None = None) -> dict[str, Any]:
    """D ranks the entire field by number score. Structure is descriptive only."""
    from .scorer import calculate_number_score, calculate_combination_score, normalize_score

    w_cfg = (cfg.get("recommend") or {}).get("weights") or {}
    num_w = w_cfg.get("number")
    combo_w = w_cfg.get("combo")
    stats = stats or {}
    overlap = stats.get("overlap")
    temperature = stats.get("temperature") or {}
    missing_cycle = stats.get("missing_cycle") or {}
    structure = stats.get("structure")
    prev_issue = stats.get("prev_issue") or {}
    prev_front = prev_issue.get("front")
    prev_back = prev_issue.get("back")
    prev_front_set = set(prev_front or [])
    prev_back_set = set(prev_back or [])

    def pool_scores(pmin: int, pmax: int, kind: str) -> list[dict[str, Any]]:
        scored: list[dict[str, Any]] = []
        for n in range(pmin, pmax + 1):
            s = calculate_number_score(
                n,
                (temperature.get(kind) or {}).get(n, {}),
                (missing_cycle.get(kind) or {}).get(n, {}),
                overlap,
                is_previous=(n in prev_front_set) if kind == "front" else (n in prev_back_set),
                weights=num_w, zone=kind,
            )
            scored.append(s)
        scored.sort(key=lambda x: x["score_total"], reverse=True)
        return scored

    front_top = pool_scores(1, 35, "front")[:5]
    back_top = pool_scores(1, 12, "back")[:2]
    combo = {"front": sorted(s["number"] for s in front_top),
             "back": sorted(s["number"] for s in back_top)}
    total = normalize_score(sum(s["score_total"] for s in front_top + back_top) / 7)
    cs = calculate_combination_score(combo, overlap, structure, stats.get("sum_span"),
                                     prev_front, prev_back, weights=combo_w)
    ffactors = {s["number"]: s["factors"] for s in front_top}
    bfactors = {s["number"]: s["factors"] for s in back_top}

    def mean_factor(key: str) -> float:
        vals = [ffactors[n][key] for n in combo["front"]] + [bfactors[n][key] for n in combo["back"]]
        return round(sum(vals) / len(vals), 2) if vals else 0.0

    return {
        "front": combo["front"],
        "back": combo["back"],
        "model_version": "D-number-v3",
        "score_total": total,
        "factors": cs["factors"],
        "basis": {
            "heat": mean_factor("heat"),
            "missing": mean_factor("missing"),
            "trend": mean_factor("trend"),
            "inherit": mean_factor("inherit"),
            "structure": cs["factors"],
        },
    }


_STRATEGY_FUNCS = {
    "A": _strategy_balanced,
    "B": _strategy_hotcold,
    "D": _strategy_scored,
}


def recommend(analysis: dict[str, Any], cfg: dict[str, Any],
              stats: dict[str, Any] | None = None,
              recent_issues: list[dict[str, Any]] | None = None,
              target_issue: str | None = None) -> dict[str, list[dict[str, Any]]]:
    """生成 A/B/C(/D) 策略的娱乐推荐，返回 {策略键: [组合, ...]}。

    stats（C-1 四因素统计 + prev_issue）非空时追加 D 综合评分策略；
    为 None 时行为与旧版完全一致（A/B/C），向后兼容。

    C 为 AI智能型：LLM 出号。无密钥或调用失败时该键返回空列表，
    调用方 scheduler.py 已做 `if not combos: continue` 跳过。
    """
    per = cfg["recommend"].get("combos_per_strategy", 1)
    seed = cfg["recommend"].get("seed")
    rng = random.Random(seed)
    out: dict[str, list[dict[str, Any]]] = {}
    for key in ("A", "B"):
        combos = [_STRATEGY_FUNCS[key](analysis, cfg, rng) for _ in range(per)]
        out[key] = combos
    ai_combo = _strategy_ai(analysis, cfg, recent_issues=recent_issues,
                            target_issue=target_issue)
    out["C"] = [ai_combo] if ai_combo else []
    trend_combo = _strategy_trend(recent_issues, target_issue)
    out["E"] = [trend_combo] if trend_combo else []
    if stats is not None:
        d_combo = _STRATEGY_FUNCS["D"](analysis, cfg, rng, stats)
        out["D"] = [d_combo] if d_combo else []  # 统计缺失时 D 不出号，调用方跳过
    # F-综合AI型（2026-10-22 用户定版）：五家号码喂 AI 合成唯一一注，
    # 它即本期唯一推荐（publisher 侧强制 primary）。失败 → 空（回退融合主推荐）。
    views = [
        {"strategy": f"{k}-{STRATEGY_LABELS[k]}", "front": c["front"], "back": c["back"]}
        for k in ("A", "B", "C", "D", "E")
        for c in (out.get(k) or [])
    ]
    synth = None
    if len(views) >= 2:
        from .dlt_structure import ACTIVE_REVIEW
        review = ACTIVE_REVIEW.get()
        if review and review["target"] != str(target_issue):
            raise ValueError("stale DLT review")
        try:
            from .common import ai_pick as _ai_pick
            r = _ai_pick.synthesize("dlt", str(target_issue or ""), views,
                                    guidance=(review or {}).get("text"))
        except Exception as exc:
            print("DLT synthesis unavailable", type(exc).__name__)
            r = None
        if r and review:
            from .dlt_weights import blend
            synth, evidence = blend(views, r, review["scorecard"])
            def pairs(pick):
                nums = set(pick["front"])
                return sorted(n for n in nums if n + 1 in nums)
            # Each integer is the smaller member of an adjacent pair.
            evidence["front_pairs"] = {
                "inputs": [pairs(v) for v in views],
                "proposal": pairs(r), "weighted": pairs(synth),
            }
            review["decision"] = {"method": "weighted-v1", "proposal": r,
                                  "result": synth, "evidence": evidence, "inputs": views}
        elif r:
            synth = {"front": r["front"], "back": r["back"]}
    out["F"] = [synth] if synth else []
    return out
