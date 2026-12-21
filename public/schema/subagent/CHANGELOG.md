# subagent 契约 CHANGELOG（public/schema/subagent/）

> 依据 rules-3 §六（契约版本化规则）：每条变更登记四要素 = 版本号 / 变更内容 / 变更原因 / 影响范围。
> 语义版本：MAJOR（字段删除、类型变更、必填性反转）/ MINOR（新增可选字段、新增节）/ PATCH（描述修正、默认值调整）。
> 任何对冻结契约的修改必须走 s0601 正式流程（经 GN-004 审查与人类批准），不得直接编辑 `public/` 文件。

---

## 2026-11-06 —— f39 V1 统一终止语义（cluster/root MAJOR 2.0.0 + state MINOR 1.2.0 + tree 1.0.0 不变；经 s0601，**人类 2026-11-05 chat 显式批准**）

> 授权链：人类 2026-11-05 最终裁决（终止 = 目标 + 所有仍在运行的下级 run；run 级统一；会话可续接/同 task_id 新 run 重激活；父 `waiting_children` 不阻塞 background；活动范围终止；root 统一记录）；s0601 上交 `f39-v1-cluster-actions-2.0.0-20261105`；W0 草案与验证 = `.trae/specs/f39-unified-termination/w0/**` + `test_reports/f39/w0/**`；执行 = Geass；落位证据 = `test_reports/f39/geass_landing_20261105/**`（含写前快照 / 落位后校验 / 回滚）。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `subagent_cluster_actions.schema.json` | 1.2.0 → **2.0.0（MAJOR）** | ① `TerminalRecord` 新增 `targetRunId?`、`targetTurnId`、`targetTurnSource`、`affectedRuns[]`、`kernelOnlySessionIds[]`、`cascade[]`；② 新增 definitions `RunAffectState`、`RunAffectCause`、`AffectedRun`、`CascadeEntry`、`TargetTurnSource`、`KernelAbortResponse`；③ `affected[]` 语义 = `affectedRuns[].sessionId` 去重投影（target 仅在自身有运行 run 时进入；全 kernel-only 允许 `[]`）；④ `AffectedRun` allOf：`cause=cascade ⇒ cancelled`、`cause=human_terminated ⇒ cancelled`、`cause∈{arbitrated,hung,timeout} ⇒ failed`；⑤ `cascade[]` 条目固定 `cancelled/cascade`，只覆盖有 cherry id 的后代 run；⑥ 共享 `TerminalCause` **不增** `cascade`/`hung`；`ClusterTerminateScope` 保留 `node` 仅 legacy 兼容、产品退役；⑦ `ClusterTerminateResult.record` oneOf = `TerminalRecord` 或 `RootTerminalRecord` 2.0.0 | f39 统一终止：一次调用一条聚合 run 级 record；连带终止可辨；核 `K_target` 权威；活动范围终止（target 空闲不 no-op 后代）；`scope=node` 产品退役 | cherry main/preload/renderer；f27 集群树；f34 guard/root；U0 桥；`useClusterTreeActions`；`ReceiptDrawer`；契约测试 fixture；global stop；terminalFacts 7 点；Tabs/Topics usage |
| `root_terminal_record.schema.json` | 1.0.0 → **2.0.0（MAJOR）** | ① `actor` 由 `guard` 扩为 `guard\|human`；`state` 由 `failed` 扩为 `cancelled\|failed`；② `cause` 用独立 `RootTerminalCause={arbitrated,hung,timeout,human_terminated}`（**不含 cascade**）；③ 新增 `targetRunId?`、`targetTurnId`、`targetTurnSource`、`affectedRuns[]`、`kernelOnlySessionIds[]`、`cascade[]`；④ `allOf`：guard ⇒ failed/arbitrated\|hung\|timeout；human ⇒ cancelled/human_terminated；`cause=human_terminated ⇒ actor=human`；`state=failed ⇒ actor=guard`；⑤ root run 级例外：`affectedRuns` 只收根后代 run，不含根 run；根 run 由 `targetRunId` 承载；⑥ `affected = unique(affectedRuns.sessionId) \\ {targetSessionId}`、`kernelOnlySessionIds` 不含根自身、`cascade` 不含根；⑦ `affectedRuns`/`kernelOnlySessionIds` minItems 0；`evidence` minItems 2 不变 | 人类补裁 A（root 统一 `guard\|human`）+ human 全局停止纳入记录；旧 `human FORBIDDEN` 被推翻 | f34 根路径；global stop；f27 UI `TerminalRecordLike`；cherry main；`EurekaAgentService.rootTerminal.test.ts`；`clusterActionsContract.test.ts`；module12 `types.ts`/`NodeActionPanel`/`ReceiptDrawer` |
| `subagent_state.schema.json` | 1.1.0 → **1.2.0（MINOR，additive）** | ① ERRATA：终态不可逆仅对**该 run**；新 run = 新 incarnation 记录；② 新增 definitions `NodeActivity`（`running\|waiting_children\|completed\|terminal\|idle\|unknown`）与 `RunIncarnation`；③ 新增可选只读顶层投影 `nodeActivity` / `runIncarnation`（**不进入 states/transitions/derivedProjections**）；④ `states` 仍 9、`baseStates` 5、`terminalStates` 4、`transitions` 12 条不变；`isRunning` 仍 `{spawning,running,settling}`；⑤ 不新增 terminal→running 转移边；`deriveProjections(state)` 签名/输出不变；`coerceLegacyState` 行为不变；新增独立 `coerceNodeActivity`（描述性口径） | run 级可续接 + 父等待后代（activity-scoped，v12-v14 人类终裁）；`waiting_children` 是节点活动投影，不是 run 状态 | f27 `subagentState.ts`、module12 `state.ts`/`clusterTree.ts`/`rootPhase.ts`、M13、f34 guard、测试；消费者审计见 f39 spec §5.3.1 |
| `subagent_tree.schema.json` | **1.0.0（不变）** | 仅文档/投影口径补注：节点 id = `sessionId`（全局唯一）；跨回合存在复用 `usageInstances` reuse 实例（`reuse:<origin>:<child>`）；不引入 occurrence 节点；`turnArchive` 0 交集不变量保留。**结构零改动**（结构 diff = 0） | 跨回合存在性用既有 usage 机制承载，不破坏 tree id 唯一性（v10 P0-1） | f27 树/归档、module12 tree/archive、测试；**无结构变更** |

