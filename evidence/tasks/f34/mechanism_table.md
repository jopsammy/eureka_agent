# f34 · Subagent 卡死判定与掐断机制表（mechanism_table）

> **性质**：机制事实表（人类明确要求）。**参数与判定逻辑以当前代码为准**（逐项读取 `modules/模块0_核适配层/`、cherry 主进程、opencode 核源码），不凭文档抄写。
> **日期**：2026-11-04（f34「做干净」叶）。
> **读法**：A 段回答「什么情况下判 subagent『呆了』」；B 段回答「用什么机制掐断」；C 段把「条件 → 判定 → 动作 → 证据」串成一张表；D 段是本批 live 实际使用的短窗参数；E 段是诚实边界。
> **代码基线**：`f34_hang_guard.py` / `f34_eureka_guard.py` / `f34_session_mapping.py`（工作树现值）；cherry `EurekaAgentService.ts` / `F34EMainActionServer.ts`；核 `cancel-reason.ts` / `task.ts` / `session.ts` / `run-state.ts`。

---

## A. 什么情况下判 subagent「呆了」

### A.1 核心判据（F34-D/F34-E 共用基类）

| # | 条件 | 精确参数 / 规则 | 代码 file:line | 对应测试 |
|---|---|---|---|---|
| A-1 | **活动信号**（唯一判据 = 无增量，不是总时长） | 计活动：`message.part.delta`、`session.next.*.delta`、`session.next.tool.progress`、非仲裁注入的 `message.part.updated`。**不计**：`session.status/idle/updated/created/deleted`、`server.*`、permission/question 生命周期、`metadata.arbiter=true` 注入、`cancelReason.source∈{arbiter,engine,interrupted,human}` 的 abort part、`session.next.tool.success/failed`（只更新 in-flight） | `f34_hang_guard.py:97-120`（白名单）、`:656-696`（classify_event）、`:1302-1341`（apply_events） | `test_f34_hang_guard_logic.py:391`（A-04 词表 12 类）、`:335`（A-03 活跃长任务）、`test_f34_hang_guard_integration.py:437`（仲裁注入不计活动） |
| A-2 | **busy**（只有非 idle 才可能被仲裁） | `busy := /session/status` 的 `type != "idle"`（`retry` 也算 busy） | `f34_hang_guard.py:1239-1249` | `test_f34_hang_guard_logic.py:488`（A-06 idle 永不仲裁）、`:764`（A-N6 retry 算无活动） |
| A-3 | **silence 窗口** | 默认 `window_ms=900_000`（15min）；每会话可被父 task part 的 `hangWindow` 覆盖；范围 `[1_000, 86_400_000]`ms | 默认 `:85`；上下限 `:91-92`；解析 `:1347-1440`（先 `state.input.hangWindow`，再 `metadata.hangWindowMs`，再 task part `metadata.hangWindowMs`） | `test_f34_hang_guard_logic.py:783`（A-N7 生效）、`:826`（非法值回落）、`:885`（root 严格） |
| A-4 | **warm-up / stream frontier** | 新播种会话在 `now-seeded_at >= window` 前不判；SSE 必须已 ready，且 `now-max(seeded_at, readyAt) >= window` | `:1558-1565` | `test_f34_hang_guard_logic.py:864`（重播种 warm-up）、`:964`（stream 无帧不得终止） |
| A-5 | **会话窗口** | `now-max(last_activity, grace_until) >= window` | `:1568-1570` | `test_f34_hang_guard_logic.py:275`（A-01 冻结触发）、`:446`（A-05 多级+grace） |
| A-6 | **树级活动豁免** | `tree_last_activity = max(自身 + 全部后代 last_activity)`；`now-tree_last >= window` 才继续。**任一后代活跃 ⇒ 祖先豁免** | `:1482-1493`（树活动）、`:1571-1573`（候选判据） | `test_f34_hang_guard_logic.py:315`（A-02 父等待活跃子）、`:335`（A-03 活跃长任务）、`:740`（A-13 长期活跃只告警） |
| A-7 | **后代安全** | 后代必须 known、非 busy、非 awaiting、无委派环；否则不终止（fail-closed） | `:1495-1508`（`_descendants_safe`）、`:1510-1515`（子树 awaiting） | `test_f34_hang_guard_logic.py:614`（未知后代 fail-closed） |
| A-8 | **awaiting_human** | 自身或子树任一 pending `/permission` 或 `/question` ⇒ 不仲裁；两个源任一不可达 ⇒ `undecidable`（fail-closed） | 采集 `:1277-1297`；候选排除 `:1552-1555`；子树 `:1510-1515` | `test_f34_hang_guard_logic.py:501`（A-07 自身+祖先豁免）；`test_f34_eureka_guard.py:1102`（awaiting + 活跃长任务） |
| A-9 | **in-flight part** | tool part `status=running` ⇒ `in_flight_part=True`；`completed/error` ⇒ False。**只影响根严格级**，普通子会话仲裁不因 in-flight 豁免 | `:1336-1341` | `test_f34_hang_guard_logic.py:885`（root strict 需要无 in-flight）；本批 `ROOTGATE` 真实样本 |
| A-10 | **深度规则 / deepest eligible** | 深度 = 从「无父或父不在注册表」的根 BFS 计算（根 depth=0）；候选排序 `(-depth, last_activity_ms, session_id)`，即**最深优先**，同深取最久无活动，再 id 字典序 | `:1132-1164`（BFS depth/环）、`:1585-1595`（候选三元组）、`:1634-1635`（sort 取首个） | `test_f34_hang_guard_logic.py:587`（A-10 deepest + subtree mode） |
| A-11 | **grace（一次性过渡窗）** | 终止目标 T 后，仅对**直接父** P 授予 `graceMs`（默认 `30_000`ms）；P 的窗口自 `max(last_activity, grace_until)` 起算，**仅一次** | 默认 `:87`；授予 `:1906-1909` | `test_f34_hang_guard_logic.py:446`（A-05） |
| A-12 | **confirm（终止确认）** | 发出 terminate 后轮询 `/session/status`，`confirmMs`（默认 `5_000`ms）内变 `idle` 才 `confirmed=true`；未确认重试 1 次，再失败 ⇒ `unconfirmed/escalated`（**不自称成功**） | 默认 `:88`；确认 `:1716-1734`；降级 `:1878-1901` | `test_f34_hang_guard_logic.py:562`（A-09 失败降级）、`test_f34_hang_guard_integration.py:502`（I-failure） |
| A-13 | **root 模式** | `root_mode=strict`（默认）：普通窗口**不终止根**；须 `tree_silence >= root_strict_windows × window` 且 `not in_flight_part` 才允许终止；`root_mode=never` 则永远只告警；无 stream 时根终止 fail-closed | `:205-207`（配置）、`:1641-1689`（判定）、`:1642-1654`（no-stream fail-closed） | `test_f34_hang_guard_logic.py:885`（3 窗 + 42 上限）、`:905`（never 只告警）、`:951`（no-stream fail-closed）；本批 `ROOTGATE` 真实样本 |
| A-14 | **root 尝试上限** | 根终止/起搏尝试上限 `max_root_attempts=42`；达到后 `escalate_root`（交人类） | `:90`、`:207`、`:1679-1689` | `test_f34_hang_guard_logic.py:885` |
| A-15 | **心跳 stale（检测器自身）** | `now-asOfMs > stale_factor × tickMs` ⇒ `blind`；heartbeat 缺失 / pid 不存活 / `state=stopped` 亦 `blind`。**blind 不得报「无异常」** | 默认 `stale_factor=3`、`tick=5_000`；`f34_hang_guard.py:2236-2283`；`f34_hang_guard_standalone.py:117-136` | `test_f34_hang_guard_logic.py:528`（A-08 blind=红）、`test_f34_hang_guard_integration.py:580`（I-freshness） |
| A-16 | **stream stale** | SSE 未连接超过 `stream_connect_grace_ms=15_000` 或帧间隔 `> stale_factor × tickMs` ⇒ `undecidable`（不看就判） | `f34_hang_guard.py:197`、`:1085-1107`、`:2058-2067` | `test_f34_hang_guard_logic.py:547`（A-08b）、`:964`（connect 无帧） |
| A-17 | **guard 缺席** | 看护进程独立于核（I2）；guard 死 ⇒ heartbeat 变 blind（红）；外部 `--watch` 以 freshness/进程状态为准，连续 `watch_miss_threshold=3` 次失明即精确重启，`watch_max_restarts=5`，预算耗尽写 `watch_exhausted` 并退出 1 | `f34_hang_guard.py:2236-2283`；`f34_hang_guard_standalone.py:165-231`（watch）、`:139-163`（--stop 精确 PID）、`:235-292`（detached launch）、参数 `:326-331` | `test_f34_hang_guard_integration.py:612`（watch respawn→exhaust）、`:661`（detached flags/status）、`:580`（freshness） |
| A-18 | **所有权作用域** | 只监控本工程/本树：`scope_directory`（默认工程根）/ `scope_project_id` / `root_session_id`（树过滤）；eureka 侧先取 `agent=eureka` 根 + 全部后代 | `f34_hang_guard.py:214-216`、`:1111-1125`、`:1197-1221`；`f34_eureka_guard.py:568-597` | `test_f34_hang_guard_logic.py:980`（root 过滤）、`test_f34_eureka_guard.py:1055`（非 eureka/越界排除） |
| A-19 | **资源护栏** | 单进程 RSS `>1_024MB` 或系统 avail `<6_144MB` ⇒ `resource_guard_stop` 停手上报 | `f34_hang_guard.py:226-230`、`:1973-1986`、`:2032-2046` | `test_f34_hang_guard_integration.py:580`（freshness/资源同源）；本批资源记录见 SUMMARY |

