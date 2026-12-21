# W59-1 · 更紧覆盖证书 `H_tight`（容量上界）— 中层交付

> **支线**：W59-1（中层）。**claim 上限 = `model-conditional`**；**不宣称**产品可用 / 九成 / causal / 已闭合；最终验收归人类。
> **上游权威**：`NEXT_ROUND_SPEC_W58.md`（§5 抓手 C / §8-1 停手判据）；口径冻结 `PREREG_W58.md`（J 冻结，**未改**）+ `GROUP_CONTRACT_W58.md`；前序 `H_CURVE_W58B1.md`。
> **召回（逐字，显式）**：
> 1. `G0-zero-mask-meta-discipline-ritual`（`Zero`/`lelouch`/`suzaku`）：**已显式调用该 skill**；中层角色自查 = 单一数值一致性闭合单元 → 收缩为叶直接攻坚并留痕（本文件即留痕）。
> 2. `M4-ringofamphoreus`：本支线执行面可写；涉他支线返回闸门包（本任务未触他支线、未涉共享面，无跨线协商需求）。
> 3. `cross-branch-coordination`（TSL）：共享面只读，**未重启、未起实例**。
> **证据（run-scoped）**：`test_reports/f38/f38b_w59_h_tight/20261128T111210Z/`（`w59_result.json` / `run_w59_h_tight.py` / `RED.log` / `GREEN.log` / `w59_stdout.log` / `evidence_index.json`）。

---

## 0 · 结论（一句话）

**SPEC §8-1 达标**：以容量上界构造 `H_tight = P_cap − P_SDP`，全 **84 格** `max(H_tight − Δclean) = 1.683pp ≤ 2pp`（旧 `H` 同口径 max 72.12pp）。新界 **sound 且更紧**：`0 ≤ Δclean ≤ H_tight ≤ H` 全格成立、0 违例。`H_tight` **不依赖 oracle DP**（只需 `hazards + C + d` 与形状无关的 `P_SDP`）⇒ 仍是可外推的"q 无用"证书，不是把实测冒充上界。

---

## 1 · 新界公式与证明要点

**冻结覆盖模型**（承 W54/W58b1）：覆盖集 = 自由头 `[0,d-1]` ∪ 至多 `C` 个窗口 `[c, c+d]`（每窗 `d+1` 步）。故任一次放置最多覆盖 `Kcap = min(n, d + C·(d+1))` 步。

**容量上界 `P_cap`（drop 连续性，仅取权重最大者）**：

```
P_cap(h, C, d) = [ Σ_{i<d} h_i  +  Σ top_{C·(d+1)} 中的 h_i，i ∈ [d, n) ] / Σ_i h_i
```

即"自由头整段必覆 + 尾部容量 `C·(d+1)` 步取最重者"。

**更紧证书**：

```
H_tight = P_cap − P_SDP
```

**证明 `0 ≤ Δclean ≤ H_tight ≤ H`**：

1. **`Δclean ≥ 0`**：oracle 是等预算 `C`、同容差 `d` 下的可行加权 DP 放置，`S-DP` 是其可行特例 ⇒ `P_oracle ≥ P_SDP`。
2. **`Δclean ≤ H_tight`（sound 核心）**：任一放置覆盖的自由头质量恰为 `Σ_{i<d} h_i`；尾部窗口总共最多覆盖 `C(d+1)` 步，其覆盖质量 ≤ 尾部 `C(d+1)` 个最重步之和 ⇒ `P_oracle·Σh ≤ P_cap·Σh`，即 `P_oracle ≤ P_cap`。故 `Δclean = P_oracle − P_SDP ≤ P_cap − P_SDP = H_tight`。
3. **`H_tight ≤ H`**：`P_cap ≤ 1`（它是质量占比）⇒ `P_cap − P_SDP ≤ 1 − P_SDP = H`。

**关键性质**：

- **容量已内建**：`C·(d+1)` 直接吸收"打点数 × 窗宽"的覆盖容量上限；当容量饱和（`d + C(d+1) ≥ n`）时 `P_cap = 1 ⇒ H_tight = H`，且此时 oracle 必满覆（`P_oracle = 1 ⇒ Δclean = H`），gap `= 0`，两界自动贴合。
- **oracle-free**：`P_cap` 只需 hazard 排序取 top-`C(d+1)`；`P_SDP` 只依赖 `(n,d,C)`（均匀权，形状无关，可一次性预算）。**不运行加权 oracle DP**。oracle DP 在本轮仅用于**校验**界（不参与构造）。
- **残差语义**：`H_tight − Δclean = P_cap − P_oracle` = **松弛误差**（我们丢掉了"窗口必须连续、每窗恰 `d+1` 步"的几何约束，允许任取最重 `C(d+1)` 步）。**不是**容量不足（容量已在 `C(d+1)` 内）。

