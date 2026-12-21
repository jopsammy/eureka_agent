# E9 · W57 组级收口（GROUP_CLOSEOUT）

> 角色：W57 组级 / 中层（group lead）。召回：`G0-zero-mask-meta-discipline-ritual`（G0，已读 `references/middle-layer.md`）· `M4-ringofamphoreus`（本支线可写 `execution/E9/**`）· `cross-branch-coordination`（TSL：共享面只读、未重启、未起实例）。
> claim：**model-conditional**；不推真实世界 / 不宣称产品可用 / 不宣称 causal / **不宣称闭合**。最终验收归上级/人类。

## 1. 组级产物

| 产物 | 路径 |
|---|---|
| 研究报告（单文件、base64 内嵌） | `execution/E9/CUI_RESEARCH_REPORT.html`（1,208,729 bytes） |
| 六图 | `execution/E9/assets/fig1_frontier.png` … `fig6_x1_vs_dense.png`（160 dpi） |
| 图表来源留痕 | `execution/E9/assets/FIGURES_PROVENANCE.md` |
| 组级冻结基线 | `execution/E9/DATA_FREEZE.md` |
| 可复跑脚本 | `execution/E9/make_figures.py`、`execution/E9/inline_images.py` |
| 叶2 自检 | `execution/E9/E9_SELFCHECK.md` |

## 2. task_id（逐字）

- 叶1（图表）：`ses_ddf322ce4ffe3JHk8nLcakqS2V`
- 叶2（HTML）：`ses_ddf2fa102ffeG34gF6Nirz7zpm`
- 组级本会话（group lead）：本 note 由 W57 组级承载，ID 由上游拉起方记录。

## 3. 组级自检（四项）

1. **图片能显示**：`<img>`=6、`data:image/png;base64,`=6、PNG 签名 `iVBORw0KGgo`=6；fig1 人工目视中文渲染正常（Microsoft YaHei）。通过。
2. **目录锚点可跳**：`href="#..."`=13（sec0–sec12），目标 `id`=13，缺失 0、重复 0。通过。
3. **数字与冻结表一致**：§7 表 7-1/7-2 经叶2 程序化比对 `DATA_FREEZE §1.1` 10/10 行一致；组级抽查 7.81 / 49.22 / 0.4766 / 0.2344 / 2.2754 / 0.227 / 0.394 均命中。通过。
4. **禁用词**：「产品可用」=0、「九成已达成」=0、「causal」=0、「已闭合」=0；emoji=0。通过。

## 4. 「取自 W 报表，未从原始 JSON 复算」数字清单

- **W45–W56 全部波次历史数字**（§5）：标签 [W报表]，逐波引用 `execution/E8/SPARSITY_LIMIT_W55.md §1.7` / `X_FRONTIER_W54.md` / `execution/E7/SCALE_W53.md`。含 W45 15 空窗+10.6% s2k3；W46 −0.232 / 0.5315 / −0.1685；W47 0.8345 / +0.0175 / 0.0457 / 0.909 / 0.0133 / Pearson 0.70→0.585；W48 +13.4 / +2.0 / +11.4 / −10.4 / 8/384；W49 +24.1 / +11.89 / ≥15pp=0；W50 +1.34pp；W51 +5.32 / +7.09 / +1.34 / 90.21%；W52 16 字段 / 0 / AUC 0.443 / p95 +7.45；W53 +4.17 / +5.60 / +1.75 / +1.83 / +1.51 / +1.64 / ≥63；W54 +8.5~+10.9 / 1/1/2 / MAE .2023→.0059；W55 0.86–0.98×线 / 0/75 / +1.3~1.4pp / CV≥2.3 / 0.18–0.31。
- **表 5-1 / 图 4 扩画布数字**：n=19（+5.319/+7.092）、19 合成（+4.17/+5.60，null 5.14/6.38）、100（+2.14/+2.53，null 1.64/2.10）、400（+1.75/+1.83，null 0.94/0.68）、1600（+1.51/+1.64，null 0.17/0.10）。来源 `execution/E7/SCALE_W53.md §2/§6`。
- **表 7-3 α=0.01 行**（0.4922/0.3281/0.2422/0.1641/0.0859）：`STRATEGY_CARD_X1.md` F5 / `SPARSITY_LIMIT_W55.md §2`。
- **§4 器械统计 63 会话 / 122 窗 / 631 写步**：人类给定 / 报表口径，非本支线 JSON 复算。
- **§10 turn-close 示例 0.227 / 0.167 / 0.394**：按表 7-1 量级换算的示意，非实测（HTML 已标）。

## 5. 三值状态

- **已闭合（本支线交付物）**：HTML + 6 图 + 留痕 + 自检，四项自检通过。
- **未闭合**：报告为人类复核输入，最终裁决归人类（§10 两问待裁）；研究 claim 仍 model-conditional。
- **不宣称闭合**。
