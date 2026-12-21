# 第五波（静默窗 W1 复测 + 正式 MDLT）— 独立验证叶终验

- 角色：独立验证叶（read-only + independent rerun + real measurement）；上级=主线程（Lelouch/Zero）
- 时间：2026-12-04 ~21:52–22:0x（人类开启静默窗）
- 同源基线：本项目本验证叶上一轮（噪声窗）kernel p50 7440 / bridge p50 4828 / total p50 7469；更早 pre-W1 baseline kernel 8290 / bridge 6387 / total 8332
- 证据根：`test_reports/prewarm_opt/verify/wave4/**`、`verify/SUMMARY_WAVE4.json`

## 一句话结论

**静默窗下 W1 的 shard 并发「结构上成立」（7 shard 在 <100ms 内全部出现、peak_shards=7），但 kernel 冷机段并未降到 3–4s：quiet p50 6900ms（best 6285）vs 噪声窗 7440ms（−7%，噪声级）→ W1 的『3–4s 真实收益』未复现（代码/测试/结构并发均 PASS，属收益前提不成立而非代码缺陷）。正式 MDLT 判 BLOCKED（adapter RSS 闸门 ~2.6GB 真实 dev 树 vs 默认 1024/受批 2048 结构性冲突），不声称通道 B PASS。**

## 逐项四值

| 项 | 值 | 说明 |
|---|---|---|
| W1 代码 | **PASS** | 第 4 波已独立读 `pool.py`（并发池/锁外 Popen+await/统一 wait_ready/失败 shutdown/25s/资源门/上限/timings），文件本波未变（mtime 21:05） |
| W1 测试 | **PASS** | `aep/test_pool_concurrent_spawn.py` 5 passed（第 4 波独立复跑；文件未变） |
| W1 结构并发 | **PASS** | 静默窗 probe：`max_shards_live=7`，7 shard 首见 spread **0.0ms**（diffs 全 0）⇒ 7 shard 在 <100ms 内并发出现；peak_shards idx1/2=7 |
| W1 静默窗冷机 kernel 段 | **FAIL（未复现目标幅度）** | quiet n=3 kernel [8371,6285,6900] p50 **6900ms**；vs 噪声窗 7440（−7%，噪声级）/ pre-W1 8290（−17%）；**未达 3–4s，亦未达 ~5s** |
| 跨项合并冷机 n=3 | **PASS** | overlap 3/3、seq/run_id 3/3、无 resource_gate/degraded/skipped、残差 []、次轮可重复 |
| MDLT 正式案卷 | **BLOCKED** | adapter `resource_rss_high`：真实 dev 树（script child tree 含 electron/vite）峰值 ~2.6GB > 默认 1024 / 受批上限 2048（AGENTS §4.16） |

## 独立静默窗冷机测量（offset 236 full 隔离，LAZY/PREWARM/chatbox）

| run | total | kernel | bridge | overlap | gate/deg/skip | peak_shards | peak_rss | min_avail | chatbox_ready* |
|---|---|---|---|---|---|---|---|---|---|
| q1 | 8406 | 8371 | 5441 | ✅ | 无/无/无 | 7 | 374.5MB | 15277 | 19818 |
| q2 | 6310 | 6285 | 5001 | ✅ | 无/无/无 | 7 | 374.9MB | 14789 | 14200 |
| q3 | 6930 | 6900 | 5027 | ✅ | 无/无/无 | 1* | 128.0MB | 14729 | 17547 |
| probe | 7655 | 7630 | 5101 | ✅ | 无/无/无 | 7 | — | — | — |

\* q3 peak_shards=1 为采样时序抖动（autoscaler 生成后缩容）；q1/q2/probe 观测 7。chatbox_ready 用 renderer=dev，与 bat(prebuilt) 不可比。环境：avail 17.3GB 起始、offset 236 全 FREE、shared 23336 UP(空闲)/8770 DOWN（未使用未触碰）。

## W1 结构并发证据（决定性）

`verify/wave4/w1_structural.json`：
- `max_shards_live = 7`（spawn 窗口内 7 shard 同时存活）
- `healthz_first_seen_count = 7`，`healthz_first_seen_spread_ms = 0.0`，`diffs = [0,0,0,0,0,0]` ⇒ 7 shard 在 <100ms 采样间隔内全部出现 ⇒ **并发 spawn 成立**（串行 ~1s/个 会呈秒级 spread）
- 但 `kernel_step_ms = 7630`，与并发行无显著下降 ⇒ **串行 shard spawn 不是 kernel 冷启主要瓶颈**

## 与上一轮对比（同验证叶，不同窗口/负载）

