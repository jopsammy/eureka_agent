# F34 B2-P2 · K-1/K-2/K-3b 证据（非递归终止 / 级联抑制）

- 日期：2026-10-20
- 执行叶：F34 B2-P2（K-1/K-2/K-3b）
- 依据：`ledger/P1_impl_plan.md`、`ledger/B0_design.md` §1.2/§十一、`note.md` §⑯
- 状态：**未闭合**（待主线程/GN-004）

## 一、改动文件

| 文件 | K | 改动 |
|---|---|---|
| `opencode/packages/opencode/src/session/run-state.ts` | K-1 | `cancel(sessionID, reason?, options?: {recurse?: boolean})`；`recurse:false` 仅取消本会话 runner + 自身 job；新增 per-session `intents` 寄存器（onIdle/finalizer 清理）；删除本地 `cancelBackgroundJobs`，改为复用 `session.ts` 单一实现 |
| `opencode/packages/opencode/src/session/session.ts` | K-2 | `cancelBackgroundJobs` 提升为导出单一实现（`reason?` + `recurse=true`）：`recurse:false` = 仅 `job.id===sessionID || metadata.sessionId===sessionID`；`recurse:true` = 原 run-state 传递闭包算法（消除单层非等价实现）；`Session.remove` 仍调用同一函数 |
| `opencode/packages/opencode/src/tool/task.ts` | K-3b | `Effect.onInterrupt` 改为从子 job `metadata.cancelReason` 取结构化原因后回投 `ops.cancel`；非递归范围由 run-state 记录并继承，故中断回投不升级为后代级联；默认路径仍递归 |
| `opencode/packages/opencode/test/tool/task.test.ts` | 测试 | +4 用例（非递归/递归 run-state 树、非递归不级联、递归经中断级联兼容） |

> 未改 `prompt.ts` / `processor.ts` / terminate 端点 / `public/**`；未 commit。

## 二、红先证（RED）

| 证据 | 命令 | 结果 |
|---|---|---|
| 实现前 RED（K-1 + K-3b） | `bun test test/tool/task.test.ts -t "non-recursive"` | `0 pass / 2 fail`；K-1 断言 `Expected "running" / Received "cancelled"`；K-3b 级联路径 5s 超时（递归重复取消路径挂起）→ `red_nonrecursive.log` |
| 反事实 RED（K-3b 机制） | 临时令 `cancel` 不继承已登记 intent（`const intent = options`），其余不变 | `non-recursive cancel does not cascade ...` → `Expected "running" / Received "cancelled"`，1.6s 失败 → `red_counterfactual_k3b.log` |
| 反事实 RED（K-1 机制） | 同 `red_nonrecursive.log`（第三参被忽略 → 递归取消） | 同上 |
| GREEN 基线（递归默认不变） | 既有 `cancelling a parent run recursively cancels descendant background tasks` 等 | 改前后均通过（区分力来自反事实跑） |

## 三、GREEN 与精确计数

命令均在 `opencode/packages/opencode` 下执行；单次 ≤5min。

| 命令 | 结果 | 日志 |
|---|---|---|
| `bun typecheck` | **exit 0** | `typecheck_opencode.log` |
| `bun run lint`（4 文件） | **0 errors / 8 warnings**（8 条均为既有告警） | 终端输出 |
| `bun test test/tool/task.test.ts` | **29 pass / 0 fail / 105 expect** | `green_task_full.log` |
| `bun test test/session/session.test.ts` | **7 pass / 0 fail / 25 expect** | `green_session.log` |
| `bun test test/session/processor-effect.test.ts` | **16 pass / 0 fail / 77 expect** | `green_processor.log` |
| `bun test test/session/prompt.test.ts` | **42 pass / 14 skip / 2 fail / 180 expect**（2 失败均为**既有**，见§四） | `green_prompt_full.log` |
| 定向 K-4 回归（`cancelReason` / `failed subtask preserves metadata` / `cancel interrupts loop` / `cancel records MessageAbortedError`） | 全通过 | `green_prompt_metadata.log` |

- `task.test.ts` 全量首跑曾出现一次**无关用例**超时（`description hides denied subagents for the caller`，5s），复跑 29 pass / 0 fail；判定为环境性 flake（与 glob 用例同类）。
- 新增用例隔离运行：`-t "non-recursive"` → 2 pass；`-t "recursive cancel"` → 2 pass。

## 四、既有失败（非本批引入，已做全量回退对照）

| 用例 | 现象 | 归因 |
|---|---|---|
| `running task tool preserves metadata after tool-call transition` | `cancelReason.sessionId` 期望 child、实际 parent（owner=parent root） | **P1 K-5**（`processor.ts:586-601` abort 清理用 `ctx.sessionID` 的 reason 覆盖 task part metadata）；P1 交付后未重跑 prompt 全量。已用「三文件全量回退到 P1 工作树状态」复跑，失败现象完全一致 |
| `glob tool keeps instance context during prompt runs` | 5s 超时 | P1 全量日志已存在同一失败（`p1_g1a/green_prompt_full.log`），环境性 flake |

## 五、与计划的偏差 / 未决点

1. **K-3b 传参路径**：`prompt.ts` 不在本叶允许文件内，故未给 `TaskPromptOps.cancel` 增加 `options` 透传。实现为：非递归意图由 `SessionRunState.cancel(..., {recurse:false})` 登记，后续对同一会话的回投取消（task tool `onInterrupt` / release 分支）**继承**该意图；`task.ts` 负责把子 job 的 `cancelReason` 透传回去。效果等价且发生在 `prompt.ts` 之外。
2. **K-2 去重方向**：单一实现落在 `session.ts`（`run-state.ts` 已依赖 `session.ts`；反向 import 会成环）。`run-state` 改为 import 复用；`session.ts` 保留注释说明。
3. **未决**：① 非递归模式尚**无生产调用方**（terminate 仍只收 `subtree`；node/self 待 Phase-2）——本批仅机制 + 测试；② P1 既有失败（§四）需由 P1/主线程决定修 `processor` 还是修该测试期望；③ 本批无 `rules-6` 变更档（超出本叶文件范围）——请主线程在 f34 ledger/变更档登记。
