# G3 重判 W26（fixture v6.8 emergent S3；③ 决策依赖臂）· 非产品结论

> product_conclusion=**NOT_RUN**；G3_status=**FAIL**；候选通过=False；**停止迭代=True**
> 证据：test_reports/f38/f38b_w26_g3_20261125T174652Z/w26_g3_rejudge.json

## C · ③ 决策依赖臂（CB-2）

- **S3**：real d1=0.6909(n=55)/0.6897(W26) vs v6.8 emergent d1=0.5357 ⇒ **|Δ|=0.1552/0.1540 >0.10 ⇒ FAIL**（n real 55 / v6.8 / target 30）
- **S2k3**：**UNDECIDABLE**（holdout_real=0）；全语料 real 0.6316 vs v6.8 S2 0.5714 ⇒ CB-1=0.0602（仅供参考，holdout 专证需补采 ≤1 批）
- dense **S2k1 = NOT_APPLICABLE(canvas_determined)**（CB-2）。
- 防退化：real(counted∧verified) vs fake v6.8 emergent distinct; independent checkpoints

## n 表（real/fake/target）

| 维 | real_n | fake_n | target | 值 |
|---|---|---|---|---|
| ① distribution | 38 | 130 | 30 |  |
| ② ranking | 55 | v6.8 | 30 |  |
| ③ S3 | 55 | v6.8 emergent | 30 | FAIL(|Δ|=0.1552) |
| ③ S2k3 | 38 | v6.8 S2 | 30 | UNDECIDABLE(holdout_real=0) |
| ④ failure | 30 | 30 | 30 |  |
| validity | 182 | n/a | 30 |  |

## D · 四维四值 + 有效性

| 维 | 四值 | 依据 |
|---|---|---|
| distribution | **PASS** | §4.4.1 holdout38: n_writes KS D=0.0964, 3-bin TVD=0.0741 ⇒ PASS |
| ranking | **PASS** | real S2k1>S3>=S2k3>S0 方向一致 |
| effect | **FAIL** | CB-2 决策依赖臂：S3 real=0.6909(n=55)/0.6897(W26) vs v6.8=0.5357 ⇒ |Δ|=0.1552/0.1540 一致 >0.10 ⇒ FAIL；机制对齐仅 +0.0179（v6.7 0.5179→v6.8 0.5357，|Δ| 收缩 0.0179）；S2k3 holdout_real=0 ⇒ UNDECIDABLE；dense S2k1=NOT_APPLICABLE(canvas_determined) |
| failure_mode | **PASS** | 6/6 fail-closed aligned (v6.8, B2) |

- 有效性 **PASS**：oracle>random strict=True (Δ=0.1099 CI=[0.065934, 0.159341]); oracle>S0 strict=True (S0 window_close cov=0.1538 n=182)

## FAIL 声明 + 根因证据 + 停止迭代

- **夹具对齐机制后仍不达 CB-1**（S3 |Δ|=0.1552>0.10）。
- 机制对齐仅 **+0.0179**（v6.7 0.5179→v6.8 0.5357；|Δ| 仅收缩 0.0179）⇒ **根因不在/不止于 S3 机制落点**。
- 根因候选：
  - canvas/estimator 结构（fake canvas 与 real canvas 的 estimate 口径）
  - fake canvas 与 real canvas 的 fault-density 差（v6.8 residual: canvas/S2/fault(uniform step) 未变）

- **停止迭代，待人类裁决**。

## 残差

- 夹具对齐机制后仍不达 CB-1：v6.8 emergent S3 0.5357 vs real 0.6909 ⇒ |Δ|=0.1552>0.10。
- 机制对齐仅 +0.0179（0.5179→0.5357），|Δ| 收缩 0.0179，远不足以达标 ⇒ 根因不在/不止于 S3 机制落点。
- S2k3 holdout_real=0 ⇒ UNDECIDABLE(holdout_real=0)（可选补 ≤1 批；本叶不自启采集）。
- dense S2k1=NOT_APPLICABLE(canvas_determined) per CB-2。
- 停止迭代，待人类裁决（canvas/estimator 结构 或 fault-density 差）。

