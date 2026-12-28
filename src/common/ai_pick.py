"""C-AI智能型出号：LLM 基于与 A/B 相同统计口径的统计摘要直接出号。

C 策略改为接 LLM 的真 AI 出号（2026-10-20 用户指令：推荐必须全部是分析产出）。

统计口径约束（用户 2026-10-20 纠正：不许自创窗口，必须复用现有默认口径）：
- 四彩种（双色球/福彩3D/排列三/排列五）：src/{ssq,fc3d,pl3,pl5}/stats.py
  的 frequency(rows, 100) + omission(rows) —— 近100期频率 + 全量遗漏，
  与 A/B 策略 generate_picks 所用口径完全一致。本模块不定义任何窗口
  数字，只消费调用方按现有口径算好的摘要 dict。
- 大乐透：src/analyzer.analyze() 的 hot/cold + *_recent_freq
  （config/settings.yaml 的 recent_window: 50，即近50期）+ 遗漏，
  与 _strategy_balanced/_strategy_hotcold 的输入完全同源。

通道复用大乐透 AI 配置（与 scripts/ai_cycle.py 一致）：
- DLT_AI_API_KEY → 回退 OPENROUTER_API_KEY
- DLT_AI_BASE_URL → 回退 OPENROUTER_BASE_URL → https://openrouter.ai/api/v1
- DLT_AI_MODEL → 回退 deepseek/deepseek-chat
无密钥 → 返回 None（调用方跳过 C）。调用失败（重试 1 次后仍失败）
→ 返回 None。失败则跳过该策略数。

仅用 Python 标准库（urllib），不新增依赖。
"""
from __future__ import annotations

import json
import os
import time
import urllib.request
import urllib.error

BASE_URL_FALLBACK = "https://openrouter.ai/api/v1"
MODEL_FALLBACK = "deepseek/deepseek-chat"
LOCAL_MODEL_FALLBACK = "qwen4:35b-a3b-local"
TIMEOUT_SECS = 60

# 单次调用硬超时（2026-12-07，足彩 cancelled 先行缓解）：公共入口
# （pick / pick_trend / synthesize）进入时给整次调用设 CALL_BUDGET_SECS
# 的总截止，_call / _chat_text 的每次 HTTP 请求超时被剩余预算封顶，
# 单请求本身也不超过 TIMEOUT_SECS；预算耗尽即放弃本次 AI 出号返回
# None（调用方走静态路径完成本轮），不许拖住调用方整轮。背景：足彩
# 工作流 job 硬顶 12 分钟，步 8 的四彩种钩子经 Tailscale 调本地模型，
# 旧版单请求超时 100s 且多层重试叠加，慢轮次把步 8 拖过 job 上限被
# cancelled（诊断 football-cancel-diagnosis-20261207）。嵌套调用
# （pick_trend → 分段研判 → _call）共用最外层截止，不叠加预算。
CALL_BUDGET_SECS = 60
# 走势分段链独立预算（2026-12-11 实测）：本地千问 4.0 热态单段
# （约 4,900 token 走势提示词）约 26 秒，五段＋汇总约 160 秒、冷启动
# 再加约 20 秒，60 秒总预算必然在第二段后耗尽、剩余段全按缺段降级
# ——模型名修对也跑不完。主通道（大乐透工作流 60 分钟硬顶）给分段链
# 360 秒；身处四彩种钩子共享截止（DLT_LOTTERY_HOOKS_DEADLINE）时仍被
# 共享剩余封顶，不拖足彩/钩子整轮。
TREND_BUDGET_SECS = 360
# 请求级短保活（2026-12-11 Mac 本机实测）：Ollama 全局 KEEP_ALIVE=0
# （冷备定版，不改），但 OpenAI 兼容层认请求级 keep_alive——冷调用
# 24.7 秒、热调用 4.3 秒，末请求后 120 秒自动卸载。一轮 CI 的连续
# 调用只冷加载一次，轮末不常驻。
LOCAL_KEEP_ALIVE_SECS = 120
_deadline: float | None = None


def _shared_hooks_remaining() -> float | None:
    """四彩种钩子共享总截止的剩余秒数；未设返回 None（同 review_cycle）。"""
    raw = os.environ.get("DLT_LOTTERY_HOOKS_DEADLINE")
    if not raw:
        return None
    try:
        return float(raw) - time.time()
    except ValueError:
        return None


