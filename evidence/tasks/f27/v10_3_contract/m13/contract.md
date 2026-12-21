---
timestamp: "2026-10-23 17:50:00"
issue_id: "模块0-20261023-R01-M13"
status: "已完成（R0-M13 交付；待 GN-004/s0601）"
related_files:
  - "d:/eureka_agent/.trae/documents/20261023_模块0_W1β五项设计裁决说明.md"
  - "d:/eureka_agent/.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md"
  - "d:/eureka_agent/.trae/documents/20261023_模块0_R0Schema裁决包.md"
  - "d:/eureka_agent/test_reports/f27/redesign/v10.3-frozen/index.html"
  - "d:/eureka_agent/test_reports/f27/redesign/v10.3-frozen/NOTES.md"
  - "d:/eureka_agent/test_reports/f27/redesign/v10.3-frozen/design/v10.3-addendum.md"
  - "d:/eureka_agent/test_reports/f27/redesign/v10.3-frozen-ERRATA.md"
  - "d:/eureka_agent/test_reports/f27/redesign/w1b_topology_reoptimization.md"
  - "d:/eureka_agent/test_reports/f27/v10_3_contract/contract.md"
  - "d:/eureka_agent/test_reports/f27/v10_3_contract/fixtures.json"
  - "d:/eureka_agent/test_reports/f27/v10_3_contract/dom_anchors.json"
  - "d:/eureka_agent/test_reports/f27/v10_3_contract/m13/fixtures.json"
  - "d:/eureka_agent/test_reports/f27/v10_3_contract/m13/dom_anchors.json"
  - "d:/eureka_agent/test_reports/f27/v10_3_contract/m13/self_check.log"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeIso.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/F34EMainActionServer.ts"
  - "d:/eureka_agent/modules/模块0_核适配层/f34_eureka_guard.py"
  - "d:/eureka_agent/opencode/packages/opencode/src/tool/task.ts"
  - "d:/eureka_agent/opencode/packages/schema/src/cancel-reason.ts"
  - "d:/eureka_agent/public/schema/subagent/subagent_cluster_actions.schema.json"
  - "d:/eureka_agent/public/schema/subagent/subagent_state.schema.json"
  - "d:/eureka_agent/public/schema/subagent/subagent_signal.schema.json"
  - "d:/eureka_agent/public/schema/subagent/subagent_tree.schema.json"
affected_modules: ["模块0", "模块8"]
---

# R0-1M · M13 共享终止记录契约矩阵（C1/C2/C3 + C1~C9）

> **性质**：W1-β / G0-r2 / R0-1M 叶交付物。只冻结契约、fixture、DOM 锚点；**不写生产代码、不写 `public/`、不启 dev/核/桥、不连 4096/8770/9333、不跑浏览器**。本文件**不自称闭合**；包 A/F 已获人类批准（2026-10-23），待 GN-004 复审与 s0601 落盘。
> **编号口径**：`CORE-C1/C2/C3` 只指本文件的三件核心契约；`C1~C9` 只指 V10.3 九能力矩阵。两套编号不得混名。

## M13 修订说明（本文件取代旧 `v10_3_contract/contract.md` 的 C2/C3 结构）

> **本文件是 `test_reports/f27/v10_3_contract/contract.md` 的 M13 修订版**（人类 2026-10-23 裁 **M13 共享终止记录 A**）。旧文件的 C2/C3 结构以及旧的 `frame` / `receipt` 双对象口径**作废**，只作历史基线保留；不得被新 fixture、DOM 锚点、R2 实现或测试引用为现行契约。

1. **CORE-C2 = `TerminalRecord`（原子终止记录，唯一事实源）**。一次 `terminate` 请求产生**一条** record；`note/tags/reasonCode` 是该 record 的字段，不再有第二步投递。
2. **CORE-C3 = 同一 record 的投影/回执视图**（UI 回执、父 `task` tool_result / `CancelReason.terminal`、M9/M10 观察面）。C3 **不定义第二个契约对象**；禁止出现并列的 `frame` 与 `receipt` 两个契约对象（旧结构作废，不得复活）。
3. **`parentProjection` 常量下沉为测试断言**（`userMessagesAdded=0` / `parentInterrupted=false` / `promptCalls=0` / `parentUserMsgDiff=0` / `parentTurnState=continued` / `delivery=tool_result` 等），**不得作为 schema 字段**。见 §2.3.3「断言常量（非契约字段）」。
4. **理由字段冻结**：`reasonCode`（camelCase）是唯一理由码字段；自由文本说明归 `note`。旧 `reason_code` / `reason_text` / `reason` 在 M13 **退役、不保留**（见 §2.2.3）。
5. **`subagent_state` 不加 `cause`**；**`subagent_signal` 不加 terminal 类型**；M8 不承载终止。见 §3.2 与拒绝条件 R-M13-14/R-M13-15。
6. **M3 后台终止纳入投影矩阵**：后台 `synthetic:true` 注入归类为 **kernel 生成的 task-result continuation**（`taskResult:true` + `frameId`），**不是 child→parent 裸 prompt**。
7. **H4 措辞修正（逐字）**：**仅 root 自身 continuation 可以走 user message；禁止 child→parent 的裸 user prompt；允许结构化 terminal projection / tool_result / frame**。
8. **外层载体 = `record`**：M4 的 terminate IPC 响应承载同一 record 的字段名为 **`ClusterTerminateResult.record`**；该字段是 **IPC 外层载体字段，不属于 `TerminalRecord` 字段集**（字段集见 §2.2.1，不得增删）。旧 camelCase 载体名已退役，不得复活。若 `record` 缺失（含 f34 kernel-direct 无 record），UI 显示 `unknown`、不伪造已终止、不回退 `failed(human_aborted)`、不发父消息（R-M13-25）。
9. **`reasonCode` 值域 = 4 字面量 + null**：`direction_drift` / `insufficient_evidence` / `human_withdrawal` / `human_note` + `null`（G-D4 已裁）；旧「部分预设」口径作废。
10. **`evidence.kind` = 3 种**：`action_receipt` / `idle_confirm` / `cancel_reason`；`task_result` 是 M3 注入标记，**不得作为 evidence.kind**。
11. **`requestedAt` 属 15 个 public 字段**（G-D1 已裁）：必填、public；schema 草案、字段表与 flat record 列表均须包含；不存在「部分字段 public、其余内部」的口径。

---

## 1. 元信息与真相源优先级

### 1.1 元信息

| 项 | 值 |
|---|---|
| 任务 | W1-β / G0-r2 / R0-1M：按 M13 共享终止记录重做 R0-1 契约矩阵 |
| 日期 | 2026-10-23 |
| 写面 | `test_reports/f27/v10_3_contract/m13/**`（仅 `contract.md` / `fixtures.json` / `dom_anchors.json` / `self_check.log`） |
| 生产改动 | 0（只读核对；本文件不含生产写指令） |
| 旧版关系 | 取代旧 `v10_3_contract/contract.md` 的 C2/C3 双套结构；旧版只作结构与覆盖基线 |
| 闭合状态 | **已交付；未闭合**（本叶已交付；待 GN-004 复审与 s0601 落盘；包 A/F 已获人类批准） |

### 1.2 真相源优先级（冲突时自上而下）

| 级 | 真相源 | 用法 |
|---|---|---|
| 1 | **V10.3 冻结件**：`test_reports/f27/redesign/v10.3-frozen/index.html` / `NOTES.md` / `design/v10.3-addendum.md` / `v10.3-frozen-ERRATA.md` | 唯一结构/行为样张；DOM 锚点、交互语义、视觉语法 |
| 2 | **H1~H4 与 M13 裁决**：`20261023_模块0_V10.3冻结与W1β波次重排.md` §五/§十；`20261023_模块0_W1β五项设计裁决说明.md` §0.7/§0.8；`20261023_模块0_R0Schema裁决包.md`（除被 M13 取代的 C2/C3 结构部分外） | 语义冻结；**M13 裁决优先于旧 R0-3 的 C2/C3 结构建议** |
| 3 | **w1b 能力定义**：`w1b_topology_reoptimization.md` §二 | C1~C9 九能力目标 |
| 4 | **f27 / f34 四锚** | 任务级约束与证据口径；旧 F4「父 user 消息命中」只作历史违规证据 |
| 5 | **生产代码** | 只登记当前现状与缺口，**永不作契约真相源** |

### 1.3 已知口径冲突（显式处理，不静默）

