# GN-004 F701 全量重审 R3 摘要

- **审查器 task_id**：`ses_e3c697143ffe9Tt5cS9I0i0xtJ`
- **结论**：**阻断**（3 残留 HARD；若干 SOFT；不可提呈）。
- **R2 的 2 HARD**：已实质关闭（M1/M4 共同端点；E_n-VERDICT）。
- **性质**：3 HARD 均为 v2 文本残留，不是架构问题。

## HARD（3）

### HARD-1 判定权残留（违反 H-7 / FC-28）
- `topology.md:120` 仍写「判定权不属于 ANALYSIS（在 `GN-METRIC` / `GN-REVIEW`）」。
- 与 `spec.md:77/89/423/550`、`topology.md:84/342`、`tasks.md:165`、`checklist.md:230` 的「E_n-VERDICT 独立裁判；GN 只做跨轮复核」冲突。
- **修**：改为「判定权属于 `E{n}-VERDICT`（独立 owner，非 A/ANALYSIS/G-M 组长）；GN-METRIC/GN-REVIEW 只做跨轮复核与最终裁决」；全文检索 `判定权`/`GN-METRIC` 上下文，清除第二处残留。

### HARD-2 测量顺序残留（adaptive 先）
- `topology.md:321` 仍写 `BASE → TA → TF → SEM`（TA=adaptive，TF=fixed）。
- 与 fixed-first 的 `topology.md:59/85-86/188/293/331`、`spec.md:162`、`tasks.md:89/115/161`、门边 G4/G5 冲突；按此行执行 → `secondary_aep` manifest 无法派生 → BLOCKED。
- **修**：改为 `BASE → TF(fixed) → TA(adaptive) → SEM`；检查全部 TA/TF 顺序引用。

### HARD-3 MIS-C-2 含 BASE（与 E3 冲突）
- `topology.md:265` `MIS-C-2 = {COLD, READ, BASE}`；`topology.md:233` 又说「排程以 MIS-C 为准」；E3（`topology.md:190`）规定测量窗内禁构建/子代理/另一臂。
- **修**：`MIS-C-2 = {COLD, READ}`（宽 2）；`MIS-C-3 = {BASE}`（宽 1，独占测量窗）；顺延编号；更新 `topology.md:275` 组数与 `tasks.md:122`；**宽度仍 5**；MIS-D 不变。

## SOFT（关键）
- S-15：`spec.md` 锚 `AEP_DESIGN §6`，但设计文档 §6 第 3 项是「真相单写」；加映射说明或以 spec 五项为准。
- S-16：`spec.md:221` 仍「100 in-process 7–246MB」、`:371`「in-process 约束税」→ 改为「多会话共享 executor」。
- S-17：部分修（HARD-3）。
- S-20：`checklist.md:116` 仍 `len(red_first)==len(metrics)`（9 vs 13），不是名称 1:1；改为按名称映射。
- S-21：`N_declared` 单整数 vs M3 的 N=1/10/50/100 扫描；需口径（见待裁）。
- S-23：`tasks.md:219` 仍「BASE 现场登记」指纹；改为「预注册登记计划指纹；BASE/TREAT 现场校验」。
- S-25：`spec.md:218` 未写回 `170.4=store→commit / 48.4=commit→DOM / 231.4=渲染总段`；`note.md:144` 记录错配。
- S-26：`spec.md:292-293` 仍 `.../httpapi/...` 省略；补全路径。
- N3-1：`verdict.result=="met"` 只断 M1–M4，tasks go/no-go 还含语义三项 + AEP；需口径（见待裁）。
- N3-2：`prereg.independence.*` / `implementers` / `analysis_owner` / `gm_lead` 不在 §4.1 15 字段模板；补字段。
- N3-3：`secondary_aep` manifest 指纹应取 `treatment_fixed` 而非 baseline；按 scope 区分。
- N3-4：计数/状态残留：9 工作流（实 10）、9 推断（实 12）、v2（实 v3）、R1-only 记录。
- N3-5：`spec.md:209`「GN 只判 M1–M4」易读成 GN 不判语义；改为「GN 指标裁决只用 M1–M4；语义另由 GN-SEM」。
- N3-6：`aep_oom`/`aep_split_brain` 布尔不变量 vs `relative_threshold` 非空；分 `boolean_invariants`。
- N3-7：CP3 含 G3 时序，BASE 时不可闭合；拆 CP3a/CP3b。
- N3-8：S-23/25/26 记录与实际不符；更正变更记录 + 补做。

## 待人类裁（2）
1. **N_declared 口径**：单整数 vs N 扫描集合。
2. **VERDICT met 范围**：只 M1–M4，还是含语义/AEP。

## 完整重审
修 3 HARD + SOFT 后，全量重读五件 + note；重点复核 `topology:120/321/265`、S-23/25/26、N3-1..N3-8、计数残留；无 HARD 才提呈。
