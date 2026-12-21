# f38-b · FIXTURE_V6.9 / 故障密度对齐报告（W27-A/B）

> **角色**：W27-A/B 执行叶（叶；不建代表、不主持、不裁定；G0 点名锚定固定叶）。
> **claim 上限**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`。

## §0 召回记录（逐节点三项点名；未点名=未召回）

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 诊断/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（consistency.py + W14/W18 step_trace），无涉争/停手 | 叶 ref：判闭合/接口 | FAULT_DENSITY_RULE.md |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻后跑 | FIXTURE_V6.9_PREREG.md（body SHA `a3dbdb7f…dc68b`） |
| N3 生成/跑 | 叶：只新建 fixture_v6_9 | 卡4：不产产品红绿 | 叶 §二：只改故障密度、coverage 涌现 | bench/f38b/fixture_v6_9.py；adapter PASS |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差 | `<ts>/**` + 本报告 |

## §1 状态（一句话）

real 故障规则 = **每写步一个 disaster**；v6.9 **只改 fake 故障密度**（窗级→写步级），**S3 机制 v6.8 未动**、估计器/阈值/CB-1/CB-2/①②④门不动；coverage **涌现**（**未用 holdout 拟合**）。对齐后 **S3 d1=0.687（Δ0.0026 ⇒ 达 CB-1）**、S2 d1=0.761（Δ0.132 ⇒ 未达）；**合臂 CB-1 仍 False** ⇒ 按人类口径**如实 FAIL、停止迭代**。

## §2 任务 A：real 故障密度规则（FAULT_DENSITY_RULE）

- **口径**（`consistency.py:2986/3462/5524`；规则 `_w16_ind:2901`）：disaster = **每一个 `decision_event=="tool_event"` 写步**；canvas = S2 稠密写步；coverage@d = mean_trials(存在 d 窗内、严格早于的 safe)。
- **实测（当前协议 W14+W18 的 S2 canvas）**：

| 指标 | 值 |
|---|---|
| S2 canvas 窗数 | 11 |
| disaster 试验总数 | 84 |
| 每窗平均密度 | 7.64 / 窗 |
| 每窗 disaster 数直方图 | `{2:1,4:1,6:6,12:2,18:1}` |
| tool_event==每步 的窗 | **11/11（100%）** |
| 相位 | **全步（无偏移）** |

- **判定**：密度 = **步级**（1/写步），非窗级；相位 = 全步。

## §3 任务 B：FIXTURE_V6.9（只改故障密度）

- **body SHA256**：`a3dbdb7fe0660057393b980845cd034c3ae5619e3c3420213d2ccd06adbdc68b`（supersede v6.8 `4b63f926…cb6dadd`）。
- **唯一改动（前→后）**：

| 结构 | v6.8（前） | v6.9（后） |
|---|---|---|
| fake 故障密度 | **每非空窗 1 点**（窗级，`rng.randrange` 单相位） | **每写步 1 点**（步级，全步全相位） |
| S3 机制 | v6.8（连续块+cp+propensity） | **v6.8 不变** |
| S2 / canvas / fidelity / CB-1 / CB-2 / ①②④门 / 估计器公式 | — | **全部不变** |

- **依据 A**：§2（FAULT_DENSITY_RULE）。

## §4 对齐前后 fake 故障点数 vs real + 涌现 S3

**故障点数分布（fake 生成 canvas 11?）**：
- fake v6.8（窗级）：**56 点**（= 非空窗数，1/窗）。
- fake v6.9（步级）：**163 点**，每窗直方图 `{1:21,2:7,3:12,4:8,6:7,18:1}`（每窗 = 其写步数）。
- real 参照：84 点 / 11 窗 / `{2:1,4:1,6:6,12:2,18:1}`（步级同口径；规模差因 canvas 窗数/窗长不同，非密度口径差）。

**涌现 coverage（对齐后；holdout 同源 SPLIT_V8，coverage 在生成 canvas 上求值）**：

| 臂 | v6.8 d1 | **v6.9 d1（涌现）** | real d1 | **\|Δ\|** | 判定 |
|---|---|---|---|---|---|
| S2（dense） | 0.571 | **0.761** | 0.8929 | **0.132** | 仍 FAIL（>0.10） |
| **S3（v6.8 机制）** | 0.536 | **0.687** | 0.6897 | **0.0026** | **达 CB-1** |

- fit fidelity PASS（0.0083）/ 泛化 PASS（0.0166）。
- **gate_CB1_pass = False（因 S2 Δ0.132）；matches_prereg = False**（诚实，未调参；S3 已对齐，S2 残差非本次范围）。

## §5 证据 + 四值

- **证据（唯一入口适配器）**：`test_reports/f38/f38b_w27_calib_20261125T175210Z/**`（`report/` summary + fault_density + protocol_three_way；`adapter/` PASS rc=0 wall≈0.60s）。
- **四值**：grid cell 全 PASS（可判读）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`；CB-1 FAIL=**判据不满足**（非器械红）。
- **生成器/测试**：`bench/f38b/fixture_v6_9.py` + `tests/test_f38b_fixture_v6_9.py`（13）；f38b 套件 **203 passed**。
- **红线**：J_FROZEN（E2 mtime 11/24）未触碰；fixture v1–v6.8 / smoke_outcome / arms / inject / oracle_arms / cui 未改。**注**：`consistency.py` mtime 1:46:46 系**他支线外部改动**（本叶仅只读、未写）——见 §6 跨线旗标。

## §6 结论 / 残差 / 跨线旗标

- **故障密度对齐是本轮关键**：S3 由 0.536→0.687（Δ0.0026，**达 CB-1**）；S2 由 0.571→0.761（Δ0.132，改善但未达）。**合臂 CB-1 仍 False ⇒ 如实 FAIL、停止迭代（不再「再调一点」，须人类再裁）**。
- **跨线旗标**（交 group lead）：`consistency.py` 于 1:46:46 被**他支线**修改（本叶只读）；本叶读到的 disaster 规则在 W16/W17/W25 三处一致（tool_event 每步），不受单点改动影响，但请 group lead 知悉并发镜像问题。
- **诚实点**：本结果不证明 G3/策略/九成/causal；coverage 为生成 canvas 上的涌现值；S2 残差机制（dense 在含多单窗会话的 canvas 下偏低）不在本次授权范围。
