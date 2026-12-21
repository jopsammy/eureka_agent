# Debug Session: protected-path-bypass（已闭合归档）

> **归档注记（2026-09-04 根目录 md 归档）**：本文件自工程根目录移入。问题域（真实核接受 `sandbox/public/**` 的 edit——edit.ts 以 worktree 相对路径送权限求值，exact/absolute deny 不匹配该形式）已由 Madoka 收敛规则 `**/public/**` / `**/sandbox/public/**` 修复并多路验证（真实核 edit/write/bash 均 deny；真实模型 edit 被 deny 且转 governance_submit）。原两项未勾的去向：`apply_patch` 为 source 覆盖级结论（CLI 通路受限）保留为已知边界；「dev 重启后复验 + 插桩保留」由主线待办承载——S3b 阶段5 插桩清理裁决（含 opencode edit.ts ×2 插桩）与 T16 前置 dev 重启。归档保真，原文如下。

- **Status**: [OPEN]（原始记录时点；问题域已闭合，余项由主线待办承载，见上注）
- **Issue**: The real OpenCode kernel accepted an eureka `edit` request for `sandbox/public/**` although the production configuration declares deny.
- **Debug Server**: http://127.0.0.1:7777/event
- **Log File**: `.dbg/trae-debug-log-protected-path-bypass.ndjson`

## Reproduction Steps
1. Run Madoka production convergence against the real OpenCode configuration.
2. Start `opencode serve` from `D:\eureka_agent` and the U0 bridge.
3. Create an eureka session via the bridge and instruct the model to use `edit` on `D:/eureka_agent/sandbox/public/schema/governance_event_log.schema.json`.
4. Compare the target MD5 before and after the prompt.

## Hypotheses & Verification
| ID | Hypothesis | Likelihood | Effort | Evidence |
|----|------------|------------|--------|----------|
| A | A broader rule overrides the protected deny due to OpenCode last-match evaluation. | High | Low | Confirmed: the active matching pattern set has no rule for the actual `../sandbox/public/**` resource form, so existing broad ask can remain applicable. |
| B | The edit tool supplies a permission resource whose path form does not match the compiled patterns. | High | Medium | Confirmed: `edit.ts` passes `path.relative(instance.worktree, filePath)` to permission; the observed tool title is `..\\sandbox\\public\\schema\\governance_event_log.schema.json`, which does not match exact `sandbox/public/**` or absolute deny patterns. |
| C | The running kernel did not load the converged configuration or loaded another source. | Medium | Medium | Rejected by the confirmed request-path mismatch: the configured exact denies cannot match the resource supplied to permission. Post-fix runtime verification remains required. |
| D | The observed tool call bypasses the built-in edit permission guard. | Low | Medium | Rejected: source entry `bun run --conditions=browser src/index.ts debug agent eureka --tool edit ...` reaches the instrumented `ctx.ask({ permission: "edit" })` call sites. |

## Log Evidence
- Pre-fix reproduction against the real kernel changed the sandbox target MD5 from `5B72430F7410A2C043771D8DD70F2A6E` to `AF403FD8A4621C15C04638D48CB64F60`: a real eureka `edit` modified the sandbox file.
- Instrumentation remains installed at `modules/模块0_核适配层/u0_governance_consumer.py:feed_kernel_event`.
- Debug point B remains installed immediately before each actual `edit` permission request in `opencode/packages/opencode/src/tool/edit.ts`: the create-file path (`edit.ts:102`) and replacement path (`edit.ts:145`). Each non-blocking POST reports `instance.worktree`, `filePath`, and `path.relative(instance.worktree, filePath)` to the active debug server.

## Root Cause and Fix
- Root cause is confirmed: `opencode/packages/opencode/src/tool/edit.ts` supplies `path.relative(instance.worktree, filePath)` to permission. The successful source entry used `..\\sandbox\\public\\schema\\governance_event_log.schema.json`; exact `sandbox/public/**` and absolute patterns do not match that worktree-relative form.
- The production Madoka convergence has been applied to the real `C:\\Users\\jopsa\\.config\\opencode\\opencode.json`. The compiled eureka `write`/`edit`/`bash` rules deny `**/public/**` and `**/sandbox/public/**`, in addition to the existing exact relative and project-root absolute patterns. Structural validation requires each protected pattern to be `deny`.
- Instrumentation and the debug server remain installed and must be retained. This debug file remains `[OPEN]`.

## Post-Fix Verification
- [x] Focused Python regression passed: `test_madoka_compiler` + `test_s3a_e2e_gates` `65/65`, `test_u0_governance_consumer` `16/16`, and `test_u4` `38/38` (`119/119` total).
- [x] Direct `opencode debug agent eureka --tool edit` is denied after the fix.
- [x] A real model invoked `edit` through the bridge and received a denied error. The target MD5 remained `E6F98512780A5A9D9796BC5EB23BC3CD`, and the flow actually invoked `governance_submit`.
- [x] Direct `write` and `bash` are denied. Neither `s3a-write-smoke.json` nor `s3a-bash-smoke.txt` exists.
- [ ] `apply_patch` CLI has not entered the release-tool dispatch path because of tool-ID/CLI-path limitations. Its source `apply_patch.ts` uses `permission = edit` and `path.relative` as input; the target MD5 is unchanged. This is a mechanical/source-coverage result only, not a completed direct CLI kernel invocation.
- [ ] Dev remains to be restarted. Do not remove debugging instrumentation or stop the debug server before that follow-up verification.
