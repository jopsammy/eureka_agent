# L4 FINDINGS — D5 裁决事件可达性调查（f42 通道 B）

- 节点：f42 通道 B / 叶 L4（D5 裁决事件可达性调查）
- 时间盒：≤5min；只读排查（未触发真实会话，符合「无生产路径则不打触发」纪律）
- 栈：dev-11（vite 5184 / CDP 9344 / 桥 8770 / prokaryon 核 23336）

## 四值

**FAIL**（就命题「D5 / FC3 root 裁决在 Phase 1 可达并可跑通一轮」——证据确凿证伪；
调查本身是**结论性**的，非 UNDECIDABLE。器械自检：三段源码原文已实读、healthz 已实测。）

## 三选一结论

**② 无真实生产路径（环境事实）→ Phase 1 内 FC3 root 裁决不可达。**

## 证据清单（file:line）

### 核（prokaryon）— 不产生 permission/question
- `modules/模块i_EurekaProkaryon/session/http_api.py:535-542`：两路径仅作 opencode
  兼容别名 **fail-closed 501**（`_handle_capability_missing("permission"/"question")`）。
- `modules/模块i_EurekaProkaryon/session/http_api.py:30-31`：仅 reply 路径正则，
  无 GET/事件生产。
- `modules/模块i_EurekaProkaryon/session/test_compat_opencode.py:471-487`：
  `test_permission_and_question_reply_fail_closed_501` 钉死 501。
- 全模块 grep `question.asked|permission.asked|ask_user|approval|request_permission`
  → No files found。

### 桥（u0_http_bridge / u0_kernel_adapter）— 有 reply 出口但 prokaryon 前关闭
- 端点：`u0_http_bridge.py:5892-5901`（permission/question reply）、
  `5954-5960`（question reject）；处理体 6380-6461。
- **无** GET /permission、GET /question、事件注入端点（`_ROUTES` 5887-6027）。
- strict fail-closed：`u0_kernel_adapter.py:1486-1489`、`1553-1554`
  （prokaryon → 网络前 `_raise_capability_missing`）。
- 运行期：`GET 127.0.0.1:8770/healthz` → `kernel_backend.backend="prokaryon"`,
  `strict=true`, `kernelBaseUrl=http://127.0.0.1:23336`；`GET 23336/healthz` ok。
- SSE：`GET /api/event`（`_handle_sse` 7875-7902，路由 5902）= 核事件透传 + 治理信号
  注入；桥注入帧类型 {question_card, awaiting_human, notification, governance_status}
  （3363）——`question_card` 字面含 "question"，会被 TUI 当作 pending(question)，
  但其人类裁决通道是 `/api/governance/submission/:sid/reply`（5909-5913、5989），
  不是核 permission/question；经 TUI `submit_decision` 仍落到上面 fail-closed 的 reply。

### TUI（模块16）— 接线完整但上游缺源
- `src/bridge/event_adapter.rs:60-64`（含 permission/question → update_pending）、
  `115-148`（填充 `PendingDecision`）。
- `src/ui/layout.rs:249-268`（root 面 `a`→once / `d`→reject / `r`→本地清除）。
- `src/decision/reply.rs:12-38`（spawned 拒绝 E_NOT_ROOT；root submit_permission_http）。
- `src/app.rs:190-219`（submit_decision：permission→reply_permission，
  question→reply_question）。

## 是否触发

未触发（纪律：仅在判定有真实生产路径时触发）。未创建任何会话，未触碰 dev/kernel/bridge。

## 「驱动 TUI root 裁决一整轮」可执行配方（若未来补齐上游）

前提缺口：需核能产生 permission.asked / question.asked 帧（prokaryon 当前不能），
或引入可注入待决帧的调试端点。补齐后配方：
1. root 面启动 TUI，连 `http://127.0.0.1:8770` `GET /api/event`。
2. 触发一个真实 permission/question 帧（帧 type 含 permission|question，data 带
   `sessionID/session_id` + `requestID/request_id`）。
3. `event_adapter` 填 `view.pending`；status 行转裁决提示。
4. root 面按 `a`(once) / `d`(reject) / `r`(清) → `app.submit_decision` →
   `POST /api/session/:sid/permission/:rid/reply`（或 question reply）。
5. 校验：modal「裁决已提交」，且桥将 reply 透传到核（prokaryon 下当前会 501）。

## 诚实边界

1. 本结论针对 **prokaryon 核**（dev-11 实际后端，strict=true）。若切换到 opencode
   核（非 strict），核原生 question.asked 生产流可能成立（桥注释 O-1 提到），
   但本 L4 未在 opencode 后端上实测——超出 dev-11 现场事实。
2. 桥确实存在治理 `question_card` 注入路径，与「核原生权限裁决」是**不同语义**；
   未实测触发一次治理 question_card（需真实 governance 上交，重且越出只读/≤5min 盒）。
3. 未做真实注入/提交，因为判定为 ②（无生产路径）；四值为调查结论，非产品红绿裁定。
