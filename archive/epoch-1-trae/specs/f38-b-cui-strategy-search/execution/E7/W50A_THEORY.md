# W50A_THEORY — q 的定位价值判据与剪枝定理

> **角色**：叶 W50-a（价值加权理论 / 剪枝定理），由 W50 group lead 拉起。产物 = 本文；脚本与证据见 §9。
> **召回（本节点，显式三项）**：
> ① 翁法罗斯之环（M4-ringofamphoreus）：我是叶 W50-a；本节点 = 检测/执行/收口；执行「单支线执行面可写、无跨线修复、不建代表」；产物 = 本 md + 证据目录；证据落点 = `test_reports/f38/f38b_w50_a_20261127T085437Z/`。
> ② 石心十人（TSL / cross-branch-coordination）：共享面只读；未起实例/端口；未碰核/桥/Cherry。
> ③ lelouch（G0-zero-mask-meta-discipline-ritual，叶角色，读 `references/leaf.md`）：自建结论 → 红先证可复算；不越级宣称闭合。
> **写面**：新增 `modules/模块14_崔判官系统/bench/f38b/v2/w50/theory_w50a.py`、证据目录、本 md。**未改** `v2/**` 既有、`w48/**`、`w49/**`、`public/**`、`.eureka/**`、冻结物。
> **claim 上限**：`model-conditional`（v2 声明崩溃模型 `crash_model.py` 内）；**不**推真实世界、**不**宣称产品可用/causal/闭合。
> **三值**：`[已证实]`=脚本直算且可复算；`[推断]`=机理归因未独立核；`[当前不可判定]`=缺数据/越界。
> **G2**：N/A —— 任务级分析交付，不改全局现状；`current-note.md` 归主线程 closeout。

---

## §0 一句话结论

**q 的「干净增量」不能被 `Cov(q,v)` 度量，必须按三个基线口径拆开读** `[已证实]`：

1. **口径 S（价值盲 spacing）**：所谓「q 的增益」主要是 **v 的价值**（q 只是 v 的代理）；`const-q` 相对 spacing 已得 +8.1pp（纯 v），q=f(v) 时全部收益都是 v —— **brief 原话「增益由 Cov(q,v) 决定、v⊥q 时→0」在此口径成立**（那是 confound，不是 q 的价值）。`[已证实]`
2. **口径 V（frozen value-oracle，uniform-q）**：操作量 `Δ_clean = q_weighted − value_oracle`。它受**可覆盖空间 H** 支配，**不由 Cov 支配**；且 `q=f(v)` 时 `Δ_clean` **未必为 0**（d 够大让高 v 步可覆盖时可 >0）。`[已证实]`
3. **口径 R（v-informed，q̂=E[q|v]）**：**唯一干净量** `Δ_resid` = q 相对 v 的**残差信息**。**`q=f(v) ⇒ Δ_resid = 0.000pp`（所有 d，精确）**，与 `Cov(q,v)` 多高无关；`Δ_resid` 随 `1−R²(q|v)` 升（+0.34）、与 `|Cov|` 反向（−0.27）。`[已证实]`

> **对 brief 的裁决**：原话「增量由 Cov(q,v) 决定」是**口径 S** 的表述（q 作 v 代理）；**`q=f(v) ⇒ 无增益` 只在口径 R 严格成立**，在口径 V 作为**无条件命题是错的**（合成最大 +50.9pp）——本文据实登记 `unconditional REFUTED`。**W50 应把「q 的真实增量」锚在 `Δ_resid`，把 `Δ_clean` 作为 operational 量并配 `Δ_clean ≤ H` 的证书界。**

**真实数据（S3/S2k3 × tier × k∈{1,2} × d∈{1,3,6}）**：**`H = 0`，故 `Δ_clean = 0.00pp` 精确**——value-oracle 已覆盖全部「可覆盖」步，剩余 q 质量滞留在 `v_i > d` 的**不可覆盖**步（d=1 时占 q 质量 39.5–56.3%）；d=6 全档、d=3 的 S2k3 画布饱和。`[已证实]`（本模型内）

---

## §1 形式化（与冻结 §1/§2 一致）

