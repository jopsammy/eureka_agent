# RD_CLASSIFY — Rd R5 可用性分类（A / B / C / D / U）

> **Episode**：M4-RD-20261120｜**阶段**：R5（可用性分类）｜**owner**：Rd R5/R6 收口 lead（中层语义层）｜**整合基线**：R1–R4 + R2 独立审计
> **性质**：只读整合 + 分类判定。**未改产品代码、未跑新实验、未起 trace/replay、未碰共享核/桥/端口、未写 `public/` / `.eureka/**` / `current-note.md` / rules / cherry / 他支线 / R1–R4 原始产物。**
> **写面**：仅 `test_reports/f38/rd_20261120/RD_CLASSIFY.md`。
> **claim 上限**：`mechanism` / `model-conditional`。本文件**不主张**产品可用、不主张真实九成、不主张最优密度、不主张产品默认 d、不主张因果。
> **闭合口径**：本文件是**分类供料**，不是闭合声明；G5（阈值全冻结 + 硬门齐 + `n_main` 预注册）未满足 → 正式分类只能落到 `U`。闭合与人类裁决归主线程 / GN-004（GN-004 为独立观察，不发放通过）。

---

## 0. 召回记录（本节点逐项点名三项纪律）

> 本文件各节点均显式召回；未点名 = 未召回。角色 = **中层语义层（R5/R6 收口 lead）**，由上级链显式指定；M4 §三·补 的委派召回块已随本任务下达，本节点**未向下委派**（理由见 §0.1）。

| 节点 | ① 翁法罗斯之环（M4-ringofamphoreus） | ② 石心十人（TSL = cross-branch-coordination） | ③ lelouch（G0-zero-mask-meta-discipline-ritual） | 产物 / 证据落点 |
|---|---|---|---|---|
| N1 检测 / 读入 | 我是 **R5/R6 收口 lead（中层）**：持有组级口径（分类判据、claim 阶梯），不替 R1–R4 叶重写结论 | 卡 3（协调者视角之只读整合）：I-1 锚点先行（以 `RD_PREREG`/`_SHARED_SCHEMA`/R1–R4 原文为准）；I-4 权威归位（upstream 结论归 upstream 叶）；I-5 分歧显式单列 | 中层：冻结组级口径、判闭合/接口/净收益；先读 `middle-layer.md` | 本文件头部 + §6 冲突登记 |
| N2 分类 | 只产供料与行动包骨架，**不替 group lead / 人类定产品结论** | 卡 4：只读、逐条带证据路径；不改他线、不背书他叶结论 | 中层 §一「不得自闭合」：分类供料交上级/人类 | §2–§5 |
| N3 行动 | 唯一决定 + 契约字段；不自动执行 | I-12 语境：任务安排初稿，不代人类裁决 | 中层 §二「冻结组级契约」 | `RD_ACTION.md` |
| N4 收口 | 残差/冲突显式列出，不自行调和成绿 | I-5：`U` / `R4 不可计算` 原样保留，不静默填坑 | 中层 §二「整合与验收 + 残差登记 + 三值状态」；**不自闭合** | §5 / §6 |

### 0.1 组级拓扑决定（一行留痕）

- **本次为单作者整合，未拆叶并行**：四个收口文件（CL/ACTION/REPORT/EVIDENCE）共享同一"数值口径 + claim 阶梯 + 禁用表述"基线；拆成多叶并行会让同一 `C_d`/`ε_fp`/`G1` 数字在不同文件出现不同措辞，违反"单一真相源"。净收益为负 → 中层保留整合权，不转叶、不建空壳层（G0 中层 §一/§二）。

---

## 1. 判定依据（只引既有事实，不新增阈值、不改写 upstream）

> 阈值一律为 **R0-PLACEHOLDER（计划占位值）**，非产品阈值（`RD_PREREG.md §三`）。下文分类凡依赖阈值处均标"占位"，并按"逐类不足"单列。

