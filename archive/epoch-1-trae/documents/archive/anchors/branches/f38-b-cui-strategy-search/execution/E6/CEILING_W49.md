# W49 · 放置上限线 · 收口（CEILING_W49）

> **角色**：中层 / 上限线组（W49）。产物 = 本 md；整合 4 个叶（叶 1 理论上限 / 叶 2 聚集度扫描 / 叶 3 confound 复验 / 叶 1b q̂→规划器捕获率）+ 中层独立复算。**不宣称闭合**，最终验收归上级 / 人类。
> **召回记录（逐节点）**：`G0-zero-mask-meta-discipline-ritual`（中层，已加载并读 `references/middle-layer.md`：冻结组级口径 → 派叶 → 整合/独立复算）· `M4-ringofamphoreus`（单支线可写面，无跨线修复/共享面，不建权威代表）· `cross-branch-coordination`/TSL（共享面只读；未起实例/端口，未碰核/桥/Cherry）。
> **写面**：新增 `modules/模块14_崔判官系统/bench/f38b/v2/w49/{__init__.py,oracle.py,run_ceiling.py,cluster_scan.py,confound_recheck.py,qhat_planner.py}`、`test_reports/f38/f38b_w49_{ceiling,cluster,confound,qplanner}_*/`、`test_reports/f38/f38b_w49_group/`、本 md。**未改**冻结物（`execution/E2/J_FROZEN.md`、`PREREG_*`、`execution/GROUP_CONTRACT.md`）与 `v2/**` 既有、`w48/**`、`public/**`、`.eureka/**`。
> **claim 上限**：`model-conditional`（受声明 v2 崩溃模型约束）；**上限是"该崩溃模型内"的上限**，不推真实世界、不宣称产品可用/causal/闭合。
> **三值**：`[已证实]`=脚本直算且可复算（含中层独立复算）；`[推断]`=机理归因未独立核验；`[当前不可判定]`=缺数据/越界。
> **G2**：N/A —— 任务级分析交付，不改全局现状；`current-note.md` 归主线程 closeout。

---

## §1 判决

**按冻结判据：`Δceiling` 最大 +24.1pp（S2k3·medium·k=1·d=1；次 +23.9pp high、主画布 S3·high +18.2pp），≥15pp 且集中在「弱聚集度 · k=1 · d=1 · 中/高危」区间 ⇒ 放置这条线「有空间」，不满足 `<5pp 全关闭`。** `[已证实]`

**但对「q 这条路是否值得继续」的决定性判定：`Q 拿不到一半`，故「q 排序」子线应关闭。** `[已证实]`
- q̂ 喂进**同一个最优规划器**总捕获 0.65–0.91（关键格中位 **0.818**）——看似过半；但把「盲的最优间距」（同 DP、常数权重、**不用 q**）拆出后，它已占 **0.692**（中位），**q̂ 排序的增量只有 0.124（中位）**。
- 折成绝对量：q̂ 排序在关键格只加 **+2.5 / +2.3 / +3.7 / +2.3pp**（S3·high / S2k3·low/med/high），= `Δceiling` 的 **10–14%**、= hazard-info 部分的 **26–40%**，**远低于「一半」**。
- W48 近邻启发式只拿 ~+2pp；叶 3 间隔匹配后排序残差 **+0.76pp**（<5pp）。`qa_oracle ≡ qa_floor1`（真 hazard 排序与 q̂ 排序逐位相同）⇒ 排序已饱和。

> **一句话**：**放置的「上限」很宽（+24pp，线不关），但这是「自由放置/更聪明间距」的功劳，不是 q 的功劳；q 排序只能拿到 10–14%（2–4pp），远不到一半 ⇒ 关掉「q 排序」子线，把注押在 q 无关的「密度 + 最优间距规划」上（d 作为滑块）。**

---

## §2 oracle 算法与最优性

### 2.1 口径（与 W48 完全同度量）

