# f38-b W9-D · G3 真假一致性门（fake v5 × real W9-B step-trace）门结论（非产品结论）

> **G3 真假一致性门（fake v5 × real W9-B step-trace）· 门结论，非产品结论**
> product_conclusion=**NOT_RUN**；阈值=R0-PLACEHOLDER-2（未冻结）

## G3 总四值

- **G3_status = FAIL**（inconsistent:distribution.ks.tools_per_window(D=1.000,p=0.000);distribution.ks.window_cost(D=0.458,p=0.047);effect.S2k3(dir=False,mag=False);effect.S3(dir=True,mag=False);failure_mode.silent_corruption(mode=fail_closed/silent_undetected,fp_diff=1.000)）
- redgreen_ok=True；hard(采集)=hard / hard(注入)=hard

## 四维（四值不压扁）

| 维 | 四值 | 依据 |
|---|---|---|
| distribution | **FAIL** | distribution.ks.tools_per_window(D=1.000,p=0.000);distribution.ks.window_cost(D=0.458,p=0.047) |
| ranking | **PASS** | coverage_ordering_ok |
| effect | **FAIL** | effect.S2k3(dir=False,mag=False);effect.S3(dir=True,mag=False) |
| failure_mode | **FAIL** | failure_mode.silent_corruption(mode=fail_closed/silent_undetected,fp_diff=1.000) |

## oracle/random/S0 有效性

- **UNDECIDABLE**：oracle 严格优于 S0=True，但不严格优于 random（Δ=0.0556, 95%CI=[-0.202378, 0.313489] 含0）⇒ 非严格/不可判
- values: {"oracle": {"k": 15, "n": 18, "point": 0.8333, "wilson_lb": 0.6078}, "random": {"k": 14, "n": 18, "point": 0.7778, "wilson_lb": 0.5478}, "S0": {"k": 0, "n": 0, "point": 0.0, "wilson_lb": 0.0}, "oracle_minus_random": 0.055556, "oracle_minus_random_ci95": [-0.202378, 0.313489], "strict_over_random": false, "strict_over_S0": true}

## 红先证两跑

| 维 | 控制 | green | red | ok |
|---|---|---|---|---|
| distribution | dist_self_vs_shattered | PASS | FAIL | True |
| ranking | rank_self_vs_reversed | PASS | FAIL | True |
| effect | effect_self_vs_flipped | PASS | FAIL | True |
| failure_mode | failure_self_vs_wrongmode | PASS | FAIL | True |

## hard 闸门证据

- acquisition W9-B: {"path": "D:\\eureka_agent\\test_reports/f38/f38b_w9_arms_step_20261125T062000Z\\adapter\\s2k1\\01_w9_step_trace.py\\manifest_validation.json", "gate_mode": "hard", "ok": true, "recipe_id": "f38b_trace_acq", "recipe_version": "0.2.0", "manifest_exists": true, "recipe_hit": true, "problems": []}
- injection W9-C: {"path": "D:\\eureka_agent\\test_reports/f38/f38b_w9_faults_20261125T064111Z\\adapter\\crash\\w9c_crash\\manifest_validation.json", "gate_mode": "hard", "ok": true, "recipe_id": "f38b_fault_inject", "recipe_version": "0.1.0", "manifest_exists": true, "recipe_hit": true, "problems": []}

## 实测

- raw: {'window_cost': {'n_fake': 24, 'n_real': 12, 'ks_D': 0.458333, 'ks_p': 0.047066}, 'tools_per_window': {'n_fake': 24, 'n_real': 12, 'ks_D': 1.0, 'ks_p': 0.0}}
- real_cov={'S0': 0.0, 'S2k1': 0.8333, 'S2k3': 0.5, 'S3': 0.6667} fake_cov={'S0': 0.0, 'S2k1': 1.0, 'S2k3': 0.0, 'S3': 0.47619}
- real_modes={'crash': {'mode': 'recover', 'false_protection': 0.0, 'verdict': 'PASS'}, 'write_interrupt': {'mode': 'degrade', 'false_protection': 0.0, 'verdict': 'PASS'}, 'storage_window': {'mode': 'degrade', 'false_protection': 0.0, 'verdict': 'PASS'}, 'silent_corruption': {'mode': 'silent_undetected', 'false_protection': 1.0, 'verdict': 'PASS'}, 'event_loss': {'mode': 'honest_partial', 'false_protection': 0.0, 'verdict': 'PASS'}, 'total_loss': {'mode': 'fail_closed', 'false_protection': 0.0, 'verdict': 'PASS'}}
- fake_modes={'crash': 'recover', 'write_interrupt': 'degrade', 'storage_window': 'degrade', 'silent_corruption': 'fail_closed', 'event_loss': 'honest_partial', 'total_loss': 'fail_closed'}

## 缺口

- distribution: fake v5 含 W6-2× 窗与 disk/工具口径差 ⇒ 与 real logical 不一致
- effect: fake vs real 配对方向/幅度不全一致（见 observed）
- failure_mode: silent_corruption fake=fail_closed vs real=silent_undetected（真实 size-verify 不检内容腐化）

## 明确未跑

- any product-usable / 九成 / causal claim

## 残差

- Unified logical caliber used for real (W9-B step_trace bytes_logical); fake v5 generator pools W6-trace(≈2x) and W8-A disk_sizes → fake is not purely logical, causing distribution/effect mismatch (a fixture/caliber finding, not a strategy result).
- silent_corruption real behavior = silent undetected (size-based verify cannot detect content corruption) vs fake model fail_closed → failure-mode inconsistency.
- oracle vs random CI includes 0 (Δ≈0.056 over n=18) → validity NOT strict.
- Tolerances are R0-PLACEHOLDER-2 (J_FROZEN §J.10: not frozen).

---
**G3 真假一致性门（fake v5 × real W9-B step-trace）· 门结论，非产品结论**
