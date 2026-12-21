# f39 W0 · CHANGELOG 草案（未落 public/，未过 s0601/V1）

> 本文件是提交 Geass/s0601 的 CHANGELOG 草案；正式登记仍以 `public/schema/subagent/CHANGELOG.md` 为唯一权威。
> 四要素 = 版本 / 变更内容 / 变更原因 / 影响范围；另列回退。

---

## A. `subagent_cluster_actions`

- **版本**：`1.2.0` → **`2.0.0-draft`**（主推 MAJOR；备选 `1.3.0` MINOR，仅 V1 明确同窗口兼容时）。
- **变更内容**：
  1. `TerminalRecord` 新增 `targetRunId?`、`targetTurnId`、`targetTurnSource`、`affectedRuns[]`、`kernelOnlySessionIds[]`、`cascade[]`。
  2. 新增 definitions：`RunAffectState`、`RunAffectCause`、`AffectedRun`、`CascadeEntry`、`TargetTurnSource`、`KernelAbortResponse`。
  3. `affected[]` 语义 = `affectedRuns[].sessionId` 去重投影；target 仅在自身有运行 run 时进入；全 kernel-only 时允许 `[]`。
  4. `AffectedRun` 约束：`cause=cascade` ⇒ `state=cancelled`；`cause=human_terminated` ⇒ `cancelled`；`cause∈{arbitrated,hung,timeout}` ⇒ `failed`。
  5. `cascade[]` 条目固定 `cancelled/cascade`；只覆盖有 cherry id 的后代 run；kernel-only 无 cascade。
  6. 共享 `TerminalCause` **不增** `cascade`/`hung`；`ClusterTerminateScope` 保留 `node` 仅 legacy 兼容，产品退役。
  7. `ClusterTerminateResult.record` oneOf 分支：`TerminalRecord` 或 `RootTerminalRecord` 2.0.0。
- **变更原因**：f39 人类裁决（2026-11-05/11-06）——终止统一为 run 级 activity-scoped；一次调用一条聚合 record；连带终止可辨；核 `K_target` 权威；root human/global stop 统一。
- **影响范围**：cherry main/preload/renderer；f27 集群树；f34 guard/root；U0 桥；`useClusterTreeActions`；`ReceiptDrawer`；契约测试 fixture；global stop；terminalFacts 7 点；Tabs/Topics usage。
- **回退**：停止在 1.2.0；删除草案；下游继续内部类型，不伪造 public；不删除 public 既有文件。

---

## B. `root_terminal_record`

- **版本**：`1.0.0` → **`2.0.0-draft`**（主推 MAJOR；备选 `1.1.0` MINOR，需 V1 明确）。
- **变更内容**：
  1. `actor` 由 `guard` 扩为 `guard|human`；`state` 由 `failed` 扩为 `cancelled|failed`。
  2. `cause` 用独立 `RootTerminalCause = {arbitrated,hung,timeout,human_terminated}`；**不含 cascade**。
  3. 新增 `targetRunId?`、`targetTurnId`、`targetTurnSource`、`affectedRuns[]`、`kernelOnlySessionIds[]`、`cascade[]`。
  4. `allOf`：guard ⇒ failed/arbitrated|hung|timeout；human ⇒ cancelled/human_terminated；`cause=human_terminated` ⇒ actor=human；`state=failed` ⇒ actor=guard。
  5. **root run 级例外**：`affectedRuns` 只收根后代 run，不含根 run；根 run 由 `targetRunId` 承载。
  6. `affected = unique(affectedRuns.sessionId) \ {targetSessionId}`；`kernelOnlySessionIds` 不含根自身；`cascade` 不含根。
  7. `affectedRuns` / `kernelOnlySessionIds` minItems 0；`affected` minItems 0；evidence minItems 2 不变。
