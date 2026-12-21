# E9R3b · P2a 勘定报告 —— 子代理 `question` 工具的实际信号路径（只读 recon）

- 任务：F19 R3b（2026-10-06）；口径 = 只读源码 recon，**零实现**（P2c 红线：设计增量触 public/** ⇒ 只出设计报告）。
- 判定结论：**路径未就位（缺口存在）** ⇒ 走 P2c；**config 不加 `question: allow`**（单独加 = 制造静默悬挂）。
- 日期：2026-10-06；证据均为 file:line 级（可独立复核）。

## 1. 核侧生产流（kernel `question` 工具）

| # | 环节 | 证据（file:line） | 要点 |
|---|------|------------------|------|
| 1 | 工具定义 | `opencode/packages/opencode/src/tool/question.ts:14-43` | 工具名 `question`；执行 = `Question.ask({sessionID: ctx.sessionID, questions})` |
| 2 | Service.ask | `opencode/packages/opencode/src/question/index.ts:87-112` | 事件 `question.v2.asked`（L104）；`Deferred.await` **无超时**（L106-111）→ 无人 reply 即永久悬挂 |
| 3 | 事件契约 | `opencode/packages/schema/src/question.ts:52-85` | Request 载荷 = `{id, sessionID, questions, tool?}`——**仅 calling sessionID**；无 parentId/depth/role/authority，无 route/routeTrace |
| 4 | 回传入口 | `opencode/packages/opencode/src/question/index.ts:114-132` | 仅 `Question.reply(requestID, answers)`（HTTP `POST /question/:requestID/reply`）可解挂 |
| 5 | 工具可见性 | `tool/registry.ts:202,228` | `questionEnabled = ["app","cli","desktop"].includes(flags.client) || OPENCODE_ENABLE_QUESTION_TOOL`；`OPENCODE_CLIENT` 缺省 `cli`（`effect/runtime-flags.ts:56`）⇒ 工具在注册表内 |

## 2. 桥侧（U0）

| # | 环节 | 证据 | 要点 |
|---|------|------|------|
| 6 | V1→V2 映射 | `modules/模块0_核适配层/u0_kernel_adapter.py:1003-1012` | `question.asked` → `question.v2.asked`，**仅类型名映射、载荷透传**（不加寻址） |
| 7 | 全局透传 | `modules/模块0_核适配层/u0_http_bridge.py:1616-1618` | 所有核事件不按 session 过滤透传给 Cherry 客户端 |
| 8 | 治理消费 | `modules/模块0_核适配层/u0_governance_consumer.py:2308-2312` | `feed_kernel_event` 仅处理 `permission.v2.asked`；**无 question 分支** |
| 9 | 全仓穷举 | grep `question.v2.asked`（modules/**）：仅 `sse_mapper.py`（分类器）与测试文件；`extract_control_request`（`sse_mapper.py:228-247`）**无生产调用方** | 桥侧**零生产消费** |
| 10 | 回传端点（存在但无生产者） | `u0_http_bridge.py:1117-1130`（`_handle_reply_question`）→ `u0_kernel_adapter.py:462-485`（`reply_question`，`{"answers": [[decision]]}`） | 端点保留（O-1 兼容），但没有任何 UI/渲染路径对接 |

## 3. Cherry 面（主进程 / 渲染层）

| # | 环节 | 证据 | 要点 |
|---|------|------|------|
| 11 | 控制事件分类 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:170` | `CONTROL_EVENT_TYPES = {permission.v2.asked, question.v2.asked}` |
| 12 | 控制事件绝不转 chunk | 同文件 `:1559-1565`（dispatch）、`:592-594`（mapToTextStreamPart 对 control 返回 null） | question 不入文本流 |
| 13 | **生产实例无处理器** | `SessionMessageService.ts:204`：`new ServiceCtor({ publishToBus: false })`——**未传 `onControlEvent`**（options 定义 `:154-162`） ⇒ 落入兜底：`:1676-1694` `logger.info('Eureka control request observed (left for U3 channel)')` **仅记日志即丢弃** | **静默丢弃** |
| 14 | 子会话通路同断 | `ChildSessionCoordinator.ts:286-289`（mapEvent）+ `EurekaAgentService.ts:2436-2448`（`mapEvent: mapToTextStreamPart`） | 子会话事件经 mapEvent=null 丢弃 |
| 15 | 无渲染/回传消费者 | 渲染层 `u6Signal.ts` 只消费 `u6_signal.v2.published`（U6 信号）；`resolveU6QuestionDecision`（`EurekaAgentService.ts:697-769`）仅两 source（governance_submission / permission_ask） | kernel question 无卡、无回传 |

## 4. U6/E58 路径对照（另一条已接线路——供设计增量参考）

| # | 环节 | 证据 | 状态 |
|---|------|------|------|
| 16 | E58 信封（仅 L3） | `u0_governance_consumer.py:1170-1187`（`_publish_question_card_signal` 追加 envelope：L3 ⇒ escalate_root + routeTrace=[originator]） | ✅ 已接（governance/permission 两 source） |
| 17 | source 封闭二分形 | 契约 `public/interface_stub/U6_human_signal_gateway.pyi:82-88`；实现 `modules/模块6_人机信号网关/u6_human_signal_gateway.py:70,444-498` | ❌ kernel question 无 source；`permission_ask` 强校验 `per_` 前缀（`:494-498`）——`que_` 无法复用 |
| 18 | 四轴寻址（contract 2.2.0 已冻结，消费者未实现） | 契约 `U6_human_signal_gateway.pyi:90-107`（origin/role/authority/depth）；发布侧未填（`u0_governance_consumer.py:1161-1169` 仍 `parent_session_id=None` 无四轴）；模块 6 实现零四轴字段；TS 投影 `packages/shared/agents/types.ts:205-210` 无四轴 | ❌ 未落 |
| 19 | 渲染层硬编码 | `cherry-studio-v1.9/src/renderer/src/store/u6Signal.ts:104-117`（`parent_session_id: null` 在 L109） | ❌ 未修正（设计 §6「本设计修正」项） |
| 20 | E58 实现档自身留项 | `.trae/documents/f14-session-abstraction/evidence/SB-C/e58/00_SBC_E58_execution_report.md` §七.1「L2 接线留后」 | 登记 |

## 5. 结论

1. **子代理调用 kernel `question` 的实际路径 = 事件被丢弃 + 工具永久悬挂**（第 1~15 条）；**不携带**四轴寻址；**不经** E58 route/routeTrace。
2. U6/E58 路径已接线的只是 **governance_submission / permission_ask** 两类 source（第 16~17 条）；kernel question 接入需要 **U6 source 域扩展**（触 public/** 契约）+ 四轴寻址落地（第 18~19 条）。
3. ⇒ P2b 前置不满足；P2c 设计增量（方案 A）见变更档 `.trae/documents/20261006_模块0_F19R3b能力穿透放开.md` §2.2；因触 `public/**` 红线，**本批零实现**。
4. 补充：非交互 CLI 路径 question 双重受限（defaults deny + CLI 会话级 deny 注入 `cli/cmd/run.ts:430-448` → `subagent-permissions.ts:21-27` 传播）——未来穿透接线对 CLI 非交互仍不可用（登记）。
