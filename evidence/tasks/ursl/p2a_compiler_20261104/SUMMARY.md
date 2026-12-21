# URSL P2a-1 · 编译器内核 + 能力映射 · 证据包

- **批次**：URSL P2a-1（W1-P2a）
- **日期**：2026-11-05（本地）/ 证据目录沿用 `20261104`
- **落位**：`modules/模块3_控制面闸门/undo_semantics/`（H-2 已裁）
- **三值状态**：**未闭合**（实现 + 本叶自测完成；待独立 GN-004 / 上级复核）
- **写边界**：仅模块3 `undo_semantics/**` + 本批测试 + URSL 四锚 + `.trae/documents/` 变更档 + 本证据目录；未改 F38 `cui/**`、模块0、cherry、`public/`；未起 dev；未碰共享核/桥；未 git。

---

## 一、交付物与接口

| 文件 | 职责 |
|---|---|
| `undo_semantics/dto.py` | 七个语义 DTO（`UndoIntent/UndoPlan/UndoReceipt/RestoreIntent/RestoreReceipt/Residual/BlockedOutcome`）+ 版本/枚举 + 编译器输入视图（`CheckpointNode/ChangeRecord/CheckpointView`） |
| `undo_semantics/mapping.py` | 12 能力 → `kind/scope/mode/幂等类/可逆性`；与 f28 冻结矩阵逐项核对，不一致即 `CapabilityMatrixMismatch`（fail-closed） |
| `undo_semantics/compiler.py` | `compile_intent(intent, capability_matrix, checkpoint_view) -> UndoPlan | BlockedOutcome`；τ / W / R / D(R) / X / legs / `expected_post_image` / `capability_id` / `mode` / 幂等键 |
| `undo_semantics/receipt.py` | `apply_plan_result(plan, execution_result) -> UndoReceipt`；verdict 唯一计算点；`build_noop_receipt` / `confirm_receipt` |
| `undo_semantics/residue.py` | append-only 残留账本（无 IO）；`OUT_OF_SCOPE` / `IN_SCOPE_UNRESOLVED` 分列；AUDIT 只能是 OUT_OF_SCOPE |
| `undo_semantics/__init__.py` | 公开 API 聚合（编译器 / 映射 / 收据 / 残留 / DTO） |

测试文件 6 个：`test_undo_semantics_{mapping,compiler,receipt,residue,boundary,contract}.py`。其中 `contract` 用 P4.1 契约模板（`specs/ursl-undo-semantics/contract/*.schema.json`）验证 6 类 DTO 投影（intent/plan/receipt/residual/restore intent/restore receipt）全部通过。

### 1.1 关键接口

```python
compile_intent(
    intent: UndoIntent | Mapping,
    capability_matrix: Mapping | None = None,
    checkpoint_view: CheckpointView | Mapping | None = None,
    *,
    ts: str = DETERMINISTIC_TS,
) -> UndoPlan | BlockedOutcome
```

- **BlockedOutcome 不产 receipt/plan**；`reason` 取自 `spec.md §4.7` 枚举。
- 语义分支（无可安全点 / 不支配 / 收据不存在 / 无 redo 目标 / 跨分支需 branch 等）走 `BlockedOutcome`；非法输入（`kind=disaster` / `mode=restore` / 畸形 ref / agent 代人类接受 partial）静态 `ValueError`。
- 编译器纯函数：不读时钟（`ts` 由调用方传入）、不做存储/哈希文件/回滚。

### 1.2 编译流水线

```
intent
  → 前置校验（版本/kind/scope/policy/confirmation/redo）
  → scope 解析（action / turn / checkpoint / selection）
  → τ 选择（最近 c ∈ ancestors(head)，c.seq ≤ lower_bound ∧ safe(c) ∧ dominates(c,W(I))；
             显式 checkpoint 可绕过 safe，但仍须 dominates；同 seq 异 root 按 head.branch → root 字典序 tie-break）
  → W(τ,head) ∩ scope(I)
  → R（可逆） / X（原理不可覆盖） / undecidable（证据缺口 / 无 tombstone）
  → D(R) 依赖闭包（content_refs / index_depends_on 传递闭包，排除 R）
  → legs（session / artifact）+ 幂等类投影（meta.idempotency_classes / legs_by_idempotency）
  → expected_post_image（补偿前守卫）
  → plan（target.coverage / capability_id / mode / confirmation）
```

---

## 二、12 能力映射（与 f28 冻结矩阵逐项一致）

