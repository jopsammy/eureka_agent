# W55 组级契约 — 稀疏极限与 q 的价值区间（group lead 冻结）

> 支线：W55（中层 / group lead）。claim：**model-conditional**（v3 耦合 latent-risk 崩溃模型，`rho=0.5`；三档 hazard）。**不推真实世界 / 不宣称产品可用 / 不宣称 causal / 不宣称闭合。**
> 召回：`G0-zero-mask-meta-discipline-ritual`（G0）· `M4-ringofamphoreus`（本支线执行面可写；涉他支线/共享面返回闸门包）· `cross-branch-coordination`（TSL：共享面只读、不重启、不起实例）。

## 0. 冻结口径（继承 W54，不得改）

- 核步 = 每个 `tool_event`；`L` = 崩溃核步 − 最近**含自身**更早打点核步（无则回退会话起点）；`d` = 可耐受损失（核步）；保护 `P(L≤d)`；密度 = 打点数/核步数。
- 参考线：`1/(d+1)` = 100% 保护的结构临界（stride `d+1`）。**有限 n 的等间距**最小满保护密度 = `ceil(n/(d+1))/n`（n 整除 `d+1` 时恰为 `1/(d+1)`）。
- `α` 目标线（flat hazard 等间距）：`(1-α)/(d+1)`。integer stride 使等间距只能跳档，故多数 (d,α) 无法真正低于 `1/(d+1)`——这是待证事实，不是前提。

## 1. 画布与种子（唯一基线，禁止各叶另建）

- `N_STEPS = 128`；`CANVAS_SEEDS = (20261127, 20261128, 20261129)`（3 张画布，事件池化）。
- `ARM="S3"`；`RHO=0.5`；`TIERS=(low,medium,high)`；`DS=(1,2,3,5,10)`；`ALPHAS=(0.01,0.05,0.10)`。
- `R_MC=400`；`CRASH_SEED=20261127`；`Q_TAG="W55S3"`；`Z95=1.959963984540054`。
- 器械：`bench/f38b/v2/w54/instrument.py` **只读复用**（不改 v2/v3 与 w54 冻结物）。W55 只新增 `w55/params.py` / `w55/common.py` / `w55/strategies.py`（group 基线，叶只读）。

## 2. 五候选（+1 参考）

| 名称 | 放置规则 | 参数（每格搜索） | 备注 |
|---|---|---|---|
| `uniform_even` | 等间距 stride `s`：`0,s,2s,…` | 扫 `s` | 任务要求的"等间距"版 |
| `jitter_uniform` | iid Bernoulli `p`（列同概率） | 二分 `p` | 任务要求的"抖动均匀"版；flat hazard 下保护 `1-(1-p)^{d+1}` |
| `q_tilt` | `p_t ∝ q_t`，均值= density | 二分 density | 风险倾斜 iid |
| `x_hazard` | 累积 `Σq ≥ θ` 打点并清零 | 二分 θ | θ 按 (d,α) 目标标定 |
| `oracle` | 已知真 hazard 的加权 DP | 二分 k | 上界 |
| **`spacing_blind`（参考）** | q-blind 均匀权 DP | 二分 k | **可部署的 q-blind 最优对照**；q 价值须与它比，而非只与 jitter 比 |

> 判据纪律：`jitter_uniform` 是"抖动"稻草人；公平的 q-blind 对手 = `spacing_blind`（+ `uniform_even`）。q 的价值结论必须同时给三条对照。

## 3. 验收口径（Wilson 下界）

- 一格"达标" ⇔ 3 画布**池化**事件的 `wilson_lb(hits, events) ≥ 1-α`（`Z95`）。
- 最小密度 = 该策略参数搜索下达标的最小 density（确定性策略 density = 打点数/n，逐画布同 k；随机策略为均值）。
- **逐格核对打点数**：`per_window_sum == total_ckpts`，`density == ckpts/n`（随机策略核 `ckpts_total / (R*n)`）。
- 三值标注：`达标 / 未达标 / 不可判定`；不可判定不得写成红/绿。

## 4. 红先证（两跑制，每叶必做）

- **RED1（任务强制）**：断言"`密度 < 1/(d+1)` 时等间距保护 = 1" → 必须抛 `AssertionError`（stride `d+2`，`crash_all`，保护 `(d+1)/(d+2) < 1`）。
- **RED2（任务强制）**：断言"`α=0` 时能低于 `1/(d+1)`" → 必须抛（α=0 需保护=1，等间距最小密度 `ceil(n/(d+1))/n ≥ 1/(d+1)`）。
- **GREEN**：`stride=d+1` 保护 = 1；且 `α>0` 存在可低于线之格（预期 `d=10,α=0.10`，stride 12）。
- 落盘 `RED.log` / `GREEN.log`，结果 JSON 记录 `raised/passed`。

## 5. 叶分工与写面（文件级隔离）

| 叶 | 交付物 | 可写面 |
|---|---|---|
| 叶1 | 最小密度表：`(d×α×tier)` 五候选 + 参考线 + 逐格打点数；`result.json`/`SUMMARY.md`/`NOTE.md` | `w55/run_leaf1.py`、`w55/leaf1/**`、`evidence/tasks/f38/f38b_w55_mind_<UTC>/**` |
| 叶2 | `<1/(d+1)` 区间的 q 提升（vs jitter/equal/spacing_blind）+ 判据 + 异质性阈值（rho 扫 + spike 构造）；证据 + NOTE | `w55/run_leaf2.py`、`w55/leaf2/**`、`evidence/tasks/f38/f38b_w55_qvalue_<UTC>/**` |
| 验证叶 | 不复用叶 runner 的独立复算（闭合式/暴力重算）+ 独立红先证 | `w55/verify_indep.py`、`w55/verify/**`、`evidence/tasks/f38/f38b_w55_indep_<UTC>/**` |
| 组级（我） | 整合判决、第一代 X 候选、`execution/E8/SPARSITY_LIMIT_W55.md` | `execution/E8/**`、`w55/GROUP_*` |

- 禁止：改 `params.py`/`common.py`/`strategies.py`/w54/v2/v3；跨叶写文件；改他支线；起实例/重启核桥。
- 脚本须带**代码级 watchdog**（≤300s，单次 ≤5min）与 RSS 记录；`finally` 清理（无实例可清）。

## 6. 返回给组级（每叶 ≤20 行）

一句话结论 + 关键数字（最小密度表/提升表）+ 红先证 raised/passed + `wall_ok`/elapsed/RSS + 证据路径 + 三值状态 + 自己的 `task_id`（逐字）。
