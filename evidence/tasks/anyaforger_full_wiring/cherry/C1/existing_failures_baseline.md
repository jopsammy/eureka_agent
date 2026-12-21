# C1 既有失败基线登记（非 C1 改动面）

- 生成时间：2026-12-15
- 日志：`tests_eureka_service_suite.log` / `tsc_node_post.log`

## 1. 全量 EurekaAgentService 套件（88 files：81 passed / 2 skipped / 5 failed；765 tests：750 passed / 9 skipped / 6 failed）

失败 6 tests（均与 C1 改动文件/区段无关，保留为既有基线，未修改这些测试——不在 C1 写面）：

1. `EurekaAgentService.blockOrderChunks.test.ts` → committed fixtures 与当前 `mapToTextStreamPart` 输出 `text-end` 多出 `text` 字段（fixture 漂移；C1 未改 `mapToTextStreamPart`）。
2. `EurekaAgentService.upcProjection.test.ts` → 同上（WRITE_BISIM_CHUNKS fixture）。
3. `EurekaAgentService.d4runningstate.test.ts` → `getAgentSessionHistoryEnvelope` confirmed-empty 响应多出 `kernelSessionId` 字段（C1 未改 history envelope）。
4. `EurekaAgentService.getHistoryEnvelope.test.ts` → 同上（`kernelSessionId`）。
5. `EurekaAgentService.timing.test.ts` → P0-3 停止链映射缺失/异常日志 spy 期望 2/1 次，实测 0 次（C1 未改停止链）。
6. 同上 timing 第二用例。

## 2. tsgo --noEmit -p tsconfig.node.json --composite false（rc=2，18 条既有错误）

- `src/main/apiServer/routes/agents/handlers/sessions.ts`：10 条（Response 类型冲突，既有）。
- `src/main/services/__tests__/BridgeProcessManager.redteam.wave4b.test.ts`：2 条（handlers 类型）。
- `src/main/services/__tests__/BridgeProcessManager.stderrLevel.test.ts`：2 条。
- `src/main/services/agents/services/__tests__/EurekaAgentService.promptModelBinding.test.ts`：1 条（未用变量）。
- `src/main/services/agents/services/channels/__tests__/ChildSessionCoordinator.idempotency.redteam.test.ts`：1 条（未用变量）。
- `src/main/services/blackbox/__tests__/export.test.ts`：1 条（版本字面量）。
- `src/main/services/idepanel/idePanelIpc.ts`：1 条（LogContextData）。

C1 改动/新增文件（`EurekaAgentService.ts`、`ChildSessionCoordinator.ts`、`channels/subagentState.ts`、`EurekaAgentService.canonicalAxes.test.ts`、`BridgeProcessManager.alignment.test.ts`、`phase0WatchdogReclaim.test.ts`、`m17StalledNoDeath.test.ts`）**0 新增 TS 错误**（均未出现在错误清单）。
