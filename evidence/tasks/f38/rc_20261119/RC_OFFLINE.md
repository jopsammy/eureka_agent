# RC_OFFLINE — Rc 回合轴大规模离线仿真

> PREREG：`RCPREREG-20261119-v1`（有效 `v1.1 (RC_PREREG + AMENDMENT-01)`）。证据轮：只产出仿真，不改算法/产品/PREREG。
> 样本：1000 episode/臂；回合 30；d∈{1,2,5,10,30}（**d=10 主基线**）；三臂共享 episode_seed（配对）。

## 0. 一句话
d=10 A0 C_d=0.9558（95% Wilson [0.9392, 0.9653]）；A1 C_d=0.9613；A2 C_d=0.9601。

## 1. 冻结口径（逐字实现）
- 回合 = 人类一次请求；30 回合/日；d=1/2/5/10/30，d=10 主基线。
- d≥1 安全点候选 = **回合级 checkpoint**（回合边界 + A1 中点 + A2 q 触发中点）；五时点**不计入** d≥1 的 C_d（AMENDMENT-01 A-1）。
- `p_turn = 1 − Σ_f P(f)·c_f`，c_f=1.0（O-rig n=30 定向，Wilson 低界 0.886483）。
- 严格 `C_d = A_d × B_d`；`A_d=P(∃安全点∧loss≤d)`，`B_d=P(恢复成功|A_d)`；**禁止**用 p_turn 冒充 C_d。
- 安全点：捕获成功 + 可读/verify + 未污染（早于 onset）+ loss≤d；选最新者；`p_rb*=0.998^age`，Bernoulli。
- 共同失效：storage_window 损坏连续 K∈{2,3,4,5} 个回合级边界；silent_corruption 只允许 onset 前点（Δ∈[1,5] 仅记污染持续）；total_loss 无安全点。

## 2. p_turn / p_cap（点估计与区间）

| 指标 | 点估计 | 95% 区间 | 备注 |
|---|---:|---|---|
| p_turn（回合边界） | 0.8750 | [0.8750, 0.8892] | 冻结式 1−ΣP(f)c_f |
| p_turn（仿真经验） | 0.8807 | — | 独立 fault 并集（任 f 失败），落在上述区间内 |
| p_cap（五时点均值） | 0.9310 | — | 仅密度/成本与 d<1；不是 d≥1 来源 |

| 五时点族 | p_cap 点估计 | 区间（c_f Wilson 低界） | opaque 乘子 |
|---|---:|---|---:|
| geass-start | 0.9280 | [0.9280, 0.9362] | 1.0 |
| geass-end | 0.9380 | [0.9380, 0.9450] | 0.8 |
| homura-start | 0.9330 | [0.9330, 0.9406] | 0.9 |
| homura-end | 0.9430 | [0.9430, 0.9495] | 0.7 |
| gn004-start | 0.9130 | [0.9130, 0.9229] | 1.3 |

## 3. 主结果（全曲线：d=1/2/5/10/30 × A0/A1/A2）

### Arm A0

| d | A_d | A Wilson | B_d | B Wilson | **C_d** | C Wilson | C bootstrap | joint |
|---:|---:|---|---:|---|---:|---|---:|---:|
| 1 | 0.8640 | [0.8414, 0.8839] | 0.9695 | [0.9536, 0.9775] | **0.8376** | [0.8118, 0.8577] | [0.8165, 0.8592] | 0.8360 |
| 2 | 0.9690 | [0.9563, 0.9781] | 0.9696 | [0.9538, 0.9765] | **0.9395** | [0.9202, 0.9505] | [0.9285, 0.9495] | 0.9370 |
| 5 | 0.9840 | [0.9742, 0.9901] | 0.9694 | [0.9545, 0.9769] | **0.9539** | [0.9369, 0.9636] | [0.9456, 0.9607] | 0.9520 |
| 10 | 0.9860 | [0.9766, 0.9916] | 0.9693 | [0.9545, 0.9769] | **0.9558** | [0.9392, 0.9653] | [0.9479, 0.9624] | 0.9540 |
| 30 | 0.9860 | [0.9766, 0.9916] | 0.9693 | [0.9545, 0.9769] | **0.9558** | [0.9392, 0.9653] | [0.9479, 0.9624] | 0.9540 |

### Arm A1

| d | A_d | A Wilson | B_d | B Wilson | **C_d** | C Wilson | C bootstrap | joint |
|---:|---:|---|---:|---|---:|---|---:|---:|
| 1 | 0.9800 | [0.9693, 0.9870] | 0.9701 | [0.9555, 0.9776] | **0.9507** | [0.9336, 0.9610] | [0.9418, 0.9588] | 0.9490 |
| 2 | 0.9890 | [0.9804, 0.9938] | 0.9701 | [0.9559, 0.9778] | **0.9594** | [0.9437, 0.9688] | [0.9526, 0.9655] | 0.9580 |
| 5 | 0.9910 | [0.9830, 0.9953] | 0.9700 | [0.9559, 0.9779] | **0.9613** | [0.9460, 0.9705] | [0.9550, 0.9667] | 0.9600 |
| 10 | 0.9910 | [0.9830, 0.9953] | 0.9700 | [0.9559, 0.9779] | **0.9613** | [0.9460, 0.9705] | [0.9550, 0.9667] | 0.9600 |
| 30 | 0.9910 | [0.9830, 0.9953] | 0.9700 | [0.9559, 0.9779] | **0.9613** | [0.9460, 0.9705] | [0.9550, 0.9667] | 0.9600 |