> **「呆了」的最终谓词**（B0 §1.1 的代码实现）：`busy AND !awaiting AND known AND window warm-up 满足 AND 会话 silence≥window AND 树 silence≥window AND 后代安全 AND（非根 或 root_strict_met）`。见 `f34_hang_guard.py:1545-1577` + `:1641-1689`。

---

## B. 用什么机制掐断

| # | 动作 | 机制 | 代码 file:line | 对应测试 |
|---|---|---|---|---|
| B-1 | **主路径：Cherry 主进程动作链（F34-E 优先）** | 守卫把核 `ses_*` 映射为 Cherry `session_*`（只读 `agents.db`），POST 主行动 `/terminate`（`scope=subtree`、`driver=guard`、稳定 `idempotencyKey`）→ 主进程 `terminateClusterNode` → 真实 `TerminalRecord` | 映射 `f34_session_mapping.py:176-260`（`SessionMapper.resolve`）、`:378-387`（`mode=ro` + `PRAGMA query_only=ON`，零写）；守卫 `f34_eureka_guard.py:759-806`、`:1271-1418`；主行动 `F34EMainActionServer.ts:238-247`、`:251-272`、`:369-379`；cherry `EurekaAgentService.ts:5669-5797` | `test_f34_eureka_guard.py:1380`（主行动优先）、`:1524`（透传 record）、`:1623`（无 record 不伪造）、`:2597`（映射生效）、`:2895`（driver=guard）；`F34EMainActionServer.test.ts:668/685` |
| B-2 | **direct 路径：核 `/session/:id/terminate`（F34-D / 主行动不可用时兜底）** | `POST /session/{id}/terminate`，payload `{mode:"subtree", reason:"hung", silenceMs}`；核递归取消后代 | `f34_hang_guard.py:589-597`（HTTP）、`:1817-1969`（terminate_session）；核 `session.ts:946-955`（`cancelBackgroundJobs(recurse=true)`）、`run-state.ts:110` | `test_f34_hang_guard_logic.py:562`、`:587`；`test_f34_hang_guard_integration.py:349/502`；`test_f34_eureka_guard.py:2115`（主行动失败→核兜底） |
| B-3 | **最深优先** | 候选按 `(-depth, last_activity, id)` 排序，先掐最深静默叶；逐层向上 | `f34_hang_guard.py:1585-1595`、`:1634-1635` | `test_f34_hang_guard_logic.py:587`（A-10）；本批 T3 live 实测终止顺序 `depth3 → depth3 → depth2` |
| B-4 | **父通知：结构化 terminal 投影（禁裸 prompt）** | 非根目标：终止后只发 `parent_notification_skipped`（`via=structured_terminal_projection`、`userMessagesAdded=0`、`parentInterrupted=false`）；有 record 时携带 7 字段 terminal 投影；**不调用桥 `/prompt`、不发父/根裸 user message** | `f34_eureka_guard.py:98-99`、`:994-1068`、`:1215-1247`；`_post_terminate` 仅在 `!confirmed` 或 root 时特殊处理 | `test_f34_eureka_guard.py:1154/1236`（只发结构化投影）、`:1735`（fallback 退役）、`:1935`（record 缺失也不发 prompt）；本批 T3/T2 live `fallback=0 / prompt=0 / parent_delta=root_delta=0` |
| B-5 | **父解锁：核 task-result continuation（M3）** | 后台 task 被终止后，核向父会话注入 `synthetic:true` + `metadata.taskResult:true` + `metadata.frameId` 的 tool_result continuation（不是 child→parent 裸 prompt）；前台 task 则 task part 直接 settle，父会话恢复 | 核 `tool/task.ts:66-68`（background）、`:144`、`:275-282`（无 terminal 不伪造）、`:292-293`（synthetic + taskResult + frameId） | 本批 CASE0（后台 stdout-hold）：新 user 消息 = synthetic task_result + frameId 同帧；CASE0FG2（前台）：parent task part settle 且 root 恢复；`test_f34_eureka_guard.py:2026`（synthetic continuation 标记） |
| B-6 | **归因 record（闭集）** | 真实 `TerminalRecord`：`driver=guard ⇒ actor=guard / state=failed / cause=arbitrated`；守卫投影锚定核 record `frameId`，并并列保留 `terminalAttribution.record` 与 `mismatch`；不改写核 record | 核闭集 `cancel-reason.ts:66-71`；cherry `EurekaAgentService.ts:4989-4999`、`:5682`、`:5785-5797`；守卫投影 `f34_eureka_guard.py:874-947`、`:949-992`；主行动 `F34EMainActionServer.ts:33-34`、`:238-247`、`:378` | `test_f34_eureka_guard.py:2950`（mismatch=false）、`:2895`（driver 声明）；`F34EMainActionServer.test.ts:203/241/668/685`；本批 T3 live 3/3 record `guard/failed/arbitrated`、`mismatch=false` |
| B-7 | **失败回退（不自称成功）** | 终止 500/404/不可达 ⇒ `state=unconfirmed`、`confirmed=false`、`escalated=true`；主行动 timeout ⇒ 同 `idempotencyKey` 重取幂等缓存，成功不回落核直连、不发父消息；映射失败 ⇒ 跳过主行动 + 核直连兜底 + `mapping_missing` 诚实路径 | `f34_hang_guard.py:1849-1901`；`f34_eureka_guard.py:1319-1344`（timeout reconcile）、`:1428-1458`（fallback→kernel direct）、`:808-841`（mapping missing） | `test_f34_hang_guard_logic.py:562`；`test_f34_eureka_guard.py:2308`（timeout fallback）、`:2445`（timeout reconcile）、`:2115`（HTTP error fallback）、`:2723`（mapping missing 诚实） |
| B-8 | **幂等 / 重取** | 稳定 `idempotencyKey = f34e:<kernel_sid>:<uuid>`；主行动 timeout 用同 key 重取，避免「已成功仍回落」 | `f34_eureka_guard.py:1299`、`:1319-1344`；主行动透传 `F34EMainActionServer.ts:171-180`、`:263`、`:373` | `test_f34_eureka_guard.py:2445`；本批 `F34EMainActionServer.test.ts` 22 passed |
| B-9 | **动作范围** | 只 `abort/terminate`，禁 `delete`；`scope=subtree`（P1 契约）；子会话被终止后核递归取消其后代 | `f34_hang_guard.py:589-597`、`:1817-1969`；核 `session.ts:946-955` | `test_f34_hang_guard_logic.py:587`（mode=subtree）；`test_f34_hang_guard_integration.py:349` |
| B-10 | **资源/边界停机** | RSS/avail 越界 ⇒ `resource_guard_stop`；`deadline_s`/`max_iterations` 到点退出；pidfile 单实例 | `f34_hang_guard.py:1973-1986`、`:2032-2046`、`:2202-2222`；CLI `:2401-2402` | `test_f34_hang_guard_integration.py:612/661`；本批全部 live 脚本内置 deadline |

