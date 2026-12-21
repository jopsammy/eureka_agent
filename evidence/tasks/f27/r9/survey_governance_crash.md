# f27 R9 P3 — 治理族终止崩溃：复现、取证与根因判定

- **状态**：调查完成；根因判定成立；**未修复**；不宣称 R9 / W1-β 闭合。
- **日期**：2026-10-27（本地 UTC+8；原始证据同时保留 UTC ISO）。
- **作用域**：集群树治理族 subagent 终止（UI 动作 → hook → IPC/preload → 主进程 → 核 → 事件 → terminal fact/registry → 树/详情/block 渲染）。
- **纪律声明**：未改代码 / 未改 `public/`；未重启共享核 4096、桥 8770、dev；未按进程名杀任何进程；只使用本实例 CDP 9333 / vite 5173；崩溃后按任务授权 `location.reload()` 恢复页面并记录 `timeOrigin`。
- **结论一句话**：治理终止时，**同一次取消被两条投影路径写成了两种不同状态**（主进程 terminal frame 把 `cancelled` 写成 block `failed`；集群动作把 registry 写成 `cancelled` 并把 block 写成 `'cancelled'`），`AgentChat` 的卫生 effect 随后无保护地 `ingestBlockStatus('failed')`，触发 `SubagentStateError: 终态重置缺少证据：cancelled → failed`，被全局 `ErrorBoundary` 接管，主聊天整块被替换为错误页并要求重新加载。

---

## 一、器械自检（观测动作确实发生）

先证明本次不是“锚点 0 命中/观测未发生”的器械假红/假绿：

| 自检项 | 观测值 | 判定 |
|---|---|---|
| CDP 连接 | `GET http://127.0.0.1:9333/json/list` 命中 page `http://127.0.0.1:5173/#/agents` | 通过 |
| 页面 href | `http://127.0.0.1:5173/#/agents` | 通过 |
| 基线 timeOrigin | `1793031423700.5`（首次 inventory；后续 attempt 2 前未变） | 通过 |
| DOM 节点锚点 | 打开面板后 `document.querySelectorAll('[data-cluster-node]').length = 1`（>0） | 通过 |
| 治理族锚点 | inventory：`[data-gov-member]` 命中 2（Homura / GN-004，均 cancelled）；attempt 3 前命中 1 running GN-004 且含 `terminate` 动作 | 通过 |
| 面板/治理 dock | `[data-cluster-panel-root]=true`、`[data-gov-dock=true]` | 通过 |
| 观测结果发生性 | 崩溃后 `role="alert"` 文本命中、`timeOrigin` 在 reload 后改变、body 长度骤降 | 通过 |
| 共享面 | 未向 4096/8770 发任何写操作；未杀 dev / 核 / 桥 | 通过 |

> 说明：inventory 时 `[data-cluster-node]` 只有 1 个是**当前回合过滤后的主树根节点**；治理成员被物理分列到 `[data-gov-member]`，不是“树里没有节点”。治理成员命中 2 已足以证明治理 dock 数据面在场。

---

## 二、真机复现（真实 UI 路径，未用普通 child 冒充）

### 2.1 前置

- 现场：dev 在跑；5173 / CDP 9333 / API 23333 / 共享核 4096 / 桥 8770。
- 当前根会话：`session_1793029373660_buw2s3q1n`（Eureka Assistant，页面 `#/agents`）。
- 基线可见治理成员（人类上一次实测遗留，状态均 cancelled）：
  - `session_1793031306817_a2rdbnd3f`（GN-004）
  - `session_1793031308120_6w330i08q`（Homura）

### 2.2 真实治理子代理的构造（非伪造）

没有用普通 `general` / `task` 子会话冒充治理族。复现时通过真实 UI 向主代理发送提示词，要求其使用治理命令：

