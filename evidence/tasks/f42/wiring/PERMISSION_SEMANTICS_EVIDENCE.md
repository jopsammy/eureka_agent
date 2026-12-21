# PERMISSION_SEMANTICS_EVIDENCE — eureka 当前链路「授权/审批」语义逐层取证

> **【强制元纪律召回块】** 本节点及下游每一节点必须显式调用/加载 `G0-zero-mask-meta-discipline-ritual`（别名 `Zero` / `lelouch` / `suzaku`）skill，每个节点显式召回，并逐字向下传递；未含召回块的委派无效。
> 本节点状态：已显式加载 G0（leaf 参考 `references/leaf.md`）。本节点为**叶（只读）**，**无下游委派**；如后续新增下游节点，须原样复制本召回块。

- 任务：f42 支线取证叶（只读）—「eureka 当前链路里授权/审批语义在哪一层」
- 取证方式：**只读**代码 + **只读** GET 探测；**未启停任何进程**；**未发送任何 POST/写**；未打印密钥
- 证据日期：2026-11-27
- 交叉对照（同支线已存在、本报告独立复核并一致）：`test_reports/f42/wiring/CAPABILITY_MATRIX.md`、`WIRING_GAPS.md`、`AUDIT_NOTE.md`

---

## 1. 一句话结论

**真正对工具执行持有「permission 审批语义（deny/ask/allow + 阻塞等待人类批准）」的层，在 L1 核 / L2 桥 / L3 TUI 这三层里一个都没有。** 具体地：

- **L1 prokaryon：permission/审批语义根本不存在**（无 `permission.asked` 事件类型、无 `/permission` 路由、`POST /permission/:rid/reply` 显式 501、bash 明确「不设审批门」）；它只有**工具级授权矩阵**（read/write 按 agent 前缀裁决，确定性、非审批，只阻断单次工具调用，不阻断 agent 推进）。
- **L2 桥（U0）：只做透传/回执，不产生约束**；对 prokaryon 后端，`reply_permission` 在**发网络前 fail-closed → 501**（`EUREKA_CAPABILITY_MISSING`）。
- **L3 TUI：只做展示/回执**；它消费的是 **opencode 语义残留** 的 `permission.*`/`question.*` 帧，而 prokaryon 根本不生产这些帧，故该 UI 在 prokaryon 链路上**永不触发**（死代码/残留）。
- **唯一真正的人类裁决在 L4 治理层**，但它是 `governance_submit → u6 question_card → submission/{sid}/reply` 的**上交裁决（question 语义）**，与工具 permission 是**不同语义**；且默认 `wait=false`，**不阻塞 agent 推进**。

⇒ 若观察到「agent 权限约束问题」，它不是 prokaryon 的 permission 门禁（核电根本没有），根因二选一：**(a) prokaryon 工具级授权矩阵**（write 的 agent 前缀 / public/ 拒写引导）或 **(b) 桥/TUI 的 opencode permission 语义残留**（有 UI/回执壳，无 producer）。

---

## 2. 四层判定表

> 判定值：`A 语义存在于本层`（说明是否阻断推进）/ `B 仅透传/展示，不产生约束` / `C 语义不存在`。

