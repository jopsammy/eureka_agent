# S3a Submission 事务收敛策略

- 日期：2026-08-16
- 状态：方案 B 已获人类认同，待落地（尚未实施）
- 作者与读者：本文是**可独立交接的决策锚点**——任何独立断面 agent 在失去上下文时，仅阅读本文 + 下方"交接必读"即可继续推进实施与验证，无需依赖对话历史。
- 范围：S3a 真实运行时的 `governance_submit -> governance_question -> 人类裁决 -> Geass/Homura -> U1` 收敛
- 不在范围：S3b、U5/U5p、S4、S5、通用工作流平台、消息队列、分布式协调、自动重派、GN-004 的完整独立评测实现

---

## 0. 交接必读（上下文重建清单）

在继续任何工作前，先确认以下事实基线（按优先级，均为只读依据）：

| 依据 | 路径 | 用途 |
|---|---|---|
| 本策略 | `S3a_submission_事务收敛策略.md`（本文） | 唯一待实施的方案与边界 |
| 活跃规格 | `.trae/specs/converge-s3a-runtime/{spec.md,tasks.md,checklist.md}` | S3a 运行时收敛的唯一当前规格（已含本文结论后） |
| 永久规范锚点 | `AGENTS.md`、六稿、三篇理论论文、治理行为清册 | 裁定架构歧义的最高权威，本策略不得违背 |
| 阶段交付契约 | `.trae/specs/S阶段缝接表.md` | S3a/S3b 边界 |
| 模块所有权 | `.trae/specs/工程目录拓扑.md` | 模块职责与依赖边界 |
| 当前状态 | `current-note.md` | 做到哪、未闭合项、接续入口 |

### 0.1 已确证的事实基线（不可复现也可信任）

- Case 1（核前 deny + 文件不变 + 模型转向 submit）：**通过**。
- Case 2（模型实际调用 `governance_submit` + Cherry 出现独立 `governance_question`）：**通过**。
- Case 3（批准后仅 Geass 执行 + 主线程收到终态 + U1 完整 dispatch/result）：**未闭合**。
- `test31`（`contract-sandbox-schema-test31-20260816-01`）已证明：人类批准后 Geass 确实创建子会话并写入了目标文件，但主线程未收到最终结果、U1 只有人类批准而没有 dispatch/result。
- 根因：submission 状态分散在 U0 内存、Cherry 内存卡片、SSE 与 Geass 子会话推断中，没有单一、持久、可查询的权威状态机。
- `u.split` 已修复：`governance_submit.ts` / `governance_query.ts` 的工具返回已由裸对象改为 `JSON.stringify(...)`（插件 ToolResult 必须为 string 或 `{output:string}`）。
- 方案 B 已获人类认同（2026-08-16）。

### 0.2 禁止的局部优化（已否决，不得再犯）

- 不得通过调大 SSE idle、加心跳、延长长连接来"修复"事务语义。
- 不得把 `prompt_async` 的 204 当作执行完成。
- 不得在 Cherry 卡片里先删登记、先收卡、再 fire-and-forget 发裁决请求。
- 不得把 `approved` 当作 `execution_succeeded`（人类批准 ≠ 执行完成）。
- 不得用 test28/test29/test30/test31 作为 Case 3 通过证据。

---

## 1. 人类意图与不可违背约束

治理 submission 是以 `submission_id` 标识的 Madoka 事务。

- `wait=false`：异步并行。提交成功后立即返回 `submitted`；主线程可继续；随后可用 `governance_query(submission_id)` 向 Madoka 召回该事务状态。
- `wait=true`：只阻塞当前这一次 `governance_submit` 调用，直到该事务到达**真实终态**；它不是 UI 等待、SSE 保活或新机制。
- 没有心跳机制设计，也不应通过调大 SSE 超时或维持长连接修复事务语义。
- 人类批准的是变更意图，不是 eureka 的直写授权；contract 只能由 Geass 执行，anchor 只能由 Homura 执行。
- 失败关闭：治理代理失败或执行状态不可确认时，禁止回退 eureka/主线程直写。
- U1 必须能关联硬拒绝、submission、人类裁决、治理代理与执行结果。
- 后续 GN-004 的调度方式是：主线程/subagent 请求 Madoka，Madoka 决定是否审查并调度 GN-004，GN-004 只返回结论，Madoka 将结论路由给后续状态或执行者——不是 agent 直接拉起 GN-004。

