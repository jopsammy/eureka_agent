# f34 fix_r4 · 红先证（RED / GREEN 两跑制）

- 日期：2026-11-03
- 数据源（只读）：`test_reports/f34/w1_live/fix_r3_live/T3/result.json`
- 判定实现：`modules/模块0_核适配层/f34_t3_criteria.py`
- 复算脚本：`red_first.py`（RED 反事实 + 正向）/ `green_check.py`（GREEN 正向）
- 日志：`RED_run.log` / `GREEN_run.log`

## 1. 为什么要红先证

旧判据（tree-wide）把「同父兄弟的终止」当成了「逐层解链」：

- `terminated_events = 2`（`ses_e61ea0e5…` / `ses_e61e9b8c6…`）
- 两者均为 `depth=2`，父均为 `ses_e61ea1842…`（**同父兄弟**）
- `target` 子树（target + 两后代）内**仅 1 条终止**，两后代为 `succeeded`

因此旧判据在旧 artifact 上**判绿**（`tree-wide 2 >= max(2, depth 2)`），而「逐层」语义并不成立。新判据必须在**同一 artifact** 上判不成立，否则没有区分力。

## 2. RED（反事实断言，期望 `AssertionError`）

`red_first.py` 对旧 artifact 执行三条反事实断言（期望它们**全部抛异常**）：

### 2.1 T3-1

断言：`new_ok is True`（故意断言旧 artifact 会被新判据接受）。

实际异常文本：

```text
AssertionError: RED: new T3-1 rejects tree-wide sibling terminations (subtree_terminated_layers=1, target_depth=2, required_min=2, excluded=['ses_e61e9b8c6ffetU21kUmDO7tWVP'])
```

判读：新口径 `subtree_terminated_layers = 1 < required_min = 2`；兄弟 `ses_e61e9b8c6…` 落入 `excluded`，不参与判定。**旧口径前提成立**：同一 artifact 的 tree-wide 计数 = 2、旧口径 `ok = true`（`red_first.json.old_criterion_tree_wide`）——证明红不是「本来就红」，而是新口径的区分力。

### 2.2 T3-2

断言：`new_ok is False`（故意断言 delivered 样本会被拒）。

实际异常文本：

```text
AssertionError: RED: new T3-2 rejects delivered notifications (notifications=2 delivered=2 parent_delta=0 root_delta=0 calls=0)
```

判读：旧 artifact 实际是 `delivered=2/2`、`skipped=0`、`parent/root delta=0`、`parent_message_calls=0` ⇒ 新口径判绿；把「绿」断言成「红」必然失败。

### 2.3 T3-4（不回退）

断言：`new_ok is False`（故意断言 guard 归因会被拒）。

实际异常文本：

```text
AssertionError: RED: T3-4 rejects guard/failed/arbitrated + mismatch=false (record=['guard', 'failed', 'arbitrated'] mismatch=False)
```

判读：T3-4 真实 record 归因仍为 `guard/failed/arbitrated`、`mismatch=false`，**未回退**。

## 3. GREEN（正向断言，期望通过）

`green_check.py`（`GREEN_run.log`）：

| 项 | 期望 | 实测 |
|---|---|---|
| 旧 artifact T3-1 | 不成立（如实） | `evaluable=true` / `ok=false` / `layers=1` / `required=2` |
| 构造样本 T3-1（target depth2 + 后代一层终止 + 兄弟终止） | 成立 | `ok=true` / `layers=2` / `required=2` / `excluded=['ses_sibling']` |
| 旧 artifact T3-2 | 成立 | `delivered=2/2` / `skipped=0` / `delta=0/0` / `calls=0` |
| 旧 artifact T3-4 | 成立 | `guard/failed/arbitrated` / `mismatch=false` |

构造样本（`green_check.py`）：

```python
sessions = root → mid → target(depth2) → c1,c2 ; sibling 同为 mid 子
events   = c1 terminated, target terminated, sibling terminated
verdict  = layers {1: [c1], 0: [target]} = 2 >= target_depth 2  ⇒ ok
excluded = [sibling]（同层兄弟不参与）
```

## 4. 结论

- 新判据在旧 artifact 上**判不成立**（`AssertionError` 文本见 §2.1），旧判据在同一 artifact 上**判绿**——区分力成立。
- 构造样本满足新口径时**判绿**——判据不是恒假。
- T3-2 新口径在旧 artifact 上判绿，`skipped` 仅记录（`skipped_count=0` 不再阻断）。
- T3-4 维持 `guard/failed/arbitrated` + `mismatch=false`。

> 器械自检：见 `SELFCHECK.md`。artifact 未加载 / target 缺失 / 兄弟不同父 / 终止事件数 ≠2 时脚本以非零退出（`SELF-CHECK FAILED`），不产出红绿结论。
