# R17+ · 终止时延：整体效果与技术归因

> 2026-11-23 · R17+ group lead · child-stop 与 root-stop 双池，不混线。

## 首屏结论

1. **child-stop**：旧核 417.6ms → 当前 207.3ms，整体快 **50.4%**；p95 692.8 → 258.6，快 **62.7%**。
2. **root-stop**：**NOT_ESTABLISHED**。新核 V16 1179.6ms/1357.7（n=21）保留；旧核 10n n=1 1152.1 仅 diagnostic；旧核 13n 808.2 语义无效（root DOM cancelled / waiting_children，node_terminal=null），撤回其旧核根终止对照，不计算 Δ；需重跑 R17+ O-R。
3. **技术归因**：核同代约 **16 个点**，UI/harness/策略约 **35 个点**。

## 整体效果

以最终产品体验计，含 UI 结构 / harness / 虚拟化 / 懒渲染 / C2 / notify 合帧 / 主进程修复：child-stop p50 417.6 → 207.3（−50.4%），p95 692.8 → 258.6（−62.7%）。

## 技术归因

| 段 | 变化 | 占旧基线 |
|---|---:|---:|
| kernel_same_era | 417.6 → 352.1 | -15.7 点 |
| ui_harness_strategy | 352.1 → 207.3 | -34.7 点 |
| total | 417.6 → 207.3 | -50.4 点 |

（p50 近似分解，用于叙事，不作逐样本恒等式。）

## 双角度总表

| scope | 旧核 | 新核同代 | 当前 | Δ p50 | Δ p95 | n |
|---|---:|---:|---:|---|---|---:|
| child-stop | 417.6 | 352.1 | **207.3** | −210.3ms（−50.4%） | 692.8→258.6（−62.7%） | 21 |
| root-stop | NOT_ESTABLISHED | — | **1179.6** | —（不作 Δ） | p95 1357.7 | 21 |

\* root-stop：旧/新同语义根终止对照 **NOT_ESTABLISHED**。旧核 13n 808.2 为 root DOM 早翻（waiting_children / node_terminal=null），非根终止，仅诊断；10n n=1 1152.1 仅 diagnostic；需重跑 R17+ O-R。

## 图（见 charts/）

- Fig1 child-stop 曲线：R1–R17（含 R1–R9 早期采集代，语义对齐）；R2/R3 同一 pooled 样本；R13.5 old/new、R17-P5。
- Fig2 root-stop：新核各点 + 旧核 13n semantic INVALID 灰点 + 10n n=1 空心诊断点；不作旧/新对照。
- Fig3 旧 vs 新：三柱 + 瀑布（核 −65.5ms / UI 策略 −144.8ms）。
- Fig4 root：新核 V16 单柱 1179.6 + 旧核 10n n=1 空心点 + 13n semantic INVALID 灰标；不画旧柱、不写 Δ。
## 数据表

