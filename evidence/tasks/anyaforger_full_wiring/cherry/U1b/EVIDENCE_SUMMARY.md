# U1b 证据汇总（anyaforger-full-wiring / Cherry 分支 / 模块12+模块10）

执行时间：2026-12-15 20:59–21:10（Asia/Shanghai）。正式通道 A 适配器复跑归 V1（本叶仅隔离 vitest/tsc，不冒充实测/通道 B）。

## 1. 资源门 / 器械自检

- 所有 node/vitest/tsc 均经 `run_node_task.py`（Python subprocess 调 `node.exe`，`CREATE_NO_WINDOW`，代码级 timeout 180–280s，轮询进程 RSS 上限 1024MB，spawn 前 `avail ≥ 6144MB`）。
- 实测 avail 均在 7844–9421MB；峰值 RSS：vitest module12 720.6MB / module10 169.7MB；tsc 553.3MB / 400.2MB；无超时、无 RSS 违规、无 GUI/活栈启停。

## 2. 既有基线（改前，旧实现）

| 项 | 结果 | 日志 |
|---|---|---|
| 模块12 全量 vitest | 2 failed / 64 passed（66 files；2 failed / 623 passed tests） | `logs/baseline_m12_vitest.log` |
| 模块12 既有失败清单 | `terminalViewFact.test.ts`（1：E1 barrel/K-11）；`isNodeEdgeIncremental.test.tsx`（1：RF-R8 DOM mutation） | 同上 |
| 模块10 全量 vitest | 37 files / 436 tests 全 PASS | `logs/baseline_m10_vitest.log` |
| 模块12 tsc --noEmit | PASS（0 errors） | `logs/baseline_m12_tsc.log` |
| 模块10 tsc --noEmit | PASS（0 errors） | `logs/baseline_m10_tsc.log` |

## 3. 红先证两跑（新增/对齐判据）

| 阶段 | 模块12 | 模块10 |
|---|---|---|
| RED（旧实现 + 新测试） | 4 files failed；22 failed / 20 passed（42） | 5 files failed；15 failed / 77 passed（92） |
| 日志 | `logs/red_m12_vitest.log` | `logs/red_m10_vitest.log` |
| GREEN（实现后，同测试集） | 4 files passed；42 passed（42） | 5 files passed；92 passed（92） |
| 日志 | `logs/green_m12_vitest.log` | `logs/green_m10_vitest.log` |

RED 关键失败（非恒真证据）：模块12 — `expected 'running' to be 'interrupted'`（axes 优先未消费）、`expected undefined to be true/null`（terminalResumable 三态缺失/字段缺失）、`expected 'starting' to be 'unknown'`（unknown 未表达）、`expected undefined to be null`（NodeLifecycle liveness/suspendKind 边界缺失）；模块10 — `mapSessionStatusToCanonicalAxes is not a function`、`FIVE_STATE_CANONICAL_BOUNDARY undefined`、`panelModel.canonical undefined`。

## 4. 最终回归 / tsc

| 项 | 最终结果 | 与基线对比 | 日志 |
|---|---|---|---|
| 模块12 全量 vitest | 2 failed / 66 passed（68 files；2 failed / 644 passed tests；+21 新增通过） | 失败项完全相同 = 基线 2 项，**无新增失败** | `logs/final_m12_vitest.log` |
| 模块10 全量 vitest | 39 files / 453 tests 全 PASS（+2 files / +17 tests） | 无新增失败 | `logs/final_m10_vitest.log` |
| 模块12 tsc --noEmit | PASS（returncode 0） | 基线 PASS，无新增错误 | `logs/final_m12_tsc.log` |
| 模块10 tsc --noEmit | PASS（returncode 0） | 基线 PASS，无新增错误 | `logs/final_m10_tsc.log` |

## 5. 变更文件与 hash

- 改前基线：`hashes_pre.json`、`pre_change_git_status.txt`（模块12/10 为 git 未跟踪目录 → 无 VCS diff，以 sha256 基线替代）。
- 改后逐文件前/后：`hashes_post.json`、`hashes_compare.md`（12 modified + 6 new）。
- 变更档（先写后改码）：`.trae/documents/20261215_模块12_canonical状态消费对齐.md`、`.trae/documents/20261215_模块10_黑盒canonical词汇对齐.md`。
- 映射表：`MAPPING.md`。

## 6. 写面越界自查

实际写入仅限：
- 模块12 生产 3 文件 + 测试 4 文件；
- 模块10 生产 4 文件 + 测试 5 文件；
- 两份变更档；
- 本证据目录 `test_reports/anyaforger_full_wiring/cherry/U1b/**`。
未写 cherry、模块0/模块i/模块17、`public/**`、`.eureka/**`、`current-note.md`、`vitest.config.ts`/`electron.vite.config.ts`/`tsconfig.web.json`；未启停/触碰活 Cherry/活栈；未删减既有对抗用例覆盖（仅增补/对齐断言）。

## 7. 残差 / 未闭合项

1. `modules/模块12_集群树可视化/src/domain/**` 为 f27 独占写面：未取得 owner ack（见 `module12_domain_owner_ack.md`）；已按 topology §三 U1 / BG-4 既有授权仅改 `sessionStatusView.ts` 指明区段推进，未触碰 `domain/index.ts`/`state.ts` 等其它 domain 文件。**建议 group lead 补取 f27 owner 后补 ack**。
2. 模块12 既有 2 项失败（`terminalViewFact.test.ts` E1、`isNodeEdgeIncremental.test.tsx` RF-R8）属改前基线，本叶未修复（非 U1b 写面/职责）。
3. 正式通道 A 适配器取证复跑、通道 B 隔离活测、独立复核均未在本叶执行 → 归 V1/组 lead；本叶**不宣称全局闭合**。
4. 模块10 仅词汇/映射/注释对齐；`blackbox/index.ts`（cherry 主进程）归 U1a；U1b 未触碰。
