# f42 7A · 接线能力矩阵（CAPABILITY_MATRIX）

> 人读版。机读同源：`matrix.json`（同一 65 行）。探针口径 = 只读 GET；写方法一律 `UNPROBED`（代码级核对）。
> 生成：2026-11-27T12:16:50+08:00；活桥 `http://127.0.0.1:8770`（pid 28544）→ 核 `http://127.0.0.1:23336`。

## 〇、规模与判定值

| 指标 | 值 |
|---|---:|
| 矩阵行数（端点/事件/数据源） | 65 |
| OK | 25 |
| MISSING | 11 |
| 501（显式未实现） | 2 |
| PARTIAL | 1 |
| UNPROBED（写/未采样，代码级） | 26 |

路由总量：桥 `_ROUTES` **42** + `_BP2_NATIVE_ROUTES` **11** = **53**；Prokaryon `http_api.py` **25** 分支（含 2 个 501）。

**判定值（冻结，不加第五种）**：`OK` / `MISSING` / `501` / `PARTIAL` / `UNPROBED`（过程态，非产品 PASS/FAIL）。

**关键前置结论**：
- 桥**没有** `GET /api/session`（只有 `POST`）；核有 `GET /session`（200，含 `session_id/title/parentID/created_at_ms/...`）。
- `permission.asked` / `question.asked` **producer 在核侧缺失**（不是桥缺）：核事件常量无这两类，reply 别名 **501**。
- TUI 历史水合 `/message`、子会话 `/children`、中断 `/interrupt` **桥已有、TUI 未接**（TUI 侧缺口，非后端缺口）。
- `question_card` 已能经 `u6_signal.v2.published` 真实投递（source=`governance_submission`）；TUI **未消费**该帧。
- models/agents/provider/context/LSP/MCP/@补全 **桥与核均无端点**。

## A. 桥只读 GET（bridge）（27 行）

| 源 | 方法 | 路径 / 事件 | 状态 | 证据 file:line | TUI 消费者 | 关联用例 | 缺口 |
|---|---|---|---|---|---|---|---|
| bridge | GET | `/healthz` | **OK** | u0_http_bridge.py:6043<br>u0_http_bridge.py:7639 | bridge/client.rs:86 (connect(); runtime never calls connect) | — | connect() is dead code at runtime; connected derived from SSE 2xx only |
| bridge | GET | `/api/event` | **OK** | u0_http_bridge.py:6001<br>u0_http_bridge.py:8010 | bridge/client.rs:299 (SSE worker) | all streaming cases (ss.*, pr.*, cc.*) | — |
| bridge | GET | `/api/session/status` | **OK** | u0_http_bridge.py:6052<br>u0_http_bridge.py:6397 | — | busy-gate observational cases | Not consumed by TUI (TUI derives busy from SSE session.status) |
| bridge | GET | `/api/session/active` | **OK** | u0_http_bridge.py:6112<br>u0_http_bridge.py:7241 | — | — | Not consumed; returns empty unless kernel busy set non-empty |
| bridge | GET | `/api/session/{sid}/message` | **OK** | u0_http_bridge.py:5990<br>u0_http_bridge.py:7126<br>u0_http_bridge.py:7313 | MISSING (bridge/client.rs has no /message method; app.rs:646 clears only) | SS-013, SS-021, SS-022, SS-023 | TUI-side wiring gap: backend already returns text/reasoning/tool parts (legacy {data:[...]} and native {session_id,messages,next_cursor}) |
| bridge | GET | `/api/session/{sid}/children` | **OK** | u0_http_bridge.py:6117<br>u0_http_bridge.py:7277 | bridge/client.rs:194 defined, zero callers | CH-024, SS-001 | children endpoint exists but TUI builds tree from SSE session.created + list parent field |
| bridge | GET | `/api/session/{sid}/state` | **OK** | u0_http_bridge.py:6111<br>u0_http_bridge.py:7186 | — | — | Not consumed; optional for terminal/state badge |
| bridge | GET | `/api/capability/semantics` | **OK** | u0_http_bridge.py:6095<br>u0_http_bridge.py:7853 | — | — | — |
| bridge | GET | `/api/capability/ledger` | **OK** | u0_http_bridge.py:6116<br>u0_http_bridge.py:7857 | — | — | — |
| bridge | GET | `/api/idempotency` | **OK** | u0_http_bridge.py:6115 | — | — | — |
| bridge | GET | `/api/governance/mode` | **OK** | u0_http_bridge.py:6063<br>u0_http_bridge.py:6674 | MISSING (TUI mode label from local SurfaceMode::detect; app.rs ~265) | — | Mode/tier not read from bridge; label is local |
| bridge | GET | `/api/madoka/state` | **OK** | u0_http_bridge.py:6065<br>u0_http_bridge.py:6712 | — | — | — |
| bridge | GET | `/api/governance/submission/{sid}/status` | **UNPROBED** | u0_http_bridge.py:6014 | — | — | — |
| bridge | GET | `/api/governance/session/{sid}/submissions` | **UNPROBED** | u0_http_bridge.py:6032 | — | — | — |
| bridge | GET | `/api/governance/child/{sid}/status` | **UNPROBED** | u0_http_bridge.py:6020 | — | — | — |
| bridge | GET | `/api/governance/cross-section` | **UNPROBED** | u0_http_bridge.py:6003 | — | — | — |
| bridge | GET | `/api/governance/checkpoint` | **UNPROBED** | u0_http_bridge.py:6005 | — | — | — |
| bridge | GET | `/api/hsg/signal/latest` | **OK** | u0_http_bridge.py:6090<br>u0_http_bridge.py:7779 | — | — | No signal for empty session (card=null) |
| bridge | GET | `/api/hsg/signal/log` | **UNPROBED** | u0_http_bridge.py:6091 | — | — | — |
| bridge | GET | `/api/hsg/header/context` | **UNPROBED** | u0_http_bridge.py:6093 | — | — | — |
| bridge | GET | `/api/hsg/anchor` | **UNPROBED** | u0_http_bridge.py:6118 | — | — | — |
| bridge | GET | `/api/hsg/injection/segment` | **UNPROBED** | u0_http_bridge.py:6122 | — | — | 503 when index unavailable (explicit, not empty) |
| bridge | GET | `/api/hsg/snapshot` | **UNPROBED** | u0_http_bridge.py:6125 | — | — | — |
| bridge | GET | `/api/hsg/pending` | **UNPROBED** | u0_http_bridge.py:6126 | — | — | — |
| bridge | GET | `/api/blackbox/units` | **UNPROBED** | u0_http_bridge.py:6044 | — | — | — |
| bridge | GET | `/api/blackbox/ledger-tail` | **UNPROBED** | u0_http_bridge.py:6045 | — | — | — |
| bridge | GET | `/api/blackbox/pending` | **UNPROBED** | u0_http_bridge.py:6046 | — | — | — |

