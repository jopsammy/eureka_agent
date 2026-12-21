# W4-URSL · URSL undo/recovery 静态实现组 brief

> **身份**：W4-URSL（URSL undo/recovery 静态实现组 lead）。
> **目标**：按 V-URSL-1（2026-11-04 已批准）、V-URSL-3（2026-11-05 裁 C 混合）与 URSL P1–P5 推进 **U2–U12 静态实现 / 证据**。
> **性质**：**静态实现 + 静态机测**；**不跑 live、不改 `public/`、不改 `current-note.md`、不改用户 `DECISION_SHEET`**。
> **三值**：URSL 整体 / U2–U12 = **未闭合**。本文件只登记执行态与证据，**代码存在 ≠ URSL 闭合**。
> **拓扑**：本批由 **W4 组级 lead 内联执行**（未拉起子叶；无下级 `task_id`），未超过「最多 2 叶」上限；无组级共享窗口，不建中层语义层。
> **写面**：模块3 `undo_semantics/{state,bridge,__init__}.py` + 本批测试/证据 + `.trae/documents/` + URSL 四锚 + note + 本文件。**未写** `public/`、模块0、模块14、cherry、`current-note.md`、S5 四锚、`DECISION_SHEET`。
> **时间墙**：静态 + 单测；F40 case/whole = 120s/120s；实测 0.55s、0.55s、3.68s，均未超墙；无 live/dev/子代理；未碰共享核 4096 / 桥 8770；未 git。

---

## 〇、四锚已读 + 裁决确认（不重开）

- **四锚已读**（2026-11-07/08，本会话逐份全文读取，非摘要）：
  - `.trae/specs/ursl-undo-semantics/spec.md`
  - `.trae/specs/ursl-undo-semantics/topology.md`
  - `.trae/specs/ursl-undo-semantics/tasks.md`
  - `.trae/specs/ursl-undo-semantics/checklist.md`
  - 同族 `note.md`；`ledger/s_d2_package.md`；`ledger/s_d2b_w0_brief.md`；f38 `ledger/s_d1_package.md`；`s5-finalization/ledger/branch_gap_audit.md`。
- **V-URSL-1 = 已批准（2026-11-04 人类裁决回灌）**：`note.md §「人类裁决回灌」`。「待呈递」是四锚顶部 P0 时点快照，保留不重写。**不重开**。
- **V-URSL-3 = 已裁 C 混合（2026-11-05）**：in-process facade + 跨进程 IPC/HTTP；`note.md §「P2b + V-URSL-3 记录」`。**不重开**。
- **H-1~H-6 = 已裁（采用）**。

---

## 一、U2–U12 逐项状态（静态面）

> 状态 = `三值` + 本批动作。**未闭合** 表示仍需 owner 依赖 / GN-004 / 人类 / live。