### 兼容性与不变量

- **MAJOR 理由**：`root_terminal_record` 旧 `actor=guard` / `state=failed` 的 const 与 human FORBIDDEN 被推翻；`cluster_actions` 的 `affected` 语义由「仅后代」改为「含 target（条件化）」，`TerminalRecord` 新增必填 run 级字段。按 rules-3 §六为 MAJOR；下游须同窗口适配，不得静默降级到 1.3.0。
- **state 为 MINOR**：仅新增可选只读投影与 definitions；状态机本体（states/baseStates/terminalStates/failureKinds/transitions/derivedProjections）与 1.1.0 逐条一致（W0 `check_invariants.py` 4/4）。
- **tree 不升版**：结构零改动；仅 description/$comment 口径补注。
- **共享闭集**：`TerminalCause` 无 `cascade`/`hung`；`cascade` 只在 `cascade[]` 条目与 `RunAffectCause`；`hung` 只在 `RootTerminalCause` 与 `RunAffectCause`。
- **记录身份分形**：`scope=root` / `parentSessionId=null` ⇒ `RootTerminalRecord`；`scope=node|subtree` / `parentSessionId` 非空 ⇒ `TerminalRecord`。
- **V2 核授权另轴**：`KernelAbortResponse`（`affectedSessionIds` = K_target）已在契约内定义；核侧 `abort/terminate` 返回该形状 + `cancelBackgroundJobs` parent 递归为 **V2 核授权项，不写 `public/`**，登记见 `test_reports/f39/geass_landing_20261105/V2_KERNEL_AUTHORIZATION.md`。

