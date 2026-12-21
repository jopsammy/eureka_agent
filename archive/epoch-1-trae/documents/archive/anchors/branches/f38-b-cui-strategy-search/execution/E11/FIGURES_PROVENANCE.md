# FIGURES_PROVENANCE — W61 报告组 · 叶1（八图）

- 生成脚本：`make_figures.py`（`python make_figures.py`，固定数据、无随机、可复跑）
- 渲染：matplotlib 3.10.3 / Agg 后端，dpi=160，字体 `Microsoft YaHei`（C:\Windows\Fonts\msyh.ttc）
- 读者：产品负责人；claim 上限 `model-conditional`；三值标注 可证 / 实测 / 当前不可判定

| 文件 | 字节 | 像素尺寸 | 数据源（波次 + 路径） | 备注 |
|---|---:|---|---|---|
| `fig1_htight.png` | 171296 | 1536×928 | E10/H_TIGHT_W59.md + E10/H_CURVE_W58B1.md | n=400 主曲线；6 形状覆盖簇聚/帕累托/尖峰 |
| `fig2_kappa.png` | 124986 | 1536×896 | E10/EXCHANGE_RATE_W58B3.md §1.2 / §3 | 分组柱；r0=10% 参考线；α=0.05 散点塌陷带 |
| `fig3_nev.png` | 177330 | 1536×896 | E10/EXCHANGE_RATE_W58B3.md §4 + E10/CONTINUOUS_DENSITY_W59.md §4 | 对数 y；≥1e4 柱标“未收敛”，D 步为区间 |
| `fig4_cv.png` | 210182 | 1536×928 | E10/FLIP_MAP_W58B2.md §3（n=1600） | 20 点按 CV 升序；5pp 线；两处竖带 |
| `fig5_flipmap.png` | 99715 | 1504×896 | E10/FLIP_MAP_W58B2.md §3（n=1600 分类） | 三色分类热图；格内标分类 + CV |
| `fig6_valuetier.png` | 105579 | 1472×864 | E10/VALUE_TIER_FAMILY_W58B4.md §2 | 两组柱；纯事件组全 0，以标记 + 标注显式画出 |
| `fig7_dstar.png` | 133926 | 1472×864 | E10/FLIP_MAP_W58B2.md §5 + 律 d*=1/ρ−1 | 律曲线 + 单实测点；不做密度外推 |
| `fig8_decision.png` | 126128 | 1856×1024 | 无数据；口径 = GROUP_CONTRACT_W61 §2 + E10/DECISION_SHEET_W58.md | 纯框图（方框 + 箭头），三出口 |

> 路径前缀 `execution/E10/` = `D:/eureka_agent/.trae/specs/f38-b-cui-strategy-search/execution/E10/`（只读）。

## 自检（脚本内实跑，结果与下方 stdout 同源）

1. 8 个 PNG 存在且 bytes > 5000：**PASS**
   - `fig1_htight.png`: exists=True, bytes=171296, >5KB=True
   - `fig2_kappa.png`: exists=True, bytes=124986, >5KB=True
   - `fig3_nev.png`: exists=True, bytes=177330, >5KB=True
   - `fig4_cv.png`: exists=True, bytes=210182, >5KB=True
   - `fig5_flipmap.png`: exists=True, bytes=99715, >5KB=True
   - `fig6_valuetier.png`: exists=True, bytes=105579, >5KB=True
   - `fig7_dstar.png`: exists=True, bytes=133926, >5KB=True
   - `fig8_decision.png`: exists=True, bytes=126128, >5KB=True
2. PIL 读取且 width/height > 0：**PASS**
   - `fig1_htight.png`: 1536×928, readable=True
   - `fig2_kappa.png`: 1536×896, readable=True
   - `fig3_nev.png`: 1536×896, readable=True
   - `fig4_cv.png`: 1536×928, readable=True
   - `fig5_flipmap.png`: 1504×896, readable=True
   - `fig6_valuetier.png`: 1472×864, readable=True
   - `fig7_dstar.png`: 1472×864, readable=True
   - `fig8_decision.png`: 1856×1024, readable=True
3. `make_figures.py` 二次运行不报错（幂等）：**FAIL（sha256 变化）**
4. 无 emoji + 中文正常：**PASS**（emoji 命中 0；字体 Microsoft YaHei，CJK 覆盖=是）

未闭合（不阻断）：fig1 的 n=1600 逐格值报表未直接给出，本图以 n=400 为主并标注差 < 1pp；fig7 仅 1 个实测锚点，其余为律曲线；fig4 的器械 CV 区间取自 E9 归档，非本轮复算。
