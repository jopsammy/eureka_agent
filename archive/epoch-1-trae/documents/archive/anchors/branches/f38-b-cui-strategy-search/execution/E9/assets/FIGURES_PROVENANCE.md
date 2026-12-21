# E9 / W57 叶1 - 图表来源（FIGURES_PROVENANCE）

- 生成时间：2026-11-28 14:20:12
- 生成脚本：`execution/E9/make_figures.py`（可复跑）
- 中文字体：`Microsoft YaHei`（回退链：Microsoft YaHei:OK -> SimHei:OK -> SimSun:OK -> DengXian:OK -> KaiTi:OK -> Arial Unicode MS:OK -> DejaVu Sans:OK）
- 统一 DPI：160（>= 160，满足要求）
- 数据口径：tier=medium（v3 hazard rho=0.5）model-conditional；不推真实世界 / 不宣称产品可用 / 不宣称 causal / 不宣称闭合。

| 图 | 文件 | 像素(WxH) | dpi | 字体 | 数据源 | 校验 |
|---|---|---|---|---|---|---|
| fig1_frontier.png | `assets/fig1_frontier.png` | 1724x843 | 160 | Microsoft YaHei | RAW_JSON: f38b_w54_frontier_20261127T150530Z/result.json tiers.medium.{uniform[],x_hazard_scan[],spacing_blind[d],oracle_placement[d],dense} | PNG 可读=True |
| fig2_mindensity.png | `assets/fig2_mindensity.png` | 1723x843 | 160 | Microsoft YaHei | RAW_JSON: f38b_w55_mind_fix_20261127T154714Z/result.json tiers.medium.grids[d].cells[strategy][alpha].density; alpha in {0.05,0.10}; d in {1,2,3,5,10} | PNG 可读=True |
| fig3_qvalue_vs_cv.png | `assets/fig3_qvalue_vs_cv.png` | 1560x908 | 160 | Microsoft YaHei | RAW_JSON: f38b_w55_qvalue_20261127T152750Z/result.json experiment_B.spike[0].points['1'](cv,oracle_lift); thresholds.spike_crossing['f=0.15']['1'].x; rho_sweep[*].per_d['1'].hazard_cv | PNG 可读=True |
| fig4_canvas_scale.png | `assets/fig4_canvas_scale.png` | 1475x908 | 160 | Microsoft YaHei | [W报表] DATA_FREEZE §1.4 (execution/E7/SCALE_W53.md §2/§6) - 取自 W 报表，未从原始 JSON 复算 | PNG 可读=True |
| fig5_closedloop.png | `assets/fig5_closedloop.png` | 1482x908 | 160 | Microsoft YaHei | RAW_JSON: f38b_w54_closedloop_20261127T150126Z/results.json cells[tier=medium,d in {1,3,5}]: rounds[r].prot_heldout.point / oracle.prot_heldout.point, r=1..5 | PNG 可读=True |
| fig6_x1_vs_dense.png | `assets/fig6_x1_vs_dense.png` | 1469x908 | 160 | Microsoft YaHei | RAW_JSON: f38b_w55_mind_fix_20261127T154714Z/result.json tiers.medium.grids[d].cells.spacing_blind[alpha].density / 1.0 * 100% | PNG 可读=True |

## 逐图说明

### fig1_frontier.png
- 数据源：RAW_JSON: f38b_w54_frontier_20261127T150530Z/result.json tiers.medium.{uniform[],x_hazard_scan[],spacing_blind[d],oracle_placement[d],dense}
- 图注要点：tier=medium; 竖虚线 1/(d+1); dense 点=(1.0,1.0)
- 像素：1724x843（dpi=160，mode=RGBA，重新打开校验=通过）

### fig2_mindensity.png
- 数据源：RAW_JSON: f38b_w55_mind_fix_20261127T154714Z/result.json tiers.medium.grids[d].cells[strategy][alpha].density; alpha in {0.05,0.10}; d in {1,2,3,5,10}
- 图注要点：ref=1/(d+1); Wilson 下界>=1-alpha
- 像素：1723x843（dpi=160，mode=RGBA，重新打开校验=通过）

### fig3_qvalue_vs_cv.png
- 数据源：RAW_JSON: f38b_w55_qvalue_20261127T152750Z/result.json experiment_B.spike[0].points['1'](cv,oracle_lift); thresholds.spike_crossing['f=0.15']['1'].x; rho_sweep[*].per_d['1'].hazard_cv
- 图注要点：5pp 阈值线; CV*≈2.2754; 器械实测 CV 阴影带
- 像素：1560x908（dpi=160，mode=RGBA，重新打开校验=通过）

### fig4_canvas_scale.png
- 数据源：[W报表] DATA_FREEZE §1.4 (execution/E7/SCALE_W53.md §2/§6) - 取自 W 报表，未从原始 JSON 复算
- 图注要点：n in {100,400,1600}; n=19 真实锚以注释标出
- 像素：1475x908（dpi=160，mode=RGBA，重新打开校验=通过）

### fig5_closedloop.png
- 数据源：RAW_JSON: f38b_w54_closedloop_20261127T150126Z/results.json cells[tier=medium,d in {1,3,5}]: rounds[r].prot_heldout.point / oracle.prot_heldout.point, r=1..5
- 图注要点：100% oracle 基准; 90-99% 带
- 像素：1482x908（dpi=160，mode=RGBA，重新打开校验=通过）

### fig6_x1_vs_dense.png
- 数据源：RAW_JSON: f38b_w55_mind_fix_20261127T154714Z/result.json tiers.medium.grids[d].cells.spacing_blind[alpha].density / 1.0 * 100%
- 图注要点：alpha in {0.01,0.05,0.10}; 区间 7.81%-49.22%
- 像素：1469x908（dpi=160，mode=RGBA，重新打开校验=通过）

## 字体回退链

探测顺序（Microsoft YaHei 优先，缺字回退 SimHei，再缺回退并记录）：`Microsoft YaHei:OK -> SimHei:OK -> SimSun:OK -> DengXian:OK -> KaiTi:OK -> Arial Unicode MS:OK -> DejaVu Sans:OK`。
实际采用：`Microsoft YaHei`。
> Microsoft YaHei 可用，主字体生效，未触发回退。

## 数据来源类别汇总

- `[JSON]`（由 `test_reports/f38/` 原始结果 JSON 抽取）：fig1 / fig2 / fig3 / fig5 / fig6。
- `[W报表]`（取自 W 报表，未从原始 JSON 复算）：fig4（DATA_FREEZE §1.4，源自 execution/E7/SCALE_W53.md §2/§6）。
