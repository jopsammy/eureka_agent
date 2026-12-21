---
timestamp: "2026-10-23 00:00:00"
issue_id: "模块0-20261023-R01"
status: "分析中"
related_files:
  - "d:/eureka_agent/test_reports/f27/redesign/v10.3-frozen/index.html"
  - "d:/eureka_agent/test_reports/f27/redesign/v10.3-frozen/NOTES.md"
  - "d:/eureka_agent/test_reports/f27/redesign/v10.3-frozen/design/v10.3-addendum.md"
  - "d:/eureka_agent/test_reports/f27/redesign/v10.3-frozen-ERRATA.md"
  - "d:/eureka_agent/test_reports/f27/redesign/w1b_topology_reoptimization.md"
  - "d:/eureka_agent/.trae/documents/20261023_模块0_V10.3冻结与W1β波次重排.md"
  - "d:/eureka_agent/.trae/specs/f27-agent-cluster-tree/spec.md"
  - "d:/eureka_agent/.trae/specs/f27-agent-cluster-tree/topology.md"
  - "d:/eureka_agent/.trae/specs/f27-agent-cluster-tree/checklist.md"
  - "d:/eureka_agent/.trae/specs/f34-subagent-hang-guard/spec.md"
  - "d:/eureka_agent/.trae/specs/f34-subagent-hang-guard/checklist.md"
  - "d:/eureka_agent/test_reports/f27/v10_3_contract/fixtures.json"
  - "d:/eureka_agent/test_reports/f27/v10_3_contract/dom_anchors.json"
affected_modules: ["模块0", "模块8"]
---

# R0-1 · V10.3 + H1~H4 可机判契约矩阵

> **性质**：R0-1 叶交付物（G0 组），只冻结契约、fixture 与 DOM 锚点；**不修改生产代码、不修改 `public/`、不启 dev/核/桥、不跑浏览器**。本文件**不自称闭合**，最终由 R0-3、R0-2、GN-004 与人类门裁决。
> **范围**：契约核心三件（CORE-C1 树/回合、CORE-C2 原子终止帧、CORE-C3 终止回执）+ V10.3 九能力矩阵（C1~C9）。两套编号**不得混名**：`CORE-C*` 只指本 prompt 的核心三件；`C1~C9` 只指 V10.3 九能力矩阵。

## 1. 元信息与真相源优先级

### 1.1 元信息

| 项 | 值 |
|---|---|
| 任务 | W1-β / G0 / R0-1：把 V10.3 冻结 + H1~H4 裁决冻结成可机判契约 |
| 日期 | 2026-10-23 |
| 输入基线 | `v10.3-frozen/`（index.html / NOTES.md / design/v10.3-addendum.md）、`v10.3-frozen-ERRATA.md`、`w1b_topology_reoptimization.md`、`20261023_模块0_V10.3冻结与W1β波次重排.md`、f27 四锚、f34 四锚、生产代码只读现状 |
| 写面 | `test_reports/f27/v10_3_contract/**`（仅 contract.md / fixtures.json / dom_anchors.json / 自检日志） |
| 生产改动 | 0（只读核对；本文件不含任何生产写指令） |
| 闭合状态 | **未闭合**（R0-1 交付；R0-2 红基线、R0-3 Schema 裁决、GN-004 审查与人类门未完成） |

### 1.2 真相源优先级（冲突时自上而下）

1. **`v10.3-frozen/index.html`**：唯一结构/行为样张（DOM 锚点、交互语义、视觉语法）。
2. **`v10.3-frozen/NOTES.md` + `design/v10.3-addendum.md`**：样张唯一设计口径（addendum 为唯一设计补记；旧 `design/baseline.md` / `design/geometry.md` 已从冻结目录剔除，**引用即缺口**）。
3. **`v10.3-frozen-ERRATA.md`**：唯一修正口径（§2 自包含说明；§3 旧 baseline/geometry 已剔除；§5 index.html 底栏筛选按钮 `title` 乱码，行为不受影响，不得复制乱码）。
4. **H1~H4 人类裁决（2026-10-23）**：`H1=A / H2=E / H3=D / H4=A`。裁决是语义冻结，**优先于样张中的模拟字段**。
5. **`w1b_topology_reoptimization.md` §二**：C1~C9 能力定义。
6. **f27/f34 四锚**：任务级约束与证据口径（旧 F4「父 user 消息命中」已作废，只作违规证据）。
7. **生产代码**：只用于登记「当前生产现状/缺口」，**永不作契约真相源**。

### 1.3 已知口径冲突（必须显式处理，不得静默）

| 冲突 | 事实 | 本契约处理 |
|---|---|---|
| 样张 `turnKey` | `index.html:827-829`、`:1566`、`:2011-2012`、`:2324` 使用 `TURN` / `data-turn-key` / `turnKey` 作为样张模拟字段 | **H3=D 优先**：`turnKey` 不是生产存储键；生产禁用 `turnKey/turn_key/round_*` 存储；`originInputId` 为唯一因果原点。样张 `data-turn-key` 仅为历史样张痕迹，**不得移植** |
| 样张 `round` | `index.html:820-830` 用 `#187` / `round_msg_2041` 叙述回合 | 仅作视觉演示；生产回合 = 按 `originInputId` 分组的视图投影，不引入 `round_` 存储键 |
| 样张 `data-scene` / `data-fs` | 样张以 `data-scene` 切场景、`data-fs` 模拟全屏 | 生产契约只吸收 `data-fs` 语义（全屏标签预算/LOD），**不**把样张的 `data-scene` 场景切换器当生产 API |
| 样张 `sendParentMessage` 缺席 | 样张终止弹层只产生结构化回执（`index.html:681-738`、`:2607-2667`、`:2694-2722`） | **H2=E**：生产必须拆除 `sendParentMessage` / `/prompt` 父留言通道；旧实现只作历史缺陷证据 |
| 旧 F4 | f34 checklist/tasks/note 曾以「父会话 kernel user 消息命中」判通过 | **只能作违规证据**（见 §7 G-18）：父会话 user 增量 > 0 一律拒绝（R-03） |

### 1.4 R0-3 裁决边界

- 本文件对每个字段给出 **“是/否 + 理由”** 的 public 建议，并显式标注 **R0-3 为最终裁决**。
- **public 终判以 R0-3 裁决包为准（X-1~X-7 冲突已登记）**；本节各字段“是否 public”文字保留为 R0-1 建议原文，不因 R0-3 终判改写。
- 本文件**不写 `public/`**；凡判定需要 public 变更的字段，迁移路径一律指向 **s0601 → Geass → 人类**。
- 本文件不预设 R0-3 的最终结论；R0-3 若否决 public 建议，以 R0-3 裁决包为准，但**不得改变 H1~H4 的语义**。

## 2. 契约核心 CORE-C1 / CORE-C2 / CORE-C3

### 2.1 CORE-C1 · 树/回合契约（`originInputId` 因果原点，H3=D）

#### 2.1.1 树视图模型字段

