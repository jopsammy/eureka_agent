# R17-RERUN-V4 · 叶 D2 — root → DOM 终态投影链（只读勘察）

> **属性**：只读证据勘察，**candidates only**。本文件**不是产品缺陷结论**，不下产品红/绿，不宣称闭合。
> **写面**：仅 `test_reports/r17_rerun_v4_20261122/**`（本文件 + `root_dom_projection.json`）。**未改任何产品代码 / 样本**。
> **未执行**：未启停栈、未采样、未跑 MDLT、未执行红先证（本轮只读授权）。所有“修点/根因”均为 **candidate**，需独立复核 + 授权后红先证。
> **纪律**：G0（叶角色）/ popper-sword + popper-sword-coding（先布探针后判定；探测候选不得写成结论）/ mdlt-machinery（四值；run-scoped 仅指路）。
> **实例证据**：沿用既有 `runs/**` 与 `ORACLE_*` 证据，不新增 live 观测。

---

## 1. 结论摘要（全部为 candidate）

| 问题 | Candidate 回答 | 置信 |
|---|---|---|
| B 类（kernel `terminal=interrupted` 但 root DOM 未成 `cancelled`）最小修点在哪一层 | **root 终止事实未进入 renderer 的 `terminalFacts`（ingest 缺失）**；不是 store 消费失败，也不是 canvas memo/虚拟化未重渲染 | 中高 |
| 是否 renderer-only、是否改协议/契约 | **首要根因候选在 main（`EurekaAgentService` 停止路径的 preBusy 采集时序 / in-flight 去重），不是 renderer-only**；有一个 **renderer-only 兜底候选**（用既有 `terminalRecordStore.list` 回捞，不改协议/契约），但只能兜底、不能修复“record 未产” | 中 |
| root vs child 的关键差异 | child 有独立 `subagent-terminal` 帧 + registry 状态源；root **不走 registry**，DOM 终态几乎只依赖 `terminalFacts`；root 事实只由 root record 推送或 V2 `/active` 轮询提供，而 `/active` 只含 busy（terminal 即消失） | 高（代码路径） |
| canvas/memo 是否阻断 | **不是**。per-id 订阅与 memo 比较器都允许“事实到达后目标节点翻转”；且 `data-cluster-node-terminal` 全程 `null` 说明事实从未进入 store/标签层 | 中高 |

> **未闭合**：B 类本轮的“root record 是否真的未产 / 何时产 / 是否被 run-gate 抑制”仍需授权后以红先证或主进程只读日志确认。本文件仅登记候选与证据。

---

## 2. 链路图（root）