| 冲突 | 事实 | 本契约处理 |
|---|---|---|
| 旧 C2/C3 结构 | 旧契约把 `frame` 与 `receipt` 写成两个并列契约对象（旧 `contract.md` §2.2/§2.3） | **作废**；C2 只保留 `TerminalRecord`，C3 是同一 record 的投影/回执视图（M13 第 3 条） |
| 旧理由字段 | 旧契约使用 `reason_code` / `reason_text` / `reason` 三个理由字段 | **退役、不保留**；自由文本归 `note`，预设码归 `reasonCode`（§2.2.3、R-M13-16） |
| 旧 origin public 建议 | 旧 `contract.md` §2.1.1 曾把 `originInputId/originSource/syntheticContinuation` 建议为 public | **否**：三字段仍在渲染层（H3=D；R0-3 X-1~X-3）；不进入 IPC/preload/桥/SSE，不持久化 |
| 旧 state cause 建议 | 旧 G-19 曾建议给 `subagent_state` 增 `cause=human_terminated` | **否**：`subagent_state` 不加 `cause`；cause 只在 `TerminalRecord`（D-5=A / X-6） |
| 旧 signal terminal 建议 | 旧 G-22 曾保留「给 `subagent_signal` 增 terminal 类型」的条件建议 | **否**：`subagent_signal` 不承载终止；M8 不是终止通道（D-5=A / X-7） |
| 旧 `parent_user_msg_diff` 命名 | 旧 frame 用 camel、旧 receipt 用 snake，形成双字段 | **不作契约字段**；统一下沉为断言常量 `parentUserMsgDiff=0`（§2.3.3） |
| 样张 `turnKey` / `round` | `index.html` 用 `data-turn-key` / `round` 作模拟字段 | **禁止移植**为生产存储/契约字段；`turnKey` 只允许作为历史样张痕迹（R-M13-12） |
| 旧 F4 通过口径 | f34 曾以「父会话 user 消息命中」判通过 | **只作违规证据**；父 user 增量 > 0 一律拒绝（R-M13-03） |
| 旧 M4 载体名 | 旧草案把 `ClusterTerminateResult` 的 record 载体写作 camelCase 旧名 | **退役**；统一为 `ClusterTerminateResult.record`；类型名仍为 `TerminalRecord`（record 缺失见 R-M13-25） |
| 旧 `requestedAt` 口径 | 旧草案曾把 `requestedAt` 排除在 public 字段之外 | **否**：`requestedAt` 是 15 个 public 字段之一（G-D1），必填、public、schema/字段表/flat record 列表均须包含 |
| 旧 `reasonCode` 预设 | 旧草案只列部分预设理由 | **否**：`reasonCode` = 4 字面量 + null（G-D4）；不存在未决状态 |
| 旧 evidence kind | 旧草案曾把 `task_result` 列为 evidence.kind | **禁止**：`evidence.kind` 仅 3 种；`task_result` 只是 M3 注入标记，不得作为 evidence.kind |
| 包 A 与 legacy parent-message | 旧表述曾把包 A 与 legacy parent-message 的移除绑定 | **否**：`subagent_cluster_actions` 1.1.0 保留 legacy parent-message 原样；2.0.0 才移除；包 A 不改变 legacy 定义 |

### 1.4 写作边界

- 本文件对每个字段给出 **public「是/否 + 理由」** 与**迁移路径**；§2 字段表**不留空值/未决状态**（每个字段必须有确定类型、取值、真相源与迁移路径）。
- 本文件**不写 `public/`**；凡需要 public 变更的项，迁移路径一律指向 **s06xx → GN-004 → 人类 → Geass**。
- 本文件不预订 R0-3 的 public 终判；若 R0-3/包 A 调整 public 形态，**不得改变 M13 的 record 字段集、载体名 `record` 与 H1~H4 语义**。

---

## 2. 契约核心 CORE-C1 / CORE-C2 / CORE-C3

### 2.1 CORE-C1 · 树/回合契约（H3=D）

`originInputId` 是因果原点（根用户输入消息 id），后代继承；`originSource` 记录证据来源；`syntheticContinuation` 只标识 root 自身 auto-repacing continuation。**三个 origin 字段仍在渲染层 VM，不是 public 契约**；`newTurn` 是纯派生视图；`turnKey` **禁止作为存储键**。

#### 2.1.1 字段表

| 字段 | 类型 | 必填 | 默认 | 取值 | 语义 | 真相源 | 是否 public | 迁移路径（生产 → 目标） |
|---|---|---|---|---|---|---|---|---|
| `rootId` | string | 是 | — | 非空会话 id | 根主会话 id（depth 0） | f27 topology §6.1 C1；`clusterTree.ts` | 否 — 渲染层 VM 容器字段；不跨进程 | 保持 |
| `nodes` | Record<string, NodeVM> | 是 | — | 键 = 节点 id | 节点字典 | 同上 | 否 — 渲染层 VM 容器 | 保持 |
| `order` | string[] | 是 | — | 先序、无重复 | 先序节点 id 序列 | 同上 | 否 — 渲染层 VM 容器 | 保持 |
| `stats` | ClusterStats | 是 | 全 0 | 6 桶 + total，分区守恒 | 子会话统计（不含根） | `clusterTree.ts` | 否 — 渲染层统计投影 | 保持；origin/archived 统计按 add-only |
| `id` | string | 是 | — | 非空真实会话 id | 节点 id = 真实 session id（禁止映射） | `clusterTree.ts`；NOTES §6.2 | **是** — 跳转/导航必须使用真实 `session_id`，跨 IPC | `ClusterTreeNodeVM.id` 继续使用真实 session id |
| `parentId` | string \| null | 是 | null | 已登记 id 或 null | 直接父节点；孤儿保留悬挂 parentId | `clusterTree.ts` | 否 — 渲染层 VM | 保持 |
| `depth` | number | 是 | 0 | ≥0 | 层级深度 | `clusterTree.ts` | 否 — 渲染层 VM | 保持 |
| `role` | string | 是 | `unknown` | 身份词表或 `unknown` | 角色（`safeResolve`，不得冒充） | `clusterTree.ts` | 否 — 渲染层展示字段 | 保持 |
| `state` | SubagentState | 是 | `unknown` | 9 态（`subagent_state` 1.1.0） | 唯一状态机状态 | `clusterTree.ts`；public state schema | **是** — 已由 `public/schema/subagent/subagent_state.schema.json` 承载 | 保持；**不加 cause** |
| `displayName` | string | 是 | id 兜底 | 非空 | 展示名兜底链 | `clusterTree.ts` | 否 — 渲染层展示字段 | 保持 |
| `children` | string[] | 是 | [] | 已登记 id | 直接子节点（森林登记序） | `clusterTree.ts` | 否 — 渲染层 VM | 保持 |
| `terminated` | boolean | 是 | false | true/false | 终态桶投影（failed/cancelled） | `clusterTree.ts` | 否 — 派生投影 | 保持；区分 failed 与 cancelled |
| **`originInputId`** | string \| null | **是** | `null` | 根用户输入消息 id 或 null | 因果原点；子会话 spawn 继承，后代继续继承；缺失显式 null | H3=D；w1b §7.3；f27 spec I10 | **否** — 渲染层 VM 派生值（R0-3 X-1）；不跨进程、不持久化、无外部 owner | `ClusterTreeNodeVM` 新增字段；`buildClusterTree` 增 `originOf(id)` / `rootInputId` 输入；Trigger 从根用户输入消息 id 注入 |
| **`originSource`** | enum | **是** | `unassigned` | `root_input` / `spawn_inherited` / `synthetic_inherited` / `derived` / `unassigned` | 原点证据来源；`derived` 必须带可复算证据 id；`unassigned` 必须显式 | H3=D；w1b §7.3 | **否** — 派生证据标签（R0-3 X-2） | 新增字段；`derived` 记录 evidence id；缺失不伪造 |
| **`syntheticContinuation`** | boolean | **是** | `false` | true/false；仅 root 可为 true | 是否 root 自身 auto-repacing continuation（H4=A 窄例外） | H4=A；f34 note §18 | **否** — 渲染层/桥侧派生标记（R0-3 X-3）；H4 由 R2-4 实现 + MDLT 保证 | 新增字段；仅 root 自身可为 true；子节点一律 false；必须继承 `originInputId` |
| **`newTurn`** | boolean | 否（派生） | `false` | true/false | 该节点是否开启新回合；**不存储** | H3=D；H4=A | 否 — 纯派生视图字段 | 由 `originInputId` 是否变化派生；`syntheticContinuation=true` 时必须 false |
| **`turnKey`** | — | **禁止** | — | — | **不得作为存储键/持久字段**；只允许作为历史样张痕迹 | H3=D；w1b §7.3；R-M13-12 | 否 — 明令禁止 | 删除任何 `turnKey` / `turn_key` / `round_*` 存储；视图按 `originInputId` 分组 |

#### 2.1.2 回合不变量

| # | 不变量 | 机判 fixture |
|---|---|---|
| T1 | 同一根用户输入下的所有后代共享同一 `originInputId`；spawn 只继承、不改写 | `F-CORE-C1-ORIGIN-INHERIT-01` |
| T2 | 无根用户输入证据时必须 `originInputId=null` + `originSource=unassigned`；不得伪造 | `F-CORE-C1-MISSING-UNASSIGNED-01` |
| T3 | 有可复算派生证据时可 `originSource=derived` 并记录证据 id；仍不得伪造新 id | `F-CORE-C1-DERIVED-01` |
| T4 | root 自身 synthetic continuation 继承原点、`syntheticContinuation=true`、`newTurn=false`；只有 root | `F-CORE-C1-ROOT-SYNTH-01` |
| T5 | 子→父裸 user prompt 一律禁止；只允许结构化 terminal projection / tool_result | `F-CORE-C1-CHILD-PARENT-PROMPT-NEG-01` |
| T6 | 任何 `turnKey`/`turn_key`/`round_*` 存储禁止 | `F-CORE-C1-TURNKEY-LEGACY-ABSENT-01` |
| T7 | 伪造/改写继承原点、非 root 标 synthetic、synthetic 新建回合均拒绝 | `F-CORE-C1-FABRICATED-ORIGIN-NEG-01` / `F-CORE-C1-SYNTH-NEWTURN-NEG-01` |

### 2.2 CORE-C2 · `TerminalRecord` 原子终止记录（H2=E 唯一事实源）

#### 2.2.1 字段集（不得增删；顺序可整理）

