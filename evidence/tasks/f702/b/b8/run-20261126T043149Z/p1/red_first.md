# B8 / G19 · 红先证（两跑 · V5=A 默认给工具）

> run = `20261126T043149Z`。判据 owner ≠ 实现者 → **待独立复核**。
> 断言：**同一支 b8_probe.py**、同一 fake runner（`tools=None` ⇒ 无工具可调 ⇒ 纯文本停）；
> 先在**改前代码**（硬门 `tools = TOOL_SPECS if has_tool_intent(...) else None`）跑 RED，
> 再在**改后代码**（`tools = TOOL_SPECS if should_provide_tools(user_text) else None`）跑 GREEN。
> 全部经 `test_reports/_harness/test_entry_adapter.py`（唯一入口）。

## RED（改前代码，adapter 证据 = `p1/red_v2/`）

| 用例 | adapter 状态 | 关键度量 | 证据 |
|---|---|---|---|
| m1_red（5 步工具任务） | **FAIL**（rc=1，`nonzero_exit`） | `step5_completion=0/5`，`tools_none_count=6`（单轮 1 + 5 提示各 1），`tool_call=0` | `p1/red_v2/m1_red/m1_step5.json` |
| m2_red（需工具但词表未命中） | **FAIL**（rc=1） | `wordlist_miss=true`，`tools_visible=false`，`tool_call=0`，`tools_none_calls=1` | `p1/red_v2/m2_red/m2_wordlist_miss.json` |

- RED 形态：词表未命中 ⇒ `tools=None` ⇒ 真实 provider 无工具可调 ⇒ 5 步工具任务 **0/5**；
  这正是 V5=A 要消除的「硬门代价」。
- **非恒真**：判据能红（改前 FAIL），改后转绿（见 GREEN）。

## GREEN（改后代码，adapter 证据 = `p3/green/`）

| 用例 | adapter 状态 | 关键度量 |
|---|---|---|
| m1_green（5 步工具任务） | **PASS** | `step5_completion=5/5`，`tools_none_count=0`（单轮 5 轮 + 5 提示各 1 步） |
| m2_green（词表未命中） | **PASS** | `wordlist_miss=true`，`tools_visible=true`，`tool_call=1`，`tool_result_ok=1`，`tools_none=0` |
| m3_legacy | **PASS** | miss→`tools_none_calls=1`/`tool_call=0`（旧门逐字）；hit→`tools_present_calls=2`/`tool_call=1` |
| m4_observable | **PASS** | `tool_intent` 字段在；miss=None→False（工具仍给）；hit=None→True |

## 复算命令（节选）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script <run>/b8_probe.py --script-arg m1_step5 --case-id m1_red `
  --script <run>/b8_probe.py --script-arg m2_wordlist_miss --case-id m2_red `
  --evidence-dir <run>/p1/red_v2 --case-timeout-s 60 --whole-timeout-s 120
# 改后再跑（evidence-dir <run>/p3/green；m1_green/m2_green/m3_legacy/m4_observable）
```