```text
请用治理命令（governance_submit，submission_type=advisory，bind_agent=GN-004，
skip_human_review=true）拉起一个真实的 GN-004 治理子代理；target 用
public/schema/ide_panel/host_protocol.schema.json，evidence_refs 给
['public/schema/ide_panel/host_protocol.schema.json']。让它在开始后先执行
sleep 120 秒，然后只汇报自己的名字；不要用 task 工具，不要做任何额外动作。
只需要发起，不要等待结果。
```

主进程日志确认这是真实治理注册，而非任务行：

```text
02:07:43 Governance child session registered
          childSessionId=session_1793038063574_dha578qy4
          childKernelSessionId=ses_e869a68f3ffeyhy57gtv9BcMsZ
          governanceType=GN-004 parentSessionId=session_1793029373660_buw2s3q1n
```

### 2.3 最小复现步骤（人类可复算）

1. 打开集群树（入口按钮），确认面板打开。
2. 打开治理 dock（底栏“治理 N” chip，`[data-gov-dock-toggle=true]`），确认出现 running 治理成员且行内有“终止”（`[data-gov-action="terminate"]`）。
3. 点击该治理成员的“终止”。
4. 在 `TerminationModal` 中直接点“确认终止”（`[data-terminate-confirm]`；默认 scope=node）。
5. 约 **1.5–2.5 秒**内观察主聊天区域。

### 2.4 三次尝试与结果

| 尝试 | 时间（本地） | 目标治理子会话 | 结果 | 说明 |
|---|---|---|---|---|
| 1 | 01:43 前后 | 无（dock 被前置脚本关掉） | `no_running_governance_sample` | **方法问题**：脚本把已打开的 dock toggle 关掉，轮询看不到 `[data-gov-member]`；不是产品结论。该次真实创建了 GN-004 `session_1793036597009_5xv5v9xvu`，后自然失败。 |
| 2 | 01:51:36 起，01:51:52 终止 | `session_1793037108917_zwu3vvtq0`（gn004, running） | **crash_reproduced** | `role="alert"` 出现；bodyLen 3053 → 591；console 捕获完整 `SubagentStateError` 堆栈。 |
| 3 | 02:07:30 起，02:07:45 终止 | `session_1793038063574_dha578qy4`（gn004, running） | **crash_reproduced（第二次）** | 同一错误文本与同一 `AgentChat` 堆栈；reload 前后 `timeOrigin` 1793037404181.9 → 1793038068256.5。 |

> 两次复现均通过治理 dock 行内“终止”，走 `NodeActionPanel` → `TerminationModal` 的真实路径。未使用 Playwright，未连接 baseline 之外实例。

### 2.5 崩溃现场（attempt 3）

- 终止前：`18 个委派节点 · 1 运行`；治理成员 `session_1793038063574_dha578qy4`，`state=running`，actions=`detail,jump,terminate`，bodyLen=2352。
- 确认后约 1.5s：主进程 `F20 terminal frame emitted`（`terminal=cancelled`）与 `subagent-finish` 同秒到达。
- 约 2s 后：`role="alert"` 出现：

```text
似乎出现了一些问题...
终态重置缺少证据：cancelled → failed（须 action_receipt / cancel_reason）
打开调试面板
重新加载
```

- alert 的 `data-insp-path = src/renderer/src/components/ErrorBoundary.tsx:20:7:Alert`。
- console 完整堆栈（原文见 `attempt_3_error_stack.txt`）：

```text
SubagentStateError: 终态重置缺少证据：cancelled → failed（须 action_receipt / cancel_reason）
    at SubagentStateRegistry.driveTo            (src/services/subagent/subagentState.ts:556:23)
    at SubagentStateRegistry.ingestBlockStatus  (src/services/subagent/subagentState.ts:632:14)
    at AgentChat.tsx?t=...:626:35
    at AgentChat.tsx?t=...:682:9
    ...
The above error occurred in the <AgentChat> component.
React will try to recreate this component tree from scratch using the error boundary you provided, m.
```

- 该次崩溃不是 renderer 进程崩溃：Crashpad 最新 dump 为 2026-10-25 22:24:13，与本事故（10-27 02:07）无关；这是 **React 错误边界接管**。
- 主聊天是主体界面，`AgentChat` 被替换为错误页后人类等价描述为“整个界面崩溃，需要重新加载”。

