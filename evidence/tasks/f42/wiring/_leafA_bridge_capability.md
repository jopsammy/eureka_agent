# f42 7A · 叶A（桥/核能力面）接线矩阵事实行

- 生成时间：2026-11-26（本机）
- 审计对象：Eureka U0 HTTP bridge（pid 28544，`127.0.0.1:8770`）+ EurekaProkaryon 执行面核（`127.0.0.1:23336`，由桥 `/healthz.kernelBaseUrl` 取得）
- 方式：只读代码 + 只读 GET 探针（未发任何 POST/PATCH/DELETE；未重启任何进程）
- 结论口径：`PASS/FAIL/BLOCKED/UNDECIDABLE` 不适用于本叶（本叶交付接线事实行）；探针状态用 `OK/MISSING/501/PARTIAL/UNPROBED`

> 探针目标会话：`ses_akgaeffhlqzhjeqxgyux6fez`（来自核 `GET /session`，state=terminal）

---

## 一、桥 `_ROUTES`（42 条，冻结表；`u0_http_bridge.py:5986-6099`）

> 依据：`_dispatch` 迭代 `self._ROUTES + self._BP2_NATIVE_ROUTES`（`u0_http_bridge.py:6327-6358`）；先匹配 method 再正则，未命中 → 404 `桥接未暴露端点`（`u0_http_bridge.py:6358`）。

