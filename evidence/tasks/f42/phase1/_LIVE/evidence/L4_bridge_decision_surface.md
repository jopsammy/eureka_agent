# L4 evidence — 桥（u0_http_bridge / u0_kernel_adapter）裁决面

调查对象：`modules/模块0_核适配层/u0_http_bridge.py`、`u0_kernel_adapter.py`

## 运行期事实（dev-11：桥 8770 → 核 23336）

`GET http://127.0.0.1:8770/healthz` 返回：
```
kernelBaseUrl = http://127.0.0.1:23336
kernel_backend = {"backend":"prokaryon","base_url":"http://127.0.0.1:23336","source":"explicit","strict":true,...}
```
⇒ 当前栈核 = **prokaryon，strict=true**。

## (a) 暴露给消费者的裁决面

- **reply 端点存在**：`u0_http_bridge.py:5892-5901`
  - `POST /api/session/:sid/permission/:rid/reply` → `_handle_reply_permission`
  - `POST /api/session/:sid/question/:rid/reply`  → `_handle_reply_question`
- **question 拒绝端点存在**：`u0_http_bridge.py:5954-5960`
  - `POST /api/session/:sid/question/:rid/reject` → `_handle_reject_question`
- **处理器**：`u0_http_bridge.py:6380-6448`（reply_permission / reply_question 实体），
  `handle_reject_question` 6450-6461。
- **无 GET /permission、无 GET /question、无事件注入端点**：`_ROUTES`（5887-6027）中
  与 permission/question 相关的只有上述 POST reply/reject；`inject` 命中均为 HSG
  提示词信号注入（`hsg/injection/segment`），非待决事件注入。

## (b) reply 透传在 prokaryon 上 fail-closed（关键）

`u0_kernel_adapter.py:1486-1489`（reply_permission）：
```
if _is_strict_backend():
    # F701 R13.5 P2：prokaryon 无 permission.reply 实现 → 网络之前 fail-closed。
    _raise_capability_missing(PermissionReplyError, "permission reply ...")
```
`u0_kernel_adapter.py:1553-1554`（reply_question_answers，同构）：
```
if _is_strict_backend():
    # F701 R13.5 P2：prokaryon 无 question.reply 实现 → 网络之前 fail-closed。
```
⇒ 即使 TUI 提交裁决，strict prokaryon 下**网络之前**即抛 capability-missing，
不可能完成一轮真实 reply。

## SSE 面

- `GET /api/event`（`_handle_sse`，7875-7902；路由 5902）为**核事件透传** +
  治理事件定向注入。
- 核事件里不会出现 permission/question（见 L4_kernel 证据）。
- 桥自身会注入治理信号帧类型 ∈ {question_card, awaiting_human, notification,
  governance_status}（`u0_http_bridge.py:3363`）——其中 `question_card` 字面含
  "question"，会命中 TUI 适配器的 `tl.contains("question")` 分支；但其语义是
  **治理请示卡**（人类裁决走 `/api/governance/submission/:sid/reply`，5989/5909-5913），
  并非核原生 permission/question 请求，且经 TUI 的 `submit_decision` 会落到上面
  fail-closed 的 reply 通道。

## 小结

桥**有** reply/reject 转发端点（形似生产出口），但：① 无 permission/question 的
查询/转发/事件生产端点；② 在 prokaryon strict 下 reply 网络前即 fail-closed；
③ 无待决事件注入端点。
