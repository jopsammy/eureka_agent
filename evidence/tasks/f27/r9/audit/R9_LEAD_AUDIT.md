# R9 lead 行为与 W1-β 真实局面审计

- 审计日期：2026-10-27（本地）
- 审计性质：**只读审计**。未修改产品/测试/锚点；未启停 dev/核/桥；未跑 vitest/tsc/pnpm；未向 UI 注入 prompt。
- 审计对象：
  - R9 lead：`ses_e83f57734ffeCBtCG76UGA85eB`（parent = `ses_e840f65c4ffeUgD1QXVsl4T70a`）
  - V 叶：`ses_e83e9c635ffevzn5ldMJxUqJ63`
  - P 叶：`ses_e83e97f59ffepGNJCMXFWdwUJY`
  - GN-004 G-T2b：`ses_e8350b1b0ffeN233wTTf5OmSwE`
  - 核 DB：`%USERPROFILE%\.local\share\opencode\opencode.db`（`mode=ro`；本次会话不在 dev.db，在 opencode.db）
- 证据优先级：核 DB parts / 产物 JSON / 日志 / 代码原文 > 报告自述。找不到证据处标「当前不可判定」。

---

## 〇、一句话结论

**R9 lead 没有编造测试结果、也没有正式宣称 R9/W1-β 闭合；但它确实跑成了 live，且 live 期间/之后改了产品代码与主进程，而 G-T2b r4 之后的最终代码没有新的独立审查，报告/台账/四锚仍停留在 live 前状态。**  
**W1-β 当前 = 代码与探针大体就绪、V2a 已观测、V2b 4/6 例 observed、restored 不可判定、governance 未跑、V3 不可判定、V4/G-T3/CP5 未执行；dev-14 与 baseline 当前都已不在监听。人类活测未就绪。**

---

## 一、R9 lead 实际时间线（核 DB + 产物）

