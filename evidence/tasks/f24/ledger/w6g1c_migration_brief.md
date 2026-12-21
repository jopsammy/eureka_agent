# f24 / W6-G1c 迁移 brief（指针）

> 本文件是**指针**，不是正文。**正文（canonical）** = `.trae/specs/f24-golden-baseline/ledger/w6g1c_migration_brief.md`（2026-11-08，W6-G1c B2 11 案脚本 offset 迁移叶）。
>
> 产物：
> - `test_reports/f24gb/w6_g1c/offset_profile.py`（参数解析 + fail-closed）
> - `test_reports/f24gb/w6_g1c/case_specs.py`（11 案迁移注册表）
> - `test_reports/f24gb/w6_g1c/run_case_offset.py`（干跑/受门控执行）
> - `test_reports/f24gb/w6_g1c/verify_static.py`（S0–S12 静态自检）
> - `test_reports/f24gb/w6_g1c/shard_plan.json`（16 超墙分片索引）
> - `test_reports/f24gb/w6_g1c/static_verify/20261108T034747/**`（13/13 证据）
>
> 状态一句话：11/11 有迁移或明确不可迁移理由（migrated 6 / partial 4 / not_migratable 1）；静态接线 11/11 通过；默认拒绝基线（9333/23333/4096/8770/legacy）；证据域隔离；**未跑 live，无 case PASS**；120s 默认不变，700s 仅 B2-04 不扩用。
>
> 声明：不宣称任何闭合；未把 `static_syntax_ok` 写成 case PASS。
