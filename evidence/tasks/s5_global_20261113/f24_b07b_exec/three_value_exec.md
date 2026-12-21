# f24 B-07b 静态切片 · 三值执行台账（31 条）

> 执行入口：`test_reports/_harness/test_entry_adapter.py`（每案独立墙 + 证据目录）。
> 本表**不宣称** B-07b / f24 闭合；**live 72 条与 restricted 5 条未执行**。

| # | id | 子型 | 三值 | wall(s) | 证据 | 归因/备注 |
|---:|---|---|---|---:|---|---|
| 1 | CS-05 | S-test | **PASS** | 2.80 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_test\CS-05` |  |
| 2 | CS-07 | S-test | **PASS** | 4.37 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_test\CS-07` |  |
| 3 | CS-08 | S-test | **PASS** | 1.76 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_test\CS-08` |  |
| 4 | CS-09 | S-test | **PASS** | 2.29 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_test\CS-09` |  |
| 5 | CS-11 | S-test | **PASS** | 1.78 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_test\CS-11` |  |
| 6 | CS-14 | S-test | **BLOCKED** | 2.75 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_test\CS-14` | resource_rss_limit |
| 7 | CS-15 | S-test | **FAIL** | 2.80 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_test\CS-15` | pytest 8 passed / 8 failed |
| 8 | CS-16 | S-test | **PASS** | 3.85 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_test\CS-16` |  |
| 9 | CS-17 | S-test | **PASS** | 2.27 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_test\CS-17` |  |
| 10 | CS-18 | S-test | **PASS** | 1.78 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_test\CS-18` |  |
| 11 | D-B6-B | S-read | **PASS** | 0.69 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_read\D-B6-B` | structure+count: PASS(4666ms) + monaco mount assertion; green evidence reviewed read-only |
| 12 | OB-3 | S-read | **PASS** | 0.72 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_read\OB-3` | discipline text verified: port/start-time scoped kill, name-based kill rejected |
| 13 | OB-6 | S-read | **PASS** | 0.76 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_read\OB-6` | verified: reproduction (5/5 first-page miss in v3_run1) + fresh-restart 5/5 zero-miss; note: aggregate '2/11 reproductions / cumulative 2/16' is NOT re-derivable from the two cited artefacts (not asserted, recorded as evidence-completeness annotation) |
| 14 | OB-7 | S-read | **PASS** | 0.73 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_read\OB-7` | attempt1 empty-completion/failure + retry success verified; 'no final reply' is not an explicit field in these artefacts (not over-claimed) |
| 15 | OB-11 | S-read | **PASS** | 0.72 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_read\OB-11` | verified monacoReady=0 in both snapshots (cmd-level criterion). NOT re-derivable from cited artefacts: '�� 90s+' duration and '/@fs/ �ܾ� ��10+' count; the 40 FORBIDDEN lines in start_dev_latest.log are ��5.5 subagent-permission denials (unrelated). Recorded as… |
| 16 | OB-20 | S-read | **PASS** | 0.71 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_read\OB-20` | OB-20 long-run selective frame death + kernel-side intact + cold-restart recovery verified |
| 17 | D-T9C-2 | S-read | **PASS** | 0.73 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_read\D-T9C-2` | A 15/15 + poisoned-line/DB-restore SHA values verified from artefacts |
| 18 | OB-25 | S-read | **PASS** | 0.69 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_read\OB-25` | verified: B1-B4 4/4 PASS + 165 mirror-row pollution; 'main 1376p/8s' is not present in j3_mdlt_result.md (not asserted) |
| 19 | OB-26 | S-read | **PASS** | 0.70 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_read\OB-26` | B1 kill auto-restart (4.146s) + B2 flood tiers zero-death/zero-restart verified |
| 20 | OB-28 | S-read | **PASS** | 0.69 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_read\OB-28` | red attribution (file:line H1/H2 + ���� falsified) + green fix/ablation verified |
| 21 | OB-31 | S-src | **BLOCKED** | 0.70 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_src\OB-31` | src_drift: window 62-76 no longer holds the anchor construct |
| 22 | OB-32 | S-src | **BLOCKED** | 0.68 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_src\OB-32` | src_drift: window 300-339 is styled-components, no selector/sessionId |
| 23 | OB-33 | S-src | **BLOCKED** | 0.69 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_src\OB-33` | src_drift: window 207-238 is canonical-model/kernel-port code, no tool enum |
| 24 | T17-2 | S-read | **PASS** | 0.69 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_read\T17-2` | checklist ���� ���� = 2/4 achieved, consistent with criterion |
| 25 | T17-3 | S-read | **PASS** | 0.69 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_read\T17-3` | checklist ���� ���� = 2/3 achieved, consistent with criterion |
| 26 | T17-4 | S-read | **PASS** | 0.69 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_read\T17-4` | checklist ���� ���� = 7/11 achieved, consistent with criterion |
| 27 | case20 | S-recalc | **FAIL** | 3.17 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_recalc\case20` | recalc script aggregate verdict = 失败; criterion-level recomputation = PASS |
| 28 | case22 | S-recalc | **PASS** | 2.12 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_recalc\case22` |  |
| 29 | case23 | S-recalc | **PASS** | 0.97 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_recalc\case23` |  |
| 30 | case35 | S-read | **PASS** | 0.90 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_recalc\case35` |  |
| 31 | case47 | S-read | **PASS** | 0.70 | `test_reports\s5_global_20261113\f24_b07b_exec\f40_read\case47` | five-chain/4 files 61 tests/evidence quartet verified from summary.json |

计数：`{"PASS": 25, "BLOCKED": 4, "FAIL": 2}`

红先证（两跑制）：见 `redfirst.json`（5 类判据，全部有区分力）。