class _call_budget:
    """最外层公共调用设定总截止；内层嵌套调用共用同一截止。

    secs 缺省为 CALL_BUDGET_SECS；cap_shared 时再被四彩种钩子共享
    截止的剩余封顶（分段链长预算只在主通道生效）。"""

    def __init__(self, secs: float | None = None, cap_shared: bool = False):
        self._secs = CALL_BUDGET_SECS if secs is None else secs
        self._cap_shared = cap_shared

    def __enter__(self):
        global _deadline
        self._outer = _deadline
        if _deadline is None:
            secs = self._secs
            if self._cap_shared:
                shared = _shared_hooks_remaining()
                if shared is not None:
                    secs = min(secs, max(0.0, shared))
            _deadline = time.monotonic() + secs
        return self

    def __exit__(self, *exc):
        global _deadline
        _deadline = self._outer
        return False


def _budget_timeout(cap: int) -> int | None:
    """本次 HTTP 请求可用超时（秒）：无预算时为 cap；有预算时被剩余
    时间封顶；预算耗尽返回 None，调用方应立即放弃本次 AI 调用。"""
    if _deadline is None:
        return cap
    remaining = _deadline - time.monotonic()
    if remaining <= 0:
        return None
    return max(1, min(cap, int(remaining)))

# 各彩种出号规则（与现有代码的合法范围一致）
RULES = {
    "ssq": {
        "label": "双色球",
        "schema": '{"red": [6个1-33不重复红球，升序], "blue": 蓝球1-16}',
        "desc": "红球 6 个（1-33，不重复，升序），蓝球 1 个（1-16）。",
    },
    "dlt": {
        "label": "大乐透",
        "schema": '{"front": [5个1-35不重复前区，升序], "back": [2个1-12不重复后区，升序]}',
        "desc": "前区 5 个（1-35，不重复，升序），后区 2 个（1-12，不重复，升序）。",
    },
    "fc3d": {
        "label": "福彩3D",
        "schema": '{"digits": [百位, 十位, 个位]，每位0-9，可重复，按位置顺序}',
        "desc": "百/十/个位各 1 个数字（0-9，可重复，顺序即位置）。",
    },
    "pl3": {
        "label": "排列三",
        "schema": '{"digits": [百位, 十位, 个位]，每位0-9，可重复，按位置顺序}',
        "desc": "百/十/个位各 1 个数字（0-9，可重复，顺序即位置）。",
    },
    "pl5": {
        "label": "排列五",
        "schema": '{"digits": [万位, 千位, 百位, 十位, 个位]，每位0-9，可重复，按位置顺序}',
        "desc": "万/千/百/十/个位各 1 个数字（0-9，可重复，顺序即位置）。",
    },
}

# 各彩种统计口径说明（prompt 里如实声明，与现有代码一致）
CALIBER = {
    "ssq": "近100期频率（src/ssq/stats.py frequency(rows, 100)，与 A/B 同口径）+ 全量遗漏 + 最近10期开奖",
    "fc3d": "近100期分位频率（src/fc3d/stats.py frequency(rows, 100)，与 A/B 同口径）+ 全量遗漏 + 最近10期开奖",
    "pl3": "近100期分位频率（src/pl3/stats.py frequency(rows, 100)，与 A/B 同口径）+ 全量遗漏 + 最近10期开奖",
    "pl5": "近100期分位频率（src/pl5/stats.py frequency(rows, 100)，与 A/B 同口径）+ 全量遗漏 + 最近10期开奖",
    "dlt": "近50期频率与热冷（src/analyzer.analyze，config/settings.yaml recent_window: 50，与 A/B 同源）+ 遗漏 + 最近10期开奖",
}