## B. 桥写 POST/PATCH/DELETE（bridge，消费相关）（9 行）

| 源 | 方法 | 路径 / 事件 | 状态 | 证据 file:line | TUI 消费者 | 关联用例 | 缺口 |
|---|---|---|---|---|---|---|---|
| bridge | POST | `/api/session` | **UNPROBED** | u0_http_bridge.py:5987<br>u0_http_bridge.py:6375 | bridge/client.rs:140 create_session | DG-098, PR-* new session | Code-verified; POST not probed by audit (write forbidden) |
| bridge | POST | `/api/session/{sid}/prompt` | **UNPROBED** | u0_http_bridge.py:5988<br>u0_http_bridge.py:6375 | bridge/client.rs:153 post_prompt | PR-* send, SS-* stream | — |
| bridge | POST | `/api/session/{sid}/permission/{rid}/reply` | **UNPROBED** | u0_http_bridge.py:5992<br>u0_http_bridge.py:7103<br>http_api.py:586-591 | bridge/client.rs:170 reply_permission | ss.phase2_permission_blocked, dg.permission_question_blocked | Bridge route exists and forwards; prokaryon producer+reply absent (501) -> no ask event to answer |
| bridge | POST | `/api/session/{sid}/question/{rid}/reply` | **UNPROBED** | u0_http_bridge.py:5997<br>u0_http_bridge.py:7103<br>http_api.py:586-591 | bridge/client.rs:184 reply_question | ss.phase2_question_blocked, dg.permission_question_blocked | Same as permission: bridge route exists, prokaryon producer+reply absent (501) |
| bridge | POST | `/api/session/{sid}/question/{rid}/reject` | **UNPROBED** | u0_http_bridge.py:6056 | — | — | TUI has no reject path (only reply) |
| bridge | POST | `/api/session/{sid}/interrupt` | **UNPROBED** | u0_http_bridge.py:5989<br>u0_http_bridge.py:7103 | MISSING (TUI interrupt is local-only: app.rs:473-489) | SS-043/044/045 | Bridge interrupt exists; TUI never sends it (local state machine only) |
| bridge | POST | `/api/governance/submit` | **UNPROBED** | u0_http_bridge.py:6007<br>u0_http_bridge.py:7418<br>u0_governance_consumer.py:1540-1565 | MISSING (TUI has no governance submit transport) | Q3 alternative | Real bridge path: submit -> question_card(u6_signal.v2.published) -> human decision -> submission reply. Eukaryon agent has builtin governance_submit tool (builtin_tools.py:163,908) |
| bridge | POST | `/api/governance/submission/{sid}/reply` | **UNPROBED** | u0_http_bridge.py:6009<br>u0_http_bridge.py:7507 | MISSING (TUI has no submission reply transport) | Q3 alternative | Reply body {decision:allow\|deny, rationale?, question_id?}; closes governance_submission question_card |
| bridge | POST | `/api/u6/signal` | **UNPROBED** | u0_http_bridge.py:6098<br>u0_http_bridge.py:7920 | MISSING | — | Whitelist only signal_type=notification + payload.kind=root_pacing; NOT usable to inject question_card |

