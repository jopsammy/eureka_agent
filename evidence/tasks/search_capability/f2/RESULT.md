# F2 叶交付：V1 复核 B3 / B6 修复 + 回归

- 角色：叶（修缺陷 + 回归）；写面仅 `u0_http_bridge.py`(B3 区段)、`u0_kernel_adapter.py`(B6 + 历史补参区段)、`test_search_tool_frames.py`、本文件。
- 依据：`test_reports/search_capability/v1/REVIEW.md` §3-B3 / §3-B6、§5 清单第 5/6 项。
- 时间：2026-11-29。

## 1. 修复内容

### B3（`u0_http_bridge.py` `_DurableToolMapper.map`，改前 ~:3225，改后 ~:3222-3230）

- 改前：`if ok is False or (not isinstance(ok, bool) and error_code):` → `ok` 缺失 / `ok=None` / `ok="true"` 全部落 success。
- 改后：`if ok is not True:` → 仅 `ok is True` 才 success；否则 failed。
  - `error` 取值顺序：`error_code` → `content.detail`/`content.error`（沿用 `_error_detail`）→ `"tool_result_not_ok"`（替换原 `"tool_error"` 兜底）。
  - `ok=True` 且带 `error_code`：仍 success 并透传 `error_code`（不变）。

### B6（`u0_kernel_adapter.py:_tool_arguments_to_input`，~:2009；注入点 ~:2109-2126）

- `_tool_arguments_to_input`：`str` 解析不变；**新增** `dict` 原样返回、`list` → `{"raw": [...]}`；`None`/标量仍返回 `None`（不注入）。
- 注入点新增一条 r13_5 兼容护栏：**`arguments` 为 dict 且存在 `tool_result` 合并时，不注入 `state.input`**。
  - 原因（契约冲突，按委派契约第 3 条「优先保持该测试不变」）：`test_u0_kernel_backend_r13_5.py:552` 断言含 result 的 tool part `state == {"status":"completed","output":"out"}`，其 fixture `:530` 的 `arguments` 恒为 **dict**。无条件注入会使该冻结形状变为 `{...,"input":{...}}` → 破红线。
  - 效果：reviewer 的 B6 复现用例（dict args、**无 result**）现在正确产出 `state.input`；含 result 的 dict-args part 维持 r13_5 精确形状（该缺陷在 result 分支仍保留，见 §4 残余风险）。

## 2. 红先证

改前逻辑快照复算（`C:\Users\jopsa\AppData\Local\Temp\opencode\f2_red_proof.py`，透传改前源码判定片段）：

```
B3 ok-missing -> success (期望 failed)
B3 ok=None    -> success (期望 failed)
B3 ok='true'  -> success (期望 failed)
B6 dict args  -> None    (期望 {'cmd':'ls'})
B6 list args  -> None    (期望 {'raw':['a']})
```

⇒ 新增用例在改前实现下为红（仓库无 git 快照，故以逻辑快照复算代替 stash 级红跑；判定片段逐字透传改前源码）。

## 3. 测试

新增 7 例（`test_search_tool_frames.py`）：`test_missing_ok_is_failed` / `test_ok_none_is_failed` / `test_ok_string_true_is_failed` / `test_missing_ok_error_order` / `test_dict_arguments_into_state_input` / `test_list_arguments_wrapped_as_raw` / `test_dict_arguments_with_result_keeps_r13_5_shape`。

| 命令 | 结果 |
|---|---|
| `pytest test_search_tool_frames.py -q` | **21 passed**（原 14 + 新 7） |
| `pytest test_search_tool_frames + test_f37_w1_d2_prokaryon_tool + test_u0_bridge_b5g20_text_delivery + test_bridge_files -q` | **72 passed**（= 21 + 51） |
| `pytest test_u0_kernel_backend_r13_5 + test_bridge_files + test_u0_bridge_b5g20 + test_f37_w1_d2_prokaryon_tool -q` | **51 passed**（r13_5 单独 22 passed） |

> 复核口径：五件套 = 72 passed；去帧测试的四件套 = 51 passed；r13_5 已含于 51 内且原样全绿。

**r13_5 是否受影响：否（原样 22 passed）。** 为防将来回归，已在本文件内新增 `test_dict_arguments_with_result_keeps_r13_5_shape` 显式钉住该形状。

## 4. 残余风险 / 未闭合项

1. **B6 半修**：含 `tool_result` 合并的 **dict** 形态 `arguments` 仍不进 `state.input`（为保 r13_5 冻结形状）。生产 readmodel 的 `arguments` 为 JSON 字符串（`execution.py:2100`），该分支不受影响；若后续确认可修改 r13_5 形状契约（s0601 / 人类裁决），删除 §1-B6 的 dict+result 护栏即可全修。
2. `error` 兜底由 `"tool_error"` 变 `"tool_result_not_ok"`：若 GUI/聚合器对旧字面量做字符串匹配需知悉（当前无此类消费方，未发现断言）。
3. B3 改动仅收紧判定，不改变 `ok=true` 正常路径与双帧/幂等语义；未发现既有测试依赖 `ok` 缺失 → success。