```text
kernel truth_db.session.terminal (reason=interrupted|completed|failed)
  │  bridge GET /api/session/:sid/state  -> TerminalView (u0_http_bridge.py:6929-6972)
  ▼
main V2 读面
  ├─ getKernelSessionState()           EurekaAgentService.ts:5120-5131
  └─ getKernelActiveSessions()         EurekaAgentService.ts:5133-5137
        └─ /api/session/active = busy 集 u0_http_bridge.py:6974-7008
           （terminal/idle 不在集合内 ⇒ 轮询无法回看终态）

root 人类停止（composer pause）
  ├─ renderer IPC abort                AgentSessionInputbar.tsx:402-410
  │     └─ main IPC abort: abort 前 preBusy sessionStreamIpc.ts:498-513
  └─ renderer abortCompletion()        AgentSessionInputbar.tsx:463-468
        └─ main stream catch: 先 interrupt，再 finalize（无 preBusy）
                                 EurekaAgentService.ts:1353-1385
              └─ finalizeHumanGlobalStop（按 sessionId in-flight 去重）
                                 EurekaAgentService.ts:7782-7794
                    ├─ 无/静默 ⇒ null（R-ALL-SILENT-NOOP）EurekaAgentService.ts:7849-7871
                    └─ 有活动 ⇒ buildRootTerminalRecord / emitTerminalRecord
                                 EurekaAgentService.ts:7928-7962 / 7736-7755
                          └─ main→renderer push  sessionStreamIpc.ts:122-140
                                └─ preload onTerminalRecord  preload/index.ts:743-751
                                      └─ installTerminalRecordBridge  useClusterTreeActions.ts:524-535
                                            └─ applyTerminalRecordToRenderer  useClusterTreeActions.ts:420-518
                                                  ├─ store-first facts  :447-454
                                                  ├─ root scope 补齐    :434-436
                                                  └─ eureka:cluster-terminal :479-487

renderer facts
  ├─ shared store 事件单监听            clusterTerminalFactsStore.ts:214-219 / 230-289
  ├─ useClusterTerminalFacts V2 轮询    useClusterTerminalFacts.ts:417-530
  │     （仅 /active ids；key 需 cherry_session_id）:443-461 / 471-475
  └─ terminalFacts 返回                 useClusterTerminalFacts.ts:643-646

host 投影
  ├─ rootTerminalStateFor（仅 cancelled/failed；root run active ⇒ null）ClusterTreeTrigger.tsx:666-674
  ├─ vm root state = rootStateOf(generating, rootTerminalState)          ClusterTreeTrigger.tsx:647-655 / 766
  ├─ generating = rootTurnActive || rootStopIntent（TTL 30s）            ClusterTreeTrigger.tsx:1660 / subagentStopIntent.ts:25,110-118
  └─ toNodeFacts + setNodeFacts（仅带 terminalId 的有效事实）             ClusterTreeTrigger.tsx:1234-1248 / 1306-1309

modules/模块12
  ├─ nodeFactsStore 冻结门（confirmed+verified+kernel）                 nodeFactsStore.ts:59-63
  ├─ store-first 仅 cancelled/failed + 合法 confirmedAt                 nodeFactsStore.ts:191-214
  ├─ IsoNode per-id 订阅 -> state/terminated/data-cluster-state          ClusterTreeCanvas.tsx:315-320 / 376 / 378
  ├─ label chrome data-cluster-node-terminal                             LabelLayer.tsx:93-100 / 551-562
  ├─ rails / virtualized 路径同样先 terminalFactOf                        ClusterTreeCanvas.tsx:1692-1697 / 1866-1869
  └─ terminated = bucketOfState(state)==='terminated'                    clusterTree.ts:179-189 / 404
```

---

## 3. 逐跳证据表（root）

