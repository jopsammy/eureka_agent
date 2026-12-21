# W1c · 核侧附件链路（DeepSeek 文件输入）— RESULT

- 支线：`search_capability/w1c`（叶：实现 + 自测）
- 日期：2026-11-29
- 写面：`session/http_api.py` / `session/execution.py` / `readmodel/projector.py` / 新建 `session/test_attachments.py`
- 冻结形状：`{file_id, filename, purpose, bytes, mime_type}`（purpose ∈ `text_recognition|rich_layout_recognition|user_data`）

## 1. 改动概览

| 文件 | 位置 | 改动 |
|---|---|---|
| `session/execution.py` | 174-230 | 新增 `_canonical_attachments()`（fail-loud 归一化 + 常量 `MAX_PROMPT_ATTACHMENTS=20` / `ATTACHMENT_FILE_ID_RE` / `ATTACHMENT_PURPOSES`） |
| `session/execution.py` | 378 | `MessageNode` 新增 `attachments: list[dict] = field(default_factory=list)`（**不进 `to_dict()`**） |
| `session/execution.py` | 480-492 | `_project_history_nodes`：`message.user` 的 `data.attachments` 回灌进节点（adopt/淘汰重建不丢附件） |
| `session/execution.py` | 1075-1132 | `prompt(..., *, attachments=None)`；实际附件 = 关键字参数优先，否则 `body["attachments"]`；指纹条件分支（见 §3） |
| `session/execution.py` | 1216-1254 | `_admit_locked(..., attachments=None)`：附件仅写 `message.user` 事件 `data`（有附件才加键），并写入内存节点 |
| `session/execution.py` | 1970-1985 | `_model_messages`：带附件 user 消息产多段 content（见 §2） |
| `session/http_api.py` | 24-88 | 新增 `_validate_attachments()` + `_attachment_error()`（OpenAI 风格 400：`details={type:"invalid_request_error", param, code:"invalid_attachments"}`） |
| `session/http_api.py` | 667-679 | `POST /session/:sid/prompt`：先校验，非法 400；合法则规范化后置回 `body["attachments"]` 再调 `service.prompt(sid, body)`（router/shard 逐字转发，两条入口语义一致） |
| `readmodel/projector.py` | 1261-1266 | `_conversation_message_summary`：user 且 `attachments` 非空才加 `attachments` 键（旧消息形状逐字不变） |

## 2. `_model_messages` 分支条件

```
user 节点 node.attachments 非空 → content = [{"type":"file","file_id":...} × N, {"type":"text","text":<文本>}]
否则                          → content = <文本字符串>（逐字旧行为）
```

- 多轮回放天然覆盖：附件存于 `MessageNode`，每一轮 `_model_messages` 重放历史时都保留 file 段。
- 附件**不进入** `part.*` 流式事件，只在 `message.user` 事件级 `data`。

## 3. 幂等指纹

- 无附件：调用与旧代码**完全一致** `payload_fingerprint(text|None, parts, delivery)`（哈希逐字不变）。
- 有附件：`payload_fingerprint(text|None, parts, delivery, [file_id...])`（按附件顺序），因此「同文本不同附件」不再被判为重复提交。

## 4. 测试

新增 `session/test_attachments.py`（13 例）：

- HTTP：合法 1 条落账可见；>20 / 坏 `file_id` / 未知 purpose / 负 bytes → 400 + `EUREKA_BAD_REQUEST` + `details.param`。
- `_model_messages`：有附件多段且顺序正确；无附件纯 str 且与文本逐字相等。
- 无附件请求体钉死：`message.user.data` 键序恰为 `message_id/role/text/parts/delivery`，指纹等于旧算法。
- 多轮回放：第二轮历史第一轮 user 仍带 file 段。
- 幂等：同 mid 同文本异附件 → 409 `EUREKA_PROMPT_CONFLICT`；同 mid 同附件 → 200 原响应；不同 mid 同文本异附件 → 均 202。
- 投影：有附件消息 `data.attachments` 出现；旧消息无该键且 `data == {"parts":null,"delivery":"steer"}`。
- `MessageNode` 默认 `attachments == []` 且 `to_dict()` 不含该键。

**计数**：新增 13 passed；回归 `test_execution.py` 20 / `test_a1_model.py` 41 / `test_f702_yellow_kernel_semantics.py` + `test_f702_rootfix_durable_read.py` 15 / `test_run_revival.py` 6 / `readmodel/test_readmodel.py` 21 / `test_compat_opencode.py` + `test_terminal_route.py` 27 —— 全绿。

## 5. 红先证

- 先写测试 → 临时回退三个文件的附件实现（原语义）→ 跑测试：`10 failed, 3 passed`（`RED.log`）；3 个通过者为「无附件逐字不变 / 同附件重放 / 异 mid 均可提交」的旧行为钉。
- 恢复实现（文件哈希与备份逐字一致）→ `13 passed`（`GREEN.log`）。
- 日志：`test_reports/search_capability/w1c/RED.log`、`GREEN.log`。

## 6. 残余风险 / 兼容性

1. **router 未改**：附件经 `body["attachments"]` 透传（router.py 不在本叶写面）。`ExecutionService.prompt` 同时支持关键字参数 `attachments=`，两条入口语义等价；若后续新增只接受 body 的代理层，需确保 body 透传。
2. **既有 GUI 历史 / SSE**：`message.user` 事件在有附件时才多一个键，旧会话事件与 SSE 帧形状不变；`MessageNode.to_dict()` 未加键，`/session/:id/message` 投影不变；附件只在 readmodel `rm_message.data.attachments` 可见（add-only）。
3. **prompt_async 未接附件**：opencode 兼容别名 `_opencode_prompt_payload` 仍只取 parts 文本；桥侧若走 `prompt_async` 需另行扩展（当前不在本叶范围）。
4. **校验双份**：http_api 与 execution 各有一份形状校验（前者 HTTP 契约，后者纵深防御），修改形状时两处需同步；建议后续抽公共模块（涉及跨文件写面，未在本叶展开）。
5. **附件不参与模型请求之外的处理**：工具循环 / system 装配 / 租约未触碰；`_canonical_attachments` 丢弃未知键，超集键不会透传 provider。
