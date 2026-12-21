# Rb+ 组账（GROUP LEDGER）· f38 · 2026-11-19

> **组级 lead**：f38 Rb+ 组级 lead（middle，本会话）。
> **口径**：本表 = 计划面 + 执行面（append-only）；运行期事实面 = 各叶证据目录 + F40 证据。冲突时以事实面为准。
> **不自闭合**：本账完成 ≠ f38 闭合。

---

## §一 工作流状态（三值 + 四值）

| 工作流 | owner | 依赖 | 交付物 | 状态（四值） |
|---|---|---|---|---|
| **P0 PREREG** | GL | — | `RB+_PREREG.md` | **PASS（G0 冻结）** |
| **O oracle** | O 叶 | P0 | `O/RB+_ORACLE.{md,json}` | **PASS（G1）** |
| **R replay/rig** | R 叶 | P0 | `R/RB+_REPLAY.md` + `R/rig/**` | **PASS（G4）** |
| **F field schema** | F 叶 | P0 | `F/RB+_FIELD_SCHEMA.md` + schema | **PASS（旁路）** |
| **H1 低 p** | H1 叶 | O + R | `H1/RB+_H1.{md,json}` | **FAIL（C5/C6/C8）· G2 PASS** |
| **H2 must-protect** | H2 叶 | R | `H2/RB+_H2.{md,json}` | **PASS（G5，7/7）** |
| **D 诊断** | D 叶 | O + H1 | `D/RB+_DIAGNOSIS.{md,json}` | **G3 = 不改算法（非模型归因）** |
| **Report** | GL | H1/D + H2 | `RB+_REPORT.md` | **已落盘（GL）** |

**拓扑声明（每轮复核）**：P0 后 **O / R / F 三线并行**（结构上限 3，实际宽度按资源门）；H1 依赖 O+R，与 H2（依赖 R）并行；D 后置；Report 汇合。资源门：`avail ≥ 6144MB`；本轮开工实测 `avail ≈ 14280MB`、`Total ≈ 27692MB`（2026-11-19）。

---

## §二 子代理台账（`task_id` 链）

| 阶段 | `subagent_type` | description | actual agent id（逐字） | 来源 | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| P0 / GL | 主线程（非 subagent） | 组级 lead / PREREG / 组契约 / 组账 | 本会话 | — | 本文件 | 进行中 |
| O | `general` | O oracle 审计 | **`ses_e0e201e78ffeQ3Mt6CI8fGy2wl`** | `task` 返回 `task_id` | `O/` | **已完成（G1 PASS）** |
| R | `general` | R replay + rig | **`ses_e0e1fcaaaffe5mVfMaq7SJ3dna`** | 同上 | `R/` | **已完成（G4 PASS）** |
| F | `general` | F field schema | **`ses_e0e1f7e3affexUdm6Re295t0bP`** | 同上 | `F/` | **已完成（PASS/旁路）** |
| H1 | `general` | H1 低 p | **`ses_e0e066bd4ffebvxh4Ds4a7aDh3`** | 同上 | `H1/` | **已完成（FAIL/G2 PASS）** |
| H2 | `general` | H2 must-protect | **`ses_e0e0627b8ffelCvvFqy3HtNWiN`** | 同上 | `H2/` | **已完成（G5 PASS）** |
| D | `general` | D 诊断 | **`ses_e0df26048ffeKuEZLIQ3eFy4Bb`** | 同上 | `D/` | **已完成（G3 不改算法）** |

**规则**：只从 `task` 工具结果逐字抄录；未见到 → `当前不可判定`；**不编造 `ses_`**。

---

## §三 残余 / 未判定登记