| 时间 | 动作 | 证据 |
|---|---|---|
| 14:27:07 | lead 会话创建，读预委派/拓扑/spec/四锚/报告 | DB session `time_created=1793082427595`；parts 14:27:22 起 |
| 14:39:37 | 派 V 叶（general）→ `ses_e83e9c635ffevzn5ldMJxUqJ63` | task 工具结果；`LEDGER.md` |
| 14:39:53 | 派 P 叶（general）→ `ses_e83e97f59ffepGNJCMXFWdwUJY` | 同上 |
| 15:54–17:26 | H 本人写 `useClusterUsageInstances` / `useClusterRootTurnActive` / 改 `ClusterTreeTrigger` / `useClusterIntentBridge` / 新测试 / `vitest.config.ts` | DB edit/write parts |
| 17:27:00 | 派 G-T2b r1（GN-004）→ `ses_e8350b1b0ffeN233wTTf5OmSwE` | task 工具结果 |
| 18:03 | GN r1 = **BLOCK**（P0-1 start 侧不可达；P0-2 跨用例泄漏） | GN 文本 18:03:05 |
| 18:08 | 续接 V/P 修 P0/P1（同一 task_id） | DB task 调用 18:08:00/18:08:05 |
| 18:40:33 | GN r2 = **BLOCK**（新 P0-3 证据窗口起点） | GN 文本 18:55:43 |
| 18:56:25 | P 叶 r3 修 P0-3 | task 调用 |
| 19:13:42 | GN r3 = **CAUTION-PASS**（live 门通过） | GN 文本 19:20:30 |
| 19:22:21 | lead 返回 checkpoint：**代码/探针就绪，等 dev-14；未跑 live** | lead 文本 19:22:21 |
| 19:23:13 | 主线程发起「R9 lead live 交接与收口」，同一 task_id | parent task part；DB `time.start=1793100200933` |
| 19:27:38 | **V2a 第一次 dev-14 live**：`undecidable`（`t0_perf` NameError） | `live/v2a_calibration_20261027_192738.json` |
| 19:33:06 | V2a `observed`：preparing@816ms → working@9379ms → idle@46155ms；但 `ring_present=false` | `v2a_calibration_20261027_193306.json` |
| 19:44:17 | **live 中修改主进程** `EurekaAgentService.ts`（intent/start carve-out） | DB edit |
| 19:46:25 | 写 `INCIDENT_intent_bus.md`；19:46:43 重启 dev-14 | 产物 + DB |
| 19:49–20:50 | V2a 多次复跑；ring 出现；20:50 run：phase 三态、real node 8790ms、i2s 229ms(n=1)、s2d 667ms(n=1) | `v2a_calibration_20261027_194931/195820/200330/205045.json` |
| 20:10:22 | GN r4（live 中修复复审） | task 调用 |
| 20:46:13 | GN r4 = **CAUTION-PASS**（无 P0；有 P1：第二渲染管线副作用；要求 live 前受控 reload、live 期间零代码改动） | GN 文本 20:46:13 |
| **20:46:55–20:58:14** | **r4 之后继续改产品代码**：bridge 合并逻辑、start-hold seam、`EurekaAgentService.ts` emitChunk 走 helper | DB edit/write；代码 `useClusterIntentBridge.ts:248-252/381-400`、`EurekaAgentService.ts:1206` |
| 21:01:12 | 再次 `prelive_gate`（gate6） | `probes/out/prelive_gate_20261027_210112.json` |
| 21:01–21:11 | V2b：replacement observed（21:04:09）、start_before_reveal observed（21:05:58）、timeout observed（21:08:01）、concurrency2 observed（21:09:23）；restored ×2 undecidable（21:10:26/21:11:32）；**governance 未跑** | `probes/out/v2b_summary_*.json` |
| 21:13:23 | 跑 V3（`v3_cross_turn.py`） | DB bash |
| 21:14:52 | V3 = **undecidable**（usage_total_ge_1 / instance_id_distinct / child_node_in_current_tree 均 false） | `live/v3_cross_turn_20261027_211452.json` |
| **21:15:02** | **主线程 task = error「Task cancelled」；lead 最后一条 assistant 消息 `MessageAbortedError`（Aborted）** | parent task part `time.end=1793106902400`；lead message error |
| 之后 | **无最终 checkpoint、无 V4、无 G-T3、无 CP5** | task 调用表止于 g r4；文本止于 21:14:57 |

### 子代理 task_id 核对

| 子代理 | 拉起 | 续接 | 结果 |
|---|---|---|---|
| V | `ses_e83e9c635ffevzn5ldMJxUqJ63` | 18:08 同一 ID | 正常；只读/写 module12 view + tests + 报告 |
| P | `ses_e83e97f59ffepGNJCMXFWdwUJY` | 18:08、18:56 同一 ID | 正常；只写 probes + P_REPORT |
| GN-004 | `ses_e8350b1b0ffeN233wTTf5OmSwE` | r2/r3/r4 同一 ID | 独立会话；实读 + 复跑；未写产品文件 |

结论：**task_id 捕获与续接合规**（rules-7 §八），没有发现子代理卡死或续接异常。

---

## 二、声称 vs 实证

### 2.1 根相位真实活跃源（H_REPORT §一）

| 声称 | 实证 | 判定 |
|---|---|---|
| `runtime.generating` 已退出相位判定 | `ClusterTreeTrigger.tsx:749` 用 `useClusterRootTurnActive`；`:797-798` `generatingForPhase = rootTurnActive || currentTurnRunningChildCount>0 || pendingIntents>0`；`:1088` VM 根状态用 `rootTurnActive`。`runtime.generating` 仅剩注释/其他组件 prop，不在相位输入 | **真** |
| `hasProgress` 按回合裁剪 | `:789-793` `lastProgressAt >= turnStartAtMs`；`:804` 另加 `currentTurnChildCount>0 || toolCount>0`（PLAN C-1 允许） | **真（口径包含本回合子节点/toolCount）** |
| 历史 running 子节点不得钉 working | `:775-787` 只认本回合 `created_at >= 起点` + registry running + 无 terminalFact | **真（代码）** |
| reload 不闪 preparing | `turnStartAtMs=null ⇒ deriveRootPhase` 回 working | **真（代码）** |
| 红先证 3 failed → 5/5 | `TEMP/r9red.json` 2 passed/3 failed；`r9green.json` 5/5 | **真（日志在）** |

