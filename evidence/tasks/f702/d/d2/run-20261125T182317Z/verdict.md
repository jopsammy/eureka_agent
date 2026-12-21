# D2（W4-01 热扫改订阅/增量）· verdict — 四值逐条

> **判定 owner ≠ 实现者 → 整体 `待独立复核`（非产品 PASS 声明）。**
> run = `20261125T182317Z`；证据目录 = `test_reports/f702/d/d2/run-20261125T182317Z/`。
> 判据来源 = 面 `face-checklist` §二 D2 行 + 父 `topology` §八 D2 brief + 任务书 m1–m6。
> 写面 = `cherry-studio-v1.9/.../EurekaAgentService.ts`（T-cherry-main）+ 3 既有测试文件 + 新增 D2 测试 + 本证据目录。**未写 `modules/**` / `public/**` / R15 冻结区**。

## P0 现状量化（改前）

| 指标 | 实测 | 证据 |
|---|---|---|
| 活跃 turn 稳态请求速率 | **1.0 req/s**（`DELEGATION_HOT_WATCH_INTERVAL_MS=1000` + `setInterval(tick)`，EAS 旧 9528/9560） | `p0/static_forensics.md` §cadence |
| 每轮拉取行数 | **200 行/拍**（`/api/session?limit=200` 全首屏，无 `start`/游标） | `p0/static_forensics.md` §hot fetch |
| 首屏 200 行后更新方式 | **整表重拉**（每拍重新拉 200 行首屏，`delegationBackfilledIds` 仅做登记去重，不省请求/字节） | 同上 |
| 空闲（无活跃 turn） | 0 req/s（timer 仅由 `subscribeTurn` 武装；空活跃集自停） | EAS tick 自停逻辑 |
| 低频安全扫不可删理由 | F19 R4c 前科：事件投递腿可淤塞 ~11.6s（核 created 16:41:32.610 → cherry 送达 16:41:44.174）；纯事件驱动会让新子会话登记延迟至淤塞解除 ⇒ **必须保留兜底** | `d/pre/.../d2.md` §5 / EAS 旧 9520-9524 |

## 逐条（四值）

| 判据 | 四值 | 证据（可复算） |
|---|---|---|
| **m1** 空闲/活跃稳态不再 1 req/s | **PASS（机制级）** | 单测 `m1 red->green`：活跃 turn + 无事件 + 3.5s ⇒ **0** 次热扫（改前 RED=3）；`m1 green`：空闲 10s ⇒ **0**。`p3/green_d2_vitest.txt` / RED `p1/red_vitest.txt`。安全扫默认 5s ⇒ 活跃稳态 ≤0.2 req/s（1/5s），空闲 0。 |
| **m2** 活跃回合增量生效（since/游标推进） | **PASS（机制级）** | 单测 `m2`：第二次 `listKernelSessionsHotFromKernel(since)` URL 含 `start=<cursor>`；事件驱动 `session.created` ⇒ 立即 1 次增量热扫。改前 RED：URL 无 `start`、事件 0 次。 |
| **m3** 首屏 200 → 后续增量（非全量重拉） | **PASS（机制级）** | 单测 `m3`：首屏 200 行；`start=第 231 新`后仅 **20 行**增量、**1 请求/拍**。改前 RED：忽略 since ⇒ 仍 200 行。 |
| **m4** 低频安全扫仍存在且有上限 | **PASS（机制级）** | 单测 `m4`（安全间隔=2000ms）：2000ms ⇒ 恰 1 次；+500ms（间隔内）⇒ 仍 1 次；+1600ms ⇒ 第 2 次。改前 RED：1000ms 节拍 ⇒ 2000ms 内 2 次。常量 `DELEGATION_HOT_SAFETY_SWEEP_INTERVAL_MS`（默认 5000ms，env `EUREKA_DELEGATION_HOT_SAFETY_MS` 可覆写）。 |
| **m5** D1 回归不回退 | **PASS** | `d1KernelBaseUrl` 7/7 + `r17Fix` 11/11（`p3/regression_d1_r17_vitest.txt`）；5 消费点同源（8194/9918/9954/10019/10035 全经 `requireKernelMirrorBaseUrl()`，定义 9760）+ 计数器在位；无新增 4096 暗路。`p4/changed_regions.txt` / `p4/integrity.md`。 |
| **m6** live 腿（真栈观测 req/s） | **BLOCKED(kernel_window)** | 本叶无分配 live 窗口，未起真栈观测。静态/单测子结构（m1–m5）已执行通过。 |

## 正式机测入口（adapter）口径 — 诚实登记

- 门 A（通道 A 机械化）正式执行经 `test_reports/_harness/test_entry_adapter.py`（`p2/adapter_green2/`）。
- 结果：`BLOCKED(resource_rss_high)`——vitest main boot 子进程 RSS 峰值 **1200.164MB > 1024MB 默认门**（`p2/adapter_green2/01_run_vitest_main.py/resources.json`）。
- §4.16 `--rss-limit-mb 2048` 永久例外**仅限 cherry renderer-browser / web typecheck**，**不含 main 单测**；本叶**不自提门**。
- 故 adapter 正式证据口径 = **`UNDECIDABLE(entry_not_applicable: rss_gate_1gb < vitest_main_boot_1200mb)`**，附单测原始输出。**不写 adapter PASS。**

## 结论（不夸大）
- **机制级（静态 + 单测）= PASS**：m1–m5 全绿；红先证两跑成立（RED 5 fail / 1 pass → GREEN 6 pass）。
- **live 腿 = `BLOCKED(kernel_window)`**；adapter 正式入口 `UNDECIDABLE(entry_not_applicable)`。
- **整体 = `待独立复核`**（判定 owner ≠ 实现者）。**不宣称产品全绿。**

## 残余 / 依赖提示
- **D3（看门狗证据源）**：`fetchKernelSessionFromKernel`（现 10034）保持 fail-closed（resolver 抛→try 捕获→null）**未改**，D3 切 `/state` 时沿用。
- **≤2s SLA 口径变化（如实登记）**：原 1Hz 固定节拍保证活跃 turn 期 ≤2s 检出；D2 改为「事件驱动（通常更快）+ 5s 兜底安全扫」。正常事件路径仍 ≤2s；**事件淤塞窗口内最坏 5s**（原 11.6s 淤塞下原 1Hz 也要等淤塞解除才见事件，但直连探针可绕淤塞——现由 5s 安全扫兜住，比纯事件好、比 1Hz 慢）。此为「降 1req/s」与「淤塞窗口检出延迟」的显式权衡，建议独立复核确认可接受或调 `EUREKA_DELEGATION_HOT_SAFETY_MS`。
- **事件触发范围**= `session.created`（新子会话信号）；`session.updated` 未作事件触发（避免高频更新放量），漏收由安全扫兜底。