def _env_chain(local: bool = False) -> tuple[str | None, str, list[str]]:
    if local:
        # C-AI智能型专用本地通道（2026-10-22 用户定混合方案）：配了
        # DLT_PICK_BASE_URL 就走本地模型（零费用）；未配则落回下方云端链。
        lbase = os.getenv("DLT_PICK_BASE_URL", "").strip().rstrip("/")
        if lbase:
            lkey = os.getenv("DLT_PICK_API_KEY", "").strip() or "ollama"
            lmodel = os.getenv("DLT_PICK_MODEL", "").strip()
            # 本地通道模型名兜底（2026-12-11 补齐，此前只有下方云端链
            # 分支有）：DLT_PICK_MODEL 密钥仍是 2026-12-06 换代时已删的
            # 旧名 qwen3.6:35b-a3b，未配时旧默认 gemma3:27b 同样已删——
            # C-AI 与各彩种复盘改进（review_cycle 走本链）单元素无兜底，
            # 每轮 404 静默全灭。配置名在前、当前生产模型追加兜底，
            # 未配直接用生产模型。治本仍是更新密钥本身（待所有者确认）。
            models = [lmodel] if lmodel else []
            if LOCAL_MODEL_FALLBACK not in models:
                models.append(LOCAL_MODEL_FALLBACK)
            return lkey, lbase, models
    key = os.getenv("DLT_AI_API_KEY", "").strip() or os.getenv(
        "OPENROUTER_API_KEY", ""
    ).strip()
    base = (
        os.getenv("DLT_AI_BASE_URL", "").strip()
        or os.getenv("OPENROUTER_BASE_URL", "").strip()
        or BASE_URL_FALLBACK
    ).rstrip("/")
    model_env = os.getenv("DLT_AI_MODEL", "").strip()
    models = [model_env] if model_env else []
    if base.startswith("https://openrouter.ai") and MODEL_FALLBACK not in models:
        models.append(MODEL_FALLBACK)
    if models and not base.startswith("https://openrouter.ai") \
            and LOCAL_MODEL_FALLBACK not in models:
        # 本地路由模型名兜底（2026-12-07，与 scripts/football_cycle.py
        # fa458f6 对齐，此前 ai_pick 路径未覆盖）：DLT_AI_MODEL 密钥仍是
        # Qwen4 换代时退役的旧名，网关保名映射不在时本地路由以 404 拒掉
        # 首选名，ai_pick 各策略会静默全灭；把当前生产模型名追加为兜底
        # attempt（首选成功时不触发）。治本仍是更新 DLT_AI_MODEL 密钥。
        models.append(LOCAL_MODEL_FALLBACK)
    return (key or None), base, models


def _build_prompt(game_id: str, target_issue: str, summary: dict) -> str:
    rule = RULES[game_id]
    summary_text = json.dumps(summary, ensure_ascii=False, separators=(",", ":"))
    return (
        f"你是一位彩票统计分析助手。根据以下{RULES[game_id]['label']}历史统计摘要"
        f"（统计口径：{CALIBER[game_id]}），为目标期 {target_issue} 直接给出 1 组号码。\n"
        f"出号规则：{rule['desc']}\n"
        f"统计摘要：{summary_text}\n"
        "要求：\n"
        "1. 综合频率、遗漏、热冷与近期走势给出你认为最合理的一组号码；\n"
        "2. 只输出严格 JSON，格式为 " + rule["schema"] + "，不要输出任何解释、前后缀或 markdown 代码块；\n"
        "3. JSON 中的数字必须全部符合上面的出号规则。\n"
    )


def _build_trend_prompt(game_id: str, target_issue: str, trend: dict) -> str:
    rule = RULES[game_id]
    trend_text = json.dumps(trend, ensure_ascii=False, separators=(",", ":"))
    return (
        f"你是一位在彩票店看走势图的资深彩民，擅长看走势图研判号码。"
        f"下面是{RULES[game_id]['label']}最近 {trend.get('window', 300)} 期的走势图数据："
        f"逐期开奖（旧→新）、和值与跨度逐期序列（即和值/跨度曲线）、"
        f"以及每个号码的出号条（逐期 1=开出、0=未开出，按时间从旧到新，末尾是最新一期；"
        f"数字型为每个数位上每个数字的出号条）。\n"
        f"请像看走势图一样研判目标期 {target_issue}：看各号码出号条的疏密、连出与断档形态，"
        f"看和值/跨度曲线的走向与所处位置，结合最近几期的形态衔接，"
        f"给出你研判的 1 组号码。不要用频率统计或遗漏排名代替看图研判。\n"
        f"出号规则：{rule['desc']}\n"
        f"走势图数据：{trend_text}\n"
        "要求：\n"
        "1. 只输出严格 JSON，格式为 " + rule["schema"] + "，不要输出任何解释、前后缀或 markdown 代码块；\n"
        "2. JSON 中的数字必须全部符合上面的出号规则。\n"
    )


