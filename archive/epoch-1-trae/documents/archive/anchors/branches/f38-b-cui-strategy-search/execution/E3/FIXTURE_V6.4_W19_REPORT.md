# f38-b · FIXTURE_V6.4 W19-B 报告（机制级校准 fake S2/S3 · 合成筛查，非产品结论，非 G3）

> **角色**：W19-B 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **claim 上限（硬）**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`；不宣称 G3 / 策略 / 九成 / causal。
> **预注册**：`execution/E3/FIXTURE_V6.4_PREREG.md`（body SHA `78a024ec1f1fc8ede6449fc50d7c69d9c368e6521ebaf88f0349b327a34a9594`）。

---

## §0 召回记录（逐节点三项点名；未点名=未召回）

> 角色 = **W19-B 执行叶**（G0 点名锚定 #1 例外）；未向下委派；lelouch 固定**叶**。

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（W18 real S2/S3 + W15 pooled + v6.3 历史 + §4.4.2/CB-1），无涉争/停手 | 叶 ref：判闭合/接口/验收 | 本 §0–§2 |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻结后跑 | `FIXTURE_V6.4_PREREG.md`(SHA) |
| N3 生成/跑 | 叶：只新增 fixture_v6_4 | 卡4：不产产品红绿 | 叶 §二：只改机制参数，coverage 涌现 | `fixture_v6_4.py` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差；请复核 | `<ts>/**` + 本文件 |

---

## §1 supersede v6.3 + 改了什么（只动机制参数）

- **被取代件**：v6.3 预注册（旧 body SHA `6dca82987d2a1410e24ddfd637a02f7b0a03b8f0c543d9cf03e9c9fcb69544dd`），历史引用保留。
- **机制参数改动（只此四类，未碰 coverage/判据/阈值）**：
  - **S2 每窗打点数(density)**：dense——每 write step 打点（k=1），对齐 real S2 dense。
  - **S3 每窗打点数(density)**：sparse——逐窗 c ~ real S3 non-empty checkpoints_per_window `{1:3,2:6,3:3,4:3,5:1}`。
  - **S3 step 位置分布**：窗内均匀无放回采 c 个 write step。
  - **S3 k 采样节奏**：逐窗独立采样（种子化），非全局目标密度。
  - **coverage 为下游涌现结果**（§4.1），**未 fit 任何目标**。

---

## §2 checkpoints_per_window 对比（real vs fake v6.4）

| 臂 | real | fake v6.4 |
|---|---|---|
| S2 | {1:2,2:5,4:1,6:11,12:1}（dense=n_writes） | dense（n_writes；51 非空窗） |
| S3 | {1:3,2:6,3:3,4:3,5:1}（sparse） | {1:21,2:18,3:3,4:6,5:3}（51 窗采样，受窗步数上限截断） |

机制密度已由「等同 S2 dense」校正为「real S3 sparse」。

---

## §3 emergent coverage（机制涌现，非拟合）vs real

| 臂 | d0 | d1 | d2 | d5 | d10 | real(d1) | \|Δ\| d1 |
|---|---|---|---|---|---|---|---|
| S2 | 0.588 | **0.8627** | 0.8627 | 0.8627 | 0.8627 | 0.8929 | **0.0301** |
| S3 | 0.529 | **0.8431** | 0.8431 | 0.8431 | 0.8431 | 0.6897 | **0.1534** |

coverage 由机制打点 + fault 结构 + canvas 结构**涌现**；emergent≠real（未回填/未 fit）。

---

## §4 ③ 门判定（GROUP_CONTRACT §4.4.2 CB-1, δ_abs=0.10）

- **S2**：|Δ d1|=0.0301 ≤0.10 ⇒ **PASS**。
- **S3**：|Δ d1|=0.1534 >0.10 ⇒ **FAIL**（诚实，未调参）。
- ⇒ **`gate_CB1_pass=False`；`matches_prereg=False`**。
- **诚实解读**：S3 emergent 0.8431 ≫ real 0.6897 的驱动**不是 coverage 拟合**，而是**canvas 结构差异**——本波 canvas 用 calib bootstrap（WPS=3、全非空、n_writes≈6），real W18 canvas 工具/窗中位 9–17、含空窗、会话更短 ⇒ real 相邻前窗可用点更少、S3 sparse 覆盖更低。S2 因 dense 对结构不敏感（Δ0.030 通过）。
- **下一跳建议（v6.5）**：以 **W18 real 逐窗结构（tools 9–17 / 空窗 / 会话长度）**作 canvas（只读复用），再按本波同机制参数涌现；仍**不得 fit coverage**。

---

## §5 证据与四值

- **证据（经唯一入口适配器）**：`test_reports/f38/f38b_w19_calib_20261125T162020Z/**`；`PASS`（网格可判读）、rc=0、wall≈0.59s、orphans=0、mdlt_gate=off；RSS child≈15.1MB。
- **四值**：grid 120 格 cell 全 `PASS`（=可判读，非产品通过）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`；④ 6/6（沿用 v6.3）。
- **生成器/测试**：`bench/f38b/fixture_v6_4.py`（复用 v6.2 只读；机制校准 + 涌现 coverage）+ `tests/test_f38b_fixture_v6_4.py`（8）；f38b 套件 **147 passed**。

---

## §6 三值交接

- **(1) 过程**：N1 读入 → N2 冻结（SHA `78a024…a9594`）→ N3 fixture_v6_4 → N4 适配器实跑 + 回填。
- **(2) 交接状态**：冻结=已冻结；生成器=已实现；v6.4 实跑=已完成（合成筛查 PASS=可判读；**matches_prereg=False**：S2 门 PASS / **S3 门 FAIL**，emergent 非拟合）。此「已完成」仅流程闭合，**不含产品/G3 结论**。
- **(3) 结果**：机制 S2 dense/S3 sparse 校准到 real checkpoints/window；emergent S2 d1=0.8627（Δ0.030）、S3 d1=0.8431（Δ0.153）；canvas 结构差异致 S3 仍 FAIL，如实报、未 fit。**本叶不宣称 G3 / 产品红绿 / 全局闭合。**
