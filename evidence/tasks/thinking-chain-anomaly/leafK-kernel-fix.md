# leafK · 核侧修复：思考链尾部乱序（同 step 内 reasoning 先于 text 收口）

- 日期：2026-12-04
- 角色：核侧修复叶（leaf）
- 变更文档：`.trae/documents/20261204_模块i_思考链尾部乱序修复.md`（已存在，未改）
- 范围：`modules/模块i_EurekaProkaryon/session/execution.py` + `modules/模块i_EurekaProkaryon/session/test_a1_model.py`

## 一、根因（承接，不重复调查）

`_model_chat` 内：
- `_feed` 在 `runner.chat` 执行期间逐片落账 `part.text.started/delta`；
- `_feed_reasoning` 在 `rstate["chunks"] >= cfg["max_delta_rows"]` 后停止流中 flush，剩余 reasoning 留在 `rstate["buf"]`；
- `_finalize_reasoning` 直到 `runner.chat` **返回之后**才执行。

⇒ 同一 step 内事件顺序退化为
`reasoning.delta(前段) → text.started/delta → reasoning.delta(尾部) → reasoning.ended`，
渲染层因此在正文后又长出思考块。

## 二、改动摘要

只改 `execution.py`，不改 env 默认值 / token 统计 / 终止逻辑 / part 字段形态。

1. 新增 `_flush_reasoning_before_text()`（`execution.py:2531`，定义在 `_finalize_reasoning` 之后、`chat_kwargs` 之前）：
   - `rstate["ended"] or rstate["aborted"]` → return；
   - `not rstate["started"]` 且 `buf_len == 0` → return；
   - `not rstate["started"]` 且 `buf_len > 0` → **强制** `_r_delta_start(...)`（不再等 start_chars/start_ms 阈值），失败则 `rstate["aborted"] = True; return`；
   - 调 `_finalize_reasoning(safe=True)`（flush 剩余 buf 为 `part.reasoning.delta` 并写 `part.reasoning.ended`）。
2. `_feed` 顶部（`if state["aborted"]: return` 之后、任何 text 落账之前）调用 `_flush_reasoning_before_text()`（`execution.py:2472`）。
3. `_feed_reasoning` 顶部守卫改为 `if rstate["ended"] or rstate["aborted"]: return`（`execution.py:2496`），防止 reasoning 已收口后再写 delta。
4. 多 step 合法顺序不变：每次 `runner.chat` 使用独立 `state`/`rstate`，本修复只保证「同一 step 内 reasoning 先于该 step 的 text」。

## 三、红先证（未改 execution.py 时）→ 绿（改后）

命令：
```
python -m pytest "modules/模块i_EurekaProkaryon/session/test_a1_model.py" -k "reasoning_before_text or short_reasoning" -q
```

### 红（修复前）
```
FF                                                                       [100%]
...
E       AssertionError: reasoning.ended 必须在 text.started 之前：['session.created', 'message.user', 'session.status', 'part.reasoning.started', 'part.reasoning.delta', 'part.reasoning.delta', 'part.text.started', 'part.text.delta', 'part.text.delta', 'part.reasoning.delta', 'part.reasoning.ended', 'part.text.delta', 'part.text.ended', 'message.assistant', 'session.terminal']
E       assert 10 < 6
...
E       AssertionError: reasoning.ended 必须在 text.started 之前：['session.created', 'message.user', 'session.status', 'part.reasoning.started', 'part.reasoning.delta', 'part.text.started', 'part.text.delta', 'part.reasoning.delta', 'part.reasoning.ended', 'part.text.ended', 'message.assistant', 'session.terminal']
E       assert 8 < 5
=========================== short test summary info ===========================
FAILED ...::test_reasoning_before_text_tail_full_budget
FAILED ...::test_reasoning_before_text_short_reasoning
2 failed, 43 deselected in 4.55s
```

### 绿（修复后）
```
..                                                                       [100%]
2 passed, 43 deselected in 0.65s
```

## 四、测试用例

- `_DualDeltaStubRunner`（`test_a1_model.py:~1062`）：`stream=True`；`chat(..., on_delta=None, on_reasoning=None)` 显式带 `on_reasoning` 形参（`_runner_accepts_on_reasoning` 按签名探测）；先逐片 reasoning、再逐片 text，返回 `ModelResponse`。
- `test_reasoning_before_text_tail_full_budget`：reasoning `["R"]*20` / text `["T"]*5`，`delta_cfg={"start_ms":0,"start_chars":1,"flush_ms":0,"flush_chars":1,"max_delta_rows":2}`；断言 `reasoning.ended` 索引 < `text.started` 索引，且 `ended.data.text == "R"*20`。
- `test_reasoning_before_text_short_reasoning`：reasoning `["R"]*20`（<默认 start_chars=48）/ text `["T"*60]`，默认阈值；断言同样顺序 + `ended.data.text == "R"*20`。

## 五、回归

```
python -m pytest "modules/模块i_EurekaProkaryon/session/test_a1_model.py" -q
45 passed in 5.98s
```

全部 45 项通过，无本改动引入的失败。

## 六、残差与风险

- 极端交错防护：若 provider 在同一 step 内「text 之后又补发 reasoning」，`_feed_reasoning` 的新守卫会丢弃该迟到 reasoning（已 ended）。这是为「不写入已 ended part」的预期取舍；正常 provider 按 reasoning→text 顺序发送，不受影响。
- 未改任何 env 默认值 / token 统计 / 终止逻辑 / part 字段形态；`stream_state["reasoning_started"]` 语义不变（reasoning 首片即 start，与修复前一致）。
- 仅核侧落账顺序修复；渲染层「正文后思考块」现象是否完全消失仍待 leafB/整体活测对账（本叶不越级宣称全局闭合）。
