---
timestamp: "2026-12-11 12:00:00"
issue_id: "模块i-20261211-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/model_runner.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/event/store.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/contracts/provider_contract.json"
  - "d:/eureka_agent/public/schema/terminal/terminal_event.schema.json"
  - "d:/eureka_agent/宣传模块/adapters/mmx_core.py"
affected_modules: ["模块i"]
---

# provider 错误码语义与核韧性覆盖调研（wave-8b 攻坚叶）

> 性质：**只调研 + 只读审计**。本档不修改任何产品代码 / schema，仅登记"外部 provider 不稳定场景 × 我方覆盖"对照与缺口评估。
> 强制召回：本节点已显式召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）与 `popper-sword-coding`（证据归因意识）。

## 第一章 问题分析

### 1.1 目标

回答一个问题：**当 DeepSeek / MiniMax 这类 provider 进入不稳定状态时，Eureka Prokaryon 核的模型调用层是否已经"基本覆盖"这些失败语义——即要么有界自愈、要么显式失败关闭并给出可行动的错误码，而不是静默悬挂 / 静默假成功。**

### 1.2 范围

- 外部（A）：DeepSeek 与 MiniMax 官方错误码 / 异常语义（2026 现行文档）。
- 内部（B）：`modules/模块i_EurekaProkaryon/session/model_runner.py`、`execution.py` 的可重试闭集与终态映射、`event/store.py` 与 `public/schema/terminal/*` 的终态 error_code 契约。
- 不覆盖：cherry 渲染层的 UI 文案、provider 侧计费、媒体生成异步任务的完整生命周期（后者在 `宣传模块/adapters`，仅作旁证）。

### 1.3 方法

- A 段：官方文档抓取（webfetch）+ 检索，记录链接与抓取日期（2026-12-11）。文档未写者标"未在官方文档找到"，不臆造。
- B 段：逐行读码，给出 `file:line` 证据；以 popper-sword 的"证据先行、不采信自我声明"纪律核对"是否真的解析/是否真的重试"。

## 第二章 审计结论摘要（先给答案）

**总体判断：部分覆盖。** 传输层 / 超时 / 断流 / 网关 5xx 的韧性较好；但 **provider 业务层错误（尤其 MiniMax 的 HTTP 200 + `base_resp` 嵌体错误、内容审核 `finish_reason=content_filter` / 敏感标记）存在"未识别 → 误判为坏响应或被静默当成成功"的缺口**，属于 fail-open / 假闭合类风险。

## 第三章 外部 provider 错误语义（A）

### 3.1 DeepSeek 官方错误码（api-docs.deepseek.com，抓取 2026-12-11）

| HTTP | 官方语义 | 是否建议重试 |
|---|---|---|
| 400 | Invalid Format（请求体格式错） | 否 |
| 401 | Authentication Fails（API key 错） | 否 |
| 402 | Insufficient Balance（余额不足） | 否（除非账户状态改变） |
| 408 | Request Timeout（上传/OCR/ASR 太慢） | 是（网络） |
| 413 | Request Too Large（上传文件过大） | 否 |
| 422 | Invalid Parameters（参数非法） | 否 |
| 429 | Rate Limit Reached（并发/QPS 超限） | 是（有界退避） |
| 500 | Server Error | 是（短暂等待后重试） |
| 503 | Server Overloaded | 是 |
| 504 | Gateway Timeout（OCR/文档上传超时） | 是 |

补充事实（DeepSeek Rate Limit 文档，同源）：
- 并发超限返回 HTTP 429；`deepseek-flash` 账号级并发上限 2500、`deepseek-v4-pro` 500。
- **Keep-alive**：流式请求在排队阶段会持续发 SSE 注释 `: keep-alive`；非流式回空行。**若 10 分钟内未开始推理，服务端会关闭连接**。
- 流式正常终止符为 `data: [DONE]`；`finish_reason` 取值包含 `stop` / `length` / `content_filter` / `tool_calls`，亦见 `insufficient_system_resource`（推理资源不足被中断）/ `aborted`（生成被中断）。
- 社区实测（非官方）：DeepSeek Anthropic 兼容端点存在 ~600s 服务端流上限，HTTP 200 下直接断流（无客户端修复手段）。标注为"非官方实证"。

### 3.2 MiniMax 官方错误码（platform.minimax.io/docs/api-reference/errorcode，抓取 2026-12-11）

