# URSL P2b + V-URSL-3 证据总览（2026-11-05）

> **三值：本批实现 + 证据 = 已完成（执行态）；P2b / V-URSL-3 / U2–U12 与 URSL 整体 = 未闭合**（待主线程拉 GN-004 与 G2；本组不自报闭合）。
> 人类 2026-11-05 裁决：V-URSL-3 = **C 混合**（同进程 in-process facade；跨进程/宿主 IPC/HTTP；统一 Plan/Receipt 信封）。

---

## 一、P2b 逐项（按 f28 能力语义）

| 能力 | 实现 | 证据 | 四值 |
|---|---|---|---|
| **redo** | `compile_intent(kind=redo)` 解析 receipt→`redo_ref`，`mode=branch`；无选区时窗口 = `redo_ref` 后全部变更；重复编译同 `request_intent_key`/`undo_key` | `test_undo_semantics_p2b.py::RedoSemanticsTests`（5 项）；红先证 `redo_branch_converges` | PASS |
| **compact** | `session_ops` 产出 `reexpand` + `summary_superseded=true` / `summary_ref` / `original_ref`（有 before_image 时）/ `original_ref_available`；OBS/COST 归 `OUT_OF_SCOPE`，不降级 verdict | `CompactSemanticsTests`（4 项）；红先证 `compact_obs_cost` | PASS |
| **fork / branch** | 撤销声明 `abandon`（绝不 `delete`），`mode=branch` | `ForkSemanticsTests`（2 项）；红先证 `fork_abandoned` | PASS |
| **terminal** | 有 tombstone → `restore_tombstone` 可恢复；无 tombstone → `undecidable`（含 `effect=irreversible` 组合）；tombstone + irreversible 仍恢复 + `out_of_scope(EXT)` | `TerminalSemanticsTests`（4 项）；红先证 `terminal_tombstone` | PASS |
| **revert 双腿** | 单 `UndoPlan`（session+artifact）、单 `UndoReceipt`；腿归属/重复跨腿/额外 applied/缺 applied 均降级；单腿失败不得伪报 complete | `RevertDualLegTests`（9 项）；红先证 `revert_leg_partial`；F38 `test_cui_ursl_p2b.py` | PASS |

**结构性不变量**（P2b 新增防御）：`legs.session ∩ legs.artifact = ∅` 且 `legs 并集 == R ∪ D(R)`（DTO + transport 双侧）；`applied ⊆ R ∪ D(R)`（receipt 侧）。

---

## 二、V-URSL-3 混合传输

| 项 | 实现 |
|---|---|
| 统一信封 | `undo_semantics/transport.py::ExecutionRequest{plan, request_intent_key, undo_key, receipt_id}` / `ExecutionResult`；必填校验 + plan 13 必填字段 + 未知字段拒绝 |
| 同进程 | `InProcessTransport(executor)`（现有 P2a → F38 直调） |
| HTTP | `HttpTransportServer`（`POST /undo/execute`、`GET /healthz`）+ `HttpPlanTransport` |
| IPC | `IpcTransportServer` / `IpcPlanTransport`（TCP loopback，4 字节长度前缀 JSON） |
| 边界 | 传输层只搬运：不编译 intent、不算 verdict、不改 plan/keys；module3 不 import `cui.*`，F38 不 import `undo_semantics`；`check_imports` 四零 |
| 契约 | 编译 plan 通过 `public/schema/undo/undo_plan.schema.json`（只读）；`_PLAN_REQUIRED` 与 public schema `required` 有守卫测试 |

F38 双腿接线：`cui/session_leg.py`（`SessionLegExecutor` 协议 + `UnwiredSessionLegExecutor` 诚实 partial）；`ControlServer` 注入 `session_executor`；artifact 腿走 `cui.core.rollback`，session 腿走注入执行器；未注入时 `session_leg_unwired` → `partial`。

---

## 三、测试 / 红先证 / 器械自检

