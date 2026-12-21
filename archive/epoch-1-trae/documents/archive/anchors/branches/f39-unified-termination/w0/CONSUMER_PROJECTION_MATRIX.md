# f39 W0 · 消费方 TS / ajv / zod 投影测试矩阵（P2-8）

> **状态**：**W0 只给矩阵与判据，不执行**（草案未落 public，无正式 TS 生成物可测）。
> **目的**：防止契约草案落位后，cherry TS 类型、契约测试 ajv、renderer zod 三套投影漂移。

| 契约 | 消费方 | 投影形态 | 必测 | 判据 |
|---|---|---|---|---|
| `subagent_cluster_actions` | `EurekaAgentService.ts`（TerminalRecord/RootTerminalRecord/ClusterTerminateResult/abort 返回） | TS interface + 运行期校验 | TS 编译 + ajv `ClusterTerminateResult` / `TerminalRecord` / `RootTerminalRecord` 正反载荷 | 合法双通过；非法双拒绝；`targetRunId`/`affectedRuns`/`kernelOnlySessionIds`/`cascade` 字段名与 schema 一致 |
| `subagent_cluster_actions` | `sessionStreamIpc.ts` / `preload/index.ts` | IPC request/response TS | TS 编译 + IPC payload 投影测试 | 通道名、错误码、`record` oneOf 不漂移 |
| `subagent_cluster_actions` | `useClusterTreeActions.ts` / module12 `types.ts` | renderer TS `TerminalRecordLike` | TS 编译 + 组件测试 | root human/guard 两变体可接受；`affected` 含 target 语义计数 |
| `root_terminal_record` | `EurekaAgentService.rootTerminal.test.ts` / f34 guard | TS + ajv | root 2.0.0 38/38 + human/guard 正反 | `actor→state/cause` allOf；root 例外；`kernelOnly` 不含根 |
| `subagent_state` | `cherry .../subagent/subagentState.ts` / module12 `domain/state.ts` | TS 类型 + zod/运行期 | TS 编译 + `coerceLegacyState` / `coerceNodeActivity` 词表测试 | `waiting_children` 不进 `states`；`isRunning` 不含 waiting；`coerceLegacyState('waiting_children') === 'unknown'` 不抛错 |
| `subagent_state` | `terminalFacts.ts` / `useClusterTerminalFacts.ts` | TS + zod 投影 | runId 门/旧 fact 不压新 run | `fact.runId === currentRunId` 优先；runStartedAt 回退；legacy 不删 |
| `subagent_tree` | module12 `clusterTree.ts` / `turnArchive.ts` | TS | 结构投影测试 | 节点 id = session 唯一；无 occurrence 节点；`turnArchive` 0 交集 |
| `KernelAbortResponse` | U0 adapter/bridge / cherry `interruptKernelSession*` | TS + Python dict | 形状投影 + unwrap | `affectedSessionIds` 必在；`accepted` 兼容；`data` unwrap 不丢字段 |

## 测试类型（落位后必须三选一或全做）

- **TS**：`tsc --noEmit` / `bun typecheck`（cherry cwd）；类型投影必须从契约生成或逐字段手写并以投影测试锁定。
- **ajv**：Draft-07 编译器 + `schema.json` 直接校验正反 fixture；禁止手写漂移签名。
- **zod**：renderer/IPC 入口用 zod schema 校验；与 JSON Schema 样例双通过/非法双拒绝。

## W0 不执行的理由

- 草案未落 `public/`，cherry 无正式生成物；现在跑 TS 只会测到旧类型，属假绿。
- V1 冻结后由 AUTH-TEST / AUTH-CH / f27 owner 在同一窗口执行；本矩阵作为测试清单输入。

## 落位后命令（建议）

```powershell
# cherry main/renderer typecheck
bun run typecheck:node
bun run typecheck:web
# 契约测试（示例）
npx vitest run src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts
npx vitest run src/main/services/agents/services/__tests__/EurekaAgentService.rootTerminal.test.ts
```