---

## C. 条件 → 判定 → 动作 → 证据（一张表）

| 场景 | 触发条件（可机判） | 判定 | 动作 | 证据（代码 + 测试/本批 live） |
|---|---|---|---|---|
| **子会话冻结** | busy 且 `now-last_activity ≥ window` 且树静默 ≥window 且无后代 busy/awaiting | 最深候选 → `terminate` | 终止该会话（subtree）→ 确认 idle → 父收结构化投影 | `f34_hang_guard.py:1545-1712`；A-01/A-05/A-10；本批 T3/CASE0 |
| **父等待活跃子** | 父 busy，但子树内任一后代有活动（tree_last 新鲜） | 不仲裁（树级豁免） | 无 | `:1482-1493`、`:1571-1573`；A-02/A-03/A-13 |
| **合法静默长工具** | busy + zero activity + 无 awaiting | 仲裁（**接受误杀**） | 终止 + ⑰ guidance（建议 hangWindow / 进度反馈 / 拆步） | `:122-130`、`:1767-1815`；A-03b；本批 CASE0/CASE0FG2 |
| **等待人类** | `/permission` 或 `/question` pending（自身/子树） | 不仲裁 | 无 | `:1277-1297`、`:1510-1515`、`:1552-1555`；A-07/A-07b |
| **retry 无 part** | status=retry（busy）、无新活动 | 计无活动 → 仲裁 | 终止 | `:1239-1249`、`:764`（A-N6） |
| **多级嵌套** | 最深叶先满足；终止后仅直接父获一次性 grace，父若继续静默则下一窗触发 | 逐层解链 | 叶→父→...→根 | `:1906-1909`、`:446`（A-05）；本批 T3 depth2 三层终止 |
| **根普通/严格策略** | 根为最深候选：`root_mode=never` 或 `tree_silence<3×window` 或存在 in-flight part | 普通/严格门未过 → **不终止根** | 只发 `root_strict_pending` / `root_escalation` 告警 | `:1641-1689`；A-13/A-14；本批 ROOTGATE 真实样本（reason 含 `in-flight part`） |
| **根严格级满足** | 根 busy、无 in-flight part、`tree_silence≥3×window`、attempts<42 | 允许终止根 | 终止根 + F34-E 根 continuation/起搏（`repacing`）；attempts+1 | `:1666-1707`、`:1952-1967`；`f34_eureka_guard.py:1093-1211`；**真实样本当前不可判定（需 provider 挂起）** |
| **根尝试耗尽** | `root_attempts≥42` | `escalate_root` | 交人类（不再自动终止） | `:1679-1689`；A-14 |
| **检测器失明** | heartbeat age > 3×tick / missing / pid dead / stopped | `blind`（红） | 外部 `--watch` 精确重启；预算耗尽上报 | `:2236-2283`；standalone `:165-231`；A-08/I-freshness |
| **stream 失明** | 未连接 >15s 或帧间隔 >3×tick | `undecidable`（不得判无异常） | 不终止；写心跳/事件 | `:1085-1107`、`:2058-2067`；A-08b |
| **终止失败** | terminate 5xx/404/不可达 | `unconfirmed / escalated` | 重试 1 次 → 如实降级；不自称成功 | `:1849-1901`；A-09/I-failure |
| **主行动超时** | 主行动 timeout，可能已成功 | 同 idempotencyKey 重取 | 成功即判成功；不回落、不发父消息 | `f34_eureka_guard.py:1319-1344`；`:2445` |
| **映射缺失** | 核 `ses_*` 在 agents.db 无法唯一映射 | `mapping_missing` | 跳过主行动 → 核直连兜底；零父 prompt | `f34_eureka_guard.py:779-841`、`:1285-1296`；`:2723` |
| **父级信号** | 子已终止且确认 | 结构化 terminal 投影 | `parent_notification_skipped` + task part cancelReason（无裸 prompt） | `f34_eureka_guard.py:994-1068`；`:1154/1236/1735`；本批 T3 `T3_2` 3/3 delivered / fallback=0 |
| **归因** | 终止 record 存在 | `guard/failed/arbitrated` 闭集 | 记录 record + mismatch | `cancel-reason.ts:66-71`；`EurekaAgentService.ts:4989-4999`；本批 T3-4 3/3 |

