# architecture_contract@1 · A0 → A1 增量说明

> **身份**：F701 · A1 增量契约；机器可读正本 = `architecture_contract@1.json`。
> **基线**：`architecture_contract@0`（四平面 / AEP / 五不变量 / 回滚点**不变**）。
> **状态**：`draft-for-downstream`，未冻结（冻结 = V2/s0601 + 人类批准）。
> **范围**：仅 A1 增量；A0 已有的端点形状、错误码闭集、账本信封、读模型规则不重述。

## 一、新增 durable 事件 `session.created`

| 项 | 值 |
|---|---|
| `aggregate_id` | `session_id` |
| `type` | `session.created` |
| `durable` | `true` |
| `fencing_token` | `lease.fencing_token`（create 成功路径已持有 lease） |
| `seq` | 账本分配；新会话 = `0` |
| `data` | `{session_id, agent, model_provider, model_id, created_at_ms}` |

**写点**：`session/execution.py::ExecutionService.create_session` 成功路径（获得 lease 后），**恰一次**。

**幂等**：

1. 同 session 重复 create（本地已知）→ `200` 返回既有帧，不再写。
2. 账本已有 `session.created`（重启 / 接手）→ 跳过 append，复用既有 `seq` / `appended_at_ms`。
3. 并发同 id create 串行化；跨进程由 lease/fencing 保证单写者。
4. 任何路径都不得产生第二条 `session.created`。

**fail-closed**：append 失败（网关不可用 / fencing 拒绝）→ 尽力释放 lease 并抛错；会话**不进入可用态**，不静默吞掉。

## 二、事件类型最终集（消费者必需）

| 类型 | 说明 |
|---|---|
| `session.created` | 出生事实（A1 新增） |
| `message.user` | 用户消息 |
| `message.assistant` | 模型最终回答（每轮一条；带 `usage` / `latency_ms` / `http_status` / `model`） |
| `part.text` | 文本 part 单条最终态（**显式双形之一**；生命周期形见下） |
| `part.text.started` | 流式文本生命周期起点（F702-E1 入生产事件集） |
| `part.text.delta` | 流式增量（F702-E1 入生产事件集；允许窗口合并落账；旧合成载荷仍合法） |
| `part.text.ended` | 流式文本生命周期终点（F702-E1 入生产事件集） |
| `tool.call` | 白名单工具调用 |
| `tool.result` | 工具结果（含拒绝语义） |
| `session.terminal` | 终态（恰好一次） |

**禁止入账**：状态帧类事件（idle/busy/terminal 迁移、version 变化）——状态帧仍只走 `GET /session/{id}/state`。〔F702-E1 起〕`part.text.started` / `part.text.delta` / `part.text.ended` 生命周期入生产事件集（delta 允许窗口合并落账）；A1 时点曾把 delta 限定为 `runner=None` 合成路径的旧口径已废止。

**顺序不变量（无 tool 路径）**：

```
session.created → message.user → message.assistant → 文本双形二选一〔单条终态形：part.text ｜ 生命周期形：part.text.started → part.text.delta* → part.text.ended〕 → session.terminal
```

`seq` 连续（per-aggregate 从 0 单调 +1；单条终态形通常 0..4，生命周期形的 delta 条数使 seq 上界不固定；同一 `(message_id, part_id)` 两形互斥）。

## 三、模型执行面（新核自己调用 provider，不经 opencode）

| 项 | 值 |
|---|---|
| 协议 | OpenAI 兼容 `POST {base}/chat/completions`，provider 支持 stream（默认开启） |
| 默认 base | `https://api.deepseek.com`（`F701_MODEL_BASE` 覆盖） |
| 默认模型 | `deepseek-flash`（`F701_MODEL` 覆盖；对齐 `model_runner.DEFAULT_MODEL`） |
| 超时 | 60s（`F701_MODEL_TIMEOUT_S` 覆盖） |
| 模块 | `session/model_runner.py` + `session/builtin_tools.py` |
| 接线 | `aep/shard_worker.py`（`EUREKA_MODEL_RUNNER=active`，默认） |

**凭据**：只从 env `DEEPSEEK_API_KEY` 读取。禁止读取/写入/复制 `auth.json`，禁止把密钥写入事件、日志或 `/healthz`。缺失 → `BLOCKED(model_credential_missing)`：不发起调用、不写 `message.assistant` / `part.text`，只写 `session.terminal(reason=failed, data.error_code=model_credential_missing)`。

**单轮流程**：

1. `message.user` 入账（prompt 受理时）。
2. 调用 provider（provider 支持 stream，默认开启；单条终态时聚合后落账，生命周期形见 `part.text.started/delta/ended`）。
3. 追加 `message.assistant`（最终态一条）+ 文本二选一〔单条终态形：`part.text` ｜ 生命周期形：`part.text.started` → `part.text.delta`* → `part.text.ended`；delta 允许窗口合并落账〕。
4. 若模型返回 `tool_calls`：执行白名单工具集（`task` / `bash` / `read` / `write` / `edit` / `patch` / `question` / `governance_submit` / `skill` / `grep` / `glob` / `list` / `websearch` / `webfetch` / `attach_file`）→ 追加 `tool.call` / `tool.result` → 继续调用 provider（**无硬轮次上限**，直到模型不再请求工具 / 触发终态）→ 最终 `message.assistant` + `part.text`。
5. 追加 `session.terminal(reason=completed)`。

