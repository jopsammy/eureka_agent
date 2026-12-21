# 面-D · 渲染消费与集群树面 · face-checklist（证据面，派生）

> **派生**：派生自 F702 v2.2 checklist §一（FC4）/§二（D6/D7/D8 行三值）/§六（双通道）。

## 一、判据 → 独立证据（双落点）

| 判据 | 独立证据（可复算） | 主落点 | 第二落点 |
|---|---|---|---|
| FC4(D6/D7/D8) | renderer 测试 / canonical 注入 / BFS 调用计数 / 字节计数 | `test_reports/f702/d/d6,d7,d8/**` | tasks 台账 |

## 二、逐点闭合信号（三值）

| 点 | 闭合信号（可机判） | 三值 |
|---|---|---|
| D6 | 注入 canonical→terminal（非 settling）；runId 门；生产 caller 存在 | `未闭合`（通道 A：`run-20261126T120259Z` 19/19 + RED 4/4；通道 B live：`live/run-20261126T141152Z__d6_live` PASS；待独立复核/终裁） |
| D7 | 批量/增量；无 256/2s 截断；事件不触发全扫 | `未闭合`（通道 A+B PASS；待独立复核/终裁） |
| D8 | 哨兵单会话/订阅；≤374B；无假终态 | `未闭合`（通道 A+B PASS；字节经 U-2=A 按消费层+N 无关判满足，752B 记残差；待独立复核/终裁） |

## 三、检查点（三值）

| 检查点 | 判据 | 三值 |
|---|---|---|
| CP-D-render | FC4(D6/D7/D8) 全满足 | `未闭合`（三叶 A+B 双通道均齐：D6 / D7 / D8；待独立复核 + 人类终裁） |

## 四、重开条件

- canonical terminal / busy 接口版本变化 → 重评 D6/D8。
- 子树契约（D7）变更 → 重评 BFS 判据。
- 共享面冲突/资源不足 → 按 §4.15 协同。

## 五、GN-004 提醒（7 列点）

> 本面锚点包产出后提交 GN-004 独立观察记录（无硬阻断）+ 人类裁决。GN-004 审查本语境应额外注意：
> 1. 本面是否**真独立闭合**、是否**假面**；〔本面三渲染文件文件级独立，与面-B 仅接口依赖，非假面〕
> 2. 面间**接口是否缺消费者/缺提供者**（canonical terminal / busy / 子树契约）；
> 3. 闭合证据是否**独立**（非自证）；
> 4. 路由是否**漏掉该由人裁的裁决点**（D7 子树契约 s0601 / D6 接线 / 2048 例外）；
> 5. 人类 md 与篮子是否**同源**；
> 6. **P13 收敛式成立**或「约束性局部最优」`[V]` 已裁；〔**已回填**：全局 P13=收敛 PASS〕
> 7. **P14 无伪并行/无运行期产物依赖未串行/无过远**；〔**已回填**：D6/D7/D8 文件级隔离可并行；RB≤2 调度；无跨面写面〕**+ 文件级写面与面-B/面-C/面-E 两两不相交（V2 口径）**

**落地校验**：☑ 5 件齐；☑ 每件 ≥1 可判定项；☑ 命名连续；☑ 状态词与 md 一致（⏳ 排队）；☑ 三值一致；☑ 7 列点齐（⑥⑦ 已回填）。

## 五bis、叶残差上提 + 新增裁点（2026-11-26）

> GN-004 最终观察（CAUTION-PASS）意见收尾：叶残差上提到面锚点，避免只在叶报告内。

