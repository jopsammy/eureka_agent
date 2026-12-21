# G3 终判 W28（严格 holdout-limited ③；快照估计器）· 非产品结论

> G3_status=**UNDECIDABLE**；估计器快照 sha=7287838395292af6（与 W27 一致）
> 证据：test_reports/f38/f38b_w28_g3_20261126T022306Z/w28_g3_strict.json

## B · 估计器快照

- orig_sha=7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467
- snap_sha=7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467（原件未改，与 W27 版本一致）

## C · 严格 holdout-limited ③

- **S3**：holdout 有 real 7/17 窗、灾点 n=14/30 ⇒ **UNDECIDABLE(n_limited: 14/30)**；holdout-limited cov=0.5714 vs v6.9 0.6871（|Δ| 仅参考 0.1157）；全语料 cov=0.6909(n=55). **W27 的 S3 PASS 用全语料 n=55，严格 holdout 下退回 n_limited**。
- **S2k3**：real 49 窗/58 灾点 judgeable（cov=0.7241, Wilson_lb=0.5980）；**fake v6.9 S2@k3 未产出**（v6.9 只产 S2 dense/S3）⇒ **UNDECIDABLE**；dense S2 0.7607 不作替代。
- dense S2k1=NOT_APPLICABLE(canvas_determined)—不计。

## n 表（real/fake/target）

| 维 | real_n | target | 值 |
|---|---|---|---|
| ① distribution | 38 | 30 |  |
| ② ranking | 55 | 30 |  |
| ③ S3 (holdout-limited) | 14 | 30 | UNDECIDABLE(n_limited: 14/30) |
| ③ S2k3 (pooled) | 58 | 30 | UNDECIDABLE(fake S2@k3 未产出) |
| ④ failure | 30 | 30 |  |
| validity (holdout) | 0 | 30 | UNDECIDABLE(n_limited holdout) |

## D · 四维四值 + 有效性

| 维 | 四值 | 依据 |
|---|---|---|
| distribution | **PASS** | holdout38 nw KS 0.0964 / 3-bin TVD 0.0741 |
| ranking | **UNDECIDABLE** | real S2k1>S3>=S2k3>S0 方向(全语料)；严格 holdout S3 n=14 小 |
| effect | **UNDECIDABLE** | 严格 holdout：S3 UNDECIDABLE(n_limited: 14/30) (|Δ|_ref=0.1157, n=14/30)；S2k3 UNDECIDABLE |
| failure_mode | **PASS** | 6/6 fail-closed aligned (v6.9) |

- 有效性 **UNDECIDABLE**：需补采集(holdout-limited)：oracle/random/S0 需 holdout 完整 real S2 画布（holdout S2k1 仅 11/11 有 real）；全语料 validity=PASS 仅参考

## 结论 + 精确缺口

- **G3 = UNDECIDABLE**：严格 holdout-limited 下 ③ S3 n=14/30（n_limited）；S2k3 fake 未产出。**W27 S3 PASS 为全语料口径，非严格 holdout**。
- ③ S3：严格 holdout-limited n=14/30（差 16 灾点）⇒ 需补采 S3 holdout 缺失窗 real step traces（holdout S3 10/17 缺；约补采 ~8 窗 ~1 批）
- ③ S2k3：fake v6.9 S2@k3 未产出 ⇒ 需 fixture v6.9+ 增加 sparse S2@k3 arm（1 批）；real W28 49/58 judgeable 但 holdout S2k3 real=0 窗（缺）
- validity：holdout real oracle/random/S0 需完整 holdout real S2 画布（需补采集 ~1 批）
- 合计：约 2–3 批（S3 holdout 补采 + fake S2@k3 arm + holdout validity），预计 ~1–2h；或人类接受以全语料 S3 PASS（W27）为准、放宽 holdout 限定。

