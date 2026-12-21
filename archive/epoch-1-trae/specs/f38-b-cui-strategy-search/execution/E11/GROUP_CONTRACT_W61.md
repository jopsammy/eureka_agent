# GROUP_CONTRACT_W61 — W61 收敛报告组 · 组级冻结契约

> **角色**：W61 报告组中层（group lead）。**交付物**：8 张图 + 单文件 HTML 报告。**读者**：产品负责人。
> **claim 上限**：`model-conditional`。**不宣称**产品可用 / 九成已达成 / causal / 已闭合；最终验收归人类。
>
> **强制召回块（逐字，向下派叶随附）**
> 1. `G0-zero-mask-meta-discipline-ritual`（`Zero`/`lelouch`/`suzaku`）：开工前必须先显式调用该 skill；向下派叶时携带本块。
> 2. `M4-ringofamphoreus`：本支线可写（`execution/E11/**`）；涉他支线返回闸门包。
> 3. `cross-branch-coordination`（TSL）：共享面只读，不重启、不起实例。
>
> **写面（文件级隔离）**：仅 `D:\eureka_agent\.trae\specs\f38-b-cui-strategy-search\execution\E11\**`。不改任何既有报告 / 冻结物 / 产品码 / `public/**`。

---

## 0 · 输入（全部只读）

`execution/E10/` 下：`NEXT_ROUND_SPEC_W58.md`、`PREREG_W58.md`、`VALUE_MAGNITUDE_DIGEST_W58.md`、`H_CURVE_W58B1.md`、`H_TIGHT_W59.md`、`FLIP_MAP_W58B2.md`、`EXCHANGE_RATE_W58B3.md`、`CONTINUOUS_DENSITY_W59.md`、`VALUE_TIER_FAMILY_W58B4.md`、`ARTIFACTS_INDEX_W58.md`、`DECISION_SHEET_W58.md`。
上一份报告（只读参照）：`execution/E9/CUI_RESEARCH_REPORT.html`。

## 1 · 口径冻结（组级共享，叶不擅改）

- 严格区分四名：`S-stride`（等间距）/ `S-DP`（均匀权 DP，现 X₁，q-blind 基线）/ `oracle`（真 hazard DP）/ `q̂-DP`（估出来的）。不得混称"自适应"。
- `d` = 核步数；本轮不换算小时/窗。保护 = `Wilson LB(P(L≤d)) ≥ 1−α`，不写点估计。
- 成本三腿（密度 / 估计 / 错放风险）全报；只报密度腿 = 无效。
- **禁用词**：产品可用 / 九成已达成 / causal / 已闭合（免责声明中的"不宣称…"除外）。claim 一律 `model-conditional`。
- 每个数字须标来源（波次 + 路径）；抽不到的标 `[取自报表]`。三值标注：`可证` / `实测` / `当前不可判定`。
- **不得把"机会"写成"兑现"**。机会 = `oracle − S-DP`；兑现 = `q̂-DP − S-DP`。
- **不得引用** E9 §5 W51"之前 +5~7pp 主要来自耦合"那句。

## 2 · 冻结数字速查（锚定，叶可用 E10 原文复核）

- **器械 v4**：三形状（spike / Pareto / 窗口簇聚）；经验 CV 合成 `[0.0055, 7.036]`，覆盖 `[0.1,6]`；两点模型自检最大相对误差 `4.8e-16`；上界 `r=10→1.4230 @f=1/11`、`r=30→2.6473 @f=1/31≈3.23%`（SPEC `f≈1.2%` 为笔误）、`r=50→3.4648 @f=1/51`。
- **J 冻结 sha256**：`759101e4fb8adbad9c62c6a4b2f63559526bb834f9c524ce68e1ba83cf6a614f`。
- **H_tight 证书**：全 84 格 `max(H_tight−Δclean)=1.683pp ≤ 2pp`（旧 `H` 同口径 max `72.12pp`）；`0 ≤ Δclean ≤ H_tight ≤ H` 0 违例；转折 `d_H=10 @ρ0=0.10`；律 `d ≥ 1/ρ−1`（ρ=.10→d=10/连续 d_sat≈9）。
- **H_tight 曲线（n=400，pp；= Δclean + gap，d=1,2,3,5,10,20,50）**：
  - cluster_w10_c0.1_r50：83.05, 83.05, 83.05, 83.05, 0, 0, 0
  - cluster_w20_c0.2_r20：79.17, 79.17, 79.17, 54.43, 0, 0, 0
  - pareto_a3.0_b0.30：9.712, 7.257, 6.526, 4.384, 0, 0, 0
  - spike_f0.10_r3：15.00, 12.50, 11.67, 7.50, 0, 0, 0
  - spike_f1/31_r30：44.79, 33.59, 33.59, 26.13, 0, 0, 0
  - spike_f1/51_r50：49.49, 43.31, 43.31, 37.12, 0, 0, 0
