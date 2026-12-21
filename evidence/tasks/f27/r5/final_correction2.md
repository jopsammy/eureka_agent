
## 2026-10-25 真实终止复验（最终）

- 真实动作（当前消费代码）：子会话 `session_1792899339718_9emn5x1xn`，UI 选“方向不对”终止。
- 结果：节点 `cancelled`；HUD 进入终止；`工时` 两次采样不变（00:46）；卡片 `耗时 00:32`；storage 记录真实 `endedAt=2026-10-25T03:36:12.153Z`。
- 修复：终止事实事件覆盖 stale running/unknown；工时 span 用 confirmedAt 冻结；卡片在无 assistant 时用 createdAt→confirmedAt 兜底。
- 证据：`test_reports/f27/r5/terminal_freeze_real_live_final.json`、`archive_detail_live.json`、`orbit_live.json`、`live_after_terminate.txt/.png`。
- 未完成：治理首停腿 live、M1/M2 历史详情完整 live、组级 lead 流程；不冒充已闭合。
- 回归：module12 96；browser 17/194；main 14；U0 10；typecheck/build 0。
