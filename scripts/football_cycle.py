"""Generate the public traditional-football-lottery analysis artifact."""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.football.engine import build_plan, freeze_existing_recommendation, settle

SOURCE = ROOT / "data/football/current_issue.json"
OUTPUT = ROOT / "public/data/football/current.json"
ARCHIVE = ROOT / "data/football/archive.json"
REVIEWS_OUT = ROOT / "public/data/football/reviews.json"


def _read(path: Path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def _atomic_write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def evidence(plan: dict) -> dict[str, str]:
    uncertain = [row for row in plan["matches"] if len(row["sfc_choices"]) == 2]
    r9_orders = plan["plans"]["ren9"]["orders"]
    dynamic_rows = [row for row in plan["matches"] if row.get("dynamics")]
    if dynamic_rows:
        coverage = (
            f"本期{len(dynamic_rows)}/14场已有市场、排名、主客场、近期状态、"
            "休息天数与交锋记录参与计算；伤停尚无结构化可靠来源，不参与计算。"
        )
    else:
        coverage = "本期14场均有市场、排名和主客场三类可核验输入；尚无可靠来源的近期状态、伤停、休息天数和交锋数据不参与计算。"
    return {
        "schedule": f'第{plan["issue"]}期共14场，停售时间{plan["sale_end"]}，场次身份已与官方公告固定。',
        "factor_method": "程序先综合市场相对概率、同联赛排名差和主客场保守先验，再用结果差距衡量分歧；这些是辅助比较，不是真实胜率。",
        "factor_coverage": coverage,
        "sfc_cover": "14场方案对分歧最大的5场采用双选，其余采用单选；共展开32注，基本金额64元。",
        "sfc_uncertain": "重点防范场次：" + "、".join(f'{r["order"]}场{r["home"]}vs{r["away"]}' for r in uncertain) + "。",
        "r9_scope": "任选九只保留相对置信差更清晰的9场：" + "、".join(str(order) for order in r9_orders) + "场。",
        "risk": "足球赛果受阵容、临场状态和突发事件影响；指数会变化，任何方案均不保证中奖，停售前应复核官方场次调整。",
    }


def _fallback_ai(plan: dict, review: dict | None = None) -> dict:
    facts = evidence(plan)
    return {
        "status": "pending",
        "title": "AI 深度解读将在在线分析完成后更新",
        "sections": {
            "overview": "当前先展示已核验赛程和程序化概率换算结果，在线 AI 尚未完成本期综合解读。",
            "sfc_reason": facts["sfc_cover"] + facts["sfc_uncertain"],
            "r9_reason": facts["r9_scope"] + facts["factor_method"],
            "risk": facts["risk"],
            **({"review": "赛果已录入，AI复盘将在在线分析完成后更新。"} if review and review.get("status") == "completed" else {}),
        },
    }


def _ai_fallback_notice(reason: str) -> None:
    """Surface AI fallback reasons in the log AND as a job annotation.

    Step logs need authentication to download, but workflow-command
    annotations are readable through the public API, which is how AI
    failures get diagnosed from outside the runner.
    """
    print("football_ai_fallback: " + reason)
    safe = reason.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    print(f"::warning title=football_ai_fallback::{safe}")


def _base_allowed(base: str) -> bool:
    # Same allowlist as scripts/ai_cycle.py: OpenRouter, the owner's
    # Cloudflare-Tunnel endpoint, the owner's authenticated public relay
    # (ai.mootlsv.com — added to ai_cycle.py 2026-11-01, synced here
    # 2026-12-06 after the football copy was found stranded without it),
    # or the owner's Mac over Tailscale Serve
    # (mingmac-studio.<tailnet>.ts.net). Keeps the API key from ever being
    # sent to an arbitrary endpoint.
    if base in ("https://openrouter.ai/api/v1", "https://ai.585351.xyz/v1", "https://ai.mootlsv.com:9443/v1"):
        return True
    return bool(re.fullmatch(r"https://mingmac-studio\.[a-z0-9-]+\.ts\.net/v1", base or ""))


def _request_ai(plan: dict, review: dict | None = None) -> dict:
    key = os.getenv("DLT_AI_API_KEY", "").strip()
    base = os.getenv("DLT_AI_BASE_URL", "").strip()
    route = os.getenv("DLT_AI_MODEL", "").strip()
    # Route policy (owner decision, 2026-10-22 full-local switch; the
    # football path was missed in that migration and fixed 2026-10-23):
    # accept the OpenRouter base or the owner's own Ollama endpoint —
    # the same allowlist as scripts/ai_cycle.py. The ":free" route rule
    # only applies to OpenRouter; the local base serves DLT_AI_MODEL as-is.
    local = _base_allowed(base) and base != "https://openrouter.ai/api/v1"
    if not key or not _base_allowed(base) or not route:
        _ai_fallback_notice(
            "config: "
            + ", ".join(
                name
                for name, bad in (
                    ("key-missing", not key),
                    ("base-mismatch", not _base_allowed(base)),
                    ("route-missing", not route),
                )
                if bad
            )
        )
        return _fallback_ai(plan, review)
    if not local and route != "openrouter/free" and not route.endswith(":free"):
        _ai_fallback_notice("config: route-not-free")
        return _fallback_ai(plan, review)
    import requests

    facts = evidence(plan)
    fields = ["overview", "sfc_reason", "r9_reason", "risk"]
    if review and review.get("status") == "completed":
        fields.append("review")
        facts["review_result"] = (
            f'冻结方案赛后核验：14场覆盖命中{review["sfc_hits"]}/14，'
            f'任选九命中{review["ren9_hits"]}/9。只允许解释事前取舍，不得事后改号。'
        )
    prompt = (
        "你是传统足彩14场与任选九的数据分析助手。只根据给定证据做中文综合评审，不能补造球队新闻、伤停、走势或概率，"
        "不能承诺中奖。AI的作用是综合市场、排名、主客场和不确定性，解释覆盖取舍和风险，不得把模型相对概率冒充真实胜率。"
    )
    schema = {
        "type": "json_schema",
        "json_schema": {
            "name": "football_analysis",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {name: {"type": "string", "minLength": 20, "maxLength": 500}
                               for name in fields},
                "required": fields,
                "additionalProperties": False,
            },
        },
    }
    # Attempt chain (all free routes). The first candidate historically
    # works with reasoning explicitly disabled; the router and the other
    # named models must NOT receive "reasoning: {enabled: false}" —
    # some routed endpoints mandate reasoning and reject the request
    # with HTTP 400 (observed 2026-10-15). Extra candidates also spread
    # the per-model daily free quota (HTTP 429 free-models-per-day).
    if local or route != "openrouter/free":
        attempts = [(route, True, 2400)]
        # Local-route model fallback (2026-12-06): the configured route
        # name is a repository secret last set for the retired
        # qwen3.6 model; after the Qwen4 cutover the owner's gateway /
        # Ollama answers it with HTTP 404 "model not found", which left
        # every football AI section pending. On the local route, if the
        # configured name fails, retry once with the current production
        # local model name. The proper long-term fix is updating the
        # DLT_AI_MODEL secret; this keeps the cycle self-healing until
        # then, exactly like the multi-attempt free-route chain below.
        # The fallback gets a much larger token budget: Qwen4 is a
        # reasoning model, and at 2400 tokens its first real run spent
        # the whole budget before emitting any JSON ("AI response did
        # not contain a JSON object"); ai_cycle's per-section calls on
        # the same model succeed with headroom to spare.
        if local and route != "qwen4:35b-a3b-local":
            attempts.append(("qwen4:35b-a3b-local", True, 8000))
    else:
        attempts = [
            ("dots-studio/dots-3-note-preview:free", True, 2400),
            ("openrouter/free", False, 4000),
            ("google/gemma-4-31b-it:free", False, 4000),
            ("nvidia/nemotron-3-super-120b-a12b:free", False, 4000),
        ]
    failures = []
    for model, disable_reasoning, max_tokens in attempts:
        try:
            payload = {
                "model": model,
                "temperature": 0,
                "max_tokens": max_tokens,
                "response_format": schema,
                "messages": [
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": json.dumps(facts, ensure_ascii=False)},
                ],
            }
            if not local:
                payload["provider"] = {"require_parameters": True}
            if disable_reasoning:
                payload["reasoning"] = {"enabled": False}
            headers = {"Authorization": "Bearer " + key}
            if local:
                # The local endpoint sits behind Cloudflare, which rejects
                # the default python-requests UA (same handling as ai_cycle).
                headers["User-Agent"] = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            response = requests.post(
                base + "/chat/completions",
                headers=headers,
                json=payload,
                timeout=300 if local else 90,
            )
            if response.status_code >= 400:
                raise ValueError(
                    f"HTTP {response.status_code} from {model}: "
                    + response.text[:200].replace("\n", " ")
                )
            content = response.json()["choices"][0]["message"]["content"].strip()
            # Some free endpoints wrap otherwise valid structured JSON in markdown.
            start, end = content.find("{"), content.rfind("}")
            if start < 0 or end <= start:
                raise ValueError("AI response did not contain a JSON object")
            sections = json.loads(content[start:end + 1])
            if set(sections) != set(fields):
                raise ValueError("invalid AI sections")
            if any(not isinstance(value, str) or len(value) < 20 for value in sections.values()):
                raise ValueError("invalid AI text")
            joined = " ".join(sections.values())
            assertion_text = joined
            for caution in ("不保证中奖", "不能保证中奖", "无法保证中奖", "并不保证中奖", "不作精准预测", "不能精准预测", "无法精准预测"):
                assertion_text = assertion_text.replace(caution, "")
            forbidden = ("保证中奖", "稳赚", "稳胆", "精准预测", "状态火热", "伤停名单")
            if any(word in assertion_text for word in forbidden):
                raise ValueError("unsupported AI claim")
            if re.search(r"近[0-9一二三四五六七八九十]+场|[0-9一二三四五六七八九十]+连[胜败]|历史交锋.{0,12}[胜败]", joined):
                raise ValueError("unsupported AI form claim")
            return {"status": "completed", "title": "AI 综合分析", "sections": sections}
        except (requests.RequestException, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            failures.append(type(exc).__name__ + ":" + str(exc)[:120])
            continue
    _ai_fallback_notice(" | ".join(failures))
    return _fallback_ai(plan, review)


def _refresh_issue_from_source() -> dict | None:
    """Best-effort auto-discovery of the latest issue (Phase 13).

    Any discovery failure keeps the curated issue file untouched so the
    scheduled run degrades to the previous manual behaviour. Returns
    the refreshed issue dict when discovery ran, else ``None``.

    CI note: the workflow later commits only the generated public
    files and then runs ``git pull --rebase``, which refuses to run
    with unstaged changes — a discovery-rewritten issue file (not part
    of that commit) would fail the whole run. Under CI the checked-out
    bytes are therefore restored after loading the refreshed issue
    into memory; the run itself is unaffected.
    """
    import os

    original = SOURCE.read_bytes() if SOURCE.exists() else None
    try:
        from src.football.discovery import refresh_issue_file

        status, found = refresh_issue_file(SOURCE)
        print(f"football_discovery: {status} issue={found}")
    except Exception as exc:  # discovery must never break the cycle
        print(
            "football_discovery_fallback: "
            + type(exc).__name__
            + ": "
            + str(exc)[:160]
        )
        return None
    refreshed = _read(SOURCE)
    if os.environ.get("CI") and original is not None:
        try:
            if SOURCE.read_bytes() != original:
                SOURCE.write_bytes(original)
        except OSError:
            pass
    return refreshed


def _enrich_issue_dynamics(issue: dict) -> None:
    """Best-effort per-issue team dynamics (Phase 13 step 2).

    Fetches each fixture's recent form / rest days / head-to-head from
    okooo history pages and archives them into the issue for the engine
    and the D1 team archive. Any failure leaves the issue untouched.
    """
    try:
        from src.football.dynamics import enrich_issue

        enriched = enrich_issue(issue)
        print(f"football_dynamics: enriched={enriched}/14")
    except Exception as exc:  # dynamics must never break the cycle
        print(
            "football_dynamics_fallback: "
            + type(exc).__name__
            + ": "
            + str(exc)[:160]
        )




def _matches_finished(issue_or_plan: dict) -> bool:
    """True when every match kicked off at least 3 hours ago."""
    from datetime import datetime, timedelta, timezone

    bj = timezone(timedelta(hours=8))
    kickoffs = [row["kickoff"] for row in issue_or_plan.get("matches", [])]
    if not kickoffs:
        return False
    return max(kickoffs) < (datetime.now(bj) - timedelta(hours=3)).isoformat()


def _fetch_results_for_issue(issue_number: str) -> list[str] | None:
    """Final outcomes for one issue from its okooo page (best-effort)."""
    try:
        from src.football.discovery import ISSUE_URL, _fetch, parse_issue_results

        return parse_issue_results(_fetch(ISSUE_URL.format(issue=issue_number)))
    except Exception as exc:  # results must never break the cycle
        print(
            "football_results_fallback: "
            + type(exc).__name__
            + ": "
            + str(exc)[:140]
        )
        return None


def _settle_archive_items(items: list[dict], current_issue: str) -> None:
    """Settle archived plans whose matches have finished.

    Discovery rolls to the next issue when its sale opens — usually
    BEFORE the previous issue's matches end — so settlement cannot
    rely on the current-issue path alone; past issues are settled
    here from their own okooo pages, whenever their scores appear.
    """
    for item in items:
        if item.get("issue") == current_issue:
            continue
        if (item.get("review") or {}).get("status") == "completed":
            continue
        if not _matches_finished(item):
            continue
        results = _fetch_results_for_issue(item["issue"])
        if results:
            item["review"] = {"status": "completed", **settle(item, results)}
            item["status"] = "settled"
            item["results"] = results
            print(f"football archive settled: issue {item['issue']}")


def _reviews_payload(items: list[dict]) -> dict:
    """Public settled-review history (newest first, at most 10)."""
    settled = [
        item
        for item in items
        if (item.get("review") or {}).get("status") == "completed"
    ]
    settled.sort(key=lambda item: item["issue"], reverse=True)
    reviews = []
    for item in settled[:10]:
        results = item.get("results") or []
        rows = []
        for row in item["matches"]:
            result = results[row["order"] - 1] if len(results) == 14 else None
            rows.append(
                {
                    "order": row["order"],
                    "home": row["home"],
                    "away": row["away"],
                    "result": result,
                    "primary": row["primary"],
                    "sfc_choices": row["sfc_choices"],
                    "sfc_hit": bool(result) and result in row["sfc_choices"],
                }
            )
        reviews.append(
            {
                "issue": item["issue"],
                "draw_date": item.get("draw_date"),
                "sfc_hits": item["review"]["sfc_hits"],
                "ren9_hits": item["review"]["ren9_hits"],
                "matches": rows,
            }
        )
    return {"reviews": reviews}


def main() -> None:
    issue = _refresh_issue_from_source() or _read(SOURCE)
    if issue:
        _enrich_issue_dynamics(issue)
    if not issue:
        raise SystemExit("current football issue is missing")
    plan = build_plan(issue)
    existing = _read(OUTPUT, {})
    plan = freeze_existing_recommendation(plan, existing)
    results = issue.get("results")
    if not results and _matches_finished(issue):
        # The results input was never wired up historically: finished
        # issue pages carry the final scores, so fetch them directly.
        results = _fetch_results_for_issue(issue["issue"])
    if results:
        review = {"status": "completed", **settle(plan, results)}
        plan["status"] = "settled"
        plan["results"] = results
    else:
        review = {"status": "pending"}
    same_analysis = (
        existing.get("issue") == plan["issue"]
        and [row.get("probabilities") for row in existing.get("matches", [])]
        == [row.get("probabilities") for row in plan["matches"]]
        and (existing.get("review") or {}).get("status") == review["status"]
    )
    if same_analysis and (existing.get("ai") or {}).get("status") == "completed":
        plan["ai"] = existing["ai"]
    else:
        plan["ai"] = _request_ai(plan, review)
    plan["review"] = review
    archive = _read(ARCHIVE, {"items": []})
    items = [item for item in archive["items"] if item.get("issue") != plan["issue"]]
    items.append(plan)
    _settle_archive_items(items, plan["issue"])
    _atomic_write(ARCHIVE, {"items": items[-100:]})
    _atomic_write(REVIEWS_OUT, _reviews_payload(items))

    # Public artifact intentionally excludes runtime metadata and internal identity hashes.
    public_plan = json.loads(json.dumps(plan, ensure_ascii=False))
    public_plan.pop("identity_hash", None)
    for row in public_plan.get("matches", []):
        factors = row.get("factors", {})
        factors.pop("weights", None)
        factors.pop("components", None)
    for source in public_plan.get("sources", {}).values():
        source.pop("checked_at", None)
    _atomic_write(OUTPUT, public_plan)
    print(f'football issue {plan["issue"]}: ai={plan["ai"]["status"]}, output={OUTPUT}')

    # Jingcai （竞彩足球） rides the same scheduled workflow; it is
    # fully best-effort and must never break the football pipeline.
    try:
        from scripts.jingcai_cycle import main as jingcai_main

        jingcai_main()
    except Exception as exc:
        print(f"jingcai_cycle_failed: {type(exc).__name__}: {str(exc)[:160]}")


if __name__ == "__main__":
    main()


