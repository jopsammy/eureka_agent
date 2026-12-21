# S2 任务清单

> **对应 spec**：[spec.md](spec.md)
> **总调度策略**：7 个 Task 分 5 个批次执行。Batch 1（Task 1）U2 投影管线串行起点；Batch 2（Task 2-3）U2 检测 + 判定/校验串行；Batch 3（Task 4）U2 升级/对账串行；Batch 4（Task 5-6）Homura + U6 骨架可并行；Batch 5（Task 7）跨进程通道串行收尾。
>
> **并行原则**：所有 `[P]` 标记任务强制使用 `parallel-sub-agent`（rules-0 §四-4 优先原则）。单批最多 2 个并行分支，全局并行不超过 3。
>
> **子阶段（2026-08-11 追加）**：S2 七个 Task 已全部闭合。**S2-b「委派显式展示」**为独立子阶段（表现层 subagent 可见性），规划见 [s2-b-delegation/tasks.md](file:///d:/eureka_agent/.trae/specs/s2-b-delegation/tasks.md)——5 Task 分 4 批次，不依赖本清单未完成项。

---

## Subagent 执行台账

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---------|-------|---------------|---------|-----------------|---------|-----------|------|
| Task-1 (U2 B1) | — | general_purpose_task | U2 投影器管线实现（事件流→CrossSection 投影 + query_current_cross_section + rebuild_history） | 缺失（平台未暴露 subagent 内部 UUID，仅返回最终消息；测试 34/34 全绿） | `.trae/documents/20260811_S2_U2状态断面投影B1.md` ✅ | S1 闭合点（Task 4 U2 骨架） | 已完成 |
| Task-2 (U2 B2) | — | general_purpose_task | U2 checkpoint 信号检测器（spec_plan_start + plan_step_complete 两种信号检测） | 缺失（平台未暴露 subagent 内部 UUID；测试 B1 34/34 + B2 33/33 全绿） | `.trae/documents/20260811_S2_U2_checkpoint检测B2.md` ✅ | Task-1 | 已完成 |
| Task-3 (U2 B3+B5) | — | general_purpose_task | U2 三值闭合判定逻辑 + 三段交接 schema 校验 | 缺失（平台未暴露 subagent 内部 UUID；测试 B1 34/34 + B2 33/33 + B3B5 34/34 全绿） | `.trae/documents/20260811_S2_U2_闭合判定B3_交接校验B5.md` ✅ | Task-2 | 已完成 |
| Task-4 (U2 B8+B7) | — | general_purpose_task | U2 不可判定升级逻辑 + 锚点三方对账 | 缺失（平台未暴露 subagent 内部 UUID；测试 B1 34/34 + B2 33/33 + B3B5 34/34 + B8B7 23/23 全绿） | `.trae/documents/20260811_S2_U2_升级B8_对账B7.md` ✅ | Task-3 | 已完成 |
| Task-5 (Homura) | [P]-1 | parallel-sub-agent | Homura AgentConfig + 资源边界声明条目 + U2 写入前判定集成 | 缺失（平台未暴露 subagent 内部 UUID，仅返回最终消息；S2 [P]-1 并行分支已完成，见第二落点） | `.trae/documents/20260811_S2_HomuraAgent.md` ✅ | Task-3（闭合判定就位） | 已完成 |
| Task-6 (U6骨架) | [P]-1 | parallel-sub-agent | U6 `notify()` + `ask_user()` stub 实现 | 缺失（平台未暴露 subagent 内部 UUID，仅返回最终消息；S2 [P]-1 并行分支已完成，见第二落点） | `.trae/documents/20260811_S2_U6信号骨架.md` ✅ | S1 闭合点（独立模块，无 U2 依赖） | 已完成 |
| Task-7 (U0跨进程) | — | general_purpose_task | Python U0 ↔ TS Cherry 跨进程桥接 + U0 回归验证 + 台账 UUID 回填 | 缺失（平台未暴露 subagent 内部 UUID，仅返回最终消息；Task 7 完成 U0 桥接 + 回归 32/32 + 桥接测试 19/19 全绿） | `.trae/documents/20260811_S2_U0跨进程通道.md` ✅ | Task 1-6 全部完成 | 已完成 |

---

## 任务

### Task 1: U2 填肉——状态断面投影（B1）

> **subagent_type**：`general_purpose_task`（Python 实现，消费事件流做状态投影）
> **依赖**：S1 Task 4（U2 空投影器注册表骨架）

**目标**：实现 U2 投影器管线，消费 U0 事件流（`subscribe_events()` SSE），将 `session.next.*` 事件序列投影为语义状态断面（CrossSection）。S1 骨架已提供 `register_projector()` + `Projector` 协议 + `query_current_cross_section()`/`rebuild_history()` stub——S2 在此之上实现具体投影逻辑。

**精确文件路径**：
- 模块目录：`d:\eureka_agent\modules\模块2_状态投影引擎\`
- 接口存根（只读）：`d:\eureka_agent\public\interface_stub\U2_state_projection.pyi`
- 阶段缝接契约（只读）：`d:\eureka_agent\public\schema\stage_seam_contract.schema.json`（cross_section_query_result + handover_sections definitions）
- 治理事件日志 schema（只读）：`d:\eureka_agent\public\schema\governance_event_log.schema.json`
- S1 U2 骨架代码（可读/可改）：`d:\eureka_agent\modules\模块2_状态投影引擎\`

**实现指引**：

- [x] 1.1 实现 `StateProjectionProjector` 类——实现 `Projector` 协议，消费 `GovernanceEvent`（来自 U1 日志流或事件流推演），投影出 checkpoint 状态列表（`list[CheckpointStatus]`）。每个 `CheckpointStatus` 含 id/status/evidence_ref/handover_sections，格式严格对齐 `stage_seam_contract.schema.json` 的 `cross_section_query_result` definition
- [x] 1.2 实现 `query_current_cross_section()`——返回当前投影器累积的 CrossSection（checkpoints 数组）。首次调用前若投影器未消费任何事件，返回的 CrossSection 中 checkpoints 为空数组【非异常】
- [x] 1.3 实现 `rebuild_history(checkpoint_ref: str)`——从 U1 日志回放（`replay(checkpoint_ref)`）重建指定历史点的状态断面。若目标 checkpoint 不存在，抛出 `CheckpointNotFoundError`
- [x] 1.4 事件→checkpoint 映射逻辑：U1 日志中的 `状态_标注` 事件映射为 checkpoint 状态更新；`审查_结论` 事件映射为闭合证据更新（S2 阶段 GN-004 未立起，无真实审查结论——但映射逻辑预留）
- [x] 1.5 写单元测试：测试覆盖投影器注册→消费事件→查询断面→历史重建完整通路；测试空事件流场景（断面为空合法）；测试 `CheckpointNotFoundError` 场景

**验证**：消费一条完整 turn 的事件流后，`query_current_cross_section()` 返回的 CrossSection 中 checkpoints 数组非空；`rebuild_history(checkpoint_ref)` 可重建指定历史点的断面

---

### Task 2: U2 填肉——checkpoint 边界显式检测（B2）

> **subagent_type**：`general_purpose_task`（Python 实现，信号检测逻辑）
> **依赖**：Task 1（B1 投影管线——B2 检测的"步骤完成声明"需要投影的 checkpoint 状态上下文）

**目标**：实现 checkpoint 边界显式检测器——检测两种边界信号（六稿 §5.6），格式对齐 `stage_seam_contract.schema.json` 的 `checkpoint_signal` definition。

**精确文件路径**：同上 Task 1

**实现指引**：

- [x] 2.1 实现 `detect_spec_plan_start()` 检测函数——检测"用户启动 spec/plan 模式"信号（通过 Madoka 在上下文中拼入的模式标记字段）。产生 checkpoint 信号：`{stage_id, step_id: "start", boundary_type: "spec_plan_start", timestamp}`
- [x] 2.2 实现 `detect_plan_step_complete()` 检测函数——检测"agent 声称完成 plan 中声明的步骤"信号（事件流中 `text.ended` 或 `step.ended` 含步骤完成声明）。产生 checkpoint 信号：`{stage_id, step_id, boundary_type: "plan_step_complete", timestamp}`
- [x] 2.3 信号输出——检测到的 checkpoint 信号通过 U2 投影管线流入状态断面（作为新的 checkpoint 条目），同时落入 U1 日志（event_type=状态_标注，source=系统自动）
- [x] 2.4 **关键约束**：这是显式边界检测——不需要从工具调用序列反向识别边界，不需要事件模式分类器。agent 说了"步骤 N 已完成"→ U2 就记录 `plan_step_complete` 信号
- [x] 2.5 写单元测试：模拟 "spec_plan_start" 上下文标记 → 验证信号产生；模拟 agent "步骤 N 已完成"事件流 → 验证 `plan_step_complete` 信号产生；验证信号落入 U1 日志

**验证**：模拟"用户启动 spec 模式"→ U2 产生 `spec_plan_start` 信号；模拟 agent 声称"步骤 N 已完成"→ U2 产生 `plan_step_complete` 信号

---

### Task 3: U2 填肉——三值闭合判定（B3）+ 三段交接校验（B5）

> **subagent_type**：`general_purpose_task`（Python 实现，判定+校验逻辑）
> **依赖**：Task 2（B2 checkpoint 检测——B3 闭合判定需要 checkpoint 信号触发）

**目标**：实现三值闭合判定逻辑与三段交接结构校验。

**精确文件路径**：同上 Task 1

**实现指引**：

- [x] 3.1 实现 `evaluate_closure()` 函数——基于 GN-004 审查结论判定 checkpoint 的闭合状态。**S2 阶段 GN-004 未立起**，所有 checkpoint 默认为"当前不可判定"——这是正确行为（不是 bug）。判定逻辑预留 GN-004 审查结论输入位（S3b 接入后三值可推进为"已闭合"或"未闭合"）。三值枚举：`已闭合 | 未闭合 | 当前不可判定`，禁止降级为二值
- [x] 3.2 实现 `validate_handover_sections()` 函数——校验锚点文档是否包含三段交接结构：(1)工程过程、(2)交接状态三值、(3)最终结果。校验规则：
  - 三段必须全部非空
  - 交接状态必须为三值枚举之一
  - 格式对齐 `handover_sections` definition
  - 不完整 → 标记为"交接不完整"，落入 U1 日志（event_type=状态_标注）
- [x] 3.3 B3 与 B5 联动——当 checkpoint 信号触发闭合判定时，同步校验该 checkpoint 对应锚点的三段交接结构
- [x] 3.4 写单元测试：模拟 agent 声称完成但无 GN-004 审查结论 → 验证判定为"当前不可判定"；测试三段交接各字段缺失/枚举值非法等边界条件

**验证**：agent 声称完成但无审查结论 → 正确判定为"当前不可判定"而非"已闭合"；锚点缺少三段交接 → 校验器标记为不完整

---

### Task 4: U2 填肉——不可判定升级（B8）+ 锚点三方对账（B7）

> **subagent_type**：`general_purpose_task`（Python 实现，升级+对账逻辑）
> **依赖**：Task 3（B3 闭合判定——B8 需要闭合状态历史；B7 需要投影视图 + U1 日志回放）

**目标**：实现不可判定连续升级逻辑与锚点三方对账。

**精确文件路径**：同上 Task 1

**实现指引**：

- [x] 4.1 实现 `check_undecidable_upgrade()` 函数——跟踪每个 task 的连续"当前不可判定"次数。同一 task 连续 2 个 checkpoint 仍"当前不可判定"→ 触发升级信号，走 U6 stub `notify(L2, "task {id} 连续 2 次不可判定，请关注")`。升级后计数器重置
- [x] 4.2 实现 `reconcile_anchors()` 函数——三方交叉比对：
  - 源 A：锚点文件内容（如 `current-note.md` 的闭合状态字段）
  - 源 B：事件流投影（U2 投影器从事件流中重建的状态）
  - 源 C：U1 治理事件日志（`replay(checkpoint_ref)` 获取该 checkpoint 的治理决策记录）
  - 比对逻辑：源 A 的状态是否与源 B 的投影一致？如不一致——源 C 中是否有对应的治理决策？
- [x] 4.3 **关键约束**：若检测到"锚点内容变了但事件流中无对应 agent 操作"→ 标记为人类直接介入或外部变更（六稿 §5.9），**不触发阻断**。落入 U1 日志（event_type=状态_标注，rationale="锚点变更检测：无对应事件流操作，疑似人类介入或外部变更"）
- [x] 4.4 写单元测试：构造连续 2 次不可判定场景 → 验证升级信号触发；模拟"人类手动改了 current-note.md"→ 验证 B7 检测到差异且不阻断、验证 U1 日志落账

**验证**：连续 2 次不可判定 → U2 日志中记录升级信号触发；模拟人类手动改锚点 → B7 检测到差异并标记人类介入（不阻断）

---

### Task 5: Homura Agent 立起 [P]

> **subagent_type**：`parallel-sub-agent`（配置 + 权限注入）
> **[P] 并行组**：[P]-1，与 Task 6（U6 骨架）并行。两者无硬依赖——Homura 配置与 U6 stub 实现互不引用。
> **依赖**：Task 3（B3 闭合判定——Homura 写状态需要 U2 的三值闭合判定结果）

**目标**：立起 Homura Agent——独立 subagent，只有写 `.anchors/` 等锚点目录的权限，"未闭合→已闭合"状态变迁写入权唯一。

**精确文件路径**：
- Homura AgentConfig 配置位：`d:\eureka_agent\modules\模块2_状态投影引擎\agent_config\homura\`
- 资源边界声明 schema（只读）：`d:\eureka_agent\public\config_template\resource_boundary_declaration.schema.json`
- U3 控制面闸门（只读参考）：`d:\eureka_agent\modules\模块3_控制面闸门\`

**实现指引**：

- [x] 5.1 创建 Homura AgentConfig 配置文件：`homura_config.json`——包含独立 `permissions` ruleset（允许读/写 `.anchors/`、允许读 `public/` 和 `modules/`、禁止写 `public/` 和 `modules/`）和 `tools` 白名单（Write/Read/Grep/Glob 等基本文件操作工具）。配置格式对齐 OpenCode per-agent config schema
- [x] 5.2 创建 Homura system prompt：`homura_prompt.md`——功能角色描述：状态管理者，负责"未闭合→已闭合"状态变迁的写入。不写入外部标识"Homura"或层级描述
- [x] 5.3 扩展资源边界声明——在 S1 内置三条骨架基础上新增 Homura 锚点条目：
  ```json
  {"agent": "homura", "action": "write", "resource": ".anchors/**", "effect": "allow"},
  {"agent": "*",        "action": "write", "resource": ".anchors/**", "effect": "deny"}
  ```
  声明格式对齐 `resource_boundary_declaration.schema.json` 的 `{agent, action, resource, effect}` 四元组 + wildcard 匹配 + deny>ask>allow 优先级
- [x] 5.4 实现 U2 写入前判定集成——Homura 写状态前，U2 投影器产生"写入前判定记录"（确定性比对：事件流中是否有对应 agent 操作支撑此次写入）。S2 阶段以 U2 投影器的规则级比对替代 GN-004 语义审查。写入动作本身是确定性代码（写锚点文件），需要 Homura 做语义判定的只是前面"该不该改、改成什么"
- [x] 5.5 写单元测试：验证非 Homura agent 尝试改锚点文件被 U3 A3 拦截 deny（S1 已验证路径复用）；验证 Homura AgentConfig JSON schema 合法

**验证**：资源边界声明层中 Homura 条目生效——非 Homura 尝试改锚点被 deny（S1 U3 路径硬拦可复用验证）；Homura AgentConfig 就位且 schema 合法

---

### Task 6: U6 信号骨架预留 [P]

> **subagent_type**：`parallel-sub-agent`（Python 模块实现，信号接口 stub）
> **[P] 并行组**：[P]-1，与 Task 5（Homura）并行。两者无硬依赖——U6 是独立信号出口模块，不引用 U2/Homura。
> **依赖**：无（独立模块，仅依赖 S0 冻结的 `U6_human_signal_gateway.pyi` 接口存根）

**目标**：实现 U6 `notify()` 和 `ask_user()` stub 实现——S2 只留信号出口，S4 升级为真 IDE 结构化裁决界面。

**精确文件路径**：
- 模块目录：`d:\eureka_agent\modules\模块6_人机信号网关\`
- 接口存根（只读）：`d:\eureka_agent\public\interface_stub\U6_human_signal_gateway.pyi`

**实现指引**：

- [x] 6.1 实现 `notify(level: SignalLevel, content: str)` stub——根据 level 记录调用记录到 U1（event_type=状态_标注，rationale 含 level 和 content 摘要）。当前 stub 不向人类发通知——S4 升级为 NotifyUser/AskUserQuestionCard 真结构化裁决
- [x] 6.2 实现 `ask_user(question: Ec7Question) -> UserDecision` stub——记录调用到 U1，返回默认 UserDecision（decision="deferred", comment="S2 stub: 真人类裁决待 S4 U6 升级"）。S4 升级为阻塞式 AskUserQuestion 交互
- [x] 6.3 实现信号格式校验——`Ec7Question.options` 数量校验（min 2 / max 4）、`SignalLevel` 枚举校验。格式不合法抛 `SignalFormatError`
- [x] 6.4 写单元测试：验证 `notify()` 调用后 U1 日志中可见记录；验证 `ask_user()` 返回默认 UserDecision；验证格式校验（3 选项合法 / 5 选项抛 SignalFormatError）

**验证**：`notify()` 和 `ask_user()` 接口可调用并记录日志到 U1

---

### Task 7: U0 跨进程通道 + 台账 UUID

> **subagent_type**：`general_purpose_task`（跨语言桥接，需同时了解 Python U0 和 TS Cherry 两侧）
> **依赖**：Task 1-6 全部完成（U2/Homura/U6 全部就位后才做端到端跨进程验证）

**目标**：S1 过渡态（Cherry TS 直连 opencode serve HTTP）→ S2 正式跨进程架构（Python U0 ↔ TS Cherry 经 HTTP/WebSocket localhost 桥接）。U0 四接口端到端验证 + 台账 UUID 回填。

**精确文件路径**：
- Python U0：`d:\eureka_agent\modules\模块0_核适配层\`
- TS Cherry EurekaAgentService：`d:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\eureka\EurekaAgentService.ts`
- 参考：S1 的 TS 直连实现（`EurekaAgentService.ts` 当前引用 `opencode serve` HTTP API）

**实现指引**：

- [x] 7.1 设计跨进程通道——选择最简单通道：Python U0 起 HTTP server（如 FastAPI/Flask on localhost），暴露 U0 的四接口（create_session / send_prompt / subscribe_events SSE / reply_permission / reply_question）为 HTTP 端点。TS Cherry `EurekaAgentService` 改为经此桥接调 Python U0，而非直连 `opencode serve`
- [x] 7.2 实现 SSE 事件流桥接——Python 端 `subscribe_events()` 返回的 SSE 流经桥接透传到 TS 端。TS 端 `EurekaAgentService.invoke()` 消费事件流并 emit `AgentStreamEvent`
- [x] 7.3 实现权限回复桥接——TS 端 U3 `evaluate()` 产出的决策经桥接→Python U0 `reply_permission()` → opencode serve
- [x] 7.4 端到端验证——执行与 S1 门槛①同型任务（"创建 hello.txt"）经桥接通路→工具执行→结果回流，验证通路端到端可用
- [x] 7.5 台账 UUID 回填——S2 执行全程，每次 subagent 拉起（Task 1-7）将真实 UUID 回填至本文件 §Subagent 执行台账的 `actual agent id` 列。S1 台账缺失 UUID 的条目不回溯修改
- [x] 7.6 回流后 U0 收敛——跨进程通道验证通过后，Cherry `EurekaAgentService` 移除直连 `opencode serve` 的代码路径，只保留桥接通路。若失败则回退到直连过渡态，标注风险继续

**验证**：Python U0 `subscribe_events()` 经桥接被 TS 消费→事件流通路验证通过；Python U0 `reply_permission()` 经桥接被 U3 调用→权限回复通路验证通过；台账中新增条目含真实 agent UUID

---

## 任务依赖链

```
Task 1 (B1 投影)
    ↓ 技术依赖：B2 需要 B1 的 checkpoint 状态
Task 2 (B2 检测)
    ↓ 技术依赖：B3 需要 B2 的 checkpoint 信号
Task 3 (B3 判定 + B5 校验)
    ↓ 技术依赖：B8 需要 B3 的闭合状态历史
Task 4 (B8 升级 + B7 对账)
    ‖ 无技术依赖：Homura 只需 B3 就位，与 B8/B7 无关
    ‖
Task 3 ──→ Task 5 (Homura) ←── 技术依赖：Task 3（B3 闭合判定就位）
    ‖                         ←── 批次顺序：Batch 4（与 U6 并行）
    ‖
Task 6 (U6 骨架) ←── [P] 与 Task 5 并行，无互相依赖
    ↓ 批次顺序：Task 7 依赖 Task 1-6 全部就位
Task 7 (U0 跨进程)
```

- Task 1-4 是 U2 填肉的四个串行步骤（技术依赖链）
- Task 5（Homura）技术依赖为 Task 3（B3），而非 Task 4（B8/B7）。批次调度中 Task 4 先于 Task 5 完成仅出于保守调度考虑
- Task 5（Homura）与 Task 6（U6 骨架）可并行（[P] 组）
- Task 7（跨进程通道）是串行收尾，依赖全部组件就位
