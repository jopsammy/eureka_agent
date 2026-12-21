# f38-b · FIXTURE_V6.1 W16-B1 报告（空窗建模重校准 · pure-logical §4.2 · 合成筛查，非产品结论，非 G3）

> **角色**：W16-B1 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **claim 上限（硬）**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`；不宣称 G3 / 策略 / 九成 / causal。
> **预注册**：`execution/E3/FIXTURE_V6.1_PREREG.md`（body SHA `7994a5dde4b3a9cead8a14dc928c5d02cc412f8a55d1862c18d7138725091024`）。

---

## §0 召回记录（逐节点三项点名；未点名=未召回）

> 角色 = **W16-B1 执行叶**（G0 点名锚定 #1 例外）；未向下委派；lelouch 固定**叶**。

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（W15 pooled + v6 历史 + §4.2），无涉争/停手 | 叶 ref：判闭合/接口/验收 | 本 §0–§2 |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻结后跑 | `FIXTURE_V6.1_PREREG.md`(SHA) |
| N3 拟合/生成/跑 | 叶：只新增 fixture_v6_1 | 卡4：不产产品红绿 | 叶 §二：仅 calib 拟合；空窗 tools=0 | `fixture_v6_1.py` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差；请复核 | `<ts>/**` + 本文件 |

---

## §1 supersede v6 + 空窗缺陷

- **被取代件**：v6 预注册（旧 body SHA `715aca45bb9e0253bcdf686f7d89dc0f3c62fb83ab5a98e49986ae880f7e765d`），历史引用保留。
- **v6 缺陷**：生成器对每窗（含空窗）都发 1 个 close「tool 事件」⇒ fake 空窗 `tools=1`、fake `tools=n_writes+1`，真实 `tools=n_writes`（空窗 0）⇒ ① 分布 tools KS D≈0.472。
- **B1 修复（无采集）**：空窗 tools=0、tools==n_writes、空窗比按真实经验分布建模（bootstrap calib）。

---

## §2 空窗建模前后对比

| 项 | v6 (before) | v6.1 (after) | real |
|---|---|---|---|
| 空窗 tools | 1 | **0** | 0 |
| tools / n_writes | n_writes+1 | **n_writes** | n_writes |
| trace close 事件 | 额外 close tool 步 | 末 write 承载 close（无额外事件） | 无额外事件 |
| 空窗比（gen） | 同 gen 流≈0.555 | **0.555** | pooled 0.472 / calib 0.512 / holdout 0.419 |

---

## §3 ① 分布前后（fake gen N_DIST=200 vs real pooled holdout 31）

| 指标 | v6 (before) | v6.1 (after) |
|---|---|---|
| **tools/窗 KS D** | **0.4194** | **0.1356** |
| tools/窗 KS p | 9.4e-05（FAIL） | **0.6745（PASS）** |
| window_cost KS D/p | 0.1356 / 0.6745 | 0.1356 / 0.6745 |
| TVD n_writes | 0.2521 | 0.2521（未变；n_writes 类别差异） |
| 中位 tools（gen/real） | 1 / 1 | 0 / 1 |

**结论**：① 分布主 FAIL 因（tools KS）已修复——D 0.4194→0.1356、p 9.4e-05→0.6745；cost KS 保持 p=0.6745。**① 分布 tools+cost 双 PASS。**

---

## §4 判定与四值

- **P1** 空窗 tools=0：成立；**P2** tools==n_writes：成立；**P3** 空窗比对齐（|gen−pooled|=0.083≤0.10）：成立；**P4** ① 改善+通过：成立（D 降、tools p≥0.05、cost p≥0.05）；**F-b/F-c 未触发** ⇒ **`matches_prereg = True`**。
- **四值**：多窗会话（WPS=3，仅非空窗、末写承载 close）trace，120 格 cell 全 `PASS`（=可判读，非产品通过）；windows=8、faults=6、n=18/cell；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`。
- **证据（经唯一入口适配器）**：`test_reports/f38/f38b_w16_calib_20261125T101942Z/**`；`PASS`（网格可判读）、rc=0、wall≈0.59s、orphans=0、mdlt_gate=off；RSS child≈15.2MB、avail_min≈11357MB。
- **生成器/测试**：`bench/f38b/fixture_v6_1.py` + `tests/test_f38b_fixture_v6_1.py`（12 测试）；含 v3–v6.1 在内 f38b 套件 **120 passed**。

---

## §5 残差与三值交接

- **残差**：(1) TVD n_writes 仍 0.2521（与 tools 修复无关的 n_writes 离散差异）；(2) holdout n=31，KS p 渐近；(3) 空窗仅进 spec 层 ① 分布、不作 trace 窗（无 tool 事件）；(4) 网格 windows=8 系 N_GRID=24 抽样约 55% 空窗所致（器械核验；不影响 ① 的 N_DIST=200 稳定估计）。
- **(1) 过程**：N1 读入 W15 pooled + v6 历史 + §4.2 → N2 冻结 → N3 fixture_v6_1 → N4 适配器实跑 + 回填。
- **(2) 交接状态**：冻结=已冻结；生成器=已实现；v6.1 实跑=已完成（合成筛查 PASS=可判读；`matches_prereg=True`；calib41/holdout31）。此「已完成」仅流程闭合，**不含产品/G3 结论**。
- **(3) 结果**：空窗 tools=0、tools==n_writes；① tools KS D 0.4194→0.1356（p 9.4e-05→0.6745），cost KS p=0.6745；`matches_prereg=True`。**本叶不宣称 G3 / 产品红绿 / 全局闭合。**
