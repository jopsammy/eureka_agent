# W51 · 风险-价值解耦与 q 的公平判决（DECOUPLE_W51）

> **角色**：中层 / group lead（W51）。冻结组级契约（v3 模型 + 等预算口径）→ 派三叶（独立验证 / 独立复算 / 理论）→ 整合 + 组级独立复算。
> **召回（本节点 = 中层 / group lead，逐节点）**：`G0-zero-mask-meta-discipline-ritual`（读 `references/middle-layer.md`：冻结组级契约 → 派叶 → 整合/复核）· `M4-ringofamphoreus`（单支线可写面；无跨支线修复/共享面；不建权威代表）· `cross-branch-coordination`/TSL（共享面只读；未起实例/端口，未碰核/桥/Cherry）。
> **写面**：新增 `modules/模块14_崔判官系统/bench/f38b/v2/crash_model_v3.py`、`.../v2/w51/{__init__.py,run_w51.py}`、`execution/E7/DECOUPLE_W51.md`、`test_reports/f38/f38b_w51_{group_*,leaf1_*,leaf2_*,leaf3_*}/`。**未改** `v2/**` 既有（`crash_model.py`/`w48`/`w49`/`w50`）、`public/**`、`.eureka/**`、冻结物。
> **claim 上限**：`model-conditional`（受 v3 声明式 latent-risk 崩溃模型约束）；**不推真实世界、不宣称产品可用 / causal / 闭合**。
> **三值**：`[已证实]`=脚本直算且**经独立复算**；`[推断]`=机理归因未独立核；`[当前不可判定]`=缺数据/统计分辨率不足。
> **G2**：N/A —— 任务级分析交付，不改全局现状；`current-note.md` 归主线程 closeout。

---

## §1 一句话判决

**把"崩溃风险"与"工作价值"物理解耦后，q 的*结构机会*（`Δclean = full_oracle − value_oracle`）确实随耦合度 ρ 下降而上升——在 d=1、high 档，bytes 从 ρ=1 的 **+1.34pp**（=W50 天花板）升到 ρ=0 的 **+5.32pp**、graded 升到 **+7.09pp**，且 low/medium 同向（6 格一致、单调）——但这是 `Δclean≤H` 的**点估计趋势**，单格 Wilson CI 在极小画布上仍有重叠（不显著）。真正稀薄的是**兑现**：W50 的 pre-step 启发式 `q_weighted` 在价值目标下**恒劣于** value-DP（−2.0 ~ −9.7pp），而把 H1 `q̂` 喂进 q-aware DP（`q_dp_qhat`）在 d=1 的 bytes/graded/k1 上**恒为 0**——瓶颈是**估计器**（H1 `q̂` 是 bytes 派生、解剖不了独立风险特征），不是机会。⇒ **在 ρ≤0.5 且 d=1（且用 q-aware DP、且 k≥2 或 const/距离度量、且有一个能捕获风险特征的*新*估计器）时 q 值得投入；其余——尤其 d≥6 目标饱和、或仅用 W50 启发式、或沿用 H1 bytes-`q̂`——剪掉。** `[已证实]`（本器械/画布内，趋势）；兑现缺口 `[已证实]`；"riskiest 处即最有价值处" 属 `[推断]`。

> **一句话回答"q 在什么条件下才真正有价值"**：**只有当"风险与价值解耦（ρ 低）、死线很紧（d=1，个别 graded d=3）、且你愿意同时投入一个 q-aware DP 规划器与一个面向风险特征的估计器"三者叠加时，q 才有可兑现的价值；在价值加权 + 宽松 d + 现成 H1 估计器的常态下，q 的独立增量≈0，应当剪掉。**

---

## §2 v3 模型与器械自检（ρ=1 复现 v2）

### 2.1 模型（`crash_model_v3.py`，不改 v2）

```
hazard_v3(f, tier, ρ) = (1−ρ)·hazard_risk(f, tier) + ρ·hazard_align(f, tier)      ρ∈[0,1]
  hazard_align(f,tier) ≡ v2 crash_model.hazard(f,tier)        （∝ bytes/tail/big-run 的"价值对齐"项）
  hazard_risk (f,tier)  = clip(base_risk·(1 + w_risk·risk_latent), 0, cap)       （价值无关 latent 风险）
  risk_latent = 0.65·window_occ(sid,wi) + 0.35·step_noise(sid,seq)                 （哈希流；从不读 bytes）
```

