## 2027-01-03 — Phase 17 Task #03 恢复大乐透自动发布

基线 b5a32c8，正式首页仍显示 26149 期开奖和 26150 期推荐。运行 #396 在复盘报告写回校验失败。后区观察结果以列表写入 JSON；27001 已开奖且无正式快照，明确记录漏发并从 27002 恢复。回滚方式为撤销本修复提交，保留已有发布快照。

## 2026-12-29 · Phase 17 Task #02 大乐透开奖走势图

首页最新开奖下方和趋势页增加青橙点阵图，支持 30、50、100、300 期、固定表头和期号、后区跳转、放大。只读原有开奖文件，不改选号。390 和 1366 宽度本地浏览器验证通过。回滚可撤销本次提交。

## 2026-12-29 — Phase 17 Task #01 生产验收通过

[PR #67](https://github.com/zzz7491/dlt-assistant/pull/67) 已于 12 月 28 日合入。[正式任务 52291306929](https://github.com/zzz7491/dlt-assistant/actions/runs/52291306929) 部署到 Cloudflare Pages 成功。两个域名首页、脚本、推荐、复盘、快照均 HTTP 200，33 条快照逐条校验通过。第 26149 期锁定值未变。实站展开可见分区加权说明，浏览器记录的报错来自扩展。

第 26150 期决策读取第 26149 期核算结果（前区 0、后区 1），A 至 E 中前区 E 占 23.26%，后区 D 占 29.17%。决策与正式单注一致，网页 AI 解读、复盘均完成。实验继续观察，未验证预测增益。详见 [本期决策](reports/dlt_reviews/26150.json)。回滚代码可撤销 1ca4b11，保留已发布快照。

## 2026-12-28 — Phase 17 Task #01 大乐透先复盘再推荐（分支验证记录）

选号前核验锁定主推、计算差值与结构偏差。新增只读数据回放和实验区策略切换，未改变正式策略优先级。详见 [范围、测试与回滚](docs/dlt-structure-v2.md)。部署结果见 12 月 29 日验收记录。

## 2026-12-25 — 每日运行状态归档（待合并）

工作流静态检查 15 项通过，合并后可在每日任务的 Artifacts 中核对 last-run-status-<run_id>。回滚可撤销本次提交。

## 2026-12-11 — 主通道钩子预算 1200 秒（所有者 08:39 拍板，900 秒余量偏薄项销账）

主通道四彩种共享预算 900→1200 秒（MAIN_HOOKS_TOTAL_BUDGET_SECS），晚间兜底保持 120 秒。依据：900 秒轮 run 48677934393 实测单彩种约 3.5 分钟、钩子约 13.5 分钟、整轮 20 分 43 秒，余量一成；1200 秒留约 6.5 分钟余量，最坏整轮约 32 分钟 vs job 硬顶 60 分钟。下一条「是否再放宽到 1200 秒待所有者拍板」就此销账（mo 2026-12-11 08:39 点选「预算放到20分钟，一劳永逸」）。详见 CHANGELOG 2026-12-11 1200 秒条。生产验收（提交 226effe 推送自动触发 run 48683802011，success，00:41:35–00:58:06 UTC 整轮 16 分 31 秒，数据提交 491553f，正式域名可达）：四彩种合成存证逐链更新且均含 C-AI 与 D-走势AI（双色球 26143 08:50:16、福彩3D 2026331 08:51:59、排列三 26331 08:54:03、排列五 26331 08:57:27，北京时间），data/ai_pick_diag.json 与改前逐字一致、五彩种缺段/降级计数零增量。本轮比 900 秒轮快（钩子未吃满），1200 秒余量在慢轮次才真正用得上。

## 2026-12-11 — 四彩种钩子预算分档（主通道 900 秒，生产验收通过，余量偏薄）

主通道四彩种共享预算 120→900 秒（MAIN_HOOKS_TOTAL_BUDGET_SECS，scripts/run_lottery_hooks.py 定义、scripts/update_dlt_d1.py 下发），晚间兜底保持 120 秒。算账：四彩种实测约 720 秒＋冷加载与重试余量；整轮最坏约 27 分钟，job 硬顶 60 分钟。新增 7 项回归、相关 25 项全过。详见 CHANGELOG 2026-12-11 预算分档条。生产验收（2026-12-11 08:02 推送触发 run 48677934393，success，整轮 20 分 43 秒，数据提交 b53d692，Pages 已部署）：钩子步 08:08:19–08:22:28 共 14 分 09 秒（预算 900 秒自大乐透增量后起算，实际用约 13.5 分钟、余量约 90 秒偏薄）；四彩种合成存证逐链齐全且均含 C-AI 与 D-走势AI（双色球 26143 08:12:13、福彩3D 2026331 08:16:37、排列三 26331 08:19:04、排列五 26331 08:22:25），ai_pick_diag 五彩种缺段/降级计数零增量（上轮 fc3d/pl3/pl5 全 budget exhausted）；Mac Ollama 本轮 CI 73 个 200、27 个 404（首试旧名，密钥未改名前残留），末请求 08:22:25 后模型按 keep_alive 自动卸载、08:25 查空载。复式本期仍冻结未重跑。遗留：900 秒余量约一成，慢轮次/重试多时排列五仍可能降级（fail-open、日志可见）；整轮距 60 分钟硬顶很宽，是否再放宽到 1200 秒待所有者拍板。

## 2026-12-11 — 模型引用四处支路退化修复（已上线，生产工作流验收通过，遗留两项）

分段研判/ai_pick 本地链/复盘反思/复式生成四处已删模型名无兜底已修复：配置名在前＋qwen4:35b-a3b-local 兜底、404 顺延、降级日志可见、分段链独立 360 秒预算（钩子内共享封顶）、请求级 keep_alive=120（全局冷备不动）。验证：新增 9 项回归全过、全量零新增回归（473 项失败集合与基线逐项相同）、真实链本机 5/5 段全 ok 无缺段（104.5 秒）。详见 CHANGELOG 2026-12-11 条。生产验收（2026-12-11 07:33 推送触发 run 48673473997，success，数据提交 678befc，Pages 已部署）：大乐透分段 5/5 全 200 无缺段（diag dlt 计数零增量，C/E/F 齐全）；复盘反思本轮真生成（qwen4:35b-a3b-local，旧名 404 一次即切路由）；Mac Ollama 本轮 32 个 200、21 个 404 全为首试旧名（每处一次、随即兜底 200），无 gemma3 分段 404；末请求后模型按 keep_alive 自动卸载、空载。复式本期已冻结未重跑 AI 选择（26142 仍为修复前 unavailable 冻结值），下一新期首次真实行使，单测已钉死 404 切路由。遗留：两个模型密钥改名待所有者二次确认；四彩种钩子 120 秒共享预算下走势分段仍可能缺段，排产另行拍板。

## 2026-12-07 — 足彩 cancelled 先行缓解（已上线，待生产轮次观察）

治本（c05c6a2：工作流超时 12→20＋推送竞态重试）仍待所有者推送或给 GitHub App 增授 workflows 权限。本轮先行缓解已落地：ai_pick 单次调用 60 秒硬超时＋可降级（预算耗尽跳过 AI 出号走静态路径）、_env_chain 本地路由模型名兜底与 fa458f6 对齐（详见 CHANGELOG 2026-12-07 条）。验证：足彩四件套 49 项全过、全量 504 项零新增回归。待观察：下一轮足彩生产运行（17:15 起）的 conclusion 与步 8 时长，结果补记仓库外诊断文件 football-cancel-diagnosis-20261207.md「缓解执行」节。

## 2026-12-06 — 足彩断档五周治本（已上线并通过生产验收，遗留两项）

足彩自 2026-10-24 后断档五周（正式站停在 26143 期、27 期未发布、AI 自 26150 期缺失），经产出核对岗抓获并完成诊断（双根因：AI 白名单漏自家网关、期号锚点永锚 26143＋候选 +8 硬顶；三根因：密钥模型名被 Qwen4 换代下线）。已施工：白名单对齐（25d6451）、discovery 取消 +8 硬顶解搁浅（6f421f5，案 B）、锚点一次性推进 26179＋归档 26140 年份脏数据修正（76e4a11）、本地路由当前生产模型兜底（fa458f6）＋兜底令牌预算 8000（c8f658a）。验证：足彩 40 项测试全过、全量 504 项零新增回归、本地 discovery 自 26143 直切 26179；生产运行 47587889651 全绿（五周来首次 success），正式站 26179 期 ai=completed、验收复核通过。遗留：①工作流超时 12→20＋推送竞态重试已备好但 GitHub App 无 workflows 权限，待所有者推送或增授权限；②26152–26178 按所有者定版只回补开奖信息（脚本已备），本机出口被澳客 WAF 限流 405，待解除后执行。详见 CHANGELOG 2026-12-06 条。

## 2026-11-28 — 大乐透复盘 review canonical 补挂修复（已上线，待今晚生产轮次验收）

26135 期复盘连三晚 invalid_response（unverified_numeric_next_focus_9）已治本：根因为合并校验前的 canonical 证据补挂只覆盖 analysis、review 的 next_focus 复述事前分析数字（遗漏9期，只存在于 prior_analysis）时无兜底。scripts/ai_cycle.py 已按同机制给 review 的 next_focus 补挂 prior_analysis＋draw（详见 CHANGELOG 2026-11-28 条）。验证：全量测试零新增回归；26135 上下文针对性复现改动前失败、改动后通过；生产模型 qwen3.6:35b-a3b 真实生成 26135 复盘一次 completed。待验收：2026-11-28（周六）晚生产轮次 statuses.review 应为 completed。

## 2026-11-17 — AI 链修复第一阶段 P1–P5（代码完成并上线，待生产轮次验收）

按 2026-11-17 审计提案（ai-selfimprove-audit）与所有者批准的顺序（先闭环 P1–P5、再走势输入 P6–P8、后度量 P9–P11）执行第一阶段：P1 ai_cycle 失败可观测化（ai_cycle_diag 落盘）、P2 解 awaiting_review 阻塞（degraded=review_stale）、P3 失败不清空产物（归档回填 + guidance 兜底）、P4 四彩种复盘闭环（src/common/review_cycle.py，程序核算错因 + improvement/verdict + synthesize 喂回存证）、P5 E-走势AI 分段链降级续跑（ai_pick_diag 计数）。提交：55cf32e / d9ac7b2 / 521337b / 0bad570 / 030fbd3。全量测试零新增回归（失败集合与基线逐项相同）；本地以生产数据实跑验收通过（详见 CHANGELOG 2026-11-17 条）。待验收：2026-11-17 晚双色球生产轮次（P4 首次真实运行）、2026-11-18 大乐透轮次（P1–P3/P5）。第二阶段 P6–P8 可直接衔接。

## 2026-10-15 — Phase 14 竞彩足球模块（开发完成，待上线验收）

按用户要求新增竞彩足球：澳客竞彩页自动发现在售场次（按场次停售时间过滤），胜平负复用多因素模型（市场/排名/近期状态/交锋/休息），让球胜平负以让球市场隐含概率加模型边际倾斜；推荐按场次冻结（以正式站已发布结果为准），并生成稳健2串1/进取3串1串关建议。竞彩搭载现有足彩工作流运行（周期脚本尾部尽力执行、D1 写入脚本顺带写竞彩快照），球队动态继续写入共享球队档案（JC<日期> 标签）。

## 2026-10-15 — Phase 13 Task #48 足彩自动换期与球队存档（两步均已完成并上线）

第一步自动换期（PR #16/#17）：澳客源自动发现最新在售期号、切换并冻结，正式站赔率自动刷新。第二步球队存档与每期动态（PR #18/#19/#20）：每期抓取 14 场双方近10场战绩/休息天数/历史交锋，因素完整度 0.43→0.86，球队档案与每期快照进 D1 长期累积，正式站验收通过（14/14 场带动态数据、AI 解读完成）。伤停无结构化可靠来源，保持不编造。任务文档：`docs/tasks/PHASE13-TASK48-FOOTBALL-AUTO-DISCOVERY.md`。

## 2026-10-15 — Phase 12 Task #47 足彩D1与多因素分析（开发验证中）

足彩当前期正在升级为D1主数据源：保存14场身份与因素、冻结14场/任选九方案、AI解释和当前期复盘；不建设长期赛果/比分历史库。页面保留静态降级，大乐透全链路隔离不变。任务文档：`docs/tasks/PHASE12-TASK47-FOOTBALL-D1-MULTIFACTOR.md`。

## 2026-10-15 — Phase 12 Task #46 多彩种工作流与足彩首期（已上线并通过生产验收）

已将大乐透闭环提炼为九步多彩种交付工作流，并按隔离优先原则新增传统足彩“胜负彩14场 + 任选九”模块。第26143期包含官方赛程身份、公开指数换算、14场五双方案、任选九方案、在线免费AI解释、赛后冻结复盘、移动页面和独立自动任务。PR #7、#8、#9、#10 已合并；足彩生产运行 38699799425 成功，正式站显示“AI 已完成本期分析”。大乐透生产运行 38698660192 同期成功，26117开奖与26118推荐保持正常。

## 2026-10-15 — Phase 11 Task #45 前端技术信息隐藏（已上线并通过生产验收）

按用户要求清理所有公开页面中的后台运行信息：隐藏在线模型名称、生成时间、提示词版本、内部规则处理、文件路径、接口/缓存状态、评分版本及内部参数；保留后台数据、自动任务、AI分析和原有功能。新增公开展示回归测试，41项相关测试通过。PR #6 已合并，生产运行 38689257536 成功；正式站全部公开页面验收通过。

## 2026-10-15 — Phase 11 Task #44 完整AI闭环（已上线并通过生产验收）

用户授权补齐综合分析、正式单注和复式理由、开奖后复盘、下一期参考。原号码/快照/评分/复盘JSON/存储不改。
新增独立AI归档、7奖级精确结算、成功缓存与失败补试、身份匹配与页面隔离。77项本地测试PASS；真实免费模型闭环与手机浏览器检查PASS。经规则核验的AI结果已归档，原始模型记录按hash保留；正式站已发布并完成生产验收。GitHub Actions 生产运行 38666739397 成功，线上AI分析与复盘均为 completed，原冻结号码保持不变。
任务文档：docs/tasks/PHASE11-TASK44-FULL-AI-CYCLE.md。旧实验9奖级口径登记为既有技术债，本次不改旧实验代码。

## 2026-10-15 — Phase 11 Task #43 在线免费模型已连通

2026-10-15 08:33 中国时间：GitHub Actions run 38660623874 / job 116180736331 success。AI_CONNECTIVITY、SCHEMA_AND_EVIDENCE、ALL_PUBLIC_DATA_UNCHANGED 均 PASS。实际模型 nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free，免费路由测试返回合法10+3候选（仅内存测试，不发布、不替换当前8+4）。
三个仓库Secrets已实际验证。下一期按原生产流水线调用AI；当前期已冻结结果不变。本次未部署业务改动。

## 2026-10-15 — Phase 11 Task #42（已上线；真实 AI 接入待配置）

用户授权补齐奖金公告、具体推荐理由与独立复式方案，原单注及冻结快照不变。
57 项针对性测试 PASS；两轮 GitHub Chromium 检查 PASS。PR #4 已合并，生产 workflow 38657755719 success，Pages ee660575 已实际部署。正式域名已验证：26117 奖金表与26116切期、26118原单注/复式/复盘正常，页面来源无JS错误。
真实 AI 接口已实现，模型凭据需在 Actions Secrets 配置；未配置时如实显示统计版本，不标注 AI 已参与。
权威任务文档：docs/tasks/PHASE11-TASK42-AI-COMPOUND.md。


## 2026-10-09 — Phase 11 Task #41 开奖详情（功能分支待生产验收）

- 26114 快照哈希修复并经完整性校验；自动流水线 run 37923370464 PASS，正式站更新至 26114，下一期 26115，26114 冻结推荐复盘可见。
- 官方公告详情采集与首页展示在 feature/official-draw-details；隔离 CI 两次 PASS，最近十期验证通过。合并部署和历史回填仍待完成。
- 权威任务文档：docs/tasks/PHASE11-TASK41-OFFICIAL-DRAW-DETAILS.md。

# 当前项目状态

## 当前阶段

**P4 PRODUCTION HARDENING & PRODUCT INTEGRITY — P4-5 SCHEDULED OPERATIONS / DAILY PIPELINE RESILIENCE（本地 commit；待 push；NO_DEPLOY_REQUIRED）**

### P4-5 DAILY PIPELINE RESILIENCE (2026-10-02) = ✅ 代码 GREEN（149/149 tests PASS）

| 项目 | 结果 |
|---|---|
| 目的 | 将 P4-4 readiness/backup/recovery 接入日常流水线；强化 scheduler/publisher/D1/Git/deploy 失败隔离与状态表达（非预测研究、不改 recommendation semantics） |
| 审计 | F1–F24 故障模式（24 类）+ 7 个韧性缺口（G-5a..g） |
| 新增工具 | `scripts/ops_status.py`（结构化状态 + failure taxonomy + secret 清洗）、`scripts/check_local_prepublish.py`（本地 pre-publish integrity gate，无需 CF auth） |
| workflow 强化 | publisher 前 backup（D2 阻断）+ pre-publish gate（D6）；scheduler 失败 → SCHEDULER_FAILURE + exit（D5）；history-lag 显式（D4）；D1 失败 → LOCAL_PUBLISHED_D1_FAILED + D1_FAILURE（D8）；git push overlap-aware fail-closed no-force（D9/D14）；deploy 区分 ACCOUNT_MISMATCH/AUTH_EXPIRED/DEPLOY_FAILURE（D11/D12）；final ops_status dump（P17） |
| 契约 | D1–D18 冻结于 `docs/architecture/P45-DAILY-PIPELINE-RESILIENCE-CONTRACT.md` |
| Runbook | `docs/runbooks/DLT-DAILY-PIPELINE.md`（正常 + 12 类故障处置） |
| 测试 | P4-1 28 + Guard 17 + P4-2 12 + P4-3 23 + P4-4 15 + P4-5 24 + publisher 16 + p0 14 = **149/149 PASS** |
| 完整性 | 26112 `bea8ef87...` / 26113 不变（本地 + 生产只读）；变更面仅 workflow + 新 scripts/test/docs/reports；无 recommender/scoring/weights/window/RNG/历史 snapshot 改动 |
| 部署 | **NO_DEPLOY_REQUIRED**（本阶段不改 public/functions/Pages bundle） |

### 前序门禁（均 CLOSED 或代码 GREEN）
- **P4-4 OPERATIONAL OBSERVABILITY / RECOVERY READINESS**: CLOSED（readiness PASS、backup VERIFIED、26112/26113 immutable、recovery dry-run PASS）。
- **P4-3 PUBLICATION LIFECYCLE HARDENING**: CLOSED（G1/G2 → F1/F2）。
- **P4-2 PRODUCTION WORDING INTEGRITY**: CLOSED（deploy 334b5106）。
- **P4-1 DETERMINISTIC RECOMMENDATION RNG**: CLOSED。

**账户守卫**: ACTIVE / CLOSED（`scripts/check_cloudflare_account.py`，expected `8770e491...`）。

**下一步（未授权）**: P4-5 是否正式关闭取决于 push（本沙箱 Keychain 阻断）；NO_DEPLOY_REQUIRED。P4-6 仅在确有实质价值时提议（如：将 last-run-status.json 作为 GitHub Actions 持久 artifact + 告警 surface；或 D1 只读连接健康检查）。

### P4-4 OPERATIONAL READINESS (2026-10-02) = ✅ 代码 GREEN（125/125 tests PASS）

| 项目 | 结果 |
|---|---|
| 目的 | production observability / recovery readiness（非预测研究、不改 recommendation semantics） |
| 可观测性 gap | G-OBS-1/2/3/4（无结构化 status、publish 未记 per-issue upsert+hash、无 failure class、history-lag 未记录） |
| 恢复 gap | G-REC-1/2/3（无发布 store 备份、无恢复校验器、无 runbook） |
| 新增工具 | `check_production_readiness.py`（只读 PASS/FAIL）、`recovery_check.py`（dry-run-first restore）、`backup_published_store.py`（append-only + hash manifest） |
| 最小代码增强 | `src/publisher.py` main() 打印 per-issue upsert status + fail-closed（观测 only，无逻辑改动） |
| 契约 | R1–R12 冻结于 `docs/architecture/P44-RECOVERY-READINESS-CONTRACT.md` |
| Runbook | `docs/runbooks/DLT-PRODUCTION-RECOVERY.md`（7 类故障 symptom/diagnosis/safe-command/do-not-do/verification） |
| 测试 | P4-1 28 + Guard 17 + P4-2 12 + P4-3 23 + P4-4 15 + publisher/p0 30 = **125/125 PASS** |
| 完整性 | 26112 `bea8ef87...` / 26113 不变；src/ 仅 publisher.py 观测日志；无 algorithm/scoring/weights/RNG/历史 snapshot 改动 |
| 安全 | 全部工具 fail-closed / dry-run-first；不写生产 D1；不泄露 secret；恢复需显式授权 + hash 校验 |

### P4-3 / P4-2 / P4-1（前序，均 CLOSED 或代码 GREEN）
P4-3 PUBLICATION LIFECYCLE HARDENING（G1/G2 修复 F1/F2，23/23）；P4-2 WORDING INTEGRITY（CLOSED，deploy 334b5106）；P4-1 DETERMINISTIC RNG（CLOSED）。

**账户守卫**: ACTIVE / CLOSED（`scripts/check_cloudflare_account.py`，expected `8770e491...`）。

**下一步（未授权）**: P4-5 Scheduled Operations / Daily Pipeline Resilience（如 P4-4 正式关闭后）。push/deploy 待授权；注意本沙箱 Cloudflare OAuth 已过期，本地 deploy 需 `wrangler login` 或 `CLOUDFLARE_API_TOKEN`。

---

## P4 前序门禁汇总

**P4 PRODUCTION HARDENING & PRODUCT INTEGRITY**（P4-1 完成 CODE_GATE + production deploy + smoke）

### P4-3 PUBLICATION LIFECYCLE HARDENING (2026-10-02) = ✅ 代码 GREEN（110/110 tests PASS）

| 项目 | 结果 |
|---|---|
| 目的 | publication integrity / lifecycle hardening（非预测研究、不改 recommendation semantics） |
| 缺陷 | G1 CRITICAL: corrupt store 静默重置 wipe 历史快照 (I3/I4/I12)；G2 HIGH: 非原子写 _write_json (I5) |
| 修复 | F1: upsert fail-closed `corrupt` 状态 + publish() corrupt 分支；F2: tempfile.mkstemp + fsync + os.replace 原子写 |
| 修改面 | **仅 `src/publisher.py`**（+ tests/docs/reports）；算法/selector/scoring/weights/RNG/data/snapshot/UI 全部 UNCHANGED |
| 测试 | P4-1 28 + Guard 17 + P4-2 12 + P4-3 23 + publisher 30 = **110/110 PASS** |
| 完整性 | 26112 hash `bea8ef87...` 不变；26113 不变；对抗场景 A–L 全 PASS |
| 产物 | `src/publisher.py`(F1/F2)、`tests/test_p43_publication_integrity.py`(23)、`reports/p43-{publication-lifecycle-baseline,publication-callgraph,integrity-audit}.md/json`、`docs/architecture/P43-PUBLICATION-INTEGRITY-CONTRACT.md` |

### P4-2 CLOSED (2026-10-02)
P4-2 PRODUCTION WORDING INTEGRITY = ✅ CLOSED（57/57 PASS，guard deploy `334b5106`，smoke PASS）。

**账户守卫**: ACTIVE / CLOSED（`scripts/check_cloudflare_account.py` fail-closed，expected `8770e491...`）。

**下一步（未授权）**: P4-4 Operational Observability / Recovery Readiness（如 P4-3 正式关闭后）。push/deploy 待授权。

---

## P4-1（前序，2026-10-02）

**P4 PRODUCTION HARDENING & PRODUCT INTEGRITY**（P4-1 完成 CODE_GATE + production deploy + smoke）

**最新门禁（2026-10-02）**: DLT P4-1 DETERMINISTIC RECOMMENDATION REPRODUCIBILITY GATE = ✅ CODE_GATE PASS

| 项目 | 结果 |
|---|---|
| 缺陷 | RNG DEFECT CONFIRMED = YES（生产 `recommend.seed:null` → `random.Random(None)` 非确定） |
| 根因 | 单 `rng=random.Random(None)` 入口；seed 仅来自 `cfg["recommend"]["seed"]` |
| 修复 | 新增 `src/deterministic_rng.py`（SHA-256 → 256-bit seed）+ `src/scheduler.py` seed=None 注入块（最小 diff） |
| seed 契约 | SHA-256(game_id\|target_issue\|strategy_id\|algorithm_version)；相同 identity → 相同 seed；不以命中率选择 |
| 同 context 可复现 | YES（100 contexts × 10 repeats，unique=1，100/100） |
| 跨进程可复现 | YES（20 contexts，process A == B，20/20） |
| 显式 seed 兼容 | YES（seed 0/1/20260930 不变） |
| 发布语义幂等 | YES（snapshot_hash 排除 published_at；upsert created/unchanged/conflict 正确） |
| 并发一致 | YES（双 worker 同 payload） |
| seed 碰撞 | 0（1000 synthetic identities） |
| 完整性 | A/B/D 算法 / SELECTOR / WEIGHTS / recent_issues=1000 / 26112 snapshot / UI / ML 全部 UNCHANGED；仅 `src/scheduler.py` tracked 修改 |
| 26112 | hash `bea8ef87f3f137238686ae52712f922956215408f0cf54187b9295d8f1ae5fad` 复核不变 |
| 测试 | `tests/test_p41_deterministic_rng.py`（28 tests / 41 assertions，stdlib unittest）全部 PASS |
| 发布 | **CODE_GATE = PASS；PRODUCTION_DEPLOY_AUTHORIZED = NO；PUSH NO / DEPLOY NO** |

产物：`src/deterministic_rng.py`、`src/scheduler.py`（seed 注入块）、`tests/test_p41_deterministic_rng.py`、`docs/architecture/DETERMINISTIC-RNG-CONTRACT.md`、`reports/p41-rng-callgraph.md`、`reports/p41-rng-before.json`、`reports/p41-rng-after.json`、`reports/p41-seed-contract.json`、`reports/p41-production-diff.json`、`reports/P41-DETERMINISTIC-RNG-REPORT.md`、`scripts/p41_{repro_before,determinism_after,check_26112}.py`。

**下一步（未授权）**: P4-2 及任何生产 deploy 均待用户明确指令；本轮 STOP。

---

## P3 RESEARCH PHASE = CLOSED（前序，2026-10-01）

**P3 RESEARCH PHASE = CLOSED**（P3-1..P3-5 全部 PASS；本地 commit，未 push/deploy）

**最新收口门禁（2026-10-01）**: DLT P3-5 RESEARCH CLOSURE & PRODUCTION SIMPLIFICATION DECISION GATE = ✅ PASS

| 项目 | 结果 |
|---|---|
| 核心发现 | B7_CURRENT（最复杂流水线）full mean 1.0544，在 B0-B7 中排倒数第 3；简化反事实 CI 均含 0 |
| 复杂度 | CURRENT = 5 因子 + OOS walk-forward + 4 候选 + selector（最高工程成本，无预测收益） |
| C RNG 可复现性 | **REPRODUCIBILITY_RISK = YES**（seed=None；标记，不改；修复：deterministic/snapshot-bound/移除 RNG） |
| 1000-draw 窗口 | **KEEP_1000_TEMPORARILY**（区分 data retention 与 analysis window；无确认性证据） |
| P2/P3 统一解释 | 所有表观 edge 在 fair-null + Holm + holdout + 可复现口径下消失；流水线为娱乐/分析系统，非预测器 |
| 产品语义 | explanation.py 免责 PASS；experiment.html 预测词标记待未来修订（本 Gate 不改 UI） |
| P35 方向 | **KEEP_CURRENT_TEMPORARILY**（simplification_warranted_for_engineering=True，非部署授权） |
| 研究停止规则 | STOP FEATURE MINING / SELECTOR TUNING / ML ESCALATION（须按 EXPERIMENT-CONTRACT 预注册新假设） |
| 生产完整性 | 生产文件 / 26112 / recent_issues=1000 / dataset SHA 全部 UNCHANGED；PUSH NO / DEPLOY NO |

产物：`src/evaluation/research_closure.py`、`scripts/evaluate_research_closure.py`、`tests/test_p35_research_closure.py`（27/27）、`reports/p35-{evidence-ledger,component-inventory,baseline-comparison,production-options}.json` + `P35-SIMPLIFICATION-DECISION.md` + `P3-RESEARCH-CLOSURE.md` + `docs/research/EXPERIMENT-CONTRACT.md`。

### P3-4 研究门禁（2026-10-01）：DLT P3-4 SELECTOR EDGE DECOMPOSITION & ROBUSTNESS GATE = ✅ PASS

| 项目 | 结果 |
|---|---|
| 唯一研究问题 | 解释 CURRENT selector 早期表观优势（P2-2 S1 vs S7 Δ0.051 未确认）的机制 |
| 一致性 | pick_T0 == manual compute_final_scores on P2-3 cache：**0/900 mismatch** |
| CURRENT selector mean | full OOS **1.0544** / holdout **1.0363**（低于 fair-random 1.0563 与 freq-matched null 1.0616） |
| candidate set | CURRENT − candidate mean4 = −0.0092；候选 hits 两两 pearson ≤ 0.116、pairwise ≈ 0（可互换） |
| selection-conditional | C 选中时 C 均值 0.9294 < 无条件 1.0731；counterfactual：C 选中期中 D/A 更高 |
| margin calibration | Spearman(margin, advantage) ≈ 0 → **SELECTOR CONFIDENCE NOT CALIBRATED** |
| confirmatory H1-H4 | 全部 **Holm p = 1.0**，效应量 ≈ 0 |
| 机制标签 | **SEED_DEPENDENT + UNCALIBRATED_SELECTOR + ERA_DEPENDENT + NOISE_COMPATIBLE**（无 ROBUST edge） |
| 结论 | 无稳定 selector edge；早期表观优势 = 候选可互换 + C 偏好 + seed 偶然 + era 波动 + 高噪声 |
| ML 门 | RECONSIDERATION WARRANTED: **NO**（无 stable/holdout-confirmed/seed-robust/era-robust 机制） |
| 生产完整性 | selector/权重/candidate/C seed/1000cap/26112/frontend 全部 UNCHANGED；PUSH NO / DEPLOY NO |

产物：`src/evaluation/selector_decomposition.py`、`scripts/evaluate_selector_edge.py`、`tests/test_p34_selector_decomposition.py`（34/34）、`reports/p34-{selector-definition,selection-before-holdout,selector-results}.json` + `reports/P34-SELECTOR-EDGE-REPORT.md`。

### P3-3 研究门禁（2026-10-01）：DLT P3-3 FEATURE VALIDITY & ABLATION GATE = ✅ PASS

| 项目 | 结果 |
|---|---|
| 数据集 | 2930 draws，SHA `ba4bfb09…` 复验一致（frozen dataset 未变） |
| 严格 OOS | 1930 共同目标（dev 1544 / final holdout 386），无未来泄漏（feature 只用 issues[:t]） |
| LEVEL 1 单号特征 | 前/后区全特征 ROC-AUC ≈ 0.49–0.51、\|Spearman\| ≤ 0.01 → 无判别力 |
| LEVEL 2 候选特征 | \|Spearman\| ≤ 0.03 → 与命中数无关联 |
| D 消融（one-feature-at-a-time ×9） | 全部 Holm p = 1.0（移除任一特征不显著改变 OOS 命中） |
| 冗余组 | cur_omit~omit_ratio(ρ≈0.99)、freq_ratio~avg_omit(ρ≈0.89) |
| SUPPORTED 特征 | **0 个**；FRONT/BACK freq·omit·hot/cold·structure = 全 UNSUPPORTED/REDUNDANT/INCONCLUSIVE |
| 结论 | NO IDENTIFIABLE PREDICTIVE FEATURE；ML 不被证据支持 |
| 生产完整性 | 算法/权重/selector/window/1000cap/26112/frontend 全部 UNCHANGED；PUSH NO / DEPLOY NO |

产物：`src/evaluation/feature_study.py`、`src/evaluation/feature_ablation.py`、`scripts/evaluate_features.py`、`scripts/_p33_ablation_worker.py`、`tests/test_p33_feature_study.py`（36/36）、`reports/evaluation/p33-feature-{definition,results}.json` + `p33-feature-selection-before-holdout.json` + `P33-FEATURE-STUDY-REPORT.md`。

### Phase 17 历史阶段

**Phase**: Phase 17 - 产品基线恢复与 P0/P1 全链路（WP0 → CHECKPOINT-1 → RELEASE-1）  
**Task**: RELEASE-1 TODAY-USABLE 发布门禁  
**Status**: ✅ 本地 5 commit 完成（`6d4170b`/`282670c`/`1fa2235`/`fb31d45`/merge `e63f552`）+ CHANGELOG/TASK_STATUS 记录已提交；⚠️ push 阻塞（环境无 github 凭据），部署与线上 smoke 待凭据到位后执行

### 里程碑记录（2026-09-30）

| 里程碑 | 状态 | 对应 commit |
|---|---|---|
| WP0 Recovery（mid-rebase 73 文件删除恢复，push-clean bundle 为源） | ✅ PASS | 恢复基线 |
| P0 不可变发布快照（published==snapshot==review 一致性） | ✅ PASS | `1fa2235` |
| P1-1 唯一推荐前端（移除 A/B/C/D 网格） | ✅ PASS | `1fa2235` |
| P1-2 确定性解释引擎（src/explanation.py，纯 stdlib） | ✅ PASS | `1fa2235` |
| P1-3A 移动优先趋势页（L1 摘要 / L2 紧凑矩阵+Focus / L3 折叠全矩阵） | ✅ PASS | `fb31d45` |
| P1-3B 连接轨迹视图（原生 SVG lane，≤3 focus，无跨号连线，无预测文案） | ✅ PASS | `fb31d45` |
| CHECKPOINT-1 commit 分解（docs→chore→feat(P0+P1)→feat(trend)） | ✅ PASS | 4 commit |
| RELEASE-1 数据新鲜度 | ✅ 26111 已开 / 26112 在售（merge `e63f552` 合入远端 52 个每日更新） | `e63f552` |
| RELEASE-1 push → 部署 → 线上 smoke | ⏸️ 阻塞（无 github.com 凭据；待用户提供） | — |

### 数据与推荐状态（merge 后）

| 项目 | 值 |
|---|---|
| history 最新已开奖 | 26111（2026-09-28） |
| 推荐目标期 | 26112（> 已开奖，今日在售） |
| is_primary | 恰好 1 个（C-纯随机娱乐型，D1 锁定值） |
| published_recommendations.json | 本地 absent；由部署后 CI `src.publisher --safe` 生成 |

---

## 遗留状态（Phase 10）

**Phase**: Phase 10 - 数据降级与恢复机制（历史状态，已被 Phase 17 取代）  
**Task**: Task #36-R.8 首页展示恢复与验收  
**Status**: ✅ Phase 10 Recovery R5.3 人工验收通过（R5.2 修复确认有效，生产页面正常，基线仍冻结于 production-stable-v1.0）

---

## 当前稳定版本

| 项目 | 值 |
|-----|-----|
| **Git Commit** | `36d9bfc` |
| **日期** | 2026-08-22 13:09 |
| **状态** | 🟢 生产可用 |
| **描述** | Phase 10 Recovery R3.2 首页生产稳定基线（含 index.html 错误提示修复 a1e7e35） |

---

## 生产稳定基线 (Phase 10 Recovery R4 冻结)

**确认时间**: 2026-08-22 21:15  
**当前稳定基线**: `production-stable-v1.0`  
**生产地址**: `https://500wan.mootlsv.com/`

### 稳定基线记录

| 项目 | 值 |
|------|-----|
| **Git Commit** | `36d9bfc`（含 `a1e7e35` 修复） |
| **Cloudflare Deployment** | `32574914238`（大乐透 AI 娱乐分析，success） |
| **URL** | https://500wan.mootlsv.com/ |
| **标签说明** | Phase 10 Recovery R3.2 homepage production stable baseline |

### 验证项目

- ✅ **首页加载**：index.html 200，第 52 行显示 `data/recommendations.json`（非 final_recommendation.json）
- ✅ **JS 加载**：`public/app.js` 200，application/javascript
- ✅ **JSON 加载**：`data/recommendations.json` / `data/dlt_history.json` 均 200
- ✅ **推荐数据显示**：4 策略 (A/B/C/D) 完整渲染
- ✅ **Console 无错误**：R3.2 部署后生产验证通过

### 基线资源确认

| 资源 | 状态 | HTTP | 说明 |
|-----|------|------|------|
| 首页 index.html | 🟢 | 200 | CDN 正常 |
| `public/app.js` | 🟢 | 200 | application/javascript |
| `data/recommendations.json` | 🟢 | 200 | application/json, 4 策略完整 |
| `data/dlt_history.json` | 🟢 | 200 | application/json, 历史数据完整 |

### 基线特征状态

| 功能 | 状态 | 说明 |
|-----|------|------|
| 首页推荐展示 | ✅ 正常 | 4 策略 (A/B/C/D) 完整展示 |
| 历史数据加载 | ✅ 正常 | 1000 期大乐透开奖历史 |
| 冷热号分析 | ✅ 正常 | 统计数据完整 |
| 走势图 | ✅ 正常 | 图表展示正常 |

### 禁止修改区域

- ❌ **算法层**: `src/` 目录推荐算法
- ❌ **数据生成层**: 推荐生成逻辑
- ❌ **产品逻辑**: 首页展示逻辑
- ❌ **UI 样式**: 现有页面样式
- ❌ **数据结构**: 现有 JSON 文件格式

**原则**: 只读维护，不新功能开发，保持生产稳定

### 回滚方案

- **回滚命令**: `git reset --hard production-stable-v1.0`
- **回滚标签**: `production-stable-v1.0`（指向 `36d9bfc`）
- **部署方式**: GitHub Actions 自动部署
- **验证地址**: `https://500wan.mootlsv.com/`

---

## 最近完成任务

---

## 最近完成任务

### Task36-R8: 首页恢复最终验收

**完成内容**:
- ✅ 回退 `public/app.js` 到稳定版本 (72e9e35^)
- ✅ 移除 `final_recommendation.json` 依赖
- ✅ 恢复 `recommendations.json` 数组格式加载
- ✅ 本地验证通过 (HTTP 8888)
- ✅ GitHub Actions 部署完成
- ✅ 线上验证通过 (`https://500wan.mootlsv.com/`)

### Phase 10 Recovery R2: 生产稳定基线确认

**完成内容**:
- ✅ Git 只读检查 (status, log, remote 验证)
- ✅ 生产资源 HTTP 验证 (HTML/JS/JSON 全部 200 OK)
- ✅ CDN 缓存问题定位 (max-age=14400)
- ✅ 触发 GitHub Actions 重新部署 (空提交 `1de051d`)
- ✅ 部署成功确认 (`大乐透 AI 娱乐分析` completed success)
- ✅ 修复 `index.html` 错误提示 (Commit `a1e7e35`)
- ✅ 生成验收报告 `Phase10-R2-生产稳定基线验收报告.md`
- ✅ 更新记忆文件 `.workbuddy/memory/2026-08-22.md`

**当前状态**: 等待用户清除浏览器缓存后重新验证

**验证结果**:
- ✅ 首页 200 + CDN 响应
- ✅ `recommendations.json` 4 策略完整加载
- ✅ `app.js` + 历史数据正常
- ✅ 无 JS 报错
- ✅ 兼容性确认通过

---

### Phase 10 Recovery R3.2: 部署触发与生产环境验证

**完成内容**:
- ✅ 诊断 workflow `32547242570` 失败根因（Git push 被拒绝导致 `wrangler pages deploy` 未执行）
- ✅ 同步本地 HEAD 至 `bf4b7cb`，创建空提交 `36d9bfc` 触发部署
- ✅ 手动触发 workflow_dispatch `32574914238`（success）
- ✅ `wrangler pages deploy` 成功执行（部署到 Cloudflare Pages）
- ✅ 生产域名 `https://500wan.mootlsv.com/` 第 52 行恢复为 `recommendations.json`
- ✅ 生成验收报告 `task10-recovery-r3.2-deployment.md`

**验证结果**:
- ✅ index.html 200 + 错误提示正确
- ✅ app.js / recommendations.json / dlt_history.json 全部 200
- ✅ 生产环境恢复正常

---

### Phase 10 Recovery R4: 生产稳定基线冻结

**完成内容**:
- ✅ Step 1 只读检查（AGENTS.md / TASK_STATUS.md / CHANGELOG.md + Git/Cloudflare/域名验证）
- ✅ Step 2 建立稳定标签 `production-stable-v1.0` → `36d9bfc`（强制更新，含 R3.2 修复）
- ✅ Step 3 完善 TASK_STATUS.md 稳定基线记录
- ✅ Step 4 更新 CHANGELOG.md（Phase 10 Recovery R3.2 段）
- ✅ Step 5 生成恢复报告 `reports/phase10-production-stable-v1.0.md`
- ✅ Step 6 建立以后修改规则（7 步流程 + 禁止项）
- ✅ Step 7 输出最终生产状态

**基线版本**: `production-stable-v1.0` = `36d9bfc`
**状态**: 🟢 已冻结，等待用户确认后才可进入下一阶段开发

### Phase 10 Recovery R5: 生产监控与自动验收基础建设

**状态**: ✅ 已完成（监控基础已建 + R5.2 修复 + R5.3 人工验收通过）

**完成内容**（本阶段仅建设监控/验证工具，禁止修改首页/算法/UI/数据结构）:
- ✅ Step 1 只读检查（AGENTS/TASK_STATUS/CHANGELOG + Git/Cloudflare/域名验证）
- ✅ Step 2 部署链路确认（GitHub→Actions→wrangler pages deploy→dlt-assistant→500wan.mootlsv.com）
- ✅ Step 3 新增生产检查脚本 `scripts/check-production.sh`（首页/资源/内容/JS/JSON 校验，PASS/FAIL 退出码）
- ✅ Step 4 版本标识方案设计 `docs/production-version-design.md`（推荐方案 B: version.json，待用户确认实施）
- ✅ Step 5 新增回滚说明 `docs/ROLLBACK.md`
- ✅ Step 6 更新工程记录（本段）
- ✅ Step 7 Git 提交（chore: add production monitoring foundation）
- ✅ Step 8 输出完成报告

**禁止修改区域（本阶段硬性约束）**:
- ❌ 首页业务逻辑 / 推荐算法 / 数据结构 / UI / 生产页面功能 / 一期一注

**下一步**: 等待用户确认版本标识实施方案（方案 B 推荐）后，再决定是否实施 version.json

---

### Phase 10 Recovery R5.2: 生产运行错误修复（Hotfix）

**状态**: ✅ 已完成

**完成内容**:
- ✅ Step 1 只读检查（确认基线 `production-stable-v1.0` → `36d9bfc`，修复前 master = `d1679f4`）
- ✅ Step 2 备份状态（git status / branch / commit 记录，确认未提交改动范围）
- ✅ Step 3 最小修复（仅 2 文件 +7/-2）：
  - `public/index.html`：在「本期智能推荐」区块补充 `<span id="rec-target">—</span>`（展示预测期号，保持原布局）
  - `public/app.js`：第 272 行增加 null 防护（`var recTargetEl = ...; if (recTargetEl) ...`）
  - `public/app.js`：渲染主流程外包 try/catch 安全网（任何 DOM 查询失败优雅降级，不白屏）
- ✅ Step 4 本地验证（`python -m http.server` + Node DOM 桩执行渲染逻辑，正常 / 缺元素两种场景均无 TypeError，推荐数据正常渲染）
- ✅ Step 5 Git 提交 `8d33a15`（fix: repair homepage recommendation render crash）
- ✅ Step 6 正式部署（`wrangler pages deploy` 实际执行成功 → 部署至 dlt-assistant master → 绑定 500wan.mootlsv.com）
- ✅ Step 7 生产验证（生产版 app.js + 生产数据 Node 执行无异常；全部资源 200；首页含 rec-target）
- ✅ Step 8 更新工程记录（本段 + CHANGELOG）

**修复前后**:
- 修复前：`app.js:272` 对 null 赋值 → `TypeError: Cannot set properties of null` → 渲染中断 → 首页无推荐数据
- 修复后：首页正常显示最新开奖（26094期）+ 推荐策略 + 预测期号 26095

**严禁项遵守**: 未重新设计首页 / 未改推荐算法 / 未改数据结构 / 未改 UI 布局 / 未新增功能（仅最小热修复）

**回滚方法**:
- `git revert 8d33a15`（保留基线 `36d9bfc` 完好）后重新部署
- 或 `git checkout 36d9bfc -- public/` 还原两文件后部署

---

### Phase 10 Recovery R5.3: 生产恢复人工验收

**状态**: ✅ 已完成（用户人工验收通过）

**完成内容**:
- ✅ Step 1 只读确认当前运行版本（本地 HEAD / 远程 master = `a1661b9`；最新修复 commit = `8d33a15`；标签 `production-stable-v1.0` 仍指向 `36d9bfc`；生产实际代码已含修复痕迹）
- ✅ Step 2 等待用户打开 `https://500wan.mootlsv.com/` 人工检查（不修改、不部署）
- ✅ Step 3 提供人工验收清单（首页 / 数据显示 / 五个模块 / 控制台）
- ✅ Step 4 等待用户确认

**用户验收结论（2026-08-22 22:01）**:
- ✅ 首页正常打开，无 `Cannot set properties of null`
- ✅ 无红色错误提示
- ✅ 最新开奖数据（26094 期）+ 推荐区域 + 预测期号（26095）+ A/B/C/D 策略均正常显示
- ✅ 五个模块（首页 / 数据分析 / 智能选号 / 趋势分析 / 我的方案）切换正常
- ✅ Console 无 TypeError / 无 JavaScript error / 无 404 资源错误
- ✅ 确认 R5.2 修复有效

**严禁项遵守**: 未开发 R6 / 未增加自动化 / 未优化代码 / 未改首页设计 / 未改推荐算法 / 未改数据结构（仅做只读确认与文档记录）

---

---

### Phase 16 Step 2: 娱乐约束优化实验层（实验层 · 非生产）

**状态**: ✅ 已完成（仅实验层，生产链路未改动）

**完成内容**:
- ✅ Step 1 只读检查：确认 `select_top_n`（`topn_selector.py:81`）按 `total_score` 重排为约束注入点；候选池来自 `generate_candidates`，结构画像写临时文件避免污染 canonical。
- ✅ Step 2 新增 `src/entertainment_constrained_runner.py`：walk-forward 回放，每期共享候选池，四种策略（baseline / coverage_boost / diversity_boost / miss_streak_breaker）+ random 锚点。
- ✅ Step 3 测试 + 实跑 + 生产隔离确认：
  - `tests/test_phase16_step2.py` 3 passed；完整套件 293 passed / 1 既有失败（与本次无关）。
  - 回放 200 期：三种变体 UX 均高于 baseline 且小奖频率未降（coverage_boost ΔUX+0.1485 / diversity_boost +0.0663 / breaker +0.0389，全部通过）。
  - 生产 4 文件 mtime 未变；`data/structure_profile.json` 未被污染。
  - 产物：`reports/entertainment_constrained.json` + `reports/Phase16-Step2-Report.md`。

**诚实结论**: 提升来自结构约束（更广覆盖 → 更多接近中奖），非预测能力；coverage_boost 小奖频率增益需全量+多种子复核后才考虑作为实验展示策略。

**下一步**: 待用户确认是否复核或接入 `experiment.html`（不替换生产推荐）。

---

### Phase 16 Step 3: 娱乐约束优化长期稳定性验证（实验层 · 非生产 · 已完成）

**目标**: 验证 coverage_boost 在 **多窗口（200/500/900 期，取最近 N 期 tail=True）× 多种子（1/42/123/999）** 下是否稳定「不降低小奖频率」且「提升多样性/覆盖率/UX」。

**完成内容**:
- ✅ 全量验证完成（12 组合）：`reports/phase16_step3_validation.json`。
- ✅ 稳定性结论：**coverage_boost 不稳定**（pass_rate=0.5<0.75，小奖频率不降率=0.5<0.917，平均 ΔUX=-0.0924）→ 不接入 `experiment.html`。差异大概率仅为随机噪声。
- ✅ 隔离收尾（用户追加）：发现并修复 `structure_profile.json` 污染。
  - 根因：`generate_structure_profile` 默认 `output_path=canonical`；`tests/test_structure_profile.py`（MIN_ISSUES=10）与多个实验模块缺 `output_path` 直接命中默认。Step2 仅在 runner 内改 temp，是「点」不是「面」。
  - 修复：默认改 `SCRATCH_PROFILE_PATH`（temp），仅 `main()` 显式写 canonical；恢复 canonical 为全量 1000 期（SHA256 `ef678954…`）。
  - SHA256 实证：3 期小实验前后 canonical 完全一致；完整 pytest 跑完仍一致。
  - Step3 12 组结果判定 **VALID**（验证用 temp scratch，未受污染影响）；已向 JSON 加 `validity` 标记。
- ✅ 测试：`test_scorer_v2`+`test_structure_profile` 48 passed；完整 `pytest tests/` **295 passed / 1 failed**（唯一失败为既有 `test_load_data` 硬编码期号，无关）。
- ✅ 生产 4 文件 mtime 全程未变。

**纪律**: 不修改 scorer/recommender/scheduler/publisher；实验层结构画像只写 Temp/。

---

### Phase 16 Step 4: 实验展示层（模型研究 + 娱乐价值实验 · 实验层 · 非生产 · 已完成）

**目标**: 把 Phase 15 + Phase 16 全部实验结论**诚实、可溯源、可降级**地接入 `experiment.html`，显式声明「无统计证据支持自动调权」。

**完成内容**:
- ✅ Step 1 只读检查：`experiment.html/js/css`、`reports/model_ranking.json`、`feature_gain_report.json`、`model_diagnostic_report.json`、`reward_stability_report.json`、`counterfactual_analysis.json`、`entertainment_evaluation.json`、`entertainment_constrained.json`、`phase16_step3_validation.json`、`public/data/model_ranking.json`、现有 API `functions/api/model/status.ts`、`TASK_STATUS.md`。
- ✅ Step 2 新增可复现生成器 `scripts/build_experiment_display_data.py`：从 `reports/*.json` 派生 7 个展示 JSON（裁剪 900 长度 `cumulative_profit_series`，Step3 加 `combos[]`）。
- ✅ Step 3/4 重写 `public/experiment.js` + `public/experiment.html`：新增非阻塞研究层（`safeFetch`/`makeTable`/`verdictTag` + 7 个 render 函数），9 区块按顺序重排；adaptive 覆盖不足（0.5201 vs 随机 0.9992）与 v1 最长空军 25 期两条诚实提示硬编码注入；`coverage_boost=不稳定` 红旗横幅；「为什么没有自动调权」收尾「无统计证据支持自动修改权重」。
- ✅ Step 5 测试：`tests/test_phase16_step4.py` 13 passed；`tests/_page_step4_dom.cjs` DOM 桩验证（全 JSON 正常 / 缺失单 JSON 降级 / random 基线 / 覆盖不足提示 / coverage_boost=不稳定 / 无「自动调权已启用」伪状态）。
- ✅ Step 6 完整 `pytest tests/` **308 passed / 1 failed**（唯一失败为历史既有 `test_phase14_step3.py::test_load_data` 硬编码期号，与本次无关）。
- ✅ Step 7 生产隔离（强制）：4 生产文件 mtime 与 baseline 完全一致；`data/structure_profile.json` SHA256 `ef678954…` 前后一致。
- ✅ Step 8 Git 提交（仅实验层，不 push）：`public/experiment.js`、`public/experiment.html`、`scripts/build_experiment_display_data.py`、`tests/_page_step4_dom.cjs`、`tests/test_phase16_step4.py`、`public/data/*.json`（7 个）、`reports/Phase16-Step4-Report.md`、本段。
- ✅ Step 9 报告 `reports/Phase16-Step4-Report.md`（9 节）+ 本段 + 记忆更新。

**诚实结论**: 模型无统计区分度（chi2 全不可区分随机、max cosine 0.969）；奖励稳定性全 ROI 为负；反事实仅 2 变体 exploratory 显著；coverage_boost 多窗口多种子不稳定（pass_rate=0.5）→ 不接入为结论策略。全站无任何「提升中奖率」文案。

**纪律**: 未改 scorer/recommender/scheduler/publisher；未改 `data/recommendations.json`；未改 API；未把实验结果包装成预测/收益证据。

---

### Phase 16 Step 5: 实验数据自动更新流水线（实验层 · 非生产 · 已完成）

**目标**: 在「绝不修改生产逻辑 / 绝不修改生产推荐 / 生产冻结」前提下，让实验系统随每日开奖**自动运行 + 自动更新 + 增量计算 + 失败隔离 + 结果展示**。

**完成内容**:
- ✅ Step 1 只读检查（18 文件）：生产入口清晰隔离；实验层 0% 自动化；`experiments.sqlite` 已幂等（可复用，不改 `experiment_store`）；`build_experiment_display_data.py` 缺失容忍改造；`dlt-analysis.yml` 提交范围已覆盖实验数据（注入步骤 + 守卫，不冲突既有流程）。
- ✅ Step 2 三层自动化设计：daily（开奖后增量追加）/ weekly（walk-forward 重回放，数十分钟）/ manual（仅 `RECOMMENDATION_FOR_REVIEW.json`）。
- ✅ Step 3 新增 `src/experiment_scheduler.py`：`--daily/--weekly/--manual`；`last_processed_issue` 增量位点；每任务 `try/except` 失败隔离；运行记录 `data/experiment_runs.sqlite`（与实验数据分离）。
- ✅ Step 4 增量机制：`last_processed_issue` + `experiment_store` 幂等（`INSERT OR IGNORE` + 评估跳过已评估行）；覆盖 NO_NEW_DATA / issue 缺失 / 重复 / 倒退（不向后推进标记，已修复 meta 更新条件）/ 数据损坏 / recommendations 缺失 / SQLite 锁 / 模型缺失 / random 缺失 —— 均不影响生产。
- ✅ Step 5 `scripts/build_experiment_display_data.py` 容错改造：源报告缺失 → 写 `status=unavailable`；单文件异常隔离。
- ✅ Step 6 CI 注入 `dlt-analysis.yml`：日实验步骤 + 生产冻结 SHA 守卫（前/后快照 diff，不一致即 `exit 1` 阻断提交）；新增周日 `0 4 * * 0` cron + `workflow_dispatch` 输入 + `weekly-experiment` 作业（超时 90 分钟）。关键修正：`run_pipeline` 的 `generate_structure_profile` 默认落临时 scratch（非 canonical），故守卫对 `structure_profile.json` 不误触发。
- ✅ Step 7 失败隔离状态机：SUCCESS / PARTIAL_SUCCESS / NO_NEW_DATA / FAILED（BLOCKED_PRODUCTION_CHANGE 由 CI 守卫判定）。退出码：PARTIAL 仍 0，仅 FAILED 为 1，避免单实验失败阻断生产提交。
- ✅ Step 8 测试 `tests/test_phase16_step5.py` **14 passed**（增量 / 幂等 / 失败隔离 / 守卫 / 周任务 / 手动审阅-only 等）。
- ✅ Step 9 性能：daily 分钟级（不重放历史）；weekly ~65 分钟（独立作业 90 分钟超时）。
- ✅ Step 10 生产隔离复核：4 生产文件 mtime 与 Step 4 基线完全一致；`data/structure_profile.json` SHA256 `ef678954…` 一致；`data/recommendations.json` 仍 ABSENT。
- ✅ Step 11 完整 `pytest tests/` **322 passed / 1 failed**：唯一失败为历史既有 `test_phase14_step3.py::test_load_data`（硬编码期号，与本次无关），**无新增回归**。
- ✅ Step 12 最终验证通过。
- ✅ Step 13 报告 `reports/Phase16-Step5-Report.md`（12 节）。
- ✅ Step 14 Git 提交（仅实验层文件，不触碰既有未提交生产修改、不 push）。

**纪律**: 未改 scorer/recommender/scheduler/publisher；未改 `data/recommendations.json` 生成规则；未写 `config/adaptive_weights.yaml`；未把实验结果包装成预测/收益证据；全部为增量/加法，未删除既有函数。

---

### Phase 16 Step 6: 实验运行状态监控 + 数据质量护栏（实验层 · 非生产 · 已完成）

**目标**: 在零改生产/零改既有实验算法前提下，补齐两类可观测性缺口——「实验是否真的自动运行了」「实验使用的数据是否可靠」。

**完成内容**:
- ✅ Step 1 只读检查：生产冻结基线门通过（`structure_profile.json` SHA `ef678954…` 逐字节一致）；`experiment_runs.sqlite` 当时 ABSENT（运行监控数据从未产生）。
- ✅ Step 2 目标：L 运行状态监控 + M 数据质量监控（均属允许范围，ADD-ONLY）。
- ✅ Step 3 设计：monitor 只读 `experiment_runs.sqlite`、data_quality 只读 `data/dlt_history.json`；仅写 `reports/experiment_*.json` + `public/data/experiment_*.json`；不 import/调用任何生产模块。
- ✅ Step 4 实现：
  - 新增 `src/experiment_monitor.py`：聚合 run_log+meta → `reports/experiment_run_status.json`；处理库不存在/空/损坏(DatabaseError)/意外 → `unavailable/error` 结构化降级，绝不崩溃。
  - 新增 `src/experiment_data_quality.py`：9 项检查 → `reports/experiment_data_quality.json`；`ok/degraded/error`；年界缺口如实标注「需人工确认」，不臆断缺失。
  - `scripts/build_experiment_display_data.py` ADD-ONLY 新增两步（run_status / data_quality），沿用 existing `unavailable` 容错。
  - `experiment.html` 新增 `#sec-health`；`experiment.js` 新增 `renderHealth()` + `loadHealth()`（非阻断，失败仅本区块 unavailable）。
  - `dlt-analysis.yml` 在 analyze / weekly-experiment 两作业新增「data_quality 前置(非阻断) → 实验任务 → monitor 后置(非阻断) → build 刷新(非阻断)」，生产冻结 SHA 守卫保持最高优先级、未削弱。
- ✅ Step 5 自动化：Daily/Weekly 链路注入完成；monitor/data_quality/build 均 `|| echo` 非阻断。
- ✅ Step 6 生产保护：monitor/main、data_quality/main 经测试验证不修改 7 个生产冻结文件（含 `dlt_history.json` 本身只读）。
- ✅ Step 7 测试 `tests/test_phase16_step6.py` **15 passed**（monitor 6 + data_quality 7 + 生产隔离 2）。
- ✅ Step 8 生产隔离复核：`PRODUCTION_ISOLATION = PASS`——7 个生产文件 mtime/SHA 与 STEP 1 baseline 逐字节一致；`structure_profile.json` 全量 SHA 匹配；`experiment_scheduler.py`/`experiment_store.py` 对 HEAD 无 diff。
- ✅ Step 9 报告 `reports/Phase16-Step6-Report.md`（13 节，含 FACT/EXPERIMENT/INTERPRETATION/LIMITATION）。
- ✅ Step 10 Git 提交（仅实验层文件，不触碰既有未提交生产修改、不 push）。

**测试结论**: 完整 pytest **337 passed / 1 failed**；唯一失败为历史既有 `test_phase14_step3.py::test_load_data`（硬编码期号 19132 vs 当前 19134），**PRE_EXISTING_FAILURE，无 NEW_REGRESSION**。

**已知问题**: `experiment_runs.sqlite` 仍 ABSENT（调度器尚未实际跑过）→ monitor 返回 unavailable（正常初始态）；真实 `dlt_history.json` 1000 期触发 degraded（年界大跳 19150→20001 等，已附注需人工确认，非采集故障）。

**纪律**: 未改 scorer/recommender/scheduler/publisher；未改 `adaptive_weights.yaml`；未改 `structure_profile.json`；未改 `experiment_store` 算法/结构；未改 `experiment_scheduler` daily/weekly/manual 行为；未把监控/质量结论接入生产推荐。

---

### Phase 16 Step 7: 实验调度器 CI 失败隔离加固 (P1 · 实验层 · 非生产 · 已完成)

**目标**: 修复 STEP 1 只读检查发现的 P1 缺口——`experiment_scheduler --daily/--weekly` 两 CI 步骤缺 `|| echo` 失败隔离；CI 默认 `set -e`，调度器一旦非零退出会中止后续生产 commit/deploy，违反"实验失败不阻断生产"原则。

**完成内容**:
- ✅ Step 1 只读检查：确认 P1（analyze 作业 203 行 / weekly-experiment 作业 311 行缺 `|| echo`）；同 job 内 data_quality/monitor/build 步骤均有隔离。
- ✅ 实施（ADD-ONLY）：两步骤末尾追加 `|| echo "experiment scheduler 失败（已隔离，不阻断生产）"`，与既有 data_quality/monitor/build 隔离策略一致。
- ✅ 本地验证：`yaml.safe_load` 语法通过；`data/structure_profile.json` SHA256 `ef678954…` 逐字节未变；`git show --stat` 确认仅 `.github/workflows/dlt-analysis.yml`（+4/-2）。
- ✅ Git 提交（仅 yml，不 push）：`7b3876f`（fix: Phase16 P1 实验调度器步骤加失败隔离）。
- ✅ 生产隔离：零改实验/生产逻辑；调度器 `--daily/--weekly/manual` 行为未变。

**已知缺口（P2，可选，本轮未做）**: 开奖日/周日多 cron 并发竞争 SQLite 与 git push；未来可加 `concurrency:` 组缓解，本轮未实施（避免影响既有 job 并发行为，且需用户确认）。

**部署状态**: 本地已提交，待推送后由 GitHub Actions 自动生效（当前工作区有 pre-existing 未提交改动 + 本地落后远程 `aff2d9c`，未擅自 push 以免带入脏数据 / 覆盖 CI 每日提交）。

**纪律**: 未改 scorer/recommender/scheduler/publisher；未改 `experiment_scheduler` 行为；未改 `structure_profile.json`；仅改 CI 配置文件。

---

## 当前未完成任务

### Phase 9-D: 统一推荐输出层设计

**任务**: 设计 `final_recommendation` 统一输出层

**状态**: 🟡 进行中 (暂停开发，保持现状)

**下一步**:
- 等待用户明确 v2.0 开发指令
- 不主动推进新阶段
- 保持现有稳定架构运行

---

## 注意事项

### 当前已知问题

1. **数据格式兼容**
   - 现状：`recommendations.json` 使用数组格式
   - 影响：首页展示正常
   - 风险：低

2. **CDN 缓存**
   - 缓存策略：`max-age=14400` (4 小时)
   - 影响：修改后需等待或清除缓存
   - 风险：中

### 禁止修改区域

- ❌ **算法层**: `src/` 目录推荐算法
- ❌ **数据生成层**: 推荐生成逻辑
- ❌ **产品逻辑**: 首页展示逻辑
- ❌ **UI 样式**: 现有页面样式

**原则**: 只读维护，不新功能开发

### 部署信息

| 项目 | 值 |
|-----|-----|
| **生产地址** | https://500wan.mootlsv.com/ |
| **CDN** | Cloudflare Pages |
| **GitHub** | https://github.com/zzz7491/dlt-assistant |
| **分支** | master |
| **最近部署** | R5.2 热修复（`wrangler pages deploy` → dlt-assistant master → 绑定 500wan.mootlsv.com；生产代码 = `8d33a15`） |

---

## 维护建议

1. **每日检查**: CDN 状态 + 数据加载
2. **每周备份**: 关键配置文件
3. **月度报告**: 运行状态总结
4. **异常处理**: 立即停止 → 诊断 → 修复

---

**最后更新**: 2026-08-22 22:01  
**维护人**: AI Assistant
