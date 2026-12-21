# E0b 分析产物 · 复算说明

本目录为 `E0B-ANALYSIS` 的交付物（**只产分析草稿，不含判定**）。

| 文件 | 作用 |
|---|---|
| `E0B_ANALYSIS.md` | 分析草稿正文：四指标 + closed-loop 两口径表 + fake/real 一致性 + 与 E0 对照 + 诚实标注 |
| `e0b_table.json` | 机读表：每个数值一条 cell（`source` + `pointer` + `kind` + `fmt` + `value` + `display`）；`kind=raw` 直取 JSON、`kind=derived` 由输入 cell 复算、`kind=const` 为文本声明（无 JSON 承诺） |
| `consistency_check.py` | 一致性核对器：回读源 JSON → 复算 → 核对 md 表格是否印出同一串 |
| `README.md` | 本文件 |

## 1. 一键核对（推荐）

```powershell
cd D:\eureka_agent\test_reports\f701_eureka_prokaryon\run_e0b\analysis
python consistency_check.py
$LASTEXITCODE   # 0 = PASS，1 = FAIL
```

参考输出（本轮实测）：

```
[instrument] {"cells": 269, "raw": 204, "derived": 59, "const": 6, "aux_skipped_in_md": 12, "md_cells_matched": 257, "md_tables": 13, "md_rows": 89}
[green] base run: 0 fail(s)
[wall] 0.02s <= 60.0s
RESULT: PASS
```

`[instrument]` 行是**观测动作发生性证据**：`md_cells_matched` 必须等于非 aux 的 cell 数（257 = 269 − 12），否则说明表格数字没被读到 → 脚本直接判 `当前不可判定`（退出码 1）。

## 2. 先红后绿（判据能红）

```powershell
python consistency_check.py --self-test
```

会做 4 类反事实变异并**要求全部被检出**（否则判据不可用、退出码 1）：

| 变异 | 期望 |
|---|---|
| `raw-value`：把某 `raw` cell 的声称值 +0.123 | 与源 JSON 不符 → FAIL |
| `derived-value`：把某 `derived` cell 的声称值 ×2+1 | 复算不符 → FAIL |
| `display-string`：改某 cell 的显示串为 `9.999` | md 未印出 → FAIL |
| `md-number`：把 md 里某 3 位小数的数字改掉 | md 与复算不符 → FAIL |

本轮实测：`4/4 detected`，`RESULT: PASS`，退出码 0。

## 3. 不经 `e0b_table.json` 的独立抽查

以下命令直接从源 JSON 取值，可与 `E0B_ANALYSIS.md` 表格逐项对照（路径相对 `D:\eureka_agent\test_reports\f701_eureka_prokaryon`）。

**T1 closed-loop M2（cps / eps_window / ev/session / queue / window_share）**

```powershell
python -c "import json;d=json.load(open(r'run_e0b\baseline\fake_n20_r1\M2LOOP.baseline.json',encoding='utf-8'));v=d['value'];print(v['completed_sessions_per_s'],v['events_per_s_window'],v['events_per_session'],v['queue_depth_max'],v['window_share'])"
python -c "import json;d=json.load(open(r'run_e0b\baseline\fake_r1\M2LOOP.baseline.json',encoding='utf-8'));v=d['value'];print(d['status'],v['completed_sessions'],v['queue_depth_max'])"
python -c "import json;d=json.load(open(r'run_e0b\baseline\real_r1\M2LOOP.baseline.json',encoding='utf-8'));v=d['value'];print(v['completed_sessions_per_s'],v['events_per_s_window'],v['window_share'])"
python -c "import json;d=json.load(open(r'run_e0b\treatment\fake2_n20_r1\M2LOOP.fixed.json',encoding='utf-8'));v=d['value'];print(v['completed_sessions_per_s'],v['events_per_s_window'],v['events_per_session'],v['queue_depth_max'])"
python -c "import json;d=json.load(open(r'run_e0b\treatment\fake2_n100_r1\M2LOOP.fixed.json',encoding='utf-8'));v=d['value'];print(v['completed_sessions_per_s'],v['queue_depth_max'])"
python -c "import json;d=json.load(open(r'run_e0b\treatment\real2_n20_r1\M2LOOP.fixed.json',encoding='utf-8'));v=d['value'];print(v['completed_sessions_per_s'],v['events_per_s_window'],v['completed_sessions'])"
```

**T3 分解恒等式（cps = eps_window ÷ (ev_in_window/completed)）**

```powershell
python -c "import json;d=json.load(open(r'run_e0b\treatment\fake2_n20_r1\M2LOOP.fixed.json',encoding='utf-8'));v=d['value'];print(v['events_per_s_window']/(v['events_in_window']/v['completed_sessions']), v['completed_sessions_per_s'])"
```