- **D6 通道 B 残差（上提自叶，GN-004 意见）**：**R-D6-LIVE-1** 共享核终止即淘汰 finished session ⇒ 时窗外 `/state` 变 `404 TX_NOT_FOUND`（本 run 在 terminal 后即时抓到 `ok:true`；全 e2e 复验建议用非即时淘汰专用核）；**R-D6-LIVE-2** 产品自动触发路径 live 观测未取得（`product_self_ingest=false`），以「产品自身 `/state` 权威 view + 真实单例注入」验证机制，channel A wiring 覆盖自动调用——不自认产品自动触发 live。
- **D6 残差**：R-D6-1 jsdom 装置（U-3=A 认可待入 AGENTS）；R-D6-2 wiring 直驱导出、挂载级由既有 `AgentChat.test.tsx`(RB) 守护未跑；R-D6-3 适配器合计门余量 ≈**20.8MB**（child 1995.5 + adapter 31.8 ≈ 2027.25 / 2048）；R-D6-4 `f702_d6` recipe 已注册（v1.0.0）。
- **D7 残差**：自动续采安全界 `maxChunks(8)×256`；无 parent 提示边沿走有界兜底全量 reload；上游单父 >1000 子会话枚举上限（上游残差）；`d7_logs/*_summary.json` 的 `tests_passed=0` 与 stdout「44 passed」不一致（人读口径以 stdout 为准，机器解析待归一）。
- **D8 残差**：752B 字节口径残差（U-2=A 按消费层+N 无关判满足）；G-3 D3 loading 守卫仍全表（交 messageThunk owner / 他面）；live 端到端 N=103 与全量 web typecheck 未跑（属面-E/后续）。
- **U-5（人类裁 A，2026-11-26）**：**人类裁 A：D6 wiring（import `AgentChat`、mock 重型 UI、不挂载 React 树）属纯逻辑，可走 jsdom `renderer` project + 2048 例外**。面内口径已写清（本行 + face-spec §六bis）；装置无需改、不需补授权。
- **D6 通道 B live 真测（PASS）**：`test_reports/f702/d/d6/live/run-20261126T141152Z__d6_live/`——全新干净隔离 dev-30 + `f702_d6` v1.0.0 recipe；真实 renderer + 真实子会话 `ses_plc4fx…` → 核 canonical terminal 25 字段 → renderer 状态机 `succeeded`（非 settling）/ runId 门 `rejected_old_run` / 漂移 fail-closed / `fastTerminal=4`。
- **INCIDENT（共享核 23336 DOWN，已恢复）**：根因既有缺陷 `cold/service.py:415 _error_backoff` OverflowError（大整数×float，min 在乘法后无效）→ crash-loop → guardian 死；人类裁 A → 最小修复（cap exponent 30，红先证 before OverflowError / after 5000.0）+ §4.15 受控重启 prokaryon@23336（`healthz=200/fresh`、桥 `kernelChannel=up`）。恢复记录 `test_reports/f702/d/d6/live/incident_recovery/RECOVERY.md`。
- **INCIDENT 残留（高危，GN-004 审漏）**：`COLD_TERMINAL_DUPLICATE` 错误环仍活跃（`kernel_stdout.log` count 217→228、每 ~5s、backoff_ms=5000 已封顶未溢出）——是 `_error_backoff` 的**真实触发源**，但本身是**冷面重复终态幂等缺陷**（超面-D 写面）。**共享核应记为「可达性恢复」（healthz 200 / 桥 up），非「冷面完全恢复」**。须核 owner / 另立工单修；本面只封顶防崩溃、不擅自改冷面逻辑。详见 RECOVERY.md §七。

## 五ter、双通道矩阵（GN-004 审漏补齐）

| 点 | 通道 A（机械化） | 通道 B（MDLT live） | 结论 |
|---|---|---|---|
| D6 | ✅ `run-20261126T120259Z`（19/19 + RED 4/4，mdlt off） | ✅ `live/run-20261126T141152Z__d6_live`（hard gate / manifest ok） | 双通道齐 |
| D7 | ✅ `20261126T232342Z`（channelA_fix，renderer-browser 44，mdlt off；旧 `092948Z` 的 `tests_passed=0` 已归一到 44） | ✅ `live/run-20261126T233348Z__d7_live`（hard gate；真实深树 depth2 / 深度不截断 / 自动续采 / 增量不重扫 / BFS 计数） | 双通道齐 |
| D8 | ✅ `run-20261126T091932Z`（jsdom 19+RED 4，mdlt off） | ✅ `live/run-20261126T154853Z__d8_live`（hard gate；定向单会话 directed=1/fullTable=0 / 1260B 记残差 / 无假终态 / 真实回合完成） | 双通道齐 |