def _post_json(url: str, headers: dict, payload: dict, timeout: int = TIMEOUT_SECS) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=data,
        headers={**headers, "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _extract_json(text: str) -> dict | None:
    text = (text or "").strip()
    # 去掉可能的 markdown 代码块围栏
    if text.startswith("```"):
        text = text.strip("`").strip()
        if text.lower().startswith("json"):
            text = text[4:].strip()
    def _loads(t: str):
        try:
            return json.loads(t)
        except Exception:
            return None

    obj = _loads(text)
    if obj is None:
        # 尝试截取第一个 {...} 块
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            return None
        chunk = text[start : end + 1]
        obj = _loads(chunk)
        if obj is None:
            # 模型常学提示词里的补零写法输出 [03, 05] 这类非法 JSON 数字：
            # 去掉数组/对象值位置数字的前导零后重试（2026-10-22 实测修复）。
            import re as _re

            cleaned = _re.sub(r"(?<=[\[,\s])0+(\d)", r"\1", chunk)
            obj = _loads(cleaned)
    return obj if isinstance(obj, dict) else None


def _validate(game_id: str, obj: dict) -> dict | None:
    def _ints(xs, lo, hi):
        if not isinstance(xs, list):
            return None
        out = []
        for x in xs:
            if isinstance(x, bool) or not isinstance(x, int):
                return None
            if not (lo <= x <= hi):
                return None
            out.append(x)
        return out

    if game_id == "ssq":
        red = _ints(obj.get("red"), 1, 33)
        blue = obj.get("blue")
        if red is None or len(red) != 6 or len(set(red)) != 6:
            return None
        if isinstance(blue, bool) or not isinstance(blue, int) or not (1 <= blue <= 16):
            return None
        return {"red": sorted(red), "blue": blue}
    if game_id == "dlt":
        front = _ints(obj.get("front"), 1, 35)
        back = _ints(obj.get("back"), 1, 12)
        if front is None or len(front) != 5 or len(set(front)) != 5:
            return None
        if back is None or len(back) != 2 or len(set(back)) != 2:
            return None
        return {"front": sorted(front), "back": sorted(back)}
    if game_id in ("fc3d", "pl3"):
        digits = _ints(obj.get("digits"), 0, 9)
        if digits is None or len(digits) != 3:
            return None
        return {"digits": digits}  # 位置顺序保留，不排序
    if game_id == "pl5":
        digits = _ints(obj.get("digits"), 0, 9)
        if digits is None or len(digits) != 5:
            return None
        return {"digits": digits}
    return None


def pick(game_id: str, target_issue: str | None, summary: dict) -> dict | None:
    """C-AI智能型出号。成功返回号码 dict；无密钥/失败返回 None（调用方跳过 C）。

    summary 由调用方按各彩种现有 A/B 统计口径构造（见模块 docstring），
    本函数只负责 prompt 组装、调用、校验。
    """
    with _call_budget():
        return _call(game_id, target_issue, _build_prompt(game_id, str(target_issue or "?"), summary), "C-AI智能型", local=True)


SEGMENT_SIZE = 60


def _is_local_base(base: str) -> bool:
    return not base.startswith("https://openrouter.ai")


# --- P5 失败计数（2026-11-17 审计提案）--------------------------------------
# 走势分段链的失败/降级计数落盘 data/ai_pick_diag.json（随工作流提交回仓），
# 每期 skip 原因可回溯，不再只有 Actions 日志里的 print。尽力而为：落盘
# 失败静默，绝不影响出号主流程。测试可 monkeypatch _DIAG_PATH 改道。
_DIAG_PATH = None


def _note_diag(game_id: str, event: str, detail: str = "") -> None:
    try:
        import datetime as _dt
        from pathlib import Path as _Path

        path = _DIAG_PATH or (
            _Path(__file__).resolve().parents[2] / "data" / "ai_pick_diag.json"
        )
        try:
            diag = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            diag = {"schema_version": 1, "counts": {}, "events": []}
        bucket = diag.setdefault("counts", {}).setdefault(game_id, {})
        bucket[event] = bucket.get(event, 0) + 1
        events = diag.setdefault("events", [])
        events.append({
            "at": _dt.datetime.now(_dt.timezone.utc).isoformat(),
            "game": game_id, "event": event, "detail": str(detail)[:60],
        })
        diag["events"] = events[-30:]
        diag["updated_at"] = _dt.datetime.now(_dt.timezone.utc).isoformat()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(diag, ensure_ascii=False, indent=1) + "\n",
                        encoding="utf-8")
    except Exception:
        pass


def _trend_segment(trend: dict, start: int, end: int) -> dict:
    """把走势 dict 切出 [start, end) 一段（逐期序列与每条出号条同步切）。"""
    seg = {"window": end - start}
    for k in ("draws", "sum_series", "span_series", "distinct_series"):
        if k in trend:
            seg[k] = trend[k][start:end]
    for k in ("main_strips", "sub_strips"):
        if k in trend:
            seg[k] = {n: s[start:end] for n, s in trend[k].items()}
    if "position_strips" in trend:
        seg["position_strips"] = [
            {d: s[start:end] for d, s in pos.items()} for pos in trend["position_strips"]
        ]
    return seg


