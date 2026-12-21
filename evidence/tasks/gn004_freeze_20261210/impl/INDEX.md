# impl INDEX · GN-004 后冻结残修（A 订阅计数 / B 停滞追加式合并）

> 实现叶产出。运行：`python D:\eureka_agent\run_pnpm.py exec vitest run --project <main|renderer|renderer-browser> <files>`。
> 变更档：`.trae/documents/20261210_模块8_GN004后冻结与订阅计数修复.md`。

## 红先证（两跑制，改前/中性化）
- `red_A_refcount.log` — 旧单句柄实现：case①/② 红（单退订后 listener 计数 expected 0 to be 1）。2 failed / 2 passed。
- `red_B_planner.log` — `planStallMerge` 中性化为恒空计划：追加/顺序/陈旧更新/选末条 4 failed。
- `red_B_stall_reconcile.log` — reconcile 未接停滞分支：merge 调用恒 0，用例①/④/⑤ 3 failed。

## 绿（改后）
- `green_A_refcount.log` — 4 passed。
- `green_B_planner_reconcile_guard.log` — planner 8 + reconcile 14（原 9+新 5）+ guard 5 = 27 passed。
- `green_B_final.log` / `green_B_after_typing.log` — 类型对齐后复跑 planner 8 + reconcile 14 = 22 passed。

## 回归
- `regress_sessionStreamIpc_existing.log` — r17d5(2)+f27ClusterActions(15)+arbitration(5) = 22 passed。
- `regress_turnCoalesce.log` — r13d(7)+r15f(4) = 11 passed。
- `regress_snapshotLoop_browser.log` — renderer-browser snapshotLoop 6 passed。
- `regress_component_r15f_browser.log` — AgentSessionMessages.r15f 4 passed（组件挂载回归）。

## 快照
- `pre_edit_snapshot/` — 改前 3 产品文件原样快照（sessionStreamIpc.ts / finalReplyReconcile.ts / AgentSessionMessages.tsx）。

## 验证回修 D1/D2/D3（独立验证叶 VERDICT 后 · 2026-12-10）
- `d1d2d3_red_tsgo_web.log` — D2 红：`AgentSessionMessages.tsx(1037,83): TS2552 Cannot find name 'MessageBlock'`。
- `d1d2d3_red_ledger_and_planner.log` — D1 红（ledger 模块缺失）+ D3 红（⑨ 同 toolId 仍追加 1）。
- `d1d2d3_green_renderer.log` — ledger 4 + planner 10 + reconcile 14 + guard 5 = 33 passed。
- `d1d2d3_green_main.log` — refcount 4 + r17d5 2 + f27 15 + arbitration 5 = 26 passed。
- `d1d2d3_green_browser_r15f.log` — AgentSessionMessages.r15f 4 passed（D1 接线后组件挂载）。
- `d1d2d3_green_tsgo_web.log` — D2 绿：本改动 TS2552 计数 0（余为无关基线错）。

### 回修涉及文件（D1/D2/D3）
- 新增：`cherry-studio-v1.9/src/renderer/src/services/subagent/sessionSubscriptionLedger.ts`
- 新增测试：`.../services/subagent/__tests__/sessionSubscriptionLedger.test.ts`
- 修改：`.../pages/agents/components/AgentSessionMessages.tsx`（订阅配平 + `MessageBlock` type import）
- 修改：`.../services/messageStreaming/liveTurnStallMerge.ts`（tool-call 身份去重守卫）
- 修改测试：`.../services/messageStreaming/__tests__/liveTurnStallMerge.test.ts`（D3 两用例）

## D1 v2 实修（VERDICT_AFTER_FIX 复核失败后 · 2026-12-10）
- `d1fix_red_controller.log` — 红：release() 退化为单次 unsubscribe ⇒ 用例①-⑤ 4 failed。
- `d1fix_green_renderer.log` — 控制器 5 + planner 10 + reconcile 14 + guard 5 = 34 passed。
- `d1fix_green_main.log` — refcount 4 + r17d5 2 + f27 15 + arbitration 5 = 26 passed。
- `d1fix_green_browser_r15f.log` — AgentSessionMessages.r15f 6 passed（原 4 + D1-a/D1-b 2）。
- `d1fix_green_tsgo_web.log` — AgentSessionMessages / sessionSubscriptionLedger 相关 TS 错误 0（余为基线）。

### D1 v2 实际调用链（file:line）
- 组件卸载 → `AgentSessionMessages.tsx:852` `subscriptionController.release()` → 控制器 `release()` 只 drain 一次并按计数逐次调用注入的 `unsubscribe`（`:508-512` 注入 window.api）。
- mount → `:803` `subscribeMount()`；reattach → `:564` `subscribeReattach()`；await 期间取消 → `:515` `releaseIfCancelled(()=>cancelled)`。
