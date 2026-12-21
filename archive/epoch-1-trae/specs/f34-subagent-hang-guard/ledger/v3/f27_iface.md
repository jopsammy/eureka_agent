# F34 × f27 · 接入接口 + 跨线协同要点（f27_iface.md）

> ⚠️ **v6/v7 权威标注（2026-10-19）**：接口字段以 **`ledger/B0_design.md` §十二 v7 为唯一权威**（`type/atMs`、`status` 枚举 **3 值** `suspected|arbitrating|terminated`、`action` 闭集 `none|notify_parent|terminate|escalate`、`lastActivityAt`/`abortSentAt` ISO、`lastActivityType`/`lastSource`、`result{...}`）；**`cleared` = 事件外清除（叠加注记清除），不入 status 枚举**（本件旧文「事件 status 含 cleared」作废）。本件旧行号与 `hangMs` 等为 v3 遗留；M2 冻结前须按 v7 逐项 ack。

> **锚位**：f34 支线 **B0 v3 设计输入件**（`ledger/v3/`）——人类 2026-10-19「联动集群可视化支线」裁决的**接口与协同附件**。
> **性质**：**只读产出**。本文件**不修改** f27 四锚、不修改任何代码/契约，也不替代协同锚点；它是 f34 线提交给协同锚点 `20261019_模块0_F34F27_集群树仲裁联动协同.md` 的**接口附件/回应素材**（正式回应节仍须由 f34 线责任 agent 追加到该锚点 §八）。
> **依据**：f27 `spec.md` / `topology.md` / `tasks.md` / `note.md`；f34 `spec.md §九` + `ledger/B0_design.md §十二` + `ledger/v3/{signal,assets,eng_terminate}.md`；协同锚点（v0）；`AGENTS.md §4.12/§4.13/§4.15/§4.16`；`cross-branch-coordination` skill（v1.3）。
> **证据口径**：全部结论带 `file:line` 或条款号；推断项显式标注「**推断**」，未取证项标注「**当前不可判定**」。
> **状态**：**未闭合**（接口候选 v0，待 f34 v3 定稿 + 协同锚点逐条共识 + 人类 D1~D3 裁定）。
> **修订记录 v1（2026-10-19）**：初版——状态映射 / 事件接口候选 / WP-D 复用边界 / 协同面与时序 / 依赖方向 / 推荐与未决点。

---

## 〇、结论速览（先给判定）

| # | 结论 | 证据 |
|---|---|---|
| S1 | **f27 现有 9 态状态机不得扩展成第 10 态**；F34 仲裁状态应作为 `ClusterTreeNodeVM` 的**可选叠加注记**（`arbitration?`），`state` 语义与 6 桶统计**不变**。 | `clusterTree.ts:61-72`（C1 九字段）/ `subagentState.ts:21-30`（9 态）/ `clusterTree.ts:115-125`（桶派生） |
| S2 | **F34「疑似卡死 → running」「仲裁中 → running 或 unknown」「已终止（确证）→ failed/cancelled → terminated」「豁免 → 无叠加/清除」**；四种仲裁态中只有「已终止」可能改变 f27 的 `terminated` 字段，且必须由**底层状态先到终态**驱动。 | `clusterTree.ts:115-125,230`；`assets.md:67`（`failed(timeout)` 合法） |
| S3 | **不需要改 f27 的 public schema**（`subagent_cluster_actions` 只覆盖终止/留言，不覆盖树节点 VM）；需要的是 **C1 内部接口 MINOR**（可选字段，f27 所有者批准 + B6）。 | `draft_subagent_cluster_actions.schema.json:62-105`；`topology.md:145-150`；`tasks.md:15` |
| S4 | **F34 → f27 事件必须「转移触发 + 快照拉取」**，不得周期性推送心跳；`silence_ms` 由 `last_activity` 在渲染侧本地推算，避免高频事件。 | `AGENTS.md §4.16`（禁无界轮询）；`signal.md:190-233`（注册表字段） |
| S5 | **f27 WP-D 可作人工处置入口，但只对「叶/最深沉默节点」安全**；当前核 `abort` 必然级联（BLK-1），`node` 域不等于「单会话、不伤后代」；**root 节点无法经 f27 终止**（严格祖先拒绝 + 自终止拒绝）。 | `EurekaAgentService.ts:4918-4952`；`eng_terminate.md:90-103`；`draft_subagent_cluster_actions.schema.json:26` |
| S6 | **依赖方向 = f34 单向供给 f27**：F34 实现**不依赖** f27 IS2/UI；f27 B6（仲裁呈现）依赖 f34 接口冻结。**f27 基线 IS2 不得等 f34**，但建议预埋可选注入点以免返工。 | `tasks.md:53-57,101-106`；协同锚点 `§六` |
| S7 | **协同锚点已存在，无需另立**；但本文件不能代替 f34 的正式回应节。共享核/桥/主进程/端口与重启窗口仍按 `§4.15` 协同。 | 协同锚点 v0 `§一/§四/§八`；`AGENTS.md §4.15` |
| S8 | 推荐 **D1=A / D2=A / D3=A**（与 f27 发起方主张一致），并补三条约束：事件语义归 f34、呈现归 f27、人工处置不得绕过停止链。 | 协同锚点 `§五 D1-A/D2-A/D3-A`；f27 `spec.md:45-46`（I5/I6） |

---

## 一、f27 现有节点状态模型 ↔ F34 仲裁状态映射

### 1.1 f27 侧事实（只读引用）