| 字段 | 类型 | 必填 | 默认 | 取值范围 | 语义 | 真相源 | 是否 public | 迁移路径（生产 → 目标） |
|---|---|---|---|---|---|---|---|---|
| `rootId` | string | 是 | — | 非空会话 id | 根主会话 id（集群树根，depth 0） | f27 topology §6.1 C1；`clusterTree.ts:78-83` | 否 — 渲染层 VM 容器字段，非跨进程载荷；R0-3 最终裁决 | 保持 |
| `nodes` | Record<string, NodeVM> | 是 | — | 键 = 节点 id | 节点字典 | 同上 | 否 — 渲染层 VM 容器；R0-3 最终裁决 | 保持 |
| `order` | string[] | 是 | — | 先序、无重复 | 先序节点 id 序列 | 同上 | 否 — 渲染层 VM 容器；R0-3 最终裁决 | 保持 |
| `stats` | ClusterStats | 是 | 全 0 | 6 桶 + total，分区守恒 | 子会话统计（不含根） | `clusterTree.ts:52-83`、`:240-243` | 否 — 渲染层统计投影；R0-3 最终裁决 | 保持；新增 origin/archived 统计时按 add-only |
| `id` | string | 是 | — | 非空会话 id | 节点 id = 真实会话 id（禁止映射 id） | `clusterTree.ts:63-75`；NOTES §6.2 | 是 — 跳转必须使用真实 `session_id`；R0-3 最终裁决 | `ClusterTreeNodeVM.id` 继续使用真实 session id |
| `parentId` | string \| null | 是 | null | 已登记 id 或 null | 直接父节点；孤儿保留悬挂 parentId | `clusterTree.ts:63-75`、`:179-181` | 否 — 渲染层 VM；R0-3 最终裁决 | 保持 |
| `depth` | number | 是 | 0 | ≥0 | 层级深度 | `clusterTree.ts:228` | 否 — 渲染层 VM；R0-3 最终裁决 | 保持 |
| `rootId` | string | 是 | — | 非空 | 所属根 id | `clusterTree.ts:229` | 否 — 渲染层 VM；R0-3 最终裁决 | 保持 |
| `role` | string | 是 | `unknown` | 身份词表或 `unknown` | 角色（经 `safeResolve`，不得冒充） | `clusterTree.ts:222`、`:230` | 否 — 渲染层展示字段；R0-3 最终裁决 | 保持 |
| `state` | SubagentState | 是 | `unknown` | 9 态（`subagent_state` 1.1.0） | 唯一状态机状态 | `clusterTree.ts:223`；public state schema :5 | 是 — 已由 `public/schema/subagent/subagent_state.schema.json` 承载；R0-3 最终裁决 | 保持；H1 增加 `cause` 语义（见 H1） |
| `displayName` | string | 是 | id 兜底 | 非空 | 展示名兜底链 | `clusterTree.ts:232-234` | 否 — 渲染层展示字段；R0-3 最终裁决 | 保持 |
| `children` | string[] | 是 | [] | 已登记 id | 直接子节点（森林登记序） | `clusterTree.ts:235` | 否 — 渲染层 VM；R0-3 最终裁决 | 保持 |
| `terminated` | boolean | 是 | false | true/false | 终态桶投影（failed/cancelled） | `clusterTree.ts:236` | 否 — 派生投影；R0-3 最终裁决 | 保持；增加 `cancelled` 与 `failed` 区分（见 C2 九能力） |
| **`originInputId`** | string \| null | **是** | `null` | 根用户输入消息 id 或 null | **因果原点**：根用户输入 id；子会话 spawn 继承，后代继续继承；缺失必须显式 null | H3=D；w1b §7.3；f27 spec I10；样张模拟见 `index.html:820-829`（仅参考） | **是** — eureka 独有、跨主进程/渲染层且需契约测试锁定；R0-3 最终裁决 | `ClusterTreeNodeVM` 新增字段；`buildClusterTree` 增加 `originOf(id)` / `rootInputId` 输入；Trigger 从根用户输入消息 id 注入；**禁止用 `turnKey` 替代** |
| **`originSource`** | enum | **是** | `unassigned` | `root_input` / `spawn_inherited` / `synthetic_inherited` / `derived` / `unassigned` | 原点证据来源；`derived` 必须有可复算证据，`unassigned` 必须显式，不得伪造 | H3=D；w1b §7.3 | **是** — 与 `originInputId` 同属跨层因果契约；R0-3 最终裁决 | 新增字段；`unassigned` 为缺省；`derived` 记录 derivation evidence（消息 id / `created_at`） |
| **`syntheticContinuation`** | boolean | 是 | `false` | true/false | 是否 root 自身 auto-repacing continuation（H4=A 窄例外） | H4=A；f34 note §⑱；f34 spec V10.3 覆盖块 | **是** — root 自动续跑跨桥/核/渲染层，必须可审计；R0-3 最终裁决 | 新增字段；仅 root 自身可为 true；子节点一律 false；必须继承 `originInputId` |
| **`newTurn`** | boolean | 否（派生） | `false` | true/false | 视图投影：该节点是否开启新回合；生产**不存储** | H3=D；H4=A | 否 — 纯派生视图字段；R0-3 最终裁决 | 由 `originInputId` 是否变化派生；`syntheticContinuation=true` 时必须 false |
| **`turnKey`** | — | **禁止** | — | — | **不得作为存储键/持久字段**；仅允许作为样张历史痕迹存在 | H3=D；w1b §7.3；本契约 R-05 | 否 — 明令禁止；R0-3 最终裁决 | 删除任何 `turnKey/turn_key/round_*` 存储；视图按 `originInputId` 分组 |

#### 2.1.2 回合不变量

| # | 不变量 | 机判锚点 |
|---|---|---|
| T1 | 同一根用户输入下的所有后代共享同一 `originInputId`；spawn 只继承、不改写 | fixture `F-CORE-C1-ORIGIN-INHERIT-01` |
| T2 | 无根用户输入证据时必须 `originInputId=null` + `originSource=unassigned`；不得伪造 | `F-CORE-C1-MISSING-UNASSIGNED-01` |
| T3 | 有可复算派生证据时可 `originSource=derived`，并记录证据 id；仍不得伪造新 id | `F-CORE-C1-DERIVED-01` |
| T4 | root 自身 synthetic continuation 继承原点、`syntheticContinuation=true`、`newTurn=false`；**只有 root** | `F-CORE-C1-ROOT-SYNTH-01` |
| T5 | 任何子→父 user prompt 一律禁止（H4=A 只允许 root 自身） | `F-CORE-C1-CHILD-PARENT-PROMPT-NEG-01` |
| T6 | 跨原点分组交集必须为 0；归档按 `originInputId` 分组 | `F-C3-ARCHIVE-ORIGIN-01` |

### 2.2 CORE-C2 · 原子终止帧（H2=E）

#### 2.2.1 原子帧字段