**契约测试**：JSON parse + Draft-07 meta 4/4；W0 fixtures 按落位 schema 复验（cluster 10 / root 10 / state 4 / tree 2，含正例/反例）；与 W0 draft 的差异仅 `title`/`description`/`$comment` 与 `$ref` 文件名去 `.draft`（机器对照通过）；tree 结构 diff = 0；逐文件 SHA256 见 `test_reports/f39/geass_landing_20261105/post_snapshot.json`。证据 = `test_reports/f39/geass_landing_20261105/validation.json`。

**回滚**：按 `test_reports/f39/geass_landing_20261105/pre_snapshot.json` 还原 4 个 subagent 契约到基线（cluster 1.2.0 / root 1.0.0 / state 1.1.0 / tree 1.0.0）；撤销本条与根 CHANGELOG 同日条目；不得删除历史 CHANGELOG。详见 `ROLLBACK.md`。

---

## 2026-10-01 —— SB0① 首轮契约冻结（新增 4 份，经 s0201，人类 H3′ 授权前置）

> 设计权威 = `.trae/documents/f14-session-abstraction/plans/01_子会话基础设施奠基设计.md` §2~§7；spec = `.trae/specs/f14-session-abstraction/spec.md` §6.5 SB0；授权 = 人类 H3′（2026-09-30，H2′ V3）`public/schema/subagent/**` 写入授权；变更档 = `.trae/documents/20261001_模块0_子会话契约冻结.md`。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `subagent_spec.schema.json` | **1.0.0（新增）** | 子会话身份规格四轴语义模型：`id`（sessionId 全局唯一）/ `parentId`（string\|null，null=根/人类会话）/ `depth`（integer≥0，派生字段）/ `origin` 枚举 [user, subagent, governance, channel, internal, unknown] / `role` 枚举 [worker, governor, reviewer, authorizer, recorder, explorer, unknown] / `authority` 枚举 [none, read, advisory, adjudicative, contract-writer, unknown] / `meta`（派生：{displayName, visualMark}，由 role×authority 查表）。四轴均含一等显式值 `unknown`（禁止缺省兜底）；非法值 = fail-loud。 | f14 子会话抽象奠基（SB0① 首轮冻结）：现状四轴（origin/role/authority/depth）被压进 `kind`/`name`/`source` 三个重叠字符串，判定逻辑散落多处、无唯一真相源。 | **新增契约面，无既有依赖方**：首批消费方 = f14 SB1 E53 起（U0/U5p/U6 存根扩展 + 渲染层投影）。 |
| `subagent_state.schema.json` | **1.0.0（新增）** | 子会话唯一状态机：状态集（基态 requested/spawning/running/blocked/settling + 终态 succeeded/failed/cancelled/unknown）、终态集、`failureKinds` [error, human_aborted, timeout]、合法转移表（`transitions` default 即权威冻结表，含 spawning→failed(error)、running→failed(error\|timeout\|human_aborted)\|cancelled、任意非终态→unknown、unknown 为唯一可逆终态）、派生投影 `derivedProjections`（isRunning/isTerminal/isBlocked，const 冻结 expr + states）。非法转移 = fail-loud。 | 收敛既有 ≥11 套状态枚举与 7 类「是否运行中」判定源；运行时须有单一权威状态机。 | **新增契约面，无既有依赖方**：subagent_spec 刻意不复制状态枚举（避免双源）；运行期记录引用本文件定义。 |
| `subagent_tree.schema.json` | **1.0.0（新增）** | 子会话森林契约：节点 {id, parentId, depth, rootId, ancestors, children, batchId}（depth/ancestors/children 为派生字段）+ `rootIds` + `visibility` 段 {downward:true, upward:false, sibling:false}。承载森林不变量 I3.1 无环 / I3.2 深度一致 / I3.3 可枚举 / I3.4 无孤儿（fail-loud 并标记 orphan，不得静默挂根）与可见性/控制力规则 canControl := canObserve := isAncestorOf（严格祖先）。 | 现状无森林契约、≥6 处单指针族以缺省冒充分层；须钉住树形不变量与下向单向限子树可见性。 | **新增契约面，无既有依赖方**。 |
| `subagent_signal.schema.json` | **1.0.0（新增）** | 子会话协同协议信封：`SignalEnvelope`（请示，envelopeKind=signal：requestId / originatorSessionId / signalType[question_card, awaiting_human, notification, governance_status] / level[L1,L2,L3] / route[local, escalate_one, escalate_root] / routeTrace / scope[node, subtree, global]）+ `DecisionEnvelope`（回传，envelopeKind=decision：requestId / originatorSessionId / decision / route / decidedBy / decidedAt），oneOf 分形。承载不变量 I6.1（L3 必 escalate_root，途经层不得停止）、I6.2（routeTrace 与实际路由一致，防请示被吞）；含路由规则（authority 默认表 + L3 覆盖序）；中间层角色（pass_through/gatekeeper/decider）为**描述性声明**（GN-004 O-3：原死定义已移除），其**分类与可注册落地归 SB-C（E58）承接**，不在本契约作字段承载（避免 §2.5 信封膨胀）。违反不变量 = fail-loud。 | 现状无请示/回传信封契约；协同协议需唯一真相源以承载路由与防吞审计。 | **新增契约面，无既有依赖方**：signalType 对齐 U6 SignalType（U6 存根扩展在 SB0 后续步骤）。 |