---

## 2. 刺探事实与根因分层

### 2.1 直接证据（文件/行）

- U0 将 pending/resolved 状态保存在 `_PENDING_SUBMISSION` / `_RESOLVED_SUBMISSION` 进程内 dict，重启即丢失。见 `modules/模块0_核适配层/u0_governance_consumer.py`。
- bridge 的 `wait=true` 每 2 秒轮询 U0 内存状态，300 秒兜底返回伪 `timeout`。见 `modules/模块0_核适配层/u0_http_bridge.py`。
- 人类 allow 后即将 submission 标为 `approved`，并用 `create_task` 后台调度 Geass；未确认执行结果。
- Geass 的 `send_prompt` 调用核 `prompt_async`，204 只表示任务被接受；当前代码却立即发布 `subagent-finish`（源码插桩标签 `publishing_premature_finish`）。
- Cherry 治理卡使用进程内 `GOVERNANCE_QUESTION_PENDING`；裁决时先删登记、先收卡、再 `void replyImpl(...)` 异步提交，未确认服务端成功。
- 主聊天 SSE 因无事件被 bridge 15 秒空闲回收；它是流式展示通道，不是事务状态来源。

### 2.2 根因分层

| 层次 | 结论 | 影响 |
|---|---|---|
| 架构 | submission 没有单一、持久、可查询的权威状态机 | U0、Cherry、SSE、子会话各自维护或推断状态 |
| 工程 | `prompt_async` 被当作执行完成；卡片 reply fire-and-forget | 假完成、无执行结果回执、UI 与后端状态可能分叉 |
| 鲁棒性 | 状态和卡片登记均为内存；重启/断流后不可恢复 | `governance_query` 不能可靠按 id 召回，执行中事务无法审计 |

主根因是架构。工程和鲁棒性问题均由该架构缺口具体化。

---

## 3. 方案分叉（已裁决）

| 方案 | 权威放在哪 | 结论 | 否决/采纳理由 |
|---|---|---|---|
| A | U0 内存 + 局部修 UI/SSE | 否决 | 违反可按 id 召回意图；不能跨重启恢复；混淆批准/调度/执行完成 |
| B | Madoka 私有持久 submission 事务账本 | **采纳** | 符合 wait 语义；解决恢复/幂等/审计/执行结果定义；本地 JSONL+投影即可落地 |
| C | U1 作为唯一 submission 状态源 | 否决 | U1 public schema 封闭且字段不足；审计镜像不应兼任状态机 |

---

## 4. 推荐目标架构（方案 B）

```text
Eureka / governance_submit
        |
        v
Madoka Submission Store (唯一权威)
  - append-only private events
  - current projection by submission_id
  - idempotent submit / decision / execution report
        |
        +----> U0 HTTP adapter
        |       - wait=false immediate snapshot
        |       - wait=true request-local wait for terminal state
        |       - governance_query reads projection
        |
        +----> Cherry
        |       - render snapshot / submit decision command
        |       - never owns business pending state
        |
        +----> Geass / Homura
                - receive dispatch
                - report actual execution outcome

U1: append-only audit mirror of accepted / decision / dispatch / result facts
SSE: low-latency notification and main-chat rendering only; never transaction authority
```

---

## 5. 最小状态机（含迁移表）

### 5.1 状态

```text
submitted
  -> awaiting_human
  -> rejected                         terminal

awaiting_human
  -> decision_approved
  -> dispatching
  -> executing
  -> execution_succeeded              terminal
  -> execution_failed                 terminal
  -> recovery_required                non-terminal, no automatic re-dispatch
```

### 5.2 迁移表（每行=一条合法事件；缺一行即不可实施）