- 每会话有序步 `1..N`；价值 `v_i` per-session 归一 `mean=1`（v2=bytes）；崩溃权重 `q_i`（= `crash_model.hazard`）。
- 打点集 `C`（自由位置，`|C| ≤ C0`，`C0 = Σ_w min(k,|w|)`）。崩溃于 i 从**严格早于** i 的最近打点 `s(i)=max{c∈C:c<i}` 恢复，无则会话起点（虚拟 0）。
- **价值损失**（冻结 §2）：`V_lost(i) = Σ_{u∈(s(i),i]} v_u`（value 累积距离，含 i 自身）。
- **覆盖**：`covered(i) ⟺ V_lost(i) ≤ d`。**q 口径覆盖**：`cov_q(C) = Σ_{i: covered} q_i / Σ_i q_i`。
- **四个规划器**（同预算 C0、同 v-距离）：

| 规划器 | argmax 目标 | 基线含义 |
|---|---|---|
| `spacing` | `Σ 1[dist(i)≤d]`，**v≡1, w≡1** | 价值盲、q 盲（纯间距） |
| `value-oracle`（口径 V） | `Σ 1[V_lost(i)≤d]`，**w≡1** | 知 v、**假设 uniform 崩溃**（q 盲） |
| `v-informed`（口径 R） | `Σ q̂_i 1[V_lost(i)≤d]`，**q̂=E[q\|v]** | 知 v、**从 v 可推断 q** |
| `q-oracle`=`full-oracle` | `Σ q_i 1[V_lost(i)≤d]` | 知 v 且知真 q（上限） |

- **两个干净增量**：`Δ_clean = cov_q(q-oracle) − cov_q(value-oracle)`；`Δ_resid = cov_q(q-oracle) − cov_q(v-informed)`。二者 `≥0`（q-oracle 是全体的上确界）。

### §1.1 假设（Assumptions）
- **A1（模型）**：v2 声明崩溃模型 `crash_model.py` 内；`q_i = hazard(feat_i,tier)` 只读观测特征；`v_i = bytes` per-session 归一 `mean=1`。
- **A2（损失度量，冻结 §2）**：`covered(i) ⟺ V_lost(i)=Σ_{u∈(s(i),i]}v_u ≤ d`；打点严格保护其后步、不保护自身；无前置打点回退会话起点。
- **A3（规划器）**：四规划器**同预算 `C0`、同自由位置 DP**（不受每窗 k 约束；W49b 自由度差在此被消除，从而只隔离"信息"）。
- **A4（上限）**：`q-oracle = full-oracle` 是信息上限；冻结 §3 的具体 `q-weighted` 启发式 ≤ 之（本文主结论用上限，结论对任何具体启发式只更弱成立）。
- **A5（v-informed 模型类）**：`q̂=E[q|v]` 以 deg≤3 多项式近似；模型类越丰富残差越小 ⇒ `Δ_resid` 是"相对该模型类"的残差信息下界（越丰富越接近真残差）。
- **A6（claim 上限）**：`model-conditional`；不推真实世界、不宣称 causal/产品可用/闭合。

---

## §2 命题 1（收益公式与因子分解）——v 定幅度、q 定权重

**Proposition 1.** 对**期望价值损失** `E[V_lost] = Σ_i q_i·V_lost(i) / Σ q_i`，在段 `(a,b]` 内插入一个打点于 `c`（前驱 `a`、后继 `b`）的边际减少为

```
ΔE[V_lost] = D_v(a,c) · Q(c,b) / Σ q ,
  其中 D_v(a,c) = Σ_{u∈(a,c]} v_u ,   Q(c,b) = Σ_{t∈(c,b]} q_t .
```

**证明要点** `[已证实]`：插入 c 后，`t∈(c,b]` 的 `V_lost` 由 `D_v(a,t)` 降为 `D_v(c,t)=D_v(a,t)−D_v(a,c)`，降幅恒为 `D_v(a,c)`；对这些 t 按 q 求和即得。

**解读（关键）**：
- `D_v(a,c)`（每次崩溃的**降幅**）**只由 v 决定** ⇒ **损失幅度由 v 定**；
- `Q(c,b)`（受影响崩溃的**总权重**）**只由 q 决定** ⇒ **q 只定"哪里算数"**；
- 打点值得加的位置 = 前段 v 累积 × 后段 q 累积最大处。**q 无法单独定位价值：必须与 v 共同定位。** 这把"q 的增量价值来自 q 与 v 的共同结构"严格化。

**数值自证（§8 玩具例）**：`v=[1,1,2,1,1], q=[1,1,3,1,1], d=2, C0=1`；对 `c=2`：`D_v=2, Q=5 ⇒ 10/7=1.429`（最大，故选 c=2，与 q-oracle 一致）；`c=3`：`D_v=4, Q=2 ⇒ 8/7=1.143`。`[已证实]`