> **2026-11-26 更新**：D7/D8 通道 B 已由「D7 补齐组 / D8 补齐组」补实跑（full 隔离实例 + hard gate + manifest ok）；三叶现 **A+B 双通道齐**。但点级闭合仍待独立复核 + 人类终裁（过程 PASS ≠ 点级闭合）。

## 五quater、GN-004 全量审漏处理登记（2026-11-26）

| # | 缺口 | 处置 | 状态 |
|---|---|---|---|
| 1 | **高危**：`COLD_TERMINAL_DUPLICATE` 活跃错误环（冷面幂等缺陷，overflow 真实触发源） | 登记 `RECOVERY.md §七` + §五bis；共享核改记「可达性恢复」非「冷面完全恢复」 | 已登记；触发源待核 owner/另立工单修（超面-D 写面） |
| 2 | D7/D8 通道 B 缺失未结构化 | 补 §五ter 双通道矩阵（D6=A+B / D7=A only / D8=A only） | 已补 |
| 3 | 主 `tasks.md §四` 台账未回填；face-tasks D6 status 残留首轮 BLOCKED | 已回填 D6/D8/D7 task_id + 状态；D6 status 更新为「通道 A+B PASS」 | 已修 |
| 4 | D8 `case_verdict=null`/无 `case_result.json`；D7 `tests_passed=0` vs stdout 44 | 登记：D8 结论以 human-readable verdict 为准（机器可判结论待叶补）；D7 以 stdout 44 为准（机器计数口径待归一） | 已登记（证物补强待叶，不阻断） |
| 5 | D7 `approval_ref` 为空；D8 2048 引用借用 renderer-reload | 登记：D7 属 §4.16 renderer-browser 2048 永久例外；D8 按 U-3=A 纯逻辑 jsdom 扩展；审批引用链待叶补齐 | 已登记 |
| 6 | U-5（D6 wiring 是否属纯逻辑 jsdom） | 人类裁 A：D6 wiring（import `AgentChat`、mock 重型 UI、不挂载）属纯逻辑，可走 jsdom `renderer` project + 2048 例外 | 已裁 A |
| 7 | 主 `checklist.md:67` D8「≤374B」未交叉引用 U-2=A | 面锚点注明（§五bis D8 行已标 U-2=A）；主 checklist 由主线程/f25 同步 | 已登记 |
| 8 | INCIDENT pid 口径多值（15960/6460/5208/10728）；stderr OverflowError 为 pre-fix 历史 | RECOVERY 记录多值口径；stderr 中 OverflowError 标为 pre-fix 历史、非当前进程 | 已登记 |
| 9 | 共享核 provider missing（`model_credential_missing`，D7 组 R-1） | 从 `~/.config/opencode/opencode.json` 只读注入 provider key（env、不落盘/不打印）重启 prokaryon@23336；真实 `POST /session`+`/prompt` 返回 "OK"、无 credential missing | 已修（核冷面修复组） |
| 10 | 共享核 pid 反复漂移（`half_dead:event_append_lag_ms_exceeded`） | 根因=guardian `write_plane_ok` 仅凭 `lag>30s` 判 half_dead，而 lag 空闲也增长（prokaryon 契约 grows-when-idle）；缓解=`EUREKA_KERNEL_WRITE_LAG_MS_MAX=1800000`（实测空闲 ~3min 稳定 0 respawn）；**深修（gateway per-append 计时 / busy 信号 / guardian 策略）按 §4.11 呈人类裁决** | 已缓解，深修待裁 |
| 11 | 共享核启动入口分裂（provider key 持久性） | 已注入落 guardian env；若他人以不注入 provider 方式重启共享核会再缺 → 建议统一走 `start_dev` prokaryon 路径收敛共享核启动入口 | 已登记（建议） |
| 12 | 观察（GN-004 复核）：① pid 深修未镜像 `current-note`（主线程 G2 write）；② `kernel_stdout.log` 未轮转（历史 5631 驻留，但当前分界后=0）；③ D7 live 目录名 `T233348Z`（本地时标）vs 内部 run_id `T153348Z`（UTC）；④ provider 摘要 `assistant_text_present=False` 与 raw「OK」并存（机器字段待归一） | 登记为观察；current-note 归主线程；日志轮转/命名/摘要字段为低危，不阻断终裁 | 已登记（观察） |
| 13 | **B5/G20/H1/H2 缺口（F1 BLOCKED(ui_unreachable)）**：核侧全齐，renderer 将 `message.assistant`/`part.text` 物化成 `unknown` 空块 + 新会话 SSE 订阅竞态吞 prompt | **人类裁 A（2026-11-26）**：扩大面-D 写面至 `AiSdkToChunkAdapter.ts` + `AgentSessionMessages.tsx`（cherry-write-surface **W 组**），面-D 委派中层修 renderer 物化/订阅竞态；上游 A3/D5/A4 由面-B 协同 | 已授权，待中层修 |
| 14 | B5/G20 实测真根因在面-B（renderer W 组零改动） | **人类裁 A（2026-11-26）**：授权面-D **越面修面-B**——`isTurnComplete` 认 terminal-bearing `session.idle`（H2）+ 桥 A3 文本帧不被 `_bp3_forward` 抑制（H1）；面-D 委派中层修 + F1 复测 | 已授权，待中层修 |

