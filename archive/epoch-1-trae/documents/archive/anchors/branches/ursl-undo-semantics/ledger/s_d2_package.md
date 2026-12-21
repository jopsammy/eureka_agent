# URSL · S-D2 静态准备包（URSL 撤销语义静态准备叶）

> **身份**：S-D2 = URSL 撤销语义静止准备叶。**只做静态设计 / 裁决包，不跑 live、不改产品码。**
> **性质**：把 URSL P1–P5 开工包、V-URSL-1 呈裁、F28/F38 依赖边界整理为**可执行计划**；本文件**不宣称 URSL 或 V-URSL-1 闭合**。
> **三值**：**未闭合**。下述「执行态完成」只表示实现 + 本批证据在盘，不等于判据闭合、不等于 GN-004/人类签收。
> **写面**：`.trae/specs/ursl-undo-semantics/ledger/**` + `note.md`（append）。**未写** `current-note.md`、`public/**`、产品码、rules、根 `AGENTS.md`、模块3/F38 产品写面。
> **时间墙**：静态阅读 + 静态写盘；**未起任何测试 / live / dev / 子进程**，无资源门触发；未触共享核 4096 / 桥 8770；未 git。
> **证据口径**：本文件只做**二手汇总 + 计划**；一手证据以 `test_reports/ursl/**` 与四锚原文为准。

---

## 〇、四锚已读（重入闸门记录）

- **已读原文**（2026-11-07，本会话逐份全文读取，非摘要）：
  - `.trae/specs/ursl-undo-semantics/spec.md`（970 行）
  - `.trae/specs/ursl-undo-semantics/topology.md`（726 行）
  - `.trae/specs/ursl-undo-semantics/tasks.md`（555 行）
  - `.trae/specs/ursl-undo-semantics/checklist.md`（675 行）
  - 同族 `note.md`（798 行）
- **交叉只读**：`test_reports/ursl/**` 关键 SUMMARY（p2a/p2b/p2c/p3.2/p4.1/t2r6/gn004_fix/gn004_fix2）、`s5-finalization/ledger/branch_gap_audit.md` URSL 段、f28 `spec.md` 判据面、f38 `_contract.md §4/§14`。
- **读后结论**：四锚正文覆盖 P0–P5；但**锚点顶部状态与 append-only 执行态存在多处分歧**（见 §一.2），不得用顶部「P1–P5 未开工」直接否定已发生的执行态，也不得用 append-only 执行态冒充闭合。

---

## 一、状态基线与口径

### 1.1 一手事实基线（以 2026-11-05 锚点 append-only + 证据为准）

| 面 | 执行态事实 | 证据锚 |
|---|---|---|
| P0 规划面 | 五档在盘；GN-004 T1 R1–R16 阻断 → **R17 警示放行（无 HARD / 无 SOFT_BLOCK）**；S1–S8 观察项未逐条闭合 | spec/topology/tasks/checklist 顶注；note §5.1 |
| P1 F38 底座 | G1/G2/G4/G5/G7/G8/G9/G10 已实现；P1b-1 control 1.1.0 代码在盘；**F38 `_contract.md` 未见 `cui.control/1.1.0` 登记条目**（见 §五硬依赖 D-02） | tasks §十一；p0_repair / lock / t2 系列 |
| P2a 编译器 | `modules/模块3_控制面闸门/undo_semantics/` 8 文件在盘；12 能力映射；GREEN 98P/12S、RED 12F 按设计 | p2a_compiler_20261104 |
| P2b 能力面 | redo/compact/fork/terminal/revert 双腿；transport（in-process/HTTP/IPC）；3 独立复核叶 | p2b_20261105 |
| P2c UI | 入口 + 收据面板 + 投影；browser 12P；**桥 `/undo` `/recovery` 端点缺失 → live BLOCKED** | p2c_ui_20261105 |
| P3.2 DR | 4 场景 53 checks PASS；RTO/SA=`null`；**FC27 未闭合** | p3_2_dr_20261105 |
| P4.1 契约模板 | 10 schema + validator；**当前基线 positive 25 / negative 45** | p4_1_contracts_20261104；t2r5 / p2b validate_result |
| GN-004 回修 | GN-004 T2 = 警示放行；T2-R6 条件性 P1 已修 | t2r6_fix_20261105；gn004_fix/gn004_fix2 |

**回归快照（执行态，不构成闭合）**：模块3 `565 passed / 16 skipped`；F38 全量 `290 passed / 113 subtests`；F38 URSL 子集 `82 passed`；import boundary `0/0/0/0`。