- **价值无关驱动**：原始 `step_trace.jsonl` 只有 `bytes_logical / seq / window_index` 等，**不含** tool 类型 / 时长 / 重试 / 权限拒绝 / 上下文占用。v3 因此把"工作无关的操作性风险（tool-type/error/retry 代理）"建成**受种子控制的 latent 过程**：窗口级"上下文占用"项（使崩溃在危险窗口聚集）+ 步级"突发噪声"项，两路哈希流只以 `(session, window)` 与 `(session, seq)` 为键，**结构与 bytes 无关**（声明式简化，`[推断]`/model-conditional）。
- **ρ 端点**：ρ=1 ⇒ `hazard_v3 ≡ v2 hazard`（精确）；ρ=0 ⇒ 仅 latent 风险 ⇒ q 与 v 解耦。
- **稀疏 / Y 分离**：崩溃为每步 Bernoulli（非"每步即灾点"）；`Y_phys`（真灾点）与 `Y_proxy`（审计预警超集）分离（沿用 v2）。

### 2.2 器械自检（先于一切新结论，`[已证实]`，叶 1 独立复算一致）

| 检查 | 量 | 判定 |
|---|---|---|
| **ρ=1 精确复现 v2** | `max\|hazard_v3(·,1.0) − v2 hazard\| = 0.0`（tol 1e-12，57 对）；同 seed 90 对 crash `y_phys` seq 列表全等 | **PASS** |
| **ρ=1 复现 W50 结论** | `Δclean(bytes/graded, k1, d1, S3·high) = +1.342 / +1.343 pp` | = W50 **+1.34pp** ✅ |
| **ρ=0 解耦（无价值泄漏）** | 池化 `Pearson(q,v_bytes) = 0.107`，置换检验（n=5000）**p=0.676 / 0.671** ⇒ 不显著；n=19（噪声底 ±~0.23） | **PASS** |
| **事件稀疏** | 15 个 (tier,ρ) 经验崩溃率 ∈ **[0.228, 0.356]**（远 <1） | **PASS** |
| **Y 分离** | 全 seed 聚合 `\|Y_phys Δ Y_proxy\| ∈ [260,488] > 0` | **PASS** |
| **事件数对账** | 15/15 (tier,ρ) 组级 n 与叶 1 重算 `diff=0`（high: 282/289/288/298/298 …） | **PASS** |

> **红先证修正（诚实登记）**：任务书红先证②原写"ρ=0 且 v⊥q 时 Δclean 仍大 ⇒ 实现有误（应抛断言）"。**经推导与实测，该断言在理论上不成立**：只要风险在空间上有聚集（任何逐步风险过程都有），`full_oracle` 就能"瞄准"高分险步而优于"假设均匀崩溃"的 `value_oracle`——即使 q⊥v。这是 **q 的真实价值来源（spatial targeting），不是 bug**。W50 的 `unconditional Δ_clean(q=f(v))=0` 已被其自身证伪，属同类。⇒ 本工作把红先证②**改写为 sound 的泄漏守卫**：「ρ=0 时置换检验证明 `Pearson(q,v)` 不显著（无价值泄漏）」；「Δclean 在 ρ=0 是否大」改为**如实报告 + 机理归因**，不据此判 bug（见 §5）。这与 W50 对 brief 的处置一致（如实证伪而非强行断言）。

---

## §3 Δq(ρ) / Δclean(ρ) 曲线（等预算，逐格核对点数）

**口径**：S3 画布，event-level `P(V_lost≤d)`（崩溃从 v3 hazard 采样，60 seeds，配对放置 seed）；k=1；等预算 `C = Σ_w min(1,|w|)`，六策略逐格点数核对 **360 格 0 不匹配**。
- `Δq(ρ) = q_weighted(true q) − value_oracle`（题设定义；W50 pre-step 启发式，**用真 q** 即最佳情形）
- `Δclean(ρ) = full_oracle − value_oracle`（q 的结构天花板）
- 诊断臂：`Δq_hat = q_weighted(H1 q̂) − value_oracle`、`Δq_dp_hat = q_dp(H1 q̂ 喂 DP) − value_oracle`（现成估计器**可兑现**量）

### 3.1 tier=high, k=1, **bytes**（pp）

