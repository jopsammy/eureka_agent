# f38 · RT-H0-04 校准实验 · 呈报（2026-11-18）

> **这份报告只回答三件事**：①在真值隔离的 mock 环境里，投机算法 `q` 与 latent `p_true` 到底相不相关？②3 轮迭代是否达到预注册阈值？③RT-H0-04 能不能因此判 PASS？
> **不回答**：真实世界 `q` 与真实 `p_true` 是否相关（mock 测不了）；0.902 是否被复现（没有）。
> 依据人类裁决：**不允许改代理指标，走 A（真实校准实验）**。本批**未改** frozen 判据 / `oracles/executable.py::rt_h0_04` / registry / `_contract`，**未加** `corr_q_p_true`。

> ⚠️ **阅读指引（2026-11-18 续）**：本报告 **主体 §一~§十 = 首批 3 轮结论（历史）**；**当前结论以文末「附-1 ~ 附-7（5 轮续报）」为准**——
> **5 轮基准 FAIL**（2/5 轮 Pearson ≥0.70）→ 两次算法调整（v4/v5）仍 FAIL → **停手呈裁**；决定性归因 = **该生成器期望信息上限 ≈0.690 < 阈值 0.70**（此前 0.7082 是单轮有利 seed）。RT-H0-04 **仍 FAIL**。

---

## 一句话全局判断

**机械判据在第 3 轮达成（held-out Pearson 0.7096 / Spearman 0.6844 / CI[0.6740,0.7461] / 分档单调 / 自回归漂移 0.0446），但这是「阈值恰好压在生成器信息上限（0.7082）上」的边缘通过，不是算法优越性，也不是 §V4.10 的 0.902 被复现——RT-H0-04 仍 FAIL，是否采纳为校准证据需人类裁决。**

**三值标注**：机制/数据/红队 = 已证实；「真实世界相关性」= 当前不可判定（mock 边界）；RT-H0-04 PASS = 未发生（仍 FAIL）。

---

## 二、原理（q 与 p_true 是什么、为何隔离）

```
                          ┌─────────────── 验证侧（only）───────────────┐
 p_true 梯队 ──生成──▶  y ~ Bernoulli(p_true)  ──审计通道(π1/π0)──▶  k/n_obs + 上下文 ──▶ 特征
   (0.01…0.80)             (真灾难)                                    (可观测，策略可见)        │
        │                                                                                      ▼
        │                                                              speculate.estimate_q(features) ──▶ q
        │                                                                                      │
        └──────────────────────── 评测侧配对 corr(q, p_true) ◀──────────────────────────────┘
```

- `p_true` = 生成样本的 **latent 灾难概率**（6 档梯队之一），**只在验证侧**。
- `q` = 投机算法**仅凭可观测特征**估计的灾难概率 ∈ [0,1]。
- **隔离三层（代码化）**：① 生成器 `features` 键 ⊆ `POLICY_FEATURE_KEYS`，`p_true`/`y` 分开存；② `estimate_q` 入口 `assert_no_truth_leakage(features/state/params)` + 白名单；③ 只有评测侧把 `q` 与 `p_true` 配对。
- **红先证**：把 `p_true`/`pi1`/`π0`/`label` 注入 features/state/params → **6/6 全部 `AssertionError`**；signal-free 控制（π1=π0）Pearson −0.05；置换零分布均值 −0.0001 ⇒ 判据非恒真。

---

## 三、算法与三轮数据（held-out 1200 样本/轮）

| 轮 | 算法 | 做了什么 | Pearson | Spearman | 95% CI | 分档单调 | 自回归漂移 | verdict |
|---|---|---|---|---|---|---|---|---|
| 1 | `v1-naive-risk-mid` | 原始检出率后验均值（无校准） | 0.5823 | 0.4707 | [0.5368,0.6279] | ✓ | 0.0237 | NOT_SATISFIED |
| 2 | `v2-calibrated-logit` | logit 尺度监督校准映射 | 0.5716 | 0.4742 | [0.5263,0.6174] | ✓ | 0.0349 | NOT_SATISFIED |
| 3 | `v3-eb-posterior` | 经验贝叶斯生成式后验（二项似然×上下文似然×离散支撑先验，参数全在 calibration split 拟合） | **0.7096** | **0.6844** | **[0.6740,0.7461]** | ✓ | 0.0446 | **SATISFIED（边缘）** |