- 每会话有序写步 `1..N`（真实 `seq`，不假设连续）；打点落在步 `i` 本身**不保护 i**。
- `dist(i)=seq_i − seq_prev`，`seq_prev`=最近前置打点 seq（严格 `<i`），无则会话起点虚拟点 `seq_start−1`；`L=dist`。
- 期望等价式：`E[P(L≤d)] = Σ_i h_i·1[dist(i)≤d] / Σ_i h_i`，`h_i = crash_model.hazard(feat_i, tier)`（oracle 已知每步真实危险度）。
- 预算：`C = Σ_w min(k,|w|)`（每会话，= W48 uniform-k 实际打点数）；uniform 用 `place_uniform(feats,k,seed*1000+17)`；oracle 用同一 `C`、**自由位置**。

### 2.2 精确 DP（覆盖最大化）

选点 `c_1<…<c_m`（`c_0=0` 会话起点虚拟）。段 `(c_{t-1},c_t]` 由 `c_{t-1}` 管辖，末段 `(c_m,N]` 由 `c_m` 管辖；位置 `c_t` 本身由前驱管辖。

```
cov(a,b) = Σ_{i=a+1..b} h_i·1[seq_i − seq_a ≤ d]      (a=0 用 seq_start−1)
f[1][b]  = cov(0,b)
f[m][b]  = max_{a<b} ( f[m-1][a] + cov(a,b) )
恰好 m 点 = max_a ( f[m][a] + cov(a,N) ) ;  ≤C 点 = max_{m=0..min(C,N)}
```

`E[L]` 下界（更稳对照）：同结构把 `cov(a,b)` 换成 `Σ h_i·(seq_i−seq_a)` 取最小，取恰好 `min(C,N)` 点（打点越多距离单调不增）。

### 2.3 最优性自证 `[已证实]`

- 叶 1：**DP vs 独立暴力枚举**（枚举全部 C-子集、按 nearest-earlier 直算）——408 例（N≤12,C≤3）+ 全网格 160 例（真实 C 至 8），`max|ΔP|=1.3e−15`、`max|ΔE[L]|=3.6e−15`，`all_match=True`（tol 1e−12）。
- 中层独立复算：另写暴力枚举（不与叶共用代码）复现 S3/S2k3 的 k1·d1 六格，`Δ` 与叶 1 差 ≤1.1pp（见 §3 表；主因 uniform MC 噪声）。
- 器械自检：W48 口径 S3·rc·high·k1·d1 实测 `P_uniform=0.39597`（ref 0.3960，Δ=−3e−5）。`[已证实]`

---

## §3 Δceiling 表（k=1、d=1、等总打点数 C）

> `P_uniform`=解析期望（uniform 随机放置 ≥400 次平均）；`P_oracle`=DP（已知真实 h）；`flat Δ`=同 DP 但常数 h（盲的最优间距，**不用 q**）；`haz-info Δ`=`Δceiling − flat Δ`（危险信息的净价值）。数值为中层独立复算（与叶 1 exact 版差 ≤1.1pp）。

| canvas·tier | P_uniform | P_oracle | **Δceiling** | flat Δ（盲） | haz-info Δ |
|---|---:|---:|---:|---:|---:|
| S3·low | .3687 | .4596 | **+9.1pp** | +6.2pp | +2.9pp |
| S3·medium | .3954 | .5418 | **+14.6pp** | +6.2pp | +8.5pp |
| **S3·high** | .4203 | .6018 | **+18.2pp** | +6.2pp | +12.0pp |
| S2k3·low | .6314 | .8437 | **+21.2pp** | +18.2pp | +3.1pp |
| **S2k3·medium** | .6178 | .8585 | **+24.1pp** | +18.2pp | +5.9pp |
| S2k3·high | .6053 | .8441 | **+23.9pp** | +18.2pp | +5.7pp |