| # | 项 | 状态 | 说明 |
|---|---|---|---|
| R-1 | 滑块与 `p_true` 轴对齐 | **设计缺口** | 本轮不修；Report §7 限制节 |
| R-2 | `p=0.70` 档 | **无实测** | 只有 0.40/0.80；H1 只做插值披露 |
| R-3 | H2 可靠率 | **不可声明** | 独立试验数不足；只写"指定场景通过" |
| R-4 | field (L2) | **不可达** | 无 field 数据；唯一保留攻击"未有广泛实证" |
| R-5 | RT-H0-04 | **仍 FAIL** | 本轮不改 frozen oracle；不宣称通过 |
| R-6 | undo / G-21 | **不在本任务** | 另案；本轮零接触 |

---

## §四 决策日志（每次加跑必写：它改变哪个 gate/决策）

| # | 时间 | 决策 | 理由 | 影响 gate |
|---|---|---|---|---|
| D-1 | 2026-11-19 | `p_refuse = 0.20`、`τ = 0.20`、`C=0.25L` | 损失矩阵无差点；`.20` 档 gap 最小；`.40` 以上为拒绝域 | G0 |
| D-2 | 2026-11-19 | H1 取四低档、5 seeds、N=10k/2k/1k/500 | PREREG §四；±20% 相对误差 + ~100 正例/档 | G2 |
| D-3 | 2026-11-19 | H2 取 DR-01/02/03/04/05/07/08（7 案） | 覆盖崩溃/半写/坏补丁/损坏/越界/事件/二次崩溃；DR-06 可选 | G5 |
| D-4 | 2026-11-19 | 先 O/R/F 三线并行，H1/H2 第二批，D 第三批 | 关键路径 O→H1→D 与 R→H2 并行；F 旁路 | G6 |
| D-5 | 2026-11-19 | 不使用真实 provider | 指导 §7/F40 资源纪律；纯本地 | — |
| D-6 | 2026-11-19 | **AMENDMENT-01**（H1 前）：补高 p 块 / C5 重定义 / 等档权 / abstain / 6 档支撑 / 收敛块 | O 审计发现 PREREG 内部不一致（C5 引用 `.40` 但无样本；`p=.20` 是损失无差点；pooled 权重未定）；**H1 数据点为 0 时冻结** | G0/G2 |
| D-7 | 2026-11-19 | C8 门 `.10L` 与 `C=.25L` 互斥记为 **PREREG 门缺陷（D-T1）**，不事后改 | H1 CVaR95 ≈ `.2522`；D 2d；如实写限制 | G2/G3 |
| D-8 | 2026-11-19 | **不改算法**（G3） | gap ≤0.0069、oracle 同病、2a/2b 不成立；2c/2d 成立 | G3 |
| D-9 | 2026-11-19 | H1 判 **FAIL**、H2 判 **PASS**、整体停 **L0 + H2-L1 局部** | 不达完整 L1（H1 仍 mock）；不宣称 f38 闭合 | G6 |

---

## §五 预算与变更（冻结）

- 算法改动：**≤1 次**（仅 D 模型归因成立）；样本 top-up：**≤1 次**（仅 G2）。
- 时间墙：case ≤120s / whole ≤300s / step/stall 30s；L1 总时间盒 = 2 周。
- 已用：P0 = 1 轮；算法改动 **0/1**；样本 top-up **0/1**（G2 未触发）；H1/H2/D 全部经 F40，单案/整轮均未超墙。

---

## §六 组级交接（三段）

- **(1) 工程过程**：读四锚 + note + `_contract` + 指导文件 + H0 校准三件套 → 冻结 G0 PREREG → 写组契约/组账 → 拉起 O/R/F（本段写时尚未 spawn）。
- **(2) 交接状态**：**G0/G1/G2/G4/G5 = PASS**；H1 = **FAIL（C5/C6/C8）**；D = **不改算法（G3）**；**G6 = 未达完整 L1**；Report 已落盘；三值 = **未闭合**。
- **(3) 最终结果**：见 `RB+_REPORT.md §10` claim 表；H2 7/7 PASS（预注册集内），H1 低 p 保守/收敛成立但阈值/regret 不达；不改算法；RT-H0-04 仍 FAIL；**不宣称 f38 闭合**。