| # | method | path（正则） | handler | file:line |
|---|---|---|---|---|
| 1 | POST | `^/api/session$` | `_handle_create_session` | u0_http_bridge.py:5987 |
| 2 | POST | `^/api/session/(?P<sid>[^/]+)/prompt$` | `_handle_send_prompt` | u0_http_bridge.py:5988 |
| 3 | POST | `^/api/session/(?P<sid>[^/]+)/interrupt$` | `_handle_interrupt_session` | u0_http_bridge.py:5989 |
| 4 | GET | `^/api/session/(?P<sid>[^/]+)/message$` | `_handle_fetch_session_messages` | u0_http_bridge.py:5990 |
| 5 | POST | `^/api/session/(?P<sid>[^/]+)/permission/(?P<rid>[^/]+)/reply$` | `_handle_reply_permission` | u0_http_bridge.py:5992 |
| 6 | POST | `^/api/session/(?P<sid>[^/]+)/question/(?P<rid>[^/]+)/reply$` | `_handle_reply_question` | u0_http_bridge.py:5997 |
| 7 | GET | `^/api/event$` | `_handle_sse` | u0_http_bridge.py:6001 |
| 8 | GET | `^/api/governance/cross-section$` | `_handle_cross_section` | u0_http_bridge.py:6003 |
| 9 | POST | `^/api/governance/reconcile$` | `_handle_reconcile` | u0_http_bridge.py:6004 |
| 10 | GET | `^/api/governance/checkpoint$` | `_handle_checkpoint` | u0_http_bridge.py:6005 |
| 11 | POST | `^/api/governance/submit$` | `_handle_governance_submit` | u0_http_bridge.py:6007 |
| 12 | POST | `^/api/governance/submission/(?P<sid>[^/]+)/reply$` | `_handle_submission_reply` | u0_http_bridge.py:6009 |
| 13 | GET | `^/api/governance/submission/(?P<sid>[^/]+)/status$` | `_handle_submission_status` | u0_http_bridge.py:6014 |
| 14 | GET | `^/api/governance/child/(?P<sid>[^/]+)/status$` | `_handle_child_submission_status` | u0_http_bridge.py:6020 |
| 15 | POST | `^/api/governance/child/(?P<sid>[^/]+)/interrupt$` | `_handle_child_interrupt` | u0_http_bridge.py:6026 |
| 16 | GET | `^/api/governance/session/(?P<sid>[^/]+)/submissions$` | `_handle_session_submissions` | u0_http_bridge.py:6032 |
| 17 | POST | `^/api/governance/submission/(?P<sid>[^/]+)/execution$` | `_handle_submission_execution` | u0_http_bridge.py:6037 |
| 18 | GET | `^/healthz$` | `_handle_healthz` | u0_http_bridge.py:6043 |
| 19 | GET | `^/api/blackbox/units$` | `_handle_blackbox_units` | u0_http_bridge.py:6044 |
| 20 | GET | `^/api/blackbox/ledger-tail$` | `_handle_blackbox_ledger_tail` | u0_http_bridge.py:6045 |
| 21 | GET | `^/api/blackbox/pending$` | `_handle_blackbox_pending` | u0_http_bridge.py:6046 |
| 22 | POST | `^/api/blackbox/units/touch$` | `_handle_blackbox_units_touch` | u0_http_bridge.py:6049 |
| 23 | GET | `^/api/session/status$` | `_handle_session_status` | u0_http_bridge.py:6052 |
| 24 | POST | `^/api/session/(?P<sid>[^/]+)/question/(?P<rid>[^/]+)/reject$` | `_handle_reject_question` | u0_http_bridge.py:6056 |
| 25 | POST | `^/api/governance/mode$` | `_handle_apply_mode` | u0_http_bridge.py:6062 |
| 26 | GET | `^/api/governance/mode$` | `_handle_get_mode` | u0_http_bridge.py:6063 |
| 27 | GET | `^/api/madoka/state$` | `_handle_get_madoka_state` | u0_http_bridge.py:6065 |
| 28 | POST | `^/api/madoka/state$` | `_handle_set_madoka_state` | u0_http_bridge.py:6066 |
| 29 | POST | `^/api/session/(?P<sid>[^/]+)/revert$` | `_handle_session_revert` | u0_http_bridge.py:6068 |
| 30 | POST | `^/api/session/(?P<sid>[^/]+)/unrevert$` | `_handle_session_unrevert` | u0_http_bridge.py:6069 |
| 31 | POST | `^/api/session/(?P<sid>[^/]+)/summarize$` | `_handle_session_summarize` | u0_http_bridge.py:6070 |
| 32 | POST | `^/api/session/(?P<sid>[^/]+)/fork$` | `_handle_session_fork` | u0_http_bridge.py:6071 |
| 33 | PATCH | `^/api/session/(?P<sid>[^/]+)$` | `_handle_session_title_update` | u0_http_bridge.py:6072 |
| 34 | DELETE | `^/api/session/(?P<sid>[^/]+)$` | `_handle_session_delete` | u0_http_bridge.py:6073 |
| 35 | DELETE | `^/api/session/(?P<sid>[^/]+)/message/(?P<mid>[^/]+)$` | `_handle_message_delete` | u0_http_bridge.py:6075 |
| 36 | DELETE | `^/api/session/(?P<sid>[^/]+)/message/(?P<mid>[^/]+)/part/(?P<pid>[^/]+)$` | `_handle_part_delete` | u0_http_bridge.py:6080 |
| 37 | PATCH | `^/api/session/(?P<sid>[^/]+)/message/(?P<mid>[^/]+)/part/(?P<pid>[^/]+)$` | `_handle_part_update` | u0_http_bridge.py:6085 |
| 38 | GET | `^/api/hsg/signal/latest$` | `_handle_hsg_signal_latest` | u0_http_bridge.py:6090 |
| 39 | GET | `^/api/hsg/signal/log$` | `_handle_hsg_signal_log` | u0_http_bridge.py:6091 |
| 40 | GET | `^/api/hsg/header/context$` | `_handle_hsg_header_context` | u0_http_bridge.py:6093 |
| 41 | GET | `^/api/capability/semantics$` | `_handle_capability_semantics` | u0_http_bridge.py:6095 |
| 42 | POST | `^/api/u6/signal$` | `_handle_u6_signal` | u0_http_bridge.py:6098 |

**桥路由总数 = 42。**