| # | 字段 | 类型 | 必填 | 默认 | 取值 | 语义 | 真相源 | 是否 public | 迁移路径（生产 → 目标） |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `frameId` | string | 是 | — | 非空、稳定 | record 唯一 id；所有投影必须同值 | M13；H2=E | **是** — 跨 IPC 终止事务标识；父 tool_result/UI 同源 | 新增；一次 terminate 生成一条 |
| 2 | `idempotencyKey` | string | 是 | — | `term:<targetSessionId>:<requestId>` | 幂等键；重复提交不产生新 record/新副作用 | M13；H2=E；f27 I6 | **是** — 跨层幂等契约 | 新增；request 携带；主进程去重 |
| 3 | `targetSessionId` | string | 是 | — | 非空真实 session id | 被终止节点 | M13；H1=A | **是** — IPC/回执载荷 | 沿用 `sessionId`；禁止映射 id |
| 4 | `parentSessionId` | string | 是 | — | 非空真实 session id | 被终止节点的登记父会话 id | M13；H2=E | **是** — 投影路由与审计必需 | 新增；由 C1 VM `parentId` 解析；根终止不生成 record |
| 5 | `scope` | enum | 是 | `subtree` | `node` / `subtree` | 终止域 | M13；V10.3 样张 | **是** — IPC 载荷 | 沿用；叶子可为 node |
| 6 | `affected` | string[] | 是 | [] | 已登记 id；node 为空 | 实际受影响后代（不含 target 自身） | M13；V10.3 样张 | **是** — 回执/投影载荷 | 新增；subtree 必填非空 |
| 7 | `actor` | enum | 是 | — | `human` / `subagent` / `system` / `guard` | 发起者 | M13；H1=A | **是** — 回执/投影字段 | 新增；人类路径固定 human |
| 8 | `state` | enum | 是 | — | `cancelled`（human/subagent）/ `failed`（仅 guard/system） | 子会话终态（terminate 记录值域；自然完成走 M1，不生成 record）；`state=failed` **只允许** `actor=guard/system` | M13；H1=A | **是** — 子会话终态跨进程 | 人类终止从 `failed(human_aborted)` 改为 `cancelled`；subagent 不得 failed |
| 9 | `cause` | enum | 是 | — | `human_terminated`（仅 human）/ `failed` / `timeout` / `arbitrated` | 终止原因；与 state 联动见 §2.2.2；`subagent` 仅 `arbitrated` | M13；H1=A | **是** — 记录/回执字段；**不写入 state schema** | 新增；人类固定 `human_terminated` |
| 10 | `requestedAt` | ISO8601 | 是 | — | 非空；≤ `confirmedAt` | 终止请求时刻 | M13；H2=E | **是** — 审计字段 | 新增；单次 terminate 事务起点 |
| 11 | `confirmedAt` | ISO8601 | 是 | — | 非空；非未来漂移 | 终态确证时刻；缺失即 fail-closed（不显示已终止） | M13；H2=E | **是** — 审计字段 | 新增；停止链确证后写 |
| 12 | `evidence` | array | 是 | — | schema 仅表达 `minItems: 2`；「至少 2 个不同 `source`」由测试/运行期断言；元素见下 | 独立证据（动作回执 + idle 确证等） | M13；H2=E | **是** — 回执/投影字段 | 新增；禁止自证单一来源 |
| 12a | `evidence[].kind` | enum | 是 | — | `action_receipt` / `idle_confirm` / `cancel_reason` | 证据类型 | M13；subagent_state evidenceKinds | **是** — 元素形状冻结 | 新增；不扩 state 的 evidenceKinds |
| 12b | `evidence[].id` | string | 是 | — | 非空 | 证据 id | M13 | **是** — 元素形状冻结 | 新增 |
| 12c | `evidence[].source` | string | 是 | — | 非空（如 `main` / `kernel` / `bridge` / `guard` / `ui`） | 证据来源；聚合层面至少 2 个不同来源（由测试/运行期断言） | M13 | **是** — 元素形状冻结 | 新增 |
| 12d | `evidence[].at` | ISO8601 | 是 | — | 非空 | 证据时刻 | M13 | **是** — 元素形状冻结 | 新增 |
| 13 | `note` | string \| null | 否 | `null` | 长度 ≤120 | 人类说明（与终态同 record） | M13；H2=E | **是** — 同 record 人类说明；父投影可携带 | 新增；不得另发父消息 |
| 14 | `tags` | string[] | 否 | [] | 字符串数组 | 结构化标签（同 record） | M13；H2=E | **是** — 同 record 标签 | 新增 |
| 15 | `reasonCode` | enum \| null | 否 | `null` | `direction_drift` / `insufficient_evidence` / `human_withdrawal` / `human_note` / null | 预设理由码（4 字面量 + null，G-D4）；唯一理由码字段（camelCase） | M13；V10.3 样张 | **是** — 回执/投影字段 | 新增；无理由必须 null/省略 |

> **字段集纪律**：上表 15 个顶层字段为 M13 冻结集，**不得增删**；**15 个顶层字段全部 public，`requestedAt` 亦为 public 必填字段（G-D1）**；`evidence` 的 4 个子字段是元素形状，不是新的顶层字段。任何新增字段必须先经人类裁决并更新本表与 `fixtures.json.m13_record`。
>
> **evidence 约束口径**：schema 只表达 `minItems: 2`；「至少 2 个不同 `source`」**由测试/运行期断言**（正例 + 两个负例：条数 <2；同源 ≥2）。

#### 2.2.2 actor / state / cause 联动矩阵（H1 不改写，非人类留边界）

| actor | 允许 state | 允许 cause | 硬约束 |
|---|---|---|---|
| `human` | `cancelled` | `human_terminated` | **人类终止必 cancelled + human_terminated**；`actor=human` 且 `state=failed` 即拒绝（R-M13-06/R-M13-19） |
| `guard` | `failed` | `timeout` / `arbitrated` | `state=failed` 只允许 guard/system；f34 卡死仲裁边界；不得冒充 human |
| `system` | `failed` | `failed` / `timeout` / `arbitrated` | `state=failed` 只允许 guard/system；系统内部终止边界；不得冒充 human |
| `subagent` | `cancelled` | `arbitrated` | **subagent 不得 failed**；只允许 cancelled；cause 只能 `arbitrated`；不得使用 `human_terminated`（人类语义只归 actor=human） |

> **边界说明**：`state=failed` **只允许** `actor=guard/system`；`guard` cause ∈ {`timeout`,`arbitrated`}、`system` cause ∈ {`failed`,`timeout`,`arbitrated`}；`subagent` 只允许 `cancelled + arbitrated`，**不得 failed、不得 human_terminated**；**`cause=human_terminated ⇒ actor=human`**（拒绝 guard/system/subagent 冒充）。`subagent` 更细的治理原因若未来需要，必须由上级裁决，**不得自行新增理由字段**（见 §8）。

#### 2.2.3 退役字段（不得出现在新 record；旧结构只作历史）

| 退役字段 | 旧用途 | M13 处置 | 替代/去向 |
|---|---|---|---|
| `transactionId` | 旧 frame 的事务 id | **退役、不得作为新字段** | 单 record 即单事务；`frameId` + 断言 `transactionCount=1` |
| `receiptId` | 旧回执对象 id | **退役、不得作为新字段** | C3 是同一 record 的视图；用 `frameId` 关联 |
| `atomic` | 旧 frame 标志 | **退役、不得作为新字段** | 断言常量 `transactionCount=1` / `recordCount=1` |
| `createdAt` | 旧 frame 创建时间 | **退役、不得作为新字段** | `requestedAt` |
| `terminal`（嵌套对象） | 旧 frame 的 terminal 子对象 | **退役、不得作为并列对象** | 顶层 `state` / `cause` / `confirmedAt` |
| `parentProjection` | 旧 frame 的父投影对象 | **退役、不得作为 schema 字段** | 投影视图 + 断言常量（§2.3.3） |
| `delivery` | 旧回执投递方式 | **退役、不得作为 record 字段** | 断言常量 `delivery=tool_result`（§2.3.3） |
| `user_messages_added` | 旧回执常量 | **退役、不得作为 record 字段** | 断言常量 `userMessagesAdded=0` |
| `parent_interrupted` | 旧回执常量 | **退役、不得作为 record 字段** | 断言常量 `parentInterrupted=false` |
| `promptCalls` | 旧回执常量 | **退役、不得作为 record 字段** | 断言常量 `promptCalls=0` |
| `parent_user_msg_diff` | 旧回执常量 | **退役、不得作为 record 字段** | 断言常量 `parentUserMsgDiff=0` |
| `parent_turn_state` | 旧回执常量 | **退役、不得作为 record 字段** | 断言常量 `parentTurnState=continued` |
| `terminal_irreversible` | 旧回执常量 | **退役、不得作为 record 字段** | 断言/状态机不变量（cancelled/failed 终态不可逆） |
| `idempotency_key` | 旧回执 snake 键 | **退役、不得作为 record 字段** | `idempotencyKey`（camelCase） |
| `reason` | 旧自由理由字段 | **退役、不得作为新字段** | 自由文本归 `note` |
| `reason_code` | 旧预设码字段 | **退役、不得作为新字段** | `reasonCode`（camelCase） |
| `reason_text` | 旧理由文本字段 | **退役、不得作为新字段** | 自由文本归 `note` |
| `receipt`（并列对象） | 旧 C3 回执对象 | **退役、不得作为并列契约对象** | C3 投影视图（§2.3） |
| `sendParentMessage` | 旧两步父留言动作/通道 | **退役、终止路径禁止** | 同一 record + 结构化投影（R-M13-01） |
| M4 旧载体名（camelCase） | 旧 terminate IPC 响应承载 record 的字段名 | **退役、不得作为字段** | `ClusterTerminateResult.record`（类型名仍 `TerminalRecord`） |
| `task_result`（作为 evidence.kind） | 旧证据类型草案 | **退役、不得作为 evidence.kind** | 仅 M3 注入标记；`evidence.kind` 只有 3 种 |
| `turnKey` | 旧回合存储键 | **禁止、不得作为存储字段** | `originInputId`（H3=D） |

#### 2.2.4 记录不变量

