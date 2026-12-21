# f27 B6 / F34 真机动作链证据（2026-10-22）

> **V10.3 口径注记（2026-10-23）**：本报告内 T2/T3 的“通过”均为**旧 V4 口径**；其中父侧 `parent_notification_fallback` 以 user prompt 命中父会话 = **[V10.3 失效] 违规证据，不是通过**。V10.3 结构化父信号待 R2-4；root auto-repacing 仅 fake provider，真实不可判定。原文保留不改写。

## 1. F34-E 仲裁 + B6 渲染（T1/T8 + C-2-B）

| 项 | 值 |
|---|---|
| root（kernel） | `ses_ea11da201ffe5LxsjT6g7ki46S` |
| root（cherry） | `session_1792593253893_fwntshddj` |
| child（kernel） | `ses_ea089112effeqtPiiSeizWhf5V` |
| child（cherry） | `session_1792602992392_frlxgxox7` |
| guard | pid 41936 / window 8000ms / grace 2000ms / tick 500ms |
| 事件 | `test_reports/f34/f34e/b6_live/events.jsonl` |
| UI | `data-cluster-arbitration=terminated`，`silenceMs=15870`；节点 state=failed / bucket=terminated；统计 terminated=1；父自动 retry 新 running 子 |

断言（可复算）：

- `arbitration` 事件 `status=arbitrating|terminated` 均存在；
- `main_action_ok` 存在，`result.terminatedBy=cherry_main_action`，`terminationPath=main_action`；
- `parent_notification.delivered=true`，`deliveryDetail="parent task part carries cancelReason"`；
- guard heartbeat `stats.arbitration_publish_ok=2`；
- UI DOM 在终止后出现 `data-cluster-arbitration="terminated"`（B6 IPC→registry→C1 overlay 全链）。

## 2. F4 上级留言

| 项 | 值 |
|---|---|
| target（cherry） | `session_1792603089240_2j2f5lm77` |
| message | `F4-live-message-20261022-01` |
| UI | notice「已确认终态（被终止），并已向上级留言」；bucket=terminated |
| 核证据 | 父 root `/session/<root>/message` 命中 user role 原文；assistant 回复确认收到 |

## 3. F34-D direct-kernel 真实终止

| 项 | 值 |
|---|---|
| root | `ses_ea08552ccffetS5kltjQk4KwPm` |
| child | `ses_ea0853cb5ffecrbFQK26I3Pktv` |
| guard | pid 39036 / window 5000ms / confirm 2000ms |
| 事件 | `test_reports/f34/f34e/b6_live/d_live/events.jsonl` |
| 断言 | `status=terminated`、`result.confirmed=true`、`terminatedBy=f34d_hang_guard`、`deliveredToParent=true` |

## 4. 未闭合

- F34-E **root auto-repacing 真实路径**：无法合法构造「root busy 且无 in-flight part」的根停摆样本（有 in-flight 时按 B0 root-strict 只 alert 不 terminate）；fake `E-d` 覆盖该路径。
- **T2 真实双叶**（一静默一活跃）本轮尝试因 SSE 初始连接超过 45s deadline 未触发；fake `E-c` 覆盖。不把该轮计为产品红/绿。**〔2026-10-22 02:27 已重跑，结果见 §8；原文保留〕**
- T3 多级真实未构造；fake `E-b` 覆盖。

**结论：B6 / F34-E 主进程动作 / F34-D direct / F4 真机链通过；root repacing 真实与 T2/T3 真实仍为残余，不宣称 W1-β 闭合。**〔2026-10-22 02:27 更新：T2 真实已通过（§8）；root repacing 与 T3 真实仍为残余〕

## 5. 新核 H1/H2 回修复验（2026-10-22）

- 核版本：`0.0.0-dev-202610211805`（重建部署；task.ts H1 修复）。
- root `ses_ea05ba2feffenc7dY71O3cObzE` / child `ses_ea05b86a1ffeT69VA7rhWvEXG4`；guard pid 41128；events = `e2_live/events.jsonl`。
- 结果：`main_action_ok` + `terminatedBy=cherry_main_action`；父 task part 的 `cancelReason` 为 `interrupted/0`，guard 正确判 **非 F34 结构化信号**（`deliveredToParent=false`）并触发 `parent_notification_fallback`，经 main action 投递 `delivered=true`。
- 父 task error 文本（新 task.ts）：`child session ... was cancelled (reason=interrupted, source=interrupted, silent 0s)`，**不再冒充 suspected hang**；F34 结构化 fallback 文本含 `reason=hung/source=arbiter/silenceMs=10173`。
- H2：guard 改为 stream `readyAtMs` + `framesSinceConnect` 前沿；零帧/重连 seed 不再终止。Python 28 logic / 36 D 回归 / 17 E 全绿。

## 6. F34-D d3 clean direct（H2/root scope 后）