| # | 跳 | file:line | 事实 |
|---|---|---|---|
| R0 | 核真值 | 证据 `stop_pilot.json.terminal` | B 例：`reason=interrupted`, `terminal_id=term_832a3ffb…`, `terminal_seq=15` |
| R1 | 桥 `/state` | `modules/模块0_核适配层/u0_http_bridge.py:6929-6972` | TerminalView 由桥投影；`run_start_seq` 附加 |
| R2 | 桥 `/active` | `u0_http_bridge.py:6974-7008` | `active set = 核 busy 集`；**terminal/idle 不在集合内** |
| R3 | 主进程 V2 读面 | `EurekaAgentService.ts:5120-5131` | `/state` 后附 `cherry_session_id`（`resolveParentRelay`） |
| R4 | 主进程 active | `EurekaAgentService.ts:5133-5137` | 直接返回 `session_ids`（busy） |
| R5 | 停止 IPC 路径 | `sessionStreamIpc.ts:498-513` | **abort 前**采 `preBusy` 并传 `finalize` |
| R6 | 停止 stream catch 路径 | `EurekaAgentService.ts:1353-1385` | **先 interrupt，再 finalize；未传 `preBusyKernelIds`** |
| R7 | in-flight 去重 | `EurekaAgentService.ts:7782-7794` | 同 sessionId 只跑一次，后到者复用首个 Promise（可能是 null） |
| R8 | preBusy 契约注释 | `EurekaAgentService.ts:7762-7765` | 明确“缺省时自行采集（可能晚于 abort）”且“IPC abort 路径必须传入” |
| R9 | 静默 no-op | `EurekaAgentService.ts:7849-7871` | `activity` 非 active 且 fresh busy 为空 ⇒ `return null`（无 record） |
| R10 | root record 构建 | `EurekaAgentService.ts:7928-7962` | 仅当 affectedRuns/kernelOnly/targetRunId 有确证才建 |
| R11 | record 发射/推送 | `EurekaAgentService.ts:7736-7755` + `sessionStreamIpc.ts:122-140` + `preload/index.ts:743-751` | main→renderer 唯一投递通道 |
| R12 | renderer bridge | `useClusterTreeActions.ts:524-535` | 安装于 `AgentChat.tsx:241`；preload 缺失则空退订 |
| R13 | record→facts 投影 | `useClusterTreeActions.ts:420-518` | root scope 补 root（434-436）；store-first（447-454）；发 `eureka:cluster-terminal`（479-487） |
| R14 | 事件→共享 store | `clusterTerminalFactsStore.ts:214-219 / 230-289` | 单窗口监听；仅 `cancelled/failed`（245） |
| R15 | V2 facts 轮询 | `useClusterTerminalFacts.ts:417-530` | 仅遍历 `/active` ids（443-447）；每 id 取 `/state`（450-461） |
| R16 | V2 fact 映射 | `modules/模块12_集群树可视化/src/domain/terminalViewFact.ts:15-18 / 100-109 / 120-172` | `interrupted→cancelled`；`completed` **withheld**；需 confirmed+verified+kernel+terminal_id |
| R17 | facts 返回 | `useClusterTerminalFacts.ts:643-646` | `projectV2Facts(baseFacts, v2Facts, v2GateMeta)` |
| R18 | root 终态门 | `ClusterTreeTrigger.tsx:666-674` | 只认 `cancelled/failed`；**rootRunActive ⇒ null** |
| R19 | root 状态落位 | `ClusterTreeTrigger.tsx:647-655 / 766` | `rootStateOf(generating, rootTerminalState)`；**root 不走 registry** |
| R20 | running 掩膜 | `ClusterTreeTrigger.tsx:1660` + `subagentStopIntent.ts:25,110-118` | `generating = rootTurnActive || rootStopIntent`，TTL 30s |
| R21 | 事实→store | `ClusterTreeTrigger.tsx:1234-1248 / 1306-1309` | 仅投影带 `terminalId` 的有效事实 |
| R22 | store 冻结门 | `nodeFactsStore.ts:59-63 / 191-214` | 只写 `cancelled/failed` + 合法 `confirmedAt` |
| R23 | 节点 DOM 投影 | `ClusterTreeCanvas.tsx:315-320 / 376 / 378`；`LabelLayer.tsx:93-100 / 551-562` | `data-cluster-state` / `terminated` / `data-cluster-node-terminal` |
| R24 | memo / 订阅 | `ClusterTreeCanvas.tsx:834-871`；`nodeFactsStore.ts:254-264` | `canvasVmEqualWithFacts` 允许 VM 收敛差异；per-id 订阅驱动目标节点 |
| R25 | 桶/terminated | `clusterTree.ts:179-189 / 404` | `failed/cancelled ⇒ terminated`；`succeeded ⇒ completed` |

---

## 4. root vs child 路径差异（为什么 child confirm 能 cancelled，root 可能不投影）

| 维度 | child | root |
|---|---|---|
| 状态源 | `stateOfChild`（registry / subtree activity / facts，fail-closed）`ClusterTreeTrigger.tsx:765-766`；registry 可由停止确认 `driveTo('cancelled')` | **不走 registry**；`rootStateOf(loading, rootTerminalState)`，加载态是唯一非事实来源 `ClusterTreeTrigger.tsx:647-655 / 766` |
| 终态帧 | 主进程 `emitChildTerminalFrame`（`EurekaAgentService.ts:6346-6394` / 6593-6634）→ renderer `subagent-terminal` → `handleSubagentTerminal` → store-first + 事件（`subagentTerminal.ts:457-525` / 101-118） | **没有 root `subagent-terminal` 帧**；只有 `RootTerminalRecord`（`EurekaAgentService.ts:7946-7955`）→ main push |
| 事实兜底 | 帧路径 + record 路径 + V2（busy 期间） | record 路径 + V2（busy 期间）；**离开 busy 后 V2 不再回看**（`u0_http_bridge.py:6974-7008`） |
| 停止记录门 | `stopGovernanceChild` 确证即发帧；即使 record 缺失仍有帧桥接 | `finalizeHumanGlobalStop` 受 `activity/preBusy` 与 in-flight 去重约束；no-op 则无补偿帧（`EurekaAgentService.ts:7849-7871`） |
| 事实值域 | 帧只桥 `cancelled/failed`；succeeded 走 block 通路 | root record 只 `cancelled/failed`；`completed` 明确 withheld（`terminalViewFact.ts:15-18`） |