| 字段 | 类型 | 必填 | 默认 | 取值范围 | 语义 | 真相源 | 是否 public | 迁移路径（生产 → 目标） |
|---|---|---|---|---|---|---|---|---|
| `frameId` | string | 是 | — | 非空 | 原子帧唯一 id；同一事务的两个投影必须同值 | H2=E；w1b §7.3 | **是** — 跨 IPC 的终止事务标识；R0-3 最终裁决 | 新增；替代“先 terminate 再 sendParentMessage”两段式 |
| `transactionId` | string | 是 | — | 非空 | 原子事务 id（与 `frameId` 同帧） | H2=E | **是** — 跨主进程/桥事务标识；R0-3 最终裁决 | 新增；主进程单事务 |
| `idempotencyKey` | string | 是 | — | 非空、稳定 | 幂等键（重复提交不产生新副作用/新回执） | H2=E；f27 spec I6 | **是** — 跨层幂等契约；R0-3 最终裁决 | 新增；`term:<sessionId>:<requestId>` |
| `targetSessionId` | string | 是 | — | 非空真实 session id | 被终止节点 | H1=A/H2=E | 是 — IPC 载荷；R0-3 最终裁决 | 沿用 `sessionId`，禁止映射 id |
| `scope` | enum | 是 | `subtree` | `node` / `subtree` | 终止域 | 样张 `index.html:687-694`；f27 spec F3 | 是 — IPC 载荷；R0-3 最终裁决 | 沿用；默认 subtree；叶子可为 node |
| `affected` | string[] | 是 | [] | 已登记 id 列表 | 实际受影响节点（node 域为空；subtree 为后代） | 样张 `index.html:2617`、`:2686` | 是 — 回执/投影载荷；R0-3 最终裁决 | 新增；不允许省略 |
| `actor` | enum | 是 | — | `human` / `subagent` / `system` / `guard` | 发起者；人类终止必须 `human` | H1=A；样张 `:2643` | 是 — 回执字段；R0-3 最终裁决 | 新增；人类路径固定 human |
| `terminal` | object | 是 | — | `{frameId, state:'cancelled', cause:'human_terminated', confirmedAt:ISO8601}` | 子会话终态投影；对象本身即终态，**不得出现 `terminal.terminal`** | H1=A；`index.html:2613`、`:2643` | **是** — 子会话终态跨进程；R0-3 最终裁决 | `stopGovernanceChild` 的新写入从 `failed(human_aborted)` 改为 `cancelled` + `cause=human_terminated` |
| `terminal.frameId` | string | 是 | — | 非空；必须 = `frame.frameId` | 同帧证据（Y-3） | H2=E；R0-3 §0.4 Y-3；样张 `:2613`/`:2643` | **是** — 同帧证据跨进程；R0-3 最终裁决 | 新增；fixture 中 `terminal.frameId` 必须与 frame 同值 |
| `parentProjection` | object | 是 | — | `{frameId, transactionId, kind:'subagent_terminal', delivery:'tool_result', userMessagesAdded:0, parentInterrupted:false, promptCalls:0, parent_user_msg_diff:0, parentTurnState:'continued'}` | 父级可见的**同一帧** terminal 投影；非 user message | H2=E；样张 `:2694-2722`、`:2700` | **是** — 父级可见信号跨层；R0-3 最终裁决 | 新增；父级只消费该投影；删除 `/prompt` fallback |
| `parentProjection.frameId` | string | 是 | — | 必须 = `frame.frameId` | 同帧证据（Y-2） | H2=E；R0-3 §0.4 Y-2 | **是** — 同帧证据跨进程；R0-3 最终裁决 | 新增；fixture 必须与 frame 同值 |
| `parentProjection.transactionId` | string | 是 | — | 必须 = `frame.transactionId` | 同帧事务证据（Y-2） | H2=E；R0-3 §0.4 Y-2 | **是** — 同帧证据跨进程；R0-3 最终裁决 | 新增；fixture 必须与 frame 同值 |
| `parentProjection.parent_user_msg_diff` | const | 是 | `0` | 必须 0 | 父会话 user message id 集合差（**唯一规范名**，Y-6） | H2=E；旧 F4 反证 | **是** — 父级零增量证据；R0-3 最终裁决 | 新增；旧 F4 命中只能作违规证据 |
| `note` | string | 否 | `null` | 长度 ≤120（自定义理由上限） | 人类说明（与终态同帧） | H2=E；样张 `:724-727` | **是** — 同帧人类说明；R0-3 最终裁决 | 新增；不得另发父消息 |
| `tags` | string[] | 否 | [] | 字符串数组 | 结构化标签（与终态同帧） | H2=E | **是** — 同帧标签；R0-3 最终裁决 | 新增；不得另发父消息 |
| `reason` | string \| null | 否 | `null` | 非空文本或 null | 自由理由（与 note 的关系：reason 为受控枚举的文本投影，note 为人类原话） | H2=E；H1=A | 是 — 回执/帧字段；R0-3 最终裁决 | 新增；无理由时 null |
| `reason_code` | string \| null | 否 | `null` | `direction_drift` / `insufficient_evidence` / `human_withdrawal` / `human_note` / null | 预设理由码；无理由必须 null | 样张 `:818-819`、`:2619-2627` | 是 — 回执字段；R0-3 最终裁决 | 新增；无理由 null |
| `reason_text` | string \| null | 否 | `null` | 非空文本或 null | 理由文本；无理由必须 null | 样张 `:2679`、`:2684` | 是 — 回执字段；R0-3 最终裁决 | 新增；无理由 null |
| `receipt` | object | 是 | — | 见 CORE-C3（完整回执，不得 stub） | 同一帧产生的终止回执（Y-5：必须含 CORE-C3 全字段，含 `idempotency_key`） | H2=E；CORE-C3 | **是** — 跨层回执；R0-3 最终裁决 | 新增；由同一事务生成 |
| `atomic` | boolean | 是 | `true` | 必须 true | 原子帧标志 | H2=E | 是 — 契约不变量；R0-3 最终裁决 | 新增；任何 false/分帧拒绝 |
| `createdAt` | ISO8601 | 是 | — | 非空 | 帧创建时间 | H2=E | 是 — 审计字段；R0-3 最终裁决 | 新增 |
| `sendParentMessage` | — | **禁止** | — | — | 不得作为独立动作/通道/方法 | H2=E；本契约 R-01 | 否 — 明令禁止；R0-3 最终裁决 | 删除 public schema 定义、preload 方法、hook 方法、UI 输入 |
| `delivery='steer'` | — | **禁止** | — | — | 终止信号不得以 steer 投递 | H2=E；本契约 R-04 | 否 — 明令禁止；R0-3 最终裁决 | 删除任何 steer 分支 |
| `parentUserMessage` | — | **禁止** | — | — | 不得新增父会话 user message | H2=E；本契约 R-03 | 否 — 明令禁止；R0-3 最终裁决 | 删除任何父 `/prompt` 注入；父级只读 terminal 投影 |

> **Y-1 理由字段唯一规范**：统一使用 `reason_code` / `reason_text` / `reason`（snake 原字）。fixtures 禁止出现 `reasonCode` / `reasonText`；出现即视为双源漂移。
>
> **Y-6 字段命名唯一规范**：`parent_user_msg_diff`（snake）是唯一规范名。`parentUserMsgDiff`（camel）仅允许作为**显式兼容别名**，映射方向固定为 `parentUserMsgDiff → parent_user_msg_diff`；fixtures 只使用规范名，不得双写或双源漂移。

#### 2.2.2 原子帧不变量