### 2.6 reload 恢复确认

| 证据 | attempt 2 | attempt 3 |
|---|---|---|
| 崩溃前 `performance.timeOrigin` | `1793031423700.5` | `1793037404181.9` |
| reload 后 `performance.timeOrigin` | `1793037404181.9` | `1793038068256.5` |
| 是否变化 | 是 | 是 |
| reload 后页面 | 恢复可交互（bodyLen 约 3.3k，面板可重开） | 恢复可交互（bodyLen 1959，`role=alert` 消失） |

> 注：reload 后页面首帧约 400 字是应用初始化窗口；等初始化完成后 bodyLen 恢复到 ~2–3k。`timeOrigin` 变化是“确实执行了 reload”的器械证据。

---

## 三、根因判定（P0，成立）

### 3.1 事件链（带 file:line）

1. **主进程终止**：`terminateClusterNode` → `stopGovernanceChild`。
   - `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:5446`（`terminateClusterNode`）
   - `...EurekaAgentService.ts:4991`（`stopGovernanceChild`）
   - `...EurekaAgentService.ts:5109-5113`：`emitChildTerminalFrame({ terminal: terminalContext.state, ... })`，此处 `terminalContext.state='cancelled'`。
2. **渲染层消费 terminal frame**：
   - `cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionMessages.tsx:562-563`：`isSubagentTerminalRawValue` → `handleSubagentTerminal(...)`。
   - `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentTerminal.ts:107`：
     ```ts
     const terminalBlockStatus = (terminal) =>
       terminal === 'succeeded' ? MessageBlockStatus.DONE : MessageBlockStatus.FAILED
     ```
     即 **`cancelled` 被投影成 block `failed`**（`:111-116` 组装 changes，`:205-216` 写入 store）。
3. **同一终止的集群动作**：
   - `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts:261` 调 IPC；返回 record。
   - `useClusterTreeActions.ts:276`：`subagentStateRegistry.driveTo(terminalId, record.state, ...)`，`record.state='cancelled'` → **registry = cancelled**。
   - `useClusterTreeActions.ts:200`：`status: (state === 'failed' ? FAILED : 'cancelled') as MessageBlockStatus` → **block = 'cancelled'（非枚举字符串）**。
   - `useClusterTreeActions.ts:290-296`：`eureka:cluster-terminal` / `eureka:session-terminal` 事件。
4. **`AgentChat` 卫生 effect 无保护 ingest**：
   - `cherry-studio-v1.9/src/renderer/src/pages/agents/AgentChat.tsx:634`：
     ```ts
     subagentStateRegistry.ingestBlockStatus(registryKey, block.status, ...)
     ```
   - 调用面：`AgentChat.tsx:679-681`（`useEffect(() => { runHygienePass() }, [runHygienePass])`）与 `:691-700`（周期 interval）。
5. **状态机按契约抛错**：
   - `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts:551-556`：
     ```ts
     } else if (to === 'failed' && cur.state !== 'failed' && !opts.allowTerminalNoop) {
       throw new SubagentStateError(`终态重置缺少证据：${cur.state} → failed（须 action_receipt / cancel_reason）`)
     }
     ```
   - `ingestBlockStatus` 在 `:618-634`，`stateFromBlockStatus('failed') = 'failed'`（`:196-220`）。
6. **全局错误边界接管**：
   - `cherry-studio-v1.9/src/renderer/src/components/ErrorBoundary.tsx:20` 渲染 `role=alert` 的兜底页（`似乎出现了一些问题... 重新加载`）。
   - `AgentChat` 被整体替换 → 人类看到“整个界面崩溃”。

### 3.2 为什么治理族稳定命中

治理子会话的终止**必经两条路径**：

- 主进程 `stopGovernanceChild` 在 `cancelled` 确证后发射 **C2 terminal frame**（`EurekaAgentService.ts:5109-5113`）；
- 集群树动作 `useClusterTreeActions` 拿 record 后写 **registry cancelled + block `'cancelled'`**（`:276` / `:200`）。