`base_resp.status_code` 业务码（与 HTTP 状态**相互独立**，可出现在 HTTP 200 响应体里）：

| status_code | 语义 | 建议处置 |
|---|---|---|
| 1000 | unknown error | 稍后重试 |
| 1001 | request timeout | 稍后重试 |
| 1002 | rate limit | 稍后重试（退避） |
| 1004 | not authorized / token mismatch | 检查 API key |
| 1008 | insufficient balance | 充值 |
| 1024 | internal error | 稍后重试 |
| 1026 | input content flagged as sensitive | 改输入 |
| 1027 | output content flagged as sensitive | 改输入 |
| 1033 | system error / mysql failed | 稍后重试 |
| 1039 | token limit | 调整 max_tokens |
| 1041 / 1042 / 1045 / 2045 / 2056 / 2062 / 2064 / 2066 等 | 连接/频率/负载/超时等 | 视语义 |
| 2013 | invalid parameters | 改参数 |
| 2049 | invalid API Key | 检查 key |
| 2053 | insufficient credit | 充值/升级 |

**关键形态（官方 OpenAI 兼容端点 `/v1/chat/completions`，抓取 2026-12-11）**：
- 该端点响应体**同时包含** `choices`、`input_sensitive`、`output_sensitive`（含 `*_type`）与 `base_resp`。
- 正常示例 `base_resp.status_code = 0`；**HTTP 200 但 `base_resp.status_code != 0` 即业务错误**。
- `input_sensitive` / `output_sensitive` 为 `true` 表示命中了敏感词检测；官方注明"严重违规时接口返回内容违规错误信息，回复内容为空"。
- `finish_reason` 枚举：`stop` / `length` / `content_filter` / `tool_calls`。
- 官方未在该端点文档中明确"业务错误时 HTTP 是否一定为 200"；腾讯云厂商文档（第三方）明确"平台/厂商业务错误可能 HTTP 仍为 2xx，错误藏在 `base_resp`"。因此保守按"嵌体错误可能存在"处理。

### 3.3 我方 provider 契约（内部事实，用于判定外部语义是否真的会打到本路径）

`modules/模块i_EurekaProkaryon/contracts/provider_contract.json`：
- `deepseek.base_url = https://api.deepseek.com/v1` → 我方按 OpenAI 兼容 `POST {base}/chat/completions`。
- `minimax.base_url = https://api.minimaxi.com/v1`、`58506e84-... .base_url = https://api.minimax.cn/v1` → 我方实际打到 **MiniMax 的 OpenAI 兼容端点 `/v1/chat/completions`**，而该端点响应体**确实带 `base_resp` 与敏感标记**。

> 结论：MiniMax 的"HTTP 200 + `base_resp` 嵌体错误"**不是理论场景，而是我方当前 provider 契约会命中的真实响应形态**。

## 第四章 我方覆盖审计（B，只读）

### 4.1 我方发射的模型错误码

`modules/模块i_EurekaProkaryon/session/model_runner.py`：

| 位置 | 触发 | 产出的 code / 行为 |
|---|---|---|
| `model_runner.py:786`（`_chat_plain`） | `urllib HTTPError` | `model_http_<int(code)>` + `http_status` |
| `model_runner.py:793` | socket timeout | `model_timeout` |
| `model_runner.py:805/812` | `URLError` / I/O | `model_network_error` |
| `model_runner.py:824/827/831` | 非 JSON / 非 object / 缺 `choices[0]` | `model_bad_response` |
| `model_runner.py:1036`（`_chat_stream`） | `HTTPError` | `model_http_<code>` |
| `model_runner.py:1043` | socket timeout | `model_timeout` |
| `model_runner.py:1051-1052` | `URLError` | timeout→`model_timeout`，否则 `model_network_error` |
| `model_runner.py:1059` | 流连接中断（OSError/ValueError/HTTPException） | `model_stream_interrupted` |
| `model_runner.py:1072` | 未收到 `[DONE]` 即 EOF | `model_stream_incomplete` |
| `model_runner.py:179/188`（`_StreamWatch`） | TTFT 超 `ttft_timeout_s` / 距上一个 delta 超 `stream_idle_timeout_s` | `model_first_byte_timeout` / `model_stream_stalled` |

