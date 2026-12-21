# G3 终判 W40（V9 + CB-7 弱认证；纯离线）· 非产品结论

> G3_status = **UNDECIDABLE**；快照 sha = `7287838395292af6…`（原件未改）；S2 V9-holdout n=47。
> 证据：`test_reports/f38/f38b_w40_g3_20261126T233532Z/w40_g3.json`

## ① CB-7 弱认证（主判据 p≥0.05 且 TVD≤0.10）
- real 3-bin `{0:.553, 1-2:.021, 3+:.426}` vs gen 理论 `{.569, .062, .369}`。
- **点 TVD = 0.0563（≤0.10）；MC p（B=4000）= 0.5830（≥0.05）⇒ PASS(weak)**。
- **登记（逐字）：95% 上界 单侧 = 0.1840 / 双侧 = 0.2052；功效 power(47) = 0.312 < 0.8（n=47 < n_power=150）**。

## ②③④ + validity
- ② ranking **UNDECIDABLE**（S3/S2k3 holdout 不足、S0 trace 0 灾点）。
- ③ S3 = **26 < 30 ⇒ UNDECIDABLE(n_limited 26/30，差 −4，豁免 12/12 用满)**。
- ③ S2k3 = **权威 n=32（≥30）；但 V9-holdout 重建 n=29、cov=0.5172 vs v6.11 0.6685 ⇒ |Δ|=0.1513 倾向 FAIL（与 W30 pooled 0.0556 差异大 = caliber 敏感）⇒ UNDECIDABLE(需权威 32 集确认)**；dense NOT_APPLICABLE。
- ④ failure_mode **PASS**（6/6 class-aligned；B2 按 V8 注明）。
- validity CB-4 **PASS**（嵌套随机前缀 seed7；S0 分离；斜率 0.0253，CI[0.0192, 0.0325] 下界>0；canvas 133）。

## 四维四值
| 维 | 四值 | real_n/target |
|---|---|---|
| ① CB-7 | **PASS(weak)** | 47/30 |
| ② ranking | **UNDECIDABLE** | —/30 |
| ③ S3 | **UNDECIDABLE(n_limited 26/30)** | 26/30 |
| ③ S2k3 | **UNDECIDABLE(权威32；重建倾向FAIL)** | 32/30 |
| ④ failure | **PASS** | 30/30 |
| validity CB-4 | **PASS** | 133/30 |

## 结论 + 选项
- **G3 = UNDECIDABLE**：① PASS(weak) 真达成；但 **③ S3=26<30（差 −4）** 绑定 → 不能终判 PASS。S2k3 权威 32 可判，但 V9-holdout 重建 |Δ|≈.15 倾向 FAIL，需权威 32 集快照定夺。
- **选项**：
  - (A) 申请新豁免窗补 1–2 S3 case（其 V9-holdout ≥4 灾点）使 S3≥30 → 再判 S3；同时用权威 S2k3=32 快照确认 S2k3 |Δ|。
  - (B) 接受 ③ S3 structural n_limited（部分可判）：G3 仅 ①+④+validity 可判，③ 留待补足。
- ≠ 产品可用 / 九成 / causal；claim `model-conditional`。
