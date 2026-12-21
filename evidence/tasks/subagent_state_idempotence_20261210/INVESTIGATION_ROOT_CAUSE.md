# GUI/TUI subagent 运行态「非幂等」调查 · 根因包（group lead）

> timestamp: 2026-12-10 ~13:10（断面）
> investigation: `subagent_state_idempotence_20261210`
> role: 中层语义层（group lead）· 只读调查与取证；**本阶段未修改任何产品代码/测试/配置，未重启/未杀进程/未注入运行实例**
> method: G0（lelouch 元纪律）+ popper-sword（骨架六步）+ popper-sword-coding（coding 域适配）——本阶段止于「红先证设计 + 根因归因」，不做修复
> 对端性质：确定性机制（coding 域）——「事件流 → 状态投影 → UI 显示」；已过对端两问（内部决策点不可直接读出、其一致性声明不可直接采信）
> 证据源快照：核 HTTP `/session/{id}`（真值）+ 主进程日志 `app.2026-12-10.6.log`（12:39 起活跃实例 dev-default pid=40180，核 23336）+ 黑匣子环 `ring_*.json`（12:51–13:02）+ `agents.db`。
> **快照警告（重要）**：调查期间源码被其它工作流并发改动——`EurekaAgentService.ts` mtime **2026-12-10 12:57:54**（10599 行）、`AgentSessionMessages.tsx` mtime **12:25:23**（1267 行）、`subagentCallbacks.ts` mtime **12:38:18**。本包所有 file:line 均以 **2026-12-10 13:0x 当前磁盘**为准重新核对；叶报告（LEAF_A/LEAF_B）中 EurekaAgentService/AgentSessionMessages 的个别行号属 12:25–12:57 改动前快照，语义一致但行号已在本包重钉。**这同时意味着修复前必须先确认并发改动的落点（跨支线共享写面告警，见 §7）。**

---

## 1. 一句话全局判断

**直播运行态与刷新运行态非同源、且未被强制幂等**：**自然完成的 subagent 从不发射权威终态帧**（`subagent-terminal` 只在 stop/cascade 发射），其直播终态**唯一实时通道**是父会话 onChunk 上的 `subagent-finish` 帧（绑定父视图挂载+块配对，未配对即孤儿缓冲），一旦事件流断档/未订阅/未配对，registry 停在 `running/settling`（UI 持续「进行中」）；而刷新用「核 HTTP 真值 + `GetHistory` 历史重放 + 缺失记录 fail-closed 默认非运行」重建，故**刷新总是正确**。这是「直播陈旧 / 刷新正确」的结构性根因。**并发现一个同源伴生缺陷**：stop 路径终态帧发射**非幂等**（dedup 键按 `子会话+终态`，同 child 允许 failed 与 cancelled 各发一帧），造成同 child 四通道终态分叉 `{failed, cancelled, interrupted, idle}`。

---

## 2. 现象图谱（各 UI 面 → 状态源 → 直播/刷新路径）

> 行号 = 当前磁盘复核值。GUI 各面读 **renderer registry / block.status / kernelBusyMirror**；TUI 读 **桥原始帧流**——二者读源不同，是 GUI≠TUI 分叉的结构基础。

