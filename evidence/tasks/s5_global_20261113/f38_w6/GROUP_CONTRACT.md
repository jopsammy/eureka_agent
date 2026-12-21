# S5-GLOBAL · f38 fixtures W6 · 组级契约（group lead 冻结 v1，2026-11-13）

> 性质：组级共享口径与写面契约（非规范锚点；不产生产品闭合、不代 GN-004、不代人类 `[V]`）。
> 基线：`test_reports/f38/fixtures5_20261212/`（W5：registry 84 / fixture-ready 28 / 27P·1F·56U·0B）。
> 依据：`test_reports/f38/fixtures5_20261112/GROUP_CONTRACT.md`（证据契约）+ `GROUP_LEDGER.md§三/§四`（残余 56）+ 本文件。

## 一、本批范围（静态，26 条；O-3 30 条 live 排除）

| 叶 | 独占 case | 说明 |
|---|---|---|
| L1 | A-CON-02 / A-PERF-02 / A-FI-02 / A-CAL-02 | O-1 残余 4 |
| L2 | RT-H1-01..05 / RT-H3-01..04 | O-2 H1+H3（9） |
| L3 | RT-H2-02/03/05/07/08/09/10 / RT-NEW-01/02 | O-2 H2+NEW（9） |
| L4 | RT-U-17 / RT-U-18 / RT-U-19 / RT-U-20 | O-2b 残余 4 |

> O-3 30 条 = `live_injection_executor_not_wired`：**本批禁跑 live**，保持 `UNDECIDABLE`，不得写 fixture。
> `RT-H0-04`（真实 FAIL）**不在本批 case 集**；任何叶不得触碰/改判。

## 二、目标与判定

对每条：用**现有真实实现**（import `cui` / `track_b` / `cui_validation` / `cui_sigma` 等）重新评估——是否存在**不改产品代码、不跑 live、不跑 550k** 的合规静态测量路径：

- **能真实测量且 registry 可复现** → 产出 fixture：`evidence/oracle/<case>/<assertion>.json`（严格按 W5 GROUP_CONTRACT §二 证据契约，含 `red_first` 两跑）。
- **必需 clause 仍不可测** → 更新 probe：`evidence/oracle/_probes/<case>.json`（W5 GROUP_CONTRACT §三），`missing_clauses` 逐条对应 YAML/registry 必需 clause，`evidence` 含已实测原始值。
- 禁止：读旧 evidence 复制、合成数据、硬编码结论、把 probe 写成 fixture、为涨 PASS 改判。

## 三、硬约束

1. **不跑 live / 不启 dev / 不连 CDP / 不碰共享核 4096 / 桥 8770 / 23333**；不跑 550k。
2. **不改产品代码**：`modules/模块14_崔判官系统/oracles/**`、`scenarios/**`、`registry.py`、YAML、`tests/**` 只读；仅可写 `modules/模块14_崔判官系统/evidence/oracle/**`（fixtures/probes）。
3. 不改 `.trae/specs/**`、`public/**`、`.eureka/**`、`current-note.md`、rules、根 AGENTS、f34、`_freeze`、`r12_equiv3`。
4. **唯一入口**：正式执行经
   `python test_reports/_harness/test_entry_adapter.py --script <gen.py> ... --evidence-dir test_reports/s5_global_20261113/f38_w6/<leaf>/f40_<run>/ --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --approved-overrun --approval-ref s5g-f38-W6-<leaf>-20261113 --rss-limit-mb 1024 --avail-floor-mb 6144 --no-window --parallel 1`
   单案 ≤120s；整片 ≤300s；禁无界循环/固定长等待；`finally` 清理自建临时目录；git 子进程用无窗旗标 + deadline。
5. 生成器源码留在叶目录（`gen_*.py`），可复跑；临时资产落系统 temp 并清理。
6. 器械自检 + 红先证：每个 fixture 的 `red_first` 必须两跑真实执行；观测未发生 → 只能 probe。

## 四、写面（逐叶隔离，禁止交叉）

| 叶 | 证据目录（本批） | oracle 写面 |
|---|---|---|
| L1 | `test_reports/s5_global_20261113/f38_w6/L1/**` | `evidence/oracle/_probes/{A-CON-02,A-PERF-02,A-FI-02,A-CAL-02}.json`（或 `<case>/<assertion>.json` 若真成 fixture） |
| L2 | `.../L2/**` | `_probes/{RT-H1-01..05,RT-H3-01..04}.json`（或 fixture） |
| L3 | `.../L3/**` | `_probes/{RT-H2-02,03,05,07,08,09,10,RT-NEW-01,02}.json`（或 fixture） |
| L4 | `.../L4/**` | `_probes/{RT-U-17,18,19,20}.json`（或 fixture） |

## 五、叶交付物（每个叶子必交）

1. `leaf_report.md`：逐 case 三值 + 判据 + 实测值 + 证据路径 + 未闭合项 + wall（实测）。
2. `cases.json`：`[{case_id, assertion_id, result: fixture|probe|blocked, status: pass|fail|undecidable|blocked, evidence_path, reason}]`。
3. `f40_<run>/summary.json`（F40 适配器证据）。
4. 生成器源码 `gen_*.py`。

## 六、收口（group lead）

- 我独立复跑 registry 全 84 求值 + 抽查新 fixture 生成器（独立 evidence dir）后，才更新 ready 计数。
- 只登记；**不宣称 f38 / V1.1 / CP5 闭合**；不代 GN-004 / 人类 `[V]`；不改 `RT-H0-04`。
- 落账：`test_reports/s5_global_20261113/f38_w6/W6_LEDGER.md` + f38 `note.md`/`tasks.md` append。
