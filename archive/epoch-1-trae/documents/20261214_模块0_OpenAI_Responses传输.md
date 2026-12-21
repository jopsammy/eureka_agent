---
timestamp: "2026-12-14 16:20:00"
issue_id: "模块0-20261214-02"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/prokaryonProviderContract.ts"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/provider_runner_pool.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/model_runner.py"
affected_modules: ["模块0", "模块i_EurekaProkaryon"]
---

# eureka 内核补齐 OpenAI Responses 传输（gpt-6.3-astra 工具不可用修复）

## 第一章：问题分析

### 问题现象

启用内置 `OpenAI` provider（type=`openai-response`）并在 eureka agent 会话选择 `gpt-6.3-astra` 后，消息发出约 1.7s 即失败，UI 表现为长时间无响应。真相库终态：`cause=model_http_400`、`http_status=400`。

### 根因

OpenAI 对该模型在 `/v1/chat/completions` 下明确拒绝 function tools：

> Function tools with reasoning_effort are not supported for gpt-6.3-astra in /v1/chat/completions. To use function tools, use /v1/responses or set reasoning_effort to 'none'.

实测：
- `gpt-5.4` / `gpt-5.5`：tools + 不传 reasoning_effort → 200（chat completions 可用）；
- `gpt-6.3-astra`：tools 在 chat completions 下无论如何都 400；`reasoning_effort: none` 也不支持（仅 low/medium/high/xhigh）；
- `gpt-6.3-astra` 在 `/v1/responses` + tools + `reasoning: {effort: medium}` → 200，文本/函数调用事件均正常。

Prokaryon `ModelRunner` 目前只有 chat-completions 传输，故内置 OpenAI provider 在 eureka 中不可用。

### 影响面

内置 `openai-response` provider 的 eureka 模型选择可用但调用必然 400；`openai`（chat completions 类型）provider 的 gpt-5.x 在去掉 reasoning_effort 后可用。

## 第二章：修复方案

### 方案描述

1. Cherry provider 契约同步：`openai-response` 类型条目写 `api: "responses"`，其它写 `api: "chat"`（add-only）。
2. Prokaryon `provider_runner_pool`：解析契约 `api` 字段（`chat` / `responses`，缺省 `chat`），传给 `ModelRunner`。
3. `ModelRunner`：
   - 增加 `api` 参数与 `/responses` 端点；
   - `responses` 模式下构造 Responses 请求体（messages → input/instructions、tools 扁平化、reasoning.effort 映射）；
   - 复用现有 SSE 读线程 / 取消 / TTFT / 流间隔墙，将 Responses 事件翻译为 chat-completions 等价 chunk 后交给现有聚合逻辑（文本 / reasoning / function_call 参数 / usage）。
   - 非流式调用强制走流式通道（内部流式、对外仍返回单条 `ModelResponse`）。

### 替代方案

- 本地 127.0.0.1 翻译代理：内核零改动，但增加进程/生命周期与故障面，否决。
- 限制 eureka 只显示 chat-completions 可用模型：无法使用 gpt-6.3-astra，属降级，否决。
- 改用 `cf.xinx.best` 代理：用户已有可用路径，但不解决内置 OpenAI provider。

### 风险评估

- 仅 `api: responses` 的 provider 走新分支，chat 路径逐字不变。
- 契约新增字段为 add-only；旧内核忽略未知字段。
- 回退：删除 `api` 字段 / 改回 `chat` 即恢复原行为。

## 第三章：实现步骤

- [x] `prokaryonProviderContract.ts`：`ProkaryonProviderEntry` 增加 `api`，按 provider.type 写入。
- [x] `provider_runner_pool.py`：`_ProviderSpec.api`、契约解析、`ModelRunner(api=...)`。
- [x] `model_runner.py`：`api` 参数、端点、Responses 请求构造与事件翻译。
- [x] 单测：契约 api 字段解析 / Responses 事件翻译纯函数（不触网）。

## 第四章：预期效果

### 验证方式

- 单测：`provider_runner_pool` 的 `api` 解析与 `model_runner` 事件翻译；
- 真实 provider：eureka 会话选 `openai:gpt-6.3-astra` 发消息，终态 `run_completed`，assistant `http_status=200`。
- 回滚：`api` 缺省 `chat`。

### 实现结果

- Python 单测：`test_model_responses_transport.py` **6 passed**；相关回归
  `test_model_stream_tool_calls.py` + `test_provider_runner_pool.py` + `test_provider_contract.py`
  **56 passed**。
- TS 单测：`prokaryonProviderContract.test.ts` + `.reasoning.test.ts` **47 passed**（含新增
  `openai-response → api: responses` / `openai → api: chat` 断言）。
- 真实 Responses 调用（新 `ModelRunner(api="responses")`，真实 OpenAI key）：
  - 工具调用：HTTP 200，`tool_calls=[{name:"bash", arguments:"{\"command\":\"echo hi\"}"}]`，
    usage 正常；`chunks=7`；
  - 纯文本：HTTP 200，`text="Hi!"`，`on_delta` 收到 `["Hi", "!"]`。
- 待：重启 dev 栈后，由 app 的 `syncKernelProvider` 把 `openai` 契约写成 `api:"responses"`，
  再走一次 eureka 会话端到端确认。

### 追加：`response.failed` 诊断信息落账（2026-12-14 19:xx）

- 端到端重启后已确认 openai 契约 `base_url=https://api.openai.com/v1`、`api_key_env=EUREKA_PKEY_OPENAI`、`api=responses`；
  自定义 provider 为独立 UUID 条目 `base_url=https://cf.xinx.best/v1`，二者未混用。
- 会话 `ses_r3r6r5j5i5alayllsqmtxact` 已有多次 OpenAI 200 成功调用（含 216,905 prompt tokens 的
  Responses 调用）；最新一次在工具参数错误后出现 `model_provider_error`（HTTP 200 = 流已建立后
  收到 `response.failed` 事件），不是端点错连。
- 已在 `response.failed` / `response.incomplete` 分支把 provider 错误 message 写入
  `ModelCallError.error_details`，后续终态可读到具体原因（供判断 context_length / 安全策略等）。