| ρ | d | Δq_heur | Δq_hat | Δq_dp_hat | **Δclean** |
|---|---:|---:|---:|---:|---:|
| 0.00 | 1 | −2.48 | −3.55 | **0.00** | **+5.32** |
| 0.00 | 3 | −26.24 | −34.04 | 0.00 | +0.00 |
| 0.25 | 1 | −4.15 | −3.11 | 0.00 | +2.77 |
| 0.50 | 1 | −7.64 | −2.43 | 0.00 | +2.08 |
| 0.75 | 1 | −8.39 | −2.01 | 0.00 | +2.01 |
| 1.00 | 1 | −9.73 | −2.01 | 0.00 | **+1.34** |
| ≥0.5 | 6 | ≤0 | 0.00 | 0.00 | **+0.00** |
| 任意 | 12 | 0.00 | 0.00 | 0.00 | **+0.00** |

### 3.2 tier=high, k=1, **graded**（pp）

| ρ | d | Δq_heur | Δq_hat | Δq_dp_hat | **Δclean** |
|---|---:|---:|---:|---:|---:|
| 0.00 | 1 | −7.09 | −3.55 | 0.00 | **+7.09** |
| 0.00 | 3 | −19.50 | −25.89 | **+3.55** | **+4.61** |
| 0.50 | 3 | −15.97 | −18.06 | +3.47 | +3.47 |
| 1.00 | 1 | −9.73 | −7.72 | 0.00 | **+1.34** |
| 1.00 | 3 | −10.40 | −10.40 | **+6.71** | +6.71 |
| 任意 | ≥6 | ≤0 | ≤0 | 0.00 | **+0.00** |

### 3.3 d=1 跨 tier/arm（Δclean 趋势，pp；单调但 CI 重叠）

| tier | bytes ρ0 / ρ0.5 / ρ1 | graded ρ0 / ρ0.5 / ρ1 |
|---|---:|---:|
| high | +5.32 / +2.08 / +1.34 | +7.09 / +2.08 / +1.34 |
| medium | +4.25 / +2.62 / +0.31 | +6.38 / +2.62 / +0.31 |
| low | +4.19 / +1.79 / +0.77 | +5.91 / +3.58 / +0.77 |

**读法（关键，务必带条件）**：
1. **Δclean 随 ρ↓升、随 d↑降**：d=1 最可分离，**d≥6 目标饱和（value_oracle 已覆盖全部 ⇒ Δclean≡0）**——q 的价值区间被"紧死线"封住。
2. **Δclean 单格不显著**：如 high·bytes·d1·ρ0，`full_oracle` 点 0.2234 CI[0.1787,·] vs `value_oracle` 点 0.1702 CI[·,0.2184] **重叠**。趋势（6 格同向单调）比单格可信，但仍属点估计趋势。
3. **兑现贫瘠**：`Δq_heur` 恒负（pre-step 启发式结构性劣于价值 DP）；`Δq_dp_hat` 在 bytes/graded·k1·d1 **恒 0**（H1 `q̂` 为 bytes 派生，解剖不了 latent 风险）；`q̂` 仅在 **ρ 高 / const 度量 / k≥2 / graded d3** 时才兑现（graded d3 可到 +3.5~+6.7pp；叶 3 复算 d=1 全域 max `Δq_dp_hat`=7.958pp 在 const·k4）。⇒ **机会存在、但现成估计器吃不到** = 估计器是约束。

---

## §4 理论剪枝（反哺）与搜索空间缩减

### 4.1 可判定规则（W51 叶 3，从冻结数据复算 + W50 证书界）

```
给定 (ρ, d, v, q)，先解一次 value-oracle C_V（O(C·N²) DP）。然后：
A【sound，不误杀】证书界路由：H = Σ_{i: v_i≤d, i∉cov(C_V)} q_i / Σq_i；因 0 ≤ Δclean ≤ H，
                     H < τ  ⇒ PRUNE(q)。   （H=0 ⇒ Δclean≡0 精确）
B【sound，饱和】  目标饱和路由：d ≥ 6（本画布 value_oracle 全覆，H=0，实测 Δclean=0 精确）⇒ PRUNE(q)。
C【经验，事后】    机会路由：Δclean < τ ⇒ PRUNE(q)（机会不存在）
D【估计器轴】      兑现路由：Δq_dp_hat < τ ⇒ 不为 q̂ 估计器子搜索投入（现估计器不可兑现）
τ = 2pp（对齐 5pp 判据量级与本画布噪声）。
```

