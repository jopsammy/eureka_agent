# f23 E5b-3 · 通道 B（MDLT）报告：核原生 question 全链可达环（核直连 API 级）

> **日期**：2026-10-17 ｜ **批**：f23 支线 E5b-3（B1 路线实现）｜ **变更档**：`.trae/documents/20261017_模块0_U0契约回传载荷扩展.md`
> **脚本**：`mdlt_question_chain.py`（本目录）｜ **证据**：`mdlt_result.json` / `mdlt_run.log` / `wake_timing.json` / `bridge_logs/bridge.log`
> **结论**：**PASS**（16/16 判据全绿；elapsed 71.9s，≤5min 纪律内）

## 一、测试形态与降级说明

- **可达环（必测，已测）**：核直连 API 级全链——注入（`POST /session/:sid/prompt_async`）→ 核 question 工具（multiple+custom）→ `/event` SSE `question.asked`（que id + `tool.callID`）→ reply(string[][]) / reject 经**本批新代码的测试桥实例**（18770）→ 核端点 → 核侧模型收到（tool part metadata + 核日志 + 模型续跑）。
- **DOM/UI 环（不可达，降级登记）**：运行中 dev 实例的 CDP **不可达**——进程命令行含 `--remote-debugging-port=9333` 但端口无监听（`curl 9333/9334` exit 7 拒连；9200-9400 段扫描零监听；排除段仅 5357/50000-50059——属 STARTUP §七 记载的 CDP 静默绑定失败形态）。故「UI 点击提交」环未做实机；渲染层分派/双出口/载荷结构已由通道 A（`KernelQuestionCard.e5b3.test.tsx` 5 用例，真实 Chromium）锁定。
- **Cherry 主进程环（未做实机，登记）**：运行中 dev 的主进程为**改前 bundle**（主进程不热加载，见 §4.13 陷阱⑤）；callID→que 登记/分流链由通道 A（`EurekaAgentService.kernelQuestion.test.ts` 10 用例）锁定。全 Cherry 链路实机复验需重启 dev（留待人类活测或后续批次）。

## 二、逐环判据与结果（全绿）

| 环 | 判据 | 结果 | 证据 |
|---|---|---|---|
| 器械自检 | SSE 订阅就绪 + 帧计数 >0；测试桥 pid 身份一致（spawn pid == healthz pid）；注入内容核侧可检索 | ✅ | `sse_connected=true`（158 帧）；pid 22544==22544；三会话 `prompt_searchable_on_kernel=true` |
| 触发 | 核 question 工具被真实调用且 `multiple:true` 保真 | ✅ | 事件 `questions[0].multiple=true`；part input `multiple:true` |
| 事件链 | `question.asked` 事件到达（que id + tool.callID） | ✅ | `que_1489b5bc4001…` / `que_1489c2cef001…` 等（`frame_id=evt_…`） |
| 跨层一致性（证据缺口 3 首测） | 事件 `tool.callID` == tool part `callID` | ✅ | 三会话 `call_id_equal=true`（如 `call_00_ET_IDrjNTxBxi6l7iNbnCcD6275`） |
| 回传（红参照·旧桥） | 共享桥 8770（**改前代码**）收全形载荷 → 观测降维（修前缺陷语义） | ✅（红） | tool metadata `answers=[["方案甲"]]`；核日志 `answers="[[\"方案甲\"]]"`；q2 `Unanswered` |
| 回传（绿·新桥） | 测试桥 18770（**本批代码**）全形 `[["方案甲","方案乙"],["自定义补充"]]` → 完整达核 | ✅（绿） | tool metadata 全等；核日志 `answers="[[\"方案甲\",\"方案乙\"],[\"自定义补充\"]]"`；模型续跑「收到」 |
| 拒绝出口（红参照） | 旧桥无 `/reject` 路由 → 404（判据有区分力） | ✅（红） | `http_status=404`（改前形态） |
| 拒绝出口（绿） | 新桥 `/reject` → 200 → 核 `rejected` → 工具 error「The user dismissed this question」 | ✅（绿） | `new_bridge_reject_after_404=200`；`dismissed_marker=true`；核日志 `message=rejected requestID=…` |
| 拒绝后「agent 继续」 | 会话释放不永挂 + 下轮输入续跑 | ✅ | `post_reject_resume="已驳"`（nudge 后必达；见 §三 发现） |

## 三、发现与登记（未闭合项）

1. **拒绝停止回合后的唤醒滞留（内核侧，登记未闭合）**：核 `processor.ts:200-202/680`——`Question.RejectedError` → `ctx.blocked` → `process` 返回 `"stop"`（默认 `experimental.continue_loop_on_deny != true`）。实测（`wake_timing.json`）：拒绝后**首个**后续 prompt 在 75s 窗口内未被处理（对照 A：普通回合两连 prompt 4.6s/7.6s 即时）；追加一条 prompt（nudge）后 4.6s 即被处理。→ 属内核 drain/wake 时序（V2 会话器），**不在本批修复范围**（opencode 基线零改动）；影响面 = 拒绝后人类第一条新消息可能滞留至第二条到达——建议随内核升级/上游修复跟踪，或评估 `continue_loop_on_deny` 配置。
2. **拒绝语义口径**：核默认「拒绝=回合停止」（非「同回合续跑」）；「agent 继续」落地形态 = 会话释放 + 下轮输入携带驳回历史续跑（已实证）。人类裁决「拒绝→reject 回核让 agent 继续」在此语义下成立（对比修前：无出口 → pending 永挂）。
3. **CDP 不可达降级**（见 §一）；**Cherry 主进程环实机复验**待 dev 重启批次。

## 四、工件清单

| 工件 | 说明 |
|---|---|
| `mdlt_result.json` | 全量机判证据（phases/instrument_checks/verdict_checks=16×true） |
| `mdlt_run.log` | 运行时序日志（三跑：140.3s→142.5s→71.9s PASS） |
| `wake_timing.json` | 唤醒时序对照实验（A 对照 / B 拒绝路径） |
| `bridge_logs/bridge.log` | 测试桥实例日志（新代码；sidecar/logs 均 env 隔离至本目录，不扰共享桥） |
| `proc_snapshot.json` | 进程/端口快照（CDP 不可达取证） |