### 配套落盘（本批）

- 变更档：`.trae/documents/20261001_模块0_子会话契约冻结.md`（`rules-6` 变更追踪闸门，先行落盘）。
- 首轮冻结 = 新增契约面，无既有依赖方破坏；其后变更须按 rules-3 §六 四要素登记并走 s0601。
- 本批配套落盘（同一 SB0① 批次，2026-10-01，均已落盘）：
  - `public/config_template/subagent_role_registry.schema.json` —— **1.0.0（新增）**（元规则唯一落点：role 注册表 + 合法组合矩阵）
  - `public/config_template/subagent_limits.schema.json` —— **1.0.0（新增）**（`maxDepth`/`maxGovernanceDepth`[参考系实现参数] + 并发预算 + timeouts）
  - `public/interface_stub/U0_kernel_adapter.pyi` —— **1.1.0 → 2.0.0（MAJOR）**（`AgentHandle.status` 类型变更 + `spawn_subagent` 签名变更）
  - `public/interface_stub/U5p_subagent_governance.pyi` —— **1.0.0 → 1.1.0（MINOR）**（`Lineage` 增 `depth/parent_agent/role/authority`）
  - `public/interface_stub/U6_human_signal_gateway.pyi` —— **2.1.0 → 2.2.0（MINOR）**（`UiSignal` 增四轴身份字段）


---

---

## 2026-10-20 — f27 IPC 契约 · `subagent_cluster_actions` 1.0.0（新增）

> 依据：f27 集群树 F3/F4（终止 + 可选上级留言）；人类 2026-10-20 批准 f27 IPC 1.0.0；执行 = Geass contract `f27-cluster-ipc-v1.0.0-20261020b`（`execution_succeeded`）；变更档 = `.trae/documents/20261021_模块0_f27技术收尾节点动作与基准.md`。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `subagent_cluster_actions.schema.json` | **1.0.0（新增）** | 集群树节点动作载荷：终止请求 `{sessionId, scope: node|subtree, actorSessionId}`、终止响应 `{ok, state, reason?, scope}`；上级留言请求 `{parentSessionId, text, actorSessionId}`、响应 `{delivered, reason?: empty|unresolved|bridge-error}`。 | f27 WP-D 需要唯一冻结载荷；此前终止/留言只在实现内约定，渲染层与主进程易漂移。 | **新增契约面**：f27 渲染层 hook / 主进程 `terminateClusterNode` / `sendClusterParentMessage`；F34-E 复用终止原语。无既有依赖方破坏。 |

### 兼容性