- **sound 性**：A/B 由证书界 `0≤Δclean≤H` 保证**不会误杀**（叶 3 全网格 **0 误杀**，`max(Δclean−H)=0.0`）；C/D 是事后经验口径（用于回测/缩减估计，非保证）。
- **两路由关系**：本画布 `H` 偏松（high·bytes·d1：ρ0 H=31.4pp / ρ1 H=12.2pp），故 A 单靠证书只能剪 d≥6 与 H<τ 的格；真正大面积剪来自 **B（饱和，50%）** 与 **C/D（经验）**。

### 4.2 缩减比例（叶 3 从 `w51_results.json` 复算，1440 格全网格）

| 规则 | 剪除 | 占比 | 说明 |
|---|---:|---:|---|
| **A** 证书 H<τ（k1，360 可核格） | 270 | **75.0%** | **误杀 0**；H=0 处（270）精确剪 |
| **B** 饱和 d≥6 | 720 | **50.0%** | Δclean≡0 精确 |
| **C** 经验 Δclean<τ | 1299 | **90.21%** | 保留 141 格（d1:118 / d3:23） |
| **D** 估计器 Δq_dp_hat<τ | 1377 | **95.62%** | bytes+graded **98.75%** |
| **策略族** | 7 → 3 | **−57.1%** | （W50 五臂视图 5→3 = −40%） |
| **q̂ 估计器子搜索** | 整档退出 | **−100%** | 现 H1 不可兑现（估计器轴） |

> **综合**：整体剪掉 **~90%** 的策略×ρ×tier×arm×k×d 评估格；**q 侧子搜索（估计器选择 + q 启发式 + 其 k/d 调参）基本整体出局**，除非你主动投入"面向风险特征的*新*估计器 + q-aware DP"这一条新支线（那属 §1 的窄带 KEEP）。保留的 141 格集中在 **d=1（118）/d=3（23）、ρ 低端、bytes/graded**——正是"值得投入"的窄带。

### 4.3 若 q 仍低价值：为什么不是实现 bug（三条可复核自检，`[已证实]`）

1. **实现无泄漏 / 复现正确**：ρ=1 `hz_diff=0`、`crash_draw_equal=True`，`Δclean(bytes/graded,k1,d1)=+1.342/+1.343pp` 精确 = W50 +1.34pp；ρ=0 置换检验证明 `q⊥v`（p≈0.67）。⇒ 复现链与解耦链都成立。
2. **瓶颈是估计器而非机会**：ρ=0 时机会 `Δclean` 为正（+5.3/+7.1pp）而 `Δq_dp_hat(d1)=0`——说明 H1 `q̂`（bytes 派生）吃不到独立风险信息；这是**估计器质量**问题，不是度量/实现问题。
3. **度量非恒零**：d=1 机会为正且随 ρ↓升（bytes 5.32→2.08→1.34；graded 7.09→2.08→1.34；medium/low 同向）；`Δclean≤H` 证书界全网格成立（0 违例）——排除"Δ 恒零"与"券界失效"两类实现 bug。

---

## §5 边界与未闭合（不宣称闭合）

| 项 | 三值 | 说明 / 解锁条件 |
|---|---|---|
| Δclean(ρ) 随 ρ↓升、d↑降（趋势） | `[已证实]`（趋势，器械内） | 6 格同向单调；叶 2 独立复算逐位一致；点估计 |
| 单格 Δclean 显著性（d=1, bytes/graded, high） | **`[当前不可判定]`** | 极小画布（S3 3 会话/19 点），Wilson CI 重叠；需更大画布 + 多重比较校正 |
| ρ=1 精确复现 v2/W50（+1.34pp） | `[已证实]` | hz_diff=0；叶 1/叶 2/叶 3 三处一致 |
| Δq_heur（pre-step 启发式）在价值目标恒负 | `[已证实]` | −2.0~−9.7pp；结构性（启发式劣于 DP） |
| H1 `q̂` 喂 DP 在 bytes/graded·k1·d1 恒 0 | `[已证实]` | 估计器（bytes 派生）吃不到 latent 风险 |
| `Δq_dp_hat` 在 const·k4·d1 可达 7.96pp | `[已证实]`（叶 3 复算） | 说明估计器在距离度量/更高 k 可兑现部分价值 |
| ρ≤0.5 & d=1 值得投入 q | `[推断]` | 依赖"更好风险估计器 + q-aware DP"两项投入；本器械未证外部可兑现 |
| "风险往往长在最有价值处"（真实世界 q↔v 正相关） | **`[当前不可判定]`** | v3 latent 风险是合成代理；需真实失败标签/tool 元数据/生产 trace |
| 画布分辨率 & 多重比较 | **`[当前不可判定]`** | S3 19 点 / S2k3 11 点；本报告一律给点估计 + 已标注 CI 口径 |