- **变更原因**：人类补裁 A（root 统一 guard\|human）+ human 全局停止纳入记录；旧 `human FORBIDDEN` 被推翻。
- **影响范围**：f34 根路径；global stop；f27 UI `TerminalRecordLike`；cherry main；`EurekaAgentService.rootTerminal.test.ts`；`clusterActionsContract.test.ts`；module12 `types.ts`/`NodeActionPanel`/`ReceiptDrawer`。
- **回退**：恢复 1.0.0 guard-only；不得静默改写旧语义；C-f34-3 双态登记保留。

---

## C. `subagent_state`

- **版本**：`1.1.0` → **`1.2.0-draft`**（MINOR，additive；若 V1 要求零 schema 变更则保持 1.1.0 + 外部投影）。
- **变更内容**：
  1. ERRATA：终态不可逆仅对**该 run**；新 run = 新 incarnation 记录，不是撤销旧终态。
  2. 新增 definitions `NodeActivity`（`running|waiting_children|completed|terminal|idle|unknown`）与 `RunIncarnation`。
  3. 可选顶层只读投影 `nodeActivity` / `runIncarnation`；**不进入 states/transitions/derivedProjections**。
  4. `states` 仍 9、`baseStates` 5、`terminalStates` 4；**waiting_children 不是 run 状态**；`isRunning` 仍 `{spawning,running,settling}`。
  5. 不新增 terminal→running 转移边；`deriveProjections(state)` 签名/输出不变；`coerceLegacyState` 行为不变（waiting_children → unknown，不抛错）；新增独立 `coerceNodeActivity`。
- **变更原因**：run 级可续接 + 父等待后代（activity-scoped，v12-v14 人类终裁）。
- **影响范围**：f27 `subagentState.ts`、module12 `state.ts`/`clusterTree.ts`/`rootPhase.ts`、M13、f34 guard、测试；消费者审计见 spec §5.3.1。
- **回退**：保持 1.1.0；删除 incarnation/nodeActivity 投影；恢复 session 终态口径。

---

## D. `subagent_tree`

- **版本**：**保持 `1.0.0`**（不升版）。
- **变更内容**：仅文档/投影口径补注——节点 id = session（唯一）；跨回合使用 `usageInstances` reuse 实例（`reuse:<origin>:<child>`）；不引入 occurrence 节点；`turnArchive` 0 交集不变量保留。
- **变更原因**：跨回合存在性用既有 usage 机制承载，不破坏 tree id 唯一性（v10 P0-1）。
- **影响范围**：f27 树/归档、module12 tree/archive、测试；**结构零改动**。
- **回退**：不适用（无结构变更）。

---

## E. 必须同时登记的实现/证据项（V1 包）

1. `terminalRecordStore`：主键 `(sessionId,runId)`，`get/list/getByFrameId`，append-only；retention = 256（本轮）+ renderer history max 8 + 归档；`R-RETENTION-1` 长期另轴。
2. `affected` 语义变化（含 target 条件化）+ `kernelOnlySessionIds` + `cascade` + abort 响应 `K_target`。
3. node 退役（产品无 node 执行分支；coerce/reject 兼容不计）。
4. root 统一（guard/human）；human global stop；F20 纳入 cascade 但**始终无 record**（`R-F20-1`）。
5. `subagent_state` ERRATA + 消费者审计。
6. runId/turnId 不变式（W0-K1 冻结）+ 受理快照 + `R-RUN-UNMAPPED`。
7. treeLegConfirmed 启用条件 + `R-KERNEL-RECURSE-GAP` / `R-TREELEG-KERNEL-ONLY`。
8. 消费者审计结论（spec §5.3 / §5.3.1）逐项 PASS 或明确不兼容。

---

## F. 回退总则

- 任一契约未过 V1/s0601：**不得落 public**；草案留在本目录；下游只用内部类型。
- 已落位后发现不可兼容：按 s0601 回退到基线版本（cluster 1.2.0 / root 1.0.0 / state 1.1.0 / tree 1.0.0）；**不得删除历史 CHANGELOG**。