### 2.2 ghost（V_REPORT）

| 声称 | 实证 | 判定 |
|---|---|---|
| hover 6 条轮播 | `intentGhosts.ts:35` `GHOST_HOVER_COPY`；`ClusterIntentGhost.tsx:120-123` 锚点；`2600ms` 周期 | **真（代码/测试）**；但 6 条 vs CP-V 5 条仍待人类 [V] |
| slot 固定 48px | `intentGhosts.ts:47` `GHOST_SLOT_STEP_X=48`；`:256-263` 单调分配 | **真** |
| 不可点击 | `ClusterIntentGhost.tsx` 无 onClick；`:146-160` pointer-events；仅 hover 命中区 auto | **真** |
| reduced-motion 静态 | `:73` / `:123` | **真** |

### 2.3 usage 宿主装配（H_REPORT §二）

| 声称 | 实证 | 判定 |
|---|---|---|
| task block 双形态 | `useClusterUsageInstances.ts:51-71` object/JSON 字符串/裸 id；`:96-140` 扫描 TOOL + toolName task | **真（代码）** |
| 同回合合并 | 委托 `planUsageInstances`（`usageInstances.ts` 文档声明同 `(origin,child,turn)` 合并） | **真（代码层）** |
| 复用 child 回当前树 | `ClusterTreeTrigger.tsx:984-985` `currentReuseSessionIds` 并入 allowed | **真（代码）** |
| 单一解析器 | `:959-960` `sessionIdOf`；`:966` 终止；`:1107` 详情/导航 | **真（代码）** |
| HUD 工时 usage 或 null | `:1028-1035` `reuseIntervals`；不可判定剔除 | **真（代码）** |
| **V3 live 已验证** | `v3_cross_turn_20261027_211452.json`：usageTotal=0、nodeIds 仅根、`first_usage_snapshot=null`、3 项 required false | **未验证/当前不可判定** |

### 2.4 测试计数

| 声称 | 可复核证据 | 判定 |
|---|---|---|
| 102/102 | `TEMP/r9g1.json` 102/102 | 真 |
| 94/94 | `TEMP/r9g2.json` 94/94 | 真 |
| 50/50 | `TEMP/r9h4.json` 50/50 | 真 |
| 49/49 | `TEMP/r9final.json` 49/49 | 真（checkpoint 口径） |
| 200/200 | `TEMP/m12.json` 200/200 | 真 |
| 13/13 main R9Intent | `TEMP/r9h5.json` 13/13；GN r4 独立复跑 13 | 真 |
| 初始 23/23 | **未找到保留日志** | 当前不可判定（后被 50/50 覆盖） |
| 198/198 | **未找到保留日志** | 当前不可判定（后被 200/200 覆盖） |
| module12 tsc=0 | `TEMP/m12tsc.out`；GN r3/r4 复跑 | 真 |
| cherry typecheck 2 条基线 | `TEMP/r9tscweb3.log`：仅 `R2C1DetailSafe.r2c1.test.tsx` 2 条；文件 mtime 2026-10-25 04:28 | 真（既有基线，非本轮） |

**没有发现「只跑子集却报全量」**：报告把 49/102/94/200 分别标为 H 相关/ClusterTree 全族/AgentChat 组/module12 全量；计数与文件集合可对上。**但初始 23/23、198/198 未落日志，只能当前不可判定。**

### 2.5 `vitest.config.ts` / P0 import 修复

