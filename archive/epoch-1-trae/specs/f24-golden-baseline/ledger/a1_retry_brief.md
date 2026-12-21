# GB-A1 残余重试叶 · 执行 brief（14 BLOCKED → 重跑）

> **角色**：f24-golden-baseline · GB-A1 残余重试叶（静态；不跑 live）。
> **日期**：2026-11-07｜**写面**：`test_reports/f24gb/channelA/static/retry/**` + 本文件。
> **唯一入口**：一切正式执行经 `test_reports/_harness/test_entry_adapter.py`（F40）。未直跑 vitest/tsgo 作为证据；它们仅作 `--script` / `--script-arg` 载荷。
> **未写 `test_reports/f24/**`**；本轮全部证据只落 `f24gb/.../retry/`。未触碰共享核 4096 / 桥 8770 / dev 实例。
> **不宣称 A1 / GB1 / C-GB-1 闭合。**

---

## 0. 结论（六值，14 个原 BLOCKED 案）

| 值 | 计数 | 案 |
|---|---:|---|
| PASS | 9 | L0-c-m10-depDag · L0-d-m9-asserts · L0-d-cherry-mock · L1-b-1 · L1-c-1 · L1-d-1 · L1-f-2 · L2-c-2 · L2-d-1 |
| FAIL | 4 | L0-e-node（基线红 R7）· L0-e-web（基线红 R8）· L1-e-1（1 文件/6 测试，**非 R9 白名单**）· R0/Fva-6tests（R9 known-red） |
| BLOCKED | 1 | L1-g（partial：135 文件中 131 观测 = 129 PASS + 4 known-red FAIL；**2 文件在 1536 单文件仍超**） |
| UNDECIDABLE | 0 | — |
| STALL | 0 | — |
| TIMEOUT | 0 | — |

- **数字链**：`retry/numbers_a1_retry.json`（另写，**未改** `numbers_a1.json`）｜逐案机读：`retry/results.json`。
- **原 14 BLOCKED 中 13 个已降为非 BLOCKED**（9 PASS + 4 FAIL），1 个（L1-g）降为**部分观测的 BLOCKED**（仅 2/135 文件残余）。
- **`BLOCKED` 未被改写成 PASS**；每个 PASS 均由 inner `exit=0` + vitest 计数行复核。

---

## 1. 资源门与手法（合法降内存）

- 默认 `--rss-limit-mb 1024`。
- **1536 例外**仅用于 cherry renderer-browser / web typecheck，命令带 `--rss-limit-mb 1536 --approval-ref USER-20261107-RSS-1536`；未用于其它项目。
- 手法（**均不删测试 / 不改断言 / 不降覆盖率**）：
  - vitest：`--maxWorkers=1 --minWorkers=1 --no-file-parallelism`（+ `NODE_OPTIONS=--max-old-space-size=768`）。
  - 大项目**逐片 `--shard=i/4`**（并集 = 全量，覆盖率不变）：L1-c-1、L1-e-1。命令变更已在 §2 标注。
  - tsgo：直接调原生 `tsgo.exe`（去掉 node 包装层）+ `--singleThreaded` + `GOMEMLIMIT=800MiB`（node 腿）；web 腿用 1536 例外 + `--singleThreaded`。
  - renderer-browser：`--maxWorkers=1`、`NODE_OPTIONS=768`、必要时 1536 例外；重文件单文件串行。
- 所有运行 case≤120 / whole≤300，超 120 用 `--approved-overrun --approval-ref GB-A1RETRY-20261107-MEM`；`--stall-s 0`（f13 缓冲输出，沿用上叶 D-T2 口径）；适配器代码级墙执行、finally 清理。

---

## 2. 逐案：原状态 → 新状态 / 命令 / peak RSS / 覆盖面 / 残余

> peak = 适配器 `resources.json` 的 `child_rss_mb_max`（不含适配器自身 ~27.5MB）。

