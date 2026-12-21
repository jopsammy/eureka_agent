---
timestamp: "2026-12-08 12:40:00"
issue_id: "模块i-20261208-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/router.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/http_api.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_kernel_adapter.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_question_cross_process_routing.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_compat_opencode.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_kernel_backend_r13_5.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_bridge_terminal_routes.py"
affected_modules: ["模块i_EurekaProkaryon", "模块0_核适配层"]
---

# question 工具跨进程回传修复（ask 在 shard / reply 在 router 主进程）

## 第一章 问题分析

### 问题现象

eureka 会话中模型调用 `question`（EC-7 选择题）工具后，Cherry 原生卡片可正常弹出并登记成功，但用户点击提交后前端报「发送您的决定失败，请重试」（i18n `agent.toolPermission.error.sendFailed`）。模型侧最终在 300s 后收到 `question_timeout`。

### 证据链（活体，2026-12-08）

- `C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs\app.2026-12-08.log`：
  - 登记成功：`Eureka kernel question observed (native card reply registered)`，例
    `callID=call_00_vjtFtXnqQbQFkYI7QMiK1593 requestID=que_h72zifsukj6aehdgpd7xqmez sessionID=ses_fs7bannqaf4rwsi3xd6fhoac type=question.v2.asked`（12:07:49）。
  - 回传失败：桥转发 `POST http://127.0.0.1:23336/question/que_h72zifsukj6aehdgpd7xqmez/reply` → 核返回
    `HTTP 404 {"code":"EUREKA_SESSION_NOT_FOUND","reason":"question_not_found"}`；桥回 502；渲染层 `Failed to submit AskUserQuestion answers` → toast sendFailed。
- 核事件库 `D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db` 表 `event`
  （aggregate_id=`ses_fs7bannqaf4rwsi3xd6fhoac`）：`que_h72zifsukj6aehdgpd7xqmez` 的
  `question.v2.asked`(seq143) → `question.v2.rejected reason=timeout`(seq144) 相隔 **300011ms**，即 ask 在核侧真实挂满 300s；期间 12:07:58 / 12:08:10 两次 reply 均 404。
  ⇒ 排除「ask 提前退出」。

### 根因分析

`question_runtime._PENDING` 是**进程内 module-level dict**（`session/question_runtime.py:78-79`）。

拓扑（`session/router.py:1-16`）：exec router 主进程（`server.py --port 23336`）对客户端暴露 http_api；
**shard_worker 子进程 ×N（`aep/shard_worker.py`，是 router 的子进程）持有分配到的 session 并运行 turn**。

- `question_runtime.ask()` 在 **shard 子进程**登记 `_PENDING`；
- 桥调用的 `POST /question/:rid/reply` 命中 **router 主进程** http_api 的
  `_handle_question_reply → _dispatch_question_action`（`http_api.py:1146-1174`），该 handler
  直接 `import question_runtime` 并读**主进程**的空 `_PENDING` → 恒 `question_not_found`。

W3 既有单测（`test_question_runtime.py` / `test_compat_opencode.py`）在**同进程**跑 ask+reply 故通过，未覆盖
「router 主进程 vs shard 子进程」真实拓扑。桥侧 `u0_kernel_adapter.reply_question_answers/reject_question`
把 reply 打到核 `POST /question/:rid/reply`（**丢了 session 维度**），router 无法据此定位属主 shard。

## 第二章 修复方案

### 方案描述（首选方向：复用「会话操作按 session 路由到属主 shard」）

`question_runtime` 的 pending 只存活在运行该 session turn 的 shard 进程内，因此 reply/reject **必须在该 shard 进程内执行**。修复：