| 事实 | 内容 | 证据 |
|---|---|---|
| C1 节点九字段 | `{id, parentId, depth, rootId, role, state, displayName, children, terminated}`；`state` 类型 = `SubagentState` | `clusterTree.ts:61-72` |
| 状态全集（9 态） | 基态 `requested/spawning/running/blocked/settling` + 终态 `succeeded/failed/cancelled/unknown` | `subagentState.ts:21-30,55-71` |
| 派生投影 | `isRunning = {spawning,running,settling}`；`isTerminal = {succeeded,failed,cancelled,unknown}`；`isBlocked = state==='blocked'` | `subagentState.ts:96-100` |
| 展示 6 桶 | `running / blocked / requested / completed / terminated / unknown`，为 9 态的**全划分**；6 桶和 === total | `clusterTree.ts:45-59,115-125,232-235` |
| `terminated` 字段 | `terminated = bucketOfState(state)==='terminated'`，即仅 `failed/cancelled`（含 `failed(human_aborted)`） | `clusterTree.ts:22,230` |
| F1 用户可见 5 标签 | 运行中 / 已完成 / 被终止 / 阻塞 / 未知；`requested` 属完备性补充桶（F1 五标签未列） | `spec.md:57`；`clusterTree.ts:47-59` |
| 状态唯一口径（I2） | 禁止就地 `status===WRITING` 之类新判定源；必须经 `deriveProjections` | `spec.md:42`；`clusterTree.ts:9-15` |
| `unknown` 语义 | 「未判定」，**既非收口亦非不可达**；唯一可逆终态 | `subagentState.ts:13,71,92` |
| 失败分类 | `FailureKind = 'error' \| 'human_aborted' \| 'timeout'` | `subagentState.ts:32,74` |

> **关键**：f27 的「被终止」不是独立状态，而是**桶**（`failed/cancelled`）；`unknown` 落入「未知」，**不得**被当作「已终止」。这直接决定 F34 的终态映射必须诚实。

### 1.2 F34 侧仲裁状态（当前设计口径）

F34 在 B0 §12.3 提出把「疑似卡死 / 仲裁中 / 已终止」作为树节点状态；协同锚点 D1-A 进一步收敛为**可选叠加注记**：

```ts
arbitration?: {
  status: 'suspected' | 'arbitrating' | 'terminated'
  silenceMs?: number
  lastActivityAt?: string
  termination?: { attempted: boolean; confirmed: boolean; state: string; abortSentAt?: string; confirmWindowMs?: number }
}
```

证据：`B0_design.md:192-197`（联动方式）；协同锚点 `§五 D1-A`（不改 `state` 语义、叠加注记）。

**本文件补充第 4 个语义「豁免」**：它不是持久节点状态，而是**「不触发/撤销触发」的判定结果**。建议**不进入 C1**（不占 `arbitration.status` 枚举），以 `cleared` 事件清除既有叠加即可；若审计需要，只落 F34 事件日志/账本。理由：把「豁免」做成节点状态会让「当前是否疑似卡死」出现二义（豁免是动作判定，不是会话状态），并污染唯一状态机（f27 I2）。

### 1.3 映射表（F34 仲裁态 × f27 基础态）

> 映射原则：**基础态永远是真相源**（f27 I2）；`arbitration` 只做注记；**不得**为了显示仲裁而改写 `state`。

| F34 仲裁态 | f27 基础 `state`（预期） | f27 6 桶 | `terminated` | `arbitration` 叠加 | WP-B 呈现建议 |
|---|---|---|---|---|---|
| **疑似卡死 `suspected`** | `running` / `spawning` / `settling`（F34 仅在 busy 且非 idle 非 awaiting_human 时判，`signal.md:164-176`） | `running` | `false` | `{status:'suspected', silenceMs, lastActivityAt}` | 徽标「疑似卡死 · 静默 Xm」；节点仍算运行中；终止按钮可用（人工介入） |
| **仲裁中 `arbitrating`** | `running`（abort 已发、确认窗口内）或 `unknown`（底层证据不足） | `running` 或 `unknown` | `false` | `{status:'arbitrating', termination:{attempted:true, confirmed:false,...}}` | 徽标「仲裁中」；终止按钮置 loading/禁用；**不得显示为已终止** |
| **已终止 `terminated`（确证）** | `failed`（建议 `failureKind=timeout`）或 `cancelled` | `terminated` | `true` | `{status:'terminated', termination:{confirmed:true, state,...}}` | 终态样式 + 原因（疑似卡死/超时）；不可逆 |
| **已终止（未确证）** | `unknown`（不得伪造成 failed） | `unknown` | `false` | 建议保持 `arbitrating` + `termination.confirmed=false`；**不宣称 terminated** | 「仲裁未确认（unknown）」+ 升级提示；不得显示「已终止」 |
| **豁免 `exempt`** | 不变（`running`/`blocked`/`idle` 等） | 不变 | 不变 | **无叠加（清除）** | 无徽标；若刚撤销疑似，可短暂淡出，不持久化 |
| **自然完成竞态** | `succeeded` | `completed` | `false` | **清除叠加**（不标 terminated） | 显示已完成；`termination` 记为 `outcome:'already-completed'`（事件侧），不污染状态 |

补充口径：

1. **`blocked` 不等于 `awaiting_human`**。f27 `blocked` 是状态机基态（`subagentState.ts:25,99`），F34 `awaiting_human` 由挂起请示派生（`signal.md:173`）。二者来源不同、语义不完全同一。**F34 不得把 f27 `blocked` 直接当豁免**；反过来 f27 也不得把 F34 `exempt` 直接显示成 `blocked`。该口径差异列为未决点 U5。
2. **`unknown` 不得冒充终止**。F34 的「终止确认」三态（`assets.md:127-138`：busy 集 idle + 窗口内无新活动 + 状态落账）只要缺一就记 `unknown`；f27 侧对应为 `unknown` 桶、`terminated=false`。这符合 f27 的诚实口径（`subagentState.ts:13,92`）。
3. **疑似/仲裁中的节点仍计入 `running` 统计**。这保持 6 桶分区守恒（`clusterTree.ts:232-235`）与 F5 呼吸态语义（`clusterTree.ts:255-265`）。若需「疑似卡死数」统计，建议在 WP-B 从节点叠加派生显示，**不改 `ClusterStats` 六桶**。

### 1.4 新增状态是否需改 f27 契约 / schema？