- root ses_ea051444fffeVru8SScCfHTzW2 / child ses_ea05133d0ffeK1jd79NLgJ5rVQ；guard pid 39948；window 6000ms；events d3_live/events.jsonl。
- 
evision=1 arbitrating、
evision=2 terminated；	erminatedBy=f34d_hang_guard、confirmed=true、delivered=true；父 task part 为 hung/arbiter/20395。
- 旧 d2 轮暴露 **root_session_id 只检查存在、未过滤其他 root** 的跨 root 误杀（d2 同时终止了 ses_ea055...）；已修 base ingest_inventory 为 tree filter，并新增 	est_root_session_id_filters_out_other_roots（28 logic passed）。d3 仅终止目标 root 子树。

## 7. Root repacing delivery（真实 bridge；guard detection = fake E-d）

- 手动模拟 guard 确认终止 root（ses_ea0551645ffe3JoamaTczKPdjf）后，调用 EurekaHangGuard._attempt_root_repacing 真实 bridge 投递：ttempt=true；8s 后 root status=busy，kernel user 消息逐字含 执行停航已恢复...（continuation text），assistant 新 tool part 出现。
- **这不等于 root 自动检测通过**；root busy 且无 in-flight 样本仍未合法构造，guard 自动检测仍由 fake E-d 覆盖，保持 当前不可判定。

## 8. T2 真实双叶：静默叶终止 / 活跃叶存活（2026-10-22 02:26~02:27）

构造脚本 `b6_live/create_t2_essay.py`（一次成对创建，避免与守卫启动竞争）；证据目录 `b6_live/t2_essay/`。

| 项 | 值 |
|---|---|
| root（内核） | `ses_ea049627fffehcXs3vYkRiZvJn`（bridge `/api/session` 建，会话 agent 落库为 `build`） |
| A（静默叶） | `ses_ea04961fdffefTVbWtV1ITGRM5`；prompt = 执行 `python -c "import time; time.sleep(120)"` |
| B（活跃叶） | `ses_ea04961f7ffei0tJlIoPrz6TLC`；prompt = 2500 词 EDA 长文，纯文本流式、不用工具 |
| guard | pid 32936 / window 8000ms / tick 5000ms / grace 1000ms / confirm 2000ms / `require_stream` / scope `D:\eureka_agent` / `root_session_id`=A/B 之父 |
| 事件 | `t2_essay/events.jsonl`；心跳 `t2_essay/heartbeat.json`；pidfile `t2_essay/guard.pid`（guard 已自行退出，无残留） |

机判结果：

| 判据 | 观测（可复算） | 结论 |
|---|---|---|
| 静默叶被终止 | `arbitration.status=arbitrating`（`silenceMs=45396`）→ `terminated`；`decision.target=A`，`reason=deepest eligible silent subtree`；`result.confirmed=true,state=idle` | 通过 |
| 活跃叶存活 | B 于 `1792607212187` `step-finish reason=stop`（窗口期内持续产出 text part），无 B 的 arbitration 事件 | 通过 |
| 终止走主进程动作 | `main_action_attempt` + `main_action_ok`；`terminationPath=main_action`；`terminatedBy=cherry_main_action`；`mainActionResult.state=failed/reason=human_aborted/scope=subtree`；HTTP 200 | 通过 |
| 父收到信号（真实到达） | 先 `parent_notification.delivered=false`（`cancelReason not observed in parent task part yet`）→ `parent_notification_fallback` 经 main action `delivered=true`；**根会话 part `1792607224527` 命中该 prompt 原文**（本会话确已收到） | 通过（fallback 路径） |
| 静默工具被收割 | A 的 tool part `status=error` / `Tool execution aborted`（`1792607223889`）；事后检查无残留 `time.sleep(120)` python 进程 | 部分（abort 前未采样进程 → D-U3 维持「部分」） |
| 引导可行动 | `guidance.suspected=legitimate-silent-long-tool` + 三条建议（hangWindow 豁免 / 打进度 / 拆步）+ 效率告警 | 通过 |

**器械自检（观测动作发生性，§4.13）**：

- 证明观测发生：guard `stream.frames=256`（非零）→ SSE 帧在本轮确实到达过；`stats.events_applied=63`、`ticks=10`。
- **缺口**：前两 tick 落 `undecidable: blind: stream not connected (lastError=stream closed)`（02:26:33 / 02:26:48），决策 tick（第 10 tick）未单独落「已连接」事件 → 决策时刻的 stream 健康度靠 `frames=256/connectedAtMs=02:27:04.160`（晚于决策 02:27:03.351）**推断**。
- 结论口径：T2 真实判据**通过**，但**附证据缺口标注**；改进项 = guard 增记 stream 连接/断开过渡事件（避免下次仍需推断）。该缺口不改变本轮红绿归属（A 确有 45.396s 无帧/无 part 变化，B 确有持续产出）。