### 1.2 必须先解决的「状态口径冲突」（不裁决，只登记）

> 以下冲突**直接影响 V-URSL-1 / H-3~H-6 / V-URSL-3 的呈裁口径**。S-D2 不自行裁决；主线程/人类必须先归一，否则任何「已批准/待呈递」都不可判定。

| # | 冲突 | A 侧（较新 APPEND） | B 侧（四锚顶部 / 审计表） | 处置建议 |
|---|---|---|---|---|
| C-01 | **V-URSL-1** | note「人类裁决回灌（2026-11-04）」= **已获人类批准**（含 H-1/H-2） | spec §七.1 / checklist §6.1 / tasks P0-10 / branch_gap_audit 第 22 行 = **待呈递** | **主线程 + 人类一句确认**「批准是否有效/是否需要重签」；未确认前全局状态记 `当前不可判定` |
| C-02 | **H-3~H-6** | note 回灌 = 全部「采用」 | checklist §6.2 = 全部「待裁」 | 同 C-01 归一；不得用「采用」静默当已裁 |
| C-03 | **V-URSL-3 传输** | note P2b 段 = 人类 2026-11-05 裁 **C 混合**（已实施 transport.py） | spec §七.1 / checklist §6.1 / branch_gap_audit = **待裁** | 同 C-01 归一；若确认 C 混合有效，则 P2b 的「V-URSL-3 门」可解除 |
| C-04 | P1–P5 是否「未开工」 | tasks/topology/spec 顶部 = P1–P5 未开工 | append-only 台账 = P1/P2a/P2b/P2c/P3.2/P4.1 执行态完成 | 以 **append-only 台账 + 证据**为准；顶部作为「P0 时点快照」保留，不覆盖 |

> **S-D2 结论**：在 C-01~C-03 归一前，**不得宣称 V-URSL-1 闭合**；也不得把「已实现」写成「已闭合」。

---

## 二、U2–U12 逐项状态 / 缺口 / 路径 / 依赖 / owner / 回退

> 状态列 = `三值` + `执行态`。**U1 不在本表**（P0 文档闭合，另有 V-URSL-1/G2 门）。