- **Δceiling 最大值 = +24.1pp @ S2k3·medium·k1·d1**；主画布 S3 最大 **+18.2pp @ high·k1·d1**。`[已证实]`
- **≥5pp 格 20/96；≥15pp 仅 5 格，全在 k=1·d=1**；k≥2 或 d≥3 迅速回落；d≥6 多格饱和为 1.0（无空间）。`[已证实]`
- **关键读法**：`flat Δ`（盲的最优间距）在 S2k3 高达 +18.2pp——**几乎全部"上限"来自"自由放置 vs 每窗 uniform"的结构，而非危险信息**；S3 上 flat 占 6.2pp、haz-info 占 3–12pp。**Δceiling 是"(自由最优间距)+(危险信息)"之和，不能整体读作 q 的价值。** `[已证实]`
- **E[L] oracle 下界**：最大 gap 在 S3·high·k1·d1，`E[L]_uniform=2.289` vs `E[L]_oracle=1.752`（差 **0.537 写步**）；`E[L]_oracle` 全域 1.00–1.96，`E[L]_uniform` 1.00–2.44。`[已证实]`

### 3.1 q̂→最优规划器能拿多少（叶 1b）

| 关键格（Δ≥15pp） | Δceiling | q̂规划器 captured | 其中 flat/结构 | 其中 q̂排序增量 | q̂排序绝对量 |
|---|---:|---:|---:|---:|---:|
| S3·high·k1·d1 | .1790 | 0.648 | 0.510 | **0.139** | **+2.5pp** |
| S2k3·low·k1·d1 | .2124 | 0.914 | 0.805 | **0.110** | **+2.3pp** |
| S2k3·medium·k1·d1 | .2413 | 0.832 | 0.678 | **0.155** | **+3.7pp** |
| S2k3·high·k1·d1 | .2398 | 0.803 | 0.706 | **0.098** | **+2.3pp** |

> 全网格（Δ≥0.02 的 31/96 稳定格）captured 中位 1.0 / 均值 0.90；但**关键带 structural_frac 中位 0.692、qhat_order_frac 中位 0.124**。⇒ **上限主要由"换规划器（自由最优间距）"兑现，q̂ 排序只补一小口。** `[已证实]`
> 注：q̂ 与真实 h 的 per-session Pearson 在 S3 为 0.46–0.87、S2k3 有一会话 ≈−0.02（见叶 1b JSON）；q̂ 并非稳定排序器，这进一步压低其归因份额。`[已证实]`

---

## §4 聚集度扫描（叶 2）

### 4.1 判定表摘要（2 态 Markov，π_D=0.30、R=5、固定边际只变簇长 ℓ；336 格）

- **`Δraw = P_oracle − P_uniform`**（含结构基线）：`<5pp`=141 / `5–15pp`=149 / **`≥15pp`=46**；≥15pp 集中 **k=1、d∈{1,2}**，且**跨所有 c（含 flat）**——说明 **≥15pp 主要是结构基线，不是聚集度**。`[已证实]`
- **`Δcluster = Δraw − Δflat`**（聚集/危险信息贡献）：`<5pp`=288 / `5–15pp`=48 / **`≥15pp`=0**（无 ≥15pp 集中区）。**最大 +14.4pp @ iid·S3·low·k2·d1。** `[已证实]`
- 均值随簇长 ℓ **递减**：iid +2.8 > ℓ2 +2.2 > ℓ3 +1.9 > ℓ5 +1.3 > ℓ8 +0.9 > ℓ12 +0.6（pp）。

**判定（在什么聚集度 / d / 预算下，放置"上限"落在哪档）**：
| 量 | ≥5pp | 5–15pp | >15pp |
|---|---|---|---|
| `Δraw`（上限，含结构） | k1 d1–3 / k2 d1–2；中高危为主 | 多数 k1 d2–3、k2 d1 | **k1 d1–2（含 flat）** |
| `Δcluster`（仅危险信息） | **iid/ℓ2–3（弱聚集）· k1–2 · d1–2** | 弱聚集少格 | **无** |

