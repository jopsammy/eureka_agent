# GN-004 F701 全量复审 R4 摘要

- **审查器 task_id**：`ses_e3c697143ffe9Tt5cS9I0i0xtJ`
- **结论**：**阻断**（3 新 HARD；均为机判/门控未同步；不可提呈）。
- **R3 的 3 HARD**：已全部关闭（判定权、测量顺序、MIS-C 拆分）。
- **两项人类裁决**：N_sweep/N_declared、VERDICT 只 M1–M4 + 三闸门，已在 spec/tasks/checklist 主口径落地。

## HARD（3）

### HARD-1 `checklist §4.2` manifest 机判仍是 v3
- `checklist.md:135-150`：`:141` 无条件 `relative_threshold is not None`；`:142` `baseline_fingerprint`；无 `boolean_invariants`/scope 分支。
- spec v4：`:151-154` primary `source_fingerprint == prereg.baseline...`；`:156-159` secondary_aep `source_fingerprint == treatment_fixed.build_fingerprint`；`:163-167` `aep_oom`/`aep_split_brain` → `boolean_invariants[metric] is True` 且 `relative_threshold is None`。
- **修**：用 spec `:146-168` 的机判块**逐字替换** `checklist:131-152`；删 `baseline_fingerprint` 与无条件 `relative_threshold`；补 scope 分支、`boolean_invariants`、时序门；更正 v4 记录（N3-3/N3-6 已在 checklist 落地）。

### HARD-2 `checklist §4.1` red_first 双断言互斥 + 独立性路径不一致
- `checklist.md:119`：`set(red_first.keys()) == set(metrics) | {"M1_additional"}`；`:120` 又要求 `AEP-1..5` 在键内（不在 metrics）→ 不可同时成立。
- `:124` 用 `prereg.independence.verdict_owner`，集合却用顶层 `prereg.implementers`。
- **修**（二选一，写死）：
  - A（推荐）：`red_first` 为判据键命名空间；断言改 `keys ⊇ set(metrics) ∪ {"M1_additional","AEP-1".."AEP-5","honesty"}`（包含式；metrics 仍 9 项，AEP/诚实性不并入 metrics）；
  - B：独立 `red_first_invariants` 字段，`red_first` 只对 metrics 1:1。
  - 独立性统一为 `prereg.independence.{implementers,analysis_owner,gm_lead,verdict_owner}`。

### HARD-3 F 启动条件四处不一致（违反 H-7）
- 残留「未达标/AEP 异常 → F」：`spec.md:192/518/519`、`tasks.md:257`、`note.md:269`。
- 冲突图绕过 VERDICT：`topology.md:224` `{BASE,TREAT,SEM}→ANALYSIS→F→ARCH{n+1}`；`:326` `ANALYSIS→F`；`:389` F brief 只要求「VERDICT 之后」。
- **修**（统一 G-ROUND-GO = verdict met ∧ 语义门 ∧ AEP 门）：
  - `spec:192` → 未超越 → G-ROUND-GO 不过 → `A0-REWORK` + 新 `exp_id` 重跑（不启动 F）；连续 2 次 → L3。
  - `spec:518/519` → 不启动 F；修复重跑（AEP 回退 fixed）；连续 2 次 → L3。
  - `tasks:257` G-METRIC FAIL → 不启动 F；回迭代/修复重跑。
  - `topology:224` → `{BASE,TREAT,SEM}→ANALYSIS→VERDICT→F→ARCH{n+1}`；`:326` → `ANALYSIS→VERDICT→F`；`:389` → 「G-ROUND-GO 之后」；§七/§八补 G-ROUND-GO 定义。
  - `note:269` → 不启动 F；修复重跑。
  - 同步 `tasks:93/119`、`checklist:29/64/88` 为「G-ROUND-GO 之后」。

## SOFT（关键）
- S4-1 `topology.md:441` B1 `MIS-C-1..7` → `1..8`。
- S4-2 状态/计数残留：v3→v4；R1-only→R1+R2+R3；`topology:511/513`、`spec:6/22/443`、`tasks:6/35/132`、`note:9/224/253/299`。
- S4-3 `checklist.md:225-226` M2/M3 改为 `N_declared`/`N_sweep`。
- S4-4 F 条件摘要统一为「G-ROUND-GO 之后」：`tasks:93/119`、`checklist:29/64/88`。
- S4-5 `N_sweep` 类型定死 `array[int]`（`spec:130` vs `checklist:105`）。
- S4-6 路径补全：`topology:459-460`、`note:75` 仍 `.../httpapi/...`。
- S4-7 「in-process」残词：`topology:475/500`、`checklist:308`、`note:290` → 「多会话共享 executor」。
- S4-8 独立性路径统一（见 HARD-2）。
- S4-9 `note:155` v3 历史行加「v4 更正见 §4.2.2」。
- S4-10 v2 历史行改写注记，统一惯例（追加 v4 行）。
- S4-11/12 随 HARD-3/2。
- SP-05/SP-08 复判：当前「通过」改「有条件（修正后复判）」。
- 无新增人类价值裁决项。

## 完整复审
修 3 HARD + SOFT 后，全量重读五件 + note；重点复核 `checklist §4.1/§4.2` 与 spec 逐字一致、F 启动 = G-ROUND-GO、计数/残词、SP-05/SP-08；无 HARD 才进入 R5（新 GN-004）。