---

## §3 命题 2（区间覆盖重构 + 可判定 headroom 界）

**Proposition 2a（区间 stabbing 恒等）.** `covered(i) ⟺ C ∩ [t_lo(i), i−1] ≠ ∅`，其中 `t_lo(i)=min{c : D_v(c,i)≤d}` 仅由 `(v,d)` 决定。故覆盖最大化 = **最大权区间 stabbing**，可由段 DP 精确求解（即 `oracle.py` 的 DP，把 seq-距离换成 value-距离；本文 DP 与暴力枚举 `max|Δ|=1.8e-15` 对齐）。`[已证实]`

**Proposition 2b（个体可覆盖）.** `i` 个体可覆盖 `⟺ v_i ≤ d`。因任意前驱 c<i 都有 `V_lost(i)=Σ_{c+1..i} v ≥ v_i`；若 `v_i>d` 则恒不可覆盖（否则 `c=i−1` 即可）。

**Proposition 2c（headroom 证书界）.** 设 `C_V` = value-oracle 解，`U = {i : v_i≤d} \ cov(C_V)`（**可覆盖但 value-oracle 未覆盖**的步），令

```
H := Σ_{i∈U} q_i / Σ_i q_i .
```

则 **`Δ_clean ≤ H`**，且因 `Δ_clean ≥ 0`（q-oracle 最优）⇒ **`H=0 ⇒ Δ_clean=0` 精确**。

**证明**：q-oracle 相对 `C_V` 只能新增覆盖 `C_V` 未覆盖的步；新增的 q 质量必落在 `U` 内（`v_i>d` 者不可覆盖，不计），故增量 q 覆盖 ≤ `Σ_U q`。`[已证实]`

**实测**：全 2016 合成构型 `max(Δ_clean − H) = 0.0000pp`（界成立，无越界）。`[已证实]`

> **H 的紧致性** `[推断]`：H 是**sound 但常偏松**的界。构型 `H≥5pp` 上 `Δ_clean/H` 均值 0.072、中位 0、p90 0.28、max 0.87 —— 空间存在但 q-oracle 常因预算冲突拿不满。故 H 适合做**闸门（够小即剪）**，单独不够做**预测**。

---

## §4 核心：三口径分解与 brief 调和

### 4.1 口径 S（价值盲 spacing）——brief 原话在这里成立
相对 `spacing`（v≡1,q≡1），q 唯一能做的就是「借 v 指位置」。`const-q`（无 q 信息）已相对 spacing 得 **+8.1pp**（纯 v）；`f_v` 族 6.5–10.1pp、`indep` 族 6.4–11.9pp（均值，含 v 混淆）。⇒ **"看起来 q 带来的增益"主要是 v 的价值**；`q=f(v)` 时全部是 v；`v⊥q` 时 q 指不动 v。**brief「增量由 Cov(q,v) 决定 / v⊥q→0」= 该口径的 confound 陈述。** `[已证实]`

### 4.2 口径 V（frozen value-oracle，uniform-q）——操作量 + headroom 界
`Δ_clean` 是 W50 冻结 §5 的 `q_weighted − value_oracle`。它 = **残差信息**（口径 R，下）**+** value-oracle 自身"假设 uniform 而主动丢弃 v→q 链接"的欠保护。后者在 `d` 大到让高 v 步可覆盖时 **> 0**，故 `Δ_clean(q=f(v))` **不恒为 0**（合成 d=2 最大 +50.9pp）。受 `Δ_clean ≤ H` 约束。`[已证实]`

### 4.3 口径 R（v-informed，唯一干净量）——残差信息
令 `q̂=E[q|v]`（本文用 deg≤3 多项式拟合作模型类；`[推断]`：更丰富模型类下残差只会更小）。`Δ_resid = q-oracle − v-informed`。

**Proposition 3.** 若 `q=f(v)` 且 `f` 在规划器模型类内，则 `q̂=q` ⇒ v-informed 最优 = full-oracle ⇒ **`Δ_resid = 0`，与 `Cov(q,v)` 无关**。一般情形 `Δ_resid` 由 `q−q̂` 的**决策相关残差**驱动。
**实测**：`q=f(v)` 全 2016 构型、全 d ⇒ `Δ_resid = 0.000pp`（mean & max）；`indep_pos` 残差 ⇒ `Δ_resid` 均值 2.7pp（max 30）；`indep_random` ⇒ 1.16pp（max 14.1）。相关：`corr(1−R²(q|v), Δ_resid)=+0.34`，`corr(|Cov|, Δ_resid)=−0.27`。`[已证实]`

