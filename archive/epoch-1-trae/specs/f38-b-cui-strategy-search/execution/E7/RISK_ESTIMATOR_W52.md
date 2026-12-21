# W52 · 风险特征估计器：能否把 W51 的 +5~7pp 结构机会吃进策略（RISK_ESTIMATOR_W52）

> **角色**：中层 / group lead（W52）。冻结组级契约（v3 模型 + 等预算 DP + 特征切分）→ 亲建并运行组级冻结件（估计器 + 抓取实验 + 泄漏守卫 + 随机权重 null）→ 派两叶做**独立**验证（特征勘察 / 独立复算+PRUNE）→ 整合。
> **召回（本节点 = 中层 / group lead，逐节点）**：`G0-zero-mask-meta-discipline-ritual`（读 `references/middle-layer.md`：冻结组级契约 → 派叶 → 整合/复核）· `M4-ringofamphoreus`（单支线可写面；无跨支线修复/共享面；不建权威代表）· `cross-branch-coordination`/TSL（共享面只读；未起实例/端口，未碰核/桥/Cherry）。
> **写面**：新增 `modules/模块14_崔判官系统/bench/f38b/v2/w52/{__init__.py,features.py,estimator.py,run_w52.py}`、`execution/E7/RISK_ESTIMATOR_W52.md`、`test_reports/f38/f38b_w52_{group_*,leaf1_features_*,leaf3_recompute_*}/`。**未改** `v2/**` 既有（`crash_model.py`/`crash_model_v3.py`/`w48`/`w49`/`w50`/`w51`）、`public/**`、`.eureka/**`、冻结物。
> **claim 上限**：`model-conditional`（受 v3 声明式 latent-risk 崩溃模型约束）；**不推真实世界、不宣称产品可用 / causal / 闭合**。
> **三值**：`[已证实]`=脚本直算且**经独立复算**；`[推断]`=机理归因未独立核；`[当前不可判定]`=缺数据/统计分辨率不足。
> **G2**：N/A —— 任务级分析交付，不改全局现状；`current-note.md` 归主线程 closeout。

---

## §1 一句话判决

**用现有真实 trace 字段训出的风险估计器，吃不到那 +5~7pp：真实字段里根本不存在"与价值无关却与崩溃风险相关"的风险信号（16 个键中 0 个风险字段），估计器 AUC=0.443（<0.5、pearson(q,h)=−0.367，即与真实风险负相关）。** 原始 `Δq_dp` 看似 +6.03pp **超过** 2.7pp 门槛，但它**落在随机权重 null 带内**（同格 null 均值 +4.20pp / p95 +7.45pp，struct 仅处 null 的 27.5 百分位）——这是"值-最优基线（value_oracle 按覆盖步数最优、却对崩溃聚集盲视）"的结构性混杂，**不是**风险信息带来的增益。⇒ **判决 = 真实特征 NO（不可归因）**；`Δclean` 的 5.32/7.09pp 本身也落在 null 带内，故**在 19 点画布上连"结构机会"都无法与放置噪声分离**——"能否吃到"在**子oracle层=当前不可判定**。**正式 PRUNE(q̂) 风险估计器子搜索（ρ0/d1），直到：(a) 产品侧新增记录风险字段（可观测相关 ≳0.33），且 (b) 画布放大到 null 带 < 2.7pp 使子oracle增益可被证明。**

> **一句话回答"要吃到需要什么"**：**不是换个更好的模型——是缺观测面。** v3 的风险是 bytes-blind 哈希流（真实 step trace 也从不记录 tool/时长/重试/错误/权限/上下文/并发），估计器无从下手。要兑现，必须先让**风险字段真正被记录**（错误码/权限拒绝/重试·连续失败/距上次失败时间最正交），再**放大画布**把随机放置噪声地板压到 2.7pp 以下，否则再好的 q̂ 也只是在噪声里洗牌。

---

## §2 特征可得性勘察（叶 1 独立；`[已证实]`）

**扫描**：`test_reports/f38/f38b_w40b_arms_*/**/step_trace.jsonl`（叶 1：102 文件 / 840 行 / 0 坏行）与 W15 校准源。**字段并集 = 16 键**：

