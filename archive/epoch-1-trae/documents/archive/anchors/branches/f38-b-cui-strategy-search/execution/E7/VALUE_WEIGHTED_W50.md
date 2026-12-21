# W50 · 价值加权目标与策略求解（VALUE_WEIGHTED_W50）

> **角色**：中层 / group lead（W50）。整合两叶（W50-a 理论 / W50-b 计算）+ **组级独立复算**（非叶聚合）。产物 = 本 md。
> **召回（本节点 = 中层 / group lead，逐节点）**：`G0-zero-mask-meta-discipline-ritual`（已读 `references/middle-layer.md`：冻结组级契约 → 派叶 → 整合/独立复算）· `M4-ringofamphoreus`（单支线可写面；无跨支线修复/共享面；不建权威代表）· `cross-branch-coordination`/TSL（共享面只读；未起实例/端口，未碰核/桥/Cherry）。
> **写面**：新增 `execution/E7/{VALUE_WEIGHTED_W50.md, W50A_THEORY.md, W50B_COMPUTE.md}`、`modules/模块14_崔判官系统/bench/f38b/v2/w50/{__init__,value_loss,run_w50b,theory_w50a}.py`、`test_reports/f38/f38b_w50_{a_*,b_*,b_fix_*,group}/`。**未改** `v2/**` 既有、`w48/**`、`w49/**`、`public/**`、`.eureka/**`、冻结物（`E2/J_FROZEN.md`、`PREREG_*`、`execution/GROUP_CONTRACT.md`）。
> **claim 上限**：`model-conditional`（受 v2 声明崩溃模型 `crash_model.py` 约束）；**不推真实世界、不宣称产品可用 / causal / 闭合**。
> **三值**：`[已证实]`=脚本直算且**经 group lead 独立复算**；`[推断]`=机理归因未独立核；`[当前不可判定]`=缺数据/越界。
> **G2**：N/A —— 任务级分析交付，不改全局现状；`current-note.md` 归主线程 closeout。

---

## §1 一句话判决

**在价值加权目标下（v=逻辑字节 / 分级），q 的干净增量 ≈ 0（天花板 `full_oracle − value_oracle` = +1.34pp；残差口径 `Δ_resid` = 0.00pp），且部署用的 `q_weighted` 启发式反而**劣于**已知价值的 DP 基线（bytes −2.0pp / graded −7.7pp）——因为本器械里 `hazard ∝ bytes_norm` 是构造事实，`v` 已把 q 的信息几乎全部吸收（每会话 Pearson(h,v)=0.57–1.00），q 相对 v 的**残差信息为零**。表观收益（`q_weighted−uniform` +8pp、`q_weighted−spacing` +5.7pp）经拆解全部来自「价值感知/放置结构」，不可归因于 q。**唯一 q "有值" 处是距离度量（v=const）的自由放置上限 +8.8–10.4pp，但那是 W49b 已证的自由度结构伪影，启发式只能兑现 +3.36pp（不显著）。** `[已证实]`（本器械/画布内）

> **一句话回答"q 在价值加权下值多少"**：**≈0（≤1.34pp 天花板，实测 −2 ~ −7.7pp），即"值不值得为 q 做额外机关"的答案是不值得——价值函数已经蕴含了 q 的全部可兑现信息。**

---

## §2 形式化与定理

### 2.1 冻结形式化（主线程给定，不再讨论；逐字对齐 `GROUP_FREEZE.md`）

```
打点集合 C；崩溃于 t；s(t)=max{c∈C : c<t}（无则会话起点）
V_lost(t) = Σ_{u∈(s(t), t]} v(u)                       # v = 单步工作价值
q_t = P(崩溃于 t | 可观测特征)                            # 已有 q̂（H1：slope .897 / Pearson .674 / ECE .037）
期望价值损失 E[V_lost] = Σ_t q_t · V_lost(t)
目标：min |C|  s.t.  P(V_lost ≤ d) ≥ 1−α
```
- 值函数三档（per-session 归一，mean=1）：`const`(=距离，阴性对照) / `bytes`(`bytes_logical`/均值) / `graded`(每会话字节三分位 1/2/3)。
- 损失：打点落 i **不保护 i**；无前置打点回退会话起点（`CALIBER_SESSION_START`）。
- 数值口径两套都报：**sU**=等步权 `P(V_lost≤d)=Σ1[·]/N`（uniform 崩溃）；**sQ**=q 权 `Σq_t1[·]/Σq_t`；**event**=hazard 采样事件级（运行期观测量，见 §3.3 修复）。

