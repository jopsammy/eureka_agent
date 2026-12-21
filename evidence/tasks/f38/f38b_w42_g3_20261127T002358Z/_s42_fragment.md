
---

## §42 G3 终判 W42（V9 + CB-7 + v6.12；S2k3 同画布 |Δ| 复算；非产品结论）

> 门结论，非产品结论；claim=model-conditional；**G3_status=UNDECIDABLE（仅 S3 n_limited；S2k3 v6.12 已 PASS）**。

### 42.1 快照 + fixture
- 快照 sha=`7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467`（原件未改）。
- fixture_v6_12 sha=`14e8d026de15d259…`；PREREG `96513427…`（supersede v6.11 `8aabfb24`）。
- S2 V9-holdout n=47；S3=28（ext3 用尽，差−2）；S2k3 权威 33 窗/36 灾点。

### 42.2 ① CB-7 弱认证
- real n=47，3-bin vs gen 理论；**点 TVD=0.0563、MC p=0.5830 ⇒ PASS(weak)**；登记 95% 上界 单 .1840/双 .2052、功效 .312<0.8。

### 42.3 ③ S2k3 v6.12 同画布复算（确证 .0000）
- v6.12 `s2_k3_checkpoints_v612`（每窗 m=max(1,ceil(n/k)) 等分中心，短窗首步）在 real V9-holdout 33 窗画布 emit → **18 点**（v6.11 every-3rd 仅 2 点）。
- real_cov d1=**0.7059**；fake v6.12 cov=**0.7059**；**|Δ|=0.0000 ≤0.10 ⇒ S2k3 PASS**（复算确证；v6.11 同画布 ref .0588）。
- S3=28<30 ⇒ **UNDECIDABLE(n_limited 28/30，差−2，ext3 用尽)**；dense NOT_APPLICABLE。

### 42.4 四维四值
| 维 | 四值 | 依据 |
|---|---|---|
| ① CB-7 | **PASS(weak)** | TVD 0.0563、p 0.5830；登记 .1840、功效 .312 |
| ② ranking | **UNDECIDABLE** | S3 不足/S0 0 灾点 |
| ③ S3 | **UNDECIDABLE(n_limited 28/30)** | 差 −2，ext3 用尽 |
| ③ S2k3 | **PASS(|Δ|0.0000)** | v6.12 同画布 real=fake .7059 |
| ④ failure_mode | **PASS** | 6/6 class-aligned |
| validity（CB-4） | **PASS** | 嵌套随机前缀 seed7；S0 分离；斜率 0.0253 CI[0.0192,0.0325]（canvas 133） |

### 42.5 结论 + 选项
- **G3 = UNDECIDABLE（仅 S3 n_limited 28/30，差 −2）**：S2k3 v6.12 同画布 .0000 PASS（真达成）；① PASS(weak)、④、validity 均 PASS；唯一缺口 = S3 V9-holdout 28（差 2，ext3 TIMEOUT 471s 用尽）。
- **选项**：(A) 新豁免补 1–2 S3 case（减 turns/关重试以降 TIMEOUT 概率，≤480s 或回 5min）使 S3≥30 → 重判（③ 全达标则 G3 通过·限定）；(B) 接受 S3 structural n_limited(−2)：G3 由 ①+PASS(weak)/④/validity + S2k3 PASS 支撑。
- 证据：`test_reports/f38/f38b_w42_g3_20261127T002358Z/{w42_g3.json, fake_v612_s2k3_emit.json}`；一页 `execution/E3/G3_READING_W42.md`。