### Arm A2

| d | A_d | A Wilson | B_d | B Wilson | **C_d** | C Wilson | C bootstrap | joint |
|---:|---:|---|---:|---|---:|---|---:|---:|
| 1 | 0.9320 | [0.9147, 0.9460] | 0.9701 | [0.9532, 0.9765] | **0.9041** | [0.8809, 0.9180] | [0.8882, 0.9189] | 0.9010 |
| 2 | 0.9830 | [0.9729, 0.9894] | 0.9700 | [0.9544, 0.9768] | **0.9535** | [0.9358, 0.9627] | [0.9453, 0.9609] | 0.9510 |
| 5 | 0.9900 | [0.9817, 0.9946] | 0.9698 | [0.9547, 0.9770] | **0.9601** | [0.9437, 0.9688] | [0.9531, 0.9660] | 0.9580 |
| 10 | 0.9900 | [0.9817, 0.9946] | 0.9698 | [0.9547, 0.9770] | **0.9601** | [0.9437, 0.9688] | [0.9531, 0.9660] | 0.9580 |
| 30 | 0.9900 | [0.9817, 0.9946] | 0.9698 | [0.9547, 0.9770] | **0.9601** | [0.9437, 0.9688] | [0.9531, 0.9660] | 0.9580 |

## 4. d=10 主基线（G3 判据）

| Arm | C_d | Wilson 下界 | Bootstrap 下界 | 点估计≥0.90 | Wilson 下界≥0.90 |
|---|---:|---:|---:|---|---|
| A0 | 0.9558 | 0.9392 | 0.9479 | True | True |
| A1 | 0.9613 | 0.9460 | 0.9550 | True | True |
| A2 | 0.9601 | 0.9437 | 0.9531 | True | True |

> 判定口径：`点估计达到、区间未确证` 与 `九成确证` 分开写；G3 以 Wilson 下界为准（C_d 视作 joint 的 binomial 比例），bootstrap 作交叉核对。

## 5. 密度 / 成本 / 过度保护

| Arm | checkpoints/回合 | 额外点/回合 | cost bytes/回合 | d=10 过度保护率 |
|---|---:|---:|---:|---:|
| A0 | 6.000 | 0.000 | 12476.1 | n/a |
| A1 | 7.000 | 1.000 | 14555.5 | 0.4995 |
| A2 | 6.358 | 0.358 | 13220.0 | 0.6697 |

## 6. 共同失效（按灾变类，d=2 / d=10）

### Arm A0 — 按类 A_d / C_d

| class | n | d=2 A_d | d=2 C_d | d=10 A_d | d=10 C_d |
|---|---:|---:|---:|---:|---:|
| hard_crash_boundary | 190 | 0.9789 | 0.9632 | 0.9842 | 0.9684 |
| crash_mid_turn | 235 | 0.9872 | 0.9787 | 0.9957 | 0.9872 |
| silent_corruption | 190 | 0.9684 | 0.9474 | 0.9895 | 0.9684 |
| bad_patch | 107 | 0.9907 | 0.9720 | 0.9907 | 0.9720 |
| event_loss | 155 | 0.9871 | 0.9032 | 1.0000 | 0.9161 |
| storage_window_fault | 117 | 0.9231 | 0.8547 | 0.9915 | 0.9231 |
| total_loss | 6 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |

### Arm A1 — 按类 A_d / C_d

| class | n | d=2 A_d | d=2 C_d | d=10 A_d | d=10 C_d |
|---|---:|---:|---:|---:|---:|
| hard_crash_boundary | 190 | 0.9947 | 0.9737 | 0.9947 | 0.9737 |
| crash_mid_turn | 235 | 1.0000 | 0.9957 | 1.0000 | 0.9957 |
| silent_corruption | 190 | 1.0000 | 0.9789 | 1.0000 | 0.9789 |
| bad_patch | 107 | 0.9907 | 0.9720 | 0.9907 | 0.9720 |
| event_loss | 155 | 1.0000 | 0.9226 | 1.0000 | 0.9226 |
| storage_window_fault | 117 | 0.9744 | 0.9060 | 0.9915 | 0.9231 |
| total_loss | 6 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |

### Arm A2 — 按类 A_d / C_d

