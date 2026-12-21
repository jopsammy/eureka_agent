# Rb+ 组级契约（GROUP CONTRACT）· f38 · 2026-11-19

> **组级 lead**：f38 Rb+ 组级 lead（middle）。
> **上游**：`test_reports/f38/rb_plus_20261119/RB+_PREREG.md`（G0，已冻结）+ `.trae/documents/20261119_模块0_Rb+低灾率证据与实验拓扑指导.md`。
> **性质**：本文件是组内**唯一**的组级签约（交付物 / 消费者 / 验收 / 基线 / 回退 / 依赖 / 成本窗口）；叶级细节在各叶 `*_DESIGN.md` / `*_RESULT.md`。
> **不声明闭合**：组级 lead 不自闭合；最终验收归上级/人类。

---

## 一、组级基线（所有叶共享）

| 项 | 冻结值 | 来源 |
|---|---|---|
| 低 p 带 | `p_band = {p ≤ 0.20}` | PREREG §二 |
| 保护阈值 | `τ = 0.20`；`abstain ⇒ PROTECT` | PREREG §二 |
| 梯队 | `.01 / .05 / .10 / .20`（低 p）；`.40 / .80` 仅拒绝域/对照 | PREREG §三/§四 |
| 生成器 | `test_reports/f38/h0_calibration_20261116/generator.py` 测量模型，**参数不改** | H0-CALIB DESIGN |
| 默认估计器 | `cui_calibration.ALGORITHM_VERSION = "v3-eb-posterior"` | `modules/模块14_崔判官系统/cui_calibration.py` |
| 判据 | PREREG §三 C1–C8 / §五 H2 断言与 SLO | PREREG |
| 证据根 | `test_reports/f38/rb_plus_20261119/{O,R,H1,H2,F,D}/` | 本文件 §三 |
| 执行入口 | `test_reports/_harness/test_entry_adapter.py`（F40），**唯一** | AGENTS §4.13 |
| 时间墙 | case ≤120s / whole ≤300s / step 30s / stall 30s | PREREG §十 |

**组级不变量**：
1. 不伪造 PASS；`BLOCKED` / `UNDECIDABLE` 不写成产品红/绿。
2. 不改 `public/`、`opencode/`、`.eureka/`、rules、AGENTS、current-note、cherry；不碰 undo / G-21。
3. 不碰共享核 23336 / 桥 8770 / dev / 人类 Cherry 23333；按自身 PID 树清理。
4. 不改 PREREG 阈值/档位/场景/损失矩阵；算法改动最多 1 次（仅 D 归因成立时）。
5. 每个叶必须：器械自检 + 红先证两跑 + 四值判定 + 证据九件套；缺一不得 PASS。

---

## 二、叶契约（角色 / 边界 / 交付物 / 消费者 / 验收 / 回退 / 依赖 / 成本）

### L-O · Oracle 审计叶

| 项 | 内容 |
|---|---|
| 角色 | 叶（独立审计）；**不得**改产品判据/registry/`_contract` |
| 边界 | 只做 oracle 审计：全特征、真参数、联合似然、正确先验、独立复算；**不跑 H1 主样本、不跑 H2** |
| 交付物 | `O/RB+_ORACLE.md`、`O/RB+_ORACLE.json`（逐项检查 + 数值 + max_abs_delta + 独立复算路径）、`O/f40/**` |
| 消费者 | H1 叶（gap 基线）、D 叶（归因）、组级 Report |
| 验收 | G1：五项全过；独立复算 `max_abs_delta ≤ 1e-9`（或声明容差）；红先证证明审计能红（注入错误先验/漏特征 ⇒ 断言 FAIL） |
| 失败回退 | 不过 → 修 **2 次**；仍不过 → `UNDECIDABLE`，**停 H1/D**（叶必须显式回传闸门包） |
| 拓扑依赖 | 仅 P0；与 R / F 并行 |
| 成本窗口 | 轻；单案 ≤120s / 整轮 ≤300s；目标 ≤15min 墙内完成 |