| U | 三值 | 已落实现（引用） | 本批静态落地 | 未落 / 阻塞前置 |
|---|---|---|---|---|
| **U2** 语义契约冻结 | **未闭合** | spec §四 DTO；`contract/` 10 schema；validator 正 25 / 反 45 | **s0601 patch 文本**（F38 1.1.0 + `cui.undo/1.0.0` 登记；`sa` description PATCH 计划） | F38 `_contract.md` 登记（owner F38）；V-URSL-2 + Geass + 人类（public）；A-GAP-2/6 |
| **U3** 意图分类 / τ | **未闭合** | `compiler.py` τ/R/D(R)/X；12 能力映射 | `bridge.py` 把 action/turn/checkpoint/selection 全档接入 `compile_intent`；路由解析唯一契约 | 真实 F38 DAG 集成；同 seq 异 root 真实样本；cognitive refs 自动推导 |
| **U4** 覆盖承诺分层 | **未闭合** | `out_of_scope` 单列；AUDIT 约束；B-6 反例 | **失败隔离不污染 OOS**：executor 崩溃 → `partial` + `IN_SCOPE_UNRESOLVED` residual，绝不 complete；OOS 仍单列 | live 路径；H-1/H-4 已裁但需 live 呈现 |
| **U5** 双腿 + 单收据 | **未闭合** | 单 plan/单 receipt；legs 不变量 | bridge 返回**单个** receipt（不产第二收据） | session 腿真实 F28 执行器（f28 C3/C4）；双腿 live |
| **U6** 补偿/守卫/verify/幂等/capability | **未闭合** | expected_post_image；verify_all；两级幂等键 | **`ReceiptIndex`**：`request_intent_key` 首次 applied 锚点 + `undo_key`/`recovery_key` 唯一；重复 applied → `IdempotencyViolation`；重复请求 → `noop`（无第二次副作用） | verify 证据一等化；取消同 key noop 语义（N1）；跨进程 receipt store |
| **U7** 残留 / OUT_OF_SCOPE 单列 | **未闭合** | `cui/core/residue.py`；receipt 双字段 | bridge 原样透传 `residuals` / `out_of_scope`；失败 residual 可审计 | live UI 呈现；AUDIT 真实样本对账 |
| **U8** 认知投影 / supersede | **未闭合** | cognitive 五字段；pending→confirmed | **状态机确认**：`confirm` 只接受 PENDING；`accept`→CONFIRMED、`reject`→REJECTED；**append-only**（原 pending 保留）；**二次确认 → `TransitionError`** | 真实锚点/契约确认；H-6 不自动写 |
| **U9** append-only / DAG | **未闭合** | F38 `parents/supersedes/branch_id` | 索引层 append-only：不得覆盖既有 `receipt_id` | F38 DAG 独立闭合证据；旧分支真实样本 |
| **U10** 事务式完成语义 | **未闭合** | verdict 真值表；skipped 降级；T2-R3/R5 | **失败隔离**：executor 异常 → `verdict=partial`（两腿 `failed`），不假 complete | verify 一等化；`target.coverage=partial/undecidable` 全路径 |
| **U11** 保留/GC/redo/compact/fork/terminal | **未闭合** | retention classify；redo/compact/fork/terminal 编译器语义 | **redo/重复请求 noop** 由索引层承接（`noop_for`）；recovery 同构 noop | retention 只分级不删除（无真实 GC 后 redo）；compact 原文真实样本 |
| **U12** 边界不混同 | **未闭合** | `UndoIntent` 静态拒绝 `mode=restore`/`kind=disaster`；DR 独立 | bridge 只收 `/undo`、`/recovery`，不接受 DR/restore 路径；`session_id` 与路径不一致 → 400 | `public` `sa` description s0601 PATCH；H-5 跨面；P3.1 旁路 |

### 1.1 本批新增的两项静态能力（U6/U8/U10 主要承载）

1. **`undo_semantics/state.py` — undo/recovery 状态机 + append-only receipt index**
   - `OperationState` 派生：`BLOCKED / APPLIED / PENDING / NOOP / CONFIRMED / REJECTED / CANCELLED / FAILED`。
   - `ALLOWED_TRANSITIONS`：`APPLIED→NOOP`、`PENDING→CONFIRMED/REJECTED`；其余拒绝（`TransitionError`）。
   - `ReceiptIndex`：首次 applied 锚点、`undo_key`/`recovery_key` 唯一、`noop_for`、`confirm`（append-only、二次确认拒绝）、重复 receipt_id 拒绝。
2. **`undo_semantics/bridge.py` — P2c 桥路由内核**
   - 路由唯一契约：`POST /api/session/<sid>/undo`、`POST /api/session/<sid>/recovery`（与 P2c 渲染层 `useMessageOperations.ts` 完全一致）。
   - 流程：`intent → compile → index/幂等 → executor → apply_plan_result/apply_recovery_result → receipt`。
   - **失败隔离**：executor 抛异常 → 两腿 `failed` + executor residual → `partial`（绝不 complete）。
   - 不 import F38；executor / view 由调用方注入（V-URSL-3 C）。

---

## 二、P1–P5 状态 / 依赖