| 类别 | 字段 | 处置 |
|---|---|---|
| **value 派生（禁用）** | `bytes_logical` | 价值量，进特征即泄漏 |
| **结构化位置** | `arm_id, session_id, step.seq, trigger_id, window_index` | 可作风险特征候选，但见下 |
| **审计-元数据** | `counted, emitted, verified, coverage, decision_event, decision_rule, propensity, seed, paths, _missing` | 检查点/审计属性，非逐步风险 |

> **风险字段判定 `[已证实]`**：**不存在任何与 bytes 无关却与该步崩溃风险相关的真实字段**（`risk_related_fields_found = []`；唯一 `fail` 子串在 `session_id`（`…flyfefail`）内，系巧合）。结构化位置在 v3 中也是**风险盲**：`risk_latent = 0.65·hash(sid,window) + 0.35·hash(sid,seq)`，其哈希键（window/seq）的**数值**与哈希输出无关联——所以结构化特征对 ρ=0 风险无信息（AUC≈0.44 实证，见 §3）。

**最小必记字段清单（叶 1，信息量降序，均须正交于 value）**：① 错误码/类别 ② 权限拒绝 ③ 重试数 / 连续失败数 ④ 距上次失败时间 ⑤ 调用时长/超时 ⑥ tool 名称/类型 ⑦ 上下文占用率 ⑧ 并发数。其中 ①–④ 为结果/失败信号（最接近"风险"、与 bytes 近正交）；⑤–⑧ 为资源压力信号，与 bytes 弱相关，**须偏相关正交化后再用**。

---

## §3 估计器指标（S3 hold-out 标签；`[已证实]`，叶 3 独立复算一致）

| 估计器 | AUC | 前向斜率 | ECE | pearson(q, 真 hazard) |
|---|---:|---:|---:|---:|
| struct_gbm @ **ρ=0** | **0.443** | −0.202 | 0.045 | **−0.367** |
| struct_logit @ ρ=0 | 0.465 | −0.103 | 0.034 | −0.170 |
| struct_gbm @ **ρ=1** | 0.659 | 0.305 | 0.165 | 0.551 |
| proxy_logit @ ρ=0, σ=0（诊断） | 0.641 | 1.031 | 0.020 | 0.994 |

**读法**：
- **ρ=0（风险解耦端）= 无信息**：结构化估计器 AUC 0.44–0.47（≈随机、且负相关），pearson 对真实风险为负 ⇒ 真实字段**解剖不出** latent 风险。这就是"W51 机会存在、估计器吃不到"的量化复现，根因是**观测面缺失**，不是模型弱。
- **ρ=1（价值对齐端）AUC 0.659**：这是**结构化"窗口尾部/位置"项**捡到的 v2 危险结构（`w_tail`/`pos_ramp`），不是价值泄漏；它说明估计器管线本身能把"可观测结构"学出来——但在 ρ=0 该结构对哈希风险无用。
- **可观测代理（诊断）σ=0**：AUC 0.641、斜率 1.03、ECE 0.02、pearson 0.994 ⇒ 只要给一个**完美可观测**的风险通道，估计器可近无损恢复 hazard（含真 hazard 越 noisy-Bernoulli 导致 AUC 上限仅 ~0.6–0.7，pearson 0.994 才是真恢复度）。

---

## §4 抓取实验（核心）：等预算 DP + 随机权重 null 对照

口径同 W51：S3 画布，event-level `P(V_lost≤d)`，崩溃从 `crash_model_v3` 采样（60 seeds，配对放置）；DP=`dp_exact`（exactly-C）。`Δq_dp = P(q_dp) − P(value_oracle)`；`Δclean = P(full_oracle) − P(value_oracle)`。

### 4.1 关键格（S3, tier=high, k=1；pp）`[已证实]`

| ρ | d | arm | Δclean | struct_est Δq_dp | risk_oracle Δq_dp | proxy σ=0 | proxy σ=大 | **null p95** |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| 0.00 | 1 | bytes | **+5.32** | +6.03 | +5.32 | +5.32 | +1.06 | **7.45** |
| 0.00 | 1 | graded | **+7.09** | +6.03 | +7.09 | +7.09 | +1.77 | **7.45** |
| 0.00 | 3 | graded | +4.61 | +1.77 | +4.61 | +4.61 | +2.84 | 4.61 |
| 0.50 | 1 | graded | +2.08 | +1.39 | +1.74 | +1.74 | +2.08 | — |
| 1.00 | 1 | bytes | +1.34 | −3.02 | −4.70 | −4.70 | −0.34 | — |
| 1.00 | 3 | graded | +6.71 | −5.71 | +0.67 | +0.67 | +1.01 | — |

