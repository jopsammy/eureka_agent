# G3 严格终判 W29（v6.10 + S3 holdout n=42；快照；严格 CB-2）· 非产品结论

> G3_status=**FAIL**；快照 sha=7287838395292af6（与 W28 一致）
> 证据：test_reports/f38/f38b_w29_g3_20261126T025114Z/w29_g3_strict.json

## 快照

- orig_sha=7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467
- snap_sha=7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467（=W28 72878383…，无版本变化）

## ③ 决策依赖臂（严格 holdout；CB-2）

- **S3 holdout**（n=42）：cov=0.6667 vs v6.10 0.6871 ⇒ **|Δ|=0.0204 ≤0.10 ⇒ PASS**
- **S2k3**：real 0.7241(n=58) vs fake v6.10 0.3620 ⇒ **|Δ|=0.3621 >0.10 ⇒ FAIL**（根因：fake canvas 短窗×k=3 vs real 长窗，结构差）
- **dense S2k1 = NOT_APPLICABLE(canvas_determined)—不计**（v6.10 dense 0.7607）。

## 四维四值 + 有效性

| 维 | 四值 | 依据 |
|---|---|---|
| distribution | **PASS** | holdout38 nw KS 0.0964 / 3-bin TVD 0.0741 |
| ranking | **PASS** | real S2k1=0.8750, S3(holdout)=0.6667, S2k3=0.7241, S0=0.1538 |
| effect | **FAIL** | CB-2 决策依赖臂：S3 holdout n=42 |Δ|=0.0204(PASS)；S2k3 |Δ|=0.3621(FAIL, real 0.7241 vs fake 0.3620)；dense S2k1=NOT_APPLICABLE |
| failure_mode | **PASS** | 6/6 fail-closed aligned (v6.10) |

- 有效性 **UNDECIDABLE**：holdout real trace(16 窗/42 step): oracle=0.6667 > random=0.5952 strict=False; oracle=0.6667 > S0=0.0476 strict=True

## n 表

| 维 | real_n | target | 值 |
|---|---|---|---|
| ① distribution | 38 | 30 |  |
| ② ranking | 42 | 30 |  |
| ③ S3 (holdout) | 42 | 30 | PASS |
| ③ S2k3 | 58 | 30 | FAIL |
| ③ dense S2k1 | - | 30 | NOT_APPLICABLE—不计 |
| ④ failure | 30 | 30 |  |
| validity (holdout) | 42 | 30 | UNDECIDABLE |

## 结论

- **G3 = FAIL**。

### 精确缺口 + 是否需人类改判据
- ③ S3(holdout): n=42/30, |Δ|=0.0204, verdict=PASS
- ③ S2k3: |Δ|=0.3621 >0.10 (real 0.7241 vs fake v6.10 0.3620) ⇒ FAIL；根因= fake canvas 短窗×k=3 vs real 长窗（结构差）
- 是否需人类改判据：S2k3 fake canvas 短窗 vs real 长窗 结构差是否属夹具能力边界（若属，则 S2k3 应标 NOT_MODELABLE/结构性，而非 CB-1 FAIL）；否则需 v6.11 使 fake canvas 长窗能承载 k=3 稀疏（1 批）。

