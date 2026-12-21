# SIGNAL_V2_DEF — 信号层 v2 操作定义 + Hawkes 表示 + 评估（W74）

> **性质 / claim 上限**：`model-conditional`——只在声明的核库 trace 画布（`~/.local/share/opencode/opencode-dev.db`，≈1.3 GB 本机快照；7928 会话 / 20430 step）与声明的 v5 合成生成器内成立；**不外推真实世界**；**不宣称**产品可用 / 九成 / causal / 已闭合。
> **人类裁决（2026-12-01）**：① **验收主判据 = 只用 `O5`**（相对 oracle 前沿的遗憾，手记 §109）；② 先把 v2 信号上线（默认 off）。
> **三值口径**：已确认 / 未闭合 / 当前不可判定；不伪绿、不压扁。
> **召回（逐字）**：`G0-zero-mask-meta-discipline-ritual`（已显式调用）＋ `M4-ringofamphoreus`（本支线执行面可写；涉他支线返回闸门包）＋ `cross-branch-coordination`（TSL：共享面只读，不重启、不起实例）。
> **写面**：`execution/E14/**`（本文件 + `V2_ROLLOUT_W74.md`）＋ `modules/模块14_崔判官系统/cui/f1/{hawkes.py,features_v2.py,policy_v2.py,run_v2_eval.py}`＋`cui/f1_strategy.py`＋`tests/test_f1_v2_*.py`＋`test_reports/f38/f38b_w74_v2/<ts>/**`。未改既有臂语义（S0/S1/S2/S3）/ 冻结接口 / `public/**`。

---

## §1 信号集 v2（保留 / 删除 / 新增 + 逐类操作定义）

依据 W72-B 剪枝结论（`SIGNAL_LAYER_V2_W72B.md` §5.1/§5.2）。**Tier-1 = 损失前兆**；**Tier-2 = 日常自纠/终态**（删除）。

| 处置 | 信号 | 操作定义（机械化断言） | 数据来源（核库字段/事件） | 误报来源 |
|---|---|---|---|---|
| **保留** | **S2** 校验/命令失败 | `tool` part 完成态（`state.status != "error"`）且 `state.metadata.exit != 0` | `part.data`（`type=tool`,`state.status`,`state.metadata.exit`） | ①`grep` 无匹配等可容忍非零退出被计为失败；②预期失败探测；③与 S6 可能重叠（红先：S6 优先，见 §2 去重） |
| **保留** | **S6** 非 Geass 触碰 `public/` 被拒 | `state.status == "error"` 且 `state.error` 含 `rule which prevents` 且 `state.input.command` 含 `public` | `part.data`（`state.status`,`state.error`,`state.input.command`） | ①读触碰 `public/` 被误算写；②`ask`/`allow` 误计 deny；③bench/测试模拟拒绝（须按来源过滤，本画布无注入源） |
| **保留（侧源）** | **S1** 回滚执行 | 真实 applied 回滚/恢复（`status∈{applied,applied_partial}`，`--dry-run` 不计） | module14 journal（`data/`） | ①dry-run 误计；②bench 注入回滚；③no-op 回滚——**本快照 journal 空 + 不可 step 对齐 ⇒ 不并入逐步数据集**（诚实边界） |
| **删除** | **S3** 工具报错 | （原：`state.status=="error"` 非 S6） | — | **W72-B：AUC .4625<0.5、lift 0.60×（反前兆）⇒ 不作损失前兆、不作 v2 特征**（保留仅为「量」的语义，不入 v2） |
| **删除** | **S4** 重试风暴 | （原：同工具重试 ≥ max_attempts） | — | 与 S3 代理 r=0.928 高度共线、不预测损失 ⇒ 删 |
| **删除** | **S5** 用户打断 | （原：`MessageAbortedError`） | — | 终态标记（abort 后会话基本结束），lift 仅 1.35× ⇒ 删 |
| **新增** | **dur_anom** 工具时长异常 | 工具 `state.time.end − start` > **同 tool p95** 且 **≥ 1000 ms** | `part.data`（`state.time.start/end`,`tool`；p95 由一次性只读预扫 `threshold_prescan`） | ①个别 tool 样本少 → p95 不稳（须支撑）；②网络/IO 抖动致真异常；③长任务（被测 DUT 本身耗时）须与异常区分 |
| **新增** | **deny_retry** S6 后同名重试 | S6 之后**紧邻的下一个工具 part** 与 S6 工具同名（重试） | `part.data`（工具序列） | ①支撑极小（全库 16 例）⇒ **高精度、极低召回**，只作「确认器」（驱动 Hawkes 事件），不作主分桶维（W72-B）；②同名工具的正常连续调用被误计 |

