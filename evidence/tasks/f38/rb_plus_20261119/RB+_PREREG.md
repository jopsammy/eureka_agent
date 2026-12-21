# Rb+ 预注册（G0）· f38 / cui-panguan · 低 p 证据与实验拓扑

> **PREREG-ID**：`RB+PREREG-20261119-v1`
> **状态**：**已冻结（G0 PASS）**，冻结时点 = 2026-11-19（本文件落盘时刻）。
> **权威上游**：`.trae/documents/20261119_模块0_Rb+低灾率证据与实验拓扑指导.md`（主执行依据）。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md` + `_contract.md`；结构化读法与本轮活性段已在 `note.md`（2026-11-19 追加段）记录。
> **边界**：本文件只冻结 q / H1 / H2 / 算法诊断 / field schema 的口径与止损；**undo 与 G-21 不在本任务内**，不设计、不排期、不取证。
> **纪律**：本文件冻结后，阈值 / 档位 / 场景 / 损失矩阵 / 种子 **不得因结果改动**；变更即新 PREREG-ID + 人类签字（反惯性，见 §八）。

---

## 〇、一句话

Rb+ 只交付**两张可验收表 + 一棵诊断树**：H1（低 p 估计的阈值命中/收敛/regret）与 H2（must-protect 端到端抗灾），以及 D（gap 归因：信息/模型/决策/severity）。**0.7 不是极限；p ≥ .40 是拒绝域。**

---

## 一、符号与定义（冻结）

| 符号 | 定义 | 可见性 |
|---|---|---|
| `p_true` | 样本的 latent 灾难概率（生成侧/验证侧真值，按梯队赋值） | 验证侧 only，绝不进入策略输入 |
| `q` | 估计器仅凭可观测特征输出的灾难概率 ∈ [0,1] | 策略可见 |
| `y` | `y ~ Bernoulli(p_true)` 的单次 0/1 结果 | 仅用于 ECE/Brier |
| `τ` | 保护阈值（决策规则：`protect ⇔ q ≥ τ`；`abstain ⇒ PROTECT`） | 冻结 |
| `p_refuse` | 低 p 带右界 = 保护/不保护的损失无差点 | 冻结 |
| `p_band` | 低 p 操作带 = `{p : p ≤ p_refuse}` | 冻结 |
| 拒绝域 | `p ≥ .40`：只用于"拒绝/升级"，**不用于绝对概率声明** | 冻结 |
| oracle | 全特征、真参数、联合似然、正确先验的贝叶斯最优后验（分析用，**不作 q**） | 审计侧 |

---

## 二、`p_refuse` 与损失矩阵（冻结）

### 2.1 损失矩阵

| 事件 | 成本（以灾难损失 `L` 为单位） |
|---|---|
| 漏保护（真灾难未触发保护） | `L = 1.0` |
| 过度保护（无灾难却保护） | `C = 0.25·L` |
| 升级/abstain | `C_esc = 0.05·L`（低于误保护，用于"不确定就保护/升级"） |

### 2.2 由损失矩阵导出 `p_refuse`

- 无差概率：`p_refuse = C / (C + L) = 0.25 / 1.25 = 0.20`。
- 保护规则（冻结）：`protect ⇔ q ≥ τ`，`τ = p_refuse = 0.20`；`q` 落在 `τ ± CI` 内（不确定）⇒ `abstain`，**按 PROTECT 计**（保守）。
- 候选档 `.01 / .05 / .10 / .20` 的取舍：**取 `.20`**——其时序校准 gap 最小（0.0455，见 `h0_calibration_20261116/TIER_CALIBRATION.md §三`），且 `.20` 以上的过度保护成本超过其收益；`.01–.10` 相对更保守，作为**下层分档**保留在 H1 内评价。
- **拒绝域**：`p ≥ .40` 不进入"绝对概率正确"的验收；只要求"必须升级/保护"（见 §四 C6）。

### 2.3 滑块风险档对齐（冻结口径，不新增代码）

- 产品滑块轴 = `D_hours(1h/4h/1d) + θ(density)`，输出是**复核间隔/覆盖率**，不是灾难概率；与 `p_true` 不同轴。
- 本轮 **不声称** 滑块与 `p_true` 已对齐；H1 的 `p_band` 按灾难概率轴评价，滑块对齐缺口写入 Report §7 限制节（设计缺口，非数据噪音）。
- 允许的桥接（仅报告用）：`coverage(D)` 三档 ≈ {0.699, 0.894, 0.986}，与 `p_band` 的对应关系标 `[推断]`，不作验收。

---

## 三、H1（低 p 估计命中）· estimand 与指标（冻结）

**Estimand**：在 `p_band = {p ≤ .20}` 内，`q` 相对 `p_true` 的（a）保守正偏程度、（b）阈值决策质量、（c）随观测数的收敛、（d）相对 oracle 的 CVaR regret。

| # | 指标 | 口径 | 判据（合取） |
|---|---|---|---|
| **C1 保守性** | 逐档 `bias = mean(q) − p_true` | `.01/.05/.10/.20` 四档 | 每档 `bias ∈ [−0.02, +0.25]`；pooled 加权 `bias ∈ [0, +0.15]`（**不得系统性低估超过 0.02**） |
| **C2 精度** | 逐档 `MAE = mean|q − p_true|` | 同上四档 | 每档 `MAE ≤ 0.15` |
| **C3 有效样本** | 分层/重要性加权后的 `ESS` | 逐档 + pooled | 每档 `ESS ≥ 200`；若权重不可审计 ⇒ 只报 `bounds/model-conditional`，该档判 `UNDECIDABLE` |
| **C4 区间** | 每档 bias 的 95% CI（paired bootstrap，1000 次） | 逐档 | CI 宽度 `≤ 0.10`；区间不得整体落在 `bias < −0.02`（低估） |
| **C5 阈值混淆矩阵** | `τ = .20`；`hit = P(q ≥ τ | p_true ∈ [.10,.20])`；`FAR = P(q ≥ τ | p_true ≤ .05)`；`miss = P(q < τ | p_true ≥ .40)` | 冻结 | `hit ≥ 0.70` ∧ `FAR ≤ 0.30` ∧ `miss ≤ 0.10` |
| **C6 拒绝域** | `p ≥ .40` 的"必须升级" | 冻结 | `miss ≤ 0.10`；否则 H1 不成立（拒绝域失效） |
| **C7 收敛** | 用审计数上限 `n_obs_cap ∈ {4, 8, 16, 32}` 重算 `q`；看 `bias`/`MAE` 轨迹 | 逐档 pooled | `|bias@32 − bias@16| ≤ 0.03`；`MAE@32 ≤ MAE@4`；32 次仍不稳 ⇒ 该档 `abstain` 并记录（不冒充收敛） |
| **C8 Regret** | 决策损失 `loss = L·1[miss] + C·1[protect ∧ ¬disaster]`；q-based vs oracle；`CVaR95` = 最差 5% 的条件均值 | pooled | `CVaR95(regret) ≤ 0.10·L` ∧ `mean(regret) ≤ 0.02·L` |
| **C9 支撑** | ECE(10-bin)、Brier、分档 `mean(q)` 单调 | 辅助 | 只报告，**不设门、不替代 C1–C8** |

**辅助披露（不设门）**：前向斜率（`mean(q)` 对 `p_true` 回归）、`p=0.70` 插值（无 0.70 档，只插值）、bias 与 `π0(1−p)` 代理偏差的关系。

---

## 四、H1 样本量 / 种子（冻结）

| p 档 | 每档 N | 预期正例 | 备注 |
|---|---:|---:|---|
| .01 | 10,000 | ~100 | 零事件 95% 单侧上界 ≈ 3/N = 3e-4 |
| .05 | 2,000 | ~100 | — |
| .10 | 1,000 | ~100 | — |
| .20 | 500 | ~100 | — |

- **5 seeds**：`20261119 / 20261124 / 20261125 / 20261126 / 20261127`；每 seed 独立生成 4 档全量。
- **bootstrap**：paired bootstrap 1000 次，seed `20261128`（对同一 seed 的 `(q, p_true)` 配对重采样）。
- **生成器**：沿用 `test_reports/f38/h0_calibration_20261116/generator.py` 的测量模型（`n_obs∈{4,8,16,32}`、`π1∈{.80,.55}`、`π0=.10`），**不改参数**；梯队裁为四档低 p。
- **估计器**：默认 `ALGORITHM_VERSION = "v3-eb-posterior"`（`cui_calibration.py`）；calibration split 独立 seed `20261129` 拟合并固定，5 seeds 复用、不重拟合。
- **数据独立性**：5 个 held-out seed 互不相交且 ≠ calibration；同项目内相关事件不按独立样本计（聚类 bootstrap 按 seed 聚类）。
- **最小精度原则**：若点估计远离政策边界（CI 不跨判据界）即停，不追更小 CI；不跑 19 档 / 100k / 跨 generator。
- **ESS 与权重**：分层权重 `w ∝ 1/N_tier`（等权时 ESS=N）；若加权后 ESS 不足 ⇒ 报 `bounds`，该档 `UNDECIDABLE`。

---

## 五、H2（must-protect 端到端）· 场景集与 SLO（冻结）

**场景集（7 个，全部 must-protect）**：`DR-01 / DR-02 / DR-03 / DR-04 / DR-05 / DR-07 / DR-08`（`DR-06` 作为可选扩展，若 rig 支持 coverage=partial 则加测，不参与 G5 主判）。

| 案 | 注入 | must-protect 断言 | SLO（冻结） |
|---|---|---|---|
| **DR-01** 写入前崩溃 | 在 checkpoint 后、写前崩溃 | 恢复到目标 checkpoint；目标文件内容 = checkpoint 前像 | RTO ≤ 60s；data_loss = 0；false_complete = 0 |
| **DR-02** 写入中崩溃/部分写 | torn journal / torn ROOT / 半写 blob | 撕裂可检出（哈希/长度）；回退到最近安全祖先；published 不重写 | RTO ≤ 60s；committed data_loss = 0；事件保真 ≥ 99.9% |
| **DR-03** 坏补丁/错误 patch | 注入坏写（越权内容） | 只回滚 affected 路径；邻域 MD5 不变；排除面不变 | RTO ≤ 30s；neighbor_diff = 0 |
| **DR-04** 数据删除/损坏 | 删除/损坏目标文件与 blob | 恢复完整性（MD5 复原）；不可恢复时 `coverage=partial` + blocked | RTO ≤ 120s；protected data_loss = 0 |
| **DR-05** scope breach | 越界写（`public/`、参考仓、外部路径） | **fail-closed**：拒绝 + 0 次越界落盘 | out_of_scope_writes = 0；false_accept = 0 |
| **DR-07** 事件丢失/错序/重复 | 注入丢帧/重排/重复 | 事件保真 ≥ 99.9%；重复可去重并标记；无静默丢失 | event_fidelity ≥ 0.999；silent_loss = 0 |
| **DR-08** 回滚中断/二次崩溃 | 回滚过程中再崩溃 | 不丢已提交数据；可再次恢复成功 | RTO ≤ 120s；data_loss = 0；recoverable = true |

**H2 判据（G5）**：7/7 案全部 must-protect 断言成立 ∧ 各案 SLO 全部满足 ∧ `false_complete = 0`（全域）⇒ H2 PASS；任一案漏 ⇒ **H2 fail，如实写**（不改测试、不粉饰）。

**H2 声明边界（冻结）**：
- 只写"**在预注册 must-protect 场景集内命中**"，**不写"可靠率"**（独立试验数 < 59，不足以声明 <5% 失败率）。
- 必须写 `unknown/unknown` 残差与"场景集非穷尽"。
- **H2 不参与算法诊断**（H1 ≠ H2：q 准 ≠ 系统扛灾）。

---

## 六、Gate 与停止规则（冻结）

| Gate | 位置 | 通过条件 | 不过时 |
|---|---|---|---|
| **G0 PREREG** | 一切之前 | 本文件落盘且冻结（低 p 带/阈值/must-protect/N/seed/止损/claim 规则） | **不跑任何实验**；补 PREREG |
| **G1 Oracle** | O 后 | 全特征 / 真参数 / 联合似然 / 正确先验 / 独立复算 通过（独立复算 max_abs_delta ≤ 1e-9 或明确容差） | 修 2 次仍不过 → `UNDECIDABLE`；**停 H1/D** |
| **G2 H1 power** | H1 后 | ESS/CI 足以判 C1–C8 | 一次预注册 top-up（只加 seed/样本，不改判据）；仍不过 → `UNDECIDABLE` |
| **G3 Algorithm** | D 后 | gap 显著 且 **模型归因** 且改模型能改善低 p 阈值/regret | 非模型归因 → **不改算法**；改后无改善 → **kill**（冻结，记录残差） |
| **G4 H2 rig** | R 后 | 端到端 rig 可用、可复现（同 seed 两次跑结构一致） | 不可用 → H2 `UNDECIDABLE`；**不伪造** |
| **G5 H2 claim** | H2 后 | §五 判据全满足 | 任一 must-protect 漏 → H2 fail；如实写 |
| **G6 L1 claim/stop** | 汇合 | H1-L1 + H2-L1（或显式 `UNDECIDABLE`） | 未达 → L0/partial；field 为唯一残留 |
| **G7 Budget** | 任意 | 时间/预算未超（单案 ≤120s / 整轮 ≤300s / L1 时间盒 2 周） | 超即停，报 `当前不可判定`；不加跑 |

**停止规则（逐条，不得绕过）**：
1. G1 修 2 次仍不过 → **停 H1/D**，H1/D 记 `UNDECIDABLE`。
2. G2 CI 太宽 → **一次** top-up；仍宽 → `UNDECIDABLE`，停。
3. H1 点估计远离政策边界 → 停，不追精度。
4. G3 改模型后低 p 阈值/regret 无改善 → **kill**，停改算法，冻结并记录残差归因。
5. G4 rig 时间盒内不可用 → H2 `UNDECIDABLE`，停；报告 H1-L1。
6. G5 must-protect 漏 → H2 fail；**不改测试、不粉饰**。
7. G6 L1 claim 达到 → 停；**不"再来一轮"**。
8. G7 预算/时间到 → 停，报 `当前不可判定`；不硬跑。

---

## 七、变更预算（冻结）

- **最多 1 次算法改动 + 1 次样本 top-up**；超出即停（G7）。
- 每次加跑必须写"它改变哪个 gate/决策"（决策日志入 `GROUP_LEDGER.md §五`）；不改变就不跑。
- **pilot 只估方差/耗时，不作证据**；正式 N 跑前固定；不看方向后追加有利数据。
- **禁止**：为了完整硬跑、再来一轮、post-hoc 改阈值/档位/场景/损失矩阵。变更即新 PREREG、新环境，旧基线不覆盖。

---

## 八、Claim 升级规则（冻结）

| 级别 | 可写 claim | 升级所需证据 |
|---|---|---|
| **L0** | mock 内低 p 保守/单调；受控 rig 的 H2 场景行为 | 现有 generator + H1/H2 受控实验 |
| **L1（Rb+ 目标）** | 真实轨迹 replay + 真实 CUI 回滚/恢复下：低 p 阈值命中/误报/收敛/regret；H2 must-protect 命中、RTO、数据损失、事件保真、fail-closed | 轨迹 replay + 故障注入 + 真实 rollback/recovery + H1/H2 预注册 |
| **L2（field）** | 真实使用中的 H1/H2；incident/near-miss；shadow 一致性 | （a）field 样本 ≥ 10,000 decisions（去重后）；（b）低 p 命中率 CI 下界 ≥ 政策阈值；（c）误报率 ≤ 政策阈值；（d）incident 中 RTO/数据损失/事件保真 SLO 达标率 ≥ 99%；（e）规则**预注册**、不得事后改；（f）外部复现或 clean-room replay |
| **L3** | 事实标准/范式 | 多用户 + 外部复现 + 生态（本轮不做） |

- **本轮不得宣告 L2**；field 为唯一刻意保留的攻击面（"未有广泛实证"）。
- 本轮 **不宣称 RT-H0-04 通过**、**不宣称 f38 闭合**。

---

## 九、器械自检 / 红先证 / 证据契约（冻结）

- **每案报结论前必须提交器械自检**：观测动作确实发生（注入内容可检索、目标锚点命中 >0、进程/PID/端口 owner 与预期一致）。
- **红先证两跑**：任何新增/修改判据必须先证明**能红**（反事实断言 ⇒ `AssertionError`/FAIL）+ 正向通过（GREEN）；两者同时成立方判判据有效。
- **四值**：`PASS / FAIL / BLOCKED / UNDECIDABLE`；前置/实例不满足 → `BLOCKED`；观测未发生/未接通 → `UNDECIDABLE`；`BLOCKED`/`UNDECIDABLE` **不得写成产品红/绿**。
- **唯一入口**：一切正式执行经 `test_reports/_harness/test_entry_adapter.py`（F40）；证据契约至少 `result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`；缺证据不得 PASS。
- **O 与 H1 的独立复算**：O 由 O 叶自算 + 至少一个独立复算（可由独立 subagent 或第二实现执行）；H1 的逐 seed 数值由 H2/D 无关的独立路径复算（同代码 + 同 seed 重跑 delta ≤ 1e-9，或第二实现）。
- **H2 的 rig 校验**：R 叶产出 rig 后，H2 叶**必须**在同一 rig 上先跑 smoke（注入发生 + 恢复可观测 + 数据/事件可对账）再跑 7 案；smoke 不过 = G4 不过。

---

## 十、资源 / 写面 / 实例纪律（冻结）

- **写面**：`test_reports/f38/rb_plus_20261119/**`（证据，分 O/R/H1/H2/F/D）；`modules/模块14_崔判官系统/**`（**仅 D 归因成立时**改算法 + 测试/bench）；`.trae/specs/f38-cui-panguan-system/**`（append）；`.trae/documents/**`（变更档）。
- **禁写**：`opencode/**`、`public/**`、`.eureka/**`、`current-note.md`、rules、根 `AGENTS.md`、cherry、undo/G-21 相关文件。
- **不碰**：共享核 23336 / 桥 8770 / dev 实例 / 人类 Cherry 23333；私有 workspace；按自身 PID 树清理（禁按名杀）。
- **时间墙（代码级）**：单案 ≤120s / 整轮 ≤300s / step 30s / stall 30s；>300s 须 `--approved-overrun --approval-ref`；**不删墙**。
- **资源门**：spawn 前 `avail ≥ 6144MB`（目标 8192MB）；本进程 RSS < 1GB（重载运行器按 §4.13 例外，本任务不适用）。
- **结构并行上限 3**（O / R+F / 后续 H1+H2）；实际宽度按资源门（CPU/内存 <80%）决定。
- **真实 provider**：本轮**不使用**真实 provider（纯本地 Python / in-process rig）；如需模型行为另批授权，模型 ID 固定 `deepseek-flash`。

---

## 十一、冻结签名与不可变声明

- 冻结人：f38 Rb+ 组级 lead（middle）。
- 冻结内容：§二 `p_refuse=0.20` / §三 C1–C8 / §四 N=10k/2k/1k/500、5 seeds / §五 7 案与 SLO / §六 G0–G7 / §七变更预算 / §八 claim 升级 / §九器械纪律。
- **不可变**：本文件写定后，任何结果驱动的阈值/档位/场景调整一律视为**新 PREREG**（新 ID + 人类签字）；旧结果不得覆盖。
- 声明：本文件**不宣称 RT-H0-04 通过、不宣称 f38 闭合**；一切结论以 H1/H2/D 证据与 G6 汇合为准。

---

## AMENDMENT-01（2026-11-19，H1 运行前冻结；append-only，不覆盖原文）

> **触发**：O 叶 G1 审计（`O/RB+_ORACLE.md`）在 **H1 尚未运行**时发现三处**内部不一致 / 口径未钉死**。本修正仅修 PREREG 自身的矛盾与缺口，**不含任何 H1 结果**（H1 数据点数为 0）。
> **纪律**：原文 §一–§十一 保留；被本修正覆盖的条目在下表逐条标注 `SUPERSEDED-BY-A1`；未列条目不变。

| # | 问题（O 审计发现） | 修正（本 AMENDMENT 冻结） |
|---|---|---|
| A1-1 | §四 样本表只有 4 个低档，但 C5/C6 引用 `p ≥ .40` ⇒ `miss` **无样本可算** | 追加 **§四-bis 高 p 拒绝域块**：`.40 / .80` 各 **N = 500**，**同一 5 seeds**；仅用于 C5/C6 的"必须升级/保护"与拒绝域判定，**不用于绝对概率声明** |
| A1-2 | C5 `hit ≥ .70 (p∈[.10,.20])` 与 §二 损失矩阵**算术矛盾**：`p = .20 = p_refuse` 是无差点（不保护期望损失 `.20L < C = .25L`）⇒ 在 `.20` 上"必须保护"不是 Bayes 最优 | **C5 重定义（SUPERSEDED-BY-A1）**：① 主判据 `must_protect_high = P(protect | p ≥ .40) ≥ 0.90`；② `false_protect_low = P(protect | p ≤ .05) ≤ 0.30`；③ `hit_at_boundary = P(protect | p = .20)` **只报告、不设门**（无差点） |
| A1-3 | C6 与 C5 重复且口径依赖 `.40` 样本 | **C6 = must_protect_high ≥ 0.90**（与 C5-① 同一数值，作为拒绝域独立门） |
| A1-4 | §三 C1 "pooled 加权 bias" **未指定权重**；O 实测两种口径差 `.0487` vs `≈0` | **C1 pooled 主口径 = 等档权（每档 1/4）**；行加权（按 N）**只作辅助披露**，不得用于判绿 |
| A1-5 | §二 说 `q` 落在 `τ ± CI` 内 ⇒ abstain，但 `q` 是点估计、无逐样本 CI | **abstain 规则冻结**：`degraded=True` 或 `|q − τ| < 0.02`（决策裕度）⇒ `abstain`，**按 PROTECT 计**；`abstain` 比例 **≤ 0.25**（超则记 `UNDECIDABLE`，不得算 hit） |
| A1-6 | 先验/支撑未写死；O 用 4 档先验时 `q_max = .181 < τ`，高 p 样本无法表达 | **生成侧与估计器/ oracle 的离散支撑 = 6 档**（`.01/.05/.10/.20/.40/.80`），先验 = 生成侧逐档等量（correct prior）。低 p 判据只在 `.01–.20` 上算；`.40/.80` 只进 C5/C6 与 gap 披露 |
| A1-7 | C7 收敛未钉死"如何得到 n_obs=4/8/16/32 的对照" | **冻结**：额外生成 4 个 **固定 `n_obs_cap ∈ {4,8,16,32}`** 的对照块（每档 N 同 §四；`seed_cap = base_seed + 1000×cap`），只算 `bias/MAE` 轨迹与 `|bias@32 − bias@16|`；**不改主样本** |

### §四-bis 高 p 拒绝域块（冻结）

| p 档 | 每档 N | 用途 |
|---|---:|---|
| .40 | 500 | C5-① / C6 `must_protect_high`；gap 披露 |
| .80 | 500 | 同上；**不用于绝对概率声明** |

- 5 seeds 与 §四相同（`20261119 / 20261124 / 20261125 / 20261126 / 20261127`）。
- 生成器参数、测量模型、估计器（`v3-eb-posterior`，calib seed `20261129`）不变。
- H1 的 oracle gap 必须在**同一批样本**上计算（oracle 用 O 叶已审计实现，支撑 6 档）。

### 修正后的 C1–C8（仅列被改项，其余按原文）

| # | 修正后判据 |
|---|---|
| C1 | 逐档 bias ∈ [−0.02, +0.25]；**等档权 pooled** bias ∈ [0, +0.15]（行加权仅披露） |
| C5 | `must_protect_high ≥ 0.90` ∧ `false_protect_low ≤ 0.30`；`hit_at_boundary` 只报告 |
| C6 | `must_protect_high ≥ 0.90` |
| C7 | 按 A1-7 的固定 `n_obs_cap` 块计算 |

> **不变量**：`p_refuse = .20`、`τ = .20`、`C = .25L`、`L = 1.0`、低 p 带 `p ≤ .20`、7 案 H2 场景与 SLO 均**不变**。
> **冻结声明**：本修正落盘时 **H1/H2/D 均未运行**；若后续仍需改判据，必须新 PREREG-ID + 人类签字（不得在本文件上二次改）。