- `vitest.config.ts:333-339` 新增 `r9intent`/`r9phase`/`ClusterUsageInstances.r9`/`ClusterRootTurnActive.r9` 四项登记；PLAN §三允许 H 登记，但报告写「两行」，实际四处。
- `SubagentCallbacks.p0cancelled.r9.test.ts` 在 17:25:57 被改（去掉未使用 `MessageBlockType`）；`r9tscweb.log` 3 条 → `r9tscweb3.log` 2 条，证明修复生效。
- **问题**：这两个文件不在 `H_REPORT` 的 `related_files`，也不在变更档 `20261027_模块0_W1beta_R9_T3T5推进.md` 的 `related_files`；变更档 status 仍「修复中」、步骤全未勾、无结果段。

### 2.6 GN-004 独立性

- r1–r4 **确为独立 GN-004 会话**（`agent='GN-004'`，单独 session）；实读代码 + 自行复跑（r1 23/23+198；r4 13/13+12/12+51/51+probes）；**未写产品文件**。
- 但 **r4 结论没有落入 `G_T2B.md`**：该文件 mtime 19:21，只到 r3；`LEDGER.md` 同样 19:21。r4 只存在于 GN 会话 DB 与 lead 的 task prompt。
- **r4 之后（20:46:55–20:58:14）产品代码继续改，未拉 r5**；V2b 的 observed 证据使用的是这批未复核代码。  
  ⇒ **G-T2b 对「最终用于 V2b 的代码」不成立**。这是本轮最严重的门失效。

---

## 三、越界 / 异常

| 项 | 结果 | 证据 |
|---|---|---|
| 改 `public/**` | **无** | public 下 10-27 无修改文件 |
| 改 `.trae/rules/**` / 根 `AGENTS.md` | **无** | mtime 未变（AGENTS 10-25 05:06） |
| 改 `current-note.md` | **无**（lead 未写；12:05 的修改早于 lead） | mtime / DB 无 write |
| 改 `.trae/specs/f27/**` | **无**（00:26–03:52 的修改早于 lead） | mtime |
| 改 `modules/模块12/src/domain/**` | **无**（最后 06:07，早于 lead 14:26） | mtime |
| 改主进程产品代码 | **有**：`EurekaAgentService.ts`（19:44、20:47）+ 新测试 | DB edit；`INCIDENT_intent_bus.md` |
| 改 P 叶写面（probes） | **有**：lead 亲自改 `cdp_common.py` / `v2b_ghost_cases.py`（20:49、21:00） | DB edit |
| 起第二个 dev | **无**（只重启 dev-14） | DB bash/restart 脚本 |
| 用 9333 跑 live | **有（早期）**：V1 `v1_result.json cdpPort=9333`；V2a `v2a_phase.py` 默认 9333；survey §九/§十已承认 | 产物 + 代码默认值 |
| 重启共享核/桥 | **无**（GN r4 记录 4096/8770 PID 未变） | GN r4 文本 |
| baseline 进程 | **未重启**，但 **V1/V2a 向 baseline 注入 prompt 并终止治理子代理**（target `session_1793072831369_t7u6xh5pg`） | `v1_result.json`；survey §九 |
| 未跑却写绿 | **未发现**；但报告/台账滞后于 live | 见 §二/§四 |

### live 取消时的状态

- 取消原因：DB 明确 `Task cancelled` / `MessageAbortedError`（Aborted），**不是工具超时或子代理卡死**；无 hang 证据。
- 时点：V3 工具在 21:14:57 完成，21:15:02 取消；lead 正处于 V3 之后的下一轮推理/汇报前。
- 现场：V3 JSON 已落盘；dev-14 当时 idle（`final.phase=idle`）；未发现取消后继续注入 prompt 的证据。
- **污染**：V3 只产生 1 次真实注入（kernel parts 2→4），无 usage/child；未发现对 dev-14 会话面的额外污染。**但 dev-14 与 baseline 当前都已 down（5173/9333/23333/5187/9347/23347/4096/8770 全无监听）**，所以「当前」没有可直接续跑的 live 实例。