| 指标 | 噪声窗 p50 | 静默窗 p50 | Δ | pre-W1 参考 |
|---|---|---|---|---|
| kernel | 7440 | 6900 | −540（−7%，噪声级） | 8290（−17%） |
| bridge | 4828 | 5027 | +199（噪声） | 6387 |
| total | 7469 | 6930 | −539 | 8332 |

结论：静默窗并未把 kernel 拉到 3–4s；best 6285ms（暖 FS）。最可能原因：**kernel 冷启主要成本不在 shard 进程 spawn 串行**，而在 per-shard 启动后的 import/可服务等待（`wait_ready` 需全部 shard `/healthz` 通过；7 shard 并发 import 受 CPU/冷 FS 约束）/ provider 初始化；cold-FS 首轮（8371）明显高于后续（6285/6900）。**W1 的『7-shard 串行 spawn ≈9–10s 是主导项』前提在本机未获独立测量支持。**

## 正式 MDLT 执行与 BLOCKED（gate packet）

- recipe_id/version = `prewarm_timing` / `1.0.0`；manifest = `references/manifests/prewarm_timing.md`；脚本 = `test_reports/prewarm_opt/mdlt/measure_prewarm_mdlt.py`；入口 = `mdlt_runner.py --recipe prewarm_timing`（hard + manifest 成对）。
- 命令（n=1/case，≤120s）：见 case 证据。
- **结果：3 次 case 均在 adapter 资源门 BLOCKED，未进入 P1/P2 被测路径**：
  - `case_1`：`BLOCKED(approval_required) whole_timeout_s=300>120`（改 ≤120 后重跑）
  - `case_a`：`decision=BLOCKED reason=resource_rss_high`，15.5s
  - `case_b`（尝试 `--rss-limit-mb 2048`，runner 提示其非自身参数、原样转发）：仍 `BLOCKED resource_rss_high`，25.5s
- **结构性根因**：adapter `evaluate_resources` 用 `adapter_rss + tree_rss(child)`，child 树含 `start_dev→electron-vite→electron`，真实 dev 栈峰值 ~2.6GB；adapter 默认 `--rss-limit-mb 1024`，AGENTS §4.16 受批上限 2048 —— **均 < 真实 dev 树峰值**。故 recipe 设计（起真实整栈）与 adapter RSS 闸门在当前裁量下不可同时满足。
- **未做**：未自行把 `--rss-limit-mb` 设为 >2048（超出 §4.16 受批例外，需人类显式授权），未裸调 adapter 降 `off` 充当正式证据 ⇒ 依任务判 **BLOCKED**、返闸门包。
- 建议（二选一，需人类/中层裁）：
  1. 人类显式授权本次实名单轮 `--rss-limit-mb`（如 3584）+ `--approval-ref`（超出 §4.16 需明示例外）；
  2. 或 recipe/adapter 重设计：adapter 只度量目标子树/以“实例已在 adpter 外预起，adapter 仅 attach 测量”的方式，避免整 electron 树计入 child RSS。
- red_first/wiring 证据（设计期）：`test_reports/prewarm_opt/mdlt/selftest/red_first.json`（本波未进入 P2，未产生正式 red_first）。

## 缺陷/风险（未改产品代码）

1. **W1 收益前提不成立（非代码缺陷）**：shard spawn 并发已实现且结构可证（7/<100ms），但 kernel 冷机 wall 无显著下降 → 主瓶颈在 `wait_ready`（7 shard `/healthz` 可服务）/per-shard import/provider init 与冷 FS。建议：进一步剖析 `pool.wait_ready` 与 per-shard 启动 import 耗时；`spawn_timings_ms` 目前仅进程内属性、未暴露到 `/healthz`（本波经 `/healthz.pool` 首见时刻间接证并发，仍无法取每 shard spawn→ready 数值）。
2. **MDLT recipe/adapter 结构性不兼容**（见上）：`resource_rss_high` 阻断，需裁定 §4.16 例外或改 recipe 测量口径。

## 可交付性

- **W2/W3：可交付人类活测**（前波已验；本波未变更）。
- **W1：代码/单测/结构并发可交付，但『3–4s 真实收益』应撤回/改写为「shard spawn 并发化已实现，实测 kernel 冷启主导成本不在 spawn 串行，wall 未达 3–4s」**；若继续追收益需再剖析 wait_ready/import。
- 卡点：MDLT 正式案卷 BLOCKED（adapter RSS 门，见 gate packet）。

## 证据根 / 案卷状态

- 证据：`test_reports/prewarm_opt/verify/wave4/**`（rows_quiet.jsonl / w1_structural.json / run_20261204T2140/case_{1,a,b} / SUMMARY_WAVE4.json）
- MDLT 案卷最终状态：recipe `prewarm_timing` v1.0.0、manifest 已登记、adapter verdict = **BLOCKED(resource_rss_high / 结构)**；**非通道 B PASS**。
