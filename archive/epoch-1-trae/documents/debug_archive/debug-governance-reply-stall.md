# Debug Session: governance-reply-stall（已闭合归档）

> **归档注记（2026-09-04 根目录 md 归档）**：本文件自工程根目录移入。问题域（Case 4 选「其他」提交自定义拒绝理由后卡片停滞）根因=裁决成功后向同一主会话同步注入合成 tool-result 阻塞 IPC 收尾；修复=`governanceQuestion.ts` 抽离 + `setTimeout(() => emitToolResult(), 0)` 异步闭合，冒烟 22 tests 通过。其所属 S3a 治理链 Case 1-8 已于 2026-08-21 全部通过（见 20260821_模块3_S3aCase8通过_锚点对齐.md），status 滞后未更新。归档保真，原文如下。

- **Status**: [OPEN]（原始记录时点；实际已随 S3a 8 Case 通过闭合，见上注）
- **Issue**: Case 4 在选择“其他”并提交自定义拒绝理由后界面停住，未呈现预期终态。
- **Debug Server**: 待启动。
- **Log File**: `.dbg/trae-debug-log-governance-reply-stall.ndjson`

## Reproduction Steps
1. 在真实 Cherry 会话发起 `governance_submit(wait=true)`。
2. 在治理请示卡选择“其他”，输入拒绝理由并提交。
3. 观察卡片、主线程和工具结果是否继续到 `rejected` 终态。

## Hypotheses & Verification
| ID | Hypothesis | Likelihood | Effort | Evidence |
|----|------------|------------|--------|----------|
| A | 主进程等待桥接 reply，但请求未完成或超时 | High | Low | Pending |
| B | bridge 已持久裁决，但 wait=true 结果未回流到主会话 | High | Medium | Pending |
| C | IPC 返回失败后 renderer 未恢复卡片可操作状态 | Medium | Low | Pending |
| D | 同一会话两次 wait=true 的顺序处理发生竞争 | Medium | Medium | Pending |

## Log Evidence
- `S3a-case4-stall-debug-20260817-01` 的 `wait terminal returned`：`status=rejected, ok=true`。
- 同一事务的 `governance reply succeeded`：bridge `/reply` 已成功。
- 账本与 U1 均写入自定义理由 `影响范围不清晰`。
- 主进程未出现 `governance question resolved`；代码路径显示阻断发生在 `emitToolResult()` 同步注入之前的 IPC 收尾阶段。

## Fix
- 根因：治理请示卡在桥接裁决成功后，向同一主会话同步注入合成 `tool-result`，阻塞了 IPC 收尾，renderer 一直停在提交状态。
- 修复：`resolveGovernanceDecision` / `completeGovernanceQuestion` 抽至独立 `governanceQuestion.ts`；`completeGovernanceQuestion` 先 `await replyImpl`，再 `setTimeout(() => emitToolResult(), 0)` 异步闭合工具调用，使 IPC 回执先行、卡片正常收起。
- 连带修正 `tests/main.setup.ts` 的 `winston-daily-rotate-file` mock 形状（返回 `{ default }`），使 main 测试可收集。

## Verification Conclusion
- Pre-fix：bridge 已返回 `rejected`，但 UI 停住（`emitToolResult` 同步阻塞）。
- 冒烟：Python `test_u0_governance_submission.py` 17 passed；TS `EurekaAgentService.governance.test.ts` 5 passed（含「IPC 回执先于异步工具结果」时序断言）。
- Post-fix：dev 与 bridge 已重启，待用户复验。