默认墙：`DEFAULT_TTFT_TIMEOUT_S=30.0`、`DEFAULT_STREAM_IDLE_TIMEOUT_S=120.0`、非流 `DEFAULT_TIMEOUT_S=60.0`、流 socket 超时 `DEFAULT_STREAM_SOCKET_TIMEOUT_S=300.0`（`model_runner.py:47-56`）。

### 4.2 可重试闭集与重试门

`execution.py:377-390` `MODEL_RETRYABLE_CODES`：
```
model_timeout, model_first_byte_timeout, model_stream_stalled,
model_network_error, model_stream_interrupted, model_stream_incomplete,
model_http_502, model_http_503, model_http_504, model_http_529
```
重试门 `execution.py:4260`：`emitted（已输出）/ code 不在闭集 / 达最大次数` → 直接抛；否则退避重试。默认 `DEFAULT_MODEL_RETRY_ATTEMPTS=3`（最多 2 次重试）、退避 `(300,1000)ms`、预算默认关闭（`execution.py:365-374`）。

**注意**：`model_http_500` 被显式排除（`execution.py:387-388` 注释：500 语义含非瞬态应用错误，怕放大）。`429` **不在闭集**。

### 4.3 终态 error_code 契约

- 终态 schema：`public/schema/terminal/terminal_event.schema.json:91` → `error_code.pattern = "^(TX_[A-Z_]+|model_[a-z0-9_]+)$"`（1.1.0，2026-12-10）。即 `model_*` 是合法终态命名空间，**不是**只允许 `TX_*`。
- `event/store.py:84` 同源正则 `TERMINAL_ERROR_CODE_RE`；`_assert_terminal_error_code_contract` 强制 `failed ⇔ 非空 error_code`（`store.py:169-193`）。
- `execution.py:3063-3066`：捕获 `ModelCallError` → `_fail_model(sess, exc.code, http_status=..., latency_ms=..., ttft_ms=...)`。
- `execution.py:4834`：`_fail_model` 把 `error_code` **原样**写入 `_terminate_locked`（`model_*` 命名空间保留）。
- `execution.py:698-707` `_catalog_code_for_failure`：**只作用于 `ExecutionError` 路径**（`_fail_locked`），把非 `TX_*` 映射为 `TX_UNAVAILABLE`；**不经模型失败路径**。
- 注意：`public/schema/terminal/terminal_error_codes.json` 是 **TX 事务码目录**，不含 `model_*`；`model_*` 的合法性由 `terminal_event.schema.json` 的正则授予。两者是两个命名空间，不是同一闭集。

### 4.4 关键核查点（逐项）

1. **MiniMax `base_resp` 是否识别？→ 否。**
   `_chat_plain` 只读 `choices`（`model_runner.py:829-845`），`_chat_stream` 只处理 `data:` 行内 `choices[0].delta`（`model_runner.py:986-1015`）。**全文件无 `base_resp` 解析**（对 `模块i` 全树检索无命中）。后果：
   - 若 `base_resp.status_code != 0` 且 `choices` 缺/空 → 落 `model_bad_response`（非重试、非专属码）；`1002/1008/1004/1026/1027/2013` 全部被压成同一个"坏响应"。
   - 若 `base_resp.status_code != 0` 但 `choices` 仍存在（有 content 或空 content）→ **被当成正常返回，静默成功**（fail-open / 假闭合）。
2. **敏感标记是否识别？→ 否。** `input_sensitive` / `output_sensitive` 未读取；`finish_reason=content_filter` 未读取。内容审核拒绝可能以"空文本成功"或"半截文本成功"呈现。
3. **`finish_reason` 是否识别？→ 否。** 非流 `_chat_plain` 不读 `finish_reason`；流式在遇 `[DONE]` 即视为完成。DeepSeek 的 `insufficient_system_resource` / `aborted` / `content_filter` 会被当成正常完成（静默半截）。
4. **429 限流是否可重试？→ 否。** `model_http_429` 不在 `MODEL_RETRYABLE_CODES` → 零输出场景也立即终态失败。DeepSeek 官方建议有界退避；MiniMax `1002` 同理（但 1002 更糟，落 `bad_response`）。
5. **402/1008 余额、401/1004 认证是否终态且清晰？→ 部分。**
   - DeepSeek：HTTP 402/401 → `model_http_402/401` 终态失败，码内可辨识 HTTP 语义，但 `error_details` 仅 `http_status/latency_ms/ttft_ms`，**无用户可读文案**；全仓检索 `*.ts/*.tsx` 未见 `model_http_*` 映射（核心侧无 i18n 映射）。
   - MiniMax：`1004/1008` 若走嵌体错误 → 落 `model_bad_response`（或静默成功），**认证/余额语义丢失**。
