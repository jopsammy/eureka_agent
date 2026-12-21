# G3 进度 W34（SPLIT_V9 四维 + CB-4；进度非终判）

> g3_status_progress=**UNDECIDABLE**；SPLIT_V9 body_sha=c6d18c52…；快照 sha=7287838395292af6
> 证据：test_reports/f38/f38b_w34_g3_20261126T143444Z/w34_g3_progress.json

## ① 同臂（V9-holdout S2）

- V9-holdout S2 臂 **n=24/82（差 58）⇒ UNDECIDABLE(n_limited: 24/82)**；n_writes 3-bin TVD=0.0891（参考）

## ②③④ + validity（V9-holdout）

- ② ranking：S2dense=0.8630(n=73); S3=0.6429(n=14); S2k3 未纳入; S0 trace 0灾难 ⇒ 排序不可判 ⇒ **UNDECIDABLE**
- ③ S3：n=14 |Δ|=0.044945 ⇒ **UNDECIDABLE(n_limited 14/30)**；S2k3 ⇒ **UNDECIDABLE(S2k3 未纳入 V9 语料; V9-holdout S2k3=0)**；dense NOT_APPLICABLE
- ④ failure：**PASS**（6/6 fail-closed class-aligned (v6.11)；注：B2 注入按 V8 holdout，未按 V9-holdout 逐窗重注 → 类级 6/6（窗级 n_limited 注明））

## validity CB-4（V9-holdout S2 canvas；嵌套随机前缀 seed7）

| k | 密度比 | coverage d1 | Wilson |
|---|---|---|---|
| 1 | 0.083 | 0.4658 | 0.3559-0.579 |
| 2 | 0.167 | 0.7397 | 0.6289-0.8266 |
| 3 | 0.25 | 0.7534 | 0.6436-0.838 |
| 4 | 0.333 | 0.7945 | 0.6883-0.8713 |
| 5 | 0.417 | 0.8082 | 0.7034-0.8822 |
| 6 | 0.5 | 0.8356 | 0.7343-0.9034 |
| 7 | 0.583 | 0.8356 | 0.7343-0.9034 |
| 8 | 0.667 | 0.8356 | 0.7343-0.9034 |
| 9 | 0.75 | 0.8356 | 0.7343-0.9034 |
| 10 | 0.833 | 0.8493 | 0.75-0.9137 |
| 11 | 0.917 | 0.8493 | 0.75-0.9137 |
| 12 | 1.0 | 0.863 | 0.7659-0.9239 |

- S0 0.1644 UB 0.2657 vs full 0.863 LB 0.7659 ⇒ S0分离=True
- 斜率=0.022079 bootstrap CI=[0.015136, 0.030127] 斜率>0&CI>0=True；canvas 灾点=73
- **CB-4 validity = PASS**

## 四维四值

| 维 | 四值 | 依据 |
|---|---|---|
| distribution | **UNDECIDABLE(n_limited: 24/82)** | V9-holdout S2 n=24/82；n_writes 3-bin TVD=0.0891（参考）gen {'0': 0.5692, '1-2': 0.0615, '3+': 0.3692} vs hold {'0': 0.5, '1-2': 0.0417, '3+': 0.4583} |
| ranking | **UNDECIDABLE** | S2dense=0.8630(n=73); S3=0.6429(n=14); S2k3 未纳入; S0 trace 0灾难 ⇒ 排序不可判 |
| effect | **UNDECIDABLE** | S3 V9-holdout n=14 |Δ|=0.044945 UNDECIDABLE(n_limited 14/30)；S2k3 UNDECIDABLE(S2k3 未纳入 V9 语料; V9-holdout S2k3=0)；dense NOT_APPLICABLE |
| failure_mode | **PASS** | 6/6 fail-closed class-aligned (v6.11)；注：B2 注入按 V8 holdout，未按 V9-holdout 逐窗重注 → 类级 6/6（窗级 n_limited 注明） |

## 剩余采集清单

- ① S2 holdout 24→82：差 58 灾点 ⇒ 采 S2 dense ≈按 V9 可复现规则每采 S2 窗约 45% 落 holdout；需新增 S2 holdout 灾点 58 ⇒ 采 S2 dense 窗约 ceil(58/0.45)=129 窗，约 11~17 批（每批~8-12 窗/150-260s）
- ②③ S2k3：V9 未纳入 S2k3 ⇒ 需扩展 V9 语料 + 采 S2k3 至 holdout≥30：S2k3 臂 trace 需纳入 V9 语料（扩展 input_windows + 重跑 SPLIT_V9）再采 S2k3 窗使其 holdout 灾点≥30；约 ceil(30/0.45)=67 S2k3 窗，~6 批
- 新窗归属：新窗按 V9 规则：(arm,empty_class) 层内 sha256(salt|window_key) 排序取前 floor(0.45N) 为 holdout；salt=SPLIT_V9_SALT_f38b_20261126（可复现，W34-A 自证 110/110）