**红先证**：同构 fake `E-c`（一静默一完成）已在通道 A 做红-绿双跑；本轮为真实样本复刻，不重复反事实断言。

**归属**：T2 真实 = 通过（附上述缺口）；T3 真实多级与 root auto-repacing 真实仍为「当前不可判定」，C-f34-3 双通道全绿未达成。

## 9. T3 真实多级（depth 2）：最深叶终止 / 祖先不误伤 / 逐层解链（2026-10-22 02:30~02:32）

构造脚本 `b6_live/create_t3_nested.py`（root 经桥建；child 经核建；grandchild 由 child 用 **真实 task 工具**拉起）。证据目录 `b6_live/t3_nested/`。

| 项 | 值 |
|---|---|
| root（eureka） | `ses_ea0454350ffe7rZDYHYUoCRnS3` |
| child（depth 1） | `ses_ea045429dffenl5X8Lj7i4oe6B`（task 调用 `1792607445953`） |
| grandchild（depth 2） | `ses_ea0452074ffetDNNa3ZEqoIDrJ`（bash `python -c "time.sleep(120)"`，tool `1792607450451`） |
| guard | pid 41248 / window 8000ms / tick 3000ms / grace 500ms / confirm 2000ms / deadline 120s / `--no-repacing` / `--root-session-id=root` |
| 事件 | `t3_nested/events.jsonl`；心跳 `t3_nested/heartbeat.json`（`state=stopped`，`stopReason=deadline_s=120.0`；guard 已退出，无残留） |

机判结果：

| 判据 | 观测（可复算） | 结论 |
|---|---|---|
| 最深层被选中 | `arbitration.depth=2`、`sessionId=grandchild`、`parentSessionId=child`、`rootSessionId=root`；`silenceMs=15500`、`windowSource=default-no-task-part` | 通过 |
| 真实活动观测（非 seed） | `lastActivityType=message.part.updated`、`lastSource=part-updated`；`stats.activity_events=24`、`frames=132`（非零）、`undecidable=0` | 通过（器械自检成立） |
| 终止 + 确认 | `status=arbitrating` → `terminated`；`result.confirmed=true,state=idle`；`terminatedBy=cherry_main_action`、`terminationPath=main_action`、`scope=subtree`；`mainActionResult.state=failed/human_aborted` | 通过 |
| 祖先不误伤 | `terminate_attempts=1`（仅 grandchild）；child 与 root 均无终止事件；root 未进 root-strict 候选（无 in-flight、无活动） | 通过 |
| 逐层解链（父自动恢复） | child 的 task part 返回 error（`child session ... was cancelled (reason=interrupted, source=interrupted, silent 0s)`）→ child 于 `1792607468328` 输出 `T3-CHILD-DONE` 并 `step-finish stop`，**无需第 2 层终止** | 通过 |
| 父级信号送达 | `deliveredToParent=false`（`parent task part carries non-F34 cancelReason (reason=interrupted source=interrupted)`）→ `parent_notification_fallback` 经 main action `parent_message` `delivered=true`；child 会话 part `1792607462666` 命中 fallback prompt 原文 | 通过（fallback 路径） |

**器械自检（观测动作发生性）**：本轮 `lastActivityType=part-updated`（非 `seed`）、`activity_events=24`、`undecidable=0`、`frames=132` ⇒ 终止判断建立在真实 SSE 活动差之上，非「零观测」。**红先证**：同构 fake `E-b` 已在通道 A 做红-绿双跑。

**缺口（不改变本轮红绿）**：父 task part 的结构化 `cancelReason` 仍为 `interrupted/0`（H1 遗留口径，见 §5）→ 真实链上**父收到的是 fallback 文本而非 F34 结构化信号**；guard 判定正确（不冒充），但「结构化信号直达父 task part」在真实多级链仍未成立。

**归属**：T3 真实多级 = 通过（附上述缺口）；root auto-repacing 真实仍为「当前不可判定」。C-f34-3 双通道全绿仍**未达成**（仅差 root auto-repacing 真实样本）。

## 10. Root auto-repacing 自动检测（2026-10-22 02:48）

- 用 fake OpenAI-compatible provider（34fake/f34-fake）制造「root busy、无 tool in-flight、无 part」的 provider 挂起；root ses_ea034e622ffeu8Lb1RmTrU6WD2。
- guard pid 34932：root strict 3×8s=24s → 
oot_arbitration terminated=true；
oot_repacing_attempt → 
oot_repacing_result delivered=true/http200；root kernel 历史出现 continuation user 消息。
- 这是**自动检测 + 自动起搏**（fake provider 故障注入，不是真实模型）；C-f34-3 的 root 机器闭环由此补齐，不能写成真实模型路径。fake provider 配置已备份并恢复。
- 证据：
oot_auto/summary.json、
oot_auto/events.jsonl。
