# RT-H0-04 校准实验 · 结果汇总（2026-11-18）

> 执行：f38 实验叶（经 F40 唯一入口适配器）。预注册：`DESIGN.md`（运行前定稿）+ `.trae/specs/f38-cui-panguan-system/note.md` §H0-CALIB。
> **本文件不构成 RT-H0-04 的 PASS。**`oracles/executable.py::rt_h0_04`、frozen 判据、`registry` 判定语义均未改动；`cui_validation` 未新增 `corr_q_p_true`（否则仅凭合成真值就会把 frozen oracle 翻绿 = 伪造 PASS）。

---

## 1. 结论（一句话）

在**真值隔离**的 mock 测量模型下，第 1/2 轮朴素与校准映射均未达阈值；第 3 轮**经验贝叶斯生成式后验**在 held-out 上以 **Pearson 0.7096 / Spearman 0.6844** 机械满足预注册合取判据——但该值只比该生成器的**信息上限（0.7082）高 0.0082**，属**边缘通过**，且 v3 是「预注册离散支撑的解码器」而非通用可部署估计器。**不得据此宣称 §V4.10 的 0.902 被复现，也不得据此把 RT-H0-04 判 PASS。**

## 2. 语义与隔离

| 量 | 定义 | 可见性 |
|---|---|---|
| `p_true` | 生成样本的 latent 灾难概率（6 档之一） | 验证侧 only |
| `q` | 仅凭 `POLICY_FEATURE_KEYS` 子集估计的灾难概率 | 策略侧 |
| `y` | `Bernoulli(p_true)` 单次结果 | 仅 ECE / Brier |

三层隔离（全部代码化，非约定）：
1. 生成器把 `features` 与 `p_true`/`y` 分开产出，features 键 ⊆ `POLICY_FEATURE_KEYS`；
2. `estimate_q` 入口 `assert_no_truth_leakage`（features / state / params 三处）+ `make_policy_inputs` 白名单；
3. 只有评测侧把 `q` 与 `p_true` 配对。

**泄漏红先证（第 3 轮实测）**：注入 `p_true` / `pi1` / `π0` / `label` → 均抛 `AssertionError`；`state.q_prev` 注入 `p_true` → 抛；`params` 注入 `p_true` → 抛；干净 features 通过（GREEN）。

## 3. 生成器（预注册，未因结果改动）

- 梯队 `[0.01, 0.05, 0.10, 0.20, 0.40, 0.80]`，每档 200；`n_obs ~ U{4,8,16,32}`；完整能力 P=0.75（`π1=0.80`），部分能力 P=0.25（`π1=0.55`）；`π0=0.10`；`capability_bits ∈ {4,2}`；`coverage_bits ∈ {1,3}`。
- 上下文通道：`log density ~ N(0.90·z, 1)`、`log d_hours ~ N(3.2+0.20·z, 0.6)`，`z=(logit(p_true)+2.5)/3`。
- 种子：held-out `20261118` / calibration `20261119` / 自回归 `20261120` / bootstrap `20261121` / 无信号控制 `20261122` / 置换 `20261123`。
- `config_fingerprint = fe1c8cd31daa…`（完整 sha256 见各轮 `roundN.json.selfcheck.generator_config_sha256`）。

## 4. 三轮结果（held-out，主判据）

| 轮 | 算法 | Pearson | Spearman | bootstrap 95% CI | 分档单调 | 自回归漂移 | verdict |
|---|---|---|---|---|---|---|---|
| 1 | `v1-naive-risk-mid`（原始检出率后验均值） | 0.5823 | 0.4707 | [0.5368, 0.6279] | ✅ | 0.0237 | NOT_SATISFIED |
| 2 | `v2-calibrated-logit`（logit 尺度监督校准映射） | 0.5716 | 0.4742 | [0.5263, 0.6174] | ✅ | 0.0349 | NOT_SATISFIED |
| 3 | `v3-eb-posterior`（经验贝叶斯生成式后验） | **0.7096** | **0.6844** | **[0.6740, 0.7461]** | ✅ | 0.0446 | **SATISFIED（边缘）** |

阈值（预注册，未放宽）：Pearson ≥0.70 ∧ Spearman ≥0.60 ∧ CI 下界 >0 ∧ 分档单调 ∧ 漂移 ≤0.10。