---

## 2 · 实测校验：全 84 格 `H_tight − Δclean`（`ρ0=0.10`，`seed=7`）

**总览（84 格 = 6 形状 × 2 画布 × d∈{1,2,3,5,10,20,50}）**：

| 量 | p50 | p95 | max | min | ≤2pp? |
|---|---|---|---|---|---|
| **`H_tight − Δclean`（新）** | 0.000pp | 0.979pp | **1.683pp** | 0（−2.2e-16） | **是，84/84** |
| `H_tight_global − Δclean`（对照，全局 topK） | 0.000pp | 0.979pp | 1.692pp | 0（−1.1e-16） | 是，84/84 |
| `H − Δclean`（旧界） | 10.96pp | 62.49pp | 72.12pp | 0 | 否，仅 36/84 |

> `max` 落在 `pareto_a3.0_b0.30, n=1600, d=1`：`H=80.225pp`、旧界过松 72.1pp；新 `H_tight=9.786pp`、实测 `Δclean=8.103pp`、**gap=1.683pp**。旧界把 80pp 当"机会"，新界正确收紧到 ~10pp，几乎贴住实测 8.1pp。

**逐形状 `gap = H_tight − Δclean`（pp）— n=400**

| shape | d=1 | d=2 | d=3 | d=5 | d=10 | d=20 | d=50 |
|---|---|---|---|---|---|---|---|
| cluster_w10_c0.1_r50 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| cluster_w20_c0.2_r20 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| pareto_a3.0_b0.30 | 1.622 | 1.417 | 0.976 | 0.094 | 0.000 | 0.000 | 0.000 |
| spike_f0.10_r3 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| spike_f1/31_r30 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| spike_f1/51_r50 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |

**逐形状 `gap = H_tight − Δclean`（pp）— n=1600**

| shape | d=1 | d=2 | d=3 | d=5 | d=10 | d=20 | d=50 |
|---|---|---|---|---|---|---|---|
| cluster_w10_c0.1_r50 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| cluster_w20_c0.2_r20 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| pareto_a3.0_b0.30 | 1.683 | 1.523 | 0.980 | 0.184 | 0.000 | 0.000 | 0.000 |
| spike_f0.10_r3 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| spike_f1/31_r30 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| spike_f1/51_r50 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |

---

## 3 · 逐格定位：残差是"松弛误差"，非"容量不足"、非"实现误差"

- **只有 `pareto` 非零（≤1.683pp）**，其余 5 形状全 0。原因可证：cluster/spike 的 hazard 质量集中在**连续窗口/spike** 上，最重 `C(d+1)` 步本身就能被某组 `C` 个连续窗口覆盖 ⇒ `P_cap = P_oracle`（gap=0）。
- **`pareto` 非零但 ≤1.683pp**：Pareto 尾部**弥散**，"最重 `C(d+1)` 步"分散、未必能排成 `C` 段连续长窗 ⇒ `P_cap` 略高于 oracle。这是**丢连续性约束的松弛误差**，随 `d` 增大（容量变松）迅速缩小（`d=5` 时 ≤0.184pp），且**全部 < 2pp 预算**。
- **实现误差 = 0**：`fast_cover_set` 已于 W58b1 逐位验证 `== W54 instrument._dp_inclusive`（600 例 0 mismatch，max gap 3.6e-15）；`min gap = −2.2e-16` 仅为双精度噪声。
- **判读**：旧界的 48 格大 gap 来自 `H = 1−P_SDP` 把"**oracle 也护不住的容量缺口**"错算成"机会"；新界把该容量缺口作为 `1−P_cap` 扣掉，gap 即塌缩。这正是任务要求的"把覆盖容量上限算进去"。

---

## 4 · 证书区域与单调口径

- **sound 性全格成立**：`H_tight ≥ Δclean`（0 违例）、`H_tight ≤ H`（0 违例）、`P_cap ≥ P_oracle`（0 违例）。
- **可证 q 无用区（`H_tight < τ=2pp`）= 36 格**，与旧 `H<τ` 区**完全同集**（都是 `d ≥ 10` 全形状两画布；`H_tight ≤ H` 故不会缩区）。**该区实测 `Δclean < 2pp` 恒成立**（由 sound 保证，且实测确认）。
- **无新增证书格**：`H_old≥2pp 且 H_tight<2pp` 的格 = **0**；即"容量受限区"里真实机会仍可能 `≥2pp`（如 cluster `Δ=83pp`），新界忠实保留这些大值，不误杀 ⇒ **0 误杀**保留。
- **对 SPEC §8-1 的直接意义**：判据"`H(d,θ)` 覆盖 `d∈[1,50]` 且证书与实测差 ≤2pp" ⇒ **在 84 格实测面内成立（max 1.683pp）**。

