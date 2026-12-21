---
timestamp: "2026-12-07 14:15:00"
issue_id: "模块i-20261207-QUESTION01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/question_runtime.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_question_runtime.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/http_api.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_governance_file_tools.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_compat_opencode.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_kernel_adapter.py"
  - "d:/eureka_agent/modules/模块0_核适配层/f34_hang_guard.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_bridge_terminal_routes.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_kernel_backend_r13_5.py"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/manifests/prokaryon_question_live.md"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/recipes.yaml"
affected_modules: ["模块i", "模块0"]
---

# 模块i · Prokaryon 原生 question 运行时（Wave B / W3）

> 上游设计：`.trae/documents/20261207_模块i_agent注入与工具面修复.md` §五（question 契约）、§三 W3。
> 勘察：`.trae/documents/20261207_模块0_agent系统提示词注入勘察.md` §2.2。
> 性质：W3 实现变更档。**实现 + 聚焦通道 A 测试完成；MDLT live 未执行，不宣称全链闭合。**

## 一、问题分析

### 现象
- W2 已下发 `question` 工具 spec 与 `_run_question` hook（惰性 `import question_runtime`），但运行时缺失：
  调用返回 `question_unavailable`。
- 核侧 `POST /question/:rid/reply` 直接走 501 `EUREKA_CAPABILITY_MISSING`；`/reject` 无路由。
- 桥侧 `reply_question_answers` / `reject_question` 在 prokaryon strict backend 网络前 fail-closed（501），
  legacy opencode 通道有实现但默认核不可用。
- 无 `question.v2.asked/replied/rejected` 事件产生，Cherry 原生 `AskUserQuestionCard` 无法登记/回传。

### 影响范围
- 模型无法使用 EC-7 选择题向人类请示（工具面描述与运行期落差）。
- Cherry `question.v2.asked` 控制链（f23 E5b-3）在默认核上整链不可用。

## 二、契约（沿用，未改 public/）

- 工具参数：`{questions:[{question,header,options:[{label,description}],multiple}]}`（W2 冻结）。
- 事件（legacy `opencode/packages/schema/src/question.ts`）：
  - `question.v2.asked`  data = `{id, sessionID, questions, tool?}`
  - `question.v2.replied` data = `{sessionID, requestID, answers}`
  - `question.v2.rejected` data = `{sessionID, requestID, reason?}`（`reason` 为 add-only）
- 端点：核 `POST /question/:rid/reply`（body `{answers: string[][]}`）、`POST /question/:rid/reject`；
  桥 `POST /api/session/:sid/question/:rid/{reply,reject}`（既有 f23 形态，未改）。
- 工具侧 typed error：`question_rejected` / `question_timeout` / `question_cancelled` / `question_failed`。
- HTTP 侧错误复用既有闭集：非法 400、未知 404、重复 409（未新增 `errors.ERROR_CODES`，避免 s0601）。

## 三、修复方案

1. 新增 `session/question_runtime.py`：
   - 线程安全 registry（`request_id -> _Pending`）；
   - `ask(context, questions, timeout_s=None)`：登记 → durable 发射 `question.v2.asked` → 阻塞等待；
   - `reply/reject`：HTTP 线程置位唤醒（重复提交 → `question_conflict`，不二次唤醒）；
   - 超时（代码级 deadline + 0.15s 可中断轮询）/ halt·cancel → typed error；`finally` 清理 registry；
   - 终局由等待方（turn worker）发射 `replied/rejected`，避免 HTTP 线程争抢会话写锁/seq；
   - `tool.callID` 取自 `context["tool_call_id"]`（execution 注入），`messageID` 取自 `context["message_id"]`。
2. `execution.py`：
   - `dispatch_tool` context 增补 `tool_call_id` / `message_id`（不触碰 W2 冻结的 `builtin_tools`）；
   - 新增 `emit_question_event(sess, type, data)`：会话写锁内续租 + durable append；terminal/halt 拒绝发射。
3. `http_api.py`：
   - 新增 `_RE_QUESTION_REJECT`；`/question/:rid/reply` 与 `/reject` 替换 501 为真实 handler；
   - `QuestionError` → 既有 `ExecutionError` 闭集映射（`_question_http_error`）。
4. `u0_kernel_adapter.py`：删除 `reply_question_answers` / `reject_question` 的 strict fail-closed，
   统一投递到当前启用核（legacy 路径语义不变）；`reply_permission` 仍 fail-closed（未实现）。
5. `f34_hang_guard.py`：`NON_ACTIVITY_EVENT_TYPES` 增补 `question.v2.*`（审计词表）。
6. Cherry：校对链路，**未改 UI**。`question.v2.asked` → `registerKernelQuestionFromControl`（按 `data.tool.callID`
   + `data.id` 登记）→ 卡提交 `updatedInput.kernelQuestion` → `resolveKernelQuestionDecision` → 桥
   `/api/session/:sid/question/:rid/{reply,reject}`。本波通过事件载荷带上 `tool.callID` 使该链成立。

## 四、实现步骤（已执行）

