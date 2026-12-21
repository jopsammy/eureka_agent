---
timestamp: "2026-11-27"
role: "独立二次检查叶（只读审计）"
scope: "F702 面-D 渲染消费与集群树（04-render-consumption）D6/D7/D8 + B5/G20 渲染缺口"
mode: "只读；未跑测试 / 未起进程 / 未连端口 / 未改 cherry-renderer"
verdict_self: "未闭合（审计结论，不自称面级闭合）"
---

# 面-D 独立二次检查 · 渲染缺口与 D6/D7/D8（只读审计）

> 审计对象：`.eureka/specs/F702-kernel-potential-release/zhongda/04-render-consumption/**` 的 D6/D7/D8 + 人类所称「面-D 全完成（含 B5/G20 渲染缺口）」。**方法**：代码实证为主 + 既有证据文件复算；不重新执行任何装置。
> 关键问题：B5/G20 缺口「是否真修」；D6/D7/D8 是否真闭合；面-D 三值；对 F702 进人类活测的门影响（尤其 F1/H1/H2）。

---

## 一、B5/G20 渲染缺口「是否真修」（代码实证，最关键）

### 1.1 结论（一句话）

**用户可见层已真修，但「修在面-B，不在渲染器」**：H1 文本可见 / H2 completion settle 的根因在**桥 A3 run-scope** + **cherry 主进程 settle 判据**，两处代码修复均已在位；cherry **renderer W 组实质零改动**（`AiSdkToChunkAdapter.ts` / `AgentSessionMessages.tsx` 未被改以「补缺口」，而是被证伪为本来正确）。F1 端到端 live **21/21 PASS（assistant_visible 21 / settled 21 / skipped 0）**，且证据时效经核验确在修复之后。

### 1.2 逐环代码实证

| 环 | 断言 | 代码证据 | 判定 |
|---|---|---|---|
| 桥 delta 分类 | 新核 `part.text.delta` 已纳入可丢 delta 集 | `modules/模块0_核适配层/u0_http_bridge.py:2861-2867` `DELTA_EVENT_TYPES` 含 `part.text.delta` | ✅ 在位 |
| 桥 A3 文本映射 | `part.text` / 生命周期 → `session.next.text.{started,delta,ended}` | `u0_http_bridge.py:2925-3063` `_DurableTextMapper.map`（幂等 + 双形互斥 + ended 带全文） | ✅ 在位 |
| A3 投递门 | durable 文本仅在非 post-terminal 帧上映射 | `u0_http_bridge.py:8606-8613`（`_bp3_forward` 为真才 map） | ✅ 在位 |
| **H1 run-scope（真根因）** | 陈旧 `/state` 核值不得回退新 run 起点 | `u0_http_bridge.py:5946-5961` `_resolve_run_start_seq` = kernel/BP-4 **monotonic max**（任一 None 取另一个，皆 None→None，不伪造 0） | ✅ 已修 |
| 主进程映射 | `TYPE_MAPPERS` 认 `session.next.text.*` | `EurekaAgentService.ts:785-800`（`session.next.text.delta/started/ended` + `message.updated` 透传） | ✅ 在位 |
| **H2 settle（真根因）** | 认 durable 终止、排除原生 pump 合成早投影（避免先 settle 后 DROP 文本） | `EurekaAgentService.ts:2372-2401` `isTurnComplete`：`mirrorTerminalEventOf(event)!==null` 且非 `(session.idle legacy:true)` / `(session.status canonical:true)` 才 settle；非 canonical status 保留回退 | ✅ 已修 |
| 渲染物化 | text-start/delta/end → MAIN_TEXT 块；UNKNOWN 空块主动隐藏（空气泡抑制） | `renderer/.../aiCore/chunk/AiSdkToChunkAdapter.ts:204-274`；`AgentSessionMessages.tsx:840`（`UNKNOWN return false`） | ✅ 本来正确（W 组零改动） |
| 新会话 SSE 订阅时序 | 先订阅且等待建连成功，再下发 prompt（防首回合事件丢失） | `EurekaAgentService.ts:1299-1330`（`registerSessionRelay`+`subscribeTurn` → `await globalEventStream.waitUntilConnected` → `sendKernelPrompt`） | ✅ 在位 |

### 1.3 对「part.text / message.assistant 是否进 DELTA_EVENT_TYPES / TYPE_MAPPERS」的精确澄清（防误判）