- **翻转地图（d=3，q̂_proxy@σ0.5，确定性口径）**：n=400 双有 14/20=70%、有机会无兑现 5/20=25%、无双无 1/20=5%；n=1600 双有 18/20=90%、有机会无兑现 1/20=5%、无双无 1/20=5%。`d*=10`，n400↔1600 漂移 0。CV 拐点 `0.7–1.2`。CV 忠实张成（≥97.7% 峰值）。
- **兑换率 κ/ρ**：簇聚 D **33.2–33.8%**（n1600）/ 33.1–33.5%（n400）；散点 A/B/C **8–13%**（n1600 ~9–12%）；`α=0.05` 散点塌 **1–5%**、簇聚 ~13%；`κ/ρ` 沿 d **结构恒平**（`ρ∝1/(d+1)`，Spearman −0.43~+0.41 → 判据 2 轴错）。`N_ev`：散点步/窗 `≥10^4`（未收敛）；簇聚 步 `10^2–10^3` / 窗 `10^1`。连续密度不降 N_ev（Δ阶全 0）。
- **价值分档（d=3，`Δprot_value` pp）**：1x 0.00 / 5x 13.57 / 10x 22.50 / 50x 39.45；**纯事件保护口径 `Δprot_event` 全格 0.00**。档位边界 `v*≈1.5x`（漂移 0）；`50x` 小 d（≤5）另有密度省 22.5–30.4%。q 残值 `29→22→10→3pp`。最少 2 档（1x→S-DP；≥1.5x→S-DP_value）；细分 3 档（+50x 小 d 节省区）。

## 3 · 叶 1 契约（八张图）

- **可写**：`execution/E11/assets/**`、`execution/E11/make_figures.py`、`execution/E11/FIGURES_PROVENANCE.md`。
- **规格**：matplotlib（Agg）、中文、Microsoft YaHei（缺则 SimHei/DejaVu 兜底并记录）、160dpi、无 emoji、图有标题与单位。
- 八图文件名与内容见父任务清单（fig1_htight / fig2_kappa / fig3_nev / fig4_cv / fig5_flipmap / fig6_valuetier / fig7_dstar / fig8_decision）。
- **自检**：8 个 PNG 全部存在、字节 >5KB、能被 PIL/mpl 读取、尺寸合理；产出 manifest JSON（文件名/字节/像素/所用数据源）。
- 数据取自 §2 冻结值 + E10 原文；图注标来源波次。抽不到的标 `[取自报表]`。

## 4 · 叶 2 契约（HTML）

- **可写**：`execution/E11/CONVERGENCE_REPORT_W58.html`、`execution/E11/inline_images.py`。
- **规格**：单文件、`<img src="assets/figN_*.png">` 相对引用后由 `inline_images.py` 内嵌 base64；中文；目录可跳；可打印（print CSS）。
- 章节**严格按父任务 §0–§11**；数字取自 §2 + E10 原文并标来源；claim `model-conditional`；无 emoji。
- **自检**：8 个 base64 图内嵌计数=8；目录锚点数=12；禁用词 0（免责声明"不宣称…"除外）；数字与 §2 一致。

## 5 · 编排与整合（中层）

- 两叶并行；文件面互不相交（叶1=assets+make_figures+provenance；叶2=html+inline）。
- 叶2 若在叶1 出图前完成，允许以相对路径写入；最终由中层运行 `inline_images.py` 补齐内嵌（整合动作，不改内容）。
- 收口前逐叶验收：叶1 图像 manifest、叶2 内嵌计数 + 禁用词扫描；独立验收由中层执行（自审不算）。
- 本节为整合 ledger；`task_id` 见 §6（由我逐字登记）。

## 6 · task_id 台账（rules-7-a §四）

| 角色 | subagent_type | actual_agent_id（task 返回逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 中层（本会话） | — | 由拉起方（主线程）从其 task 返回捕获 | 本文件 + 整合/验收 | 收口中（不宣称闭合） |
| 叶 1（八图） | general | `ses_dde00eddfffev4oKWHxO1Q6M0X` | `assets/fig*.png` + `make_figures.py` + `FIGURES_PROVENANCE.md` | 已完成（组级验收通过；fig8 文案经中层修正后重渲） |
| 叶 2（HTML） | general | `ses_dde00b669ffeMrbJ3a8WRncTES` | `CONVERGENCE_REPORT_W58.html` + `inline_images.py` | 已完成（组级验收：补内嵌 8/8、§7 措辞修正） |

## 7 · 未闭合登记（不阻断）

- 图数据中 `n=1600` 的 `H_tight` 逐格值未在报表直接给出（仅 gap 表）；fig1 以 `n=400` 为主并注明 n1600 差 `<1pp`。
- fig7 仅一个实测锚点（ρ=0.10→d*=10）；其余为律曲线 `1/ρ−1`，密度灵敏度只作定性标注（不外推）。
- fig4 的"本器械 CV 区间 0.18–0.31"取自已归档报表（`E9/DATA_FREEZE.md`），非本轮复算。

## 8 · 整合验收记录（中层）

- **并发风险已处置**：叶 1/叶 2 并行，叶 2 内嵌时部分图仍是叶 1 修正前的版本（fig2/3/4/6/8 像素差 3.8–17.4）；中层按文档顺序（fig1,fig7,fig5,fig4,fig2,fig3,fig6,fig8）用当前 `assets/` 字节**整体重新内嵌**，复核 8/8 图与资产 `mean_abs_diff=0`。
- **图 8 文案修正**：原 R-a 括注「机会存在但不可兑现」与 `H_tight<2pp` 分支矛盾（该分支无机会），改为「q 可证无用 / 窗口已饱和」并重渲；HTML 同步更新该内嵌图。
- **§7 措辞修正**：HTML 将 fig6 的「红柱」改为「红色三角标记」（图中事件口径以 0 线标记呈现）。
- **自检**：内嵌 8/8、相对引用 0、目录锚点 12/12、禁用词仅首屏免责声明否定句各 1、术语「自适应」0。
- **独立验收**：图与 HTML 均由中层按资产哈希/像素差与数字比对独立验收（非叶自审）。