| U | 状态（三值 + 执行态） | 已落实现 / 证据 | 关键缺口 | 实现路径 | 测试路径 | 依赖 | owner | 回退 |
|---|---|---|---|---|---|---|---|---|
| **U2** 语义契约冻结 | 未闭合；模板+校验执行态 | spec §四 DTO；`contract/` 10 schema；validator（正 25 / 反 45）；BlockedOutcome/Recovery/Retention 已补 | ① `public/` 未暴露（V-URSL-2 未触发）；② `cui.control/1.1.0` 未在 F38 `_contract.md` 登记；③ A-GAP-2 `event_fidelity` 无 DTO；④ A-GAP-6 `superseded_by_recovery` 未定义 | P4.1 模板 → P4.2 s0601（条件）→ P4.3 传输裁决 | `p4_1_contracts_20261104/validate_result.json`；`alignment_check.json` | 硬：F38 control 1.1.0；f28 能力契约；人类 V-URSL-2 | P4 lead（Geass 落 public） | 只用内部 DTO，不暴露 public |
| **U3** 意图分类 / τ | 未闭合；编译器执行态 | `compiler.py` τ/W/R/D(R)/X/legs；12 能力映射；τ 真值表/性质测试 | ① 真实 F38 DAG 集成证据（P1a-3 执行态但未独立闭合）；② 显式 checkpoint 的 `coverage=undecidable` 路径；③ 同 seq 异 root tie-break 仅合成 fixture；④ cognitive refs 未从 checkpoint 自动推导 | P2a-1 已完成 → P1a-3 真实 DAG → P2b-3/4 refs 接线 | `p2a_compiler_20261104/`（98P/12S）；`scenario_coverage.md` | 硬：F38 DAG；软：f28 能力矩阵 | f28 lead（P2a） + F38 lead（P1a-3） | 仅合成 `CheckpointView`；不做真实分叉撤销 |
| **U4** 覆盖承诺分层 | 未闭合；编译器+UI 执行态 | `out_of_scope` 单列；`AUDIT` 只能 OUT_OF_SCOPE；B-6 反例；UI 独立区块 | ① H-1 白名单状态口径（C-01/C-02）；② live 路径未通（桥缺端点）；③ H-4 压缩归类状态冲突 | P2a-1 → P2c UI → P5 live | `p2a_compiler_20261104/`；`p2c_ui_20261105/`（12P） | 硬：桥端点；人类 H-1/H-4 | f28 lead + P2c UI | 只在 receipt 内存字段登记 OUT_OF_SCOPE |
| **U5** 双腿 + 单收据 | 未闭合；P2b 执行态 | 单 `UndoPlan`/单 `UndoReceipt`；legs 覆盖/不相交不变量；F38 session_leg 注入点 | ① **session 腿默认未接真实 F28 会话/消息执行器**（未注入 → 诚实 `partial`）；② 两腿 live 集成未做；③ receipt store 跨进程未统一 | P2b-1 → 模块0 桥 → F28 会话执行器 | `p2b_20261105/`（RevertDualLeg 9）；`test_cui_ursl_p2b.py` | 硬：F28 C3/C4；f28 WP2 桥 | f28 lead + F38 lead | 回到单会话腿（F28 现状） |
| **U6** 补偿/守卫/verify/幂等/capability | 未闭合；P1+P2b 执行态 | expected_post_image；verify_all；两级幂等键；capability 单次；T2-R3/R5/R6 fail-closed | ① verify 失败证据未升 `UndoReceipt` 一等字段；② 取消同 `request_intent_key` 的 noop 语义未定；③ 跨进程 receipt store 未统一；④ capability_id 真实签发（P1b-1）与编译器确定性 ID 的接缝 | P1a-1/2 → P1b-1 → P2b/P2c-2 | `p0_repair/` `lock/` `t2r4/t2r5/t2r6/`；模块3 565P/16S | 硬：F38 rollback/control；f28 三处同源 | F38 lead + f28 lead | 内存 reverse delta / conflict-only coverage |
| **U7** 残留账本 / OUT_OF_SCOPE 单列 | 未闭合；P1a-4 执行态 | `cui/core/residue.py`；receipt 双字段；窗口 `(target.seq, head.seq]`；AUDIT 不失败 | ① live UI 呈现未通；② AUDIT 分类在真实产物中的对账样本有限；③ 残留与 receipt 的跨进程一致性 | P1a-4 → P2a-2 → P2c → P5.1 | `p2b_20261105/`；`t2_repair/` P06ResidueFilter；`p2c_ui_20261105/` | 硬：F38 journal/residue；桥端点 | F38 lead + P2c | 不启用 residue，仅内存字段 |
| **U8** 认知投影 / supersede | 未闭合；P2b 编译器侧执行态 | cognitive 五字段；只标 supersede 不删；锚点确认状态机（pending→confirmed）；契约只追加 | ① `decision_refs/anchor_refs/contract_refs` 由 `ChangeRecord` 输入，**未从 checkpoint 自动推导**；② live 锚点/契约确认未做；③ H-6「是否自动写锚点」状态冲突 | P2b-3/4 → P2c → P5 | `p2b_20261105/`；`p2c_ui_20261105/` | 硬：F38 checkpoint 变更记录；人类 H-6 | f28 lead | 不做自动 supersede；只人工登记 |
| **U9** append-only / DAG | 未闭合；P1a-3 执行态 | checkpoint `parents/supersedes/branch_id`；旧分支保留；同 seq 异 root 保留 | ① 真实 DAG 集成的独立闭合证据；② F38 DAG schema/契约登记；③ 旧分支保留在真实产品数据上的样本 | P1a-3 → P1b-1 → P1b-2 | `p0_repair/` CheckpointDagTests；F38 290P/113S | 硬：F38 V1；F38 checkpoint | F38 lead | 回到单亲 checkpoint |
| **U10** 事务式完成语义 | 未闭合；编译器执行态 | verdict 真值表；skipped 降级；全 skipped 反例；T2-R3/R5 假 complete 回修 | ① verify 证据一等化；② `target.coverage=partial/undecidable` 全路径；③ confirm 语义与 `preempted/cancelled` 的最终口径（R5 已定，需 GN-004 确认） | P1a-2/3 → P1b-2 → P2b-1 | `t2r4/t2r5`；`p2a_compiler/`；`p2b/` | 硬：F38 coverage/rollback；GN-004 终审 | f28 + F38 | conflict-only coverage（旧行为） |
| **U11** 保留/GC/redo/compact/fork/terminal | 未闭合；P1a-5 + P2b 执行态 | retention classify（linear/fork_small/medium/large）；receipt/open branch 不 drop；redo/compact/fork/terminal 编译器语义 | ① retention **只分级不删除**（无真实 GC 后 redo 用例）；② compact 原文重展开依赖 journal 原文，未做真实 GC 后样本；③ terminal tombstone 在产品数据上的真实样本；④ 幂等类矩阵仅编译器侧 | P1a-5 → P2b-2/3/4 → P2c-2 | `p2b_20261105/`（redo5/compact4/fork2/terminal4）；`lock/` | 硬：F38 retention/journal；f28 幂等类 | F38 + f28 | 不启用 redo/compact/fork 撤销；保留现状 |
| **U12** 边界不混同 | 未闭合；P3.2 + P4.1 执行态 | `UndoIntent` 静态拒绝 `mode=restore`/`kind=disaster`；DR 独立 `RestoreIntent`；P3.2 4 场景 53 checks；`public/` 指纹未变 | ① P3.1 i18n canonicalizer 未做（旁路，不计判据）；② H-5 跨会话审批细则状态冲突；③ `public/schema/undo/recovery_receipt.schema.json` 的 `sa` description 仍写「0.0/1.0」，需 s0601 PATCH | P3.2（已完成）→ P4.1 → P4.2（条件） | `p3_2_dr_20261105/`；`p4_1_contracts_20261104/` | 硬：F38 FC27；人类 H-5/V-URSL-2 | P4 lead + F38 | 不暴露 public；DR 不进产品 |