**T4 / T4B 门限与四指标**

```powershell
python -c "import json;m=json.load(open(r'run_e0b\threshold_manifest.json',encoding='utf-8'))['metrics'];print(m['A_main_kernel']['require_treat_p50_ms_le'],m['A_main_kernel']['m1_ratio'],m['throughput_queue']['require_treat_cps_ge'],m['throughput_queue']['queue_bound'],m['memory_per_session']['mem_threshold'])"
python -c "import json;print(json.load(open(r'run_e0b\m1m3\base\M1.baseline.json',encoding='utf-8'))['value'],json.load(open(r'run_e0b\m1m3\a0\M1.fixed.json',encoding='utf-8'))['value'])"
python -c "import json;print(json.load(open(r'run_e0b\m1m3\base\M3.baseline.json',encoding='utf-8'))['value'],json.load(open(r'run_e0b\m1m3\a0\M3.fixed.json',encoding='utf-8'))['value'])"
python -c "import json;print(json.load(open(r'run_0\baseline\M4.baseline.json',encoding='utf-8'))['value'],json.load(open(r'run_0\treatment_fixed\M4.fixed.json',encoding='utf-8'))['value'])"
```

**T5 与 E0 对照（同口径 5s 窗 eps / M1 / M3 / 12.9×）**

```powershell
python -c "import json;print(json.load(open(r'run_0\baseline\M2.baseline.json',encoding='utf-8'))['value'],json.load(open(r'run_0\treatment_fixed\M2.fixed.json',encoding='utf-8'))['value'])"
python -c "import json;d=json.load(open(r'run_0\diag\normalization.json',encoding='utf-8'))['decomposition'];print(d['verdict_required_eps'],d['gap_ratio_required_over_actual'])"
```

**T8 real 均值 / T9 费用字段**

```powershell
python -c "import json;rs=[json.load(open(p,encoding='utf-8'))['value'] for p in (r'run_e0b\baseline\real_r1\M2LOOP.baseline.json',r'run_e0b\baseline\real_r2\M2LOOP.baseline.json')];print(sum(x['completed_sessions_per_s'] for x in rs)/2)"
python -c "import json;rs=[json.load(open(p,encoding='utf-8'))['value'] for p in (r'run_e0b\treatment\real2_n20_r1\M2LOOP.fixed.json',r'run_e0b\treatment\real2_n20_r2\M2LOOP.fixed.json')];print(sum(x['completed_sessions_per_s'] for x in rs)/2)"
python -c "import json;s=json.load(open(r'run_e0b\treatment\real2_n20_r1\M2LOOP.fixed.json',encoding='utf-8'))['evidence']['summary'];print(s['api_calls'],s['billable_calls'])"
```

## 4. 口径与边界（复算时容易踩的点）

1. **`source` 相对 `D:\eureka_agent`**：`e0b_table.json#/source_root` = `test_reports/f701_eureka_prokaryon`，`consistency_check.py` 会从脚本位置上溯 4 级到仓根再拼路径。
2. **两条 treatment 家族不可混用**：主表（T1–T3、T8、T9）用 **A1 家族** `treatment/{fake2_*,real2_*}`（每会话 5–6 事件、含模型输出事件）；`treatment/{fake_n*,real_n*}` 是 **A0-only 家族**（每会话 3 事件），只在 T6 单列。
3. **`T1` 的 `status` 不是判定**：它是 case JSON 的 `/status`（探针负载闸门）。`BLOCKED`/`FAIL`/`UNDECIDABLE` 均按原字段转述，**未被改写为 0 或通过**。
4. **M1/M3 的 in-run 门限是占位值**：`run_e0b/m1m3/*/*.harness.json` 是 `harness_plumbing_only`（`m1_ratio=1.0`、`p50_ms=5000`、`mem_threshold` 1024 MB）。门限一律取 `run_e0b/threshold_manifest.json`。
5. **`429=0` 无机读证据**：JSON 无 429/rate-limit 字段；日志检索 `429` 与 `rate.?limit|too many requests` 均 0 命中。正文按 `[证据不足]` 标注，未计入 PASS。
6. **探针 `events_per_session` 为 `null`**（窗内 0 完成）时显示 `n/a`，**不是 0**。
7. **不覆盖的数值**：正文中标 `[doc]` 的（E0 诊断的 13.732 / 7.863 / 1.71 / 4.46 / 5.95 等）来自 `run_0/diag/E0_M2_DIAG.md` 文字，不由本脚本复算。