### 2.2 定理（W50-a 推导，group lead 独立复算校正）

**Proposition 1（收益分解）. 插入打点于 c（前驱 a、后继 b）的期望价值损失边际减少：**
`ΔE[V_lost] = D_v(a,c)·Q(c,b) / Σq`，其中 `D_v(a,c)=Σ_{u∈(a,c]}v_u`（**降幅，只由 v 定**）、`Q(c,b)=Σ_{t∈(c,b]}q_t`（**权重，只由 q 定**）。`[已证实]`
⇒ **v 决定损失幅度、q 只决定"哪里算数"；q 必须与 v 共同定位**，无法单独定位价值。

**Proposition 2（headroom 证书界）. 令 `C_V`=value-oracle 解（已知 v、假设 uniform 崩溃），`H = Σ_{i: v_i≤d 且 i∉cov(C_V)} q_i / Σ q_i`，则 `0 ≤ Δ_clean ≤ H`（`Δ_clean = q 口径下 full-oracle − value-oracle`）。`H=0 ⇒ Δ_clean=0` 精确。** `[已证实]`（合成 2016 构型 max(Δ_clean−H)=0.0000）

**Proposition 3（三口径分解——关键裁决）. "q 的值" 必须按基线拆开，不可用单一 `Cov(q,v)` 概括：**

| 口径 | 基线 | q 的"增益"本质 | 结论 |
|---|---|---|---|
| **S**（价值盲 spacing） | v≡1,q≡1 | 主要是 **v** 的作用（q 只是 v 的代理） | brief 原话「Cov 决定 / v⊥q→0」= **此口径的 confound**；`q=f(v)` 时全是 v |
| **V**（frozen value-oracle，uniform-q） | 知 v、假设 uniform | `Δ_clean`，受 **H** 支配、不由 Cov 支配；`q=f(v)` 时**未必 0**（d 够大让高 v 步可覆盖时 >0） | 操作量 + 证书界，**不是**"q 唯一信息" |
| **R**（v-informed，`q̂=E[q\|v]`） | 知 v、从 v 推 q | **唯一干净量** `Δ_resid` = q 相对 v 的**残差信息** | **`q=f(v) ⇒ Δ_resid=0`（与 Cov 高低无关）** |

**退化反例（`Cov>0` 却无唯一增量）** `[已证实]`：`v=[1,1,2,1,1]`、`q=2v−1`（Pearson=Cov 标准化=1.000）、d=2、C=1：`Δ_clean=+14.29pp`（value-oracle 因假设 uniform 漏保护高 v 步）、但 **`Δ_resid=0.000pp`**（线性 v-模型精确复现 q）。⇒ brief §"即使 Cov>0 也拿不到增益" 的正确落点是**口径 R**；`unconditional Δ_clean(q=f(v))=0` 被证伪（合成最大 +50.9pp），据实登记。

> **对 brief 的裁决**：brief 原话「增量由 Cov(q,v) 决定」是**口径 S** 的表述（q 作 v 代理）；**`q=f(v)⇒无增益` 只在口径 R 严格成立**。W50 的真实增量锚在 **`Δ_resid`**，`Δ_clean` 作 operational 量并配 `≤H` 证书界。这与本器械的**构造事实**一致：`hazard ∝ w_bytes·bytes_norm·pos_ramp + w_tail·tail + w_run·run`，`w_bytes` med .90 / high 1.60 ⇒ q 是 v(bytes) 的低阶函数 ⇒ 残差信息≈0。

---

## §3 计算表

### 3.1 器械自检 + 预算（先于新结论，`[已证实]`）

| 项 | 值 | 判定 |
|---|---|---|
| REPRO：`q_weighted`(v=const, S3·rc·high·k1·d1) event | **0.5302** | = W48 `qa_global`，Δ=0.0（tol ±0.02）⇒ 价值引擎已绑定距离引擎 |
| 预算逐格（72 格 dataset×tier×v×k） | S3 k1–4 = 8/12/14/16；S2k3 = 7/10/11/11 | **全部 match，0 budget_mismatch** |
| DP=暴力（合成小例） | 差 0.0 | `[已证实]` |
| **组级独立复算** | REPRO 0.5302；budget 8/12/14/16；pooled `Pearson(q̂,bytes)=0.0289` | 与叶一致（详见 §7） |

