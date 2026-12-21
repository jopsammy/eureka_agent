# task_id 可观测性声明（叶侧）

- 角色：W72-A 独立复核叶（blind independent recompute leaf）。
- **本叶自身无法读取其 `task_id`**：按 rules-7-a，`task_id` 由**拉起方**从 `task` 工具返回结果捕获并逐字登记；叶侧会话环境不暴露该值。
- 环境证据：`Get-ChildItem Env:` 中与 opencode 相关仅 `OPENCODE=1`、`OPENCODE_PID=28652`、`WT_SESSION=...`；**无 `task_id` / `ses_...` 字段**。
- 结论：`task_id = 当前不可判定（叶侧不可见）`；应由拉起方从 task 工具返回逐字补登记。
- 未读取、未 import `scale_model.py`（保持盲独立）。

## 产出文件（均在 f38b_w72a_indep_verify\）
- `sim_indep.py`（自建模拟器，代码级 deadline 115s，固定种子）
- `indep_table.json`（RAW+CAPPED 双解读表、逐格 diff、N*、Spearman、三问、compare）
- `SUMMARY.md`（表 + 对照 + 诊断）
- `scratch_cap.py` / `inspect.py`（诊断辅助）
