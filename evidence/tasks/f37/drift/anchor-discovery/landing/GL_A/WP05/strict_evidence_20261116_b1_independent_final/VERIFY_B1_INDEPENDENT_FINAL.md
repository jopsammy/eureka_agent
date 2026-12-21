# B-1 QUARANTINED-exit 独立复核（最终轮）

- 复核者：独立核验叶（自建探针，未复用实现叶断言/辅助函数作 oracle）
- 产品：`modules/模块14_崔判官系统/cui/core/freshness.py`
- 产品指纹实测：sha256 `1ae7419ebe3d1a4f8a0bb8b6420f5367d3d7599057b3227365cfcbdd9613ca28`，size `55069`
- 契约基准：`GROUP_CONTRACT_STRICT.md` §1.2 / §2 / §2b 原文
- 日期：2026-11-16

## 结论

**PASS**（B-1 行为面独立复核通过；FAIL 项 0）。本报告**不宣称 WP-05 闭合**，终裁交 GN-004 + 人类 `[V]`。

## F40 独立运行

- run_id = `20261116T050555Z_7732`
- counts = `{PASS:5, FAIL:0, BLOCKED:0, UNDECIDABLE:0, STALL:0, TIMEOUT:0}`
- exit_code = 0，whole wall 实际 15.109s（上限 120s）；每 case 均落九件套证据
- case walls：b1_independent 0.527s / b1_independent_red 0.534s / b1_capture_1e4 0.518s / b1_f38 11.394s / b1_unit 2.09s

## 1) QUARANTINED 三出口

构造：`on_attach(persistent)+on_integrity("corrupt")+on_quarantine()` → 初值 state=QUARANTINED、classify=QUARANTINED、quarantine_flag=true、integrity=corrupt、op=none（器械自检命中）。

- 无授权（REBUILDING / INITIALIZING / DRAINING 三出口）：state 均保持 `QUARANTINED`；`blocked_transitions` 末条 `reason=authorized_by_required`、evidence 非空；quarantine_flag=true、integrity=corrupt、op=none（标记未清）。
- 有授权 `{"authorized_by":"independent"}`：
  - REBUILDING → state=`REBUILDING`、quarantine_flag=`false`、integrity=`None`、op=`rebaseline`、`classify()=REBUILDING`
  - INITIALIZING → state=`INITIALIZING`、quarantine_flag=`false`、integrity=`None`、op=`cold_init`、`classify()=INITIALIZING`
  - DRAINING → state=`DRAINING`、quarantine_flag=`false`、integrity=`None`、op=`drain`、`classify()=DRAINING`
- 空串/空白/制表换行/非字符串/非 Mapping 证据 6 例：均 blocked `authorized_by_required`，state 与标记不变。

## 2) on_repair / on_draining 不绕过

- on_repair QUARANTINED 无授权 → blocked `authorized_by_required`，标记不清、state 不变
- on_repair QUARANTINED 有授权（evidence 或 keyword）→ `REBUILDING` + 标记清 + op rebaseline + classify 一致
- on_repair 非隔离（FRESH）→ blocked `repair_requires_quarantined`，state 不变
- on_draining QUARANTINED 无授权 → blocked `authorized_by_required`，op 保持 `none`（未先改）、标记不清
- on_draining QUARANTINED 有授权 → `DRAINING` + 标记清 + op drain + classify 一致
- on_draining 非隔离（FRESH）→ 旧行为：`DRAINING` + op drain

## 3) 表与 1e4 / f38 / unit

- 8 态 / 56 对 / 40 合法 / 16 非法成立；每态合法出边 6/6/4/6/5/6/3/4（合计 40）
- 40 合法对全部落地 40/40；16 非法对全部 blocked `reason=illegal` 16/16
- 1e4（tracker 10000 add events）：expected=`10000`、observed=`10000`、capture_ratio=`1.0`、add_count=`10000` → GREEN
- f38 四文件（`tests/test_cui_core.py`、`root`、`adapters`、`anti_disaster`）：`103 passed, 37 subtests passed`，exit=0，无 failed → GREEN
- strict unit（`tests/test_cui_freshness_lifecycle.py`）：`40 passed`，exit=0 → GREEN

## 4) Ledger 核对（只读）

全部一致：

- strict sha `1ae7419e…13ca28` / size `55069` = 产品实测 = ledger `code_fingerprint` / `strict`
- unit `40 passed`（ledger `strict.unit_tests`、`strict.b1.unit_tests`）
- F40 `20261116T050029Z_22668`（ledger `strict.f40_run_id`、`strict.b1.final_gl_a_f40`、`f40_runs` 对应行、GL-A final 证据 summary 一致）
- B-1 leaf `ses_e1d524781ffe3kXeEGknONX3kH`、independent `ses_e1d4c1ec3ffeinQOnSmzJPj4z5` 均登记且一致
- `can_close_wp05 = false`
- 旧文/三出口文案一致：产品 docstring 与 ledger `strict.mechanisms`（三出口 + authorized_by + 标记清理 + classify 对齐 + on_draining/on_repair）一致；`strip().upper()` 旧行为标为历史、现行精确匹配

## 5) 与契约原文一致性

- `GROUP_CONTRACT_STRICT.md:8`（§1.2）→ 一致（items 1–3）
- `GROUP_CONTRACT_STRICT.md:16-18`（§2 on_repair）→ 一致
- `GROUP_CONTRACT_STRICT.md:23-24`（§2b on_draining）→ 一致
- 无不一致项，故无 file:line FAIL 指向

## 器械自检 / 红先证

- 器械自检：`observed_target_object=true`，初始 state=QUARANTINED、quarantine_flag=true、integrity=corrupt；被测 sha 与 ledger/契约一致。
- 红先证（反事实 3 条均按预期失败）：`unauthorized_state`（误期望 REBUILDING，实测 QUARANTINED）、`unauthorized_reason`（误期望 illegal，实测 authorized_by_required）、`authorized_marker`（误期望 flag=True，实测 False）。

## 证据路径

`test_reports/f37/drift/anchor-discovery/landing/GL_A/WP05/strict_evidence_20261116_b1_independent_final/`

- `summary.json`、`adapter.log`
- `b1_independent/`（九件套）+ `b1_independent_observations.json`（26 项检查明细）
- `b1_independent_red/`（九件套，红先证）
- `b1_capture_1e4/`（九件套）+ `b1_capture_1e4_facts.json`
- `b1_f38/`（九件套）+ `b1_f38_facts.json`
- `b1_unit/`（九件套）+ `b1_unit_facts.json`

探针：
`test_reports/f37/drift/anchor-discovery/landing/GL_A/WP05/probes/b1_independent/`
`probe_quarantined_exits.py`、`probe_capture_1e4.py`、`probe_f38_unit.py`

## R4 重审

结论与证据可交 GN-004 R4 重审；是否闭合仍归 GN-004 + 人类，本轮不宣称 WP-05 闭合。