| # | 不变量 | 机判 fixture |
|---|---|---|
| A1 | 一次 terminate 只产生一条 record；`recordCount=1`、`transactionCount=1` | `F-CORE-C2-FULL-RECORD-01` / `F-CORE-C2-SPLIT-TWO-OBJECTS-NEG-01` |
| A2 | `note/tags/reasonCode` 与终态同 record；不得第二步投递 | `F-CORE-C2-NOTE-TAGS-REASON-01` / `F-CORE-C2-NOTE-SECOND-TXN-NEG-01` |
| A3 | 人类终止 = `state=cancelled` + `cause=human_terminated`；`state=failed` 只允许 guard/system；subagent 只允许 `cancelled + arbitrated`；`failed(human_aborted)` 只作历史读取 | `F-CORE-C2-HUMAN-CANCELLED-01` / `F-CORE-C2-HUMAN-ABORTED-NEG-01` / `F-CORE-C2-SUBAGENT-FAILED-NEG-01` |
| A4 | 必填字段（含 `requestedAt`）缺失即拒绝；`evidence` schema `minItems:2`；「至少 2 个不同 source」由测试/运行期断言（正例 + 条数 <2 负例 + 同源 ≥2 负例） | `F-CORE-C2-MISSING-REQUIRED-NEG-01` / `F-CORE-C2-EVIDENCE-LT2-NEG-01` / `F-CORE-C2-EVIDENCE-DISTINCT-SOURCES-01` / `F-CORE-C2-EVIDENCE-SAME-SOURCE-NEG-01` |
| A5 | 同一 `idempotencyKey` 重放返回同一 record，不产生新副作用 | `F-CORE-C2-IDEMPOTENT-01` |
| A6 | `scope=node` 时 `affected=[]`；`scope=subtree` 时 `affected` 为实际后代且不越界 | `F-CORE-C2-MINIMAL-RECORD-01` / `F-CORE-C2-SCOPE-SUBTREE-01` |
| A7 | 非人类终止留出 guard/system + failed/timeout/arbitrated 边界；不改写 H1 | `F-CORE-C2-NON-HUMAN-BOUNDARY-01` |
| A8 | 理由只允许 `reasonCode` + `note`；旧理由字段不得复活 | `F-CORE-C2-REASON-LEGACY-NEG-01` |
| A9 | record 字段集不得扩张（15 个顶层字段，全部 public，含 `requestedAt`）；投影常量不得写入 record | `F-CORE-C2-FULL-RECORD-01` / `F-CORE-C3-CONST-AS-FIELD-NEG-01` |
| A10 | `frameId` 在所有投影中同值；不得出现第二个 frameId | `F-CORE-C3-SAME-FRAME-MULTI-01` |
| A11 | `record` 缺失（含 f34 kernel-direct 无 record）时 UI 显示 `unknown`；不伪造已终止、不回退 `failed(human_aborted)`、不发父消息 | `F-CORE-C3-RECORD-ABSENT-UNKNOWN-01` / `F-CORE-C3-RECORD-ABSENT-FORGE-NEG-01` |
| A12 | `reasonCode` 值域 = 4 字面量 + null；`evidence.kind` 仅 3 种，`task_result` 不得作为 evidence.kind | `F-C5-PRESETS-01` / `F-CORE-C2-EVIDENCE-DISTINCT-SOURCES-01` |

### 2.3 CORE-C3 · 同一 record 的投影/回执视图

#### 2.3.1 视图定义（不新增契约对象）

| 视图 | 载体 | 携带的 record 字段（子集） | 消费方 | 父 LLM 可见 | 说明 |
|---|---|---|---|---|---|
| V-UI 回执抽屉 | 渲染层 selector / DOM（`DOM-RECEIPT`、`DOM-TERMINAL-RECORD`） | `frameId` / `actor` / `state` / `cause` / `requestedAt` / `confirmedAt` / `note` / `tags` / `reasonCode` / `evidence` / `scope` / `affected` | 人类（UI） | 否 | 只读视图；不得发明新字段 |
| V-M2 父 task 投影 | 核 `CancelReason.terminal` + `source=human`（task error/tool_result） | `frameId` / `state` / `cause` / `actor` / `confirmedAt` / `note?` / `tags?` / `reasonCode?` | 父 LLM | **是** | 结构化 terminal projection；不是 user message |
| V-M3 后台 task-result continuation | kernel 生成的 `synthetic:true` + `taskResult:true` + `frameId` 注入 | `frameId` / `state` / `cause` / `actor` / `confirmedAt` / `note?` / `tags?` / `reasonCode?` | 父 LLM | **是**（合成 task-result） | 不是 child→parent 裸 prompt（H4 修正） |
| V-M4 terminate IPC | `ClusterTerminateResult.record` | 全部 15 个字段 | 渲染层 / f34 main action | 否（间接经 M2） | 外层载体字段不属于 record 字段集 |
| V-M9 事件观察 | `subagent-terminal` 事件（`frameId` / `targetSessionId` / `parentSessionId` / `actor` / `state` / `cause` / `confirmedAt`；7 字段） | `frameId` / `targetSessionId` / `parentSessionId` / `actor` / `state` / `cause` / `confirmedAt` | U0 / 渲染层 / blackbox | 否 | 观察面；父 LLM 不自动读 |
| V-M10 状态观察 | registry 投影 + `subagent_state.state` | `targetSessionId` / `state`；`frameId` 只作 correlation | 渲染层 / UI | 否 | **state 不加 cause**；correlation 不入 state schema |
| V-ABSENT record 缺失 | `ClusterTerminateResult.record = null/缺失`（含 f34 kernel-direct） | 无（不得伪造） | 渲染层 / UI | 否 | UI 显示 `unknown`；不伪造已终止、不回退 `failed(human_aborted)`、不发父消息（R-M13-25） |

> **投影标签 vs record 字段**：投影可携带其载体自身的标签（M2 的 `CancelReason.source` / `reason`，M3 的 `synthetic` / `taskResult`）；这些是**载体字段/断言常量**，不是 `TerminalRecord` 新字段。视图不得把派生计数（如 evidence 条数）当作新字段；需要计数时由消费方从 `evidence` 数组重算。

#### 2.3.2 C3 投影字段矩阵（字段仍属同一 record，不另立类型）

> `✓` = 该视图携带；空 = 该视图不携带（视图裁剪，不是拒绝）。所有字段的类型/必填/默认/取值/语义/真相源/迁移路径以 §2.2.1 为准，C3 不重复定义、不新增字段。

| record 字段 | 类型 / 必填 | UI 回执 | M2 父 task | M3 后台 | M4 IPC | M9 事件 | M10 状态 | 是否 public |
|---|---|---|---|---|---|---|---|---|
| `frameId` | string / 是 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓（correlation） | 是 |
| `idempotencyKey` | string / 是 |  |  |  | ✓ |  |  | 是 |
| `targetSessionId` | string / 是 | ✓ |  |  | ✓ | ✓ | ✓ | 是 |
| `parentSessionId` | string / 是 | ✓ |  |  | ✓ | ✓ |  | 是 |
| `scope` | enum / 是 | ✓ |  |  | ✓ |  |  | 是 |
| `affected` | string[] / 是 | ✓ |  |  | ✓ |  |  | 是 |
| `actor` | enum / 是 | ✓ | ✓ | ✓ | ✓ | ✓ |  | 是 |
| `state` | enum / 是 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | 是 |
| `cause` | enum / 是 | ✓ | ✓ | ✓ | ✓ | ✓ |  | 是 |
| `requestedAt` | ISO8601 / 是 | ✓ |  |  | ✓ |  |  | 是 |
| `confirmedAt` | ISO8601 / 是 | ✓ | ✓ | ✓ | ✓ | ✓ |  | 是 |
| `evidence` | array / 是 | ✓ |  |  | ✓ |  |  | 是 |
| `note` | string? / 否 | ✓ | ✓ | ✓ | ✓ |  |  | 是 |
| `tags` | string[]? / 否 | ✓ | ✓ | ✓ | ✓ |  |  | 是 |
| `reasonCode` | enum? / 否 | ✓ | ✓ | ✓ | ✓ |  |  | 是 |

> M10 只携带 `state`；`frameId` 作为 registry correlation，不写入 `subagent_state` schema。M2/M3 的 note/tags/reasonCode 是可选的父 LLM 可见说明，不是额外消息。

#### 2.3.3 断言常量（非契约字段）

> 以下常量是**测试断言**，**不得作为 schema 字段**（`fixtures.json` 的 `assertion_constants` 键承载）。DOM 可以展示这些值（如回执徽标），但 contract 仍视其为断言常量。

| 常量 | 期望值 | 适用视图 | 说明 |
|---|---|---|---|
| `delivery` | `tool_result` | M2/M4/C3 | 终止不得以 steer/user message 投递（R-M13-04） |
| `userMessagesAdded` | `0` | 父会话 | 父 user 消息增量必须为 0（R-M13-03） |
| `parentInterrupted` | `false` | 父会话 | 父回合不被打断 |
| `promptCalls` | `0` | 终止链 | 父 `/prompt` 调用数为 0（R-M13-02） |
| `parentUserMsgDiff` | `0` | 父会话 | 父 user message id 集合差为 0 |
| `parentTurnState` | `continued` | 父会话 | 父回合继续 |
| `legacyParentMessageCalls` | `0` | 终止链 | 旧两步父留言动作调用数为 0（R-M13-01） |
| `transactionCount` | `1` | 终止事务 | 单一事务（R-M13-07） |
| `recordCount` | `1` | 终止事务 | 单一 record（R-M13-07） |
| `frameIdConsistentAcrossViews` | `true` | M2/M3/M4/M9/M10 | 所有投影同 frameId |
| `synthetic` | `true` | **仅 M3** | 后台注入是合成 task-result continuation |
| `taskResult` | `true` | **仅 M3** | 区分 task-result continuation 与裸 prompt |
| `injectionProducer` | `kernel` | **仅 M3** | M3 注入由 kernel `opencode/packages/opencode/src/tool/task.ts` 的后台 `notify`/`inject` 生成；cherry/UI 不得生成该注入 |
| `evidenceDistinctSources` | `>=2` | CORE-C2 | 至少 2 个不同 `source`；测试/运行期断言，非 schema |
| `recordAbsentUiState` | `unknown` | V-ABSENT | record 缺失时 UI 显示 `unknown`，不伪造终态（R-M13-25） |
| `kernelCancelSource` | `human` | **仅 M2** | CancelReason 投影来源（需 kernel 定向修改） |