**画布实测计数（本快照，`run_v2_eval` counts）**：kept(S2∪S6)=**209**、S3=**6212**、S5=**4085**、dur_anom=**752**、deny_retry=**16**（与 W72-B 逐位一致）。**去重优先级**：S2 > S6 > dur_anom > deny_retry；S3/S5 不计入 v2。

---

## §2 标签窗口：有界 `H=3` 强度窗口（取代 `W_win` 累积）

- **标签**：`y_t = 1[ 在 (t, t+H] 的核 step 边界内出现 Tier-1 保留信号 (S2∪S6) ]`，`H=3`（W72-B「有界强度窗口」推荐）。
- **口径**：`cutoff = step_parts[k+H]`（不足则取会话末 `n_parts−1`）；单位 = `step-start` part；`K_type = W_win_boundedH3`（离线评估用数值窗，**非产品 `K`**，F1_SPEC §3.2 允许离线数值窗）。
- **为什么改**：`W_win`（整会话末端）使 `y_t` 会话内单调、AUC 被位置灌水（W63 §3 已证位置单特征 AUC .36<0.5）；有界 H=3 是「强度一致」目标，与 rate/Hawkes 的「瞬时到达率」语义对齐（W72-B §3/§5.3）。
- **对照标签**：另建 `y_union = S2∪S6∪S3∪S5`（v1 原生参考）。

---

## §3 表示法：Hawkes 自激强度（递归 O(1)）+ λ→p 映射与校准

**强度**（`cui/f1/hawkes.py::HawkesIntensity`）：

```
λ_t = μ + Σ_i α·exp(−β(t − t_i))
    = μ + (λ_{t−1} − μ)·e^{−β} + α·n_t        # 递归，单步一次 fused-MAD，O(1) 时间/内存
```

- `μ` 基线到达率、`α` 激励增益（一次事件抬升 `α`）、`β` 记忆衰减（每步保留 `e^{−β}`）、`n_t` = **上一 step** 的 v2 事件数（因果，严格在过去）。
- **初值**：`μ=0.05, α=0.8, β=0.5`（`DEFAULT_*`，可外部校准或固定）。**在线更新** = 递归本身；参数固定（校准走下面 λ→p 层）。`HawkesIntensity.snapshot/load` 可持久化。
- **对齐人类直觉**：「连续重复 = 信号更强」——Hawkes 把重复形式化为 λ 抬升（W72-B §5.4 对齐），而非折叠（折叠压不动基率，W70 已证）。

**λ→p 映射与校准**（`cui/f1/hawkes.py`）：

```
squash_lambda(λ) = λ/(1+λ)                       # 单调 [0,1) 先验映射（lam_to_p 的基）
HawkesCalibrator：λ 等宽离散成 n_bins，每 bin 在线 Beta 计数，
   p(bin) = (a_b + κ·g)/(a_b + b_b + κ)，g=全局均值率      # 冷启回退 g（基率）
```

- `HawkesCalibrator.probability(lam)` 是**纯 O(1)** 推理；`observe(lam,hit)` 是学习线程的一次在线更新；`snapshot/load` 可持久化。它把「原始强度」标定为「真实到达概率」。

---

## §4 `F1PolicyV2`：实现冻结接口（`cui/f1/policy_v2.py`）

