# G3 W35（V9 + CB-5；S2k3 纳入 V9）· 门结论，非产品结论

> G3_status=**UNDECIDABLE**；快照 sha=7287838395292af6；S2 V9-holdout n=40
> 证据：test_reports/f38/f38b_w35_g3_20261126T173648Z/w35_g3.json

## ① CB-5 单样本 GOF（real vs gen 理论 p，不抽 fake）

- real V9-holdout S2 n=40（3-bin {'0': 0.575, '1-2': 0.025, '3+': 0.4} vs gen 理论 {'0': 0.5692, '1-2': 0.0615, '3+': 0.3692}）
- **TVD=0.036538；bootstrap(real-only,B=2000) 95%CI=[0.011538,0.180769]**
- **判定：UNDECIDABLE(CI_straddles_0.10)**（CI上界 0.180769 vs 0.10；n_min=38）

## ②③④ + validity

- ② S2dense=0.8544(n=103); S3=0.6429(n=14); S2k3 V9-holdout期=22; S0 trace 0灾点 ⇒ 排序不可判 ⇒ **UNDECIDABLE**
- ③ S3 V9-holdout n=14 |Δ|=0.044945 ⇒ **UNDECIDABLE(n_limited 14/30)**
- ③ S2k3 纳入 V9：holdout 窗=11 灾点=22 ⇒ **UNDECIDABLE(n_limited 22/30)**
- ④ PASS（6/6 fail-closed class-aligned (v6.11)；B2 注入按 V8，未逐窗 V9 重注，注明）

## validity CB-4（V9-holdout S2 canvas；嵌套随机前缀 seed7）

| k | coverage d1 | Wilson |
|---|---|---|
| 1 | 0.4951 | 0.4005-0.5901 |
| 2 | 0.6408 | 0.5446-0.7268 |
| 3 | 0.7184 | 0.6249-0.7962 |
| 4 | 0.7767 | 0.6872-0.8463 |
| 5 | 0.7961 | 0.7083-0.8626 |
| 6 | 0.8252 | 0.7406-0.8865 |
| 7 | 0.8544 | 0.7735-0.9097 |
| 8 | 0.8544 | 0.7735-0.9097 |
| 9 | 0.8544 | 0.7735-0.9097 |
| 10 | 0.8544 | 0.7735-0.9097 |
| 11 | 0.8544 | 0.7735-0.9097 |
| 12 | 0.8544 | 0.7735-0.9097 |

- S0 0.1165 UB 0.1927 < full LB 0.7735 = True；斜率=0.02594 CI=[0.018942, 0.033709] >0=True；canvas=103
- **CB-4 validity = PASS**

## 四维四值

| 维 | 四值 |
|---|---|
| distribution | **UNDECIDABLE(CI_straddles_0.10)** |
| ranking | **UNDECIDABLE** |
| effect | **UNDECIDABLE** |
| failure_mode | **PASS** |


### 精确缺口
- CB-5 单样本 GOF: real n=40 vs p_gen={'0': 0.5692, '1-2': 0.0615, '3+': 0.3692}; TVD=0.0365; bootstrap CI=[0.0115,0.1808]; n_min=38
- S2dense=0.8544(n=103); S3=0.6429(n=14); S2k3 V9-holdout期=22; S0 trace 0灾点 ⇒ 排序不可判
- S3 V9-holdout n=14 |Δ|=0.044945 UNDECIDABLE(n_limited 14/30); S2k3 V9-holdout 灾点=22 UNDECIDABLE(n_limited 22/30); dense NOT_APPLICABLE