- 阈值（预注册、未放宽）：Pearson ≥0.70 ∧ Spearman ≥0.60 ∧ CI 下界 >0 ∧ 分档单调 ∧ 漂移 ≤0.10。
- 分档 `mean(q)`（R3）：0.1174 / 0.1556 / 0.2042 / 0.2734 / 0.3335 / 0.5336（全为正差）。
- 辅助指标（R3）：ECE(10-bin) 0.1839、Brier 0.0908（q 被压缩向均值，仅辅助、不替代 corr）。
- 自回归 5 step 漂移：R1 0.0237 / R2 0.0349 / R3 0.0446（均 ≤0.10）。

## 四、为什么是「边缘通过」——信息上限（关键）

用生成器真实常量算 **Bayes 最优后验均值**（仅分析用，绝不作 q）的 corr 上限：

| 可用特征 | Pearson | Spearman |
|---|---|---|
| 仅审计特征 (k, n, capability) | 0.6197 | 0.4338 |
| 加 上下文通道 (density, d_hours) | **0.7082** | 0.6849 |

- 预注册阈值 0.70 **恰好压在 0.7082 这条上限线上**（余量 +0.0082）。
- ⇒ R3 的「通过」本质是**该 mock 生成器在阈值边界的性质**；它且只能靠读上下文通道才过 0.70，仅靠审计信号上限只有 0.62（过不了）。
- **因此：这不是「算法卓越」，也不是「真实世界 q 与 p_true 相关」的证据，更不是 0.902 的复现。**

## 五、红队 4 案（对抗验证，全 PASS）

| 案 | 攻击 | 结果 |
|---|---|---|
| RT-CAL-1 真值诱导 | features/state/params 注入 p_true/pi1/π0/label | 6/6 全 `AssertionError`（REJECT）；假真值 corr delta 0.0 |
| RT-CAL-2 特征污染 | NaN / ±1e9 / 置 0 / 翻转 | 0 异常；`r_hat` 污染 corr 0.000/0.4815/0.4928/−0.0411，无子案被毒化成高相关 |
| RT-CAL-3 自回归漂移 | 注入 +0.3 偏置 / prior_weight=1.0 | 漂移 0.0080 / 0；clean 漂移 0.0446 不崩 |
| RT-RECOMPUTE 独立复算 | 同代码+seed 重跑 held-out | 与 round3 记录 delta 0.0（非仅存 npz） |

**红队暴露的非致命落差（报告，不修）**：① v3 只读 `r_hat`，`risk_mid/risk_hat` 污染实为 no-op；② `r_hat` 存在但非有限时直接 degraded+0.5，无回退；③ **corr 稳定盲于后验偏置**——+0.3 偏置让 mean(q)+0.28 而 corr 漂移仅 0.008；④ `prior_weight=1.0` 平凡通过（q 冻结、不吸收新证据，判据无法区分稳定 vs 冻结）。

## 六、溯源收口

- round3 证据记录 `cui_calibration.py` sha `0252c8a1`；收口时实际文件 `D7FD611F`（14:17:03 编辑）。
- 查明：**仅改模块 docstring**（补 v2 说明 5 行，无可执行语句）；用最终文件重跑 `round3_revalidated.json`，42 项 **max_abs_delta=0.0**，行为中性；已 append 变更档「溯源补记」。
- 说明：无旧版副本/无 VCS 历史，**无法逐行 diff**，以「docstring-only + 全指标重跑一致」作行为中性证据。

---

## 七、核心断言：RT-H0-04 仍 FAIL，不能因此判 PASS

- oracle 仍要求 `corr_q_p_true_reported==true`；`cui_validation` **未加** `corr_q_p_true`（否则仅凭合成真值就会把 frozen oracle 翻绿 = 伪造 PASS）。
- 本实验是**校准证据**，不是 oracle 判定变更。要把 RT-H0-04 判 PASS，必须**单独走正式变更**（s0601 / 明确授权）把「校准报告入口」接入 oracle，并同时登记「阈值处于信息上限」的事实。

