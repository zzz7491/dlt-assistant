"""排列三 D1 同步（Phase 17，仿双色球 update_ssq_d1 模式）。

由 scripts/update_dlt_d1.py 在其主流程结束后调用，语句追加到同一份
.verify_tmp/update_d1.sql，由大乐透工作流的 D1 步骤统一执行：

- 查询 D1 pl3_draws 最新期号；表不存在 → 全量回填（2004 年至今）。
- 数据源与排列五共用（方案 B）：增量自 500彩票网 kaijiang 排列五
  XML feed 取前三位（04021 期起同一次开奖，实测完全一致）；
  2004 年最初 20 期及 04006/04007 当年为分开开奖，其真实历史
  已在全量回填（pls feed）中入库，不被排列五数据覆盖。
- 维护 data/pl3_history.json 与 public/data/pl3_history.json（最新 1000 期）。
- 为下一期生成三组娱乐推荐并 INSERT OR IGNORE 首写锁定。

全程尽力而为：异常只打印，不抛给大乐透主流程。
"""
from __future__ import annotations

import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.pl3 import analysis, scraper, stats  # noqa: E402
from src.pl5 import scraper as pl5_scraper  # noqa: E402

# 04021 期（2004-12-08）起排列三与排列五同一次开奖；此前分开开奖。
SHARED_FROM_ISSUE = 4021

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_JSON = os.path.join(ROOT, "data", "pl3_history.json")
PUBLIC_JSON = os.path.join(ROOT, "public", "data", "pl3_history.json")
BJ = datetime.timezone(datetime.timedelta(hours=8))
GAME_KEY = "pl3"

SCHEMA = [
    "CREATE TABLE IF NOT EXISTS pl3_draws ("
    "id INTEGER PRIMARY KEY AUTOINCREMENT, issue TEXT NOT NULL UNIQUE, "
    "issue_num INTEGER NOT NULL UNIQUE, date TEXT NOT NULL, "
    "d1 INTEGER NOT NULL, d2 INTEGER NOT NULL, d3 INTEGER NOT NULL, "
    "source TEXT NOT NULL DEFAULT '500xml', verified INTEGER NOT NULL DEFAULT 1, "
    "created_at TEXT NOT NULL DEFAULT (datetime('now')), "
    "updated_at TEXT NOT NULL DEFAULT (datetime('now')));",
    "CREATE TABLE IF NOT EXISTS pl3_recommendations ("
    "id INTEGER PRIMARY KEY AUTOINCREMENT, target_issue TEXT NOT NULL, "
    "target_date TEXT NOT NULL, strategy TEXT NOT NULL, digits TEXT NOT NULL, "
    "date TEXT NOT NULL, UNIQUE(target_issue, strategy));",
    "CREATE TABLE IF NOT EXISTS pl3_plans ("
    "id INTEGER PRIMARY KEY AUTOINCREMENT, target_issue TEXT NOT NULL, "
    "target_date TEXT NOT NULL, kind TEXT NOT NULL, payload TEXT NOT NULL, "
    "date TEXT NOT NULL, UNIQUE(target_issue, kind));",
    "CREATE TABLE IF NOT EXISTS pl3_analysis ("
    "target_issue TEXT NOT NULL UNIQUE, payload TEXT NOT NULL, "
    "date TEXT NOT NULL);",
    "CREATE TABLE IF NOT EXISTS pl3_details (issue TEXT PRIMARY KEY, payload TEXT);",
]


# wrangler 调用口径（2026-12-09 钉版）：工作流已全局安装钉版 wrangler 时
# 直调 PATH 上的 wrangler，不再每轮 npx 冷下载 @latest；本地无全局安装
# 时回退到同一钉版的 npx 调用。钉版号与 football-analysis.yml 的安装步
# 保持一致，升级时两处同改。
WRANGLER_CMD = (
    "wrangler" if shutil.which("wrangler")
    else "npx --yes wrangler@latest"
)