def _headers(key: str) -> dict:
    return {
        "Authorization": f"Bearer {key}",
        "HTTP-Referer": "https://dlt.mootlsv.com/",
        "X-Title": "dlt-assistant C-AI",
        # 本地网关（Cloudflare）会拦 Python 默认 UA，必须带浏览器 UA
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    }


def _chat_text(key: str, base: str, models: list, prompt: str, max_tokens: int = 1600) -> str | None:
    """纯文本调用（分段研判用）：逐模型尝试，返回 content 文本或 None。

    max_tokens 缺省 1600（2026-12-11）：分段只要约 200 字要点，但旧
    500 对千问 4.0 偏紧；本机实测正文约 210 token、finish=stop。
    失败一律打可见日志（此前异常全吞，分段链 404 全灭无人知）；
    404 是模型名问题，重试同名无用，立即顺延兜底模型。"""
    url = f"{base}/chat/completions"
    for model in models:
        for _attempt in (1, 2):
            try:
                timeout = _budget_timeout(120)
                if timeout is None:
                    print(f"[ai_pick] 分段调用预算耗尽，model={model} 不再发起请求（降级）")
                    return None
                _pl = {
                    "model": model,
                    "temperature": 0.3,
                    "max_tokens": max_tokens,
                    "messages": [
                        {"role": "system", "content": "你只输出研判要点文本，不输出其他内容。"},
                        {"role": "user", "content": prompt},
                    ],
                }
                if _is_local_base(base):
                    _pl["reasoning_effort"] = "none"
                    _pl["keep_alive"] = LOCAL_KEEP_ALIVE_SECS
                body = _post_json(url, _headers(key), _pl, timeout=timeout)
                choices = body.get("choices") or []
                text = ((choices[0].get("message") or {}).get("content") or "").strip() if choices else ""
                if text:
                    if model != models[0]:
                        print(f"[ai_pick] 分段研判走兜底模型 {model} ok（首选 {models[0]} 不可用）")
                    return text
                print(f"[ai_pick] 分段研判 model={model} 返回空正文，重试/顺延")
            except urllib.error.HTTPError as e:
                print(f"[ai_pick] 分段研判 model={model} HTTP {e.code}"
                      + ("，顺延兜底模型" if e.code == 404 else "，重试/顺延"))
                if e.code in (401, 402, 403):
                    return None
                if e.code == 404:
                    break  # 模型名不存在：同名重试无用，顺延下一个
            except Exception as e:
                print(f"[ai_pick] 分段研判 model={model} 异常 {type(e).__name__}，重试/顺延")
                continue
    print(f"[ai_pick] 分段研判全部模型失败 {models}（该段将降级）")
    return None


def _segment_prompt(game_id: str, idx: int, total: int, seg: dict) -> str:
    rule = RULES[game_id]
    seg_text = json.dumps(seg, ensure_ascii=False, separators=(",", ":"))
    return (
        f"你是一位在彩票店看走势图的资深彩民。下面是{rule['label']}走势图的第 {idx + 1}/{total} 段"
        f"（本段 {seg.get('window', 0)} 期，逐期开奖旧→新、和值与跨度逐期序列、每个号码的出号条；"
        f"数字型为每个数位上每个数字的出号条）。\n"
        f"走势图数据：{seg_text}\n"
        "只输出本段的走势研判要点（不超过 200 字）：各号码/数位出号条的疏密、连出与断档形态，"
        "和值/跨度曲线的走向与位置，段末的形态衔接。不要出号，不要给最终号码。"
    )