两条路径对 `cancelled` 的 block 投影不一致：
- terminal frame 路径：`cancelled → FAILED`；
- 集群动作路径：`cancelled → 'cancelled'`。

`AgentChat` 卫生 effect 看到 `FAILED` 时，registry 已经是 `cancelled`，于是触发 `cancelled → failed` 的终态重置；按状态机契约这是非法边，抛错。普通 task 子会话若只走单路径（或 terminal frame 因无订阅者被丢弃，日志可见 `stream chunk dropped: no subscriber`），可能不触发；治理族在本路径下**同时**具备两写，故稳定命中。

> 注意：`MessageBlockStatus` 枚举（`types/newMessage.ts`）**没有 CANCELLED**；`stateFromBlockStatus` 也**没有 `'cancelled'` 分支**（`subagentState.ts:196-220`，会落到 default→`unknown`）。这是双词汇表的根：block 层用 `'cancelled'` 裸字符串，状态机层用 `cancelled` 枚举；而 terminal frame/finish 事件又把取消投影成 `FAILED`。

### 3.3 同一缺陷的其它未保护入口（未在本轮触发，但同因）

| 位置 | 问题 | 风险 |
|---|---|---|
| `subagentCallbacks.ts:445-451` | `eventFailed` 把 `cancelled` 与 `failed` 合并→`nextStatus=FAILED` | finish 事件把取消写成 failed |
| `subagentCallbacks.ts:475` | `ingestBlockStatus(updatedBlock.childSessionId, nextStatus)` 无 try/catch | 若 registry 已 cancelled，同样抛 `cancelled→failed` |
| `subagentCallbacks.ts:1108-1117` | restored 建块时无保护 ingest | 旧 fact / 新块竞态时可抛 |
| `AgentChat.tsx:634` | 卫生 effect 无保护 ingest（**本次实测爆点**） | P0，直接触发全局 ErrorBoundary |
| `useSubagentRunning.ts:140` | 有 try/catch（对照） | 该处不会把页面炸掉 |
| `useClusterTerminalFacts.ts:105` | `useState(() => loadFacts(key))` 在 render 初始化器里调 `rememberTerminalFact`（`terminalFacts.ts:211`），后者 `notify()`（`:160`） | **render 期副作用**：可触发其它订阅者 setState（“Cannot update while rendering”类风险），本轮非直接爆点但应修 |
| `useSubagentRunning.ts:100` | `useEffect` 无依赖数组，每次 render 运行写面 | 幂等保护存在，但会放大重渲；若未来守卫失效可成循环 |
| `ClusterTreeTrigger.tsx:726-728` | `ClusterPanelErrorBoundary` 只包 `ClusterTreePanelHost` | 入口 `ClusterTreeEntry`、事件处理器、`AgentChat` 不在其覆盖内；本次错误从 `AgentChat` 逃逸到全局边界 |
| `NodeActionPanel.tsx:149-150` | `setDrawerOpen(true)` 后立刻 `onClose()`；治理 dock 路径的父层按 `confirmId && !treeVm.nodes[id]` 条件挂载该组件 | 治理 dock 终止后回执抽屉**可能**不出现（次要 UX 风险；本轮未把它当崩溃证据，需另测） |

### 3.4 为什么 R6/R7 没有挡住

R6 的 `governance_terminate_live_r6.json` 证明的是**当时那个样本**没有整页重载；它没有取得完整堆栈（R6 矩阵自己登记“唯一根因未取得堆栈”）。R7 补了 block/registry 同步与 SubagentBlock 取消显示，但**没有消除 `cancelled → FAILED` 的投影**，也没有给 `AgentChat` 的 ingest 加保护。只要治理终止同时触发 terminal frame 与集群 record 双写，缺陷就仍在。R6 结论不能推广为“已修复”。

### 3.5 其它潜在崩溃/循环点静态审计（非本次爆点）