| 阶段 | 状态 | 依赖 / 门 | 本批关系 |
|---|---|---|---|
| **P0** | 规划面完成候选；V-URSL-1 已批准 | GN-004 T1 R17 警示放行 | 只读 |
| **P1**（F38 G1–G10） | 执行态完成；F38 `_contract.md` 未登记 1.1.0 | F38 owner（T1）；D-02 | 本批出 s0601 patch |
| **P2a**（编译器） | 执行态完成（98P/12S） | — | 本批在其上加重路由/状态机 |
| **P2b**（能力/双腿/传输） | 执行态完成 | V-URSL-3 = C（已裁） | 只读 |
| **P2c**（UI） | UI 执行态完成；**桥端点缺失** | f28 WP2（模块0）；真实 F28 session 执行器 | **本批补桥路由内核；module0 注册 = BLOCKED** |
| **P3.1**（i18n） | 旁路，不计 URSL 判据 | 他支线 | 不碰 |
| **P3.2**（DR） | 4 场景 53 checks 执行态；RTO/SA=null | F38 FC27 | 只读 |
| **P4.1** | 10 schema + validator 执行态 | — | 只读 |
| **P4.2** | 未触发 | V-URSL-2 + s0601 + 人类 | patch 文本（不写 public） |
| **P4.3** | C 混合传输实现执行态 | — | 本批 bridge 消费其语义 |
| **P5** | 未开始 | P2c-2 + P3.2 + P4 + 人类 [V] | 不可做（live） |

---

## 三、改文件清单

| # | 文件 | 类型 | 说明 |
|---|---|---|---|
| 1 | `modules/模块3_控制面闸门/undo_semantics/state.py` | 新增 | 状态机 + append-only 幂等索引 |
| 2 | `modules/模块3_控制面闸门/undo_semantics/bridge.py` | 新增 | P2c 桥路由内核 + 失败隔离 |
| 3 | `modules/模块3_控制面闸门/undo_semantics/__init__.py` | 修改 | 导出 `state` / `bridge` |
| 4 | `test_reports/ursl/w4_20261108/w4_static_checks.py` | 新增 | GREEN 8 + RED 6 静态判据 |
| 5 | `test_reports/ursl/w4_20261108/w4_regression.py` | 新增 | 既有 module3 undo 套件回归入口 |
| 6 | `.trae/documents/20261108_模块0_URSL_f38契约缺口_s0601_patch.md` | 新增 | s0601 patch 文本（未执行） |
| 7 | `test_reports/ursl/w4_20261108/f40_green|f40_red|f40_regression/**` | 新增 | F40 证据 |
| 8 | URSL `spec/topology/tasks/checklist/note` + 本文件 | append | 执行注记 |

**未写**：`public/**`、`current-note.md`、`DECISION_SHEET.md`、`modules/模块0`、`modules/模块14`、cherry、S5 四锚。

---

## 四、F40 证据（唯一入口）

| 运行 | run_id | 结果 | wall | 证据 |
|---|---|---|---|---|
| GREEN（静态判据） | `20261107T234311Z_37592` | **PASS**；`GREEN 8/8` | 0.555s | `test_reports/ursl/w4_20261108/f40_green/` |
| RED（红先证） | `20261107T234314Z_32048` | **PASS**；`RED-as-designed 6/6` | 0.552s | `test_reports/ursl/w4_20261108/f40_red/` |
| 回归（既有套件） | `20261107T234323Z_2512` | **PASS**；`141 passed, 8 skipped` | 3.678s | `test_reports/ursl/w4_20261108/f40_regression/` |

- **命令模板**：
  - `python test_reports/_harness/test_entry_adapter.py --script test_reports/ursl/w4_20261108/w4_static_checks.py --script-arg --phase --script-arg green --case-timeout-s 120 --whole-timeout-s 120 --evidence-dir test_reports/ursl/w4_20261108/f40_green --cwd D:\eureka_agent`
  - 同上 `--script-arg red` → `f40_red`
  - `python test_reports/_harness/test_entry_adapter.py --script test_reports/ursl/w4_20261108/w4_regression.py --case-timeout-s 120 --whole-timeout-s 120 --evidence-dir test_reports/ursl/w4_20261108/f40_regression --cwd D:\eureka_agent`