| class | n | d=2 A_d | d=2 C_d | d=10 A_d | d=10 C_d |
|---|---:|---:|---:|---:|---:|
| hard_crash_boundary | 190 | 0.9947 | 0.9737 | 0.9947 | 0.9737 |
| crash_mid_turn | 235 | 1.0000 | 0.9915 | 1.0000 | 0.9915 |
| silent_corruption | 190 | 0.9947 | 0.9737 | 0.9947 | 0.9737 |
| bad_patch | 107 | 0.9907 | 0.9720 | 0.9907 | 0.9720 |
| event_loss | 155 | 0.9935 | 0.9161 | 1.0000 | 0.9226 |
| storage_window_fault | 117 | 0.9402 | 0.8718 | 0.9915 | 0.9231 |
| total_loss | 6 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |

> storage_window_fault 造相邻边界共同失效；silent_corruption 只允许 onset 前点；total_loss 的 A_d 恒为 0。

## 7. independent 诊断（无窗口/无污染，非主结果）

| Arm | d | A_d(main) | A_d(indep) | ΔA | C_d(main) | C_d(indep) |
|---|---:|---:|---:|---:|---:|---:|
| A0 | 1 | 0.8640 | 0.8750 | +0.0110 | 0.8376 | 0.8482 |
| A0 | 2 | 0.9690 | 0.9770 | +0.0080 | 0.9395 | 0.9472 |
| A0 | 5 | 0.9840 | 0.9870 | +0.0030 | 0.9539 | 0.9568 |
| A0 | 10 | 0.9860 | 0.9870 | +0.0010 | 0.9558 | 0.9568 |
| A0 | 30 | 0.9860 | 0.9870 | +0.0010 | 0.9558 | 0.9568 |
| A1 | 1 | 0.9800 | 0.9860 | +0.0060 | 0.9507 | 0.9564 |
| A1 | 2 | 0.9890 | 0.9920 | +0.0030 | 0.9594 | 0.9623 |
| A1 | 5 | 0.9910 | 0.9920 | +0.0010 | 0.9613 | 0.9623 |
| A1 | 10 | 0.9910 | 0.9920 | +0.0010 | 0.9613 | 0.9623 |
| A1 | 30 | 0.9910 | 0.9920 | +0.0010 | 0.9613 | 0.9623 |
| A2 | 1 | 0.9320 | 0.9390 | +0.0070 | 0.9041 | 0.9108 |
| A2 | 2 | 0.9830 | 0.9900 | +0.0070 | 0.9535 | 0.9602 |
| A2 | 5 | 0.9900 | 0.9910 | +0.0010 | 0.9601 | 0.9611 |
| A2 | 10 | 0.9900 | 0.9910 | +0.0010 | 0.9601 | 0.9611 |
| A2 | 30 | 0.9900 | 0.9910 | +0.0010 | 0.9601 | 0.9611 |

> 差异主要来自 storage_window 类（10% episode）移除窗口后 A_d 抬升；不当作主结果。

## 8. A2 q 校准与触发
- 校准 seed 20261121；σ_q=2.259741；AUC=0.72（目标 0.72±0.02，within=True）。
- A2 触发率：整体 0.3578；onset 回合 0.6750；灾前有用触发（存在 t<T 且中点早于 onset）0.9420。

## 9. 特征（仅对齐，不参与 C_d）
- 5000 行样本见 `features_offline.jsonl`；聚合分位数见 `features_offline.json`（seed 20261123）。
- bash_ratio 为**声明值、不可对齐**（watcher 缺失）；五时点每回合全发生。

## 10. 假设 / 限制 / 不能写什么
- Offline Monte-Carlo only; claim level = O-sim, model-conditional until G1 feature alignment closes.
- p_turn analytic uses the frozen 1-sum(P*c_f) formula; the simulator unions independent faults per point, so its empirical capture sits slightly above 0.875 but inside the stated [0.875, 0.889] interval.
- storage_window_fault damages K in {2,3,4,5} consecutive points of each arm's own turn-level chain (same K and normalised start across arms) -> induces the required non-independence.
- silent_corruption: post-onset points are contaminated by the recovery-point rule itself (must be pre-onset); the discovery delay delta in [1,5] is recorded but does not enlarge loss (PREREG section 4 point 3).
- event_loss class gets p_rb=0.92 plus the generic per-point fault sampling; no extra class-specific 'nearest boundary' rule (task common-failure list A-2/A-1 governs).
- A2 uses the calibrated latent-variable q model (q sees y_t only; never T/labels); calibration uses only AUC on seed 20261121, never C_d.
- Features are generated from DECLARED distributions; bash_ratio is declared and NOT alignable (watcher missing).
- d>=1 candidate set excludes the five mandatory five-time points (AMENDMENT-01 A-1); they are counted in density/cost and reported via p_cap only.
- C_d is the strict A_d*B_d product; joint = realised (A_d AND Bernoulli recovery) and equals C_d up to Monte-Carlo noise; both CIs reported.

**不能写**：
- 不能写「九成已确证」除非 Wilson 下界 ≥0.90（见 §4 分开表述）。
- 不能写「五时点=捕获保证」「p_turn=C_d」「7/7=九成」。
- 离线结论在特征未对齐（G1 未闭合）前只能标 `model-conditional`。
- 不能把 independent 诊断当主结果。
