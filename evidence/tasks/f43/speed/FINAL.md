# f43 S4 终局启动阻塞修复与干净统计 · FINAL

> 日期：2026-12-02 · 执行：f43 S4 终局收口中层组 lead（G0 / popper-sword-coding / X4 已显式召回）
> 变更档：`.trae/documents/20261202_模块0_f43终局启动阻塞修复与干净统计.md`
> 判据：FC3/FC4（S 分支）；目标口径 = V2 人类裁决（warm p50≤20s / p95≤25s；cold p50≤24s / p95≤31s）
> 纪律：四值 PASS/FAIL/BLOCKED/UNDECIDABLE；不把污染写成更快/更慢；不绕过适配器 RSS 门；不按名/端口模糊杀。

## 〇、结论先行（如实）

1. **阻塞 1（delegation backfill 移出冷启动关键路径）：已实现并单测红先证。** 三锚（冷启动定时器/核就绪/GES 重连）统一经 memoized「首屏可交互+空闲」gate（生产门 = 主窗口 `did-finish-load` + 空闲余量，兜底 120s，fail-open）。热扫路径不动；既有 delegation 功能不丢。
2. **阻塞 2（mid-startup Vite reload）：前提证伪，未改代码。** +75.6s 的 `page reload textCallbacks.ts` 与 `textCallbacks.ts` 磁盘 mtime **秒级同点**（17:44:20），受控复现一致，全量日志零 `new dependencies optimized` → 是**并发源码编辑触发的 HMR full reload**，非 lazy 依赖延迟发现。干净窗口启动零 reload；HMR 实测正常。故不加投机 `optimizeDeps.include`。
3. **测量：cold 干净成立；warm 不可判（污染）。** cold n=21 全 PASS，p50 **49.07s**/p95 **62.5s**（与基线无显著差异）；warm n=21 因**主进程事件循环被 ~120s 阻塞**（kernel-mirror 重放 + `F20-MIRROR-DIAG` 逐会话刷屏 + 累积大量会话）导致基于主进程日志的 `renderer_interactive` 信号被延迟——**renderer 探针自测 elapsedMs≈3031ms（首屏约 3s 即交互）**，但日志到 +124s 才落。消融 `EUREKA_SUBAGENT_DELEGATION=0` 仍 111–124s，证明**非阻塞 1 改动**。
4. **是否达到 ≤20s：warm 目标不可判定（不是「已达」也不是「代码变慢」）；cold 目标未达（49/62.5s，瓶颈 = 自有核/桥/api 冷启）。** 不凑数。

## 一、改动文件（授权写面内，8 cherry 内 2 个）

| 文件 | 改动 |
|---|---|
| `cherry.../EurekaAgentService.ts` | `DelegationBackfillDeps.waitForInteractiveIdle?`；生产 gate `createProductionInteractiveIdleGate`（动态 `import('electron')`，`did-finish-load` 主导，兜底 120s，异常放行）；三锚经 memoized gate；生产接线。 |
| `cherry.../__tests__/EurekaAgentService.delegationBackfill.test.ts` | 新增 `R-GATE`（主红锚）/`G-GATE-FUNC`/`G-GATE-FAILOPEN`。 |
| `cherry.../electron.vite.config.ts` | **未改**（阻塞 2 前提证伪；避免投机 include）。 |

单测红先证：旧实现 `expected "spy" to not be called... been called 1 times`（红）；实现后**17 passed**（lead 独立复跑同结果）。

## 二、统计（n≥21，同口径 `measure_startup.py`；`--selftest` 5/5 既有红先证）

### 2.1 cold（EUREKA_ISOLATION=full，offset 230，自有核/桥/HSG）——**干净成立**

| 指标 | baseline（S1） | 改后（S4） |
|---|---:|---:|
| n(PASS) | 21 | **21**（0 FAIL/BLOCKED） |
| p50 / p95 | 43902 / 62969 ms | **49073 / 62500 ms** |
| mean / std | 48241 / 9337 | 51098 / 7081 |
| bootstrap 95% CI(median) | [41994, 47440] | **[45620, 57424]** |
| 中位差（改后−基线） | — | **+4602ms，95% CI [−1370, 13598]（含 0 → 无显著差异）** |
| 最大三阶段中位 | api 13285 / bridge 13271 / vite 6486 | **bridge 14533 / api 13714 / vite 7290** |

- 判读：cold 与基线**统计等价**（CI 含 0），无回退。**cold 目标 ≤24/≤31s 未达**：瓶颈是**自有核/桥/api 冷启（§14.5s+13.7s）**，属基建面，非本轮两阻塞。
- offset 230 已领用/释放登记 `test_reports/instances/OFFSET_REGISTRY.md`；共享核 23336(25248)/桥 8770(26840) 全程未触。

### 2.2 warm（共享核/桥，dev-default）——**UNDECIDABLE（主进程阻塞污染）**

| 指标 | baseline（S1） | 改后（S4，污染） |
|---|---:|---:|
| n(PASS) | 21 | 18（3 例 renderer_not_ok fail/missing） |
| wall p50 / p95 | 39316 / 49035 ms | 119939 / 180061 ms |
| bootstrap CI(median) | [37387, 40196] | [109109, 129108] |
| renderer 阶段中位 | 21939 ms | 94499 ms（**但探针自测≈3031ms**） |

