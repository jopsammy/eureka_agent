# R10.1 · WP1 证据索引（每个结论 → 文件/字段 → 复算命令）

> 只读证据：`test_reports/f34/w3i/f02deep10/**`（f34 所有，**未改**）、`test_reports/f34/r10_1/evidence/**`、`modules/模块12_集群树可视化/src/**`、`cherry-studio-v1.9/src/renderer/src/**`。
> WP1 自有产物：`test_reports/f34/r10_1/wp1/**`。
> 复算入口（唯一入口纪律）：`test_reports/_harness/test_entry_adapter.py`。

## 0. 复算命令（首选）

```powershell
# WP1 统计复算（green）
python test_reports\_harness\test_entry_adapter.py --script test_reports/f34/r10_1/wp1/analyze_wp1.py --cwd D:\eureka_agent --case-id wp1_green --evidence-dir test_reports/f34/r10_1/wp1/f40_green --case-timeout-s 120 --whole-timeout-s 120

# 红先证（反事实：期望 AssertionError → 适配器判 FAIL 即红成立）
python test_reports\_harness\test_entry_adapter.py --script test_reports/f34/r10_1/wp1/analyze_wp1.py --cwd D:\eureka_agent --case-id wp1_red_first --script-arg --red --evidence-dir test_reports/f34/r10_1/wp1/f40_red --case-timeout-s 120 --whole-timeout-s 120

# 上游 R10 复算（f34 既有脚本，只读）
python test_reports\f34\r10_1\scripts\recompute_tiers.py
python test_reports\f34\r10_1\scripts\derive_models.py
```

产物：
- `wp1/evidence_stats.json`（WP1 全部派生数字，green）
- `wp1/f40_green/<case>/result.json` / `time_wall.json` / `resources.json` / `stdout.log` / `stderr.log`
- `wp1/f40_red/<case>/stderr.log`（红先证 AssertionError 原文）

## 1. Q1 结论 → 证据

| 结论 | 证据文件 / 字段 | 标注 | 复算方式 |
|---|---|---|---|
| single 基线 `D_total p50 363.4 / p95 757.1` | `evidence/tier_metrics.json → tiers.single.D_total_click`；`stats_round10.json → tiers.single` | [实测] | `recompute_tiers.py`；`analyze_wp1.py` 断言 `baseline_p50_matches_363_4` |
| 分段 `D_abort 52.7 / A_main 119.0 / B_render 231.4` | `stats_round10.json → tiers.single.{D_abort,A_main,B_render}`（→ `evidence_stats.q1_single_segments`） | [实测] | `analyze_wp1.py` |
| `frame→stream 4.8(p50)/441.0(p95)` | `stats_round10.json → tiers.single.frame_to_stream` | [实测] | 同上 |
| `stream→store_pre 1.5`、`store_apply 0.0` | `stats_round10.json → tiers.single.{stream_to_store_pre,store_apply}` | [实测] | 同上 |
| `store→commit 170.4(p50)/185.8(p95)` | `stats_round10.json → tiers.single.store_to_commit` | [实测] | 同上 |
| `commit→DOM 48.4(p50)/407.7(p95)` | `stats_round10.json → tiers.single.commit_to_dom` | [实测] | 同上 |
| 加性恒等式误差 0.0ms（n=21） | `evidence_stats.q1_single_segments.identity_max_abs_err_ms / identity_n` | [实测] | `analyze_wp1.py` 逐样本 `f2s+stream2store+store_apply+s2c+c2d−B_render` |
| store 写为 0.0ms ⇒ 170ms 不含 store | `stats_round10.json → tiers.single.store_apply.p50`；`derived_models.base_single.segments` | [实测] | 同 `analyze_wp1.py` |
| 纯计算（VM/layout/20×history）≤0.3ms 上界 | `tier_metrics.amdahl_inputs.bench_by_n`（f27 bench）+ `evidence_stats.q2_amdahl` | [推断] | `analyze_wp1.py → bench_interp()` |
| P1：s2c −17.2 / c2d +158.9 / D_total +121.4 | `tier_metrics.ab_paired.facts`；`stats_round10.ab.facts`；`evidence_stats.q1_ab_deltas.facts` | [实测] | `analyze_wp1.py` 读取 `stats_round10.ab[*].paired` |
| P2：−10.6（t=−0.80，不显著） | `tier_metrics.ab_paired.skip.D_total_click` | [实测] | 同上 / `recompute_tiers.py` |
| P3：−0.2（t≈0） | `tier_metrics.ab_paired.stable.D_total_click` | [实测] | 同上 |
| P4：A_main −25.3、D_total −64.7 | `tier_metrics.ab_paired.mirror` | [实测] | 同上 |
| 节点数不解释 170ms：`r(s2c, mutation)=−0.76` | `evidence_stats.q1_correlations.store_to_commit_vs_mutation_events`；输入 `stats_round10.samples[tag=matrix_single]` + `out/r10_matrix_single_*/timeline.json → samples[].mutation_events` | [实测] | `analyze_wp1.py` |
| 层级不敏感：七 tier `s2c 165.6–183.8`、`B_render 228.3–248.8` | `evidence_stats.q1_tier_segments`；`stats_round10.tiers` | [实测] | `analyze_wp1.py` |
| 慢尾 5/21：额外 ~400–440ms 落 f2s 或 c2d | `evidence_stats.q1_tail_extra_attribution` + `q1_per_sample` | [实测] | `analyze_wp1.py` |
| 慢样本 s2c 反而更小（148.1 vs 174.7） | `evidence_stats.q1_tail_split.{slow_ge600,fast_lt600}.store_to_commit` | [实测] | `analyze_wp1.py` |
| mutation 速率与 f2s/s2c 近零相关 | `evidence_stats.q1_correlations.mutation_rate_vs_*`、`q1_mutation_rate_per_ms` | [实测] | `analyze_wp1.py` |
| `commit` 打点 = 首个 useLayoutEffect（只记首次） | `cherry-studio-v1.9/src/renderer/src/services/subagent/f02Probe.ts` L32-42；`pages/agents/components/ClusterTreeTrigger.tsx` L1515-1527 | [代码事实] | 读代码 |
| `dom_to_paint` 受 rAF 节流污染（不作归因） | `ClusterTreeTrigger.tsx` L1519-1526（嵌套 rAF）；`stats_round10.tiers.single.dom_to_paint` | [器械警示] | 读代码 + 数据 |