- **回退点**：删除 `v2/crash_model_v3.py` 与 `v2/w51/**` 即回 W50 状态；`v2` 既有、`w48/w49/w50`、冻结物未受任何改动。
- **资源/时限**：纯离线；单脚本代码级 deadline 120s（watchdog+finally），`run_w51.py` 实测 **2.8s**；无实例/端口/核桥/Cherry；种子（主 MC 0..59、置换 20261127、placement seed*1000+17）写入各 JSON。
- **G2**：N/A（任务级分析，`current-note.md` 归主线程）。

---

## §6 复算命令与证据

### 6.1 复算（工作目录 `D:\eureka_agent`；`$env:PYTHONIOENCODING="utf-8"`；纯离线）

```powershell
cd D:\eureka_agent; $env:PYTHONIOENCODING="utf-8"
# 组级全网格（~3s；--out 指定 run-scoped 新目录）
python "modules\模块14_崔判官系统\bench\f38b\v2\w51\run_w51.py" --out "test_reports\f38\f38b_w51_group_<new>"
# 叶 1 独立验证 v3（ρ=1 复现 / ρ=0 解耦 / 稀疏 / 事件对账）
python "test_reports\f38\f38b_w51_leaf1_20261127T093218Z\verify_v3.py"
# 叶 2 独立复算（24 格逐位对账）
python "test_reports\f38\f38b_w51_leaf2_20261127T093439Z\recompute.py"
# 叶 3 理论剪枝（从组级 JSON 复算规则与缩减）
python "test_reports\f38\f38b_w51_leaf3_20261127T093228Z\prune_analysis.py"
```

### 6.2 证据（run-scoped 唯一目录）

| 内容 | 路径 |
|---|---|
| 组级权威数据 | `test_reports/f38/f38b_w51_group_20261127T092923Z/{w51_results.json, SUMMARY.md}` |
| 叶 1 独立验证 | `test_reports/f38/f38b_w51_leaf1_20261127T093218Z/{verify_v3.py,verify_v3.json,NOTE.md}` |
| 叶 2 独立复算 | `test_reports/f38/f38b_w51_leaf2_20261127T093439Z/{recompute.py,recompute.json,NOTE.md}` |
| 叶 3 理论/剪枝 | `test_reports/f38/f38b_w51_leaf3_20261127T093228Z/{THEORY.md,prune_stats.json,prune_analysis.py,NOTE.md}` |
| v3 模型 | `modules/模块14_崔判官系统/bench/f38b/v2/crash_model_v3.py` |
| 组级 harness | `modules/模块14_崔判官系统/bench/f38b/v2/w51/run_w51.py` |

### 6.3 组级台账（task_id 逐字，来自 `task` 工具返回）

| 节点 | subagent_type | task_id | 证据落点 | 状态 |
|---|---|---|---|---|
| W51 叶 1 独立验证 | general | `ses_de3a85473ffeHjlBAKqnlWAnWk` | `f38b_w51_leaf1_20261127T093218Z/` | 已交付：四项 PASS |
| W51 叶 2 独立复算 | general | `ses_de3a82efcffeUnBMSvcIZ8ru7r` | `f38b_w51_leaf2_20261127T093439Z/` | 已交付：24 格 abs diff=0 |
| W51 叶 3 理论剪枝 | general | `ses_de3a80324ffex7LUXeuM9iF2Bc` | `f38b_w51_leaf3_20261127T093228Z/` | 已交付：剪 90.21%，0 误杀 |

> **拓扑留痕**：单支线、无跨支线共享面。三叶并行、共消费组级冻结件（`crash_model_v3.py` + `w51_results.json`）：叶 1 验模型、叶 2 独立复算数值、叶 3 从冻结数据出理论。组级不自闭合；叶均未越级宣称闭合。
> **本文件只交付 W51 组级结论；不闭合上层 G 项，不替代 `current-note.md`，不改任何冻结判据。claim = model-conditional。**