### 2.1 优先级最高的 5 个真实缺口（跨 U）

1. **G-U-01**：`cui.control/1.1.0` 未在 F38 `_contract.md` 登记（代码在盘、契约文档未见条目）→ U2 冻结不完整。
2. **G-U-02**：桥缺 `POST /api/session/:sid/undo|recovery` → U4/U5/U7/U8 的 live 全链断；P2c live `BLOCKED(no_bridge_route)`。
3. **G-U-03**：session 腿未接真实 F28 执行器 → U5 只能诚实 `partial`；双腿 revert 未真正双绿。
4. **G-U-04**：retention 只分级不删除 → U11 的「GC 后 redo」无真实故障注入样本。
5. **G-U-05**：V-URSL-1 / H / V-URSL-3 状态口径冲突（C-01~C-03）→ 全局闭合判定 `当前不可判定`。

---

## 三、P1–P5 逐波次拆解（工作包 / 串并行 / 宽度 / 共享面 / 证据 / 时间墙）

### 3.1 关键口径：不重做已执行态

spec/topology 的「P1–P5 未开工」是 **P0 时点快照**；2026-11-05 append-only 台账已显示 P1/P2a/P2b/P2c/P3.2/P4.1 **执行态完成**。因此本包把波次分成两类：

- **A 类（已执行，待闭合）**：不重跑实现，只补**独立证据 / 契约登记 / GN-004 / G2 / live**。
- **B 类（未执行或条件触发）**：桥端点、P2a-2、P4.2、P4.3 落地、P5 全段、P3.1 旁路。

### 3.2 原计划波次（作为结构基线，不重排）

| 波 | 工作包 | 串并行 | 宽度 | 共享面 / 令牌 | 证据 | 时间墙 |
|---|---|---|---|---|---|---|
| **P0** | P0.1–P0.6 五档 + GN-004 T1 | 全串行（单写者） | 1 | T0 URSL 目录 | 五档 + GN-004 记录 | 静态 |
| **P1a** | P1a-1 G1；P1a-2 G2+G4+G5；P1a-3 G7；P1a-4 G8；P1a-5 G10 | 默认 **3 叶并行**（2/3/5）+ **1/4 串行**；仅当实证「G8 不改 journal schema」才 5 叶 | 3→5 | T1 模块14（F38 令牌） | `p1a-*/`；F38 evidence | 单测/集成 ≤5min/轮 |
| **P1b** | P1b-1 G9；P1b-2 URSL-FC30 | P1b-1 ∥ P3.2；P1b-1→P1b-2 | 2 | T1 模块14 | `p1b-*/`；FC30 | 集成 ≤5min/轮 |
| **P2a** | P2a-1 编译器；P2a-2 收据设计 | P2a-1 ∥ P4.1；P4.1→P2a-2 | 2 | T2 模块3 | `p2a_compiler/`；`p2a-2/` | 单测 ≤5min |
| **P2b** | P2b-1→2→3→4 | **严格串行**（同语义文件） | 1 | T2 模块3 + T3 模块0 + T4 cherry 只读 | `p2b/` | 定向 ≤5min |
| **P2c** | P2c-1→P2c-2 | 串行；P2c 可与 P4.3 并行 | 1–2 | T4 cherry（f28 H 组） | `p2c_ui/` | browser ≤5min（重载需 §4.13 例外） |
| **P3** | P3.1 i18n 旁路；P3.2 DR | P3.1 全程旁路；P3.2 在 P1a-1 后 | 1+1 | 无 URSL 主写面 | 他支线 + `p3_2_dr/` | DR 单案 ≤120s |
| **P4** | P4.1 模板；P4.2 public；P4.3 传输 | P4.1→P4.2；P4.1→P4.3 | 1 | T5 public（s0601）；T2/T1 边界 | `p4_1/`；s0601 | 静态 |
| **P5** | P5.1→P5.2→P5.3 | 严格串行 | 1 | T4 cherry + 人类 | `p5.*/` + [V] | live 按 MDLT 单案 ≤120s |

