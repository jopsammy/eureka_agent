# F701-wiring · P1（prokaryon opencode 兼容别名层）证据报告

> 日期：2026-11-13 · 范围：只改 `modules/模块i_EurekaProkaryon/session/**`；未改 U0/cherry/public；
> 未用 git；未触碰 23333 / 共享核 4096 / 共享桥 8770 / `r12_equiv3/**` / F701 冻结区。

## 1. 改动文件 / 行数

| 文件 | 变化 | 行数 |
|---|---|---|
| `modules/模块i_EurekaProkaryon/session/http_api.py` | 新增 opencode 兼容别名层（正则/映射/handler/SSE compat 分支） | 378 → 611（净 +233；既有非 compat 分支语义不变） |
| `modules/模块i_EurekaProkaryon/session/test_compat_opencode.py` | 新增 HTTP 级用例（15 个） | +482 |
| `test_reports/f34/r13_5/wiring_fix/p1/restart_23336.py` | 精确 PID 重启 + 健康探针（证据工具） | +130 |
| `test_reports/f34/r13_5/wiring_fix/p1/probe_compat_live.py` | 23336 兼容面活测探针（P2/smoke 可复用） | +121 |

变更档：`.trae/documents/20261113_模块0_F701_P1_prokaryon兼容别名层.md`。

## 2. 别名 / 映射位置（file:line）

`modules/模块i_EurekaProkaryon/session/http_api.py`：

| 能力 | 位置 |
|---|---|
| 别名正则（prompt_async/abort/GET session/permission/question） | 19-23 |
| 事件类型映射表 `_OPENCODE_EVENT_TYPE_MAP` | 45-55 |
| `_opencode_prompt_payload`（parts→text，结构校验 400） | 58-84 |
| `_project_created_session`（`id` ← `session_id`） | 86-94 |
| `_opencode_session_status`（`{sid:{"type":busy\|idle}}`，翻页有界） | 96-121 |
| `_opencode_event_payload`（`{id,type,properties}` + `sessionID` 投影） | 123-137 |
| `CAPABILITY_MISSING_CODE` | 139 |
| `_send_empty(204)` | 263 |
| `GET /api/health` 路由 | 279-281 |
| `POST /permission/{rid}/reply` → 501 | 287-289 |
| `POST /question/{rid}/reply` → 501 | 290-292 |
| `POST /session` 响应 `id` 投影 | 313-316 |
| `POST /session/{id}/prompt_async` → prompt（204） | 324-334 |
| `POST /session/{id}/abort` → interrupt（200 `{success,...}`） | 340-357 |
| `GET /session/status`（先于 `/session/{id}`） | 360-363 |
| `GET /session/{id}` → state（补 `id`） | 364-373 |
| `GET /event` → SSE compat | 388-391 |
| `_handle_api_health` | 446-471 |
| `_handle_capability_missing`（501 + note_rejection） | 473-483 |
| `_serve_sse(..., opencode_compat=False)`：`server.connected` + compat 帧 | 524-574 |

## 3. 红先证（RED / GREEN 原文与 exit code）

- RED（改动前，`pytest_RED.log`，exit code **1**）：
  - `/api/health` → `404`（`EUREKA_SESSION_NOT_FOUND 未知路径: GET /api/health`），断言 `200` 失败；
  - `prompt_async` / `abort` / `GET /session/{id}` / `/session/status` / `/event` /
    `permission|question reply` → 全 `404`（同为「未知路径」）；
  - `POST /session` 响应无 `id`；
  - 原文尾行：`11 failed, 5 passed in 1.14s`。
  - 说明：RED 运行时用例集含一条重复用例（`test_create_session_response_has_opencode_id`，
    与 `test_get_session_alias_reads_state` 重复），GREEN 前已删除；就最终 15 用例而言，
    改动前等价为 **10 failed / 5 passed**（删掉的那条只是重复的 GET /session 断言）。
- GREEN（改动后，`pytest_GREEN.log`，exit code **0**）：
  `15 passed in 0.69s`。
- 判据非恒真自证（GREEN 内同样断言）：
  - `GET /session/{不存在 id}` = 404（存在性判据有区分力）；
  - `prompt_async` 空 parts / 非 text part = 400；未知会话 = 404；
  - 未知路径（含 `GET /permission/{rid}/reply`、`POST /permission/{rid}/reject`、`GET /api/nope`）= 404；
  - reply 端点 501（非 404/200），且 `note_rejection()` 恰好 +2。

## 4. pytest 原始 RC / 用例数