| 事件 | 前置状态 | 目标状态 | 唯一发起者 | 前置条件 | 幂等键 | 非法迁移处置 |
|---|---|---|---|---|---|---|
| `accepted` | （创建） | `submitted` | Madoka | 信封通过校验，`submission_id` 唯一或同摘要幂等 | `submission_id + content_hash` | 同 id 异摘要拒绝 |
| `question_asked` | `submitted` | `awaiting_human` | Madoka | 已注入 governance_question | `submission_id` | 重复忽略 |
| `human_rejected` | `awaiting_human` | `rejected` | Madoka（消费人类命令） | decision=deny + rationale | `submission_id + decision_id` | 重复返回同结果 |
| `human_approved` | `awaiting_human` | `decision_approved` | Madoka（消费人类命令） | decision=allow 绑定内容摘要/目标/版本 | `submission_id + decision_id` | 内容变化则旧批准失效 |
| `dispatch_started` | `decision_approved` | `dispatching` | Madoka | 记录治理代理 + `child_session_id` | `submission_id + dispatch_attempt` | 已有 child 则不重派 |
| `execution_started` | `dispatching` | `executing` | Madoka（消费核子会话观测） | 子会话开始 | `submission_id` | 重复忽略 |
| `execution_succeeded` | `executing` | `execution_succeeded` | Madoka | 子会话成功终态 + 确定性效果验证通过 | `submission_id + result_ref` | 无效果证据则拒绝 |
| `execution_failed` | `dispatching`/`executing` | `execution_failed` | Madoka | 子会话失败/启动失败/效果验证失败 | `submission_id` | 终态后不可再迁移 |
| `recovery_required` | `dispatching`/`executing` | `recovery_required` | Madoka | 重启后无法确认子会话终态 | `submission_id` | 不自动重派 |

### 5.3 约束

- `decision_approved` / `dispatching` / `executing` 都不是终态；只有 `execution_succeeded` / `execution_failed` / `rejected` 是终态。
- `execution_succeeded` 只表示"人类已批准的受控写被执行 + 确定性效果验证通过"，**不等于** S3b 的独立语义验收或阶段闭合。
- `dispatching` / `executing` 必须记录治理代理和 `child_session_id`。
- `execution_succeeded` 必须附 `result_ref`：子会话终态 + 目标文件指纹/结构证据 + U1 event id。
- `execution_failed` 必须附错误、目标验证结果和 fail-closed 事实。
- 同一 `submission_id` + 同一内容摘要提交为幂等读取；同 ID 不同摘要必须拒绝。

---

## 6. 接口语义

### 6.1 submit

`POST /api/governance/submit`

- `wait=false`：仅在 `accepted/submitted` 已持久化后返回 `{submission_id, status, version}`。
- `wait=true`：当前 HTTP/tool 调用只等待本事务成为 `execution_succeeded`、`rejected` 或 `execution_failed`。不等待 SSE，不使用心跳，不按 `approved`/`dispatching`/`executing` 提前返回。
- 请求断开或 bridge 重启只中止该次 HTTP 调用；submission 仍保留并可 query。

### 6.2 query

`GET /api/governance/submission/:id/status` 与 `governance_query(id)` 返回 Madoka 投影：

```json
{
  "submission_id": "...",
  "status": "awaiting_human|dispatching|executing|execution_succeeded|rejected|execution_failed|recovery_required",
  "version": 1,
  "decision": {"value": "allow|deny", "rationale": "..."},
  "dispatch": {"agent": "geass|homura", "child_session_id": "..."},
  "execution": {"result": "...", "evidence": ["..."]},
  "updated_at": "..."
}
```

### 6.3 decision

卡片只提交幂等裁决命令。Cherry 必须等待 decision receipt 后再将卡更新为 `executing` 或 `rejected`；不得先关卡、删本地状态、再 fire-and-forget 请求。

### 6.4 execution report

Geass/Homura 的真实核子会话终态和最小副作用验证产生受控 execution report。`prompt_async` accepted 只能表示"已调度"，不能表示完成。

---

## 7. 数据与审计策略

### 7.1 Madoka 私有账本

在 Madoka 代码域（`模块3_控制面闸门`）建立私有 append-only `submission_events.jsonl` 与可重建 projection。事件：

```text
accepted
question_asked
human_rejected
human_approved
dispatch_started
execution_started
execution_succeeded
execution_failed
recovery_required
```

该账本是运行事务权威，不是 public 契约，也不作为下游模块公共依赖。每条事件含：`event_id`、`submission_id`、`sequence`、`occurred_at`、`source`、`expected_version`、`payload`。

### 7.2 U1 审计镜像

本次不修改 `public/` schema。U1 继续追加既有合法形状的审计事件，使用：

```text
checkpoint_ref = submission:<submission_id>
```

`decision` / `rationale` 记录 accepted、human approval、dispatch、result 及子会话/证据引用。Madoka 私有账本负责精确状态；U1 负责可回放审计镜像。

- U1 写入失败不能静默：若 U1 是合规审计必需证据，需明确是阻断状态迁移，还是允许前进但标记"审计镜像未确认"。后者不能视为完整闭合。