- **器械自检（复现）**：ρ0/d1 的 `Δclean = +5.319 / +7.092`，与 W51 **逐位一致**（叶 3 独立复算差 ≤0.0002pp）。
- `risk_oracle`（把真实 `hazard_v3(·,ρ=0)` 喂 DP）在 ρ=0 精确等于 `full_oracle`（同 ew）⇒ +5.32/+7.09，**是"知道风险"的（同义反复）天花板**。
- `proxy σ=0` 同样精确 = full_oracle（q̂∝hazard）——**证明 DP+估计器管线在信号存在时能复现天花板**，非 bug。
- S2k3 画布 ρ0/d1 的 `Δclean = 0`（机会在 W51 就只在 S3 出现），故 r* 在 S2k3 不可判定。

### 4.2 随机权重 null（决定性对照）`[已证实]`

对同格跑 40 次 **ew=random[0,1)** 的 DP，`Δq_dp` 分布：
- S3 bytes d1：**mean +4.20pp / p95 +7.45pp / max +7.45pp**；struct 的 +6.03 仅处 **27.5 百分位**（`struct_ge_null_frac=0.275`）。
- 独立 seed 稳健跑（叶 3）：+3.69/7.09pp；graded d1 +4.2/7.45pp——结论稳定。

> **为何 null 是合法的（不是 bug）**：`value_oracle` 用 ew=1 最大化"被覆盖步数（count）"；在 ρ=0，崩溃按 hash 风险**在窗口内聚集**、与价值无关 ⇒ count-最优会避开昂贵高值步、同时**避开了崩溃聚集处**；随机权重 DP 覆盖的**步数相同**（叶 3 实测 count 不变），但覆盖**集合不同**、更"撒得开"，反而命中聚集。⇒ `Δclean` 与部分 `Δq_dp` 本质是"任何 hazard/撒开感知的放置都能赢 count-最优 value_oracle"的**基线效应**，不是风险信息。

---

## §5 判决、非-bug 三自检、PRUNE（抓取失败分支）

### 5.1 判决（三值明确）

- **真实特征能否归因地吃 ≥2.7pp**：**NO**（`[已证实]`）。raw +6.03pp 但 AUC 0.443<0.55、且 < null p95 7.45（27.5 百分位）→ **不可归因**。
- **结构机会本身**：`Δclean` +5.32/+7.09 复现 W51，但**落在 null 带（mean+4.2 / p95+7.45）内** ⇒ 在 19 点 / 282 事件画布上，**任何子oracle估计器的增益都无法与放置噪声分离** ⇒ "能否吃到"在**子oracle层 = `[当前不可判定]`**（非产品红/绿）。
- **仅当 oracle 级直接风险观测**（risk_oracle 上限 +8.51pp 全局 max）能在 S3 突破 null p95——但那是"已知真 hazard"，非同义反复之外无信息价值。

### 5.2 为什么不是实现 bug（三条可复核自检 `[已证实]`）

1. **管线正确（信号存在即可吃）**：喂真实风险 hazard（oracle）或完美可观测代理（σ=0）→ `Δq_dp` 精确 = `Δclean`（+5.32/+7.09），DP+估计器无 bug；空转仅因**信号不在**。
2. **无价值泄漏 / 守卫有效**：`assert_no_value_features` 对 bytes 配置抛断言（RED raised）；行为 canary 用"bytes 决定的目标"验证——含 bytes 的 hold-out AUC **0.952** vs 纯结构 **0.306**（inflation **0.646**，可检测）⇒ 生产配置确实排除了价值泄漏，增益不可归咎于泄漏。
3. **度量与复现正确、非恒零**：`Δclean` 复现 W51（差 ≤0.0002pp）；每次放置 exactly-C（48 格 0 mismatch）；null 经独立复算且"随机覆盖步数 == value_oracle 步数"成立 ⇒ 排除"Δ 恒零/券界失效/预算漂移"三类实现 bug；失败是**特征缺失 + 统计分辨率**，不是代码。

