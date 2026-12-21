# GN-004 T1-R4 阻断修正记录（f24-golden-baseline v5）

> **状态**：**v5 修正完成，待 T1-R5 复审**｜2026-11-07。**不宣称通过/闭合**；不宣称 GB1 开始。
> **输入**：`ledger/gn004_t1_r4.md`（T1-R4 阻断：HARD-5 八项；HARD-1/2/3 维持已修净；SOFT_BLOCK=0）；`AGENTS.md §4.13 v46 + F40`；`test_reports/_harness/README.md` + `test_entry_adapter.py` 源码（time_wall/summary/argparse）。
> **写面**：本文件 + 本支线四锚 + note。**未改** f24/f24-β/current-note/AGENTS/public/product/`test_reports/**`。
> **纪律**：逐项「原文位置 → 修改后文本 → 证据」。不重写整份文档；append-only / 原文保真。

---

## 一、HARD-5 逐项处置

### HARD-5-1 统一闸门最小证据集（删除「四件套」弱口径）

- **统一口径**：每案 = **run 级 `summary.json` + case 级 9 件**（`result.json`/`time_wall.json`/`preflight.json`/`cmd.json`/`stdout.log`/`stderr.log`/`progress.txt`/`resources.json`/`orphans.json`）= **10 件**；另加 `selfcheck.json`/`red_first.json`/`defects.json`。缺一不得 PASS；**只校 4 件即 PASS = 绕过 F40（纪律级违规）**。
- **原文位置 → 修改后**：
  - `topology.md:161` GE17「每案四件套缺一不得 PASS」→「每案 run 级 `summary.json` + case 级 9 件 = 10 件 + `selfcheck/red_first/defects`；缺一不得 PASS；只校 4 件即 PASS = 绕过 F40」。
  - `topology.md:112`「每案四件套」→「每案 run 级 `summary.json` + case 级 9 件 + `selfcheck/red_first/defects`」。
  - `topology.md:201` GB2「逐案四件套」→「逐案 10 件 + `selfcheck/red_first/defects`」。
  - `topology.md:319` GB-WALL 回退「缺四件套」→「缺 10 件/证据」。
  - `topology.md:134/284/302` 同步为「run 级 summary + case 级 9 件」。
  - `tasks.md:22` GB2「逐案四件套」→「逐案 10 件 + `selfcheck/red_first/defects`」。
  - `tasks.md:26` CP-GB-WALL 定义「每案四件套」→「每案 run 级 `summary.json` + case 级 9 件 + `selfcheck/red_first/defects`」。
  - `checklist.md:38` GB-A1「wall 四件套」→「适配器证据（run 级 summary + case 9 件 + selfcheck/red_first/defects）」。
  - `note.md:85` D-16 / `note.md:112` U-17「四件套」→ 统一 10 件口径。
- **证据**：闸门定义/判据面 `rg "四件套"` = 0；仅 v5 修订记录与 note 的 T1-R4 历史发现段保留原文引述（非弱口径）。全锚核心判据面均为「run 级 summary + case 级 9 件 = 10 件 + selfcheck/red_first/defects」。

### HARD-5-2 修正 summary 位置（run 级，不是每 case）

- **原文位置 → 修改后**：
  - `spec.md:51` 输出契约 7「每案 … 落 `summary.json` + `result.json` …」→「落 **run 级 `summary.json`** + **每 case 9 件**（`result.json`/…/`orphans.json`）」。
  - `spec.md:74` GB-I13「每 case 至少落 10 件证据（`summary.json`/…）」→「每 case 9 件（`result`/`time_wall`/…/`orphans`）+ **run 级 `summary.json`**（合计 10 件）」。
  - `spec.md:98` C-GB-7、`spec.md:164`、`spec.md:283` 同步。
  - `checklist.md:25/61/131/195/212/264` 同步为「run 级 summary + case 级 9 件」。
  - `tasks.md:67/143`、`topology.md:134` 同步。
- **证据**：适配器实际结构 `README:70-84`（`<evidence-dir>/summary.json` + `<case-id>/` 9 件）；源码 `test_entry_adapter.py:1090`（summary 写 run 根）。

