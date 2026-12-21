# CHANGES — completed bucket (natural_completion) · R17-RERUN-V4 leaf UD-SAMPLE

> 写面：仅 `test_reports/**`（本文件 + harness）。**未改产品 / public / current-note / Cherry / 共享面。**
> 属性：测试器械改动 + 离线性红先证。**不构成任何产品闭合结论。**
> 说明：本任务 brief 的写面不含 `.trae/documents/`，故变更记录落 V4 目录（rules-6 的精神：先写后改、可回溯）。

## 1. 动机（人类裁决 C）

R17 root-stop KPI 只应统计「被 root pause 真实打断」的样本。若 root 在 pause 之前（pre-stop）已在核真值里 `session.terminal reason==completed`，它是**自然完成**（agent 自己跑完），既不应计入 root-stop KPI，也不应算作 DOM flip 缺口（`invalid(dom_flip_missing)`）。需要单列 `natural_completion` 桶。

## 2. 改动（file:line）

### 2.1 `test_reports/r17_rerun_v4_20261122/_harness/v4_common.py`（纯函数，side-effect-free）

- `SAMPLE_FIELDS` 追加 `pre_stop_root_terminal_reason` / `natural_completion`。
- `extract_sample`（root arm）读取 `rec.root_truth_before_pause.terminal_reason` → `pre_stop_root_terminal_reason`；`natural_completion = rec.natural_completion or (root and (pre_stop=="completed" or terminal_reason=="completed"))`。
- 新增 `is_natural_completion(s)`：仅 root arm；pre-stop 或 observed terminal reason==completed 或显式 flag。
- `validate_sample`：**最先**判 `is_natural_completion` → `{valid:False, invalid_reason:"natural_completion"}`（其后判据字段不变）。
- `classify_invalid`：`natural_completion` / `invalid(natural_completion)` → `invalid(natural_completion)`（新增独立类，不再落入 `invalid(dom_flip_missing)`）。

### 2.2 `test_reports/r17/_harness/stop_pilot_r17.py`（pre-pause 分流）

- 既有 pre-pause 真值读取 `root_truth_before_pause` 保留。
- **仅** `terminal_reason=="completed"` → 早退 `invalid(natural_completion)` + `natural_completion=True`（`gate_class=root_completed`）。
- `interrupted/cancelled/failed` **不再**被 pre-pause 早退（原 `root_already_completed` 早退移除），落回 root-stop 测量（F1 flip 检查）。`root_already_completed()` 函数保留定义，未再调用。

### 2.3 `test_reports/r17_rerun_v4_20261122/_harness/run_r17_root_n21_v4.py`（summary/report）

- `_build_summary` 追加 `natural_completion_n` / `natural_completion_cases` / note；`valid_n` 天然不含 natural（validate 已排除）。
- `_write_report` 追加 natural_completion 桶单列行。

## 3. 红先证（离线）

`_harness/redfirst_completed_v4.py` → `_harness/redfirst_completed_v4.json`：

```text
green_n=5 green_fail_n=0 red_n=4 red_fail_n=0 all_ok=true
```

- GREEN：completed → 非 KPI + class `invalid(natural_completion)`；interrupted → 仍 KPI（valid True）；failed → 非 natural 且仍可 root-stop；pre-stop completed 对 observed interrupted 仍具决定性；单标记消融（仅去 completed 标记 → valid 由 False 变 True）证明非恒真。
- RED（反事实，均如期 AssertionError）：completed 当 KPI / interrupted 当 natural / classify 映射错 / failed 当 natural。

## 4. 未闭合 / 边界

- 本改动仅 harness；真实栈上「completed 是否被正确分流」须由 D/E/F 的 live 采样回读（本文件不宣称）。
- `failed` 从「pre-pause 早退」改为「落回 root-stop」是按 brief item 2 的字面实现；若上游期望 `failed` 仍早退，需人类另行裁决。