| 证据域 | 关键既成事实 | 来源 |
|---|---|---|
| **R0** | Full Rd 授权；opt-in trace；七阈值占位（`ε_fp=0.01 / C_min=0.90 / ρ_max=1.0 / B_max=65536 / R_min=0.95 / F_min=0.95 / E_low=2d`）；S3=off（causal 留空）；session-leg=artifact-only；`n_main=PENDING-PILOT` | `RD_PREREG.md §一/§三/§四`；`RD_DECISIONS.md §一` |
| **R1** | run1：12 sessions/29 windows/224 events，72 次 write 全被治理拒绝（成功 0/12）；`tools_per_turn` ALIGNED（7.0 vs 7.0，KS **D=0.0937 / p=0.9412**），`checkpoint_bytes`/`turn_length`/`write`/`bash` NOT_ALIGNABLE。run2 定向补跑：6 sessions/12 windows，18 成功写/12 checkpoint；`checkpoint_bytes` 中位 28B（KS D=1.0）、`write` D=0.8946、`tools_per_turn` 3.5 vs 7.0（KS D=0.7144 / p=1.0788e-6）→ 均 NOT_ALIGNABLE。**G1 总 `NOT_ALIGNABLE`**（真实阻断项 = `checkpoint_bytes` 未对齐；`turn_length`/`write`/`bash` 按 RC_ALIGN 显式排除），claim 仍 `model-conditional`。D/p 以 `g1_metrics_corrected.json` 为准（原 `g1_metrics.json` 保留为历史）；`tools_per_turn` 分母 live=window / offline=turn，对齐**以 T1 成立为前提，T1 当前不可判定** | `RD_WIRING.md §一/§八/§十三`；`run/G1_CORRECTION.md`；`run/trace/run-20261123T060839Z-rdb0-bd4cf2/g1_metrics_corrected.json`；`run/trace/run-20261123T065654Z-rdb0-targeted-89b34a/g1_metrics_corrected.json` |
| **R2** | G2a 300 行（6 类×50）`false_protection=0/300`，CP 单侧上界 **0.009936 ≤ ε_fp(0.01)**，crash `recovery_success=1.00`；G2b 300 行（5 类×60）`false_protection=0/300`，硬门 `counted⟺persisted∧verified` 违规 0（仅 crash 计点 60）。均 **PASS（mechanism, artifact-only）**。独立审计：**G2a 抽查 6/6 sha16 逐字一致；G2b 复算 PASS（300/300、`counted_yes=60`），独立逐行注入抽查未执行 ⇒ 抽查层 UNDECIDABLE**（不等于 G2b 总体不可判定） | `RD_ROLLBACK.md §一/§三/§四`；`run/g2a/audit/AUDIT_REPORT.md §一/§二/§五`；`run/g2a/audit/audit_summary.json` |
| **R3** | 8 条理论假设：**保留 1（T6）/ 修正 4（T2,T3,T4,T7）/ 删除 2（T5 causal,T8 total_loss）/ 当前不可判定 1（T1 turn 映射）**；T1/T6 仍悬空；**`RD_THEORY §9` 已回填 R1/R2，8 条判定计数不变（1/4/2/1）** | `RD_THEORY.md §3/§9` |
| **R4** | **S0 wired；S1–S5 全 `not_wired`；S3 off**；候选 Pareto 仅 `model-conditional`（无 live coverage）；不选产品默认 d；d=1 仅"S2@1.0 型"（A1 类比）过 `C_min`（Wilson 下界 0.9336≥0.90），d≥2 S0 点估计过但**配对未测**；G4=`PASS(model-conditional)`（候选前沿可算，非实测） | `RD_POLICY.md §1/§3/§5/§7/§9`；`run/replay/r4_candidate_points.csv`；`run/replay/r4_policy_inputs.json` |
| **R2 审计红旗** | `event_loss`：checkpoint 自身 coverage 可读 `complete`（对"被完全丢弃事件"盲），但 rollback 层诚实 `partial`、无假 complete；逐类 n=50 时 `false_protection` 上界 `0.0582>0.01`；crash 为进程内受控模拟；`storage_window`/`silent_corruption` 仅 artifact-observable；session-leg `not_wired` | `run/g2a/audit/AUDIT_REPORT.md §五/§八`；`run/g2a/audit/audit_summary.json` |

---

## 2. 分类总表（列名沿用 `_SHARED_SCHEMA §五.6`）