| 能力 | 撤销该能力时 `kind` | `scope.kind` | ref 语义 | 幂等类（f28） | 可逆性 | 默认 mode | 默认腿 |
|---|---|---|---|---|---|---|---|
| `revert` | `redo` | `action` | 上一 revert receipt_id | `convergent` | reversible | `branch` | session |
| `unrevert` | `action` | `action` | revert capability / message set | `natural` | reversible | `in_place` | session |
| `compact` | `action` | `action` | compact action_id | `replay` | reversible | `in_place` | session |
| `fork` | `action` | `action` | child session id（abandoned） | `creative` | reversible | `branch` | session |
| `title.update` | `action` | `action` | title update action_id | `natural` | reversible | `in_place` | session |
| `session.delete` | `terminal` | `action` | session id（tombstone） | `terminal` | tombstone_required | `in_place` | session |
| `message.delete` | `terminal` | `action` | message id（tombstone） | `terminal` | tombstone_required | `in_place` | session |
| `part.delete` | `terminal` | `action` | part id（tombstone） | `terminal` | tombstone_required | `in_place` | session |
| `part.update` | `action` | `action` | part update action_id | `natural` | reversible | `in_place` | session |
| `regenerate` | `action` | `action` | regenerate action_id | `creative` | reversible | `branch` | session |
| `branch` | `action` | `action` | branch id（abandoned） | `creative` | reversible | `branch` | session |
| `export` | `action` | `action` | `export:<abs_path>`（本地，无核路由） | `local` | local_reversible | `in_place` | artifact |

> 机器可读版本：`capability_matrix.json`。幂等类来源 = f28 `capability_semantics`；URSL 只投影，不另立能力名。任一不一致 → `CapabilityMatrixMismatch`（导入期 + 每次 `compile_intent` 均校验）。

---

## 三、八场景纯逻辑覆盖

| # | 场景 | 覆盖测试 | 关键判据 |
|---|---|---|---|
| 1 | 误输入 | `test_scenario_1_mistyped_input_complete_noop` / `test_undo_returns_copy_with_new_identity` | τ=动作前安全检查点；`verdict=complete`；`out_of_scope=[]`；重复点击 `status=noop` 且 `original_receipt_id` 指向首次 |
| 2 | 后悔 | `test_scenario_2_regret_cognitive_partial_pending` | 产物可回 + 决策 supersede；`OUT_OF_SCOPE=COG` 单列；锚点确认 `pending` → `partial`；不混入 residuals |
| 3 | 长任务 | `test_scenario_3_long_task_sparse_checkpoint` / `test_auto_prefers_latest_safe_ancestor_not_full_snapshot` | 选最近安全祖先（非全量快照）；R ⊆ scope |
| 4 | 分叉 | `test_scenario_4_fork_branch_keeps_old_branch` / `test_mixed_creative_action_defaults_to_branch` | fork 默认 `branch`；输入视图不被修改（旧分支保留） |
| 5 | 压缩 | `test_scenario_5_compact_out_of_scope_is_not_partial` | 投影可重展开为 COVERED；`OBS/COST` 单列；`verdict=complete` 不降级 |
| 6 | 外部副作用 | `test_scenario_6_external_side_effect_does_not_block` | 本地文件可回；`EXT` 单列；不阻断；`verdict=complete`（仅覆盖面） |
| 7 | 稀疏恢复 | `test_scenario_7_sparse_selection_does_not_expand_tree` | 只回指定路径；`D(R)` 邻域包含；邻域外不扩张 |
| 8 | 崩溃/掉电（DR） | `test_scenario_8_dr_is_a_separate_type` | `RestoreIntent/RestoreReceipt` 类型分离；`RestoreIntent` 拒绝 `mode`；`RestoreReceipt` 无 `verdict/out_of_scope/redo_ref` |

> 场景 8 是 DR 面，只验证类型边界；真正 DR 取证归 P3.2。八场景中的行为链/UI 端到端由 P2c/P5 通道 B 承载，本叶只覆盖纯逻辑分支。

---

## 四、测试 / 红先证 / 器械自检

### 4.1 测试结果

| 运行 | 命令 | rc | 结果 |
|---|---|---|---|
| GREEN | `python -m pytest <6 个 test_undo_semantics_*.py> -q` | 0 | **98 passed, 12 skipped** |
| 收集 | 同上 `--collect-only -q` | 0 | **110 tests collected** |
| 模块3 回归 | `python -m pytest modules/模块3_控制面闸门 -q` | 0 | **477 passed, 16 skipped** |
| RED | `$env:URSL_RED='1'; python -m pytest ... -k red_first -q` | 1 | **12 failed（按设计）** |

原始输出：`green.txt` / `red_first.txt` / `collect_only.txt`；机器记录：`red_first.json` / `self_check.json` / `contract_compat.json` / `capability_matrix.json`。

### 4.2 红先证（两跑制）

RED 跑中 12 条反事实断言全部失败，证明判据有区分力、非恒真：