### 5.3 正式 PRUNE(q̂)（证书界结论）

- 复用 W51 证书界 `0 ≤ Δclean ≤ H`（H=未被 value_oracle 覆盖且价值≤d 的风险质量）：本器械内 `Δclean≤H` 全网格 0 违例（W51 已验）——故 **H<τ ⇒ PRUNE 仍 sound**。
- **本任务新增判据**：`attributable_eat = (Δq_dp ≥ 2.7) ∧ (AUC ≥ 0.55) ∧ (Δq_dp > null_p95)`。真实特征 `attributable_eat=False` ⇒ **PRUNE q̂ 风险估计器子搜索（ρ0/d1）**。
- **条件性 KEEP（非当前）**：仅当 (i) 记录 §2 最小风险字段且其与 latent 风险可观测相关 **≳ r*≈0.33**（详见 §5.4），**且** (ii) 画布放大使 `null_p95 < 2.7pp`，才重新评估。

### 5.4 信息增益门槛（需多大才够，`[推断]`，叶 1 独立同向）

- 以可观测代理 `obs = risk_latent + N(0,σ)` 扫 σ：原始增益在**信息分支**（低噪声侧）随相关 r 递减，**首次跌破 2.7pp 的 r\* ≈ 0.331（S3）**——即"原始增益够 2.7pp"只需可观测相关 ≈0.33。
- **但**：即便 r=1.0（完美代理）在 S3 也仅 +5.32pp < null p95 **7.45pp** ⇒ **仅靠 19 点画布，2.7pp 的"可归因"门槛结构性不可证**（须 raw > 7.45pp ≈ 2.75×bar 才越得噪声地板）。**结论：先补观测面（r≳0.33），再放大画布压窄 null 带**，二者缺一不可。

---

## §6 落地形态（失败分支的 PRUNE + 条件成功时的可执行形态）

**当前（失败分支）**：无风险字段 + 画布不足 ⇒ **不做 q̂ 打点；继续用 value_oracle（按价值-损失 DP）**。理由见 §5。

**条件成功时（已补风险字段 + 画布足够）的 `P(q,d)` 可执行形态（三行）** `[推断]`：
1. **估计**：`q̂(step) = calibrate( P(crash | err_code, perm_denied, retry/连续失败, Δt_since_fail, duration, tool_type, ctx_util, concurrency) )`，**value-blind**（严禁 bytes_*），isotonic 校准；在线 O(1) 维护特征窗口，无回溯。
2. **规划**：给定 d，在价值累积轴 step_cum 上跑 **exactly-C DP**，事件权重 `ew=q̂`，最大化 `Σ q̂·1[V_lost≤d]`；复杂度 O(C·N²)（或流式 O(N·C) 近似，O(1) 额外内存、仅存 C 个打点）。
3. **闸门**：仅当该画布上 `Δq_dp > null_p95(d)` **且** `q̂ AUC>0.55` 才提交 q-路径；否则回退 value_oracle（即正式 PRUNE）。**打点规则**：对每个核心步若 `q̂_i·v_i` 落入 DP 选中集即打点，否则不打；无需比率阈值即可与 DP 一致。

---

## §7 边界与未闭合（不宣称闭合）

| 项 | 三值 | 说明 / 解锁条件 |
|---|---|---|
| 真实 trace 无"价值无关但风险相关"字段 | `[已证实]` | 16 键 0 风险字段；叶 1 独立扫描 102 文件/840 行 |
| 结构化估计器 @ρ=0 无风险信息（AUC≈0.44–0.47，pearson<0） | `[已证实]` | 组级 + 叶 3 独立复算一致 |
| 真实特征 raw Δq_dp +6.03pp 属混杂、不可归因 | `[已证实]` | < null p95 7.45，处 27.5 百分位 |
| `Δclean`(+5.32/+7.09) 落在 null 带内、单格不可与噪声分离 | `[已证实]`（本画布） | 与 W51「单格 Wilson CI 重叠」一致；趋势仍单调 |
| 管线正确（oracle/σ=0 复现天花板） | `[已证实]` | 排除实现 bug |
| 可观测风险相关 r*≈0.33 才够原始 2.7pp | `[推断]` | 代理诊断；真实字段能否达到未知 |
| 可归因地"吃到"需 r≳0.33 **且** 画布使 null 带<2.7pp | `[推断]` | 二者缺一不可 |
| 真实世界 q↔v 关系 / 新字段真实增益 | **`[当前不可判定]`** | v3 latent 风险为合成代理；需真实失败标签/tool 元数据/生产 trace |
| 画布分辨率 & 多重比较 | **`[当前不可判定]`** | S3 19 点/282 事件；S2k3 机会为 0 |