> **反直觉但已证实的结论**：放置的**危险信息边际价值在"弱聚集/独立隔离"处最高**（iid +2.8pp 均值、峰值 +14.4pp），**随簇长增加而下降**；强簇时 uniform 随机点常落进长危险簇、意外覆盖后续步，oracle 优势反而缩小。`[已证实]`（合成模型内）⇒**"崩溃越聚集、放置越值钱"不成立；值钱的是"危险点被隔离、预算极低、d 很小"。**

### 4.2 产品真实世界落在哪个聚集度

- **v2 声明模型在真实 trace 上的 hazard 聚集度**：`ℓ_hat ≈ 1–2（弱聚集）`；S3 lag-1 自相关 −0.23~−0.34（反聚集锯齿）、危险 run 1.6–1.75；S2k3 lag-1 −0.14~+0.05、run 2.0–2.33。`[已证实]`（仅该模型内）
- **真实世界自然崩溃聚集度 = `[当前不可判定]`**：v2 hazard 是合成风险代理，不是自然失败 ground truth。需：自然崩溃/失败标签（真实 outcome 序列）、或在线 outcome 流、或生产事故时间序列，才能估真实集群长。现有 trace 无此标签，不可外推。

---

## §5 confound-free 复验（叶 3）

### 5.1 复现（S3·rc·high·k1·d1，60 seeds）`[已证实]`

`uniform .3960 / qa_global .5302 / qa_reverse .5101 / qa_floor1 .6007 / qa_oracle .6007` —— 全部与 W48 精确对齐（±0.02）。

### 5.2 间隔直方图匹配（real-write-step 口径 R4；bootstrap 1000）

| 比较 | Δ (pp) | 95% CI | 显著? |
|---|---:|---|---|
| a) qa_global − 自身间隔克隆 | **+11.54** | [+7.51,+15.29] | 是 |
| b) qa_reverse − 自身间隔克隆 | **+10.29** | [+6.74,+14.09] | 是 |
| c) 克隆(qa_global) − uniform | **+1.88** | [−1.94,+5.61] | **否** |
| c') 克隆(qa_floor1) − uniform | **+2.88** | [−1.15,+6.68] | **否** |
| d) qa_global 强制到 uniform 间隔 − uniform | +1.11 | [−2.16,+4.17] | 否 |
| d') 同上 − 真 qa_global | **−12.31** | [−16.30,−8.23] | 是 |

- **W48 表面增益作为「间隔/密度效应」全部消失**：+20.5pp→+2.88pp(ns)、结构 +11.4pp→+1.12pp(ns)、排序 +2.0pp→+0.76pp（<5pp）。`[已证实]`
- **但两点必须同时读**：① `arm − 自身克隆` 仍有 +10.3~+17.6pp ⇒ **"放在哪里"确实重要**；② **反向 q̂ 也拿到 +10.29pp** ⇒ 这个"位置对齐"**不是排序正确性带来的**（正/反 q 都拿），而是 q 放置启发式（前一步/窗位/起点回退）带来的结构对齐。`[推断]`（机理未完全形式化）
- **口径告警**：naive 原始 seq 差（Gseq）会把打点落到无 write 的 seq 空洞（S3 会话 2/3 有 seq 空洞），"幽灵保护"把残差虚增到 +10.63pp；**real-write-step（R4）是有效口径**。`[已证实]`
- **未完全隔离的残差**：克隆的"随机锚点"可能偏向晚起点，`arm−clone` 的 +10~17pp 里有多少纯属"首个打点更早"而非排序，`[当前不可判定]`，需锚点分布匹配的更强对照。

---

## §6 复算命令与边界

### 6.1 复算（工作目录 `D:\eureka_agent`，`$env:PYTHONIOENCODING='utf-8'`；纯离线，无实例/端口/核桥）

