# G3 终判 W27（fixture v6.9 fault-density↔real；严格 CB-2 只 S3/S2k3）· 非产品结论

> product_conclusion=**NOT_RUN**；G3_status=**UNDECIDABLE**；候选通过=False
> 证据：test_reports/f38/f38b_w27_g3_20261125T175418Z/w27_g3_judge.json

## C · ③ 决策依赖臂（严格 CB-2）

- **S3**：real d1=0.6909(n=55)/0.6897 vs v6.9 emergent d1=0.6871 ⇒ **|Δ|=0.0038/0.0026 ≤0.10 ⇒ PASS**（真突破）
- **S2k3**：**UNDECIDABLE**（holdout_real=0）；语料 CB-1=0.1291 仅参考
- **dense S2k1 = NOT_APPLICABLE(canvas_determined)**（|Δ|=0.1322 **显式 NOT 计入 ③**）：dense S2k1 |Δ|=0.1322 为 NOT_APPLICABLE 参考臂，显式 NOT 计入 ③
- 防退化：real(counted∧verified) vs v6.9 emergent distinct; independent checkpoints; holdout not used for fitting

## n 表（real/fake/target）

| 维 | real_n | fake_n | target | 值 |
|---|---|---|---|---|
| ① distribution | 38 | 130 | 30 |  |
| ② ranking | 55 | v6.9 | 30 |  |
| ③ S3 | 55 | v6.9 emergent | 30 | PASS(|Δ|=0.0038) |
| ③ S2k3 | 38 | v6.9 S2 | 30 | UNDECIDABLE(holdout_real=0) |
| ③ dense S2k1 | 144 | v6.9 dense | 30 | NOT_APPLICABLE(canvas_determined)—不计 |
| ④ failure | 30 | 30 | 30 |  |
| validity | 182 | n/a | 30 |  |

## D · 四维四值 + 有效性

| 维 | 四值 | 依据 |
|---|---|---|
| distribution | **PASS** | §4.4.1 holdout38: n_writes KS D=0.0964, 3-bin TVD=0.0741 ⇒ PASS |
| ranking | **PASS** | real S2k1>S3>=S2k3>S0 方向一致 |
| effect | **UNDECIDABLE** | 严格 CB-2（只决策依赖臂）：S3 real=0.6909(n=55)/0.6897(v6.9 real) vs v6.9 emergent=0.6871 ⇒ |Δ|=0.0038/0.0026 ≤0.10 ⇒ **PASS**；S2k3 holdout_real=0 ⇒ UNDECIDABLE（语料 CB-1=0.1291 仅参考）；dense S2k1=NOT_APPLICABLE(canvas_determined)（|Δ|=0.1322 不计 ③） |
| failure_mode | **PASS** | 6/6 fail-closed aligned (v6.9, B2) |

- 有效性 **PASS**：oracle>random strict=True (Δ=0.1099 CI=[0.065934, 0.159341]); oracle>S0 strict=True (S0 window_close cov=0.1538 n=182)

## 结论

- **G3_status = UNDECIDABLE**：S3 决策依赖臂 PASS（|Δ|=0.0038），但 S2k3 UNDECIDABLE(holdout=0) ⇒ G3 = UNDECIDABLE。
- 机制链 v6.7→v6.8→v6.9 emergent S3 = 0.518→0.536→0.687（**fault-density 为根因**）。

## 选项（G3=UNDECIDABLE）

- 选项A：≤1 批补采 S2k3 holdout 窗（使 S2k3 holdout 有覆盖）→ 再判（可能达 G3 通过·限定）
- 选项B：人类接受 ③ 以 S3 为准（S2k3 视为 holdout 数据缺、不作阻断）→ 则 G3 通过（限定：③ 仅决策依赖臂 S3；dense NOT_APPLICABLE；①④validity 同 holdout）

## 残差

- 严格 CB-2：仅 S3/S2k3 计入 ③；dense S2k1 |Δ|=0.1322 = NOT_APPLICABLE(canvas_determined)，显式 NOT 计入。
- S3 决策依赖臂 PASS 是真突破：v6.9 fault-density↔real 使 emergent S3 .687≈real .690，|Δ|=0.0038。
- 机制链 v6.7→v6.8→v6.9 emergent S3 = 0.518→0.536→0.687（fault-density 为根因）。
- S2k3 holdout_real=0 ⇒ UNDECIDABLE(holdout_real=0)（语料 CB-1=0.1291 仅参考）。
- G3 = UNDECIDABLE：S3 PASS 但 S2k3 holdout 数据缺；两选项（≤1 批补采 / 人类接受 S3-only ③）。