def _hook_timeout(cap: int) -> int:
    """钩子外部调用的超时（秒），被共享总截止封顶。

    编排方（scripts/run_lottery_hooks.py / update_dlt_d1.py）经环境变量
    DLT_LOTTERY_HOOKS_DEADLINE（epoch 秒）给整段钩子设一个总预算
    （主通道 1200 秒/晚间兜底 120 秒，2026-12-11 分档），替代各入口 60–120 秒预算的串行叠加。预算耗尽抛
    TimeoutError——调用方既有 fail-open 路径会跳过本次调用、下轮
    补齐；未设截止时沿用原 cap。
    """
    raw = os.environ.get("DLT_LOTTERY_HOOKS_DEADLINE")
    if not raw:
        return cap
    try:
        remaining = float(raw) - time.time()
    except ValueError:
        return cap
    if remaining <= 0:
        raise TimeoutError("lottery hooks shared budget exhausted")
    return max(1, min(cap, int(remaining)))


def _sql_text(value) -> str:
    if not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return "'" + value.replace("'", "''") + "'"


def pl3_d1_latest() -> int | None:
    """MAX(issue_num) in D1; None when the table does not exist yet."""
    cmd = (
        f"{WRANGLER_CMD} d1 execute dlt-draws --remote "
        '--command "SELECT MAX(issue_num) AS m FROM pl3_draws;"'
    )
    try:
        proc = subprocess.run(
            cmd, shell=True, capture_output=True, text=True,
            timeout=_hook_timeout(120)
        )
    except Exception:
        return 0
    blob = (proc.stdout or "") + (proc.stderr or "")
    if "no such table" in blob:
        return None
    match = re.search(r'"m":\s*(\d+)', proc.stdout or "")
    return int(match.group(1)) if match else 0


def _load_repo_history() -> list[dict]:
    try:
        with open(DATA_JSON, encoding="utf-8") as fh:
            return json.load(fh).get("issues", [])
    except Exception:
        return []


def _write_repo_history(rows: list[dict], notice_status: dict | None = None) -> None:
    payload = {
        "updated_at": datetime.datetime.now(BJ).isoformat(),
        "source": "500彩票网排列三历史开奖（与官方开奖同步）",
        "count": len(rows),
        "issues": rows,
        "notice_status": notice_status,
    }
    for path in (DATA_JSON, PUBLIC_JSON):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))
            fh.write("\n")


def _draw_sql(rows: list[dict]) -> list[str]:
    lines = []
    for it in rows:
        d = it["digits"]
        lines.append(
            "INSERT OR IGNORE INTO pl3_draws "
            "(issue, issue_num, date, d1, d2, d3, source, verified) VALUES ("
            f"{_sql_text(it['issue'])}, {int(it['issue'])}, {_sql_text(it['date'])}, "
            f"{d[0]}, {d[1]}, {d[2]}, '500xml', 1);"
        )
    return lines



def _plans_analysis_sql(history: list[dict]) -> list[str]:
    latest = history[-1]
    target = stats.next_target(latest)
    picks = stats.generate_picks(target["issue"], history)
    today = datetime.datetime.now(BJ).date().isoformat()
    lines = []
    for plan in stats.generate_plans(target["issue"], history, picks):
        lines.append(
            "INSERT OR IGNORE INTO pl3_plans "
            "(target_issue, target_date, kind, payload, date) VALUES ("
            f"{_sql_text(target['issue'])}, {_sql_text(target['date'])}, "
            f"{_sql_text(plan['kind'])}, {_sql_text(plan['payload'])}, "
            f"{_sql_text(today)});"
        )
    report = analysis.build_analysis(history, picks, target)
    lines.append(
        "INSERT OR IGNORE INTO pl3_analysis (target_issue, payload, date) VALUES ("
        f"{_sql_text(target['issue'])}, {_sql_text(report)}, {_sql_text(today)});"
    )
    return lines