def _pick_trend_segmented(game_id: str, target_issue: str, trend: dict) -> dict | None:
    """本地端点分段研判（2026-10-22 用户定）：300 期走势图整段直喂会超过
    本地网关单请求时限，故按 60 期一段逐段请 AI 研判要点，最后汇总各段
    要点 + 最近一段原始走势出号。

    P5（2026-11-17 审计提案）：单段失败不再整策略跳过——该段先整段重试
    一次，仍失败则降级（缺段标注后用已成功段摘要 + 最近段原文出号）；
    全部段都失败时再降级为最近一段原文直研判；失败/降级计数入 diag。"""
    key, base, models = _env_chain()
    if not key:
        print("[ai_pick] 未配置密钥，跳过 走势AI型（不报错）")
        _note_diag(game_id, "trend_skipped_no_key")
        return None
    n = int(trend.get("window") or len(trend.get("draws") or []))
    if n <= SEGMENT_SIZE:
        return _call(game_id, target_issue, _build_trend_prompt(game_id, target_issue, trend), "走势AI型")
    total = (n + SEGMENT_SIZE - 1) // SEGMENT_SIZE
    digests = []
    missing = []
    # 分段要点关隐藏思考直出文本（_chat_text 本地带 reasoning_effort
    # none；2026-10-22 #177 的空正文即思考烧光预算）。可用
    # DLT_AI_DIGEST_MODEL 覆盖。2026-12-11 修复：旧默认 gemma3:27b
    # 已于 2026-12-06 换代时删除且所有工作流都没传覆盖 env，单元素
    # 无兜底使 300 期分段从未生效、恒降级最近 60 期。现覆盖名在前、
    # 当前生产模型追加兜底，未配直接用生产模型。
    digest_models = models
    if _is_local_base(base):
        _digest_env = (os.environ.get("DLT_AI_DIGEST_MODEL") or "").strip()
        digest_models = [_digest_env] if _digest_env else []
        if LOCAL_MODEL_FALLBACK not in digest_models:
            digest_models.append(LOCAL_MODEL_FALLBACK)
    for i in range(total):
        if _budget_timeout(TIMEOUT_SECS) is None:
            # 单次调用预算耗尽：剩余段不再发起请求，按缺段降级出号。
            missing.extend(range(i + 1, total + 1))
            _note_diag(game_id, "trend_segment_failed",
                       f"budget exhausted before segment {i + 1}/{total}")
            print(f"[ai_pick] {game_id} 走势分段预算耗尽，剩余 {total - i} 段按缺段降级")
            break
        seg = _trend_segment(trend, i * SEGMENT_SIZE, min(n, (i + 1) * SEGMENT_SIZE))
        text = _chat_text(key, base, digest_models, _segment_prompt(game_id, i, total, seg))
        if not text:
            # 单段整段重试一次（_chat_text 内部已逐模型重试，这里再给整段一次机会）
            text = _chat_text(key, base, digest_models, _segment_prompt(game_id, i, total, seg))
        if not text:
            missing.append(i + 1)
            _note_diag(game_id, "trend_segment_failed", f"segment {i + 1}/{total}")
            print(f"[ai_pick] {game_id} 走势分段 {i + 1}/{total} 失败，降级跳过该段（P5）")
            continue
        digests.append(f"第{i + 1}段研判：{text}")
        print(f"[ai_pick] {game_id} 走势分段 {i + 1}/{total} ok")
    last_seg = _trend_segment(trend, n - SEGMENT_SIZE, n)
    if not digests:
        # 全部段研判失败：降级为最近一段（60 期）原文直研判，再失败才跳过。
        _note_diag(game_id, "trend_degraded_last_segment_only")
        print(f"[ai_pick] {game_id} 走势分段全部失败，降级最近段原文直研判（P5）")
        result = _call(game_id, target_issue,
                       _build_trend_prompt(game_id, target_issue, last_seg), "走势AI型")
        if result is None:
            _note_diag(game_id, "trend_skipped_all_segments_failed")
        return result
    rule = RULES[game_id]
    last_text = json.dumps(last_seg, ensure_ascii=False, separators=(",", ":"))
    prompt = (
        f"你是一位在彩票店看走势图的资深彩民，擅长看走势图研判号码。"
        f"下面是{rule['label']}最近 {n} 期走势图的分段研判要点（由旧到新共 {total} 段），"
        f"以及最近一段（{SEGMENT_SIZE} 期）的原始走势图数据。\n"
        + "\n".join(digests)
        + f"\n最近一段原始走势图：{last_text}\n"
        f"请综合各段形态与最近一段的衔接，研判目标期 {target_issue}，给出 1 组号码。"
        f"不要用频率统计或遗漏排名代替看图研判。\n"
        f"出号规则：{rule['desc']}\n"
        "要求：\n"
        "1. 只输出严格 JSON，格式为 " + rule["schema"] + "，不要输出任何解释、前后缀或 markdown 代码块；\n"
        "2. JSON 中的数字必须全部符合上面的出号规则。\n"
    )
    if missing:
        _note_diag(game_id, "trend_degraded_missing_segments",
                   "missing " + ",".join(str(x) for x in missing))
        prompt += (f"\n注意：第{'、'.join(str(x) for x in missing)}段研判缺失，"
                   "以上结论基于其余各段与最近一段原始走势，请降低对缺失段形态的假设。")
    return _call(game_id, target_issue, prompt, "走势AI型")