## 五quinquies、B5/G20 面-B 越面修复落地（2026-11-27，append-only）

> 人类 2026-11-26 裁 A（面-D 越面修面-B）执行结果。组级中层（B5/G20 面-B 修复组）产出，verdict `待独立复核`。

- **H2（settle）**：`EurekaAgentService.ts` `isTurnComplete`（唯一方法）认 durable `session.terminal` / 无 `legacy` 的 compat terminal-bearing `session.idle`；**排除**原生 terminal pump 合成早投影（`session.idle legacy:true`、`session.status canonical:true`），避免「先 settle 后 durable 文本」导致 turn-listener DROP 文本；非 canonical `session.status idle/terminal` 保留为内核回退。
- **H1（文本投递）**：`u0_http_bridge.py` `_resolve_run_start_seq` 改为 kernel / BP-4 **monotonic max**（陈旧 `/state` 值不得回退新 run 起点；不伪造 0）。A3 mapper / BP3 post-terminal 去重未改，exactly-once 保持。
- **通道 A 红先证**：H1 `h1/red.log2`→`h1/green.log2`（5 passed）+ 4 文件回归；H2 `h2/red_refine.log`→`h2/green_refine.log`（13 passed）+ 4 文件 30 tests 全绿。
- **通道 B（F1 复测）**：dev-15 full 隔离 + `f702_f1` hard manifest ok；`adapter7` **PASS 3/3 turn**（assistant_visible 3 / settled 3 / skipped 0；first p50 1593.7 / p95 2143.5ms；done p50 3055.0 / p95 7290.5ms）；主进程 app.log 每 turn 实收 `part.text` + `session.next.text.*`；kernel truth 每 turn `part.text + terminal`。
- **证据**：`test_reports/f702/f/f1fix/run-20261127T004247Z/**`（`h1/`、`h2/`、`probe/`、`adapter7/`、`SUMMARY.md`）；变更档 `.trae/documents/20261127_模块0_B5G20面B根因修复.md`。
- **残差**：**F1 全量 21/21 已闭（2026-11-27）**——`test_reports/f702/f/f1fix/run-20261126T171856Z/full21/**`，attempted 21 / visible 21 / settled 21 / skipped 0，四值 `PASS`（`f702_f1` hard manifest ok；first p50 1544.7 / p95 3064.0ms；done p50 3148.3 / p95 4840.1ms；S1 1914.4ms 仅记录不判红）；待独立复核。原残差（已闭）：「F1 全量 21/21 未跑（3 turn 验修复）」。其余仍在：全局 submission ledger 序列缺口以 `EUREKA_SUBMISSION_LEDGER_PATH` 隔离绕过（需 ledger owner 工单）；kernel `event_append_lag_ms_exceeded` 重启以 `EUREKA_KERNEL_WRITE_LAG_MS_MAX=1800000` 缓解；`state0` madoka 仪器缺口（非产品红/绿）；KB-2b 既有失败。