---

## D. 本批 live 实际参数（短窗；与默认值对照）

| 参数 | 默认（生产） | 本批 live（T3 / CASE0 / ROOTGATE） | 代码 |
|---|---|---|---|
| `window-ms` | 900_000（15min） | **8_000** | `f34_hang_guard.py:85`、`:2385` |
| `tick-ms` | 5_000 | **3_000** | `:86`、`:2386` |
| `grace-ms` | 30_000 | **500** | `:87`、`:2387` |
| `confirm-ms` | 5_000 | **2_000** | `:88`、`:2388` |
| `stale-factor` | 3 | 3（未改） | `:89`、`:2389` |
| `stream-connect-grace` | 15_000 | 15_000（未改） | `:197` |
| `root-strict-windows` | 3 | T3/CASE0：3（但 `--root-mode never`）；ROOTGATE：3 + `--root-mode strict` | `:206`、`:2394` |
| `max-root-attempts` | 42 | 42 | `:90`、`:2395` |
| guard `deadline-s` | 0（常驻） | **120**（T3/CASE0）/ 45（ROOTGATE） | `:2402` |
| guard `max-iterations` | 0 | **40**（T3/CASE0）/ 20（ROOTGATE） | `:2401` |
| 脚本硬 deadline | — | run_live 600s watchdog / root_gate 300s watchdog / channel A 420s / node 600s | 本批脚本 |