### 4.4 退化反例（q=f(v)：Cov 高但唯一增量=0）
**玩具例** `[已证实]`：`v=[1,1,2,1,1]`，`q=2v−1=[1,1,3,1,1]`（`Pearson=Cov 标准化=1.000`，`R²(q|v)=1.000`），`d=2`，`C0=1`：

| 规划器 | 选点 | `cov_q` |
|---|---|---|
| value-oracle（口径 V，w≡1） | 步 3（[T,T,F,T,T]） | 0.571 |
| q-oracle（full） | 步 2（[T,T,T,F,F]） | 0.714 |

- `Δ_clean = +14.29pp`（**Cov=1 却"买到"14pp** —— 这是 value-oracle 因假设 uniform 而漏保护高-v 步 3）。
- `H = 42.9%`（步 3 可覆盖、value-oracle 未覆盖，q 质量 3/7）。
- **`Δ_resid = 0.000pp`**（线性 v-模型精确复现 `q=2v−1` ⇒ v-informed 也保护步 3）。
⇒ **`Cov(q,v)>0` 但 q 的**唯一**增量=0** —— 正是 brief §3「即使 Cov>0 也拿不到增益」；但必须写成**口径 R** 的命题，不能写成"`Δ_clean` 无条件=0"。

> **对绝对命题的裁决**：`unconditional Δ_clean(q=f(v))=0` **被证伪**（合成 max +50.9pp）。`q=f(v)⇒0` 的正确落点是 `Δ_resid`。`[已证实]`

---

## §5 可判定剪枝规则

给定 `(q, v, d, C0)`，**事前**判定"是否引入 q"：

**规则（sound 证书 + 预测精化）：**
```
1) 解 value-oracle  C_V（精确 DP）。
2) 算 headroom  H = Σ_{i: v_i≤d 且 i∉cov(C_V)} q_i / Σ_i q_i .
3) sound 剪枝：若 H < τ            ⇒ PRUNE(q)（证书性；因 Δ_clean ≤ H）.
4) 预测精化（H ≥ τ 时，[推断]）：若 κ(d)·H < τ ⇒ PRUNE(q)，
   其中 κ(d) 由 (v,q,d) 标定（实测均值：d=1 0.044 / d=2 0.089 / d=3 0.101；中位≈0，max 0.87）。
5) 否则 KEEP：∃ 非平凡头寸 ⇒ 引入 q 排序。
```
- **阈值 τ**：取 `τ = 2pp`（对齐 W48 5pp 判据量级与本画布噪声；`Δ_clean<2pp` 视为无信号）。`[推断]`：τ 的最终值由 group lead 按 W50 判决带统一。
- **预测量（可选，便于可解释）**：用 `1−R²(q|v)`（残差比）作为 `Δ_resid` 的单调解读——高则 q 有独立信息；`> 1−δ` 时 `q≈f(v)` 应剪（R² 与 Δ_resid 正相关 +0.34）。

**阈值如何由 d 与 v-聚集跨度决定**：
- **d↑ ⇒ H↓**（饱和）：实测 `mean H` = d1 33.8 / d2 21.7 / d3 9.3 / d6 0 pp；d 超过会话 value 量级即 `H=0`，无条件剪。
- **v 聚集跨度 > d**：高 v 簇内步要么 `v_i>d`（不可覆盖，直接移出 U），要么需多点协同、单点护不住 ⇒ 有效 U 缩小、H 被压低。`qUnc := q-mass on {v_i>d}` 即该边界的诊断量（真实 d=1：39.5–56.3%）。
- **C0/画布**：C0 相对 N 大 ⇒ 全可覆盖 ⇒ `U→∅ ⇒ H→0`（W49b 自由度饱和）。

> **真实数据即触发 sound 剪枝**：S3/S2k3 全格 `H=0 < τ ⇒ PRUNE(q)`（`Δ_clean=0.00pp` 精确）。`[已证实]`

---

## §6 反例 / 边界（即使 q 与 v 相关，q 也拿不到增量）