| # | 不变量 | 机判锚点 |
|---|---|---|
| A1 | 子会话 `cancelled` 与父级 terminal 投影是**同一帧的两个投影**（`frameId`/`transactionId` 相同） | `F-CORE-C2-ATOMIC-SAME-FRAME-01` |
| A2 | `note/tags/无理由` 必须与终态同帧；不得“先记录后投递” | `F-CORE-C2-NOTE-TAGS-SAME-FRAME-01` |
| A3 | 父会话 `user_messages_added=0`、`parent_user_msg_diff=0`、`parent_interrupted=false`、`promptCalls=0` | `F-CORE-C2-ZERO-PARENT-MSG-01` |
| A4 | 无理由时 `reason_code=null` 且 `reason_text=null` | `F-CORE-C2-NO-REASON-NULL-01` |
| A5 | `scope=node` 只影响目标；`scope=subtree` 影响后代且保留已完成 | `F-CORE-C2-SCOPE-NODE-01` / `F-CORE-C2-SCOPE-SUBTREE-01` |
| A6 | 同一 `idempotencyKey` 重放返回同一回执，不产生新帧/新副作用 | `F-CORE-C2-IDEMPOTENT-01` |
| A7 | 人类终止新写入必须是 `state=cancelled` + `cause=human_terminated`；`failed(human_aborted)` 仅历史兼容 | `F-CORE-C2-HUMAN-ABORTED-NEG-01` |
| A8 | 禁止 `sendParentMessage` / 父 `/prompt` / `delivery=steer` / 分帧/延迟投递 | `F-CORE-C2-SENDPARENT-NEG-01` / `F-CORE-C2-PARENT-PROMPT-NEG-01` / `F-CORE-C2-STEER-NEG-01` / `F-CORE-C2-SPLIT-FRAME-NEG-01` |

### 2.3 CORE-C3 · 终止回执

#### 2.3.1 回执字段

| 字段 | 类型 | 必填 | 默认 | 取值范围 | 语义 | 真相源 | 是否 public | 迁移路径（生产 → 目标） |
|---|---|---|---|---|---|---|---|---|
| `receiptId` | string | 是 | — | 非空 | 回执唯一 id | 样张 `:2633-2643`；w1b §3.2 R2-2 | **是** — 跨层回执；R0-3 最终裁决 | 新增；替换 `ClusterTerminateResult` 的 `{ok,state,reason,scope}` 单薄结果 |
| `frameId` | string | 是 | — | 非空 | 所属原子帧 | H2=E | 是 — 同帧证据；R0-3 最终裁决 | 新增；必须等于帧 `frameId` |
| `actor` | enum | 是 | — | `human` / `subagent` / `system` / `guard` | 发起者 | H1=A；样张 `:2643` | 是 — 回执；R0-3 最终裁决 | 新增；人类固定 `human` |
| `cause` | enum | 是 | — | `human_terminated` / `completed` / `failed` / `timeout` / `arbitrated` | 终止原因 | H1=A；样张 `:2643` | 是 — 回执；R0-3 最终裁决 | 人类固定 `human_terminated` |
| `confirmedAt` | ISO8601 | 是 | — | 非空、非未来漂移 | 终态确证时间 | 样张 `:2629`、`:2643`；R2-2 | 是 — 回执；R0-3 最终裁决 | 新增；不得 null |
| `evidence` | array | 是 | — | 长度 ≥2；元素 `{kind,id,source,at}` | 独立证据（动作回执 + idle 确证等） | 样张 `:2644-2647`；w1b §3.2 R2-2 | 是 — 回执；R0-3 最终裁决 | 新增；至少 2 条，禁止自证单一来源 |
| `scope` | enum | 是 | `subtree` | `node` / `subtree` | 终止域回显 | 样张 `:2648` | 是 — 回执；R0-3 最终裁决 | 新增 |
| `affected` | string[] | 是 | [] | 已登记 id | 实际受影响节点 | 样张 `:2617`、`:2648` | 是 — 回执；R0-3 最终裁决 | 新增 |
| `note` | string | 否 | `null` | 文本或 null | 人类说明（同帧） | H2=E | 是 — 回执；R0-3 最终裁决 | 新增；不得另行投递 |
| `tags` | string[] | 否 | [] | 字符串数组 | 结构化标签（同帧） | H2=E | 是 — 回执；R0-3 最终裁决 | 新增 |
| `reason` | string \| null | 否 | `null` | 文本或 null | 理由自由文本 | H1=A/H2=E | 是 — 回执；R0-3 最终裁决 | 新增 |
| `reason_code` | string \| null | 否 | `null` | 预设码或 null | 预设理由码；无理由必须 null | 样张 `:2679`、`:2684` | 是 — 回执；R0-3 最终裁决 | 新增 |
| `reason_text` | string \| null | 否 | `null` | 文本或 null | 理由文本；无理由必须 null | 样张 `:2679`、`:2684` | 是 — 回执；R0-3 最终裁决 | 新增 |
| `delivery` | const | 是 | `tool_result` | 必须 `tool_result` | 回执投递方式 | 样张 `:2697`；H2=E | 是 — 回执；R0-3 最终裁决 | 新增；禁止 steer/user message |
| `user_messages_added` | const | 是 | `0` | 必须 0 | 父会话新增 user message 数 | 样张 `:2695`、`:2719`；H2=E | 是 — 回执；R0-3 最终裁决 | 新增；与父 user diff 联合断言 |
| `parent_interrupted` | const | 是 | `false` | 必须 false | 父回合是否被打断 | 样张 `:2696`、`:2720` | 是 — 回执；R0-3 最终裁决 | 新增 |
| `promptCalls` | const | 是 | `0` | 必须 0 | 终止链调用 `/prompt` 次数 | 样张 `:2721`；H2=E | 是 — 回执；R0-3 最终裁决 | 新增；父投影禁止 `/prompt` |
| `parent_user_msg_diff` | const | 是 | `0` | 必须 0 | 父会话 user message id 集合差 | 样张 `:2722`；旧 F4 反证 | 是 — 回执；R0-3 最终裁决 | 新增；旧 F4 命中只能作违规证据 |
| `parent_turn_state` | const | 是 | `continued` | 必须 `continued` | 父回合状态（不得中断） | 样张 `:2638`、`:2700` | 是 — 回执；R0-3 最终裁决 | 新增 |
| `terminal_irreversible` | boolean | 是 | `true` | 必须 true | 终态不可逆 | f27 spec I5；state schema :199-218 | 是 — 回执；R0-3 最终裁决 | 新增；cancelled 后禁止再变更 |
| `idempotency_key` | string | 是 | — | 与帧同值 | 幂等键 | H2=E | 是 — 回执；R0-3 最终裁决 | 新增；重复不产生新回执 |

#### 2.3.2 回执不变量

| # | 不变量 | 机判锚点 |
|---|---|---|
| R1 | 全字段齐备；缺失任一必填字段拒绝 | `F-CORE-C3-FULL-RECEIPT-01` / `F-CORE-C3-MISSING-FIELD-NEG-01` |
| R2 | `actor+cause` 必须匹配（人类终止 = `human` + `human_terminated`） | `F-CORE-C3-ACTOR-CAUSE-01` / `F-CORE-C3-ACTOR-MISMATCH-NEG-01` |
| R3 | `confirmedAt` 非空且可复算 | `F-CORE-C3-CONFIRMED-AT-01` |
| R4 | `evidence` ≥2 且至少两类来源 | `F-CORE-C3-EVIDENCE-2-01` / `F-CORE-C3-EVIDENCE-1-NEG-01` |
| R5 | 零父 user message / 零 prompt / 父不中断 | `F-CORE-C3-ZERO-SIDE-EFFECTS-01` |
| R6 | 终态不可逆 | `F-CORE-C3-IMMUTABLE-01` |
| R7 | 幂等：同 key 重放返回同一 `receiptId` | `F-CORE-C3-IDEMPOTENT-01` |