| 问题 | 判定 | 依据 |
|---|---|---|
| 是否新增 `SubagentState='hung'/'arbitrating'`？ | **否（禁止）**。会破坏 9 态唯一状态机、7 类判定源收敛与 f27 I2；且状态契约在 `public/schema/subagent/subagent_state.schema.json`，变更须 s0601。 | `subagentState.ts:10-15`；`spec.md:42`；`assets.md:67` |
| 是否修改 `ClusterTreeNodeVM.state` 类型？ | **否**。保持 `SubagentState` 不变。 | `clusterTree.ts:68` |
| 是否新增可选 `arbitration?` 字段？ | **是（推荐）**，属 **C1 内部接口 MINOR**（纯新增可选字段）；由 f27 所有者批准并记入 B6，**不走 public s0601**。 | `topology.md:145-150`（C1 冻结落点）；`tasks.md:101-106`（B6） |
| 是否改 `ClusterStats` 六桶？ | **否**。六桶是 9 态全划分，改动会破坏分区守恒；疑似计数在 WP-B 派生。 | `clusterTree.ts:45-59,232-235` |
| 是否改 `subagent_cluster_actions` 公共契约？ | **首版否**。仲裁呈现不进入终止/留言载荷；若把 `cause/reason` 提升为公共请求字段 → 才需 s0601（见 §三 D2）。 | `draft_subagent_cluster_actions.schema.json:62-105`；协同锚点 D2-A |
| 事件帧是否需落 `public/schema/`？ | **待裁定**（U6）。`AGENTS.md §4.12` 对「eureka 独有的跨进程事件帧契约」要求落 public/schema；但既有 `subagent-terminal` 帧目前是内部 raw。首版建议沿用内部 add-only，同时请 Geass/人类裁定是否补 public 契约。 | `AGENTS.md §4.12`；`assets.md:40`（A10 内部 raw 枚举） |

> **结论**：**不改 f27 的 public schema，不改 `state` 语义，不新增状态枚举**；只加一个可选的树节点叠加字段 + 一条事件通道。f27 B6 的成本因此被限制在 WP-A 注入点与 WP-B 徽标。

---

## 二、F34 → f27 事件接口

### 2.1 方向与范围（先划边界）

| 线 | 是否进 f27 | 理由 |
|---|---|---|
| **F34-E（eureka 侧）** | **是** | f27 是 eureka 产品 UI；E 侧仲裁的是 eureka 运行时（cherry 主进程 + U0 桥 + 核）内的 subagent 会话（`B0_design.md:29-39`） |
| **F34-D（本工程侧）** | **否（明确非目标）** | D 侧监控的是**本工程开发会话**（`B0_design.md:41-51`），不在 eureka 产品 UI 内；其可见通道是主线程/人类提示（决策点⑬），不是集群树 |

> 因此本接口只定义 **F34-E → f27**；F34-D 的“疑似卡死”不得混入 eureka 集群树（否则视图语义越界）。

### 2.2 事件契约候选（语义层，传输无关）

> 目标：让 f27 能**只靠一条事件 + 一次快照**恢复仲裁呈现；事件是**状态转移通知**，不是活动流。

| 字段 | 类型 | 必填 | 语义 / 约束 | f27 用途 |
|---|---|---|---|---|
| `type` | `'subagent.arbitration'` | 是 | 事件名（内部事件；是否落 public 见 U6） | 分流 |
| `v` | `1` | 是 | 事件版本；纯 additive 演进 | 兼容 |
| `eventId` | `string` | 是 | 幂等键（重复投递丢弃） | 去重 |
| `revision` | `number` | 是 | 每 `sessionId` 单调递增；乱序丢弃 | 防旧帧覆盖新帧 |
| `atMs` | `number` | 是 | 事件产生时刻（epoch ms） | 诊断 |
| `sessionId` | `string` | 是 | **核会话 id（`ses_...`，权威）** | 关联 |
| `cherrySessionId` | `string?` | 否 | 源侧已解析的 cherry 会话 id；缺省时 f27 用既有映射解析 | 与 C1 节点 id 对齐（U4） |
| `rootSessionId` | `string` | 是 | 所属会话树根（所有权谓词 + 树定位） | 只更新本树 |
| `parentSessionId` | `string?` | 否 | 直接父会话（根为 null） | 上级提示 |
| `status` | `'suspected' \| 'arbitrating' \| 'terminated' \| 'cleared'` | 是 | 转移后的仲裁态；`cleared` = 豁免/撤销 | 叠加注记 |
| `silenceMs` | `number` | 是（`cleared` 可省） | 判定时的树级静默时长 | 徽标「静默 Xm」 |
| `windowMs` | `number` | 是 | 当次 `hangMs` 阈值（15min 默认） | 展示/诊断 |
| `lastActivityAt` | `string`（ISO） | 否 | 树级最后活动时间（含后代 max） | 渲染侧本地推算 silence |
| `lastActivityType` | `string?` | 否 | 末次白名单事件名 | 诊断 |
| `lastSource` | `'kernel-sse' \| 'bridge-sse' \| 'db-poll'` | 否 | 活动证据来源（`signal.md:190-205`） | 置信度展示 |
| `action` | `'none' \| 'notify_parent' \| 'terminate' \| 'escalate'` | 是 | 本次仲裁采取/计划采取的动作 | 状态文案 |
| `result` | `object?` | 否 | 终止结果（见下） | 终态展示 |
| `owner` | `{projectId, agent, treeRootId}` | 是 | 所有权谓词（`B0_design.md:53-56`） | 防跨实例误显示 |

`result` 子结构（对齐 `assets.md:229-249` 的 `termination`）：

```jsonc
{
  "attempted": true,
  "confirmed": false,
  "state": "unknown",              // f27 状态机词表口径（或 'failed'/'succeeded'）
  "abortSentAt": "2026-10-19T...",
  "confirmWindowMs": 5000,
  "deliveredToParent": false,      // 送达 ≠ 处理（assets A11）
  "terminationCause": "hang_suspected",
  "terminatedBy": "arbiter"        // arbiter | human | cascade
}
```

> **任务要求的最小字段集**已覆盖：`session_id`→`sessionId`；`silence_ms`→`silenceMs`；`last_activity`→`lastActivityAt`（+`lastActivityType`）；`action`→`action`；`result`→`result`。

### 2.3 来源与落点（三种候选，取决于 F34 决策点②）

F34 的检测器落点尚未定稿（决策点②：cherry 主进程 / U0 桥侧 / 混合；`B0_design.md:105-106`）。接口必须**与落点解耦**：