### HARD-5-3 校准 `time_wall.json` 字段

- **原文位置 → 修改后**：以适配器实际 schema 写（源码 `791-804`）：
  `case_id` / `case_timeout_s` / `whole_timeout_s` / `step_timeout_s` / `stall_s` / `approval{approved_overrun,human_approved,approval_ref,case_level,whole_level,effective_case_timeout_s,effective_whole_timeout_s}` / `wall_actual` / `wall_limit` / `wall_violation` / `wall_trigger` / `started_at` / `finished_at`。
  `resource` 在 `resources.json`；`cleanup/orphans` 在 `orphans.json`；观测结果在 `result.json`。GB-WALL 派生记录 `overrun/approved_exception` 从 `approval.approved_overrun` / `approval.human_approved` + `approval_ref` 映射，**不重定义适配器文件**。
- **落点**：`spec.md:206`、`checklist.md §7.2`（185-197）、`tasks.md:145`、`topology.md:134`、`checklist.md:131`。
- **证据**：源码 `test_entry_adapter.py:781-804`；`README:62/109`。

### HARD-5-4 删除错误的 `--offset` 适配器参数

- **原文位置 → 修改后**：`--offset` 不是适配器 CLI 参数（argparse `878-902` 无此项）。改为 **`--script-arg --offset --script-arg <N>`**（offset 属探针参数；`README:164-165` 支持 `-` 起首值）。
- **落点**：`spec.md:164`、`topology.md:133`、`tasks.md:101`、`checklist.md:258`。
- **证据**：全锚 `rg -- "--offset"` 仅出现在 `--script-arg --offset --script-arg <N>` 形式与 r4 历史记录中。

### HARD-5-5 纳入 1536 重载例外

- **原文位置 → 修改后**：在 `spec.md`（GB-I6、§5.4）、`topology.md`（§6.2）、`tasks.md`（§六）、`checklist.md`（§7.2/§六）各增一句：
  「仅 cherry renderer-browser / web typecheck 等重载运行器，因进程树 RSS 超 1024MB 被 `BLOCKED(resource)` 时，可经人类审批以 `--rss-limit-mb 1536 --approval-ref <ref>` 复跑；仍须 `avail≥6144MB`、记录实际 RSS 与审批引用；**不得再高**；不得把 `BLOCKED` 直接改写成 PASS（复跑通过才写 PASS，失败照实写 FAIL/UNDECIDABLE）。」
- **证据**：`AGENTS.md:416`（重载测试运行器例外）；`checklist §7.2` 的 `rss_max_mb` 增「默认 1024；1536 仅限该例外且须 `approval_ref`」。

### HARD-5-6 台账/闸门状态校正

- **原文位置 → 修改后**：
  - `tasks.md:74-77` 审查台账：T1=阻断、T1-R2=阻断、**T1-R3=阻断**、**T1-R4=阻断**（补行）、T1-R5=待回填；补 `r3_fix`/`r4` 记录。
  - `tasks.md:39` / `topology.md:137` GB0 产物补 `gn004_t1_r3_fix.md`、`gn004_t1_r4.md`。
  - `checklist.md:57/277/286`：CP-GB-0 判据改 **T1-R5**（T1/T1-R2/T1-R3/T1-R4 均阻断，记录见 ledger）；assert 改用 `gn004_t1_r5_done`。
  - 全锚状态头改 `T1-R3 阻断 → v4 修正 → T1-R4 阻断 → v5 修正 → 待 T1-R5`。
- **证据**：`ledger/gn004_t1_r3.md:5`（T1-R3=阻断）、`ledger/gn004_t1_r4.md:5`（T1-R4=阻断）。

### HARD-5-7 孤立路径 14 → 18

- **原文位置 → 修改后**：补 `B04-F12`、`B04-F13`、`B05-E08`、`B05-E10`；标注「**审计侧构造、待 R-05/GN-004 复核**」。
  - 18 条 = `B01-G09`；`B02-V10..V14`(5)；`B03-D08/D09/D11`(3)；`B04-F01/F03/F12/F13/F15/F16`(6)；`B05-E08/E10/E14`(3)。
