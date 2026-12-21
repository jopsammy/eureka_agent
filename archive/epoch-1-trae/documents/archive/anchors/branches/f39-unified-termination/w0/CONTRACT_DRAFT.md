# f39 W0 · 契约草案总览（CONTRACT_DRAFT）

> **状态**：**W0 草案；未落 `public/`；未过 s0601 / V1 / Geass；未实现。**
> **边界**：本目录四个 `*.draft.schema.json` 是**条件式草案**，只用于 W0 验证与 V1 评审输入。**不得**被当作已冻结契约；**不得**直接覆盖 `public/schema/subagent/**`。
> **依据**：f39 `spec.md` §2.0/§2.0.1/§2.0.2/§2.0.3/§2.1/§5.3/§5.3.1/§5.7；`run 设计` §一/§二；`父会话 idle 调查` §6/§7；`分析` §11/§12。

---

## 一、版本建议（W0 推荐；V1 终裁）

| 契约 | 草案版本 | 推荐级别 | 条件式备选 | 说明 |
|---|---|---|---|---|
| `subagent_cluster_actions` | **2.0.0-draft** | **MAJOR 主推** | 1.3.0（MINOR，需 V1 明确） | `affected` 语义从“仅后代”改为“含 target（条件化）”；root 旧 const 推翻；human global stop 新记录；`TerminalRecord` 新增 run/turn 字段。若消费者无法同窗口适配，不得静默降级。 |
| `root_terminal_record` | **2.0.0-draft** | **MAJOR 主推** | 1.1.0（MINOR，需 V1 明确） | 旧 1.0.0 固定 `actor=guard`、`state=failed`、human FORBIDDEN；2.0.0 统一 guard\|human 两变体。 |
| `subagent_state` | **1.2.0-draft** | **MINOR（additive）** | 保持 1.1.0 + 外部投影 | run incarnation / nodeActivity 仅作**只读派生投影**；`states` 仍 9、转移表不变、`isRunning` 不变。 |
| `subagent_tree` | **1.0.0（不变）** | **不升版** | — | 结构零改动；节点 id 仍 = session；跨回合用 `usageInstances` reuse 实例，不引入 occurrence 节点。 |

> `2.0.0-draft` / `1.2.0-draft` 是**草案标记**，不是已发布的 semver；Geass 落位时按 V1 结论写正式版本号。

---

## 二、`subagent_cluster_actions` 草案要点

### 2.1 新增 definitions

| Definition | 值域 / 形状 | 用途 |
|---|---|---|
| `RunAffectState` | `cancelled \| failed` | `affectedRuns[].state`；run 投影值域，不是共享 `TerminalState` 的扩大。 |
| `RunAffectCause` | `human_terminated \| arbitrated \| hung \| timeout \| cascade` | `affectedRuns[].cause`；run 投影值域。共享 `TerminalCause` **不增 cascade/hung**。 |
| `AffectedRun` | `{sessionId, runId, turnId?, state, cause}` | run 级受影响条目；按 `(sessionId,runId)` 去重。`allOf` 钉死：cause=cascade ⇒ state=cancelled；cause=human_terminated ⇒ cancelled；cause∈{arbitrated,hung,timeout} ⇒ failed。 |
| `CascadeEntry` | `{sessionId, runId, turnId?, kernelSessionId?, state:'cancelled', cause:'cascade', confirmedAt?}` | 连带终止的后代 run；**只含有 cherry id 的后代**；kernel-only 无 cascade 条目。 |
| `TargetTurnSource` | `origin_input \| derived \| unassigned` | `targetTurnId` 来源标签；unassigned ⇒ targetTurnId=null。 |
| `KernelAbortResponse` | `{success, affectedSessionIds, accepted?, targetSessionId?, confirmedAt?}` | **W0-K1 冻结的核 abort 响应形状**；`K_target` 唯一地址。`affectedSessionIds` = 目标（若被取消）+ 实际取消的运行中后代；目标空闲时正确排除。terminate 仅可选探针。 |

