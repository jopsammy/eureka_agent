# P1 · f48 代码级叶 结果汇总（A 通道 vitest + cargo + 静态审计）

- 角色：f48「红队 + 孤儿/泄露验证」组 P1 代码级叶（只读；未 spawn/kill/改产品代码）
- 生成时间：见各 log 内 Start/ELAPSED；数据为实测原始输出。

## Task A · 主进程 vitest（pnpm exec vitest run --project main, GREEN 模式）
RC 全部 = 0；14/14 文件 PASS；合计 134 passed / 15 skipped / 0 failed。

| 文件 | passed | failed | skipped | 批 |
|---|---|---|---|---|
| EurekaBackendHealthService.test.ts | 23 | 0 | 0 | 1 |
| EurekaInstanceCensus.test.ts | 19 | 0 | 1 | 1 |
| EurekaExitOrchestrator.test.ts | 16 | 0 | 1 | 1 |
| EurekaExitConfirmService.test.ts | 7 | 0 | 0 | 1 |
| EurekaWindowRegistry.test.ts | 9 | 0 | 1 | 1 |
| EurekaWindowRegistry.showAllNarrow.test.ts | 5 | 0 | 2 | 2 |
| TrayService.eureka.test.ts | 12 | 0 | 3 | 2 |
| TrayService.hideWiring.test.ts | 4 | 0 | 1 | 2 |
| TrayService.expandWiring.test.ts | 2 | 0 | 1 | 2 |
| EurekaLifecycleBootstrap.test.ts | 8 | 0 | 1 | 2 |
| EurekaLifecycleBootstrap.w41.test.ts | 7 | 0 | 1 | 3 |
| EurekaControlEndpoint.test.ts | 14 | 0 | 1 | 3 |
| preload.eureka.test.ts | 3 | 0 | 1 | 3 |
| EurekaTuiLauncher.w41.test.ts | 5 | 0 | 1 | 3 |

每批日志：vitest_batch1.log / vitest_batch2.log / vitest_batch3.log（批 RC=0/0/0）。

## Task B · module16 cargo test --quiet
- 461 tests: **459 passed / 1 failed / 1 ignored / 0 measured / 0 filtered**. RC=101（因单失败）。
- 唯一失败：`ui::cjk::tests::layout_chrome_avoids_ambiguous_width_glyphs`（panic: `layout.rs still contains ambiguous-width U+2192 '→'`）——**既有 cjk 歧义宽度问题，与本批无关**。
- 无 TIMEOUT、无 BLOCKED；日志：cargo_test.log。

## Task C · P3(g) 静态「无按名 kill」审计
- 扫描 51 文件（11 具名 f48 文件 + start_dev.py + module16/src 递归）。
- 8 原始命中，**全部良性、非 kill 执行路径**：
  - EurekaExitOrchestrator.ts:118-124 = `NAME_KILL_PATTERNS` 守卫自身的正则定义（用于拒绝，不是调用）；
  - index.ts:590 = 注释里的 `killAll`（PTY 清理描述）。
- 结论：无真实按名 kill 兜底 → PASS。日志：p3g_static_kill_audit.log（含 CLASSIFICATION 段）。

## Task D · P3(e) stale-state 单元覆盖
- 结论：**部分覆盖（PARTIAL）**。
- 覆盖：`② self∉alive → multi`（EurekaInstanceCensus.test.ts:76-88）钉住 self PID 死→不 single→共享面不杀；身份校验 fail-safe 已覆盖。
- 缺口：生产 `probeShell` ESRCH→dead 分支未被直测（仅注入夹具）；无 dead-only stale 直测。live 侧由 lead 用临时 state 覆盖。
- 证据：P3/p3e_stale_state_unit.md。

## Task E · P3(f) 4096 legacy absent
- 结论：**PASS**。orchestrator:228-241 缺 disposeOwned → blockedReasons 记 BLOCKED、无 target、无按名兜底（assertNoNameKill:277/343）。
- 覆盖：`single+shared 但 4096 使用且无 disposeOwned → 4096 路径 blocked，且无按名兜底 target`（test.ts:208-225）+ disposeOwned 可用正例（227-241）。
- 证据：P3/p3f_4096_absent_static.md。