### 3.2 关键格 `P(V_lost≤d)`（S3·risk_conditioned·high·k1·d1；event，n=298；**已修复事件口径**；group lead 独立复算 + 叶修复复算逐位一致）

| v-arm | uniform | spacing | value_oracle | **q_weighted** | full_oracle |
|---|---:|---:|---:|---:|---:|
| **const**（=距离） | .3960 | .4966 | .4966 | **.5302** | .6007 |
| **bytes** | .1812 | .2047 | .2819 | **.2617** | .2953 |
| **graded** | .2081 | .2953 | .3725 | **.2953** | .3859 |

**成对增量（pp；★ = q 的真实增量，干净基线）：**

| v-arm | q_w−uniform | q_w−spacing | **★q_w−value_oracle** | full−value（q 天花板） |
|---|---:|---:|---:|---:|
| const | +13.42（结构混淆） | +3.36 | **+3.36（不显著，W48 复核）** | +10.41（自由放置伪影） |
| bytes | +8.05 | +5.70 | **−2.02（更差！）** | **+1.34** |
| graded | +8.72 | 0.00 | **−7.72（更差！）** | **+1.34** |

- **表观的 +8pp 是 v/结构的功劳**：`q_w−uniform` 在 bytes/graded 虽 +8pp，但 `value_oracle − uniform` 已 +10.1pp（bytes）/ +16.4pp（graded）——**价值感知本身才是主因**；`q_weighted` 相对 value_oracle **反而负**（q̂ 与 v 仅弱相关，见 §5）。
- **q 的真实天花板 = +1.34pp**（full_oracle 用**真 q** 也只比 value_oracle 高 1.34pp）。`[已证实]`
- `sQ` 口径（group lead 独立复算）：`Δ_clean(sQ)` = const **+8.78pp** / bytes **+0.19pp** / graded **+0.19pp**；`Δ_resid(sQ)`（v-informed=deg≤3 `E[q|v]`）= const +8.78 / bytes **0.00** / graded **0.00**。⇒ **价值加权下 q 的残差信息精确为 0。** `[已证实]`

### 3.3 事件口径修复记录（诚实登记）

- W50-b 首版 `event` 口径对 v 相关策略错用 `const` 值引擎，导致 `spacing` event 三档均报 .4966；**group lead 独立复算捕获**（正确 .4966/.2047/.2953），W50-b 已修复（新证据 `f38b_w50_b_fix_*`），修复后与独立复算逐位一致。
- 旧目录 `f38b_w50_b_20261127T090148Z/` 的 event 数字标 **`[当前不可判定]`**；`sU`/`sQ`（step 口径）不受影响（已验证正确）。
- Pareto（§4）最初 bytes/graded·d1 前沿含 spacing 虚高，修复后改为 value/full 上沿。

---

## §4 Pareto 前沿（S3；3 目标 cost_cp↓ / cost_stored_bytes↓ / guarantee↑；event Wilson LB；d∈{1,6}）

**修复后摘要（`[已证实]`，数值见 `f38b_w50_b_fix_*/w50b_results.json:pareto_S3`）：**
- **const·rc·high·d1**：前沿 = `spacing/value-k1`(cp8,B23853,LB≈.4492) → `full-k1`(cp8,LB≈.5533) → `full-k2/k3/k4`(cp12/14/16, LB↑)。`uni-k1` 被支配。⇒ 同 cp 下 full 用略高 bytes 换更高保证（但 full 需真 q）。
- **bytes/graded·rc·high·d1**：前沿主要由 `value_oracle-k1..k4` 与 `full-k1..k4` 构成；**`q_weighted` 不在前沿**（其 value 相对 value_oracle 负）；`spacing` 仅在低 cp 端点。
- **d6**：各臂多已饱和（≈1.0），前沿以 `uni/value/full-k1` 并沿。
- **读法**：Pareto 的"保证轴"用 event Wilson LB；`bytes` 成本 = 落点 `bytes_logical` 之和（uniform 取 60 放置均值）。**q_weighted 在 value 加权下不占 Pareto 前沿**，与 §3 判决一致。

