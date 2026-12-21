# C 桥（模块0）对搜索能力的支撑与缺陷

> 侦察范围：`modules/模块0_核适配层`（桥 = `u0_bridge_standalone.py` / `u0_http_bridge.py` / `u0_kernel_adapter.py` / `sse_mapper.py`）；旁证：`modules/模块i_EurekaProkaryon`（新核）、`cherry-studio-v1.9/.../EurekaAgentService.ts`（GUI）、`modules/模块16_TUI终端面`（TUI）。
> 只读侦察；每条结论带 `file:line`。日期 2026-11-29。

## 0. 结论摘要（≤10 条，带证据）

1. **桥不是工具能力的（限制）闸门**：桥层没有任何工具名白名单 / 丢弃未知工具逻辑，任意 tool 名原样透传。真正的白名单在**新核**：`ALLOWED_TOOL_NAMES = ("f701_echo","task","bash","read","write","governance_submit")`，`builtin_tools.py:60`；未知工具返回 `tool_not_allowed`（`builtin_tools.py:999-1000`）。→ grep/glob/websearch 缺失的根因在核，不在桥。
2. **桥对新核只做"原样转发 + 文本兼容映射"**：核事件经 `u0_kernel_adapter._normalize_event`（`u0_kernel_adapter.py:2675-2693`）+ `_map_v1_event`（`3326-3409`）后，未登记类型**原样透传**（`3409`：`return [event]`）；桥 `_sse_flow` 直接 `_enqueue(event)`（`u0_http_bridge.py:8855-8866`），帧编码 `data: <json>\n\n`（`8747-8752`）。
3. **`tool.call` / `tool.result` 在新核侧是原生 durable 事件**，载荷含入参：`data={message_id, tool_call_id, name, arguments}`（`execution.py:1966-1972`）、`data={..., ok, content, error_code}`（`execution.py:1999-2011`）。
4. **工具帧映射链在新核路径上是断的**：适配器只把 opencode 风格 V1 `message.part.updated` 映射为 `session.next.tool.called/success/failed`（`_map_tool_part:2816-2884`）；对原生 `tool.call/tool.result` 不映射（`_map_v1_event` 分支仅 permission/question/idle/status/message.part.*，`3358-3409`）。
5. **桥里没有工具版 mapper，只有文本版**：桥自带 `_DurableTextMapper`（`u0_http_bridge.py:2989-3110`，在 `8865` 调用），把 durable `part.text*` 映射成 `session.next.text.*`；**没有**对应的 `_DurableToolMapper`。这是"工具事件在 GUI 实时视图不可见"的直接桥层缺口。
6. **`sse_mapper.py` 目前是死代码（对新核路径）**：它确实有完整工具映射且带 `input`（`_map_tool_call:136-142`、`_map_tool_result:145-153`、`_map_tool_failed:156-161`、`_compose_tool_result:108-114`），但桥运行时未 import/调用它（`u0_http_bridge.py` 的 import 清单 `98-116` 无它；全仓引用仅 `__init__.py:21-26` 导出 + `test_u0.py`）。
7. **"arguments 丢失"成立，但发生点不在实时桥帧**：实时帧 `tool.call` 里 `arguments` 完整存在（`execution.py:1972`）且桥不裁剪；但 GUI 实时映射表只有 `session.next.tool.*`（`EurekaAgentService.ts:785-800`），未知类型直接丢弃（`2103-2110`）→ 整个 tool 帧不可见。另一处独立丢失发生在**历史投影**：适配器 `_normalize_prokaryon_message` 只取 `payload.get("state")`（`u0_kernel_adapter.py:2080-2095`），而新核 readmodel 的 tool_call part 只有 `{name, arguments, tool_call_id}`、无 `state`（`readmodel/projector.py:19, 982-983`）→ `arguments` 未映射，GUI 历史工具卡无参数（`EurekaAgentService.ts:2574-2602, 2938-2939`）。
8. **TUI 已能消费原生 `tool.call`**：`event_adapter.rs` 对含 "tool" 的类型调 `handle_tool`（`341-343`），读取 `tool/name/state/callID/output`（`750-783`），**不读 `arguments/input`** → 工具名可见、grep pattern 不可见。
9. **桥↔核无运行时契约版本校验**：桥模块内 `execution_contract`/`architecture_contract` 零命中；`/healthz.version` 只是桥自身 `BRIDGE_VERSION="EurekaU0Bridge/1.0"`（`u0_http_bridge.py:3779, 7904`）。新增工具名属 payload，不需要 bump 契约；若给桥加路由，须避开 `_ROUTES` 的 42 条冻结计数（`test_u0_blackbox.py:145-149`），追加到 `_BP2_NATIVE_ROUTES`（`u0_http_bridge.py:6262-6282`）。
10. **env 消毒不会剥搜索 API key**：`sanitize_*` 只剥固定清单 `INSTANCE_ENV_KEYS`（`u0_bridge_standalone.py:98-118`；`kernel_guardian.py:145-172`），`TAVILY_API_KEY`/`PARALLEL_API_KEY` 不在其中；核侧还强制 `NO_PROXY="*"`（`kernel_guardian.py:1000`）→ 核可直连外网，无代理/白名单。