## 二、桥 `_BP2_NATIVE_ROUTES`（11 条，add-only 独立表；`u0_http_bridge.py:6110-6127`）

| # | method | path（正则） | handler | file:line |
|---|---|---|---|---|
| 1 | GET | `^/api/session/(?P<sid>[^/]+)/state$` | `_handle_native_session_state` | u0_http_bridge.py:6111 |
| 2 | GET | `^/api/session/active$` | `_handle_native_active_sessions` | u0_http_bridge.py:6112 |
| 3 | POST | `^/api/session/(?P<sid>[^/]+)/undo$` | `_handle_session_undo` | u0_http_bridge.py:6113 |
| 4 | POST | `^/api/session/(?P<sid>[^/]+)/recovery$` | `_handle_session_recovery` | u0_http_bridge.py:6114 |
| 5 | GET | `^/api/idempotency$` | `_handle_idempotency` | u0_http_bridge.py:6115 |
| 6 | GET | `^/api/capability/ledger$` | `_handle_idempotency`（alias） | u0_http_bridge.py:6116 |
| 7 | GET | `^/api/session/(?P<sid>[^/]+)/children$` | `_handle_session_children` | u0_http_bridge.py:6117 |
| 8 | GET | `^/api/hsg/anchor$` | `_handle_hsg_anchor` | u0_http_bridge.py:6118 |
| 9 | GET | `^/api/hsg/injection/segment$` | `_handle_hsg_injection_segment` | u0_http_bridge.py:6122 |
| 10 | GET | `^/api/hsg/snapshot$` | `_handle_hsg_snapshot` | u0_http_bridge.py:6125 |
| 11 | GET | `^/api/hsg/pending$` | `_handle_hsg_pending` | u0_http_bridge.py:6126 |

**BP2 总数 = 11；桥总路由条目 = 42 + 11 = 53。**

> 旁证（静态不一致，非本叶结论）：`test_u0_gb2_endpoints.py:371` 仍断言 `len(_BP2_NATIVE_ROUTES)==8`（2 既有 + 6 新增），而当前为 11（f37 W1-C4/C11 追加 3 条）。该测试与现表不同步，归属方需核对。
>
> 注：`_handle_native_session_messages`（u0_http_bridge.py:7313）**不是独立路由**，仅由 `_handle_fetch_session_messages` 在 `?after_seq`/`?limit` 时转入（u0_http_bridge.py:7140-7142）。

---

## 三、Prokaryon `session/http_api.py` 全路由（25 个分支）

> `_dispatch` 见 `http_api.py:569-737`；正则表见 `http_api.py:22-32`。尾部未知路径 → `EUREKA_SESSION_NOT_FOUND` 404（`http_api.py:722`）。