**差异结论（candidate）**：child 的 cancelled 有“确证帧 + registry”双源；root 的 cancelled 只剩“root record push”一条主通路，而该通路存在 preBusy 采集时序/去重与 push 时序风险，且 V2 轮询因 `/active`=busy 集而**天然无法兜底已终止 root**。

---

## 5. B 类证据（kernel interrupted / DOM 未成 cancelled）

### 5.1 样本（PROBE10B · 唯一 B 例）

- case：`R17ROOTV4-S2-01-20261122T121700Z`
- 证据：`runs/R17_ORACLE_PROBE10B/R17ROOTV4-S2-01-20261122T121700Z/run/stop_pilot.json`
- `verdict=UNDECIDABLE`，`reason=no_terminal_dom_flip_observed`
- `terminal.events[0]`：`reason=interrupted`，`terminal_id=term_832a3ffb08c44ea9864c91fa5c2aabde`，`terminal_seq=15`
- `root_dom_at_end`：`state=succeeded`（**不是 running，也不是 cancelled**），`activity=completed`，`run_id=null`，`node_terminal=null`，`nodes=12`
- `dom_flip.root=false`，`flip_count=0`
- 说明：观察点约 stop 后 **31.2s**，已过 `rootStopIntent` 30s TTL ⇒ running 掩膜失效后落 `succeeded`；**终态事实始终未出现**。

### 5.2 早期 smoke（B 子形态 4/4）

- 汇总：`runs/ORACLE_SMOKE/ORACLE_SMOKE.md:30-45`（4/4 `root_dom_no_flip`；3 例 `run_id` 消失 + `interrupted`，1 例 `completed`）
- 单例：`runs/ORACLE_SMOKE/SMOKE-185516-01_a1_20261122T105516Z/SMOKE-185516-01/run/stop_pilot.json`
  - `terminal.reason=interrupted`；`root_dom_at_end.state=running`；`run_id=null`；`node_terminal=null`；`nodes=10`
  - 说明：观察窗约 +12s，`rootStopIntent`（30s）仍掩膜为 running —— **running 本身不足以证明“事实缺失”**；但 `run_id=null + node_terminal=null` 与 31s 样本共同指向事实未到。

### 5.3 诊断旁证

- `ORACLE_DIAG.md:76-85`：B 子形态定义（run 终止、DOM 未跟上；`data-run-id` 消失 + kernel `terminal=1 interrupted`）
- `PROBE10B.md` 表第 7 行：`B_projection_not_updated` 1 例；其余 no-flip 为 A（`completed`）
- `N21V6_FAILURE_CLASSES.md:64`：该批 3/3 记为 A（`target_terminal_count=null`），**未观测 B**——跨批次 B 为偶发，需按候选处理，不能写成稳定产品结论。

---

## 6. B 类最小修点候选（分层判定）

### 6.1 先判“哪一层断了”

| 层 | 判定 | 证据 |
|---|---|---|
| fact 是否写入 renderer store | **Candidate：未写入**（leading） | 31s 样本 `node_terminal=null` 且 state 仍非 cancelled；若 fact 已入 store，`LabelLayer` per-id 会写 `data-cluster-node-terminal`（`LabelLayer.tsx:551-562`） |
| store 是否消费 | **基本排除** | 事件单监听安装于首次订阅（`clusterTerminalFactsStore.ts:214-219`）；store-first 还直接写模块 store（`nodeFactsStore.ts:191-214`）；child 通路可用 |
| canvas memo / 虚拟化 | **基本排除**（非 B 的主因） | per-id 订阅绕过 Canvas memo（`ClusterTreeCanvas.tsx:315-320`；比较器 `834-871`）；`node_terminal` 由 label 层独立输出；memo 最多延迟“已存在事实”的展示，不会让 fact 消失 |
| root record 是否产生 | **Candidate：可能 no-op / 可能晚到 / 可能被去重** | `EurekaAgentService.ts:1353-1385`（无 preBusy）+ `7782-7794`（in-flight）+ `7849-7871`（no-op） |
| V2 是否兜底 | **结构上不能兜底已终止 root** | `/active` = busy 集（`u0_http_bridge.py:6974-7008`）；轮询只遍历 active ids（`useClusterTerminalFacts.ts:443-461`） |
| run-gate 是否抑制 | **待查候选（低）** | `terminalFacts.ts:92-109` 的有效性门；root 停止是新 run 证据，理论上不应 supersede，但需实测 |

