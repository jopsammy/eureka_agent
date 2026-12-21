# f38 W8 · impl_needed 扩张 · 组级契约（group lead 冻结 v1，2026-11-16）

> 性质：组级共享口径与写面契约（非规范锚点；不产生产品闭合、不代 GN-004、不代人类 `[V]`）。
> 基线：`test_reports/s5_parallel_20261113/f38_expansion/expandable.json`（registry 84 / fixture-ready 28 / 27P·1F·56U·0B / impl_needed 20 / human_needed 3 / live_needed 33）。
> 依据：W5 `fixtures5_20261112/GROUP_LEDGER.md`（残余分类）+ W6/W7 结论（static_now=0）+ `expandable.json` 逐条 missing_clauses。

## 一、本批范围

| 子集 | 数量 | 处置 |
|---|---:|---|
| `impl_needed` | 20 | 逐条 triage（`impl_triage.json`）→ 安全可诚实落地的 **3 条 implement**，其余 17 条 **keep_undecidable**（附真实证据，不改 verdict） |
| `human_needed` | 3 | 只出决策包（`human_decisions.md`），**不裁决、不改 verdict** |
| `live_needed` / O-3 30 条 | 33+30 | **本批不碰**（禁跑 live / 550k） |

## 二、拓扑决定：小组收缩为叶（不建子叶）

- 判定：可诚实全部转正的 implement 子集只有 **3 条**，且三条共享**同一装置窗口 + 同一写面**（`cui_sigma.py` / `track_b/rd.py` / `evidence/oracle/**`），串行改动单文件。
- 结论：**不建子叶，group lead 自持执行（收缩为叶）**。理由：3 条微小 label/report 面改动、单写面——再拆叶只会制造同文件写冲突而非并行收益（净收益为负）。此决定登记于 `GROUP_LEDGER.md §一`。
- 独立核验：不采信自述——产出 fixture 由 **registry 独立求值**（与 producer 不同代码路径）复核，并经 F40 适配器两跑（producer + verify）。无子叶，故无 task_id 链（见组账）。

## 三、实现口径（只实现冻结 clause，不放松判据）

1. **hook 落产品代码**（module14 可写面内），**不改 `executable.py` 的 oracle 语义**（`executable.py` 本批**零改动**）；producer 独立脚本 `gen_impl_hooks.py` 产出 fixture（沿用 W5 `gen_l*.py` 先产 fixture 的既有做法）。
2. **只实现能由产品真实状态计算、且标签忠实反映计算的 surface**：
   - `cui_sigma.t_star_conditional_report` —— T* + `tstar_label='conditional'` + `hard_gate_on_tstar_seconds=0`（R7 / 03 §7-4）。
   - `track_b.rd.rd_identifiability` —— `r2_delta_b_zero` 判定 b 可识别性 → `b_marked_undecidable` + `exact_kept_b`（不可识别时 0）+ `b_label∈{provisional,residual}` + `b_in_acceptance_gate`（03 H1-3 / H3-3）。
3. **禁止**：合成数据 / 硬编码结论 / 放宽判据 / 把 probe 写成 fixture / 为涨 PASS 改判。**RED 必须是反事实断言且对健康产品抛 AssertionError**（两跑制）。
4. **不变量**：`RT-H0-04` 保持 FAIL；`RT-U-19` 保持 UNDECIDABLE（2xx/9xx 待裁）；`RT-H2-02` 只补报告面预期 FAIL，**不改判 PASS**；O-3 30 条 live 不碰。

## 四、写面（本批实际）

- 产品：`modules/模块14_崔判官系统/cui_sigma.py`、`modules/模块14_崔判官系统/track_b/rd.py`（仅**新增函数**，不改既有函数契约）。
- 证据：`modules/模块14_崔判官系统/evidence/oracle/{RT-H1-03,RT-H1-05,RT-H3-03}/<assertion>.json`。
- 本组：`test_reports/f38/w8_impl_20261116/**`。
- 交接：`.trae/specs/f38-cui-panguan-system/{note.md,tasks.md}` **append-only** 段。
- **禁写**：`opencode/**`、`public/**`、`.eureka/**`、`current-note.md`、`.opencode/rules/**`、根 `AGENTS.md`、其他 `modules/` 模块、f37/f34/f39、`_contract.md`（术语/R1–R10/FC/WP/红线不重开）。

## 五、验收

- 20+3 每条都有 verdict 或决策项；`verify_report.json`（84 行）可复算；新增 PASS 均有 RED/GREEN + 器械自检证据；无越界写。
- 唯一入口：所有执行型脚本经 `test_reports/_harness/test_entry_adapter.py`。
- `time_wall`：case≤120s / whole≤300s（approved-overrun, approval-ref=f38-W8-impl-20261116）/ step,stall≤30s / rss≤1024MB / avail≥6144MB / finally 清理。
- 三值：本组 = **执行级完成**；**f38 / CP5 / V1 一律不宣称闭合**；O-1/O-2/O-3 不宣称全 PASS。