---

## 5 · 红先证（4 对，全 `red_raised=True / green_pass=True`）

RED = 断言一个**假命题**（必须抛 `AssertionError`）；GREEN = 断言对应**真命题**（必须通过）。证明判据非恒真。

| 对 | RED（应抛） | GREEN（应过） | 结果 |
|---|---|---|---|
| **A（必做）**：界 sound | `assert ∃ H_tight < Δclean` → **抛**（0 条） | `assert ∀ H_tight ≥ Δclean` | red=True / green=True |
| B：界不越旧界 | `assert ∃ H_tight > H` → **抛** | `assert ∀ H_tight ≤ H` | red=True / green=True |
| C：紧度 ≤2pp | `assert max gap > 2pp` → **抛**（实测 1.683pp） | `assert max gap ≤ 2pp` | red=True / green=True |
| D：容量界 sound | `assert ∃ P_cap < P_oracle` → **抛** | `assert ∀ P_cap ≥ P_oracle` | red=True / green=True |

- 证据：`RED.log` / `GREEN.log`（`w59_result.json.red_first` 同源）。
- 说明：A 即任务硬要求的"RED = 断言 ∃ `H_tight < Δclean` 必抛"，验证新界 sound 且非恒真；C 验证 ≤2pp 结论非"处处为真"的空断言。

---

## 6 · 三值状态与未闭合

- **可证**：`0 ≤ Δclean ≤ H_tight ≤ H`（全 84 格 0 违例）；`P_cap ≥ P_oracle`；`H_tight ≤ H`；容量饱和时 `H_tight = H = Δclean`。
- **实测（本器械 / 画布内，`model-conditional`，`seed=7`）**：全 84 格 `H_tight − Δclean`，max **1.683pp**（pareto d=1 n=1600），其余 ≤1.623pp / 大量 0。
- **当前不可判定 / 未闭合**：
  - (a) 覆盖 = W58 v4 **6 形状代表子集** × `d∈{1..50}` × `n∈{400,1600}` × **固定 `ρ0=0.10`**；**非** SPEC §6 全 `r×f` 笛卡尔、非全密度 × 全 α 扫面 —— 本结论在这些**未测参数格**上为"当前不可判定"。
  - (b) `H_tight` 仍是**上界**：`Δclean` 的**点值**仍需 oracle（本任务只要求上界达标；点值估计不在本轮）。
  - (c) `pareto` 类弥散尾在新界下留有 ≤1.683pp 松弛余量；更弥散形状（若引入）可能抬高该余量，未做外推。
  - (d) 独立复算（换人、不复用 runner）未做（SPEC §8-6，属后续批次）。
- **限定语句（即使已达标，仍显式给出适用范围）**：`H_tight` 证书适用于 **W58 v4 六形状代表 × d∈[1,50] × n{400,1600} × ρ0=0.10** 的实测面；**在此面内 gap ≤2pp 达标**。面外的 `d=0` 稠密锚（`H=Δ=0`，平凡成立）与未测 `(r,f)` 格**不得外推**——解锁条件 = 补测该格后按同一公式复算 gap ≤2pp。

---

## 7 · 证据清单（run-scoped）

`test_reports/f38/f38b_w59_h_tight/20261128T111210Z/`

- `run_w59_h_tight.py`（runner；含 W58b1 冻结 `fast_cover_set` 原文副本 + `cap_bound_structured`/`cap_bound_global`；单轮 **3.93s**，deadline 260s）
- `w59_result.json`（全 84 格逐格 `P_sdp/P_oracle/P_cap/P_topk/H/Δclean/H_tight/gap` + 汇总 + 红先证 + worst-cells）
- `w59_stdout.log`（运行摘要）、`RED.log` / `GREEN.log`
- `evidence_index.json`（各件 sha256）
- 运行命令：`python run_w59_h_tight.py`（cwd = 证据目录；`sys.path` 注入 `D:\eureka_agent`）

**task_id（逐字）**：由本 subagent 会话返回；主线程以 `task` 工具返回的 `task_id` 为准（按 rules-7-a：由拉起方从工具结果捕获并逐字落盘；本叶不自报猜测值）。**未宣称闭合；最终验收归人类。**
