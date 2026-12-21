# f38-b · FIXTURE_V6.10 / 新增 S2@k=3 臂报告（W29-B）

> **角色**：W29-B 执行叶（叶；不建代表、不主持、不裁定；G0 点名锚定固定叶）。
> **claim 上限**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`。

## §0 召回记录（逐节点三项点名；未点名=未召回）

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（arms.py:155 arm_s2 + v6.9），无涉争/停手 | 叶 ref：判闭合/接口 | arms.py 机制 + 本文件 |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻后跑 | FIXTURE_V6.10_PREREG.md（body SHA `4c10309b…7d605`） |
| N3 生成/跑 | 叶：只新建 fixture_v6_10 | 卡4：不产产品红绿 | 叶 §二：只加臂、coverage 涌现 | bench/f38b/fixture_v6_10.py；adapter PASS |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差 | `<ts>/**` + 本报告 |

## §1 状态（一句话）

v6.10 **只新增 S2@k=3 稀疏臂**（每 3 写步 1 点，确定性、逐窗）；**S2 dense / S3 / 故障密度（v6.9 每写步）/ 其它机制全部未变**（回归 S2=0.7607、S3=0.6871、fake_faults=163 与 v6.9 逐位一致）；coverage **涌现、未拟合**。S2@k3 fake 涌现 d1=**0.362**（vs real S2k3 参考 .7241，Δ0.362，如实报、不调参）。

## §2 B｜FIXTURE_V6.10（只新增 S2@k3）
- **body SHA256**：`4c10309bcff73285ef5974d95c42886a251fb1b69ddb5dacbdb524934cd7d605`（supersede v6.9 `a3dbdb7f…dc68b`）。
- **新增机制（S2@k=3）**：确定性、逐窗、每 3 个 tool event 打 1 点（对齐 `arms.py:155 arm_s2` 的 `since_events>=k→emit→reset`；窗内本地序号 3/6/9/…；**窗长<3 该窗无点**）。同一 canvas、同一每写步 fault 上评估。
- **未变项确认（回归）**：

| 项 | v6.9 | v6.10 | 一致 |
|---|---|---|---|
| S2 dense d1 | 0.7607 | 0.7607 | ✅ |
| S3（v6.8）d1 | 0.6871 | 0.6871 | ✅ |
| 故障密度 / fake_faults | per-write-step / 163 | per-write-step / 163 | ✅ |
| canvas / fidelity / CB-1 / CB-2 / ①②④门 / 估计器公式 | — | — | 未动 |

## §3 S2@k3 fake 涌现 coverage（holdout 同源 SPLIT_V8；生成 canvas；不拟合）

| 臂 | d0 | **d1（涌现）** | d2/d5/d10 | 参考 | \|Δ\| vs 参考 |
|---|---|---|---|---|---|
| **S2@k3（新增）** | 0.270 | **0.362** | 0.448 | real S2k3 **0.7241** | **0.362** |
| （回归）S2 dense | 0.656 | 0.761 | 0.779 | real S2 0.8929 | 0.132（v6.9 原值） |
| （回归）S3 | 0.472 | 0.687 | 0.706 | real S3 0.6897 | 0.0026（v6.9 原值） |

- **S2@k3 机制诊断**：fake 生成 canvas 窗长偏小（参数化 calib `n_writes incl0 {0:23,1:6,2:2,3:3,4:3,6:3,18:1}`），**大量 1–2 步窗在 k=3 下打 0 点**；n_checkpoints=40，cp/window 直方图 `{1:20,2:7,6:1}`（仅 28 窗有≥1 点，其余短窗全空）⇒ 覆盖窗口比例低 ⇒ d1=0.362。real S2k3 .7241 的 real canvas 窗更长（2/4/6/12/18 步）故覆盖面大。**差异属 canvas 窗长分布 + 确定性 k 规则的交互，非拟合问题**；本次只加臂/报值、不调参。
- fit PASS（0.0083）/ 泛化 PASS（0.0166）；**gate_CB1 仍 False（S2/S3 未变，Δ0.132/0.0026）；matches_prereg=False**（诚实）。

## §4 证据 + 四值

- **证据（唯一入口适配器）**：`test_reports/f38/f38b_w29_calib_20261125T182721Z/**`（`report/` summary + arms_emergent；`adapter/` PASS rc=0 wall≈0.60s）。
- **四值**：grid cell 全 PASS（可判读）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`；S2/S3 CB-1 FAIL=判据不满足（非器械红）。
- **生成器/测试**：`bench/f38b/fixture_v6_10.py` + `tests/test_f38b_fixture_v6_10.py`（11）；f38b 套件 **214 passed**。
- **红线**：J_FROZEN（E2 mtime 11/24）未触碰；fixture v1–v6.9 / smoke_outcome / arms / inject / oracle_arms / cui 未改。**注**：`consistency.py` mtime 1:54:14 系**他支线外部改动**（本叶仅只读）——交 group lead 知悉。

## §5 结论 / 残差 / 跨线旗标

- **任务达成**：S2@k3 臂已新增并可产出（fake 涌现 d1=0.362）；S2 dense / S3 / 故障密度逐位不变（回归通过）。
- **如实观察**：S2@k3 fake 覆盖显著低于 real 参考（0.362 vs 0.7241），根因为 **fake canvas 短窗占比高 + 确定性 k=3 在短窗打 0 点**；本波只加臂、不拟合、不以覆盖率为目标，故如上报值、交 group lead 裁决是否需后续（如 canvas 窗长对齐/其它）。
- **跨线旗标**：`consistency.py` 于 1:54:14 被他支线修改（本叶只读）；请 group lead 知悉并发镜像问题。
- **诚实点**：本结果不证明 G3/策略/九成/causal；S2k3 为生成 canvas 上的涌现值。
