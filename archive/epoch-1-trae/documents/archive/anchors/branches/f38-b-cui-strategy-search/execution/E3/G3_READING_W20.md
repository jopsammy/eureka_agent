# G3 终判 W20（§4.4.2 CB-1）× fake v6.5 × real + 阶段4就绪 · 非产品结论

> product_conclusion=**NOT_RUN**；G3_status=**FAIL**；**G3 候选通过=False**
> 证据：test_reports/f38/f38b_w20_g3_20261125T163035Z/w20_g3_judgement.json

## 四维四值

| 维 | 四值 | 依据 |
|---|---|---|
| distribution | **PASS** | §4.4.1 零噪声: cost KS D=0.0928, tools KS D=0.0928, 3-bin TVD=0.0928 ≤0.10; exact12 诊断 |
| ranking | **PASS** | coverage_ordering_ok |
| effect | **FAIL** | CB-1 |Δ|≤0.10: S2 |Δ|=0.3406(FAIL), S3 |Δ|=0.1759(FAIL) |
| failure_mode | **PASS** | 6/6 fail-closed aligned (v6.5) |

## ③ CB-1（|Δ_fake−Δ_real|≤0.10；Δ=coverage−S0）

| 臂 | fake Δ | real Δ | |Δ| | pass |
|---|---|---|---|---|
| S2 | 0.4459 | 0.7865 | **0.3406** | False |
| S3 | 0.4074 | 0.5833 | **0.1759** | False |

## ③ FAIL 判定：泛化不足 vs 参数化不足

- **fit fidelity gen≈calib = True**（gen empty_rate vs calib |Δ|=0.046 ≤0.10）⇒ **参数化忠实（非参数化不足）**
- **判定：泛化不足(generalization): fit fidelity gen≈calib 成立 ⇒ 参数化忠实(非参数化不足); calib 源(W15) ≠ real 评测源(W18/19) ⇒ coverage emergent 0.551/0.513 ≪ real 0.893/0.690**
- 证据 three_way_canvas：{"calib": {"n_windows": 41, "turn_count_dist": {"1": 5, "2": 6, "3": 5, "4": 1, "5": 1}, "n_writes_dist_incl0": {"0": 21, "1": 6, "2": 5, "4": 1, "6": 8}, "tools_dist": {"0": 21, "1": 6, "2": 5, "4": 1, "6": 8}, "empty_rate": 0.512195}, "holdout": {"n_windows": 31, "turn_count_dist": {"1": 10, "2": 6, "3": 3}, "n_writes_dist_incl0": {"0": 13, "1": 8, "2": 3, "3": 1, "4": 1, "5": 1, "6": 3, "12": 1}, "tools_dist": {"0": 13, "1": 8, "2": 3, "3": 1, "4": 1, "5": 1, "6": 3, "12": 1}, "empty_rate": 0.419355}, "gen": {"n_windows": 146, "turn_count_dist": {"1": 17, "2": 14, "3": 20, "4": 4, "5": 5}, "n_writes_dist_incl0": {"0": 68, "1": 24, "2": 29, "4": 4, "6": 21}, "tools_dist": {"0": 68, "1": 24, "2": 29, "4": 4, "6": 21}, "empty_rate": 0.465753}}
- coverage 残差：S2 {"emergent": 0.5512820512820513, "real": 0.8929, "abs": 0.341618} / S3 {"emergent": 0.5128205128205128, "real": 0.6897, "abs": 0.176879}
- 语料错位：calib=W15 pooled(步数少 median≈2, 空窗0.512) vs real eval=W18/19(tools 9-17, 空窗0.20-0.25); v6.4 bootstrap overshoot S3(0.843), v6.5 param undershoot S3(0.513) — 两侧夹住 real；**未调参/回填**

## ① 分布 / ② 排序 / ④ 失败模式 / 有效性

- ① cost/tools KS D=0.0928/tvd3=0.0928 ⇒ PASS
- ② real={S0:0.1064,S2:0.8929,S3:0.6897} vs fake={S0:0.1054,S2:0.5513,S3:0.5128} ⇒ PASS
- ④ 6/6 fail-closed aligned (v6.5)
- 有效性 **PASS**：oracle>random Δ=0.095745 CI=[0.042553, 0.159574]；oracle>S0 Δ=0.723404 CI=[0.638298, 0.808511]

## 阶段 4 就绪清单（stage4_ready=False）

### q 现状
- `cui_calibration.py:572 estimate_q(features,state,algorithm,params) — v1-v5, leakage guard, state 漂移 blend`
  - 无 horizon H（q=point P(disaster|features)，未定义 (t,t+H]）
  - 无标签/成熟(maturity)/删失(censoring)/漂移消费（consumer 未接）
  - 无产品消费者（S4 not_wired；q 未校准）
  - 结论：S4 (q>τ) = 条件外 / UNDECIDABLE(q 未校准 + 无 H)

### 阶段4 所需数据

- q 标签（disaster in (t,t+H]）
- 成熟/maturity
- 删失/censoring
- 漂移(drift)协议
- horizon H 冻结
- calibration split

### 第一代臂集
- 建议：第一代只做 S0/S1/S2/S3；S4 标条件外(UNDECIDABLE)；S5 后置
- 明细：{"S0": "wired", "S1": "producer not_wired(bench-sim)", "S2": "real 可用", "S3": "real 可用(propensity)", "S4": "条件外/UNDECIDABLE(q 未校准/无H)", "S5": "后置(第二代)"}

### 停止规则（J_FROZEN S-R，只读）
- {"S-R1": "目标达成→Go", "S-R2": "无改进(N_iter占位)→停", "S-R3": "预算耗尽→停", "S-R4": "结构性不可对齐→封顶model-conditional停", "S-R5": "资源/前置→停手BLOCKED", "S-R6": "无界禁调(≤5min)→P0停"}

### 新采集清单 + 批次

- q 标签：注灾/长程 trace 采集 (t,t+H] 内 disaster 事件 + maturity + censoring（现 real trace 仅成功写、无 disaster 标签）
- ③ 泛化解：v6.6 用 W18 同族 real 做 calibration，或 ③ real 参考改用 W15-holdout 口径（同源）——只参数化、不 bootstrap、不 fit coverage
- H 冻结 + calibration split；批次按 注灾类型 × H × seed

## 卡点排序

- distribution=PASS → ranking=PASS → failure_mode=PASS → effect=FAIL

## 残差

- ③ FAIL: fit fidelity gen≈calib 0.046 成立 ⇒ 参数化忠实，问题在 calib 源(W15) ≠ real 评测源(W18/19) = 泛化不足；未调参/回填。
- ② real S2/S3 from real89, S0 from W17-B fix; τ 序稳健.
- ① v6.5 零噪声 0.0928; exact12 诊断.
- stage4 就绪=False（G3 未候选通过）；清单为前置条件。

