# F34-D 本工程侧 subagent 卡死外部看护 · 实现批报告

> **锚位**：f34 支线 F34-D 实现/测试证据（`ledger/B0_design.md` v7 §1.1/§1.2/§3.2/§4/§5/§6）。
> **状态**：**未闭合**（实现 + 通道 A 完成；通道 B / 真实核 / case 复刻未执行，按本叶指令不启动真实核/dev）。
> **执行者**：W1-β / F34-D 实现叶；`task_id` 由拉起方捕获回填（本报告不自报）。
> **隔离声明**：未启动真实核 / dev；未触 4096 / 8770；未修改 `public/**`、`bridge_guardian.py`、`kernel_guardian.py`；未构建/部署 P1。

---

## 一、交付物

| # | 文件 | 说明 |
|---|---|---|
| 1 | `modules/模块0_核适配层/f34_hang_guard.py` | 检测器本体：lease/SSE/tree/window/freshness/terminate/audit/资源护栏 |
| 2 | `modules/模块0_核适配层/f34_hang_guard_standalone.py` | 全脱离无窗 launcher + 单实例 pidfile + `--status` / `--stop`（精确 PID）/ `--watch`（有界外部守护） |
| 3 | `modules/模块0_核适配层/test_f34_hang_guard_logic.py` | 判据/白名单/树/grace/awaiting/freshness/root/N7 逻辑测试（25 案） |
| 4 | `modules/模块0_核适配层/test_f34_hang_guard_integration.py` | 本地 fake HTTP/SSE 核 + fake lease 集成测试（8 案） |
| 5 | `test_reports/f34/f34d/REPORT.md` | 本报告 |
| 6 | `test_reports/f34/f34d/pytest_final.log` | 最终测试命令与结果（33 passed） |
| 7 | `test_reports/f34/f34d/red_green.jsonl` | 红先证两跑证据（append-only，含历次运行） |
| 8 | `test_reports/f34/f34d/selfcheck.jsonl` | 器械自检证据（观测动作确实发生） |
| 9 | `test_reports/f34/f34d/runs/<case>_<ts>/` | 每案事件 JSONL / heartbeat / guard.log |

---

## 二、实现要点

### 2.1 数据源与所有权

- **lease 只读**：`modules/模块0_核适配层/data/logs/kernel_instance.json`；以 `actualPort` 为运行期唯一权威（`kernelBaseUrl` 仅兜底）。写面为零。
- **lease 缺失/无效**：只对 **canonical 4096 做一次** `GET /session/status` 探测；**不扫描 4097+**（`test_canonical_probe_is_single_and_never_scans`）。
- **核面**：`GET /api/event`（SSE，帧 `{id,type,properties}`）、`/session/status`、`/session?scope=project`、`/session/:id/message`、`/permission`、`/question`、`POST /session/:id/terminate`。
- **所有权谓词**：`--scope-directory`（默认工程根）与 `--scope-project-id` 过滤；也可用 `--root-session-id` 限定单树。只监控本工程委派树，避免误杀共享核上的其他支线。
- **endpoint/lease 变化**：检测到 `leaseId`/base URL 变化 ⇒ 停止旧 SSE、清空注册表、重播种；重播种窗 = 不可判定（`kernel_reseed` 事件）。

### 2.2 判据（B0 §1.1）

- `busy := /session/status type != idle`（`retry` 计入无活动，A-N6）。
- `awaiting_human := /permission ∪ /question`（任一源不可达 ⇒ `undecidable`，fail-closed）。
- `tree_last_activity := max(自身 + 全部后代 last_activity)`；**任一后代活跃 ⇒ 祖先豁免**（A-02/A-03）。
- `arbitrable := busy AND !awaiting AND known AND now-seeded_at>=window AND now-max(last_activity,grace_until)>=window AND now-tree_last>=window`。
- `safe_target := arbiterable AND 后代全部 known/非 busy/非 awaiting AND deepest eligible`。
- **tie-break**：depth desc → last_activity asc → session_id asc。
- **一次性 grace**：终止目标 T 后仅对直接父 P 授予 `graceMs`；P 的普通窗口自 grace 结束起算（A-05）。
- **树级长期活跃**：只发 `long_active_subtree` 告警，不杀（A-13）。
- **根策略**：普通窗口不终止；连续 `root_strict_windows=3` 个窗口零活动且无 in-flight part 才允许终止；`root_attempts` 上限 **42**，超限转 `escalate_root`。F34-D 无重启/起搏能力，root 事件显式标注 `repacing: unsupported_in_f34d`（不冒充完成）。

