# subagent 契约 CHANGELOG（public/schema/subagent/）

> 依据 rules-3 §六（契约版本化规则）：每条变更登记四要素 = 版本号 / 变更内容 / 变更原因 / 影响范围。
> 语义版本：MAJOR（字段删除、类型变更、必填性反转）/ MINOR（新增可选字段、新增节）/ PATCH（描述修正、默认值调整）。
> 任何对冻结契约的修改必须走 s0601 正式流程（经 GN-004 审查与人类批准），不得直接编辑 `public/` 文件。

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