### 2.2 `TerminalRecord` 字段关系

| 字段 | 角色 | requiredness | 关系 / 约束 |
|---|---|---|---|
| `targetSessionId` | 发起目标（cherry id） | required | 幂等/身份锚。 |
| `targetRunId` | 目标当前运行 run | **optional**（string\|null） | target 有运行 run ⇒ 必须存在且 ∈ `affectedRuns[]`；**target 有运行 run 但无 background job 也必须由 `SessionRunState.cancel` 的 `existing?.busy` 分支收录（P1-1）**；target 空闲 ⇒ 缺省/null，且**不**进入 `affectedRuns[]`。 |
| `targetTurnId` | 目标 run 的 turn | required，可 null | `origin_input` 优先；`derived` 次之；null = unassigned。 |
| `targetTurnSource` | turn 来源 | required | `origin_input \| derived \| unassigned`；unassigned ⇒ targetTurnId=null（schema `allOf`）。 |
| `affectedRuns[]` | **run 级权威** | required | `runningRuns(subtree)` 的实际取消集合（含 blocked）；target run（若有）首位 + 核返回顺序；按 `(sessionId,runId)` 去重；kernel-only 不进入。 |
| `affected[]` | session 投影 | required | `unique(affectedRuns[].sessionId)`；target 仅在自身有 run 时进入；全 kernel-only 时允许 `[]`。 |
| `kernelOnlySessionIds[]` | 核 id 面审计 | required（minItems 0） | 只放无 cherry 映射/不可解析 + tree-leg kernel-only；**与 affected 不同 id 空间**。 |
| `cascade[]` | 后代连带终止 | optional，条件必填 | 当 `affectedRuns` 含后代 run 时必须存在，并按 `(sessionId,runId)` 覆盖 `affectedRuns \ {targetRun}`（target 空闲 = 全部）；每条固定 `cancelled/cascade`。 |
| 顶层 `actor/state/cause` | **终止事务归因** | required | human ⇒ `cancelled/human_terminated`；guard ⇒ `failed/arbitrated`（非 root，允许 timeout）；target run 的归因在 `affectedRuns[]`（若存在）。 |
| `scope` | 终止域 | required | `node` 仅 legacy 兼容；产品恒 `subtree`。 |

### 2.3 `affectedRuns minItems` 与全 kernel-only 例外

- **非 root**：`affectedRuns` 至少 1 条 —— **当且仅当存在至少一个 cherry 可映射的受影响运行 run**。
- **全 kernel-only**：允许 `affectedRuns=[]` + `affected=[]`，但 `kernelOnlySessionIds` 必须非空。
- 草案用 `anyOf` 表达：`affectedRuns.minItems>=1` **或** `kernelOnlySessionIds.minItems>=1`。JSON Schema 不能表达“是否可映射”，故“全 kernel-only”是运行期语义；schema 的 `anyOf` 是必要非充分条件。
- **root**：`affectedRuns` 明确 `minItems:0`（根可空）。

### 2.3.1 运行期语义不变量（schema 不可表达；P2-3）

以下由 `test_reports/f39/w0/check_semantic_invariants.py` 机器校验（非 root）：
- `targetRunId` 若存在 ⇒ 必须 ∈ `affectedRuns[]`；
- target run 的 `cause` **不得为 `cascade`**；
- `affected` 集合 == `unique(affectedRuns[].sessionId)`；
- `cascade[]` 的 `(sessionId,runId)` 集合 == `affectedRuns[] \ {targetRun}`（target 空闲时 = 全部）；
- root：`affected` == `unique(affectedRuns[].sessionId) \ {targetSessionId}`，且 `targetRunId` 不得出现在 `affectedRuns[]`。

> 红先证：上述每条规则各有一个单规则禁用变异（见 `semantic_invariants.log`），证明判据非恒真。

### 2.3.2 `activityUnknown` / spawn 宽限 + `K=∅` 无 record 路径（P2-10）