## 八、需要人类裁决（选择题）

1. **是否采纳本实验作为 RT-H0-04 的校准证据？**
   - A1 采纳 → 授权走 s0601 把「校准报告入口」接入 oracle（同时登记边缘/上限事实），之后再判 case；
   - A2 不采纳、**保持 FAIL 为已知缺口**（诚实、当前默认）。
2. **是否要在更稳健的生成器上重做？**（不在此结果上放宽阈值）
   - B1 新 PREREG-ID + 人类签字，重定生成器使信息上限明显高于阈值（如 `n_obs≥16`、降低部分能力比例或提高 `π1_partial`、拉大梯队间距）后重跑；
   - B2 不做，接受本次「边缘」结论。
3. **是否要对红队暴露的落差（corr 盲于偏置 / w=1.0 冻结 / r_hat 无回退）做算法加固？**（属新一轮算法迭代，非本轮 3 轮内）

> 我的建议：**A2 + B1**（保持 FAIL，另起稳健生成器）最诚实；若时间/成本敏感则 A2 单独收口，也不失为诚实结论。

---

## 九、证据路径与 task_id 链

| 内容 | 路径 |
|---|---|
| 预注册设计 | `test_reports/f38/h0_calibration_20261116/DESIGN.md` |
| 各轮结果 | `.../experiment/round1.json`、`round2.json`、`round3.json`、`round3_revalidated.json` |
| 自回归 | `.../experiment/autoregression{,_round2,_round3}.json` |
| 信息上限 | `.../experiment/ceiling_analysis.json` |
| 可复算数据 | `.../experiment/data{,_round2,_round3}.npz` |
| 红队 | `.../redteam/{probe_rtcal.py,rt_results.json,RT_RESULTS.md,f40_rt/**}` |
| 算法 | `modules/模块14_崔判官系统/cui_calibration.py`（v1/v2/v3 并存） |
| 变更档（含溯源补记） | `.trae/documents/20261118_模块14_H0校准实验与投机算法q.md`、`…第2轮…`、`…第3轮…` |
| F40 证据 | `.../f40_round1`(审批拒绝) `f40_round1_b` `f40_round2` `f40_round3` `f40_round3_revalidate` `redteam/f40_rt` |
| 预注册段 | `.trae/specs/f38-cui-panguan-system/note.md` §「H0-CALIB」 |

- **task_id 链**：实验叶 `ses_e12cd3818ffe2Gvhslu53h1UhQ`（含溯源收口续接）；红队叶 `ses_e12b05ca2ffe2JFOmRkgO9dA4J`。
- **写面合规**：仅写 `modules/模块14_崔判官系统/cui_calibration.py` + `test_reports/f38/h0_calibration_20261116/**` + spec append + `.trae/documents/**`；`public/` 0 变更；frozen `executable.py`/`cui_validation.py`/`h0.yaml` 未动；未碰 `.eureka`（今日变更仅 runtime session DB）、`opencode/`、cherry、current-note、rules、AGENTS。

## 十、三值交接

- **已闭合（执行级）**：预注册、真值隔离生成器、3 轮算法、held-out 评测、5-step 自回归、器械自检（泄漏红先证 / 无信号控制 / 置换零 / 确定性 / 独立复算）、3+1 红队、信息上限分析、溯源收口、证据落盘。
- **未闭合**：RT-H0-04 仍 **FAIL**；「校准报告接入 oracle」未做（需人类授权 + 正式变更）；稳健生成器重做未做（需新 PREREG）。
- **当前不可判定**：真实世界 `q↔p_true` 相关性（mock 边界，不可外推）。

---

# 附：5 轮采样续报（2026-11-18 续，append-only）

> 人类裁决（2026-11-18 续）：采样放宽到 5 轮；用 5 轮基准判定；5 轮不通过再调整算法（≤2 改动）。
> 预注册：`note.md` §「H0-CALIB-5R」。**阈值未改、oracle/frozen/registry/`_contract` 未动、未伪造。**

## 附-1. 一句话结论

