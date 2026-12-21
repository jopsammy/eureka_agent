# NOTE — W51 叶 3（理论 / 剪枝规则）三段交接

> **角色**：W51 叶 3（叶）。**召回（本节点，显式三项）**：① 翁法罗斯之环（M4-ringofamphoreus）——我是 W51 叶 3，节点=收口，单支线可写面、无跨线修复、不建代表；② 石心十人（TSL / cross-branch-coordination）——共享面只读、未起实例/端口、未碰核/桥/Cherry、无跨线任务安排；③ lelouch（G0-zero-mask-meta-discipline-ritual，叶角色，读 `references/leaf.md`）——自建结论红先证可复算、不越级宣称闭合。本节点产物 = 本目录三件 + 脚本；证据落点 = `test_reports/f38/f38b_w51_leaf3_20261127T093228Z/`。
> **写面**：仅本证据目录。**未改** `bench/**`、`execution/**`、`w51_results.json`、`public/**`、`.eureka/**`、冻结物。
> **claim**：`model-conditional`；不推真实世界 / 产品 / causal / 闭合。**G2**：N/A（任务级分析，`current-note.md` 归主线程）。

---

## (1) 工程过程（已完成哪些 task/check，以什么顺序）

1. 显式加载并逐项召回三项纪律（翁法罗斯之环 / TSL / lelouch，叶角色）。
2. 只读读取组级冻结 `w51_results.json`（1440 cells / 360 H[k1]）与 W50 理论两份文档。
3. 逐格复算 `delta_q / delta_clean / delta_qhat / delta_qdp`（从 `points`），1440/1440 对齐；核验 `Δclean≤H` 360/360（max 0），并做红先证（注入 `Δ=10,H=5` 必抛）。
4. 核对已知事实：ρ=1 复现 +1.342/+1.343pp；ρ↓→Δclean↑；Wilson CI 重叠；d≥6 饱和；H 量级；并**更正**「Δqdp d=1 恒 0」为 **仅 k1 成立**。
5. 定 sound 规则 A（H<τ）、B（d≥6 饱和），经验规则 C（Δclean<τ）、D（Δqdp<τ）。
6. 全网格统计剪枝比例；估策略臂 7→3 与估计器子搜索退出。
7. 三条 not-bug 自检（ρ=1 复现 / ρ=0 置换+估计器 / 机会随 ρ 单调）。
8. 落 `prune_analysis.py`、`prune_stats.json`、`REDGREEN.log`、`THEORY.md`、本 `NOTE.md`；脚本实测 0.192s（deadline 120s）。

## (2) 交接状态（三值）

| 项 | 状态 | 说明 |
|---|---|---|
| sound 排除规则（A/B） | **已闭合**（交付级） | A：k1 270/360=75%、误杀 0；B：d≥6 720/720 Δclean=0；证明依据 = W50 Prop 2c |
| 经验阈值（C/D） | **已闭合**（交付级） | C：1299/1440=90.21%；D：1377/1440=95.62%（bytes/graded 948/960=98.75%） |
| 缩减比例估计 | **已闭合**（交付级） | 格级 90.21%；策略臂 7→3（−57.14%，W50 视图 −40%）；估计器子搜索一档 −100% |
| 否定结论三条自检 | **已闭合**（交付级） | S1/S2/S3 数值齐备，见 THEORY §5 |
| k≥2 的 H 回溯核证 | **当前不可判定** | JSON 未存 k≥2 的 H；规则 A 仅能核证 k1，需重跑 DP 才解锁 |
| τ=2pp 标定 / 多重比较校正 | **未闭合** | `[推断]`，交 group lead 按判决带统一 |
| 全局闭合 | **不宣称** | 归 W51 group lead / 上级 / 人类；本叶不越级 |

## (3) 最终结果（产出物 + 验证结论 + 未闭合）

**产出物（本目录）**：
- `THEORY.md` — §1 复算/核对、§2 sound 规则、§3 经验阈值、§4 缩减比例、§5 三条 not-bug 自检、§6 复算命令、§7 三值边界。
- `prune_stats.json` — 全部复算统计（被剪格数/总格/比例、各 ρ 的 Δclean 均值、H 分布、保留集、规则明细、自检、诚实边界）。
- `prune_analysis.py` — 权威脚本（只读输入，代码级 120s watchdog，实测 0.192s）。
- `REDGREEN.log` — `Δclean≤H` 红先证（真实 GREEN 360/360、反事实 RED 必抛）。
- `explore.py` / `explore2.py` — 探索中间件（非权威，仅过程留痕）。

**验证结论**：定义 0 不一致；`Δclean≤H` 0 违例；规则 A 误杀 0；三条 not-bug 自检全部数值成立。结论：**部署 regime（ρ=1）下 q 不值得投入**（≤1.34pp < τ），且低价值非实现 bug。

**未闭合 / 回退**：k≥2 的 H 回溯核证（`[当前不可判定]`）；τ 最终标定（`[推断]`）；真实自然 trace 的 q-v 结构（`[当前不可判定]`）。回退 = 删除本目录即回 W51 基线。

**task_id**：本叶不可见自身 `task_id`，由 W51 group lead 从 `task` 工具返回捕获并逐字回填（不猜测 / 不自造）。
