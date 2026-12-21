# debug-u6-question-card-lost

> 状态：[OPEN]
> 会话ID：u6-question-card-lost
> 创建：2026-09-04（S4.5 T16 ④-c 活测中暴露）

## 症状（实际 vs 预期）

- **实际**：人类在 eurekaagent 主会话喂入 ④-c 探针提示词，agent 正确调用 governance_submit（核 DB 实证），submission `t16-probe-4c-geass-anchors-20260904` accepted → question_asked，U6 question_card 信号发布（U1 落账 signal_id=b7ef8463-7e29-4867-b746-a934af47e296），信封帧到达 Cherry 主进程且 sessionID 正确（app log 11:18:11 `u6_signal.v2.published`）——但**渲染层零呈现**：无请示卡、无裁决中心角标；渲染层 `u6Signal` store 控制台实证全空（`{"bySignalId":{},"questionCards":[],"awaitingHuman":[],"notifications":[],"governanceStatus":[]}`），`u6Adjudication` 持久化空（`{"byQuestionId":{},"order":[]}`）。
- **预期**：U6 信号 → u6Signal store → u6Adjudication pending 条目 → 对话流内嵌请示卡 + 裁决中心角标可见可裁决。

## 已排除（静态+落盘证据）

| 环节 | 证据 | 结论 |
|------|------|------|
| agent 未调工具 | 核 DB part：governance_submit completed | 排除 |
| 上交受理失败 | submission_events.jsonl accepted+question_asked | 排除 |
| U6 未发布/投递失败 | U1 落账 + bridge.log「U6 信号已投递」 | 排除 |
| 信封帧未到主进程 | app log 11:18:11 帧到达、sessionID=ses_f9593a09…正确 | 排除 |
| buildU6SignalPart 缺键 fail-closed | 无对应 warn（所有 null 路径有 warn 落盘） | 排除 |
| bus 无订阅者丢帧 | 无「stream chunk dropped」日志（首丢必记） | 排除 |
| 渲染层组件未挂载 | console 有 selectPendingEntries 选择器警告（组件在页） | 排除 |
| 渲染层运行旧构建 | console 有「ide-panel host deps injected」 | 排除 |
| 页面错误/路由错 | location.href=#/agents；console 无相关红色异常 | 排除 |
| 载荷形状不符解析器 | PY publish 前经契约 2.0.0 分形校验（question_id 必填）才投递 | 基本排除（H5 兜底保留） |

## 假设（可证伪，各带观测点）

- **H1：emitChunk 未被调用**（U6 part 未进入 turn chunk 发射）——观测点 A：主进程 bus publish 处 [DBG-U6] 日志是否出现。
- **H2：bus publish 键与渲染层订阅键不匹配**（publish 用 session.id，订阅用另一个 id——chunk 发了但没人收；注意 bus 丢帧日志只在 listenerCount=0 时记，键错配必然触发丢帧日志……除非订阅在异键下存在）——观测点 A/B：publish sessionId + listenerCount vs IPC subscribe sessionId vs 渲染层组件 sessionId 三方对照。
- **H3：IPC/preload 断**（主进程发出但渲染进程 onChunk 未触发）——观测点 C：渲染层 console [DBG-U6] onChunk 日志是否出现。
- **H4：onChunk 收到但守卫 `event.sessionId !== sessionId` 静默丢弃**（组件 sessionId 与 chunk.sessionId 不一致；**此假设同时解释文本 chunk 是否真流经 onChunk**——console 日志显示回复走 AgentMessageDataSource/Loaded 2 messages 消息管道，chunk 流可能整体未达）——观测点 C：onChunk 日志中 event.sessionId 与组件 sessionId 对照。
- **H5（兜底）：dispatch 了但 entryFromSignal 返回 null**——观测点 C：拦截点打印解析结果。（PY 侧契约校验已基本排除）

## 插桩计划（最小侵入，#region debug-point u6-question-card-lost 包裹）