- **不可读作「变慢」**：`module-top` 探针载荷 `elapsedMs≈3031`（renderer 首屏约 3s 即交互），但主进程把该日志写到 stdout 时已是 **+124s** ⇒ 墙钟慢来自**主进程事件循环阻塞**，非渲染层。消融 `EUREKA_SUBAGENT_DELEGATION=0`=124/111s 证明非阻塞 1。
- 期间无 `page reload`/`new dependencies optimized`（排除阻塞 2 复发）。⇒ warm 目标判定 **UNDECIDABLE**，不作「未达」的产品红，也不作「已达」的假绿。

## 三、两个阻塞消除判定

| 阻塞 | 判定 | 依据 |
|---|---|---|
| 1 backfill 关键路径 | **消除（回填不再于首屏前触发）** | gate + 单测红先证 17/17；回填在 `did-finish-load` 后、失败 fail-open。**注**：观测到的 +86.7s 是该 gate 之外的主进程阻塞症状，见 §四。 |
| 2 mid-startup Vite reload | **前提不成立（非代码阻塞）** | mtime 秒级同点 + 受控复现 + 零 optimized；干净启动零 reload；HMR 正常。 |

## 四、剩余瓶颈（诚实，超出本轮两处指定阻塞）

1. **主进程启动事件循环阻塞 ~120s（warm，最大）**：`kernel mirror list: v2 /api/session unavailable → legacy /session?limit`（50 页分页）+ `F20-MIRROR-DIAG evt` 无条件 `logger.info` 逐会话刷屏（`EurekaAgentService.ts:4672+`）+ 累积大量会话 → 主进程被同步/解析阻塞，延迟 `renderer_interactive` 日志通路与主进程响应性。**数据规模相关**（实验累积会话放大）。
2. **环境争用（不可控）**：opencode agent 宿主 + 共享核 23336（多支线会话）+ 期间出现他路 f38b `u0_cui_producer`（孤儿栈，已按 state PID 精确停；非按名/端口）。
3. **cold 自有核/桥/api 冷启 ~14.5s+13.7s**（基建面）。
4. **vite 主进程构建 ~7–10s**（本波未改 config）。

## 五、E2E / 回归 / HMR

- **真实 E2E（W2 器械 `test_f43_real_e2e.py`，经适配器）**：`BLOCKED(resource_rss_high)`——1GB RSS 门在拉起完整 dev 栈（electron≈1.4GB）时阻断；**未用 2048 例外绕过（§4.16 限 renderer-browser/web typecheck，不适用 E2E）**。合法替代证据：本轮 **cold n=21 真机全栈启动**（真实 13 阶段、`renderer_interactive`<`run terminal`、`--stop` 精确释放、共享核/桥存活）+ W2 历史 `e2e_20261202g` PASS 17/17（`test_reports/f43/robustness/W2_evidence.md`）。证据 `test_reports/f43/_runs/e2e_s4*_result.json`。
- **回归**：renderer-browser `SemGuiAgentNavbar.f702` 9/9 + `AgentPage.f21r8f2` 6/6 = **15/15**；renderer `CrossModuleImportGuard` **1/1**；`start_dev.py` `py_compile` OK；delegation 单测 **17/17**。
- **HMR 实测**：改 `.tsx`（AgentPage）→ `[vite] hmr update`（热更新，非整页）；改无 HMR accept 的 `.ts`（textCallbacks）→ `page reload`（即 S3 慢之根因）。临时改动已按 md5 复原。

## 六、证据索引

- 变更档：`.trae/documents/20261202_模块0_f43终局启动阻塞修复与干净统计.md`
- warm：`test_reports/f43/speed/baseline_warm_after.jsonl`、`_warm_after_stats.json`、`_warm_run.log`、`_pilot_warm.jsonl`、`_ablate_nodeleg.jsonl`
- cold：`test_reports/f43/speed/baseline_cold_after.jsonl`、`COLD_AFTER_stats.json`、`_cold_run.log`、`_runs/cold/**`
- 回归：vitest 输出（Navbar/AgentPage/CrossModuleImportGuard）；delegation 17/17
- E2E：`test_reports/f43/_runs/e2e_s4d_result.json`（BLOCKED rss）+ `e2e_20261202g`（历史 PASS）
- offset：`test_reports/instances/OFFSET_REGISTRY.md`（230 领用/释放）

## 七、目标达成汇总（V2 口径）

| 口径 | 目标 | 实测 | 判定 |
|---|---|---|---|
| warm p50 | ≤20s | wall 119.9s（污染；renderer 探针 3s） | **UNDECIDABLE** |
| warm p95 | ≤25s | wall 180.1s（污染） | **UNDECIDABLE** |
| cold p50 | ≤24s | **49.07s** | **未达**（自有核/桥/api 冷启） |
| cold p95 | ≤31s | **62.5s** | **未达** |

> 未放宽阈值、未改判据、未以提前探针制造假绿（诚实首屏探针 `<first-screen-gate>` 保持，红先证覆盖长任务/空白/dead shell）。