- 触发：`subtreeActivity.active=true` **仅因** `activityUnknown` 或 spawn 宽限，且 abort 返回 `K_target=∅`，且无 `cherryLegConfirmed`/`treeLegConfirmed`。
- 结果：**不产 record、不发 frame、不伪造 `already_terminal`**；返回 `{ok:false, state:'unknown', reason:'activity_unknown_no_cancel'}`；登记 `R-ACTIVITY-UNKNOWN-NO-K`；UI 呈 `unknown`。
- 只有「真静默」（非 unknown、非宽限、merge cherry registry 后无 blocked/requested/settling）才 `already_terminal`（`record=null`、无 K/frame、`R-ALL-SILENT-NOOP`）。
- 该路径不得被写成“已终止”或“无操作成功”。

### 2.4 `scope=node` 产品退役 / 兼容

- 产品 UI/请求路径**不得**再发送 `scope=node`。
- 迁移窗口：`scope=node` ⇒ `coerce→subtree` + `scope_coerced` 审计；稳定后 `reject(FORBIDDEN)`。
- schema 保留 `node` enum 仅为了 legacy 载荷不炸；**不得**据此恢复 node 执行分支（T1 红线）。

### 2.5 root 统一记录 2.0.0 要点

- `actor ∈ {guard,human}`；`state ∈ {cancelled,failed}`；`cause ∈ {arbitrated,hung,timeout,human_terminated}`（**不含 cascade**）。
- `allOf`：
  - `actor=guard` ⇒ `state=failed` 且 `cause ∈ {arbitrated,hung,timeout}`；
  - `actor=human` ⇒ `state=cancelled` 且 `cause=human_terminated`；
  - `cause=human_terminated` ⇒ `actor=human`；`state=failed` ⇒ `actor=guard`。
- **root run 级例外**：`affectedRuns[]` **只收根后代的 run**，不含根 run；根 run 由顶层 `targetRunId` 承载（可在 `affectedRuns` 之外）。
- `affected = unique(affectedRuns.sessionId) \ {targetSessionId}`（运行期断言）；`kernelOnlySessionIds` 不含根自身核 id；`cascade` 不含根。
- `evidence` 仍 `minItems:2`；human root 变体**不得**降低证据门。

### 2.6 cause 口径矩阵（P2-2 统一）

| 面 | human 路径 | guard 路径 | 约束 |
|---|---|---|---|
| `TerminalRecord` 顶层 `cause` | `human_terminated` | `arbitrated \| timeout` | 共享 `TerminalCause` **无 `hung`/`cascade`**；cascade 不得作顶层 cause |
| `AffectedRun.cause`（target run） | `human_terminated` ⇒ `cancelled` | `arbitrated \| hung \| timeout` ⇒ `failed` | run 级值域 `RunAffectCause` 可有 `hung` |
| `AffectedRun.cause`（后代 run） | `cascade` ⇒ `cancelled` | `cascade` ⇒ `cancelled` | 不得用 `failed(human_aborted)` 代替 |
| `RootTerminalRecord.cause` | `human_terminated` | `arbitrated \| hung \| timeout` | 独立 `RootTerminalCause`；无 `cascade` |
| `CascadeEntry.cause` | `cascade` | `cascade` | 固定 `cancelled/cascade` |

> 一句话：**顶层事务 cause 用共享闭集（无 hung/cascade）；run 级 target cause 可有 hung；后代 cause 恒 cascade；root 独立闭集含 hung、不含 cascade。** 实现与测试不得在非 root 顶层写 `hung`/`cascade`。

---

## 三、`subagent_state` 1.2.0 草案要点

- **run 状态机不变**：`states` 9、`baseStates` 5、`terminalStates` 4、`transitions` 不变；**不新增 waiting_children 转移、不新增 terminal→running 边**。
- 新增可选只读投影：
  - `nodeActivity`：`running \| waiting_children \| completed \| terminal \| idle \| unknown`；**不是 `SubagentState`**；由 renderer `deriveNodeActivity(runState, subtreeActivity)` 计算。
  - `runIncarnation`：`{sessionId, runId, state, startedAt, endedAt?, terminal?}`；新 run = 新记录，旧记录不覆盖。
