# f38-b · J 冻结（G2 目标函数冻结版 · J-FROZEN-f38b-20261124）

> **角色/性质**：由 f38-b 执行组 group lead（中层语义层）按人类 H2/H3 裁决（`note.md §十`）组装并冻结的目标函数 `J`。**本文件不宣称策略有效/覆盖达标/产品可用**；G2 通过只写「J 已冻结」，不写「策略有效」。
> **上游依据**：`note.md §十`（D1–D4 + H3）、`PLAN §5 阶段2 必做 D`、`execution/E2/{PREREG_ENGINEERING,PREREG_THEORY,H2_OPTIONS}.md`、`execution/GROUP_CONTRACT.md`。
> **claim 上限**：`model-conditional`（G1-product 未闭合）。S3 授权 ≠ 可声称 causal。

---

## 冻结自述（元数据；非 body，可读；权威哈希见 `body_sha256`）

| 项 | 值 |
|---|---|
| freeze_id | `J-FROZEN-f38b-20261124` |
| **body_sha256** | `sha256:4d78a70f3cd79650f33ee750df5792a13cfcae83f4cb6c25f2ca9f4dd27de571` |
| 哈希口径（可复算） | 取本文件中 `<!-- J-FROZEN-BEGIN -->` 与 `<!-- J-FROZEN-END -->` 之间原文，`strip()` 后按 UTF-8 编码取 SHA-256；该区外任何改动不影响哈希 |
| 冻结时间（UTC） | `2026-11-24T13:54:53Z` |
| 裁决依据 | `note.md §十`（H2/H3，主线程登记） |
| 冻结人 | f38-b 执行组 group lead（中层语义层） |
| file_sha256_at_freeze（参考） | `061110546f9ce2b674434b733847a4f0db1632f9881a0292c76b3d74efabb9d7`（自填占位前整文件快照；仅作信息，权威 = body_sha256） |

> **冻结纪律**：冻结后**不得修改 body**。如确需改 → **新 episode + 人类批 + 新旧并列**（写清「旧→新」差异并保留旧版 body 哈希）。占位项（§J.10）在人类另裁前只能以 `R0-PLACEHOLDER` 标签冻结，不得冒充已定案。

---

<!-- J-FROZEN-BEGIN -->

## J.1 策略空间 X（含 S3 授权 + propensity）

```
X = (F, P, B)
  F（固定点层）= 五时点语义 {Geass始, Geass末, Homura始, Homura末, GN-004始}（O1 语义锚；S0 下 F=∅；producer 当前 not_wired）
  P（打点层）= 定义在可观测决策事件 {tool event, window close} 上的采样规则（禁回合中点）
  B（预算）= 额外点/窗口 ≤ ρ_max（主）+ per-k te + per-B bytes（派生，须冻结 k/B 折算）
臂：
  S0 idle baseline（wired；额外 0/窗口）
  S1 实际固定点（五时点；producer not_wired ⇒ 产品态 BLOCKED，bench 可 fixture 模拟）
  S2 确定性 per-step 预算（每 k tool event / 每 B bytes；确定性）
  S3 同密度随机 per-step（H3 已授权；propensity 必录）
  S4 固定点 + q>τ 硬预算（条件；q 未校准 ⇒ 当前不可判定）
  S5 混合（后置）
```

**S3 随机化条款（H3 已授权，冻结）**：
- S3 纳入 X；**propensity 必录**（`INV-P4`）：每个 S3 checkpoint 决策点必须记录其被采样概率 `propensity ∈ (0,1]`。
- **propensity 缺失/不可用 ⇒ S3 不进覆盖轴、不得声称 causal**。
- **授权 ≠ 可声称 causal**：causal 仍需「随机化实际生效 + 无干扰 + propensity 可用 + positivity/overlap 成立」，且仍受 **G1-product 封顶 `model-conditional`**。causal 今日不可声称。

## J.2 可行域 𝒟（阈值 R0 占位，`R0-PLACEHOLDER`）