- [x] 新建 `session/question_runtime.py`
- [x] `execution.py`：context 增补 + `emit_question_event`
- [x] `http_api.py`：reply/reject handler + `_RE_QUESTION_REJECT`
- [x] `u0_kernel_adapter.py`：question 转发（去 strict fail-closed）
- [x] `f34_hang_guard.py`：v2 词表
- [x] 测试：`test_question_runtime.py`（新增）、`test_execution.py`（emit 用例）、
      `test_governance_file_tools.py` / `test_compat_opencode.py` / `test_u0_bridge_terminal_routes.py` /
      `test_u0_kernel_backend_r13_5.py`（按新口径更新）
- [x] 文档：本档 + MDLT recipe/manifest 草案（`prokaryon_question_live`）

## 五、验证结果（通道 A，聚焦）

均经 `test_reports/_harness/test_entry_adapter.py`（代码级时间墙；case ≤120s / whole ≤120s）：

| case | 覆盖 | 结果 | 证据（相对 `test_reports/f40_test_adapter/runs/20261207_question_w3/`） |
|---|---|---|---|
| `question_runtime_final` | reply/reject/timeout/cancel/duplicate/未知/参数/事件契约/dispatch 端到端 | PASS | `final_session/question_runtime_final/` |
| `exec_emit_final` | `ExecutionService.emit_question_event` durable + halt 守卫 | PASS | `final_session/exec_emit_final/` |
| `session_w3` | `test_governance_file_tools.py` + `test_compat_opencode.py`（含 HTTP question roundtrip） | PASS | `session_w3/session_w3/` |
| `u0_bridge_question` | bridge 层 question reply/reject 转发到核 + permission 501 | PASS | `u0_w3b/u0_bridge_question/` |
| `u0_r13_5` | kernel adapter prokaryon question 转发（去 fail-closed）+ R13.5 不回归 | PASS | `u0_w3b/u0_r13_5/` |
| `u0_bridge_all` | bridge 路由全集（排除 1 条既存陈旧断言 `no_bridge_aggregation_or_aep`） | PASS | `u0_bridge_all/u0_bridge_all/` |
| `u0_question` | `test_u0.py` question/reject 相关（legacy 路径不回归） | PASS | `u0_question/u0_question/` |
| `f34_logic` | `test_f34_hang_guard_logic.py`（v2 词表不回归） | PASS | `f34_logic/f34_logic/` |

manifest 结构闸门：`validate_mdlt_manifest(prokaryon_question_live.md)` → `ok=true`，无 problems。

## 六、预期效果

- `question_runtime.ask` 在 reply 后返回 `{answers}`；reject → `question_rejected`；超时 → `question_timeout`；
  halt/中断 → `question_cancelled`；任何路径 `finally` 清理，无挂起泄漏。
- 核端点 200/400/404/409 语义明确；桥不再 501；legacy opencode 路径保持。
- 事件名/载荷与 `sse_mapper` / Cherry 现有链一致（控制事件不入文本流）。

## 七、回滚方案

- 代码回滚：删除 `question_runtime.py` 并将 `http_api.py` question 两路恢复 501；
  `u0_kernel_adapter.py` question 两处恢复 strict fail-closed。W2 的 `question` 工具 spec/hook 不改，
  回滚后仍返回 `question_unavailable`（安全退化）。

## 八、残差 / 未闭合（不静默）

1. **MDLT live 未执行**：`prokaryon_question_live` 为草案（`status=draft_not_executed`）；需隔离 full dev 栈 +
   人类资源窗口，由独立验证者执行（`--mdlt-gate hard`）。
2. **Cherry UI 未做功能活测**：仅源代码校对；卡呈现/提交/拒绝的观感与端到端需 MDLT/人类活测。
3. **question 超时默认 300s**：产品选择（在 F34 15min 守卫窗内、有限 deadline）；如人类需要更长等待，
   用 `EUREKA_QUESTION_TIMEOUT_S` 覆盖或另行裁决默认值。
4. **f34 hang guard 对 prokaryon 的 awaiting 不可见**：`pending_questions()` 对 prokaryon 返回 `[]`（既有语义），
   长等待期间守卫按静默处理——由 300s 超时兜底，未新增 `GET /question`（避免新契约面）。
5. **已存在且与 W3 无关的测试漂移**：`test_u0_bridge_terminal_routes.py::test_green_no_bridge_aggregation_or_aep`
   断言 `GET /api/session == 404`，而桥已按 f42 P1（2026-11-27）新增 `GET /api/session` 透传（返回 200）。
   本波未改该断言（越界），登记为既有支线不一致，待桥/测试 owner 裁决。
6. **事件终局发射失败被降级为上抛/忽略**：`replied` 发射失败会使工具返回 `question_failed`（fail-closed）；
   `timeout/cancelled` 的 `rejected` 发射为 best-effort（不覆盖已定 typed 结果）。属可接受残余。
7. **public 事件信封 `type` enum 未含 `question.v2.*`**：`public/schema/prokaryon/event_envelope.schema.json`
   的 `type` enum 为闭集，但运行时 `event/store.py::_validate_envelope` 仅按 `TYPE_RE` 点分小写校验
   （既有 `session.status` / `part.reasoning.*` 等同样不在 enum 内，属既有描述性漂移）。本波**不直写 public/**；
   若需契约面正式登记 question 事件类型，走 `governance_submit(contract)` / Geass(s0601)。

## 九、第二落点

- 本档（变更留痕）+ `current-note`（由主线程 closeout 写）。
- MDLT recipe 注册：`.opencode/skills/mdlt-machinery/references/recipes.yaml`（prokaryon_question_live）。