## 1. 端点清单与两条通路

### 1.1 桥→核取流（唯一事件入口 = SSE）

- 取流入口：`u0_kernel_adapter.py:2451` `async def connect_event_stream()`；实际 `GET /api/event` 在 `u0_kernel_adapter.py:2550`。
- 帧解析/归一：`_iter_sse_events` `u0_kernel_adapter.py:2655-2672`（每帧 `_normalize_event` → `_map_v1_event`）。
- 桥的 SSE 出口：路由 `GET /api/event` → `_handle_sse`（`u0_http_bridge.py:6153, 8263`）→ native replay 或 `_sse_flow`（`8287-8290, 8510`）。
- SSE 响应头：`Content-Type: text/event-stream; charset=utf-8`（`u0_http_bridge.py:8423`（replay）/ `8582`（live））。
- 帧写出：`_enqueue` → `"data: " + json.dumps(event) + "\n\n"`（`8747-8752`）；单例泵订阅 `native_pump.subscribe(_enqueue)`（`8764`）。
- 非事件类读/写走 httpx：`_request_json`（`u0_kernel_adapter.py:1475`），`fetch_session_messages` 走 `GET /session/{id}/message`（`2153`）。

> 结论：**只有 SSE 一条事件通路 + 若干一次性 HTTP 读/写**；没有轮询事件流。

### 1.2 桥对外全部 HTTP 端点

来源：`_BridgeHandler._ROUTES`（`u0_http_bridge.py:6138-6251`，含 17 条冻结 + 25 条追加）+ `_BP2_NATIVE_ROUTES`（`6262-6282`）+ 能力路由表 `CAPABILITY_ROUTES`（`u0_session_capability_bridge.py:55-139`，HTTP 形状与下表重复，不另立端点）。

| # | Method | Path | 用途（handler） |
|---|---|---|---|
| 1 | POST | `/api/session` | 建会话 `_handle_create_session`（6139） |
| 2 | POST | `/api/session/:sid/prompt` | 发 prompt `_handle_send_prompt`（6140） |
| 3 | POST | `/api/session/:sid/interrupt` | 中断（6141） |
| 4 | GET | `/api/session/:sid/message` | 历史消息（6142；见 `7312`） |
| 5 | POST | `/api/session/:sid/permission/:rid/reply` | 权限回复（6144-6147） |
| 6 | POST | `/api/session/:sid/question/:rid/reply` | 提问回复（6149-6152） |
| 7 | GET | `/api/event` | **SSE 事件流**（6153） |
| 8-10 | GET/POST/GET | `/api/governance/cross-section`、`/reconcile`、`/checkpoint` | 治理断面/对账/检查点（6155-6157） |
| 11 | POST | `/api/governance/submit` | **治理上交**（6159；`_handle_governance_submit`） |
| 12-17 | POST/GET/GET/POST/GET/POST | `/api/governance/submission/:sid/{reply,status,execution}`、`/child/:sid/{status,interrupt}`、`/session/:sid/submissions` | 治理事务（6161-6192） |
| 18 | GET | **`/healthz`** | 桥自检 + 全部计数器（6195；`7878`） |
| 19-21 | GET | `/api/blackbox/{units,ledger-tail,pending}` | 黑盒观测（6196-6198） |
| 22 | POST | `/api/blackbox/units/touch` | 跨进程 touch（6201） |
| 23 | GET | `/api/session/status` | 核 busy 真相派生（6204） |
| 24 | POST | `/api/session/:sid/question/:rid/reject` | 拒绝提问（6208-6211） |
| 25-26 | POST/GET | `/api/governance/mode` | 档位应用/读取（6214-6215） |
| 27-28 | GET/POST | **`/api/madoka/state`** | Madoka 抽象层启闭（6217-6218） |
| 29-37 | POST/POST/POST/POST/PATCH/DELETE/DELETE/DELETE/PATCH | `/api/session/:sid/{revert,unrevert,summarize,fork}`、`/api/session/:sid`、`/api/session/:sid/message/:mid`、`.../part/:pid` | f28 能力面（6220-6240） |
| 38-40 | GET | `/api/hsg/{signal/latest,signal/log,header/context}` | HSG 观测（6242-6245） |
| 41 | GET | `/api/capability/semantics` | 能力语义投影（6247） |
| 42 | POST | `/api/u6/signal` | U6 信号注入（6250） |
| 43-54 | GET/POST 等 | BP2：`/api/session/:sid/{state,undo,recovery,children}`、`/api/session/active`、`/api/idempotency`、`/api/capability/ledger`、`/api/hsg/{anchor,injection/segment,snapshot,pending}`、**`GET /api/session`**（列表代理） | `6262-6282` |