---

## E. 诚实边界（不得冒充绿）

1. **根严格级终止 + 自动起搏真实样本 = 当前不可判定**：严格级要求根 `busy`、**无 in-flight part**、`tree_silence≥3×window`——这对应「根模型调用/provider 挂起」而无可观测工具 part；无法用确定性真实模型注入稳定复现。本批只取得**真实根策略门样本**（busy + in-flight ⇒ `root_strict_pending`，根未被终止）。fake E-d 不作为真实证据。
2. **T3-5 的「node scope」变体仍待裁**：本批 T3-5 已闭合是**guard 驱动 subtree** 样本（每个后代各自有 terminal record）；UI `scope=node` 下后代是否必须补终态投影仍按 N6/N7/N13 待人类裁决，未被本表改成绿。
3. **guard 缺席**：guard 自身死亡由 heartbeat blind + 外部 `--watch` 兜底；若 guard 与 watcher 同时死亡，则无仲裁能力——这是结构性边界，不是「已覆盖」。
4. **静默长工具会被误杀**：这是产品有意接受的行为（⑰），不是缺陷；仲裁事件携带 guidance。
5. **abort 对子进程的收割**（D-U3）：核 abort 会取消会话/工具，但孙进程是否被 OS 收割不保证；本批已检查无 `time.sleep` 残留，但不把「无残留」外推为普遍保证。