| 边界 | 机制 | 实测证据 | 三值 |
|---|---|---|---|
| **(a) d 饱和** | `P→1`，`cov`→1，`U→∅`，`H=0` | d=6 全档 `H=0, Δ=0`；S2k3 d=3 `cov=1.000` | `[已证实]` |
| **(b) v 聚集跨度 > d** | 高 q(=高 v) 步 `v_i>d` 不可覆盖，q 质量滞留 | d=1 `qUnc` 39.5–56.3%（S3/S2k3）；`H=0` | `[已证实]` |
| **(c) q=f(v) 冗余** | q 唯一信息=0（残差=0）；仅口径 V 下有"欠保护"伪增量 | `Δ_resid=0.000pp`（全 d）；玩具例 `Δ_clean=14.3pp` 但 `Δ_resid=0` | `[已证实]` |
| **(d) 画布极小 / 每窗少点** | C0≈N ⇒ 每步一点 ⇒ 全可覆盖，`U→∅` | S2k3（5–6 步/C=3–4）d=3 `cov=1.0`；引 W49b"`.859` 是画布伪影" | `[已证实]`（本模型）/ W49b 同口径 |

> **补充（口径 V 的伪增量，不是 q 的价值）**：d 使高 v 步可覆盖且 value-oracle 留出 headroom 时，`q=f(v)` 也能让 `Δ_clean` 变大（合成 d=2 max +50.9pp）。这是 **(c) 在口径 V 的投影**，不可当作 q 的唯一信息。`[已证实]`

---

## §7 真实数据数值示例（S3 / S2k3）

价值 `v`=bytes（per-session 归一），`q`=hazard(tier)，预算 `C0=Σ_w min(k,|w|)`，S3 19 步 / S2k3 11 步。全部 `Δ_clean`、`Δ_resid` 以 q 口径覆盖。`[已证实]`

| 画布·tier | Pearson(q,v) | R²(q\|v) | k1·d1 cov_vo | Δ_clean | Δ_resid | H | qUnc(d1) |
|---|---:|---:|---:|---:|---:|---:|---:|
| S3·low | .482 | .501 | .605 | 0.00 | 0.00 | 0 | 39.5% |
| S3·medium | .479 | .529 | .551 | 0.00 | 0.00 | 0 | 44.9% |
| S3·high | .447 | .518 | .523 | 0.00 | 0.00 | 0 | 47.7% |
| S2k3·low | .102 | .104 | .443 | 0.00 | 0.00 | 0 | 55.8% |
| S2k3·medium | .136 | .084 | .437 | 0.00 | 0.00 | 0 | 56.3% |
| S2k3·high | .116 | .218 | .450 | 0.00 | 0.00 | 0 | 55.0% |

- **`H=0` 于所有 (k∈{1,2} × d∈{1,3,6}) 格** ⇒ `Δ_clean=Δ_resid=0.00pp` 精确。`[已证实]`
- **d=1 机制 = 边界 (b)**：唯一未覆盖步是 `v>1` 的不可覆盖步（如 S3 会话 3 的 6895B 步，归一 `v≈3.08>d`）；故 ~半 q 质量（高 bytes=高 hazard）**滞留不可覆盖区**，q 无处兑现。
- **d=3/6 = 边界 (a)/(d)**：S3 覆盖率 0.91–0.94（残留为 `v>3` 步）；S2k3 及 d=6 全档饱和至 1.0。
- **与 W48/W49 一致**：W49 报 q 排序只拿 `Δceiling` 的 10–14%（2–4pp），W49b 报 `Δceiling` 的 ≥15pp 全来自结构（等自由度后 haz-info ≤11.9pp）；本文给出**结构性零空间**的精确解释：**这批画布上 value-oracle 已把可覆盖集吃满，q 的增量本就为 0。**

> **注意口径**：本表是叶 a 的**快速直算**（单人、单次、自由位置 DP、精确）、用来给理论数值锚点；**不替代** W50-b 的全网格估计（Q̂ 协议 / MC 崩溃 / Wilson / bootstrap / 五策略等预算）。二者应一致（都受 `H` 与 `v_i>d` 支配）。

---

## §8 合成数值示例 + 红先证

**合成电池**：4 种 v 形状（flat/spike/cluster/random）× 7 种 q（const / f_v_linear / f_v_power / f_v_dec / indep_block / indep_pos / indep_random）× 6 rep × d∈{1,2,3,6} × C∈{1,2,3}；N=8，种子 20261127，共 2016 构型。`[已证实]`