## C. Prokaryon 核 HTTP（source=prokaryon）（11 行）

| 源 | 方法 | 路径 / 事件 | 状态 | 证据 file:line | TUI 消费者 | 关联用例 | 缺口 |
|---|---|---|---|---|---|---|---|
| prokaryon | GET | `/session` | **OK** | http_api.py:690-707 | bridge/client.rs:202 fallback list_sessions (unreachable: bridge base has no /session) | dg.sessions_list, DG-090, DG-092 | Kernel has list with title/parentID/created_at_ms, but bridge does not proxy it; TUI falls back to SSE index (only sessions seen this run) |
| prokaryon | GET | `/session/{sid}` | **OK** | http_api.py:675-683 | — | — | opencode alias -> state |
| prokaryon | GET | `/session/{sid}/message` | **OK** | http_api.py:684-689 | — | SS-013 | Returns {session_id,messages:[{message_id,role,seq,parts:[{part_id,type,data}]}],next_cursor} |
| prokaryon | GET | `/session/{sid}/state` | **OK** | http_api.py:667-670 | — | — | state + run_start_seq |
| prokaryon | GET | `/session/status` | **OK** | http_api.py:672-674 | — | — | busy set projection |
| prokaryon | GET | `/api/event` | **PARTIAL** | http_api.py:708-710 | — | — | Direct kernel SSE sample failed (OSError); same-source stream via bridge OK (bridge /api/event 200) |
| prokaryon | GET | `/event` | **UNPROBED** | http_api.py:711-714 | — | — | — |
| prokaryon | GET | `/settings` | **UNPROBED** | http_api.py:594-596 | — | — | Shard config + telemetry only; no provider/model catalogue |
| prokaryon | GET | `/telemetry` | **UNPROBED** | http_api.py:600-602 | — | — | No token/cost/context-limit fields |
| prokaryon | POST | `/permission/{rid}/reply` | **501** | http_api.py:586-588<br>http_api.py:838-848 | — | ss.phase2_permission_blocked | Explicit fail-closed EUREKA_CAPABILITY_MISSING (no silent 404/200) |
| prokaryon | POST | `/question/{rid}/reply` | **501** | http_api.py:589-591<br>http_api.py:838-848 | — | ss.phase2_question_blocked | Explicit fail-closed EUREKA_CAPABILITY_MISSING |

## D. SSE 事件（/api/event 帧）（9 行）