def _details_sql(notices: dict) -> list[str]:
    """Announcement details for the newest issues (REPLACE)."""
    return [
        "INSERT OR REPLACE INTO pl3_details (issue, payload) VALUES ("
        f"{_sql_text(issue)}, {_sql_text(payload)});"
        for issue, payload in notices.items()
    ]


def _recommendation_sql(history: list[dict]) -> list[str]:
    latest = history[-1]
    target = stats.next_target(latest)
    picks = stats.generate_picks(target["issue"], history)
    today = datetime.datetime.now(BJ).date().isoformat()
    lines = []
    for pick in picks:
        lines.append(
            "INSERT OR IGNORE INTO pl3_recommendations "
            "(target_issue, target_date, strategy, digits, date) VALUES ("
            f"{_sql_text(target['issue'])}, {_sql_text(target['date'])}, "
            f"{_sql_text(pick['strategy'])}, {_sql_text(pick['digits'])}, "
            f"{_sql_text(today)});"
        )
    return lines


def append_pl3_updates(out_path: str) -> None:
    """Append pl3 D1 statements to ``out_path`` (created if needed)."""
    try:
        latest = pl3_d1_latest()
        if latest is None or latest == 0:
            rows = scraper.fetch_history()
            mode = "全量回填"
        else:
            # Shared source (plan B): derive from the pailie-5 feed.
            feed5 = pl5_scraper.fetch_history()
            rows = [
                {"issue": r["issue"], "date": r["date"], "digits": r["digits"][:3]}
                for r in feed5
                if int(r["issue"]) > max(latest, SHARED_FROM_ISSUE - 1)
            ]
            mode = "增量"
        if rows:
            bad = scraper.validate(rows)
            if bad:
                print(f"pl3: 校验失败 {bad[:5]}，本轮不写入")
                return
        merged = {r["issue"]: r for r in _load_repo_history()}
        for row in rows:
            merged[row["issue"]] = row
        history = [merged[key] for key in sorted(merged, key=int)][-1000:]
        _notices: dict = {}
        _notice_status: dict = {"ok": False, "error": "not attempted"}
        if history:
            try:
                from src.lottery.notice500 import fetch_notice_with_meta

                _latest_num = int(history[-1]["issue"])
                _notices, _meta = fetch_notice_with_meta(GAME_KEY, _latest_num - 29, _latest_num)
                _notice_status = {"ok": True, "issues": len(_notices), **_meta}
            except Exception as exc:
                _notice_status = {"ok": False, "error": f"{type(exc).__name__}: {str(exc)[:140]}"}
                print(f"notice_status: {_notice_status}")
        if rows or _notices or not os.path.exists(DATA_JSON):
            _write_repo_history(history, _notice_status)
        lines = list(SCHEMA)
        lines.extend(_draw_sql(rows))
        lines.extend(_details_sql(_notices))
        if len(history) >= 100:
            # P4（2026-11-17）：先补齐最近 3 期复盘闭环（程序核算错因 +
            # improvement/verdict），归档落盘后再出号，保证本轮 F 合成
            # 能吃到最新 guidance；复盘失败不阻断出号。
            try:
                from src.common import review_cycle

                lines.extend(review_cycle.review_sql(
                    "pl3", review_cycle.ensure_reviews("pl3", history)))
            except Exception as exc:
                print(f"pl3 review_cycle skipped: "
                      f"{type(exc).__name__}: {str(exc)[:120]}")
            lines.extend(_recommendation_sql(history))
            lines.extend(_plans_analysis_sql(history))
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "a", encoding="utf-8") as fh:
            fh.write(f"-- 排列三{mode}（新增 {len(rows)} 期）\n")
            fh.write("\n".join(lines) + "\n")
        print(
            f"pl3: {mode}完成，新增 {len(rows)} 期 -> {out_path}；"
            f"仓库历史 {len(history)} 期，最新 {history[-1]['issue'] if history else '无'}"
        )
    except Exception as exc:  # never break the DLT pipeline
        print(f"pl3_d1_skipped: {type(exc).__name__}: {str(exc)[:160]}")
