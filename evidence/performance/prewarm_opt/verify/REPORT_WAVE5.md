# 第六波（MDLT RSS 例外重跑）— 独立验证叶终验

- 角色：独立验证叶（read-only + independent rerun + real measurement）；上级=主线程（Lelouch/Zero）
- 时间：2026-12-04 ~22:11–22:15
- 案卷：`prewarm_timing` v1.0.0；manifest `.opencode/skills/mdlt-machinery/references/manifests/prewarm_timing.md`；脚本 `test_reports/prewarm_opt/mdlt/measure_prewarm_mdlt.py`；入口 `mdlt_runner.py --recipe prewarm_timing`（hard + manifest 成对）
- 证据根：`test_reports/prewarm_opt/verify/wave5/**`；`verify/SUMMARY_WAVE5.json`

## 一句话结论

**正式 MDLT `prewarm_timing` v1.0.0 冷机 case 3/3 PASS**（adapter verdict PASS，语义按 manifest P0–P3 复核通过）。RSS 例外生效：实际 **child 树峰值 2594.8MB**（adapter 36.1MB），**`rss_limit_mb=4096`**，余量 1501.2MB，`approval_ref=human-20261204-mdlt-rss-4096`。**范围为仅本次 prewarm_timing 冷机 case，不外推。**

## 逐 case（manifest P0–P3 语义 + 实际 RSS）

| case_id | verdict | total | kernel | bridge | overlap | gate/deg/skip | adapter_rss_max | child_rss_max | avail_min | wall_s | residual | orphans |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| prewarm_timing_cold_1 | **PASS** | 7334 | 7313 | 4836 | ✅ | 无/无/无 | 36.1MB | 2565.9MB | 14160.2 | 55.29 | [] | [] |
| prewarm_timing_cold_2 | **PASS** | 6818 | 6802 | 4825 | ✅ | 无/无/无 | 36.1MB | 2594.8MB | 14155.7 | 53.42 | [] | [] |
| prewarm_timing_cold_3 | **PASS** | 6631 | 6614 | 4951 | ✅ | 无/无/无 | 36.0MB | 2569.4MB | 14018.7 | 53.16 | [] | [] |

聚合：kernel p50 **6802ms**、bridge p50 **4836ms**、total p50 **6818ms**；overlap 3/3；无 resource_gate/degraded/skipped；seq_ok + run_id 恒定 3/3；orphans []、residual []。

## manifest P0–P3 语义复核（本叶独立判）

- **P0**：preflight `approval_ok=true / script_ok=true / resource_ok=true`，avail≈16.6–16.9GB≥6144；offset 236 起前三口全 FREE；env `LAZY=1/PREWARM=1/TARGET=chatbox/ISOLATION=full`。→ PASS
- **P1**：真实 launch → 本实例 runtime JSONL 新增 `prewarm_done`；单轮 observed_wall ≤120s（case wall 53–55s）。→ PASS
- **P2**：seq 连续 + run_id 恒定 + `prewarm_done ok` + kernel/bridge 均 ok 且区间重叠（overlap=True 3/3）+ 无 gate/degraded/skipped；red-first `ok=True`（RED=FAIL / GREEN=PASS，fixture-only）。→ PASS
- **P3**：stop 后 residual []、orphans []、avail_min≥6144、time_wall 无超墙（wall_actual 53–55 < 115）。→ PASS

## 例外留痕（§4.16 单次例外）

- `rss_limit_mb = 4096`（真实 dev 树峰值 ~2.6GB + 余量）
- `approval_ref = human-20261204-mdlt-rss-4096`
- 人类授权：2026-12-04，原话「授权。做」（单轮 MDLT RSS 例外，上限 4096MB）
- 实际峰值：child_tree_rss_max = **2594.8MB**；adapter_rss_max = 36.1MB；**峰值 < 4096（余量 1501.2MB）**
- 性质：**单次例外，非永久放宽**；仅本次 case 使用。

## 执行口径披露（harness 时序参数，非语义门）

- 首跑（case_1，未改 stall）触 `STALL no_heartbeat:30s`：measure 脚本在 ~40s 冷启动窗口内只在起/止写 progress，30s stall watchdog 误判。
- 处置：将 adapter `--stall-s` 由默认 30 提到 **100（< case 115）**，经 runner 原样转发生效；**未关 stall、未改 case/whole 墙、未动 evidence/manifest 门、未改测试设计**。属 harness 时序参数调整并已留痕（见 `summary.json.args_effective.stall_s=100`）。建议后续让 measure 脚本在 launch 等待期间周期性写 progress（结构改进,本叶未改）。

- 另：`mdlt_runner.py` 不内建 `--rss-limit-mb/--approval-ref/--stall-s`，经 `parse_known_args` **原样转发**给 adapter（证据：`summary.json.args_effective` 含 `rss_limit_mb=4096 / approval_ref=... / stall_s=100`，`resources.json.rss_limit_mb=4096`）。属可用的既有转发通道，未绕门。

## 与上一轮（wave4 噪声窗 W1）对比 / W1 结论沿用

- 本轮 MDLT 冷机 kernel p50 **6802ms** / bridge p50 4836ms；与 wave5 静默窗自测（kernel p50 6900、bridge 5027）一致。
- **W1 结论不变**：shard 并发结构成立（wave5 观测 7 shard <100ms），但 kernel 冷机 wall 未降到 3–4s（p50 ~6.8s）；W1「3–4s 收益」仍未复现（非代码缺陷，瓶颈不在 spawn 串行）。本波不新增 W1 结论，仅以正式案卷复核计时。

## 缺陷/风险（未改产品代码）

1. measure 脚本 launch 期不写 heartbeat → 30s stall 误判（本叶以 stall-s=100 受控规避并留痕；建议脚本周期 heartbeat，属结构改进）。
2. MDLT 仅 PASS 于本 prewarm_timing 冷机 case；其它场景需各自 recipe 与（如需）各自 RSS 例外，不得外推。

## 可交付性

- **可交人类活测**：正式 MDLT `prewarm_timing` 冷机 3/3 PASS（本次例外口径）。
- 适用边界：仅本次 prewarm_timing 冷机 case；W1 的 3–4s 收益目标仍不成立（沿用 wave5 结论）。

## 证据根 / 案卷终态

- 证据：`test_reports/prewarm_opt/verify/wave5/case_1b|case_2|case_3/prewarm_timing_cold_*/{case_result,result,resources,time_wall,orphans,manifest_validation,preflight}.json`、`wave5/redfirst/red_first.json`、`verify/SUMMARY_WAVE5.json`
- 案卷终态：recipe `prewarm_timing` **v1.0.0**；manifest_validation **ok=true**（recipe_hit, version 1.0.0, phases P0–P3）；adapter verdict **PASS（3/3）**；AGENTS §4.16 单次 RSS 例外（4096 / human-20261204-mdlt-rss-4096）已留痕。