**分档 mean(q)（第 3 轮）**：0.1174 / 0.1556 / 0.2042 / 0.2734 / 0.3335 / 0.5336（差 0.038 / 0.049 / 0.069 / 0.060 / 0.200，全为正）。

**辅助指标（第 3 轮）**：ECE(10-bin) = **0.1839**、Brier = **0.0908**。两者仍偏差较大（q 被压缩向均值），仅作辅助，不替代 corr。

## 5. 信息上限（关键披露）

`experiment/ceiling_analysis.json`（**分析用，绝不作 q**；用生成器真实常量算 Bayes 最优后验均值）：

| 可用特征 | Pearson | Spearman |
|---|---|---|
| 仅审计特征 `(k, n, capability)` | **0.6197** | 0.4338 |
| 加上下文 `(density, d_hours)` | **0.7082** | 0.6849 |

⇒ **预注册阈值 0.70 恰好压在信息上限上（余量 +0.0082）**。任何诚实估计器都只能在此上限内；v3 已达上限（0.7096，略高于 oracle 属有限样本拟合噪声）。**因此「通过」不是算法优越性的证据，而是该生成器在阈值边界的性质。**

## 6. 自回归（5 step，`q_{t-1}` 作为下一步输入，`prior_weight=0.5`）

| 轮 | step1 | step2 | step3 | step4 | step5 | 漂移 |
|---|---|---|---|---|---|---|
| 1 | 0.5468 | 0.5643 | 0.5636 | 0.5704 | 0.5706 | 0.0237 ✅ |
| 2 | 0.5273 | 0.5551 | 0.5540 | 0.5636 | 0.5622 | 0.0349 ✅ |
| 3 | 0.6814 | 0.7209 | 0.7126 | 0.7269 | 0.7260 | **0.0446** ✅ |

第 3 轮 step1→step5 分档均值：`[0.119,0.163,0.203,0.247,0.346,0.503]` → `[0.113,0.166,0.184,0.240,0.343,0.505]`（无塌缩）。

## 7. 器械自检（第 3 轮）

| 项 | 值 | 判定 |
|---|---|---|
| 观测发生性 | held-out 1200 + calibration 1200；每档 200；p_true 唯一值 = 6 档 | ✅ |
| 泄漏红先证 | 4 个真值键 + state + params 全部 `AssertionError`；干净 features 通过 | ✅ |
| 完全无信号控制（`π1=π0`、`density_signal=d_hours_signal=0`，前半拟合/后半评估） | Pearson **−0.0528**、Spearman −0.0518（n=600） | ✅ |
| 置换零分布（200 次） | mean **−0.0001** | ✅ |
| 确定性 | 同 features 重算逐位一致 | ✅ |
| 时间墙 | 内部硬墙 100s；实测 1.377s；适配器 case/whole 120s；stall 30s | ✅ |

## 8. 诚实边界（必须与结论同读）

1. **mock 测量模型本身编码了「审计检出与上下文携带信号」这一假设**；corr 高只说明「隔离估计器能在该假设下恢复 latent 排序」，**不是**真实世界里 q 与真实 p_true 相关的证据。
2. **v3 是生成式解码器**：它假定 latent 支撑是 calibration split 里观察到的 6 个离散值；参数含**从 calibration 标签估计的**误报率/敏感度（`false_alarm_rate` / `sensitivity_full` / `sensitivity_partial`），不是模拟器常量。冻结的键名检查会拒绝字面 `pi0/pi1` 键——v3 用角色名并通过「拟合来源 = calibration split」保证隔离。**该口径必须由人类复核，不得当作对「策略读真实 π」缺陷的自动豁免。**
3. **单次 held-out 复用**：三轮都在同一 held-out split（seed 20261118）上报告；无阈值调参，但重复使用同一 split 会带来选择风险，`bootstrap CI` 只是抽样不确定性，不含该风险。
4. **RT-H0-04 仍为 FAIL**：本实验没有、也不应该改变 oracle 判定；`corr_q_p_true` 未加入 `cui_validation`。

## 9. 建议（呈人类，非停手）

