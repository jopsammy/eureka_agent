# 红先证（两跑制）· f34 T3 严格口径

> 纪律：`AGENTS.md §4.13`「红先证全案强制」。每个新增/修改判据先跑 **RED**
> （故意断言反事实，**必须** `AssertionError`），再跑 **GREEN**（正向断言，**必须**通过）。
> 两跑同时成立 ⇒ 判据有区分力（非恒真、非恒假）。
> 执行：`python red_first_strict.py` → `red_first_strict.json`；拆分日志 `RED_run.log` / `GREEN_run.log`。

## 结果：8/8 两跑均成立

| # | 判据 | RED（反事实，期望 AssertionError） | GREEN（正向） |
|---|---|---|---|
| 1 | T3-1 strict / `fix_r3_live` | `ok=True` 反事实 ⇒ **raised** | `(False, [3,0], [1])` ⇒ **passed** |
| 2 | T3-1 strict / 构造样本（每层 ≥2 证据） | `ok=False` 反事实 ⇒ **raised** | `(True, [3,4])` ⇒ **passed** |
| 3 | T3-1 strict / **总数≥2 但 layer1=1** | `ok=True`（旧口径 legacy 也 true）反事实 ⇒ **raised** | `(False, [3,1], legacy=True)` ⇒ **passed**（证明不是总数凑绿） |
| 4 | T3-2 / `fix_r3_live` | `ok=False` 反事实 ⇒ **raised** | `(True, delivered=2, fallback=0, calls=0)` ⇒ **passed** |
| 5 | T3-2 / fallback 顶替 | `ok=True` 反事实 ⇒ **raised** | `(False, fallback_gate=False)` ⇒ **passed** |
| 6 | T3-2 / clean 对照（门不是恒真） | `ok=False` 反事实 ⇒ **raised** | `(True, gate=True)` ⇒ **passed** |
| 7 | T3-4 / `fix_r3_live`（不回退） | `ok=False` 反事实 ⇒ **raised** | `(True, guard/failed/arbitrated, mismatch=False)` ⇒ **passed** |
| 8 | T3-4 / `guard_map`（human record） | `ok=True` 反事实 ⇒ **raised** | `(False, human/cancelled/human_terminated, mismatch=True)` ⇒ **passed** |

## 判据定义（与实现逐字对应）

```text
T3-1 strict:
  层 = depth(session) - depth(target)
  required_layers = [0 .. target_depth-1]
  每层 evidence_total = Σ_face |{session ∈ layer : session ∈ face}| ,
      face ∈ {arbitration, kernel_terminal, projection}
  ok = evaluable ∧ required_layers ⊆ present_layers ∧ ∀layer∈required_layers:
           evidence_total(layer) >= 2
  兄弟/旁支终止 → excluded_terminated_session_ids（不计证据）

T3-2:
  ok = (≥1 parent_notification ∧ 全部 delivered=true)
       ∧ parent_delta == 0 ∧ root_delta == 0
       ∧ parent_message_calls == 0 ∧ fallback_count == 0
  skipped 仅记录

T3-4:
  ok = (actor,state,cause) == ("guard","failed","arbitrated") ∧ mismatch == false
```

## 关键反例（#3）说明

构造样本：target(depth2) + c1/c2（layer1）；证据面
`arbitration={target,c1}`、`kernel_terminal={target}`、`projection={target}`。

- 子树证据总数 = 3 + 1 = **4（≥2）**；
- 但 layer1 只有 1 条 ⇒ **严格口径判不成立**；
- 旧口径 `subtree_terminated_layers=2 ≥ depth2` ⇒ **判绿**。

⇒ 该反例正是「**不是总数 ≥2**」的判别点；#3 的 RED 断言 `ok=True` 必须失败，
GREEN 断言 `ok=False` 必须通过，两跑均成立。

## 单测内两跑（pytest）

`test_t3_1_per_layer_min_two_evidence` / `test_t3_2_fallback_bare_parent_message_rejected`
内部调用 `red_green()`，逐项写入 `test_reports/f34/f34e/main_action/red_green.jsonl`
（RED 反事实断言 → `AssertionError (expected)`；GREEN → passed）。

## 已有的历史断言（沿用）

`test_t3_1_target_subtree_layers_reach_target_depth`（旧口径层数）与
`test_t3_1_tree_wide_sibling_terminations_do_not_pass`（禁止兄弟凑数）继续保留，
共同构成「旧口径 → 新口径」的对照面。
