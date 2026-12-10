"""2026-12-11 回归：模型引用四处退化修复。

2026-12-06 千问 4.0 换代删了 gemma3:27b 与 qwen3.6:35b-a3b，兜底
此前只补了主路（football_cycle / ai_cycle 分析复盘 / ai_pick 云端链），
四条支路每轮 404 静默退化：①走势分段研判默认已删名、单元素无兜底
（300 期分段从未生效）②ai_pick 本地通道（C-AI＋各彩种复盘改进）
只有一个已删旧名 ③大乐透复盘反思无 404 切路由 ④复式生成直用旧名、
错误被工作流冻结方案回显吞掉。本文件逐处钉死：配置名在前、当前
生产模型兜底、404 顺延、降级日志可见、本地请求级短保活、分段链
预算装得下实测耗时且钩子内仍被共享截止封顶。
"""
import io
import json
import os
import time
import unittest
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from src.common import ai_pick, trend_data
from scripts import ai_cycle, build_compound

ROOT = Path(__file__).resolve().parent.parent
OLD = "qwen3.6:35b-a3b"
FB = ai_pick.LOCAL_MODEL_FALLBACK


def _trend(n=180):
    draws = [([1 + (i % 30), 2 + (i % 28), 3 + (i % 25), 4 + (i % 20), 5 + (i % 15)],
              [1 + (i % 11), 2 + (i % 10)]) for i in range(n)]
    return trend_data.ball_trend(draws, range(1, 36), range(1, 13))


class DigestModelTests(unittest.TestCase):
    def _segmented_models(self, env):
        seen = {}

        def chat(key, base, models, prompt, max_tokens=1600):
            seen["models"] = list(models)
            return "本段研判要点示例文本。"

        def call(game_id, target_issue, prompt, tag, local=False):
            return {"front": [1, 2, 3, 4, 5], "back": [1, 2]}

        with patch.dict("os.environ", env, clear=False), \
                patch.object(ai_pick, "_env_chain",
                             return_value=("KEY", "https://ai.mootlsv.com:9443/v1", [OLD, FB])), \
                patch.object(ai_pick, "_chat_text", chat), \
                patch.object(ai_pick, "_call", call):
            if "DLT_AI_DIGEST_MODEL" not in env:
                os.environ.pop("DLT_AI_DIGEST_MODEL", None)
            out = ai_pick._pick_trend_segmented("dlt", "26140", _trend())
        self.assertIsNotNone(out)
        return seen["models"]

    def test_digest_default_is_production_model_not_deleted_gemma(self):
        self.assertEqual(self._segmented_models({}), [FB])

    def test_digest_env_override_keeps_production_fallback(self):
        self.assertEqual(
            self._segmented_models({"DLT_AI_DIGEST_MODEL": "some-digest-model"}),
            ["some-digest-model", FB])


class ChatTextFallbackTests(unittest.TestCase):
    def test_404_switches_model_once_with_visible_log_and_keep_alive(self):
        payloads = []

        def post(url, headers, payload, timeout=60):
            payloads.append(payload)
            if payload["model"] == OLD:
                raise urllib.error.HTTPError(url, 404, "not found", None, None)
            return {"choices": [{"message": {"content": "研判要点"}}]}

        buf = io.StringIO()
        with patch.object(ai_pick, "_post_json", post), redirect_stdout(buf):
            out = ai_pick._chat_text("KEY", "https://ai.mootlsv.com:9443/v1",
                                     [OLD, FB], "提示")
        self.assertEqual(out, "研判要点")
        # 404 同名不重试：旧名只敲一次，随即兜底
        self.assertEqual([p["model"] for p in payloads], [OLD, FB])
        self.assertEqual(payloads[-1]["keep_alive"], ai_pick.LOCAL_KEEP_ALIVE_SECS)
        self.assertEqual(payloads[-1]["reasoning_effort"], "none")
        self.assertGreaterEqual(payloads[-1]["max_tokens"], 1200)
        self.assertIn("404", buf.getvalue())
        self.assertIn("兜底", buf.getvalue())


class LocalChainTests(unittest.TestCase):
    def test_local_chain_appends_fallback_after_retired_secret_name(self):
        env = {"DLT_PICK_BASE_URL": "https://ai.mootlsv.com:9443/v1",
               "DLT_PICK_MODEL": OLD}
        with patch.dict("os.environ", env):
            _key, _base, models = ai_pick._env_chain(local=True)
        self.assertEqual(models, [OLD, FB])

    def test_local_chain_unconfigured_model_uses_production(self):
        env = {"DLT_PICK_BASE_URL": "https://ai.mootlsv.com:9443/v1",
               "DLT_PICK_MODEL": ""}
        with patch.dict("os.environ", env):
            _key, _base, models = ai_pick._env_chain(local=True)
        self.assertEqual(models, [FB])


