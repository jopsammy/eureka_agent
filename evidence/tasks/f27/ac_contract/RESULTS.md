# A/C s0601 1.1.0 执行证据（2026-10-21）

## 契约

- `public/schema/subagent/subagent_state.schema.json` 1.0.0 → 1.1.0（MINOR）
- 新增 `evidenceKinds` = [action_receipt, cancel_reason]
- 新增受控转移：`succeeded | failed | cancelled → failed`（仅携带 evidence）
- 登记：`public/schema/subagent/CHANGELOG.md` 2026-10-21 条目

## 测试（本机实跑）

| 命令 | 结果 |
|---|---|
| `pytest modules/模块0_核适配层/test_u0_subagent_state.py modules/模块0_核适配层/test_u0_task_subagent_synthesizer.py -q` | **48 passed**（state 27 + synth 21） |
| `vitest --project renderer src/renderer/src/services/subagent/__tests__/subagentState.test.ts` | **41 passed** |
| `vitest --project main src/main/services/agents/services/channels/__tests__/subagentState.main.test.ts` | **11 passed** |
| `vitest --project main src/main/services/agents/services/__tests__/EurekaAgentService.r18j2.test.ts` | **4 passed**（含 M4 correction/cause/parentSessionId） |
| `vitest --project renderer-browser .../SubagentBlockPersistIdempotency.test.ts` | **8 passed**（含 correction / UNKNOWN normal finish） |
| `vitest --project renderer-browser .../subagentTerminal.test.ts` | **18 passed** |
| `vitest --project renderer-browser .../useClusterTreeActions.test.tsx` | **10 passed** |
| `npm run typecheck:web` / `typecheck:node` | **0 / 0** |

## 关键行为

- A：cancelReason 先于/后于 idle、父形 metadata 子 id、no-busy idle、engine vs human、预结算 succeeded/cancelled 的 finish status 完整映射。
- C：终态→failed 仅凭 action_receipt/cancel_reason；`lastEvidence` 含 priorState，audit 有界 16；动作收据去 `remove`。
- 无证据终态→failed 默认 fail-loud；`subagentTerminal` / `delegationAbort` 显式 `allowTerminalNoop`。

## GN-004

- 终审 task_id：`ses_ea0b28cd0ffebVZVESYwIIyBHQ`
- 结论：**CAUTION-PASS**（A/C 契约化本体通过；两项 P0 通过）
- 残余：subtree 后代动作收据、action receipt 不纠正 DONE 块、桥重启丢 birth、真实 UI/桥、F4/F6/F34、s0601 账本。
- **f27 / W1-β 仍不闭合。**
