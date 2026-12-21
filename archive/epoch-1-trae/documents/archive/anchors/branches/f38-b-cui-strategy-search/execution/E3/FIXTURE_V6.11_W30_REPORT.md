# f38-b · FIXTURE_V6.11 / 画布窗长承载修复报告（W30-A）

> **角色**：W30-A 执行叶（叶；不建代表、不主持、不裁定；G0 点名锚定固定叶）。
> **claim 上限**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`。

## §0 召回记录（逐节点三项点名；未点名=未召回）

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 诊断/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（v6.10 + calib + S2 step_trace），无涉争/停手 | 叶 ref：判闭合/接口 | CANVAS_WINDOWLEN_DIAG_W30.md |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻后跑 | FIXTURE_V6.11_PREREG.md（body SHA `8aabfb24…55018`） |
| N3 生成/跑 | 叶：只新建 fixture_v6_11 | 卡4：不产产品红绿 | 叶 §二：只改窗长、coverage 涌现 | bench/f38b/fixture_v6_11.py；adapter PASS |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差 | `<ts>/**` + 本报告 |

## §1 状态（一句话）

v6.11 **只改 fake 画布每窗写步数采样分布**（全臂 pooled → **calib S2 臂**窗长 `{2:1,4:1,6:3,18:1}`）；**S2 dense / S3(v6.8) / S2@k3(v6.10) / 故障密度(v6.9) / 估计器 / CB-1 / CB-2 机制全部未改**（代码逐字复用 v6.10，唯一差异=canvas 窗长）；coverage **涌现、未拟合**。修后 **S2k3 d1=0.6685（vs real .7241，Δ0.0556 ⇒ 达 CB-1）**；S2 0.8923（Δ0.0006）、S3 0.6878（Δ0.0019）——**CB-1 门 PASS**。

## §2 A｜诊断：fake vs real(calib) 每窗写步数 + S2k3 归零反例

| 来源 | n_writes 直方图 | n |
|---|---|---|
| **fake（v6.10）** | `{1:21, 2:7, 3:12, 4:8, 6:7, 18:1}` | 56 |
| real calib 全臂 | `{1:6, 2:2, 3:3, 4:3, 6:3, 18:1}` | 18 |
| **real calib S2 臂** | `{2:1, 4:1, 6:3, 18:1}`（无 <2） | 6 |
| real S2 step_trace 窗 | `{2:1, 4:1, 6:6, 12:2, 18:1}` | 11 |

- **差值**：fake 1 步窗占 **37.5%**、<3 步窗占 **50%**；real calib S2 臂 **0% <2 步**。
- **S2k3 归零最小反例**（确定性 k=3）：窗 n=1→**0** 点、n=2→**0** 点、n=3→1、n=4→1。
- **根因 = 短窗 + 确定性 k=3（结构）**；根在 fake 画布窗长（全臂 pooled 短），非机理、非 fit。详见 `CANVAS_WINDOWLEN_DIAG_W30.md`。

## §3 B｜FIXTURE_V6.11（只改窗长承载）
- **body SHA256**：`8aabfb24904c2ce3105bcab14e2ee3bd2eb945164a7944eac3ea901a41e55018`（supersede v6.10 `4c10309b…7d605`）。
- **唯一改动（前→后）**：

| 项 | v6.10（前） | v6.11（后） |
|---|---|---|
| 画布每窗写步数采样分布 | 全臂 pooled calib（短：<3 步 50%） | **calib S2 臂窗长 `{2:1,4:1,6:3,18:1}`**（real coverage 画布口径） |
| 生成后 fake 非空窗直方图 | `{1:21,2:7,3:12,4:8,6:7,18:1}`（lt3=50%） | `{2:8,4:13,6:28,18:7}`（**lt3=14.3%**） |
| turn 结构 / empty_rate | — | **不变** |
| S2 dense / S3 / S2@k3 / 故障密度 / 估计器 / CB-1 / CB-2 | — | **全部不变** |

- **诊断依据**：§2；窗长分布取自 **calib S2 臂**（结构参数、非按覆盖率调参；holdout 不入）。

## §4 涌现 coverage（holdout 同源 SPLIT_V8；生成 canvas；不拟合）+ 回归

| 臂 | v6.10 d1 | **v6.11 d1（涌现）** | real | **\|Δ\|** | 判定 |
|---|---|---|---|---|---|
| S2 dense | 0.761 | **0.8923** | 0.8929 | **0.0006** | ✅ 达 CB-1 |
| S3（v6.8） | 0.6871 | **0.6878** | 0.6897 | **0.0019** | ✅ 达 CB-1（机制未动） |
| **S2k3（v6.10 规则）** | 0.362 | **0.6685** | ref 0.7241 | **0.0556** | ✅ 达 CB-1 |

- **CB-1 门（S2/S3）：gate_CB1_pass = True**；matches_prereg = True（fit PASS 0.0083 / 泛化 PASS 0.0166 / grid judgeable / fail_modes 6/6）。
- **回归确认（机制未变）**：S2 dense（每步）、S3（v6.8 连续块+cp+propensity）、故障密度（v6.9 每写步=362 点，计数随窗长变但机制不变）、估计器公式/CB-1/CB-2/①②④门 —— **代码逐字复用 v6.10，未改**。S2/S3 涌现值随画布窗长（本波唯一授权改动）移动：S2 0.761→0.892（贴近 real）、S3 0.6871→0.6878（几乎不变、仍 PASS）。
- **诚实点**：窗长对齐是**结构输入**对齐（calib S2 臂），coverage 由机制涌现、非按覆盖率调参；未用 holdout 拟合。

## §5 证据 + 四值
- **证据（唯一入口适配器）**：`test_reports/f38/f38b_w30_calib_20261126T041356Z/**`（`report/` summary + windowlen_and_arms；`adapter/` PASS rc=0 wall≈1.05s）。
- **四值**：grid cell 全 PASS（可判读）；`product_conclusion=NOT_RUN`、`is_g3_evidence=false`。
- **生成器/测试**：`bench/f38b/fixture_v6_11.py` + `tests/test_f38b_fixture_v6_11.py`（12）；f38b 套件 **226 passed**。
- **红线**：J_FROZEN（E2 mtime 11/24）未触碰；fixture v1–v6.10 / smoke_outcome / arms / inject / oracle_arms / cui 未改。**跨线旗标**：`consistency.py` 仍为他支线并发改动（本叶仅只读）。

## §6 结论 / 残差
- **任务达成**：只改画布窗长（→calib S2 臂）即消除 S2k3 短窗 0 点；S2k3 0.362→0.669（达 CB-1）；S2 0.892（Δ0.0006）、S3 0.688（Δ0.0019）——**CB-1 门 PASS、matches_prereg=True**。机制（S2 dense/S3/故障密度/估计器）逐字未改。
- **残差**：S2k3 仍留 Δ0.0556（在 CB-1 内）；如需更贴合需另开（非本波授权）。窗长分布取自仅 6 个 calib S2 非空窗，样本小（结构参数，非覆盖率拟合）。
- **诚实点**：本结果不证明 G3/策略/九成/causal；为生成画布上的涌现值。