# ---------------------------------------------------------------------------
# AI 综合（F-综合AI型）：五家号码喂 AI 合成唯一一注（mo 2026-10-22 定版）。
# 策略退居幕后，页面只展示这一注。合成失败 → 返回 None（该期无 F，
# 展示层回退既有兜底），绝不照抄任一路冒充综合。
# ---------------------------------------------------------------------------

_METHOD_NOTES = {
    "A": "统计均衡型：频率与遗漏平衡",
    "B": "冷热组合型：热号打底、冷号点缀",
    "C": "AI智能型：AI 依据近期开奖与统计证据研判",
    "D": "评分/走势型：多维评分模型（数字彩为 AI 看近300期走势图研判）",
    "E": "走势AI型：AI 看近300期走势图研判",
}


def _pick_text(pick: dict) -> str:
    if pick.get("digits") is not None:
        return "".join(str(d) for d in pick["digits"])
    if pick.get("red") is not None:
        reds = " ".join(f"{int(n):02d}" for n in pick["red"])
        return f"红 {reds} + 蓝 {int(pick['blue']):02d}"
    front = " ".join(f"{int(n):02d}" for n in pick.get("front") or [])
    back = " ".join(f"{int(n):02d}" for n in pick.get("back") or [])
    return f"前区 {front} + 后区 {back}"


def synthesize(game_id: str, target_issue: str, picks: list[dict],
               guidance: str | None = None,
               prompt_sink: list | None = None) -> dict | None:
    """把各策略本期号码喂给 AI，合成唯一一注。成功返回校验后的号码 dict。

    guidance 非空时（上期复盘立下的改进要求），追加进提示词要求合成落实，
    实现「复盘 → 改进 → 下期推荐」闭环；为空时行为与旧版完全一致。
    prompt_sink 非空时（P4 存证）：把最终合成 prompt 原文 append 进去，
    供调用方落盘核查 guidance 是否真进了 prompt。"""
    usable = [p for p in (picks or []) if isinstance(p, dict) and p.get("strategy")]
    if len(usable) < 2:
        print(f"[ai_pick] {game_id} target={target_issue} synth skipped: "
              f"only {len(usable)} strategies available")
        return None
    lines = []
    for p in usable:
        label = str(p["strategy"])
        note = _METHOD_NOTES.get(label.split("-")[0].strip().upper(), "")
        if game_id == "dlt":
            note = {"A": "长期与近期相对频率各半", "B": "近期相对频率与当前遗漏加权",
                    "D": "按单号得分排序，结构不参与筛选"}.get(label.split("-")[0], note)
        lines.append(f"- {label}（{note}）：{_pick_text(p)}")
    rule = RULES[game_id]
    balance = "同时保持结构均衡（和值、跨度、奇偶、区间分布合理）。"
    if game_id == "dlt":
        from src.dlt_structure import POLICY
        balance = POLICY
    prompt = (
        "你是一名彩票娱乐分析合成师。下面是本期各策略 independently 给出的号码，"
        "它们的方法各不相同：\n"
        + "\n".join(lines)
        + f"\n\n请综合研判，合成唯一一注{rule['label']}号码作为本期唯一推荐："
        "权衡各路方法的可靠程度与号码之间的呼应（多路共同看好的号码权重更高），"
        f"{balance}"
        "不要整注照抄任何一路，也不要机械多数投票，要做出独立取舍。"
        f"目标期号 {target_issue}。只输出严格 JSON，格式为 " + rule["schema"] + "，不要输出任何解释、前后缀或 markdown 代码块。"
    )
    if game_id == "dlt":
        if guidance:
            prompt += "\n历史偏差检查：" + guidance
    elif guidance:
        prompt += (f"\n\n另须落实上期复盘立下的改进要求：{guidance}"
                   "在不违反号码规则与结构均衡的前提下，合成时优先满足这条改进。")
    if prompt_sink is not None:
        prompt_sink.append(prompt)
    with _call_budget():
        result = _call(game_id, target_issue, prompt, "综合AI型")
    if result is not None:
        result["strategy"] = "F-综合AI型"
    else:
        print(f"[ai_pick] {game_id} target={target_issue} synth FAILED (skipped)")
    return result