---

## §5 剪枝规则与搜索空间缩减估计

### 5.1 可判定剪枝规则（W50-a 给出，group lead 校正 H 口径）

给定 `(q, v, d, C0)`，**事前**判定"是否引入 q"：

```
1) 解 value-oracle C_V（一次 O(C0·N²) 精确 DP）。
2) 残差路由（主）：拟 q̂ = E[q|v]（如 deg≤3 多项式），解 v-informed 规划器；
   Δ_resid = full_oracle − v_informed（用 q 权估值）。
   ⇒ 若 Δ_resid < τ ⇒ PRUNE(q)（q 无 v 之外的可用信息）。
3) 证书路由（廉价预筛）：算 H = Σ_{i: v_i≤d, i∉cov(C_V)} q_i/Σq_i；
   因 Δ_clean ≤ H，若 H < τ ⇒ PRUNE(q)（sound，无需拟合 q|v）。
4) 否则 KEEP：q 有两口径之外的剩余头寸。
   阈值 τ 取 2pp（对齐 5pp 判据量级与本画布噪声）。
```

- **两路由的关系（诚实校正）**：W50-a 曾把 `H=0 ⇒ 剪` 当作真实数据的主触发；**group lead 独立复算显示本数据 `H` 并不为 0**（const 48.6pp / bytes 22.9pp / graded 20.6pp，`Δ≤H` 成立但 H 偏松）。⇒ **本数据上真正触发剪枝的是残差路由（`Δ_resid=0.00pp < τ`）**；H 是 sound 但松的**廉价预筛**（在 d≥6 饱和格 H→0，路由 2 免费生效）。
- **阈值随 d 与 v-聚集跨度**：`d↑ ⇒ H↓`（实测 mean H：d1 33.8 / d3 9.3 / d6 0）；`v` 聚集跨度 > d（高 v 步 `v_i>d` 不可覆盖）⇒ 有效 U 缩小；`C0/N` 大（W49b 自由度饱和）⇒ U→∅。真实 d=1：~39.5–56.3% q 质量滞留不可覆盖区。

### 5.2 搜索空间缩减估计

- **本器械结论：Δ_resid≈0 ⇒ 整体剪掉 q 子问题。** 策略族从 5（uniform/spacing/value_oracle/q_weighted/full_oracle）降到 3（uniform/spacing/value_oracle）⇒ **策略臂 −40%**；
- 叠加**消除 q̂ 估计器模型选择**（W48 的 deshrink∈{logit_affine,p_affine,bins8,bins16…} × 特征子集 × 排序/保底变体）——这是"解空间大"里组合量最大的一块，**整体消除（100% 的 q 设计子搜索）**；
- 逐格 **证书路由**（H<τ，如 d≥6 格 H=0）给出 **零成本跳过 q 评估（该格 100%）**。
- **综合**：q 侧搜索（估计器选择 + 2 个 q 策略族 + 其 k/d 调参）被剪除；剩余搜索 = {k,d} 调参 × 3 个价值感知 DP 臂。**保守计：策略臂 −40%，q 设计子问题 −100%。**

---

## §6 边界与未闭合（不宣称闭合）

| 项 | 三值 | 说明 / 解锁条件 |
|---|---|---|
| q 在价值加权下干净增量≈0（本器械/画布） | `[已证实]` | 独立复算 + 叶修复逐位一致；`Δ_resid=0.00pp`、天花板 +1.34pp |
| 「q 的真实增量」锚在 `Δ_resid`（口径 R），非 raw Cov | `[已证实]`（合成+真实一致） | 退化反例：q=f(v)、Cov=1 但 Δ_resid=0 |
| `unconditional Δ_clean(q=f(v))=0` | **已证伪**（合成 max +50.9pp） | 正确落点是口径 R；口径 V 有"欠保护伪增量" |
| W50-a 的 `H=0`（真实数据） | **未被复现（group lead 独立复算 H>0）** | 但 `Δ≤H` 仍成立、结论（Δ_resid≈0）不变；H 仅作廉价预筛 |
| 事件口径首版数字 | `[当前不可判定]`→已修复 | 修复后与独立复算一致；旧目录保留不覆盖 |
| 真实世界自然崩溃的 q-v 结构与聚集度 | **当前不可判定** | v2 hazard 是合成代理（`hazard∝bytes` 由构造）；需自然失败标签/生产 trace |
| `Cov(h,v)>0` 但部署 `q̂` 与 v 仅弱正（pooled .03–.29） | `[已证实]`数值 / `[推断]`机理 | 估计器未把强相关转为增益，是 q 增量小的直接线索 |
| 画布统计分辨率（S3 19 点 / S2k3 11 点） | **当前不可判定** | 需更大画布 + 多重比较校正 |
| `value-oracle-perwindow` 敏感度变体 | **本轮未跑（如实登记）** | 追加限制到每窗位置的 DP 变体 |

