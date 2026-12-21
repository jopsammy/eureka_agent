---
timestamp: "2026-12-08 00:00:00"
issue_id: "模块i-20261208-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/question_runtime.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/builtin_tools.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_question_runtime.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_question_cross_process_routing.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_compat_opencode.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_f702_kernel_safety_valve.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_a1_model.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_builtin_tools_agent.py"
  - "d:/eureka_agent/modules/模块0_核适配层/f34_hang_guard.py"
  - "d:/eureka_agent/modules/模块0_核适配层/f34_eureka_guard.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_f34_hang_guard_logic.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_f34_eureka_guard.py"
affected_modules: ["模块i", "模块0"]
---

# question 绝对等待与根会话限定

## 第一章：问题分析

### 问题现象

1. **question 有 300s 时间墙**：`question_runtime.ask()` 在未显式传 `timeout_s` 时，`_resolve_timeout` 回退 `DEFAULT_TIMEOUT_S=300`，`_await` 到达 deadline 后发 `question.v2.rejected reason=timeout` 并抛 `question_timeout`。这与「question 是第一等交互手段、永续等待人类答复」的需求冲突——人类超过 5 分钟后回复会被丢弃。
2. **执行安全阀会吃掉 question 等待**：`execution._start_safety_watchdog` 的 V1（`safety_progress_timeout_s` 默认 1200s，无进展）与 V2（`safety_run_wall_clock_s` 默认 7200s，墙钟）在 question 阻塞等待期间把「无进展 / 长墙钟」当 hang，`_trip` 会 `cancel_event.set()+halt.set()` 直接杀掉正在等待人类的 turn。若仅「临时跳过」，人类等待 X 秒后回复，V1/V2 会把这段等待计入预算，导致回复后立刻误杀。
3. **子会话暴露了 question 工具**：`builtin_tools._PRODUCTION_TOOL_NAMES` / `TOOL_SPECS` 含 `question`，且 `_turn_system_and_tools` 对所有会话统一下发，子会话（`task` 派生的 subagent 会话）模型侧也能看到并调用 `question`。需求是「子会话根本不暴露 question，不是调用时拒绝」。
4. **F34 看护会把挂起 question 当 hang**：`f34_hang_guard` 把 `question.v2.*` 归入 `NON_ACTIVITY_EVENT_TYPES`（不计活动），而 prokaryon 无 `GET /question`（`pending_questions()` 对 prokaryon 恒返回 `[]`），因此「等待人类答复」的会话既无活动、又不被识别为 awaiting → 可能被 `_candidate` 判为可仲裁 hang 并被 terminate。

### 影响范围

- 模块i（Prokaryon 核）：question 运行时、执行安全阀、工具下发面。
- 模块0（核适配层）：F34 hang / eureka 守卫。

### 根因分析

- A：`_resolve_timeout` 把「无显式 timeout」硬编码为 300s；`_await` 强制 deadline。
- B：看护线程只用 `now - progressed` / `now - started` 判超，未扣除 question 等待时长。
- C：工具下发面没有按会话层级（根/子）过滤，`question` 对所有会话可见。
- D：守卫把 question 事件当噪声，且 prokaryon 无 awaiting 数据源，未从事件流自建「question 挂起」状态。

## 第二章：修复方案

### A. question 绝对等待（question_runtime.py）

- `_resolve_timeout(timeout_s)`：**仅显式正 `timeout_s`（测试用）** → 采用（夹到 `(0, 3600]`）；缺省/`None`/非正 → **返回 `None`（无 deadline，永续等待）**。环境变量 `EUREKA_QUESTION_TIMEOUT_S` **不再影响** question 等待（A-1：绝对等待不得被 env 静默旁路）。保留「显式短 timeout 测试能力」。
- `_await(service, session, pending, timeout: float | None)`：`timeout is None` 时不设 deadline，仅短轮询检测 `event` / halt / terminal / cancel_event；`timeout` 为正时保留原 deadline 分支（含边界竞态：答复与 deadline 同时到达优先采纳答复）。
- 可中断等待不变：短轮询 `_POLL_S`，`_is_cancelled` 仍生效；`finally` 仍从 `_PENDING` 清理；reply/reject 正常唤醒并发 `question.v2.replied/rejected`。
- 生产路径 `builtin_tools._run_question` 维持 `ask(context, questions)`（不传 timeout）→ 默认永续等待。

### B. 安全阀冻结/扣除 question 等待（execution.py + question_runtime.py）

- `SessionState` 增加 add-only 内部字段：
  - `question_waiting_depth: int = 0`（嵌套计数）
  - `question_wait_started_mono: float = 0.0`（当前等待区间起点）
  - `question_wait_accum_s: float = 0.0`（已结束等待区间的累计秒）