| 项 | 结果 | 文件 |
|---|---|---|
| 定向（3 新测试文件） | **52 passed** | `green_targeted.txt` |
| 模块3 全量 | **561 passed / 16 skipped** | `m3_full_regression.txt` |
| F38 URSL 回归 | **78 passed** | `f38_ursl_regression.txt` |
| F38 全量 | **286 passed / 113 subtests** | `f38_full_regression.txt` |
| 红先证两跑 | **9/9 RED=AssertionError + 9/9 GREEN** | `red_first.json` / `red_first_stdout.txt` |
| 器械自检 | **PASS**：collection >0、HTTP healthz/execute 实测、IPC 回帧实测、public schema 校验、import boundary 四零、public manifest 10 文件 | `self_check.json` |
| 契约 validator | meta 0 / 正 25/25 / 反 45/45 / red harness PASS | `validate_result.json` |
| import boundary | `cycle=0 adapter_to_core=0 host_leak=0 core_io=0` | `import_boundary.json` / `.txt` |

---

## 四、独立复核（3 叶，逐叶 `task_id` 逐字）

| 叶 | 范围 | `task_id`（逐字） | 轮次与结论 |
|---|---|---|---|
| V1 | P2b 语义映射 | `ses_e56899c2effe2Xhj45rlF8KPWL` | 5 轮；F1/F2/F3/F4/F6/F7/F9/F10 = FIXED；F5/F8 = ACCEPT-RISK；最终 41/41 attack PASS，未发现假 complete |
| V2 | 混合传输 | `ses_e568978fbffeJEBPoFoXtFgzCU` | 2 轮；F-01/F-02/F-03 = FIXED；F-04（note 同步）由本批处理；O-01 接受；49/49 attack PASS |
| V3 | F38 双腿 | `ses_e568959cdffej7Gl03JTcRTFAv` | 2 轮；F-1/F-2/F-3 = FIXED；20/20 attack PASS；无新增缺陷 |

复核证据分别在 `leaf_v1_semantics/`、`leaf_v2_transport/`、`leaf_v3_f38/`（各含 `SUMMARY.md`、`self_check.json`、`red_first.json`、attack 脚本与 stdout）。

**修复摘要**：无 tombstone 删除（含 irreversible）→ undecidable；tombstone+irreversible 仍 restore + EXT；compact 摘要/原文声明；跨腿/重复跨腿/额外 applied/缺 applied 降级；redo 仅 action scope；plan legs 覆盖与不相交（DTO+transport）；transport 缺字段/未知字段/IPC 超长帧/stop 后错误包装。

---

## 五、残余（诚实边界）

1. **session 腿默认未接**：F38 未注入执行器时诚实 `partial`（`session_leg_unwired`）；真实 F28 会话/消息执行器接入仍待 f28 能力面。
2. **F5 ACCEPT-RISK（P3）**：DTO `copy_with(verdict=...)` 是数据载体；生产 verdict 只由 `apply_plan_result`/`confirm_receipt` 计算，contract schema 拒绝伪造 complete。
3. **F8 ACCEPT-RISK（P3）**：compact 无 `before_image` 时声明 `original_ref_available=false`，由执行器按对象 ref/journal 解析；journal 缺原文时执行器须 fail-closed。
4. **传输宿主未接 UI / 真实跨进程宿主**：本批只提供 `PlanTransport` 与最小 HTTP/IPC 端点；未接 cherry，未起 dev，未做 MDLT。
5. **跨进程 receipt store**：仍由 F38 `undo_execution` journal 承载（P0R-O5），统一 receipt store 待后续。
6. **Recovery 的 session_ops**：本批只生成 undo 的 session_ops；Recovery 侧沿用空集（不属 P2b 范围）。

---

## 六、边界合规

- 写面：模块3 `undo_semantics/**` + 模块3 测试、模块14 `cui/{api,session_leg}.py` + 测试、URSL/F38 四锚 + note、本证据目录、`.trae/documents/` 变更档。
- 未写：`public/**`（只读校验 + manifest）、模块0、cherry、`current-note.md`、S5 四锚；未起 dev；未碰共享核/桥；未 git。
- 本组不自报 `task_id`；组级 `task_id` 由主线程捕获。