### 6.2 Candidate 根因排序

| ID | candidate | 证据 | 置信 |
|---|---|---|---|
| C1 | **停止 catch 路径在 abort 后才采集 busy，导致 `finalizeHumanGlobalStop` 判全静默 ⇒ 不产 root record；且 in-flight 去重可能让该 null 抢在 IPC 路径（有 preBusy）之前** | `EurekaAgentService.ts:1353-1385`、`7762-7765`、`7782-7794`、`7849-7871`；对照 `sessionStreamIpc.ts:498-513` | 中高 |
| C2 | **V2 `/active` 只含 busy，root 终止后不在集合 ⇒ 轮询无机会读到 `interrupted` 终态**（结构性，非偶发） | `u0_http_bridge.py:6974-7008`；`useClusterTerminalFacts.ts:443-461` | 高（机制） |
| C3 | **root record 可能已产，但 push/订阅/时序落在观察窗外或被丢弃**（`mainWindow` 不可用 / `AgentChat` 未挂载 / 31s 仍太早） | `sessionStreamIpc.ts:122-140`；`AgentChat.tsx:241`；`useClusterTreeActions.ts:524-535` | 中 |
| C4 | root record 已到但被 `rootTerminalStateFor(rootRunActive)` 抑制（loading 仍 true） | `ClusterTreeTrigger.tsx:666-674` | 中低（31s 样本已 succeeded，说明当时 loading=false；但 12s 窗口可能命中） |
| C5 | run-gate / shared store 有效性门把 root fact 判为 stale | `terminalFacts.ts:92-109`；`useClusterTerminalFacts.ts:234-264` | 低（待红先证） |
| C6 | `completed` 被设计性 withheld（A 类不是 B 类；但解释了 A 类无 flip） | `terminalViewFact.ts:15-18 / 100-109` | 高（仅 A 类） |

> C1 与 C2 可同时成立：C1 决定“root record 是否有”，C2 决定“没有 record 时 V2 能否兜底”。两者叠加时，B 类表现为 root 只在 30s 后落 `succeeded` 或 12s 窗口内仍 `running`。

### 6.3 最小补丁草案（**不执行**，仅供裁决）

#### F1（首要根因候选；**main-process，非 renderer-only**；不改协议/契约）