---

## 8. 组件职责

| 组件 | 应负责 | 不应负责 |
|---|---|---|
| Madoka | 状态迁移、幂等、持久化、投影、恢复、后续调度 GN-004 | UI 状态、SSE 生命周期 |
| U0 | HTTP/SSE 适配、调用 Madoka、接收核执行观测 | pending/resolved 业务真相 |
| Cherry | 渲染快照、提交裁决、显示回执 | 权威 pending map、执行完成推断 |
| SSE | 流式展示、低延迟通知 | 长事务可靠回执、状态唯一来源 |
| Geass/Homura | 执行 dispatch，报告真实结果 | 自行宣布 submission 成功 |
| U1 | 不可变审计镜像 | 当前事务状态机 |

---

## 9. S3a 与 S3b 的边界（关键，防止越阶段）

- **S3a 只做**：人类批准 + 受控执行 + 确定性效果验证 + 可追溯事实 + 可查询状态。
- **S3b 才做**：独立语义审查（GN-004）、"提交-验证-接受"、状态主权、责任追溯链路（U5/U5'）。
- `execution_succeeded` 是 S3a 的终态，**不是** "semantic_acceptance" / "checkpoint_closed" / "契约在全局语义上正确"。
- 效果验证（§10.6）是**确定性结构验证**，不是 GN-004 的语义判定，二者不得混同。

### 9.1 对后续 GN-004 的深化考虑

GN-004 应作为同一事务骨架上的一种**治理执行者/审查者角色**扩展，而非新造一套 review-store：

- 主线程/subagent 向 Madoka 提交审查请求 → Madoka 记录 `submission_id` 并决定是否需要审查 → 调度 GN-004 → GN-004 只返回结论 → Madoka 路由结论。
- 这使 `wait` 语义自然扩展：`wait=false` 返回 `awaiting_review` 后可用 `governance_query` 查；`wait=true` 等到审查终态。
- GN-004 的结论是"审查事实"，Geass 的写成功是"执行事实"，两类事实分开建模。
- 人类价值裁决仍不能被 GN-004 替代：即使 `review_approved`，契约/锚点变更的人类批准仍是必要分支，GN-004 只能成为批准依据之一。
- S3a 实现时，只需把治理执行者做成 Madoka 可选择的角色抽象（当前仅 Geass/Homura），S3b 启用 GN-004 时无需重造。

---

## 10. 实施步骤

1. 冻结术语：废止 `approved = 已执行`、`prompt_async = 完成`、`SSE 已投递 = UI 已可靠呈现`。
2. 在 Madoka 实现私有 SubmissionStore：事件追加、投影重建、按 id 查询、提交/裁决/执行报告幂等、迁移表校验。
3. U0 改为使用 SubmissionStore；移除 `_PENDING_SUBMISSION` / `_RESOLVED_SUBMISSION` 的权威作用。
4. 改 `wait=true` 为 request-local 等待事务终态，无轮询、无 300 秒业务 `timeout` 状态、无 SSE 依赖。
5. 改 Geass/Homura dispatch：先记 dispatch 与 child session，再消费真实核终态；删除 prompt 后伪 `subagent-finish`。
6. 加确定性效果验证（见 §10.6）。
7. U1 追加 accepted/decision/dispatch/result 审计镜像。
8. Cherry 将卡片视觉状态区分为 awaiting human、decision submitted、executing、terminal；仅以 Madoka receipt/snapshot 更新。
9. 修订工具文案与测试：`approved` 不再宣称"已执行"。
10. 完成机械测试后，再从 Case 3 开始重新进行人类验收（不复用 test28-test31）。

### 10.1 人类决策绑定对象

`allow/deny` 必须绑定：内容摘要或规范化 payload、目标资源集合、预期效果、风险版本、`submission_id` 与版本号。内容、目标、作用域或预期效果变化后，旧批准失效并需重新进入 `awaiting_human`。

### 10.2 recovery_required 的人工恢复协议

`recovery_required` 不得自动重派。人工可选路径：
- `mark_failed`；
- 在幂等/效果已核验后 `mark_execution_succeeded`；
- 显式创建新 submission 的 `resubmit`（新 `submission_id` 保留 `previous_submission_id` 和恢复裁决证据）。

原 `submission_id` 不可直接回退或复用为新尝试。

### 10.3 wait=true 的调用级超时/取消（与事务超时分离）