```
𝒟 = { π ∈ X :
      false_protection(π) ≤ ε_fp        (ε_fp = 0.01,  R0-PLACEHOLDER)
   ∧  density(π) ≤ ρ_max               (ρ_max = 1.0 额外点/窗口, R0-PLACEHOLDER)
   ∧  cost(π) ≤ B_max                   (B_max = 65536 logical bytes/window, R0-PLACEHOLDER)
   ∧  recovery(π) ≥ R_min               (R_min = 0.95, R0-PLACEHOLDER)
   ∧  event_fidelity(π) ≥ F_min          (F_min = 0.95, R0-PLACEHOLDER)
}
```
- 全部阈值均标 `R0-PLACEHOLDER`；非理论常数、非真实九成承诺；**冻结后不得见结果再改**。

## J.3 `B_max` 单位与不可比声明（D2 裁决，冻结）

- `B_max` 单位 = **logical bytes / window**（= O3 产品口径，**不需 T1**；成本门当前可裁定）。
- **永久登记**：与 Rc 模型侧 `bytes/turn`（A0 12476 / A1 14555）**不可直接比较**；不得把 `65536/12476`、`65536/14555` 当同口径比值结论。
- **probe 期 ≈42 B/窗口「过门 ≠ 生产证据」须显式标注**：probe-scale 通过成本门不构成生产结论；生产证据需生产规模写量（G1）。

## J.4 "九成"映射双口径（D3 裁决，冻结；两口径不得互替）

- **内部口径（阶段 3–5）**：允许用代理 `coverage@loss(d) Wilson 95% 下界 ≥ C_min(0.90)` 作为内部判据，但**强制标注 `H=NOT_RUN`**（人类感知未经人因验证）。
- **对外口径（G6 策略卡 / G7 产品化）**：**必须 H 人因验证通过**方可写入"九成/人感九成/产品可用"类表述；未过 H ⇒ 对外**禁写**"九成"。
- 两口径**不得互相替代**：内部代理通过 ≠ 对外可称九成。G6/G7 前置清单加 H 项；红队加"出现『九成』而未过 H"检查项。

## J.5 逐类 `false_protection` 样本（D4 裁决，冻结）

- **5 类 must-protect × 299 = 1495** 次零事件确定性试验（`crash / write_interrupt / storage_window / silent_corruption / event_loss`）。
- `n=299` 对应零事件 95% 单侧 Clopper–Pearson 上界 `p_upper = 1 − 0.05^(1/299) = 0.009969 ≤ ε_fp=0.01`。
- `total_loss` **单列 fail-closed**，**不参与** 1495（不进覆盖分子、不计入逐类 ε_fp 试验）。
- 分批执行：单轮 ≤300s / 单案 ≤120s；轮数按实测单次耗时定；走唯一入口适配器。

## J.6 覆盖判据按 loss 口径逐档矩阵（不写单一 d）

- 覆盖判据按 **`d ∈ {1,2,5,10}` 逐档矩阵**评估，**不写单一 d**；每档独立报告 `coverage@loss(d)` 的 Wilson 95% 下界。
- **主口径 `d*` 仍为占位未定**（`R0-PLACEHOLDER-2`，人类后续可裁"哪档为主"）；未定 `d*` 前：
  - 内部达标判定：**在某一声明档 d 上** Wilson 下界 ≥ C_min 即记该档「covered」，并**逐档并列**报告，不得合并成单一"达标/九成"。
  - 不得因想"凑九成"而在档间切换口径择一（选档须在见结果前声明）。
- `d=1` 与 `d=10` 结果差异巨大，混用即口径漂移（禁止）。

## J.7 成功定义与判定字典序（冻结）

**成功（per-d）**：存在 `π* ∈ 𝒟` 使在声明档 `d` 上 `coverage@loss(π*, d)` 的 **Wilson 95% 下界 ≥ C_min(0.90)**，且 `𝒟` 其余分项（density/cost/recovery/false_protection/fidelity）均在 §J.2 可行域内，且 claim 已按 §J.9 声明（≤ 当时可达上限）。

