# E9 · DATA_FREEZE — 研究报告组级冻结基线（group lead）

> 性质：W57（E9）组级基线。**所有叶必须只读引用本文件的数字与口径，不得自行改数**。数字来源分两类，逐条标注：
> - `[JSON]` = 由 `test_reports/f38/` 下原始结果 JSON 抽取/复算（叶1 负责抽取，叶2 引用时标 JSON + 路径）。
> - `[W报表]` = 取自既有 wave 研究报告（E7/E8 md），**未从原始 JSON 复算**——报告中必须标「取自 W 报表，未从原始 JSON 复算」。
>
> claim 上限：**model-conditional**（v3 耦合 latent-risk 崩溃模型 `rho=0.5`；三档 hazard low/medium/high）。**不推真实世界 / 不宣称产品可用 / 不宣称 causal / 不宣称「九成已达成」/ 不宣称闭合。**
> 召回（每节点）：`G0-zero-mask-meta-discipline-ritual`（G0）· `M4-ringofamphoreus`（本支线可写 `execution/E9/**`；涉他支线/共享面返回闸门包）· `cross-branch-coordination`（TSL：共享面只读、不重启、不起实例）。

## 0. 写面与纪律

- 只写 `execution/E9/**`。不改产品代码、不改 `public/**`、不改 w54/w55/v2/v3 冻结物、不重启核桥、不起实例。
- 中文排版，**禁用 emoji**。表格与图必须有标题与单位。每个数字标来源（波次 + 证据路径）。
- 禁用措辞：不得出现「产品可用」「九成已达成」「causal」「已闭合」。

## 1. 冻结数字表

### 1.1 最小密度表（X₁ = spacing_blind；tier=medium；Wilson 下界 `≥1−α`）

来源：`[JSON]` `test_reports/f38/f38b_w55_mind_fix_20261127T154714Z/result.json` → `tiers.medium.grids[d].cells[strategy][alpha]`（键为字符串 d / alpha）。交叉核对：`execution/E8/SPARSITY_LIMIT_W55.md §2` `[W报表]`。

**α=0.05 最小密度**（uniform_even / jitter_uniform / x_hazard / spacing_blind / ref `1/(d+1)`）：

| d | uniform_even | jitter_uniform | x_hazard | spacing_blind(X₁) | ref 1/(d+1) |
|---|---|---|---|---|---|
|1|0.5000|0.7806|0.7656|0.4766|0.5000|
|2|0.3359|0.6367|0.4896|0.3125|0.3333|
|3|0.2500|0.5281|0.3307|0.2344|0.2500|
|5|0.1719|0.3957|0.2552|0.1562|0.1667|
|10|0.0938|0.2362|0.1094|0.0859|0.0909|

**α=0.10 最小密度**：

| d | uniform_even | jitter_uniform | x_hazard | spacing_blind(X₁) | ref 1/(d+1) |
|---|---|---|---|---|---|
|1|0.5000|0.6890|0.6224|0.4531|0.5000|
|2|0.3359|0.5396|0.3906|0.2969|0.3333|
|3|0.2500|0.4386|0.2786|0.2266|0.2500|
|5|0.1719|0.3162|0.1927|0.1484|0.1667|
|10|0.0859|0.1852|0.0833|0.0781|0.0909|

**α=0.01**（`[W报表]` `SPARSITY_LIMIT_W55.md §2`）：uniform_even 全部贴线（0.5000/0.3359/0.2500/0.1719/0.0938）；spacing_blind 0.4922/0.3281/0.2422/0.1641/0.0859；jitter 0.9044/0.7934/0.6831/0.5325/0.3426；x_hazard 0.8646/0.7240/0.5599/0.2786/0.1302。

### 1.2 X₁ 相对稠密（密度 = spacing_blind density；稠密 = 1.0）

来源：`execution/E8/STRATEGY_CARD_X1.md` F5 表 `[W报表]`（= SPARSITY_LIMIT_W55 §2）；逐格与 `[JSON]` w55 mind 一致。

| d | α=0.01 密度(占比) | α=0.05 密度(占比) | α=0.10 密度(占比) |
|---|---|---|---|
|1|0.4922 (49.22%)|0.4766 (47.66%)|0.4531 (45.31%)|
|2|0.3281 (32.81%)|0.3125 (31.25%)|0.2969 (29.69%)|
|3|0.2422 (24.22%)|0.2344 (23.44%)|0.2266 (22.66%)|
|5|0.1641 (16.41%)|0.1562 (15.62%)|0.1484 (14.84%)|
|10|0.0859 (8.59%)|0.0859 (8.59%)|0.0781 (7.81%)|