- **回退点**：删除 `v2/w52/**` 与 `execution/E7/RISK_ESTIMATOR_W52.md` 即回 W51 状态；v2 既有、w48–w51、冻结物未受改动。
- **资源/时限**：纯离线；单脚本代码级 deadline 120s（watchdog+finally）；`run_w52.py` 实测 **3.4–5.7s**；无实例/端口/核桥/Cherry；种子（主 MC 0..59、训练 0..47、评估标签 1000..1039、null 40 draws、placement exact-C）写入 JSON。
- **G2**：N/A（任务级分析，`current-note.md` 归主线程）。

---

## §8 复算命令、证据、组级台账

### 8.1 复算（工作目录 `D:\eureka_agent`；`$env:PYTHONIOENCODING="utf-8"`；纯离线）

```powershell
cd D:\eureka_agent; $env:PYTHONIOENCODING="utf-8"
# 组级全网格（~5s；--out 指定 run-scoped 新目录）
python "modules\模块14_崔判官系统\bench\f38b\v2\w52\run_w52.py" --out "test_reports\f38\f38b_w52_group_<new>"
# 叶 1 独立特征勘察
python "test_reports\f38\f38b_w52_leaf1_features_20261127T095854Z\trace_fields.py"
# 叶 3 独立复算 + null + 估计器 AUC + PRUNE
python "test_reports\f38\f38b_w52_leaf3_recompute_20261127T100239Z\recompute_w52.py"
```

### 8.2 证据（run-scoped 唯一目录）

| 内容 | 路径 |
|---|---|
| 组级权威数据 | `test_reports/f38/f38b_w52_group_20261127T132000Z/{w52_results.json, SUMMARY.md}` |
| 叶 1 独立特征勘察 | `test_reports/f38/f38b_w52_leaf1_features_20261127T095854Z/{trace_fields.py,fields.json,NOTE.md}` |
| 叶 3 独立复算+PRUNE | `test_reports/f38/f38b_w52_leaf3_recompute_20261127T100239Z/{recompute_w52.py,recompute.json,NOTE.md}` |
| 组级 harness | `modules/模块14_崔判官系统/bench/f38b/v2/w52/{features.py,estimator.py,run_w52.py}` |

### 8.3 组级台账（task_id 逐字，来自 `task` 工具返回）

| 节点 | subagent_type | task_id | 证据落点 | 状态 |
|---|---|---|---|---|
| W52 Leaf2 估计器+抓取（组级冻结件，group lead 亲建亲跑） | —（主线程内联执行） | —（非 subagent；组级冻结件由 group lead 承载） | `f38b_w52_group_20261127T132000Z/` | 已完成：Δclean 复现 + null/守卫/red-first 全绿 |
| W52 Leaf1 独立特征勘察 | general | `ses_de38f3545ffeyGIvdtiKl5dTBk` | `f38b_w52_leaf1_features_20261127T095854Z/` | 已交付：16 键 0 风险字段；最小清单；r*/null 解读 |
| W52 Leaf3 独立复算+PRUNE | general | `ses_de38ef352ffeqvZF44RhF6FGmI` | `f38b_w52_leaf3_recompute_20261127T100239Z/` | 已交付：Δclean 差≤0.0002pp；null 复现；AUC 0.443/0.465；PRUNE |

> **拓扑留痕**：单支线、无跨支线共享面。**Leaf2（估计器+抓取）为组级共享冻结件**（所有叶消费其 JSON/口径），由 group lead 亲建亲跑（避免三跳串行中转的协调损耗 > 净收益；中层不越级宣称闭合）。Leaf1/Leaf3 为**独立外置验证**（自写脚本、自写目录、只读组级产物），非自审。叶均未越级宣称闭合。
> **本文件只交付 W52 组级结论；不闭合上层 G 项，不替代 `current-note.md`，不改任何冻结判据。claim = model-conditional。**
