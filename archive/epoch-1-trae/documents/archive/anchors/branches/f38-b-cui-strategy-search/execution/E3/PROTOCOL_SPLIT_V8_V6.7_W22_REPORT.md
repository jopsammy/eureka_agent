# f38-b · PROTOCOL_ATTRIBUTION + SPLIT_V8 + FIXTURE_V6.7 W22-A/B/C 报告（合成筛查，非产品结论，非 G3）

> **角色**：W22-A/B/C 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **claim 上限（硬）**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`；不宣称 G3 / 策略 / 九成 / causal。
> **预注册**：`PROTOCOL_ATTRIBUTION.md`、`SPLIT_V8_PREREG.md`（SHA `eeab72d533c7e9704f984f47944349dc0eb1c27b3aaaa0688bd14ec9705dc431`）、`FIXTURE_V6.7_PREREG.md`（SHA `61da26ab9c61853c43085f85aafeca3647cde3c1726ab2967d5fcc57db334e62`）。

---

## §0 召回记录（逐节点三项点名；未点名=未召回）

> 角色 = **W22-A/B/C 执行叶**（G0 点名锚定 #1 例外）；未向下委派；lelouch 固定**叶**。

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（W11–W19 pooled + 各批结构统计 + §4.4.3），无涉争/停手 | 叶 ref：判闭合/接口/验收 | 本 §0–§1 |
| N2 归属/冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻后拟合 | `PROTOCOL_ATTRIBUTION`/`SPLIT_V8`/`V6.7`(SHA) |
| N3 落盘/拟合/跑 | 叶：只写自身写面 | 卡4：不产产品红绿 | 叶 §二：参数化采样、coverage 涌现 | `split_v8_assignment.jsonl` + `fixture_v6_7.py` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差；请复核 | `<ts>/**` + 本文件 |

---

## §1 A｜协议归属（PROTOCOL_ATTRIBUTION）

| 批次 | arm 窗数 | turn 结构 | 空窗率 | tools/窗 中位/最大 | 判定 |
|---|---|---|---|---|---|
| w11 | S0 2/S2 5/S3 2（9） | {2:3,3:1} | 0.000 | 1 / 6 | OTHER_PROTOCOL |
| w12 | S2 5（5） | {5:1}（单会话5turn） | 0.400 | 6 / 6 | OTHER_PROTOCOL |
| w13 | S0 2/S2 8/S3 4（14） | {2:4,3:2} | 0.429 | 4 / 6 | OTHER_PROTOCOL |
| **w14** | S0 17/S2 17/S3 10（44） | {3:2,4:7,5:2} | 0.591 | 2 / 12 | **当前协议** |
| **w18** | S0 4/S2 7/S3 24（35） | {3:2,4:6,5:1} | 0.514 | 2 / 18 | **当前协议** |
| w19 | 无新采集 | — | — | — | （无新语料） |

- **当前协议 = W14 + W18**。**依据**：多轮会话 turn 3–5（含 4/5 turn）、**拒绝写空窗构造**（空窗率 ~0.51–0.59）、**tools 量级延伸至 12–18**、producer step-flush 修后多轮→多窗。
- **OTHER_PROTOCOL = W11 + W12 + W13**（w11 tools 中位 1 退化；w12 单会话 5-turn；w13 turn 2–3/tools 4–6）——保留、不参与 G3 参照。
- **当前协议语料窗数（去重）**：**79 窗**，分臂 **S0 21 / S2 24 / S3 34**。

---

## §2 B｜SPLIT_V8（分层划分）
- **SHA**：`eeab72d533c7e9704f984f47944349dc0eb1c27b3aaaa0688bd14ec9705dc431`。
- **划分键**：stratum=`(arm, empty-class)`；层内按 `sha256(window_key).hexdigest()` 升序、偶下标→calib 平衡半切。
- **窗数**：**calib 41 / holdout 38**。
- **三方对比（calib≈holdout）**：

| 项 | calib(41) | holdout(38) | \|Δ\| |
|---|---|---|---|
| 空窗率 | **0.561** | **0.553** | **0.0083 ⇒ 对齐 ✅** |
| tools 中位 | 3 | 2 | 接近 |
| n_writes incl0 | {0:23,1:6,2:2,3:3,4:3,6:3,18:1} | {0:21,1:5,2:6,5:1,6:3,12:2} | 形状相近 |

**分层成功：calib≈holdout（空窗率 Δ0.0083）⇒ 同源同分布达成**（相对 SPLIT_V7 的 0.565/0.378 残留不均）。旧划分标 `DEFECT(heterogeneous_corpus + empty-residual)`。

---

## §3 C｜FIXTURE_V6.7 + 双向 fidelity + emergent
- **V6.7 SHA**：`61da26ab9c61853c43085f85aafeca3647cde3c1726ab2967d5fcc57db334e62`（supersede v6.6 `3577fb…453a`）。
- **参数（新 calib 41 窗）**：turn `{1:4,2:9,3:5,4:1}`；n_writes incl0 `{0:23,1:6,2:2,3:3,4:3,6:3,18:1}`；空窗率 0.561；per_write 中位 4039.25。与 v6.6 差异：语料当前协议 + SPLIT_V8（非 v6.6 全 pooled/S7）；机制沿用 v6.4。
- **双向 fidelity**：**fit（gen vs calib）|Δempty|=0.0083 ⇒ PASS**；**泛化（gen vs holdout）|Δempty|=0.0166 ⇒ PASS**（SPLIT_V8 修复 W21 空窗不均）。
- **emergent coverage（涌现，非拟合；机制沿用 v6.4）**：

| 臂 | d0 | d1 | d2/d5/d10 | real d1 | \|Δ\| d1 |
|---|---|---|---|---|---|
| S2 | 0.429 | **0.571** | 0.607 | 0.8929 | **0.3215** |
| S3 | 0.375 | **0.518** | 0.571 | 0.6897 | **0.1718** |

**判定**：P1 参数化/机制沿用成立；**P2 fit+泛化 fidelity PASS**；P4 网格成立；**P3 ③ 门 CB-1：S2 FAIL / S3 FAIL ⇒ 门 FALSE** ⇒ `matches_prereg=False`（诚实，未 fit）。

**诚实解读**：SPLIT_V8 成功去除**语料/空窗混杂**（calib≈holdout、双向 fidelity PASS），但 **emergent S2/S3 仍显著低于 real**——根因转为 **canvas/coverage 估计器结构差异**：real 覆盖（W18-D/D2，S2=0.893/S3=0.690）在 **S2 写步灾点画布（稠密）** 上测得；本波参数化 canvas（当前协议 79 窗、空窗 0.56、多小窗）用 uniform-step fault，结构不同 ⇒ 低覆盖。**非 fit 失败**。

---

## §4 证据 + 四值
- **证据（经唯一入口适配器）**：`test_reports/f38/f38b_w22_split_20261125T164049Z/**`（`report/` summary + protocol_three_way + split_v8_assignment.jsonl；`adapter/`）；`PASS`（网格可判读）、rc=0、wall≈0.6s、orphans=0、mdlt_gate=off；RSS child≈11.8MB。
- **四值**：grid 120 格 cell 全 `PASS`（=可判读，非产品通过）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`；④ 6/6（沿用）。
- **生成器/测试**：`bench/f38b/fixture_v6_7.py` + `tests/test_f38b_fixture_v6_7.py`（9）；f38b 套件 **173 passed**。
- **残差/下一跳**：① canvas 需对齐 real 覆盖估计器的灾点构造（灾点=写步）或直接以 S2 写步为 canvas（仍参数化）；② S2 dense 在小窗+高空参数化 canvas 下偏低；③ 未 fit coverage、未回填、未改阈值。

---

## §5 三值交接
- **(1) 过程**：N1 读入 → N2 落盘 PROTOCOL_ATTRIBUTION + 冻结 SPLIT_V8（SHA `eeab72…`）+ v6.7（SHA `61da26…`）→ N3 落盘 assignment + 参数化采样 + 跑 → N4 适配器实跑 + 回填。
- **(2) 交接状态**：协议归属=已判（当前=W14+W18；OTHER=W11-W13）；SPLIT_V8=冻结落地（calib41/holdout38，空窗 Δ0.0083 对齐、双向 fidelity PASS）；v6.7=已跑（`matches_prereg=False`：③ S2/S3 FAIL，emergent 非拟合）。仅流程闭合，不含产品/G3 结论。
- **(3) 结果**：**协议归属 + 分层成功（同源）达成**；但 ③ emergent S2 0.571/S3 0.518 仍低于 real（canvas/估计器结构差异，非 fit）。**本叶不宣称 G3 / 产品红绿 / 全局闭合。**