- 调用级 deadline、客户端取消、waiter 清理是 transport 生命周期。
- 调用超时/断开仅返回"等待未完成"，**不修改** submission，不生成"执行失败"或"人类拒绝"业务事实。
- 事务继续由持久状态机推进；同一 `submission_id` 的后续 query 或新的 `wait=true` 可重新附着。

### 10.4 事件契约

每条事件带 `event_id`、`submission_id`、`sequence`、`occurred_at`、`source`、`expected_version`、`child_session_id`（如有）。Madoka 是唯一投影写入者；过期版本、重复 decision、非法逆迁移必须被拒绝并审计。

### 10.5 U1 镜像最小字段

每条镜像至少关联：`submission_id`、事件类型、事务版本、决策 id、agent、`child_session_id`、结果/错误证据引用、相关性 id。

### 10.6 目标效果验证来源与冲突处置

- 验证必须在目标写入后从持久化存储重新读取。
- 验证结果带证据位置/指纹。
- 验证器故障、目标不可读、事件与文件结果冲突时统一进入 `recovery_required` 或 `failed`，不得由 Geass/Homura 自述成功覆盖。
- contract：JSON parse + 目标结构校验 + 文件指纹变化。
- anchor：锚点存在 + 既有三段交接结构校验（三值状态、语义标注）。

---

## 11. 验证矩阵

- `wait=false`：立即 `submitted`，主线程继续；bridge/Cherry 重启后仍可 `governance_query(id)` 得到正确状态。
- `wait=true`：只有 `execution_succeeded/rejected/execution_failed` 才返回；主聊天 SSE 断开不改变 submission。
- human deny：终态 `rejected`，无 dispatch，无文件变更，理由可 query。
- Geass/Homura spawn 或 prompt 失败：`execution_failed`，目标不变，U1 有 dispatch/result。
- prompt accepted 但执行失败：不能显示成功。
- 写入后效果验证失败：`execution_failed` 或 `recovery_required`，不显示成功。
- `submitted`、`executing`、terminal 三个断点分别重启 U0/Cherry/核：无丢单、无重复写、无 eureka 回退直写。
- 幂等：同 id 同摘要重试返回原事务；同 id 异摘要拒绝。
- 版本冲突：过期 decision 被拒绝并返回当前快照。
- 真实 Case 3：hard deny -> submit(wait=true) -> question -> human allow -> dispatch -> execution result -> U1；另测 wait=false + query、deny、agent failure。

---

## 12. 结论与旧证据作废

- 推荐方案解决的是"submission 事务不独立"的主根因，而非某一个界面卡死。
- 复杂度必要但受控：本地私有 JSONL 事件账本和投影，不引入数据库、队列、心跳、后台 worker、工作流引擎或后续阶段能力。
- 当前 S3a 不可闭合。Case 1、Case 2 有效；Case 3 需在本策略实施和回归通过后从头重验。
- **旧 Case 3 证据作废**：test28/test29/test30/test31 不得作为 Case 3 通过证据；其失效原因是缺少主线程终态回执、缺少 U1 dispatch/result、`prompt_async` 被误判为完成。新 Case 3 必须使用全新 submission_id 重验。

---

## 13. 后续步骤

1. 将本文结论同步进 `converge-s3a-runtime` 三件套（spec/tasks/checklist），形成可执行的实施规格。
2. 先形成明确契约和模块拆分（SubmissionStore 落在 `模块3_控制面闸门`，U0 改消费，Cherry 改 receipt 驱动），再实施。
3. 实施完成后进行机械回归和新的 Case 3 人类测试。
4. 全部通过后，S3a 方可闭合，再进入 S3b（GN-004/U5' 在本文 §9 预留的事务骨架上扩展）。

---

## 附：与理论/六稿锚点的映射（自洽性证明）

- 离散检查点替代连续流承载可恢复/可验证/可审计边界：见《从黑圣杯到令咒系统》Ch10。
- 状态治理与权力治理不可互代：见《从黑圣杯到令咒系统》Ch6。
- 子 agent 产出需"提交-验证-接受"，验证独立于子 agent 与主线程：见《从黑圣杯到令咒系统》Ch7 多 Agent 节。
- 未闭合标记不能靠执行者自述：见《长程实践：超越单次能力的结构下限》Ch4 条件6 / Ch6 验证。
- S3a/S3b 阶段边界：见六稿 §7.3/§7.4 与 `S阶段缝接表.md`。