| 层 | 判定 | 关键证据（file:line） | 是否阻断 agent 推进 |
|---|---|---|---|
| **L1 核（prokaryon）** | **C（permission/审批语义不存在）**；另 **A′（工具级授权矩阵存在，非审批）** | `session/http_api.py:30,584-591,838-848`；`readmodel/projector.py:101-117,565-589`；`session/execution.py:1498-1515`；`session/builtin_tools.py:1-45,60,101-119,485-515,993-1030` | **C 部分不阻断**（无审批门）；**A′ 部分只阻断单次工具调用**（返回 `path_not_allowed` 等 typed error + 可行动反馈，agent 可继续/换路） |
| **L2 桥（U0）** | **B（仅透传/展示，不产生约束）** | `u0_http_bridge.py:5991-5995,6482-6527,3598-3607`；`u0_kernel_adapter.py:1672-1704`（尤其 `:1689-1692`） | **否**；对 prokaryon **直接 501 fail-closed**，不发起网络调用 |
| **L3 TUI（模块16）** | **B（仅展示/回执，不产生约束）**；且为 **opencode 语义残留** | `bridge/event_adapter.rs:245-249,563-596`；`decision/reply.rs:11-38`；`app.rs:939-968`；`bridge/client.rs:164-182`；`ui/layout.rs:575-596,1325-1341`；`ui/modal.rs:312-343` | **否**；prokaryon 无 producer，pending 永不触发（死 UI） |
| **L4 治理层** | **A（语义存在于本层，但为 question/上交裁决，非工具 permission）** | `u0_http_bridge.py:7418-7505,7507-7536`；`u0_governance_consumer.py:1431-1499,1767-1820,1986`；`模块i_EurekaProkaryon/session/builtin_tools.py:908-933` | **默认否**（`wait` 缺省 false，仅受理并异步裁决）；仅当发起方显式 `wait=true` 才阻塞等待（有上限） |

---

## 3. 分层证据详述

### 3.1 L1 核（prokaryon）— permission/审批语义不存在；仅工具级授权矩阵

**(C) permission/审批语义根本不存在：**

- 路由层：`POST /permission/:rid/reply` 显式走 capability-missing 501，注释直书「opencode 兼容别名：permission/question reply 在 prokaryon 无实现」。
  - `modules/模块i_EurekaProkaryon/session/http_api.py:30` — `_RE_PERMISSION_REPLY = re.compile(r"^/permission/([^/]+)/reply$")`
  - `session/http_api.py:584-591` — `_handle_capability_missing("permission")` / `("question")`
  - `session/http_api.py:838-848` — `_handle_capability_missing`：`501 + code=EUREKA_CAPABILITY_MISSING`
  - 运行期：`GET :23336/permission → 404`（见 §6）
- 事件层：prokaryon 的事件常量集合**没有 permission.\*** —— 只有 session/message/part/tool/terminal。
  - `readmodel/projector.py:101-117` — `session.created / session.state_changed / message.created / part.* / tool.call / tool.result / session.terminal`
  - `readmodel/projector.py:565-589` — `_apply_locked` 分派无任何 permission 分支
  - 运行期/静态：全仓 grep `permission.asked` 在 prokaryon 内**零命中**
- 执行层：工具直接 `dispatch_tool`，**没有前置 permission 评估、没有阻塞等待批准**。
  - `session/execution.py:1498-1515` — 逐 tool_call 直接 `result = dispatch_tool(...)`
  - `session/builtin_tools.py:993-1030` — `dispatch_tool` 无 permission 门
  - `session/builtin_tools.py:101-119` — bash 工具描述明确：「**There is no command allow-list or approval gate**」
  - `session/builtin_tools.py:1-11` — 文件头纪律：「`bash` 是完整开放 shell …… **代码层不设审批门 / 沙箱 / 命令解析式拦截**」

**(A′) 工具级「授权」矩阵（注意：这是 Authorization，不是 Approval）：**

- `session/builtin_tools.py:1-45` — read/write 按 agent 的代码级权限矩阵：Geass 仅 `public/**`；Homura 仅 `.eureka/.anchors/**`、`.anchors/**`；GN-004/其他 全仓只读、写拒绝。
- `session/builtin_tools.py:485-515`（`_run_write`）— 非 Geass 写 `public/` → `path_not_allowed` + 可行动反馈「用 governance_submit 上交或请 Geass 执行（s0601）」；无写前缀 → `tool_not_allowed`。
- 行为特征：**确定性立即拒绝 + typed error 回传给模型**（`tool.result ok=false`），**不挂起、不等待人类、不发 permission 事件**；agent 收到反馈后可继续/换策略。⇒ **阻断的是「这一次工具调用」，不是「agent 推进」**；这是授权反馈设计，非审批门。