- **冻结面逐字兼容**（与 v1 `F1Policy` 同一接口，可透明切换）：`p(features)→float`（O(1)、纯、无 IO）、`observe(features,hit)`、`snapshot()/load()`、`VERSION="f1-policy-v2/2.0.0"`。
- **分桶 = 标定载体**：`BUCKET_FEATURES_V2 = (kept_fail_rate, dur_anom_recent, hawkes_lambda)`；`bucket_key_str_v2` 把 Hawkes 强度离散进校准桶 ⇒ **自激表示进入概率**。`p` = 分层 Beta-Bernoulli 后验预测均值（`κ=20,λ=1`，冷启收缩到全局）。
- **λ→p 显式诊断**：`p_hawkes(features)` 暴露 `HawkesCalibrator` 的独立 λ→p 校准（`observe` 同步更新）。
- **S3 守卫（RED 必抛）**：任意入口先过 `features_v2.assert_no_s3_features`——特征键含 `s3/s4/s5/refail/tool_error/hist_fail_rate/trailing_fail_run` 任一 token ⇒ 抛 `S3FeatureForbiddenError`（`AssertionError` 子类）；再叠加泄漏守卫（truth/value/future 键抛 `LeakageError`）。
- **特征累加器**（`features_v2.FeatureAccumulatorV2`）：past-only；每 step `features()` 推进一次 Hawkes（用上一区间 v2 事件数）；`kept_fail` = S2∪S6（**不含 S3**）。

---

## §5 真实 trace 评估（v1 vs v2 并列，bounded H=3，会话切分 val n=3883）

| 臂 | 特征 | 标签 | AUC | ECE | Brier | 前向斜率 | `E[p]` |
|---|---|---|---|---|---|---|---|
| `v1_native_union` | v1（S2∪S3 历史） | union H3 | 0.6816 | 0.0115 | 0.2091 | 1.015 | 0.4108 |
| `v1_tier1`（公平基线） | v1 | tier1 H3 | **0.7212** | 0.0046 | 0.0249 | 1.147 | 0.0218 |
| `v2_tier1`（提议） | v2（S2∪S6 + dur/deny + Hawkes） | tier1 H3 | 0.6723 | **0.0030** | 0.0246 | 1.477 | 0.0233 |

**判读（诚实）**：
- 复现锚点：`v1_native_union` AUC **0.6816**、`v1_tier1` AUC **0.7212 / E[p] 0.0218** 与 W65 的 H3 union/tier1 逐位一致（`F1_SIGNAL_TIER_W65` §2）——验证重建器同口径。
- **v2 的排序 AUC 略降**（ΔAUC **−0.0489**）、**校准更好**（ΔECE **−0.0016**）、`E[p]` 基本持平（Δ **+0.0015**）。根因（诚实）：v1 的 `hist_fail_rate` 被**高频 S3（6212 例）**主导，充当「会话活跃度代理」提高排序；v2 删 S3 后 kept 率稀疏（209 例），单靠它排序变弱。这正是 W72-B「删 S3 降 union AUC（LOO ΔAUC −0.0439）但避免过布点」的机理——**v2 用一点排序换更好的校准与成本感知目标**。
- 本画布 `E[p]≈基率`（v2 0.0233 vs 基率 0.0263）⇒ 校准落回基率；稀疏性由信号稀有度决定，非策略本身。

---

## §6 v5 生成器：O5 遗憾（主判据，q̂-DP vs S-DP vs oracle）

复用冻结的 W73 集成引擎（`bench/f38b/v5/w73/integrated_w73.py`，逐字复用区域引擎），`D_LO(d=5)` 为非退化区；`v2` = `qhat-v2-anom`（Hawkes + S2/S6 + dur_anom/deny_retry，**即本 W74 v2**）；`v1` = `qhat-v1`（含 S3/S4/S5 污染的对照）；`qhat-hawkes-v2` = v2 信号无 anom（消融）。

**O5 regret（d=5，越低越好）与优势（% vs S-DP）**：

| L | S-DP | oracle | **v2 (qhat-v2-anom)** | qhat-hawkes-v2 | v1 (qhat-v1) | **v2 O5 优势%** | hawkes-v2 优势% | **v2 相对 v1 O5 提升%** |
|---|---|---|---|---|---|---|---|---|
| 10⁴ | 0.02070 | 0.00109 | **0.01006** | 0.01412 | 0.02105 | **+51.4** | +31.8 | **+52.2** |
| 10⁵ | 0.01914 | 0.00218 | **0.00727** | 0.00874 | 0.02417 | **+62.0** | +54.4 | **+69.9** |