### L-R · 最小 realistic replay 叶

| 项 | 内容 |
|---|---|
| 角色 | 叶（rig owner）；H2 叶复用其 rig |
| 边界 | 一条真实轨迹 replay + 真实 CUI 回滚/恢复；**不跑 7 案全量**（H2 做），但要交付可复用的 rig + smoke |
| 交付物 | `R/RB+_REPLAY.md`、`R/rig/**`（可执行脚本 + 私有 workspace 初始化/清理）、`R/RB+_REPLAY.json`、`R/f40/**` |
| 消费者 | H2 叶（直接复用 rig）；组级 Report（L0→L1 关 mock-only） |
| 验收 | G4：rig 可用、可复现（同 seed 两次跑结构一致）；replay 目标文件 MD5 前后对账；回滚/恢复真实发生（器械自检）；smoke 注入发生 + 可观测 |
| 失败回退 | rig 不可用 → H2 `UNDECIDABLE`；不得伪造；记录缺口 |
| 拓扑依赖 | 仅 P0；与 O / F 并行 |
| 成本窗口 | 轻-中；单案 ≤120s / 整轮 ≤300s；rig 初始化可拆独立分片 |

### L-F · Field schema 叶

| 项 | 内容 |
|---|---|
| 角色 | 叶（设计 only）；**不接生产采集、不改产品** |
| 边界 | `eureka.risk_evidence/1` schema + shadow 设计 + incident/near-miss + upgrade rule；只设计 |
| 交付物 | `F/RB+_FIELD_SCHEMA.md`、`F/risk_evidence.schema.json`（可校验）、`F/f40/**` |
| 消费者 | 组级 Report §8（field interface）；下阶段 L2 实现 |
| 验收 | schema 可被 JSON Schema 校验（正样通过 / 反样拒绝）；字段覆盖 PREREG 所列（`session_id…timestamp`）；shadow / incident / upgrade 规则与 PREREG §八一致；红先证（缺字段被拒） |
| 失败回退 | 不阻塞主线（旁路）；失败仅登记，不影响 G6 |
| 拓扑依赖 | 无（P0 起）；旁路 |
| 成本窗口 | 轻；≤10min |

### L-H1 · H1 低 p 叶

| 项 | 内容 |
|---|---|
| 角色 | 叶（H1 estimand 执行者）；依赖 O（oracle 基线）+ R（replay 证据链） |
| 边界 | 只跑 H1；不改算法（算法改动只在 D 且经组级批准）；不改 PREREG |
| 交付物 | `H1/RB+_H1.md`（逐档 C1–C8 表 + 收敛曲线 + regret）、`H1/RB+_H1.json`、`H1/f40/**`、数据 npz/csv |
| 消费者 | D 叶（gap）、组级 Report §3 |
| 验收 | G2：C1–C8 可判（ESS/CI 足够）；逐 seed 数值可独立复算（delta ≤1e-9）；器械自检 + 红先证（判据能红） |
| 失败回退 | CI 太宽 → **一次** top-up（预注册）；仍不过 → `UNDECIDABLE`；不自造通过 |
| 拓扑依赖 | 依赖 O + R；与 H2 并行（不同 rig） |
| 成本窗口 | 中-重；按 PREREG 样本量；每 seed 一独立分片，单片 ≤300s |

### L-H2 · H2 端到端叶

| 项 | 内容 |
|---|---|
| 角色 | 叶（H2 执行者）；复用 R 的 rig |
| 边界 | 只跑 7 个 must-protect 案；**不依赖 O**；不改 PREREG 场景/SLO |
| 交付物 | `H2/RB+_H2.md`（逐案断言 + RTO/数据损失/事件保真/fail-closed）、`H2/RB+_H2.json`、`H2/f40/**` |
| 消费者 | 组级 Report §4 |
| 验收 | G5：7/7 全中 + SLO 全满足 + `false_complete=0`；每案器械自检 + 红先证 |
| 失败回退 | 任一漏 → H2 fail（如实写）；rig 不可用 → `UNDECIDABLE`（G4） |
| 拓扑依赖 | 依赖 R（rig）；与 H1 并行 |
| 成本窗口 | 重（rig）；每案 ≤120s；全轮可分片 |