- `question_runtime.ask` 在进入 `_await` 前调用 `_wait_begin(session)`，在 `finally` 中调用 `_wait_end(session)`；二者在 `session.lock` 下更新上述字段（无 `lock` 属性的 fake session 直接 no-op，保持既有单测兼容）。
- `_start_safety_watchdog` 计算 V1/V2 时扣除等待时长：
  - `wait_total = question_wait_accum_s + (now - question_wait_started_mono if depth>0 else 0)`
  - V1 判据：`(now - progressed) - wait_total >= progress_s`
  - V2 判据：`(now - started) - wait_total >= wall_s`
  - **V3（RSS/avail 资源）保持不变**——资源墙非时间墙，等待人类不应豁免内存/资源超限（资源超限代表真实系统风险）。
- 语义：等待期间 effective 已用量被冻结在进入等待时的值；人类等待 X 秒后回复，V1/V2 预算按「原剩余额度」继续，不会因累计等待而立即误杀。对其它 turn 计时无影响（无等待时 `wait_total=0`，公式退化为原式）。

### C. 仅根会话暴露 question（execution.py；builtin_tools.py 深防可选）

- 新增子会话判定：`parent_id` 非空 **或** `metadata.task_depth > 0`。
- `_turn_system_and_tools`：算出 `tools` 后，若会话为子会话，则从 tools 中**剔除** `question`（连 tool spec 都不出现）；为空则 `None`。system_text 不变。与既有 `effective_tool_names` / `restrict_tools` 过滤协同（子会话过滤在前，restrict 收窄在后，互不破坏）。
- 深防（可选、非用户可见面）：`_run_question` 若检测子会话上下文直接调用，返回 typed error（不阻塞）；用户可见面以「工具不存在」为准。

### D. F34 看护不判挂起 question 为 hang（f34_hang_guard.py；eureka_guard 继承生效）

- `SessionEntry` 增加 `question_pending: bool = False`（add-only；`to_dict` 记录 `questionPending`）。
- `apply_events` 依据事件类型维护该标记：`question.asked` / `question.v2.asked` → `True`；`question.replied/rejected`（含 v2）→ `False`；`session.status` 为 idle/terminal 或 `session.deleted` → `False`（turn 结束即清）。
- `_candidate`、`_awaiting_in_subtree`、`_descendants_safe` 把 `question_pending` 视同 `awaiting human`（不引入第二真相源、不跨模块 import；仅消费内核事件流）。
- `f34_eureka_guard` 继承上述逻辑，无需单独改（除非其覆写点需对齐）。

### 替代方案与否决

- 仅「临时跳过 V1/V2」：否——人类等待后回复会被累计等待误杀，不满足需求。
- 子会话调用时拒绝（而非不暴露）：否——需求明确要求用户可见面为「工具不存在」。
- F34 守卫仅登记残余不改：当前未运行，但需求「任何墙都不杀」，且改动局部、可测，故实现。

### 风险评估

- B 引入会话级等待字段与看护线程读取：需在同一 `sess.lock` 下读写，避免竞态；无等待时公式退化，不影响既有 turn 计时用例。
- C 过滤在下发面生效，可能影响「根会话」以外既有工具面测试；需确保根会话仍含 question、restrict/agent 绑定用例不受影响。
- D 新增标记需在 replied/rejected/idle/terminal 各处清除，避免残留导致永不仲裁；测试覆盖清除路径。

## 第三章：实现步骤

- [ ] A：改 `question_runtime._resolve_timeout` / `_await` / `ask`（无 deadline 默认 + 等待标记挂接）。
- [ ] B：`execution.SessionState` 增字段；`_start_safety_watchdog` V1/V2 扣除 wait；V3 不变。
- [ ] C：`execution._turn_system_and_tools` 按子会话剔除 question；`builtin_tools._run_question` 深防（可选）。
- [ ] D：`f34_hang_guard.SessionEntry.question_pending` + `apply_events` 维护 + `_candidate`/`_awaiting_in_subtree`/`_descendants_safe` 视同 awaiting。
- [ ] 测试：A/B/C（模块i）、D（模块0）先红后绿；复跑既有相关用例；经 `test_reports/_harness/test_entry_adapter.py` 取证。
- [ ] closeout：填第四章结果、状态改「已完成」。

## 第四章：预期效果

### 验证方式

- A：无显式 timeout 时 `ask` 不带 deadline，长时间后 reply 仍唤醒并 emit `question.v2.replied`；显式短 timeout 未答复仍返回 `question_timeout`（保留测试能力）。
- B：缩小 V1/V2 阈值注入，构造 question 等待超过阈值 → 修前触发 cancel/halt、修后不触发；reply 后预算按剩余继续、短时间正常完成；V3 资源路径回归不变。
- C：子会话 `_turn_system_and_tools` 下发 tools 不含 question；根会话含 question；restrict/agent 绑定用例不变。
- D：挂起 question 的会话不被 hang 终止；replied/rejected/idle/terminal 后恢复可仲裁。