| 轮次 | scope | 臂 | 核 | 策略 | p50 | p95 | n | 来源 | headline |
|---|---|---|---|---|---:|---:|---:|---|---|
| R1 | child | child-stop | old | early-gen | 1553.3 | — | 12 | test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv | 否 |
| R2 | child | child-stop | old | early-gen | 2080.1 | — | 52 | test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv | 否 |
| R3 | child | child-stop | old | early-gen | 2080.1 | — | 52 | test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv | 否 |
| R4 | child | child-stop | old | early-gen | 636.0 | — | 10 | test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv | 否 |
| R5 | child | child-stop | old | early-gen | 475.0 | — | 8 | test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv | 否 |
| R6 | child | child-stop | old | early-gen | 535.1 | — | 22 | test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv | 否 |
| R7 | child | child-stop | old | early-gen | 597.4 | — | 20 | test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv | 否 |
| R8 | child | child-stop | old | early-gen | 485.0 | — | 25 | test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv | 否 |
| R9 | child | child-stop | old | early-gen | 753.4 | — | 31 | test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv | 否 |
| R10 | child | child-stop | old | pre-N++ | 363.4 | — | — | R16.6 guidance reference (no raw n) | 否 |
| R11 | child | child-stop | old | pre-N++ | 317.8 | 693.4 | 21 | test_reports/f34/r11/stats_round11.json single.D_total_click | 否 |
| R12 | child | child-stop | old | N++ pre | 355.2 | 785.9 | 9 | test_reports/f34/r12/R12_SUMMARY.json verdict.on_p50_ms | 否 |
| R12 | child | child-stop | old | N++ pre (OFF) | 451.3 | — | 9 | test_reports/f34/r12/R12_SUMMARY.json verdict.off_p50_ms | 否 |
| R13 | child | child-stop | old | N++ ON | 439.6 | 545.6 | 21 | test_reports/f34/r13/R13_SUMMARY.json metrics.D_total | 否 |
| R13.5 | child | B-old | old | old baseline | 417.6 | 692.8 | 21 | test_reports/f34/r13_5/raw/b_old/*.jsonl (recomputed nearest-rank) | 是 |
| R13.5 | child | B-new | new | new kernel same-era | 352.1 | 532.7 | 21 | test_reports/f34/r13_5b/report.md (D_total p50/p95) | 是 |
| R14.5 | child | mirror-1200 | new | pre-fix (regression) | 1192.4 | 1907.9 | 18 | test_reports/f34/r14_5/forensics/ANSWER.md | 否 |
| R15.5e | child | clean | new | post-fix clean | 422.6 | 617.5 | 6 | test_reports/r15_5e/R15_5E_REPORT.md | 否 |
| R15.5g | child | A+B+C clean | new | A+B+C | 424.7 | — | 7 | test_reports/r15_5g/R15_5G_REPORT.md | 否 |
| R15.5g | child | A+B+C storm | new | A+B+C (storm) | 419.9 | — | 5 | test_reports/r15_5g/R15_5G_REPORT.md | 否 |
| R15.5f | child | sensitivity | new | sensitivity | 342.3 | — | 4 | test_reports/r15_5f/R15_5F_REPORT.md | 否 |
| R16.5 | child | baseline-calibration | new | 2-node child-stop | 481.8 | 877.5 | 21 | test_reports/r16_5/R16_5_REPORT.md (C0 clean) | 否 |
| R17 | child | P5 | new | +new UI/harness | 207.3 | 258.6 | 21 | test_reports/f701a/p5_20261121_final/REPORT.md | 是 |
| R17 | child | tree_fix | new | diagnostic | — | — | 2 | test_reports/r17_tree_fix/REPORT.md | 否 |
| R17 | root | clean2 | new | root (C2/C0) | 1002.5 | 1691.7 | 9 | test_reports/r17_clean2/REPORT.md | 否 |
| R17 | root | notify | new | notify fix | 1016.9 | — | 1 | test_reports/r17_notify/REPORT.md | 否 |
| R17 | root | historical | new | historical root | 1098.3 | — | 1 | test_reports/r17_historical/REPORT.md | 否 |
| R17 | root | V13 | new | resource BLOCKED diagnostics | 869.4 | 1385.5 | 5 | test_reports/r17_rerun_v4_20261122/COMPARISON_MATRIX_V4.md V13-6 | 否 |
| R17 | root | V14 | new | fresh userData | 1164.8 | 1731.4 | 9 | COMPARISON_MATRIX_V4.md V14-1 | 否 |
| R17 | root | V15 | new | YIELD3 keepalive | 1086.2 | 1503.7 | 4 | COMPARISON_MATRIX_V4.md V15 | 否 |
| R17 | root | V16 | new | root n=21 main | 1179.6 | 1357.7 | 21 | test_reports/r17_rerun_v4_20261122/runs/R17_ROOT_N21V16/REPORT.md | 是 |
| R17+ | root | O-R | old | old-kernel root-stop (13-node, SEMANTIC INVALID) | 808.2 | 1050.3 | 21 | test_reports/r17plus/arms/old_root/runs/OR_N21_13node/SUMMARY.json | 否 |
| R17+ | root | O-R-10n | old | old-kernel root-stop (10-node, n=1 diagnostic) | 1152.1 | — | 1 | test_reports/r17plus/arms/old_root/runs/OR_N21_10N/BLOCKED.json | 否 |

## 方法与边界

- 唯一入口 F40；真实指针；四值；UNDECIDABLE 不入曲线；p50 不相加；root/child 分池；R1–R9 早期采集代按语义对齐纳入，不作严格同仪器等值。
- R16.5 经代码核对为 **child**（terminate 目标为 delegated child + modal confirm，node_count=2），只入 child 一次。
- O-R：10-node 协议（root1+3+6）3/3 smoke PASS（max_node=10、terminal=1）；n=21 因内存低于 6144 硬门 BLOCKED，仅 n=1 valid；13-node 归档为 protocol deviation。

## 附录

- 复算：`python test_reports/r17plus/make_r17plus_report.py`
- O-R 证据：`test_reports/r17plus/arms/old_root/`