**专门核对**：
- `/api/session`：有 POST（建，6139）与 GET（列表代理，6281）。
- `/api/governance/submit`：存在（6159）。
- `/healthz`：存在（6195）。
- `/api/madoka/*`：**只有 `/api/madoka/state` GET/POST**（6217-6218），无其它。
- `/api/config/*`：**不存在**（全表无 `/api/config` 前缀）。

## 2. 工具事件映射链（逐层行号）

### 2.1 新核原生路径（当前生产路径）

1. 核产生 `tool.call`：`session/execution.py:1966-1972`（`type="tool.call"`，`data={message_id, tool_call_id, name, arguments}`；`arguments` 为模型给的 JSON 字符串）。
2. 核产生 `tool.result`：`session/execution.py:1999-2011`（`data={message_id, tool_call_id, name, ok, content, error_code}`）。
3. 核 HTTP 投影为 opencode envelope：`session/http_api.py:49-59`（`tool.call`→`tool.call`、`tool.result`→`tool.result` 显式登记），以及 `159-170` 形如 `{id, type, properties: data+"sessionID"}`。
4. 适配器归一 `properties→data`：`u0_kernel_adapter.py:2675-2693`。
5. 适配器语义映射 `_map_v1_event`：`3326-3409`；**`tool.call`/`tool.result` 未命中任何分支 → `3409 return [event]`（原样透传）**。
6. 桥 SSE：`_sse_flow` 内 `_enqueue(event)`（`u0_http_bridge.py:8855-8866`），不重命名、不裁剪。
7. 相机帧：`data: {id,type,data:{message_id,tool_call_id,name,arguments,sessionID}}\n\n`（`8747-8752`）。

### 2.2 opencode 兼容路径（旧核 / `message.part.updated` 形态）

- `_map_tool_part`：`u0_kernel_adapter.py:2816-2884`
  - 基字段 `callID` / `partID` / `messageID`：`2837-2842`
  - `pending` → `session.next.tool.called`，`tool`=part.tool、`input`=state.input：`2843-2846`
  - `running` → 同上（首次非空 input，D10 去重）：`2847-2866`
  - `completed` → `session.next.tool.success`，`result`=state.output：`2867-2876`
  - `error` → `session.next.tool.failed`，`error`=state.error：`2877-2883`
- 输出字段名严格为 `tool` / `input` / `result` / `error` / `callID`（供 GUI `mapToolCall` 读取 `fieldOf(event,'input')` 等，`EurekaAgentService.ts:645-692`）。

### 2.3 `sse_mapper.py`（当前未接入运行时，但需求点名核对）