- `part.text`（含 `.delta`）**由桥侧 A3 识别并翻译**，`DELTA_EVENT_TYPES` 认 `part.text.delta`；到达主进程时已是 `session.next.text.*`，故 `TYPE_MAPPERS` 只需认 `session.next.text.*`（已认）。**这是一条正确的分层认领，不是缺口。**
- `message.assistant` **未**进 `TYPE_MAPPERS`，且**按设计不需要**：`message.updated` 只做 record.id 透传（`mapMessageUpdated`），`message.assistant` 在主进程按文本源被丢弃——文本由 durable `part.text → A3 → session.next.text.*` 承载。**不得把「TYPE_MAPPERS 无 part.text/message.assistant 键」判为未修**（会被 21/21 PASS 直接反证）。

### 1.4 证据时效核验（排「改前假绿」）

- `full21` 证据内部 `generated_at = 2026-11-26T17:21:35+00:00`（= 本地 2026-11-27 01:21:35），`EurekaAgentService.ts` 最后修改 **01:12:07**、H2 green_refine **01:12:14**、H1 green **00:52:03**。⇒ **full21 确跑于两处产品修复之后**，非改前快照。目录名 `run-20261126T171856Z` 为 UTC，本地时标晚一天，无矛盾。
- Unit 红先证/回归齐：`EurekaAgentService.b5g20Settle.test.ts`（H2，含 legacy idle / canonical status / durable idle / durable terminal / status 回退 / step ended/failed）、`test_u0_bridge_b5g20_text_delivery.py`（H1，`--red-before` 消融为旧「kernel 优先」实现后断 A/B 转红，恢复后转绿 5 passed）。
- 通道 B：`f1fix/run-20261127T004247Z/adapter7` 3/3 PASS；`f1fix/run-20261126T171856Z/full21` **21/21 PASS**（hard manifest `manifest_ok=true`；主进程 app.log / kernel truth 双证据各 21×）。

> **措辞纠偏（重要）**：把「面-D 修复了渲染缺口」理解为「改了 renderer 修好」与代码不符。事实链是：先证伪 renderer（d5 `green_store_renderer` 帧级/store/live 等价 + `red_raw_vitest` 4 failed 证明判据非恒真）→ 真根因落面-B（H1/H2）→ 人类裁 A 授权面-D **越面修面-B**。**用户可见结果真修好；修点不在渲染器。**

---

## 二、D6 / D7 / D8 四值

> 三叶均为**通道 A + 通道 B 双通道 PASS**；但点级三值一律 `未闭合（待独立复核 / 人类终裁）`——**过程 PASS ≠ 点级闭合**（面红线：`BLOCKED/UNDECIDABLE` 不得写成 PASS；叶不自称面级/全局闭合）。

| 点 | 点级三值 | 通道 A（机械化） | 通道 B（MDLT live） | 四值 | 关键残差 |
|---|---|---|---|---|---|
| **D6** canonical 终态消费 | `未闭合`（待独立复核/终裁） | PASS `d6/run-20261126T120259Z`（GREEN 19/19 + RED 4/4；D6.1–D6.5 全 PASS；D6.5 生产 caller 静态命中） | PASS `d6/live/run-20261126T141152Z__d6_live`（真实核 terminal 25 字段→renderer 进 `succeeded` 非 settling；runId 门 `rejected_old_run`；12/14 漂移 fail-closed；`fastTerminal=4`） | **PASS** | `product_self_ingest=false`（R-D6-LIVE-2：产品自动触发 live 未观测，机制以权威 view 真实单例注入证；wiring 由 channel A 覆盖）；共享核终止即淘汰 finished session ⇒ 时窗外 `/state`→404（R-D6-LIVE-1）；jsdom 装置/2048 余量 ≈20.8MB |
| **D7** 集群树 BFS 无 256/2s 截断 | `未闭合`（待独立复核/终裁） | PASS `d7/channelA_fix/20261126T232342Z`（renderer-browser 44 passed，机器计数归一） | PASS `d7/live/run-20261126T233348Z__d7_live`（真实模型 depth2 深树；`collectChildSessionsToDepth` count==truth；`truncated=false`；forced 续采 chunks=2；事件→增量不重扫 root；DOM `data-delegation-depth` depth2） | **PASS** | 自动续采安全界 `maxChunks(8)×256`；无 parent 提示边沿走有界兜底全量 reload；上游单父 >1000 枚举上限；默认路径 `collectChildSessionsToDepth`（旧 `collectChildSessionsBfs` 仅在 `__eureka_subtree_legacy_bfs===true` 回退） |
| **D8** 收敛哨兵定向化 | `未闭合`（待独立复核/终裁） | PASS `d8/run-20261126T091932Z`（jsdom GREEN 19/19 + RED 4/4 + 回归 38；2048 例外 run PASS） | PASS `d8/live/run-20261126T154853Z__d8_live`（默认哨兵 `directed:1/fullTable:0`，真实 URL `/api/session/{sid}/state`；busy+静默不结、unreachable+静默不结、idle/terminal+静默可收；真实回合完成） | **PASS** | U-2=A 字节口径：消费层实测 1260B（单查询/N 无关）> 374B 核原生裸帧，记残差；D3 loading 守卫仍全表（交 messageThunk owner，非 5s 哨兵路径）；全量 web typecheck 未跑（属面-E） |

