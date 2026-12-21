# G3 终判 W43（V9 + CB-7 + v6.12；纯离线）· 非产品结论

> G3_status = **UNDECIDABLE（仅 S3 n_limited 28/30；S2k3 v6.12 已 PASS）**；快照 sha=`7287838395292af6…`（原件未改）。
> 证据：`test_reports/f38/f38b_w43_g3_20261127T004637Z/{w43_g3.json, fake_v612_s2k3_emit.json}`

## 四维四值
| 维 | 四值 | real_n/target | 依据 |
|---|---|---|---|
| ① CB-7 弱认证 | **PASS(weak)** | 47/30 | TVD=0.0563、MC p=0.5830；登记 95%上界 单 .1840/双 .2052、功效 .312<0.8 |
| ② ranking | **UNDECIDABLE** | —/30 | S3 不足、S0 0 灾点 |
| ③ S3 | **UNDECIDABLE(n_limited 28/30)** | 28/30 | 差 −2，ext4 用尽 |
| ③ S2k3 | **PASS(|Δ|0.0000)** | 34/30 | v6.12 同画布 real .7059 = fake .7059 |
| ④ failure_mode | **PASS** | 30/30 | 6/6 class-aligned |
| validity CB-4 | **PASS** | 133/30 | 嵌套随机前缀 seed7；S0 分离；斜率 0.0253 CI[0.0192,0.0325] |

## ③ S2k3 v6.12 同画布（复算确证）
- `fixture_v6_12.s2_k3_checkpoints_v612`（每窗 m=max(1,ceil(n/k)) 等分中心、短窗首步）在 real V9-holdout 33 窗画布 emit → 18 点；real_cov 0.7059 = fake_v6.12 0.7059 ⇒ **|Δ|=0.0000 ≤0.10 ⇒ PASS**（v6.11 ref .0588）。

## ③ S3 结构诊断（ext4 用尽）
- S3=28 < 30（差 −2）。ext4 两例均未增 holdout：**f3a FAIL（窗号差一）**、**g5a PASS 但 V9 层内 `floor(0.45×2)=0` ⇒ holdout +0** ⇒ ext4 用尽。
- 根因：**S3（k3 sparse）每案非空窗少** ⇒ `(S3, nonempty)` 层窗口数小 ⇒ V9 `floor(0.45N)` 常为 0 ⇒ holdout 难通过常规补采线性增长（结构性问题，非单纯采集量）。

## 结论 + 选项
- **G3 = UNDECIDABLE（仅 S3 n_limited −2；S2k3 v6.12 已 PASS；① PASS(weak)/④/validity 均 PASS）**。
- **选项**：
  - (A) **接受 S3 structural n_limited(−2)**：G3 由 ①+PASS(weak)/②(部分)/④/validity/S2k3 PASS 支撑，S3 标 −2 部分可判。
  - (B) **重划 SPLIT_V10** 使 S3 层 holdout 可增（须人类批，改划分）。
  - (C) **大量补 S3 填层**（成本高；受 floor 结构限制，效率低）。

## 阶段 4 就绪清单（条件性：若人类接受 S3 −2 或后补 S3 至 ≥30）
- 第一代臂集 S0/S1/S2/S3 ready（S4 条件外：q 标签/成熟/删失/漂移，H 冻结）。
- S5 后置；停止规则 J_FROZEN S-R1..S-R6（只读）。
- 需新采集：q 标签注灾 + maturity + censoring + H 冻结 + 批次。
- ≠ 产品可用 / 九成 / causal；claim `model-conditional`。
