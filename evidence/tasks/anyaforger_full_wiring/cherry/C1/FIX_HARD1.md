# C1 返修记录 · HARD-1（renderer R-A12 双镜像解析器兼容）

> 日期：2026-12-15（Asia/Shanghai）
> 范围：仅 C1 写面 `cherry-studio-v1.9/src/main/services/agents/services/channels/subagentState.ts`；未写 renderer/其他模块/public/活栈。
> 依据：`test_reports/anyaforger_full_wiring/verify.md` HARD-1；`renderer/src/services/subagent/__tests__/stateIdempotency.redteam.test.ts:300-398`（`parseMainMapMadoka` 文本解析器）。

## 根因

C1 将主镜像 `mapMadokaStatus` 的 `case 'interrupted':` 改为块语法 `case 'interrupted': { ... }` 以支持可选 `terminalResumable` 三态。renderer 既有双镜像回归测试 R-A12 的文本解析器 `parseMainMapMadoka()` 仅识别：

- `^case '([^']+)':$`（行尾必须就是 `:`，不含 `{`）；
- 紧随的 `^return {` / `^return null` 作为该组的单参冻结映射。

块语法导致 `interrupted` token 未被登记（主镜像缺 token=interrupted），V1 复跑 `U1A_RENDERER_REG`（13 文件）由 31 passed 的既有基线变为 244 passed / 1 failed。语义本身正确，属语法兼容缺口。

## 修复（主镜像侧，不触 renderer）

- 恢复 `case 'interrupted':` 顶格单行（无块 `{`），并让单参路径保持解析器可识别的首条 `return { to: 'cancelled' }`；
- canonical `terminalResumable === true | null` 的可续/不可判定等待分支改经**模块级 helper** `interruptedResumableWaitStatus()` 返回 `{ to: 'blocked' }`（helper 的 `return` 不在 `mapMadokaStatus` 体内，解析器不会将其误记为单参表）；
- 语义保持：单参 → `cancelled`；`{terminalResumable:true|null}` → `blocked`；`false` → `cancelled`；`failed/execution_failed` 边界不变；
- renderer 未改（无需 U1a 协同；如后续 U1a 要扩展 renderer 可选第二参，可沿用同一 helper/语法模式保持双镜像）。

## 独立复跑（经 Python subprocess 调 node.exe；无窗旗标；runner 内建 timeout / RSS≤1GB / avail≥6144MB）

| 复跑 | 命令要点 | 结果 | 日志 |
|---|---|---|---|
| 失败测试（renderer R-A12 所在文件） | `node node_modules/vitest/vitest.mjs run --reporter=verbose --project renderer --maxWorkers=1 src/renderer/src/services/subagent/__tests__/stateIdempotency.redteam.test.ts` | rc=0 · **1 file / 31 passed** | `FIX_HARD1/renderer_stateIdempotency.rerun.log` |
| 13 文件 RENDERER 回归（`U1A_RENDERER_REG` 同名清单，见 `runs/node_cases.json`） | 同上 `--project renderer --maxWorkers=1` + 13 files（canonicalTerminal×2 / delegationRunningIdempotency / Fva1B1ReconcileUnknown / stateIdempotency.redteam / SubagentCallbacks.p0cancelled / SubagentIdempotency / SubagentResumedRun / subagentState / subagentTerminal / terminalFacts×3） | rc=0 · **13 files / 245 passed**（原 244+1 失败已转绿） | `FIX_HARD1/U1A_RENDERER_REG_13files.rerun.log` |
| C1 套件（`C1_BG3_BG4` 8 文件：BG-3 6 + BG-4 canonicalAxes/alignment） | `--project main --maxWorkers=1 --reporter=verbose` + 8 files | rc=0 · **8 files / 92 passed** | `FIX_HARD1/C1_BG3_BG4.rerun.log` |
| `tsgo --noEmit -p tsconfig.node.json --composite false` | node `@typescript/native-preview/bin/tsgo.js` | rc=2 · 既有 18 条错误，`subagentState` **0 命中**（无新增） | `FIX_HARD1/tsc_node_rerun.log` |

资源：单次最大单进程 RSS ≤408MB、min avail ≥7537MB、max tree ≤652MB；总耗时 2.6s / 18.0s / 18.5s / 2.9s（均 ≤5min）。

## 文件与哈希

- 改：`cherry-studio-v1.9/src/main/services/agents/services/channels/subagentState.ts`
  - 修复前 sha256：`7fe6c2329e7281e6315e74a9c47187f06d722b5337ff7ba8119ba1cf6f39eebf`（快照 `FIX_HARD1/subagentState.before.ts`）
  - 修复后 sha256：`1921620d7afbd9900aee9fcae95b8bd68a5ab2f6ee3db3920982da72e1f92a42`
- 未改：renderer 任何文件、其他模块、public、`.eureka`、A 组 token 文件、活栈/核/桥。
- 越界需求：无。U1a 无需为本次 HARD-1 修改 renderer 测试解析器；若 U1a 后续要扩展 renderer 侧 `mapMadokaStatus` 可选第二参，建议保持同一 `case 'x':` 单行 + helper 模式以兼容解析器。