## 3. V10.3 九能力覆盖矩阵（C1~C9）

> 本表 C1~C9 为 **V10.3 能力矩阵编号**，与核心 CORE-C1/C2/C3 不是同一套编号。每项至少 1 条 fixture、至少 1 条 DOM 锚点。

| 能力 | 目标行为（V10.3） | 机判 fixture id | DOM 锚点 id | 当前生产现状 | 缺口 |
|---|---|---|---|---|---|
| **C1 状态真相** | 出生不完成；`completed` 必须先有 running/busy 证据；`undefined/running/词表外` → `unknown`；终态可证 | `F-C1-BIRTH-NO-COMPLETE-01`、`F-C1-BIRTH-COMPLETE-NEG-01`、`F-C1-FINISH-EVIDENCE-01`、`F-C1-UNKNOWN-NOT-SUCCESS-NEG-01` | `DOM-STATE`、`DOM-STATUS-COUNT` | **部分**：9 态状态机与桥 busy guard 已有；R1 出生 latch/finish 证据门未集成 | 出生窗口可能先 completed；缺省 finish 可能被读成 succeeded；unknown 可能被当成功 |
| **C2 立方体状态语法** | 9 态/6 桶由材质/几何/光照/接地影/动效表达；无图例/托盘/状态镜/glyph；节点内 `<rect>=0`；`betaFor=1`；failed≠cancelled | `F-C2-NO-LEGEND-GLYPH-01`、`F-C2-LEGEND-NEG-01`、`F-C2-FAILED-NEQ-CANCELLED-01`、`F-C2-RECT-ZERO-01`、`F-C2-BETA-1-01`、`F-C2-BUCKET-CONSERVATION-01` | `DOM-CUBE-GRAMMAR`、`DOM-STATUS-ICON-ZERO`、`DOM-NODE-RECT-ZERO`、`DOM-EDGE-DASHED`、`DOM-BODY-RATIO` | **legacy 冲突 + 部分**：生产 Cube 为 3 polygon 且无 rect；但有 `LegendCube`/角色 Icon/StateDot；无 material 语法、无 9 态材质差异 | 图例/glyph/图标必须删除；failed/cancelled 必须物理区分；`data-state-grammar` 缺失 |
| **C3 回合拓扑** | 当前回合/归档/回放/M0/M1/M2；按 `originInputId` 分组；历史只读；缩略图无节点/标签 | `F-C3-ARCHIVE-ORIGIN-01`、`F-C3-M0M1M2-THUMB-01`、`F-C3-ARCHIVE-LIVE-MUTATE-NEG-01` | `DOM-THUMB-NO-NODE`、`DOM-THUMB-NO-LABEL`、`DOM-SCENE-READONLY` | **缺失**：生产无 originInputId、无归档 VM、无 M0/M1/M2（仅样张 mock） | 新建 turn/archive VM；禁止 `turnKey` 存储；历史不得被 live 事件改写 |
| **C4 治理聚合** | 三族 Geass/Homura/GN-004；深度 rel/abs；主树零治理节点；unknown 不归 Homura | `F-C4-GOV-FAMILIES-01`、`F-C4-UNKNOWN-NOT-HOMURA-01`、`F-C4-GOV-IN-MAIN-NEG-01` | `DOM-GOV-NODE-ZERO` | **缺失**：生产无治理聚合 VM / governance dock；仅 f34 arbitration overlay | 建 governanceGroup VM；主树 `[data-gov-node]=0`；unknown 单列 |
| **C5 终止语义** | 3 预设 + 自定义 + 无理由；structured receipt；父线程零 user message | `F-C5-PRESETS-01`、`F-CORE-C2-ATOMIC-SAME-FRAME-01`、`F-CORE-C3-FULL-RECEIPT-01` | `DOM-RECEIPT`、`DOM-RECEIPT-BADGES` | **legacy 冲突**：终止链写 `failed(human_aborted)`；`sendParentMessage` 仍在 UI/hook/schema；无预设/无理由/回执 | 按 H1/H2 重建；删除父留言；新增回执 |
| **C6 节点卡与跳转** | 卡含名称/上级/分支/耗时/工具量/最后命令 + 原始任务/汇报两条收纳；跳转真实 `session_id` | `F-C6-CLICK-FOCUS-CARD-01`、`F-C6-CARD-FIELDS-01`、`F-C6-JUMP-REAL-SESSION-01`、`F-C6-MAPPED-SESSION-NEG-01` | `DOM-PANEL-INPUT`、`DOM-PANEL-OUTPUT`、`DOM-NAV-PATH` | **部分 + legacy 冲突**：点击直接 `NAVIGATE_SUBAGENT`，无卡/无聚焦；真实 session id 存在于 VM.id | 点击 = 聚焦+开卡；跳转独立按钮；卡字段与两条收纳 |
| **C7 镜头与标签** | 点击 320ms 聚焦；全屏预算 22/24、13/18；跟手 ≤2px；hover +3；非全屏 ≤4 | `F-C7-LABEL-BUDGET-1600-01`、`F-C7-LABEL-BUDGET-1100-01`、`F-C7-FOLLOW-2PX-01`、`F-C7-PERSISTENT-LABELS-NEG-01`、`F-C7-190MS-BLANK-NEG-01` | `DOM-FOLLOW-DX`、`DOM-FOLLOW-DY`、`DOM-LABEL-BUDGET`、`DOM-LABEL-COUNT` | **部分/缺失**：iso 布局存在；标签每节点常驻；无 follow dx/dy；无全屏预算 | 标签求解预算/迟滞；跟手同 tick；去掉 190ms 空窗 |
| **C8 动效/背景/LOD** | running 呼吸+弧+粒子；settling 一次性；idle 静止；reduced-motion 全停；背景 20 微立方 | `F-C8-RUNNING-MOTION-01`、`F-C8-IDLE-STATIC-01`、`F-C8-REDUCED-MOTION-01`、`F-C8-LEAK-NEG-01` | `DOM-HIGHLIGHT-SWEEP`、`DOM-ORBIT-ARC`、`DOM-FRESH` | **缺失**：生产 Cube 无动画/无弧/无粒子/无背景 | 新建动效层；idle/reduced 强制静止 |
| **C9 信息层** | 上下栏真实信息；6 桶纯文字计数；筛选；全屏；380 自适应 | `F-C9-COUNT-CONSERVATION-01`、`F-C9-FILTER-01`、`F-C9-380-NO-OVERFLOW-01`、`F-C9-FULLSCREEN-01` | `DOM-STATUS-COUNT`、`DOM-FS` | **部分 + legacy 冲突**：生产仅 4 个统计项（running/completed/terminated/total）+ legend；无 6 桶文本按钮/筛选/全屏 | 改为 6 桶纯文字计数；删 legend；补全屏/380 |

## 4. H1~H4 裁决映射