#### 2.3.4 投影不变量

| # | 不变量 | 机判 fixture |
|---|---|---|
| K1 | C3 视图必须引用同一 record；不得创建第二 record/第二回执对象 | `F-CORE-C3-SAME-FRAME-MULTI-01` / `F-CORE-C3-UI-RECEIPT-PROJECTION-01` |
| K2 | 视图只能携带 record 字段子集；不得发明新字段 | `F-CORE-C3-UI-RECEIPT-PROJECTION-01` |
| K3 | M2 必须携带 `CancelReason.terminal` + `source=human`，且父 LLM 可见 | `F-CORE-C3-M2-TERMINAL-PROJECTION-01` |
| K4 | M3 必须是 `taskResult:true` + `frameId` 的 task-result continuation；裸 prompt 拒绝 | `F-CORE-C3-M3-BACKGROUND-CANCELLED-01` / `F-CORE-C3-M3-NAKED-PROMPT-NEG-01` |
| K5 | M4 一次 terminate 返回同一 record；`ClusterTerminateResult.record` 是外层载体 | `F-CORE-C3-M4-IPC-RESULT-01` |
| K6 | M9/M10 只是观察面；父 LLM 不自动读；M10 不把 cause/terminal 写入 state schema | `F-CORE-C3-M9-EVENT-PROJECTION-01` / `F-CORE-C3-M10-STATE-PROJECTION-01` |
| K7 | 父会话零 user message；零 `/prompt`；**禁止** `sendParentMessage` | `F-CORE-C3-ZERO-PARENT-MSG-01` / `F-CORE-C3-PARENT-PROMPT-NEG-01` / `F-CORE-C3-PARENT-USER-DIFF-NEG-01` |
| K8 | 投影常量不得写入 record/schema；state/signal 不扩 cause/terminal | `F-CORE-C3-CONST-AS-FIELD-NEG-01` / `F-CORE-C3-STATE-CAUSE-NEG-01` / `F-CORE-C3-SIGNAL-TERMINAL-NEG-01` |
| K9 | `record` 缺失（含 f34 kernel-direct）时 UI 显示 `unknown`；不得伪造终态、不得回退旧留言 | `F-CORE-C3-RECORD-ABSENT-UNKNOWN-01` / `F-CORE-C3-RECORD-ABSENT-FORGE-NEG-01` |

---

## 3. M13 投影矩阵（M1~M12 + M13）

> **M13 不是第 13 条传输通道**，而是 M1~M12 共同携带/引用的**唯一终止记录**。下表的「M13 关系」列说明各机制是 record 的投影、观察面、允许的普通结果，还是退役/禁止路径。

### 3.1 M1~M12 + M13 全表

| # | 机制 | 生产者 | 传输/载体 | 消费方 | 父 LLM 可见 | M13 关系 | 当前状态 |
|---|---|---|---|---|---|---|---|
| M1 | `task` 同步结果 | 子会话最后文本 | 核 `task` tool 返回值 | 父 LLM（tool_result） | **是** | 普通结果通道，**不是终止 record 投影**；自然完成不生成 record | 现役 |
| M2 | `task` 取消/错误 | 核取消/异常 | `CancelReason.terminal` + `source=human` → task error/tool_result | 父 LLM | **是** | **record 投影**（V-M2） | 现役；kernel 需定向修改 |
| M3 | `task` 后台完成/取消注入 | **kernel**（`opencode/packages/opencode/src/tool/task.ts` 的后台 `notify`/`inject`）；cherry/UI 不得生成该注入 | kernel `ops.prompt` + `synthetic:true` + `taskResult:true` + `frameId` | 父 LLM | **是** | **record 投影**（V-M3）；不得裸 prompt；断言必须含 `synthetic:true` + `taskResult:true` + `frameId` | 条件现役；需补 cancelled |
| M4 | 人类终止 IPC | UI / 主进程 | `cluster-terminate` invoke → `ClusterTerminateResult.record` | 渲染层 / f34 main action | 否（间接经 M2） | **record 载体**（V-M4） | 现役；无 record |
| M5 | 旧 parent-message | UI / f34 | 旧 `cluster-send-parent-message` → 桥 `/prompt` | 父会话 user message | **是** | **退役**；终止路径禁止（R-M13-01/02） | legacy；只作历史 |
| M6 | f34 main action 父留言 | f34 guard | 主进程 loopback → 旧 sendParentMessage → `/prompt` | 父会话 user message | **是** | **退役**；与 M5 同链 | legacy；R2-4 后停 |
| M7 | f34 桥 fallback | f34 guard | 直接 `bridge.send_prompt` → `/prompt` | 父会话 user message | **是** | **退役**；旧安全网 | legacy；M2/M3 就位后停 |
| M8 | `subagent_signal` 信封 | 子/治理层 | `SignalEnvelope` / `DecisionEnvelope` | 根/中间层/human | 可能 | **不承载 terminal**；M8 不是终止通道（R-M13-15） | 契约/计划；不扩 |
| M9 | 核 SSE 事件流 | 核 | `subagent-terminal` 等事件 | U0 / 渲染层 / blackbox | **否** | **record 观察面**（V-M9） | 现役 |
| M10 | 主进程状态投影 / registry | 主进程 | 状态机 + `subagent_state` | 渲染层 / UI | **否** | **record 观察面**（V-M10）；state 不加 cause | 现役 |
| M11 | 文件 / DB / 日志 / 导出 | 子会话 | 文件系统 / sqlite / blackbox | 任何能读的 agent / 人类 | 需主动读取 | 间接观察；**不是终止信号** | 现役 |
| M12 | `question` / `notify_user` / U6 | 主线程 / 治理层 | U6 → 人类 | 人类 | 否 | 人机信号；**不是子→父终止通道** | 现役 |
| **M13** | **TerminalRecord** | 主进程（单事务） | 一条 record，被 M2/M3/M4/M9/M10 投影 | 上述消费方 | 经 M2/M3 为是；M4/M9/M10 为否 | **唯一事实源**；C2 = record，C3 = 投影 | **本文件冻结** |

> **投影条件**：M2/M3 仅在**存在 `TerminalRecord`**（人类/guard/system 终止事务）时是 record 投影；普通 `completed`/`error`（无终止事务）仍走 M1 的 task result，不生成 record，也不得伪造 `frameId`。M4 仅在 `cluster-terminate` invoke 时携带 record；M9/M10 仅观察已确证的终止记录。**若 `record` 缺失（含 f34 kernel-direct 无 record），不得伪造终态，UI 显示 `unknown`（R-M13-25）。**
>
> **legacy parent-message 生命周期**：`subagent_cluster_actions` **1.1.0 保留 legacy parent-message 原样**；**2.0.0 才删除**；**包 A 不删 legacy**。本契约只禁止终止路径使用 legacy，不要求包 A 立即删除通道定义。

### 3.2 M2 / M3 / M4 / M9 / M10 逐项明细

| 项 | 携带哪些字段 | 谁消费 | 父 LLM 可见 | 不变量 |
|---|---|---|---|---|
| **M2** | `frameId` / `state` / `cause` / `actor` / `confirmedAt` / `note?` / `tags?` / `reasonCode?`；`CancelReason.source=human`；`CancelReason.terminal` 为投影 | 父 LLM（task error/tool_result） | **是** | 不得 `delivery=steer`；不得父 user 增量；`frameId` 与 record 同值 |
| **M3** | `frameId` / `state` / `cause` / `actor` / `confirmedAt` / `note?` / `tags?` / `reasonCode?`；`synthetic=true` / `taskResult=true`；producer = kernel `task.ts` 后台 `notify`/`inject` | 父 LLM（合成 task-result continuation） | **是** | 必须是 task-result continuation；断言含 `synthetic:true` + `taskResult:true` + `frameId`；cherry/UI 不得生成该注入；缺任一即拒绝；不是裸 prompt |
| **M4** | 全部 15 个 record 字段，位于 `ClusterTerminateResult.record` | 渲染层（回执/树/receipt）与 f34 main action | 否（间接经 M2） | 一次 terminate 单事务；`record` 不是新 record 字段；record 缺失按 R-M13-25 显示 `unknown` |
| **M9** | `frameId` / `targetSessionId` / `parentSessionId` / `actor` / `state` / `cause` / `confirmedAt`（7 字段） | U0 / 渲染层 / blackbox | 否 | 只观察；不得作为父 LLM 通知；`actor` 必须与 record 同值 |
| **M10** | `targetSessionId` / `state`；`frameId` 只作 correlation | 渲染层 / UI | 否 | **不加 cause/terminal 到 `subagent_state`**；state 只投影状态 |

---

## 4. C1~C9 覆盖矩阵（每项 ≥1 fixture + ≥1 DOM 锚点）