## 2. Q2 结论 → 证据

| 结论 | 证据文件 / 字段 | 标注 | 复算方式 |
|---|---|---|---|
| 纯计算清单（VM/layout/iso/label/plan/worktime/20 历史） | `modules/模块12_集群树可视化/src/domain/clusterTree.ts` L288/L608/L678；`clusterIsoGeometry.ts` L130；`labelSolver.ts` L264；`cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTurnHistory.ts` L20/L41-43 | [代码事实] | 读代码 |
| 历史上限 20 | `useClusterTurnHistory.ts → MAX_CLUSTER_TURN_HISTORY = 20` | [实测/代码] | 读代码 |
| f27 bench（N=500/2000/5000 build/layout） | `test_reports/f27/wp-f/bench.json` → `tier_metrics.amdahl_inputs.bench_by_n` | [实测] | `recompute_tiers.py` |
| Amdahl N=1…5000（上/中/下档） | `evidence_stats.q2_amdahl` | [推断]（N=500/2000/5000 锚点为实测 bench） | `analyze_wp1.py → bench_interp()` |
| N=100 上界 10.64ms（2.93%）、中档 3.05ms、下界 1.03ms | `evidence_stats.q2_amdahl["100"]` | [推断] | 同上 |
| N=1/10/50 上界 0.106/1.064/5.321ms | `evidence_stats.q2_amdahl["1"/"10"/"50"]` | [推断] | 同上 |
| Worker 扣 clone/roundtrip 后净收益未定 | `report.md §2.3-10 / §2.5`；无实测字段 | [UNMEASURED] | 需 §4.3 原型 A/B |
| 与 `derived_models.amdahl` 一致（N=100=10.643、N=500=53.213） | `evidence/derived_models.json → amdahl.100/500` | [实测/推断] | `derive_models.py` |

## 3. 器械自检 → 证据

| 检查 | 字段 | 值 |
|---|---|---|
| R10 矩阵重算一致 | `tier_metrics.self_check.crosscheck_max_diff_ms` | **0** |
| timeline 文件确实被解析 | `tier_metrics.self_check.timeline_files_parsed` | **135** |
| 七 tier 非空 | `tier_metrics.self_check.all_tiers_nonempty` | true |
| DOM 锚点确实命中 | `tier_metrics.self_check.dom_anchor_hits_positive` | true |
| WP1 样本/连接 | `evidence_stats.self_check.{stats_samples,single_n,timeline_files_parsed,mutation_joined}` | 376 / 21 / 55 / 21 |
| WP1 加性恒等式 | `evidence_stats.self_check.identity_max_abs_err_ms` | 0.0 |
| 红先证（能红） | `wp1/f40_red/<case>/stderr.log` | `AssertionError: RED-FIRST counterfactual must raise (got 376)` |
| 绿证（能绿） | `wp1/f40_green/<case>/result.json` | PASS（exit 0） |
| 墙与资源 | `wp1/f40_green/<case>/{time_wall,resources}.json` | case/whole 120s；elapsed ~1.07s |

## 4. 未测项（交 group lead 决策，WP1 未开跑）

1. `store→commit` 内部 render/reconcile/commit/layout 占比 → 需 Profiler（方案 `report.md §4.1`）。
2. 441ms 忙碌块的流式/GC/布局/其他会话占比 → 需 longtask + GC trace（§4.2）。
3. Worker clone/序列化/roundtrip + 二次提交成本 → 需原型 A/B（§4.3）。
4. `dom_to_paint` 在可见 vs 遮挡窗口的 rAF 节流标定（§4.4）。
5. 真实历史回合数/每回合节点数（当前只有 `MAX=20` 上限）。
