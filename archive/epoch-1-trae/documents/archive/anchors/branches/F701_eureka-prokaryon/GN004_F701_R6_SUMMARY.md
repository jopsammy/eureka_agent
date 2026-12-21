# GN-004 F701 R6 最终复审摘要

- **审查器 task_id**：`ses_e3c0ab910ffeT2hD1TE13qckY9`
- **结论**：**阻断（2 HARD；6 SOFT）**；不可提呈。
- **性质**：V3/M2/S5 收尾后的新独立 GN-004（不依赖 R5）。

## HARD（2）

### HARD-1 R5 摘要实体缺失却被记录为“在案”
- `spec.md:472` 输入 #3 写 `GN004_F701_R5_SUMMARY.md`；`note.md:335`、`tasks.md:6` 也引用；但文件实际不存在（`Test-Path=False`），R5 session `ses_e3c193843ffetCEcOnv01CyP4F` 无上交记录。
- **修**（本次已补 R5 摘要文件）：`GN004_F701_R5_SUMMARY.md` 已创建（task_id + 结论 + S5）；更新 spec/note/tasks 引用一致；确认 `spec.md:6` 与 §十二 口径统一。

### HARD-2 G-V3-a 触发点跨文档不一致
- 「E0 + VERDICT 后」：`spec.md:303/461`、`checklist.md:283`、`note.md:209`。
- 「F0 后」：`tasks.md:83/178`、`topology.md:365`。
- 且 spec 要求证据含「下一步（AR0）」，AR0 是 `F_n` 输出、F_n 只在 G-ROUND-GO 后启动 → 按 VERDICT 后开门，AR0 尚不存在，证据不可满足。
- **修**：统一为「**E0 + VERDICT → G-ROUND-GO 通过 → F0（AR0 产出）后**」；同步 `spec.md:303/461`、`checklist.md:283`、`note.md:209/353`；tasks/topology 已是 F0 后，保持。

## SOFT（6）
- SOFT-1 `checklist.md:79` CP0 写 v4-r4；`:80` CP0a 未写「待 R6」→ 改 v4-r5 / 待 R6。
- SOFT-2（高）M1/M2/M3 判定式引用 `manifest.m1_ratio/m2_ratio/queue_bound/mem(N)_threshold`，但 §4.2 机判块只定义 `relative_threshold/boolean_invariants/samples_*/window_ms/noise_floor_sigma`；队列上界与每 N 内存阈值未绑定 → 补绑定/字段；`checklist.md:320` SP-05 改「有条件」。
- SOFT-3 MIS 宽度：声明「宽 5/最大独立集」；独立重算可达性最大反链 = **6**（`{EXEC,METER,COMPAT,PREREG,COLD,READ}`）；5 是**层内最大集**。改称「level-synchronous width = 5；可达性最大反链 = 6」，或按真实反链调整调度；不要同时声称最大独立集与未缩宽。
- SOFT-4 S5-1 记录写「恢复 `baseline_fingerprint`」，但该字段 v4-r4 已删；改为「恢复 `source_fingerprint`（baseline_fingerprint 已删）」或说明只是重写被破坏行。
- SOFT-5 FC-15 写「adaptive/fixed」；其余均 fixed 先；改为「fixed 先 → adaptive 后」。
- SOFT-6 `topology.md:472` 诚实映射注「不复制数字」但第 11 条仍列数字；限定为「不复制核侧四指标数字」或第 11 条只留指针。

## 复审
修 2 HARD + 6 SOFT 后，全量复审（五件 + note + 字节扫描 + M2/M3 字段绑定 + G-V3-a 触发点 + MIS 口径）；无 HARD 才提呈。