> **区分要点（人类要的结论）**：`A′` 不是「permission 语义」；它是「谁能写哪里」的静态能力矩阵。它没有 `deny/ask/allow` 三态、没有 `permission.asked`、没有人类批准步骤。若把「agent 被拒绝写 public/」误读为「permission 门禁」，会误判为设计错误；实际是**有意的工具级授权 + 治理上交引导**。

### 3.2 L2 桥（U0）— 仅透传/回执，不产生约束；对 prokaryon 直接 501

- 路由：桥只有 **POST** permission reply，没有 GET `/permission` 聚合/评估路由。
  - `u0_http_bridge.py:5991-5995` — `POST /api/session/{sid}/permission/{rid}/reply → _handle_reply_permission`
- 处理函数：**不本地裁决工具是否放行**，只做三件事：把 `once/always→allow、reject→deny` 落 U1（仅命中 `_PENDING_ASK` 时）、调 `reply_permission` 透传、调 `u6.resolve`。
  - `u0_http_bridge.py:6482-6527` — `_handle_reply_permission`（注释明确「reply 转发语义不变」「透传核 reply」）
- 适配层：strict backend（prokaryon）= **网络前 fail-closed**。
  - `u0_kernel_adapter.py:1672-1704` — `reply_permission`
  - `u0_kernel_adapter.py:1689-1692` — `if _is_strict_backend(): _raise_capability_missing(PermissionReplyError, ...)`（prokaryon 无 permission.reply 实现）
  - `u0_kernel_adapter.py:212-220` — `kernel_backend()`（`EUREKA_KERNEL_BACKEND`，strict = prokaryon）
- 错误映射：能力缺失 → **501**，不回落 502。
  - `u0_http_bridge.py:3598-3607` — `error_status`：`EUREKA_CAPABILITY_MISSING → 501`；其余 PermissionReplyError 仍 502
- 运行期实证（`modules/模块0_核适配层/data/logs/bridge.log:711-712, 1289-1298`）：
  - `PermissionReplyError: kernel backend=prokaryon 无 permission reply ... fail-closed：未发起网络调用，不静默降级/不回落 opencode 核` → `501`
- 桥里确实有「消费 opencode `permission.v2.asked` → U3 求值 → U6 question_card」的编排，但**触发源是 opencode 核事件**，prokaryon 不生产该事件：
  - `u0_governance_consumer.py:3057-3058` — `if event.get("type") == "permission.v2.asked": _handle_permission_asked(event)`
  - `u0_governance_consumer.py:1502-1554` — `_handle_permission_asked`（`strategy=="ask"` 时才投 question_card，source=`permission_ask`）
  - `sse_mapper.py:46-49` — `permission.v2.asked` 属控制面事件（不走文本流）

> 结论：桥**不产生** permission 约束；对 prokaryon 它连透传都到不了核（501）。「permission ask」编排是 opencode 核专用。

### 3.3 L3 TUI（模块16）— 仅展示/回执，opencode 语义残留

TUI 的 permission 触点全部是「消费 opencode 帧 → 显示 → 回执」，**不产生任何本地门禁**：