| 能力 | 目标行为（V10.3） | fixture ids（本 M13 版） | DOM 锚点 ids | 当前生产现状 | 缺口 |
|---|---|---|---|---|---|
| **C1 状态真相** | 出生不完成；`completed` 先有 running/busy 证据；undefined/running/词表外 → unknown；终态可证 | `F-C1-BIRTH-NO-COMPLETE-01`、`F-C1-BIRTH-COMPLETE-NEG-01`、`F-C1-FINISH-EVIDENCE-01`、`F-C1-UNKNOWN-NOT-SUCCESS-NEG-01` | `DOM-STATE`、`P-DOM-NODE`、`P-DOM-DEPTH`、`P-DOM-STATE`、`P-DOM-BUCKET` | 部分：9 态状态机已有；出生 latch/finish 证据门未集成 | 出生窗口可能先 completed；unknown 可能被读成成功 |
| **C2 立方体状态语法** | 9 态/6 桶由材质/几何/光照/接地影/动效表达；无图例/托盘/状态镜/glyph；节点内 `<rect>=0`；`betaFor=1`；failed≠cancelled | `F-C2-NO-LEGEND-GLYPH-01`、`F-C2-LEGEND-NEG-01`、`F-C2-FAILED-NEQ-CANCELLED-01`、`F-C2-RECT-ZERO-01`、`F-C2-BETA-1-01`、`F-C2-BUCKET-CONSERVATION-01` | `DOM-CUBE-GRAMMAR`、`DOM-STATUS-ICON-ZERO`、`DOM-NODE-RECT-ZERO`、`DOM-EDGE-DASHED`、`DOM-BODY-RATIO`、`P-DOM-LEGEND` | legacy 冲突 + 部分：有 `LegendCube`/角色 Icon/StateDot；无 material 语法 | 图例/glyph 需删除；failed/cancelled 需物理区分 |
| **C3 回合拓扑** | 当前回合/归档/回放/M0/M1/M2；按 `originInputId` 分组；历史只读；缩略图无节点/标签 | `F-C3-ARCHIVE-ORIGIN-01`、`F-C3-M0M1M2-THUMB-01`、`F-C3-ARCHIVE-LIVE-MUTATE-NEG-01` | `DOM-THUMB-NO-NODE`、`DOM-THUMB-NO-LABEL`、`DOM-SCENE-READONLY`、`P-DOM-ROW`、`P-DOM-RENDER-NODE` | 缺失：生产无 originInputId、无归档 VM | 新建 turn/archive VM；禁止 `turnKey` 存储 |
| **C4 治理聚合** | 三族 Geass/Homura/GN-004；深度 rel/abs；主树零治理节点；unknown 不归 Homura | `F-C4-GOV-FAMILIES-01`、`F-C4-UNKNOWN-NOT-HOMURA-01`、`F-C4-GOV-IN-MAIN-NEG-01` | `DOM-GOV-NODE-ZERO`、`P-DOM-ROLE`、`P-DOM-ARBITRATION` | 缺失：无治理聚合 VM/dock | 主树 `[data-gov-node]=0`；unknown 单列 |
| **C5 终止语义** | `reasonCode` 4 字面量 + null + 自定义 note + 无理由；单次 terminate record；父线程零 user message；record 缺失显示 unknown | `F-C5-PRESETS-01`、`F-C5-TERMINATE-SINGLE-STEP-01`、`F-C5-NO-REASON-01`、`F-CORE-C2-NOTE-TAGS-REASON-01`、`F-CORE-C3-ZERO-PARENT-MSG-01`、`F-CORE-C3-RECORD-ABSENT-UNKNOWN-01` | `DOM-RECEIPT`、`DOM-RECEIPT-BADGES`、`DOM-TERMINAL-RECORD`、`DOM-TERMINAL-LEGACY-ABSENT`、`DOM-RECORD-ABSENT-UNKNOWN`、`P-DOM-CONFIRM`、`P-DOM-MESSAGE-INPUT`、`P-DOM-ACTION-TERMINATE`、`P-DOM-ACTION-CONFIRM` | legacy 冲突：两步式留言、`failed(human_aborted)`、无 record | 按 M13 重建；删除旧留言；新增 record/回执；record 缺失显示 unknown |
| **C6 节点卡与跳转** | 卡含名称/上级/分支/耗时/工具量/最后命令 + 原始任务/汇报两条收纳；跳转真实 `session_id` | `F-C6-CLICK-FOCUS-CARD-01`、`F-C6-CARD-FIELDS-01`、`F-C6-JUMP-REAL-SESSION-01`、`F-C6-MAPPED-SESSION-NEG-01` | `DOM-PANEL-INPUT`、`DOM-PANEL-OUTPUT`、`DOM-OUTPUT-KIND`、`DOM-NAV-PATH`、`P-DOM-PANEL` | 部分 + legacy：点击直接导航，无卡/聚焦 | 点击 = 聚焦 + 开卡；跳转独立 |
| **C7 镜头与标签** | 点击 320ms 聚焦；全屏预算 22/24、13/18；跟手 ≤2px；hover +3；非全屏 ≤4 | `F-C7-LABEL-BUDGET-1600-01`、`F-C7-LABEL-BUDGET-1100-01`、`F-C7-FOLLOW-2PX-01`、`F-C7-PERSISTENT-LABELS-NEG-01`、`F-C7-190MS-BLANK-NEG-01` | `DOM-FOLLOW-DX`、`DOM-FOLLOW-DY`、`DOM-LABEL-BUDGET`、`DOM-LABEL-COUNT`、`P-DOM-LABEL`、`P-DOM-ISO` | 部分/缺失：标签常驻；无 follow 度量 | 标签预算/迟滞；跟手同 tick |
| **C8 动效/背景/LOD** | running 呼吸+弧+粒子；settling 一次性；idle 静止；reduced-motion 全停 | `F-C8-RUNNING-MOTION-01`、`F-C8-IDLE-STATIC-01`、`F-C8-REDUCED-MOTION-01`、`F-C8-LEAK-NEG-01` | `DOM-FRESH`、`DOM-HIGHLIGHT-SWEEP`、`DOM-ORBIT-ARC`、`P-DOM-RAIL` | 缺失：生产 Cube 无动画/弧/粒子 | 新建动效层；idle/reduced 静止 |
| **C9 信息层** | 上下栏真实信息；6 桶纯文字计数；筛选；全屏；380 自适应 | `F-C9-COUNT-CONSERVATION-01`、`F-C9-FILTER-01`、`F-C9-380-NO-OVERFLOW-01`、`F-C9-FULLSCREEN-01`、`F-C9-COUNT-NONCONSERVATION-NEG-01` | `DOM-STATUS-COUNT`、`DOM-FS`、`P-DOM-STATS`、`P-DOM-WINDOW-COUNT`、`P-DOM-WINDOW-TOTAL`、`P-DOM-WINDOW-LIMIT`、`P-DOM-OMITTED`、`P-DOM-TRIGGER`、`P-DOM-TREE-OPEN`、`P-DOM-BREATHING` | 部分 + legacy：仅 4 统计数据 + legend | 6 桶纯文字；删 legend；补全屏/380 |

> **DOM 覆盖说明**：C1~C9 九项均至少有一个 DOM 锚点；无任何能力仅靠 fixture 而无 DOM。CORE-C1/C2/C3 另有 `DOM-TURNKEY-LEGACY-ABSENT` / `DOM-TERMINAL-RECORD` / `DOM-RECEIPT-BADGES` 等锚点。所有“无 DOM 替代机判面”的假设不适用于本矩阵。

---

## 5. H1 / H2 / H3 / H4 → 字段与拒绝条件映射

| 裁决 | 目标语义 | 承载字段 | 拒绝条件 | 迁移路径 |
|---|---|---|---|---|
| **H1=A** | 人类终止 = `state=cancelled` + `cause=human_terminated`；`state=failed` 只允许 guard/system；subagent 只允许 `cancelled + arbitrated`；`failed(human_aborted)` 只作历史兼容 | `actor` / `state` / `cause` / `confirmedAt` | R-M13-06（人类新写 failed+human_aborted）；R-M13-19（actor/state/cause 不匹配，含 subagent failed） | `stopGovernanceChild` 终态从 `failed(human_aborted)` 改为 `cancelled` + `human_terminated`；旧数据只读 |
| **H2=E** | 人类终止 = 一个原子事务；子终态 + 父级投影同 record；note/tags/无理由同 record；15 个顶层字段全部 public（含 `requestedAt`） | `frameId` / `idempotencyKey` / `targetSessionId` / `parentSessionId` / `scope` / `affected` / `actor` / `state` / `cause` / `requestedAt` / `confirmedAt` / `evidence` / `note` / `tags` / `reasonCode` | R-M13-01/02/03/04/05/07/08/09/10 | 单次 `terminate` 事务；删除旧两步动作；父投影走 M2/M3 |
| **H3=D** | 不得存储 `turnKey`；根用户输入 `originInputId` 为因果原点；后代继承；缺失 `derived`/`unassigned`，不伪造 | `originInputId` / `originSource` / `syntheticContinuation` / `newTurn`（渲染层） | R-M13-12（伪造/改写原点、`turnKey` 存储）；R-M13-13（非 root user message） | `ClusterTreeNodeVM` 增 origin 字段；`buildClusterTree` 增输入；Trigger 注入；删除 `turnKey` 存储 |
| **H4=A（措辞修正）** | **仅 root 自身 continuation 可以走 user message；禁止 child→parent 的裸 user prompt；允许结构化 terminal projection / tool_result / frame** | `syntheticContinuation` / `originInputId`（继承） / `newTurn=false`；M2/M3 结构化投影 | R-M13-01/02/03/11/13 | root 续跑标记 + 继承原点；M3 归类为 kernel `task.ts` 后台 `notify`/`inject` 生成的 task-result continuation（断言 `synthetic:true` + `taskResult:true` + `frameId`；cherry/UI 不得生成）；子→父裸 prompt 全禁 |

