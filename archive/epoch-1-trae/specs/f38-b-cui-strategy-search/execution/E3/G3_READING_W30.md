# G3 严格终判 W30（v6.11 + S3 holdout n=54；快照；严格 CB-2）· 非产品结论

> G3_status=**FAIL**；快照 sha=7287838395292af6（与 W29 一致）
> 证据：test_reports/f38/f38b_w30_g3_20261126T122550Z/w30_g3_strict.json

## 快照

- orig_sha=7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467
- snap_sha=7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467（=W29 72878383…，无版本变化）

## ③ 决策依赖臂（严格 holdout；CB-2）

- **S3 holdout**（n=54）：cov=0.6667 vs v6.11 0.6878 ⇒ **|Δ|=0.0211 ≤0.10 ⇒ PASS**
- **S2k3**：real 0.7241(n=58) vs v6.11 0.6685 ⇒ **|Δ|=0.0556 ≤0.10 ⇒ PASS**
- **dense S2k1 = NOT_APPLICABLE(canvas_determined)—不计**（v6.11 dense 0.8923）。

## 四维四值 + 有效性

| 维 | 四值 | 依据 |
|---|---|---|
| distribution | **FAIL** | holdout38 nw KS 0.2113 / 3-bin TVD 0.2279 |
| ranking | **PASS** | real S2k1=0.8750, S3(holdout)=0.6667, S2k3=0.7241, S0=0.1538 |
| effect | **PASS** | CB-2：S3 holdout n=54 |Δ|=0.0211(PASS)；S2k3 |Δ|=0.0556(PASS, real 0.7241 vs v6.11 0.6685)；dense NOT_APPLICABLE |
| failure_mode | **PASS** | 6/6 fail-closed aligned (v6.11) |

- 有效性 **UNDECIDABLE**：holdout real trace(21 窗/54 dis): oracle=0.6667 > random=0.6111 Δ=0.0556 CI=[0.0, 0.12963] strict=False (discordant +3/-0); oracle=0.6667 > S0=0.0741 strict=True

## n 表

| 维 | real_n | target | 值 |
|---|---|---|---|
| ① distribution | 38 | 30 |  |
| ② ranking | 54 | 30 |  |
| ③ S3 (holdout) | 54 | 30 | PASS |
| ③ S2k3 | 58 | 30 | PASS |
| ③ dense S2k1 | - | 30 | NOT_APPLICABLE—不计 |
| ④ failure | 30 | 30 |  |
| validity (holdout) | 54 | 30 | UNDECIDABLE |

## 结论

- **G3 = FAIL**。

### ① 分布权衡（v6.11 窗长修 vs n_writes 保真）
- v6.11 只改窗长（对齐 calib S2-arm 窗长 → gen nw 偶数 2/4/6/18）；对 holdout38(全臂,含 1/5/12) 的 n_writes 3-bin 分布 KS 0.2113/TVD 0.2279 ⇒ ① FAIL。v6.10 为 KS .0964/TVD .0741 PASS。**权衡：v6.11 修好 ③(S3/S2k3 PASS) 但打坏 ①(n_writes 分布)** —— ① calib（gen 对齐 S2-arm 窗长 vs holdout38 全臂）是否属结构/口径问题需人类裁定。
- **是否需人类改判据**：① calib（gen 对齐 S2-arm 窗长 vs holdout38 全臂）是否属结构/口径问题；或需 v6.12 在保 S2k3 的同时恢复 n_writes 分布（1 批）。

### 有效性 UNDECIDABLE（③ S3/S2k3 已 PASS，v6.11 窗长修）— 选项
- (a) 定向补 discordant 窗（oracle 命中 random 未中：当前 +3 个）；补足使 CI 下界>0 → 重算 validity
- (b) 人类裁定 validity 以 oracle>S0 strict 为准（弃 oracle>random strict；须显式）
- (c) 判结构性 UNDECIDABLE（validity 属 holdout 样本量/结构边界，非产品红绿）