| 触点 | file:line | 行为 |
|---|---|---|
| pending 结构 | `src/bridge/event_adapter.rs:17-22` | `PendingDecision { session_id, request_id, kind("permission"\|"question"), summary }` |
| 事件分派 | `src/bridge/event_adapter.rs:245-249` | `if tl.contains("permission") \|\| tl.contains("question") { update_pending(...) }` |
| 生成 pending | `src/bridge/event_adapter.rs:563-596`（kind 判定 `:583-587`） | 从帧里取 requestID/sessionID，置 `view.pending`；`replied/resolved/answered/cancel` 则清空 |
| 回执传输 | `src/bridge/client.rs:164-182` | `POST /api/session/{sid}/permission/{rid}/reply`（`{"reply": once\|always\|reject}`） |
| UI 裁决层 | `src/ui/layout.rs:575-596` | 渲染「裁决 [permission] #rid」浮层 + `[1/a] allow [2/d] deny [r] dismiss` |
| 键位 | `src/ui/layout.rs:1325-1341` | `a/1→"once"`、`d/2→"reject"`、`r→清 pending` → `app.submit_decision(...)` |
| 提交 | `src/app.rs:939-968`（permission 分支 `:950-957`） | kind=="permission" → `submit_permission_http`；否则 question reply |
| 提交授权 | `src/decision/reply.rs:11-38` | `submit_reply`：仅 root 面可提交（spawned → `E_NOT_ROOT`）；值域 `once/always/reject` |
| 状态文案 | `src/ui/modal.rs:312-343` | `PermissionStatus` + `permission_text`（「权限: …」）纯渲染 |
| 键注册 | `src/ui/layout.rs:1007-1009` | `decision_keys_registered = mode.is_root()` |
| 面协议 | `src/surface/protocol.rs:112-114,357` | `decision.permission` 等被 classify 拒绝（`surface/client.rs:84`；`decision/mode.rs:170-171`） |

**关键事实**：TUI **不处理** `u6_signal.v2.published` / `question_card` / `governance_submission` / `awaiting_human`（TUI 源码 grep 仅命中 `modal.rs:317,323` 两行注释）。因此：
- jurisdiction TUI 的 permission UI 只在 opencode 核产出 `permission.*` 帧时才亮；prokaryon 下**永不触发**。
- 治理裁决的 `question_card`（source=`governance_submission`）经 SSE `u6_signal.v2.published`（`u0_http_bridge.py:7972-7977`）下发，**TUI 目前不消费**。

> 结论：TUI 是 opencode permission 语义的**显示/回执客户端**，不产生约束；在 prokaryon 链路上是**残留死 UI**。

### 3.4 L4 治理层 — 真正的「人类裁决」，但是 question/上交语义，非工具 permission

- 上交受理 + 投请示卡 + 等终态：`u0_http_bridge.py:7418-7505`（`_handle_governance_submit`；注释「Madoka 校验 + 组装独立治理请示 → 注入 SSE → 登记 pending → 人类裁决」）
- 人类裁决分流：`u0_http_bridge.py:7507-7536`（`_handle_submission_reply`；`decision=allow → 直调 Geass(contract)/Homura(anchor)`；`deny → 软拒绝`）
- 请示卡投递（治理源）：`u0_governance_consumer.py:1431-1499`（`_publish_question_card_signal`，`source="governance_submission"`）
- 上交受理：`u0_governance_consumer.py:1767-1820`（`submit_governance`，投 question_card）
- 裁决落账：`u0_governance_consumer.py:1986`（`resolve_submission_decision`）；`u0_governance_consumer.py:1557-1601`（`resolve_human_decision`，写 U1 `permission_裁决`）——注意：U1 的 `permission_裁决` 是**裁决留痕事件类型**，不是门禁
- prokaryon 侧发起：`session/builtin_tools.py:908-933`（`_run_governance_submit` POST `/api/governance/submit`，**`wait` 缺省 false**）

> 边界结论：L4 的「授权/审批」= **对治理上交（contract/anchor/GN-004/advisory）的裁决**，不是「agent 每次执行工具前的人类许可」。二者语义不同：对象不同（契约/锚点 vs 工具调用）、生产者不同（governance_submit vs permission.asked）、回执端点不同（`submission/{sid}/reply` vs `permission/{rid}/reply`）。

---

## 4. 「语义存在但无 producer」 vs 「语义根本不存在」

| 语义 | 核 producer | 桥 relay | TUI display | 结论 |
|---|---|---|---|---|
| **工具 permission（deny/ask/allow + 阻塞批准）** | **无**（prokaryon 无事件类型、无 reply 实现、无门禁） | 有 POST 壳（对 prokaryon 501） | 有 UI 壳（永不触发） | **核侧：语义根本不存在（C）**；桥/TUI：**无语义、仅残留壳** |
| **opencode permission.v2.asked → question_card** | 仅 opencode 核生产 | `u0_governance_consumer.py:1502-1554` | TUI 不消费 u6_signal | **prokaryon 下：语义存在但无 producer**（桥代码有，源事件缺席） |
| **治理上交裁决（question）** | prokaryon `governance_submit` 工具（POST） | `u0_http_bridge.py:7418-7536` | TUI **不消费**（需补） | **语义存在且有 producer**，但**是 question 非 permission** |