| 裁决 | 字段 | 拒绝条件 | 真相源 | 是否 public | 迁移路径（生产 → 目标） |
|---|---|---|---|---|---|
| **H1=A**：人类终止 `cancelled` + `cause=human_terminated`；`failed(human_aborted)` 仅历史兼容 | `terminal.state='cancelled'`、`terminal.cause='human_terminated'`、`receipt.cause`、`failureKind`（仅历史） | 新写入以 `failed` + `human_aborted` 作为唯一/主口径（R-06）；`actor=subagent` 冒充人类（R-08） | 20261023 文档 §五；w1b §7.3；样张 `index.html:2613`、`:2643`；f27 spec I5 | **是** — `public/schema/subagent/subagent_state.schema.json` 已存在且为 eureka 独有运行期状态；R0-3 最终裁决 | `stopGovernanceChild` 终态帧改 `cancelled` + cause；`reconcileTerminalFromAction` 不再用 `human_aborted` 表示人类终止；state schema 走 s0601 MINOR 增 `cause` 语义 |
| **H2=E**：人类终止 = 一个原子事务；子终态 + 父级 terminal 投影同帧；`note/tags/无理由` 同帧 | `frameId`、`transactionId`、`terminal`、`parentProjection`、`note`、`tags`、`reason_code`、`reason_text`、`receipt` | `sendParentMessage` 独立动作（R-01）；父 `/prompt`（R-02）；父 user message 增量 >0（R-03）；`delivery=steer`（R-04）；分帧/延迟投递（R-09）；note/tags 另帧（R-11） | 20261023 文档 §五；w1b §7.3；样张 `index.html:2694-2722`；f27 spec I6 | **是** — 原子帧跨 IPC、回执跨层；R0-3 最终裁决 | 用单一 `terminateNodeAtomically` 取代 `terminateClusterNode` + `sendClusterParentMessage`；删除 public parent-message schema/通道/preload/hook/UI；f34 guard 父 fallback 改 terminal 投影 |
| **H3=D**：不存 `turnKey`；根用户输入 `originInputId` 为因果原点；后代继承；缺失 `derived/unassigned`，不伪造 | `originInputId`、`originSource`、`newTurn` | `turnKey/turn_key/round_*` 存储（R-05）；伪造/改写继承原点（R-07）；缺失却不标 `unassigned`（R-07） | 20261023 文档 §五；w1b §7.3；f27 spec I10 | **是** — 因果原点跨主进程/渲染层，且需契约测试锁定；R0-3 最终裁决 | `ClusterTreeNodeVM` 增字段；`buildClusterTree` 增 origin 输入；Trigger 从根用户输入消息 id 注入；删除 `turnKey` 存储 |
| **H4=A**：只允许 root 自身 continuation 走 user message；synthetic + 继承原点、不新建回合；禁止子→父 user prompt | `syntheticContinuation`、`originInputId`（继承）、`newTurn=false`、`actorScope='root'` | 子→父 user prompt（R-01/R-02）；synthetic 新建 origin（R-10）；非 root 标 synthetic（R-10） | 20261023 文档 §五；w1b §7.3；f34 note §⑱；f34 spec V10.3 覆盖块 | **是** — root 续跑跨桥/核/渲染层且必须审计；R0-3 最终裁决 | 新增 root synthetic 标记；继承 originInputId；仅 root；不得计新回合 |

## 5. 拒绝条件清单（可机判）

> 任一命中即**拒绝**该写入/回执/UI 产物，并记录 `reject_code`。R-01~R-24 由 R0-2 转成 RED 用例。

| 编号 | 拒绝条件（机判） | 证据/来源 |
|---|---|---|
| **R-01** | 出现 `sendParentMessage` 方法/字段/通道（含 `cluster-send-parent-message` / `/parent-message` / `send_parent_message`）于终止新路径 | H2=E；production `useClusterTreeActions.ts:122-131`、`subagent_cluster_actions.schema.json:20,37,107-144`、`f34_eureka_guard.py:468-478` |
| **R-02** | 终止父级信号使用 `/api/session/<parent>/prompt`（非 root 自身 continuation） | H2=E；`EurekaAgentService.ts:5026-5077`、`f34_eureka_guard.py:231-235,787-796` |
| **R-03** | 父会话 user message 增量 >0（`user_messages_added != 0` 或 `parent_user_msg_diff != 0`）；旧 F4「父 user 消息命中」= 违规证据 | H2=E；样张 `:2719-2722`；f34 checklist §五 F4 行 |
| **R-04** | `delivery != 'tool_result'`（含 `steer`/user message/chat bubble） | H2=E；样张 `:2697` |
| **R-05** | 持久化/存储 `turnKey` / `turn_key` / `round_<...>` 作为回合键 | H3=D；w1b §7.3；样张 `:1566` 仅为样张痕迹 |
| **R-06** | 人类终止新写入以 `failed` + `human_aborted` 为唯一/主口径（非历史兼容读取） | H1=A；production `EurekaAgentService.ts:4900-4911,5273-5281`；state schema `:200-218` |
| **R-07** | 伪造 `originInputId`、子节点改写继承原点、缺失却不标 `unassigned`、`derived` 无证据 | H3=D；`F-CORE-C1-*` |
| **R-08** | 回执缺必填字段（actor/cause/confirmedAt/evidence/scope/affected/delivery/user_messages_added/parent_interrupted/promptCalls）；`evidence.length < 2`；`confirmedAt=null`；人类终止 `actor != human` 或 `cause != human_terminated` | CORE-C3；样张 `:2641-2650` |
| **R-09** | 原子帧被拆成多个 `frameId`/`transactionId`；先记录后投递/稍后投递；子终态与父投影不同帧 | H2=E；本文件 A1/A2 |
| **R-10** | root synthetic continuation 新建 `originInputId` 或 `newTurn=true`；非 root 节点标 `syntheticContinuation=true` | H4=A |
| **R-11** | `note`/`tags` 在另一帧/另一投递通道中到达，或需要父 user message 承载 | H2=E |
| **R-12** | 终态不可逆被破坏（`cancelled` 后改回 running/succeeded），或回执不可幂等（同 key 产生新 `receiptId`/新副作用） | CORE-C3 R6/R7；state schema :199-218 |
| **R-13** | `scope` 非 `node`/`subtree`，或 `affected` 与实际子树不一致 | CORE-C2 A5 |
| **R-14** | 无理由却 `reason_code != null` 或 `reason_text != null` | CORE-C2 A4；样张 `:2679,2684` |
| **R-15** | 治理节点进入主树（`[data-gov-node] > 0`）；`unknown` 归入 Homura；治理计数不守恒 | C4；样张 `:6,137`、`NOTES.md:137` |
| **R-16** | 立方体状态语法：`[data-status-icon] > 0`；图例/托盘/状态镜/glyph 仍存在；节点内 `<rect> > 0`；`data-body-ratio != 1`；failed 与 cancelled 同形 | C2；`NOTES.md:21-24,34-54`；production `ClusterTreeIso.tsx:259,264,354-360` |
| **R-17** | 标签：全屏超过预算（>24/18）；非全屏常驻 >4；跟手误差 >2px；出现 190ms 淡出/空窗；标签/标签、标签/节点、出界任一 >0 | C7；`NOTES.md:58-81,163` |
| **R-18** | 出生即 `completed`；`completed` 前无 running/busy 证据；`unknown` 被读成 succeeded；词表外状态被默认成功 | C1；w1b §2.1 C1 |
| **R-19** | 归档/回放被 live 事件改写；跨原点节点交集 ≠0；缩略图 `[data-thumb] [data-node] > 0` 或 `[data-label] > 0`；历史可交互 | C3；样张 `:136`、`NOTES.md:136` |
| **R-20** | 点击 = 直接跳转（无聚焦+开卡）；跳转使用映射会话/伪造 session；`navChain` 非根→目标 | C6；`NOTES.md:151-154`；production `ClusterTreePanel.tsx:55-80` |
| **R-21** | idle/archive/replay/reduced-motion 仍有循环动画/背景/粒子；SMIL 未停；粒子泄漏 | C8；`NOTES.md:54,95-96` |
| **R-22** | 信息层 6 桶计数不守恒；无纯文字计数/筛选；380 溢出；全屏退出后常驻标签未归 0 | C9；`NOTES.md:21,78,138,163,180` |
| **R-23** | 任何“先记录后投递 / 稍后投递 / 隐藏 prompt”的终止变体（隐藏 ≠ 不注入） | H2=E；w1b §6.1 反例 2 |
| **R-24** | 把样张 mock 字段（`round`/`turnKey`/`data-scene`）当生产字段；把旧 baseline/geometry 当口径 | §1.2/§1.3；ERRATA §2-§3 |

