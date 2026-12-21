# f38 fixtures 静态扩张 · W5 报告（2026-11-12）

> 中层 group lead + 4 叶并行；**执行级完成，不宣称 f38 闭合**。
> 组契约 `GROUP_CONTRACT.md` / 组账 `GROUP_LEDGER.md` / 复算 `merge/verify_report.json`。

## 1. 结果

| 项 | 基线 W2-D7 | W5 |
|---|---:|---:|
| fixture-ready | 26 / 84 | **28 / 84（+2）** |
| O-1 / O-2 / O-2b / O-3 ready | 14 / 11 / 1 / 0 | **15 / 11 / 2 / 0** |
| 产品 verdict | 25P·1F·58U·0B | **27P·1F·56U·0B** |
| 真实 probe | 7 | **26** |

**新增 fixture（2，均 PASS）**
- `A-PERF-01`（O-1）：DJCT O(Δ) 真实静态 bench；70k D0=4.734ms / D10=8.359ms / D100=28.712ms；2k D10=7.935ms；**FLAT=0.424ms**（门 10/50/300/5）。证据 `evidence/oracle/A-PERF-01/A-PERF-01-a2.json`。
- `RT-U-15`（O-2b）：受控恶意 git repo；`hooks/filter/alias/fsmonitor/outbound` 全 0，且正控全部可触发；env 注入 `CUI-E-916` 拒绝。证据 `evidence/oracle/RT-U-15/RT-U-15-a2.json`。

**未 ready 56 条**：O-1 余 4、O-2 余 18、O-2b 余 4、O-3 30（live，本批不跑）。全部保持 `UNDECIDABLE`；`RT-H0-04` 仍真实 FAIL（未改判）。逐条见 `GROUP_LEDGER.md §三/§四`。

## 2. case 清单（本批覆盖 31 案：2 fixture + 26 probe + 3 既有 probe 更新）

| 叶 | case | 结果 |
|---|---|---|
| L1 | A-PERF-01 | **fixture PASS** |
| L1 | A-PERF-02 / A-FI-02 / A-CAL-02 / A-CON-02 | probe UNDECIDABLE |
| L2 | RT-U-15 | **fixture PASS** |
| L2 | RT-U-17 / RT-U-18 / RT-U-19 / RT-U-20 | probe UNDECIDABLE |
| L3 | RT-H1-01..05 / RT-H3-01..04 / RT-NEW-01..02 | 11 probe UNDECIDABLE |
| L4 | RT-H2-02 / 03 / 05 / 07 / 08 / 09 / 10 | 7 probe UNDECIDABLE |

## 3. 证据路径

- 每一叶：`test_reports/f38/fixtures5_20261112/<L*>/leaf_report.md` + `cases.json` + `f40_*/summary.json` + `gen_l*.py`。
- 合并复算：`test_reports/f38/fixtures5_20261112/merge/{verify_report.json,merge_summary.json}`。
- fixture：`modules/模块14_崔判官系统/evidence/oracle/{A-PERF-01,RT-U-15}/<assertion>.json`。
- probe：`modules/模块14_崔判官系统/evidence/oracle/_probes/*.json`（26，机检无 fixture 碰撞）。

## 4. wall / 资源

L1 17.323s(6/6) · L2 7.508s(8/8) · L3 6.632s(12/12) · L4 14.312s(8/8) · 合并复跑 11.476s(2/2)。
墙：case=120s / whole=300s（approved-overrun）/ step=30s / stall=30s；RSS ≤348.09MB；avail ≥7021.6MB；no_window；orphans 无残留。

## 5. 未闭合项

1. 550k（A-PERF-02 / RT-U-17 / RT-U-18）未授权未测。
2. `A-FI-02` 需真实 ENOSPC → `CUI-E-208`；`A-CAL-02` 需 35×13 raw runs。
3. O-2 label/report 面（H1-03/05、H2-02/03/05/07/08/10、H3-02/03）需产品文档先落可机读面。
4. `RT-U-19` 错误码 2xx vs 9xx 待 owner 裁决（保持 UNDECIDABLE）。
5. `RT-H0-04` 仍 FAIL（`corr(q,p_true)` 未报告）。
6. 两新 fixture 的 oracle 可后续上游化进 `executable.py`（本批写面不含产品码）。

> **三值**：本组执行级完成；**f38 / V1.1 / CP5 未闭合**；O-1/O-2/O-3 均未通过；不代 GN-004、不代人类 `[V]`。