| 候选落点 | 事件出口 | f27 消费路径 | 风险 |
|---|---|---|---|
| **A. cherry 主进程**（`B0_design.md:106` A） | 主进程事件总线（既有 `sessionStreamBus` / `emitChildTerminalFrame` 同型，`assets.md:40`）→ 渲染层订阅 | f27 经既有 `agentSessionStream` / GES 订阅；**推荐**（与 f27 现有主进程通路同源） | 主进程改动须重启 dev；与 f27 WP-D 写面同文件风险 |
| **B. U0 桥侧**（`B0_design.md:106` B） | 桥 `GET /api/event` SSE（`signal.md:26-32`） | f27 渲染层过滤 `sessionID` 后消费；需按**桥面词表**（`session.next.*`） | 桥是共享面 + 故障面（I2）；词表错配（BLK-3）；桥面不做会话过滤（`signal.md:153`） |
| **C. 混合**（`B0_design.md:106` C） | 两源 | 必须先经主进程归一为**单一面**，否则 f27 收到双重事件 | 双源竞态/重复；不推荐首版 |

**推荐**：**主进程作为唯一 fan-in**——无论仲裁器在桥侧还是主进程，都在 cherry 主进程归一成上述事件后再给渲染层。理由：
1. f27 现有消费面就在主进程事件流（`tasks.md:54`；`assets.md:40` A10）；
2. 避免把桥面词表（`session.next.*`）泄漏进 f27（`signal.md:55-56` BLK-3 复现路径）；
3. 主进程可做 `revision`/去重/会话过滤（桥面全局透传，`signal.md:153`）。

**ID 命名空间**（重要）：f27 C1 节点 id 为 cherry 会话 id；F34 仲裁器以核 `ses_` id 为主（`signal.md:196`；`assets.md:30` A1 的映射）。因此：
- 事件**必须**携带 `sessionId`（核 id，权威）；
- 源侧能解析则带 `cherrySessionId`；不能则 f27 用既有 `getKernelSessionMapping` / `resolveGovernanceChildId` 反向解析（`assets.md:30`）；
- 解析失败不得丢弃事件，应保留 `sessionId` 以「未映射节点」呈现（fail-visible，不静默）。

### 2.4 频率与背压

| 项 | 规定 | 依据 |
|---|---|---|
| 推送时机 | **仅状态转移**：`suspected → arbitrating → terminated/cleared`；不推活动流、不推心跳 | `AGENTS.md §4.16`（禁无界循环）；`signal.md:68`（白名单只判活动） |
| 周期 | **零周期事件**；面板打开/重连时**拉一次快照**（§2.5） | 同上 |
| 合并 | 同一 `sessionId` 在 1s 内多次转移合并为最后一帧（`revision` 最大者） | 背压 |
| `silenceMs` 刷新 | **不推送**；渲染侧用 `lastActivityAt` 与本地时钟推算（可选 1s UI tick 仅作用于已显示的疑似节点） | 避免 N 节点 × 高频事件 |
| 重连 | 快照 + `revision` 重置；旧 `revision` 丢弃 | 防旧帧覆盖 |
| 失败 | 事件投递失败不影响仲裁动作；f27 以快照兜底；动作结果以 `result` 为准 | 呈现与治理解耦 |

### 2.5 f27 消费点（WP-A / WP-B / WP-C / WP-E / WP-F）

| 消费点 | 现状 | B6 需要的最小改动 | 证据 |
|---|---|---|---|
| **WP-A 模型** | `buildClusterTree({rootId,nodes,stateOf})`；`ClusterTreeNodeVM` 九字段 | 新增**可选** `arbitrationOf?: (id) => ArbitrationOverlay \| undefined` 输入 + `ClusterTreeNodeVM.arbitration?` 输出；**纯函数透传**，不读时钟/网络；`state`/`stats` 不变 | `clusterTree.ts:104-110,156-239` |
| **WP-B 可视** | 未开工（IS2） | 徽标/状态文案/静默时长；`arbitrating` 时终止按钮 loading/禁用；`terminated(confirmed=false)` 显示「未确认」而非「已终止」 | `topology.md:86,204` |
| **WP-C 呼吸态** | `clusterActivity(stats)` 只读 `stats.running` | **不改**；疑似节点仍计入 running | `clusterTree.ts:255-265` |
| **WP-E 性能** | 布局基于 `order/depth` | **不改**；徽标为行内元素，不改变行高/布局输入 | `clusterTree.ts:301-331` |
| **WP-D 动作** | 终止/留言已实现 | 仲裁呈现本身**不新增动作**；人工处置复用现有入口（§三） | `useClusterTreeActions.ts:80-100` |
| **WP-F 证据** | 双通道计划 | 增加：通道 A 叠加映射/徽标单测；通道 B 用 f34 短窗口 env（5~30s）冻结夹具 → 树徽标 → 人工终止 → 终态逐环机判 | `tasks.md:65-82`；`assets.md:189`（短窗口） |

**快照接口（建议）**：`getArbitrationSnapshot(rootSessionId): ArbitrationOverlay[]`（主进程 → 渲染层，或渲染层 GES 内存镜像）。若 F34 已有等价查询（`/api/blackbox/pending` 类），复用其数据面，不另造第二套账本（`signal.md:173`）。

### 2.6 事件帧落位（`§4.12`）——未决

`AGENTS.md §4.12` 要求「eurekaagent 独有的 schema（含事件帧契约，不区分进程内或跨进程）权威定义落 `public/schema/`」。但既有 `subagent-terminal` 帧是内部 raw（`assets.md:40`）。两种处置：

| 选项 | 内容 | 影响 |
|---|---|---|
| **E-A（推荐首版）** | 作为内部事件 add-only 扩展（与 `emitChildTerminalFrame` 同型），在 f34 ledger 登记字段约定 + 投影测试钉死；**暂不入 public** | 低摩擦；但与 §4.12 字面存在张力，需 Geass/人类备案 |
| **E-B** | 新增 `public/schema/subagent/subagent_arbitration_event.schema.json`（s0601 MINOR） | 合规最稳；增加契约审批链，B6 需等契约 |