### 2.1 代码落点核对（非只看声明）

- **D6**：`renderer/src/services/subagent/subagentState.ts:346-1173` 存在 `mapCanonicalTerminal` / `observeCanonicalRun` / `ingestCanonicalTerminal` / `settleCanonicalTerminal` / `canonicalTerminalMetrics`（runId 门、`rejected_old_run`、`rejected_missing_run`、`rejected_stale_seq`、`parse_failed` fail-closed、`fastTerminal>0`）；生产 caller `AgentChat.tsx:275-292/554` `probeCanonicalTerminalIngest → subagentStateRegistry.ingestCanonicalTerminal`（真实既有 `getKernelSessionState` 通路，不新建 IPC）。wiring 测试 `canonicalTerminal.d6.wiring.test.ts` **实参与 real `AgentChat` 导出**（不挂载 React 树）。
- **D7**：`renderer/src/hooks/agents/useChildSessions.ts` 默认路径 `collectChildSessionsToDepth`（自定义 depth BFS/批量/增量）；`DEFAULT_SUBTREE_COLLECT_LIMIT=256` / `TIME_BUDGET=2000` 仅 legacy `collectChildSessionsBfs` 使用；新路径按 `resolveSubtreeCollectLimit()` + `maxChunks` 自动续采、已知 parent 走 `pullSubtree` 增量（root/无 parent 才兜底 reload）。
- **D8**：`renderer/src/services/messageStreaming/turnConvergenceSentinel.ts` 默认 **定向单会话**探针（`probeSessionBusy` 优先；全表 `probeKernel` 仅缺 `kernelSessionId`/显式注入回退）；D_ack/D_div/D_self/D_end 判据与阈值在案；`probeStats` directed/fullTable 可观测。
- 测试文件均实存：`canonicalTerminal.d6.test.ts`、`canonicalTerminal.d6.wiring.test.ts`、`useChildSessions.test.tsx`、`turnConvergenceSentinel.test.ts`、`turnConvergenceSentinel.d8Di…`。

---

## 三、面-D 面级三值

**面级三值 = `未闭合`（待独立复核 + 人类终裁）。**

- 面闭合判据（face-spec §三）= 原子全闭合 AND 接口按版本交付（canonical terminal / 子树契约 / busy）。**三叶 A+B 双通道均齐，但点级三值均为 `未闭合`** ⇒ 原子未全闭合 ⇒ 面级 `未闭合`；`CP-D-render` = `未闭合`。
- 锚点四处自述一致：`face-spec §七` / `face-tasks §三/§六` / `face-checklist §二/§三` / `F702-control-surface` 均记「D6/D7/D8 实质 PASS、未签收」。**无「面已签收」记录。**

### 3.1 对 F702 进人类活测的门影响（尤其 F1/H1/H2）

- **正面（关键）**：B5/G20（H1 文本可见 / H2 settle）修复**已解除 F1 的 `BLOCKED(ui_unreachable)`**——F1 端到端 21/21 PASS、`assistant_visible=21 / settled=21`。**渲染侧不再阻断 F1/H1/H2 的可达性采样**；面-E 的 F1 测量前置（UI 可达）由此具备。
- **仍未闭合（门仍在）**：面-D **点级/面级闭合与签收未发生**（待独立复核 + 人类终裁）；面-E（验收·残差·发行，含人类座签）在控制面仍 **`BLOCKED(core_dependency)`，等面-D 渲染全收口**。面-B/面-C 核心已收口（控制面 ✅），故当前 F702 人类活测的**渲染侧硬阻塞已转为「面-D 收尾/签收 + 面-E F1–F5 测量/残差/发行」**。
- 一句话：**F1/H1/H2 的技术可达性门已开（渲染缺口真修）**；**面-D 的「闭合/签收」门未开**（诚实记为未闭合，非技术红）。