**判定字典序（防"一个指标换另一个"）**：
1. 硬门：§J.2 可行域**全部满足**；
2. 覆盖：主口径档（`d*` 未定前按 §J.6 逐档）`coverage@loss` Wilson 下界 ≥ C_min；
3. claim：按 §J.9 声明（G1-product 未闭合 ⇒ 封顶 `model-conditional`）。
任一不满足 = 不成功；证据不足 = `UNDECIDABLE`（不得写 PASS）。

## J.8 停止规则 S-R1..S-R6（冻结，命中即停，不得无界调参）

| 规则 | 内容 | 命中动作 |
|---|---|---|
| S-R1 目标达成 | J 字典序判据全部满足（CI 支持） | Go，进阶段 6 |
| S-R2 无改进 | 连续 `N_iter` 轮候选无 Pareto 改进（`N_iter` = R0-PLACEHOLDER-2，占位，待裁） | 停，呈 No-Go/UNDECIDABLE |
| S-R3 预算耗尽 | 搜索轮次/时间/样本达预注册上限（单轮≤300s、单案≤120s；总额 R0-PLACEHOLDER-2） | 停，按已达最好候选判 |
| S-R4 结构性不可对齐 | G1 判结构性不可对齐 / 一致性门结构性失败 | 封顶 model-conditional，停调参 |
| S-R5 资源/前置 | `avail<6144MB` / RSS>1GB / 共享核桥 down / 接线缺口 / 授权缺口 | 停手 BLOCKED，不叠加负载 |
| S-R6 无界禁调 | 禁无界调参；任何单次 ≤5min（超需人类显式授权该轮） | 无界即停（P0 事故口径） |

## J.9 claim 阶梯与封顶（冻结）

| 阶梯 | 前提 | 今日可否声称 |
|---|---|---|
| mechanism-only | 代码/机制事实 | 可（限 artifact-only 语境） |
| **model-conditional** | 窗口口径可测 + 对照模型支撑；G1 未闭合 | **今日上限** |
| production-conditional | G1 闭合 + 生产规模 trace（+ G7 通过） | 不开 |
| causal | S3 随机化实际生效 + 无干扰 + propensity 可用 + positivity/overlap + G1 条件 | **今日不可声称**（授权≠causal） |

- Go 结果只可写「**model-conditional 下达到 J**」；不得写"生产可用/真实九成/causal"。

## J.10 占位未决清单（显式；未裁前以占位冻结，不冒充定案）

| 项 | 状态 | 标签 |
|---|---|---|
| 主口径 `d*` | 未定 | `R0-PLACEHOLDER-2`（按 §J.6 逐档矩阵） |
| `k`（te/点） | 未定 | `R0-PLACEHOLDER-2` |
| `N_iter`（S-R2） | 未定（占位） | `R0-PLACEHOLDER-2` |
| 总搜索预算上限（S-R3） | 未定 | `R0-PLACEHOLDER-2` |
| q horizon `H` | 未定 | `R0-PLACEHOLDER-2`（S4 维持 UNDECIDABLE 至定） |
| oracle 构造 + 严格优于量化 | 待冻结 | `R0-PLACEHOLDER-2` |
| 一致性门四维阈值 | 待冻结 | `R0-PLACEHOLDER-2` |

> 以上占位未裁前，G2 以"占位冻结 + 显式标签"成立；**不得**用占位值冒充定案，**不得**见结果后回调。

<!-- J-FROZEN-END -->

---

## 附：可复算说明

1. 取 `<!-- J-FROZEN-BEGIN -->` 与 `<!-- J-FROZEN-END -->` 之间原文，`strip()`；
2. 按 UTF-8 编码取 `sha256`；
3. 应等于上表 `body_sha256`。
4. 复算脚本示例（Python）：
   ```python
   import hashlib, re
   t = open("execution/E2/J_FROZEN.md", encoding="utf-8").read()
   body = re.search(r"<!-- J-FROZEN-BEGIN -->(.*?)<!-- J-FROZEN-END -->", t, re.S).group(1).strip()
   print("sha256:" + hashlib.sha256(body.encode("utf-8")).hexdigest())
   ```