1. **核侧新增 session 维度路由**（`http_api.py`）：
   - 新增 `POST /session/:sid/question/:rid/reply` 与 `POST /session/:sid/question/:rid/reject`；
   - 处理器 `_handle_session_question_action`：
     - 若 `app.service` 具备 `route_question_action`（= router 主进程的 `RouterService`）→ 调它转发；
     - 否则（= shard 进程的 `ExecutionService`）→ 复用既有 `_dispatch_question_action` 在本进程内直接执行
       `question_runtime.reply/reject`（命中的正是 ask 写入的 `_PENDING`）。
   - 既有 `POST /question/:rid/reply|reject`（非 session）**原样保留**（shard 本地、legacy、既有单测与兼容路径不回归）。
2. **router 主进程转发**（`router.py`）：新增 `RouterService.route_question_action(session_id, action, request_id, answers)`，
   经既有 `_http(shard_id, ...)` keepalive 基础设施把请求转发到**属主 shard** 的 session-scoped 端点，
   沿用 `_meta_of` / `_shard_dead` / `_recover` / `_fail` 既有语义与闭集错误码。
3. **桥侧透传 session 维度**（`u0_kernel_adapter.py`）：`reply_question_answers` / `reject_question`
   在 **prokaryon strict backend** 下改投 `/session/:sid/question/:rid/{reply,reject}`（session_id 本就由桥入站路径
   `/api/session/:sid/question/:rid/...` 提供）；**opencode legacy backend 路径逐字不变**（仍 `/question/:rid/...`）。

### 替代方案与否决理由

- **主进程维护 request_id→session_id→shard 登记（从 asked 事件派生）**：需在 router 主进程旁路监听全部 shard 事件、
  处理乱序/重放/重启迁移，状态面显著扩大且有二次真相源风险；session-scoped 转发复用既有 shard 归属真相，净收益更高。
- **共享 `_PENDING`（跨进程共享内存/DB）**：等于把进程内 registry 改成分布式状态，改动大、与「turn 生命周期内内存态」语义冲突。否决。
- **让桥直接打 shard 端口**：桥不知道 shard 端口且会绕过 router 的归属/故障恢复。否决。

### 风险评估

- 契约：**不新增错误码**、**不改 `public/**`**；沿用既有闭集 `EUREKA_SESSION_NOT_FOUND` / `EUREKA_BAD_REQUEST` /
  `EUREKA_SESSION_CONFLICT` / `EUREKA_SHARD_DOWN`。
- legacy：桥在 opencode backend 下路径逐字不变；既有非 session 端点保留，兼容路径不回归。
- 失败面：session 不存在 → router `_meta_of` 抛 404；shard 不可达 → `_shard_dead`/`_recover` fail-closed。

## 第三章 实现步骤

- [x] 1. `session/router.py`：新增 `RouterService.route_question_action`（`_meta_of` + `_shard_dead`/`_recover` + `_http` 转发到属主 shard 的 session-scoped 端点）。
- [x] 2. `session/http_api.py`：新增 `_RE_SESSION_QUESTION_REPLY/_RE_SESSION_QUESTION_REJECT` 与
      `_handle_session_question_action`（router 转发 / shard 本地执行），并在 `_dispatch` 中接线。
- [x] 3. `modules/模块0_核适配层/u0_kernel_adapter.py`：`reply_question_answers` / `reject_question` 按
      `_is_strict_backend()` 选择 session-scoped 或 legacy 路径。
- [x] 4. 新增 `session/test_question_cross_process_routing.py`：RED（修前 session-scoped 路由 404 / 未转发）/ GREEN
      （router 转发到属主 shard、且 router 本进程不读自有 registry）。
- [x] 5. `session/test_compat_opencode.py`：补 shard 侧（ExecutionService）session-scoped 本地执行 roundtrip。
- [x] 6. `modules/模块0_核适配层/test_u0_kernel_backend_r13_5.py`：更新 prokaryon strict 路径断言为 session-scoped，
      保留 opencode 路径断言作非恒真对照。
