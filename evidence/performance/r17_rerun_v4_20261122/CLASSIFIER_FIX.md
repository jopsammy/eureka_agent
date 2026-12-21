# CLASSIFIER_FIX — R17-RERUN-V4 `product_anomaly()` 器械分类器修复与复算

> 写面：`test_reports/r17_rerun_v4_20261122/**`（测试域）。未改产品 / `public/` / `current-note` / dev-77 / 共享面 / Cherry；未运行采样，未启停任何栈，无 CDP。
> 状态：修复 + 红先证 + 离线复算已完成；**不宣称产品闭合**（见 §7 残留）。

## 1. 缺陷

run 级 verdict 被一个器械自检不成立的样本污染成 `FAIL`。

- 位置（修复前）：`test_reports/r17_rerun_v4_20261122/_harness/v4_common.py:448-474` `product_anomaly()`
- root 臂只判 `terminal_count != 1`（`v4_common.py:463-466`），**不校验** `verdict != "UNDECIDABLE"`、器械自检 `selfcheck.ok`、观测是否真的发生。
- 触发样本：`R17ROOTV4-S2-02-20261122T070808Z`
  - `verdict=UNDECIDABLE` / `reason=selfcheck_failed`
  - `stop_pilot.json.selfcheck = {mo_hits_gt0:true, terminal_ingress_gt0:false, ok:false}`
  - `terminal_count=0`（自检失败时写入的 0，不是实测计数）
  - → 旧实现返回 `True`，`run_r17_root_n21_v4.py:1178-1185` 的 `anomalies` 分支把 run 级 verdict 写成 `FAIL`。
- 契约冲突：`COMPARISON_CONTRACT_V4.md §6` —— `FAIL` 需「器械自检成立，某逐环判据确实不满足，**且样本量足够判**」；`n<21 + 预算耗尽 = UNDECIDABLE(insufficient_valid_samples)`，不得写 FAIL。
- 归因来源：`runs/R17_ROOT_N21V4/LEAF_N21R_FINDINGS.md §3`（叶 N21-R 已确证，本叶作为事实输入）。

## 2. 改法

文件：`_harness/v4_common.py`

| 项 | 修复前 | 修复后 |
|---|---|---|
| 行号 | `448-474` | `447-525`（新增 `_measured_int` @448、`_selfcheck_ok` @458、`product_anomaly` @473） |
| 器械门槛 | 无 | `verdict != "UNDECIDABLE"`；`selfcheck.ok is False → False`；`verdict != "PASS"` 时必须 `selfcheck.ok is True` |
| 指针门槛 | `trusted_n` / `hit_inAnchor` / `t_stop_from_trusted` / `dom_click_used` | 同上 + `pointer_mode == "real"` |
| root 臂 | `terminal_count != 1`（含 None→False，但 0→True） | `terminal_count` 必须是实测整数；`terminal_count==0` 且 `selfcheck.ok` 非 True → `False`；仍需 `max_node >= 10`；保留 `reason.startswith("terminal_count=")` |
| child 臂 | `target_terminal_count != 1` | `target_terminal_count` 必须为实测整数 **且** `selfcheck.ok is True` |
| 未知自检 | 视为可判 | `selfcheck`/`selfcheck_ok` 缺省 = `None`（未知）→ 只有 `verdict=="PASS"` 才可能异常；child 臂必须显式 `selfcheck.ok is True` |

`selfcheck` 读取顺序：样本行内 `selfcheck.ok`（stop_pilot 形状）→ `selfcheck_ok` bool → 缺省 `None`。**未改** `extract_sample` 的样本 schema、**未改** `validate_sample`（valid 定义）、**未改**任何样本的 `valid` 标志、**未改** `samples.jsonl`。

两个 runner 的 run 级聚合段（`run_r17_root_n21_v4.py:1178-1199`、`run_p5_ss_n21_v4.py:1172-1206`）**未改**：其分支顺序为 `global_stop verdict > anomalies(FAIL) > valid_n>=21 > 预算耗尽(UNDECIDABLE)`，修复分类器后 anomalies 集合正确收缩，n<21 自然落入 `UNDECIDABLE(insufficient_valid_samples)`。

## 3. 红先证（两跑制）

文件：`_harness/redfirst_v4.py`（新增 `product_anomaly` 块；旧 root/p5 用例原样保留，新增用例单列）。
RED 基线 = 冻结的修复前谓词副本 `_legacy_product_anomaly_root/_child`（仅作反事实，不参与产品逻辑）。

| 用例 | kind | legacy（修复前） | 新谓词 | 断言 | ok |
|---|---|---|---|---|---|
| `root::anomaly_undecidable_selfcheck_fail`（UNDECIDABLE, selfcheck.ok=false, terminal_count=0, trusted_n=2, hit_inAnchor=true, max_node=10） | RED | **True** | **False** | `assert anomaly is True` → AssertionError | ✅ |
| `root::anomaly_pass_terminal_2`（PASS, selfcheck ok, terminal_count=2, max_node=10） | GREEN | True | **True** | `assert anomaly is True` 通过 | ✅ |
| `root::anomaly_pass_terminal_1`（PASS, terminal_count=1，正常） | GREEN | False | **False** | `assert anomaly is True` → AssertionError | ✅ |
| `child::anomaly_undecidable_selfcheck_fail`（UNDECIDABLE, selfcheck.ok=false, target_terminal_count=0） | RED | **True** | **False** | `assert anomaly is True` → AssertionError | ✅ |
| `child::anomaly_pass_target_terminal_2`（PASS, selfcheck ok, target_terminal_count=2） | GREEN | True | **True** | `assert anomaly is True` 通过 | ✅ |

