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
# 四彩种钩子共享预算（2026-12-11 排产修复，所有者批准约 15 分钟）：
# 旧值与晚间兜底同为 120 秒，模型引用修对后实证装不下——2026-12-11
# 生产 run 48673473997 双色球第一链跑完五段，后续生成与福彩3D/排列三/
# 排列五分段全是 budget exhausted before segment 1/5。按实测算账：
# 单彩种 C 出号约 17 秒＋走势分段链五段（单段 13.5–17.5 秒）＋汇总
# 约 105 秒＋合成/复盘改进约 30 秒＋D1 查询与抓取约 20–40 秒 ≈ 180 秒，
# 四彩种约 720 秒，再留一次冷加载（约 25 秒，请求级 keep_alive 一轮
# 只冷一次）与重试余量，定 900 秒。整轮最坏：非钩子步实测约 7–12 分钟
# （2026-12-11 晨整轮 9 分钟含 120 秒钩子；近轮最长 14 分钟）＋钩子
# 满额 15 分钟 ≈ 27 分钟，距 60 分钟硬顶余量充足。预算仍是硬封顶：
# 外部服务挂死时整段最多烧 900 秒，未跑彩种 fail-open 跳过、下轮补齐，
# 耗尽日志可见。晚间兜底（本入口）保持 120 秒只保开奖入库，不随主
# 通道放宽——足彩 job 硬顶 20 分钟、钩子 step 级超时 4 分钟。
MAIN_HOOKS_TOTAL_BUDGET_SECS = 900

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