- [x] 7. `modules/模块0_核适配层/test_u0_bridge_terminal_routes.py`：新增桥级 strict=True 用例断言改投
      session-scoped 且 legacy 路径计数为 0（见第五章「跟进补齐」）。

## 第四章 预期效果

### 验证方式

- RED：新增用例修前必 FAIL（session-scoped 路由不存在 / 未转发到 shard）。
- GREEN：修后同用例 PASS；复跑 `test_question_runtime.py`、`test_compat_opencode.py`、
  `test_governance_file_tools.py`、`test_u0_bridge_terminal_routes.py`、`test_u0_kernel_backend_r13_5.py`。
- 全部经唯一入口 `test_reports/_harness/test_entry_adapter.py` 执行，证据落 run-scoped 唯一目录。

### 回滚方案

- 三处代码改动均为 add-only / 分支式（`route_question_action` 新增方法、session-scoped 路由新增、桥按 backend 分支），
  回滚 = 还原三文件；桥退回打非 session 端点即恢复旧（有问题）行为，不影响既有非 session 端点与 legacy。

## 第五章 实际结果（执行后回填）

### 实际修改

- `session/router.py`：新增 `RouterService.route_question_action(session_id, action, request_id, answers)`，
  经 `_meta_of` + `_shard_dead` / `_recover` + `_http` 转发到属主 shard 的
  `POST /session/:sid/question/:rid/{reply,reject}`；错误沿用 `_fail` 闭集。
- `session/http_api.py`：新增 `_RE_SESSION_QUESTION_REPLY` / `_RE_SESSION_QUESTION_REJECT`、
  `_handle_session_question_action`（router 有 `route_question_action` → 转发；shard 无 → 本地
  `_dispatch_question_action`），并在 `_dispatch` 接线（位于 `not_ready` 闸门之前，与既有 question 端点一致）。
- `modules/模块0_核适配层/u0_kernel_adapter.py`：`reply_question_answers` / `reject_question`
  在 `_is_strict_backend()`（prokaryon）下改投 session-scoped 端点；opencode legacy 逐字不变。
- 测试：新增 `session/test_question_cross_process_routing.py`；`test_compat_opencode.py` 增 session-scoped
  本地执行 roundtrip；`test_u0_kernel_backend_r13_5.py` 更新 prokaryon strict 路径断言并加非恒真反事实断言；
  `test_u0_bridge_terminal_routes.py` 增桥级 strict=True 用例（跟进补齐，见下）。

### RED（修前必 FAIL，经唯一入口适配器）

- 证据：`test_reports/qfix_20261208/red_run/`（adapter_status=FAIL，rc=1）。
- 反事实断言（`01_python/stdout.log`）：
  `assert 404 == 200`；body `{'code': 'EUREKA_SESSION_NOT_FOUND', 'message': '未知路径:
  POST /session/.../question/.../reply'}` → 修前 session-scoped 路由不存在，2 failed / 1 passed。

### GREEN（修后同用例 PASS，经唯一入口适配器）

- `green_session_core/`：`test_question_cross_process_routing.py` + `test_compat_opencode.py` +
  `test_question_runtime.py` + `test_governance_file_tools.py` → PASS（**70 passed**，exit 0）。
- `green_u0_backend/`：`test_u0_kernel_backend_r13_5.py` → PASS。
- `green_u0_question_only/`：`test_u0.py` + `test_u0_http_bridge.py -k question` → PASS。

> **更正（GN-004 DEVIATION 修正）**：`green_u0_bridge_question/` 记录的
> `test_u0_bridge_terminal_routes.py::...test_green_question_reply_reject_forwarded_to_kernel`
> 在 **strict=False（legacy/opencode 默认）** 下运行，断言的是 legacy 非 session 路径
> `/question/que_1/reply` 与 `/question/que_2/reject`（见该测试 `_FakeKernel` 记录路径断言
> `assertIn("/question/que_1/reply", paths)`）。因此它**只能作为「legacy 路径不回归」证据**，
> **不能作为「桥已改投 session-scoped」的修复证据**。桥改投 session-scoped 的修复证据 =
> 本章「跟进补齐」中的桥级 strict=True 用例 `test_green_question_strict_backend_session_scoped_forwarding`。