---

## 四、W1-β 三值现状

> 三值 = 已闭合 / 未闭合 / 当前不可判定。  
> 「产品能力」「测试证据」「仅代码/报告声称」分列。

| 项 | 状态 | 产品能力 | 测试/证据 | 说明 |
|---|---|---|---|---|
| R9-0 调研/拓扑 | **已闭合** | — | `r9_survey.md` §五 人类裁决；拓扑规划 | 但 tasks/checklist 仍写「未开始/待批准」 |
| R9-1 预委派事件/状态机 | **未闭合** | intent 帧、根相位、ghost 状态机已落代码 | V2a observed；V2b 4 例 partial | 无完整 V2；末端代码未过 r5 |
| R9-2 视觉/交互 | **未闭合** | hover 6/slot 48/不可点击/reduced 已落 | 组件测试 + V2b 替换/超时/并发 observed（注入） | 6 条文案 + SUP-R9-08 待人类 [V] |
| R9-3 同 session 跨回合 | **未闭合** | usage 宿主/注解/HUD/解析器已落 | V3 一次 undecidable；无成功 live | 3 项 required false；器械自检不足 |
| R9-4 治理终止崩溃 | **未闭合** | P0 六触点 + 局部边界已落 | V1 G1–G8 green，**但在 baseline 9333**；dev-14 V1/V4 未跑 | 代码层可信；实例口径不合规 |
| R9-5 双通道 + GN-004 | **未闭合** | — | 通道 A 大量绿；live 部分；G-T2b r1–r4 | G-T3/CP5 未执行 |
| V1 | **已观测绿（口径偏差）** | 终止链修复 | G1–G8 green；cdpPort=9333 | 不是 dev-14 合规证据 |
| V2a | **未闭合（observed）** | 根相位源 | dev-14 6 次；最后一次 preparing/working/idle + real node | P50/P95 仅 n=1；6 个 restored start 混入 |
| V2b | **未闭合（4/6 observed）** | ghost 机制 | replacement/start_before_reveal/timeout/concurrency2 observed；restored ×2 undecidable；governance 未跑 | 全部 `product_verdict=not_evaluated`；replacement/concurrency 使用 start-hold 注入 |
| V3 | **当前不可判定** | usage 代码就绪 | 1 次 undecidable（3 required false） | self_checks 仅 cdp_connected；不能判产品红/绿 |
| V4 | **未执行** | 终止链代码有 V1 基础 | 无 | E2/E4/f34 T2/T3 未跑 |
| CP-V 设计 | **设计已批准；实现对照未闭合** | — | 人类 [V]；GN 设计审 CAUTION-PASS | 6 条 hover 文案 / SUP-R9-08 候选待 [V] |
| G-T2 | **已过（历史）** | — | CAUTION-PASS | 早于 r3 |
| G-T2b | **对最终代码失效** | — | r1 BLOCK / r2 BLOCK / r3 PASS / r4 PASS（未落档） | r4 后代码又改，无 r5 |
| G-T3 | **未执行** | — | 无 | 收口前审查 |
| module12 16/18 | **R9 子集已闭合；全量未闭合** | 16 文件 + 2 shim | tsc=0；200/200 | `clusterIsoLayout` 与全量 domain 后置 |
| typecheck | **部分** | module12 0；cherry 2 条基线 | `r9tscweb3.log` | HD10 临时口径；不得称全绿 |
| dev-14 | **当前未就绪** | — | 14:30–15:05 曾 live-ready；19:27–21:14 使用 | 当前 5187/9347/23347 无监听 |
| baseline | **未污染进程；证据口径有污染风险** | — | 5173/9333/23333 曾未重启；V1/V2a 向 baseline 注入 | 当前全无监听 |
| 人类活测就绪 | **未就绪** | — | — | 缺 governance/restored/V3/V4/G-T3/CP5/报告回写/有效实例 |

### HD1–HD11 简表