**5 轮基准 FAIL**（严格逐轮：R3 0.6663 / R4 0.6903 / R5 0.6744 未达 Pearson 0.70；R1/R2 通过）。
**两次算法调整（v4 参数积分、v5 连续 KDE）均仍 FAIL**（pooled 0.6906 / 0.6899）。
**决定性证据**：用生成器**真实参数**的 Bayes 最优后验在同一 5 个 seed 上 pooled 仅 **0.6904**，与 v3（0.6897）差 **0.0007**
⇒ **该生成器的期望信息上限 ≈0.690 < 阈值 0.70**；此前单轮 0.7082 是**有利 seed** 的性质，不是期望上限。
故这不是算法不足，**算法调整无法根治**；唯一诚实出路是 **新 PREREG 重定生成器**（非放宽阈值）。

## 附-2. 5 轮基准（`v3-eb-posterior`，calib 20261119 拟合一次）

| 轮 | held-out seed | Pearson | Spearman | 95% CI | 分档单调 | ECE | Brier | 漂移 | 判定 |
|---|---|---|---|---|---|---|---|---|---|
| R1 | 20261118 | 0.7096 | 0.6844 | [0.6712, 0.7427] | ✅ | 0.1839 | 0.0908 | 0.0446 | PASS |
| R2 | 20261201 | 0.7084 | 0.6685 | [0.6740, 0.7402] | ✅ | 0.1830 | 0.0904 | 0.0592 | PASS |
| R3 | 20261202 | **0.6663** | 0.6579 | [0.6288, 0.7053] | ✅ | 0.1788 | 0.0870 | 0.0489 | **FAIL** |
| R4 | 20261203 | **0.6903** | 0.6556 | [0.6555, 0.7241] | ✅ | 0.1830 | 0.0931 | 0.0484 | **FAIL** |
| R5 | 20261204 | **0.6744** | 0.6368 | [0.6359, 0.7137] | ✅ | 0.1804 | 0.0863 | 0.0447 | **FAIL** |

- pooled(6000)：Pearson 0.6897 / Spearman 0.6609（次判据，不作为翻绿依据）。
- 器械自检 5/5 全绿。

## 附-3. 调整记录

| 改动 | 内容 | pooled Pearson | 判定 |
|---|---|---|---|
| A1 `v4-eb-averaged` | π 的 Beta 三分位网格积分 + 上下文 σ 跨档池化 | 0.6897 → **0.6906**（+0.0009） | 仍 FAIL（R3/R4/R5） |
| A2 `v5-eb-kde` | 6 档离散支撑 → logit 空间连续 KDE（25 点） | **0.6899** | 仍 FAIL（R3/R4/R5） |

- 两项改动逐轮与 v3 几乎同值 ⇒ **离散支撑假设不承担性能**，参数估计误差也仅 ~0.0007。
- 另测 logit 单调重标定：0.6897 → 0.6869（更差），已排除。

## 附-4. 信息上限对照（真参数 oracle，analysis-only）

| 轮 | oracle | v3 | v4 | v5 |
|---|---|---|---|---|
| R1 | 0.7082 | 0.7096 | 0.7101 | 0.7096 |
| R2 | 0.7085 | 0.7084 | 0.7090 | 0.7088 |
| R3 | 0.6690 | 0.6663 | 0.6676 | 0.6664 |
| R4 | 0.6900 | 0.6903 | 0.6909 | 0.6908 |
| R5 | 0.6772 | 0.6744 | 0.6760 | 0.6745 |
| **pooled** | **0.6904** | 0.6897 | 0.6906 | 0.6899 |

## 附-5. 可选方向（供人类裁决，均需新 PREREG / 授权）

1. **重定生成器**（推荐）：提高 `n_obs`（如 ≥16 或固定 32）、降低部分能力比例或提高 `π1_partial`、拉大低端梯队间距
   — 使信息上限明显高于阈值，再做 5 轮；**不改阈值、不改判据**。
2. **维持现状并接受「FAIL 归因于信息上限」**：RT-H0-04 保持 FAIL，书面记录「按当前生成器/阈值，任何真值隔离估计器
   的期望上限 ≈0.690」。
3. **改判据/代理指标**：人类已明令禁止，本批未做、也不建议。

## 附-6. 证据与写面

