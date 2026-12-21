# R13.5c · O2 重放状态与对 A_main 绝对值的影响

## 1. O2 / O3 定义（来源）

- O2（`20261109_模块0_F02终止链渲染O2O3O5.md`）：`terminateClusterNode` **abort 先发**；`kernelTreeDescendants` 与 abort **并发**；activity/affected 在 abort 后 best-effort；preBusy / descendantPairs / registry 仍停止前快照；no-op 判据加 abortK 空守卫。
- O3：`SessionCascadeScope.kernelConfirmedCancelled`（= `abortK.affectedSessionIds`）快路径。

## 2. 当前文件事实（控制流证据）

| 事实 | 位置 | 含义 |
|---|---|---|
| `kernelTreeDescendants(targetKernelSessionId)` **串行 await**，在 `if (subtree)` 块内 | `EurekaAgentService.ts:6595` | 旧顺序：先枚举树 |
| `stopGovernanceChild(...)`（内含 preflight）在其**之后** await | `EurekaAgentService.ts:6621` | abort 在枚举之后 |
| `shouldShortCircuitTaskStop` 的 `pf_kind_start` | `EurekaAgentService.ts:5052`（由 `stopGovernanceChild:5681` 调用） | preflight 起点 |
| 产品路径 scope：`'node' → 'subtree'` | `useClusterTreeActions.ts:424` | 单 tier 叶终止也走 **subtree 块** |
| O3 `kernelConfirmedCancelled` | `EurekaAgentService.ts:6638`、`7520`、`7592` | **O3 已重放保留** |
| 恢复基座 | `20261113_模块0_R13.5b插桩与恢复.md` §结果 | 2026-11-09 02:59 快照，**不含 O2** |

⇒ **O2 未重放**（代码仍是「枚举 → abort」串行）；**O3 保留**。

## 3. 对 A_main 绝对值的影响（可判定的部分 / 不可判定的部分）

`decide_to_kind`（p50 11.5 / p95 21.9）覆盖 `decide → pf_kind_start`。在旧顺序下，它包含：
1. IPC/进入 + registry 快照 + descendantPairs；
2. `kernelTreeDescendants`（prokaryon 走 `kernelTreeDescendantsViaFullList`，`EurekaAgentService.ts:7300`）；
3. `computeSubtreeActivity` + no-op 判据；
4. 直到 `stopGovernanceChild` 内 `pf_kind_start`。

O2 重放会把第 2 步与 abort 并发，使 preflight 更早开始 ⇒ `decide_to_kind` 应下降、`A_main` 同向下降。
**但** 枚举耗时未单独插桩（R13.5b 无 `tree_enum` span），故 **O2 对 A_main 的 delta = `UNDECIDABLE`**；
不能把 O2 文档的 D_total_click 18–25% 直接搬到 A_main（不同量、不同 tier）。

**结论**：R13.5b 的 `A_main 118.9 / decide_to_kind 11.5` 是 **pre-O2 顺序**下的绝对值，
与任何 post-O2 重跑结果**不得直接混算**；跨轮比较必须先重放 O2 或显式标注口径。

## 4. 重放计划（若后续获准执行；本轮未执行）

1. 在 `terminalContext` 构建后即启动 `nodeStopPromise = stopGovernanceChild(...)`（不 await）。
2. registry / `kernelTreeDescendants` / `computeSubtreeActivity` 与 abort 并发（`Promise.all` 或先启动 abort 再算 activity）。
3. `await nodeStopPromise` 后再做 activity/affected best-effort；no-op 判据加 `abortK == ∅` 守卫。
4. `bun run typecheck:node` EXIT 0；`f27ClusterActions` 43/43；`f39W2Pure + m13AbortTerminal + terminalFrame` 84/84。
5. **红先证**：注入慢枚举（≥100 ms）⇒ 断言 `decide_to_kind` 比旧顺序下降（RED 必须先证旧顺序更慢；GREEN 新顺序下降）；无枚举 ⇒ 差异应≈0。
6. live A/B（≤3 case/slice，≤300 s/slice，stall 30 s）。

## 5. 本轮判定

**`O2 = NOT_REPLAYED`**（受保护文件重构需 red-first + typecheck + live A/B，本轮未跑）。
**`O3 = RETAINED`**（控制流在位）。
**`A_main O2-delta = UNDECIDABLE`**；A_main 绝对值口径 = pre-O2。