def pick_trend(game_id: str, target_issue: str | None, trend: dict) -> dict | None:
    """走势AI型出号：AI 看走势图数据（src/common/trend_data 构造）直接研判出号。

    云端（OpenRouter）整段直喂；本地端点自动改走分段研判（时限原因）。
    无密钥/失败返回 None（调用方跳过该策略）。
    """
    _key, base, _models = _env_chain()
    # 本地分段链走独立长预算（见 TREND_BUDGET_SECS 实测），钩子内仍
    # 被共享截止封顶；云端整段直喂维持原 60 秒。
    _local = bool(_key and _is_local_base(base))
    with _call_budget(TREND_BUDGET_SECS if _local else None, cap_shared=_local):
        if _local:
            return _pick_trend_segmented(game_id, str(target_issue or "?"), trend)
        return _call(game_id, target_issue, _build_trend_prompt(game_id, str(target_issue or "?"), trend), "走势AI型")


def _call(game_id: str, target_issue: str | None, prompt: str, tag: str, local: bool = False) -> dict | None:
    if game_id not in RULES:
        print(f"[ai_pick] 未知彩种 {game_id}，跳过 {tag}")
        return None
    if game_id == "dlt":
        from src.dlt_structure import ACTIVE_REVIEW, POLICY
        review = ACTIVE_REVIEW.get()
        if POLICY not in prompt:
            prompt = POLICY + "\n" + prompt
        if review and review["target"] == str(target_issue) and review["text"] not in prompt:
            prompt = review["text"] + "\n" + prompt
    key, base, models = _env_chain(local)
    chan = "openrouter" if base.startswith("https://openrouter.ai") else "local"
    if not key:
        print(f"[ai_pick] 未配置 DLT_AI_API_KEY/OPENROUTER_API_KEY，跳过 {tag}（不报错）")
        return None
    headers = {
        "Authorization": f"Bearer {key}",
        "HTTP-Referer": "https://dlt.mootlsv.com/",
        "X-Title": "dlt-assistant C-AI",
        # 本地网关（Cloudflare）会拦 Python 默认 UA，必须带浏览器 UA
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    }
    url = f"{base}/chat/completions"
    for model in models:
        for attempt in (1, 2):
            try:
                timeout = _budget_timeout(TIMEOUT_SECS)
                if timeout is None:
                    print(f"[ai_pick] {game_id} 单次调用预算耗尽，跳过 {tag}（降级）")
                    return None
                _payload = {
                    "model": model,
                    "temperature": 0.2,
                    # 本地推理模型（gemma4）会先烧隐藏思考 token，300 必饿死正文
                    "max_tokens": 1200 if chan == "local" else 300,
                    "messages": [
                        {"role": "system", "content": "你只输出严格 JSON，不输出任何解释。"},
                        {"role": "user", "content": prompt},
                    ],
                }
                if chan == "local":
                    # 关隐藏思考：复杂提示词下 gemma4 的 reasoning 能烧光全部
                    # token 使正文为空（#179 synth 九连败实测）；关掉后秒出 JSON
                    _payload["reasoning_effort"] = "none"
                    _payload["keep_alive"] = LOCAL_KEEP_ALIVE_SECS
                body = _post_json(
                    url,
                    headers,
                    timeout=timeout,
                    payload=_payload,
                )
                choices = body.get("choices") or []
                text = (choices[0].get("message") or {}).get("content") if choices else ""
                obj = _extract_json(text)
                valid = _validate(game_id, obj) if obj else None
                if valid is not None:
                    print(f"[ai_pick] {game_id} target={target_issue} model={model} via={chan} ok")
                    return valid
                print(
                    f"[ai_pick] {game_id} model={model} attempt={attempt} "
                    "返回格式非法，重试"
                )
            except urllib.error.HTTPError as e:
                # 401/402 鉴权/额度问题：换模型也无用，直接放弃
                print(f"[ai_pick] {game_id} model={model} HTTP {e.code}"
                      + ("，顺延兜底模型" if e.code == 404 else "，停止重试"))
                if e.code in (401, 402, 403):
                    return None
                if e.code == 404:
                    break  # 模型名不存在：同名重试无用，顺延兜底
            except Exception as e:
                print(
                    f"[ai_pick] {game_id} model={model} attempt={attempt} "
                    f"异常 {type(e).__name__}，{'重试' if attempt == 1 else '放弃'}"
                )
    print(f"[ai_pick] {game_id} target={target_issue} 全部失败，跳过 {tag}（失败则跳过该策略）")
    return None