> **判定口径**：A/B/C/D 是**目标类**（需相应门满足才成立）；`U` 是**既成状态**（前置/判据不足）。**G2a/G2b PASS 只解除"引擎 artifact 腿是否可信"这一前置，不等于任何策略 arm 可用**（见 §6 口径红线）。

| 类 | 判定条件是否满足（用既成事实） | claim_level | witness（文件/表/行） | threshold_ref | action_package_ref | 当前结论 |
|---|---|---|---|---|---|---|
| **A 可用** | **不满足**。A 需「G2a 过 + §S7.1 七硬门全过 + 无需机制改动 + 仅测试 scope」。今日：G2a 过（✔）；但 G1 总 `NOT_ALIGNABLE`（✘，无生产可外推）、**无产品可执行 sparse arm**（S1–S5 全 `not_wired`，仅 S0 wired 且 S0 只是基线）、**无 live coverage@loss**（R4 明列未测）。⇒ **A 当前不成立** | `mechanism`（artifact-only，仅引擎层）+ 策略效益 `model-conditional`；**不得**写 production-conditional | `RD_ROLLBACK.md §一`；`RD_POLICY.md §7.2/§7.3`；`RD_WIRING.md §八/§十三.3`；`r4_candidate_points.csv` 行 `LP-run1-S0/LP-run2-S0/LP-run2-S2@0.50`（coverage=`UNMEASURED`） | `ε_fp/C_min/ρ_max/B_max/R_min/F_min` 全为 R0-PLACEHOLDER；`coverage@loss` 无 live 值 → **该项不足** | `PKG-A`（受限 canary，Rd 后；须人类授权） | **不成立（条件性）** |
| **B 低代价调优** | **条件性（前置未满足）**。B 需「G2a 过 + 硬门"差一点" + 仅阈值/配置/feature 可调 + ≤`E_low`」。今日：G2a 过（✔）；但唯一候选 S2 需 **A0→真 checkpoint 接线**（`not_wired`，属机制接线非配置），且 G1 未闭合使"硬门差多少"不可测。⇒ **B 条件性成立，当前不可执行**（无已接线的影子预算可调） | `model-conditional`（若接线后，在声明 trace/policy 下） | `RD_POLICY.md §3`（S2 `not_wired`）；`RD_THEORY.md §3 T4`（density 是输出非输入，不能靠调 density）；`RD_WIRING.md §七`（A0 只影子、`real_checkpoint_emitted=false`） | `E_low=2d`（占位）；`ρ_max/B_max/C_min` 占位；**B 的可行性阈值（接线阈值）无对应 R0 门 → 不足** | `PKG-B` | **条件性（当前不可执行）** |
| **C 高代价调优** | **条件性（前置未满足/投资决策）**。C 需「G2a 过 + 需 session-leg / 同步 pre-action hook / 存储·权限·跨进程契约 / 生产 hook，或 >`E_low`」。今日：G2a 过（✔）；命中项确实存在：C-1 五时点未接（T7）、C-2 同步 pre-action hook（SSE 异步，`post_exec≠pre-action`）、C-3 session-leg（`not_wired`）、C-4 q 无消费者（T3）、C-5 S3 随机化（R0 off）。⇒ **C 条件性成立；均为投资项，且未获人类 go/no-go** | `mechanism`（可行性）→ 效益 `model-conditional`；不确定性高 | `RD_THEORY.md §3`（T3/T5/T7）；`RD_ROLLBACK.md §九`（session-leg/event_loss 盲区）；`RD_TRACE_SCHEMA.md §5.1`（post_exec 禁令） | `E_low=2d`（C 判别下界，占位）；`E_max`（机制投资预算）**未定 → 不足** | `PKG-C`（C-1..C-5，逐子项 go/no-go） | **条件性（未立项）** |
| **D 不可用（有界决定项）** | **D1 total_loss：已定**（加密度不解决；G2a total_loss n=50 观察到"诚实失败/不可恢复"，与 Rc RCE-10 口径一致）→ 结构性 fail-closed，不并入覆盖分子。**D2 回合中点/每回合 1 点作产品决策点：已定**（代码全模块 `turn_mid|midpoint|回合中点` 0 命中；producer turn=checkpoint 窗口）。**D3（G2a 失败→引擎不可用）：未触发**（G2a PASS） | D1/D2 = `mechanism`（结构性）；D3 = 不适用（未触发） | D1：`RD_ROLLBACK.md §三`（total_loss 行）+ `RC_REPORT.md §2.4`（n=6，A_d=C_d=0）+ `RD_THEORY.md §3 T8`；D2：`RD_THEORY.md §2 C12/§3 T2`；D3：`RD_ROLLBACK.md §一`（PASS） | 结构性判定**不需要阈值**；D1 的"密度无解"为机制结论，不依赖 `ε_fp` | `PKG-D`（D-1 / D-2 已定；D-3 未触发） | **D1/D2 已定（有界）；D3 未触发** |
| **U-BLOCKED**（前置/门不满足，未进入正式分类路径） | **满足**：G5 正式分类门要求「阈值+硬门+`n_main` 预注册」；现状 **`n_main=PENDING-PILOT`（未预注册）+ 七阈值占位** → **G5 No-Go**，正式 A/B/C 分类**不得发布**。（「逐类 `ε_fp` 不足」「成本门不可裁定」属**判据不全 / 人类待定**，归 U-UNDECIDABLE，**不是 U-BLOCKED 的理由、也不是 PREREG 门**） | n/a（**不得写红/绿**） | `RD_PREREG.md §四.2/§四.3`；`RD_DECISIONS.md §一 决策7` | 不适用（BLOCKED 不是产品结论） | `PKG-U` | **当前既成之一** |
| **U-UNDECIDABLE**（已进入但判据不全） | **满足**：已采 trace/已跑回滚/已算候选，但 `coverage@loss` 未测（无故障注入 live）、q 校准未测、G1 未闭合、T1 turn↔window 不可判定、S4 q UNDECIDABLE、S5 后置 | n/a（**不得写红/绿**） | `RD_POLICY.md §5.1/§5.3/§9`；`RD_THEORY.md §3`（T1/T3/T6）；`RD_WIRING.md §八`（G1 NOT_ALIGNABLE） | 待 R0 冻结 + `n_main` 预注册后由 R4 产出 | `PKG-U` | **当前既成之一** |