- 密度区间 **7.81%–49.22%**；与 oracle 差 ≤ `2/128 = 0.0156`；保护 Wilson 下界 ≥ `1−α`。`[W报表]`

### 1.3 q 的价值 vs 风险异质性（fig3）

来源：`[JSON]` `test_reports/f38/f38b_w55_qvalue_20261127T152750Z/result.json` → `experiment_B.spike[0].points["1"]`（f=0.15, seed=7：每点 `{cv, oracle_lift, x_hazard_lift}`）；`experiment_B.thresholds.spike_crossing["f=0.15"]["1"]` = `{crossed:true, x:2.2754, x_lo:1.7682, x_hi:2.3952}`；`experiment_B.rho_sweep[*].per_d["1"]`（`hazard_cv` 0.18–0.31，`oracle_lift` ≤ +1.97pp）。

- 判据：`oracle − spacing_blind`（即 q 上界提升）≥5pp 且 CI 不含 0。
- 阈值 `CV* ≈ 2.28`（spike f=0.15）；本器械 v3 实测 CV **0.18–0.31**（`rho_sweep`；`tiers.*.hazard_range.cv` 0.12–0.26）。
- 5pp 阈值线；本器械区间内 `oracle` 最高仅 +1.9pp、`x_hazard` 为负。`[JSON]`

### 1.4 扩画布效应收敛（fig4）

来源：`execution/E7/SCALE_W53.md §2/§6` `[W报表]`（`test_reports/f38/f38b_w53_leaf1_indep_20261127T103526Z/` 等）。

| n | arm | Δclean(pp) | null_p95(pp) | 检测 |
|---:|---|---:|---:|---|
|19(真实锚)|bytes|+5.319|—|W51 原值（非放大曲线点）|
|19(真实锚)|graded|+7.092|—|W51 原值|
|19(合成)|bytes|+4.17|5.14|0/3|
|19(合成)|graded|+5.60|6.38|0/3|
|100|bytes|+2.14|1.64|3/3|
|100|graded|+2.53|2.10|2/3|
|400|bytes|+1.75|0.94|3/3|
|400|graded|+1.83|0.68|3/3|
|1600|bytes|+1.51|0.17|2/2|
|1600|graded|+1.64|0.10|2/2|

- 结论：n=19 的 +5~7pp 是**抽样膨胀**（落在同尺寸 null 带内）；n≥400 稳定在 ~+1.5pp；判 1.5pp 需 ≥63 真实会话（n≈400）。`[W报表]`
- fig4 只画放大曲线点（n=100/400/1600），n=19 的 W51 原值以注释标出。

### 1.5 闭环收敛（fig5）

来源：`[JSON]` `test_reports/f38/f38b_w54_closedloop_20261127T150126Z/results.json` → `cells[tier=medium,d]`：`ratio(round) = rounds[].prot_heldout.point / oracle.prot_heldout.point`，取 round 1–5。d=1 前三轮示例：96.20% / 100.46% / 97.26%。d=3、d=5 由叶1从 JSON 计算。`[W报表]` 结论：1–2 轮即达 oracle 的 90–99%，MAE 0.2023→~0.0059。

### 1.6 X_hazard vs uniform（fig1 对照，§5 W54 结论）

来源：`execution/E8/X_FRONTIER_W54.md §2` `[W报表]`：同密度 `X_hazard` 优于 `uniform-k` **+8.5~+10.9pp**（d=1..5，CI 不含 0）；d=10 无显著差（+0.48pp）。前沿凹形；q-blind `spacing_blind`（≈oracle）用更低密度达同保护。

### 1.7 探索波次关键数字（§5 正文用）

来源：`execution/E8/SPARSITY_LIMIT_W55.md`、`X_FRONTIER_W54.md`、`execution/E7/SCALE_W53.md` `[W报表]`：