> **H4 根例外 vs 子→父禁止（机判）**：
> - root synthetic continuation：`syntheticContinuation=true` + 继承 `originInputId` + `newTurn=false`；允许 user message（窄例外）。
> - child→parent：任何裸 user prompt / `/prompt` / `sendParentMessage` 均拒绝；只允许 M1/M2/M3 的结构化 result/projection。
> - M3 不是裸 prompt：必须 `synthetic=true` + `taskResult=true` + `frameId`；producer = kernel `opencode/packages/opencode/src/tool/task.ts` 的后台 `notify`/`inject`；cherry/UI 不得生成该注入。
> - `record` 缺失（含 f34 kernel-direct）：UI 显示 `unknown`，不伪造已终止、不回退 `failed(human_aborted)`、不发父消息（R-M13-25）。

---

## 6. 拒绝条件清单（可机判）

> 任一命中即**拒绝**该写入/record/投影/UI 产物，并记录 `reject_code`。R-M13-01~R-M13-25 为本契约的拒绝条件清单；**R-M13-17~R-M13-25 为契约级拒绝条件，RED 覆盖状态以 `test_reports/f27/red/m13/R0_M13_RED.md` 为准（不得声称已全部转 RED）**。

| 编号 | 拒绝条件（机判） | 证据/来源 |
|---|---|---|
| **R-M13-01** | 终止新路径出现 `sendParentMessage` 方法/字段/通道/UI（含旧 `cluster-send-parent-message` / `send_parent_message`） | H2=E/H4=A；M13；`useClusterTreeActions.ts:70,122-131`；`ClusterTreeIso.tsx:173-182` |
| **R-M13-02** | 终止父级信号使用 `/api/session/<parent>/prompt`（非 root 自身 continuation） | H2=E/H4=A；`EurekaAgentService.ts:5058` |
| **R-M13-03** | 父会话 user message 增量 > 0（`userMessagesAdded != 0` / `parentUserMsgDiff != 0` / parent user 计数增加） | H2=E；F4 旧口径只作违规证据 |
| **R-M13-04** | `delivery != tool_result`（含 steer / user message / chat bubble） | H2=E；M13 断言常量 |
| **R-M13-05** | 把 `userMessagesAdded` / `parentInterrupted` / `promptCalls` / `parentUserMsgDiff` / `parentTurnState` 等父投影常量写成 record/schema 字段 | M13 第 4 条；§2.3.3 |
| **R-M13-06** | 人类终止新写入 `failed` + `human_aborted`（或 `actor=human` 但 `state=failed`）；`state=failed` 出现在 `actor=human/subagent` | H1=A；`EurekaAgentService.ts:5273-5281` |
| **R-M13-07** | 同一终止被拆成两段事务、两个 frameId，或出现并列 `frame` 与 `receipt` 双对象（旧结构作废，不得复活） | M13 第 3 条；H2=E |
| **R-M13-08** | `note`/`tags`/`reasonCode` 在第二个事务/另一投递通道中到达（含旧两步式留言） | H2=E；M13 |
| **R-M13-09** | record 缺少任一必填字段（`frameId`/`idempotencyKey`/`targetSessionId`/`parentSessionId`/`scope`/`affected`/`actor`/`state`/`cause`/`requestedAt`/`confirmedAt`/`evidence`） | M13 字段集 |
| **R-M13-10** | `evidence.length < 2`；元素缺少 `{kind,id,source,at}`；或全部来自同一来源（同源 ≥2，自证）。schema 只表达 `minItems: 2`；不同 source 由测试/运行期断言 | M13 evidence 冻结 |
| **R-M13-11** | M3 后台注入缺少 `taskResult=true` 或 `frameId`，或以裸 user prompt 投递 | M13 M3；H4 修正 |
| **R-M13-12** | 伪造/改写 `originInputId`；`derived` 无证据；缺失不标 `unassigned`；**禁止存储** `turnKey` / `turn_key` / `round_*` | H3=D；w1b §7.3 |
| **R-M13-13** | 非 root 走 user message / 子→父裸 user prompt | H4=A；M13 |
| **R-M13-14** | `subagent_state` schema 新增 `cause` / `terminal` 字段 | D-5=A / X-6；M13 |
| **R-M13-15** | `subagent_signal` schema 新增 terminal 类型，或 M8 信封被用作终止通道 | D-5=A / X-7；M13 |
| **R-M13-16** | 使用旧 `reason_code` / `reason_text` / `reason` 作为新字段，或自行新增理由字段 | M13 第 8 条；§2.2.3 |
| **R-M13-17** | record 字段集扩张（超过 15 个顶层字段）或删除字段 | M13「不得增删」 |
| **R-M13-18** | 同一 `idempotencyKey` 重放产生新 record / 新副作用 | H2=E；f27 I6 |
| **R-M13-19** | actor/state/cause 不匹配（human 非 cancelled+human_terminated；guard/system 越界；subagent failed；subagent 冒充 human_terminated） | H1=A；§2.2.2 |
| **R-M13-20** | `scope`/`affected` 不一致（node 非空、subtree 越界或漏后代） | M13；A6 |
| **R-M13-21** | 对根生成 record（无 `parentSessionId`）或把自然完成/未知状态写成 terminate record | M13 值域；§2.2.1 |
| **R-M13-22** | C3 视图发明 record 之外的字段，或把视图当作第二契约对象 | M13 第 3 条；K2 |
| **R-M13-23** | 把 record 当状态机使用（`state` 超出 `cancelled`/`failed`）或终态被逆转 | H1=A；state schema 终态不可逆 |
| **R-M13-24** | 用 M11/M12（文件/DB/question/notify）替代终止投影作为父级终止信号 | M13 投影矩阵 |
| **R-M13-25** | `record` 缺失（含 f34 kernel-direct 无 record）时伪造终态（cancelled / `failed(human_aborted)`）、把 `unknown` 读成已终止，或回退旧父留言通道 | M13；V-ABSENT；`F-CORE-C3-RECORD-ABSENT-UNKNOWN-01` / `F-CORE-C3-RECORD-ABSENT-FORGE-NEG-01` |

---

## 7. fixtures / DOM 锚点索引与覆盖计数

### 7.1 文件结构

- `fixtures.json`：顶层 `version` / `generated_at` / `source_priority` / `m13_record` / `fixtures`。每条含 `id` / `capability` / `contract` / `kind` / `input` / `expected` / `assertion_constants` / `source` / `dom_anchor` / `current_code_red` / `notes`；负例另有 `reject_if` / `reject_code`。
- `dom_anchors.json`：顶层 `version` / `anchors`。每条含 `id` / `capability` / `selector` / `expected` / `source` / `current_production_selector` / `current_status` / `gap`。

### 7.2 覆盖计数（与 `self_check.log` 对账）

| 维度 | 要求 | 实测 |
|---|---|---|
| fixture 总数 | 与旧版 71 同量级（±20%，即 57~85） | **82** |
| CORE-C1 | ≥5 | **8** |
| CORE-C2 | ≥5 | **20** |
| CORE-C3 | ≥5 | **17** |
| C1~C9 | 每项 ≥1 | **9/9**（C1 4 / C2 6 / C3 3 / C4 3 / C5 3 / C6 4 / C7 5 / C8 4 / C9 5） |
| 负向 fixture | 每条含 `reject_if` + `reject_code` | **31** 条，全部齐备 |
| DOM 锚点 | 覆盖 V10.3 + 生产 + M13 终止记录 + record 缺失 | **54**（V10.3/M13 29 + 生产 25） |
| 总量差异理由 | 旧 71 → 新 82（+11） | 旧 71→74：C2/C3 重平衡 +2、C5 1→3 +2、CORE-C1 −1；G0-r2 +7：CORE-C2 +5、CORE-C3 +2；修复批 +1（guard/system + human_terminated 负例）。DOM 51→54（+3：M13 +2、record 缺失 +1） |
| fixture id 策略 | id 稳定可追溯 | C1~C9 沿用旧 id；CORE-C2/C3 的旧 frame/receipt 双套 id **不复用**（语义已作废），改用 M13 语义 id（如 `F-CORE-C2-FULL-RECORD-01`、`F-CORE-C3-SAME-FRAME-MULTI-01`） |

### 7.2.1 能力级拒绝码（C1~C9 负例；与 R-M13 分开）

| 码 | 条件 |
|---|---|
| `R-CAP-C1-01` | 出生即 completed 或 completed 前无 running/busy 证据 |
| `R-CAP-C1-02` | unknown / 词表外状态被读成 succeeded |
| `R-CAP-C2-01` | 图例/托盘/状态镜/glyph 仍存在 |
| `R-CAP-C3-01` | 归档/回放被 live 事件改写 |
| `R-CAP-C4-01` | 治理节点进入主树（`[data-gov-node] > 0`） |
| `R-CAP-C6-01` | 跳转使用映射/伪造 session id |
| `R-CAP-C7-01` | 非全屏常驻标签 >4 |
| `R-CAP-C7-02` | 出现 190ms 淡出/空窗 |
| `R-CAP-C8-01` | idle/archive/replay/reduced-motion 仍有循环动画或粒子泄漏 |
| `R-CAP-C9-01` | 6 桶计数不守恒 |

### 7.3 `expected` op 词表（机判约定）

`eq` / `ne` / `null` / `has_keys` / `absent_keys` / `not_has_key` / `not_contains` / `gte` / `lte` / `count` / `sum_eq` / `subset` / `same_value` / `reject`。

### 7.4 自检入口

```powershell
# 自检脚本为临时脚本（不落本目录，避免超出本叶 4 文件写面）
python <temp>/selfcheck_m13.py
```

> 实际运行结果与退出码以同目录 `self_check.log` 的机器输出为准（本文件不预先宣称 PASS）。JSON 解析失败、M13 字段集不一致、CORE 计数不足、C1~C9 缺项、负例缺 `reject_if`/`reject_code`、正向 fixture/contract 出现禁止字段、旧载体名/旧理由字段残留，任一即自检失败。

---

## 8. 当前生产缺口（只读登记，编号 G-M13-xx）

