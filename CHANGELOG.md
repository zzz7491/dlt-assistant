## 2027-01-03 — 修复大乐透自动发布中断

- 后区观察号码对在写入复盘报告前转成列表，修复 JSON 写回校验失败。
- 27001 期作为已确认漏发记录，无命中结算；从 27002 恢复自动推荐，其他缺失或损坏快照仍拦截。
- 补充写回及漏发恢复测试，生产修复提交触发大乐透工作流。

## 2026-12-29 · Phase 17 Task #02 大乐透开奖走势图

首页最新开奖下方和趋势页增加青橙点阵图，支持 30、50、100、300 期、固定表头和期号、后区跳转、放大。只读原有开奖文件，不改选号。390 和 1366 宽度本地浏览器验证通过。回滚可撤销本次提交。

## 2026-12-29 — Phase 17 Task #01 生产验收通过

[PR #67](https://github.com/zzz7491/dlt-assistant/pull/67) 已于 12 月 28 日合入。[正式任务 52291306929](https://github.com/zzz7491/dlt-assistant/actions/runs/52291306929) 部署到 Cloudflare Pages 成功。两个域名首页、脚本、推荐、复盘、快照均 HTTP 200，33 条快照逐条校验通过。第 26149 期锁定值未变。实站展开可见分区加权说明，浏览器记录的报错来自扩展。

第 26150 期决策读取第 26149 期核算结果（前区 0、后区 1），A 至 E 中前区 E 占 23.26%，后区 D 占 29.17%。决策与正式单注一致，网页 AI 解读、复盘均完成。实验继续观察，未验证预测增益。详见 [本期决策](reports/dlt_reviews/26150.json)。回滚代码可撤销 1ca4b11，保留已发布快照。

## 2026-12-28 — Phase 17 Task #01 大乐透先复盘再推荐（分支验证记录）

选号前核验锁定主推、计算差值与结构偏差。新增只读数据回放和实验区策略切换，未改变正式策略优先级。详见 [范围、测试与回滚](docs/dlt-structure-v2.md)。部署结果见 12 月 29 日验收记录。

## 2026-12-25 — 每日运行状态归档

每日任务在状态汇总后用 actions/upload-artifact@v7 按运行 ID 保存 last-run-status.json 14 天。前序失败仍尝试上传，文件缺失时告警。

## 2026-12-11 — 主通道钩子预算 900→1200 秒（20 分钟，所有者 08:39 拍板）

- 现象：900 秒轮生产 run 48677934393 四彩种分段链全跑完，但实测单彩种约 3.5 分钟、钩子实际用约 13.5/15 分钟，余量只有约 90 秒（一成）；慢轮次或重试多时排最后的排列五仍可能偶发降级（fail-open、日志可见、下轮补齐）。
- 修复（只动这一个预算常量及注释/测试/记账）：scripts/run_lottery_hooks.py MAIN_HOOKS_TOTAL_BUDGET_SECS 900→1200，算账注释按实测更新；各钩子、review_cycle、update_dlt_d1、ai_cycle 注释口径同步 1200 秒。晚间兜底 HOOKS_TOTAL_BUDGET_SECS=120 不动；分段链单链 360 秒、共享封顶、fail-open、耗尽日志可见，机制全不变。算法、模型、Secret、发布时点均未碰。
- 算账：1200 秒对实测约 13.5 分钟留约 6.5 分钟余量（冷加载约 25 秒一轮只冷一次＋重试/慢轮次）；整轮最坏非钩子步约 7–12 分钟＋钩子满额 20 分钟 ≈ 32 分钟，距大乐透 job 60 分钟硬顶安全；外部服务挂死时整段仍硬封顶 1200 秒。
- 验证：tests/test_hooks_budget_20261211.py 同步更新（两档值、实测四彩种＋至少 3 分钟余量、硬顶余量、晚间不随涨、主入口用主档、共享封顶两态）并回归相关套件。ai_cycle.py 注释同步属 dlt-analysis 推送触发路径，生产轮结果补记 TASK_STATUS。回滚：revert 本提交即回 900 秒。

## 2026-12-11 — 四彩种钩子预算分档（主通道 120→900 秒，晚间兜底保持 120 秒）

- 现象：模型引用修复上线后生产 run 48673473997 实证排产病——主通道四彩种钩子 120 秒共享预算只装得下双色球第一条走势分段链，后续生成与福彩3D/排列三/排列五分段全是 budget exhausted before segment 1/5（日志/diag 可见，不再静默，但内容仍缺）。
- 修复（所有者批准约 15 分钟，只动预算参数）：scripts/run_lottery_hooks.py 新增 MAIN_HOOKS_TOTAL_BUDGET_SECS=900，scripts/update_dlt_d1.py 主通道改用主档下发 DLT_LOTTERY_HOOKS_DEADLINE；晚间兜底入口保持 HOOKS_TOTAL_BUDGET_SECS=120 只保开奖入库（足彩 job 硬顶 20 分钟、钩子 step 超时 4 分钟）。各钩子与 review_cycle 文档口径同步分档。分段链单链 360 秒、共享封顶、fail-open 跳过下轮补齐、耗尽日志可见，机制全不变。
- 算账：单彩种实测 C 约 17 秒＋分段链五段（13.5–17.5 秒/段）＋汇总约 105 秒＋合成/复盘约 30 秒＋D1/抓取约 20–40 秒 ≈ 180 秒，四彩种约 720 秒＋一次冷加载约 25 秒＋重试余量 → 900 秒。整轮最坏：非钩子步实测约 7–12 分钟（2026-12-11 晨整轮 9 分钟含 120 秒钩子，近轮最长 14 分钟）＋钩子满额 15 分钟 ≈ 27 分钟，距大乐透 job 60 分钟硬顶余量充足；外部服务挂死时整段仍硬封顶 900 秒。
- 验证：新增 tests/test_hooks_budget_20261211.py 7 项钉死两档值、装得下实测账、硬顶余量、晚间不随涨、主入口用主档、共享封顶两态；相关四套 25 项全过。生产验收待 2026-12-11 10:00 定时轮（推送触发路径不含钩子文件、连接器无手动触发工具），结果补记 TASK_STATUS。回滚：revert 本提交即回 120 秒。

## 2026-12-11 — 模型引用四处支路退化修复（分段研判/本地链/反思/复式，降级日志可见）

- 现象：2026-12-06 千问 4.0 换代删除 gemma3:27b 与 qwen3.6:35b-a3b 后，模型兜底只补了主路（football_cycle fa458f6、ai_cycle 分析/复盘 12-09、ai_pick 云端链 12-07），四条支路每轮 404 静默退化，Mac Ollama 日志成批 404 审计时才抓获：①走势分段研判（src/common/ai_pick.py）默认写死已删的 gemma3:27b、所有工作流未传 DLT_AI_DIGEST_MODEL、单元素无兜底，300 期分段从未生效、恒降级最近 60 期原文；②ai_pick 本地通道 _env_chain(local=True) 只有一个已删旧名（DLT_PICK_MODEL 密钥），C-AI 与各彩种复盘改进（review_cycle 走本链）无可顺延；③大乐透复盘反思（scripts/ai_cycle.py request_reflection）直用旧名无 404 切路由，fail-open 静默缺反思；④复式生成（scripts/build_compound.py）直用旧名，错误被工作流「保留已冻结方案」回显吞掉，AI 选复式一直没跑成。
- 修复（最小作用域，不动算法/推荐逻辑/发布流程与时点）：四处统一「配置名在前、当前生产模型 qwen4:35b-a3b-local 追加兜底、404 立即顺延（同名不重试）」；分段默认直接用生产模型（DLT_AI_DIGEST_MODEL 覆盖保留）；反思改走主路 _post_chat 垫片（本地原生 think=False＋严格 schema）；复式本地关思考、超时 35→180 秒（旧值连冷加载都不够）。静默降级机制修复：_chat_text 此前异常全吞，现四处兜底顺延/空正文/全部失败一律打可见日志，工作流日志一眼可辨走了兜底还是缺段。
- 预算实测校准（2026-12-11 Mac 本机）：千问 4.0 热态单段（约 4,900 token 走势提示词）约 26 秒，五段＋汇总＋冷加载约 180 秒，旧单次调用 60 秒总预算必然第二段后耗尽缺段——分段链改独立 360 秒预算，身处四彩种钩子共享截止时仍被共享剩余封顶（不拖足彩/钩子整轮；钩子内四彩种走势仍可能因 120 秒共享预算缺段，属排产问题另行拍板）。分段 max_tokens 500→1600（实测正文约 210 token、finish=stop），复盘改进 800→1600。请求级短保活：Ollama 全局 KEEP_ALIVE=0 冷备定版不动，实测兼容层与原生层均认请求级 keep_alive=120（冷 24.7 秒、热 4.3 秒、末请求后 120 秒自动卸载），一轮连续调用只冷加载一次。
- 验证：新增 tests/test_model_fallback_20261211.py 9 项逐处钉死（分段默认/覆盖、404 只敲一次即顺延＋保活载荷、本地链、预算与共享封顶、反思/复式 404 切路由与可见日志）；全量 473 项失败集合与改动前基线 464 项逐项相同（51 项既有环境性失败），零新增回归。真实链本机验收（旧名首选、真实 300 期数据、Mac 千问）：C 旧名 404 顺延兜底 16.9 秒出号；E 分段 5/5 全 ok、无缺段 diag、汇总出号共 104.5 秒。生产工作流验收结果补记 TASK_STATUS。
- 遗留：DLT_AI_MODEL / DLT_PICK_MODEL 两个密钥改成 qwen4:35b-a3b-local 仍需所有者本人二次确认；不改靠兜底可跑，每轮残留少量首试旧名 404（每处一次）。回滚：revert 本提交即恢复（均为模型引用/兜底/日志/预算，不改数据口径与冻结推荐）。

## 2026-12-07 — 足彩 cancelled 先行缓解（ai_pick 硬超时＋模型名兜底对齐，不动工作流）

- 现象：2026-12-06 大修复后足彩慢轮次仍撞 job 的 timeout-minutes: 12 硬顶被 cancelled（12-06 16:52 run 47630162991、12-07 06:01 run 47707517403，两轮均死在第 8 步「写入 D1」途中、总时长恰 12m15s）；诊断见仓库外档案 football-cancel-diagnosis-20261207.md。治本仍是所有者推送 c05c6a2（超时 12→20＋推送竞态重试），本轮只做不动工作流文件的先行缓解：只降撞顶概率、不清零。
- 缓解一（硬超时＋可降级，src/common/ai_pick.py）：公共入口 pick/pick_trend/synthesize 进入时设 60 秒总预算（CALL_BUDGET_SECS，嵌套调用共用最外层截止）；_call/_chat_text 每次 HTTP 请求超时被剩余预算封顶、单请求不再超过 60 秒（旧本地通道为 100 秒）；预算耗尽即返回 None 跳过 AI 出号，调用方走 A/B 静态路径完成本轮写入。走势分段链预算耗尽时剩余段按既有 P5 缺段降级处理。复盘通道 src/common/review_cycle.py 的 request_improvement 同步对齐：三次反馈重试共用 60 秒总预算、单请求超时封顶，耗尽抛 RuntimeError 由调用方 fail-open。
- 缓解二（模型名兜底对齐）：核查确认 fa458f6 的本地路由兜底此前只覆盖 scripts/football_cycle.py，ai_pick 的 _env_chain 未覆盖——DLT_AI_MODEL 旧名在网关保名映射缺席时会被 404、ai_pick 各策略静默全灭。已补齐：_env_chain 在本地路由（非 OpenRouter）且已配置模型名时，把当前生产模型 qwen4:35b-a3b-local 追加为兜底 attempt（首选成功时不触发）；request_improvement 通道侧失败时下一次尝试顺延到兜底名。治本仍是更新 DLT_AI_MODEL 密钥本身（待所有者处理）。
- 验证：足彩四件套测试（test_football_module/test_football_ai_route/test_ai_pick_trend_degrade/test_review_cycle，共 49 项）全过；全量 504 项失败集合与改动前基线逐项相同（49 项既有环境性失败），零新增回归。针对性自验：挂死端点下 pick() 在预算内降级返回 None、逐请求超时被剩余预算封顶（实测序列 2s/1s @预算 3s）；request_improvement 预算耗尽按时抛 call_budget_exhausted 走 fail-open。
- 待生产观察：推送后下一轮足彩运行的 conclusion、总时长与步 8 时长，结果补记于诊断文件「缓解执行」节，不提前宣称见效。
- 回滚：revert 本提交即恢复（均为超时封顶与兜底追加，不改出号口径与数据结构）。

## 2026-12-06 — 足彩断档五周治本（白名单对齐＋期号解搁浅＋本地模型兜底）

- 现象：足彩自 2026-10-24 后无一次全绿运行，正式站自约 10-30 起一直展示已开奖的 26143 期，26152–26178 共 27 期未发布，当前 26179 亦未发；AI 解读自 26150 期起缺失。此故障不在任何看守清单内、discovery 与 AI 双双静默降级，由新设产出核对岗 2026-12-06 首检抓获，诊断报告见仓库外档案（emergency-plans/dlt-football-failure-20261206.md）。
- 根因一（AI 白名单漂移）：scripts/football_cycle.py 的 _base_allowed 漏了自家认证中继 https://ai.mootlsv.com:9443/v1（大乐透副本 ai_cycle.py 2026-11-01 已加，足彩副本从未同步），共用密钥 DLT_AI_BASE_URL 已切中继，足彩每轮配置校验即被拒（base-mismatch），ai 永远 pending，生产验收步必挂。修复：补入中继地址与大乐透副本对齐（提交 25d6451）。
- 根因二（期号锚点搁浅）：data/football/current_issue.json 被 CI 逻辑恢复为签出字节、在 git 里永锚 26143；src/football/discovery.py 只接受 [current−3, current+8] 窗口候选，真实期号过 26151 后窗口内再无未停售期，每轮 DiscoveryError 静默回退 26143。修复（案 B）：页签候选取消上界（下界 current−3 保留），候选仍须过「自身页面停售时间在未来」＋下游 validate_issue 双校验、取停售最早一期；探测集小窗口不动（提交 6f421f5）。配套一次性把锚点文件推进到 26179（提交 76e4a11），顺修归档 26140 条目年份脏数据（_with_year 误推 2027 → 2026）。
- 根因三（密钥模型名过期）：白名单修复后请求到达网关，但密钥 DLT_AI_MODEL 仍是已退役的旧模型名，网关回 HTTP 404 model not found（Qwen4 换代后旧名下线、网关保名映射未覆盖）。治本须更新仓库密钥（待所有者处理）；先行自愈：football_cycle 本地路由在配置名失败后自动以当前生产模型 qwen4:35b-a3b-local 重试一次（提交 fa458f6），并把该兜底尝试的令牌预算提至 8000——2400 时推理模型耗尽预算、未吐 JSON 即失败（提交 c8f658a）。
- 验证：足彩模块 40 项测试全过；全量 504 项测试失败集合与改动前基线逐项相同（49 项既有环境性失败），零新增回归；本地以锚点 26143 复跑 discovery 直接 switched 到 26179。生产运行 47587889651（c8f658a）全绿——自 2026-10-24 以来首次 success；正式站 /api/football-current 已为 26179 期、ai.status=completed、14 场齐全，生产验收脚本同口径复核通过，大乐透数据隔离断言通过。
- 未落地（遗留）：.github/workflows/football-analysis.yml 的超时 12→20 分钟＋提交步推送竞态重试（push 失败 pull --rebase 重试）已备好（本地提交 c05c6a2），但 GitHub App 无 workflows 权限、API 推送被 403 拒绝，须所有者以本人凭据推送该文件或给 App 增授 workflows 权限。今晚三轮运行耗时均在 12 分钟内但余量薄，超时问题仍在。
- 回补（所有者 2026-12-06 定版）：26152–26178 只补开奖信息、不补 AI 分析与推荐。提取脚本已备（workspace/dlt-line/backfill_draws.py），但本机出口被澳客 WAF 限流（HTTP 405，密集抓取后触发），待限流解除或换国内出口再跑；数据将落 data/football/draw_backfill.json 并同步 public 副本，归档结算链不掺入（防伪造命中统计）。
- 回滚：revert 上述各提交即恢复；锚点文件回退 26143 亦可（discovery 已可从任意锚点自愈）。

## 2026-11-28 — 大乐透复盘 review 补 canonical 证据补挂（修复连三晚 invalid_response）

- 现象：26135 期复盘连续三晚（11-25/26/27）statuses.review=invalid_response，diag 同因 unverified_numeric_next_focus_9；分析与出号不受影响。
- 根因：review 的 next_focus 复述事前分析「遗漏9期」，数字 9 只存在于证据 prior_analysis，模型未引用它；合并校验前的 canonical 证据补挂只对 analysis 生效，review 无兜底，4 轮反馈重试同因耗尽。
- 修复：scripts/ai_cycle.py 的 request_analysis() 在 analysis 补挂分支后按同一机制加 review 分支——review 的 next_focus 自动补挂 prior_analysis 与 draw 两条证据。不改校验规则、不改提示词、不动其他章节补挂。
- 验证：全量 462 项测试失败集合与改动前基线逐项相同（51 项均为既有环境性失败），零新增回归；以站点公开数据重建 26135 复盘上下文（snapshot_hash 校验通过）做针对性复现——同一构造响应改动前四轮均抛 unverified_numeric_next_focus_9 以 invalid_response 收尾，改动后 completed；再经 ai.mootlsv.com 中继以生产模型 qwen3.6:35b-a3b 真实生成 26135 复盘一次通过（该轮模型仍未自引 prior_analysis、正文含「遗漏9期」，靠补挂过校验）。
- 回滚：revert 本提交即恢复。

## 2026-11-17 — AI 链修复第一阶段：复盘闭环 P1–P5（审计提案 ai-selfimprove-audit-2026-11-17）

- 背景：审计实锤——大乐透复盘闭环静默断裂（复盘失败→下期分析被 awaiting_review 硬挡→improvement 被 fail-open 丢弃且无告警）、四数字彩根本没有复盘闭环、E-走势AI 分段链任一段失败整策略跳过（生产样本仅 1 期）、失败 reason 只 print 到 Actions 日志不可回溯。mo 2026-11-17 批准按 P1–P11 顺序开修（先闭环、再走势输入、后度量），本阶段为 P1–P5。
- P1 失败可观测化（55cf32e）：ai_cycle 校验/调用失败 reason 经 note_diag 分类（unverified_numeric/forbidden/length/promise/http/json_parse 等）计数落盘 public/data/ai_cycle_diag.json，并写入 ai_cycle.json 的 diag 字段（counts/last_failure/run_failures）。
- P2 解 awaiting_review 阻塞（d9ac7b2）：复盘失败时分析降级使用归档最近 completed 复盘继续生成，ai_cycle.json 显式标记 degraded=review_stale；归档也没有时以「无上期复盘」如实生成，不编造。
- P3 失败不清空产物（521337b）：失败轮次 ai_cycle.json 回填归档最新 completed 分析/复盘（statuses 仍如实记本轮失败码）；guidance 读取加 ai_cycle_archive 兜底，改进要求不再静默丢失。
- P5 E 分段链降级续跑（0bad570）：走势分段单段失败先整段重试一次，仍失败则缺段标注降级出号；全段失败降级最近段原文直研判；失败/降级计数落盘 data/ai_pick_diag.json。
- P4 四彩种复盘闭环（030fbd3）：新增 src/common/review_cycle.py——双色球/福彩3D/排列三/排列五与大乐透同口径：程序核算错因（不经模型、杜绝编造）+ 模型写一条 improvement 与对上期改进的 verdict（数字必须来自核算证据、禁承诺表述；失败 fail-open、只存错因下轮补试）；各彩种 generate_synth_ai 经 latest_improvement 喂回 guidance，合成 prompt 原文存证于 data/{game}_ai_reviews.json 的 synth_evidence；update_*_d1 在出号前补齐最近 3 期复盘并写 D1 {game}_reviews 表。
- 验证：新增 tests/test_review_cycle.py、test_ai_pick_trend_degrade.py 等阶段测试全过；全量 462 项测试失败集合与基线 cbf2cd2 逐项相同（51 项均为既有环境性失败：本机缺 bs4、脚本写死 /opt/homebrew/bin/git 等），零新增回归。scratch 副本以生产数据实跑：ai_cycle 无 key 轮次呈现 degraded=review_stale + 回填复盘 26130/分析 26131 + diag 落盘；四彩种以真实历史跑通 fail-open 落盘、improvement/verdict 链、F 合成 prompt 存证；E 分段单段失败降级出号且 ai_pick_diag 计数 +1。
- 待生产验收（不提前宣称通过）：P4 双色球闭环于 2026-11-17（周二）晚生产轮次首次真实运行（improvement 由生产模型生成）；大乐透 P1–P3/P5 于 2026-11-18（周三）轮次验收。
- 回滚：revert 本阶段各提交即恢复（均为加法/降级逻辑，不改既有数据口径与模型绑定 qwen3.6:35b-a3b）。

## 2026-11-01 — 26125 主页 AI 分析失效治本（冻结优先 + 导出保展开 + 完整性标红）

- 现象：主页 AI 综合分析「暂未更新」、本期唯一推荐被契约校验拦下、组合推荐未更新（用户截图实证）；复盘正常。
- 根因链：26125 快照于 10-31 冻结（primary=A）；11-01 F 迟到进 D1 候选集，publisher 按「F 在场即唯一 primary」重算 → 与冻结快照冲突 fail-closed；但工作流前置的 D1 导出步已把展开版 recommendations.json 覆盖成 plain 版（无 is_primary），前端与 ai_cycle（要求恰好 1 个 primary）全部失效，工作流仍全绿无人知。
- 修复：① src/publisher.py 冻结优先——已有快照的期 primary 以快照为准（冻结字段回填、快照 unchanged），迟到候选只作普通候选，新策略 primary 地位自下一期起生效；锁定策略缺席/号码与快照不一致的真冲突仍 fail-closed。② scripts/export_recommendations_json.py 导出合并——同号码记录的展开字段（is_primary/final_score 等）并回 plain 导出，导出步再不能抹掉权威标记。③ 新增 scripts/check_publication_integrity.py + 工作流末步校验——primary≠1 / 快照缺失 / ai_cycle 契约类失败（invalid_context 等）→ 运行标红报警（置于提交+部署之后，不阻断数据落地）。
- 验证：新增 tests/test_freeze_priority.py 6 项全过（迟到 F 保冻结 primary / 真冲突仍 fail-closed / 导出合并与换号不并 / 完整性校验正反例）；全量 332 项测试通过；以 26125 生产数据本地回归：publisher 输出 snapshot unchanged、展开版恢复恰好 1 个 primary（A）、ai_cycle analysis_context 构建成功、复式对 A 指纹不变。26125 本期正式单注仍为冻结的 A，F 自 26126 期起按规则生效。
- 回滚：revert 本提交即恢复（均为加法/保护性逻辑，不改快照与历史数据）。

## 2026-10-24 — ai_cycle 分析本地通道根治（原生接口 + 分段生成）+ Tailscale 白名单

- 根因（2026-10-24 逐层实锤）：① 单次非流式大请求被 Cloudflare 隧道空闲超时掐断（http_524）；② 本地端点的 OpenAI 兼容层不认任何关推理开关（reasoning_effort / think / reasoning.enabled 全部无效），gemma4 推理烧光 token 预算、正文为空（empty_content）；③ 单次全章节调用体量过大。
- 修复（scripts/ai_cycle.py）：本地路改走 Ollama 原生 /api/chat（think=False 关思考、严格 schema 走原生 format、NDJSON 流式重组为标准响应体）；分析/复盘生成改为按章节分段请求（每段独立 schema 与 3000 token 预算），合并后仍由 validate_response 全量校验把关，校验失败按报错定位章节、带反馈只重打该段（最多 4 轮）；白名单新增所有者 Mac 的 Tailscale Serve 地址（mingmac-studio.<tailnet>.ts.net），为工作流直连做准备，CF 地址保留可回滚。
- 验证：离线端到端实跑（26121 上下文）：五段一次出正文，合并校验首轮拦下 compound_reason 未核验数字、反馈轮只重打该段后 completed；全程约 41 秒（此前为 10 分钟级失败）。
- 足彩 scripts/football_cycle.py 同步 Tailscale 白名单，其余逻辑未动。
- 回滚：revert 本提交即恢复。

## 2026-10-24 — ai_cycle 本地路传输修复（分析大调用）

- 问题：全切本地后 ai_cycle 的 analysis 大调用持续失败：单次非流式响应超过 Cloudflare 隧道空闲超时（http_524）；且端点不认 OpenRouter 风格的 reasoning.enabled=False，gemma4 推理 token 烧光 7000 预算、正文为空（26121 赛前分析全天缺失，2026-10-24 实锤）。
- 修复：request_analysis 的请求改走 _post_chat 垫片——本地路加 reasoning_effort:'none'（端点实际认的关推理方言，与 ai_pick 一致）并启用流式接收、在客户端重组为标准 chat-completion 响应体；提示词、结构化 schema、校验与证据规则零改动；OpenRouter 路完全原样直通。
- 验证：py_compile 通过；离线桩测（模拟 SSE 分片含 reasoning 增量）验证内容拼装/推理忽略/reasoning_effort 注入/OpenRouter 路零改动。生产验收以下一轮工作流 ai_cycle 两项状态为准。
- 回滚：revert 本提交即恢复。

## 2026-10-23 — 足彩 AI 解读本地通道修复

- 问题：2026-10-22 全切本地时漏迁 scripts/football_cycle.py，其 _request_ai 把 base 写死为 OpenRouter 地址，本地 base 恒走 fallback，足彩 ai.status 长期 pending、占位文案上站，生产验收步（check_football_production）每轮失败（26148 全程无 AI 深度解读）。
- 修复：_request_ai 改为与 ai_cycle 相同的双路白名单（OpenRouter + 所有者本地端点）；本地路直调 DLT_AI_MODEL、去掉 provider.require_parameters、补浏览器 UA（端点前有 Cloudflare）、超时放宽到 300s；OpenRouter 的 :free 路由规则与原有 attempts/护栏完全保留；未知 base 仍不外发请求。
- 验证：新增 tests/test_football_ai_route.py 4 项（本地直调/未知 base 不外发/OpenRouter 免费规则/ provider 块保留）全过；离线以线上 26149 真实 plan + 本地 gemma4 实测 _request_ai 返回 completed（39 秒，四段内容完整）。
- 回滚：revert 本提交即恢复。

## 2026-10-22 — 反思型复盘（大乐透）

- 背景：用户定版复盘不能只对答案，必须反思错因并指导下期改进。
- 变更：`scripts/ai_cycle.py`（v6）复盘记录新增 reflection：错因由程序按冻结推荐与实际开奖核算（和值偏差/奇偶错位/分区覆盖/邻号精度/方向/后区零命中），模型在错因之上立一条可验收改进并验收上期改进（按快照时间戳判定归属，校验同既有纪律，失败 fail-open 下轮补试）；`src/recommender.py` + `src/common/ai_pick.py`：F 合成提示词注入最新复盘改进；`public/ai-cycle.js`：复盘详情折叠区渲染错因/改进/验收三段，缺数据不显示。
- 验证：新增 8 项单测（test_ai_cycle ReflectionTests + test_recommender_guidance）全过；离线以线上数据 + 本地 gemma4 实跑，26120 复盘成功生成反思（和值偏高归因与改进对症），分析步遇隧道 524 与本变更无关（生产失败不阻塞、下轮重试）。
- 回滚：revert 本提交即恢复（reflection 为附加字段，旧前端/旧数据完全兼容）。

## 2026-10-15 — Phase 12 Task #47 足彩D1与多因素分析

- 足彩当前期14场、冻结方案、AI解释和聚合复盘写入独立D1当前期表，不建立长期赛果/比分历史库。
- 分析由单一市场换算扩展为市场、同联赛排名、主客场、市场分歧和数据完整度；无可靠来源的伤停与状态不参与。
- 页面优先读取D1 API，失败时自动回退静态快照；大乐透表、算法和自动任务保持不变。

## 2026-10-15 — Phase 11 Task #45 前端技术信息隐藏

- 首页不再展示在线模型名称、生成时间、分析版本、规则核验过程和原始记录等后台信息。
- 数据分析、智能选号、趋势、实验和我的方案页面同步隐藏内部版本、参数、文件路径、接口/缓存状态及原始错误。
- 所有后台数据和自动流程保持不变；新增公开展示回归测试，41项相关测试通过；PR #6 已合并，生产运行 38689257536 与正式站验收通过。

## 2026-10-15 — Phase 11 Task #44（已上线）

- 新增在线AI综合分析、正式单注/复式推荐理由、开奖后AI复盘、下一期复盘建议传递。
- 独立归档按期保存成功结果；失败定时补试，不覆盖已冻结号码；真实模型ID、时间、输入hash可追溯。
- 新复盘使用现行7奖级及当期公告计算假设奖金，不复用旧实验9奖级奖金表；无事前AI记录明确为事后解读。
- 原单注/复式/发布快照/原复盘/选号/存储不改。77项本地测试PASS；真实免费调用与手机浏览器验证PASS，生产工作流 38666739397 成功，正式站页面与AI数据验收通过；原冻结号码保持不变。AI原稿经规则过滤无依据表述，原始记录及引用可追溯。回滚revert本任务提交。

## 2026-10-15 — Phase 11 Task #43 免费在线AI连接验证通过

2026-10-15 08:33 中国时间：GitHub Actions run 38660623874 / job 116180736331 success。AI_CONNECTIVITY、SCHEMA_AND_EVIDENCE、ALL_PUBLIC_DATA_UNCHANGED 均 PASS。实际模型 nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free，免费路由测试返回合法10+3候选（仅内存测试，不发布、不替换当前8+4）。
- 新增只读验证 workflow，无部署、无写回，不打印密钥或上游错误正文。

## 2026-10-15 — Phase 11 Task #42（已上线；AI 调用待配置）

- 首页接入已核验开奖公告：各奖级基本/追加注数、每注奖金、奖金合计、销售额、奖池、兑奖截止与官方来源。
- 推荐说明新增真实综合评分及排名分量，保留候选来源说明和原单注号码。
- 独立的按期冻结复式：默认 8+4，校验 336 注/672 元，包含原单注。
- 增加服务端 AI 复式选择和因子引用验证；无模型配置/失败如实降级。
- 57 项针对性测试 PASS；GitHub 浏览器检查 PASS；生产 workflow 38657755719 与 Pages 实际部署成功，正式域名显示奖金详情/复式/原单注/复盘，历史切期正常。回滚：revert 本任务提交，不删除旧快照。


## 2026-10-09

- fix: 更正 26114 冻结推荐快照的错误完整性摘要，不修改推荐内容；恢复 GitHub Actions 自动更新，生产显示 26114/26115 与权威复盘。
- feat (pending merge): 增量采集江苏省体彩中心开奖公告中的销量、奖级注数与奖金、奖池、兑奖截止日，并在首页展示已核验详情；源数据与号码历史逐期交叉校验。
- test: 隔离工作流获取 10 期公告并校验各奖级奖金合计，见 Phase 11 Task #41。

# 更新记录

## 2026-10-15

- feat: 建立多彩种综合分析入口，新增足彩14场/任选九独立移动端页面。
- feat: 新增足彩确定性概率换算、组合成本、冻结身份与赛后复盘引擎。
- feat: 接入在线免费 AI 的足彩综合解释，并在失败时如实降级。
- chore: 新增独立足彩自动任务，与大乐透数据和发布流程完全隔离。
- docs: 保存多彩种九步交付工作流、平台隔离契约和 Task #46 验收文档。
- production: PR #7—#10 已合并，足彩独立任务、在线免费AI和 Cloudflare 正式站验收通过；大乐透同期流水线正常。

## 2026-10-02

### DLT P4-5 SCHEDULED OPERATIONS / DAILY PIPELINE RESILIENCE（本地 commit，未 push/deploy）

**类型**: chore（daily pipeline 韧性）+ test + docs
**目的**: 将 P4-4 readiness/backup/recovery 能力安全接入日常流水线，并强化
scheduler/publisher/D1/Git/deployment 的失败隔离与状态表达。非预测研究、不改
recommendation semantics（算法/selector/scoring/weights/window/RNG/历史 publication 全部不动）。

**审计（F1–F24 故障模式，24 类）**: 识别 7 个 in-scope 韧性缺口（G-5a..g）：
publisher 写前无 backup、无本地 pre-publish gate、history-lag 未显式化、D1 失败被吞、
盲目 `git pull --rebase || true`、无 failure 分类/状态 artifact、deploy auth/account/api/deploy 未区分。

**新增/修改（全部 safe / no semantic change）**:
| 文件 | 说明 |
|---|---|
| `scripts/ops_status.py` | P12/P17 结构化 per-run 状态 + failure taxonomy（machine-readable、secret 清洗、原子写、gitignored `reports/last-run-status.json`） |
| `scripts/check_local_prepublish.py` | P10 本地 pre-publish integrity gate（store parse + snapshot hash + 26112/26113 immutable + required files + history-lag/target-already-published 显式 + 可选 backup manifest；无需 Cloudflare auth） |
| `.github/workflows/dlt-analysis.yml` | P9 publisher 前 backup（失败即阻断，D2）；P10 pre-publish gate（失败阻断，D6）；scheduler 失败 → SCHEDULER_FAILURE + exit 1（D5）；P11 history-lag 显式状态；P15 D1 失败 → LOCAL_PUBLISHED_D1_FAILED + D1_FAILURE；P14 git push 改为 overlap-aware fail-closed no-force；P16 deploy 区分 ACCOUNT_MISMATCH/AUTH_EXPIRED/DEPLOY_FAILURE（不自动 login）；P17 final `ops_status dump` |
| `tests/test_p45_daily_pipeline_resilience.py` | 24 断言（status 字段/无 secret、prepublish gate、history-lag 不 skip、corrupt/26112-mismatch 阻断、workflow 静态断言 backup-before-publisher/无盲目 rebase/无 force/无 wrangler login/并发保护/D1 可见/noop、INSERT OR IGNORE 幂等、destructive restore 需授权） |
| `docs/architecture/P45-DAILY-PIPELINE-RESILIENCE-CONTRACT.md` | D1–D18 冻结 |
| `docs/runbooks/DLT-DAILY-PIPELINE.md` | 正常/12 类故障的 symptom/diagnosis/safe-command/do-not-do/verification |
| `reports/p45-daily-pipeline-baseline.md` / `-callgraph.md` / `p45-failure-mode-audit.{md,json}` | 审计 |

**验证**:
| 项 | 结果 |
|---|---|
| P4-5 测试 | 24/24 PASS |
| 全量回归 | P4-1 28 + Guard 17 + P4-2 12 + P4-3 23 + P4-4 15 + P4-5 24 + publisher 16 + p0 14 = **149/149 PASS** |
| 26112 / 26113 | 本地 + 生产只读复核不变 |
| 变更面 | 仅 `.github/workflows/dlt-analysis.yml` + 新 scripts/test/docs/reports + `.gitignore`；无 recommender/scorer/analyzer/window/RNG/历史 snapshot 改动 |
| 部署 | NO_DEPLOY_REQUIRED（本阶段不改 public/functions/Pages bundle；P4-4 遗留的 src/publisher.py 观测日志无 Pages 影响） |

### DLT P4-4 OPERATIONAL OBSERVABILITY / RECOVERY READINESS（本地 commit，未 push/deploy）

**类型**: chore（可观测性 + 恢复就绪）+ test + docs
**目的**: production observability / recovery readiness（非预测研究、不改
recommendation semantics、不动算法/scoring/weights/analysis window/RNG/历史 publication）。

**审计（P6 可观测性 + P7 恢复就绪，A–N 故障场景）**: 识别 4 个可观测性 gap
（无结构化 status artifact、publish 未记 per-issue upsert status+hash、无 failure
class、history-lag 未显式记录）与 3 个恢复 gap（无发布 store 备份、无恢复校验器、
无 runbook）。

**新增工具（全部 fail-closed / dry-run-first，不写生产 D1，不泄露 secret）**:
| 文件 | 说明 |
|---|---|
| `scripts/check_production_readiness.py` | 只读 PASS/FAIL + failure_class；结构化写 `reports/last-run-status.json`（可 gitignore）；绝不运行 scheduler/publisher、绝不写 D1 |
| `scripts/recovery_check.py` | dry-run 默认（inspect/validate/list/compare/check-backup）；`--restore` 需显式 `--manifest`+`--authorize`+hash 校验（R1/R5/R9/R10） |
| `scripts/backup_published_store.py` | 发布 store 的 append-only 备份 + SHA-256 manifest；不自动删除 |
| `docs/runbooks/DLT-PRODUCTION-RECOVERY.md` | 7 类故障的 symptom/diagnosis/safe-command/do-not-do/verification |

**最小代码增强（观测 only，无逻辑改动）**: `src/publisher.py` 的 `main()` 增打印
per-issue upsert status + fail-closed 状态（G-OBS-2）。

**契约**: `docs/architecture/P44-RECOVERY-READINESS-CONTRACT.md`（R1–R12 冻结）。

**验证**:
| 项 | 结果 |
|---|---|
| P4-4 测试 | 15/15 PASS |
| 全量回归 | P4-1 28 + Guard 17 + P4-2 12 + P4-3 23 + P4-4 15 + publisher/p0 30 = **125/125 PASS** |
| 26112 / 26113 | 复核不变 |
| 变更面 | src/ 仅 publisher.py（观测日志）；无 algorithm/selector/scoring/weights/window/RNG/历史 snapshot 改动 |

**产物**: 上述 3 scripts + runbook + contract + `reports/p44-{operational-baseline,observability-audit.json,observability-audit.md,production-readiness.json}` + `tests/test_p44_operational_readiness.py`。

### DLT P4-3 PRODUCTION INTEGRITY / PUBLICATION LIFECYCLE HARDENING（本地 commit，未 push/deploy）

**类型**: fix（publication 完整性）+ test + docs
**目的**: 仅做 production integrity / publication lifecycle hardening（不改变 recommendation
semantics、不动算法/scoring/weights/analysis window/RNG contract、不重生历史 publication）。

**审计（只读）发现的两个 in-scope 缺陷并已修复**:
| 缺陷 | 级别 | 根因 | 修复 |
|---|---|---|---|
| G1 | CRITICAL (I3/I4/I12) | 损坏的 `published_recommendations.json` 在下次 upsert 时被**静默重置为空 store**，抹掉全部历史不可变快照 | F1：`upsert_published_snapshot` 检测「文件已存在但不可解析为合法 store」→ 返回 `corrupt` 且不写盘；`publish()` 对 `corrupt` fail-closed（不写 display）。仅文件真不存在才首次创建 |
| G2 | HIGH (I5) | `_write_json` 用 `open(path,"w")+json.dump`（先 truncate），中途崩溃留半写/损坏文件 → 是 G1 的根因触发器 | F2：改为同目录 `tempfile.mkstemp` + `fsync` + 原子 `os.replace`；失败清理 temp，不留下半写目标 |

**修改（最小 diff）**: 仅 `src/publisher.py`（F1 upsert 早退 + `publish()` 的 `corrupt` 分支 + F2 原子写）。
算法 / selector / scoring / weights / analysis window / RNG contract / 历史 snapshot 全部 UNCHANGED。

**验证**:
| 项 | 结果 |
|---|---|
| G1 corrupt-store | 返回 `corrupt`、文件不被改写、历史 26112/26113 保留 |
| G2 atomic write | 无 `.tmp` 残留；失败不留半写 |
| 对抗场景 A–L | 全部 PASS（幂等 / conflict / history-lag / 并发 / 部分失败 / 重试 / 乱序 / malformed / hash 一致性 / 前端权威 / 部署隔离 / 确定性） |
| 全量回归 | P4-1 28 + Guard 17 + P4-2 12 + P4-3 23 + publisher 30 = **110 tests PASS** |
| 26112 immutable | hash `bea8ef87...` 复核不变 |

**产物**: `src/publisher.py`（F1/F2）、`tests/test_p43_publication_integrity.py`（23 tests）、
`reports/p43-publication-lifecycle-baseline.md`、`reports/p43-publication-callgraph.md`、
`reports/p43-integrity-audit.{json,md}`、`docs/architecture/P43-PUBLICATION-INTEGRITY-CONTRACT.md`。

### DLT P4-2 PRODUCTION WORDING INTEGRITY（文案与 P2/P3 研究结论对齐，本地 commit）

**类型**: fix（前端文案）+ test + docs
**目的**: 使生产用户可见文案与 P2/P3 已确认的研究结论一致——大乐透是**历史数据分析 + 娱乐推荐工具**，**不是**彩票预测系统；移除/限定任何暗示"当前产品具有预测能力"的措辞。不提升预测能力，仅对齐措辞。

**修改（MINIMAL，仅 public 文案，不动算法/scoring/weights/snapshot/UI 逻辑）**:
| 文件 | 旧措辞 | 新措辞 |
|---|---|---|
| `public/experiment.html` | 预测目标期号： | 娱乐推荐目标期号： |
| `public/experiment.html` | 模型：（推荐区） | 分析策略： |
| `public/experiment.html` | 预测次数（表头） | 回测次数 |
| `public/experiment.html` | 胜随机（表头） | 相对随机基线 |
| `public/experiment.html` | 每日实验预测任务 | 每日实验任务 |
| `public/experiment.js` | 表头 "胜随机" | "相对随机基线" |
| `public/experiment.js` | 排行榜 badge "胜" | "略优"（列名已限定为相对随机基线） |
| `public/experiment.js` | "「胜随机」…不构成显著证据" | "「相对随机基线」…未确认优于随机基线" |

**允许保留（A 类：否定/免责/历史研究语境）**: "不构成…预测"、"非预测目标"、"不衡量预测能力"、"不代表真实预测模型"、"负期望游戏"、"理性购彩"、index.html "本期唯一推荐 / 娱乐推荐 / 不等于中奖预测"。

**产物**: `reports/p42-wording-audit.md`（人读审计）、`reports/p42-wording-audit.json`（机器可审计 regression）、`tests/test_p42_wording_integrity.py`（12 断言回归测试）。

**完整性**: recommender/scoring/weights/analysis-window/snapshot/recommendation-algorithm 全部 UNCHANGED；26112 snapshot hash `bea8ef87...` 复核不变；exactly-one-final-recommendation 语义保留；exactly-one 生产推荐与 A/B/C/D internal-only 不变。

### DLT P4-1 DETERMINISTIC RECOMMENDATION REPRODUCIBILITY GATE（production hardening，本地 commit，未 push/deploy）

**类型**: fix（生产推荐 RNG 可复现性）+ docs + test
**Gate 结论**: P41_CODE_GATE = PASS（所有测试 PASS；PRODUCTION_DEPLOY_AUTHORIZED = NO）

**目标**: 让同一 publication context 重复执行 C candidate generation 得到完全相同结果
（REPRODUCIBLE = YES），而非追求历史命中提升。

**根因**: 生产 `config/settings.yaml` `recommend.seed: null` → `recommender.recommend()`
`rng = random.Random(None)` → OS entropy 播种，A/B/C 每次生成不同。

**修复（最小 diff）**:
- 新增 `src/deterministic_rng.py`：`derive_deterministic_seed` / `publication_seed`，
  基于 `hashlib.sha256`（stdlib，无新依赖）。seed = SHA-256(game_id|target_issue|strategy_id|algorithm_version) → 256-bit int。
- `src/scheduler.py`：`seed=None`（生产默认）时注入 publication-bound deterministic seed；显式 seed 原样透传（向后兼容）；缺失 identity 分量 fail-closed（`SeedDerivationError`，绝不回退 seed=None）。

**seed 契约**: 相同 identity → 永远相同 seed；不同 target_issue / algorithm_version / strategy_id → 不同 seed。
seed 为可复现命名空间键，**不读命中率 / backtest / P2P3 best-seed**（STEP 11: SEED USES HIT PERFORMANCE = NO）。

**验证**:
| 项 | 结果 |
|---|---|
| RNG DEFECT CONFIRMED | YES（before：12/12 contexts × 20 repeats 产生 20 个不同 C） |
| SAME CONTEXT REPEATABLE | YES（100 contexts × 10 repeats，unique=1，100/100） |
| CROSS PROCESS REPEATABLE | YES（20 contexts，process A == B，20/20） |
| EXPLICIT SEED BACKWARD COMPATIBLE | YES（seed 0/1/20260930 结果不变） |
| PUBLICATION SEMANTIC IDEMPOTENT | YES（snapshot_hash 排除 published_at；upsert 幂等） |
| CONCURRENT GENERATION CONSISTENT | YES（双 worker 同 payload） |
| SEED COLLISIONS | 0（1000 synthetic identities） |
| A / B / D / SELECTOR / WEIGHTS / 1000 CAP / 26112 / UI | 全部 UNCHANGED |

**产物**: `src/deterministic_rng.py`、`src/scheduler.py`（仅 seed 注入块）、`tests/test_p41_deterministic_rng.py`（28 tests / 41 assertions）、`docs/architecture/DETERMINISTIC-RNG-CONTRACT.md`、`reports/p41-rng-{callgraph.md,before.json,after.json}`、`reports/p41-seed-contract.json`、`reports/p41-production-diff.json`、`reports/P41-DETERMINISTIC-RNG-REPORT.md`、`scripts/p41_{repro_before,determinism_after,check_26112}.py`。

**完整性**: 仅 `src/scheduler.py` 为 tracked 修改；26112 快照 hash `bea8ef87f3f137238686ae52712f922956215408f0cf54187b9295d8f1ae5fad` 复核不变；无 experiment.html / UI / CSS / P4-2 内容改动；未 push、未 deploy。

---

## 2026-10-01

### DLT P3-5 RESEARCH CLOSURE & PRODUCTION SIMPLIFICATION DECISION GATE（research only，本地 commit，未 push/deploy）

**类型**: research（收口决策）+ docs
**Gate 结论**: P3-5 = PASS（P3 研究阶段收口；NO PRODUCTION CHANGE；P3 RESEARCH PHASE = CLOSED）

**目标**: 基于 P2+P3 全部 OOS/holdout 证据，判断当前生产推荐链复杂度的证据支持度、
可简化度与 RNG 可复现性；形成 P35 生产方向建议 + 研究停止规则 + 未来实验契约。

**产物**:
| 文件 | 说明 |
|---|---|
| `src/evaluation/research_closure.py` | 证据台账 / 组件 inventory + 分类 / B0-B7 baseline / 复杂度成本 / 简化反事实 / RNG+1000cap 决策 / 三生产方案 / 停止规则 / 产品语义审计 / P2-P3 统一解释 |
| `scripts/evaluate_research_closure.py` | P3-5 runner（integrity 校验 → 各 artifact 生成） |
| `tests/test_p35_research_closure.py` | 27 断言（≥25） |
| `reports/p35-evidence-ledger.json` | P2-1→P3-4 冻结证据台账（7 gate） |
| `reports/p35-component-inventory.json` | 22 组件 role + 证据分类 |
| `reports/p35-baseline-comparison.json` | B0-B7 指标 + 复杂度成本 + 简化反事实 |
| `reports/p35-production-options.json` | 三方案 + direction + RNG + cap + 停止规则 + 产品语义审计 |
| `reports/P35-SIMPLIFICATION-DECISION.md` | 最终决策报告 |
| `reports/P3-RESEARCH-CLOSURE.md` | P3 全阶段收口总结 |
| `docs/research/EXPERIMENT-CONTRACT.md` | 未来研究契约（10 条 + STOP 规则） |

**核心结论**（1930 OOS；B0-B7 复用 P3-2 cache + P3-4 重建）:
- **B7_CURRENT（最复杂：5 因子 + OOS walk-forward + 4 候选 + selector）full mean 1.0544，
  在 8 个 baseline 中排倒数第 3**（B3 fixed-C 1.0731 / B5·B6 random-choice 1.0636 之上，
  B4 fixed-D 1.0513 / B0 随机票 1.0508 之上）
- 简化反事实：CURRENT vs random-choice Δ=-0.020（CI 含 0）；vs fixed-D Δ=+0.057（CI 含 0）
  → **不得声称复杂 selector 有实际收益**
- C RNG 可复现性风险 = **YES**（seed=None 不可复现；本 Gate 标记 REPRODUCIBILITY_RISK，不改）
- 1000-draw 窗口决策 = **KEEP_1000_TEMPORARILY**（区分 DATA RETENTION 与 ANALYSIS WINDOW；无确认性证据）
- P2/P3 统一解释：所有表观 edge 在 fair-null + Holm + holdout + 可复现口径下消失；
  流水线是**娱乐/分析系统，非预测器**
- 产品语义：explanation.py 免责 PASS；experiment.html 预测性措辞标记待未来修订（本 Gate 不改 UI）

**P35_RECOMMENDED_PRODUCTION_DIRECTION = KEEP_CURRENT_TEMPORARILY**（simplification_warranted_for_engineering=True，
但**非部署授权**；任何修改须走独立 production-change Gate）。

**研究停止规则（STEP 15）**: 无独立于现有历史统计体系的新可检验假设前，
STOP FEATURE MINING / SELECTOR TUNING / ML ESCALATION；未来研究须先按
`docs/research/EXPERIMENT-CONTRACT.md` 预注册。

**生产完整性**（未改）: 生产文件 / 26112 snapshot / recent_issues=1000 / dataset SHA 全部 UNCHANGED；
PUSH NO / DEPLOY NO。

**回归**: `tests/test_p35_research_closure.py` 27/27 OK。

**P3 RESEARCH PHASE = CLOSED**（P3-1..P3-5 全部 PASS；等待下一阶段正式决策）。

---

### DLT P3-4 SELECTOR EDGE DECOMPOSITION & ROBUSTNESS GATE（research only，本地 commit，未 push/deploy）

**类型**: research（机制分解）+ docs
**Gate 结论**: P3-4 = PASS（无 selector edge；机制已分解，NO PRODUCTION CHANGE）

**唯一研究问题**: 解释 CURRENT selector 早期表观优势（P2-2 S1 vs S7 Δ=0.051, Holm p=0.102 未确认）
究竟来自什么机制，且为何 P2-3/P3-2 final holdout 未确认。

**产物**:
| 文件 | 说明 |
|---|---|
| `src/evaluation/selector_decomposition.py` | 重建 CURRENT selector（真实 compute_final_scores + walk-forward OOS）+ 全部分解（candidate set / selection-conditional / 4×4 counterfactual / pairwise / margin / component / correlation / rolling+quintile / leave-era-out / freq-matched null / conditional strata null / C 100-seed / seed×era / H1-H4 confirmatory / 机制标签） |
| `scripts/evaluate_selector_edge.py` | P3-4 runner（definition 先冻结 → consistency 校验 → 分解 → dev 假设冻结 → holdout 一次确认 → 机制标签） |
| `tests/test_p34_selector_decomposition.py` | 34 断言（含 30+ 必需项） |
| `reports/p34-selector-definition.json` | 冻结定义（含 definition_sha256） |
| `reports/p34-selection-before-holdout.json` | holdout 前冻结机制假设 |
| `reports/p34-selector-results.json` | 全量结果 |
| `reports/P34-SELECTOR-EDGE-REPORT.md` | 最终报告 |

**核心结论**（1930 OOS；dev 1544 / holdout 386；frequency-matched + conditional 1000 perm；C 100-seed；Holm）:
- 一致性：`pick_T0`（生产 selector）== manual `compute_final_scores` on P2-3 cache，**0/900 mismatch**
- CURRENT selector mean = **1.0544（full OOS）/ 1.0363（holdout）**，**低于** fair-random（1.0563）与 frequency-matched null（1.0616）
- candidate set：`CURRENT − candidate mean4 = −0.0092`（selector 比随机选自家候选还差）；候选 hits 两两 pearson ≤ 0.116、pairwise 差异≈0（大量 tie）→ 候选近似可互换
- selection-conditional：C 选中时 C 均值 0.9294 < 无条件 1.0731（uplift −0.1436）；counterfactual：C 选中期中 D/A 反而更高 → selector 在差时期追 C，非识别 C 优势
- margin：Spearman(margin, advantage) ≈ 0（full −0.0066 / holdout +0.046）→ **SELECTOR CONFIDENCE NOT CALIBRATED**
- confirmatory H1-H4：全部 **Holm p = 1.0**，效应量 ≈ 0
- 机制标签：**SEED_DEPENDENT + UNCALIBRATED_SELECTOR + ERA_DEPENDENT + NOISE_COMPATIBLE**（无 ROBUST_SELECTOR_EDGE）
- **结论：无稳定 selector edge；早期表观优势 = 候选可互换 + C 结构性偏好 + seed 偶然性 + era 波动 + 高噪声 sample noise，非真实预测能力**
- **ML RECONSIDERATION WARRANTED: NO**（需 stable + holdout-confirmed + seed-robust + era-robust 机制，均未满足）

**生产完整性**（未改）:
- selector / 权重 / candidate / C seed / recent_issues=1000 / production dataset / 26112 snapshot / frontend 全部 UNCHANGED
- 9 个生产文件 baseline SHA 复验一致；26112 hash `bea8ef87…`；PUSH NO / DEPLOY NO

**回归**: `tests/test_p34_selector_decomposition.py` 34/34 OK；dataset SHA `ba4bfb09…` 复验一致；consistency 0/900。

---

### DLT P3-3 FEATURE VALIDITY & ABLATION GATE（research only，本地 commit，未 push/deploy）

**类型**: feat（评测研究）+ research
**Gate 结论**: P3-3 = PASS

**目标**: 评估当前推荐系统使用的历史统计特征是否具有严格 OOS 信息价值（非调权重）。

**产物**:
| 文件 | 说明 |
|---|---|
| `src/evaluation/feature_study.py` | LEVEL 1 单号特征 + 度量（AUC/Spearman/decile-lift）+ null + 冗余 + 候选特征 + inventory（生产函数驱动 + 泄漏断言） |
| `src/evaluation/feature_ablation.py` | D 策略 9 个 one-feature-at-a-time 消融（真实 recommend()；权重 zero + 内建归一化，结果前冻结规则） |
| `scripts/evaluate_features.py` | P3-3 runner（definition 先冻结 → dev-only → pre-holdout 冻结 → holdout 一次确认） |
| `scripts/_p33_ablation_worker.py` | shell-level 并行消融 worker（10 进程，复用 P3-2 模式） |
| `tests/test_p33_feature_study.py` | 34 项断言（+2 额外 = 36） |
| `reports/evaluation/p33-feature-definition.json` | 冻结定义（含 definition_sha256） |
| `reports/evaluation/p33-feature-selection-before-holdout.json` | holdout 前冻结假设 |
| `reports/evaluation/p33-feature-results.json` | 全量结果 |
| `reports/evaluation/P33-FEATURE-STUDY-REPORT.md` | 最终报告 |

**核心结论**（1930 OOS；dev 1544 / holdout 386；50-seed null；Holm + BH-FDR）:
- LEVEL 1 单号特征：前/后区全部特征 ROC-AUC ≈ 0.49–0.51、|Spearman| ≤ 0.01 → **无判别力**
- LEVEL 2 候选特征：|Spearman| ≤ 0.03（与命中数无关联）
- D 消融：9 个 one-feature-at-a-time 全部 Holm p = 1.0（移除任何特征都不显著改变 OOS 命中）
- 冗余组：`cur_omit~omit_ratio`(ρ≈0.99)、`freq_ratio~avg_omit`(ρ≈0.89)
- **SUPPORTED 特征 = 0**；FRONT/BACK frequency·omission·hot/cold·structure = 全部 UNSUPPORTED/REDUNDANT/INCONCLUSIVE
- **结论：NO IDENTIFIABLE PREDICTIVE FEATURE**；策略为对无预测力历史的娱乐选择器，无法超过不变随机基线
- **ML 不被证据支持**（基础特征无稳定 OOS 信号 → ML 只会扩大过拟合空间）

**生产完整性**（未改）:
- 算法 / 权重 / selector / window / 1000 cap / 26112 snapshot / frontend 全部 UNCHANGED
- 9 个生产文件 baseline SHA 复验一致；`recent_issues=1000`；26112 hash `bea8ef87…`
- PUSH: NO / DEPLOY: NO

**回归**: `tests/test_p33_feature_study.py` 36/36 OK；dataset SHA `ba4bfb09…` 复验一致；消融 cache 与直接 `recommend()` equivalence 抽样一致。

---

## 2026-09-30

### DLT 产品基线里程碑（WP0 恢复 → P0/P1 全链路 → CHECKPOINT-1 受控提交）

**类型**: feat + docs + chore（恢复与产品基线）

**背景**:
- 本地工作区曾处于 mid-rebase 破坏态（73 文件被删），以 push-clean bundle 为唯一可信源完成 WP0 恢复，并在恢复之上建立 P0/P1 产品基线。

**本次已提交的 5 个本地 commit（均在 master，领先 origin/master 5 个，未 push）**：

| Commit | 内容 |
|---|---|
| `6d4170b` | docs: 恢复历史研究/项目记录（docs/history、docs/research、reports/archive、DECISIONS、Gate4 批准项，46 文件） |
| `282670c` | chore: 移除退役推荐路径（api_server.py、src/generate_recommendation.py、src/recommendation_adapter.py、daily-recommend.yml，均 0 生产引用） |
| `1fa2235` | feat: P0 不可变发布快照 + P1-1 唯一推荐前端 + P1-2 确定性解释引擎（src/publisher.py、src/explanation.py、public/app.js、public/index.html + 4 个测试文件；P0 与 P1-1/P1-2 在 app.js 内 hunk 互锁，合并为 1 commit 避免 broken intermediate） |
| `fb31d45` | feat: P1-3A 移动优先趋势页三层 IA + P1-3B 连接轨迹视图（public/trend-v2.{html,js,css} + p13a/p13b 契约测试，原生 SVG、无第三方 chart 库、历史描述性无预测文案） |
| `e63f552` | merge: 合入远端 52 个每日数据更新（dlt_history → 26111/2026-09-28；推荐目标期 26112 > 已开 26111；恰好 1 个 is_primary；未改算法） |

**数据新鲜度（RELEASE-1 STEP 2 硬门禁）**:
- ✅ history 最新已开奖 = 26111（2026-09-28）；推荐目标期 = 26112 > 已开奖期
- ✅ 恰好 1 个 `is_primary`（C-纯随机娱乐型，D1 锁定值）

**回归**:
- P0 snapshot 26 OK · P1-1 ALL PASS · P1-2 10 OK · P1-3A ALL PASS · P1-3B ALL PASS
- `node --check` app.js / trend-v2.js OK；现存 Python py_compile OK

**未提交/保留项**:
- `.agnes/`、`.recovery-import/`（bundle + tar.gz 恢复源）、`tmp5gn2ua3v/`（P0 临时 fixture）→ intentional untracked，不 commit、不删除
- 恢复备份 `/Users/Shared/projects/.recovery-backup-20260930` 保留

**状态**:
- 本地 master = `e63f552`（ahead 5 / behind 0）；**push 阻塞**：环境无 github.com HTTPS 凭据（keychain 无、.netrc 无、GH_TOKEN 无），需用户提供 token 后执行 `git push origin master`；随后经 `dlt-analysis.yml` workflow_dispatch 触发 CI 完成 Cloudflare 部署（需 CLOUDFLARE_API_TOKEN）

## 2026-08-28

### Phase 16 Step 7 - 实验调度器 CI 失败隔离加固 (P1)

**类型**: fix

**问题**:
- STEP 1 只读检查发现：`.github/workflows/dlt-analysis.yml` 中 `experiment_scheduler --daily`(原 203 行) 与 `--weekly`(原 311 行) 两步骤缺少 `|| echo` 失败隔离，而同 job 的 data_quality/monitor/build 步骤均有。CI 默认 `set -e`，调度器一旦非零退出会中止后续生产 commit/deploy，违反"实验失败不阻断生产"原则。

**修复**:
- analyze 作业 `--daily` 步骤末尾追加 `|| echo "experiment scheduler 失败（已隔离，不阻断生产）"`
- weekly-experiment 作业 `--weekly` 步骤末尾追加 `|| echo "experiment scheduler 失败（已隔离，不阻断生产）"`
- 与 data_quality/monitor/build 步骤失败隔离策略一致

**验证**:
- ✅ `python -m yaml` 解析 yml 语法通过
- ✅ `data/structure_profile.json` SHA256 仍为 `ef678954…`（生产冻结文件未触碰）
- ✅ `git show --stat` 确认仅 `.github/workflows/dlt-analysis.yml`（+4/-2）入提交

**影响范围**:
- ✅ 仅 CI 配置，零改实验/生产逻辑；调度器行为未变（仅非零退出不再阻断生产）

**风险**:
- 低（ADD-ONLY 追加失败隔离，与既有步骤一致）

**部署**: 待推送后由 GitHub Actions 自动生效（本地已 commit `7b3876f`，未 push 以免带入工作区 pre-existing 改动 / 覆盖远程每日提交）

## 2026-08-22

### Phase 10 Recovery R5 - 生产监控与自动验收基础建设

**类型**: chore

**新增**:
- **文件**: `scripts/check-production.sh`
- **内容**: 生产环境自动检查脚本（首页 HTTP 200 / 关键资源 200 / index.html 含平台标识且不含 final_recommendation / app.js 不含 final_recommendation / recommendations.json 可解析；输出 PASS/FAIL，退出码 0/1 便于 CI/定时任务接入）
- **文件**: `docs/ROLLBACK.md`
- **内容**: 如何回滚至 `production-stable-v1.0`（git tag/checkout + 重新部署 + 线上验证），明确红线
- **文件**: `docs/production-version-design.md`
- **内容**: 生产版本标识方案设计（方案 A meta / B version.json / C release.json，推荐 B）

**验证**:
- **脚本运行**: ✅ `bash scripts/check-production.sh` 输出 Result: PASS，正式域名全部资源 200
- **设计**: 版本标识仅设计未实施（Step 4 要求等待用户确认）

**影响范围**:
- ✅ 仅新增监控/验证工具与文档，未修改首页/算法/UI/数据结构
- ✅ 全部新增文件可回滚（纯新增，无既有文件被破坏）

**风险**:
- 低（只读检查 + 新增独立文件）

### Phase 10 Recovery R5.2 - 生产运行错误修复（Hotfix）

**类型**: fix

**问题**:
- 生产首页 `https://500wan.mootlsv.com/` 报 `Cannot set properties of null (setting 'textContent')`，推荐数据不显示

**原因**:
- `public/app.js` 第 272 行 `document.getElementById("rec-target").textContent = ...` 引用了 `index.html` 中不存在的元素 `rec-target`
- 该语句位于 `if (recs.length)` 内，一旦 `recommendations.json` 有数据即必崩；异常被 `.catch` 捕获后隐藏 `#content` 显示错误框，导致"首页无推荐数据"

**修复**:
- `public/index.html`：在「本期智能推荐」区块补充 `<span id="rec-target">—</span>`（展示预测期号，保持原布局）
- `public/app.js`：第 272 行增加 null 防护（`var recTargetEl = ...; if (recTargetEl) recTargetEl.textContent = ...`）
- `public/app.js`：渲染主流程外包 try/catch，任何 DOM 查询失败优雅降级而非白屏

**验证**:
- **本地**: ✅ Node DOM 桩执行渲染逻辑（正常 + 缺失 rec-target 两种场景）均无 TypeError，推荐数据正常渲染（1629 字符）
- **部署**: ✅ `wrangler pages deploy public --project-name dlt-assistant --branch master` 实际执行成功（Deployment complete → 绑定 500wan.mootlsv.com）
- **线上**: ✅ 生产版 app.js + 生产数据 Node 执行无异常；index/app.js/dlt_history.json/recommendations.json 全部 200；首页含 `id="rec-target"`

**影响范围**:
- ✅ 仅首页推荐区预测期号展示修复 + 防御性 null 防护，未改算法/数据结构/UI 布局/新增功能

**风险**:
- 低（最小热修复，已本地与生产双重验证）

**回滚**:
- `git revert 8d33a15` 或 `git checkout 36d9bfc -- public/`，重新部署即可

### Phase 10 Recovery R5.3 - 生产恢复人工验收

**类型**: verify

**范围**: 仅人工验收与生产版本确认，无代码/配置改动

**当前运行版本（只读确认）**:
- **远程 master / 本地 HEAD**: `a1661b9`（含 R5.2 文档记录）
- **最新修复 commit**: `8d33a15`（fix: repair homepage recommendation render crash）
- **production-stable-v1.0 标签**: `36d9bfc`（冻结基线，未含 R5.2 热修复——符合预期，热修复为独立 commit）
- **生产实际代码**: Cloudflare 部署已含修复（`index.html` 含 `id="rec-target"`；`app.js` 含 `recTargetEl` 防护 + `catch (e)` 安全网）；首页 / app.js / recommendations.json / dlt_history.json 全部 HTTP 200

**用户人工验收结论（2026-08-22 22:01）**:
- ✅ 首页正常，无 `Cannot set properties of null`，无红色错误提示
- ✅ 最新开奖数据（26094 期）、推荐区域、预测期号（26095）、A/B/C/D 策略均正常显示
- ✅ 五个模块（首页 / 数据分析 / 智能选号 / 趋势分析 / 我的方案）切换正常
- ✅ Console 无 TypeError / JavaScript error / 404 资源错误
- ✅ 确认 R5.2 修复有效

**影响范围**:
- ✅ 仅文档记录与版本确认，未触碰任何生产代码或数据结构

**风险**:
- 无（验收通过，处于只读维护冻结状态）

### Task: Phase 10 Recovery R2 - 生产稳定基线确认

**类型**: refactor

**修改**:
- **文件**: 状态文档、日志、协议
- **内容**: 
  - 创建生产稳定基线 `production-stable-v1.0`
  - 更新 `TASK_STATUS.md` 基线表
  - 更新 `CHANGELOG.md` 记录
  - 制定 Feature Change Protocol 变更协议

**验证**:
- **Git 状态**: ✅ `master` 分支，仅未跟踪文件
- **生产验证**: ✅ `https://500wan.mootlsv.com/` 所有资源 200
- **数据完整性**: ✅ 4 策略 + 历史数据完整
- **标签创建**: ✅ `git tag -a production-stable-v1.0`

**影响范围**:
- ✅ 明确生产基线版本
- ✅ 建立变更控制机制
- ✅ 回滚方案确认
- ✅ 禁止修改区域明确

**风险**:
- 生产稳定基线冻结

---

### Phase 10 Recovery R2 - 执行与修复

**类型**: fix

**提交**:
- `1de051d`: 空提交，触发 Cloudflare Pages 重新部署
- `a1e7e35`: 修复错误提示，将 `final_recommendation.json` 改为 `recommendations.json`

**执行内容**:
1. ✅ Git 只读检查 (status, log, remote)
2. ✅ 生产资源 HTTP 验证 (HTML/JS/JSON)
3. ✅ CDN 缓存问题定位 (max-age=14400, cf-cache-status: REVALIDATED)
4. ✅ 触发 GitHub Actions 重新部署
5. ✅ 部署成功确认 (大乐透 AI 娱乐分析 completed success)
6. ✅ 修复 `public/index.html` 第 52 行错误提示
7. ✅ 生成验收报告 `Phase10-R2-生产稳定基线验收报告.md`
8. ✅ 更新记忆文件 `.workbuddy/memory/2026-08-22.md`

**问题诊断**:
- **核心问题**: 浏览器缓存旧版本 JS，导致 "Cannot set properties of null" 错误
- **根本原因**: `index.html` 提示文本仍引用 `final_recommendation.json`（代码逻辑已无此引用）
- **CDN 状态**: 首页 `DYNAMIC`, app.js `REVALIDATED`，缓存已刷新

**修复措施**:
- 空提交触发 Cloudflare 自动部署
- 修复错误提示文本，与代码逻辑保持一致
- 用户需手动清除浏览器缓存 (Ctrl+Shift+Del)

**影响范围**:
- ✅ 生产环境资源完整性确认
- ✅ CDN 缓存刷新成功
- ✅ 错误提示与代码逻辑一致
- ⚠️ 用户需清除浏览器缓存后重新验证

**文档产出**:
- `Phase10-R2-生产稳定基线验收报告.md`
- 更新 `.workbuddy/memory/2026-08-22.md`
- 更新 `TASK_STATUS.md`
- 变更需严格遵循协议
- 回滚路径明确

---

## Phase 10 Recovery R3.2

**类型**: fix

**问题**:
- 生产环境 `https://500wan.mootlsv.com/` 未同步最新 `index.html`（第 52 行错误提示仍显示 `final_recommendation.json`）

**原因**:
- GitHub Actions workflow `32547242570` 在"提交更新（数据与报告）"步骤 `git push` 被拒绝（非快进合并）
- 导致后续"部署到 Cloudflare Pages"（`wrangler pages deploy`）从未执行
- 生产环境停留在旧 commit，未包含 `a1e7e35` 修复

**修复**:
- 同步本地 HEAD 至 `bf4b7cb`，创建空提交 `36d9bfc` 触发部署
- 通过 GitHub API 重新触发 workflow_dispatch `32574914238`（completed success）
- `wrangler pages deploy` 成功执行，部署至 Cloudflare Pages

**验证**:
- ✅ 正式域名恢复：第 52 行显示 `data/recommendations.json`（非 `final_recommendation.json`）
- ✅ 所有静态资源（index.html / app.js / recommendations.json / dlt_history.json）返回 200 OK
- ✅ 标签 `production-stable-v1.0` 已更新至 `36d9bfc`（R4 冻结基线）

---

### Task: Phase 10 Recovery R1 - 首页推荐恢复

**类型**: fix

**修改**:
- **文件**: `public/app.js`
- **内容**: 
  - 回退到 72e9e35^ 版本
  - 移除 `final_recommendation.json` 依赖
  - 恢复 `recommendations.json` 数组格式加载
  - 恢复首页推荐展示功能

**验证**:
- **本地**: ✅ HTTP 8888 正常，数据渲染无错误
- **部署**: ✅ GitHub Actions 自动构建完成
- **线上**: ✅ https://500wan.mootlsv.com/ 正常显示

**影响范围**:
- ✅ 首页推荐展示恢复正常
- ✅ 4 种策略 (A/B/C/D) 完整加载
- ✅ 无功能退化
- ✅ 无 UI 变化

**风险**:
- 降级机制恢复
- 兼容性确认通过
- 回滚方案明确

---

## 2026-08-22 (之前)

### Task: Phase 10 Recovery R0 - 问题定位

**类型**: fix

**修改**:
- **文件**: 诊断报告 `task36-R8-recovery-report.md`
- **内容**: 问题定位与恢复方案制定

**验证**:
- **诊断**: ✅ Git 历史分析完成
- **确认**: ✅ 问题根源 `72e9e35` 提交
- **方案**: ✅ 回退方案确认

**影响范围**:
- 明确恢复路径
- 风险评估完成

---

## 2026-08-21

### Task: Daily Analysis - 每日数据分析

**类型**: chore

**修改**:
- **文件**: `data/dlt_history.json`
- **内容**: 每日大乐透开奖数据统计更新

**验证**:
- **本地**: ✅ JSON 数据生成成功
- **部署**: ✅ GitHub Actions 自动部署

**影响范围**:
- 历史数据完整性保持

---

## 早期版本

### Phase 17.5: 新版选号引擎上线

**类型**: feat/refactor

**修改**:
- **文件**: 前端组件、数据生成器、部署配置
- **内容**: 新版选号引擎静态化部署

**验证**:
- **本地**: ✅ 组件测试通过
- **部署**: ✅ Cloudflare Pages 部署完成
- **线上**: ✅ 功能验证通过

**影响范围**:
- 选号功能升级
- 静态化架构优化

---

## 记录说明

### 记录格式

- **日期**: 变更发生的日期
- **Task**: 关联的任务编号
- **类型**: feat/fix/refactor/docs/chore
- **修改**: 具体修改的文件和内容
- **验证**: 本地/部署/线上验证结果
- **影响范围**: 变更影响的功能模块
- **风险**: 风险评估和缓解措施

### 更新规则

1. **每次任务完成**必须记录
2. **重要变更**必须详细记录
3. **部署成功**必须包含线上验证
4. **风险评估**必须明确

---

## Feature Change Protocol (功能变更协议)

**生效日期**: 2026-08-22  
**基线版本**: `production-stable-v1.0`

### 变更流程（Step 1-8）

1. **任务立项**
   - 编号格式：`Phase NN Task #XX`（如 `Phase 11 Task #37`）
   - 明确变更目标与范围
   - 评估风险与回滚方案

2. **基线检查**
   - 读取当前 `TASK_STATUS.md`
   - 确认 Git 状态（`git status` / `git log`）
   - 确认生产地址正常

3. **只读分析**
   - 读取相关文件内容
   - 分析影响范围
   - **不修改任何代码/配置**

4. **方案确认**
   - 提交设计方案给用户
   - 等待明确指令
   - 确认修改文件列表

5. **增量修改**
   - 小步提交，每次修改不超过 3 个文件
   - 本地验证通过后再 Git commit
   - 使用规范的 commit message（feat/fix/refactor/docs/chore）

6. **部署验证**
   - GitHub Actions 自动部署
   - **必须验证官方域名** `https://500wan.mootlsv.com/`
   - 仅 `*.pages.dev` 临时地址无效

7. **记录落盘**
   - 更新 `TASK_STATUS.md`
   - 更新 `CHANGELOG.md`
   - 生成任务报告 `taskXX-*.md`

8. **最终确认**
   - 输出「任务已完成，等待确认」
   - 等待用户下一阶段指令

### 禁止项

- ❌ **禁止直接修改生产代码**（无任务立项）
- ❌ **禁止仅验证 pages.dev 地址**（必须官方域名）
- ❌ **禁止部署前不本地验证**
- ❌ **禁止数据结构变更无兼容性确认**
- ❌ **禁止删除旧数据文件**（保持向后兼容）
- ❌ **禁止大规模重构**（小步增量）
- ❌ **禁止连续修改无 Git commit**（每次修改后提交）

### 任务编号规范

- **Phase 11**: 新功能设计 → `Phase 11 Task #37`, `Phase 11 Task #38`...
- **Phase 10 Recovery R3**: 推荐系统重新设计 → `Phase 10 Task #39`, `Phase 10 Task #40`...

---

**版本**: v1.0  
**生效日期**: 2026-08-22