- W45：度量缺陷（存在性 vs 丢失量；15 空窗断档；10.6% s2k3 混入）。
- W46：q 补 0.70 档；原 bias −0.232 为插值伪影（实测 0.5315，bias −0.1685）；补档不抬斜率。
- W47：矩反演 slope 0.8345 / bias +0.0175 / ECE 0.0457；+isotonic slope 0.909 / ECE 0.0133；代价 Pearson 0.70→0.585。
- W48：等密度对照表面 +13.4pp → q 仅 +2.0pp（不显著）；结构 +11.4pp；d=6 反差 −10.4pp；PASS 8/384。
- W49/W49b：上限线审计 surface +24.1pp → 自由度不对等 → 等自由度 +11.89pp、≥15pp=0。
- W50：价值加权 q 独立增量 ≈0（+1.34pp）；机制 hazard∝bytes ⇒ q 是 v 的低阶函数。
- W51：解耦 ρ；机会 ρ0 +5.32/+7.09 → ρ1 +1.34；证书界 `0≤Δclean≤H`、0 误杀、剪 90.21% 搜索空间。
- W52：真实 trace 16 字段 / 0 风险字段；struct AUC 0.443；null 带 p95 +7.45 ⇒ 观测量落在噪声内。
- W53：n=19 +4.17/+5.60 → n=400 +1.75/+1.83 → n=1600 +1.51/+1.64 ⇒ +5~7pp 是抽样膨胀；判 1.5pp 需 ≥63 真实会话。
- W54：前沿 `X_hazard` 同密度优于 uniform +8.5~+10.9pp；闭环 q0=0.5 → oracle 90/95/99% 用 1/1/2 轮，MAE .2023→.0059。
- W55：临界线 `1/(d+1)`；α=.05 最小密度≈线；α=.10 结构表压到 0.86–0.98×线；`<1/(d+1)` 区 q 0/75 格达 +5pp；oracle 仅 +1.3~1.4pp；阈值 CV≥2.3（实测 0.18–0.31）。
- W56：策略卡 X₁ + 接线计划。

## 2. 图→数据抽取映射（叶1 必读）

| 图 | 首选来源（JSON） | 抽取键 | 兜底（报表） |
|---|---|---|---|
| fig1_frontier | `f38b_w54_frontier_20261127T150530Z/result.json` | `tiers.medium`: `uniform[]`(density,prot[d])、`x_hazard_scan[]`(density,prot[d])、`spacing_blind[d][i]`(density,prot)、`oracle_placement[d][i]`(density,prot)、`dense`(1.0,1.0)；子图 d=1、d=3；竖虚线 1/(d+1) | X_FRONTIER_W54 §2/§3 |
| fig2_mindensity | `f38b_w55_mind_fix_20261127T154714Z/result.json` | `tiers.medium.grids[d].cells[strategy][alpha].density`，strategy∈{uniform_even,jitter_uniform,x_hazard,spacing_blind}；α=0.05,0.10；d∈{1,2,3,5,10}；ref=1/(d+1) | §1.1 表 |
| fig3_qvalue_vs_cv | `f38b_w55_qvalue_20261127T152750Z/result.json` | `experiment_B.spike[0].points["1"]`(cv,oracle_lift)；`thresholds.spike_crossing["f=0.15"]["1"]`(x≈2.2754)；`rho_sweep[*].per_d["1"].hazard_cv` 区间 0.18–0.31 | §1.3 |
| fig4_canvas_scale | `f38b_w53_*`（见 SCALE_W53 证据索引）| n=100/400/1600 × {bytes,graded} 的 Δclean 与 null_p95 | §1.4 表 |
| fig5_closedloop | `f38b_w54_closedloop_20261127T150126Z/results.json` | `cells[tier=medium,d∈{1,3,5}]`：ratio(r)=rounds[r].prot_heldout.point/oracle.prot_heldout.point，r=1..5 | §1.5 |
| fig6_x1_vs_dense | `f38b_w55_mind_fix_20261127T154714Z/result.json` | `tiers.medium.grids[d].cells.spacing_blind[alpha].density`（/1.0×100%） | §1.2 表 |

- 优先 `[JSON]`。抽不到或口径不一致时用 §1 兜底数字，并**在图注与报告中标「取自 W 报表，未从原始 JSON 复算」**。
- 中文字体：`Microsoft YaHei` 优先，缺字回退 `SimHei`，再缺回退并**在图生成日志记录**。≥160 dpi。

## 3. 报告结构（叶2 必读，不得增删主节 §0–§12）

见 W57 派发提示词逐字提纲；主节：§0 60秒版 / §1 背景动机 / §2 要求与期望 / §3 关键概念 / §4 实验器械 / §5 探索过程（W45–W56）/ §6 推导过程 / §7 最终结果 / §8 候选与推荐 / §9 决策逻辑链 / §10 两个待裁问题 / §11 未闭合与风险 / §12 附录。

## 4. 自检清单（group lead 最终执行）

1. 6 张 PNG 存在且可被 HTML 引用（base64 内嵌或相对路径）。
2. 目录锚点可跳转（`<a href="#...">`）。
3. 报告数字与 §1 冻结表一致。
4. 不出现「产品可用」「九成已达成」「causal」「已闭合」。
