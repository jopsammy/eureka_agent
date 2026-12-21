# W65 / F1 信号分层 — 独立核验报告（indep verify）

- 核验叶：W65【独立核验叶】；对象 = 被审方 W65 产出的关键数字。
- 方法：**自写**评估/预算逻辑（AUC=Mann-Whitney 秩、Brier、ECE=10 等宽分箱、前向斜率 Cov/Var、稀疏性判决、结构 vs top-q 预算支配复算），**未 `import` cui.f1 的 evaluate/calibration/signal_tier/run_signal_tier_eval/budget 任何函数**；只消费 `analysis/*.json` + `val_predictions_*.jsonl` + **只读**直连 `opencode-dev.db`。
- 证据根：`test_reports/f38/f38b_w65_tier/20261130T201234Z/`
- 产物：`indep_verify_w65.py`（脚本）、`indep_verify.json`（机器可读）、本文件。
- 三值口径：**已确认 / 发现差异 / 当前不可判定**。不宣称产品红绿。

---

## 总判定：全部 **已确认**（无夸大、无方向反转）

| 项 | 判定 | 最大差 |
|---|---|---|
| 1 Tier-1 (W_win) | 已确认 | ~1e-16（FP 末位） |
| 2 Union replay（对照 W63） | 已确认 | 复现差 ≤0.00416（<0.01） |
| 3 信号事件计数（直读核库） | 已确认 | 0 |
| 4 稀疏性判决 | 已确认 | 0 |
| 5 预算/结构支配方向 | 已确认 | P 值 0，方向一致 |

---

## 1. Tier-1 (W_win) 指标 — 已确认

自写指标（n=3883）对 `eval_by_window.json → W_win.labels.tier1`：

| 指标 | 被审值 | 我的值 | 差 |
|---|---|---|---|
| AUC | 0.6669162634184326 | 0.6669162634 | ~4e-16 |
| Brier | 0.04657644677046529 | 0.04657644677 | ~0 |
| ECE(10 等宽) | 0.013905210552855566 | 0.013905210552855565 | 1e-18 |
| forward_slope | 0.6900477645134007 | 0.6900477645 | ~0 |
| E[p] | 0.06379643684570964 | 0.06379643685 | ~0 |
| pos_rate(val) | 0.050218902910121044 | 0.05021890291 | ~0 |

- ECE 被审值经复算 = **10 等宽分箱 ECE**（全精度吻合到 FP 末位）；被审 `n_buckets_seen=42` 是另一路元数据，不影响 ECE 口径（10 箱实测非空箱仅 3 个）。
- 预期量级（AUC≈0.667 / ECE≈0.014 / Brier≈0.047 / slope≈0.69 / E[p]≈0.064 / pos≈0.050）全部成立。

## 2. Union replay（对照 W63）— 已确认

`val_predictions_union_wwin.jsonl` 自算 vs `W_win.labels.union`：AUC/Brier/ECE(10)/slope/E[p]/pos **逐项全精度吻合**。

对照 W63 报告（差 <0.01 视为复现）：

| 指标 | 我的值 | W63 报告 | 绝对差 | 复现 |
|---|---|---|---|---|
| AUC | 0.643343 | 0.6428 | 0.000543 | ✔ |
| Brier | 0.226045 | 0.2261 | 0.000055 | ✔ |
| ECE(10) | 0.020648 | 0.0188 | 0.001848 | ✔ |
| slope | 1.128159 | 1.1240 | 0.004159 | ✔ |
| E[p] | 0.475480 | 0.4760 | 0.000520 | ✔ |
| val pos | 0.463559 | 0.4636 | 0.000041 | ✔ |

- 结论：Union 复现 W63（最大差 0.00416 = slope，仍 <0.01）。W_win.union 与 W63 报告一致，无夸大。

## 3. 信号事件计数（独立直读核库）— 已确认

操作定义按题设，自写遍历 `part`/`message`（mode=ro）：

| 事件 | 我的值 | 被审 | 差 |
|---|---|---|---|
| S2（tool、status≠error、metadata.exit 非空且≠0） | 174 | 174 | 0 |
| S6（status=error 且 error 含 "rule which prevents" 且 input.command 小写含 "public"） | 35 | 35 | 0 |
| S3（status=error 且非 S6）= 总 error 6247 − S6 35 | 6212 | 6212 | 0 |
| S5 raw（message `error.name=="MessageAbortedError"`） | 4621 | ≈4621 | 0 |
| sessions_with_s2 | 113 | 113 | 0 |
| sessions_with_s6 | 28 | 28 | 0 |
| sessions_with_tier1（S2 ∪ S6 去重会话） | 131 | 131 | 0 |
| sessions_with_s3 | 4628 | 4628 | 0 |