```powershell
cd D:\eureka_agent; $env:PYTHONIOENCODING="utf-8"

# 叶1 理论上限（~2s）
python -m modules.模块14_崔判官系统.bench.f38b.v2.w49.run_ceiling
# 叶2 聚集度扫描（~18s）
python  modules\模块14_崔判官系统\bench\f38b\v2\w49\cluster_scan.py
# 叶3 confound 复验（~0.2s）
python  modules\模块14_崔判官系统\bench\f38b\v2\w49\confound_recheck.py --base "D:\eureka_agent\test_reports\f38" --out "<dir>"
# 叶1b q̂规划器捕获率（~0.3s）
python  modules\模块14_崔判官系统\bench\f38b\v2\w49\qhat_planner.py
# 中层独立复算（暴力 oracle + uniform MC）
python  test_reports\f38\f38b_w49_group\verify_ceiling.py
```

### 6.2 证据路径（run-scoped 唯一目录）

| 内容 | 路径 |
|---|---|
| 叶1 Δceiling / E[L] / DP=暴力 | `test_reports/f38/f38b_w49_ceiling_20261127T075729Z/` |
| 叶2 聚集度扫描 + 判定表 | `test_reports/f38/f38b_w49_cluster_20261127T075741Z/` |
| 叶3 间隔匹配复验 | `test_reports/f38/f38b_w49_confound_20261127T120000Z/` |
| 叶1b q̂→规划器捕获 | `test_reports/f38/f38b_w49_qplanner_20261127T081246Z/` |
| 组级契约 + 中层独立复算 | `test_reports/f38/f38b_w49_group/{GROUP_FREEZE.md,verify_ceiling.py,verify_ceiling.json}` |

### 6.3 固定种子

uniform 放置 `seed*1000+17`（叶1 MC 400–1000 次）；W48 对齐 MC `crash seeds 0..59`；bootstrap 1000 次固定种子（叶3 `20261127`）；Markov 扫描固定种子。所有种子写入各结果 JSON。脚本内代码级 deadline ≤280s，实测 0.2–18s，单次 ≤5min。

### 6.4 三值边界 / 不宣称闭合

- `[已证实]`（本声明模型内）：Δceiling 数值与格位；DP=暴力；flat/haz-info 拆分；E[L] 下界；q̂ 排序增量 2–4pp；聚集度"弱聚集最值钱"；W48 间隔匹配后表面增益归零。
- `[推断]`：`arm−clone` 的 +10~17pp 是结构对齐而非排序（正/反 q 同拿）。
- `[当前不可判定]`：真实世界自然崩溃聚集度；克隆锚点偏置是否解释对齐残差；真实画布极小（S3 3 会话/19 点、S2k3 2/11）带来的统计分辨率。
- **不宣称闭合**；不推真实世界 / 不宣称产品可用 / 不宣称 causal。

---

## 附：task_id 台账（逐字，来自 `task` 工具返回）

| 节点 | subagent_type | task_id | 第二落点 | 状态 |
|---|---|---|---|---|
| 叶1 理论上限 | general | `ses_de40703f5ffeGiwj9A2Fp6UnBp` | `f38b_w49_ceiling_20261127T075729Z/` | 已交付 + 中层复算通过 |
| 叶2 聚集度扫描 | general | `ses_de406bd3effe61yZw6po6uISQ4` | `f38b_w49_cluster_20261127T075741Z/` | 已交付 + 中层复算通过 |
| 叶3 confound 复验 | general | `ses_de4068730ffe5cstqfbUozTms5` | `f38b_w49_confound_20261127T120000Z/` | 已交付 |
| 叶1b q̂规划器捕获 | general | `ses_de3f801bbffebbrcbBEmtOeAWA` | `f38b_w49_qplanner_20261127T081246Z/` | 已交付（中层拓扑复核后补派） |
| 组级独立复算 | 中层内联 | N/A | `f38b_w49_group/verify_ceiling.py` | 已完成 |

**拓扑留痕**：原 3 叶只回答"上限多高"；叶 1 返回后出现新信息（上限主要受结构基线影响，无法直接答"Q 能否拿一半"），按 §4.17/7-b 复核拓扑，补派叶 1b（q̂→DP 捕获率）——这是"q 是否值得继续"的决定性最后一块，故扩叶而非压平。