| # | 面 | (a) 状态源 | (b) 直播终态触发点（file:line） | (c) 刷新/重载路径 |
|---|---|---|---|---|
| A | SUBAGENT 消息块 / 任务卡 | `messageBlocks[].status` | **自然完成**：`subagent-finish` → `handleSubagentFinish`(`subagentCallbacks.ts:1190`) → `settleFinishOnBlock`(`:426`) → `smartBlockUpdate`(`:466`) + `persistSubagentBlockFinished`(`:469`) + `ingestBlockStatus`(`:487`)。**stop/cascade**：`subagent-terminal` → `handleSubagentTerminal`(`subagentTerminal.ts:457`)，生产调用点 `AgentSessionMessages.tsx:437`（onChunk 特判；`event.sessionId!==sessionId` 过滤 `:562`） | `loadAgentSessionMessagesThunk` 重建内核/DB 历史（`GetHistory`，见 Leaf B）+ `useSubagentRunning` 写面再 ingest(`useSubagentRunning.ts:191`) |
| B | 左侧委派区 | `projectSubagentState(childId).isRunning`（registry 投影）+ terminalFacts 压制 | 订阅 registry + facts；反查 `getGovernanceChildStatus`→`ingestMadokaStatus`(`useRunningDelegatedSessions.ts:144-180`，冷却 `:27` = 15s) | reload 重载 delegatedSessions；**registry 空 ⇒ 默认 `requested` ⇒ `isRunning=false`**(`subagentState.ts:755` + `:183/186`) |
| C | 集群树（module12） | `stateOfChild` 投影（registry fail-closed）+ terminalFacts + subtreeActivity | `subscribeSubagentState`(`ClusterTreeTrigger.tsx:810/963/1168`)；`stateOfChild`(`:1387`)；store-first facts（仅 cancelled/failed，`module12 .../view/nodeFactsStore.ts`） | delegatedSessions 重载 + facts `hydrateFromSessionStorage`(`terminalFacts.ts`) |
| D | 会话列表 / 标题 busy | main `kernelBusyMirror` | `session.terminal`/terminal-bearing `session.idle` → `applyKernelBusyMirrorEvent` + per-sid seq 门（EurekaAgentService，Leaf A W8） | mount 单发 `getKernelRunningState` + `seedKernelBusyMirrorFrom` |
| E | 输入栏运行指示 / 终止键 | `runIntent ∨ rootAuthoritativeRunning ∨ kernelProbe` | `eureka:cluster-terminal`/`eureka:session-terminal` **仅 cancelled/failed** 清 intent；自然完成靠 2s authority 轮询 ≥2 连否 | mount 探针 |
| F | TUI「进行{running}」 | **工具态计数**（`tool_state` 非 completed/done/success），**非子会话运行态**（`modules/模块16_TUI终端面/src/ui/transcript.rs`） | 与本症状无关（不作为独立证据面） | 无（流式，无回放） |
| F' | TUI 回合 busy | `ViewState.busy/turn_closed`（`bridge/event_adapter.rs`） | `session.terminal`/`session.idle` → `is_turn_terminal` → `close_turn` | 无（重连即新流） |
| F'' | TUI 子代理行 | 桥原始帧 `subagent-start`/`subagent-finish` | `subagent-finish` → `surface_child_done_with`；**不消费 `subagent-terminal`**（module16 全仓 grep 零命中） | 无 |

**图谱结论**：① GUI 全部面以 renderer registry/block/kernelBusyMirror 为源，TUI 以桥原始帧为源——结构性分叉基础；② 自然完成**无 `subagent-terminal` 帧**（见 §4 W1），GUI 直播终态只能靠 `subagent-finish`；③ TUI「进行N」是工具态计数，**不是**子会话运行态（避免误立项）。

---

## 3. 假设清单与逐条证据结论

> 判定值：证实 / 证伪 / 当前不可判定。证据粒度 file:line / log:line / DB 行 / id+时间戳。