### 复跑既有测试（如实登记非本改动失败）

- `test_u0_bridge_terminal_routes.py` 全量：本改动前 31 passed / 1 failed；跟进新增 strict 用例后
  **32 passed / 1 failed**（`followup_u0_bridge_full/`）。
  失败 = `test_green_no_bridge_aggregation_or_aep`（`/api/session` 期望 404、实际 200），
  与 question 路由无关，隔离复现，非本改动引入（预存；未改其断言）。
- `test_u0.py` + `test_u0_http_bridge.py` 全量：158 passed / 5 failed。
  失败全部在 `TestHealthzB7Contract`（healthz B7 契约 JSON 解析），隔离复现，非本改动引入（预存）。

### 跟进补齐（GN-004 复核后，2026-12-08）

- **桥级 strict=True 用例**：`modules/模块0_核适配层/test_u0_bridge_terminal_routes.py`
  新增 `test_green_question_strict_backend_session_scoped_forwarding`：
  以 `mock.patch.dict(os.environ, {"EUREKA_KERNEL_BACKEND": "prokaryon",
  "EUREKA_KERNEL_BASE_URL": <fake kernel>})` 注入**真实 strict 路径**（走 `_ensure_strict_ready`
  的 `/api/health` 2xx 前置门，不 patch 产品分支），POST 桥
  `/api/session/<sid>/question/<rid>/reply` 与 `/reject`，断言 `_FakeKernel` 实际收到
  `POST /session/<sid>/question/<rid>/reply` / `/reject`，且 `POST /question/<rid>/reply|reject`
  计数为 0；同用例内再以 strict=False（清除 env）复跑，断言仍打 legacy `/question/<rid>/reply`
  且不含 session-scoped（对照不回归）。为支撑真实 strict 路径，`_FakeKernel` 增两条测试桩响应：
  `GET /api/health` → 200、`POST /session/<sid>/question/<rid>/(reply|reject)` → 200。
  非恒真证明（受控 RED）：临时把 `u0_kernel_adapter` 两处分支强制 legacy（`if False`）后，
  strict=True 下 `_FakeKernel` 只收到 `/question/que_s1/reply`、`/question/que_s2/reject`，
  session-scoped 断言 `assertIn` 失败（证据 `test_reports/qfix_20261208/followup_bridge_strict_red/`，
  `AssertionError: '/session/ses_x/question/que_s1/reply' not found in
  ['/question/que_s1/reply','/question/que_s2/reject']`）；恢复分支后 strict=True 收到
  session-scoped、strict=False 仍只收 legacy（两分支互斥、双向断言）。
- **复跑**：见下方「adapter 复跑（跟进）」。

### adapter 复跑（跟进，2026-12-08）

- `test_reports/qfix_20261208/followup_session/` — `test_question_cross_process_routing.py` +
  `test_compat_opencode.py` + `test_question_runtime.py` + `test_governance_file_tools.py`
  → PASS（**70 passed**，exit 0）。
- `test_reports/qfix_20261208/followup_u0_backend/` — `test_u0_kernel_backend_r13_5.py`
  → PASS（**22 passed**，exit 0）。
- `test_reports/qfix_20261208/followup_u0_bridge/` — `test_u0_bridge_terminal_routes.py -k question`
  → PASS（**2 passed, 31 deselected**：桥级 strict=True session-scoped + legacy 对照，exit 0）。
- `test_reports/qfix_20261208/followup_bridge_strict_red/` — 受控 RED（强制 legacy 分支）：
  `test_green_question_strict_backend_session_scoped_forwarding` → FAIL（rc=1），证明判据非恒真。

### 经验教训