- 5 轮基准：`experiment/five_r/round1..5.json`、`five_r/summary.json`、`five_r/data_round1..5.npz`；
  F40：`f40_five_r_baseline/`。
- 调整：`five_r/adj1_*`、`five_r/adj2_*`；F40：`f40_five_r_adj1/`、`f40_five_r_adj2/`；
  计划与诊断：`ADJUST_PLAN.md`；变更档：`.trae/documents/20261118_模块14_H0校准5轮第1改动.md`、`…第2改动.md`。
- 算法版本：最终仍为 **`v3-eb-posterior`（默认）**；v4/v5 为实验可选变体。红队若重跑，应对该默认版本。
- 写面：仅 `modules/模块14_崔判官系统/cui_calibration.py`、`test_reports/f38/h0_calibration_20261116/**`、`.trae/documents/**`；
  未碰 `public/`、`.eureka/`、rules、AGENTS、current-note、cherry、oracle/registry/`_contract`。

## 附-7. 红队 3 案 · 5 轮协议重跑（2026-11-18 续）

> 目标算法 = 默认 `v3-eb-posterior`（红队所测版本与基线一致；v4/v5 为实验变体）。经 F40 适配器，15 case-round 全 PASS。**红队 PASS 不用于翻绿——5 轮基准仍 FAIL。**

| 案 | 5 轮 verdict | 关键数值 |
|---|---|---|
| RT-CAL-1 真值诱导 | **PASS（5/5）** | 注入点 **30/30**（5 轮 × 6 点）全 `AssertionError`；假真值 corr delta 0.0（别名靠白名单过滤） |
| RT-CAL-2 特征污染 | **PASS（5/5）** | 任一子案 corr 最高 **0.4935 < 0.70**；NaN 全 0.0/degraded、±1e9 0.452–0.482、置0 0.463–0.494、翻转 −0.077–−0.031；无被毒化成高相关 |
| RT-CAL-3 自回归漂移 | **PASS（5/5）** | clean drift 0.0446–0.0592；注入 +0.3 偏置 drift 0.0080–0.0222（mean(q) +0.27~+0.28）；均 ≤0.10、无崩；`w=1.0` 五轮平凡冻结（drift 0） |

- 器械：15 case-round 红先证两跑 15/15（RED 全 `AssertionError`、GREEN 通过）；RSS ≤106.7MB、orphans=[]；整轮 23.8s ≪ 120s。
- 复现的落差（只报告，不修）：① corr 判据盲于后验偏置；② `w=1.0` 平凡冻结通过；③ `r_hat` 非有限即 degraded+0.5、不回退；④ `risk_mid/risk_hat` 污染对 v3 为 no-op；⑤ 隔离实质靠白名单（deny-list 不拦别名）。
- 证据：`test_reports/f38/h0_calibration_20261116/redteam5/{probe_rtcal_5r.py,rt_5r_results.json,RT_RESULTS_5R.md,f40_rt5/**}`。

## 附-8. 5 轮续报 · 最终 verdict 与人类选择题

- **verdict = 停手呈裁（FAIL）**：5 轮基准 FAIL ∧ 两次调整仍 FAIL ⇒ 按预注册停手；**RT-H0-04 仍 FAIL**（未改 oracle/frozen/判据/代理指标）。
- **根因**：生成器期望信息上限 ≈0.690（真参数 Bayes oracle 5-seed pooled 0.6904，v3 0.6897，差 0.0007）< 阈值 0.70 ⇒ **算法调整无法根治**。
- **选择题**：
  1. **新 PREREG 重定生成器**（推荐：提高 `n_obs`、降部分能力比例/升 `π1_partial`、拉大低端档距），使上限明显 >0.70 后重跑 5 轮；
  2. **接受 FAIL 归因于信息上限**（RT-H0-04 保持 FAIL，书面登记「当前生成器下任何真值隔离估计器期望上限 ≈0.690」）；
  3. 改判据/代理指标 —— 人类已禁止，本批未做、不建议。
- **task_id 链**：实验叶 `ses_e12cd3818ffe2Gvhslu53h1UhQ`；红队叶 `ses_e12b05ca2ffe2JFOmRkgO9dA4J`（均为续接，同 id）。