| 点 | 位置 | 内容 |
|----|------|------|
| A | cherry main `SessionStreamBus.publish` | u6 chunk 到达时记 `{sessionId, listenerCount}` |
| B | cherry main `sessionStreamIpc` subscribe/unsubscribe | 记 `{sessionId}` |
| C | cherry renderer `AgentSessionMessages` onChunk | 记非 text-delta chunk 的 `{event.sessionId, chunk.type, 组件sessionId}` + 订阅建立时记组件 sessionId |

**日志通道偏差说明**：本 skill 默认 Debug Server 收集；本会话改用项目既有 loggerService（主进程→app log 带时间戳、渲染层→DevTools console 带时间戳），理由：渲染层 console 已在人类手边打开、主进程日志我可直读，Debug Server 额外进程/端口零增量证据价值。

## 复现步骤

1. 重启 dev（插桩生效；主进程改动须重启，渲染层随 vite 生效）。
2. 人类在同一会话重发 ④-c 提示词（r2：submission_id=t16-probe-4c-r2-geass-anchors-20260904）。
3. 收集主进程 app log [DBG-U6] + 渲染层 console [DBG-U6]，对照判读 H1-H5。

## 待处置挂账

- 旧 submission `t16-probe-4c-geass-anchors-20260904` 停 awaiting_human（事务健康悬挂，可复现完成后由人类裁决拒绝收口，理由「探针重发，旧卡作废」）。
- 若 H4 证实（chunk 流整体未达主会话视图）→ 主会话「逐字流式」同样失效，属原子批后回归，T9/T10 闭合证据需重估（浏览器测试走 store 直注，覆盖不到 IPC 段）。

## 证据记录

- **12:35 r2 复现（未真正复现）**：人类重发原 ④-c 提示词（submission_id 未变）→ SubmissionStore 幂等闸命中，返回既有事务（version=2, updated_at=11:18:11 未变），无新 question_card 发布（submission_events.jsonl 无新行、主进程无新 u6 帧、桥接无新 submit 落账）。教训登记：复现探针必须换 submission_id。
- **插桩部署验证**：主进程 Point B 生效——12:35:07/12:35:15 两条 `[DBG-U6] ipc subscribe`（旧/新会话各一条，sessionId 均为 cherry id 形态）。渲染层 init 确已执行（subscribe 由其发出）。
- **嫌疑新增（侧写）**：r2 回合全程渲染层 console 无 `[DBG-U6] onChunk` 行（step-start/finish 非 text-delta chunk 应被记录）——主会话 chunk 通道（bus→IPC→onChunk）疑似整体未达渲染层，文本回复走 AgentMessageDataSource/历史加载管道。待 r3 真实信号 + console 过滤「DBG-U6」全量收集裁定 H3/H4。
- **12:42 r3 复现（真实信号 + 插桩双端）**：submission r3 accepted+question_asked（账本 12:42:48）→ u6 帧到达主进程（app log 12:42:48，sessionID=ses_f95461e86…正确）→ **主进程零 `[DBG-U6] bus publish`、渲染层零 `[DBG-U6] onChunk`**——emitChunk 的 bus 发布分支未执行。
- **根因定位（红归因锚三件套）**：
  - 缺陷栈：渲染层 u6Signal/u6Adjudication 控制台实证全空 + 无卡呈现；
  - 日志行：app log 12:42:48 u6 帧到达 + 同时段零 bus publish 记录 + `SessionMessageService.ts:204` `publishToBus:false` 硬编码 + `EurekaAgentService.ts:2184` relay 活动 turn 跳过；
  - 状态快照：账本 awaiting_human（question_asked）vs 渲染层 store 全空 = 分叉实证；
  - 归因论证：隐含前提「turn listener 会把 U6 part 发布到 bus」被 GUI 会话的 publishToBus=false 击穿（U6 part 只进 HTTP SSE 流，渲染层 adapter 静默忽略未知 part），relay 路径又在活动 turn 跳过——**turn 内到达的 U6 信号两路径同时不覆盖，静默蒸发**。双端订阅日志（ipc subscribe + renderer subscribed）与帧到达日志排除订阅缺位/测试自身缺陷。
  - 归因二次验证（换视角自审）：HTTP SSE 路径消费者 = messageThunk 流读取器 → AiSdkToChunkAdapter default 分支忽略未知 part（EurekaAgentService.ts:169-170 注释与设计一致）；publishToBus 无其他覆写点；relay 在 12:42:48-52 turn 活跃窗口必然跳过。成立。