### 3.3 现状折返后的「首波」（推荐执行顺序）

> 这是本 S-D2 包的核心建议：**先收门，再补残，不重做已执行态。**

| 序 | 工作包 | 性质 | 串并行 | 宽度 | 共享面 / 门 | 证据 | 时间墙 |
|---|---|---|---|---|---|---|---|
| **W0-a** | V-URSL-1 / H / V-URSL-3 状态归一（C-01~C-03） | 裁决门（不写产品码） | 串行（主线程/人类） | 1 | 无写面 | 本文件 §一.2 + note append | 静态 |
| **W0-b** | F38 `_contract.md` 登记 `cui.control/1.1.0`（G-U-01） | 契约登记 | 串行（F38 owner） | 1 | T1 模块14 | F38 `_contract` 差异 | 静态/≤5min |
| **W1-a** | 主线程 G2 closeout + GN-004 最终确认（V-URSL-1 后） | 闭合门 | 串行 | 1 | T10 current-note（**主线程写**） | 七字段 + 闭合记录 | 静态 |
| **W1-b** | 桥 `POST /api/session/:sid/undo|recovery`（G-U-02） | 接线 | 可与 W1-c 并行 | 1 | T3 模块0（f28 WP2 令牌） | 端点契约 + 冒烟 | ≤5min |
| **W1-c** | `public/schema/undo/recovery_receipt.schema.json` `sa` description s0601 PATCH（G-U-05 附属） | 契约 PATCH | 串行（Geass） | 1 | T5 public（s0601） | s0601 + 指纹 | 静态 |
| **W1-d** | 真实 F28 session 执行器接入 + 双腿 live 冒烟（G-U-03） | 能力接线 | 依赖 W1-b | 1 | T2 模块3 + T3 模块0 | 双腿单收据 live 用例 | ≤5min |
| **W1-e** | P2a-2 收据设计（若仍缺）+ P4.3 C 混合落地记录 | 设计/文档 | 可与 W1-b/c 并行 | 1 | T0 / T6 | 字段说明 + 传输记录 | 静态 |
| **W1-f** | P5.1 UI 历史/收据/重做 + P5.2 六场景人类 + P5.3 终验 | 体验终验 | 严格串行；依赖 W1-b/d | 1 | T4 cherry + 人类 | `p5.*/` + [V] | MDLT 单案 ≤120s |

**「P1 先做哪些」的明确回答**（分两种语境）：

1. **若按原计划从零开工**：先做 **P1a-1（G1 持久化）**，因为 P1a-4 依赖它且 P2b-3 依赖持久化原文；随后 **P1a-2 / P1a-3 / P1a-5 并行**，P1a-4 在 P1a-1 后串行；P1b-1 必须等 P1a-3 + P1a-4。
2. **按当前现状（推荐）**：P1 已执行态完成，**首波不是重做 P1**，而是 **W0-a/W0-b/W1-a** 三个「门」+ **W1-b（桥）**；P1 的剩余动作只有「独立闭合证据 + `_contract` 登记 + GN-004 终审」。

### 3.4 证据与时间墙纪律（本包适用）