---

## 四、假PASS / 缺口清单（如实登记）

1. **「人类称面-D 已全完成」与锚点不符（非假PASS，但需纠偏）**：四处锚点 + 控制面均记 D6/D7/D8 `未闭合（待独立复核/终裁）`、面级 `未闭合`、控制面 🔨「复核收尾·未签收」。执行/证据已齐 ≠ 已签收。不得以「人类口头已完成」替代签收记录。
2. **B5/G20 修点在面-B，不在渲染器**：renderer W 组零改动（文档与代码一致，非虚假）；若对外宣称「改了渲染器修好」即为事实性误述，须按「越面修面-B」表述。
3. **D6 产品自动触发 live 未取得**（`product_self_ingest=false`）：机制 PASS 靠「产品权威 `/state` view + 真实单例注入」+ channel A wiring；全 e2e 复验建议用「非即时淘汰专用核」。
4. **D8 字节不满足字面 ≤374B**（消费层 1260B）：经 U-2=A「消费层 + N 无关」判满足并记残差，**不是**字面达标。
5. **D7 仍有「无 parent 提示边沿走有界兜底全量 reload」**，及上游单父 >1000 枚举上限（非本面写面）；自动续采安全界 `maxChunks(8)×256`。
6. **D7 历史 `tests_passed=0` 口径**已由 channelA_fix 归一为 44（stdout 为准）；若引用旧 run 的 0 会误判。
7. **既有失败 `terminalFrame.test.ts` KB-2b**（baseline 复现，与本修无关）；**全局 submission ledger 序列缺口**以 `EUREKA_SUBMISSION_LEDGER_PATH` 隔离绕过、**kernel lag**以 `EUREKA_KERNEL_WRITE_LAG_MS_MAX` 缓解——均为环境/owner 残差，非本面产品码。
8. **未发现「红灯被压成 PASS」**：三叶均严格区分「执行 PASS / 点级未闭合」；B5/G20 的 21/21 有双证据（app.log + kernel truth）且时效在修复后，**无发现假绿**。

---

## 五、四值汇总 + 三段交接

| 对象 | 四值 | 依据 |
|---|---|---|
| B5/G20 渲染缺口（H1/H2） | **PASS（已修）** | 代码实证（桥 A3 + H1 max + H2 settle）+ unit 红先证/回归 + F1 21/21 live（post-fix） |
| D6 | **PASS（过程）** / 点级 `未闭合` | 通道 A 19/19+RED4/4；通道 B live PASS |
| D7 | **PASS（过程）** / 点级 `未闭合` | 通道 A 44；通道 B live PASS |
| D8 | **PASS（过程）** / 点级 `未闭合` | 通道 A 19+RED4；通道 B live PASS（U-2=A 字节口径） |
| 面-D 面级 | **未闭合** | 原子未全闭合（点级待复核）+ 待人类终裁 |
| 对 F702 人类活测门 | **渲染侧阻塞已解除**（F1/H1/H2 可达）；**面-D 签收门未开** | face-spec/checklist/control-surface + F1 21/21 |

- **(1) 工程过程**：显式召回 G0 → 读面-D 四锚（face-spec/tasks/checklist + control-surface + gate）→ 读 B5G20 两份变更档 → 代码实证（bridge DELTA/A3/`_resolve_run_start_seq`；主进程 TYPE_MAPPERS/`isTurnComplete`/订阅时序；renderer AiSdkToChunkAdapter/AgentSessionMessages/subagentState/turnConvergenceSentinel/useChildSessions/AgentChat）→ 复算 D6/D7/D8 verdict + F1 adapter7/full21 证据 → 时效核验。
- **(2) 交接状态**：`未闭合`（本审计结论；B5/G20 真修已证、D6/D7/D8 过程 PASS、面-D 待复核/终裁）。**未跑测试、未起进程、未连端口、未改 cherry-renderer。**
- **(3) 最终结果**：见上表；**B5/G20 = 真修（修在面-B）**；**D6/D7/D8 = PASS（过程，点级未闭合）**；**面-D = 未闭合（待独立复核 + 人类终裁）**；门影响 = F1/H1/H2 可达性已恢复，面-D 签收门仍未开。