## 6. fixtures / DOM 锚点索引与覆盖自检

### 6.1 文件与结构

- `fixtures.json`：顶层 `version` / `generated_at` / `source_priority` / `fixtures`。每条含 `id` / `capability` / `contract` / `kind` / `input` / `expected` / `source` / `dom_anchor` / `current_code_red` / `notes`。
- `dom_anchors.json`：顶层 `version` / `anchors`。每条含 `id` / `capability` / `selector` / `expected` / `source` / `current_production_selector` / `current_status` / `gap`。

### 6.2 覆盖计数（见自检日志）

| 维度 | 要求 | 实测 |
|---|---|---|
| 九能力 C1~C9 | 每项 ≥1 | 9/9 覆盖（详见 §6.3） |
| 核心 CORE-C1 | ≥5 | 9 |
| 核心 CORE-C2 | ≥5 | 16 |
| 核心 CORE-C3 | ≥5 | 11 |
| fixture 总数 | — | 71 |
| 负向 fixture | 每条声明“出现什么即拒绝” | 28 条，全部含 `reject_if` + `reject_code`；覆盖 R-01~R-24 全部 24 个拒绝码 |
| DOM 锚点 | 覆盖 §6.4 所列 V10.3 结构 + 生产 `data-cluster-*` | 51（V10.3 26 + 生产 25） |

### 6.3 九能力 fixture 索引

| 能力 | fixture ids |
|---|---|
| C1 | `F-C1-BIRTH-NO-COMPLETE-01`、`F-C1-BIRTH-COMPLETE-NEG-01`、`F-C1-FINISH-EVIDENCE-01`、`F-C1-UNKNOWN-NOT-SUCCESS-NEG-01` |
| C2 | `F-C2-NO-LEGEND-GLYPH-01`、`F-C2-LEGEND-NEG-01`、`F-C2-FAILED-NEQ-CANCELLED-01`、`F-C2-RECT-ZERO-01`、`F-C2-BETA-1-01`、`F-C2-BUCKET-CONSERVATION-01` |
| C3 | `F-C3-ARCHIVE-ORIGIN-01`、`F-C3-M0M1M2-THUMB-01`、`F-C3-ARCHIVE-LIVE-MUTATE-NEG-01` |
| C4 | `F-C4-GOV-FAMILIES-01`、`F-C4-UNKNOWN-NOT-HOMURA-01`、`F-C4-GOV-IN-MAIN-NEG-01` |
| C5 | `F-C5-PRESETS-01` |
| C6 | `F-C6-CLICK-FOCUS-CARD-01`、`F-C6-CARD-FIELDS-01`、`F-C6-JUMP-REAL-SESSION-01`、`F-C6-MAPPED-SESSION-NEG-01` |
| C7 | `F-C7-LABEL-BUDGET-1600-01`、`F-C7-LABEL-BUDGET-1100-01`、`F-C7-FOLLOW-2PX-01`、`F-C7-PERSISTENT-LABELS-NEG-01`、`F-C7-190MS-BLANK-NEG-01` |
| C8 | `F-C8-RUNNING-MOTION-01`、`F-C8-IDLE-STATIC-01`、`F-C8-REDUCED-MOTION-01`、`F-C8-LEAK-NEG-01` |
| C9 | `F-C9-COUNT-CONSERVATION-01`、`F-C9-FILTER-01`、`F-C9-380-NO-OVERFLOW-01`、`F-C9-FULLSCREEN-01`、`F-C9-COUNT-NONCONSERVATION-NEG-01` |

### 6.4 DOM 锚点索引

- V10.3：`DOM-CUBE-GRAMMAR`、`DOM-STATUS-ICON-ZERO`、`DOM-NODE-RECT-ZERO`、`DOM-EDGE-DASHED`、`DOM-FRESH`、`DOM-HIGHLIGHT-SWEEP`、`DOM-ORBIT-ARC`、`DOM-STATE`、`DOM-STATUS-COUNT`、`DOM-PANEL-INPUT`、`DOM-PANEL-OUTPUT`、`DOM-OUTPUT-KIND`、`DOM-THUMB-NO-NODE`、`DOM-THUMB-NO-LABEL`、`DOM-GOV-NODE-ZERO`、`DOM-FS`、`DOM-FOLLOW-DX`、`DOM-FOLLOW-DY`、`DOM-BODY-RATIO`、`DOM-LABEL-BUDGET`、`DOM-LABEL-COUNT`、`DOM-RECEIPT`、`DOM-RECEIPT-BADGES`、`DOM-NAV-PATH`、`DOM-SCENE-READONLY`、`DOM-TURNKEY-LEGACY-ABSENT`。
- 生产现有：`P-DOM-TRIGGER`、`P-DOM-TREE-OPEN`、`P-DOM-BREATHING`、`P-DOM-PANEL`、`P-DOM-NODE`、`P-DOM-DEPTH`、`P-DOM-ROW`、`P-DOM-ROLE`、`P-DOM-STATE`、`P-DOM-BUCKET`、`P-DOM-STATS`、`P-DOM-LEGEND`、`P-DOM-WINDOW-COUNT`、`P-DOM-WINDOW-TOTAL`、`P-DOM-WINDOW-LIMIT`、`P-DOM-OMITTED`、`P-DOM-LABEL`、`P-DOM-RAIL`、`P-DOM-CONFIRM`、`P-DOM-MESSAGE-INPUT`、`P-DOM-ACTION-TERMINATE`、`P-DOM-ACTION-CONFIRM`、`P-DOM-ARBITRATION`、`P-DOM-RENDER-NODE`、`P-DOM-ISO`。

### 6.5 自检入口

```powershell
python -c "import json,pathlib; p=pathlib.Path(r'D:\eureka_agent\test_reports\f27\v10_3_contract'); f=json.loads((p/'fixtures.json').read_text(encoding='utf-8')); d=json.loads((p/'dom_anchors.json').read_text(encoding='utf-8')); print('fixtures',len(f['fixtures']),'anchors',len(d['anchors']))"
```

> 实测结果与逐项计数见同目录 `self_check.log`；JSON 解析失败、必需键缺失、核心计数不足、九能力缺项任一项即自检失败。