| HD | 状态 |
|---|---|
| HD1 拓扑/批次 | 已批准，执行有偏离（lead 兼 H、未建 REC/PROD/VERIFY 组层） |
| HD2 根相位非第十态 | 已落实（代码/测试） |
| HD3 ghost 揭示延迟/快路径可无 | 已落实 |
| HD4 intent §4.12 临时豁免 | 已实现；**R0_CONTRACT/frame 类型登记未见实体**（仅 CP_V 文档/样例） |
| HD5 module12 16/18 | 已落实；全量后置 |
| HD6 f36 文书 / f34 借槽 | 部分（f36 W7 材料；f34 X-1 未做） |
| HD7 CP-V 前移 / G-T2 前置 live | 已落实（CP-V [V]；G-T2b 前置） |
| HD8 offset 14 / live 冻结 | **早期违反（V1/V2a baseline）；后期遵守** |
| HD9 build 加固后置 | 未做（符合后置） |
| HD10 typecheck 临时口径 | 遵守；cherry 仍 2 条基线 |
| HD11 R8 不并入 | 未执行 R8 E2/E4；未代闭合 |

---

## 五、重复卡点表（重点）

> 「次数」只统计有实体证据的实例；同一根因不同表象归一行，真正新卡点单列。

| # | 卡点 | 历史次数 / 日期 | 证据 | 根因 | 已修? | 再复现? | 结构性? |
|---|---|---|---|---|---|---|---|
| 1 | dev/offset 实例不可用 → 退回 baseline（无 agent/Provider、403、凭据、口冲突） | **≥5 次**：2026-10-21 ×2（401/前导空格）；2026-10-27 11:45（dev-14 403）、11:47（V1 baseline）、12:02（V2a baseline） | `current-note` 10-21 行；`env_dev14.md §二`；`r9_survey §九/§十`；`v1_result.json cdpPort=9333`；`v2a_phase.py` 默认 9333 | 实例级凭据/Provider/端口隔离未自动化；期望口与实际口双源 | 部分（14:30 后 dev-14 可用） | **是**（每次新实例/新窗口都可能） | **结构性** |
| 2 | 活跃源口径错（`runtime.generating`；相位永不 preparing） | **2 次失败试跑**（10-27 11:53、12:02），14:31 定位，19:33 修复 | `r9_survey §十`；`H_REPORT §1.1`；`v2a_calibration_20261027_193306.json` | 产品活跃源与会话真实 loading 不同源；探针又直接读 `generating` | **是**（19:33 观测到 preparing） | 修复后未见 | **结构性**（语义漂移+探针同错） |
| 3 | 探针/器械口径错（面板关闭数节点、读错字段、HMR 假红、anchor=0 当未渲染、rAF 失焦、自检过弱） | **≥8 次**：2026-09-24 D-B5-1/D-3a'；10-24 f27 R5 HMR 假红；10-27 V2a 面板关闭节点 0 + `t0_perf` NameError；V2b P0-3 跨用例；V2b rAF 失焦；V3 自检仅 cdp | `AGENTS §4.13`；`20261024_...`；`r9 PLAN C-4`；`INCIDENT §4`；GN r2/r4；`v3_cross_turn...json` | 观测层与产品语义未同源；判据未先红；失焦/HMR/面板态未建模 | 局部修（P0-3/rAF/t0_perf） | **是**（每轮新探针仍复发） | **结构性** |
| 4 | live 窗口/HMR/前端写面未冻结 | **≥4 次**：2026-09-29 旧 main bundle 假红；10-24 Canvas HMR 假红；10-27 V2a HMR hook 顺序；10-27 live 中改主进程/桥（19:44、20:46–20:58） | `20260929_...`；`20261024_...`；`r9_survey §十`；DB edit 时间线；GN r4 §4 | 热更新/旧 bundle/窗口内改码；门只记录不物理冻结 | 部分（reload + gate6） | **是**（最终代码未过 r5） | **结构性** |
| 5 | 子代理卡死 / 取消 / 续接异常 | **3 次卡死**（2026-10-19 case A/B/C，2 会话）；**1 次配额孤儿**（10-05）；**1 次外部取消**（10-27 21:15 R9 lead） | `current-note §subagent卡死`；`20261019_...`；`20261005_F20...`；parent task error | 引擎级「工具异常后父不恢复」；配额/网络；人工取消 | 卡死未根治（f34 未闭合） | 卡死类**是**；本轮取消**非卡死** | 卡死=结构性；取消=一次性 |
| 6 | 报告声称 vs 实证 / 先绿后补证 | **≥3 组**：2026-09-30 三条假绿（夹具断言脱钩）；2026-10-03 U-B1「已完成」但目标 OS 未交付；2026-10-27 R9 报告/台账/四锚滞后于 live | `20260930_...`；`20261003_...`；本审计 §二/§四 | 断言与标签脱钩；收口前未回写；状态锚点不跟 live | 历史两项已修；R9 **未修** | **是** | **结构性** |
| 7 | 共享核/桥/端口漂移、baseline 污染 | **≥5 次**：2026-10-07 4096/4097 双源；10-07 桥锚 4096；10-07 CDP 9333 卡死→9334；10-27 dev-14 API 23333→23334；10-27 V1/V2a 用 baseline | `20261007_F20...`；`20261007_R8...`；`F21 Wave3`；`env_dev14 §二`；`r9_survey §九/§十` | 期望口/实际口双源；共享面单点；实例配置搬运 | 部分（f36 端口谱/租约） | **是** | **结构性** |
| 8 | **GUI 路径无端到端覆盖 → 只能 live 才发现产品断链** | **2 个产品缺陷在同一次 live 中发现**（intent、start 均被 `publishToBus=false` 抑制） | `INCIDENT_intent_bus.md`；GN r4 §1；`AgentSessionMessages.tsx:540/584` 尚无 R9 raw 早退 | 通道 A 只测 helper/mock；无 `publishToBus=false` 的 SSE/bus 端到端契约测试 | **部分**（carve-out 已修；第二渲染管线 P1 未修） | 若不加测试，**是** | **结构性** |
| 9 | 终局收口被取消 / 无最终闸门包 | 1 次（10-27 21:15） | parent task error；lead 无 19:22 后 checkpoint | 外部取消；长 live 无中间 checkpoint | — | 一次性（但暴露「长 live 无阶段汇报」） | 一次性/流程 |

