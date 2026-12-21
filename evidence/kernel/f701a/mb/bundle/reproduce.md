# F701-a-MB baseline bundle reproduce

env_id: `483ce87b`  ·  measurement_scope: `fixture`  ·  closure_state: `未闭合`  ·  is_gate: `false`

所有命令经唯一入口 `test_reports/_harness/test_entry_adapter.py`；`<utc>` 替换为当前 UTC 时间戳。
`case=120s / whole=120s / step=30s / stall=30s`；九件套齐才算证据。

## 1 环境与 CP0

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/cp0/collect_env.py --case-id mb_cp0_env --evidence-dir test_reports/f701a/mb/runs/<utc>_cp0_env --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/cp0/validate_cp0.py --case-id mb_cp0_validate --evidence-dir test_reports/f701a/mb/runs/<utc>_cp0_validate --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

期望：`cp0_result.json` → `status=PASS`, `checks_total=21`。

## 2 MB-1 N 扫描（fixture 复算 + live 臂）

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/n_scan/analyze_n_scan.py --script-arg --fixture-dir --script-arg test_reports/f701a/mb/n_scan/fixtures --script-arg --out --script-arg test_reports/f701a/mb/n_scan/n_scan_summary.json --script-arg --csv --script-arg test_reports/f701a/mb/n_scan/n_scan_summary.csv --script-arg --redfirst-ref --script-arg test_reports/f701a/mb/n_scan/redfirst_n_scan.json --case-id mb_n_scan_analyze_green --evidence-dir test_reports/f701a/mb/runs/<utc>_n_scan_green --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/n_scan/run_n_scan.py --case-id mb_n_scan_live --evidence-dir test_reports/f701a/mb/runs/<utc>_n_scan_live --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

期望：fixture `PASS`（6 档 × 7 样本，`n_scan_summary.json`）；live `BLOCKED(no_dev_instance)`。
fixture 结果**不是** live 基线。

## 3 MB-2 Profiler（fixture 复算 + live 臂）

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/profiler/analyze_trace.py --script-arg --trace --script-arg test_reports/f701a/mb/profiler/fixtures/terminal.trace.json --script-arg --event --script-arg terminal --case-id mb2_green_terminal --evidence-dir test_reports/f701a/mb/runs/<utc>_mb2_green --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
see test_reports/f701a/mb/profiler/live/report_live.md (capture_trace_live.py --arm noop|state_only|terminal)
```

期望：fixture `PASS`，`segment_sum_check.abs_err_ms=0.0 ≤ 1.0`；live `BLOCKED(no_dev_instance)`。

## 4 MB-3 桥只读探针

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/bridge_probe/probe_bridge.py --case-id mb3_bridge --evidence-dir test_reports/f701a/mb/runs/<utc>_mb3_bridge --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

期望：`status=BLOCKED`, `reason=BLOCKED(bridge_unreachable)`；五类探针各给三态结论。

## 5 MB-4 SLO（live 基线）

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/slo/compute_slo.py --script-arg --mode --script-arg live --case-id mb4_slo_live --evidence-dir test_reports/f701a/mb/runs/<utc>_mb4_live --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

期望：`status=UNDECIDABLE`, `reason=UNDECIDABLE(insufficient_samples)`, `metrics=[]`, `threshold_ref=V4-pending`。

## 6 MB-5 红先证

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/redfirst/rf_sampling.py --script-arg --mode --script-arg red --case-id rf_mb5_sampling_red --evidence-dir test_reports/f701a/mb/runs/<utc>_rf_mb5_sampling_red --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

RED 期望 adapter `FAIL`/`exit_code=1` 且 stderr 含 `AssertionError`；GREEN 期望 `PASS`/`exit_code=0`。

## 7 Lead 独立复核

```powershell
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/verify/verify_mb.py --case-id mb_lead_independent_verify --evidence-dir test_reports/f701a/mb/runs/<utc>_lead_verify --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

期望：`independent_verify.json` → `status=PASS`, `checks_total=34`（含 72 个 metric 独立重算，mismatch=0）。

## 8 不能说什么

- 不得说「MB 已闭合」——MB 未闭合；不是 gate。
- 不得把 fixture 数字当 live 基线。
- 不得把 BLOCKED/UNDECIDABLE 写成「基本可用」或产品红/绿。
- 不得在 SLO 阈值未由 V4 冻结时写 `met`。