6. **参数/上下文超限（400/422/2013/1039）？** HTTP 400/422 → `model_http_400/422` 终态（可辨识）；嵌体 2013/1039 → `bad_response` 或静默成功。
7. **流半途断 / 无 `[DONE]` / 长停？→ 覆盖较好。** `model_stream_incomplete` / `model_stream_interrupted` / `model_stream_stalled` / `model_first_byte_timeout` 均存在且可重试（但仅在"本次尝试零输出"时重试；已输出后按设计不重试，防重复渲染）。
8. **DNS / 连接重置 / 网络抖动？→ 覆盖。** `URLError`→`model_network_error`，流中断→`model_stream_interrupted`，均可重试。
9. **异步生成任务失败（视频/图）？→ 不在核 chat 路径。** 媒体适配器 `宣传模块/adapters/mmx_core.py` 已实现 Family A/B 判定：`ok = (http==200 and base_resp.status_code==0)`（`mmx_core.py:516-556`），并设 `AUTH_CODES={1004,2049,2057}`、`RETRYABLE_SERVER_CODES={1000,1001,1024,1033,2064,2066}`、`QUOTA_CODES={2056,2062,2067,1008,2053,2068}`（`mmx_core.py:82-93`）。**媒体侧覆盖较好，但只覆盖媒体链路，不覆盖 chat 模型链路。**

## 第五章 对照表：provider 不稳定场景 × 我方覆盖

| # | 场景 | 典型码（DeepSeek / MiniMax） | 我方当前处理 | 覆盖 | 缺口与风险 | 等级 |
|---|---|---|---|---|---|---|
| 1 | 限流 | DS `429`；MM `1002`（可 HTTP200） | DS:`model_http_429` **不重试**；MM:`bad_response` 或静默成功 | ❌/⚠️ | 瞬态限流变立即失败；MM 1002 语义丢失 | **高** |
| 2 | 过载 / 服务端错 | DS `503`、`500`；网关 `529` | `503/529` 可重试；`500` **刻意不重试** | ⚠️ | `500` 官方建议短暂重试，我方放弃（防放大，权衡已知） | 中 |
| 3 | 网关超时 | DS `504`、`408` | `504` 可重试；`408` 走 `model_http_408` 终态 | ✅/⚠️ | `408` 仅上传类，chat 少；可接受 | 低 |
| 4 | 认证过期 | DS `401`；MM `1004`/`2049` | DS:`model_http_401` 终态；MM:`bad_response`/静默 | ⚠️ | MM 认证失败语义丢失；无友好文案 | 中 |
| 5 | 余额/配额 | DS `402`；MM `1008`/`2053`/`2056` | DS:`model_http_402` 终态；MM:`bad_response`/静默 | ⚠️ | MM 余额语义丢失；无"请充值"文案 | 中 |
| 6 | 参数/上下文超限 | DS `400`/`422`；MM `2013`/`1039` | DS: `model_http_400/422`；MM: `bad_response`/静默 | ⚠️ | MM 参数错语义丢失 | 中 |
| 7 | 内容审核拒绝 | DS `finish_reason=content_filter`；MM `input_sensitive/output_sensitive`、`1026/1027` | **不识别** → 可能空文本/半截文本当成功 | ❌ | fail-open / 假闭合（最危险） | **高** |
| 8 | HTTP 200 业务错误（嵌体） | MM `base_resp.status_code!=0` | **不识别** → `bad_response` 或静默成功 | ❌ | 语义丢失 + 静默成功 | **高** |
| 9 | 流半途断 / 无 `[DONE]` / 长停 | DS 断流；keep-alive 后 10min 关闭；~600s 服务端上限 | `stream_incomplete`/`stream_interrupted`/`stream_stalled`/`first_byte_timeout`，可重试 | ✅ | 已输出后不重试（防重复渲染，合理）；超长生成不可续传 | 低/中 |
| 10 | 生成被中断（HTTP200） | DS `finish_reason=insufficient_system_resource`/`aborted`；MM `finish_reason=content_filter` | **不识别** → 当正常完成 | ❌ | 半截答案静默交付 | **中/高** |
| 11 | DNS / 连接重置 / 抖动 | 无专属码 | `model_network_error`，可重试 | ✅ | 无 | 低 |
| 12 | 异步生成任务失败 | MM H3 `task.error` / 旧版 `base_resp` | 核 chat 路径 N/A；媒体适配器已判 Family A/B | ✅（媒体侧） | 不在本次 chat 审计范围 | 低 |