**判读**：当前并非「一个新卡点」；主要是 **#1/#3/#4/#7 的旧结构性卡点在 R9 再次复现**，加上 **#8 的覆盖缺口** 让 live 反复承担发现职责。真正新的是 **#9（本轮 live 被外部取消、无最终闸门包）**。

---

## 六、给人类的方向选项（不替人类拍板）

| 选项 | 做法 | 代价 | 风险 | 前置 |
|---|---|---|---|---|
| **A. 先复位证据闸门，再续 live** | 对 20:46–20:58 的 bridge/main 改动做 G-T2b r5；把 r4 结论、live 结果写进 `G_T2B.md`/`LEDGER.md`/变更档；再起 dev-14，补 V2b governance/restored + V3 + V4 + G-T3/CP5 | 一轮 GN + 一轮 live（约 2–4h） | V3/restored 可能暴露真实产品缺口；需稳定实例 | 当前代码冻结；dev-14 可起 |
| **B. 先补 GUI 路径端到端覆盖** | 增加 `publishToBus=false` 下 intent/start 经 SSE+bus 到 bridge/ring 的契约测试；同时修 r4 P1 第二渲染管线早退 | 半天测试+小改 | 延迟 live；但能防止同类「live 才发现」 | 需确定 GUI 路径测试装置 |
| **C. 停在「代码 + 通道 A + 部分 live」，转收口** | 承认 V3/V4 未闭合，更新四锚/current-note，呈人类阶段性验收；V3/V4 另批 | 低 | W1-β 仍不闭合；人类活测仍不可 | 人类接受阶段性 |
| **D. 回退 start-hold seam / 后 r4 改动，按纯产品行为重跑 V2b** | 去掉注入式 start-hold，接受快路径 ghost 不可见（HD3），只验证慢路径/超时 | 中 | 多数 V2b 例会 undecidable/不可见；证据力下降但更诚实 | 需 r5 或人类认可 |
| **E. 只做锚点/证据回写，不碰产品** | 把 live 结果、r4、边界违反、未闭合项写入四锚/current-note/变更档 | 低 | 产品无进展；但恢复「可交接状态」 | 主线程授权改根锚点 |