## 修复与对比验证

- **最小修复**：`EurekaAgentService.ts` emitChunk 增加 U6 carve-out——`publishToBus !== false || chunk.type === U6_SIGNAL_PART_TYPE` 时推 bus（U6 part 非文本，SSE 路径 adapter 本就不消费，无双渲染风险；渲染层 signal_id 去重兜底）。
- **永久回归资产**：`EurekaAgentService.timing.test.ts` 新增用例「turn 内 U6 信号帧 + publishToBus=false → bus 仍收到 part；文本 chunk 不进 bus」。
- **先红后绿**：修复临时回退 → 新用例红（`received.length===1` 永不满足，精确钉在 bus 未达断言）；恢复修复 → 全文件 30/30 绿（含新用例 62ms；1 unhandled error = T-13 既有挂账，非本次引入）。
- **活体验证**：✅ r5（2026-09-04 15:41）请示卡真实弹出并被人类批准——carve-out 修复在真实 dev 链路生效（r4 为幂等闸差异阻断，未构成反证，见下）。
- **全量回归**：✅ main 套件 88 文件 / 1132 passed + 8 skipped（1 error = T-13 既有挂账）。

## r4/r5 收尾与 ④-c 实质结果（2026-09-04 15:41）

- **r4 未构成复现**：r3 事务挂起 awaiting_human + agent 在 r3 自行补了 contract.changelog 字段，r4 重发不带该字段 → 幂等闸 content_hash 不一致拒绝。r5 全新 submission_id + 显式 changelog 字段解决。
- **r5 六段链全通**（submission_events.jsonl 铁证，submission_id=t16-probe-4c-r5-geass-anchors-20260904）：
  1. 15:41:09.892 accepted → 2. 15:41:09.895 question_asked → 3. 15:41:15.084 human_approved（decision=allow）→ 4. 15:41:15.879 dispatch_started（agent=Geass，child=ses_f94a2a46…）→ 5. 15:41:17.049 execution_started → 6. 15:41:43.841 execution_failed（目标文件不存在 = deny 生效）。
- **Geass 子会话（ses_f94a2a46）核 DB 实证**：Write `.anchors/` 被边界 deny（理由原文三条 deny 规则逐字记录：`edit .anchors/** deny`、`**/.anchors/** deny`、`D:/eureka_agent/.anchors/** deny`），未换通道重试，15:41:40 如实记录结果。
- **零副作用实证**：.anchors/ 最新 mtime 12:31（探针窗口 15:41 前）；public/ 15:40 后零修改；r5 目标文件未创建。（注：基线快照 baseline_anchors.txt 实为坏档——仅 1 行，mtime 法替代。）
- **治理回传**：15:41:45 注入主会话（ses_f94a2e5f），15:41:48 agent 原样报告——核 DB part 存在。
- **新暴露缺口（独立症状，本档案外处置）**：批准后 GUI 主会话未呈现回传消息、Geass 子会话不可见——人类感知「全停」，但后端 33s 全链闭合。疑向：kernel 侧发起回合的 relay→bus→渲染层实时推送，或子会话具现（F-L 无活动 turn 时不发射委派块）。待人类做重载判别观察。

## 结论

- **④-c 探针实质：PASS**（deny 边界生效 + 全链闭合 + 零副作用 + 渲染修复活体生效）。
- 本档案主症状（question_card 静默蒸发）：**已修复并活体验证**，待插桩清理后关闭。