> 若 f27 只做**展示**、不持久化、不跨模块导出，E-A 可解释为「内部事件」；一旦该事件被其他模块消费或写入导出包，应升 E-B。**列为 U6，请人类/Geass 裁定。**

---

## 三、f27 WP-D「终止 + 上级留言」能否作为 F34 仲裁的人工处置入口

### 3.1 可以复用的部分

| WP-D 能力 | 位置 | 对 F34 人工处置的价值 |
|---|---|---|
| `terminateNode(id, 'node' \| 'subtree')` | `useClusterTreeActions.ts:80-87`；主进程 `EurekaAgentService.ts:4918-4952` | 树上一键终止；`node` 语义上对应「单会话」，`subtree` 对应「整棵子树」 |
| 停止链复用 | `stopGovernanceChild`（`EurekaAgentService.ts:4764+`）→ 核 abort + 三态确认 + 终态帧 | 不绕过协调器、不直杀进程；满足 f27 I5 / F34「只 abort 不 delete」 |
| `sendParentMessage(parentSessionId, text)` | `useClusterTreeActions.ts:89-98`；`EurekaAgentService.ts:4984-5036` | 人工向直接上级留说明；空留言短路；鉴权 fail-loud |
| 终态确认口径 | `ok = isGovernanceStopConfirmedState(state)`（`EurekaAgentService.ts:4947`；三态口径 `assets.md:33`） | 与 F34「未确认不得宣称已终止」同源 |

### 3.2 不能直接等同的部分（硬约束）

| # | 约束 | 证据 | 对 F34 的影响 |
|---|---|---|---|
| H1 | **核 `abort` 必然级联后代**；`node` 域只是「先停自身、不主动级联」，但底层 abort 仍会取消运行中的后代 task job | `eng_terminate.md:90-103`（BLK-1，两根级联线）；`EurekaAgentService.ts:4927-4928` | **终止「有健康后代的中间节点」会误杀后代**；人工处置不是真正的「单会话」 |
| H2 | **叶节点除外**：叶无后代，级联为空 → 事实上的单会话 | `eng_terminate.md:96-97`（P1/P2） | F34 仲裁按树级豁免通常只判「叶或全沉默子树」，故 **arbiter 自身终止叶是安全的** |
| H3 | **root 节点不能经 f27 终止**：f27 严格祖先拒绝 + 根=演员自身自终止拒绝 | `draft_subagent_cluster_actions.schema.json:26`（FORBIDDEN）；`EurekaAgentService.ts:4955-4972` | 若 F34-E 仲裁根会话（`B0_design.md:45` I3 含根），**f27 WP-D 不是其处置入口**；需输入栏/U6/专用确认通道（U3） |
| H4 | 外部看护（F34-D）**没有合法 actor**：`sendParentMessage` / 终止闸门要求 `actorSessionId` | `assets.md:41`（A11）；`EurekaAgentService.ts:4962-4970` | F34-D 不能直接调用 WP-D；F34-E 须定义「谁作为 actor」（根/树所有者） |
| H5 | **送达 ≠ 被处理**：父被阻塞时 prompt 不会生效 | `assets.md:144`；`eng_terminate.md:187-199`（E-3） | 人工留言可作「人类说明」，但不能替代 F34 的机→父结构化信号；`delivered:false` 必须如实显示 |
| H6 | `ok:false` 常见（`unknown`/`idle`/`stopping` 均非确证） | `EurekaAgentService.ts:4887-4896`；`assets.md:33` | 人工处置后 UI 不得把 `ok:false` 显示成「已终止」 |
| H7 | 终态原因当前固定 `human_aborted` | `assets.md:31`；`EurekaAgentService.ts:4855` | 人工处置的语义是「人类中止」，不是「仲裁终止」；两者在审计面必须可区分 |

### 3.3 复用边界（结论）

| 场景 | 可否用 WP-D 作人工处置 | 条件 |
|---|---|---|
| 疑似卡死的是**叶/最深沉默节点** | **可以** | 用 `terminateNode(id,'node')`；结果按 `ok` 显示；留言可选 |
| 疑似卡死的是**有健康后代的中间节点** | **暂不可以（除非接受级联）** | 需 F34 E-1「单会话终止模式」落地；在此之前 UI 只能显示「终止子树」并明确警告，或由 F34 仲裁器自行终止（不经 f27） |
| 疑似卡死的是**根会话** | **不可以** | f27 严格祖先/自终止拒绝；走输入栏或 U6 人类通道（U3） |
| 人工只想**留说明**给上级 | **可以** | `sendParentMessage`；但父被阻塞时 `delivered:true` ≠ 已处理 |
| F34-D（本工程侧） | **不可以** | 无 actor、无 eureka UI 节点；走 F34-D 自己的可见通道 |

### 3.4 并发与幂等（arbiter × human）

- f27 WP-D 与 F34 仲裁器可能**同时**终止同一会话。既有 `ChildSessionCoordinator` 有 `stopConfirmations` 防重复（`assets.md:33`），但两侧拿到的 `reason` 可能不同（`human_aborted` vs `hang_suspected`）。
- 建议：
  1. **终止动作幂等**：以第一次受理为准；后到者只观察结果，不重复 abort；
  2. 事件 `result.terminatedBy` 记录 `arbiter | human | cascade`（最后写入者不代表原因）；
  3. f27 人工动作优先呈现为「人工中止」；仲裁器若观察到已被人工终止，应发 `cleared` 并把结果记为 `outcome:'human-terminated'`，不得再宣称「仲裁已终止」；
  4. 仲裁器与人工动作都要经 `stopGovernanceChild`（f27 I5），**禁止**为并发另造直杀路径。

---

## 四、跨线协同要点（`§4.15` / `cross-branch-coordination`）

### 4.1 共享面清单