| # | 可证伪假设 | 结论 | 关键证据 |
|---|---|---|---|
| **H1** | 自然完成终态帧丢失（自然完成无权威终态帧；finish/事件流单通道且有损） | **证实（结构性）** | `natural-settle` 仅存在于类型联合（`EurekaAgentService.ts:6490`），产线 6 个发射点全 stop/cascade：`6755/6783`(stop-confirmed)、`8655/8684/8745/8754`(cascade-complete)；运行日志 app.6.log 共 7 条 `F20 terminal frame emitted` 全 `cause=stop-confirmed`；自然完成 `ses_437r2eoe…` 核 12:52:11 `terminal/completed` 但该 child 帧计数=0 |
| **H2** | 直播终态依赖父会话 onChunk + 块配对，未配对即孤儿（不结算） | **证实** | `handleSubagentFinish`：`findBlockIdForFinish` 空 ⇒ `enqueueOrphanFinish`(`subagentCallbacks.ts:1194`) 缓冲、块不写/registry 不 ingest；onChunk 按会话过滤 `AgentSessionMessages.tsx:562`；`emitChildTerminalFrame` 无路由频道即丢弃(`EurekaAgentService.ts:6538-6544`) |
| **H3** | 自愈反查词表缺口（mapMadokaStatus 不覆盖 completed/done/cancelled/interrupted）+ 治理腿透传 | **证实（代码结构）/ 真实 token 当前不可判定** | `mapMadokaStatus`(`subagentState.ts:320-337`) 仅 running/awaiting_human/succeeded/execution_succeeded/failed/execution_failed；治理链透传桥 `data.status`(`EurekaAgentService.ts:4451`，链 `:4426`)；词表外 ⇒ `ingestMadokaStatus` no-op。桥 governance 真实 token 集未直接抓取（当前不可判定） |
| **H4** | terminalFacts 仅 cancelled/failed，自然成功无 fact 兜底 | **证实** | `TerminalFactState='cancelled'|'failed'`(`terminalFacts.ts:11`)；`rememberTerminalFact`(`:160/171/246`) 仅该值域；nodeFactsStore store-first 同限 |
| **H5** | React 订阅/选择器/memo 不重算导致 stuck running | **证伪（核心症状）** | running→terminal 的 `projectionNotifyKey` 由 isRunning 1→0 变化会 fan-out(`subagentState.ts:721-724,810`)；各面 `subscribeSubagentState` 已订(`ClusterTreeTrigger.tsx:810` 等)。**残差证实**：unknown↔succeeded↔cancelled 同投影不 fan-out（吞终态纠正，非本症状成因） |
| **H6** | TUI 读源不同于 GUI 且不消费终态 | **证实** | TUI 走桥原始帧、不消费 `subagent-terminal`；TUI「进行N」=工具态计数（`transcript.rs`）；GUI 走 registry/block/mirror |
| **H7** | canonical terminal（D6）未接线致直播缺第二直达路径 | **证伪「未接线」/ 证实「仅 15s 节流」** | 生产 caller `probeCanonicalTerminalIngest` 在 hygiene pass 内（AgentChat），受 15s 冷却门约束；`ingestCanonicalTerminal` 要求 confirmed+verified+kernel(`subagentState.ts:439-498`)——是周期第二证据源，非实时 |
| **H8** | stop 路径终态帧发射非幂等（同 child 允许多个互斥终态） | **证实（运行+代码）** | dedup 键 = `${childSessionId}\u0000${terminal}`(`EurekaAgentService.ts:6528-6546`) ⇒ failed 与 cancelled 各一帧；日志 `ses_rtn5…` L7981 failed + L7982 cancelled 同 atMs；`ses_p3dtj…` L7986/7987 同型；同日多实例复现 |
| **H9** | 刷新用不同状态源（故直播陈旧/刷新正确） | **证实** | 刷新 = `GetHistory` + `GET /api/session/status?fresh=1` + kernel mirror reconcile + 空 registry fail-closed 默认非运行(`subagentState.ts:755,186`)；直播 = 终态帧/事件流 |
| **H10** | `matched=0` ⇒ registry 落终态但块不写（面 A/B 分叉） | **证实（机制）/ 频度当前不可判定** | `matched` 扫描 `subagentTerminal.ts:520-524`；块循环空但 `settleFromEvidence` 仍执行(`:581/642`)；仅 stop/cascade 路径 |

---

## 4. 根因归因锚（三件套）与独立复核方式

### 4.1 主根因（贴合人类现报「自然完成卡 running / 刷新 done」）

**根因陈述**：**直播运行态依赖有损的 live 事件通道，而自然完成没有权威终态帧兜底；刷新走核真值+历史重建且缺失记录 fail-closed 为非运行**——两者非同源、未强制幂等。