### 2.3 活动白名单（严格 B0 §3.2）

计活动：`message.part.delta`、`session.next.*.delta`、`session.next.tool.progress`、**非仲裁注入**的 `message.part.updated`。
不计活动：`session.status` / `session.idle` / `session.updated` / `session.created` / `session.deleted` / `server.*` / permission/question 生命周期；`metadata.arbiter=true` 的注入；`cancelReason.source ∈ {arbiter,engine,interrupted}` 的 abort part error；`session.next.tool.success|failed` 仅更新 in-flight 状态，不计活动。
（A-04 逐事件分类 + I-arbiter-noise 真实 SSE 注入验证：噪声持续期间冻结子仍按时触发。）

### 2.4 动作与降级

- 对 deepest eligible 调 `POST /session/:id/terminate`，payload `{mode:"subtree", reason:"hung", silenceMs}`（P1 仅接受 subtree）。
- 用 `/session/status` 轮询确认 idle（`confirmMs` 默认 5s）；未确认 ⇒ 重试一次 ⇒ **降级** `state=unconfirmed`、`confirmed=false`、`escalated=true`，**不自称成功**（A-09 / I-failure）。
- 结构化取消原因由 P1 回执携带（`reason/sessionId/silenceMs/owner/source=arbiter`）写入事件；`deliveredToParent` 只有在父 task part 中实际观测到 `metadata.cancelReason.sessionId` 时才为 true（A-12 / I-frozen）。
- 每个 arbitration 事件携带 **⑰ 委派指引**：`legitimate-silent-long-tool` + 三条建议 + 「不到万不得已不要轻易动用豁免特批」（A-03b）。
- **N7**：从父 task part 的 `state.input.hangWindow` / `metadata.hangWindowMs` 读取 per-task 窗口（范围 `[1000, 86400000]` ms）；命中即写 `n7_audit`（`hang_window_ms` + `tree_root_id` + `ts`）。非法值拒绝并回落默认（A-N7）。

### 2.5 完整性与资源

- heartbeat：`{asOfMs, seq, pid, state, kernelBaseUrl, stream, stats}`，原子写；`check_freshness` 规则 `now-asOf > 3×tick` ⇒ **blind（红）**，missing / pid dead / stopped 亦为 blind；CLI `--check-freshness` 返回 2。
- SSE 失效：未连接超过 `stream_connect_grace_ms` 或帧间隔 > `3×tick` ⇒ `undecidable`，**不得判无异常**（A-08/A-08b）。
- 有界：事件队列 `max_event_queue`、每 tick 处理 `max_events_per_tick`、注册表 `max_sessions`、消息扫描 `max_messages_scan/max_parts_scan`、每 tick window 解析上限；确认轮询有 deadline。
- 资源护栏：RSS > 1GB 或 avail < 6GB ⇒ `resource_guard_stop` 停手上报。
- 单实例 pidfile；launcher 无窗旗标 `DETACHED_PROCESS|CREATE_NEW_PROCESS_GROUP|CREATE_NO_WINDOW` + `stdin=DEVNULL` + stdout/stderr 文件 + `close_fds=True`；`--stop` 只终止 pidfile 中的精确 PID，不树杀、不按名杀。
- 外部守护：`--watch` 以 freshness/进程状态为准，失明达阈值即精确重启，最多 `--watch-max-restarts`（默认 5）；预算耗尽写 `watch_exhausted` 并返回 1（不静默假绿）。

---

## 三、测试命令与结果

```powershell
# 在模块目录运行（纯 Python，不经 node）
cd D:\eureka_agent\modules\模块0_核适配层
python -m pytest test_f34_hang_guard_logic.py test_f34_hang_guard_integration.py -v
```

**最终结果：33 passed（约 8.4s）**（`pytest_final.log`，exit=0；单轮远低于 §4.16 的 5min 上限）。
集成测试使用 `127.0.0.1:0` 临时端口 + 临时 fake lease/事件目录；**不监听 4096/8770，不启动真实核/dev**。

---

## 四、用例矩阵（B0 §六 → F34-D）