## 第六章 结论与缺口分档

### 6.1 分档结论

**已覆盖**：网关/传输层瞬态（502/503/504/529）、超时（总超时/TTFT/流间隔）、网络错误、流中断/无 `[DONE]`、DNS/连接重置。这些有明确的 `model_*` 码、可重试闭集、终态 fail-closed 契约，且 `terminal_event.schema.json` 1.1.0 已授予 `model_*` 命名空间。

**部分覆盖**：
- `429 / 1002` 限流：码存在但**不重试**；1002 进一步被误判为 `bad_response`。
- `401/402/400/422`：HTTP 层能终态失败并保留原码，但**无用户可读文案**（UI 侧无 `model_*` 映射）；MiniMax 嵌体版本语义丢失。
- `500`：官方建议重试，我方按"防放大"刻意不重试（已知权衡）。

**未覆盖（缺口）**：
1. **MiniMax HTTP 200 + `base_resp.status_code != 0`** —— `1000/1001/1002/1004/1008/1013/1026/1027/1039/2013` 一律不被解析；缺 `choices` 时压成 `model_bad_response`，有 `choices` 时**静默成功**。
2. **内容审核 `finish_reason=content_filter` / `input_sensitive` / `output_sensitive`** —— 完全未读取，可能把审核拒绝/空回复当正常完成。
3. **生成中断类 `finish_reason`（`insufficient_system_resource` / `aborted` / `length`）** —— 未读取，半截答案可能静默交付（`length` 截断至少可接受，但无标注）。
4. **429/1002 限流的可重试性** —— 瞬态限流没有有界退避。

### 6.2 高优先级缺口 Top 3（建议方向，本次不实施）

1. **【高】在 `_chat_plain`/`_chat_stream` 解析 MiniMax `base_resp` 与敏感标记。**
   建议方向：若 `base_resp.status_code` 存在且非 0，映射为独立 `model_provider_<status_code>`（或按语义分桶：限流→可重试、认证→不可重试、余额→不可重试、审核→不可重试且清晰、参数→不可重试）；`input_sensitive/output_sensitive=true` 时映射为 `model_content_filtered`（终态、不可重试）。
   风险：需同时更新 `terminal_event.schema.json` 的 `model_*` 正则仍可容纳（`model_provider_1008` 符合 `model_[a-z0-9_]+`），无需改 schema；但若新增枚举文案，需走渲染层适配。
2. **【高】读取 `finish_reason` 做终态判定。**
   建议方向：`content_filter`→内容审核终态；`insufficient_system_resource`/`aborted`→可重试或显式终态；`length`→标注截断。流式需在 `[DONE]` 前追踪最后一个非空 `finish_reason`。
   风险：可能改变"正常完成"判定，需回归既有 `test_a1_model.py` / `test_model_retry.py`。
3. **【中高】把 `429`（及 MiniMax `1002`）并入可重试闭集。**
   建议方向：纳入 `MODEL_RETRYABLE_CODES`，复用现有有界退避（300/1000ms，2 次重试），仍受"零输出才重试"与取消语义约束。
   风险：低；需注意与 provider 并发上限配合，避免重试风暴（有界退避已缓解）。

### 6.3 替代方案与风险评估

- 替代方案 A：在核内做"provider 方言适配层"（按 `provider` 字段分派错误解析），而非在 `model_runner` 内硬编码 MiniMax 字段。更架构化，但改动面更大；建议作为方向 1 的实现形态。
- 风险评估：方向 1/2 若映射不正确，可能把"可重试"误判为"不可重试"或反之；必须遵循 popper-sword 的先红后证（构造 200+`base_resp!=0` 的确定性响应，先证明当前会被误判为成功/`bad_response`，再改）。方向 3 仅扩闭集，风险最低。

## 第七章 实现步骤（本次不实施；未来建议草案）

