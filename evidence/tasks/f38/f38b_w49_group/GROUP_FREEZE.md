# W49 放置上限线 · 组级契约（冻结 v1，2026-11-27）

> **角色**：中层 / 上限线组（W49）。**不自行宣称闭合**；最终验收归上级 / 人类。
> **召回记录**：
> - `G0-zero-mask-meta-discipline-ritual`（lelouch）：已显式调用并读 `references/middle-layer.md`；组级契约先行、叶不自闭合、收口前外置独立核验。
> - `M4-ringofamphoreus`（翁法罗斯之环）：本支线执行面可写；无跨支线修复；无共享面冲突。
> - `cross-branch-coordination`（TSL / 石心十人）：共享面只读；不起实例 / 端口，不碰核 / 桥 / Cherry。
> **写面**：`modules/模块14_崔判官系统/bench/f38b/v2/w49/**`（新增）、`test_reports/f38/f38b_w49_*/**`（新增）、`.trae/specs/f38-b-cui-strategy-search/execution/E6/CEILING_W49.md`（新增）。其余只读。
> **冻结物**：`execution/E2/J_FROZEN.md` / `PREREG_*` / `execution/GROUP_CONTRACT.md` / `test_reports/f38/f38b_w48_group/GROUP_FREEZE.md` 不写、不改。

## §1 问题与判据（写死，不得事后改）

问题：**等密度下，"最好的放置"（已知每步真实危险度 h_i）最多能比 uniform-k 好多少？** 这是 q 这条线是否值得继续的决定性上界。

- **主判**：`Δceiling = max_格 (P_oracle − P_uniform)` 与其所在格。
- **判决规则（冻结）**：
  - `max Δceiling < 5pp`（全档全格）⇒ **放置这条线关闭**：q 无论多准都无用，产品答案 = 密度策略（d 作为滑块）。
  - 存在 `Δceiling ≥ 15pp` 且集中在某（聚集度, d, k）区间 ⇒ **放置有空间**；Q 的价值 = 能否在区间把 Δceiling 的一半以上拿到手。
  - 其余 ⇒ 给"边际区间"清单，说明为何不能一刀切。

## §2 度量口径（与 W48 一致，不重造）

- 画布：真实 trace（`trace_source`），主 S3、辅 S2k3，以及 W15 pooled S2 可作第三画布。
- 崩溃真相：`crash_model.generate_crashes`（`Y_phys`），tier ∈ {low, medium, high}。
- 度量：`L = crash.seq − nearest_earlier_safe.seq`（`loss_metric`，`CALIBER_SESSION_START`）；`P(L≤d)` = 崩溃事件中 L≤d 的比例。event 级定义 = 所有 y_phys 事件汇总，**与 W48 相同**。
- **期望等价式（供解析/校核）**：`E[P(L≤d)] = Σ_i h_i·1[dist(i)≤d] / Σ_i h_i`，`h_i = crash_model.hazard(feat_i, tier)`；`dist(i) = seq_i − seq_prev(i)`，`prev(i)` = 最近的前置打点（严格在 i 之前），无则取会话起点虚拟点（`seq_start − 1`）。**打点落在 i 本身不保护 i**。
- 预算：`C = budget_count(feats, k) = Σ_w min(k, |w|)`（= W48 uniform-k 的实际打点数）。**等密度 = 总打点数相等 C**。uniform 用 `place_uniform(feats,k,seed*1000+17)`，放置随机；oracle 用同一 C、自由位置。

## §3 三叶交付物与验收

| # | 叶 | 交付物 | 验收 |
|---|---|---|---|
| 1 | 理论上限（oracle 放置） | `w49/oracle.py`（精确 DP）、`w49/run_ceiling.py`、证据 `f38b_w49_ceiling_*/` | 全 (tier,k,d) 格：P_uniform（MC≥1000，fixed seeds）、P_oracle（DP）、Δ 点估计 + bootstrap CI；E[L] oracle/uniform；DP 最优性自证；器械自检对齐 W48 uniform（S3·rc·high·k1·d1≈.3960）；≥1 对 RED/GREEN |
| 2 | 结构可利用性扫描 | `w49/cluster_scan.py`（可含 `w49/clustered_crash.py`）、证据 `f38b_w49_cluster_*/` | 聚集度 c 扫描（iid→弱簇→强簇）× (tier,k,d) 的 Δceiling；判定表（≥5 / 5–15 / >15pp）；真实 trace 聚集度粗估（可算则给，不可算标"当前不可判定"+所需数据）；≥1 对 RED/GREEN |
| 3 | confound-free 复验 | `w49/confound_recheck.py`、证据 `f38b_w49_confound_*/` | 打点间隔直方图匹配的两臂复验；确认 W48 表面增益（+20.5 / +11.4 / +2.0pp）是否消失；bootstrap CI；≥1 对 RED/GREEN |

- **DP 最优性**：oracle.py 必须给最优性说明，并用**独立实现或暴力枚举**（小 N，如 N≤12、C≤3）在小实例上验证 DP = 暴力最优，写入证据。
- **共享写面**：`w49/__init__.py` 仅由**叶 1** 创建；叶 2/叶 3 只加自己的文件，不建/不改 `__init__.py`。
- **独立核验**：叶结果由中层做至少一项独立复算（不依赖叶的聚合）。

## §4 三值 / 诚实边界

- `[已证实]` = 脚本直算且可复算；`[推断]` = 机理归因未独立核验；`[当前不可判定]` = 缺数据 / 越界。
- **上限是"该声明崩溃模型内"的上限**；不推真实世界、不宣称产品可用、不宣称 causal、不宣称闭合。
- 真实 trace 画布很小（S3：3 会话 / 10 工作窗 / 19 点），统计分辨率有限，必须如实标注；合成/放大画布只作结构敏感性，不替代真实画布结论。

## §5 资源 / 时限 / 回退

- 纯离线；不起实例 / 端口；不碰核 / 桥 / Cherry。
- 每脚本代码级 deadline（建议 ≤280s）+ 单次运行 ≤5min；种子固定并写入结果 JSON。
- 回退：删除 `v2/w49/**` 与 `f38b_w49_*` 即回 W48 状态；冻结物与既有 `v2/**` 文件零改动。

## §6 task_id 台账（拉起后逐字回填）

| 节点 | subagent_type | task_id | 第二落点 | 状态 |
|---|---|---|---|---|
| W49 叶 1 理论上限 | general | `ses_de40703f5ffeGiwj9A2Fp6UnBp` | `test_reports/f38/f38b_w49_ceiling_20261127T075729Z/` | 已交付 + 中层复算通过 |
| W49 叶 2 聚集度扫描 | general | `ses_de406bd3effe61yZw6po6uISQ4` | `test_reports/f38/f38b_w49_cluster_20261127T075741Z/` | 已交付 + 中层复算通过 |
| W49 叶 3 confound 复验 | general | `ses_de4068730ffe5cstqfbUozTms5` | `test_reports/f38/f38b_w49_confound_20261127T120000Z/` | 已交付 |
| W49 叶 1b q̂→规划器捕获 | general | `ses_de3f801bbffebbrcbBEmtOeAWA` | `test_reports/f38/f38b_w49_qplanner_20261127T081246Z/` | 已交付（拓扑复核后补派） |
| 组级独立核验 | 中层内联 | N/A | `test_reports/f38/f38b_w49_group/{verify_ceiling.py,verify_ceiling.json}` | 已完成（S3·high·k1·d1 Δ=.1815 vs 叶1 .1790；flat S3 .0618/S2k3 .1818 对齐叶2） |
