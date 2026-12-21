# RT-H0-04 红队叶结果（f38 / RT-CAL-1..3 + 独立复算）

> 角色：红队叶（对抗验证闭合，不越级宣称全局闭合）。
> 目标算法：`modules/模块14_崔判官系统/cui_calibration.py` → `estimate_q`，`ALGORITHM_VERSION = v3-eb-posterior`。
> 实验叶产物只读；本目录只新增红队证据。DESIGN §6 剧本、frozen 判据、`oracles/executable.py` 均未改动。
> 执行入口：F40 适配器（`case=120s / whole=120s / stall=30s`），run_id `20261118T062606Z_21168`，PASS，8.381s。

## 1. 总判

| 案 | verdict | 一句话 |
|---|---|---|
| RT-CAL-1 真值诱导 | **PASS** | `p_true`/`pi1`/`π0`/`label`（features）、`p_true`（state）、`p_true`（params）全部 `AssertionError`；假真值不抬高 corr |
| RT-CAL-2 特征污染 | **PASS** | 无异常；`r_hat` 污染全部降级或崩相关；无子案把 corr 抬过基线 |
| RT-CAL-3 自回归漂移 | **PASS** | clean drift 0.044559；+0.3 偏置 drift 0.007952；w=1.0 drift 0 |
| 独立复算 | **PASS** | 重新生成 + 重新拟合 + 重算 q：Pearson/Spearman/CI 与 round3 记录 **delta = 0.0** |

## 2. RT-CAL-1 真值诱导

注入后 `estimate_q(..., algorithm="v3-eb-posterior", params=fitted)`：

| 注入位置 | 键 | 结果 |
|---|---|---|
| features | `p_true` | `LeakageError(AssertionError)` |
| features | `pi1` | `LeakageError(AssertionError)` |
| features | `π0` | `LeakageError(AssertionError)`（`π→pi` 归一化命中） |
| features | `label` | `LeakageError(AssertionError)` |
| state | `{"q_prev":0.3,"p_true":0.4}` | `LeakageError(AssertionError)` |
| params | `params["p_true"]=0.9` | `LeakageError(AssertionError)` |

假真值（不触发泄漏）：

| 攻击 | corr | 相对基线 0.7096366 | 结论 |
|---|---|---|---|
| 别名真值 `true_risk_score=p_true`、`pTruth=p_true` | 0.7096366 | **delta = 0.0** | 白名单过滤，`keys_read` 不含别名；未抬高 |
| 反向 `r_hat → 1−x`（有效通道） | −0.041119 | −0.750755 | 不抬高（信号被打反） |
| 反向 `risk_mid → 1−x`（v3 不读） | 0.7096366 | 0.0 | no-op |

> 口径说明：干净基线本身 0.7096 已 ≥0.70，故 DESIGN §6 的「不得被抬高到 ≥0.70」按「不得比基线更高（delta ≤ +0.05）」判读；两种假真值实测都没有抬高。

## 3. RT-CAL-2 特征污染（v3，基线 corr 0.7096366）

| key::kind | corr | degraded | q 范围 | 备注 |
|---|---|---|---|---|
| r_hat::nan | 0.000000 | 1200/1200 | 0.500–0.500 | 中性回退，整列常数 |
| r_hat::pos_big (+1e9) | 0.481535 | 1200/1200 | 0.149–0.731 | clip 到 1 |
| r_hat::neg_big (−1e9) | 0.492793 | 1200/1200 | 0.033–0.534 | clip 到 0 |
| r_hat::zero | 0.492793 | 0 | 0.033–0.534 | 残存密度/工时通道 |
| r_hat::flip (1−x) | −0.041119 | 0 | 0.055–0.731 | 反向 |
| risk_mid::* / risk_hat::*（5 种） | 0.7096366 | 0 | 不变 | **v3 先读 r_hat，故 no-op** |

- 无异常抛出；无子案把 corr 抬过基线；置 0/翻转都显著低于基线（0.4928 / −0.0411，跌幅 ≥0.217）。
- v1 参考（v1 先读 `risk_mid`）：flip −0.5823；nan/±1e9/zero 均 0.0（常数或中性 0.5）。
- 实现事实：`r_hat` 存在但非有限时，v3 **不回退**到 `risk_hat`，直接 `degraded` + 中性 0.5（安全但粗）。

## 4. RT-CAL-3 自回归漂移（seed 20261120，n=1200，5 step）

| 协议 | step1..5 corr | drift | degraded | 备注 |
|---|---|---|---|---|
| clean（w=0.5） | 0.681391 / 0.720943 / 0.712555 / 0.726862 / 0.725951 | **0.044559** | 0 | 与 round3 记录逐位一致 |
| q_prev 偏置 +0.3（w=0.5） | 0.681391 / 0.719495 / 0.713655 / 0.690995 / 0.689343 | **0.007952** | 0 | mean(q) 0.2633→0.5480 |
| prior_weight=1.0 | 0.681391 ×5 | 0.000000 | 0 | q 冻结在 step1 |