**归因三件套（机制层）**：
- 缺陷证据（code）：① `natural-settle` 仅在类型联合 `EurekaAgentService.ts:6490`，6 发射点全 stop/cascade（`6755/6783/8655/8684/8745/8754`）；② 自然完成直播终态唯一实时通道 `settleFinishOnBlock`(`subagentCallbacks.ts:426-513`)，未配对 → 孤儿缓冲不结算(`:1194`)；③ 无路由频道丢弃(`EurekaAgentService.ts:6538-6544`)；④ 刷新兜底 `subagentState.ts:755`(absent⇒requested) + `:183/186`(requested.isRunning=false)。
- 日志行：全日志 `F20 terminal frame emitted` 18 条**全 cause=stop-confirmed**；`ses_437r2eoe…` 核 `terminal/completed`(12:52:11) 帧=0；劣化证据 `/children` 404→全表兜底 ×55、SSE `Last-Event-ID` HTTP 400 @11:47/11:56/12:36、`KernelConnectionError/ReadError` ×108。
- 状态快照：自然完成 `ses_437r2eoe…` 直播投影=`succeeded`（本窗经事件流收敛）；一旦事件流断档则停在 `running/settling`（结构性可发生，但本次采样窗未捕获该瞬时——见 §7）。

### 4.2 同源伴生缺陷（stop 路径终态非幂等 / 四路分叉）——独立复核已确认

**归因三件套（运行层，我已直接复核）**：
- 缺陷证据：dedup 键按 `(child, terminal)`(`EurekaAgentService.ts:6528`) ⇒ failed+cancelled 双发；
- 日志行：`app.2026-12-10.6.log` `ses_rtn5hrzoz5gtcb4y3blutq3d` **L7981 `terminal=failed` + L7982 `terminal=cancelled`，同 atMs=1796875787938**；`ses_p3dtj…` L7986 failed + L7987 cancelled；同日 app.1/5 复现（非偶发）；
- 状态快照：同一 child 四通道不一致——发射帧 `{failed,cancelled}`、治理 IPC `state=failed`(L7983)、核 HTTP `state=terminal/terminal_reason=interrupted`、黑匣子环 `delegation.children/tree.nodes/sessionRing` 均 `status=idle`（`ring_1796879113970.json`）。

> 说明：该四路分叉的直播端态是 **idle（非运行）**，故它**不是**「卡进行中」的直接成因，而是**终态语汇非幂等**（失败的 child 可能显示为普通 idle/completed 而非 failed）。作为必须一并修的伴生缺陷登记。

### 4.3 独立复核方式（本包已执行，非复述叶结论）

- 我**直接重读**了 app.6.log 的 7 条 `F20 terminal frame emitted`（全 stop-confirmed）、`ses_rtn5…` L7981/7982 双发、`ses_437r2eoe…` 0 帧；
- 我用 python 解析最新 ring（`ring_1796879113970.json`）直接取 `ses_rtn5…`/`ses_p3dtj…`=**idle**、`ses_437r2eoe…`=**succeeded**；
- 我**直接以 Get-Content 复核** `emitChildTerminalFrame` 的 6 发射点 cause、dedup 键(`6528`)、`natural-settle` 仅类型联合(`6490`)、governance 透传(`4451`)、`mapMadokaStatus` 覆盖(`320`)；
- 由此纠正了叶报告因工具快照导致的行号漂移（见页首快照警告）。
- **归因反例排除**：四值与无帧事实均来自产品侧真实日志/核 HTTP/黑匣子，无本调查注入；双发跨 3 个实例文件复现，排除测试自身写坏。

---

## 5. 红先证设计（本阶段不实施，仅设计）

> 手法编号取自 popper-sword-coding「手法库」。目标：确定性复现「直播漏终态 → 卡 running」与「stop 双发非幂等」，并给出可归因红。

### 5.1 「自然完成直播漏终态 → 卡 running」（主症状）

- **手法**：#2（await 窗口内事件注入）为主 + #3（真进程 kill / 断 SSE 跨过终态）为辅 + #7（变因对照）。
- **探头落点**：
  - P1 registry 投影 `projectSubagentState(childId).isRunning`（直播面）；
  - P2 kernel 真值 `GET /session/{childId}` → `state/terminal_reason`（独立基线）；
  - P3 刷新后投影（重建后）；
  - P4 黑匣子 `delegation.children[*].status`。