- 若人类接受本实验作为 RT-H0-04 的**校准证据**，建议走正式变更（s0601 / 明确授权）把「校准报告入口」接入 oracle，并**同时**记录「阈值处于信息上限」的事实；不要直接以 0.7096 判定 PASS。
- 若希望做**稳健**的校准验证，建议**新 PREREG-ID + 人类签字**后重定生成器（如 `n_obs` 提高到 ≥16、部分能力比例降低或 `π1_partial` 提高、或扩大梯队间距），使信息上限明显高于阈值；**不得**在本次结果上放宽阈值。
- 红队叶可按 `DESIGN.md` §6 三案消费最终算法（`v3-eb-posterior`）；RT-CAL-2 需注意 v3 对 `r_hat` 的依赖（`r_hat` 非整数会置 `degraded=True`，但 q 仍按 clip 后的 k 计算）。

## 10. 测试缺陷与过程记录（D-T2，不得写成产品红/绿）

| # | 现象 | 归因 | 处置 |
|---|---|---|---|
| 1 | 首次适配器调用 `BLOCKED(exit 2)`：`whole_timeout_s=300 >120` 缺 `--approved-overrun` | 审批门（设计行为） | 改 `case=120/whole=120` 复跑；保留 blocked 证据 `f40_round1/` |
| 2 | 第 1 轮首次运行 `FAIL rc=1`：`KeyError: 'features'` | **器械缺陷**（自检函数拿到已剥离私有键的 dict） | 修 probe 后复跑 → `f40_round1_b/` PASS；原 FAIL 判为器械假红，不是产品红 |
| 3 | v3 首版 `degraded_rows=1154/1200` | **器械/实现缺陷**（用平滑 `risk_mid` 反推 k，非整数） | v3 改用 `r_hat` 优先的 `_COUNT_KEYS` → degraded 0 |
| 4 | 第 2 轮初版设想用 `pi0/pi1` 参数做测量反演 | 命中 `FORBIDDEN_POLICY_KEYS`（正确拦截） | 改为特征空间校准映射（v2）/ 经验贝叶斯（v3），并把该边界写入变更档 |
| 5 | `round1.json` 中 `cui_calibration.py` 的 sha256 是 v1 时期快照 | 后续轮次在同一模块新增 v2/v3 | v1 已 pin 且代码未变；复算校验 `v1 replay → 0.5823 / 0.4707` 与记录逐位一致 |

## 11. 证据路径

| 内容 | 路径 |
|---|---|
| 预注册设计 | `test_reports/f38/h0_calibration_20261116/DESIGN.md` |
| 生成器 / 指标 | `.../generator.py`、`.../metrics_common.py` |
| 算法 | `modules/模块14_崔判官系统/cui_calibration.py`（`v1` / `v2` / `v3` 并存，v1/v2 可复现） |
| 各轮结果 | `.../experiment/round1.json`、`round2.json`、`round3.json` |
| 自回归 | `.../experiment/autoregression.json`、`autoregression_round2.json`、`autoregression_round3.json` |
| 信息上限 | `.../experiment/ceiling_analysis.json` |
| 可复算数据 | `.../experiment/data.npz`、`data_round2.npz`、`data_round3.npz`（`p_true`/`q`/`y`） |
| F40 证据 | `.../f40_round1/`（审批拒绝）、`f40_round1_b/`（第 1 轮 PASS）、`f40_round2/`、`f40_round3/` |
| 变更档 | `.trae/documents/20261118_模块14_H0校准实验与投机算法q.md`、`..._第2轮算法调整.md`、`..._第3轮算法调整.md` |
| 复算命令 | `python test_reports/_harness/test_entry_adapter.py --script test_reports/f38/h0_calibration_20261116/probe_round3.py --case-timeout-s 120 --whole-timeout-s 120 --evidence-dir test_reports/f38/h0_calibration_20261116/f40_round3_replay` |

## 12. 三值交接

- **已完成**：DESIGN 预注册、真值隔离生成器、三轮算法、三轮 held-out 评测、5-step 自回归、器械自检（含完全无信号控制与置换零分布）、泄漏红先证、信息上限分析、证据落盘、F40 证据。
- **未闭合**：RT-H0-04 仍 FAIL（本实验**不得**改判）；红队三案未执行（归红队叶）；「校准报告接入 oracle」未做（需人类授权 + 正式变更）。
- **当前不可判定**：无（所有上报判据均有观测证据；器械自检全绿）。
