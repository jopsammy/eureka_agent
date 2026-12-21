# E6 · I8 红先证 + 承重四步证据（blackbox 越权检测器跨 id 空间误报修复）

日期：2026-10-05 · 执行：F16 批 A subagent（E6）· 对端：确定性机制（`detectAnomalies` 检出器 2）

## 0. 缺陷与归因锚（三件套）

- **defect_stack**：修复前 R1/R3 `AssertionError: expected 1 to be +0 // Object.is equality`（`e6_tests_red_prefix.log:52/73`）——断言 0 误报，实测 1 条 `unauthorized_parent_claim`；产品代码位置 = `orchestrator.ts:477`（修复前比较行）。
- **log_line**：真实包 `blackbox_20261004_231408/anomalies.json` 32 条 `unauthorized_parent_claim` 同一 `detectedAtMs=1791126848646` 批量产出；`README.txt:95` 树显示 claim 父核 id 恰为结构父行的核 id。
- **state_snapshot**：before = `{"unknown_form":3,"unauthorized_parent_claim":32}`；after（修复后 dist 重放同包）= `{"unknown_form":3}`；32/32 claim 经树内 `byKernelId` 映射后 = 结构父行（同会话跨空间）。
- **归因论证**：误报由「行 id（`orchestrator.ts:338`）vs 核 id（`:956-957` 无归一）恒不等」确定性产生；三件套共同排除测试自身缺陷（既有单测 296-309 两侧同行空间 ⇒ 从未覆盖核空间，属掩盖而非反证）。

## 1. 两跑制 + 承重四步（全部留证）

| 步 | 代码态 | 操作 | 结果 | 证据 |
|---|---|---|---|---|
| 基线 | 修复前 | 全量 `pnpm test` | 31 文件 / 406 全绿 | `e6_tests_baseline_prefix.log` |
| ① RED（先红） | 修复前 + 新增 R1/R2/R3 | 跑 e57.test.ts | **R1 红、R3 红**（各 1 条误报，`expected 1 to be +0`）、R2 绿（31 passed / 2 failed） | `e6_tests_red_prefix.log` |
| ② GREEN（修复） | 候选 (a) 空间归一 | 全量 `pnpm test` | 31 文件 / **409 全绿**（406+3 新增，零回归） | `e6_tests_green_postfix.log` |
| ③ 消融 A（还原修复） | = 步①（新用例 + 旧检出器） | 同① | R1/R3 回红 —— 证明修复是承重的 | 同 `e6_tests_red_prefix.log` |
| ③' 消融 B（fail-open 变体） | 核 id 一律 skip（`mappedParent !== undefined && !startsWith('ses_')`） | 跑 e57.test.ts | **R2 回红**（`expected +0 to be 1`，1 failed / 32 passed）、R1/R3 仍绿 —— 证明 R2 对 fail-open 有区分力 | `e6_tests_red_ablation_failopen.log` |
| ④ 恢复修复 | 还原消融 B | 全量 `pnpm test` + `typecheck` + `build` | 409 全绿；tsc 0 错；vite build 绿 | `e6_tests_green_restore.log` / `e6_typecheck.log` / `e6_build.log` |

判据非恒真证明：R1/R3 在修复前为红（①）；R2 在 fail-open 消融下为红（③'）；三者修复后为绿（②④）——每条判据两侧均跑过。

## 2. 真实数据回归（J6）

- 重放：`e6_realpkg_replay.mjs`（调修复后 `dist/index.js` 真实 `detectAnomalies`；claims 由 anomalies.json 32 条 detail 逐字重建）→ `e6_realpkg_result.json`。
- 结果：`unauthorized_zero=true`、`unknown_form_kept_3=true`、`all_claims_same_session=true（32/32）`。
- 既有单测 296-309（行空间 `session_evil` 检出）保持绿 —— 行空间检出能力不丢（消融 B 日志中该用例仍 passed）。

## 3. 窗口常量标定

本案为纯函数同步检出，无等待/轮询窗口，无窗口常量（标定纪律不适用）。