- `_map_tool_call`：`sse_mapper.py:136-142` → `{type:"tool-call", toolCallId: callID, toolName: tool, input}`
- `_map_tool_result`：`145-153` → `{type:"tool-result", toolCallId, result}`
- `_compose_tool_result`：`108-114`（`structured/content/outputPaths` 兜底）
- `_map_tool_failed`：`156-161` → `{type:"tool-error", toolCallId, error}`
- 分发表：`189-199`；入口 `map_to_text_stream_part`：`205-225`。
- **接入状态**：`u0_http_bridge.py` 未 import（import 区 `98-116`）；全仓引用 = `__init__.py:21-26` + `test_u0.py`。→ **桥实际不吃这条链**。

### 2.4 桥内唯一的 durable 兼容映射器 = 文本专用

- `_DurableTextMapper`：`u0_http_bridge.py:2989-3110`；事件集 `_DURABLE_TEXT_EVENT_TYPES`（`2974-2986`：`part.text`/`part.text.started`/`.delta`/`.ended`）；调用点 `8865-8866`。
- **无 `_DurableToolMapper`**：全文件无 `tool.call`/`tool.result` 的映射代码（仅注释/测试引用）。

## 3. 是否白名单 / 是否丢 arguments（关键结论）

### 3.1 白名单
- **桥：无白名单、无丢弃未知工具**。证据：`_map_v1_event` 默认 `return [event]`（`u0_kernel_adapter.py:3409`）；`_sse_flow` 无工具名判断（`u0_http_bridge.py:8855-8866`）。
- **桥的"工具过滤"只有自压缩门控**：`COMPACTION_TOOL_NAMES={"compact","summarize"}`（`u0_capability_exposure.py:26`）。其唯一生产调用是 `is_compaction_exposed`（`u0_madoka_gate.py:107`，用于 summarize 门控）；通用列表过滤 `filter_exposed_tools`（`83`）无调用点。→ 与"搜索工具"无关，且绝不按任意工具名收窄。
- **核：有硬白名单**：`ALLOWED_TOOL_NAMES`（`builtin_tools.py:60`）、`TOOL_SPECS`（`62-246`）、`dispatch_tool` 非法即 `tool_not_allowed`（`999-1000`）。**这是加 grep/glob/websearch 的必改点，不在桥。**

### 3.2 arguments / input
- **实时桥帧：不丢**。核 `tool.call.data.arguments` 原样透传（`execution.py:1972` + 桥 raw 转发 `8855-8866`）。
- **GUI 实时：整个 tool 帧丢**。GUI `TYPE_MAPPERS` 无 `tool.call`/`tool.result`（`EurekaAgentService.ts:785-800`）；未命中即 `null`（`810-815`），消费侧 `2103-2110` 只 `return false`。
- **GUI 历史：参数丢**。适配器历史投影 `_normalize_prokaryon_message` 对 tool part 只取 `payload.get("state")`（`u0_kernel_adapter.py:2080-2095`）；readmodel 的 tool_call part 是 `{name,arguments,tool_call_id}`（`readmodel/projector.py:19, 982-983`），无 `state` → `state=None`、`arguments` 无处落。GUI 历史块读 `part.state?.input`（`EurekaAgentService.ts:2591-2594, 2938-2939`）→ 无参数。
- **TUI：工具名可见、参数不可见**。`handle_tool` 只读 `tool/name/state/callID/output`（`event_adapter.rs:750-783`），不读 `arguments/input`。
- **结论**："工具入参丢失"**成立**，但准确层级是：①GUI 实时整帧不识别；②GUI 历史 `arguments` 未投影；③TUI 只显示名字。桥实时层本身**没有**丢字段。

## 4. 契约与版本面

- `wire/MANIFEST.json`：`schema_version=1`，`wiring_points` 只登记 HTTP 路由（`producer/consumer/transport/contract_ref/...`），如 `http-healthz` / `http-session-create`；由 `wire/test_wire.py:111-150` 机器校验"清单路由 = http_api 真实路由"。**不登记工具名**。
- `contracts/execution_contract@0.md`：**无 `tool.call`/`tool.result` 字面**（grep 零命中）；工具事件属通用 envelope，工具名是 payload。→ **新增工具名不需 bump 契约**。
- `public/interface_stub/U0_kernel_adapter.pyi`：`@version 2.1.0`（第 2 行）。桥新增内部映射不改变 pyi 签名 → **不需 bump**。
- 桥↔核**运行时无版本握手**：桥非测试代码中 `execution_contract|architecture_contract|CONTRACT_VERSION` 零命中；`/healthz` 的 `version` 是 `BRIDGE_VERSION`（`u0_http_bridge.py:3779, 7904`），`kernel_backend` 块只含 backend/base_url/source/health/strict/state（`7926`，实现 `3683-3691`）。
- **若给桥加路由**（如 `/api/search`）：`_ROUTES` 前 17 条 + 总数 42 被 `test_u0_blackbox.py:145-149` 冻结；正确做法是追加到 `_BP2_NATIVE_ROUTES`（`u0_http_bridge.py:6262-6282`，`_dispatch` 同时遍历两表 `6486`）。

