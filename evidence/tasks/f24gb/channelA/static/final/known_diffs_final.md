# f24 A1 · 最终 known_diffs（修复后重跑）

> 产出：f24 A1 最终整合重跑叶（2026-11-07）。
> 写面：`test_reports/f24gb/channelA/static/final/**` + `ledger/a1_final_brief.md`。
> 口径：执行判据 = F40 六值（PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT）。**known-red / intentional-red / flake 不等于产品绿；本轮不强行改绿，也不把 BLOCKED 写成 PASS。**
> 机读：`final/numbers_a1_final.json`、`final/reuse_gate.json`。

## 一、仍红项（2 shard 条目，均指向同一 intentional-red 根）

| # | 对象 | 六值 | 计数 | 性质 | owner | 失效条件 |
|---|---|---|---|---|---|---|
| 1 | `Fva2B3UnknownRunningEdge.test.ts` :: `FV-2a` | FAIL（known/intentional） | 4 files/32 tests：30P + 2F | intentional-red：契约 1.2.0 仍无 `unknown→running` 边；`isLegalTransition` 为 false 是**正确的红证据** | 模块4 / 模块0（s0601 契约变更） | s0601 补 `unknown→running` 边并同步镜像/测试后，本项才可转绿 |
| 2 | `Fva2B3UnknownRunningEdge.test.ts` :: `FV-2b` | FAIL（known/intentional） | 同上 | intentional-red：运行层 `ingestMadokaStatus(running)` 自 unknown 为 no-op（`driveTo` 静默 return），是**待修产品的反事实证据**，不是测试缺陷 | 模块4 / 模块0（s0601） | 同 1（契约补边 + 实现/镜像同步） |

> 这两个测试即 **intentional-red 2**。它们同时体现为 `R0/Fva-6tests` shard = FAIL 与 `L1-g` 的 1 个 known-red 文件（同一根因、同一文件）。**不是产品新红**；是"契约未批准前必须保持红"的设计证据。

## 二、由红转绿（B 类修复，已在本轮 R9 重跑确认）

> **重要口径变更（诚实披露）**：任务预期"4 known-red 不变"。实际 **4 条 known-red 中 3 条为 stale-red，已被 B 类最小修转绿**；只有 Fva2B3 的 2 个 intentional 用例仍红。故 L1-g 的 known-red 由 **4 文件降为 1 文件（2 用例）**——这是 B 类修复的**预期结果**，不是回归。

| # | 文件 | 测试 | 原分类 | 现状态 | owner | 失效条件（回溯） |
|---|---|---|---|---|---|---|
| 1 | `R0RedF4ParentSurface.r0red.test.ts` | `R0RED-F4-02` | stale-red | **PASS**（R9 重跑：4/4） | f27/模块0（test 区间） | 若终止链重现父 `/prompt` 则重归因 |
| 2 | `R0M13TerminateRecord.r0m13.test.tsx` | `R0M13RED-H1-01` | stale-red | **PASS**（R9 重跑：14/14） | f27/f34（fixture） | 若 f39 activity-scoped 口径回退则重归因 |
| 3 | `R0RedH2Terminate.r0red.test.tsx` | `C2-03` / `C2-04` | stale-red | **PASS**（R9 重跑：12/12） | f27/f34（fixture） | 同上 |

- R9 重跑证据：`final/evidence/R9/R9-4files/`；日志 `final/logs/R9-4files.txt`（`Test Files 3 passed | 1 failed (4)`，`Tests 30 passed | 2 failed (32)`）。
- 失效条件总述：若 f39 终止语义/affected 口径回退，或 R9 测试夹具再次漂移，上述 3 项须重新归因（不以历史绿替代）。

## 三、BLOCKED 残余（非 shard 级；资源边界）

| 项 | 六值 | 依据 | owner | 失效条件 |
|---|---|---|---|---|
| `typecheck web` **冷构建**（fresh tsbuildinfo） | **BLOCKED**（保留，不写 PASS） | resource_opt A2–A5：活集下限 ~1510.5MB / total 1537.9MB > 1536；GC 无法压缩常驻符号表 | f39 / 资源审批 | 获批 2G 例外，或 f39 明确接受暖增量 cache 口径 |
| `typecheck web` 暖增量（本轮） | PASS | `final/evidence/R8/L0-e-web/`：exit 0，peak child 1068.8MB / total 1096.3MB | f39 | 若 `.tsbuildinfo` 被清理（转冷）或源码变更需全量重检 |

> 本轮 **R8/L0-e-web 与 typecheck web 是同一命令**；item 1 的"R8 修复确认"与 item 4 的"typecheck web 状态"共用该次暖跑，R8 的 TS2305 修复已由 a_fix 的真实检查（7:56，peak 1038MB）与本次暖跑双重确认。

## 四、器械/卫生残余（D-T2/D-T3/D-T4，非产品红）

| 项 | 性质 | 现状 | owner | 失效条件 |
|---|---|---|---|---|
| `L1-a-3/5/6/7/8` adapter exit ≠ pytest 计数 | D-T2（f13 缓冲/merge-exit；`f13_run_suite.py` 恒 exit 0 已纠正为读 inner exit） | 证据计数满绿（101/16/162/572+16Skipped/215），按 counts-bearing PASS 复用并标注 | 测试装置 owner | 装置重写为 native exit 后重取证 |
| `L0-d-pyguards` `WinError 145` | D-T4 flake（Windows tempdir 清理竞态） | 初始 42c/41P+1F；单文件重跑 PASS | f39/f34 test | tempdir 清理加固/隔离后消失 |
| f24 `L0/L0-a.txt`、`L0-b.txt` 被上游 runner 误写 | D-T3（写面未隔离） | 本轮未回写 f24；已登记污染，不作未污染基线 | f39 runner | runner 增 `--outdir` + 写面前置校验后重建 |

## 五、受影响项失效条件（本轮重跑 PASS 的保质期）

| 项 | PASS 依据 | 失效条件 |
|---|---|---|
| L0-a / L2-c-1 | `tests/contract` 114 passed | `schemaVersion` 再推进 / fixture 再漂移 |
| L0-e-node（R7） | tsgo node exit 0，peak 766.8MB | `EurekaAgentService.R9BusContract.test.ts` 重写或类型漂移 |
| L0-e-web / typecheck web（R8） | tsgo web exit 0（暖），peak 1068.8MB | tsbuildinfo 清理（转冷）/ 源码变更需全量重检 |
| L1-a-1 | 282 passed + 14 subtests | 路由表再次 add-only（更新 `_NEW_ROUTES` 与期望总数） |
| L1-e-1 | 43 passed | f27 affected 口径回退 / fixture 再漂移 |
| L1-g（R4/R5） | 6/6、11/11 passed，peak total 1428.4/1434.8MB | renderer 规模增长触发 V8 OOM（回退 320–384 并复跑） |

## 六、复用前置门结果

- **全部门通过**：26/26 未受影响 PASS shard 决策 = `REUSE`（env fingerprint 匹配 + `public/schema` 契约 digest 未变 + 证据新鲜度 ≤6h + 修复写面不交叠）。
- 契约 digest：`0F18FF24968EF1D04D00DF38377D2B19EE71066B0C74A674F06F84A7256335EB`（44 files，max mtime 2026-11-06 21:17，早于全部复用证据时间戳）。
- 门判据红先证：`final/gate_selftest.json`（4 RED 命中 / 3 GREEN 不命中，`all_ok=true`）。
- 详见 `final/reuse_gate.json`。