| # | method | path | 行为 | file:line |
|---|---|---|---|---|
| 1 | GET | `/api/health` | 就绪探针（healthy 布尔投影；未就绪 503） | http_api.py:578-580 |
| 2 | GET（实际未限定方法） | `/healthz` | `service.healthz()`；未就绪 503 | http_api.py:581-583 |
| 3 | POST | `/permission/(?P<rid>[^/]+)/reply` | **501 fail-closed**（`EUREKA_CAPABILITY_MISSING`，prokaryon 无 permission 实现） | http_api.py:586-588, 838-848 |
| 4 | POST | `/question/(?P<rid>[^/]+)/reply` | **501 fail-closed**（prokaryon 无 question 实现） | http_api.py:589-591, 838-848 |
| 5 | GET | `/settings` | `settings_service().get()` | http_api.py:594-596 |
| 6 | PUT | `/settings` | `settings_service().put()` | http_api.py:597-599 |
| 7 | GET | `/telemetry` | `settings_service().telemetry()` | http_api.py:600-602 |
| 8 | POST | `/session` | `create_session`（model 投影） | http_api.py:607-611 |
| 9 | POST | `/session/adopt` | `adopt_session`；未启用 404 | http_api.py:612-618 |
| 10 | POST | `/session/{sid}/prompt` | `service.prompt` | http_api.py:619-623 |
| 11 | POST | `/session/{sid}/prompt_async` | opencode 别名 → prompt；成功 204 | http_api.py:625-633 |
| 12 | POST | `/session/{sid}/interrupt` | `service.interrupt` | http_api.py:634-639 |
| 13 | POST | `/session/{sid}/terminate` | durable V2 终止；分片服务无能力 → 501 | http_api.py:642-650 |
| 14 | POST | `/session/{sid}/abort` | opencode 别名 → interrupt；返回 success/affectedSessionIds | http_api.py:652-666 |
| 15 | GET | `/session/{sid}/state` | `service.state(sid)` | http_api.py:667-670 |
| 16 | GET | `/session/status` | opencode 别名 busy 集合（必须早于 `/session/{id}`） | http_api.py:672-674 |
| 17 | GET | `/session/{sid}` | opencode 别名：state 投影 + 补 id；不存在 404 | http_api.py:675-683 |
| 18 | GET | `/session/{sid}/message` | `service.messages(after_seq,limit)` → `{session_id,messages,next_cursor}` | http_api.py:684-689 |
| 19 | GET | `/session` | `list_sessions(cursor,limit,state[,start])` → `{sessions,next_cursor}` | http_api.py:690-707 |
| 20 | GET | `/api/event` | SSE（durable envelope；per-session / aggregate 游标） | http_api.py:708-710, 889+ |
| 21 | GET | `/event` | SSE opencode 兼容 envelope `{id,type,properties}` | http_api.py:711-714 |
| 22 | GET | `/aep/leases` | AEP 管理面（`aep_control` 启用才可达） | http_api.py:716-720, 852-856 |
| 23 | GET | `/aep/scale-events` | AEP 扩缩事件 | http_api.py:857-859 |
| 24 | POST | `/aep/drain/{sid}` | AEP drain（202） | http_api.py:860-870 |
| 25 | POST | `/aep/shards/scale` | AEP 扩缩（202） | http_api.py:871-885 |

> `CAPABILITY_MISSING_CODE = "EUREKA_CAPABILITY_MISSING"`（http_api.py:174）。`/terminate` 的 501 走同一 `_handle_capability_missing`（http_api.py:642-647）。
>
> 事件类型常量仅：`session.created / session.state_changed / message.created / part.created / part.updated / session.terminal / message.user / message.assistant / part.text / part.text.delta / part.text.started / part.text.ended / tool.call / tool.result`（`readmodel/projector.py:101-117`）。**无 permission / question 事件类型。**

---

## 四、只读探针结果

桥健康自报：`pid=28544`、`kernelChannel=up`、`kernelBaseUrl=http://127.0.0.1:23336`（`/healthz` 200）。

### 4.1 必测端点（15 条）