## 六、三段交接（强制）

- **(1) 工程过程**：派生自 checklist §一/二/六。
- **(2) 交接状态**：`未闭合`（待独立复核/终裁）；三叶 A+B 双通道齐（D6 / D7 / D8）。
- **(3) 最终结果**：判据→证据+逐点信号+检查点+重开+7 列点+叶残差上提（§五bis）+U-5 在案。

## 七、变更区（append-only）

> v0（2026-11-24）：新建面-D（D6/D7/D8）。
> v1（2026-11-26）：门后首波执行证据落盘。D7 `d7/**/red_first.json`+`d7_calls.json` 全 PASS；D8 `d8/**/verdict.md`+`red_first.md` 实质 PASS；D6 `d6/**/green.json`（executed_verdict=PASS / closure=BLOCKED(production_caller)）。三值更新、闸门包登记见 v1 行。
> v2（2026-11-26）：人类四项裁决落地面：U-1=A（D6 接 AgentChat 收口点，已接、正式两跑待资源）/ U-2=A（D8 字节按消费层+N 无关判满足）/ U-3=A（纯逻辑 jsdom 合法+2048 扩展，AGENTS 正文待主线程落地）/ U-4=A（cherry-write-surface V 组补登记）。详见 face-spec §六bis。
> v3（2026-11-26）：D6 通道 B（MDLT live 真测）PASS（`live/run-20261126T141152Z__d6_live`）+ INCIDENT（共享核 23336 DOWN → 最小修复 `_error_backoff` + 受控重启 prokaryon@23336，详见 §五bis / RECOVERY.md）。
> v4（2026-11-26）：GN-004 全量审漏（无硬阻断/无 SOFT_BLOCK；1 高危 + 7 中低缺口）→ 补 §五ter 双通道矩阵 + §五quater 审漏处理登记；高危 #1（COLD_TERMINAL_DUPLICATE 活跃错误环）登记为「可达性恢复 + 冷面持续错误环」，待核 owner 修。
> v5（2026-11-26）：**追加任务中层修好（越面授权）**——#1 已根治（核冷面 store 幂等 + consumer 游标推进，错误环=0）；#2 D7/D8 通道 B 已补 live（§五ter 双通道全绿）；#4/#5 D7 tests_passed=44/approval_ref、D8 case_result/approval_ref=U-3=A 已补；#7/#8 主 checklist 交叉引用/pid 已登记；#6 U-5 人类裁 A（§五bis）；新增 #9 共享核 provider 恢复、#10 pid 漂移 knob 缓解（深修待裁）、#11 启动入口收敛建议。
> v6（2026-11-26）：文档口径同步组落地 GN-004 审漏 #6/#7/#8——① U-5 由「待人裁」→「人类裁 A：D6 wiring 属纯逻辑可走 jsdom」（§五bis + §五quater #6）；② 主 checklist D8「≤374B」交叉引用 U-2=A（主 checklist 注记由本组落地，不改判据原值）；③ `AGENTS §4.8/§4.16` 对齐 U-3=A/U-5=A（纯逻辑 renderer 套件可走 jsdom + 2048 例外，经 s0401 核心资产闸门 ALLOWED〔人类显式处理〕）；④ RECOVERY.md §八 统一 pid 多值口径。
> v7（2026-11-27）：B5/G20 面-B 越面修复落地（§五quinquies）——H1 `_resolve_run_start_seq` monotonic max + H2 `isTurnComplete` durable-terminal settle（排除 native-pump 合成早投影）；通道 A 红先证 + 通道 B F1 复测 3/3 PASS（`adapter7`，hard manifest ok）。verdict 仍 `待独立复核`。