> 本表只登记现状，不代表实现方案；所有修复按 W1-β 波次执行。旧 F4「父 user 消息命中」**只能作违规证据**。

| # | 文件:行 | 现状 | 违反契约 | 处置归属 |
|---|---|---|---|---|
| G-M13-01 | `useClusterTreeActions.ts:70,122-131`；`ClusterTreeIso.tsx:173-182` | 仍导出并实现 `sendParentMessage`；UI 先 `terminateNode` 再独立 `sendParentMessage`（旧两步式） | H2=E / R-M13-01/08 | R2-1/R2-3 |
| G-M13-02 | `EurekaAgentService.ts:5035-5087`（`:5058`） | `sendClusterParentMessage` 直接向父会话 `POST /api/session/:sid/prompt` | H2=E/H4=A / R-M13-02 | R2-1 |
| G-M13-03 | `EurekaAgentService.ts:4942-4947` | `ClusterTerminateResult` 仅 `{ok,state,reason?,scope}`；无 `ClusterTerminateResult.record` | CORE-C2 / V-M4 | R2-1/R2-2 |
| G-M13-04 | `EurekaAgentService.ts:5273-5281`、`:4902-4905` | 停止链终态写 `failed` + `human_aborted` | H1=A / R-M13-06 | R2-1 |
| G-M13-05 | `useClusterTreeActions.ts:110-114` | `reconcileTerminalFromAction(..., 'human_aborted', ...)` | H1=A / R-M13-06 | R2-1 |
| G-M13-06 | `F34EMainActionServer.ts:248-251`、`:407-408` | 缺口：`sendParentMessage` 仍是默认 handler | H2=E / R-M13-01 | R2-4 |
| G-M13-07 | `f34_eureka_guard.py:732-827` | 卡死仲裁父 fallback 走 `bridge.send_prompt` / 旧 main action，并落 `parent_notification_fallback` | H2=E/H4=A / R-M13-01/02 | R2-4（M2/M3 就位后停） |
| G-M13-08 | `opencode/packages/schema/src/cancel-reason.ts:7,20-26` | `CancelReason.Source` 只有 `arbiter/engine/interrupted`，`Info` 无 `terminal`；无 `source=human` | M13 M2 / V-M2 | R2 前置（kernel 定向修改） |
| G-M13-09 | `opencode/packages/opencode/src/tool/task.ts:252-279,281-287` | producer = kernel 后台 `notify`/`inject`；当前只处理 `completed`/`error`，无 `cancelled`；`synthetic:true` 但无 `taskResult`/`frameId`；cherry/UI 不得生成该注入 | M13 M3 / R-M13-11 | R2（M3 补口） |
| G-M13-10 | `public/schema/subagent/subagent_cluster_actions.schema.json:20,37,107-144` | **现为 1.1.0（2026-10-23 人类显式授权直写；15937B / md5 `59d118f…`）**；1.1.0 保留 legacy parent-message 原样，2.0.0 才删除；包 A 不删 legacy；终止路径仍须禁止（R-M13-01/02） | H2=E / R-M13-01/02 | R0-3 → 包 B（2.0.0 删除 legacy） |
| G-M13-11 | 同 schema `:67-84` | `ClusterTerminateRequest` 仅 `{sessionId,scope,actorSessionId?}`；无 `idempotencyKey/note/tags/reasonCode` | CORE-C2 / 请求载荷 | R0-3 → 包 A（s06xx） |
| G-M13-12 | `ClusterTreeIso.tsx:311-320` | UI 仍提供 `[data-cluster-message-input]`「向上级留言」入口 | H2=E / R-M13-01 | R2-3 |
| G-M13-13 | 生产面 `ClusterTerminateResult.record` 0 命中 | 无 TerminalRecord、无回执抽屉、无 record 投影 | CORE-C2/CORE-C3 | R2-2/R2-3 |
| G-M13-18 | `EurekaAgentService.ts` terminate 结果路径 | 无 record 时当前无 `unknown` 显式语义，存在回退旧失败/旧留言风险；须按 R-M13-25 处理 | CORE-C2/C3 / V-ABSENT | R2-1/R2-2 |
| G-M13-14 | `public/schema/subagent/subagent_state.schema.json` / `subagent_signal.schema.json` | 两者均未加 `cause`/terminal（**符合 D-5=A**） | —（无缺口） | 保持；不得扩 |
| G-M13-15 | `SessionService.ts:531-562` | `listChildSessions` 不返回 `created_at`；origin 归属可能缺证据 | H3=D / T2 | R3-1（cherry 内部 add-only） |
| G-M13-16 | `EurekaAgentService.ts:4970-5002` | `terminateClusterNode` 返回 `state: string` + `reason?`，未收紧到 record 值域 | CORE-C2 / R-M13-23 | R2-1/R2-2 |
| G-M13-17 | `f34_eureka_guard.py:694-707` | `_construct_cancel_reason` 用 `reason=hung` / `source=arbiter`；尚无 terminal 投影 | M13 M2 | R2-4 |

---

## 9. 未覆盖 / 当前不可判定项（显式）

1. **未实测**：本叶未启 dev/核/桥、未连 4096/8770/9333、未跑浏览器。C1 真实状态、C6 真机跳转、C7 跟手、C8 动效、C9 380/全屏等 DOM/行为判据只冻结**机判口径**，不冒充实测绿；由 R5 双通道按 §4.13 取证。
2. **kernel 定向修改尚未落地**：`CancelReason.terminal` + `source=human` 是 M2 投影的硬前提；本叶只冻结投影形状与 fixture，不写 kernel。落地顺序属 R2 前置。
3. **M3 标记尚未落地**：producer = kernel `opencode/packages/opencode/src/tool/task.ts` 的后台 `notify`/`inject`；`synthetic:true` + `taskResult:true` + `frameId` 是后台 task-result continuation 的机判标记；当前 task.ts 只有 `synthetic:true`。cherry/UI 不得生成该注入。若 kernel owner 对字段命名有异议，须上级裁决，不得在 record 上新增字段。
4. **`actor=subagent` 的细分 cause 组合**：本文件已冻结 `subagent` 只允许 `cancelled + arbitrated`、不得 failed/human_terminated；若治理层需要更细原因，只登记为**未决缺口**，呈上级裁决并走契约变更，不得自行新增理由字段。
5. **根终止不在 M13 值域**：当前 UI 不允许终止根（`ClusterTreeIso.tsx:161` 要求 `parentId !== null`）；`parentSessionId` 为必填非空，根不生成 record。
6. **evidence kind 枚举**：本文件冻结 `action_receipt` / `idle_confirm` / `cancel_reason`；schema 只表达 `minItems: 2`，「至少 2 个不同 source」由测试/运行期断言；新增证据类型须上级裁决，不扩 `subagent_state.evidenceKinds`。
7. **旧 R0-3 方案的 C2/C3 部分已被 M13 取代**：旧 `frame` + `receipt` 双对象结构只作历史；外层载体名固定为 `ClusterTerminateResult.record`，包 A 不得改回旧名，也不得改变 record 字段集。
8. **DOM 锚点当前状态**：多数 V10.3/M13 锚点在当前生产为 missing；`P-DOM-MESSAGE-INPUT`/`P-DOM-LEGEND` 等旧生产锚点仍 present，属待 R2/R4 清除的 legacy，不得当作通过证据。
9. **record 缺失路径**：`ClusterTerminateResult.record` 缺失（含 f34 kernel-direct）时只允许 UI `unknown`；不得伪造终态、不得回退 `failed(human_aborted)`、不得发父消息（R-M13-25）。该路径的真实运行期行为未实测，属当前不可判定，须 R2 双通道验证。

---

## 10. 三段交接

- **(1) 工程过程**：读取 W1β 五项设计裁决说明 §0.7/§0.8、V10.3 冻结与波次重排 §五/§十、旧 `v10_3_contract` 三件（结构与覆盖基线）、R0Schema 裁决包、生产现状与四份 public schema → 按 M13 冻结 `TerminalRecord` 字段集 → 按 G0-r2 已裁口径全量修订（载体 `record`、`requestedAt` 15 public、`reasonCode` 4 字面量 + null、evidence 3 kinds、actor/state/cause 边界、legacy 1.1.0/2.0.0、record 缺失 R-M13-25、M3 producer=kernel）→ 重做 CORE-C1/C2/C3 → 生成 `fixtures.json`（82 条）与 `dom_anchors.json`（54 条）→ 运行 Python 自检并落 `self_check.log`。**未写生产、未改 public、未启 dev/核/桥、未跑浏览器。**
- **(2) 交接状态**：本叶产出 = **已交付 / R0-M13 已闭合（警示放行级）**（三值口径：R0-M13 `已闭合（警示放行级）`；public 1.1.0 **已按人类显式授权写入**；GN-004 public 写入审查 = 警示放行 `ses_e96eb55b1ffeLQaX6pU0w1PMjh`；R0 闭合核验 = 警示放行 `ses_e96dc4282ffec9U0LdsqFUtd61`）。自检通过不等于 R1/R2 完成。
- **(3) 最终结果**：产物 = 本目录四个文件；契约核心 = C2 `TerminalRecord`（15 字段全部 public，含 `requestedAt`，唯一事实源）+ C3 同 record 投影（无第二对象）；载体 = `ClusterTerminateResult.record`；`reasonCode` = 4 字面量 + null；`evidence.kind` = 3 种；C1~C9 = 9/9 覆盖；负例 31 条全部含 `reject_if`/`reject_code`；DOM 54 条（含 `DOM-TERMINAL-RECORD` / `DOM-TERMINAL-LEGACY-ABSENT` / `DOM-RECORD-ABSENT-UNKNOWN`）。未闭合项 = §9 所列；下一步 = GN-004 复审 → s0601 包 A → Geass 写入 → 内核定向修改。
