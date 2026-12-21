# f38-b · FIXTURE_V6.8 / S3 机制对齐报告（W26-A/B）

> **角色**：W26-A/B 执行叶（叶；不建代表、不主持、不裁定；G0 点名锚定固定叶）。
> **claim 上限**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`。

## §0 召回记录（逐节点三项点名；未点名=未召回）

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 诊断/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（SPLIT_V8 + real step_trace + fake v6.7），无涉争/停手 | 叶 ref：判闭合/接口 | S3_MECH_DIAG_W26.md |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻后跑 | FIXTURE_V6.8_PREREG.md（body SHA `4b63f926…cb6dadd`） |
| N3 生成/跑 | 叶：只新建 fixture_v6_8 | 卡4：不产产品红绿 | 叶 §二：机制对齐、coverage 涌现 | bench/f38b/fixture_v6_8.py；adapter PASS |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差 | `<ts>/**` + 本报告 |

## §1 状态（一句话）

诊断根因 **= 落点不同**（real S3 连续写步块 + 分层 propensity；fake v6.7 均匀散布 + 无 propensity）；v6.8 **只对齐 S3 机制**到 calib 观测 real S3；coverage **涌现**（**未用 holdout 拟合**）；对齐后 emergent S3 d1 **0.518→0.536**（方向正确、幅度小），**仍 |Δ|=0.154>0.10 ⇒ CB-1 FAIL**——按人类口径**如实 FAIL、停止迭代**。

## §2 任务 A：real vs fake S3（SPLIT_V8 calib）

- **cp/window 直方图**：real `{1:1,2:1,3:3,4:2}`（n=7，mean 2.857）；fake v6.7（`REAL_S3_CP_DIST`）`{1:3,2:6,3:3,4:3,5:1}`（n=16，mean 2.5625）。
- **落点规则**：real 7/7 窗为**连续写步块**（`[1,2,3]/[1]/[3,4,5]/[6,7,8,9]/[1,2]/[1,2,3]/[4,5,6,7]`）；fake = `fixture_v6_4.py:163 sorted(rng.sample(seqs,c))` **均匀散布**。
- **propensity**：real 分层 `0.333×15 / 1.0×5`；fake **无**（仅 `{sid,wi,seq}`）。
- **根因判定 = 落点不同（主）**；cp 分布次之；canvas 不同不成立为主（`coverage_for` 只对非空 fault 窗计分母）。

详见 `S3_MECH_DIAG_W26.md`。

## §3 任务 B：FIXTURE_V6.8（只对齐机制）

- **body SHA256**：`4b63f9263cb60a7d97aecd51e6d02881cdabf3293d251d9444a5ff46c2d6dadd`（supersede v6.7 `61da26ab…4e62`）。
- **对齐机制参数（前 → 后）**：
  | 机制 | v6.7（前） | v6.8（后，对齐 calib real S3） |
  |---|---|---|
  | cp/window 分布 | `REAL_S3_CP_DIST {1:3,2:6,3:3,4:3,5:1}` | `CALIB_S3_CP_DIST {1:1,2:1,3:3,4:2}`（截断到窗长） |
  | 落点规则 | `rng.sample` 均匀离散散布 | **连续写步块** `[start,start+c)` |
  | propensity | 无 | `0.333`（中间）/`1.0`（会话终端） |
  | S2 | dense | dense（**不变**） |
  | canvas/fault/fidelity/CB-1 | — | **不变** |
- **诊断依据**：见 §2（S3_MECH_DIAG_W26）。
- **coverage 涌现**：未 fit；holdout 不参与机制估计/拟合。

## §4 对齐后 emergent coverage（holdout/calib 同源 SPLIT_V8；coverage 基于生成 canvas + fault 求值）

| 臂 | d0 | d1（涌现） | real d1 | \|Δ\| d1 | 判定 |
|---|---|---|---|---|---|
| S2（不变） | 0.429 | **0.571** | 0.8929 | 0.3215 | FAIL |
| **S3（对齐后）** | 0.375 | **0.536** | 0.6897 | **0.1540** | FAIL（v6.7 为 0.518，+0.018） |

- emergent S3 cp 直方图（生成 canvas）：`{1:26,2:9,3:17,4:4}`（受窗长截断；⊆{1..4}，无 5）。
- fit fidelity PASS（|Δempty| 0.0083）；泛化 fidelity PASS（0.0166）。
- **gate_CB1_pass = False；matches_prereg = False**（诚实，未调参）。

## §5 证据 + 四值

- **证据（唯一入口适配器）**：`test_reports/f38/f38b_w26_calib_20261125T174444Z/**`（`report/` summary + protocol_three_way + split_v8_assignment；`adapter/` PASS rc=0 wall≈0.54s）。
- **四值**：grid cell 全 PASS（可判读）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`；gate FAIL 为**判据不满足**（非器械红）。
- **生成器/测试**：`bench/f38b/fixture_v6_8.py` + `tests/test_f38b_fixture_v6_8.py`（12）；f38b 套件 **190 passed**。
- **红线**：J_FROZEN（E2/J_FROZEN.md mtime 11/24）未触碰；fixture v1–v6.7 / smoke_outcome / arms / inject / oracle_arms / consistency / cui 未改。

## §6 结论 / 残差

- **S3 机制已按 calib 观测对齐**（连续块 + cp 分布 + propensity），emergent S3 方向上升（+0.018）但**仍未达 CB-1**；S2 未在本次范围、仍 FAIL（Δ0.321）。
- 按人类口径：**如实 FAIL、停止迭代**（不做「再调一点」）。残差与是否扩到 S2/canvas 层级，交 group lead 裁决。
- **诚实点**：本结果不证明 G3/策略/九成/causal；coverage 为生成 canvas 上的涌现值。