- [ ] 步骤 1：补红先证用例——模拟 `HTTP 200 + base_resp.status_code=1008 + choices 存在`，断言当前被当成功（红）；模拟 `choices 缺失`，断言当前为 `model_bad_response`（红）。
- [ ] 步骤 2：在 `model_runner` 增加 `base_resp` / `input_sensitive` / `output_sensitive` / `finish_reason` 解析，新增 `model_provider_*` / `model_content_filtered` 等码（`file:line`：`model_runner.py:821-854`、`model_runner.py:973-1023`）。
- [ ] 步骤 3：按语义分桶更新 `MODEL_RETRYABLE_CODES`（`execution.py:377-390`），纳入 `model_http_429`、`model_provider_1002`（可重试）。
- [ ] 步骤 4：补 UI/文案映射（若需要"清晰告知"），涉渲染层需另行评估写面。
- [ ] 步骤 5：回归 `test_a1_model.py` / `test_model_retry.py` / compaction 相关用例，按 §4.10 双通道与 §4.13 MDLT 要求补通道 B。

## 第八章 预期效果与验证方式

- 预期效果：MiniMax 业务错误不再被静默成功或压成 `bad_response`；内容审核/生成中断不再静默交付；限流可有限自愈。
- 验证方式：确定性构造响应（HTTP 200 + `base_resp` 非 0、`finish_reason=content_filter`、流中 `[DONE]` 前 `finish_reason=aborted`）驱动单测；再按 MDLT 以真实 key 注入 429/余额不足（若可控）验证端到端终态码。
- 回滚方案：新增码均为 add-only；若不改 schema 正则即可回滚为旧行为，删除解析分支即恢复。

## 第九章 来源、抓取日期与未确认项

来源（抓取日期均为 2026-12-11）：
- DeepSeek Error Codes：https://api-docs.deepseek.com/quick_start/error_codes/
- DeepSeek Rate Limit & Isolation（keep-alive / 10min 关闭 / 并发）：https://api-docs.deepseek.com/quick_start/rate_limit/
- DeepSeek Streaming SSE（`finish_reason` / `[DONE]`，第三方指南，非官方）：https://deepseekai.guide/api/deepseek-api-streaming/
- DeepSeek Anthropic 兼容端点 ~600s 流上限（社区 issue，非官方）：https://github.com/NousResearch/hermes-agent/issues/23286
- MiniMax Error Codes：https://platform.minimax.io/docs/api-reference/errorcode
- MiniMax OpenAI 兼容端点 `/v1/chat/completions`（响应含 `base_resp` / `input_sensitive` / `finish_reason`）：https://platform.minimax.io/docs/api-reference/text-chat-openai
- MiniMax 原生 `chatcompletion_v2`（`base_resp` 形态，中文文档）：https://platform.minimaxi.com/document/ChatCompletion%20v2
- 腾讯云厂商错误码说明（MiniMax `base_resp` 可能 HTTP 2xx，第三方）：https://cloud.tencent.com/document/product/1823/138038

未确认项：
- MiniMax OpenAI 兼容端点在**业务错误时 HTTP 是否一定 200**：官方端点文档未逐条明示；第三方文档称"可能 2xx"。本档按"可能存在嵌体错误"保守处理，标记**未确认**。
- MiniMax SSE 是否以 `data: [DONE]` 终止：官方示例片段未显式展示终止符；若实际不发 `[DONE]`，我方 `model_stream_incomplete` 会把所有 MiniMax 流判为不完整——**需实机确认**（未确认）。
- DeepSeek `529` 并非其官方错误码表条目；`529` 是常见网关过载约定（OpenCode 等）。我方将其纳入可重试属防御性设计，来源非 DeepSeek 官方。
- 渲染层是否对 `model_*` 有友好文案：全仓 `*.ts/*.tsx` 检索 `model_http_/model_timeout` 无命中，判定为"核心侧无映射"，但 cherry 侧间接消费方式**未完全确认**。

## 第十章 经验教训

- "HTTP 200 ≠ 业务成功" 是 provider 集成的高频陷阱；只解析 `choices` 会在 `base_resp` 形态下产生**静默假成功**，比显式报错更危险（popper-sword 的 fail-open / 假闭合形态）。
- `finish_reason` 不是装饰字段，而是"生成是否被中断/审核"的第一手信号，当前被忽略。
- 可重试闭集是按"传输层瞬态"设计的，业务层瞬态（429/1002）未纳入，是覆盖缺口而非实现错误。
