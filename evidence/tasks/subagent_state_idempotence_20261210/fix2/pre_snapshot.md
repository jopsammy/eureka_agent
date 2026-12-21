# fix2 修复前快照（round 2：A2 回修 + A3 落地）

> 时刻：2026-12-10 17:1x（开工 ≈17:10；全部 mtime < 开工，无他线并发重启）
> 授权：人类裁决「批准扩展 cherry-write-surface 写面并继续 A3」；另一工作流已全停，我方独占写面。

| 文件 | mtime | sha256(前16) | 本轮计划 |
|---|---|---|---|
| `src/main/services/agents/services/EurekaAgentService.ts` | 2026-12-10 14:16:48 | 37F229CA4817F67A | A2 回修：run 命名空间统一（epoch）+ 新 run 重置 |
| `src/main/services/agents/services/__tests__/EurekaAgentService.terminalFrame.test.ts` | 2026-12-10 14:16:57 | 8E974E9A15C7F554 | 新增 A2 跨源用例（双向 + 新 run） |
| `src/main/services/agents/services/channels/subagentState.ts` | 2026-10-24 02:36:29 | 96C092C9BDED3667 | A3：mapMadokaStatus 补词表（主进程镜像） |
| `src/main/services/agents/services/channels/__tests__/subagentState.main.test.ts` | 2026-10-24 02:34:49 | DFD2AE4B4BBFCC2A | A3：MADOKA_STATUS_TABLE 补行 |
| `src/renderer/src/services/subagent/subagentState.ts` | 2026-11-26 17:36:24 | 3404CFA7CFDA2BDB | A3：mapMadokaStatus 补词表（渲染镜像） |
| `src/renderer/src/services/subagent/__tests__/subagentState.test.ts` | 2026-11-19 17:03:29 | C8585FD3645ADD4A | A3：MADOKA_STATUS_TABLE 补行 |

## 真实 token 来源（只读源码勘察，未重启/未杀进程/未注入实例）

`GET /api/governance/child/{sid}/status` handler = `u0_http_bridge.py:9538 _handle_child_submission_status`
→ `governance_query_by_child_session` (= `u0_governance_consumer.py:2451 query_submission_by_child_session`)
→ 返回 `snapshot["status"]`（**上交/submission 状态**，非核 terminal_reason）。
词表（`u0_governance_consumer.py`）：终态 `_TERMINAL_SUBMISSION_STATUSES={"rejected","execution_succeeded","execution_failed"}`（L2537）；中间态含 `awaiting_human / human_approved / dispatching / executing`（L2325 等）。
契约注释佐证：`packages/shared/agents/types.ts:151`「status 为 Madoka 事务状态（executing / execution_succeeded / execution_failed 等）」。
⇒ **当前端点不返回 `completed/cancelled/interrupted`**（这些是核 terminal_reason，另有 canonical 路径）。故 A3 真正补的是 `human_approved/dispatching/executing→running` + `rejected→cancelled`；任务建议的 kernel 词表作为**防御性映射**一并补并注明依据。