### 2.1 causal（单列，不与其他类混）

| 类 | 判定 | claim_level | witness | threshold_ref | package |
|---|---|---|---|---|---|
| **causal** | **当前不可得**：S3 随机化 = off（R0 决策 5），无 propensity/positivity/overlap → 任何"哪条臂因何更优"的因果结论**不得写**；配对 replay ≠ causal | `causal`（**不得声称**） | `RD_DECISIONS.md §二 决策5`；`RD_THEORY.md §3 T5`（删除）；`RD_POLICY.md §6/§9-4` | 人类是否允许 S3 随机化（R0 决策 5） | `PKG-C`（C-5）/`PKG-U` |

---

## 3. 逐类明细（判定 / claim / witness / threshold_ref / package）

### 3.1 A 类 —— **当前不成立（条件性）**

- **判定条件逐项核**：① G2a 过 = 是（`RD_ROLLBACK.md §一`）；② 七硬门全过 = **否**（`coverage@loss` 无 live 值、G1 未闭合、成本门不可裁定）；③ 无需机制改动 = **否**（唯一非基线的 S2 需 A0→真 checkpoint 接线，属机制）；④ 仅测试 scope = 是（假设性）。
- **为什么不能因 G2a PASS 判 A**：A 的"可用"锚定是**策略效益 + 硬门全过**；G2a 只证明"artifact 固定点回滚在六类注入下行为正确且无假 complete"，是**机制前置**，不提供任何 arm 的 `coverage@loss`。故 A **不成立**。
- **claim_level**：`mechanism`（artifact-only）仅覆盖引擎层；策略效益只到 `model-conditional`。**不得**升级为 production-conditional。
- **witness**：`RD_ROLLBACK.md §一`（G2a/G2b PASS）；`RD_POLICY.md §7.2`（不可执行缺口）；`r4_candidate_points.csv` `LP-*` 三行 `coverage_source=UNMEASURED`。
- **threshold_ref**：`ε_fp/C_min/ρ_max/B_max/R_min/F_min` 全为 `R0-PLACEHOLDER`；**`coverage@loss` 无 live 观测 → 该阈值"无对象可判"，属逐类/逐项不足**。
- **action_package_ref**：`PKG-A`（Rd 后、须 G2a+G2b+硬门+阈值冻结+人类 canary 授权）。