- **结构性触发**（确定性）：在受控 harness 中于自然完成瞬间——(a) 卸载父 `AgentSessionMessages` 或无订阅者，使 `subagent-finish` 帧不可达；或 (b) `EUREKA_TERMINAL_FRAME`/孤儿路径消融，使 finish 不结算；断言 P1 在窗口内仍 `isRunning=true` 且非显式失败，而 P2 已 `terminal/completed` ⇒ **红**（静默永久错误，FAIL）。
- **基线**：P2 核 HTTP 真值（独立反查源）+ 改前行为快照（ring 采样）；对照臂 = 正常事件流到达（P1 应收敛 succeeded）。
- **窗口常量标定**：自愈节流实测 `DELEGATED_AUTHORITY_LOOKUP_COOLDOWN_MS=15_000`(`useRunningDelegatedSessions.ts:27`)、`SELF_HEAL_LOOKUP_COOLDOWN_MS=15_000`、authority 轮询 2s；故 N = 15s（自愈一拍）×3 安全系数 = **45s**；断言「注入后 45s 内未达终态且未显式失败 = FAIL」。测试内优先用**可控时钟**（手法 #4）推进而非墙钟。

### 5.2 「stop 双发非幂等」（伴生缺陷）

- **手法**：#7（变因对照/消融）+ 直接不变量断言。
- **探头**：`emitChildTerminalFrame` 出口计数（同 child+run 的终态值序列）。
- **断言**：同一 `child+run` 只能产生**一个**终态值（且与核 `terminal_reason` 一致）。当前实现 dedup 键 `(child,terminal)` 使 `failed`+`cancelled` 各发 ⇒ 反事实红成立（`ses_rtn5…` 为实测样本）。
- **窗口**：确定性事件（同 atMs 双发），无需时间窗；可用日志 `L7981/7982` 作固定回归样本。

### 5.3 「治理 token 词表缺口」（自愈兜底失效风险）

- **手法**：#4/#7；探头 = `ingestMadokaStatus` 对桥返回 token 的映射结果；基线 = `mapMadokaStatus` 覆盖集。
- **当前不可判定**：需先抓 `GET /api/governance/child/{sid}/status` 真实 `data.status` 词表（见 §7）。

---

## 6. 修复候选对比 + 建议 + 是否设计分叉

| 类 | 候选 | 说明 | 优点 | 风险/代价 |
|---|---|---|---|---|
| **A 上游事件路径** | **A1 自然完成补发权威终态帧**（`cause:'natural-settle'`，落 `emitChildTerminalFrame` 单点，路由父频道） | 让自然完成与 stop 一样有权威帧，所有面同源收敛 | 架构正确、单一真相、彻底消除「单通道损益」 | 改主进程发射点 + 需与幂等键/runId 门配合；小幅增加帧 |
| A | **A2 发射幂等按 child+run**（dedup 键含 runId，不按 terminal；定义单一终态优先级，取核 `terminal_reason` 为准） | 修 4 路分叉 | 消除 failed/cancelled 双发与 idel 分叉 | 需定义 reason→terminal 归一口径 |
| A | **A3 扩 `mapMadokaStatus`**（双侧镜像补 completed/done/cancelled/interrupted/execution_cancelled，或桥侧归一到现有词表） | 修自愈 no-op 风险 | 低成本，提升 15s 兜底命中率 | 需先确认真实 token |
| A | A4 canonical terminal 由 15s 改事件驱动 | 提升第二直达实时性 | 实时兜底 | 改动面较大，可作后续 |
| **B 客户端有界自愈/对账** | **B1 registry 卡 running 超窗→事件驱动重查核/canonical 并结算（有界+遥测）** | 客户端兜底 | 局部、快速、不依赖主进程 | **掩盖根不对称**；若 token 词表缺仍可能漏；需有界防风暴 |

**建议（供人类裁决，不自拍板）**：主修 **A1 + A2 + A3**（上游、架构正确）；**B1 仅作有界兜底并强制遥测**（不替代 A1）。注意 registry「缺失⇒非运行」(`subagentState.ts:755/186`) 是 fail-closed 正确语义，**不是**要改的 bug。

