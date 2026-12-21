# G3 终判 W42（V9 + CB-7 + v6.12；S2k3 同画布 |Δ| 复算）· 非产品结论

> G3_status = **UNDECIDABLE（仅 S3 n_limited；S2k3 v6.12 已 PASS）**；快照 sha=`7287838395292af6…`（原件未改）。
> 证据：`test_reports/f38/f38b_w42_g3_20261127T002358Z/{w42_g3.json, fake_v612_s2k3_emit.json}`

## ① CB-7 弱认证
- real S2 V9-holdout n=47：**点 TVD=0.0563、MC p=0.5830 ⇒ PASS(weak)**。
- 登记：95% 上界 单 0.1840 / 双 0.2052；功效 power(47)=0.312 <0.8。

## ②③④ + validity
- ② ranking **UNDECIDABLE**。
- ③ **S2k3 v6.12 同画布 |Δ|=0.0000 ⇒ PASS**（real .7059 = fake v6.12 .7059；fake 18 点，v6.11 ref .0588）——复算确证。
- ③ S3 = **28 < 30 ⇒ UNDECIDABLE(n_limited 28/30，差 −2，ext3 TIMEOUT 471s 用尽)**；dense NOT_APPLICABLE。
- ④ failure_mode **PASS**（6/6 class-aligned）。
- validity CB-4 **PASS**（嵌套随机前缀 seed7；S0 分离；斜率 0.0253 CI[0.0192,0.0325]；canvas 133）。

## 四维四值
| 维 | 四值 | real_n/target |
|---|---|---|
| ① CB-7 | **PASS(weak)** | 47/30 |
| ② ranking | **UNDECIDABLE** | —/30 |
| ③ S3 | **UNDECIDABLE(n_limited 28/30)** | 28/30 |
| ③ S2k3 | **PASS(|Δ|0.0000)** | 34/30 |
| ④ failure | **PASS** | 30/30 |
| validity CB-4 | **PASS** | 133/30 |

## 结论 + 选项
- **G3 = UNDECIDABLE（仅 S3 n_limited 28/30，差 −2）**。S2k3 v6.12 同画布 .0000 PASS（真达成）；①/④/validity 均 PASS；唯一缺口 = S3 V9-holdout 28（差 2，ext3 用尽）。
- **选项**：
  - (A) 新豁免补 1–2 S3 case（减 turns/关重试以降 TIMEOUT 概率，≤480s 或回 5min）使 S3≥30 → 重判（若 ③ 全达标 ⇒ G3 通过·限定）。
  - (B) 接受 S3 structural n_limited(−2)：G3 由 ①+PASS(weak)/④/validity + S2k3 PASS 支撑，S3 −2。
- ≠ 产品可用 / 九成 / causal；claim `model-conditional`。
