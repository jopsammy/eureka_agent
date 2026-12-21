# G-TURN（WP9）组级语义层 · 回合/归档

> **状态**：规划占位；**未实现、未闭合**。owner 由主线程拉起后回填 `task_id`。
> **范围**：WP9-F27（terminalFacts 7 点、有效 fact 门、**nodeActivity/T13 渲染**）+ WP9-M12（`usageInstances` reuse instance、`turnArchive` 0 交集、无 occurrence 节点、**nodeActivity/rootPhase 消费 + `src/domain/state.ts` coerce/derive**）。

## 组级契约

- **节点身份 = session**（`subagent_tree.id` / `ClusterTreeVM.nodes` 键唯一）；**不引 occurrence 节点**。
- 跨回合存在性 = `usageInstances`：origin 实例 id = `childSessionId`；复用实例 id = `reuse:<usageOriginInputId>:<childSessionId>`；`visibleInTurns` 保留旧 turn。
- `turnArchive` 跨原点业务节点 id 交集 = 0（会话根除外，`intersectTurnIds`）；旧 turn 快照不删除。
- `terminalFacts` = sessionId 键 + `runId`/`runStartedAt` 有效性门；7 点消费点见 spec §5.2.3。

## 叶与闭合判据

| 叶 | 闭合判据 | 证据目录 |
|---|---|---|
| WP9-F27 | terminalFacts 7 点全部 run-aware；有效 fact 门；新 run 不被旧 fact 压制；**nodeActivity/T13**；T10/T11（f27 半） | `test_reports/f39/w6/f27/**` |
| WP9-M12 | origin/reuse 实例可见；turnArchive 0 交集；subagent_tree id 唯一；无 occurrence；**nodeActivity/rootPhase + state.ts coerce/derive**；T11/T13（m12 半） | `test_reports/f39/w6/m12/**` |

## 未闭合项

- 实现未开始；f27 owner 令牌/V5 未取得；f27 四锚 ERRATA 未 append。