- **落点**：`spec.md:160`、`topology.md:127/334`、`tasks.md:47/60/120`、`checklist.md:40/149`。
- **证据**：`ledger/gn004_t1_r4.md:109-110/226`（独立复算 §4.4/§4.5）。

### HARD-5-8 P1-i/j（+ P1-k）

- **P1-i**：`topology.md:131` GB-F1 依赖补 `GB-M2`（与 §五 L2 / §八 brief / tasks §二 一致）。
- **P1-j**：`checklist.md:38-39` 裸 `run_l*` 复算命令改适配器入口（`test_entry_adapter.py --script …`）；GB-A1 闭合信号「wall 四件套」改适配器证据。
- **P1-k**：`spec:74` 等 `445–454` 行号引用改为 `§4.13 F40`（避免行号漂移）。

---

## 二、修改文件清单

- `spec.md`、`topology.md`、`tasks.md`、`checklist.md`、`note.md`
- `ledger/gn004_t1_r4_fix.md`（本文件）

## 三、剩余项（不在本批宣布解决）

- **T1-R5 未执行**；本轮为文档修正，非执行验证。
- HARD-1/2/3 维持「已修净」，本轮仅复核未回退。
- 残余 18 项（checklist §六 R1–R18）仍待执行；所有 actual id 待回填/缺失。
- 18 条孤立路径的「扩展映射 / 豁免」须 GB-B1 决定并留痕。

---

## 四、机械复核（v5 落盘后 grep 证据）

| HARD-5 项 | 复核命令/证据 | 结果 |
|---|---|---|
| 1 闸门证据集 | `Select-String spec/topology/tasks/checklist -Pattern "每案四件套\|缺四件套\|wall 四件套"` | **0 命中**（仅 v5 修订记录/note 历史发现段保留原文引述） |
| 2 summary 位置 | `checklist` 命中 `run 级 summary` 行 13/27/40/45/49/63/133/217/269/287 | 全部为 run 级 summary + case 9 件 |
| 3 time_wall schema | `spec:208`、`checklist:§7.2`、`tasks:149`、`topology:136`、`checklist:133` | 均为 `approval{approved_overrun,human_approved,...}`；resource/cleanup 分文件 |
| 4 --offset | `spec:166`、`topology:135`、`tasks:105`、`checklist:263` | 均为 `--script-arg --offset --script-arg <N>`；无裸 `--offset` |
| 5 1536 例外 | `spec:69/217`、`topology:217`、`tasks:69/155/203`、`checklist:201/287` | 四锚各≥1 处 |
| 6 台账/闸门 | `tasks §1.4/§七`、`checklist CP-GB-0/§九` 均为 T1-R5；T1-R3/T1-R4=阻断 | 已校正 |
| 7 孤立路径 18 | `spec:162`、`topology:336`、`tasks:124`、`checklist:151` | 各含 `B04-F12`/`B04-F13`/`B05-E08`/`B05-E10` + 审计侧构造待复核 |
| 8 P1-i/j/k | `topology:133`（F1 依赖含 GB-M2）；`checklist:40-41`（经适配器）；行号引用改 `§4.13 F40` | 已修 |

> 本轮未执行任何测试 / 未起 dev / 未改产品码；仅为文档修正 + 复审。

---

## 五、T1-R5 复审结果（回填）

- **GN-004 T1-R5 = 警示放行（CAUTION-PASS）**；HARD=0 / P0=0 / P1=3 / P2=3 / SOFT_BLOCK=0。
- HARD-5 八项全部「已修净」；HARD-1/2/3 维持已修净。
- actual task_id = `ses_e4d3cc3bfffeqR0A0ebDfc7pTa`。
- 记录 = `ledger/gn004_t1_r5.md`。
- P1-1/P1-2/P1-3 已作机械修正；P2-1/P2-2/P2-3 保留为观察项（P2-3 治理面登记）。