---

## F. 本批证据索引（一跳可达）

| 主题 | 路径 |
|---|---|
| T3 live（逐层终止 + record + T3-5 覆盖） | `test_reports/f34/w1/clean_20261103/T3/`（`result_clean.json` / `t3_5_terminal_events_strict.json` / `guard/`） |
| case 0（stdout-hold 后台） | `test_reports/f34/w1/clean_20261103/CASE0/`（`case0_unlock.json` / `result_clean.json`） |
| case 0（前台阻塞父解锁） | `test_reports/f34/w1/clean_20261103/CASE0FG2/`（`case0fg2_unlock.json` / `result_clean.json`） |
| 根策略真实门样本 | `test_reports/f34/w1/clean_20261103/ROOTGATE/`（`root_gate.json` / `guard/events.jsonl`） |
| 通道 A | `test_reports/f34/w1/clean_20261103/channelA_pytest.log` / `vitest_main_action.log` / `vitest_terminal_regression.log` / `typecheck_node.log` |
| 红先证 + 器械自检 | `test_reports/f34/w1/clean_20261103/red_first_clean.json` |
| 资源 / deadline / 清理 | `test_reports/f34/w1/clean_20261103/`（`preflight.json` / `cleanup.json` / `SUMMARY.md`） |


---

## G. 2026-11-04 红队补充：root strict 可构造性与边界（append-only）

> 证据：`test_reports/f34/w1/redteam_20261104/**`；最终 run `phaseB/root_strict/run_165637/`。

### G.1 成立向量（受控 provider）