| 命令 | 结果 |
|---|---|
| `python -m pytest modules/模块i_EurekaProkaryon/session/test_compat_opencode.py -q`（RED） | RC=1 · 11 failed / 5 passed · 1.14s |
| 同上（GREEN） | RC=0 · **15 passed** · 0.69s |
| `python -m pytest modules/模块i_EurekaProkaryon/session -q`（全量回归，`pytest_session_full.log`） | RC=0 · **103 passed** · 12.86s · stderr 空 |

未改任何既有断言。

## 5. 23336 实例：新旧 pid 与实测

`prokaryon/pids.json`（pid 链：`30992 → 28120 → 43660`）：

- 任务开始时旧实例：**pid 30992**（`/api/health`=404，别名全 404；`/healthz`=200）。
- 第一次重启（default adaptive，起始 7 分片）→ pid 28120；随后按单分片口径再重启。
- **当前实例：pid 43660**（`EUREKA_AEP_MIN_SHARDS=1 / MAX_SHARDS=1`，单分片 pid 4160），
  启动日志：`[exec] listening http://127.0.0.1:23336 shards=1 state=ready`。
- 实测（`live_probe_after.json`）：
  - `GET /healthz` → **200**（`ok=true, ready=true, pid=43660`）
  - `GET /api/health` → **200**（`healthy=true`）
  - `POST /session` → 201/200（含 `id`）
  - `GET /session/{id}` → 200（`id == session_id`）
  - `GET /session/status` → 200 `{sid:{"type":"idle"}}`
  - `POST /session/{id}/abort` → 200 `{success:true,...}`
  - `POST /session/{missing}/prompt_async` → 404（body `session_id` 非空 = 路由已命中 service）
  - `POST /session/{id}/prompt_async`（空 parts）→ **400**
  - `POST /permission/{rid}/reply` / `POST /question/{rid}/reply` → **501** `EUREKA_CAPABILITY_MISSING`
  - `GET /event` → 200，首帧 `{"type":"server.connected","properties":{}}`
  - `GET /api/event` → 200（原生信封 `{event_id,aggregate_id,data,...}`，未改）
- 未在活实例发真实 prompt（分片默认 `EUREKA_MODEL_RUNNER=active`，会触发真实模型调用）；
  prompt_async 成功 204 的证据由 HTTP 级真实 app 用例（`test_prompt_async_alias_maps_parts_to_prompt`）承担。

## 6. 未完成 / 风险

1. **`GET /session/{id}/message` 形状仍不兼容（未在 P1 别名清单内）**：U0
   `fetch_session_messages` 先读 `GET /session/{id}/message` 且要求**数组** `Array({info, parts})`
   （`u0_kernel_adapter.py:1167-1177`），prokaryon 返回 `{session_id, messages, next_cursor}`（对象）
   → 走 legacy 回退 `GET /api/session/{id}/message` → prokaryon 404 → `KernelConnectionError`。
   **结论**：历史消息读取在 prokaryon 后端上会失败；建议后续叶/ P2 决定是否新增
   `message` 形状投影（`messages[] -> {info:{id,type,time,...}, parts}`），P1 未越界实现。
2. `/session/status`、`GET /session/{id}` 只认识**本进程内存**中的会话（Router `_meta`）；
   进程重启后 DB 中的旧会话不在状态表 → U0 现有语义视为非 busy（与既有语义一致），
   但 `GET /session/{id}` 会 404（旧会话需 `POST /session/adopt` 或重新创建）。
3. `session.terminal → session.idle` 是语义映射选择（properties 原样携带 `reason`）；
   未登记事件类型原样透传（未知不崩），属性只取 `data`、缺失为 `{}`，不伪造缺省。
4. `EUREKA_CAPABILITY_MISSING` 不在执行面 11 码闭集内（compat 层自有错误体，不经
   `ExecutionError`）；U0 侧需按 501 + 该 code 处理（P2 已在 `error_status` 加 501 分支）。
5. 重启过程中出现过一次「default adaptive 起始 7 分片」（pid 28120），已按单分片口径重启；
   当前实例 1 分片，符合本支线资源口径。
6. U0 切换 prokaryon 仍需 `EUREKA_KERNEL_BACKEND=prokaryon` + `EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336`
   （P2 承担，不在 P1 写面）。

## 7. U0 可达路径清单（供 P2 / smoke）