| method path | 状态码 | 响应片段（≤300 字） | 定性 | 证据 file:line |
|---|---|---|---|---|
| GET `/healthz`（桥） | 200 | `{"data":{"pid":28544,"version":"EurekaU0Bridge/1.0","kernelChannel":"up","kernelBaseUrl":"http://127.0.0.1:23336",...}}` | OK | u0_http_bridge.py:7639 |
| GET `/api/capability/semantics` | 200 | `{"data":{"schemaVersion":"1.0.0","semanticVersion":"1.1.0","keySource":"模块3_控制面闸门.capability_keys.idempotency_key","count":12,...}}` | OK | u0_http_bridge.py:7853 |
| GET `/api/session/status` | 200 | `{"data":[]}`（当前无 busy） | OK | u0_http_bridge.py:6397 |
| GET `/api/session/active` | 200 | `{"data":{"session_ids":[],"observed_at_ms":1795752397175,"source":"kernel","stale":false}}` | OK | u0_http_bridge.py:7241 |
| GET `/api/session/{sid}/message` | 200 | `{"data":[{"id":"msg_...","type":"assistant","time":{"created":...},"content":[{"type":"text","text":"...","id":"prt_...","messageID":"msg_..."}],"seq":3,"role":"assistant"},...]}` | OK | u0_http_bridge.py:7126 |
| GET `/api/session/{sid}/message?after_seq=-1&limit=5` | 200 | `{"data":{"session_id":"ses_akga...","messages":[{"message_id":"msg_...","role":"assistant","seq":3,"created_at_ms":...,"parts":[{"part_id":"prt_...","type":"text","data":{...}}]}],"next_cursor":null}}` | OK | u0_http_bridge.py:7313 |
| GET `/api/session/{sid}/children` | 200 | `{"data":{"session_id":"ses_akga...","children":[],"count":0,"target_found":true,"truncated":false,"source":"kernel:/session"}}` | OK | u0_http_bridge.py:7277 |
| GET `/api/session/{sid}/state` | 200 | `{"data":{"schema_version":"1.0.0","session_id":"ses_akga...","state_seq":2,"state":"terminal","terminal":{"status":"completed",...},"terminal_confirmed":true,...}}` | OK | u0_http_bridge.py:7186 |
| GET `/api/session`（桥） | 404 | `{"error":{"name":"ValueError","message":"桥接未暴露端点: GET /api/session"}}` | **MISSING** | u0_http_bridge.py:5987（仅 POST）, 6358 |
| GET `/session`（桥） | 404 | `{"error":{"name":"ValueError","message":"桥接未暴露端点: GET /session"}}` | **MISSING** | u0_http_bridge.py:6358 |
| GET `/healthz`（核） | 200 | `{"ok":true,"role":"executor","instance_id":"inst-18600","pid":18600,"ready":true,...}` | OK | http_api.py:581 |
| GET `/session`（核） | 200 | `{"sessions":[{"session_id":"ses_akga...","state":"terminal","version":2,"seq":5,"created_at_ms":...,"updated_at_ms":...,"agent":"eureka","executor_shard_id":"shard-1","terminal_reason":"completed","title":null,"parentID":null,"metadata":null}],"next_cursor":null}` | OK | http_api.py:690 |
| GET `/session/status`（核） | 200 | `{"ses_akga...":{"type":"idle"},"ses_xu24...":{"type":"idle"}}` | OK | http_api.py:672 |
| GET `/session/{sid}`（核） | 200 | `{"session_id":"ses_akga...","state":"terminal","version":2,"seq":5,"fencing_token":2,"executor_pid":33704,"terminal_reason":"completed","terminal_event_id":"evt_...",...}` | OK | http_api.py:675 |
| GET `/session/{sid}/message`（核） | 200 | `{"session_id":"ses_akga...","messages":[{"message_id":"msg_...","role":"assistant","seq":3,"created_at_ms":...,"parts":[{"part_id":"prt_...","type":"text","data":{...}}]}],"next_cursor":null}` | OK | http_api.py:684 |
| GET `/session/{sid}/state`（核） | 200 | 同 `/session/{sid}` + `"run_start_seq":...` | OK | http_api.py:667 |

**必测 15 条：OK 13 / MISSING 2 / 501 0（POST 禁打）/ PARTIAL 0 / UNPROBED 0。**

### 4.2 补充观测