### 3.2 B 类 —— **条件性（当前不可执行）**

- **判定条件逐项核**：① G2a 过 = 是；② 硬门"差一点" = **无法判定**（无 live coverage 可比较，`RD_POLICY.md §5.1`）；③ 仅阈值/配置/feature 可调 = **否**（唯一候选 S2 需 A0→真 checkpoint 接线；`RD_THEORY §3 T4` 证 density 不调度，调 density 不算 B）；④ ≤`E_low` = 待人类批。
- **结论**：B 是**候选目标类**（若接线完成、G1 与 live coverage 可得后，调 S2 预算/feature），**当前不可执行**。
- **claim_level**：`model-conditional`。
- **witness**：`RD_POLICY.md §3`（S2 not_wired）、`RD_WIRING.md §七`（A0 shadow-only）、`RD_THEORY.md §3 T4`。
- **threshold_ref**：`E_low=2d` 占位；`ρ_max/B_max/C_min` 占位；**"接线阈值"无 R0 门，属条件不足**。
- **action_package_ref**：`PKG-B`。

### 3.3 C 类 —— **条件性（未立项）**

- **判定条件逐项核**：① G2a 过 = 是；② 命中机制投资项 = 是（C-1 五时点未接 / C-2 同步 pre-action hook / C-3 session-leg / C-4 q builder+校准闭环 / C-5 S3 随机化+propensity）；③ >`E_low` = 待估；④ 人类 go/no-go = **未获**。
- **结论**：C 是**条件性目标类**；每子项独立 go/no-go，未立项。
- **claim_level**：`mechanism`（可行性）→ 效益 `model-conditional`。
- **witness**：`RD_THEORY.md §3`（T3/T5/T7）；`RD_ROLLBACK.md §九.2/§九.6`（event_loss 覆盖盲区、session-leg not_wired）；`RD_TRACE_SCHEMA.md §5.1`（post_exec≠pre-action）。
- **threshold_ref**：`E_low=2d` 占位；**`E_max`（机制投资预算上限）未定 → 不足**。
- **action_package_ref**：`PKG-C`。

### 3.4 D 类 —— **有界决定项（D1/D2 已定；D3 未触发）**

- **D1 `total_loss`：已定**——"加密/加密度能扛同时全损"不成立；G2a `total_loss` n=50 的 PASS = **诚实失败/不可恢复**（`RD_ROLLBACK.md §三`），与 Rc RCE-10（n=6，`A_d=C_d=0`）同向。属机制级结构性结论；仍为**有界决定**，重设计（异地/外部持久化）超出稀疏 checkpoint 范围。
- **D2 「人类回合中点 / 每回合 1 点」作产品决策点：已定**——代码全模块无 midpoint、producer turn=checkpoint 窗口（`RD_THEORY.md §2 C12/§3 T2`），不可观测。
- **D3（G2a 失败 → 引擎不可用）：未触发**——G2a PASS（`RD_ROLLBACK.md §一`；独立审计一致）。
- **claim_level**：D1/D2 = `mechanism`（结构性）；D3 = 不适用。
- **threshold_ref**：结构性判定**不需阈值**。
- **action_package_ref**：`PKG-D`。

### 3.5 U —— 两种形态按证据归位