- **`isRunning` 仍只含 `{spawning,running,settling}`**；`waiting_children` 不进 `isRunning`、不进 `derivedProjections`。
- **`coerceLegacyState` 行为不变**：`waiting_children` 仍返回 `unknown`，不抛错；新增独立 `coerceNodeActivity`（只产出 NodeActivity 6 值）：`requested/spawning/running/settling/blocked → running`；`waiting_children → waiting_children`；`succeeded/completed → completed`；`failed/cancelled/terminal → terminal`；`idle/null/'' → idle`；`unknown/词表外 → unknown`（不抛错）。
- **`deriveProjections(state)` 签名/输出不变**。
- 消费者审计见 spec §5.3.1；W0 只冻结形状，不做实现。

---

## 四、`subagent_tree` 1.0.0（不变）

- 节点 id 仍 = `sessionId`（全局唯一）；`ClusterTreeVM.nodes` 键唯一。
- 跨回合存在性：`usageInstances` origin 实例 + `reuse:<origin>:<child>` 复用实例；`turnArchive` 保留旧 turn。
- **不引入 occurrence 节点、不按 `(session,turn)` 做节点 key、不重复 node id**。
- 草案相对 public 的 **semantic diff = 0**（仅 description/$comment 变化；见 `diff_vs_public.json`）。

---

## 五、草案 vs public 现状 diff 摘要

> 完整机器可读 diff = `test_reports/f39/w0/diff_vs_public.json`；人读摘要 = `test_reports/f39/w0/diff_vs_public.md`。

| 契约 | semantic changes | 说明 |
|---|---|---|
| `subagent_cluster_actions` | **15**（doc-only 31） | 新增 6 definitions；TerminalRecord 增 6 字段/required；AffectedRun 约束；ClusterTerminateResult.record oneOf。 |
| `root_terminal_record` | **21**（doc-only 10） | actor/state/cause 扩；新增 6 字段 + RootTerminalCause + allOf。 |
| `subagent_state` | **5**（doc-only 29） | 新增 NodeActivity/RunIncarnation definitions + 两个可选顶层属性；状态机本体零改动。 |
| `subagent_tree` | **0**（doc-only 14） | 结构零改动；仅文档/口径补注。 |

---

## 六、s0601 / V1 交接清单（W0 只准备，不执行）

1. 四个草案 + `CHANGELOG.draft.md` 交 Geass；**不得由 W0 直写 `public/`**。
2. V1 消费者审计必须覆盖：`useClusterTreeActions`、module12 `TerminalRecordLike`、`ReceiptDrawer`、f34 guard/root、`EurekaAgentService.rootTerminal.test.ts`、`clusterActionsContract.test.ts`、global stop、terminalFacts 7 点、Tabs/Topics usage。
3. 版本：主推 cluster/root 2.0.0 MAJOR + state 1.2.0 MINOR + tree 1.0.0；备选在 V1 明确后生效。
4. 冻结前必须清 spec/note 的 P2-1/P2-2/P2-9（nodeActivity 载体 / coerceLegacyState / data-node-activity）——W0 已在 §三 冻结。
5. **未取得 V1 + Geass 落位前，下游只能用内部类型；不得伪造 public 契约。**
6. **落位改名**：草案文件名带 `.draft`；Geass 落位时须把跨文件 `$ref` 从 `root_terminal_record.draft.schema.json` / `subagent_cluster_actions.draft.schema.json` 改为正式文件名（无 `.draft`），并同步 `$id` 与 CHANGELOG；不得把 `.draft` 文件名带进 public。

---

## 七、W0 明确未做

- 未写 `public/**`、`cherry-studio-v1.9/**`、`opencode/**`、`current-note.md`、S5。
- 未实现核/bridge/cherry/module12；未启 dev；未碰共享核/桥。
- 未宣称 T1/W0 通过；未进入 W1。