**工具白名单**：`task` / `bash` / `read` / `write` / `edit` / `patch` / `question` / `governance_submit` / `skill` / `grep` / `glob` / `list` / `websearch` / `webfetch` / `attach_file`（共 15 个，与 `session/builtin_tools.py::ALLOWED_TOOL_NAMES` 逐字一致）。`f701_echo` 已移出生产面（仅 `EUREKA_TEST_TOOL_F701=1` 测试开关下动态注入，保留实现）。其中 `bash` 为**完整开放 shell**（`shell=True`，OS shell，无白名单命令限制）。**权限（G-TOOL-1 / 2026-12-07）**：`read` 所有 agent 全仓可读；`write` / `edit` / `patch` 所有 agent 可写，**唯一工具级硬约束 = 非 Geass 写/编辑/打补丁 `public/` 被拒绝并引导 Geass(s0601)**；`.anchors/**` / `.eureka/**` / 根 `AGENTS.md` / `current-note.md` 等不设工具级路径限制（写者归属由规则/流程约束）。`public/` 保护在 **write/edit/patch 工具层**，**不是 OS 只读**。未登记工具名 → `tool.result {ok:false, error_code:"tool_not_allowed"}`，不抛异常、不越权。**无 tool 轮次硬上限**（`DEFAULT_MAX_TOOL_ROUNDS=None`）。

**每次调用的可观测字段**：`usage.prompt_tokens` / `usage.completion_tokens` / `usage.total_tokens` / `latency_ms` / `http_status` / `model`，写入 `message.assistant.data`。

**失败语义**：

| 情形 | `data.error_code` |
|---|---|
| provider HTTP 失败 | `model_http_<status>`（附 `error_details.http_status`） |
| 超时 | `model_timeout` |
| 网络错误 | `model_network_error` |
| 协议错误 | `model_bad_response` |
| 内部异常 | `model_internal_error` |

任何失败都写 `session.terminal(reason=failed)`，**不得**伪造成功、不得留下 busy 悬挂。

## 四、`session.terminal` data 扩展

新增可选字段：`error_code`（string|null）、`error_details`（object|null）。原有 `reason` / `terminal_seq` / `fencing_token` / `interrupt_id` / `final_message_id` / `failed_shard_id` 不变（MINOR）。

写入路径：`EventPort.request_terminal(..., error_code, error_details)` → gateway `/internal/event/terminal` → `event.store.terminal`。

## 五、`/healthz` 扩展

- `model`：`{mode: active|legacy, enabled, credential_present, blocked_reason, model, base_url, timeout_ms}`。
- `counters` 新增：`model_calls_total` / `model_tokens_prompt` / `model_tokens_completion` / `model_failures_total`。
- **永不**包含密钥、密钥长度或指纹。

## 六、API 兼容

端点集合与形状不变：`/session`、`/session/{id}/prompt`、`/session/{id}/interrupt`、`/session/{id}/state`、`/session`、`/session/{id}/message`、`/api/event`、`/healthz`、`/aep/*`。

- `/prompt` 行为从「只发事实」变为「发事实 + 执行模型」，**响应码仍 202**（异步）。
- `POST /session`：201（首次）/ 200（幂等重放）/ 409（同 id 不同 agent/model）；首次帧 `seq = 0`。

## 七、非退化声明（M1 / M3 / M4）

| 指标 | 要求 | 回归证据 |
|---|---|---|
| M1 | interrupt → 静止 + `session.terminal` 恰一次 | `session/test_execution.py` 仍绿 |
| M3 | 每分片真实 PID / 进程树 | `aep/test_aep.py` + `session/test_execution.py` 仍绿 |
| M4 | 分片 kill → 受影响 session fail-closed + 隔离 | `session/test_execution.py` 仍绿 |
| AEP-1..5 | lease/fencing/放置/迁移语义未变 | `aep/test_aep.py` 仍绿 |

## 八、测试与证据

| 层 | 资产 |
|---|---|
| 单测（零费用） | `session/test_a1_model.py`（11 例：并发 created / 事件顺序 / 幂等 / 失败 / 超时 / tool 循环 / 模型调用期 interrupt / 无密钥 / fail-closed / 真分片 e2e） |
| fake provider | `arms/fake_openai_server.py`（`ok` / `tool` / `http500` / `slow`） |
| 回归 | `session/test_execution.py` / `aep/test_aep.py` / `event/**` |
| 真机 smoke | `arms/smoke_a1.py`（真 provider；无 `DEEPSEEK_API_KEY` → `BLOCKED(model_credential_missing)`, 0 calls） |

## 九、回滚点

| ID | 触发 | 回退目标 |
|---|---|---|
| R-A1 | 模型面异常 / 成本不可接受 / 回归破 | 移除 `model_runner` 注入（`runner=None` 回到合成事实路径）；A1 之外的事件类型不写；M1/M3/M4 与账本信封不变 |

> **注记（F702-E1）**：上条 R-A1 仅指 A1 时点（`runner=None` 合成路径）；F702-E1 起 `part.text.started/delta/ended` 生命周期入生产事件集，回滚改用 E2 的 `delta_sink=None`。

## 十、A1 明确不做

流式 token 输出、多轮 tool 循环、真实 provider 成本/限流治理、opencode 内核改动、`public/` 契约写入（只出增量说明）。

> **注记（工具面口径，2026-11-30）**：实现已无 tool 轮次硬上限（`DEFAULT_MAX_TOOL_ROUNDS=None`）；本「A1 明确不做」中的「多轮 tool 循环」仅指 A1 时点未做多轮工具编排规划，不表示运行期存在轮次上限。

> **注记（F702-E1）**：本「A1 明确不做」仅指 A1 时点；F702-E1 起 delta 生命周期（`part.text.started/delta/ended`）入生产事件集。