## 5. 配置面（provider/key/实例配置）

- `u0_eureka_settings.py`：设置解析器（`resolve/load_effective/build_manifest`），schema `.eureka/config/settings.schema.json`，**只读、无 provider/model/key 字段**（`DEFAULT_SETTINGS` `36-44`；边界声明 `8-13`）。→ 不适合放"搜索 provider + key"。
- `u0_mode_control.py`：只管档位令牌与审计（`TOKEN_ENV=59`、`resolve_*` `74-95`、`persist_mode:114`）。→ 无关。
- **provider/model/key 真源在核**：`session/model_runner.py:40-48`（`DEFAULT_BASE_URL=https://api.deepseek.com`、`ENV_API_KEY=DEEPSEEK_API_KEY`、`ENV_MODEL=F701_MODEL`、`ENV_BASE_URL=F701_MODEL_BASE`）；provider 契约 `contracts/provider_contract.json`（加载 `249+`）。
- 桥侧只处理"默认模型"：`EUREKA_KERNEL_DEFAULT_MODEL` → `{"provider","model_id"}`（`u0_kernel_adapter.py:230-250`、`default_kernel_model_config:442`），以及 `get_default_model()` 读核 `/config`（`1326-1352`）。
- **不存在**统一的"实例配置读取函数"可直接复用于"搜索 provider + key"；如需要，最省事是新增 env 键（如 `EUREKA_SEARCH_PROVIDER`/`EUREKA_SEARCH_API_KEY`）由核工具读取并沿用 `session/config.py` 的 env 解析惯例（`config.py:145-250`）。

## 6. env sanitize 与隔离

- `u0_bridge_standalone.sanitize_bridge_env`：`139-159`（剔 `INSTANCE_ENV_KEYS` → 注入 extra → 强制 host/port/bind/PYTHONPATH）。
- `u0_bridge_standalone.sanitize_launcher_env`：`337-359`（保留核目标键 `LAUNCHER_ENV_PRESERVE_KEYS`（`92-95`），剔实例族）。
- 剔除清单 `INSTANCE_ENV_KEYS`：`98-118`（offset/tag/自迭代/桥址/账本/核口/核配置…）。
- 核侧 `kernel_guardian.sanitize_kernel_env`：`982-1002`；剔除清单 `145-172`（含 `HTTP_PROXY/HTTPS_PROXY/ALL_PROXY/http_proxy` 与 `PYTHONPATH`、核寻址键），并强制 `NO_PROXY="*"`（`1000`）。
- D1 账本回注：`resolve_ledger_env` `370-392`（`EUREKA_ISOLATION=full`/`EUREKA_SELF_ITERATION=1` 时回注三键），隔离模式定义 `guardian_config.py:134, 166-178`。
- **结论**：消毒是**固定清单剔除**，不是白名单保留。`PARALLEL_API_KEY`/`TAVILY_API_KEY`（以及任意 `*_API_KEY`）**不会被剥**；但代理变量会被核侧剥掉（故只能直连）。

## 7. 网络出口与"桥代理搜索"可行性评估

### 7.1 现状 egress
- **核可出网**：`model_runner.py` 用 stdlib `urllib` 直连 `DEFAULT_BASE_URL`，无 allowlist；代理 env 被剥且 `NO_PROXY="*"`（`kernel_guardian.py:169-172, 1000`）。
- **桥**：stdlib `urllib.request` 已 import（`u0_http_bridge.py:91`），但对核的调用走 httpx（`u0_kernel_adapter.py:1475`）；无出站白名单/代理策略。
- 现成的"工具→桥 HTTP"先例：核工具 `governance_submit` 直接 POST 桥 `/api/governance/submit`（`builtin_tools.py:908-990`；桥址解析 `370-376`，超时 `10s` `276`，typed error `942-950`）。若走"桥代理搜索"，这是可复用范式。