- `terminalFacts.ts:160-172` `notify` 已逐 listener try/catch（安全）。
- `useClusterTerminalFacts.ts:159-166` 事件监听内 `rememberTerminalFact` + `setFacts` + localStorage 写；`loadFacts` 已 try/catch；但 localStorage 写失败仅静默（可接受，内存 fact 仍生效）。
- `NodeDetailCard.tsx` 对 `termination` 字段做了空值归一；`ReceiptDrawer.tsx` 对 `evidence/tags/affected` 做了数组守卫（R6/R7 防御仍在）。
- `ClusterTreePanel.tsx:325-335` 治理成员 `NodeActionPanel` 仅在 `!treeVm.nodes[confirmId]` 时挂载；若未来治理成员重新进入主树，会出现“卡片终止无确认面”的路径分叉，需要回归。
- `ClusterTreeTrigger.tsx` 的 `sanitizeGovernanceIdentity` / `hostGovernanceIdentityOf` 逻辑本轮未发现抛错；`RECOGNIZED_GOVERNANCE_KEYS` 只认 geass/homura/gn004（归一化后），与 DB `governanceType` 大写值经 `normalizeAgentKey` 匹配，未见异常。
- `buildGovernanceGroupVM`（dist 实现）对 `members`/`groups` 做空数组兜底；`GovernanceDockView` 的 `Math.max`/`reduce` 不会因缺失 absDepth 抛错（最多 NaN 显示），本轮不是崩溃源。

---

## 四、red-first 修复判据

### 4.1 RED（修前，已取得，可复算）

**复算命令**（dev 在跑；单次 ≤5min；会真实创建一个 GN-004 治理子代理；不改代码）：

```powershell
$env:PYTHONIOENCODING="utf-8"
python "D:\eureka_agent\test_reports\f27\r9\governance_crash\repro_attempt3.py"
```

**红侧期望（当前版本必然命中）**：

| 断言 | 本次实测 |
|---|---|
| R1：确认终止后 ≤5s 出现 `role="alert"` | 是（约 1.5–2s） |
| R2：alert 文本包含 `终态重置缺少证据：cancelled → failed` | 是 |
| R3：console 出现 `SubagentStateError`，且堆栈含 `subagentState.ts:...driveTo`、`AgentChat.tsx` | 是（`attempt_3_error_stack.txt`） |
| R4：`AgentChat` 被全局 ErrorBoundary 替换（body 文本出现 `似乎出现了一些问题...`） | 是 |
| R5：崩溃前 `timeOrigin` 不变，reload 后变化 | 是（1793037404181.9 → 1793038068256.5） |
| R6：block/registry 发生 `cancelled → failed` 请求（错误消息即证据） | 是 |

**已有红证据**：
- `attempt_2.json`（第一次崩溃；bodyLen 3053→591）
- `attempt_3.json`（第二次崩溃；完整 `Runtime.consoleAPICalled` 堆栈）
- `crash_capture.json` + `crashed_body.txt`（崩溃 DOM / `role=alert` 原文）
- `attempt_3_error_stack.txt`（可读堆栈）
- `main_log_excerpt.txt`（`F20 terminal frame emitted terminal=cancelled` + `subagent-finish delivered` 同秒）

### 4.2 GREEN（修复后必须同时满足）

同一 `repro_attempt3.py` 流程，修复后应满足：

