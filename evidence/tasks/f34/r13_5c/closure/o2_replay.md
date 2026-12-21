# O2 重放 — 现状、A_main 口径与可执行缺口（R13.5c closure）

> 证据：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`、
> `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts`、
> `.trae/documents/20261109_模块0_F02终止链渲染O2O3O5.md`、`20261113_模块0_R13.5b插桩与恢复.md`。

## 1. O2 / O3 定义

- **O2**：`terminateClusterNode` **abort 先发**；`kernelTreeDescendants` 与 abort **并发**；activity/affected 后置；preBusy/descendantPairs/registry 仍停止前快照；no-op 判据加 abortK 空守卫。
- **O3**：`SessionCascadeScope.kernelConfirmedCancelled`（= `abortK.affectedSessionIds`）快路径。

## 2. 当前代码事实（控制流）

| 事实 | 位置 |
|---|---|
| `kernelTreeDescendants(targetKernelSessionId)` 串行 await（`if (subtree)` 内） | `EurekaAgentService.ts:6595` |
| `stopGovernanceChild(...)` 在其后 await | `EurekaAgentService.ts:6621` |
| preflight 起点 `pf_kind_start` | `:5052`（由 `stopGovernanceChild:5681` 调用） |
| 产品路径 `node → subtree` | `useClusterTreeActions.ts:424` |
| O3 `kernelConfirmedCancelled` | `:6638 / 7520 / 7592` |

⇒ **O2 = NOT_REPLAYED**（仍为「枚举 → abort」串行）；**O3 = RETAINED**。

## 3. 对 A_main 绝对值的影响

- O2 的树枚举落在 `decide_to_kind`（p50 11.5 / p95 21.9）内。
- 重放后 abort 先发、树枚举并发 ⇒ `decide_to_kind` 与 `A_main` 应下降；**但枚举耗时未单独插桩** ⇒ delta = **UNDECIDABLE**。
- R13.5b `A_main 118.9` 是 **pre-O2 口径**；与任何 post-O2 重跑**不得直接混算**。
- 不能用 O2 文档的 `D_total_click` 18–25% 直接搬到 A_main（不同量、不同 tier）。

## 4. 可执行重放计划（下一轮；未执行）

1. 在 `terminalContext` 构建后即启动 `nodeStopPromise = stopGovernanceChild(...)`（不 await）。
2. registry / `kernelTreeDescendants` / `computeSubtreeActivity` 与 abort 并发。
3. `await nodeStopPromise` 后做 activity/affected best-effort；no-op 判据加 `abortK == ∅` 守卫。
4. 回归：`bun run typecheck:node` EXIT 0；`f27ClusterActions` 43/43；`f39W2Pure + m13AbortTerminal + terminalFrame` 84/84。
5. 红先证：注入慢枚举（≥100 ms）⇒ 断言新顺序 `decide_to_kind` 比旧顺序下降（RED 先证旧顺序更慢；GREEN 新顺序下降）；无枚举 ⇒ 差异≈0。
6. live A/B（两独立实例；≤3 case/片、整片≤300 s、单案≤120 s、stall 30 s），A_main 前/后各 n≥3。

## 5. 本轮判定

**`O2 = NOT_REPLAYED`；`O3 = RETAINED`；`A_main O2-delta = UNDECIDABLE`。**
本轮 closure **未做**受保护文件重构（避免未验证改动）；§4 为可执行缺口。