**判读纪律**：不要把「桥/TUI 有 permission 代码」误判为「链路有 permission 语义」；对当前 prokaryon 后端，桥是 501 fail-closed、TUI 永不触发 ⇒ 实际效果 = **无 permission 约束**。

---

## 5. 最小复现（供人类召回其他支线）

> 本支线判定 **L1 核无 permission 门禁**，故原文要求的「若核有门禁 → 最小复现」不适用；此处给出**负向复现**（确认「不存在」），以及「授权矩阵确实存在」的代码路径复现。

### 5.1 负向复现：确认 prokaryon 无 permission 语义（只读 GET，已实跑）

```powershell
# 1) 核无 permission 路由（期望 404）
Invoke-WebRequest -Uri "http://127.0.0.1:23336/permission" -Method GET -TimeoutSec 5 -UseBasicParsing
# 实测：404

# 2) 能力语义投影无 permission 类（期望 200 + 12 项，无 permission）
Invoke-WebRequest -Uri "http://127.0.0.1:8770/api/capability/semantics" -Method GET -TimeoutSec 5 -UseBasicParsing
# 实测：200，count=12，capabilities 仅 revert/unrevert/compact/fork/title.update/session.delete/
#       message.delete/part.delete/part.update/regenerate/branch/export —— 无 permission

# 3) 运行期证据：桥对 prokaryon 的 permission reply 直接 501（勿 POST；见日志）
Select-String -Path "D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log" -Pattern "无 permission reply"
```

> **禁止**用 `POST /permission/:rid/reply` 去“复现”——那会向共享核写；本支线按任务约束**未发任何 POST**，仅引用代码 + 既有日志（`bridge.log:711-712,1289-1298`）。

### 5.2 授权矩阵复现（确认「授权存在、审批不存在」）

- 代码路径：`modules/模块i_EurekaProkaryon/session/execution.py:1498-1515` → `dispatch_tool`（无 permission 评估）→ `session/builtin_tools.py:485-515`（write 按 agent 前缀裁决 + public/ 拒写引导）。
- 行为判据：非 Geass 写 `public/...` → `tool.result {ok:false, error_code:"path_not_allowed", content:"…用 governance_submit 上交…或请 Geass…"}`；**无挂起、无 permission 事件、无人类批准步骤**。
- 推荐给它支线的复现口径（不污染）：用测试替身/单测调用 `_run_write`（见 `session/test_governance_file_tools.py`），不要真起实例。

---

## 6. 运行期取证记录（只读 GET，未启停进程、未 POST）

| 命令 | 结果 | 判读 |
|---|---|---|
| `GET http://127.0.0.1:23336/healthz` | `200`，`role=executor`，`ready=true` | 核在跑（prokaryon） |
| `GET http://127.0.0.1:23336/session` | `200 {"sessions":[],"next_cursor":null}` | 当前无列表会话；无可复用会话读审批事件 |
| `GET http://127.0.0.1:23336/permission` | **`404`** | **无 permission 路由** |
| `GET http://127.0.0.1:23336/aep/leases` | `200`（ leases 列表，session/executor/fencing 状态） | lease 是执行权，不是 permission |
| `GET http://127.0.0.1:8770/healthz` | `200`，`kernelBaseUrl=http://127.0.0.1:23336` | **桥当前后端 = prokaryon** |
| `GET http://127.0.0.1:8770/api/capability/semantics` | `200`，`count=12`，无 permission 类 | 能力模型无 permission |

> 端口取自 `test_reports/runtime_ports.json`（dev-default：bridge 8770 / kernel 23336）。未触碰 `dev-24` 等并行实例。