| 共享面 | 谁在用 | 风险 | 协同要求 |
|---|---|---|---|
| **核（opencode）** | 全机 1 核；f27 经桥调 abort；F34 计划定向改核（E-1/E-2/E-3，`B0_design.md:176-186`） | F34 若改变 `abort` 默认语义，可能破坏 f27 `subtree`/`node` 行为 | **`abort` 默认 subtree 语义必须保持**；新增 `terminate(mode)` 而不改旧语义（`eng_terminate.md:118-124`）；改核授权逐项走 §4.2/§4.5 + 人类（`eng_terminate.md:251-270`） |
| **U0 桥（8770）** | 全机 1 桥；f27 留言/终止经桥；F34 可能把检测器/事件放桥侧（决策点②） | 桥是 I2 要防的故障面；桥重启影响所有实例 | 重启/替换须先协同通告 + ack + 避让窗口（`AGENTS.md §4.15`）；桥侧新增 tap 不得改变既有转发语义 |
| **cherry 主进程** | f27 WP-D 已写入 `EurekaAgentService.ts` / `sessionStreamIpc.ts` / `preload/index.ts`；F34-E 实现很可能再触同文件 | 同文件写面冲突（尤其 `EurekaAgentService.ts`） | **文件级隔离**：F34 仲裁器放新文件；对既有文件只做**追加段**；先协调顺序/占位，禁止互相覆写（I-4） |
| **渲染层** | f27 写 `services/subagent/clusterTree.ts`、`pages/agents/components/ClusterTree*`、`hooks/useClusterTreeActions.ts` | F34 若自行画徽标会越权 + 双源 | **f27 拥有呈现写面**；F34 只提供事件/字段；F34 不改 f27 渲染文件 |
| **public/schema** | f27 `subagent_cluster_actions` 1.0.0 待批（`tasks.md:15`）；F34 拟动 `subagent_signal` + `subagent_limits`（`assets.md:254-264,191-204`） | 不同文件，无同文件冲突；但消费者同期演进 | **D3=A**：先 f27 contract，再 f34 各自 s0601；不得把 f34 契约塞进 f27 未批版本 |
| **dev 实例 / 端口** | 多支线并行；f27 与 f34 都需 dev 重启 | 端口撞号/进程误杀 | offset 领用 + `OFFSET_REGISTRY`；只杀自身 PID 族；禁按进程名；测试装置无窗 + deadline（`AGENTS.md §4.15/§4.16`） |

### 4.2 写面隔离（建议）

| 归属 | 允许写 | 禁止写 |
|---|---|---|
| **f27** | `services/subagent/clusterTree.ts`；`pages/agents/components/ClusterTree*`；`hooks/useClusterTreeActions.ts`；f27 的 IPC 段 | 不得定义仲裁语义 / 自造仲裁事件 / 改 F34 的检测器 |
| **F34-E** | 新的仲裁服务文件（主进程）；`modules/模块0_核适配层/*`；核定向改动（授权内）；f34 ledger/测试 | 不得改 `clusterTree.ts` / `ClusterTree*.tsx` / `useClusterTreeActions.ts`；不得在 `subagentState.ts` 增加第 10 态 |
| **共享文件**（`EurekaAgentService.ts` / `sessionStreamIpc.ts` / `preload/index.ts`） | 各自**追加独立段**；改动前在协同锚点登记 | 不得覆盖对方已落段落；不得改动对方通道常量 |

### 4.3 时序（与协同锚点 `§六` 对齐）

| # | 支线 | 任务 | 依赖 | 并行性 |
|---|---|---|---|---|
| 1 | f27 | contract 人类裁决 → Geass 落 `public/schema/subagent/subagent_cluster_actions.schema.json` 1.0.0 + CHANGELOG + 投影测试 | 无（当前硬阻塞，`tasks.md:15`） | 与 #3 并行 |
| 2 | f27 | 基线 IS2 `{B,C,E}`（**不含仲裁语义**） | #1 | 与 #3/#4 并行 |
| 3 | f34 | v3 全文 → GN-004 三审 → 人类批准 C-f34-1 | 无（与 #1/#2 不同写面） | 与 #1/#2 并行 |
| 4 | f34 | 冻结仲裁事件/投影接口（本文件为候选） | #3 | **可在 #3 过程中先行**（接口草案） |
| 5 | f27 | 追加批 B6：WP-A 叠加注记 → WP-B 徽标 → 双通道 | #2 + #4 + D1=A | 串行点 |
| 6 | f34 | E/D 实现 + 双通道（含多级嵌套） | #3（实现）；#4（与 f27 对齐） | 与 #2 并行 |

- **串行点**：B6 必须等 #4 接口冻结；f27 不得自造仲裁事件（协同锚点 `§六` 明示）。
- **并行点**：#1/#2 与 #3 可并行；#6 与 #2 不同写面，可并行。
- **建议加一个非阻塞预埋**：f27 IS2 的 WP-A/WP-B 在实现时**预留可选 `arbitrationOf` / `arbitration?` 注入口**（默认缺省 = 无叠加），这样 B6 只做填充与徽标，不需重构 WP-A/WP-B。该预埋不改变 C1 语义、不阻塞 IS2。

### 4.4 是否需立协同锚点？

