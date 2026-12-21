# L4 evidence — 核（prokaryon）是否产生 permission/question 请求

调查对象：`modules/模块i_EurekaProkaryon/session/**`（grep `permission|question|approval|ask_user|pending`）

## 结论：无生产路径

prokaryon 核**不产生** permission / question 请求。全模块范围内 `permission` / `question`
只出现在一处：opencode 兼容别名的 **显式 fail-closed（501）** 处理，以及其测试。

## 证据（file:line）

- `modules/模块i_EurekaProkaryon/session/http_api.py:535-542`
  ```
  # opencode 兼容别名：permission/question reply 在 prokaryon 无实现。
  # 显式 fail-closed（501），不得 404/200 静默；不受执行面就绪状态影响。
  if method == "POST" and _RE_PERMISSION_REPLY.match(path):
      self._handle_capability_missing("permission")
      return
  if method == "POST" and _RE_QUESTION_REPLY.match(path):
      self._handle_capability_missing("question")
      return
  ```
- `modules/模块i_EurekaProkaryon/session/http_api.py:30-31`：仅 reply 路径正则（`/permission/([^/]+)/reply`、`/question/([^/]+)/reply`），无 GET 查询、无事件生产。
- `modules/模块i_EurekaProkaryon/session/test_compat_opencode.py:471-487`：
  `test_permission_and_question_reply_fail_closed_501` —— 断言上述路径返回 **501**，
  且 GET / 其它方法不伪装成功。
- 全模块 grep `question\.asked|permission\.asked|ask_user|approval|request_permission|emit.*question`
  → **No files found**（核从不发出 permission.asked / question.asked 之类事件）。

## 触发条件

不存在"哪个 tool / 哪条路径会触发 permission/question 请求"——prokaryon 没有该事件类别。
`pending` 命中均为执行队列的 `sess.pending`（message 队列，`execution.py:256/929/1495`），
与人类裁决无关。
