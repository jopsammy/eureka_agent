# f24 / W1-B 修复 brief（指针）

> 本文件是**指针**，不是正文。**正文（canonical）** = `.trae/specs/f24-golden-baseline/ledger/w1b_repair_brief.md`（2026-11-08，W1-B f24 器械修复组）。
>
> 子产物：
> - `test_reports/f24gb/w1b/b2_v06_and_undecidable_plan.md`（B2-02/B2-03）
> - `test_reports/f24gb/w1b/b1_rt_global_plan.md`（B1-01/B1-02/RT-01/GLOBAL-01）
> - `test_reports/f24gb/w1b/w6_replay_manifest.json`（B2-01/B2-04/B2-06/B2-07/F40-01 编排）
>
> 状态一句话：A1-05/A1-06 器械代码已修（`f13_run_suite.py` / `run_typecheck.py` / `run_align.py`）；B2-01 修复版探针已出；B2-02/03/04/06/07 + RT-01 + B1-01/02 + F40-01 + GLOBAL-01 已出静态计划/编排；**未跑 live/dev**，`mapping_verified` 仍 false，700s 只编码未执行。
>
> 声明：不宣称任何闭合；未把 FAIL/UNDECIDABLE 改 PASS。