| 方法 | 路径 | 行为 |
|---|---|---|
| GET | `/api/health` | 200 `{healthy:true,...}`；未就绪 503 `{healthy:false,...}` |
| GET | `/healthz` | 200（既有行为逐字不变） |
| POST | `/session` | 201/200，响应含 `id`（= `session_id`） |
| GET | `/session/{id}` | 200（存在，含 `id` / `session_id` / `state`）；404（不存在） |
| GET | `/session/status` | 200 `{sessionID: {"type": "busy"\|"idle"}}`（U0 `type != idle` 即 busy） |
| POST | `/session/{id}/prompt_async` | 204（`{parts:[{type:"text",text}],agent?}`）；400 结构非法；404 会话不存在 |
| POST | `/session/{id}/abort` | 200 `{success:true,affectedSessionIds,targetSessionId,...}`；404 不存在 |
| GET | `/event` | SSE；首帧 `server.connected`；事件 `{id,type,properties}`（`session.terminal`→`session.idle`） |
| GET | `/api/event` | SSE 原生信封（未改，旧消费者继续可用） |
| POST | `/permission/{rid}/reply` | **501** `EUREKA_CAPABILITY_MISSING`（显式 fail-closed） |
| POST | `/question/{rid}/reply` | **501** `EUREKA_CAPABILITY_MISSING` |
| GET | `/session/{id}/message` | 既有原生对象形状（`{session_id,messages,next_cursor}`）—— **不是 U0 期望的数组**（见风险 1） |

## 附：证据文件

- `pytest_RED.log` / `pytest_GREEN.log` / `pytest_session_full.log`
- `live_probe_before.json`（旧码：`/api/health`=404、别名全 404）
- `live_probe_after.json`（新码：200/204/400/404/501 分档实测）
- `../prokaryon/pids.json`、`../prokaryon/server.log`
- `restart_23336.py` / `probe_compat_live.py`（可复用探针）

## 8. 续接收口（2026-11-13）：model 输入形状兼容

**问题**：cherry/U0 发 opencode Model.Ref `{id, providerID[, variant]}`，prokaryon
`execution.create_session`（`session/execution.py:196-203`）要求 `{provider, model_id}`
→ 只有 smoke 用原生形状才能建会话。

**改动**：

| 文件 | 变化 | 行数 |
|---|---|---|
| `http_api.py` | 新增 `_project_model_body`（96-124），应用于 `POST /session`（339-342）与 `POST /session/adopt`（344-349） | 611 → 643（+32） |
| `test_compat_opencode.py` | 追加 4 用例 + fake 记录 `created_models/adopted_models`（口径与真实校验一致） | 482 → 577 |

**映射规则**：原生 `{provider, model_id}`（均非空 str）→ 原样（含附加字段）；否则
opencode `{providerID, id}`（均非空 str）→ `{provider: providerID, model_id: id}`
（丢弃 variant）；两者都缺/类型非法 → 原样，由既有校验保持 400。

**红先证**：

- RED（改前，`pytest_model_RED.log`，RC=1）：`2 failed, 2 passed, 15 deselected`
  —— `POST /session` opencode 形状 → 400（`EUREKA_BAD_REQUEST model 缺失或类型错`）、
  adopt opencode 形状未被投影（捕获到 `{'id','providerID'}`）；原生/缺失守卫用例已通过。
- GREEN（改后，`pytest_model_GREEN.log`，RC=0）：`4 passed`。
- 全量：`pytest_session_full_after_model.log` → **RC=0 · 107 passed · 12.81s · stderr 空**。

**活测（同一实例、改前/改后对照）**：

- 改前实例（pid 15812，`live_probe_model_before.json`）：
  `POST /session (opencode model)` → **400**；`GET /session/{id}` → 404。
- 重启后（pid 18760，`live_probe_model_after.json`）：
  `POST /session (opencode model)` → **201**；`GET /session/{id}` → **200**；
  原生 `POST /session` 仍 **201**；`POST /session (bad model)` 仍 **400**；
  其余别名（status/abort/event/reply/prompt_async 校验）全部保持原结果。
- `/healthz` = 200、`/api/health` = 200（pid 18760，单分片 40444）。

**兼容性结论**：原生 `{provider, model_id}` **完全兼容、语义未变**（含附加字段逐字透传）；
opencode 形状由输入投影承接；两者都缺仍 400（未放宽）。

**pids.json**：`old_pid=15812`、`new_pid=18760`、`shard_pids=[40444]`，
`pid_chain` 记录 30992 → 28120 → 43660 → 15812 → 18760；`pid.txt`=18760。

**新增证据文件**：`pytest_model_RED.log`、`pytest_model_GREEN.log`、
`pytest_session_full_after_model.log`、`live_probe_model_before.json`、
`live_probe_model_after.json`。
