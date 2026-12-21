# f38-b · FIXTURE_V6 W15-A 报告（pooled real 校准 · pure-logical §4.2 · 合成筛查，非产品结论，非 G3）

> **角色**：W15-A 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **claim 上限（硬）**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`；绝不宣称 G3 / 策略有效 / 覆盖九成 / causal / 产品可用。
> **预注册**：`execution/E3/FIXTURE_V6_PREREG.md`（body SHA `715aca45bb9e0253bcdf686f7d89dc0f3c62fb83ab5a98e49986ae880f7e765d`）。

---

## §0 召回记录（逐节点三项点名；未点名=未召回）

> 角色 = **W15-A 执行叶**（G0 点名锚定 #1 例外）；未向下委派；lelouch 固定**叶**。

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（W11–W14 + W10 历史 + §4.2），无涉争/停手 | 叶 ref：判闭合/接口/验收 | 本文件 §0–§2 |
| N2 落盘 pool | 叶：不做他线动作 | 卡4：只读复用 | 叶 §二：先落盘再冻结 | `<ts>/pooled_windows.jsonl` |
| N3 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻结后跑 | `FIXTURE_V6_PREREG.md`(SHA) |
| N4 拟合/生成/跑 | 叶：只新增 fixture_v6 | 卡4：不产产品红绿 | 叶 §二：仅 calib 拟合 | `fixture_v6.py` |
| N5 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差；请复核 | `<ts>/**` + 本文件 |

---

## §1 supersede W10 版及其错误根因

- **被取代件**：W10-B 的 FIXTURE_V6 预注册（旧 body SHA `caa9fcbe44b7b47c750cb49211349648f6d4beb68b876124091cc7e0a5dd98cb`）。**历史引用保留，不再有效。**
- **W10 错误根因**：把「prokaryon 单窗」当**结构性**并阻塞；**真实根因是 producer step-flush**，W11–W14 修 producer 后已产多窗 real trace（step_trace 出现非连续 window_index 多窗）。
- **本 v6**：不再先补规模；用当前 pooled real 窗校准，pure-logical 单写口径（`GROUP_CONTRACT §4.2`），空窗（拒绝写 turn）计入分布。

---

## §2 pooled 去重（先落盘）

- **来源（只读）**：`f38b_w11_arms_20261125T073344Z`、`w11_arms_scale_20261125T075155Z`、`w12_arms_20261125T081441Z`、`w13_arms_20261125T083048Z`、`w14_arms_20261125T090304Z`、`w14_arms_b2_20261125T094225Z`（各 arm case 的 `step_trace.jsonl` + `arm_step_summary.json` turn_info）。
- **抽取**：非空窗按 step_trace `(arm,session,window_index)` 聚合（n_writes=记录数；tools=n_writes〔本证据 1:1，已对齐后冻结〕；checkpoints=counted∧verified；logical_cost=Σ bytes_logical〔§4.2 pure-logical 单写〕）；空窗（type!=W 或无新增写的 R turn，step_trace 无记录）按 `(arm,session,turn)` 记 0 值空窗。
- **去重**：键 `(arm, session, window)`，按来源/ case / 顺序保留首次。**去重前 72 / 去重后 72 / 丢弃 0**。
- **落盘**：`test_reports/f38/f38b_w15_calib_20261125T101155Z/pooled_windows.jsonl`（每窗 arm/session/window/logical_cost/n_writes/tools/checkpoints/is_empty_window/source_run/case/per_write_logical）+ `pool_meta.json`。
- **形状**：72 窗 = 38 非空 + **34 空窗**；臂 S0=21 / S2=35 / S3=16；non-empty 窗 `checkpoints==n_writes` 全部成立。

---

## §3 划分 + 拟合 + 分布对比（先冻结后跑；只 fit calib）

- **划分（hash bucket 60/40，确定性）**：`h=sha256("FIXTURE-V6|arm|session|window")%100`；`<60`→calib，否则 holdout。**calib=41 / holdout=31（≥15）**。
- **拟合（仅 calib, n=41；含 21 空窗）**：经验 bootstrap 逐窗 (n_writes, logical_cost, per_write_logical)；`calibration_insufficient=False`。
- **对比**：

| 指标 | 值 |
|---|---|
| 中位 logical_cost gen/calib/holdout | 0 / 0 / 1693 |
| KS logical_cost gen vs holdout | **D=0.1356, p=0.6745** |
| KS gen vs calib（拟合保真） | D=0.0637, p=0.9987 |
| TVD n_writes gen vs holdout | **0.2521** |
| 空窗 calib/holdout | 21 / 13 |

---

## §4 判定与四值

- **P1** holdout≥15：**成立**（31）；**P2** calib 充足：**成立**（41）；**P4** 网格可判读：**成立**；**P3** gen 泛化：**不成立**（KS p=0.675≥0.05 成立，但 **TVD=0.2521 > 冻结阈值 0.25，临界超出 0.0021**）；**F-d 未触发**（需 p<0.05 且 TVD>0.25）。
- ⇒ **`matches_prereg = False`**（诚实记录；载荷驱动为真实 calib/holdout n_writes 离散类别方差：holdout 1-写窗 25.8% vs calib 14.6%，calib 6-写窗 19.5% vs holdout 9.7%，holdout 另有 1 个 12-写离群）。阈值 0.25 冻结前设定，**不事后放宽**。
- **四值**：多窗会话（WPS=3）trace，120 格 cell 全 `PASS`（=可判读，非产品通过）；faults=6（空窗占比高，仅 6 个「≥2 写步」窗），n=18/cell。
- **证据（经唯一入口适配器）**：`test_reports/f38/f38b_w15_calib_20261125T101155Z/**`；`PASS`（网格可判读）、rc=0、wall≈0.59s、orphans=0、mdlt_gate=off；RSS child≈12.8MB、avail_min≈12603MB。
- **生成器/测试**：`bench/f38b/fixture_v6.py` + `tests/test_f38b_fixture_v6.py`（15 测试）；含 v3–v6 在内 f38b 套件 **108 passed**。

---

## §5 三值交接

- **(1) 过程**：N1 读入 → N2 落盘 pooled（72/72/0）→ N3 冻结（SHA `715aca…e765d`）→ N4 fixture_v6 → N5 适配器实跑 + 回填。
- **(2) 交接状态**：pooled 落盘=已完成；冻结=已冻结；生成器=已实现；v6 实跑=已完成（合成筛查 PASS=可判读；`matches_prereg=False`〔P3 TVD 临界〕；holdout 31≥15；calib 充足）。此「已完成」仅流程闭合，**不含产品/G3 结论**。
- **(3) 结果**：KS logical_cost 匹配（p=0.675），TVD n_writes=0.2521 临界超出 ⇒ `matches_prereg=False`。**本叶不宣称 G3 / 产品红绿 / 全局闭合。**
