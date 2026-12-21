# L4 evidence — TUI（模块16）D5 裁决槽接线

调查对象：`modules/模块16_TUI终端面/src/bridge/event_adapter.rs`、`src/ui/layout.rs`、
`src/decision/reply.rs`、`src/app.rs`

## 事件 → view.pending（适配器）

- `event_adapter.rs:60-64`
  ```
  // D5: permission / question decision frames populate the pending slot.
  if tl.contains("permission") || tl.contains("question") {
      update_pending(&v, &tl, view);
      return;
  }
  ```
- `event_adapter.rs:115-148` `update_pending`：
  - resolved 关键词（`replied/resolved/answered/cancel`）→ 清空 pending（118-123）
  - 从 `data` 取 `sessionID/session_id` 与 `requestID/request_id/permissionID/questionID/id`（126-131）
  - 任一为空则忽略（132-134）
  - kind = `permission` 或 `question`（135-139）；summary 取
    `title/description/prompt/question/text`（140-141）
  - 写 `view.pending = Some(PendingDecision{...})`（142-147）

**触发源**：仅当 SSE 帧 type 字面含 `permission` 或 `question`。当前栈核（prokaryon）
不发此类帧（见 L4_kernel 证据）。

## 按键 → submit_decision（UI）

- `ui/layout.rs:249-268`（仅在 `pending.is_some() && decision_keys_registered(mode)`，
  即 root 面）：
  - `a` → `app.submit_decision("once")`（254-257）
  - `d` → `app.submit_decision("reject")`（258-261）
  - `r` → `app.view.pending = None`（本地清除，262-265）
- spawned 面不注册裁决键（注释 249-251；并由 `decision/reply.rs:12-17` 运行时拒绝
  `E_NOT_ROOT`）。

## submit_decision → 桥（root only）

- `app.rs:190-219` `submit_decision`：
  - 无 pending → 直接 return（192-195）
  - 非 root → 还原 pending + modal「spawned 面无裁决入口」（196-200）
  - `kind=="permission"` → `submit_permission_http`（201-208）
  - 否则（question）→ `client.reply_question(sid,rid,[[reply]])`（209-213）
  - 结果 → modal「裁决已提交 / 裁决提交失败」（215-218）
- `decision/reply.rs:21-38` `submit_permission_http`：校验 reply ∈ {once,always,reject}，
  调 `client.reply_permission(...)` → `POST /api/session/:sid/permission/:rid/reply`。

## 结论

TUI 的 D5 接线（事件适配 + 裁决键 + reply 提交）**代码完整存在**，但整条链的
**上游事件源缺位**（prokaryon 不产生 permission/question），且即便注入帧，
reply 在 prokaryon strict 下网络前即 fail-closed。⇒ TUI root 裁决当前无法跑通真实一轮。