| # | 断言 | 判据 |
|---|---|---|
| G1 | 无错误边界 | `document.querySelector('[role="alert"]')` 为空；无“似乎出现了一些问题” |
| G2 | 无 `SubagentStateError` | `window.__r9State.errors/rejections` 为空；CDP `Runtime.exceptionThrown` 为 0；console 无该错误 |
| G3 | 主聊天存活 | 终止后 10s 内 bodyLen 保持 >2000；`AgentChat` 仍在（有对话/输入框） |
| G4 | 面板与治理 dock 存活 | `[data-cluster-panel-root]=true`；`[data-gov-dock=true]`；目标成员 state=cancelled 且无 terminate 动作 |
| G5 | 无整页 reload | 终止前后 `performance.timeOrigin` 完全相同 |
| G6 | 状态唯一且合法 | 目标 block 终态为**单一取消表示**（`'cancelled'` 或新增枚举 CANCELLED），不得是 `failed`；并用 `terminalFacts`/详情/树三面交叉核对一致。`window.__r9Transitions` 仅作辅助（见下注），不得单独作为绿证 |
| G7 | 终止事实落盘 | `localStorage['eureka:cluster-terminal-facts:<root>'][target]` 存在且 `state='cancelled'`（本轮 attempt 3 因崩溃未落盘，属次生缺陷） |
| G8 | finish 路径不抛 | `subagentCallbacks` 的 `subagent-finish` 处理不再产生 `SubagentStateError`（可在 console 与主日志双侧确认） |

> G6 必须校验“状态一致性”，不能只看“页面没崩”：若只是把异常 catch 掉，block 仍可能停在 `failed` 或 registry 与 block 分叉，属于假绿。
>
> 注：`attempt_3` 的 `window.__r9Transitions` 只覆盖运行期 `window.store.dispatch` 调用；`blockManager` / Redux hook 持有的 **captured dispatch** 可能绕过该打点（本轮实测未记录到 `to:failed`，但错误消息已证明发生过 `cancelled→failed` 请求）。因此 G6 以最终三面状态为准，transitions 仅辅助。

### 4.3 最小修复方向（本轮不实施，供修复叶）

1. **统一取消词汇表（根修）**
   - `subagentState.ts:196-220` 增加 `case 'cancelled': return 'cancelled'`；
   - `MessageBlockStatus` 增加 `CANCELLED='cancelled'`（或明确约定 block 层取消使用裸字符串并全链一致）；
   - `subagentTerminal.ts:107` 的 `terminalBlockStatus` 对 `cancelled` 返回 `'cancelled'`，不得返回 `FAILED`；
   - `subagentCallbacks.ts:445-451` 将 `cancelled` 与 `failed` 分开，取消不再映射 `FAILED`；
   - `useClusterTreeActions.ts:200` 与 `handleSubagentTerminal` 使用同一 token。
2. **ingest 不应成为崩溃源（防御）**
   - `AgentChat.tsx:634`、`subagentCallbacks.ts:475`、`:1108` 对 `ingestBlockStatus` 加 try/catch；捕获后记录并**不做终态重置**（block status 是投影，不是转移证据）；
   - 或让 `ingestBlockStatus` 对“终态 → 另一终态”的降级请求走 `allowTerminalNoop`/log，不 throw。
3. **错误边界最小化影响面**
   - 给 `AgentChat` 或其消息区增加局部边界（带重试），避免单块状态异常把整个主聊天替换为需 reload 的兜底页；
   - `ClusterPanelErrorBoundary` 目前只包 panel host，不能覆盖 `AgentChat`/入口/handler；不要误以为已有边界足够。
4. **回归测试（通道 A + B）**
   - 通道 A：新增用例模拟“registry=cancelled + block status=failed + AgentChat 卫生 effect”，断言不抛、且 block 最终 `cancelled`；
   - 通道 B（MDLT）：复用 `repro_attempt3.py`，修后应输出 `result=no_crash_observed` 且 G1–G8 全绿；
   - 反向用例：先故意把 block 写成 failed（红侧），证明判据能红。

---

## 五、module12 源树损坏 / domain shim 的影响声明（任务第 4 项）

**结论：本次崩溃不是 module12 shim 直接导致；但 module12 源树确实处于“源非真相”状态，修复/验证不能假设 src 是真实实现。**

证据：

- `modules/模块12_集群树可视化/src/domain/*.ts`（除 `index.ts` 外的域文件）均为 36 字节的 shim（本轮目录实测 17 个）：
  ```ts
  export * from '../../dist/index.js'
  ```