- 进程内 module-level registry 在多进程拓扑下必须显式按「持有该状态的进程」路由；单进程单测无法暴露此类分叉。
- 新判据须落在真实拓扑形状（session 维度）而非「同进程能跑通」。
- 修复证据必须与判据口径严格对应：legacy 默认 backend 的通过不能冒充 strict backend 的修复证据。

## 第六章 执行与核验台账（主线程回填）

| 角色 | subagent_type | task_id（逐字） | 结果 |
|---|---|---|---|
| 修复执行单元 | general | `ses_dac1ffed7ffeR2gDiohQX0Xn1B` | 实现三文件改动 + 新用例 + 变更档；后续同 task_id 续接补齐 GN-004 偏差（strict=True 桥用例 + 文档更正） |
| 独立核验者 | GN-004 | `ses_dac13a4f2ffeDXLRsP6vDTmNlM` | 全局判定=**部分闭合**；无硬阻断 / 无 SOFT_BLOCK；2 项低强度 DEVIATION（已由修复单元续接修正） |

- 主线程勘察证据源：`C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs\app.2026-12-08.log`（web 侧 502 + 内核 404 question_not_found）+ `modules/模块i_EurekaProkaryon/data/truth_eureka.db`（seq143→144 差值 300011ms 证 ask 真挂起期间 reply 仍 404）。
- 修复有效性运行期前提：桥进程须 `EUREKA_KERNEL_BACKEND=prokaryon`（`start_dev.py` 默认置位；代码默认值仍为 `opencode`）。
- **未闭合（显式登记）**：真实 router 主进程 + shard 子进程拓扑下的受控重启活体 e2e 未执行（属证据不足，非修复缺陷）；prokaryon 非 session 端点 `/question/:rid/reply|reject` 保留为兼容残余（桥已改投 session-scoped，无已知外部调用者）。
- 未触及 `public/**`、未新增 `errors.ERROR_CODES`。

## 第七章 活体验证（受控重启 + 机器驱动两进程 e2e，2026-12-08）

| 角色 | subagent_type | task_id（逐字） | 结果 |
|---|---|---|---|
| 活体验证单元 | general | `ses_dac06f7b2ffeKi4isWY5o26gQ3` | **PASS**（机器驱动两进程全链；证据 `test_reports/mdlt/prokaryon_question_live/reply_arm_20261208_1248/`） |

- 受控重启（仅按本实例 PID/端口 owner，无按名清场）：核 router 22632→**10552**（+shard 16548→**19856**）、桥 22944→**23324**、HSG 22980→22848；健康 `:23336/healthz ok/ready`、`:8770/healthz kernelChannel=up`。
- 运行期前提确认：桥 `backend=prokaryon, source=explicit, strict=true`（修复分支生效）。
- 活测：session `ses_npe2hbz2c7fin45uyb4qnfwj`（deepseek-flash）→ `question.v2.asked` **seq12**（`que_z2x4cq74p3rzogudwa6zhts3`，tool.callID `call_00_wHoA...`）→ 桥 `POST /api/session/<sid>/question/<rid>/reply` body `{"answers":[["是"]]}` → **HTTP 200（18ms）** → `question.v2.replied` **seq13**（answers=[["是"]]）。反证：无 `rejected reason=timeout`、日志 `question_not_found` 命中 0。asked 由 shard 进程写入、reply 经 router 转发到属主 shard——成功本身即证修复生效（旧代码只会 404）。
- 栈已恢复健康供人类使用；未误杀他路。
- **残余（显式登记，不静默）**：本臂为**桥直连**活测（非 GUI 卡点击）；GUI 卡点击 / reject / timeout 臂与正式 adapter recipe 执行仍记为残余（前者走同一桥回传路径，风险已大幅收敛，但未逐一复证）。`--target chatbox` 下 eureka 三服务经 detached 启动器拉起、不被 start_dev state 跟踪（与重启前同形）。