| 源 | 方法 | 路径 / 事件 | 状态 | 证据 file:line | TUI 消费者 | 关联用例 | 缺口 |
|---|---|---|---|---|---|---|---|
| sse | SSE | `session.status` | **OK** | bridge/event_adapter.rs:149-154,399-416 | bridge/event_adapter.rs:149 | SS-003, busy/idle/retry | — |
| sse | SSE | `session.created/updated/deleted` | **OK** | bridge/event_adapter.rs:90-99,418-458 | bridge/event_adapter.rs:90 | DG-090, cluster tree | — |
| sse | SSE | `message.assistant` | **OK** | bridge/event_adapter.rs:188-219 | bridge/event_adapter.rs:188 | SS-033, SV-006 | — |
| sse | SSE | `part.text / part.text.delta / session.next.text.delta` | **OK** | bridge/event_adapter.rs:230-311 | bridge/event_adapter.rs:230 | PR-*, SS-*, SV-018/019/020 | — |
| sse | SSE | `tool.*` | **OK** | bridge/event_adapter.rs:137-140,385-397 | bridge/event_adapter.rs:137 | SV-035, tool render | — |
| sse | SSE | `error (*error*)` | **OK** | bridge/event_adapter.rs:157-166 | bridge/event_adapter.rs:157 | SV-016, DG-070 | — |
| sse | SSE | `permission.*` | **MISSING** | event_adapter.rs:143-146,461-493<br>readmodel/projector.py:101-117 | bridge/event_adapter.rs:461 | SS-053, ss.phase2_permission_blocked | TUI consumer ready; no producer (prokaryon event constants have no permission) |
| sse | SSE | `question.*` | **MISSING** | event_adapter.rs:143-146,461-493<br>readmodel/projector.py:101-117 | bridge/event_adapter.rs:461 | SS-055, ss.phase2_question_blocked | TUI consumer ready; no producer |
| sse | SSE | `u6_signal.v2.published` | **OK** | u0_http_bridge.py:3402-3406<br>u6_human_signal_gateway.py:121-139 | MISSING (event_adapter.rs:504-544 falls through to text) | Q3 alternative | Bridge publishes real question_card for governance_submission; TUI does not map it to PendingDecision |

## E. 无端点数据源（models / agents / telemetry / diff / LSP / MCP）（9 行）

| 源 | 方法 | 路径 / 事件 | 状态 | 证据 file:line | TUI 消费者 | 关联用例 | 缺口 |
|---|---|---|---|---|---|---|---|
| data-source | GET | `models list` | **MISSING** | bridge grep /models 404<br>http_api.py:722 | MISSING (command.rs:125-171 no /models) | DG-120, w5.models_blocked_phase2 | No model catalogue endpoint in bridge or kernel; model only as input field |
| data-source | GET | `model variants` | **MISSING** | bridge/http_api 404 | MISSING | DG-130, w5.model_variant_blocked_phase2 | No variant source |
| data-source | GET | `agents/providers` | **MISSING** | bridge/http_api 404 | MISSING (client.rs:140 hardcodes agent=eureka) | DG-110, DG-140, w5.provider_agent_blocked_phase2 | No agent/provider catalogue endpoint |
| data-source | GET | `context telemetry (tokens/cost/limit)` | **MISSING** | layout.rs:462-534 no section | MISSING | CH-010 | No telemetry fields |
| data-source | GET | `modified files / diff` | **MISSING** | layout.rs:23-75,298-342 | MISSING | CH-014, SV-035 | No session_diff source |
| data-source | N/A | `permission count` | **MISSING** | event_adapter.rs:461-493 single Option<br>layout.rs:462-534 | MISSING | CH-018, ch.b_permission_count_blocked | Single pending Option, no ordered list/count; plus no producer |
| data-source | GET | `LSP status` | **MISSING** | bridge/http_api 404 | MISSING | CH-019 | No LSP source |
| data-source | GET | `MCP status` | **MISSING** | bridge/http_api 404 | MISSING | CH-020 | No MCP source |
| data-source | GET | `@ completion candidates` | **MISSING** | layout.rs:1401 no @ trigger | MISSING | PR-057, pr.at_completion_blocked | No fs/agent/reference/MCP completion provider |

## F. 证据与口径说明

- 探针目标会话（核 `GET /session` 实测存在）：`ses_akgaeffhlqzhjeqxgyux6fez`（state=terminal）。
- 桥 `/healthz` 200：`kernelChannel=up`，`kernelBaseUrl=http://127.0.0.1:23336`。
- 实测 200：`/api/session/{sid}/message`（legacy `{data:[...]}`）、`?after_seq&limit`（native `{session_id,messages,next_cursor}`）、`/children`、`/state`、`/api/session/active`。
- 实测 404：`GET /api/session`、`GET /session`（桥 base）。核 `GET /session` 200。
- 核 `/api/event` 直连 6s 采样 `OSError`（PARTIAL）；桥 `/api/event` 同源流 200（OK，已采样事件类型）。
- 写方法未探针（审计禁写）；其行为来自代码静态核对。

## G. 与 `WIRING_GAPS.md` 的对应

Q1 会话列表 → 行 `/api/session`(bridge)/`/session`(prokaryon)；Q2 历史水合 → 行 `/api/session/{sid}/message`；Q3 permission/question → 行 permission.*/question.*/501/`governance/submit`/`u6_signal.v2.published`；Q4 models/agents/provider → 数据源行；Q5 BLOCKED → 缺口中 `cases` 列；Q6 单测 → `_leafB_tui_mdlt.md §六`。