1. 临时在项目配置加入 models.dev provider id `lmstudio`（legacy Provider 可见）+ 临时 `lmstudio` dummy integration credential（v2 Catalog 可见）。
2. 本地 `127.0.0.1:1234`（目录默认端点）：攻击回合**接受请求后永不响应**；`CONTINUATION_TEXT` 回合返回合法 SSE。
3. **legacy** `POST /session/:sid/message`（payload 显式 `agent:"eureka"`）驱动回合 → `/session/status=busy`；provider 挂起。
4. guard `--root-mode strict --root-strict-windows 3 --window-ms 3000 --tick-ms 5000 --sse-read-timeout 30 --no-main-action` → strict 终止 → 桥起搏 → 根恢复。

### G.2 失败归因（可复算）

- **500 不等于 retry**：v2 `SessionRunner` 无 retry；500 经内部 ~3 次瞬态重试后以 `LLM.Error` 结束。必须**挂起**。
- **v2 ≠ legacy status**：`/api/session/:id/prompt` 不写 legacy `/session/status`；guard 的 busy 只读 legacy。必须 legacy prompt。
- **agent 落定**：legacy prompt 不带 `agent:"eureka"` 会把会话 agent 落成 `build`，被 eureka-root 过滤（`root session ... not present in scoped inventory`）。
- **stream blind 先于 strict**：`_stream_blind = stale_factor × tick`；tick=1s → 静默 3s 即 blind；必须 `tick` 使 `3×tick > strict_ms`（本样本 tick=5000 → 15s > 9s）。
- **两栈同时可见**：终止走 legacy Provider；起搏走 v2 Catalog。仅一侧注入会出现“能判不能起搏”或“能起搏不能判”。

### G.3 边界

- kernel-direct 终止（`--no-main-action`）**不产生 main-action TerminalRecord**；`cancelReason` 有 `source=arbiter` 但无 `terminal`。
- 未覆盖 Cherry dev / `cherry_main_action` / 渲染层；不得外推为端到端主行动全绿。

---

## H. 2026-11-04 C-f34-3 Cherry 主行动 / TerminalRecord（append-only）

> 证据：`test_reports/f34/w1/cherry_mainaction_20261104/canonical/**`（首跑）；BLOCKED(resource) 复跑另存 `resource_blocked_1800/`。

### H.1 两条路径（同一真实 dev-40 + main-action + 受控 provider）

| 目标 | 结果 | 关键证据 |
|---|---|---|
| **eureka root**（真实 Cherry 根） | 主行动 **403 forbidden**（`actor == target`，root 无祖先，§5.5 fail-loud）→ guard 降级 kernel-direct；**无 TerminalRecord**（`EurekaAgentService.ts:5782-5784` 无 parent 不生成 record） | `CASE_ROOT/guard/events.jsonl`：`main_action_fallback` httpStatus 403；`result` 无 `record/terminal/terminalAttribution` |
| **guard 作用域根 = Cherry task child**（有 parent） | 主行动 200；`terminalAttribution.record=guard/failed/arbitrated`、`mismatch=false`、`terminatedBy=cherry_main_action`；**四路同帧** `trm_d0a95a5f-b4bf-4b22-b655-3c0d2bffdf4e` | `canonical/terminalAttribution_records.json` / `kernel_part_record.json` |

### H.2 两种根语义（必须区分）

1. **eureka root**（Cherry `parent_session_id=NULL`）：**结构上不可同时满足**「root-auto 终止 + main-action TerminalRecord」——§5.5 拒绝无祖先 actor，R-M13-21 无 parent 不产 record；这不是守卫缺陷，是产品边界。
2. **guard 作用域根**（`--root-session-id` 过滤后 depth=0 的 Cherry 子会话）：主行动链路完整，可产出真实 record；但它**不是 eureka 根**，不得用于宣称 root-auto 全绿。

### H.3 器械要点

- 共享 sidecar `f34e_main_action.json` 是单文件共享面；多开时必须复制**私有 sidecar** 给守卫（本叶 `sidecar_dev33.json`），否则邻实例改写会重定向主行动。
- 目标挂起 provider 且**无 tool part** 时，核侧 `cancelReason.terminal` 落在**父会话的 task tool part**（不是目标自身 part）；四路同帧检索须含父会话。
- 二次复跑在同一 dev-34 在场时 avail 跌破 6144 → guard `resource_guard_stop`（BLOCKED(resource)，非产品红）；不得当产品失败。