### 回滚方案

- A：恢复 `_resolve_timeout` 默认 300s 与 `_await` 强制 deadline。
- B：删除 `SessionState` 三个等待字段及 watchdog 扣除逻辑，恢复原 `now - progressed/started`。
- C：移除 `_turn_system_and_tools` 子会话过滤。
- D：移除 `question_pending` 字段与相关判据。

## 第五章：结果（实现后回填）

### 5.1 实现结果（A/B/C/D）

- **A 绝对等待**（`question_runtime.py`）：`_resolve_timeout` 仅显式正 `timeout_s` 给 deadline、否则 `None`，且**不读 env**（`question_runtime.py:83`）；`_await` 增加 `timeout is None` 无 deadline 分支，仅短轮询 + `_is_cancelled`（`question_runtime.py:286`）。显式正 timeout 仍夹到 `(0,3600]`，保留短超时测试能力。生产 `_run_question` 维持不传 timeout（`builtin_tools.py:1834`）。
- **B 安全阀扣除等待**：`SessionState` 新增 add-only 三字段（`execution.py:613-615`）；`question_runtime._wait_begin/_wait_end` 在 `session.lock` 下记账、无 lock 的 fake session no-op（`question_runtime.py:187/205/266/269`）；看护线程 V1/V2 判据扣除 `wait_total`、V3 逐字不变（`execution.py:2414-2440`）；等待记账按 turn 重置（turn 起点 `execution.py:2180-2182`、run 重置 `execution.py:2010-2012`）。
- **C 仅根会话暴露 question**：`_is_child_session` + `_strip_question_for_child`（`execution.py:51/65`）；`_turn_system_and_tools` 子会话剔除 question，根会话返回原对象保 `tools is TOOL_SPECS`（`execution.py:90`）；restrict 重建后再次剔除（`execution.py:2599`）；`builtin_tools._run_question` 子会话深防返回 `tool_not_allowed`、不阻塞（`builtin_tools.py:1822-1824`，判定 helper `builtin_tools.py:1030`）。
- **D F34 守卫**：`SessionEntry.question_pending`（`f34_hang_guard.py:1219`）；事件类型常量 + `_session_status_is_terminal`（`:147/1004`）；`ingest_status` idle 清标记（`:1614`）；`apply_events` 按事件维护（`:1697`）；`_entry_awaiting` 视同 awaiting，`_descendants_safe`/`_awaiting_in_subtree`/`_candidate` 复用（`:1870/1885/1892/1931`）。`f34_eureka_guard` 未覆写相关方法，经 `super().tick()` 继承生效，无需改。

### 5.2 测试结果（经唯一入口适配器，run-scoped 取证）

- 新增核心测试 `test_question_specialization.py`：RED（旧代码）exit=1（8 failed）；GREEN **15 passed**。独立复核复跑同样 15 passed（证据 `test_reports/question_specialization/verify_core_new_20261208`）。
- 新增守卫测试（`test_f34_hang_guard_logic.py` D01–D05）：RED exit=1（`SessionEntry` 无 `question_pending`）；GREEN **34 passed**。独立复核复跑 34 passed（证据 `test_reports/question_specialization/verify_d_logic_20261208`）。
- 复跑既有（独立复核 PASS）：`test_question_runtime.py`、`test_f702_kernel_safety_valve.py`（session cwd）；及其余既有套件由实现叶经适配器全绿（`test_question_cross_process_routing.py`/`test_execution.py` 需 cwd=模块目录，属 `router.py` sys.path 运行前置，非回归）。

### 5.3 绝对等待语义边界与残余

- **语义**：`question.ask` 默认无 deadline，永续等待，直到人类 reply/reject 或会话 halt/terminal/cancel；**env `EUREKA_QUESTION_TIMEOUT_S` 不再影响等待**（仅显式 `timeout_s` 测试参数生效）。等待期间 V1/V2 预算冻结，结束后按剩余额度继续；**V3 资源墙保留**（资源超限代表真实系统风险，不因等待豁免）。
- **已知残余（不在本次范围）**：`question_runtime._PENDING` 为**进程内** registry——若内核进程在 question 挂起期间重启，挂起请求随进程丢失，重启后对旧 request_id 的 reply 会 **404（question_not_found）**。这是「in-process 挂起」的固有限制，属内核重启语义，非本需求「时间墙」范畴。
- **工具面**：子会话「工具不存在」为用户可见面（不下发 spec）；dispatch 深防拒绝仅兜底伪造调用。
- **判定口径**：本项为局部多文件改造，无对应活跃任务四锚 spec，按局部改造处理；不涉全局现状大状态；G2 由主线程在 `current-note.md` 记 G2 段（首屏七字段不变）。

