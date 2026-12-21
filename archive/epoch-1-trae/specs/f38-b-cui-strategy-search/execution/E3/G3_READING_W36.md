# G3 W36（V9 + CB-6 单样本 GOF p 值 + n_power；纯离线）· 非产品结论

> G3_status=**UNDECIDABLE**；快照 sha=7287838395292af6；S2 V9-holdout n=40
> 证据：test_reports/f38/f38b_w36_g3_20261126T180601Z/w36_g3.json

## ① CB-6 单样本 GOF（real vs gen 理论 p；MC p 值 + n_power 真模拟）

- real n=40：3-bin 经验 {'0': 0.575, '1-2': 0.025, '3+': 0.4} vs gen 理论 {'0': 0.5692, '1-2': 0.0615, '3+': 0.3692}
- **点 TVD=0.036538；蒙特卡洛 H0 单侧 p（B=4000）=0.8345**
- **n_power（H1 TVD=0.10, power≥0.8 最小 n）= 150**；power 曲线 {40: 0.336, 50: 0.344, 60: 0.449, 70: 0.458, 80: 0.549, 100: 0.655, 120: 0.746, 150: 0.843, 180: 0.885, 220: 0.955, 260: 0.98, 300: 0.996, 350: 1.0, 400: 1.0}
- 判定：n=40 vs n_power=150 ⇒ **UNDECIDABLE(n_limited: 40/150)**

## ②③④ + validity

- ② UNDECIDABLE（S2dense=0.8544(n=103); S3 n=14; S2k3 n=22; S0 trace 0 ⇒ 排序不可判）
- ③ S3 n=14⇒**UNDECIDABLE(n_limited 14/30)**；S2k3 n=22⇒**UNDECIDABLE(n_limited 22/30)**；**W36-B BLOCKED（共享桥崩，gn004-f702-faceE-20261126-02）未补**
- ④ PASS（6/6 class-aligned (v6.11)；B2 注入按 V8，未逐窗 V9 重注，注明）

## validity CB-4（V9-holdout S2 canvas；嵌套随机前缀 seed7）

- S0 0.1165 UB 0.1927 < full LB 0.7735 = True；斜率=0.02594 CI=[0.018942, 0.033709] >0=True；canvas=103
- **CB-4 validity = PASS**

## 四维四值

| 维 | 四值 |
|---|---|
| distribution | **UNDECIDABLE(n_limited: 40/150)** |
| ranking | **UNDECIDABLE** |
| effect | **UNDECIDABLE** |
| failure_mode | **PASS** |


### 精确缺口（含 B BLOCKED）
- CB-6 GOF: n=40, TVD点=0.0365, MC p=0.8345, n_power=150 ⇒ UNDECIDABLE(n_limited: 40/150) (p_gen理论, 不抽fake; n 功效)
- S2dense=0.8544(n=103); S3 n=14; S2k3 n=22; S0 trace 0 ⇒ 排序不可判
- S3 n=14 UNDECIDABLE(n_limited 14/30); S2k3 n=22 UNDECIDABLE(n_limited 22/30); dense NOT_APPLICABLE；**W36-B BLOCKED（共享桥崩 SubmissionStoreError gn004-f702-faceE-20261126-02，非本支线）未补**
- ③ 阻塞于 W36-B BLOCKED（共享桥崩），S3=14/S2k3=22 需补采至 ≥30 后重判