- **回退点**：删除 `v2/w50/**` 与 `f38b_w50_{a,b}*` 即回 W49 状态；冻结物与 `v2` 既有文件未受影响。
- **资源/时限**：纯离线；单脚本代码级 deadline 120s（watchdog+finally），W50-b 实测 3.5–4.0s；无实例/端口/核桥/Cherry；种子写入各 JSON（crash 0..59、selfcheck 0..39、bootstrap 500、合成 20261127）。
- **G2**：N/A（任务级分析，`current-note.md` 归主线程）。

---

## §7 复算命令与证据

### 7.1 复算（工作目录 `D:\eureka_agent`；`$env:PYTHONIOENCODING="utf-8"`；纯离线，无实例/端口/核桥）

```powershell
cd D:\eureka_agent; $env:PYTHONIOENCODING="utf-8"

# 叶 a 理论/剪枝定理（~1s）
python "modules\模块14_崔判官系统\bench\f38b\v2\w50\theory_w50a.py"
# 叶 b 全网格计算（~4s；--out 指定 run-scoped 新目录）
python "modules\模块14_崔判官系统\bench\f38b\v2\w50\run_w50b.py" --out "<new dir>"
# group lead 独立复算（REPRO / budget / Cov / Δ_clean / Δ_resid / DP=暴力，~0.1s）
python "test_reports\f38\f38b_w50_group\verify_w50.py"
```

### 7.2 证据（run-scoped 唯一目录）

| 内容 | 路径 |
|---|---|
| 组级契约（冻结基线） | `test_reports/f38/f38b_w50_group/GROUP_FREEZE.md` |
| 组级独立复算 | `test_reports/f38/f38b_w50_group/{verify_w50.py, verify_w50.json}` |
| 叶 a 理论证据 | `test_reports/f38/f38b_w50_a_20261127T085437Z/` |
| 叶 b 计算证据（首版，事件口径含 bug → `[当前不可判定]`） | `test_reports/f38/f38b_w50_b_20261127T090148Z/` |
| 叶 b 修复后（权威事件口径） | `test_reports/f38/f38b_w50_b_fix_20261127T091158Z/` |
| 叶 a 文档 | `execution/E7/W50A_THEORY.md` |
| 叶 b 文档 | `execution/E7/W50B_COMPUTE.md` |

### 7.3 组级台账（task_id 逐字，来自 `task` 工具返回）

| 节点 | subagent_type | task_id | 证据落点 | 状态 |
|---|---|---|---|---|
| W50-a 理论 | general | `ses_de3d72f6bffedLZrrBDOsRd4k9` | `f38b_w50_a_20261127T085437Z/` | 已交付 + 复算（H 口径已校正） |
| W50-b 计算 | general | `ses_de3d6edb1ffeZU7yar2uWN0xhF`（续接同 ID 修 event 口径） | `f38b_w50_b_fix_20261127T091158Z/` | 已交付 + 复算一致 |
| 组级独立复算 | 中层内联 | N/A | `f38b_w50_group/verify_w50.py` | 已完成 |

> **拓扑留痕**：原计划两叶并行（a 理论 / b 计算）。叶 b 返回后 group lead 独立复算发现事件口径值引擎错配（spacing event 三档同值），按"同一类失败换手 + 优先 resume"纪律**续接同一 `task_id` 修复**（未新建、未压平），修复后逐位一致。叶 a 的 `H=0` 主张经复算校正为"H 偏松、以 Δ_resid 为主触发"，属逐点复核纠偏，不改变结论方向。

> **本文件只交付 W50 组级结论；不闭合 G3/G4/G5，不替代 `current-note.md`，不改任何冻结判据。claim = model-conditional。**
