# question 特殊化（绝对等待 + 仅根会话暴露）活体落地 + 根会话活测 — 证据摘要

- 日期：2026-12-08
- 通道：机器活测（bespoke live probe；非注册 MDLT recipe —— 见「器械/口径说明」）
- 代码状态：已完成，未改任何产品代码；本任务仅重启加载 + 验证
- 变更档：`.trae/documents/20261208_模块i_question绝对等待与根会话限定.md`

## 1. 受控重启（加载新核代码）

- 重启前：kernel 23336 = PID 10552（server.py，uptime ~85min，旧代码）；其父为 orphaned guardian 27476；shard 19856；bridge 8770 = 23324；HSG 8779 = 22848；electron 未运行（14:02 启动的 dev-default 已于 14:03 停止）。
- 方式：**精确 PID 树终止**核 10552（`taskkill /PID 10552 /T /F` → 连带 shard 19856、22072），保留 guardian 27476；guardian 自动 respawn 新核。
- 结果：4s 内 23336 出现新监听 **PID 3276**（instance_id=inst-3276，healthz ok=true/ready=true，新 shard 6348）。
- 新代码加载证据：kernel 3276 **创建时间 2026-12-08 14:25:50** > 所有相关代码文件 mtime（question_runtime.py 14:15:22 / execution.py 14:01:36 / builtin_tools.py 14:22:49 / f34_hang_guard.py 13:54:13）。4 文件 `py_compile` 全 OK。
- electron：`start_dev.py --target chatbox --renderer prebuilt`（detached）拉起，parent status=degraded 仅因 `prebuilt_no_cdp_first_screen_ready`（prebuilt 无 CDP 首屏，属预期），`chatbox_healthy=true`、API 23333=19772。prebuilt 后台重建（非阻塞）。
- 未按名全局杀；未触碰他路（另一支线正在跑的 pytest 29640 未受影响）。

## 2. 桥后端确认

- `GET 8770/healthz`：kernelChannel=up，kernelBaseUrl=http://127.0.0.1:23336，`kernel_backend={"backend":"prokaryon","strict":true,"default_model":"deepseek:deepseek-flash"}`。

## 3. 根会话 question 活测（PASS）

- 会话：ses_6y5rwvay22yskfpysfpwldl4（root，agent=eureka，模型默认 deepseek:deepseek-flash）
- 促发：prompt 强约束要求「立即调用 question 工具，提一个是否题，选项 是/否」。
- `question.v2.asked` 命中：**seq=16，rid=que_xr6bup6kf2v6yvgwqks6tcwf，t=1796711325973**（question=「是否继续？」，options=[是,否]）。
- 延迟回复验证：**总等待 78.0s 人类未回**；期间 `events_after_asked_before_reply=[]`；`hostile_events=[]`（无 session.terminal/deleted、无 question.v2.rejected reason=timeout）；`rm_session/event_run_terminal/rm_terminal` 计数全 0；核 healthz 回复前 pid=3276 ready=true。→ **未被时间墙杀**。
- 回复：`POST /api/session/<sid>/question/<rid>/reply {"answers":[["是"]]}` → **HTTP 200**。
- `question.v2.replied` 命中：**seq=17**，answers=[["是"]]，requestID=que_xr6bup6kf2v6yvgwqks6tcwf（与 rid 一致），无 timeout/404。
- 回合续跑：seq18 tool.result → 19-30 part.text → 31 message.assistant → 32 session.terminal（正常收束）。
- 日志：reply 直连桥（绕过 Cherry），故 Cherry `EurekaAgent app.2026-12-08.log` 无本次条目（预期）；全日志无 question_not_found；唯一 502 出现在 **13:35-13:37（重启前旧会话 turbulence）**，回复后无新 502。

## 4. 子会话 question 不暴露（只读模块探针，PASS）

- 脚本：`child_probe.py`（只读 import 部署代码 `execution._turn_system_and_tools` / `_strip_question_for_child`，与核 3276 加载同一批文件）。
- 结果：TOOL_SPECS 含 question（15）；**root → 含 question（15 tools）**；**child(parent_id) → 剔除 question（14 tools）**；**child(metadata.task_depth) → 剔除 question（14 tools）**；strip 助手对 child 不含 question。verdict 全 true。
- 口径限制：此为**部署代码级只读探针**，非 live child 会话 wire 观测（对外不可观测，且不得为观测改产品代码）；wire 层另由单测 `test_question_specialization.py`(15 passed) 覆盖。

## 5. 收尾状态

- 栈：kernel 3276(23336) / bridge 23324(8770) / HSG 22848(8779) / electron 19772(23333) —— 各恰好一份；guardian 27476 单一；shard 6348 单一。旧核 10552/19856/22072 已全灭。
- avail=9082MB；electron tree=5（正常）。
- 未 kill 他路（pytest 29640 全程未受影响）。

## 6. 判定与残余

- **核心活体 PASS**：asked(seq16) → 等待 78s 未被杀 → reply 200 → replied(seq17) → 回合正常收束，全部成立（新核 pid 3276）。
- 残余：① >300s 绝对等待尺度 soak 未做（本次 78s < 旧 300s deadline，故 78s 本身不独立区分新旧；旧 300s 已由代码移除 + 单测证明，绝对等待行为由单测覆盖）；② 真实 V1=1200s / V2 墙钟冻结 soak 未做；③ 内核重启期间挂起 question 丢进程内 _PENDING → 旧 rid reply 404，属已知内核重启语义（本次 reply 在重启后进行，无此问题）；④ F34 守卫进程当前未起（代码就绪）；⑤ reply 直连桥，未走 Cherry UI，故 Cherry app 日志不含本次回传（HTTP200+replied 事件为更强证据）。

## 7. 器械/口径说明

- 本活测为对既有代码的 bespoke live verification（P0 前置已验、P1 注入、P2 逐环、P3 收口），证据 run-scoped（本目录）。
- 未经 `test_reports/_harness/test_entry_adapter.py` 注册 recipe 执行（该场景无注册 recipe_id/manifest，hard 门会 BLOCKED）；如需纳入正式 MDLT，须补 recipe+manifest 后复跑。此为口径残余，非产品结论。

## 证据文件

- `trigger_out.json` / `trigger_probe.py`：建会话 + 促发 + 抓 asked。
- `delayed_reply_evidence.json` / `resolve_probe.py`：延迟 78s 未杀断言 + reply 200 + replied。
- `child_strip_probe.json` / `child_probe.py`：子会话剔除 question 的部署代码探针。
