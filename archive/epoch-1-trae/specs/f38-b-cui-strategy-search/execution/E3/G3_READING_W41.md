# G3 终判 W41（V9 + CB-7；fake S2k3 同画布离线 emit）· 非产品结论

> G3_status = **FAIL**（③ S2k3 同画布 FAIL）；快照 sha = `7287838395292af6…`（原件未改）。
> 证据：`test_reports/f38/f38b_w41_g3_20261127T000000Z/{w41_g3.json, fake_s2k3_emit.json}`

## ① CB-7 弱认证
- real S2 V9-holdout n=47：**点 TVD=0.0563（≤0.10）、MC p=0.5830（≥0.05）⇒ PASS(weak)**。
- 逐字登记：95% 上界 单侧 0.1840 / 双侧 0.2052；功效 power(47)=0.312 <0.8（n=47<n_power=150）。

## ②③④ + validity
- ② ranking **UNDECIDABLE**。
- ③ S3 = **28 < 30 ⇒ UNDECIDABLE(n_limited 28/30，差 −2，ext2 用尽)**。
- ③ S2k3（权威 holdout 33 窗/36 灾点）**同画布离线 emit**（F610.s2_k3_checkpoints every-3rd; F64.coverage_for d=1）：
  - real_cov d1 = **0.7059**（real cps 34）；fake s2_k3 仅 emit **2 点**（短窗<3 步不 emit）→ fake_cov = **0.0588**；
  - **|Δ| = 0.6471 > 0.10 ⇒ S2k3 FAIL**（诊断：real 窗短≈1.1 写/窗，fake「每3写1点、<3步不 emit」几乎不发射 → 机制/画布不匹配）；
  - 参考（非同画布）：fixture v6.11 emergent .6685 vs real .7059 → |Δ|0.0374（近 PASS，但非「同画布」）。
- ④ failure_mode **PASS**（6/6 class-aligned；B2 按 V8）。
- validity CB-4 **PASS**（嵌套随机前缀 seed7；S0 分离；斜率 0.0253 CI[0.0192,0.0325]；canvas 133）。

## 四维四值
| 维 | 四值 | real_n/target |
|---|---|---|
| ① CB-7 | **PASS(weak)** | 47/30 |
| ② ranking | **UNDECIDABLE** | —/30 |
| ③ S3 | **UNDECIDABLE(n_limited 28/30)** | 28/30 |
| ③ S2k3 | **FAIL(同画布 |Δ|0.6471)** | 34/30 |
| ④ failure | **PASS** | 30/30 |
| validity CB-4 | **PASS** | 133/30 |

## 结论 + ③ 单臂判定 + 选项
- **G3 = FAIL**：③ S2k3 同画布 |Δ|=0.6471 >0.10（根因=fake S2k3 短窗 emit-none，非真实数据缺口）。**③ 单臂(S3) 不足以支撑 G3**（S3 自身 28/30 n_limited + S2k3 同画布 FAIL）。
- **选项**：
  1. 修 fake S2k3 臂使短窗(1-2 写)也 emit（min(k,n) 或每窗 1 点），重算同画布 |Δ|（1 批，不采集）；
  2. caliber 裁定：S2k3 以 cross-canvas emergent .6685（|Δ|0.0374）判 PASS(weak)，须显式接受非同画布；
  3. S3 新豁免补 1 case 或接受 S3 structural n_limited(−2)。
- ≠ 产品可用 / 九成 / causal；claim `model-conditional`。
