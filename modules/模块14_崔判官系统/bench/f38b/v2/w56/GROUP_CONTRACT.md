# W56 组级契约 — 第一代策略卡 X₁ 与产品化接线计划（group lead 冻结）

> 支线：W56（中层 / group lead）。claim：**model-conditional**（v3 耦合 latent-risk 崩溃模型 `rho=0.5`，三档 hazard）。**不推真实世界 / 不宣称产品可用 / 不宣称 causal / 不宣称闭合。** 三值标注，不伪绿。
> 召回（每节点）：`G0-zero-mask-meta-discipline-ritual`（G0）· `M4-ringofamphoreus`（本支线执行面可写）· `cross-branch-coordination`（TSL：共享面只读、不重启、不起实例）。
> 器械与基线：`w54/instrument.py`、`w55/params.py|common.py|strategies.py` **只读复用**；W56 不改 w54/w55/v2/v3 任何冻结物。

## 0. 冻结口径（继承 W54/W55，不得改）

- 核步 = 每个持久化 `tool_event`；`L` = 崩溃核步 − 最近**含自身**更早打点核步（无则回退会话起点）；`d` = 可耐受损失（核步）；保护 = `P(L≤d)`；密度 = 打点数 / 核步数。
- 临界线 `1/(d+1)` ⇒ 保护 100%（stride `d+1`）。有限 n 等间距满保护最小密度 = `ceil(n/(d+1))/n`。
- 达标 = 3 画布池化事件 `wilson_lb ≥ 1−α`（`Z95`）。`α` 是**容忍失败率**，不是点估计；卡的“保护”一律指 Wilson 下界，不写点值。

## 1. X₁ 定义（第一代，已定稿，不得改）

**X₁ = alpha-budget 结构间距表**：离线 q-blind 均匀权 DP 生成 `(d,α) → 打点间距序列`；运行时按表放点。密度 ≈ `(0.86~0.98)/(d+1)`；保护（Wilson 下界）≥ `1−α`。
- **不用 q**（q̂ / hazard 估计）：本器械 hazard CV 0.18–0.31，q 类被 X₁ 支配（W55 §3：q 类 vs q-blind `spacing_blind` 0/75 值得，反倒 −7.6~−34.5pp）。
- **第二代升级门控**：仅当 hazard CV ≳ **2.3**（W55 spike 构造 `CV*≈2.28`；形状依赖，f=0.20 时 CV≤1.98 仍不交叉）才重新评估 q 驱动。

## 2. 唯一数字基线（tier=medium；源 = `execution/E8/SPARSITY_LIMIT_W55.md` §2 / 叶1 `result.json`）

`spacing_blind` 最小密度（达标 `wilson_lb≥1−α`）；括号 = 与 `1/(d+1)` 的比值。

| d | ref 1/(d+1) | α=0.01 | α=0.05 | α=0.10 | 稠密密度 |
|---|---|---|---|---|---|
| 1 | 0.5000 | 0.4922 (0.984) | 0.4766 (0.953) | 0.4531 (0.906) | 1.0 |
| 2 | 0.3333 | 0.3281 (0.984) | 0.3125 (0.938) | 0.2969 (0.891) | 1.0 |
| 3 | 0.2500 | 0.2422 (0.969) | 0.2344 (0.938) | 0.2266 (0.906) | 1.0 |
| 5 | 0.1667 | 0.1641 (0.984) | 0.1562 (0.938) | 0.1484 (0.891) | 1.0 |
| 10 | 0.0909 | 0.0859 (0.945) | 0.0859 (0.945) | 0.0781 (0.859) | 1.0 |

- `oracle`（知真 hazard）仅再省 1~2 打点（20/45 格严格更低，25/45 相等，永不更差）——**X₁ 与 oracle 的差距 ≤2/128=0.0156**。
- 等间距（`uniform_even`）在 α≤0.05 只能贴线（整数 stride 跳档）；iid `jitter` 需 1.3~2.6 倍线密度；`x_hazard/q_tilt` 需 1.1~1.8 倍线密度（W55 §2 读法）。
- 逐格打点核对：0 失败；独立验证叶 45/45 复算一致（W55 §6）。

## 3. 叶分工与写面（文件级隔离）

| 叶 | 交付物 | 可写面 |
|---|---|---|
| 叶1 STRATEGY_CARD | `execution/E8/STRATEGY_CARD_X1.md`（8 字段 + 逼近稠密定量陈述） | 仅该文件 |
| 叶2 WIRING_PLAN | `execution/E8/WIRING_PLAN_X1.md`（最小接线路径 / touch list / 一致性契约 / 红队前置） | 仅该文件 |
| 组级（我） | 本契约、整合与残差登记、返回上级 | `w56/GROUP_*`、`execution/E8/*` 的整合段（不改叶文件正文） |

- 禁止：写 `modules/**` 产品代码（只读）；改 params/common/strategies/w54/w55/v2/v3；起实例 / 重启核桥；跨叶写文件。
- 每个数字必须可追溯：W54 → `execution/E8/X_FRONTIER_W54.md`；W55 → `execution/E8/SPARSITY_LIMIT_W55.md` 及 `evidence/tasks/f38/f38b_w55_*`。不得引入新数字而不给证据路径。

## 4. 产品侧现状（叶2 须核实并如实记录）

- `modules/模块0_核适配层/u0_cui_producer.py` 为**手动旁挂**：`start_dev.py` 零引用；`--strategy-enabled` 默认 False、`--arm` 默认 S0 ⇒ 产品默认 S0（byte-for-byte 不变）。
- `cui/producer.py::PublishResult` 已含 `arm_id` / `decision_rule` / `seed` / `propensity` / `verified`；`counted ⟺ persisted ∧ verified` 为**不变量**（非独立字段）。
- **待核实**：产品实际存储记录（fs / sqlite adapter）是否真的带上 `arm_id` / `verified` / `counted` 语义；存储层是 `dict(record)` 透传，若上游未写入则缺。
- **不改产品代码**：只出计划（touch list + 改动性质 + 风险 + 授权点）。

## 5. 验收口径（叶产物）

- 叶1：8 字段齐全（F1–F8）；“逼近稠密”定量陈述给出 `X₁保护/稠密保护` 与 `X₁密度/稠密密度`；claim 明确 `model-conditional`，不得写“产品可用 / 真实九成”。
- 叶2：最小接线 5 步（d/α 来源 → 表加载 → 触发时点 → 落盘 → 观测 → 回退，共 6 动作）；touch list 每个文件标性质与授权点；一致性契约三量（密度/保护/成本）；红队 ≥5 类故障。
- 三值：达标 / 未达标 / 不可判定；不可判定不得写成红/绿。

## 6. 返回组级（每叶 ≤20 行）

一句话结论 + 关键数字 + 证据路径 + 三值状态 + `task_id`（由拉起方逐字记录）。
