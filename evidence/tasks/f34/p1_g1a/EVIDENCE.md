# F34 · B2 · G1a 证据索引（2026-10-20）

范围：K-4 主体（run-state + prompt）+ K-3a + K-11。未闭合，等待主线程/GN-004 裁决。

## 1. 改动文件（仅本组允许面）

- `opencode/packages/opencode/src/session/run-state.ts`（K-4 原因寄存器）
- `opencode/packages/opencode/src/session/prompt.ts`（K-4 签名 + 中断分支）
- `opencode/packages/opencode/src/tool/task.ts`（K-3a + K-11）
- `opencode/packages/opencode/test/tool/task.test.ts`
- `opencode/packages/opencode/test/session/prompt.test.ts`

## 2. RED（改前 / 反事实两跑）

| 文件 | 结论 |
|---|---|
| `red_task.log` | 改前：20 pass / **4 fail** / 75 expect。4 条新用例分别暴露：`Task cancelled` 旧文本、缺 job 假完成、`hangWindowMs` 缺失、非法 `hangWindow` 未被拒。 |
| `red_prompt.log` | 改前：0 pass / **1 fail** / 4 expect（错误文本仍为 `Tool execution failed: Task cancelled`，无结构化 cancelReason）。 |
| `red_counterfactual_register.log` | 反事实断言（期望 `source:"engine"`）：0 pass / **1 fail** — 证明寄存器判据非恒真。 |
| `red_counterfactual_prompt_fallback.log` | 反事实断言（期望 `source:"arbiter"`）：1 pass / **1 fail** — 证明 fallback 判据非恒真。 |
| `red_counterfactual_prompt_explicit.log` | 反事实断言（期望 `source:"engine"`）：0 pass / **1 fail** — 证明显式 reason 判据非恒真。 |

## 3. GREEN（最终态）

| 文件 | 命令 | 结果 |
|---|---|---|
| `green_task.log` | `bun test test/tool/task.test.ts` | **25 pass / 0 fail / 96 expect**（9.37s） |
| `green_prompt_final.log` | `bun test --timeout 30000 test/session/prompt.test.ts -t "cancelReason\|preserves metadata after tool-call transition\|cancel records MessageAbortedError"` | **4 pass / 0 fail / 20 expect** |
| `green_prompt_full_timeout30s.log` | `bun test --timeout 30000 test/session/prompt.test.ts` | **44 pass / 14 skip / 0 fail / 179 expect**（65.91s） |
| `green_core_background.log` | `bun test test/background-job.test.ts`（packages/core） | **7 pass / 0 fail / 415 expect** |
| `u3_abort_signal_reason.log` | `bun -e` AbortSignal.reason 探针 | `abortReasonSupported=true` |

`bun typecheck`（packages/opencode）：**通过**（仅 `$ tsgo --noEmit` 回显，无诊断）。

## 4. 环境注记（非本组改动引起）

- `glob tool keeps instance context during prompt runs` 在默认 5s 超时下偶发超时；单独跑耗时约 26.6s（`green_prompt_glob_retry3.log`），`--timeout 30000` 全绿。该用例与本组改动无文件交集，判为环境/时长波动。
- `green_prompt_full.log` 为默认 5s 超时下的失败跑（仅上述 glob 用例超时），保留以证明判据区分力；最终态以 `green_prompt_full_timeout30s.log` 为准。
