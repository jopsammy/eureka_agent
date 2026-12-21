# W63 · ℱ₁ core — 独立核验报告（INDEP_VERIFY）

- 核验叶：W63 ℱ₁ 独立核验叶（与实现者身份隔离）
- 被验目录：`test_reports/f38/f38b_w63_f1core/20261201T035423Z-primary`
- 原始库（只读）：`~/.local/share/opencode/opencode-dev.db`
- 口径：`claim_ceiling = model-conditional`；结论不外推真实世界。
- 边界：只读核库，**未起实例 / 未动核·桥·Cherry / 未重启任何东西**；未调用被审方评估代码做结论（仅只读执行其泄漏守卫函数）。

## 核验方法与脚本

- 主脚本：`C:\Users\jopsa\AppData\Local\Temp\opencode\w63_indep_verify.py`
  - 自实现 AUC（Mann–Whitney / 平均秩 tie）、Brier、ECE（10 等宽）、forward slope（`Cov(p,y)/Var(p)`，总体归一）；
  - 自写 SQL 直读 `part` / `message`，按 `ORDER BY session_id,time_created,rowid` 复算数据集；
  - 只读调用实现侧 `features.assert_no_leakage` / `policy.p` 做红先证。
- 运行命令：`python ...\w63_indep_verify.py`（单次 < 5 min，有界，无循环驻留）。

## 1. val 指标复算（val_predictions.jsonl，n=3883）

| 指标 | 被审值 | 我的复算值 | 差 | 结论 |
|---|---|---|---|---|
| AUC (MW, avg-rank) | 0.642793113565 | 0.642793113565 | 0.0e+00 | 一致 |
| Brier | 0.226107452448 | 0.226107452448 | 0.0e+00 | 一致 |
| ECE (10 等宽) | 0.018812933007 | 0.018812933007 | 0.0e+00 | 一致 |
| forward_slope | 1.123699913905 | 1.123699913905 | 0.0e+00 | 一致 |
| n_val / pos_rate_val | 3883 / 0.463559 | 3883 / 0.463559 | 0 | 一致 |

补充（同名预测文件直接复算，均一致）：`baseline_const.brier=0.248820332598`、`baseline_const.ece=0.012176679136`、`skill_vs_const_brier=0.091282251385`、`my E[p]=0.475985`。

## 2. 数据集统计抽检（自写 SQL 直读核库，未调用被审方代码）

口径：unit = `step-start` part；窗口 `W_win = rest-of-session`（`(step_i, 会话末]`）；tool-fail = `tool.state.status=="error"` ∪ `metadata.exit∉{0,None}`；abort = message `data.error.name=="MessageAbortedError"` 标在该消息最后一个 part。

| 项 | 被审值（dataset_stats） | 我的复算值 | 结论 |
|---|---|---|---|
| 总样本（step-start） | 20430 | 20430 | 一致 |
| 有 step-start 的会话数 | 7787 | 7787 | 一致 |
| 含未来信号比例（union，含 abort） | 0.473421439060 | 0.473421439060 | 一致 |
| 仅 tool-fail 比例 | 0.442046010768 | 0.442046010768 | 一致 |
| abort 边际比例 | 0.254527655409 | 0.254527655409 | 一致 |
| sessions_with_signal | 5108 | 5108 | 一致 |
| sessions_without_signal | 2679 | 2679 | 一致 |

细节：含 part 的会话总数 7928，其中 141 个无 step-start（7928−7787），与「有 step-start 会话 = 7787」自洽；`blank_sid=0`（无空 session_id 混入）。

## 3. 泄漏红先证复核（只读执行）

| 入口 | 输入键 | 抛出？ | 异常类型 |
|---|---|---|---|
| `features.assert_no_leakage` | `label` / `bytes` / `y` / `value` | 是（4/4） | `LeakageError`（`AssertionError` 子类） |
| `policy.p` | `label` / `bytes` / `y` / `value` | 是（4/4） | `LeakageError` |
| 负对照（干净特征 dict） | — | **否** | — |

结论：红先证成立——truth/value/future 键必抛 `AssertionError`，且干净 dict 不被误伤。

## 4. 诚实边界抽查

| 项 | 被审值 | 我的复算值 | 结论 |
|---|---|---|---|
| `ablations.hist_len_position_auc` | 0.359980 (<0.5) | 0.359980 | 一致（位置单独反向，属实） |
| `ablations.n_prior_tool_auc` | 0.375637 | 0.375637 | 一致 |
| `ablations.hist_fail_rate_auc` | 0.556930 | 0.556930 | 一致 |
| `ablations.trailing_fail_run_auc` | 0.588524 | 0.588524 | 一致 |
| `sparsity.E_p_f1` vs `base_rate_train` | 0.475985 vs 0.475736 | 差 2.5e-4 | 一致（≈相等 → 粗窗口下 F1 不稀疏，报告如实） |

（ablation AUC 由我直接从 val_predictions 的 `features` 自算，未用实现侧代码。）

## 5. 其它档位对照（可选，均自同名 val_predictions 复算，diff 全 0）

| 档位 | AUC（复算=被审） | Brier（复算=被审） | ECE | slope |
|---|---|---|---|---|
| noabort | 0.653814138 | 0.220476885 | 0.026672140 | 1.133542020 |
| H1 | 0.642640182 | 0.203621531 | 0.010595469 | 1.052992056 |
| H3 | 0.683148534 | 0.208792710 | 0.012102513 | 1.016066186 |
| H5 | 0.665263899 | 0.216748985 | 0.012880598 | 0.991047258 |

## 6. 可疑项 / 局限（如实登记）

1. **train/val 不相交**：split 为 per-`session_id` 的 `md5(seed:sid)%10000<2000` 判定，同一会话必整体落一边——**结构上保证不相交**；我已复算 1583 个 val 会话全部 hash<2000（0 违规）、命中 audited `n_val_sessions=1583`。但 train 预测文件不在证据目录，无法枚举 train 做逐行比对（残余风险极低）。
2. **`p` 本身未被独立重产**：核验消费的是 `val_predictions.jsonl` 中的 `p`（与任务口径一致），未重跑被审方在线训练路径重新生成 `p`（那将复用被审代码）；故「p 生成」不在本次独立复算范围，仅「指标 + 原始数据集统计」已独立复算。
3. **粗窗口语义**：`W_win = 整个剩余会话`，故 pos_rate≈0.47（约半步有未来 fail）——该目标较宽松；「F1 相对固定点稀疏」在此粗窗口**不成立**（`E_p≈base_rate`，与报告声明一致）；位置消融 0.36<0.5 说明 AUC 并非纯位置抬升，`method.json` 的 honest_note 属实。
4. **abort 为代理信号**：`MessageAbortedError` 标在消息末 part，边际比例 0.2545 偏高，属可重放代理而非治理层「abort」语义事件；仅影响含 abort 口径，不影响 tool-only 复算。

## 7. 总判定

**未发现任何数字被夸大或错误**：val 四项指标、数据集五项统计、四个消融、基线、E[p]、以及四档对照，全部与我的独立复算**逐位一致（差 0）**；泄漏红先证成立；位置消融与「E_p≈base_rate」两项诚实边界均属实。

- **three-valued 结论：`通过复核`** —— 在被审证据目录与库快照范围内，所有被验数字可复现且未被夸大（`model-conditional`）。