结果文件：`_harness/redfirst_v4.json`（`product_anomaly.pair_ok=true`；整体 `overall=PASS`，`red_cases=25`、`green_cases=14`、`failed=[]`）。

## 4. 复算前后

| run | 旧 verdict（原文保留） | 复算 verdict | valid_n | attempts | segments | 预算 | product_anomaly 旧→新 |
|---|---|---|---|---|---|---|---|
| `R17_ROOT_N21V4` | `FAIL` — instrument-established product anomaly in 1 case(s) | `UNDECIDABLE(insufficient_valid_samples)` — budget exhausted: valid_n=7 < 21 (attempts=39/60, segments=8/8, wall=3127.0s/3600s) | 7 | 39 | 8/8 | 耗尽 | 1 → 0 |
| `P5_SS_N21V4` | `UNDECIDABLE(insufficient_valid_samples)` — wall reserve exhausted before a controlled restart | `UNDECIDABLE(insufficient_valid_samples)` — 同上口径（valid_n=0 < 21） | 0 | 34 | 8/8 | 耗尽 | 0 → 0 |

D_total / identity / resources 复算（与 SUMMARY 原值一致）：

- root：`D_total n=7 p50=763.4 p95=845.9 min=679.6 max=845.9 mean=762.5`；`identity 7×0.0ms`（`instrument_consistency(t_ui-t_stop)`）；`rss_peak=57.1MB`、`avail_min=7832.2MB`。
- p5：`valid_n=0`，D_total/identity 为空（n=0）；`rss_peak=56.7MB`、`avail_min=7706.5MB`。

## 5. valid 不变证据

- `valid_n` 直接取 **既有 `valid` 标志**求和（未重新推导、未改动）：root 7、p5 0，与 `SUMMARY.json.valid_n` 断言相等。
- `samples.jsonl` 字节级不变（复算脚本内前后 sha256 断言 + 记录）：
  - root：`d1253f051f0bf0871a1eb610ef07ba684d3ffd245917e744f557944f7ed3855d`
  - p5：`b0653a126dff2aeabdba593954730ce922d9c4b23acd6de3b532fb442f55ca29`
- `validate_sample`（CONTRACT_V4 §5 冻结定义）未改。

## 6. 产物与复算命令

产物：

- `_harness/v4_common.py` — 分类器修复
- `_harness/redfirst_v4.py` / `_harness/redfirst_v4.json` — 红先证（旧用例保留 + 新用例单列）
- `_harness/recompute_v4_verdict.py` — 离线复算脚本（只读 samples，不改 valid）
- `runs/R17_ROOT_N21V4/SUMMARY.recomputed.json`、`runs/P5_SS_N21V4/SUMMARY.recomputed.json`
- `runs/<run>/SUMMARY.json` — 追加 `recomputed_verdict` / `recompute_reason` / `recomputed_product_anomaly_*` / `recompute_evidence`（原 `verdict` 未改）
- `runs/<run>/REPORT.md` — 顶部追加 `## 复算裁定` 段（原 `**Verdict: FAIL**` 原文保留）
- 本文件

命令（离线；无栈、无 CDP、无采样）：

```powershell
python -c "import ast; [ast.parse(open(p, encoding='utf-8').read()) for p in [r'test_reports/r17_rerun_v4_20261122/_harness/v4_common.py', r'test_reports/r17_rerun_v4_20261122/_harness/redfirst_v4.py', r'test_reports/r17_rerun_v4_20261122/_harness/recompute_v4_verdict.py']]; print('ast OK')"
python test_reports/r17_rerun_v4_20261122/_harness/redfirst_v4.py
python test_reports/r17_rerun_v4_20261122/_harness/recompute_v4_verdict.py
```

`redfirst_v4.py` 退出码 0 且输出 `overall: PASS`；`recompute_v4_verdict.py` 对每个 run 打印 `old_verdict` / `new_verdict` / `valid_n` / `samples_sha256`。

## 7. 残留（不宣称）

- 本轮**不**回答产品性能回归、F701-a、全局闭合、人类活测结论；未重采样、未改变任何样本量。
- 修复后 `FAIL` 在本器械上实际不可达（`stop_pilot` 把 `selfcheck_fail` / `terminal_count!=1` / 无 DOM flip 全部折叠为 `UNDECIDABLE`）；`product_anomaly` 仍保留为「器械成立的产品红」判据，供未来器械显式给出 `selfcheck.ok=true` 的实测红时使用。
- child 臂新增 `selfcheck.ok is True` 要求对现有 P5 数据无行为变化（其 anomaly 原本已为 0），属预防性收紧，未做独立活测验证。
- 复算只回放既有样本与既有预算事实（`segments.jsonl` 计数、`SUMMARY.budget.elapsed_s`、`stop.reason`），不重建采样过程；`resources` 为 SUMMARY 结转（样本行不含该数据）。
