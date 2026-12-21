# P2a-1 · 八场景纯逻辑覆盖明细

> 本叶只覆盖编译/收据的纯逻辑分支；端到端行为链（提示词注入 → 真实 UI/核）归 P2c/P5 通道 B。  
> 每个场景都映射到可复跑的测试方法，断言均为等值/集合/计数/结构，不是开放描述。

| # | 场景 | 测试方法（`test_undo_semantics_*.py`） | 机判断言 |
|---|---|---|---|
| 1 | 误输入 | `TestEightScenarios.test_scenario_1_mistyped_input_complete_noop`；`TestIdempotencyAndConfirmation.test_noop_returns_copy_with_new_identity`；`test_noop_of_noop_keeps_first_applied_receipt` | τ 为动作前安全点；`reversible=("msg",)`；`verdict=complete`；`out_of_scope=()`；`noop.status=noop` 且 `original_receipt_id` 指向首次 applied |
| 2 | 后悔 | `test_scenario_2_regret_cognitive_partial_pending` | `confirmation_required=True`；`confirmation_scope=("a1",)`；`cognitive.confirmation=pending`；`out_of_scope` 含 `COG`；`verdict=partial`；`residuals=()` |
| 3 | 长任务 | `test_scenario_3_long_task_sparse_checkpoint`；`test_auto_prefers_latest_safe_ancestor_not_full_snapshot` | 目标为 `c12`（最近安全祖先），非 `c1`/全量快照；R ⊆ scope |
| 4 | 分叉 | `test_scenario_4_fork_branch_keeps_old_branch`；`test_mixed_creative_action_defaults_to_branch` | `mode=branch`；编译前后输入视图完全相等（旧分支不被删除） |
| 5 | 压缩 | `test_scenario_5_compact_out_of_scope_is_not_partial` | `reversible=("proj",)`；`out_of_scope={OBS,COST}`；`verdict=complete`；`residuals=()` |
| 6 | 外部副作用 | `test_scenario_6_external_side_effect_does_not_block` | 返回 `UndoPlan`（不是 Blocked）；`out_of_scope=("EXT",)`；`verdict=complete` |
| 7 | 稀疏恢复 | `test_scenario_7_sparse_selection_does_not_expand_tree` | `reversible=("file",)`；`dependencies=("idx",)`；`msg` 不在 R/D；`out_of_scope=()` |
| 8 | 崩溃/掉电（DR） | `test_scenario_8_dr_is_a_separate_type` | `RestoreIntent.from_mapping({...,mode})` 抛错；`RestoreReceipt` 无 `verdict/out_of_scope/redo_ref` |

## 边界分支（登记，不并入八场景）

| 分支 | 测试方法 | 期望 |
|---|---|---|
| 无安全点 | `test_no_safe_checkpoint`；RED `test_red_first_no_safe_checkpoint_must_not_yield_plan` | `BlockedOutcome(no_safe_checkpoint)`，不产 plan/receipt |
| 不支配 | `test_explicit_checkpoint_bypasses_safe_but_requires_dominance` | `BlockedOutcome(no_scope_dominance)` |
| 同 seq 异 root | `test_tie_break_prefers_head_branch_then_root_order` | 先 head.branch，再 root 字典序 |
| 仍歧义（防御） | `test_ambiguous_target_is_defensive_but_reachable` | `BlockedOutcome(ambiguous_target)` |
| 跨分支未 branch | `test_cross_branch_requires_branch_mode` | `cross_branch_requires_branch` |
| 无 tombstone 删除 | `test_terminal_without_tombstone_is_undecidable` | 收据 `undecidable`，不猜 |
| 显式 undecidable 检查点 | `test_explicit_undecidable_checkpoint_is_allowed_but_auto_is_not` | 显式允许；自动选择拒绝 |
| redo 收据缺失 / 无目标 | `test_redo_receipt_not_found` / `test_redo_no_redo_target` | 对应 `BlockedOutcome` |
| 非法确认组合 | `test_invalid_confirmation` / `test_contract_refs_require_on_public` | `invalid_confirmation` |
| 静态非法输入 | `test_kind_disaster_static_reject` / `test_mode_restore_static_reject` / `test_checkpoint_ref_malformed_static_reject` / `test_selection_ref_must_be_null` / `test_allow_partial_requires_human` | `ValueError`（不产 receipt） |