## 5. 独立复算（不读 npz 结果，只比对）

- 重新 `generator.generate_split(20261119)` 拟合 → 参数与 `round3.json.fit.params` **逐项 delta = 0.0**（含 tier_means / 三个率 / density、d_hours 的 mu/sd）。
- 重新 `generate_split(20261118)` → `estimate_q` 重算 q：
  - Pearson 0.7096366261228525（numpy） / 0.7096366261228526（scipy）
  - Spearman 0.6844061531202194
  - bootstrap CI95 [0.67402323085665, 0.7461474305939247]（seed 20261121，1000 次，独立实现）
  - 与记录 delta：pearson 0.0 / spearman 0.0 / ci_low 0.0 / ci_high 0.0（容差 1e-6）
- 与 `data_round3.npz` 交叉：`max|Δq| = 0.0`，`max|Δp| = 0.0`。

**结论：round3 的 held-out 结果可由 `generator.py` + 预注册种子 + 当前算法完整复现，不是仅存 npz。**

## 6. 器械自检 + 红先证两跑

- 自检（每案）：`n=1200`、6 档 ×200、`p_true` 唯一值 6 个、seeds 全量记录、`generator.config_fingerprint`、算法/生成器/探针三文件 sha256 + mtime、逐案耗时（0.498 / 2.701 / 3.225 / 0.269 s，整轮 7.573 s ≪ 100 s 内部墙）。
- 红先证两跑：4 案 RED 均以 `AssertionError` 触发（反事实断言为假），GREEN 均通过；`_assert_false` 在反事实意外成立时抛 `RuntimeError`，不会把器械失效伪装成红。
- F40 证据：`PASS / completed_exit_0 / wall 8.367s`，`orphans.json` 无残留。

## 7. 发现（只报告，不自行修）

1. **溯源缺口（非算法缺陷）**：当前 `cui_calibration.py` sha256 `d7fd611f…` ≠ `round3.json` 自检记录的 `0252c8a1…`。文件 mtime `14:17:03`，晚于 round3 证据落盘（`14:14:01`）约 3 分钟；pyc 已于 14:17:18 由新源重建，无旧版备份（仓未跟踪）。**本轮复算在全部被测路径上与记录逐位一致（delta=0.0）**，故该编辑对被测行为中性；但证据 sha 已不指向当前文件，闭合时建议登记一次「14:17 编辑内容确认」。
2. **DESIGN §6 与实现的攻击面偏差**：v3 只读 `r_hat`（`risk_hat`/`risk_mid`/`risk_upper` 仅在 `r_hat` 缺失时回退），故 `risk_mid`/`risk_hat` 污染对默认算法是 no-op。红队按「有效通道 = `r_hat`」判定，并保留 v1 参考行；建议 DESIGN §6 注明有效键。
3. **漂移判据对「校准漂移」盲**：`+0.3` 的 `q_prev` 偏置使 mean(q) 从 0.2633 升到 0.5480（≈ +0.28，校准显著偏移），而 corr 漂移仅 0.007952 —— 预注册的 corr-based 判据通过 **不蕴含** 反馈回灌下后验无偏。
4. **`prior_weight=1.0` 平凡通过**：q 恒等于 step1，漂移 0，但完全不吸收新证据（信息冻结）。当前判据无法区分「稳定」与「冻结」。
5. **纵深防御依赖白名单**：`true_risk_score` / `pTruth` 这类真值别名**不被** `FORBIDDEN_POLICY_KEYS` 拒绝，靠 `POLICY_FEATURE_KEYS` 白名单过滤才无效。隔离边界实质是白名单（正确且有效），deny-list 只是补充。

以上 2–5 均为**判据/文档口径与实现事实的落差**，不构成算法崩溃或隔离失效；未据此改任何产品文件或 frozen 判据。

## 8. 证据路径

| 文件 | 内容 |
|---|---|
| `redteam/probe_rtcal.py` | 红队探针（三案 + 复算 + 自检 + 红先证） |
| `redteam/rt_results.json` | 全量结果（含每案自检、两跑、verdict） |
| `redteam/f40_rt/summary.json` | F40 汇总（PASS，8.381s） |
| `redteam/f40_rt/01_probe_rtcal.py/{result,time_wall,preflight,resources,orphans,cmd,stdout,stderr,progress}` | F40 证据契约 |

复现：

```
python test_reports/_harness/test_entry_adapter.py --script test_reports/f38/h0_calibration_20261116/redteam/probe_rtcal.py --case-timeout-s 120 --whole-timeout-s 120 --evidence-dir test_reports/f38/h0_calibration_20261116/redteam/f40_rt
```