- 任何后续执行叶必须经 `test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）；本 S-D2 **不执行测试**，只给路径。
- 代码级时间墙：通用单次 ≤5min；MDLT 单案 ≤120s；step 30s；stall 30s；资源 avail≥6144MB / 本进程 RSS<1GB；finally 精确清理。
- 证据目录：`test_reports/ursl/<wp>/**`；第二落点 = 本目录对应锚点 + `note.md` append。

---

## 四、V-URSL-1 语义冻结呈裁包

> **前置**：C-01 未归一前，本节只是「呈裁清单」，**不是已批准记录**；S-D2 不代人类裁决、不宣称 V-URSL-1 闭合。

### 4.1 冻结项逐条（already-decided 与 still-open 分列）

| # | 语义点 | 选项 | 推荐 | 影响面 | 当前状态 |
|---|---|---|---|---|---|
| V1 | **DTO / verdict 三值**：`complete/partial/undecidable` 真值表；`BLOCKED` 用独立 `BlockedOutcome` 不产 receipt | A 现 spec §4.4；B 允许 `verdict=blocked` 混入 | **A**（已落代码/契约） | U2/U10；全部 receipt 消费者 | 已落，待 V-URSL-1 确认 |
| V2 | **`OUT_OF_SCOPE` 白名单（H-1）**：仅外部已发生副作用 / 已生效人类承诺 / 审计 / 已耗成本 | A 白名单；B 扩大/缩小 | **A** | U4/U7；八场景期望；UI 披露 | note 记「采用」；checklist 记「待裁」（C-02） |
| V3 | **编译器落位（H-2）**：`modules/模块3_控制面闸门/undo_semantics/` | A 模块3 纯语义；B 新模块/模块14 | **A**（已落） | P2a/P2b；模块3 写面 | note 记「采用」；spec 记「V-URSL-1 一并裁」 |
| V4 | **scope 四档 + 默认 turn** | A 全档 + 默认 turn；B 仅 action / 仅按钮 | **A** | U3；P2c 入口 | 已落 |
| V5 | **τ 选择 + tie-break + 显式 checkpoint 绕过 safe** | A 现 §3.2；B 任取/全量快照 | **A** | U3/U9；分叉撤销 | 已落（合成 DAG） |
| V6 | **两级幂等键 + noop**：`request_intent_key` 前置 / `undo_key` 后置；与 F28 `cap.*` 不互相冒充 | A 两级；B 单键/复用 F28 键 | **A** | U6/U11；F28-C6 | 已落；取消同 key noop 待裁（R5-O2） |
| V7 | **mode 映射**：`action→in_place`；`cognitive/redo→branch`；creative 能力→branch | A 混合分叉；B 全就地/全分叉 | **A** | U5/U8/U11 | 已落 |
| V8 | **12 能力 → kind/scope/ref 映射** | A 现表（spec §4.1）；B 合并/改名 | **A** | U3/U11；f28-C2 | 已落；`unrevert` 有两层语义歧义已消歧 |
| V9 | **DR 类型分离**：`UndoIntent` 不含 `disaster/restore`；DR = `RestoreIntent` / `RecoveryIntent` | A 分离；B 复用 UndoIntent | **A** | U12；P3.2 | 已落 |
| V10 | **Residual 双 disposition + AUDIT 约束** | A `OUT_OF_SCOPE` / `IN_SCOPE_UNRESOLVED` 分列；B 统一 residual | **A** | U4/U7/U10 | 已落 |
| V11 | **认知 supersede / 锚点确认 / 契约只追加** | A 只标 supersede + 人类确认；B 自动改锚点/契约 | **A** | U8；H-6 | 已落（编译器侧） |
| V12 | **retention / redo / compact / fork / terminal** | A 按 F38 承诺；B 新建保留策略/删除式撤销 | **A** | U11；F38 retention | 部分落（retention 只分级） |
| V13 | **受信 plan（ACCEPT-RISK）**：plan 必须来自 P2a 编译器；transport/DTO 只校验结构 | A 接受风险；B 加签名/第二编译器 | **A**（当前）；B 作为未来可选 | U2/U6；transport | 已登记 ACCEPT-RISK |
| V14 | **V-URSL-3 传输**：in-process facade + 跨进程 IPC/HTTP 统一信封 | A in-process only；B IPC/HTTP；C 混合 | **C**（note 已记 2026-11-05 人类裁） | P2b/P2c/P5 | note 记「已裁」；anchors 记「待裁」（C-03） |

### 4.2 冻结后新增、仍需人类明确裁的语义点（S-D2 新增呈裁）

| # | 语义点 | 选项 | 推荐 | 影响面 |
|---|---|---|---|---|
| N1 | **取消同 `request_intent_key` 的 noop 语义**（R5-O2） | A 取消后同 key 返回 `noop`（不得重放）；B 取消不进入幂等索引，允许重试 | **B**（取消 = 未完成，重试是用户意图） | U6/U10；收据链 |
| N2 | **`preempted` 的最终口径** | A 审计属性，不参与 verdict（R5 已定）；B partial 证据 | **A** | U10；confirm 语义 |
| N3 | **verify 证据是否升 `UndoReceipt` 一等字段** | A 维持 residual（`OBS/verify_all`）；B 新增 `verify` 字段 + MINOR | **A**（先维持，避免契约膨胀） | U2/U6/U10 |
| N4 | **raw plan legs 违规的 `BlockedReason`** | A 复用 `control_version_unsupported` + `evidence.plan_legs_invalid`（T2-R6 现状）；B 新增 `invalid_plan` + s0601 | **A**（避免 public 变更） | U2/U12 |
| N5 | **DR `restore` 是否发布新 marker**（P32-O4） | A 不发布（head 仍指灾前）；B 发布「恢复即新断面」 | **A**（先诚实；B 需新语义） | U12；P3.2/P5 |
| N6 | **H-3 UI 延迟目标** | A 动作<1s / 检查点<5s；B 其他 | **A** | U4/P2c/P5 |
| N7 | **H-4 压缩后上下文丢失归类** | A `OUT_OF_SCOPE(OBS/COST)`；B `IN_SCOPE_UNRESOLVED` | **A** | U4/U11 |
| N8 | **H-5 跨会话/共享面审批细则** | A 本地自由 + capability + 审批；B 更严/更松 | **A** | U12/P5 |
| N9 | **H-6 是否自动写锚点/current-note** | A 不自动，只追加 receipt 引用；B 自动 | **A** | U8；锚点纪律 |

### 4.3 V-URSL-1 呈裁形态建议

- **一次裁决批**：C-01~C-03 状态归一 + V1–V14 逐条「确认/修正」+ N1–N9 逐条「选 A/B」。
- **输出**：人类裁决回灌到 `note.md`（append-only）+ 四锚顶部状态同步；主线程 G2 closeout。
- **未归一前**：`V-URSL-1 = 当前不可判定`，不得写「已批准」或「已闭合」。

---

## 五、与 F28 / F38 的依赖（硬依赖 / 可并行 / 写边界）

### 5.1 硬依赖（不满足即 `BLOCKED`，不得用默认建议冒充）

| # | 依赖 | 被阻塞的 U/WP | 现状 | 解除动作 |
|---|---|---|---|---|
| D-01 | **F38 V1 spec 冻结（人类）** | U9/U10；P1 闭合 | branch_gap_audit：f38 V1 待人类 | 人类 V1 |
| D-02 | **F38 `_contract.md` 登记 `cui.control/1.1.0` undo/restore** | U2；P1b-1 契约面 | 代码在盘（`CONTROL_VERSION_1_1`），契约文档未见条目 | F38 owner append |
| D-03 | **F38 FC27 RTO/SA 实测** | P3.2 闭合（**不计 U1–U12**） | `rto_ms/sa=null`；warm-cache 部分 PASS；cold/550k 未实测 | F38 WP14 |
| D-04 | **F28 能力语义/幂等类冻结** | U3/U11；12 能力映射 | f28 C1 已闭合（归档）；C2 机制侧有证据、契约面未完全闭合 | f28 owner + GN-004 |
| D-05 | **F28 I4 / 桥端点** | U5/U12；P2c live | f28 I4 未闭合；桥缺 `/undo` `/recovery` | f28 WP2 + 模块0 |
| D-06 | **F28 C3/C4/C5/C6 回填** | U5/U7/U8/U11；P2c-2 | 均未闭合 | f28 owner |
| D-07 | **人类 V-URSL-1 / V-URSL-2 / V-URSL-3 / V-URSL-4** | 全局闭合；public/传输/终验 | C-01~C-03 冲突 | 主线程呈裁 |

### 5.2 可并行（写面不同，无需令牌串行）

| 并行组 | 说明 |
|---|---|
| P1a-2 ∥ P1a-3 ∥ P1a-5 | 不同文件（rollback / checkpoint / retention） |
| P1a-1 → P1a-4 | **默认串行**；仅当实证「G8 不改 journal schema」才并行 |
| P1b-1 ∥ P3.2 | 不同证据面（control API vs DR drill） |
| P2a-1 ∥ P4.1 ∥ P3.1 | 模块3 vs 本支线 contract vs 他支线旁路 |
| P2a-2 ∥ P2b-1 | receipt 设计（test_reports）vs 机制（模块3） |
| P4.1 ∥ P3.2 | 契约模板 vs DR |
| P2c ∥ P4.3 | UI 片段 vs 传输方案（不同写面） |

### 5.3 写边界（S-D2 与后续叶都必须遵守）

| 面 | 令牌 | 规则 |
|---|---|---|
| `.trae/specs/ursl-undo-semantics/**` | T0 | URSL 组级 lead / S-D2 只写 `ledger/**` + `note.md` append |
| `modules/模块14_崔判官系统/{cui,evidence}/**` | T1 | **F38 owner 写**；URSL 只读；DR-F1/F2 两处追认不等于全树可写 |
| `modules/模块3_控制面闸门/**` | T2 | **f28 owner 写**；URSL 只读；S-D2 **不得写** |
| `modules/模块0_核适配层/**` | T3 | f28 WP2 写；URSL 只读 |
| cherry `src/renderer/src/**` | T4 | f28 H 组 / 集成叶写；URSL 只交片段 |
| `public/schema/**` | T5 | **Geass + 人类 + s0601**；S-D2 **不得写** |
| `test_reports/ursl/**` | T6 | URSL 组级 lead；执行叶只写自己的窄子目录 |
| `.trae/documents/**` | T7 | 每变更一档 |
| `current-note.md` / S5 四锚 | T10 | **主线程/人类写**；S-D2 **不得写** |
| 共享核 4096 / 桥 8770 | T9 | 不碰；需要时 offset 实例 |

---

## 六、第一波建议（S-D2 结论）

> **第一波 = 三个门 + 一个断链修复**，不是重跑 P1/P2。

1. **W0-a（裁决门）**：C-01~C-03 归一（V-URSL-1 / H / V-URSL-3）；主线程/人类一句话确认。
2. **W0-b（契约门）**：F38 `_contract.md` append `cui.control/1.1.0`（G-U-01）。
3. **W1-a（闭合门）**：GN-004 最终确认 + 主线程 G2 closeout（current-note 七字段）。
4. **W1-b（断链）**：桥 `POST /api/session/:sid/undo|recovery`（G-U-02）→ 解锁 P2c live / P5。
5. **并行非阻塞项**：`sa` description s0601 PATCH（W1-c）；P2a-2 收据设计（W1-e）；P4.3 C 混合记录（W1-e）。
6. **依赖 W1-b 之后**：真实 F28 session 执行器（W1-d）→ 双腿 live 冒烟；再进 P5。

**不做的**：不重做 P1a/P1b/P2a/P2b/P2c/P3.2/P4.1 已执行态；不改 `public/`；不改模块3/F38 产品码（由 owner 在令牌内做）；不宣称任何 U 闭合。

---

## 七、交接三段

### (1) 工程过程

1. 读 URSL 四锚 + note 全文（2026-11-07）；交叉读 `branch_gap_audit.md` URSL 段、`test_reports/ursl/**` 关键 SUMMARY、f28 `spec.md` 判据面、f38 `_contract.md §4/§14`。
2. 抽出 U2–U12 逐项状态/缺口/路径/依赖/owner/回退。
3. 对齐 P1–P5 波次、串并行、宽度、共享面、证据、时间墙；区分「原计划」与「现状折返」。
4. 整理 V-URSL-1 冻结项（V1–V14）+ 冻结后新增裁项（N1–N9）+ C-01~C-03 状态冲突。
5. 整理 F28/F38 硬依赖、可并行组、写边界。
6. 产出本文件；`note.md` 最小 append。

### (2) 交接状态

- **三值：未闭合。**
- 本包 = **静态准备/裁决包完成候选**；**不宣称 URSL / V-URSL-1 / 任何 U 闭合**。
- **待主线程/人类**：C-01~C-03 状态归一；V-URSL-1 呈裁；G2 closeout。
- **待 F38 owner**：`_contract.md` 1.1.0 登记；V1；FC27。
- **待 f28 owner**：桥端点；I4；C3/C4/C5/C6。
- **当前最大断链**：桥 `/undo` `/recovery` 缺失 → P2c live `BLOCKED(no_bridge_route)`。

### (3) 最终结果

- 本文件（`.trae/specs/ursl-undo-semantics/ledger/s_d2_package.md`）。
- `note.md` append 一条 S-D2 记录（五字段 + 四锚读取）。
- **未写**：`current-note.md`、`public/**`、产品码、rules、根 `AGENTS.md`、模块3/F38 产品写面。
- **未做**：live、起 dev、子代理、git、碰共享核/桥。

---

## 八、时间墙 / 资源门 / 复算入口

| 项 | 值 |
|---|---|
| 执行形态 | 静态阅读 + 静态写盘；**无测试/live/dev 子进程** |
| 时间墙 | 本任务属静态准备；未触 §4.16 单次 ≤5min 的测试执行上限（无装置运行） |
| 资源门 | 未起实例，无 RSS/avail 采样需求；未触共享核/桥 |
| 后续执行入口 | `test_reports/_harness/test_entry_adapter.py`（F40 唯一入口） |
| 后续证据落点 | `test_reports/ursl/<wp>/**` |
| 本包复算 | 以四锚原文 + `test_reports/ursl/**` + `branch_gap_audit.md` 交叉复核；本包不含新机测结论 |