| # | 案 | 原 → 新 | 实际命令（要点） | peak RSS(MB) | 覆盖面不变? | 残余/归因 |
|---|---|---|---|---|---:|---|---|
| 1 | L0-c-m10-depDag | BLOCKED→**PASS** | `f13 module --dir 模块10 run src/shared/__tests__/depDag.assert.test.ts --maxWorkers=1 --minWorkers=1 --no-file-parallelism` | 299.5 | 是 | 5/5 tests pass |
| 2 | L0-d-m9-asserts | BLOCKED→**PASS** | 同上，模块9 `entryLineCount/frameOutlet` | 273.6 | 是 | 2 files / 4 tests pass |
| 3 | L0-d-cherry-mock | BLOCKED→**PASS** | `f13 vitest run --project main transitiveElectronMockGuard.test.ts …` | 700.5 | 是 | 2/2 tests pass |
| 4 | L0-e-node | BLOCKED→**FAIL** | 原生 `tsgo.exe --noEmit -p tsconfig.node.json --composite false --singleThreaded`（GOMEMLIMIT=800MiB） | 975.0 | 是（同一 tsgo/同一 tsconfig） | **基线红 R7**：`TS18046 @ EurekaAgentService.R9BusContract.test.ts(140,26)`；由“不可观测”变为“可观测并复现” |
| 5 | L0-e-web | BLOCKED→**FAIL** | `tsgo.exe --noEmit -p tsconfig.web.json … --singleThreaded`（**1536 例外**） | 1363.6 | 是 | **基线红 R8**：`TS2305 @ R2C1DetailSafe.r2c1.test.tsx(17,10/28)` ISO_DEPTH_FACTOR/ISO_SLOT_FACTOR |
| 6 | L1-b-1 (m8) | BLOCKED→**PASS** | `f13 module --dir 模块8 run --maxWorkers=1 --minWorkers=1 --no-file-parallelism` | 597.4 | 是 | 50 files / 339 tests pass |
| 7 | L1-c-1 (m9) | BLOCKED→**PASS** | `f13 module --dir 模块9 run --shard=i/4 --maxWorkers=1 …`（i=1..4） | 658.6(max) | 是（4 片并集=32 files） | 32 files：45+42+81+35 tests pass；sl4 约 290s（慢测试，仍 ≤300 墙） |
| 8 | L1-d-1 (m10) | BLOCKED→**PASS** | `f13 module --dir 模块10 run --maxWorkers=1 …` | 338.5 | 是 | 36 files / 423 tests pass |
| 9 | L1-e-1 (cherry main) | BLOCKED→**FAIL** | `f13 vitest run --project main --shard=i/4 --silent --maxWorkers=1 …` | 881.8(max) | 是（4 片并集=197 files） | **1 文件/6 测试失败**：`EurekaAgentService.f27ClusterActions.test.ts`（f27 WP-D 终止 affected 断言）。**不在 R9 白名单**；f24 基线失败文件不同且为 186 files（此为 197 files）⇒ 判 **D-T5 测试集漂移 + 未归因产品红候选**，owner = f27 test / 模块0 |
| 10 | L1-f-2 (aiCore) | BLOCKED→**PASS** | `f13 vitest run --project aiCore --silent --maxWorkers=1 …` | 495.2 | 是 | 13 files / 380 tests pass |
| 11 | L1-g (renderer-browser) | BLOCKED→**BLOCKED(partial)** | `run_rb_batch.py --file <f>` 逐文件（BATCH=1）+ 1536 例外；重文件串行 | ≤1529 | 是（135 文件全量 BATCH=1） | 129 PASS + 4 FAIL（**恰为 R9 known-red**：R0M13TerminateRecord / R0RedH2Terminate / Fva2B3UnknownRunningEdge / R0RedF4ParentSurface）+ **2 残余 BLOCKED**：`R4Integration.r4.test.tsx`(1517)、`R5VisualFidelity.r5.test.tsx`(1529，含适配器后 >1536)。二者单文件串行仍超 1536 上限 |
| 12 | L2-c-2 (m9+m10 契约) | BLOCKED→**PASS** | 两命令：`f13 module --dir 模块9 run protocol.contract.test.ts …` + 模块10 `registry.contract.test.ts …` | 291.9 | 是（两文件全跑） | m9 41 tests / m10 15 tests pass |
| 13 | L2-d-1 (cherry main ×4) | BLOCKED→**PASS** | `f13 vitest run --project main --silent --maxWorkers=1 <4 files> …` | 707.8 | 是 | 4 files / 72 tests pass |
| 14 | R0/Fva-6tests | BLOCKED→**FAIL** | `f13 vitest --project renderer-browser --run <4 files> --maxWorkers=1 …` | 857.9 | 是 | 4 files / 32 tests：**6 failed + 26 passed** = R9 known-red 设计预期；未强行改绿 |

