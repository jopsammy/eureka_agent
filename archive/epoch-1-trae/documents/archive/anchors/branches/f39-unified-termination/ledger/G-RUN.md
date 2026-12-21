# G-RUN（WP8）组级语义层 · 契约/记录

> **状态**：规划占位；**未实现、未闭合**。owner 由主线程拉起后回填 `task_id`。
> **范围**：WP8-C（runId/turnId 不变式、`subagent_state` 1.2.0 run incarnation **+ nodeActivity 投影**、`subagent_tree` 保持 1.0.0、cherry renderer `subagentState.ts`）+ WP8-R（run 级 `terminalRecordStore`、record 历史、新 run 重激活、**targetRunId 可选/activity-scoped**）。

## 组级契约

- `runId`：同 run 稳定、跨 run 唯一、`(sessionId, runId)` 唯一；来源优先级 = 核 run/turn id > `sessionId + startedAt + seq`；W0 冻结（spec §2.0.1）。
- `turnId`：`originInputId` 优先 / turn boundary / `derived|unassigned`；`targetTurnSource` 记录来源。
- 受理快照：终止受理时冻结 `sessionId → {runId, turnId, state}`；无法映射记 `R-RUN-UNMAPPED`。
- record store：主键 `(sessionId, runId)`；`get/list/getByFrameId`；append-only；旧 record 不被新 run 覆盖。
- 新 run：incarnation 记录承载 terminal→running；不改旧终态、不新增终态→running 转移边。

## 叶与闭合判据

| 叶 | 闭合判据 | 证据目录 |
|---|---|---|
| WP8-C | runId 不变式冻结；state incarnation **+ nodeActivity 投影（waiting_children 非 run 态）**；tree 1.0.0 id 唯一；消费者审计 PASS；T12 | `test_reports/f39/w5/contract/**` |
| WP8-R | 一次调用一条 record；旧 record 可查不被覆盖；新 run 重激活；**targetRunId 可选/activity-scoped**；T6/T10/S7 | `test_reports/f39/w5/record/**` |

## 未闭合项

- 实现未开始；[V]（V1/V3）未取得；f27/f34 ERRATA 未 append。