## 7. 当前生产缺口清单（只读核对）

> 本表只登记现状，不代表 R1/R2/R3/R4 的实现方案；所有修复按 W1-β 波次执行。旧 F4「父 user 消息命中」**只能作违规证据**，不得作通过证据。

| # | 文件:行 | 现状 | 违反契约 | 处置归属 |
|---|---|---|---|---|
| G-01 | `cherry-studio-v1.9/src/renderer/src/services/subagent/clusterTree.ts:63-75` | `ClusterTreeNodeVM` 九字段，无 `originInputId` / `originSource` / `syntheticContinuation` | CORE-C1 | R3-1 |
| G-02 | `clusterTree.ts:78-83` | `ClusterTreeVM` 四字段，无回合/原点投影 | CORE-C1 | R3-1 |
| G-03 | `clusterTree.ts:219-246` | 构建只读 state/arbitration，无 origin 输入 | CORE-C1 | R3-1 |
| G-04 | `useClusterTreeActions.ts:66-71`、`:122-131` | 导出并实现 `sendParentMessage` | CORE-C2 A8 / R-01 | R2-1 |
| G-05 | `useClusterTreeActions.ts:110-115` | `reconcileTerminalFromAction(..., 'human_aborted', ...)` | H1=A / R-06 | R2-1 |
| G-06 | `ClusterTreeIso.tsx:173-188` | 先 `terminateNode`，后独立 `sendParentMessage`（拆帧） | H2=E / R-09 | R2-1 |
| G-07 | `ClusterTreeIso.tsx:311-320` | UI 提供 `data-cluster-message-input`“向上级留言” | H2=E / R-01 | R2-3 |
| G-08 | `ClusterTreeIso.tsx:259`、`:264`、`:354-360` | 角色 Icon、StateDot、`LegendCube` 图例 | 九-C2 / R-16 | R4-1/R4-6 |
| G-09 | `ClusterTreeIso.tsx:67-89` | Cube 仅 3 polygon；无 material 9 态语法、无 failed/cancelled 物理区分、无动效 | 九-C2/九-C8 | R4-1 |
| G-10 | `ClusterTreePanel.tsx:55-80`；`ClusterTreeIso.tsx:235,256,379-385` | 点击节点直接 `onNavigate`，无聚焦 320ms + 开卡；无独立“跳转会话”按钮 | 九-C6 / R-20 | R4-4 |
| G-11 | `ClusterTreeTrigger.tsx:219-236` | VM 只装 id/parent/displayName/ref/name/identity/state；无 origin/governance | CORE-C1 / 九-C3/C4 | R3-1/R3-2 |
| G-12 | `ClusterTreeTrigger.tsx:246-265` | 跳转直接发 `NAVIGATE_SUBAGENT`；真实 session id 有，但缺卡/聚焦分离 | 九-C6 | R4-4 |
| G-13 | `ClusterTreeIso.tsx:220-232`、`:253`、`:279-284`、`:293`、`:299-324`、`:330-335`、`:347-360`、`:458-470` | 生产锚点为 `data-cluster-*`；无 `data-state-grammar` / `data-follow-dx/dy` / `data-body-ratio` / `data-fs` / `data-thumb` / `data-gov-node` | 九-C2/C3/C4/C7/C8/C9 | R4-1~R4-7 |
| G-14 | `ClusterTreeViewport.tsx:186-196`、`:224-227` | 生产窗口锚点 `data-cluster-window-count/omitted`；无 V10.3 `[data-thumb]` 只读缩略图 | 九-C3/C9 | R4-5 |
| G-15 | `public/schema/subagent/subagent_cluster_actions.schema.json:20`、`:37`、`:107-144` | 契约仍含 `cluster-send-parent-message` / `ClusterParentMessageRequest/Result`，并规定走 `/prompt` | H2=E / R-01/R-02 | R0-3（s0601 删除/废弃）→ R2-1 |
| G-16 | 同 schema `:67-105` | `ClusterTerminateRequest` 仅 `{sessionId,scope,actorSessionId}`；`ClusterTerminateResult` 仅 `{ok,state,reason,scope}`；无 note/tags/reason/receipt/atomic frame | CORE-C2/CORE-C3 | R0-3 → R2-2 |
| G-17 | `EurekaAgentService.ts:5026-5077` | `sendClusterParentMessage` 直接向父会话 `POST /api/session/:sid/prompt` | H2=E / R-02 | R2-1 |
| G-18 | `EurekaAgentService.ts:4900-4911`、`:5273-5281` | 停止链终态帧发 `failed` + `human_aborted` | H1=A / R-06 | R2-1 |
| G-19 | `public/schema/subagent/subagent_state.schema.json:200-218`、`:265-283` | 仅定义 `failed(human_aborted)`；无 `cause=human_terminated` 新写入语义 | H1=A / R-06 | R0-3（s0601 MINOR）→ R2-1 |
| G-20 | `modules/模块0_核适配层/f34_eureka_guard.py:11-14`、`:468-478`、`:744-796` | `send_parent_message` + 父 `send_prompt` fallback + `parent_notification_fallback` 事件 | H2=E / R-01/R-02 | R2-4 |
| G-21 | `f34_eureka_guard.py:231-235` | `BridgePromptClient.send_prompt` 使用 `/api/session/<sid>/prompt`（父 fallback） | H2=E / R-02 | R2-4 |
| G-22 | `public/schema/subagent/subagent_signal.schema.json:33-57` | 信号类型仅 question_card/awaiting_human/notification/governance_status；无终止帧 terminal 投影类型（若 R0-3 判定需 public，走 s0601） | CORE-C2（父级投影） | R0-3 |
| G-23 | `useClusterTreeActions.ts:35-39`、`EurekaAgentService.ts:4942-4947` | 终止请求/结果无 note/tags/reason/回执 | CORE-C2/CORE-C3 | R2-1/R2-2 |
| G-24 | 生产无 `data-state-grammar` / `data-fs` / `data-thumb` / `data-gov-node`（全仓 grep 0 命中） | V10.3 结构锚点整体缺失；仅样张具备 | 九-C2/C3/C4/C7/C8/C9 | R4-1~R4-7 |
| G-25 | f34 `checklist.md:70`、`tasks.md:181`、`note.md:359-361` | 旧 F4「父 kernel user 消息命中」曾作通过 | **只能作违规证据**（R-03） | R2-4 + R5-1 |

## 8. 未闭合与判据边界

1. **未闭合**：本文件只完成契约/fixture/DOM 锚点冻结；R0-2 的 RED 基线、R0-3 的 public 裁决、GN-004 审查与人类门均未完成。
2. **不声称生产已满足**：所有 `current_code_red=true` 的 fixture 均表示当前生产/证据链**尚不能满足**该判据，不表示产品已修。
3. **不可判定项**：任何需要真实 dev/核/桥/浏览器才能观测的项（C7 跟手、C8 动效、C9 380、C1 真实状态、C6 真机跳转）在本叶**未实测**；由 R5 双通道按 §4.13 取证。本文件只冻结**机判口径**，不冒充实测绿。
4. **F4 旧判据**：任何「父会话 user 消息命中」只能作为违规证据；不得作为通过证据、不得写入人类门包。
5. **样张 mock 字段**：`round`/`turnKey`/`data-scene` 只作样张演示；生产不得移植为契约字段。