| B0 项 | 本批用例 | 断言要点 | 结果 |
|---|---|---|---|
| A-01 冻结触发 | `test_a01_frozen_child_triggers` / `I-frozen` | deepest 子被 terminate；mode=subtree；确认 idle | PASS |
| A-02 父等待活跃子不触发 | `test_a02_parent_waiting_active_child_is_exempt` | 子树豁免；反事实改旧后立即触发 | PASS |
| A-03 活跃长任务不触发 | `test_a03_long_active_stream_keeps_session_alive` / `I-active` | 12 次 delta / 真实 SSE 持续 delta 全程 none | PASS |
| A-03b 合法静默长工具 | `test_a03b_silent_long_tool_is_killed_with_guidance` | 接受误杀；⑰ guidance 3 条 + 警告 | PASS |
| A-04 词表对齐 | `test_a04_activity_whitelist_classification` / `I-arbiter-noise` | 12 类事件逐一分类；注入噪声不重置窗口 | PASS |
| A-05 多级嵌套 + grace | `test_a05_multi_level_unlink_with_grace` | leaf → grace → mid → root 逐层解链 | PASS |
| A-06 idle | `test_a06_idle_sessions_are_never_arbitrated` | idle 不仲裁 | PASS |
| A-07 / A-07b awaiting_human | `test_a07_awaiting_human_self_and_ancestors_are_exempt` | 自身+祖先豁免；移除等待后恢复可仲裁 | PASS |
| A-08 检测器自死 freshness | `test_a08_freshness_blind_is_red` / `test_a08b_stale_stream_marks_undecidable_not_clean` / `I-freshness` | stale/missing ⇒ blind；stream stale ⇒ undecidable | PASS |
| A-09 runner 消失/abort 无效 | `test_a09_terminate_failure_degrades...` / `I-failure` | 500 ⇒ unconfirmed/escalated，无成功声明 | PASS |
| A-10 subtree / deepest eligible | `test_a10_deepest_eligible_and_subtree_mode` | 仅叶调用；payload mode=subtree | PASS |
| A-11 结构化原因 | `test_a11_structured_cancel_reason` | reason/source/sessionId/silenceMs/owner | PASS |
| A-12 被阻塞父上报 | `test_a12_blocked_parent_notification` / `I-frozen` | parent_notification；父 task part 实测确认 delivered=true | PASS |
| D7 树源 / 未知后代 fail-closed | `test_tree_verification_fails_closed_on_unknown_descendant` / `I-frozen` selfcheck | `/children` 复核目标子树；未知后代/树源不可达均不终止 | PASS |
| A-13 长期活跃子树告警不杀 | `test_a13_long_active_subtree_alerts_without_kill` | alert 且 none | PASS |
| A-N6 retry | `test_an6_retry_counts_as_no_activity` | retry=busy；静默后触发 | PASS |
| A-N7 特批自填+审计 | `test_an7_per_task_hang_window_and_audit` / `test_an7_invalid...` / `I-N7` | 5000ms 生效；非法值回落；审计三字段 | PASS |
| 重播种边界 | `test_reseed_warmup_is_undecidable_until_window_passes` | 窗口内不判；窗口后触发 | PASS |
| 根策略 / 42 次 | `test_root_strict_policy_and_42_attempt_cap` / `test_root_never_mode_only_alerts` | 普通不杀；3×window 才杀；42 次后 escalate | PASS |
| lease / canonical | `test_lease_is_read_only_and_preferred` / `test_canonical_probe_is_single_and_never_scans` | lease 只读；canonical 单次 4096，不扫描 | PASS |
| launcher | `test_launcher_detached_flags_and_status` / `test_launcher_watch_respawns_then_exhausts` | 无窗旗标；status；stop 精确 PID；watch 预算 | PASS |

---

## 五、红先证与器械自检

**红先证（两跑制）**：每个断言先执行反事实断言（必须 `AssertionError`），再执行正向断言（必须通过）。证据 `red_green.jsonl`：

- 93 个唯一 case 标签（历次运行累积；含同一测试内多断言）；
- RED / GREEN 记录（含 observed / expected / counterfactual / 时间戳）；append-only 累积包含修复前的历史孤儿 RED（如 A-05 一次失败跑），最终绿跑以 pytest_final.log 为准；
- 反事实断言不失败 ⇒ 测试立即失败（`red-first proof failed`），可防恒真判据。