- 真实域实现在 `modules/模块12_集群树可视化/dist/index.js`（474,121 bytes，mtime 2026-10-26 19:24:21）；`dist/index.d.ts` 同时间。
- `src/view/*.tsx` 中多处带有 `data-insp-path="D:/eureka_agent/modules/模块12_...:line:col"`，例如：
  - `GovernanceDock.tsx:113/194/220`
  - `NodeDetailCard.tsx:372/482`
  - `ClusterTreePanel.tsx:247/256`
  - `ReceiptDrawer.tsx:107/137`
  - `TerminationModal.tsx:119/120`
  - `NodeActionPanel.tsx:174/199`
  这些是 Chromium sourcemap 还原时带入的注入属性，说明 view 源是**从缓存还原的副本**，不是原始源树。
- R8-P 事故档（`test_reports/f27/r8/p/INCIDENT.md`）已登记：97 个 src 文件误删，16 个 view 从 Chromium sourcemap 还原，6 个测试/48 tests 不可恢复，domain 全为 shim；禁止在完成备份前再跑 module12 `vite build`（自指构建会覆盖唯一 domain 实现副本）。
- 本轮崩溃堆栈全部在 cherry 渲染层（`AgentChat` / `subagentState` / `subagentTerminal`），**没有** module12 栈帧；因此不是 `GovernanceDock`/`NodeDetailCard` 的渲染错误。
- 但后续若要修 `GovernanceDock` / `NodeDetailCard` / `TerminationModal` 等 view，必须：
  1. 先明确 domain 以 `dist/index.js` 为准，不能改 shim 后声称“源码已修”；
  2. 不在备份完成前跑 module12 `vite build`；
  3. 任何“module12 源树已恢复”的表述必须先补回 16 个源文件与 6 个测试，否则为不实。

另外提醒：inventory 中治理成员行文本含“终止”二字，但 `actions` 数组只有 `detail/jump`——那是**状态标签“终止”（cancelled）**，不是可点的终止动作；不要把它误判成“终止按钮仍可见”。

---

## 六、残余不确定项（不冒充闭合）

1. **具体写者**：`handleSubagentTerminal`（terminal frame）与 `subagentCallbacks`（finish 事件）都能把 `cancelled` 写成 `FAILED`；本轮堆栈证明 `AgentChat` 消费到了 `failed`，但未对“captured dispatch”逐帧打点区分是哪一条先写。二者都必须收敛为取消；修复时建议一并处理，不要只修一处。
2. **R6 对照差异**：R6 样本没有复现，可能因为当时 terminal frame 无订阅者（主日志多次出现 `stream chunk dropped: no subscriber`）或只走单路径；本轮两次复现均在同秒出现 `terminal frame emitted` + `subagent-finish delivered`。该假设不改变根因判定。
3. **终止事实未落盘**：attempt 3 崩溃后 `localStorage` 无 target 的 terminal fact（只有 run-start），说明崩溃发生在 fact 持久化/状态提交窗口内；修复后应以 G7 验证。
4. **当前页面状态**：attempt 3 已 reload 恢复（`timeOrigin=1793038068256.5`，无 alert，bodyLen 1959）；本轮未再制造第 4 次崩溃（任务上限 3 次）。
5. **module12 源树**：见 §五，属于恢复债务，不是本轮根因，但会影响后续修复的可信度。

---

## 七、证据与复算路径

### 7.1 报告与脚本

| 文件 | 内容 |
|---|---|
| `test_reports/f27/r9/survey_governance_crash.md` | 本报告 |
| `test_reports/f27/r9/governance_crash/probe_lib.py` | CDP page websocket + console/pageerror/hook 采集 |
| `.../inventory.py` / `inventory.json` | 器械自检 + 治理成员清单 |
| `.../repro_attempt.py` | 第一次/第二次复现脚本（attempt 1/2） |
| `.../repro_attempt3.py` | 第三次复现（含 store 变更打点、alert 检测、reload 恢复） |
| `.../attempt_1.json` | 无 running 治理样本（方法问题） |
| `.../attempt_2.json` | 第一次崩溃（完整 snapshot/obs/console） |
| `.../attempt_3.json` | 第二次崩溃（完整 snapshot/obs/console + reload） |
| `.../crash_capture.py` / `crash_capture.json` | 崩溃 DOM / alert / target block / facts / reload 证据 |
| `.../crashed_body.txt` | 崩溃时 `document.body.innerText` 原文 |
| `.../attempt_3_error_stack.txt` | 可读 `SubagentStateError` 堆栈 + alert 原文 |
| `.../main_log_excerpt.txt` | 主进程关键日志（治理注册 / stop / terminal frame / finish / reload 标记） |
| `.../check_now.py` / `query_db.py` | 现场快照 / cherry DB 只读核对 |