---

## 7. 若判定「只是 opencode 语义残留」→ TUI 精确切除触点清单

> 前提：prokaryon 链路上无 `permission.*` producer。以下为**精确触点 + 建议动作**（本报告不改代码，仅列清单）。

| # | file:line | 现状 | 建议动作 |
|---|---|---|---|
| 1 | `src/bridge/event_adapter.rs:245-249` | `permission \|\| question` 共用分派 | **删 permission 分支**，仅保留 `question`；或 `update_pending` 内 `if kind=="permission" { return; }` |
| 2 | `src/bridge/event_adapter.rs:17-22` | `PendingDecision.kind` 含 `"permission"` | 收窄为 `kind: "question"`（或保留字段但不再由 permission 赋值） |
| 3 | `src/bridge/event_adapter.rs:563-596`（`:583-587`） | `tl.contains("permission")` → kind="permission" | **删除 permission 识别**，仅保留 question |
| 4 | `src/decision/reply.rs:19-38`（及 `:11-17` root gate） | `submit_permission_http` | **整段删除**（或改造为仅供 question 的 `submit_question_http`） |
| 5 | `src/app.rs:939-968`（`:950-957`） | `kind=="permission"` 分支 | **删 permission 分支**，只留 question reply |
| 6 | `src/bridge/client.rs:164-182` | `reply_permission` 传输 | **删除该方法**（`reply_question` 保留） |
| 7 | `src/ui/layout.rs:575-596` | `render_pending` 文案含 `[1/a] allow [2/d] deny` | 改造为 **question 同构**（按 options 渲染）；删 permission 专用 allow/deny |
| 8 | `src/ui/layout.rs:1325-1341` | `a/1→"once"`、`d/2→"reject"` | 改造为按 question options 选择；删 permission 值域 |
| 9 | `src/ui/layout.rs:10,31,33,100,221-225,371,431` | `PendingDecision`/overlay 接线 | 保留 question 用；删 permission 专属分支/字段 |
| 10 | `src/ui/modal.rs:312-343`（及测试 `:506-518`） | `PermissionStatus`/`permission_text`（「权限:…」） | **删除该枚举与文案**（或改名 `QuestionStatus` 并只保留 question 状态） |
| 11 | `src/app.rs:1190`、`layout.rs:1794-1804`、`reply.rs:61-76` | permission 相关测试 | 同步删除/改写为 question 用例 |
| 12 | `src/surface/protocol.rs:112-114,357,407-455`；`surface/client.rs:84`；`surface/server.rs:324` | `decision.permission` 已被 classify **拒绝** | **保持现状**（已正确拒绝），无需改 |

> 备注：若未来短期要保留「permission 壳」而不切除，最小改动是让 `update_pending` 对 `kind=="permission"` 直接 `return`（一个分支），即可让死 UI 不再误亮；彻底清理按上表。

---

## 8. 若判定「治理裁决」→ 映射为 question 同构显示的最小改造点

治理裁决**已经**以 question_card 形态存在；缺口在 TUI 未消费 `u6_signal.v2.published`。最小改造点：

1. **桥（已具备，无需改）**：`_handle_governance_submit` 投 `question_card`（`u0_governance_consumer.py:1431-1499`，`source="governance_submission"`），经 SSE 信封 `{type:"u6_signal.v2.published", id, data}` 下发（`u0_http_bridge.py:7972-7977`）。
2. **TUI 事件适配（需补）**：`src/bridge/event_adapter.rs` 增加 `u6_signal.v2.published` 识别 → 若 `data.signal_type=="question_card"` → 用 `data.payload.source/submission_id/question` 组装 `PendingDecision`（同构 question 显示）。当前 TUI 对该帧零处理（grep 无命中）。
3. **TUI 回执传输（需补）**：`src/bridge/client.rs` 增加 `reply_submission(sid, {decision, rationale, question_id})` → `POST /api/governance/submission/{sid}/reply`（桥端点见 `u0_http_bridge.py:7507-7536`）。
4. **TUI 提交分流（需补）**：`src/app.rs:939-968` 的 `submit_decision` 增加 `source=="governance_submission"` 分支 → `reply_submission`；`permission_ask` 源（若保留）→ question reply。
5. **契约对齐**：`question_card` 两分形（`u6_human_signal_gateway.py:121-139`）：`governance_submission → {source, question(submission_id)}`；`permission_ask → {source, request_id(per_ 前缀), question}`。TUI 须按 source 选回执端点。
6. **交叉对照**：该缺口已在 `WIRING_GAPS.md` §D3 登记（`u6_signal.v2.published → PendingDecision`）。