| method path | 状态码 | 响应片段 | 定性 | 证据 |
|---|---|---|---|---|
| GET `/api/governance/mode` | 200 | `{"data":{"mode":"...","tier":"sage","active":true,"ec7_enabled":true,"madoka_enabled":true,...}}` | OK | u0_http_bridge.py:6674 |
| GET `/api/madoka/state` | 200 | `{"data":{"enabled":true,"mode":"eureka","phase":"eureka","revision":156,...}}` | OK | u0_http_bridge.py:6712 |
| GET `/api/hsg/signal/latest` | 200 | `{"data":{"session_id":"","card":null}}` | OK | u0_http_bridge.py:7779 |
| GET `/api/capability/ledger?limit=5` | 200 | `{"data":{"ledger_path":"...capability_ledger.jsonl","count":5,"rows":[...]}}` | OK | u0_http_bridge.py:7857 |
| GET `/api/event`（桥，6s SSE 采样） | 200 | 事件类型：`session.status`×92、`session.idle`×89、`session.created`×2、`message.user`×3、`message.assistant`×3、`part.text`×3、`session.next.text.started/delta/ended`、`server.connected`×1 | OK | u0_http_bridge.py:8010 |
| GET `/api/event`（核直连，6s 采样） | — | `OSError`（连接/读取中断），未取得核侧样本 | **PARTIAL/当前不可判定** | http_api.py:708 |

### 4.3 模型 / agent / provider 枚举面（18 条，全部 404）

- 核：`GET /config`、`/app`、`/models`、`/model`、`/provider`、`/agents`、`/api/config`、`/api/models`、`/api/agents` → 全部 **404** `{"code":"EUREKA_SESSION_NOT_FOUND","message":"未知路径..."}`（http_api.py:722）。
- 桥：同 9 条 → 全部 **404** `桥接未暴露端点`（u0_http_bridge.py:6358）。

---

## 五、permission / question 真实链路追查

### 5.1 谁产生 `permission.asked` / `question.asked`？

- **Prokaryon 不产生**：事件类型常量全集见 `readmodel/projector.py:101-117`，无 permission/question；`session/http_api.py` 对 reply 别名直接 501（`http_api.py:584-591, 838-848`）。全模块 grep `permission.asked|question.asked` 无生产点（仅 http_api 的 501 分支与 wire 测试断言路径存在）。
- **桥侧期待核产生**：U0 事件映射 `_map_permission_asked`（`u0_kernel_adapter.py:2725-2750`，V1 `permission.asked` → `permission.v2.asked`，调用点 `u0_kernel_adapter.py:3362`）；U0 治理消费者 `_handle_permission_asked`（`u0_governance_consumer.py:1502-1554`）据此触发 U3 求值并投递 `question_card(source=permission_ask)`。
- **结论**：在当前桥→Prokaryon 接线中，**`permission.asked` / `question.asked` 的生产者为空**（核缺）→ U0 的 EC-7 permission 触发链永不进入。桥的 reply 端点（`u0_http_bridge.py:6482/6529/6552`）本身存在且会向适配器发 reply，但没有对应的 ask 事件可回。

### 5.2 U1 / U6 是否生成 permission/question？

- U1（`模块1_治理事件日志`）：**不生成** `permission.asked`/`question.asked`；它承载的是裁决落账 `event_type=permission_裁决`（`u3_control_plane_gate.py:702-755`）。
- U6（`模块6_人机信号网关`）：**不生成**这两种事件；它生成 UI 信号 `question_card/awaiting_human/notification/governance_status`（`u6_human_signal_gateway.py:57-67`），其中 `question_card.source ∈ {governance_submission, permission_ask}`（`u6_human_signal_gateway.py:70-75, 444-496`）。

### 5.3 桥 SSE 是否转发？TUI `event_adapter` 消费什么？

- 桥 SSE 转发核事件原样（`u0_http_bridge.py:8010-8037`）；另注入 U6 信号帧：`{"type":"u6_signal.v2.published","id":<signal_id>,"data":<UiSignal>}`（`u0_http_bridge.py:3402-3406`）。
- TUI `event_adapter.rs` 的 permission/question 分支靠 **类型字符串子串**：`if tl.contains("permission") || tl.contains("question")` → `update_pending`（`event_adapter.rs:142-146, 460-493`）。它消费的事件名形如 `permission.*` / `question.*`（`request_id` 取 `requestID/request_id/permissionID/questionID/id`）。
- **`u6_signal.v2.published` 不匹配上述分支**（小写后不含 permission/question）→ 落到 `adapt_value` 兜底，仅显示 `[u6_signal.v2.published]` 文本（`event_adapter.rs:504-544`），**不会**设置 `PendingDecision`。TUI 全源码也无 `u6_signal` / `question_card` / `governance` 处理（grep 仅 `modal.rs:317` 注释）。