class TrendBudgetTests(unittest.TestCase):
    def test_trend_budget_fits_measured_segment_chain(self):
        # 2026-12-11 Mac 实测：热态单段约 26 秒 ×5＋汇总约 30 秒＋
        # 冷加载约 20 秒 ≈ 180 秒；预算须留重试余量且远超旧 60 秒。
        self.assertGreaterEqual(ai_pick.TREND_BUDGET_SECS, 300)

    def test_trend_budget_capped_by_shared_hooks_deadline(self):
        env = {"DLT_LOTTERY_HOOKS_DEADLINE": str(time.time() + 30)}
        with patch.dict("os.environ", env):
            with ai_pick._call_budget(ai_pick.TREND_BUDGET_SECS, cap_shared=True):
                remaining = ai_pick._deadline - time.monotonic()
        self.assertLessEqual(remaining, 30)
        self.assertGreater(remaining, 20)


class ReflectionFallbackTests(unittest.TestCase):
    def test_reflection_404_switches_to_production_model(self):
        record = {"issue": "26140",
                  "identity": {"single": {"front": [1, 2, 3, 4, 5], "back": [1, 2]},
                               "actual": {"front": [6, 7, 8, 9, 10], "back": [3, 4]}},
                  "evidence": {}}
        good = json.dumps(
            {"improvement": "下一期让前区和值向中部收敛，并补足各区覆盖，避免号码过度集中。",
             "verdict": ""}, ensure_ascii=False)
        seen = []

        def post(url, **kwargs):
            payload = kwargs.get("json") or {}
            seen.append(payload.get("model"))
            if payload.get("model") != ai_cycle.LOCAL_MODEL_FALLBACK:
                return Mock(ok=False, status_code=404)
            resp = Mock(ok=True, status_code=200)
            resp.iter_lines.return_value = [json.dumps(
                {"model": ai_cycle.LOCAL_MODEL_FALLBACK,
                 "message": {"content": good},
                 "done": True, "done_reason": "stop"}, ensure_ascii=False)]
            return resp

        env = {"DLT_AI_API_KEY": "TEST",
               "DLT_AI_BASE_URL": "https://ai.mootlsv.com:9443/v1",
               "DLT_AI_MODEL": OLD}
        buf = io.StringIO()
        with patch.dict("os.environ", env), \
                patch.object(ai_cycle.requests, "post", side_effect=post), \
                patch.object(ai_cycle.time, "sleep"), redirect_stdout(buf):
            out = ai_cycle.request_reflection(record, None)
        self.assertEqual(seen, [OLD, ai_cycle.LOCAL_MODEL_FALLBACK])
        self.assertEqual(out["model"], ai_cycle.LOCAL_MODEL_FALLBACK)
        self.assertIn("switch_route", buf.getvalue())


class CompoundFallbackTests(unittest.TestCase):
    def test_compound_404_switches_to_production_model(self):
        recs = json.loads((ROOT / "public/data/recommendations.json").read_text())
        history = json.loads((ROOT / "public/data/dlt_history.json").read_text())["issues"]
        c = build_compound.build(recs, history)
        chosen = c["candidates"][1]
        refs = ["front:" + str(n) for n in chosen["front"][:2]]
        seen = []

        def post(url, **kwargs):
            payload = kwargs.get("json") or {}
            seen.append(payload)
            if payload.get("model") != build_compound.LOCAL_MODEL_FALLBACK:
                return Mock(ok=False, status_code=404)
            resp = Mock(ok=True, status_code=200)
            resp.json.return_value = {"choices": [{"message": {"content": json.dumps(
                {"selected_format": "10+3", "factor_refs": refs})}}]}
            resp.raise_for_status.return_value = None
            return resp

        env = {"DLT_AI_API_KEY": "TEST",
               "DLT_AI_BASE_URL": "https://ai.mootlsv.com:9443/v1",
               "DLT_AI_MODEL": OLD}
        buf = io.StringIO()
        with patch.dict("os.environ", env), \
                patch.object(build_compound.requests, "post", side_effect=post), \
                redirect_stdout(buf):
            out = build_compound.select_with_ai(c)
        self.assertEqual([p["model"] for p in seen],
                         [OLD, build_compound.LOCAL_MODEL_FALLBACK])
        self.assertEqual(seen[-1]["keep_alive"], 120)
        self.assertEqual(out["ai"]["status"], "completed")
        self.assertEqual(out["ai"]["model"], build_compound.LOCAL_MODEL_FALLBACK)
        self.assertIn("404", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