| 判据 | RED 反事实 | GREEN 正向 |
|---|---|---|
| 映射 fail-closed | 篡改幂等类/kind 后断言 `validate` 不报错 → 失败 | 正常矩阵通过 |
| τ 无安全点 | 断言无安全点仍产 `UndoPlan` → 失败 | 返回 `BlockedOutcome(no_safe_checkpoint)` |
| `OUT_OF_SCOPE` 不降级 | 断言含 EXT 的收据为 `partial` → 失败 | `verdict=complete` |
| `skipped` 降级 | 全 skipped 断言 `complete` → 失败 | `verdict=partial` |
| 残留分列 | 断言 OUT_OF_SCOPE 进入 residuals → 失败 | 两字段分离 |
| AUDIT 约束 | 构造 AUDIT + IN_SCOPE 期望不报错 → 失败 | `Residual` 拒绝 |
| 依赖边界 | 期望 `compiler.py` 含 `import cui.core` → 失败 | 无禁用依赖 |
| 术语单点 | 期望 `UndoPlan` 定义两次 → 失败 | 仅 `dto.py` 一次 |
| 未知字段 | 期望 `UndoIntent` 接受 `refs` → 失败 | `from_mapping` 拒绝 |
| 契约 additionalProperties | 期望 plan 含 `extra` 通过 schema → 失败 | P4.1 schema 拒绝 |

### 4.3 器械自检（观测动作发生性）

本批为纯逻辑测试，无浏览器/实例/端口观测；自检项为：

- 收集数 > 0：`110` ✅
- GREEN 全通过且 `failed=0`、`passed>0`：`98/0` ✅
- RED 按设计失败且 `rc≠0`：`12 failed / rc=1` ✅
- 六个测试文件存在：`6/6` ✅

结论：`self_check.json.instrument_verdict = PASS`。

---

## 五、三值状态与残余

| 项 | 三值 | 说明 |
|---|---|---|
| **P2a-1 实现 + 本叶自测** | `已闭合`（本叶范围） | 代码在盘、GREEN/RED/自检齐全 |
| **U3 意图分类/τ** | `未闭合` | 本叶提供证据；待独立 GN-004 / 上级复核 |
| **U4 覆盖承诺分层** | `未闭合` | 同上 |
| **U11 保留/redo/compact/fork/terminal（编译器侧）** | `未闭合` | 本叶只覆盖纯逻辑分支；GC/持久化/执行归 P1/P2b |
| **P2a-1 整体** | `未闭合` | 未越级宣称闭合 |

**残余 / 不覆盖（显式登记）**：

1. **真实 F38 DAG 集成**：本叶用合成 `CheckpointView` 验证 τ/tie-break；真实 DAG/分叉证据归 P1a-3。
2. **`capability_id` 为编译器生成的确定性语义 ID**，不是 F38 执行期签发的 capability；真正 issue/verify 归 P1b-1/P2b-1。
3. **`cui.undo/1.0.0` 传输信封 / in-process facade vs IPC 未实现**（V-URSL-3 未裁，不在本叶范围）。
4. **执行期 verify / 守卫写入未实现**：本叶只产出 `expected_post_image`；补偿执行与 `verify_all` 归 P1/P2b。
5. **`ambiguous_target` 为防御分支**：真实输入中 root 字典序 tie-break 已收敛；测试用合成重复节点验证该分支可达。
6. **`cognitive` refs 目前从 `intent.refs` 读取**；从 checkpoint 变更自动推导 refs 归 P2b-3/P2b-4 接线。
7. **未接 UI / 未起 dev / 未碰共享核桥 / 未 git**（写边界遵守）。

---

## 六、H-2 落位确认

- **落位**：`modules/模块3_控制面闸门/undo_semantics/`（spec §5.4 / note H-2 推荐口径）。
- **纯语义**：无 IO、无存储、无回滚；`dto/compiler/mapping/receipt/residue` 全部纯函数/不可变状态。
- **依赖边界**：`grep` 静态断言 + `test_undo_semantics_boundary.py` 证明不 import `cui.core` / `cui.adapters` / 模块0 / cherry / 网络/子进程/文件 IO。
- **单一实现**：七个语义 DTO 只在 `dto.py` 定义一次；未建第二套回滚。
- **跨模块传输**：本叶未建任何通道；等待 V-URSL-3。

---

## 七、复算命令

```powershell
# GREEN
python -m pytest "modules/模块3_控制面闸门/test_undo_semantics_mapping.py" `
  "modules/模块3_控制面闸门/test_undo_semantics_compiler.py" `
  "modules/模块3_控制面闸门/test_undo_semantics_receipt.py" `
  "modules/模块3_控制面闸门/test_undo_semantics_residue.py" `
  "modules/模块3_控制面闸门/test_undo_semantics_boundary.py" `
  "modules/模块3_控制面闸门/test_undo_semantics_contract.py" -q

# RED（期望 12 failed / rc=1）
$env:URSL_RED='1'; python -m pytest <同上五个文件> -k red_first -q; Remove-Item Env:URSL_RED

# 模块3 回归
python -m pytest "modules/模块3_控制面闸门" -q
```