### 5.4 prokaryon 是否 fail-closed 501？

- 是。`POST /permission/{rid}/reply` → 501 `EUREKA_CAPABILITY_MISSING`（`http_api.py:586-588, 838-848`）；`POST /question/{rid}/reply` 同（`http_api.py:589-591`）；`POST /session/{sid}/terminate` 能力缺失同样 501（`http_api.py:642-647`）。

---

## 六、`governance/submit` + `question_card` 是否构成替代路径

**能（传输层）/ 不能（TUI 裁决面）——缺两件。**

- 传输层成立：`POST /api/governance/submit`（`u0_http_bridge.py:6007, 7418`）→ `governance_submit` → `_publish_question_card_signal(..., "governance_submission", ...)`（`u0_governance_consumer.py:1804-1810`）→ U6 `publish` → 桥 `_u6_delivery_channel`（`u0_http_bridge.py:3379-3414`）→ SSE `u6_signal.v2.published`。人类侧回执走 `POST /api/governance/submission/{sid}/reply`（`u0_http_bridge.py:6009, 7507`）。
- 但它**不是核 permission/question 的等价替代**：
  1. **语义不同**：它按 `submission_id` 走治理上交（Geass/Homura/GN-004/advisory），不是核 `permission`/`question` 的 `request_id` 三值 reply（`once/always/reject`）。
  2. **TUI 缺事件映射**：`u6_signal.v2.published` 不进 `PendingDecision`（见 §5.3）。
  3. **TUI 缺回执传输**：TUI `client.rs` 只有 `reply_permission`/`reply_question`（`client.rs:156-188`），没有 `/api/governance/submission/.../reply`。
  4. **permission_ask 分形也依赖核 producer**：该分形由 `_handle_permission_asked` 触发（`u0_governance_consumer.py:1502-1546`），而核不产 `permission.asked`（§5.1）→ 该分支在当前接线同样为空。
- 缺什么（补齐清单）：① TUI 识别 `u6_signal.v2.published` → `signal_type=question_card`（读 `data.payload.source/request_id/submission_id/question`）并映射到 `PendingDecision`；② TUI 增加 governance submission 回执传输（或把 permission_ask 卡按 `request_id` 路由到既有 `reply_permission`）；③ 若要核级 permission 拦截，需要核侧 permission.asked 生产者（当前 prokaryon 无）。

---

## 七、会话列表结论

| 面 | 结论 | 证据 |
|---|---|---|
| 桥 `GET /api/session` | **无**（只有 `POST /api/session`）；404 | u0_http_bridge.py:5987（POST）/ 6358（404） |
| 桥 `GET /session` | **无**；404 | u0_http_bridge.py:6358 |
| 核 `GET /session` | **有**；200 `{sessions:[...], next_cursor}` | http_api.py:690-707 |
| 核列表字段 | `session_id, state, version, seq, created_at_ms, updated_at_ms, agent, executor_shard_id, terminal_reason, title, parentID, metadata` | 实测响应（同 §4.1）；`http_api.py:690` |
| 桥设计注 | `_BP2_NATIVE_ROUTES` 注释明确「list 直连核（GET /api/session 由 U0 消费者使用），本桥不为 list 新增路由」 | u0_http_bridge.py:6109 |
| TUI 现状 | `list_sessions()` 先 `GET /api/session` 再回落 `GET /session`（`client.rs:198-204`）；两者在默认桥 base 上均 404 → TUI 会话列表无数据源。`parse_sessions` 可解析 `id/sessionID/session_id`（`client.rs:401`），核字段 `session_id` 兼容。 | client.rs:198-204, 401 |

---

## 八、历史水合：`/api/session/{sid}/message` 结构与 TUI 渲染充分性