- **S5 raw vs aligned 口径解释**：raw = 4621 条 `MessageAbortedError` 消息；被审 `S5_abort_aligned=4085` = 其中**能对齐到至少一个 part** 的 abort 消息数（按 `part.message_id == message.id` 判定）。自算 `abort_with_part = 4085`（恰等于被审值），`abort_without_part = 536`（abort 消息无任何对应 part，即在产出任何 part 前被中止，无法落到步序）。**4621 − 4085 = 536**。差异纯属对齐口径（有/无 part），非计数错误。

## 4. 稀疏性判决 — 已确认

E[p] = 0.06379643684570964（W_win tier1）。逐 d：

| d | 1/(d+1) | 1.2/(d+1) | E[p]<1.2/(d+1) | E[p]<1/(d+1) |
|---|---|---|---|---|
| 1 | 0.5000 | 0.6000 | ✔ | ✔ |
| 2 | 0.3333 | 0.4000 | ✔ | ✔ |
| 3 | 0.2500 | 0.3000 | ✔ | ✔ |
| 5 | 0.1667 | 0.2000 | ✔ | ✔ |
| 10 | 0.0909 | 0.1091 | ✔ | ✔ |

- 所有 d 均 `E[p] < 1.2/(d+1)` ⇒ **稀疏成立**；`not_sparse_d=[]`、`verdict_not_sparse_holds=false`（即"非稀疏"不成立）与被审一致。
- 密度算术复算：会话数 1583 / 步数 3883 ⇒ d_fix_low = 0.40767447849600824、d_fix_high = 2.038372392480041（=5×n_sess/n_steps）**精确吻合**；total_density_low = d_fix + E[p] = 0.47147091534、high = 2.10216882933 **精确吻合**。

## 5. 预算/结构支配方向复算 — 已确认（方向成立）

仅用 `val_predictions_tier1_wwin.jsonl`(session_id/step/p) + `crashes_val.json` + n_val_steps=3883，自写：

- 结构策略：每会话在 {0,s,2s,…}, s=d+1 放点；预算 top-q：全局按 p 降序取 k=round(ρ·n_val_steps)，ρ=结构实测密度；W55：L=crash_step−同会话 ≤crash_step 最近点（无则回退 0），P(L≤d)。
- 崩溃事件自算 **46 (session,step) 对 / 26 会话**，与被审 `n_crash_events_val=46`、`n_crash_sessions_val=26` 一致。

复算 vs `budget.json`（逐项）：

| d | 结构密度 | 结构 P | 预算(matched) P | 预算(line) P | 被审方向 | 我的方向 |
|---|---|---|---|---|---|---|
| 1 | 0.646922 | 1.0000 | 0.8696 | 0.8261 | 结构严格更优 | 结构严格更优 ✔ |
| 2 | 0.543652 | 1.0000 | 0.9783 | 0.9783 | 结构严格更优 | 结构严格更优 ✔ |
| 3 | 0.498326 | 1.0000 | 0.9783 | 0.9565 | 结构严格更优 | 结构严格更优 ✔ |
| 5 | 0.448622 | 1.0000 | 1.0000 | 0.9565 | 持平 | 持平 ✔ |
| 10 | 0.422354 | 1.0000 | 1.0000 | 0.9565 | 持平 | 持平 ✔ |

- 结构密度、结构 P、预算(matched/line) 密度与 P **逐项全精度吻合**（k 取整口径 = Python round，如 d=1 0.5×3883=1941.5→1942）。
- **预算在等密度下从未严格优于结构**（`budgeted_ever_strictly_better=False`），d∈{1,2,3} 结构严格更优、d∈{5,10} 持平 ⇒ **F1 被结构表支配**结论方向成立。被审"持平"在复算下仍为持平，无方向反转。
- 说明：结构在 stride=d+1 下对任意 crash 恒有 L=crash_step mod (d+1) ∈ [0,d]，故结构 P≡1.0（数学恒真），这正是结构支配的机理。

---

## 局限（诚实边界）

1. **ECE 口径**：本题指定 10 等宽分箱；已证明被审 ECE 全精度等于 10 等宽分箱值。被审 `n_buckets_seen=42` 与 10 箱无关（属另一路元数据）。
2. **S5 aligned 定义**：我采用"abort 消息是否含至少一个 message_id 对应的 part"复算得 4085，恰等于被审值；若被审内部用"对齐到会话最后一步"等更细口径，等价结果已由数值吻合确认，但语义细节未逐行比对其源码。
3. **预算 tie-break**：我用 `(-p, session_id, step)` 排序；被审排序若不同，个别边界选择可能异，但 P 值全精度吻合说明其对结论无影响。
4. **只读边界**：仅 `mode=ro` 直连 sqlite；未起实例 / 未连核桥 / 未触 cherry；未改任何 `analysis/*.json`。
5. 不宣称产品红绿——本报告只对"数字是否被夸大/错误"给出三值判定；产品判决归人类/治理面。

---

## 复算复现命令

```
python "test_reports/f38/f38b_w65_tier/20261130T201234Z/indep_verify_w65.py"
```
约 <60s，纯 stdlib，输出 `indep_verify.json`。