**是否构成 §4.11 设计分叉：是。** 「自然完成补发权威终态帧（上游 event 路径，A1）」vs「客户端有界自愈对账（B1）」是「架构正确 vs 局部补丁」的奠基性取舍——A1 改主进程发射链、影响所有面与帧量；B1 局部但掩盖根因。**需人类裁决以下选项**（不在本阶段选择）：
- 选项①：仅 A1（+A2/A3），接受主进程发射链改动与回归面；
- 选项②：A1 + B1 双保险（推荐，但成本最高）；
- 选项③：仅 B1（最快止血，但技术债与掩盖风险）；
- 选项④：先 A3（低风险词表补全）+ B1 观测一版，再决定 A1。

---

## 7. 未解缺口与下一步取证清单

1. **人类原话的单次瞬时「卡 running→刷新 done」未被环捕捉**（10 个环 12:51–13:02 子会话终值皆 idle/succeeded，无 running）：机制已证实、单次快照**当前不可判定**。捕获方案：① 打开 renderer 侧 `F20 terminal frame consumed/matched/written` 文件日志（现仅主进程日志，渲染层消费日志未落盘）；② 黑匣子 `delegation.children[*].status` 改 1–5s 高密度采样，抓 `status=running` 而核 `GET /session/{id}` 已 terminal 的那一拍；③ 只读对账探针：遍历 `agents.db.sessions`(source=delegation) 逐条 `GET :23336/session/{agent_session_id}`，输出投影 vs 核真值差集。
2. **桥治理 `data.status` 真实词表**（`GET /api/governance/child/{sid}/status` 的 body）——决定 H3/A3 是否必要。需一次只读抓取。
3. **`matched=0` 频度**（cherryId↔kernelId 是否同空间）——需 renderer 消费日志的 `matched` 字段（当前未落盘）。
4. **cross-branch 共享写面告警**：调查期间 `EurekaAgentService.ts`(12:57:54)、`AgentSessionMessages.tsx`(12:25)、`subagentCallbacks.ts`(12:38) 被并发改动；**任何修复前须先与在飞工作流确认落点/避让**（按 §4.15 协同纪律），否则行号与本包结论可能再次漂移。
5. **GUI 核侧 sqlite / 事件存储路径**未定位（Prokaryon 疑内存+事件日志）；本包以核 HTTP 真值替代，已足够定性。

---

## 8. task_id 台账（逐字，含下层叶）

> 来源：本节点（group lead）调用 task 工具返回结果的 `task_id` 字段，逐字抄录。

```yaml
group_lead:
  role: "中层语义层 / group lead（本会话主线程）"

leaves:
  - name: "Leaf A（代码审计叶）"
    subagent_type: "general"
    actual_agent_id: "ses_da1b4b11cffekcm7h21f7nHy7y"
    source: "task 工具返回结果的 task_id 字段（逐字）"
    purpose: "现象图谱 + 终止触发点/丢失窗口 + H1–H7 裁决（只读静态审计）"
    second_location: "D:\\eureka_agent\\test_reports\\subagent_state_idempotence_20261210\\LEAF_A_CODE_AUDIT.md"
    status: "已完成（未续接）"
  - name: "Leaf B（运行时证据叶）"
    subagent_type: "general"
    actual_agent_id: "ses_da1b4711bffeZ4fjjsGFahHmJz"
    source: "task 工具返回结果的 task_id 字段（逐字）"
    purpose: "日志/DB/黑匣子取证：找具体发生（终态权威存在但直播未收敛）+ 刷新异源 + 劣化证据（只读）"
    second_location: "D:\\eureka_agent\\test_reports\\subagent_state_idempotence_20261210\\LEAF_B_RUNTIME_EVIDENCE.md"
    status: "已完成（未续接）"
```

**归属声明**：本包为 group lead 整合产物，接受 GN-004 独立观察（非闭合闸门）；本阶段**未修复、未宣称产品红绿定案**，修复实施交后续修复单元（须先经 §4.11 / §6 的人类裁决与 §7-4 的跨支线协同）。