**器械自检**：`selfcheck.jsonl` 记录“观测动作确实发生”，例如：
- `I-frozen`：`/api/event`、`/session/status`、`/session`、`/permission`、`/question`、父 message、POST terminate 均被请求；SSE 连接数 > 0；消费帧数 > 0；heartbeat 已写。
- `I-active` / `I-arbiter-noise`：SSE 真实连接 + 消费帧数 > 0，确保“不触发”不是因探针没跑。
- `I-failure`：terminate 确实被调用且失败计数 > 0。
- `launcher`：无窗旗标逐位断言；watch respawn 计数与 exhausted 事件。
- 若任何自检项不成立，测试失败，不报产品红/绿。

复算方式：

```powershell
cd D:\eureka_agent
python -c "import json;rows=[json.loads(l) for l in open('test_reports/f34/f34d/red_green.jsonl',encoding='utf-8') if l.strip()];print(len(rows),sum(r['mode']=='RED' for r in rows),sum(r['mode']=='GREEN' for r in rows))"
python -c "import json;print(len(open('test_reports/f34/f34d/selfcheck.jsonl',encoding='utf-8').readlines()))"
```

> `red_green.jsonl` / `selfcheck.jsonl` 为 **append-only**（多次运行累积）；最终一次运行的完整输出以 `pytest_final.log` 为准。

---

## 六、已知边界 / 未闭合项（显式，不沉默）

| # | 项 | 性质 | 说明 |
|---|---|---|---|
| D-U1 | **未跑真实核/dev** | 按本叶指令 | 检测器对真实 `/api/event`、`/session/status`、`/terminate` 的实机行为未验证；本批只证明受控 fake 面一致。 |
| D-U2 | **P1 terminate 当前处于冻结/未部署** | 外部事实 | 真实运行期若 P1 未部署，`/terminate` 可能 404；检测器会以 `terminate_call_failed` 降级并记录，不会自称成功。 |
| D-U3 | **abort 对悬挂工具/子进程的实际收割** | B0 §十 U-1 | 本批只保证「发出 terminate + 确认会话 idle + 父结构化原因」，不保证子进程被收割；需通道 B。 |
| D-U4 | **根自动起搏未实现** | F34-D 边界 | F34-D 仅有核 API；root 严格级终止后记录 `repacing: unsupported_in_f34d`，不冒充重启成功。起搏属 F34-E/f36。 |
| D-U5 | **共享核多实例所有权仅按 directory/project 过滤** | 设计约束 | 若多个 dev 实例共用同一 instance 目录/项目，可能同时看到同一批会话；需 §4.15 协同与 `--scope-*`/`--root-session-id` 显式限定。 |
| D-U6 | 树主源仍是 `GET /session` 清单 | 数据源假设 | 终止前已用 `/children` 递归复核**目标子树**（未知后代 / 树源不可达 ⇒ fail-closed 不终止）；未被任何父链引用的孤儿会话不在监控面（安全侧）。 |
| D-U7 | SSE 流式盲区 | B0 §3.1 | 若核/桥丢 delta 且无 part 更新，会按“无活动”触发（与 B0 判据一致）；DB 兜底未实现（B0 列为兜底，非主源）。 |
| D-U8 | `hangWindow` 下限 1000ms | D-3 裁定 | 特批低于 1000ms 会被判非法并回落默认；测试使用 1500ms。 |
| D-U9 | 外部守护仅为 `--watch` 有界模式 | 运维面 | 默认 `--watch-deadline-s 0` 为常驻；生产 supervisor 须配置 deadline 或外部托管；预算耗尽只上报，不无限重启。 |
| D-U10 | 通道 B / case 0/1/C 复刻 | 后续批 | 本批未执行（未启真实 dev/核）；需在 B3 按短窗口复刻并验证主线程解脱。 |

---

## 七、结论

- F34-D 检测器本体、独立 launcher、通道 A 测试与红先证/器械自检证据已落地；
- **未宣称闭合**：等待主线程复核、通道 B 真实场景复刻、P1 部署后 terminate 实机验证、以及 GN-004/人类裁决；
- 本批未修改任何保护路径（`public/**`、`bridge_guardian.py`、`kernel_guardian.py`）。
