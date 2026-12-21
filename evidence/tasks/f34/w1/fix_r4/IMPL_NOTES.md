# f34 fix_r4 · 实现说明（T3-1 目标子树逐层计量 / T3-2 新口径）

- 日期：2026-11-03
- 变更档：`.trae/documents/20261103_模块0_f34T3计量口径修正.md`（issue_id `模块0-20261103-05`）
- 写面：`modules/模块0_核适配层/**`、`test_reports/f34/**`、`.trae/specs/f34-subagent-hang-guard/**`、`.trae/documents/**`
- **未触碰**：cherry、`opencode/**`、`public/**`、`.eureka/**`、`AGENTS.md`、f27/f36 锚点、s5-finalization；未 git 写；未起 dev / 未连 CDP / 未碰 4096 / 8770。

## 1. 文件与行号

### 1.1 新增判定模块 `modules/模块0_核适配层/f34_t3_criteria.py`

| 行 | 符号 | 作用 |
|---|---|---|
| 58 | `build_tree_from_sessions` | 由 `[{id,parentID}]` 建父链/子链/绝对深度；父不在集合内视为快照根；环/不可达 → `depth=None` |
| 109 | `build_tree_from_target_payload` | 旧 artifact 兜底：`lineage.chain` + `target.depth` 反推；`descendants` 标 `synthetic_ids`（出现终止 ⇒ `evaluable=False`） |
| 155 | `subtree_ids` | 目标子树 = target + 全部后代（BFS，防环） |
| 174 | `tree_snapshot` | live 落盘紧凑快照（id/parentID/depth），支持按根裁剪 |
| 207 | `judge_t3_1` | 目标子树逐层计量 |
| 286 | `judge_t3_2` | `delivered=true` + 零 delta + 零 parent message |
| 333 | `judge_t3_4` | `guard/failed/arbitrated` + `mismatch=false`（不回退） |

### 1.2 T3-1 去重逻辑与判定式（`f34_t3_criteria.py:226-260`）

```python
terminated_ids = 去重(events where kind=="arbitration" and status=="terminated")
in_subtree    = [sid for sid in terminated_ids if sid in subtree_set]   # :233
excluded      = [sid for sid in terminated_ids if sid not in subtree_set]  # :234
layer(sid)    = depth(sid) - depth(target)                              # :251
layers        = sorted(set(layer(sid) for sid in in_subtree))           # :248-254
required_min  = target_depth                                            # :255
ok            = evaluable and len(layers) >= required_min               # :256-260
```

- **tree-wide 兄弟事件不参与判定**，只进入 `excluded_terminated_session_ids`（审计）。
- 目标子树内若出现无法定层的终止（深度未知 / `synthetic`）⇒ `evaluable=False`，不臆断。
- `required_min = target_depth`（depth2 ⇒ 2 层），**不设 `max(2, ...)` 兜底**、不降阈值。

### 1.3 T3-2 判定式（`f34_t3_criteria.py:296-311`）

```python
notifications = kind == "parent_notification"
delivered     = [e for e in notifications if e.get("delivered") is True]
all_delivered = bool(notifications) and len(delivered) == len(notifications)   # :307
zero_delta    = parent_delta == 0 and root_delta == 0                          # :308
no_parent_msg = count(main_action_attempt where action=="parent_message") == 0 # :309
ok            = evaluable and all_delivered and zero_delta and no_parent_msg   # :311
```

`skipped` 只计入 `skipped_count`（信息项），**不参与 ok**。

### 1.4 live 夹具（`test_reports/f34/w1_live/guard_map_20261103/guard_case.py`，同步副本 `test_reports/f34/w1/fix_r4/guard_case_r4.py`）

| 行 | 改动 |
|---|---|
| 212 | 新增 `tree_sessions()`：kernel 列表 + `pick.lineage/descendants` 补洞（仅补缺失） |
| ~708 | 删除 `terminated_all`（tree-wide 计数） |
| 719 | `criteria["T3_1_layered"] = T3C.judge_t3_1(rows, target_kernel, tree=measured_tree)` |
| 722 | `criteria["tree_snapshot"] = T3C.tree_snapshot(measured_sessions, root_kernel_from_lineage)` |
| 729 | `criteria["T3_2_parent_notification"] = T3C.judge_t3_2(rows, parent_delta=..., root_delta=...)` |

### 1.5 单测（`modules/模块0_核适配层/test_f34_eureka_guard.py`）

| 行 | 用例 | 说明 |
|---|---|---|
| 3065 | `test_t3_1_target_subtree_layers_reach_target_depth` | 四节点链 root→mid→target(2)→leaf(3)；守卫自深层起终止；目标子树 layers=2 ≥ 2 |
| 3135 | `test_t3_1_tree_wide_sibling_terminations_do_not_pass` | 旧 artifact 形态：target + 同父兄弟各 1 条 ⇒ tree-wide=2 但新口径 `ok=false`（红先证） |
| 3172 | `test_t3_2_delivered_true_and_zero_deltas` | delivered=true + 零 delta 判绿；delivered=false / skipped-only / delta≠0 判不成立 |

## 2. 旧 artifact 复算结果（新口径）

`analyze_live_r4.py --result test_reports/f34/w1_live/fix_r3_live/T3/result.json`
→ `analyze_old_artifact.json`

| 项 | 结果 |
|---|---|
| T3-1 | `evaluable=true` / **`ok=false`** / `target_depth=2` / `required_min=2` / `subtree_terminated_layers=1` / `layers=[0]` / `excluded=[ses_e61e9b8c6…]` |
| T3-2 | `ok=true` / `notifications=2` / `delivered=2` / `skipped=0` / `parent_delta=0` / `root_delta=0` / `parent_message_calls=0` |
| T3-4 | `ok=true` / `guard/failed/arbitrated` / `mismatch=false` |

**T3-1 判未闭合是如实结论**：产品在 depth2 上只终止了目标这一层；两后代为 `succeeded`，未产生更深层的终止事件。**未改阈值、未改口径**。

## 3. 下一次 live 的测试设计建议（GL 排程）

1. **单窗单目标、depth2**，且**目标的后代也要处于挂起态**（例如让 C1/C2 执行 `time.sleep(300)` 而不是 echo）——这样守卫会按「最深层优先」先终止后代、再终止目标，目标子树才会覆盖 layer1 + layer0。
2. 目标选择： conductor 的 `pick_target(case="t3")` 已要求 `depth>=2` 且后代数 ≥2；保持不变。
3. 窗口内读取 `criteria.T3_1_layered`：
   - 必须 `evaluable=true` 且 `subtree_terminated_layers >= target_depth`；
   - `excluded_terminated_session_ids` 只作审计，**不得**用来补层数。
4. 完成后用 `python test_reports/f34/w1/fix_r4/analyze_live_r4.py --result <T3/result.json>` 复算（优先读 `criteria.tree_snapshot`）。
5. T3-2 只看 `notifications/delivered/parent_delta/root_delta/parent_message_calls`；`skipped` 仅记录。
6. T3-4 保持 `guard/failed/arbitrated` + `mismatch=false`，不得回退。

## 4. 回滚

- 改前副本：`test_reports/f34/w1/fix_r4/guard_case_pre_r4.py`。
- 删除 `f34_t3_criteria.py` + 恢复 `test_f34_eureka_guard.py` / `guard_case.py` 即回到 fix_r3 口径。