### 7.2 若由桥实现 `/api/search`（要改哪、工作量）
- 路由注册点：`_BP2_NATIVE_ROUTES`（`u0_http_bridge.py:6262-6282`）；分发 `_dispatch`（`6482-6513`）。
- 响应/错误形态：`_send_success`（`6456`，包 `{"data":...}`）/ `_send_json`（`6445`）/ `_send_error`（`6465` → `error_status` `3638` + `_error_payload` `3660`）。
- 入参读取：`_read_json_body`（`6422`，非 JSON → 400）。
- 超时：桥没有通用 per-route 超时；handler 跑在 worker 线程（`ThreadingHTTPServer`，容量 `BRIDGE_MAX_WORKERS=24` `u0_capacity_params.py:84`，HTTP 连接 32 `105-108`）。需在 handler 内用 `urllib` 显式 timeout（并遵守 §4.16 代码级时间墙）。
- 错误形态/并发限制：建议沿用 4xx/5xx + `{"error":{"name","message"}}`（`_error_payload`）。

**工作量评估：小（S）～中（M）**
- **小**：只做单 provider 透传（路由 + `urllib` 调用 + 超时 + `healthz` 计数 + 1 测试）≈ 1 文件 120~180 行。
- **中**：要 provider 抽象（tavily/parallel 等）、key 读取、重试/限流/缓存、结果归一、错误码分类。
- **架构建议（优选）**：把 `websearch` 做成**核内工具**（`builtin_tools.py` 的 `TOOL_SPECS` + `dispatch_tool`），因为工具面本来就在核（白名单 `60`）；只有当"出网必须集中到桥"时才做桥代理。grep/glob 更无需桥代理——它们是本地工具，纯核侧。

## 8. 健康与计数

- `/healthz` 组装：`_handle_healthz`（`u0_http_bridge.py:7878-8001`）。
  - 基础：`pid/uptimeMs/version/startedAt/kernelChannel/kernelBaseUrl/kernelCheckedAtMs`（`7901-7909`）。
  - `bridgeCounters`：`payload["bridgeCounters"] = metrics.snapshot()`（`7911-7913`）。
  - `b7`（`7914-7923`）、`kernel_backend`/`kernel_timing`（`7924-7927`）、`anchorD2`（`7928-7955`）、`hsg`（`7956-7963`）、`prewarm`（`7964-7986`）、`governance`（`7987-8000`）。
- 计数器快照：`_BridgeServerMetrics.snapshot()`（`9311-9378`）；`mark_*` 方法区 `9137-9188`；字段初始化 `9030-9046`。
- **新增"搜索调用/失败/延迟"建议**：两条路都 add-only，且不破坏消费方（docstring 明说全为 dict/status 宽容消费，`7892-7897`）：
  - 计数入 `snapshot()`（如 `searchCalls/searchFailures/searchLatencyMsP95`）+ `mark_search_*`；
  - 或 `/healthz` 顶层加 `search` 块（仿 `b7` `7914-7923` / `governance` `7990-8000`）。
  - 推荐：计数放 `bridgeCounters`（若真有桥侧调用）；若搜索全在核侧，则计数应进核 `/healthz`，桥无需加。

## 9. 测试面

可复用范式与文件（均在 `modules/模块0_核适配层/`）：

| 测试文件 | 覆盖 | 可复用点 |
|---|---|---|
| `test_f37_w1_d2_prokaryon_tool.py` | **真实 prokaryon `tool.call`/`tool.result` 形状 + 配对** | fixture `_tool_call`/`_tool_result`（`110-144`，含 `arguments`/`content`）；两跑制 red/green（`101-107`）。→ 新增工具映射测试的最佳样板 |
| `test_u0_terminal_mapping.py` | `_map_v1_event` / terminal | 直调 `kernel._map_v1_event`（`132`）；V1 映射断言范式 |
| `test_u0.py` | `sse_mapper` 工具映射（legacy） | `mapper.map_to_text_stream_part`（`184, 254`） |
| `test_u0_http_bridge.py` | 桥端点 / SSE 透传 | `test_sse_transparent_relay_frames`（`369`）、`test_sse_global_transparent_passthrough`（`379`） |
| `test_u0_capability_exposure.py` | 工具暴露过滤 | gate 矩阵（`41-108`） |
| `test_u0_blackbox.py` | 路由冻结红线 | `test_existing_17_routes_frozen_verbatim`（`145-149`，总数 42） |
| `test_u0_bridge_standalone.py` | env 消毒 | `sanitize_bridge_env`（`128, 151`）与 `EUREKA_ISOLATION`（`173`） |