### L-D · 算法诊断叶

| 项 | 内容 |
|---|---|
| 角色 | 叶（诊断执行者）；依赖 O + H1 |
| 边界 | 按 PREREG/指导 §四 诊断树（信息/模型/决策/severity 归因）；**只有模型归因且改模型能改善低 p 阈值/regret 才改算法**；最多 1 次算法改动 |
| 交付物 | `D/RB+_DIAGNOSIS.md`、`D/RB+_DIAGNOSIS.json`、变更档（若改算法）、`D/f40/**` |
| 消费者 | 组级 Report §5；产品 owner |
| 验收 | G3：归因有证据（对照实验/消融）；改算法则须 holdout 验证改善；不改则必须有"非模型归因"证据链 |
| 失败回退 | 改后无改善 → kill（冻结 + 残差归因）；非模型归因 → 不改 |
| 拓扑依赖 | O + H1 完成后串行 |
| 成本窗口 | 轻-中；≤30min |

### 组级（GL）· 汇合

| 项 | 内容 |
|---|---|
| 角色 | 组级 lead：冻结基线、调度、整合、验收、残差；**不自闭合** |
| 交付物 | `RB+_REPORT.md`（§9 九章）、`GROUP_LEDGER.md` 终态、组级汇报 |
| 验收 | G6：H1 + H2（或显式 UNDECIDABLE）；claim 表；攻击面表；claim 停在 L1 |

---

## 三、证据目录（不共享 F40 证据目录）

```
test_reports/f38/rb_plus_20261119/
├── RB+_PREREG.md            # G0（已冻结）
├── GROUP_CONTRACT.md        # 本文件
├── GROUP_LEDGER.md          # 组账（task_id / 状态 / 决策日志）
├── O/                       # oracle 审计（md/json/f40）
├── R/                       # replay + rig
├── H1/                      # 低 p 表
├── H2/                      # must-protect
├── F/                       # field schema
├── D/                       # 诊断
└── RB+_REPORT.md            # 汇合（GL 写）
```

**纪律**：每个叶只写自己的子目录 + 自己的 `*_DESIGN.md`/`*_RESULT.md`；**不写他叶子目录**；不写 PREREG / GROUP_CONTRACT / GROUP_LEDGER / REPORT（组级 lead 专写）。

---

## 四、子代理台账规则（强制）

- 每个叶 prompt 必须逐字包含 **G0 召回块**，并要求其继续向下传递。
- 每级 `task_id` 由其拉起方从 `task` 工具结果**逐字捕获**并写入 `GROUP_LEDGER.md §二`；未捕获 → 写 `当前不可判定`，不得编造。
- 叶不得越级宣称闭合；遇闸门返回闸门包（证据 + 选项 + 待决问题）。
- 叶在自述中必须报告：实际时间墙值、是否超墙、证据路径、`task_id`（若其再分拆）。

---

## 五、组级验收与回退

| 情形 | 动作 |
|---|---|
| O 失败（G1 不过） | 停 H1/D；H1/D 记 `UNDECIDABLE`；Report 如实写 |
| R rig 不可用（G4 不过） | H2 `UNDECIDABLE`；保留 replay 部分结论 |
| H1 CI 太宽（G2） | 一次 top-up；仍不过 → `UNDECIDABLE` |
| H2 任一案漏（G5） | H2 fail；不改测试、不粉饰；Report 写残差 |
| D 非模型归因（G3） | 不改算法；Report 写"瓶颈不在估计器" |
| 预算超（G7） | 停；报 `当前不可判定`；不加跑 |

**组级 lead 不自闭合**：所有结论交由上级/人类验收；本轮不宣称 RT-H0-04 通过、不宣称 f38 闭合。
