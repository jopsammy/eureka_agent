
---

## §41 G3 终判 W41（V9 + CB-7；fake S2k3 同画布离线 emit；非产品结论）

> 门结论，非产品结论；claim=model-conditional；**G3_status=FAIL**（③ S2k3 同画布 FAIL）。

### 41.1 快照 + 数据
- 快照 sha=`7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467`（原件未改）。
- S2 V9-holdout n=47；**S3=28（ext2 用尽，差 −2）；S2k3 权威 holdout=33 窗/36 灾点**。

### 41.2 ① CB-7 弱认证
- real n=47，3-bin vs gen 理论；**点 TVD=0.0563、MC p=0.5830 ⇒ PASS(weak)**；逐字登记 95% 上界 单 .1840/双 .2052、功效 .312<0.8。

### 41.3 ③ fake S2k3 同画布离线 emit（fixture_v6_10.s2_k3_checkpoints + fixture_v6_4.coverage_for）
- **同画布** = 在 real V9-holdout S2k3 33 窗（写步 seqs）+ 同 per-write-step fault + 同 §4.1 d=1。
- real cps=34 → real_cov d1=**0.7059**；fake s2_k3（every 3rd，<3 步不 emit）**仅 emit 2 点 → fake_cov=0.0588**；**|Δ|=0.6471 >0.10 ⇒ S2k3 FAIL**。
- 诊断：real V9-holdout S2k3 窗短（36 灾点/33 窗≈1.1 写/窗），fake「每 3 写 1 点、<3 步不 emit」在短窗几乎不发射 → 机制/画布不匹配（非调参可解，需 fake 短窗采样对齐或 caliber 裁定）。
- 参考（非同画布）：fixture v6.11 emergent（gen 长窗）S2@k3 .6685 vs real .7059 → |Δ|0.0374（近 PASS，但非「同画布」，仅供参照）。

### 41.4 四维四值
| 维 | 四值 | 依据 |
|---|---|---|
| ① CB-7 | **PASS(weak)** | TVD 0.0563、p 0.5830；登记 95%上界 .1840、功效 .312 |
| ② ranking | **UNDECIDABLE** | S3/S2k3 不足、S0 0 灾点 |
| ③ S3 | **UNDECIDABLE(n_limited 28/30)** | 差 −2，ext2 用尽 |
| ③ S2k3 | **FAIL(同画布 |Δ|0.6471)** | fake .0588 vs real .7059；fake 仅 emit 2 点 |
| ④ failure_mode | **PASS** | 6/6 class-aligned（B2 按 V8） |
| validity（CB-4） | **PASS** | 嵌套随机前缀 seed7；S0 分离；斜率 0.0253 CI[0.0192,0.0325]（canvas 133） |

### 41.5 结论 + ③ 单臂判定 + 选项
- **G3 = FAIL**：③ S2k3 同画布 |Δ|=0.6471 >0.10 ⇒ FAIL（根因=fake S2k3 短窗 emit-none，非真实数据缺口）。**③ 单臂(S3) 不足以支撑 G3**：S3 本身 n_limited(28/30,−2)，且 S2k3 同画布 FAIL。
- **选项**：(1) 修 fake S2k3 臂使短窗(1-2 写)也 emit（min(k,n) 或每窗 1 点），重算同画布 |Δ|（1 批，不采集）；(2) caliber 裁定：S2k3 以 cross-canvas emergent .6685（|Δ|0.0374）判 PASS(weak)，须显式接受非同画布；(3) S3 新豁免补 1 case 或接受 S3 structural n_limited(−2)。
- 证据：`test_reports/f38/f38b_w41_g3_20261127T000000Z/{w41_g3.json, fake_s2k3_emit.json}`；一页 `execution/E3/G3_READING_W41.md`。