- 桥 legacy 无参路径：`{"data":[{id,type,time,content,seq,role}]}`；`content` 为 opencode 形状 part 数组（`text/reasoning/tool/step-start/step-finish`），由 `_project_message` 投影（`u0_kernel_adapter.py:1881-1987`）与 `_normalize_prokaryon_message`（`u0_kernel_adapter.py:2009-2098`，覆盖 `text/reasoning/tool_call/tool_result→tool/step-*`，未知类型丢弃）。
- 桥 native 带参路径：`{"data":{session_id,messages,next_cursor}}`；part 为 `{part_id,type,data}`（实测）。
- 核原面：`{session_id,messages:[{message_id,role,seq,created_at_ms,parts:[{part_id,type,data}]}],next_cursor}`（实测）。
- TUI 渲染模型 `PartKind` 为 Assistant/Reasoning/Tool（`event_adapter.rs:736-787` 等）。**结论：结构足够覆盖 TUI 的 text/reasoning/tool 渲染**；但 TUI 当前**未调用历史水合**（`client.rs` 无 `/message` 调用），历史仅靠 SSE 实时流累积。

---

## 九、models / agents / provider 数据源结论

- **桥与核均无模型/agent/provider 枚举端点**：`/config`、`/app`、`/models`、`/model`、`/provider`、`/agents`、`/api/*` 全部 404（§4.3）。
- 核 `/settings` 仅分片运行配置（`config` = `mode/min_shards/max_shards/target_sessions_per_shard/high_watermark/low_watermark/cooldown_ms/avail_floor_mb/mem_watermark_mb/n_shards`）+ `telemetry`；**无 provider/model 列表**。
- 模型只作为**输入**：创建会话 body 的 `model` 经 `_project_model_body` 由 opencode `{providerID,id}` 投影为 `{provider,model_id}`（`http_api.py:100-126`）；桥 `POST /api/session` 透传 `id/agent/model`（`u0_http_bridge.py:6374-6395`）。`agent` 为 prompt/session 输入透传（`http_api.py:84-86`）。
- TUI：创建会话硬编码 `agent:"eureka"`（`client.rs:140`）；模型仅从事件 `modelID/model` 显示（`event_adapter.rs:291-292`）；无模型/agent 选择器数据源。
- **当前不可判定**：provider 实际可用清单是否由外部配置（非 HTTP 面）注入，本叶只读到 `/settings` 分片配置，未发现读取入口；取证路径 = `modules/模块i_EurekaProkaryon/session/model_runner.py` 的 `_load_provider_contract`（model_runner.py:249）+ 部署配置。

---

## 十、未闭合 / 当前不可判定

1. **核 `/api/event` 直连采样失败（PARTIAL）**：6s 连接/读取 `OSError`，未取得核侧事件样本；桥侧同源流已 OK。需要时可改用核 `/event`（compat）或延长连接重采。
2. **所有写方法端点未探针**（POST/PATCH/DELETE）：按约束禁打，矩阵中记 `UNPROBED`；行为仅由代码静态核对（含 501 分支）。
3. **TUI 对 `u6_signal.v2.published` 的消费缺失**是代码级结论（`event_adapter.rs` 无匹配分支），未做真实 UI 注入验证；取证路径 = 以 `POST /api/u6/signal`（白名单仅 notification/root_pacing）或 governance_submit 触发 question_card 后观察 TUI transcript。
4. **`test_u0_gb2_endpoints.py:371` 的 BP2=8 断言与当前 11 条不同步**（旁证，非本叶闭合范围）。

---

## 十一、证据文件

- 机读矩阵：`test_reports/f42/wiring/_leafA_rows.json`（89 行：bridge 55 / prokaryon 25 / kernel 9；OK 21 / MISSING 11 / PARTIAL 1 / UNPROBED 56）
- 本文件：`test_reports/f42/wiring/_leafA_bridge_capability.md`