- 位置：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:1353-1385`
- diff 级描述：在 `await this.interruptKernelSession(kernelSessionId)` **之前**采集 `const preBusy = new Set(await getKernelBusySessionIdsCoalesced().catch(() => []))`（或允许 `null` 表示未知）；把 `preBusyKernelIds: preBusy` 传入 `finalizeHumanGlobalStop({...})`。保留 `finalize` 内的 fresh 复核与 `R-ALL-SILENT-NOOP`（真正静默仍 no-op）。
- 风险：abort 路径多一次 busy 读（时延/IO）；preBusy 过旧可能多计 affectedRuns（但比“漏记 root”风险低，且 cascade 结果会再收敛）；必须保持“不伪造 record”。
- 红先证建议（两跑制）：
  - RED：mock `preBusy={root}`、post-abort busy=∅，调用 catch 路径；断言 `getRootTerminalRecord(frameId)` 非空 → 修前失败（实际 null，日志出现 `R-ALL-SILENT-NOOP`）。
  - GREEN：同 fixture 修后通过；反向用例 `preBusy=∅` 仍必须 null。
  - 三件套：defect_stack（断言 `record !== null` 失败）；log_line（`R-ALL-SILENT-NOOP` 被触发的行）；state_snapshot（`rootTerminalRecords.size` / IPC push 计数 0→1）。

#### F2（renderer-only 兜底；不改协议/契约；不修根因）

- 位置：`useClusterTreeActions.ts`（`installTerminalRecordBridge` 旁）或 `ClusterTreePanelHost` 停止后 effect；使用 **已存在** 的 preload 查询面 `window.api.agentSessionStream.terminalRecordStore.list(rootSessionId)`（`preload/index.ts:778-785`）。
- diff 级描述：停止点击后（以及有界 2–3 次、≤5s 间隔）查询 root record；对 `scope==='root'` 或含目标 session 的 record 调 `applyTerminalRecordToRenderer(record)`；以 `frameId` Set 去重；空结果不伪造。
- 风险：重复投影（`driveTo` / `rememberTerminalFact` 幂等，需回归）；额外 IPC；record retention 256（可接受）；**若 record 未产则无效**。
- 红先证建议：stub `terminalRecordStore.list` 返回 root record、**不触发 push**；断言 root `data-cluster-state=cancelled` + `data-cluster-terminated=true`（修前红：running/succeeded）；反向：list=[] ⇒ 无 fact/事件。

#### F3（renderer-only 症状修正；仅去 running 掩膜，不足以让 oracle 翻 cancelled）

- 位置：`ClusterTreeTrigger.tsx:1660`（`generating = rootTurnActive || rootStopIntent`）+ `subagentStopIntent.ts:25/110-118`
- diff 级描述：当“root 自身无活动 run（`ownActiveRunOf(root)` 为空）且 `data-run-id` 缺失”时，不把 `rootStopIntent` 计入 `generating`；或缩短 root intent TTL。fallback 会落 `succeeded`。
- 风险：过早显示 `succeeded`（语义错误）；**不产生 `cancelled`**，不能让严格 oracle 通过；需产品裁决。
- 红先证建议：构造 stop 后 root 无 run 的 fixture，断言不再停留 running；同时断言不伪造 cancelled。

#### F4（不推荐）

- 让 `/active` 包含 terminal / 新增 root 终态查询端点 = **协议/契约级**；超出“最小修点”，需 s0601/人类裁决。仅登记，不建议本轮做。

---

## 7. 需人类裁决项

1. **修面选择**：是否授权 main 侧 F1（根因候选，非 renderer-only）？若只允许 renderer 写面，则只能做 F2 兜底，**不能保证 B 类消除**（record 未产时仍无事实）。
2. **A 类语义**：kernel `completed` 是否应计入 root 终态 flip？当前 `terminalViewFact.ts:15-18` 明确 withheld；若 oracle 期望 completed 也翻，需产品语义裁决（不是本轮 D2 能改）。
3. **`rootStopIntent` 30s 掩膜**：停止后 12s 仍显示 running 是否为期望观感？F3 会改变该表现，需产品确认。
4. **红先证授权**：F1/F2 的红先证需要产品写面 + 测试执行窗口；本轮只读，未执行。
5. **独立复核**：本文件的链路/候选需 GN-004 或独立叶盲复核（结论为自建产物，自审不算）。

---

## 8. 未闭合项 / 下一步（不越权）

- U1：B 类 root record **是否实际产生**未用 main 日志/recordStore 反查确认（只读证据不足；不能用 kernel terminal 冒充）。
- U2：31s 样本 `succeeded` 与 12s 样本 `running` 的差异，已用 `rootStopIntent` TTL 解释为 candidate；需时钟对齐证据复核。
- U3：C5 run-gate 抑制未验证（需 fixture/日志）。
- U4：C3 push 时延未量化（main `R17P root record send` → renderer `recvAt`）；可在授权只读日志下复算。
- 建议下一步（授权后）：先做 C1 的离线/单测红先证（不需 live），再做 F2 的 renderer 单测红先证；两者均过 GREEN 后，才考虑 ≤5min MDLT 单案复跑。

---

## 9. 复算 / 只读读取命令

```powershell
# B 例摘要
$p="test_reports/r17_rerun_v4_20261122/runs/R17_ORACLE_PROBE10B/R17ROOTV4-S2-01-20261122T121700Z/run/stop_pilot.json"
$j=Get-Content -LiteralPath $p -Raw | ConvertFrom-Json
$j.verdict; $j.reason; $j.terminal; $j.root_dom_at_end; $j.dom_flip

# 早期 smoke B 例
$p2="test_reports/r17_rerun_v4_20261122/runs/ORACLE_SMOKE/SMOKE-185516-01_a1_20261122T105516Z/SMOKE-185516-01/run/stop_pilot.json"
(Get-Content -LiteralPath $p2 -Raw | ConvertFrom-Json) | Select verdict,reason,terminal,root_dom_at_end,dom_flip
```

> 本文件与 `root_dom_projection.json` 的 `confidence`、`candidate` 字段均为 **勘察判断**，不是产品结论；任何升格须经红归因锚 + 先红后绿 + 独立复核。