- **红先证口径**：RED = 反事实断言期望 `AssertionError`（`red_idempotency` / `red_transition` / `red_router_get` 用 guard 捕获后转 `AssertionError`，证明守卫非恒真）；GREEN = 正向断言。两跑均 PASS。
- **器械自检**：脚本内 `PROGRESS` 心跳 + 每检查点 `green-pass` / `red-as-designed` 记录；F40 记录 `preflight.json` / `result.json` / `time_wall.json` / `resources.json` / `orphans.json`。
- **回归覆盖**：boundary / compiler / contract / orchestrator / receipt / transport / p2b 七个既有文件。

---

## 五、BLOCKED 项与前置

| # | 项 | 状态 | 前置 / owner |
|---|---|---|---|
| B1 | F38 `_contract.md` 登记 `cui.control/1.1.0` + `cui.undo/1.0.0` | **BLOCKED** | F38 owner（T1 模块14）；patch 文本已备（`.trae/documents/20261108_..._s0601_patch.md §2.1`） |
| B2 | `public/schema/undo/recovery_receipt.schema.json` `sa` description PATCH | **BLOCKED** | V-URSL-2 人类批准 + Geass + s0601 + 前后指纹；本批**未写 public** |
| B3 | module0 `u0_http_bridge` 注册 `/undo` `/recovery` | **BLOCKED** | f28 WP2 令牌；**模块0 明令不 import 模块3**（`u0_capability_semantics_consumer.py` 边界），需 provider 注入或 HTTP/IPC 到 F38；本批只交路由内核 |
| B4 | session 腿真实 F28 会话/消息执行器 | **BLOCKED** | f28 C3/C4；当前诚实 `partial` |
| B5 | P2c / P5 live MDLT | **BLOCKED** | B3 + B4；前置门未过，不报假绿 |
| B6 | GN-004 / G2 / 人类 [V] | **未做** | 主线程/人类；本批不宣称闭合 |

---

## 六、声明

- **不跑 live**：未起 dev、未注入提示词、未碰共享核 4096 / 桥 8770。
- **不改 `public/`**：只出 s0601 patch 文本；`public/` 逐字节未变。
- **不改 `current-note.md` / `DECISION_SHEET.md`**。
- **不把代码存在写成 URSL 闭合**：U2–U12 全部 **未闭合**；本批只推进静态实现与证据。
- **不重开**：V-URSL-1 / V-URSL-3 / H-1~H-6 已裁，按现状引用。

---

## 七、交接三段

### (1) 工程过程

1. 读四锚 + note + s_d2 / s_d2b / f38 s_d1 / branch_gap_audit；确认 V-URSL-1/3 已裁。
2. 抽 U2–U12 / P1–P5 状态与依赖。
3. 实现 `state.py`（状态机 + append-only 幂等索引）与 `bridge.py`（P2c 路由内核 + 失败隔离），更新 `__init__` 导出。
4. 写 GREEN 8 / RED 6 静态判据 + 回归入口；经 F40 三跑全 PASS。
5. 出 F38 契约缺口 s0601 patch 文本（未执行）。
6. 写本 brief；四锚 + note append。

### (2) 交接状态

- **三值：未闭合。**
- 本批 = **静态实现 + 静态证据执行态完成**；URSL / U2–U12 / P1–P5 **均未闭合**。
- 待 F38 owner：B1；待 Geass/人类：B2；待 f28 WP2：B3/B4；待人类：B6。
- **最大断链**：P2c live 仍 `BLOCKED(no_bridge_route)`（module0 注册未做）。

### (3) 最终结果

- 新增 2 个模块3 文件 + 导出；3 份 F40 证据；1 份 s0601 patch 文本；本 brief + 四锚/note append。
- F40：GREEN 8/8、RED 6/6、回归 141 passed / 8 skipped。
- **未产出**：live 证据、public 变更、GN-004 结论、人类 [V]、任何闭合声明。
- **接续入口**：B1 → B2 → B3 → B4 → B5 → B6。