- **U-BLOCKED（门不满足）**：G5 正式分类门 = 「阈值全冻结 + 硬门齐 + `n_main` 预注册」。现状：**`n_main=PENDING-PILOT`（未预注册，`RD_PREREG §四.2`）+ 七阈值占位（§三）** → **G5 No-Go**，正式 A/B/C 分类**不得发布**。
- **U-UNDECIDABLE（判据不全 / 人类待定）**：`coverage@loss` 未测（live 无故障注入、无真 checkpoint 可回滚 verify）、q 校准未测、S4 UNDECIDABLE、S5 后置、G1 未闭合、T1 未定；**逐类 `ε_fp` 上界 `0.0582>0.01`**（`AUDIT_REPORT §五.1`，是否要求逐类 = **人类待定，非 PREREG 门**）；**成本门 `B_max`(bytes/window) vs Rc(bytes/turn)+T1 未定 → 不可裁定**（`RD_POLICY §5.3`）。
- **claim_level**：n/a（**不得写红/绿**）。
- **action_package_ref**：`PKG-U`。

---

## 4. 当前既成类（一句话）

> **既成 = `U`（两形态并存）**：`U-BLOCKED`（G5 门未满足：`n_main=PENDING-PILOT` 未预注册 + 七阈值占位）+ `U-UNDECIDABLE`（live coverage/q/G1/T1 判据不全；逐类 `ε_fp` = 人类待定、成本门不可裁定）。**A 不成立、B/C 条件性、D1/D2 已定有界、D3 未触发、causal 不可得。**

---

## 5. 与规划期分类的差异（诚实登记，不改写规划原文）

| 项 | 规划期（`L5 §7`/`RD_FULL_PLAN §S7.3`） | 本次 R5（执行后） | 变化来源 |
|---|---|---|---|
| G2a/G2b | 未验 → 引擎真实性 `U` | **PASS（mechanism, artifact-only）** | R2 + 独立审计 |
| U 的首因 | `cui-panguan` 暂停（U-BLOCKED） | R0 已授权 → 首因转为 **G5 门未满足**（**`n_main` 未预注册 + 七阈值占位**）；逐类 ε_fp / 成本门属判据不全项（U-UNDECIDABLE / 人类待定） | R0 + R1–R4 |
| A | 条件性、"当前不成立（G2a 未验）" | **仍不成立**，但理由更新为"G1 未闭合 + 无产品可执行 sparse arm + 无 live coverage" | R1/R4 |
| D1 total_loss | 有界决定（Rc n=6 小样本，新注入复判） | **已定**（G2a n=50 诚实失败复判同向） | R2 |
| D3 | 条件性（G2a 失败） | **未触发** | R2 |
| S0/S1–S5 wiring | S0 wired，其余 not_wired | **不变**（S0 wired；S1–S5 全 not_wired） | R4 |
| causal | 不可得 | **不变**（S3 off） | R0 |

---

## 6. 冲突 / 未闭合（不自行调和成绿，交主线程 / GN-004）

> 以下为整合中发现的口径冲突或结构性未闭合。**本文件不做裁决**，原样登记。