> 这是「映射为 question 同构显示」的最小路径；不要为此在核侧重造 permission producer（那是 opencode 支线才需要的 HD1-(ii) 选项）。

---

## 9. 与同支线既有结论的一致性

| 既有文件 | 既有结论 | 本报告复核 |
|---|---|---|
| `CAPABILITY_MATRIX.md:21-23` | permission.asked/question.asked producer 内核缺失；reply 正式 501 | **一致**（本报告补四层语义归属与 TUI 切除清单） |
| `WIRING_GAPS.md:14-15,64-92` | producer 缺失是核心缺件；F702 面-E 只有 question_card(source=governance_submission)；HD1 (i) 统一 question_card / (ii) 补核 permission producer | **一致** |
| `AUDIT_NOTE.md:51,113` | permission producer 未闭合；question_card 治理源存在但 TUI 未注入 | **一致** |
| `CAPABILITY_MATRIX.md:100,113` | SSE `permission.*` **MISSING**；TUI consumer ready 但无 producer | **一致** |

本报告不覆盖、不修改上述文件，仅追加「授权/审批语义到底在哪一层」的判定。

---

## 10. 未闭合 / 当前不可判定

1. **`GET :23336/permission` 返回 404 的具体错误体为空**：核 `_dispatch` 对未知路径抛 `EUREKA_SESSION_NOT_FOUND`（`http_api.py:722`），但运行期 body 为空；未进一步区分是「无路由」还是「错误体未写出」。**不影响结论**（都证明无 permission 语义）。取证路径：`http_api.py:722` + 运行期 404。
2. **`/aep/leases` 与 permission 的关系**：lease = 执行权（shard/fencing），非 permission；已确认列表含 session/executor/fencing，不含 permission 字段。
3. **TUI 是否为治理裁决的唯一/主要消费面**：本报告只证 TUI（模块16）不消费；Cherry 渲染层/模块8/12 是否消费 `u6_signal` 未在本支线取证范围内（`当前不可判定`；取证路径：`modules/模块8_IDE协同面`、`modules/模块12_集群树可视化` 的 u6_signal 消费点）。
4. **`permission_ask` 源的生产条件**：仅当 opencode 核产出 `permission.v2.asked` 且 U3 求值 `strategy=="ask"` 时触发（`u0_governance_consumer.py:1502-1554`）；prokaryon 下不可能触发。已证。

---

## 11. 参考（本报告引用）

- 核：`modules/模块i_EurekaProkaryon/session/http_api.py`、`readmodel/projector.py`、`session/execution.py`、`session/builtin_tools.py`、`session/model_runner.py`
- 桥：`modules/模块0_核适配层/u0_http_bridge.py`、`u0_kernel_adapter.py`、`u0_governance_consumer.py`、`sse_mapper.py`、`f34_hang_guard.py`、`b7_readmodel.py`、`u0_capability_semantics_consumer.py`
- TUI：`modules/模块16_TUI终端面/src/{app.rs, decision/**, bridge/**, ui/**, surface/**}`
- 治理：`modules/模块6_人机信号网关/u6_human_signal_gateway.py`、`modules/模块3_控制面闸门/data/capability_semantics.projection.json`
- 运行期：`test_reports/runtime_ports.json`、`modules/模块0_核适配层/data/logs/bridge.log`
