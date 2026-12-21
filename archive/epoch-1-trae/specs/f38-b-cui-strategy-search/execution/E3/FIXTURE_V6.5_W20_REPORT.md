# f38-b · FIXTURE_V6.5 W20-A 报告（参数化 canvas + 沿用 v6.4 机制 · 合成筛查，非产品结论，非 G3）

> **角色**：W20-A 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **claim 上限（硬）**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`；不宣称 G3 / 策略 / 九成 / causal。
> **预注册**：`execution/E3/FIXTURE_V6.5_PREREG.md`（body SHA `224ecfb54ac69978e23d629abeb577010edca5f546895748e0154bc2940a8ede`）。

---

## §0 召回记录（逐节点三项点名；未点名=未召回）

> 角色 = **W20-A 执行叶**（G0 点名锚定 #1 例外）；未向下委派；lelouch 固定**叶**。

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（W19 calib 参数 + W15 pooled + v6.4 历史），无涉争/停手 | 叶 ref：判闭合/接口/验收 | 本 §0–§2 |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻结后跑 | `FIXTURE_V6.5_PREREG.md`(SHA) |
| N3 生成/跑 | 叶：只新增 fixture_v6_5 | 卡4：不产产品红绿 | 叶 §二：参数化采样、coverage 涌现 | `fixture_v6_5.py` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差；请复核 | `<ts>/**` + 本文件 |

---

## §1 supersede v6.4 + 参数清单 + 与 v6.4 差异

- **被取代件**：v6.4 预注册（旧 body SHA `78a024ec1f1fc8ede6449fc50d7c69d9c368e6521ebaf88f0349b327a34a9594`），历史引用保留。
- **方法学红线遵循**：canvas **参数化**（calib 估计 + 采样）；**不用 real 逐窗原样、不 bootstrap 真实窗**；holdout 不入参数估计。
- **canvas 参数清单（仅 calib 估计）**：会话 turn 数分布 `{1:5,2:6,3:5,4:1,5:1}`；每窗 n_writes incl0 `{0:21,1:6,2:5,4:1,6:8}`（nonempty `{1:6,2:5,4:1,6:8}`）；每窗 tools=n_writes；空窗率 **0.5122**；窗序=会话内顺序、空窗逐窗独立 Bernoulli。
- **与 v6.4 差异**：v6.4 = bootstrap calib 真实窗（WPS=3 固定、全非空、n_writes≈6）；v6.5 = **参数化采样**（turn/空窗/n_writes 分布），**不再 bootstrap 真实窗**。
- **预期定性（冻结时未写数值）**：gen canvas 参数≈calib；因引入空窗/会话长度，emergent S3 应向更稀方向移动；coverage 涌现、非拟合。

---

## §2 canvas 参数三方对比（calib vs holdout vs gen）

| 项 | calib | holdout | gen(采样) |
|---|---|---|---|
| turn_count dist | {1:5,2:6,3:5,4:1,5:1} | {1:10,2:6,3:3} | {1:17,2:14,3:20,4:4,5:5} |
| n_writes incl0 | {0:21,1:6,2:5,4:1,6:8} | {0:13,1:8,2:3,3:1,4:1,5:1,6:3,12:1} | {0:68,1:24,2:29,4:4,6:21} |
| empty_rate | 0.512 | 0.419 | 0.466 |

**fit fidelity：gen 0.466 vs calib 0.512，|Δ|=0.046≤0.10 ⇒ 成立（gen≈calib）**。**泛化证据**：holdout 含 calib 缺的 3/5/12-写窗，gen（源自 calib）不含 ⇒ 与 holdout 有差异（即「是否泛化」的观察，非 fit 失败）。

---

## §3 emergent coverage（机制涌现，非拟合）+ 机制沿用 v6.4

- **机制参数沿用 v6.4**：S2 dense（每 write step 打点 k=1）；S3 sparse（real S3 checkpoints 密度 + 窗内均匀 step + 逐窗独立节奏）。**本波未改机制**。

| 臂 | d0 | d1 | d2 | d5 | d10 | real(d1) | \|Δ\| d1 |
|---|---|---|---|---|---|---|---|
| S2 | 0.436 | **0.551** | 0.654 | 0.667 | 0.667 | 0.8929 | **0.3416** |
| S3 | 0.346 | **0.513** | 0.615 | 0.628 | 0.628 | 0.6897 | **0.1769** |

**非拟合声明**：coverage 由参数化 canvas（含空窗/短窗）+ 机制打点 + fault 结构**涌现**，emergent≠real（未回填、未 fit）。

---

## §4 判定与四值

- **P1** 参数化 canvas（calib 估计 + 采样、非 bootstrap）：成立；**P2** fit fidelity：成立（0.046）；**P4** 网格可判读：成立；**① 分布门（零噪声）**：cost/tools KS D=0.0928、3-bin TVD=0.0928 ⇒ **PASS**。
- **P3 ③ 门 CB-1（δ_abs=0.10）：FAIL**——S2 Δ0.3416、S3 Δ0.1769（均 >0.10）。
- ⇒ **`matches_prereg=False`**（诚实，未调参/fit）。
- **诚实解读（关键）**：参数化后 S3=0.513、S2=0.551 **低于** real（0.893/0.690）——与 v6.4（bootstrap 全非空，S3=0.843 **高于** real）**两侧夹住 real**。根因 = **canvas 数据源差异**：本波 calib 来自 **W15 pooled**（步数少、中位≈2、空窗 0.512），③ real 参考来自 **W18**（tools 9–17、空窗≈0.20–0.25）。cross-canvas，非 fit 失败。
- **四值**：grid 120 格 cell 全 `PASS`（=可判读，非产品通过）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`；④ 6/6（沿用）。
- **证据（经唯一入口适配器）**：`test_reports/f38/f38b_w20_calib_20261125T162800Z/**`；`PASS`（网格可判读）、rc=0、wall≈0.59s、orphans=0、mdlt_gate=off。
- **生成器/测试**：`bench/f38b/fixture_v6_5.py`（复用 v6.2/v6.4 只读；参数化 canvas）+ `tests/test_f38b_fixture_v6_5.py`（9）；f38b 套件 **156 passed**。

---

## §5 三值交接

- **(1) 过程**：N1 读入 → N2 冻结（SHA `224ecf…a8ede`）→ N3 fixture_v6_5 → N4 适配器实跑 + 回填。
- **(2) 交接状态**：冻结=已冻结；生成器=已实现；v6.5 实跑=已完成（合成筛查 PASS=可判读；**matches_prereg=False**：参数化成立、fit fidelity 0.046、① 门 PASS，**③ 门 S2 Δ0.342 / S3 Δ0.177 FAIL**〔calib W15 vs real W18 跨语料〕；emergent 非拟合）。此「已完成」仅流程闭合，**不含产品/G3 结论**。
- **(3) 结果**：canvas 参数化成立、gen≈calib；emergent S2 d1=0.551 / S3 d1=0.513（real 0.893/0.690），两侧夹住 real（v6.4 0.843 高于、v6.5 0.513 低于）；跨语料差异致 ③ FAIL，如实报、未 fit。**本叶不宣称 G3 / 产品红绿 / 全局闭合。**
