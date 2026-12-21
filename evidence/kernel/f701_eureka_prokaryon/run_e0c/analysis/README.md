# E0c 分析产物 · 复算说明

本目录为 `E0C-ANALYSIS` 的交付物（**只产分析草稿，不含判定**）。

| 文件 | 作用 |
|---|---|
| `E0C_ANALYSIS.md` | 分析草稿正文：四指标（含原始与归一化）+ fake/real 表 + SEM 对比 + AEP 状态 + 诚实标注 |
| `e0c_table.json` | 机读表：每个数值一个 cell（`source` + `pointer` + `kind` + `fmt` + `value` + `display`）；`kind=raw` 直取 JSON、`kind=derived` 由输入 cell 复算、`kind=const` 为文本声明或外部门限 |
| `consistency_check.py` | 一致性核对器：回读源 JSON → 复算 → 核对 md 表格是否印出同一串 |
| `README.md` | 本文件 |

## 1. 一键核对（推荐）

```powershell
cd D:\eureka_agent\test_reports\f701_eureka_prokaryon\run_e0c\analysis
python consistency_check.py
$LASTEXITCODE   # 0 = PASS；1 = FAIL
```

参考输出（本轮实测）：

```
[instrument] {"cells": 320, "raw": 259, "derived": 36, "const": 25, "aux_skipped_in_md": 28, "md_cells_matched": 292, "md_cells_expected": 292, "md_tables": 10, "md_rows": 82}
[green] base run: 0 fail(s)
[wall] 0.02s <= 120.0s
RESULT: PASS
```

`[instrument]` 行是**观测动作发生性证据**：`md_cells_matched` 必须等于 `md_cells_expected`（292 = 320 − 28 个 aux），否则说明表格数字没被读到 → 脚本直接判 `当前不可判定`（退出码 1）。

## 2. 先红后绿（判据能红）

```powershell
python consistency_check.py --self-test
```

会做 4 类反事实变异，**要求全部被检出**（否则判据不可用、退出码 1）：

| 变异 | 期望 |
|---|---|
| `raw-value`：把某 `raw` cell 的声称值 +0.123 | 与源 JSON 不符 → FAIL |
| `derived-value`：把某 `derived` cell 的声称值 ×2+1 | 复算不符 → FAIL |
| `display-string`：改某 cell 的显示串为 `9.999` | md 未印出 → FAIL |
| `md-number`：把 md 里某个复算数字改掉 | md 与复算不符 → FAIL |

本轮实测：`4/4 detected`，`RESULT: PASS`，退出码 0。

## 3. 不经 `e0c_table.json` 的独立抽查

以下命令直接从源 JSON 取值，可与 `E0C_ANALYSIS.md` 表格逐项对照（路径相对 `D:\eureka_agent\test_reports\f701_eureka_prokaryon`）。

**T2 closed-loop M2（real / fake，cps / eps_window）**

```powershell
python -c "import json;v=json.load(open(r'run_e0c\real_base_r1\M2LOOP.baseline.json',encoding='utf-8'))['value'];print(v['completed_sessions'],v['completed_sessions_per_s'],v['events_per_s_window'])"
python -c "import json;v=json.load(open(r'run_e0c\real_fixed_r1\M2LOOP.fixed.json',encoding='utf-8'))['value'];print(v['completed_sessions'],v['completed_sessions_per_s'],v['events_per_s_window'])"
python -c "import json;v=json.load(open(r'run_e0c\real_adaptive_r1\M2LOOP.adaptive.json',encoding='utf-8'))['value'];print(v['completed_sessions_per_s'],v['events_per_s_window'])"
python -c "import json;d=json.load(open(r'run_e0c\fake_base_r1\M2LOOP.baseline.json',encoding='utf-8'));print(d['status'],d['value']['completed_sessions'],d['reason'])"
python -c "import json;v=json.load(open(r'run_e0c\fake_fixed_r1\M2LOOP.fixed.json',encoding='utf-8'))['value'];print(v['completed_sessions_per_s'],v['events_per_s_window'])"
```

**T1 四指标（M1/M3 复用 E0b；M4 取 E0c）**

```powershell
python -c "import json;print(json.load(open(r'run_e0b\m1m3\base\M1.baseline.json',encoding='utf-8'))['value'],json.load(open(r'run_e0b\m1m3\a0\M1.fixed.json',encoding='utf-8'))['value'])"
python -c "import json;print(json.load(open(r'run_e0b\m1m3\base\M3.baseline.json',encoding='utf-8'))['value'],json.load(open(r'run_e0b\m1m3\a0\M3.fixed.json',encoding='utf-8'))['value'])"
python -c "import json;m=json.load(open(r'run_e0c\threshold_manifest.json',encoding='utf-8'))['metrics'];print(m['A_main_kernel']['require_treat_p50_ms_le'],m['throughput_queue']['require_treat_cps_ge'],m['memory_per_session']['mem_threshold'])"
python -c "import json;print(json.load(open(r'run_e0c\m4_base\M4.baseline.json',encoding='utf-8'))['value'],json.load(open(r'run_e0c\m4_fixed\M4.fixed.json',encoding='utf-8'))['value'])"
```

**T5 SEM（等价/差异项）**

```powershell
python -c "import json;d=json.load(open(r'run_e0c\sem_compare_real.json',encoding='utf-8'));print(d['equivalent_on'],d['differs_on'])"
python -c "import json;d=json.load(open(r'run_e0c\sem_compare_fake.json',encoding='utf-8'));print(d['equivalent_on'],d['differs_on'])"
python -c "import json;d=json.load(open(r'run_e0c\sem_compare_fake_vs_real_a0.json',encoding='utf-8'));print(d['equivalent_on'],d['differs_on'])"
```

**T6 AEP**

```powershell
python -c "import json;d=json.load(open(r'run_e0c\aep_fixed\AEP.fixed.json',encoding='utf-8'));print(d['status'],d['reason']);print(d['value'])"
python -c "import json;d=json.load(open(r'run_e0c\aep_adaptive\AEP.adaptive.json',encoding='utf-8'));print(d['status'],d['reason'])"
```

## 4. 口径与边界（复算时容易踩的点）

1. **`source` 相对仓根**：`e0c_table.json#/source_root` = `test_reports/f701_eureka_prokaryon`，`consistency_check.py` 从脚本位置上溯 4 级到仓根再拼路径。
2. **`status` 不是判定**：T1–T6 的 `status` / `judgement` / `PASS` / `UNDECIDABLE` 均为源 JSON 字段转述，**未被改写成 0 或 pass**；`BLOCKED` / `UNDECIDABLE` ≠ 0 ≠ 通过。
3. **`events_per_session` 为 `null` 时显示 `n/a`**（窗内 0 完成），**不是 0**。
4. **M1/M3 复用 E0b**：E0c 未重跑，数值取 `run_e0b/m1m3/**`（同代码 A1）；`M3.baseline.json` 的 `status=UNDECIDABLE`（RSS 不可读）已在 §1 / §7 标注。
5. **AEP 为 fake provider**：`aep_fixed/case_meta.json#/provider=fake`；AEP 结论只在 fake 面成立。
6. **`aep_migration` 的 `migrations_total` 本 run 为 `null`**：其 PASS 依据是三会话 `seq_gapless=true`（见 `E0C_ANALYSIS.md` §6 末条）。
7. **N=50 / N=100 未跑**、**实测 N=20 < prereg n_min=40**：见 `E0C_ANALYSIS.md` §1 / §7；不静默降 N、不改口径。
