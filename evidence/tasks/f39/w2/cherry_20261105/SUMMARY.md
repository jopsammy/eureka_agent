# f39 W2 · cherry 主进程执行叶 · 证据与三值（2026-11-06）

> 执行身份：f39 W2 cherry 主进程执行叶（AGENTS §4.2.1 K 组）。
> 边界确认：未写 `public/`、`opencode/`、`module0/`、`module12/`、`current-note.md`、S5；未启 dev；未重启共享核/桥；未执行 git。
> **不自宣 W2/T3/T4 闭合**。三值 = **未闭合**（证据见下）；进度 = 实现已落，测试部分绿/部分待跨批授权。

---

## 一、修改文件

| 文件 | 区段 | 内容 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | 类型区（TerminalRecord/RootTerminalRecord 前后） | 新增 `KTarget` / `InterruptKernelResult` / `AffectedRun` / `CascadeEntry` / `SubtreeActivity` / `RunIncarnation`；`normalizeKernelInterruptResponse` / `mergeKTarget`；扩展 `TerminalRecord` / `RootTerminalRecord`（run 级可选字段，2.0.0 聚合路径填充） |
| 同上 | `interruptKernelSession`（~1568）、`tryKernelSessionInterruptOnce`（~4690）、`interruptKernelSessionById`（~4745）、`interruptKernelSessionByIdWithRetry`（~4759） | 返回 `{accepted, affectedSessionIds, ...}`（保留响应体；envelope unwrap；只留 `ses_*`） |
| 同上 | `tryGovernanceChildInterruptOnce` / `interruptGovernanceChildConfirmed`（~4450/4518） | governance-child 腿解析并返回 `abortK`（首个非空优先） |
| 同上 | `stopGovernanceChild`（~5300） | 返回 `ChildLifecycleStatus & { abortK?: KTarget }`；短路/治理/unknown 回收腿均捕获 K；旧 `.state/.reason/.cause` 保留 |
| 同上 | 全局停止 `isAborted` 分支（~1340） | 捕获 K；`finalizeHumanGlobalStop`（root human record + 后代 cascade，fire-and-forget） |
| 同上 | `terminateClusterNode`（~6220） | subtree = activity-scoped；`computeSubtreeActivity` 受理快照；全静默才 `already_terminal`；`buildTerminationAffect` 产出 `affectedRuns[]/affected[]/cascade[]/kernelOnlySessionIds[]`；root human/guard 统一记录；node 保留 legacy 兼容 |
| 同上 | 新增纯函数（~5768 起） | `computeSubtreeActivity` / `buildTerminationAffect` / `normalizeKernelInterruptResponse` / `finalizeHumanGlobalStop`（均为可测纯/半纯出口） |
| `.../channels/sessionStreamIpc.ts` | import + Abort IPC handler | Abort 路径改走 `finalizeHumanGlobalStop`（F20 空闲级联并入 human 终局；仍 fire-and-forget） |
| `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts` | `coerceLegacyState` 后 | 新增 `NodeActivity` / `coerceNodeActivity` / `deriveNodeActivity`（waiting_children 非 run 态；不改 9 态/transitions/isRunning） |
| `cherry-studio-v1.9/src/renderer/src/services/subagent/terminalFacts.ts` | 门函数 + 证据记录 + 清理 | `isTerminalFactActiveForRun` 增 `activeRunId`（runId 门优先，runStartedAt 回退）；`noteRunIdEvidence` / `currentRunIdOf`；新 run 起点清当前 runId |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTerminalFacts.ts` | import + `onTerminal` | 终止事件携带 `runId` 时 `noteRunIdEvidence`（runId 门被真实喂数）；既有有效事实表逻辑不变 |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx` | `deriveGeneratingForPhase` 调用（~917） | 修复既有 f39 半成品引用 `childActive`（未声明）→ `currentTurnRunningChildCount > 0`（编译恢复） |
| 测试 | | 新增 `__tests__/EurekaAgentService.f39W2Pure.test.ts`；扩展 `subagentState.test.ts`、`terminalFacts.r8e4.test.ts` |

> terminalFacts 7 个消费点均在 `ClusterTreeTrigger.tsx` 读取 `useClusterTerminalFacts` 返回的**有效事实表**（hook 内 `terminalFactOf` 已升级 runId 门），因此无需逐点改读原始 map；7 点自动 run-aware。

---

## 二、测试命令与结果

| 命令 | 结果 |
|---|---|
| `pnpm run typecheck:node` | **RC 2**：仅 1 条**既有**错误 `EurekaAgentService.R9BusContract.test.ts(140,26) TS18046`（非本叶文件/非本叶改动） |
| `pnpm run typecheck:web` | **RC 2**：仅 2 条**既有**错误 `R2C1DetailSafe.r2c1.test.tsx` 缺 `clusterIso` 导出（非本叶文件）；本叶改动零错误 |
| `pnpm exec vitest run --project main ...f39W2Pure.test.ts` | **14/14 passed** |
| `pnpm exec vitest run --project renderer ...terminalFacts.r8e4.test.ts ...subagentState.test.ts` | **81/81 passed**（31 + 50） |
| `pnpm exec vitest run --project main`（任务列名 7 文件：rootTerminal / m13AbortTerminal / timing / terminalFrame / w2BusyPush / b8Coalesce / w1PreflightDedup） | **71/71 passed（7 files）** |
| `pnpm exec vitest run --project main ...f27ClusterActions.test.ts` | **13 failed / 30 passed** → 见 §三（已知红，非本叶授权测试面） |