**判读（O5 为准）**：
- **v2 在 O5 上稳定优于 S-DP 与 v1**：L=10⁴ **+51.4%**、L=10⁵ **+62.0%**；**v2 相对 v1 的 O5 提升 +52.2% / +69.9%**。
- **v1「看似更好」的 `E[L]` 是过布点买来的**：v1 `E[p]`=0.198/0.218（≈μ 的 3×）→ 固定点密度翻倍 → 多布点。O5（含成本双侧罚）正确否决（W73 §5.1 同口径复现）。⇒ **纯 `E[L]` 会被误导，O5 是唯一不被过布点欺骗的主判据**。
- 与 W72-B/W73 一致：Hawkes≈rate（表示非瓶颈）；剪枝必要（删 S3/S4/S5 让 O5 从 −26% 翻到 +62%）。

---

## §7 红先证（9 对，全 RED 抛 + GREEN 过）

| # | 名称 | RED（假断言，期望 `AssertionError`） | GREEN（真断言，期望通过） |
|---|---|---|---|
| 1 | **s3_feature_forbidden** | 传 `{"s3_fail_rate":0.3,...}` 给 v2 → 必须抛 `S3FeatureForbiddenError` | 干净 v2 特征通过 |
| 2 | hawkes_self_excites_then_decays | 事件不抬升 λ（`alpha=0`）须失败 | 事件后 λ 升、无事件单调衰减 |
| 3 | hawkes_calibration_range | 冷启 p 越出 (0,1) 须失败 | 全 λ 域 p∈(0,1)、squash 单调有界 |
| 4 | v2_update_direction | 反转更新（hit 降 q）须失败 | 真策略 hit 升 q |
| 5 | v2_snapshot_version_guard | 宽松 loader 不复检版本须失败 | 真策略拒绝坏版本 |
| 6 | bounded_window_label_direction | 过去事件标未来 step 须失败 | 未来事件在 (t,t+H] 标更早 step |
| 7 | R1_O5_qhat_not_better_than_struct | 「q̂ O5 不优于结构」须失败 | q̂ O5 < 结构 O5 |
| 8 | R3_v1_contam_better_O5_than_v2 | 「污染 v1 O5 优于 v2」须失败 | v1 O5 ≥ v2 O5（v1 更差） |
| 9 | R5_Eexp_no_advantage_at_Lhi | 「L_hi 处无 E[L] 优势」须失败 | q̂ E[L] < 结构 E[L] |

pytest：`tests/test_f1_v2_features_hawkes.py` + `tests/test_f1_v2_policy.py` **24 passed**（≥5 对，含 RED=使用 S3 特征必抛）。

---

## §8 三值状态 / 残差 / 不宣称闭合

**已确认（model-conditional）**：
1. v2 信号层可机械断言（保留 S2/S6 + 新增 dur_anom/deny_retry；删 S3/S4/S5）；计数与 W72-B 逐位一致。
2. Hawkes 递归 O(1) 表示 + λ→p 校准落地，红先证自激/衰减/校准区间成立。
3. **O5（主判据）v2 稳定优于 v1**：+52.2%（1e4）/ +69.9%（1e5）。
4. 真实 trace：v2 校准优于 v1（ECE 0.0030<0.0046），排序略降（AUC 0.672<0.721，S3 活跃度代理所致）。

**未闭合 / 当前不可判定**：
- **真实 trace 的 v2 AUC 略降**：排序损失来自删 S3（活跃度代理），属预期权衡；**产品级稀疏/覆盖仍 `当前不可判定`**（需产品核步计数器 + 更细 checkpoint window，本 DB 快照不可重建）。
- **O5 的 v5 集成为估计器级**（R_ANTI/R_DUR/W_DUR/W_DENY 为建模假设，非逐事件重放），方向稳健、量级依赖假设（W73 已做敏感性）。
- **S1/S4** 本快照无数据 / 无计数 ⇒ `当前不可判定`；S6 仅核库权限块子集。
- **不宣称**产品可用 / 九成 / causal / 已闭合；claim `model-conditional`。

---

## §9 复现

```powershell
# 直跑（开发期）：真实 trace + v5 O5，写 run-scoped 证据目录
python modules/模块14_崔判官系统/cui/f1/run_v2_eval.py --out <dir>
# pytest（含 S3 必抛等红先证）
python -m pytest modules/模块14_崔判官系统/tests/test_f1_v2_*.py -q
# 正式取证经唯一入口适配器（见 V2_ROLLOUT_W74.md §证据）
```