- 新增契约面，无既有字段删除/类型变更；`actorSessionId` 为 §5.5 越权闸门必需字段。
- 文件：`public/schema/subagent/subagent_cluster_actions.schema.json`，9152B，md5 `15da14ee1051096696ad2306fc7579b5`。

---

## 2026-10-21 — subagent_state 1.0.0 → 1.1.0（MINOR，s0601 动作收据证据门）

> 依据：.trae/documents/20261021_模块0_subagent_state_110动作收据契约.md；人类 2026-10-21 批准 A 方案「授权契约化」；变更原因 = GN-004 HARD-1/HARD-2（A 未覆盖晚到 cause；C 以 remove 绕过终态不可逆）。变更档 = 20261021_模块0_subagent_state_110动作收据契约.md。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| subagent_state.schema.json | **1.0.0 → 1.1.0（MINOR）** | 新增 evidenceKinds（action_receipt / cancel_reason）；新增合法转移 succeeded/failed/cancelled → failed（仅携带 evidence 时，failureKind ∈ error/timeout/human_aborted）；StateTransition 新增可选 evidence 字段 | 终态不可逆需要唯一受控例外：主进程动作收据与桥侧晚到 cancelReason 必须能纠正投影，且不得以 remove/重置历史绕过契约 | renderer/main 状态机镜像、桥 Python 状态机、f27 动作 hook / finish correction；无删除字段、无既有正常路径破坏 |

### 兼容性

- 纯新增（字段/转移/证据类型）；旧调用不携带 evidence 时，终态→failed 仍非法，行为与 1.0.0 一致。
- 证据门只对 terminal → failed 生效；succeeded/failed/cancelled → running 等复活路径仍非法。
- 需同步的镜像：cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts、
  cherry-studio-v1.9/src/main/services/agents/services/channels/subagentState.ts、
  modules/模块0_核适配层/u0_subagent_state.py；漂移由三侧契约套件守护。

---

## 2026-10-23 — `subagent_cluster_actions` 1.0.0 → 1.1.0（MINOR，M13 终止记录）

> 依据：`.trae/documents/20261023_模块0_R0M13裁决包.md` §2.4/§2.5（M13 终判）；变更档 = `.trae/documents/20261023_模块0_M13终止记录契约变更.md`；人类 2026-10-23 批准包 A/F + A~E + 内核 §4.2 定向修改，并显式授权直接写入 public。旧 s0601 上交 `m13-terminal-record-1.1.0-20261023` 在 Geass 派发时核不可达（`modules/模块0_核适配层/data/logs/bridge.log` 2026-10-23 21:56:12），随后桥重启由 P4-2 按失败关闭（账本 seq5 `execution_failed`，无派发记录），未产生写入；本次按人类显式授权直接落盘，GN-004 `ses_e96eb55b1ffeLQaX6pU0w1PMjh` = 警示放行（P0=0；观察项 F-1~F-4 已修）。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `subagent_cluster_actions.schema.json` | **1.0.0 → 1.1.0（MINOR）** | 新增 `TerminalRecord`（15 public 字段：`frameId`/`idempotencyKey`/`targetSessionId`/`parentSessionId`/`scope`/`affected`/`actor`/`state`/`cause`/`requestedAt`/`confirmedAt`/`evidence` + 可选 `note`/`tags`/`reasonCode`）；新增 `TerminalActor`/`TerminalState`/`TerminalCause`/`TerminalReasonCode`/`TerminalEvidence`；`ClusterTerminateRequest` 增可选 `idempotencyKey`/`note`/`tags`/`reasonCode`；`ClusterTerminateResult` 增可选 `record`。 | 集群树一次终止+留言曾被拆成两个事务，note 可能丢失；父 LLM 的 task_error 只有 interrupted，f34/后台终止语义不完整。M13 将终止收敛为唯一 `TerminalRecord`，M2/M3/M4/M9/M10 均作同帧投影。 | cherry main/preload/renderer、f34、U0 桥、opencode `CancelReason`/task 投影；旧 1.0.0 request/result 仍合法。 |

### 兼容性