---

## 3. 器械自检与两处仪器缺陷（诚实披露）

1. **D-T2-1（f13 退出码恒 0）**：`test_reports/f13_run_suite.py` 从不 `sys.exit(rc)`，故经它包装的运行，**适配器一律读成 `PASS`**。本轮已用 inner `exit=<n>` 行 + vitest `Test Files/Tests` 计数**逐案复核并纠正**（例：`R0/Fva` inner=1 → 纠正为 FAIL；`L1-e-1-s1` inner=1 → 纠正为 FAIL）。**若只看适配器 summary，13 个案的 PASS 会含假绿**——已全部纠正，未据此写 PASS。
2. **D-T2-2（列表 BOM）**：早期“多文件批量”清单由 PowerShell `Set-Content -Encoding UTF8` 写入带 BOM，vitest 将首行当作无匹配文件（`No test files found`），导致每批漏跑 1 文件且批量内存不稳。**已改用无 BOM 的逐文件 `--file` 模式**（`run_rb_batch.py --file`），L1-g 最终以 135 个单文件 case 全量覆盖；批量中间结果不采信。
3. **D-T4 观察**：renderer-browser 在 `--parallel 4/3` 下内存更高（并发浏览器）；重文件**串行**可把 9 个超限单文件中的 7 个从 BLOCKED 救回 PASS，仅剩 2 个真超限。
4. **写入副作用**：renderer-browser 失败用例按 vitest 配置在 `cherry-studio-v1.9/src/**/__screenshots__/` 生成失败截图（测试产物，非本轮源码改动）。如实披露，未清理（清理属删除动作，需授权）。

---

## 4. 证据路径

- 机读汇总：`test_reports/f24gb/channelA/static/retry/results.json`
- 数字链（另写，原文件未动）：`test_reports/f24gb/channelA/static/retry/numbers_a1_retry.json`
- 聚合脚本（可复算）：`retry/aggregate_retry.py`
- 逐案 10 件证据：`retry/evidence/<run>/<case>/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}.json|log` + run 级 `summary.json`
- 全量 vitest 文本：`retry/logs/<case>.txt`
- L1-g 全量清单：`retry/rb1_*.txt`（逐文件）+ `static/L1_gb/L1-g_precheck.txt`（135 行源清单）

---

## 5. 未闭合 / 残余（显式）

- **L1-g 残余 2 文件 BLOCKED**：`R4Integration.r4.test.tsx`、`R5VisualFidelity.r5.test.tsx`——单文件串行仍 >1536（含适配器），已达 spec 允许的最高 1536 天花板，非本轮可再降；需人类决定（更高例外 / 归 owner / 接受残余）。
- **L1-e-1 FAIL（6 测试）**：`EurekaAgentService.f27ClusterActions.test.ts` 不在 R9 known-red 白名单；需 f27 test / 模块0 owner 归因（产品实现 or 测试漂移）。
- **L0-e-node / L0-e-web FAIL**：均为**既有基线红**（R7/R8），本轮把“不可观测”变为“可观测复现”，**不是新红**；按 V-GB-2 由 owner 决定修或接受。
- **不宣称 A1 / GB1 / C-GB-1 闭合**；`C-GB-1` 仍需 A2 live + 人类裁决。