### 5.4 边界确认

- 未触及 `public/**`（无契约变更，无需 s0601）。
- 未新增 `errors.ERROR_CODES`（复用既有 typed error）。
- 未重启/未 kill 任何运行中 dev 栈、核、桥；未按进程名清场。

### 5.5 GN-004 收紧登记（A-1 / A-2 / G-1 / B-1）

- **A-1 env 旁路已消除**：`_resolve_timeout` 仅认显式 `timeout_s`（测试用），**不再读 `EUREKA_QUESTION_TIMEOUT_S`**（`question_runtime.py:83`）；生产 `_run_question` 不传 → 永续。选择「首选 = 移除 env」：env 静默改语义会破坏「绝对等待不可被旁路」硬需求，且无生产消费方需要它。
- **A-2 死常量已处理**：删除 `DEFAULT_TIMEOUT_S=300.0`（原 `question_runtime.py:39`）；`_MAX_TIMEOUT_S=3600.0` 仅用于夹显式测试参数。全仓无 `question_runtime.DEFAULT_TIMEOUT_S` 引用（`model_runner`/`provider_runner_pool` 的同名常量属各自模块，无关）。
- **G-1 行号按当前真实行校正**：`builtin_tools` 深防 = `1822-1824`、生产 ask = `1834`（helper `_session_is_child` = `1030`）；`question_runtime` `_await` = `286`、`_wait_begin/_wait_end` = `187/205`、ask 内挂接 `266/269`。
- **B-1 登记为已知安全偏差（不改代码）**：V1 在 question 等待期按「全额扣除等待」实现——若等待前已接近预算，回复后立即触发属预期（安全侧偏严，不构成旁路）；V2 墙钟兜底仍在，V3 资源墙不豁免。

## 第六章：执行与活体核验台账（主线程回填）

| 角色 | subagent_type | task_id（逐字） | 结果 |
|---|---|---|---|
| 实现单元（A/B/C + 守卫 D，含内嵌两叶） | general | `ses_dabd00e5affex3clDtN6n1Uyry`（叶 core A+B+C `ses_dabcb8fdaffeGJ2OpGp19DTh4e`；叶 guard D `ses_dabcb4c21ffe8lK2kPJbwx6rj6`） | 实现 + 收紧 + 变更档 |
| 独立核验 | GN-004 | `ses_dabbd260bffedCf45X2bI8GMfZ` | **CAUTION-PASS**（无硬阻断/SOFT_BLOCK/强制 DEVIATION；4 观察项已由续接收紧 3 项） |
| 活体验证（受控重启 + 根会话 question） | general | `ses_dabb298aeffewFsI3cBTwpT0Lr` | **PASS**（证据 `test_reports/question_specialization/live_20261208/`） |

- **受控重启**：核 10552 → **3276**（新 shard 6348；创建时间晚于全部改动 mtime，确证加载新代码）；桥 23324 `backend=prokaryon strict=true`；electron 19772。仅按本实例 PID 树精确终止，未按名清场，未误杀他路。
- **根会话活测 PASS**：session `ses_6y5rwvay22yskfpysfpwldl4` → `question.v2.asked` **seq16**（`que_xr6bup6kf2v6yvgwqks6tcwf`）→ **等待 78s 未回**（无 terminal/deleted、无 `rejected reason=timeout`、rm_session/terminal 计数 0）→ 桥 `POST /api/session/<sid>/question/<rid>/reply {"answers":[["是"]]}` **HTTP 200** → `question.v2.replied` **seq17** → 回合续跑至 `session.terminal`。无 `question_not_found`/新 502。
- **子会话不暴露 question**：部署代码只读探针确认 root 15 tools 含 question；child(parent_id)/child(task_depth) 均 14 tools 无 question（wire 层由 `test_question_specialization.py` 覆盖）。
- **残余（显式，不静默）**：① >300s 绝对等待尺度 soak 未做（300s 截止已移除+单测证明；78s 活测不独立区分新旧）；② 真实 V1=1200s/V2 墙钟冻结 soak 未做（in-process e2e + 单测证明）；③ 内核重启期间挂起 question 丢进程内 `_PENDING`→旧 rid reply 404（已知语义，非时间墙范畴）；④ F34 守卫当前进程未起（代码就绪、单测覆盖）；⑤ 活测 reply 直连桥未走 Cherry UI（HTTP200+replied 为更强证据）；⑥ 本次为 bespoke live probe，未注册为正式 MDLT recipe（无 manifest）。