日志：本目录 `typecheck_node.log` / `typecheck_web.log` / `test_f39W2Pure.log` / `test_renderer_subagent.log` / `test_named_7.log` / `test_f27ClusterActions_KNOWN_RED.log`。

---

## 三、已知红（跨批移交，不在本叶授权测试面）

`EurekaAgentService.f27ClusterActions.test.ts` 13 条失败，**根因全部是 f39 语义变更 A1**：
`affected[]` 在 target 自身有运行 run 时**包含 target**（spec §2.1 / A1 条件化；A2 已删除）。
旧断言期望「affected 不含 target」，失败样例：

- `expected ['d1','d2'] to deeply equal ['d2']`（新增 target `d1`）
- `expected ['p1leafa_'] to deeply equal []`（target 自身有运行 run）
- R8-E2 系列：expected `[target, b, c]` vs `[b, c]`

**处置**：该测试文件不在 AGENTS §4.2.1 K 组 / 任务 AUTH-TEST 列名内，本叶**不写**。需 f27/AUTH-TEST owner 按 A1/activity-scoped 口径更新断言（或主线程授权本叶补列后更新）。**不以改回 A2 求绿**（spec 明确 A2 已删除）。

---

## 四、红先证（in-test 反事实断言）

未做破坏性回滚跑；采用**测试内反事实断言**证明判据非恒真（若实现忽略新门，断言必失败）：

1. `buildTerminationAffect`：`expect(() => expect(affect.affected).toContain('ses_unmapped')).toThrow()` —— kernel-only 核 id 混入 cherry 面即失败。
2. root 例外：`expect(() => expect(affect.affected).toContain('session_root')).toThrow()` —— 根进入 affected 即失败。
3. `normalizeKernelInterruptResponse`：`accepted=false` 时 `expect(() => expect(result.accepted).toBe(true)).toThrow()` —— truthiness 回归即失败。
4. `deriveNodeActivity`：父 `succeeded` + 子树 active，`expect(() => expect(actual).toBe('completed')).toThrow()` —— 误显示 completed 即失败。
5. `terminalFacts` runId 门：异 runId 必 `false`（旧实现只看时间会得 `true`）。
6. `computeSubtreeActivity`：`busyKernelIds=null` ⇒ `activityUnknown=true && active=true`（fail-closed）。

---

## 五、未完成 / 残余（显式，不静默）

| # | 残余 | 归属 / 后续 |
|---|---|---|
| R1 | `scope='node'` 仍走 legacy 单节点 + 15 字段 record，未实施 coerce→subtree | W3 UI 迁移窗口（spec §5.2.2）；本叶保留兼容以免越权改 f27 测试面 |
| R2 | `subtreeActivity` IPC / preload 方法未落地（`preload/index.ts` 不在 §4.2.1 K 组） | 主线程补列 + W3/W6；本叶只落主进程纯函数与主进程聚合 |
| R3 | runId 为 **acceptance-snapshot fallback**（`run:<sessionId>:<observedAtMs>:<seq>`），非真实 run 起点 | WP8-C/WP8-R（W5）替换；登记 `R-RUN-UNMAPPED` 语义残余 |
| R4 | `treeLegConfirmed` 的 cherry 树腿未单列；当前 kernel-only 腿结果进 `kernelOnlySessionIds` | WP1/W3（`/children` 树腿 + `R-TREELEG-KERNEL-ONLY`）；本叶不伪造 |
| R5 | 全局停止 root record 仅主进程内存缓存（`getRootTerminalRecord`），renderer/IPC 投递未接 | W6/W3 + preload 补列；同帧 `frameId` 投递待 W3 |
| R6 | F20 空闲级联残余：非根 Abort IPC 仍无 record（符合「F20 无 record」）；`R-F20-1` 由 f39 WP7/f34 登记 | WP5/WP7 |
| R7 | `TerminalRecord` run 级字段在 TS 内为**可选**（为兼容旧 node 15 字段消费者） | WP8-C 契约投影收紧（消费者审计后） |
| R8 | `f27ClusterActions` 13 红 | 见 §三（AUTH-TEST / f27 owner） |

---

## 六、Live 前置（未执行，供 WP7）

1. WP1 核 `K_target` 已实现且 bridge 透传 `affectedSessionIds`（当前核 4096 pid 12348 / 桥 23272 在跑，未重启；W1 未验证）。
2. W3 UI 单按钮 + `data-terminate-entry`/`data-node-activity` 锚点落地。
3. `subtreeActivity` IPC/preload 补列并接线。
4. offset 实例 + 前置配置门（§4.13 v2）+ ≤5min/案 + 无窗。
5. 红先证与器械自检证据落 `test_reports/f39/w7/**`。

---

## 七、三值结论

- **W2 实现**：`未闭合`（代码已落、定向测试绿；跨批红与残余见 §三/§五）。
- **T3/T4/T6/T9/T13**：`当前不可判定`（需 WP1 核 K + 真实 live 对账；本叶未跑 live）。
- **T12（nodeActivity 投影）**：定向单测已绿；module12 canonical 归 W6/f27，未闭合。
- **无闭合声明**。