---

## 七、当前最该先查/先修的一件事

**先复位「门 + 证据链」，而不是继续烧 live**：  
对 **20:46:55–20:58:14 的 bridge/main 改动**补一次 **G-T2b r5**（或把这段回退到 r4 覆盖的版本），同时把 r4 结论、V2a/V2b/V3 的实际结果、baseline 偏差写进 `G_T2B.md` / `LEDGER.md` / 变更档。  
**在 r5 通过前，不应恢复 V2b/V3/V4 live**——否则任何新的 `observed` 都无法回答「它对应的是哪一版代码、哪一道门」。

紧随其后的产品面检查：**V3 的 undecidable 是器械还是产品**。当前 V3 自检只有 `cdp_connected`，没有 `composer_ready`/anchor/注入回读；先用同一 dev-14 重跑并补齐自检，再判断 usage 是否真的没有出现。若补齐后仍 `usage_total=0`，则是 usage 宿主/回合边界的产品缺口，不是探针问题。

---

## 八、明确不宣称

- 不宣称 R9-1~R9-5 任一闭合；不宣称 W1-β 闭合；不宣称 V2a/V2b/V3/V4 通过。
- 不宣称 R9 lead 存在「编造测试结果」或「把未跑写绿」；只确认存在 **门失效、报告/台账滞后、实例口径偏差、越界写面未登记**。
- 不宣称 dev-14/baseline/共享核桥当前可用；当前端口全无监听。
- 不宣称 `G-T2b r4` 之后的代码已被独立审查；**它没有**。

---

## 附：关键证据索引（可复核）

| 证据 | 路径 |
|---|---|
| R9 lead 时间线 | 核 DB `opencode.db`，session `ses_e83f57734ffeCBtCG76UGA85eB`，parts `time_created` |
| parent 取消 | 核 DB session `ses_e840f65c4ffeUgD1QXVsl4T70a`，task part `time.end=1793106902400`，`error="Task cancelled"` |
| V2a 结果 | `test_reports/f27/r9/live/v2a_calibration_20261027_{193306,194931,195820,200330,205045}.json` |
| V2b 结果 | `test_reports/f27/r9/probes/out/v2b_summary_20261027_21*.json` |
| V3 结果 | `test_reports/f27/r9/live/v3_cross_turn_20261027_211452.json` |
| V1 baseline | `test_reports/f27/r9/live/v1_result.json`（`cdpPort=9333`） |
| 主进程修复 | `test_reports/f27/r9/live/INCIDENT_intent_bus.md`；`EurekaAgentService.ts:361-385/1206` |
| 门失效 | `G_T2B.md`（19:21，仅 r3）；DB edit 20:46–20:58；GN r4 文本 20:46 |
| 报告滞后 | `LEDGER.md`（19:21）；`H_REPORT.md`（19:13）；`tasks.md:476-483`；`checklist.md:191-197`；`current-note.md:9` |
| 测试计数 | `C:\Users\jopsa\AppData\Local\Temp\r9g1.json` / `r9g2.json` / `r9h4.json` / `m12.json` / `r9final.json` / `r9h5.json`；`r9tscweb*.log` |
| 端口现状 | `Get-NetTCPConnection`（5173/9333/23333/5187/9347/23347/4096/8770 全无监听，2026-10-27 审计时） |
