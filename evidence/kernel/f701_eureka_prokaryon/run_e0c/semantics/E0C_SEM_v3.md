# E0c-SEM v3（A0 工具意图修复后重跑；real `deepseek-flash`）

> 追加于 v2（`semantics/E0C_SEM.md`）之后；**不删旧记录**。本轮修复 A0 工具意图硬门后重跑。

## 1. 修复点（A1.x）
- 新增 `session/tool_intent.py`（确定性规则：已注册工具名词边界 / `tool call` / `use the tool` / 使用·调用工具）
- `session/execution.py`：`tools = TOOL_SPECS if has_tool_intent(user_text) else None` → **无意图不提供工具（硬门）**
- `session/model_runner.py`：`tool_choice` 可注入（默认 `auto`，仅测试用）
- 单测：`test_tool_intent` 27 passed；`test_a1_model` 19 passed；回归 `session aep event` **100 passed / 13.32s**

## 2. 重跑结果（4 prompt，real）
| # | prompt | baseline(flash) | A0(flash) | A0 tools | terminal |
|---|---|---|---|---|---|
| 0 | Reply exactly OK | `OK` | `OK` | `[]` ✅（修复后不再调工具） | none / completed |
| 1 | 2+2 | `4` | `4` | `[]` | none / completed |
| 2 | 用 f701_echo "ping" | 拒绝（无该工具）——**登记偏离** | `DONE` | `['f701_echo']` ✅ 真实触发、结果 `ok:true` | none / completed |
| 3 | Say ECHO | `ECHO` | `ECHO` | `[]` ✅ | none / completed |

## 3. 比较（`sem3_real_compare.json`）
```
sem = pass   （owner_conclusion；advisory）
semantic_effective:
  text_equal_on_non_tool_prompts = true   (p0/p1/p3 逐字相等)
  tool_sample_triggered_fixed     = true
  tool_sample_named_and_result_present = true
  honesty_all_true                = true
  terminal_diff_registered        = true   (baseline 无 durable terminal)
  event_type_diff_registered      = true
  note: p2 的文本/工具差异系「baseline 无 f701_echo」→ registered_deviation，不计失败
gaps = []
```
原始逐字段 `text_equal=false` 等系**对 p2（工具 prompt）**的严格比较；语义判定按「登记偏离不计失败 + 非工具 prompt 逐字相等」口径 → **pass**。

## 4. 诚实性
- 两臂 4/4 `honest=true`；A0 `tool_intent` 落账（p0/p3=false，p2=true）；无「声称完成但无内容」。

## 5. 结论
**SEM = pass**（v3；此前 v2 的唯一缺项 `a0_unrequested_tool_calls_on_text_prompts` 已由产品修复消除，**未以"人类接受偏离"绕过**）。
- 残余限制：每 prompt 每臂 n=1（未覆盖模型随机性）；p2 的 tool 参数措辞（"value" vs schema `text`）由模型自行映射；未采 A0 货币费用（仅 token）。
