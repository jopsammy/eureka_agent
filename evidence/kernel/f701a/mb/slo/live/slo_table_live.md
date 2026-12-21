# MB-4-live · SLO live 表（slo_table_live.md）

> 由 `test_reports/f701a/mb/slo/live/compute_slo_live.py --table` 从 `slo_live.json` 渲染；**本表不含手抄数字**，数值一律回 JSON / 上游 tier 文件复算。
> `threshold_ref=V4:A`（引用 `test_reports/f701a/is/v4/v4_freeze.json`）· env_id=`594cc592` · measurement_scope=`live` · artifact status=`UNDECIDABLE`。
> **FPS 警示**：`fps_measurement=coupled_to_display_refresh` —— 本机 rAF 实测 p50≈110–118/s（显示器刷新率耦合），V4 阈值假设 60Hz 基线；**跨设备不可直接比较，本机 fps 结论仅本 env**。

## 一、逐 N 比较（Tier-scoped）

| N | rendered_nodes | capped | samples | fps n | fps p50 | fps p95 | fps max | V4 fps p50/p95 | raw eval | fps judgement | long_task n | lt p50 | lt p95 | lt max (ms) | lt count p95 | V4 lt budget | lt judgement |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 10 | no | 7 | 7 | 118.42 | 118.76 | 118.76 | 55/45 | met | **undecidable** | 1 | 51.0 | 51.0 | 51.0 | 1.0 | 0 | **undecidable** |
| 20 | 20 | no | 7 | 7 | 117.62 | 117.94 | 117.94 | 55/45 | met | **undecidable** | 6 | 56.0 | 64.0 | 64.0 | 1.0 | 0 | **undecidable** |
| 50 | 50 | no | 7 | 7 | 113.74 | 114.89 | 114.89 | 50/40 | met | **undecidable** | 12 | 105.0 | 118.0 | 118.0 | 2.0 | 1 | **undecidable** |
| 100 | 65 | yes | 7 | 7 | 110.74 | 112.02 | 112.02 | 45/35 | not_comparable(rendered_capped) | **undecidable** | 14 | 86.0 | 134.0 | 134.0 | 2.0 | 2 | **undecidable** |
| 160 | 65 | yes | 7 | 7 | 110.63 | 112.06 | 112.06 | 30/25 | not_comparable(rendered_capped) | **undecidable** | 14 | 72.0 | 157.0 | 157.0 | 2.0 | 3 | **undecidable** |
| 200 | 65 | yes | 7 | 7 | 110.48 | 111.17 | 111.17 | 30/25 | not_comparable(rendered_capped) | **undecidable** | 14 | 78.0 | 165.0 | 165.0 | 2.0 | 3 | **undecidable** |

`raw eval` = 若忽略刷新率耦合、按表面值直接比较得到的读数（**不被采纳**，仅供可读性；采纳的 judgement 一律为 `undecidable`）。

## 二、非 tier 指标（无 live 来源 → 剔除登记，不填 0）

| metric | n | judgement | reason |
|---|---|---|---|
| `terminal_feedback_ms` | 0 | `undecidable` | UNDECIDABLE(insufficient_samples): no live terminal trace - profiler_live_terminal.json status='UNDECIDABLE' reason='UNDECIDABLE(no_terminal_event_available)' (trace_path=null); the noop control (run_id='20261115T104853Z_30992_mb2_live_noop', captured_event='noop', commit_count=0) carries no terminal event; refusing to zero-fill |
| `full_tree_settled_ms` | 0 | `undecidable` | UNDECIDABLE(insufficient_samples): same missing terminal trace as terminal_feedback_ms (status='UNDECIDABLE' reason='UNDECIDABLE(no_terminal_event_available)'); the +300ms stability window term cannot be attached to a non-existent commit series |
| `state_only_commit_ms` | 0 | `undecidable` | UNDECIDABLE(insufficient_samples): no live state_only trace - profiler_live_state_only.json status='UNDECIDABLE' reason='UNDECIDABLE(no_injection_surface)' (trace_path=null); the product has no state-only tick injection surface in this arm |

## 三、聚合指标（`metrics[]`；不得读作单档 SLO）

| metric | n | p50 | p95 | max | unit | threshold_ref | judgement |
|---|---|---|---|---|---|---|---|
| `fps` | 42 | 112.06 | 118.74 | 118.76 | fps | `V4:A` | `undecidable` |
| `long_task_ms` | 61 | 78.0 | 148.0 | 165.0 | ms | `V4:A` | `undecidable` |

## 四、残差 / 未闭合

1. fps is coupled to display refresh (observed max 118.76fps on a >=100Hz panel; V4 assumes 60Hz). Cross-device comparability is NOT established; met/not_met is withheld for every tier. A 60Hz-baseline rerun is required before any fps verdict.
2. rendered_nodes = min(N, 65) in the live product (MAX_SUBTREE_NODES=64): N=100/160/200 all render 65 nodes, so the N=100/160/200 V4 rows are structurally unreachable in this arm; judging them would compare a 65-node measurement to a 100/160/200-node budget.
3. V4 'long_task' is a count budget without a named statistic while the derived metric is a duration list; no duration threshold is frozen -> judgement withheld. Disclosed face-value count reading: N=10 p95_count=1.0 vs budget=0, N=20 p95_count=1.0 vs budget=0, N=50 p95_count=2.0 vs budget=1, N=100 p95_count=2.0 vs budget=2, N=160 p95_count=2.0 vs budget=3, N=200 p95_count=2.0 vs budget=3
4. MB-1 sample-level field samples[].path is the string "true" (a boolean rendered as text) while the tier-level field path is "iso". This derivation uses the tier-level path only; the sample-level quirk is an upstream data-hygiene item for MB-1, not used here.
5. terminal / full-tree / state-only have zero live samples: MB-2 live terminal=no_terminal_event_available, state_only=no_injection_surface. No zero-fill was applied.

