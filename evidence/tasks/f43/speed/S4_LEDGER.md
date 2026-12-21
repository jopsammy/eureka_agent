# f43 S4 终局收口 · 委派台账与结果（证据）

- 日期：2026-12-02
- task_id（逐字）：`ses_dc9758654ffevelWehJQ9Ug4kg`（general）
- 授权：人类精确停 dev-231（已完成：offset 231，停 child 4696 / dev 20424 / HSG 6776；端口 5404/23564/23565/8779 释放；共享核 23336/桥 8770 未触）+ 授权 2 文件（`EurekaAgentService.ts`、`electron.vite.config.ts`）
- 修复：`EurekaAgentService.ts` 新增 `waitForInteractiveIdle` gate，delegation backfill 移出冷启动关键路径；单测红先证 17/17 PASS
- Vite reload 前提证伪：+75.6s reload 与 `textCallbacks.ts` mtime 秒级同点、受控复现、零 optimized；属并发源码编辑触发 HMR full reload，非依赖延迟发现；干净启动零 reload，HMR 正常（.tsx 热更 / .ts 整页）；故未改 `electron.vite.config.ts`
- 冷统计：n=21 PASS，p50 49.07s / p95 62.5s；vs 基线 43.9/62.97，中位差 +4.6s，bootstrap CI [-1370,13598]（含 0 → 无显著差异）；≤24/≤31 未达（自有核/桥/api 冷启 ~14.5/13.7s）
- 暖统计：UNDECIDABLE（污染）；wall p50 119.9s，但 `module-top` 探针自测 ≈3031ms → 主进程事件循环被 ~120s 阻塞；消融 `EUREKA_SUBAGENT_DELEGATION=0` 仍 111–124s ⇒ 非 backfill
- 新发现真实瓶颈：主进程 kernel-mirror 重放 + `F20-MIRROR-DIAG` 无条件 info 刷屏 + 累积会话（`EurekaAgentService.ts:4672+`）造成 warm ~120s 阻塞（本波未修）
- 回归：renderer-browser 15/15、CrossModuleImportGuard 1/1、py_compile OK
- E2E：适配器 BLOCKED(resource_rss_high)（1GB 门，未绕过）；替代 = cold n=21 真机全栈 + W2 历史 PASS 17/17
- 证据：`test_reports/f43/speed/FINAL.md`、`baseline_warm_after.jsonl`、`baseline_cold_after.jsonl`、`COLD_AFTER_stats.json`、`_runs/e2e_s4d_result.json`；变更档 `.trae/documents/20261202_模块0_f43终局启动阻塞修复与干净统计.md`
- 三值：代码修复（backfill）= 已闭合（本波范围）；性能目标 = 未闭合；暖测量 = 当前不可判定（已知新瓶颈）
