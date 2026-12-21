# W2-A · 桥 durable 工具事件 → `session.next.tool.*` 帧（叶交付）

> 任务：修复「GUI 实时看不到任何工具调用」——桥只映射 durable 文本，从不产
> `session.next.tool.{called,success,failed}`。
> 角色：叶（实现 + 自测）。写面：`u0_http_bridge.py` / `u0_kernel_adapter.py` /
> `test_search_tool_frames.py` / 本目录。

## 一、接入点（file:line）

| 项 | 位置 |
|---|---|
| 常量 `_DURABLE_TOOL_EVENT_TYPES` / `_MAPPED_TOOL_FRAME_TYPES` | `u0_http_bridge.py:3129`、`:3130-3136` |
| 新增类 `_DurableToolMapper` | `u0_http_bridge.py:3139-3250`（`_CoalescingWriter` 前） |
| per-stream 实例化 | `u0_http_bridge.py:8867`（紧随 `text_mapper`） |
| 流循环接线（消费即不透传） | `u0_http_bridge.py:9002-9013`（`if _bp3_forward:` 内） |
| 历史投影 `arguments → state.input` 辅助 | `u0_kernel_adapter.py:2009` `_tool_arguments_to_input` |
| 历史投影工具分支补丁 | `u0_kernel_adapter.py:2109-2123`（`_normalize_prokaryon_message`） |

接线语义（不改文本路径）：
```python
_tool_frames = tool_mapper.map(event)
if not _tool_frames:
    _enqueue(event)          # 非工具事件：既有原样透传（零改动）
for _text_frame in text_mapper.map(event):
    _enqueue(_text_frame)    # 文本帧序不变
for _tool_frame in _tool_frames:
    _enqueue(_tool_frame)    # 被消费事件不再原样透传（不双帧）
```

## 二、映射表

| 输入 durable | 条件 | 输出帧 | data |
|---|---|---|---|
| `tool.call` | 同 (session, callID) 首次 | `session.next.tool.called` | `callID/tool/input(dict)/messageID/partID` |
| `tool.result` | `ok is True`（或缺省且无 error_code） | `session.next.tool.success` | `callID/tool/result/messageID/partID`（`error_code=None` 不出现） |
| `tool.result` | `ok is False` 或（无 bool ok 且 error_code 非空） | `session.next.tool.failed` | `callID/tool/error/result/messageID/partID` |
| `session.next.tool.*` | 已映射 | 原样返回 `[event]` | 不重映射、不双发 |
| 其他 | — | `[]` | 调用方照常透传 |

- `arguments`（JSON 字符串）→ `json.loads`；失败 → `{"raw": <原文>}`（不吞）。
- 幂等：同 callID 重复 `tool.call` / 重复终帧各只发一次（有界 `max_calls=4096`）。
- `result`：`content` 为 dict/str 原样放入；缺失 → `{}`。

## 三、测试

新增 `test_search_tool_frames.py`（14 tests，unittest + pytest 可跑）：
1. `tool.call` → called 帧字段完整（input 为 dict）；
2. 非法 JSON → `input={"raw": ...}`；
3. `ok=true` → success 携 result；`ok=false` → failed 且 error 非空；
4. 重放同 callID → called/终帧各一次（单测 + 真实 `_stream_events` 集成两层）；
5. 已映射 `session.next.tool.called` → 原样返回（不双发）；
6. 历史投影：带 `arguments`（JSON 串）的 tool part → `state.input` dict；无 result → 合成 `completed`；
7. 集成：`_stream_events` 中原始 `tool.call`/`tool.result` 不再透传（无双帧）；
8. 文本帧不变：durable `part.text` 仍产 started/delta/ended。

**红先证**：实现前 `python -m pytest ... -q` = **12 failed / 2 passed**
（2 passed = 文本路径不变量），证据：本目录 `RED_pytest.txt`。
实现后 = **14 passed**，证据：`GREEN_pytest.txt`。红先证成立。

回归（全绿）：
- 指定三项：`test_f37_w1_d2_prokaryon_tool.py` + `test_u0_bridge_b5g20_text_delivery.py` +
  `test_f702_yellow_bridge_semantics.py` = **36 passed**。
- 历史投影精确形状 `test_u0_kernel_backend_r13_5.py` = **22 passed**。
- `_stream_events` 相邻面：`test_u0_timing.py` + `test_f37_bridge_liveness.py` = **60 passed**。
- `test_u0_bridge_sse_pool.py` + `test_u0_http_bridge.py` +
  `test_u0_bridge_queue_profile_backpressure.py` = **104 passed / 2 failed（与本改动无关，见 §五）**。

## 四、文本路径零改动

- `text_mapper` 调用序列与帧产出不变（`test_text_frames_unchanged` 绿 +
  `test_u0_bridge_b5g20_text_delivery.py` 全绿）。
- 工具映射器对非 `tool.call|tool.result` 返回 `[]`，分支回落到原 `_enqueue(event)`。

## 五、残余风险 / 未闭合

1. **未做运行时活测（MDLT）**：本叶仅代码级（通道 A）验证；真实桥/核端到端与 Cherry
   渲染需另行活测（超出本叶写面与装置窗口）。
2. **历史投影 dict 型 `arguments` 不注入 `state.input`**：生产 readmodel 直存事件
   `arguments`（JSON 字符串），故仅处理 str；保持 `test_u0_kernel_backend_r13_5.py:552`
   的 `state` 精确等值契约（该文件不在本叶写面）。若未来核改为直存 dict，需同步放开。
3. **无 result 的 tool_call 历史项现合成 `status=completed`**（按任务「历史里出现即
   视为已完成」口径）；如核会保留中断中的 tool_call，需确认语义是否应为 `pending`。
4. **两项既有失败（非本改动引入）**：`test_u0_http_bridge.py:946` 与
   `test_u0_bridge_sse_pool.py:519` 的宿主 `_Handler`/`_HeartbeatHost` 缺 `server`
   属性，在 `u0_http_bridge.py:8859`（本任务未触碰的既有 `getattr(self.server,
   "_metrics", None)`）抛 AttributeError 致流早退；本叶 `_FakeHandler` 显式设
   `server=None`，故不受影响。建议归属方另立修复。
5. 去重状态随连接有界（4096 callID / 连接）；跨连接重放由核侧 seq 幂等/历史投影兜底。
