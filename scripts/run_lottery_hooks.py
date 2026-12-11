"""四彩种晚间开奖兜底钩子（独立入口，2026-12-09 与足彩发布解耦）。

双色球/福彩3D/排列三/排列五 的开奖入库主通道是大乐透工作流
（update_dlt_d1.py 每日 10:00，另 21:45 于大乐透开奖日）——晚间开奖
（排列 20:30 / 福彩3D 21:15 / 双色球 21:15）要等次日早晨才入库、复盘
也算不了。足彩工作流每晚 21:45 在开奖之后运行，故晚间兜底挂在这里，
让开奖当晚落库。

原先这四个钩子内嵌在 scripts/write_football_d1.py 的生成阶段串行
执行，每个钩子内部又有多次冷启动 wrangler 查 D1 与经 Tailscale 调
本地模型的 AI 调用，各自带 60–120 秒超时预算；外部服务一慢就逐个
烧满，足彩第 8 步被拖过 job 的 20 分钟硬顶（2026-12-09 三轮
cancelled）。现改为足彩工作流里的独立 step 调用本入口：

- 与足彩发布完全隔离：本入口失败/超时不影响足彩已发布结果
  （工作流侧另有 step 级超时与 continue-on-error）；
- 整段钩子共享一个总截止（HOOKS_TOTAL_BUDGET_SECS=120 秒，经环境
  变量 DLT_LOTTERY_HOOKS_DEADLINE 下发给各钩子与 review_cycle，
  替代各入口 60–120 秒预算的串行叠加）；预算耗尽后未跑的彩种整段
  跳过——各钩子本就 fail-open 且语句全是 INSERT OR IGNORE，
  大乐透主通道下轮会兜底补齐，无副作用；
- 本入口恒 exit 0（尽力而为）。
"""
from __future__ import annotations

import importlib
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / ".verify_tmp/lottery_evening_d1.sql"
HOOKS_TOTAL_BUDGET_SECS = 120
# 主通道（scripts/update_dlt_d1.py，大乐透工作流 job 硬顶 60 分钟）
# 四彩种钩子共享预算（2026-12-11 排产修复；同日 08:39 所有者拍板
# 放到 20 分钟，一劳永逸）：旧值与晚间兜底同为 120 秒，模型引用修对
# 后实证装不下——2026-12-11 生产 run 48673473997 双色球第一链跑完
# 五段，后续生成与福彩3D/排列三/排列五分段全是 budget exhausted
# before segment 1/5。先放 900 秒（提交 721bd17）生产 run
# 48677934393 四链全跑完，但实测单彩种约 3.5 分钟（C 出号＋走势
# 分段链五段＋汇总＋合成/复盘改进＋D1 查询与抓取，比事前估算 180 秒
# 慢）、四彩种钩子实际用约 13.5 分钟，900 秒余量只有约 90 秒（一成），
# 慢轮次或重试多时排最后的排列五仍可能偶发降级。故定 1200 秒：
# 对实测约 13.5 分钟留约 6.5 分钟余量（一次冷加载约 25 秒，请求级
# keep_alive 一轮只冷一次；重试与慢轮次都装得下）。整轮最坏：非钩子
# 步实测约 7–12 分钟（2026-12-11 900 秒轮整轮 20 分 43 秒）＋钩子
# 满额 20 分钟 ≈ 32 分钟，距 60 分钟硬顶余量充足。预算仍是硬封顶：
# 外部服务挂死时整段最多烧 1200 秒，未跑彩种 fail-open 跳过、下轮
# 补齐，耗尽日志可见。晚间兜底（本入口）保持 120 秒只保开奖入库，
# 不随主通道放宽——足彩 job 硬顶 20 分钟、钩子 step 级超时 4 分钟。
MAIN_HOOKS_TOTAL_BUDGET_SECS = 1200

HOOKS = [
    ("ssq", "scripts.update_ssq_d1", "append_ssq_updates"),
    ("fc3d", "scripts.update_fc3d_d1", "append_fc3d_updates"),
    ("pl3", "scripts.update_pl3_d1", "append_pl3_updates"),
    ("pl5", "scripts.update_pl5_d1", "append_pl5_updates"),
]


def main() -> int:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    deadline = time.time() + HOOKS_TOTAL_BUDGET_SECS
    os.environ["DLT_LOTTERY_HOOKS_DEADLINE"] = str(deadline)
    for name, module_name, func_name in HOOKS:
        if deadline - time.time() <= 0:
            print(f"lottery hook {name}: skipped (shared budget exhausted)")
            continue
        try:
            module = importlib.import_module(module_name)
            getattr(module, func_name)(str(OUTPUT))
            print(f"lottery hook {name}: appended evening updates")
        except Exception as exc:  # games must never break the caller
            print(f"lottery hook {name} failed: "
                  f"{type(exc).__name__}: {str(exc)[:160]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
