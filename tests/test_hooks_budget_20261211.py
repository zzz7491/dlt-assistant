"""2026-12-11 回归：四彩种钩子预算分档（主通道 1200 秒/晚间兜底 120 秒）。

模型引用修对后生产 run 48673473997 实证：主通道 120 秒共享预算只
装得下双色球第一条分段链，福彩3D/排列三/排列五分段全是 budget
exhausted before segment 1/5。先放 900 秒生产 run 48677934393 四链
全跑完，但实测单彩种约 3.5 分钟、钩子实际用约 13.5 分钟，余量只有
一成；2026-12-11 08:39 所有者拍板放到 1200 秒（20 分钟，大乐透
job 硬顶 60 分钟），晚间兜底保持 120 秒只保开奖入库。本文件钉死：
两档常量值、主通道装得下实测四彩种账且整轮最坏在硬顶内留足余量、
晚间入口不随主通道放宽、主通道入口确实用主档常量下发截止、共享
截止对分段链与钩子外部调用的封顶行为不变。
"""
import os
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import run_lottery_hooks as hooks
from src.common import ai_pick

ROOT = Path(__file__).resolve().parent.parent


class BudgetTierTests(unittest.TestCase):
    def test_two_tiers_pinned(self):
        self.assertEqual(hooks.MAIN_HOOKS_TOTAL_BUDGET_SECS, 1200)
        self.assertEqual(hooks.HOOKS_TOTAL_BUDGET_SECS, 120)

    def test_main_budget_fits_measured_four_games(self):
        # 2026-12-11 生产实测（run 48677934393）：单彩种约 3.5 分钟
        # （210 秒，C＋分段链五段＋汇总＋合成/复盘＋D1/抓取），四彩种
        # 钩子实际用约 13.5 分钟；900 秒余量仅约 90 秒偏薄。预算须在
        # 实测四彩种＋一次冷加载之上再留至少 3 分钟重试/慢轮次余量。
        self.assertGreaterEqual(hooks.MAIN_HOOKS_TOTAL_BUDGET_SECS,
                                4 * 210 + 25 + 180)

    def test_main_budget_worst_case_within_job_cap(self):
        # 大乐透 job 硬顶 60 分钟；非钩子步实测最长约 12 分钟，
        # 钩子满额 20 分钟后最坏整轮约 32 分钟，仍须留至少 15 分钟
        # 给发布/部署与抖动。
        self.assertLessEqual(12 * 60 + hooks.MAIN_HOOKS_TOTAL_BUDGET_SECS,
                             60 * 60 - 15 * 60)

    def test_evening_entry_stays_120(self):
        # 晚间兜底 step 级超时 4 分钟：预算必须远小于 step 硬顶。
        self.assertLessEqual(hooks.HOOKS_TOTAL_BUDGET_SECS, 4 * 60 - 60)
        src = (ROOT / "scripts/run_lottery_hooks.py").read_text()
        self.assertIn("time.time() + HOOKS_TOTAL_BUDGET_SECS", src)

    def test_main_entry_uses_main_tier(self):
        src = (ROOT / "scripts/update_dlt_d1.py").read_text()
        self.assertIn("MAIN_HOOKS_TOTAL_BUDGET_SECS", src)
        self.assertNotIn("time() + 120", src)


class SharedCapTests(unittest.TestCase):
    def test_trend_chain_capped_by_main_shared_deadline(self):
        env = {"DLT_LOTTERY_HOOKS_DEADLINE":
               str(time.time() + hooks.MAIN_HOOKS_TOTAL_BUDGET_SECS)}
        with patch.dict("os.environ", env):
            with ai_pick._call_budget(ai_pick.TREND_BUDGET_SECS,
                                      cap_shared=True):
                remaining = ai_pick._deadline - time.monotonic()
        # 共享剩余充足时分段链拿满自己的 360 秒，不被误伤。
        self.assertGreater(remaining, ai_pick.TREND_BUDGET_SECS - 5)

    def test_exhausted_shared_deadline_still_caps(self):
        env = {"DLT_LOTTERY_HOOKS_DEADLINE": str(time.time() + 20)}
        with patch.dict("os.environ", env):
            with ai_pick._call_budget(ai_pick.TREND_BUDGET_SECS,
                                      cap_shared=True):
                remaining = ai_pick._deadline - time.monotonic()
        self.assertLessEqual(remaining, 20)


if __name__ == "__main__":
    unittest.main()