运行方式（仓库根，Python 直跑；本机 PowerShell 禁 `node.exe`，pytest 不涉及）：

```powershell
python -m pytest "modules/模块0_核适配层/test_f37_w1_d2_prokaryon_tool.py" -q
python -m pytest "modules/模块0_核适配层/test_u0_terminal_mapping.py" "modules/模块0_核适配层/test_u0_http_bridge.py" -q
```

> 注：仓库根无 `pytest.ini`（仅 `modules/模块i_EurekaProkaryon/pytest.ini`）；模块0 测试为 unittest 风格，pytest 可直接收集。正式取证须走 `test_reports/_harness/test_entry_adapter.py`（AGENTS §4.13）。

## 10. 桥层"必须改 / 可选改 / 无需改"清单

### 必须改（仅为"工具在 GUI 实时可见 + 参数可见"）
1. **加 durable 工具映射器**（`_DurableToolMapper`，仿 `_DurableTextMapper` `2989-3110`）：把 `tool.call` → `session.next.tool.called`，字段 `callID=tool_call_id`、`tool=name`、`input=json.loads(arguments)`；`tool.result` → `session.next.tool.success/failed`，`result=content`、`error=error_code`。调用点与文本映射并列（`8865-8866` 附近）。理由：GUI 只认 `session.next.tool.*`（`EurekaAgentService.ts:785-800`），当前 raw `tool.call` 被丢弃（`2103-2110`）。
2. **修历史投影参数丢失**：`_normalize_prokaryon_message`（`u0_kernel_adapter.py:2076-2100`）把 `payload.get("arguments")` 解析进 `state={"input": ...}`（结合 `tool_results` 的 `ok/content` 合成 `status/output`）。理由：readmodel tool_call 无 `state`（`projector.py:19, 982-983`），GUI 历史读 `state.input`（`2591-2594`）。

### 可选改（按方案取舍）
3. 若走"桥代理搜索"：在 `_BP2_NATIVE_ROUTES` 追加 `/api/search`（`6262-6282`）+ handler（`_read_json_body`/`_send_success`/`_send_error`）+ `healthz` 计数。工作量 S~M。
4. 若希望 TUI 显示参数：`event_adapter.rs:handle_tool`（`750-783`）增加 `arguments/input` 解析（非桥层，但属同一可见性链）。

### 无需改
5. **不需要为 grep/glob 改桥**：本地工具由核执行，桥是 name-agnostic 透传；改核 `builtin_tools.py:60/62-246/999-1000` 即可。
6. **不需要为新增工具名 bump 契约**：`execution_contract@0.md` 无工具名、`wire/MANIFEST.json` 只登记路由、pyi 未变。
7. **不需要改 `/healthz` 既有块**：新增计数为 add-only 可选。

## 11. 待主线程裁决的问题

1. **搜索能力的落点**：全放核（grep/glob 本地工具 + websearch 直连 provider），还是 websearch 走"核工具 → 桥 `/api/search` 代理"？（后者才动桥；`governance_submit` 已有现成范式。）
2. **工具可见性修复归属**：桥侧加 `_DurableToolMapper`（推荐，单点、GUI/TUI 共用），还是 GUI 侧补 `tool.call` 映射？（前者符合"桥接对外形状不变、TS 零改动"惯例。）
3. **历史投影参数修复**是否需要独立变更档（涉及"GUI 历史工具卡显示参数"的产品可见变化）？
4. **搜索 API key 的来源与注入**：新增专用 env（`EUREKA_SEARCH_*`）还是复用 provider 契约？（sanitize 不会剥，但需明确不落盘/不打印。）
5. **是否接受"桥代理搜索"带来的出网集中化**：桥将成为除核之外的第二出网点；需确认与 §4.16 资源/时间墙、并发（worker=24）约束的边界。