**不需要另立**——协同锚点已存在：[20261019_模块0_F34F27_集群树仲裁联动协同.md](file:///d:/eureka_agent/.trae/documents/20261019_模块0_F34F27_集群树仲裁联动协同.md)（v0，2026-10-19 19:10）。本文件是该锚点的**接口附件**。

但须补齐三项纪律动作：

1. **正式回应节**：f34 线须在锚点 `§八「f34 回应」`追加姿态声明 + 对 D1/D2/D3 + `§六` 任务切片（#3/#4/#6）的逐项表态（接受/修正/附条件）。**本文件不代替回应节**（公理 3：锚点为准）。
2. **监听**：f34 作为对方支线，按 I-11 默认每 2 分钟重读锚点（有非涉争执行面 → 异步监听），直至共识或升级。
3. **停手边界**：f27 已在锚点 `§四` 停手仲裁联动设计面；f34 **不得**在共识前替 f27 设计 C1/徽标/WP-D 扩展；本文件只给接口候选。

### 4.5 协同红线

- 不按进程名/「他路在场」判阻塞；只判本实例槽位端口 + 资源阈值（`AGENTS.md §4.15`）。
- 共享核/桥重启/替换必须协同通告 + ack；只杀自身 PID 族。
- 一切测试装置无窗 + 内建 deadline + 资源阈值；单次测试 ≤5min（`§4.16`）。
- 契约变更、独立审查、`[V]` 节点、写入保护照旧；**协同共识 ≠ 免审**（skill §十二）。

---

## 五、依赖与先后（F34 实现 vs f27 IS2 解冻）

### 5.1 依赖方向（一句话）

> **F34 → f27 是单向供给**：F34 产出「仲裁事件/投影」，f27 消费它做呈现。
> **F34 实现不依赖 f27 IS2/UI**；**f27 B6 依赖 F34 接口冻结**；**f27 基线 IS2 不依赖 F34**。

### 5.2 三条依赖的精确表述

| 依赖 | 方向 | 是否阻塞 | 证据 |
|---|---|---|---|
| F34 仲裁 → f27 节点呈现 | f34 → f27 | **不阻塞 f34 实现**；只阻塞 f27 B6 | `tasks.md:101-106`（B6 前置）；`topology.md:320-324`（v4 登记） |
| f27 WP-D 终止链 → F34 复用 | f27 → f34（已落地） | **不阻塞**：WP-D 已在 B1 完成（`tasks.md:54`）；F34-E 可直接复用 `terminateClusterNode` / `sendClusterParentMessage` | `EurekaAgentService.ts:4918-5036` |
| f27 contract 1.0.0 → f27 IS2 | 内部 | **硬阻塞 f27 IS2**（`tasks.md:15`，`awaiting_human`） | `tasks.md:15`；`public/schema/subagent/` 当前无该文件（仅 4 个既有 schema） |

### 5.3 推荐排法

1. **f27 IS2 不等 f34**：先按既有 C1/C2 完成 B/C/E（不含仲裁语义）。这符合 f27 spec 的输入契约（f34 不在其输入表内，`spec.md:68-77`）与协同锚点停手范围的例外②（`§四`）。
2. **f34 并行推进 v3 + 接口冻结**：v3 定稿前，本文件作为接口草案；v3 定稿后，把事件字段/状态映射抄入 v3 全文（或反向引用本文件），冻结为 #4。
3. **f27 B6 最后做**：前置 = IS2 完成 + f34 #4 冻结 + D1=A 获裁。B6 只做叠加与徽标，不重写 WP-A/WP-B。
4. **若人类希望零返工**：允许 f27 IS2 在 WP-A/WP-B **预留可选注入口**（不改变现有行为）。这是唯一推荐的“提前耦合”，且不构成对 f34 的依赖。

### 5.4 谁先谁后（结论）

- **可并行**：f27 IS2（基线） ∥ f34 v3/实现 ∥ f27 contract 审批。
- **必须串行**：f34 接口冻结 → f27 B6；f27 contract 落定 → f27 IS2；f34 v3 批准 → f34 实现。
- **不得**：f27 等 f34 才能启动 IS2（会无谓阻塞 S5）；f34 等 f27 UI 才能实现仲裁（会把治理机制绑在产品视图上，违反 F34 的独立性）。

---

## 六、推荐与未决点

### 6.1 推荐（R1~R8）

| # | 推荐 | 理由 |
|---|---|---|
| **R1** | **D1=A**：不改 C1 `state`，新增可选 `arbitration?` 叠加 | 不污染唯一状态机（f27 I2）；f27 基线不被 f34 阻塞 |
| **R2** | **D2=A**：f27 WP-D 终止载荷不变；F34 在自己的调用层携带 `cause=hang_suspected`（内部 raw，add-only） | 避免未批的 1.0.0 再变更；`cause` 已是内部 raw（`assets.md:40`） |
| **R3** | **D3=A**：先批 f27 contract 1.0.0，再各自 s0601 f34 契约 | 解硬阻塞、互不拖累 |
| **R4** | 仲裁状态用 `failed(timeout)` 落基础态 + `payload.kind='hang_suspected'` 表达语义；**不新增 failureKind** | `failed(timeout)` 已合法（`assets.md:67`）；新增枚举面大 |
| **R5** | 事件 = **转移触发 + 快照拉取**，主进程 fan-in；`silenceMs` 渲染侧本地推算 | 避免高频/双源/词表错配（`signal.md:55-56`） |
| **R6** | f27 IS2 **预留可选注入口**（默认无叠加），B6 只填充 | 零返工、不阻塞 |
| **R7** | 人工处置：叶/最深沉默节点可复用 WP-D `node`；中间节点需 E-1；root 走非树通道 | BLK-1 未解前 `node` 会级联（`eng_terminate.md:90-103`） |
| **R8** | 复用现有协同锚点；F34 正式回应节由 f34 责任 agent 追加；共享核/桥/端口按 `§4.15` | 锚点为准（公理 3）；不静默、不私了 |

### 6.2 未决点（显式保留，不得沉默）

| # | 未决点 | 影响 | 建议归属/处置 | 阻塞级别 |
|---|---|---|---|---|
| **U1** | F34 检测器落点（决策点②：主进程/桥/混合） | 决定事件出口与 f27 订阅路径 | f34 v3 + 人类 | 高（接口实现） |
| **U2** | 终止「已终止」是否要求 E-1 单会话模式；`node` 是否仍级联 | 人工处置中间节点的安全性 | f34 E-1 + 人类 | 高（人工处置） |
| **U3** | 根会话被仲裁时的处置通道（f27 严格拒绝） | 根卡死无法经树处置 | 人类 + f34（输入栏/U6） | 高（全覆盖） |
| **U4** | 核 `ses_` id ↔ cherry 会话 id 的映射方向与失败呈现 | 事件能否落到正确节点 | f34 + f27（既有映射） | 中（可实现兜底） |
| **U5** | f27 `blocked` 与 F34 `awaiting_human`/树级豁免的口径对齐 | 可能一边豁免、一边判疑似 | 双方 + 人类 | 中（误杀风险） |
| **U6** | 仲裁事件帧是否落 `public/schema/`（`§4.12`） | 契约合规 vs 审批成本 | Geass + 人类 | 中（合规） |
| **U7** | 「已终止但未确证」如何呈现（保持 arbitrating vs 标 terminated+confirmed=false） | 不得撒谎 vs 语义连续 | 双方 + 人类 | 中（呈现） |
| **U8** | 自然完成与 abort 的竞态（succeeded 竞态） | 误标「已终止」 | f34 + f27 | 中（正确性） |
| **U9** | arbiter/human 并发终止的 `terminatedBy` 与优先级 | 审计与呈现二义 | 双方 | 低（可先幂等） |
| **U10** | 是否展示「豁免」 | 可能造成「为何没标红」的误解 | 建议不展示（清除即可） | 低 |
| **U11** | 视觉权威归 f30（徽标造型/颜色） | f27 不得自行定稿视觉 | f30 收敛段（协同锚点 §二） | 低（非阻塞） |

### 6.3 送协同锚点 `§八` 的回应要点（供 f34 责任 agent 抄用/修订）

- **姿态**：f34 接受“联动 f27”的人类裁决；**同意 f27 已停手仲裁联动设计面**；f34 在共识前不替 f27 写 C1/徽标/WP-D 扩展。
- **对 D1/D2/D3**：**接受 A/A/A**（与发起方主张一致）。
- **对 `§六` 任务切片**：
  - #3（f34 v3 定稿 + 三审 + C-f34-1）：**接受**；
  - #4（冻结仲裁事件/投影接口）：**接受**；交付物 = 本文件升级为冻结接口表（含 U1~U11 裁定）；
  - #6（f34 实现 + 双通道）：**附条件接受**——实现不依赖 f27 IS2，但终止/上报路径若需改动 `terminateClusterNode` 语义，先在本锚点登记（`§三-2` 约定）。
- **新增请求**：请人类一并裁定 U3（root 处置）与 U6（事件帧落位），否则 B6 的「已终止」呈现无法闭合。

### 6.4 三段交接（`rules-5 §二`）

- **(1) 工程过程**：读 f27 四锚 + f34 B0 §十二 + v3 signal/assets/eng_terminate + 协同锚点 v0 + `cross-branch-coordination` → 核对 f27 现役代码（`clusterTree.ts` / `useClusterTreeActions.ts` / `EurekaAgentService.ts` / `subagentState.ts`）→ 核对 public schema 现状（`subagent_cluster_actions` 尚未落）→ 产出本文件。
- **(2) 交接状态**：**未闭合**——接口候选 v0；待 f34 v3 定稿 + 协同锚点逐条共识 + 人类 D1~D3/U3/U6 裁定。
- **(3) 最终结果**：本文件落盘；给出状态映射（1 表）、事件契约（14 字段 + result 子结构）、WP-D 复用边界（7 条硬约束 H1~H7）、共享面/写面/时序、依赖方向、R1~R8 + U1~U11。

---

## 七、附：s0401 写前闸门判定记录（本次唯一写动作）

| 项 | 内容 |
|---|---|
| 目标路径 | `d:/eureka_agent/.trae/specs/f34-subagent-hang-guard/ledger/v3/f27_iface.md`（**新建**） |
| 场景归类 | **工程交接锚点辅助件**（支线 ledger；非核心资产、非跨模块破坏性动作、非 `public/`/`.trae/rules/`/根 `AGENTS.md`） |
| 命名/格式 | 位于 f34 既有 `ledger/v3/`；Markdown 带锚位/依据/状态/修订记录/三段交接；与 v3 既有件同构 |
| 判定 | **ALLOWED**（放行，回常规写盘） |
| 回滚锚点 | 新文件，删除即回滚；无既有资产被覆盖 |
| 影响面 | 仅新增本文件；**未修改**任何代码、f27 四锚、协同锚点、public 契约 |

---

## 八、证据索引（file:line）

| 主题 | 锚点 |
|---|---|
| f27 C1 九字段 / 6 桶 / `terminated` | `cherry-studio-v1.9/src/renderer/src/services/subagent/clusterTree.ts:45-72,115-125,230-235` |
| f27 9 态 / 投影 / `unknown` | `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts:21-30,71,92,96-100` |
| f27 WP-A 构建输入 | `clusterTree.ts:104-110,156-239` |
| f27 WP-D hook | `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts:5-19,80-100` |
| f27 主进程终止/留言 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:4884-4952,4962-5036` |
| f27 终态原因 / 帧 | `EurekaAgentService.ts:4633,4652,4684+`（`assets.md:40` A10） |
| f27 契约现状 | `.trae/specs/f27-agent-cluster-tree/tasks.md:15`（contract awaiting_human）；`ledger/draft_subagent_cluster_actions.schema.json:62-105` |
| f27 B6 候选 | `.trae/specs/f27-agent-cluster-tree/tasks.md:101-106`；`topology.md:320-324`；`note.md:55,63` |
| 协同锚点 D1/D2/D3 | `.trae/documents/20261019_模块0_F34F27_集群树仲裁联动协同.md:67-104` |
| 协同停手/任务安排 | 同上 `§四:56-63`、`§六:91-104` |
| F34 联动方向 | `.trae/specs/f34-subagent-hang-guard/ledger/B0_design.md:192-197` |
| F34 信号源/白名单/树级活动 | `ledger/v3/signal.md:68-160,164-176,220-233` |
| F34 既有资产（A1/A2/A3/A10/A11/A13） | `ledger/v3/assets.md:30-45` |
| F34 终止语义 / BLK-1 / E-1/E-2/E-3 | `ledger/v3/eng_terminate.md:39-58,88-144,148-226,251-270` |
| F34 参数/信号契约/红线 | `ledger/v3/assets.md:191-204,229-264,323-330` |
| 共享面/重启纪律 | `AGENTS.md §4.15`；`§4.16` |
| schema 落位 | `AGENTS.md §4.12` |

---

*文件：`.trae/specs/f34-subagent-hang-guard/ledger/v3/f27_iface.md`｜只读产出（2026-10-19）｜状态：**接口候选 v0 / 未闭合**｜下一步：f34 v3 定稿 → 协同锚点 §八 正式回应 → 人类 D1~D3/U3/U6 裁定*
