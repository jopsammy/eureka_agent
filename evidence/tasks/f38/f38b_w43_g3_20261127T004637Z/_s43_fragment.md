
---

## §43 G3 终判 W43（V9 + CB-7 + v6.12；纯离线；非产品结论）

> 门结论，非产品结论；claim=model-conditional；**G3_status=UNDECIDABLE（仅 S3 n_limited 28/30；S2k3 v6.12 已 PASS）**。

### 43.1 快照 + 数据
- 快照 sha=`7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467`（原件未改）；fixture_v6_12 `14e8d026…`。
- S2 V9-holdout n=47；S3=28（ext4 用尽，差−2）；S2k3 v6.12 同画布 |Δ|0.0000 PASS。

### 43.2 四维四值
| 维 | 四值 | 依据 |
|---|---|---|
| ① CB-7 | **PASS(weak)** | TVD 0.0563、p 0.5830；登记 95%上界 .1840、功效 .312 |
| ② ranking | **UNDECIDABLE** | S3 不足、S0 0 灾点 |
| ③ S3 | **UNDECIDABLE(n_limited 28/30)** | 差−2，ext4 用尽 |
| ③ S2k3 | **PASS(|Δ|0.0000)** | v6.12 同画布 real=fake .7059（复算确证；18 点 vs v6.11 2 点） |
| ④ failure_mode | **PASS** | 6/6 class-aligned |
| validity（CB-4） | **PASS** | 嵌套随机前缀 seed7；S0 分离；斜率 0.0253 CI[0.0192,0.0325]（canvas 133） |

### 43.3 S3 结构诊断（ext4 用尽）
- ext4 两例未增 holdout：**f3a FAIL（窗号差一）**、**g5a PASS 但 V9 层内 floor(0.45×2)=0 ⇒ holdout +0**。
- 根因：S3（k3 sparse）每案非空窗少 ⇒ `(S3,nonempty)` 层小 ⇒ floor(0.45N) 常为 0 ⇒ 常规补采难线性增 holdout（结构性）。

### 43.4 结论 + 选项 + 阶段 4
- **G3 = UNDECIDABLE（仅 S3 n_limited −2；S2k3 v6.12 PASS；①/④/validity PASS）**。
- **选项**：(A) 接受 S3 structural n_limited(−2)（G3 由 ①/②部分/④/validity/S2k3 支撑）；(B) 重划 SPLIT_V10 使 S3 holdout 可增（人类批）；(C) 大量补 S3 填层（成本高、受 floor 限制）。
- **阶段 4 就绪清单（条件性：若接受 S3 −2 或后补 S3≥30）**：第一代臂集 S0/S1/S2/S3 ready；S4 条件外（q 标签/成熟/删失/漂移，H 冻结）；S5 后置；J_FROZEN S-R1..S-R6（只读）；需新采集 q 标签注灾 + maturity + censoring + H 冻结 + 批次。
- 证据：`test_reports/f38/f38b_w43_g3_20261127T004637Z/{w43_g3.json, fake_v612_s2k3_emit.json}`；一页 `execution/E3/G3_READING_W43.md`。