- 纯新增可选字段；无字段删除、无类型变更、无必填性反转。
- legacy `cluster-send-parent-message` 通道 1.1.0 保留原样，计划 2.0.0 MAJOR 删除；`invokeHandlers.minItems` 仍为 2。
- `record` 缺失（含 f34 kernel-direct 无 record）⇒ UI `unknown`、不伪造、不回退 `failed(human_aborted)`、不发父消息。
- `state=failed` 仅 `guard`/`system`；`cause=human_terminated ⇒ actor=human`；`evidence.minItems=2`（异源为运行期断言）。
- 文件：`public/schema/subagent/subagent_cluster_actions.schema.json`，15937B，md5 `59d118f836346f2de598283db2215e48`。
- GN-004（`ses_e96eb55b1ffeLQaX6pU0w1PMjh`）：警示放行（P0=0）；MINOR/15 字段/allOf/record 可选/legacy 保留/无假闭合均通过；观察项 F-1~F-4 已修，R0 整体仍不因此闭合。

---

## 2026-11-04 — `subagent_cluster_actions` 1.1.0 → 1.2.0（MINOR，f34 根会话语义 RootTerminalRecord）

> 依据：`.trae/documents/20261104_模块0_f34根会话语义特殊处理.md` §2.1/§2.2/附；人类 2026-11-04 显式批准（chat「批准」）；s0601 上交 `f34-root-terminal-record-1.2.0-20261104`；契约提案包 = `test_reports/f34/w1/root_semantics_20261104/contract_package/root_terminal_record.schema.json`。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `root_terminal_record.schema.json` | **1.0.0（新增）** | 新增 `RootTerminalRecord`：`scope=root`、`parentSessionId=null`、`actor=guard`、`state=failed`、`cause∈{arbitrated,hung,timeout}`；复用 `subagent_cluster_actions.schema.json#/definitions/TerminalEvidence` / `TerminalReasonCode`。 | eureka 根会话是 `parentSessionId=null` 的一等会话；M13 `TerminalRecord` 的 `parentSessionId` 必填非空、`scope∈{node,subtree}` 无法诚实表达根终止（R-M13-21 无 parent 不生成 record）。根语义需独立同构兄弟契约，不污染 M13 子节点真相源。 | 新增文件；guard / cherry `EurekaAgentService` 根仲裁路径消费；f27 集群树不消费 root 记录；人类自控 root 仍 FORBIDDEN（输入栏 `human_aborted` 通路不变）。 |
| `subagent_cluster_actions.schema.json` | **1.1.0 → 1.2.0（MINOR）** | `ClusterTerminateResult.record` 由 `$ref TerminalRecord` 扩为 `oneOf [TerminalRecord, RootTerminalRecord]`（可选字段，投影类型 widen）；`$comment` @version 同步 1.2.0。 | 同上；旧 1.1.0 载荷（`record=TerminalRecord` 或缺省）仍合法，纯向后兼容。 | cherry main/preload/renderer、f34、U0 桥；UI 消费 `record` 需容忍 `scope=root`、`parentSessionId=null`；M2/M3/M4/M9/M10 对 subagent record 投影不变。 |

### 兼容性

- 纯新增文件 + 可选字段类型放宽；无字段删除、无类型收窄、无必填性反转。
- M13 `TerminalRecord` 定义（15 字段、`parentSessionId` 必填非空、`scope=node|subtree`、`allOf` 约束）**逐字不变**。
- `oneOf` 判别：（`scope=root` / `parentSessionId=null`）唯一命中 `RootTerminalRecord`；（`scope=node|subtree` / `parentSessionId` 非空）唯一命中 `TerminalRecord`。
- `errorCodes` 不变（根专用门不进 IPC 错误码面）；legacy `cluster-send-parent-message` 1.1.0 保留至 2.0.0。
- 回退：删除 `root_terminal_record.schema.json` + 还原 `ClusterTerminateResult.record` 为 `$ref TerminalRecord`（快照 = `test_reports/f34/w1/root_semantics_20261104/geass_landing_20261104/pre/`）。