| 量（pp） | 结果 |
|---|---|
| `Δ_resid`，q=f(v)（全 d） | **0.000 / 0.000**（mean / max） |
| `Δ_resid`，indep_pos / indep_random | 2.708 / 30.0；1.159 / 14.1 |
| `Δ_clean`，q=f(v) by d | d1 0.23/6.9；**d2 3.78/50.9**；d3 1.78/27.7；d6 0.00/0.00（mean/max） |
| `corr(1−R²(q\|v), Δ_resid)` | **+0.344** |
| `corr(\|Cov(q,v)\|, Δ_resid)` | **−0.271**（raw Cov 是错的预测量） |
| `max(Δ_clean − H)` | **0.0000**（2016/2016 界成立） |
| `mean H` by d | 33.8 / 21.7 / 9.3 / 0.0 |

**红先证（两跑制，rule-MDLT §五-1）** `[已证实]`：
- `A_RED`：`Δ_resid(q=f(v)) > 2pp` → **实抛**（0.000≤2，证明该"显著更优"断言可被证伪，非恒真）。
- `A_GREEN`：`Δ_resid(q=f(v)) ≤ 2pp` → **过**（残差增量≈0）。
- `A_POS`（防恒真）：`Δ_resid(indep_pos) > 2pp` → **过**（2.708pp，`Δ_resid` 非结构性零）。
- `B_RED`：`max(Δ_clean−H) > 0` → **实抛**（无越界）。
- `B_GREEN`：`Δ_clean ≤ H`（2016/2016）→ **过**。
- `SELFCHECK`：DP=暴力 `1.8e-15`，DP-eval=直接 V_lost `1.8e-15`，`all_match=True`。

---

## §9 复算、证据、三值边界与未闭合

### 9.1 复算（纯离线，≤1s；代码级 deadline 120s watchdog）
```powershell
cd D:\eureka_agent; $env:PYTHONIOENCODING="utf-8"
python "modules\模块14_崔判官系统\bench\f38b\v2\w50\theory_w50a.py"
```

### 9.2 证据（run-scoped 唯一目录）
| 内容 | 路径 |
|---|---|
| 脚本副本 / 结果 JSON / RED·GREEN / README | `test_reports/f38/f38b_w50_a_20261127T085437Z/{theory_w50a.py, w50a_results.json, RED.log, GREEN.log, README.md}` |
| 权威脚本 | `modules/模块14_崔判官系统/bench/f38b/v2/w50/theory_w50a.py` |

### 9.3 三值边界
- `[已证实]`（本声明模型内）：收益公式因子分解；区间 stabbing 恒等；`Δ_clean ≤ H`（2016/2016）；`q=f(v)⇒Δ_resid=0`（全 d）；真实画布 `H=0⇒Δ_clean=0`；边界 (a)(b)(c)(d) 数值。
- `[推断]`：`Δ_clean≈κ(d)·H` 的预测精化（κ 未独立复算）；v 聚集"跨度>d ⇒ 联合冲突压低有效 U"的非逐位情形（仅 `v_i>d` 部分严格）；deg-3 模型类对 `E[q|v]` 的近似。
- `[当前不可判定]`：真实世界自然崩溃的 q-v 结构与聚集度（v2 hazard 是合成代理，无自然标签）；`τ`/`κ` 的最终标定值（需 group lead 按 W50 判决带统一 + W50-b 全网格）。

### 9.4 未闭合 / 不宣称闭合
- 本文为 `model-conditional` 理论交付；**不**替代 W50-b 计算；**不**越级宣称闭合；最终验收归 group lead / 上级 / 人类。
- 与 W50-b 的交叉核对：W50-b 应能复现「真实画布 `H≈0`、`Δ_clean≈0`」与「真实 Pearson/R² 数值」；若其 Q̂ 估计器使 q 排序突破 `H`，即为越界信号（须回查）。
- **回退点**：删除 `v2/w50/theory_w50a.py` 与 `f38b_w50_a_*` 即回 W49 状态（未触碰冻结物与 `v2` 既有）。

---

## 附：task_id 台账（逐字，来自 `task` 工具返回）

| 节点 | subagent_type | task_id | 证据落点 | 状态 |
|---|---|---|---|---|
| W50-a 理论（本叶） | general | `由 group lead 从 task 工具返回捕获并逐字回填`（叶不可见自身 task_id，如实标注，不猜测/不自造） | `f38b_w50_a_20261127T085437Z/` | 已交付，待 group lead 整合与独立复算 |