1. **R3 状态（已收束，非冲突）**：`RD_THEORY.md §1/§4` 的 `PENDING-R1/R2` 是 R3 初始 code-only 时点快照；`RD_THEORY.md §9`（2026-11-23）**已回填 R1/R2**——T1/T6 已回填（T1 仍 `当前不可判定`、T6 仍 `保留`）、T2/T5/T7/T8 有 R1/R2 佐证且判定不变、T3 明确为「仍不可判定（无 B0 标签）」。**8 条判定计数不变（保留 1 / 修正 4 / 删除 2 / 当前不可判定 1）**，本 R5 以 `RD_THEORY §9` 为准。
2. **G1 基准的效力张力（未闭合）**：G1 是"live trace 分布 vs Rc 离线分布（n=5000）"的对齐；该离线分布来自 Rc O-sim（声明模型，本身 `model-conditional`），**不是真实生产分布**。⇒ 即便未来 live 生产规模 trace 对齐该基准，也只说明"与模型一致"，**不等于**"真实生产分布已对齐/可升 production-conditional"。升格定义需人类复核，本文件不调和。
3. **`event_loss` 的 checkpoint 覆盖盲区（机制级）**：被完全丢弃的写事件对 `runtime._checkpoint_locked` 不可见，checkpoint coverage 可读 `complete`；rollback 仍诚实 `partial`、无假 complete。故 G2a `event_loss` 的 PASS **不得**解读为"checkpoint 覆盖能发现事件丢失"。→ C 类候选。
4. **逐类 `ε_fp` 不足（人类待定，非 PREREG 门）**：整表 n=300 上界 `0.009936≤0.01` 成立；**单类 n=50** 时 0 事件上界 `1−0.05^(1/50)=0.0582>0.01` → 逐类不可判定（需扩样）。**PREREG 只锁整表 `n_fp=299`；是否要求逐类由人类裁定，不作当前 U-BLOCKED 依据。**
5. **成本门口径冲突**：`B_max` 是 logical bytes/**window**；Rc 成本是 bytes/**turn**；T1（turn↔window）当前不可判定 ⇒ 成本门**不可裁定**（不是通过也不是不通过）。
6. **session-leg 未接**：`UnwiredSessionLegExecutor` 恒 `partial`，双腿回滚永不 `complete`；G2a/G2b 仅 artifact 腿。
7. **R1 无"单轮全对齐"**：run1 `tools_per_turn` ALIGNED（7.0 vs 7.0）但 `checkpoint_bytes`/`write` 为 0；run2 `checkpoint_bytes` 可测（28B）但 `tools_per_turn` 3.5 vs 7.0 且 `checkpoint_bytes` 仍 probe-scale。**没有任何一轮同时满足核心对齐**。
8. **R2 模拟边界**：crash 为**进程内受控模拟**（非 OS kill）；`storage_window`/`silent_corruption` 仅证 artifact-observable fail-closed（"本该拒绝"的语义正确性需事件侧证据）；`total_loss` PASS=诚实失败≠恢复成功；G2b 的 A0 是 harness 建模决策、非生产 A0 策略本体。
9. **`RD_EVIDENCE_INDEX.md` 历史追加层**：§七（0 行/BLOCKED）、§七-B（224 行）、§七-C（59 行补跑）为时序追加；**以最新层（§七-C + 本次新增 R2/R3/R5/R6 节）为准**，早期层保留为历史。
10. **Rc 与本轮的比较对象不同**：`RC_REPORT §2.6` 的 `tools_per_turn` FAIL（中位 3.0 vs 7.0）是 Rc E 侧（夹具）；R1 run1 ALIGNED（7.0 vs 7.0）是 live。二者不是同一数据集，**不得互相覆盖**。

---

## 7. 口径红线自检（仅列名，均未被主张）

- 未把 **G2a/G2b mechanism PASS** 写成策略效益 PASS 或产品可用。
- 未把 **`model-conditional`** 写成真实九成/生产覆盖。
- 未以 **Rc 数字**替代 live 分类（Rc 只作对照）。
- 未把 **`n_main=PENDING-PILOT`** 写成已预注册。
- 未选产品默认 d、未承诺最优密度、未宣称因果。

---

## 8. 证据索引（本域）

| 内容 | 路径 |
|---|---|
| R0 预注册 / 决策 / trace schema | `RD_PREREG.md`；`RD_DECISIONS.md`；`RD_TRACE_SCHEMA.md` |
| R1 接线/影子/G1 | `RD_WIRING.md`；`run/G1_CORRECTION.md`；`run/trace/run-20261123T060839Z-rdb0-bd4cf2/{g1_metrics_corrected.json,g1_metrics.json,a0_summary.json,run_manifest.json}`；`run/trace/run-20261123T065654Z-rdb0-targeted-89b34a/{g1_metrics_corrected.json,g1_metrics.json,a0_summary.json,run_manifest.json}`（`*_corrected.json` 为当前值，`g1_metrics.json` 为历史） |
| R2 回滚 + 独立审计 | `RD_ROLLBACK.md`；`run/g2a/audit/AUDIT_REPORT.md`；`run/g2a/audit/audit_summary.json` |
| R3 理论 | `RD_THEORY.md §3/§9` |
| R4 策略 | `RD_POLICY.md`；`run/replay/r4_candidate_points.csv`；`run/replay/r4_policy_inputs.json` |
| 共享 schema / 规划 | `leaves/_SHARED_SCHEMA.md §五.6`；`leaves/L5_classify_action.md §7`；`RD_FULL_PLAN.md §S7` |
| Rc 对照（仅对照） | `test_reports/f38/rc_20261119/RC_REPORT.md` |