### 7.2 复算命令

```powershell
# 1) 器械自检 + 治理成员清单（只读）
$env:PYTHONIOENCODING="utf-8"
python "D:\eureka_agent\test_reports\f27\r9\governance_crash\inventory.py"

# 2) 复现（会真实创建一个 GN-004 治理子代理；单次 <=5min）
python "D:\eureka_agent\test_reports\f27\r9\governance_crash\repro_attempt3.py"

# 3) 只读核对主进程关键日志
python -c "import io,re; p=r'C:\Users\jopsa\AppData\Roaming\EurekaAgentDev\logs\app.2026-10-27.log'; [print(l) for l in io.open(p,encoding='utf-8',errors='replace') if 'F20 terminal frame emitted' in l or 'subagent-finish' in l]"
```

### 7.3 关键原始行（主进程）

```text
2026-10-27 01:51:52  Governance child session registered  session_1793037108917_zwu3vvtq0
2026-10-27 01:51:51  P2 stopGovernanceChild invoked       session_1793037108917_zwu3vvtq0
2026-10-27 01:51:52  F20 terminal frame emitted           terminal=cancelled  channelId=session_1793029373660_buw2s3q1n
2026-10-27 01:51:52  [probe] delivered                    type=subagent-finish ref=adv-gn004-sleep120-003
2026-10-27 02:07:43  Governance child session registered  session_1793038063574_dha578qy4
2026-10-27 02:07:45  P2 stopGovernanceChild invoked       session_1793038063574_dha578qy4
2026-10-27 02:07:45  F20 terminal frame emitted           terminal=cancelled  channelId=session_1793029373660_buw2s3q1n
2026-10-27 02:07:45  [probe] delivered                    type=subagent-finish ref=adv-gn004-sleep120-004
2026-10-27 02:07:52  [bb-probe] module-top               path=/#/agents   ← reload 后页面加载标记
```

---

## 八、最终判定

- **是否复现**：是。两次独立复现（attempt 2 / attempt 3），同一错误、同一 `AgentChat` 堆栈。
- **根因**：治理终止的 `cancelled` 被双路径投影为 block `failed` 与 block/registry `cancelled`；`AgentChat` 卫生 effect 无保护 `ingestBlockStatus('failed')` 触发 `SubagentStateError（cancelled→failed）`，全局 `ErrorBoundary` 接管主聊天，要求 reload。
- **是否上一轮已修复**：不能这样宣称。R6 的“无整页重载”只覆盖其单样本；本轮证明同一路径在真实治理族终止下仍崩溃。修复尚未实施。
- **是否闭合**：否。本报告只做调查与根因判定；修复、回归、GN-004 / 人类签收均未进行。

---

## 附：本次事故与 R8-P 源树损坏的关系（明确）

- R8-P 的 module12 src 损坏**不是**本次崩溃的触发原因（堆栈无 module12 帧）。
- 但 R8-P 使 module12 domain 成为 `dist/index.js` 的 shim 投影，view 成为 sourcemap 还原副本；这会使后续修复者在 module12 侧做“看似源码修复”时无法验证。**修复叶必须先读 `test_reports/f27/r8/p/INCIDENT.md`，并按其中备份/构建纪律执行；不得在备份完成前跑 module12 `vite build`。**
- 本轮未改 module12 任何文件；未触发构建。
