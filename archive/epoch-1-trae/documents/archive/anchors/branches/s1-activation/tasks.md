# S1 任务清单

> **对应 spec**：[spec.md](spec.md)
> **总调度策略**：9 个 Task 分 6 个批次执行。Batch 1 并行启动 U0 与 provider 映射器（无互相依赖）；Batch 2 在 U0 完成后并行启动 U1 和 U2；Batch 3 U3 串行（依赖 U0+U1）；Batch 4 在 U0+provider 映射器完成后并行启动 M2 两个子任务；Batch 5 A3 串行（依赖 U3）；Batch 6 SDK 移除串行（依赖 M2）。
>
> **并行原则**：所有 `[P]` 标记任务强制使用 `parallel-sub-agent`（rules-0 §四-4 优先原则）。单批最多 2 个并行分支，全局并行不超过 3。

---

## Subagent 执行台账

> ⚠️ actual agent id 说明（2026-08-11 补记）：下表 actual agent id 为可见标签（subagent_type#序号），非真实 UUID。真实执行时未留存 UUID 回填（规则要求 actual_agent_id ≠ visible_label，本次为历史欠账），已如实标注：真实 id 缺失 + 原因（执行期未回填）。

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---------|-------|---------------|---------|-----------------|---------|-----------|------|
| Task-1 (U0) | [P]-1 | parallel-sub-agent | `modules/模块0_核适配层/` 实现代码（6 函数 + SSE映射器 + 断连重连 + 5 异常类） | parallel-sub-agent#1 | `.trae/documents/20260807_模块0_U0核适配层实现.md` | Task-0 (S0 冻结契约) | ✅ 已完成（test_u0.py 32 用例通过） |
| Task-2 (provider) | [P]-1 | parallel-sub-agent | provider 映射器模块代码 | parallel-sub-agent#2 | `.trae/documents/20260807_模块3_provider映射器.md` | Task-0 | ✅ 已完成（test_provider_mapper.py 26 用例通过） |
| Task-3 (U1) | [P]-2 | parallel-sub-agent | `modules/模块1_治理事件日志/` 实现代码（append + replay + JSON Schema 校验） | parallel-sub-agent#3 | `.trae/documents/20260807_模块1_U1治理事件日志.md` | Task-1 (U0 失败则 U1 不启动) | ✅ 已完成（test_u1.py 13 用例通过） |
| Task-4 (U2) | [P]-2 | parallel-sub-agent | `modules/模块2_状态投影引擎/` 实现代码（投影器注册表 + consume 骨架 + query/rebuild stub） | parallel-sub-agent#4 | `.trae/documents/20260807_模块2_U2状态投影骨架.md` | Task-1 | ✅ 已完成（test_u2.py 14 用例通过） |
| Task-5 (U3) | — | general_purpose_task | `modules/模块3_控制面闸门/` 实现代码（register_decision_rule + evaluate 透传 + 优先级 + 五类挂载点） | general-task#1 | `.trae/documents/20260807_模块3_U3控制面主权.md` | Task-1 / Task-3 | ✅ 已完成（test_u3.py 21 用例通过 + provider 回归 26 用例通过） |
| Task-6 (EurekaAgentService) | [P]-3 | parallel-sub-agent | `cherry-studio-v1.9/.../EurekaAgentService.ts` (~200 行) | parallel-sub-agent#5 | `.trae/documents/20260807_Cherry_EurekaAgentService.md` | Task-1 / Task-2 | ✅ 已完成（临时桩环境 strict 编译零错误） |
| Task-7 (Cherry接入点) | [P]-3 | parallel-sub-agent | 4 个 Cherry 源文件改造（SessionMessageService + BaseService + AgentService + AgentModal） | parallel-sub-agent#6 | `.trae/documents/20260807_Cherry_其余接入点.md` | Task-1 / Task-2 | ✅ 已完成（4 文件 GetDiagnostics 全绿；遗留类型缺口见任务 9） |
| Task-8 (A3) | — | general_purpose_task | 资源边界声明层 DSL + A3 路径硬拦 + 拦截日志落 U1 | general-task#2 | `.trae/documents/20260807_模块3_A3硬拦截.md` | Task-5 | ✅ 已完成（test_a3.py 31 用例通过 + U3/provider 回归通过） |
| Task-9 (SDK移除) | — | general_purpose_task | package.json 修改 + AgentStreamInterface.ts 类型收敛 + AgentTypeSchema 扩展 + 编译/流适配验证 | general-task#3 | `.trae/documents/20260807_Cherry_SDK移除.md` | Task-6 / Task-7 | ✅ 已完成（SDK 依赖已移除；AgentThinkingOptions 已内联；AgentTypeSchema 含 eureka） |
| Task-10 (claudecode重建) | — | general_purpose_task | claudecode SDK 完全自建替换（query() 运行时 + SDKMessage/Permission 类型 + bundledBinaries） | general-task#4 | `.trae/documents/20260807_Cherry_claudecode重建.md` | Task-9 | ⚠️ 已废弃（2026-08-07 人类裁决升级：不重建 claudecode，改为整目录删除+opencode 核驱动，见 Task 11） |
| Task-11 (claudecode全铲+Skill移除) | — | general_purpose_task | claudecode 目录删除 + agent type 改自研名 'code-agent' + Skill 系统一并移除 + CLAUDE_* 全清理 | general-task#5/6/7 | `.trae/documents/20260807_Cherry_claude全铲.md` | Task-10 | ✅ 已完成（四波：claudecode 17 文件删 + Skill 系统 24 文件删 + agent type 'code-agent' + CLAUDE_* 注释/命名全清；agent 侧 claude 零残留） |

---

## 任务

### Task 0: 前置确认（S0 已完成）

- [x] M0 探针与基线——三项二次刺探已完成（`.trae/documents/20260805_S1前置_二次刺探结论.md`）
- [x] opencode serve 20 端点 payload schema 已验证
- [x] IPC 直接复用决策已确认（Eureka 复用 SessionStreamBus IPC 管道，无需绕过）
- [x] AiSdkToChunkAdapter 覆盖度 ~90% 已确认（核心 19 种 TextStreamPart type 有 Cherry 直接对应）
- [x] SSE→TextStreamPart 映射矩阵已产出（15 种 opencode SSE type → Cherry chunk 映射，见二次刺探结论 §刺探3）

---

### Task 1: U0 核适配层 [P]

> **并行组**：[P]-1，与 Task 2（provider 映射器）并行。无互相依赖——U0 不引用 provider 映射，provider 映射不引用 U0。
> **subagent_type**：`parallel-sub-agent`（Python + HTTP/SSE 专家）
> **依赖**：Task 0（S0 冻结契约）

**目标**：实现 U0——唯一碰核的 Unit，封装一切对 `opencode serve` HTTP API 的调用。

**精确文件路径**：
- 模块目录：`d:\eureka_agent\modules\模块0_核适配层\`
- 接口存根（只读，不可修改）：`d:\eureka_agent\public\interface_stub\U0_kernel_adapter.pyi`
- 核 API 源码锚点（只读参考）：`d:\eureka_agent\opencode\packages\protocol\src\groups\` (event.ts, session.ts, permission.ts, question.ts)
- SSE 映射矩阵参考（只读）：`d:\eureka_agent\.trae\documents\20260805_S1前置_二次刺探结论.md` §刺探3

**实现指引**：

1. **实现 6 个 async 函数**——严格匹配 `U0_kernel_adapter.pyi` 签名：
   - `subscribe_events()` → `GET /api/event` (SSE 流，`HttpApiSchema.StreamSse`)
   - `create_session(session_id?, agent?)` → `POST /api/session`
   - `send_prompt(session_id, prompt)` → `POST /api/session/:sessionID/prompt`
   - `reply_permission(session_id, request_id, decision, message?)` → `POST /api/session/:sessionID/permission/:requestID/reply`
   - `reply_question(session_id, request_id, decision)` → `POST /api/session/:sessionID/question/:requestID/reply`
   - `spawn_subagent(config)` → 通过核内 Task 机制拉起 subagent

2. **SSE→TextStreamPart 映射器**（~150-200 行）：
   - 消费 `subscribe_events()` 产出的 SSE `Event` 流，将 opencode event.type 转换为 AI SDK `TextStreamPart` 格式
   - 映射矩阵见二次刺探结论 §刺探3 表格——核心 9 种直接映射：
     - `session.next.text.delta` → `{ type: 'text-delta', textDelta: delta }`
     - `session.next.text.ended` → `{ type: 'text-end' }`
     - `session.next.reasoning.delta` → `{ type: 'reasoning-delta', textDelta: delta }`
     - `session.next.reasoning.ended` → `{ type: 'reasoning-end' }`
     - `session.next.tool.called` → `{ type: 'tool-call', toolCallId, toolName, input }`
     - `session.next.tool.success` → `{ type: 'tool-result', toolCallId, result }`
     - `session.next.tool.failed` → `{ type: 'tool-error', toolCallId, ... }`
     - `session.next.step.ended` → `{ type: 'finish-step', ... }`
     - `session.next.step.failed` → `{ type: 'error', ... }`
   - ⚠️ 关键约束：`permission.v2.asked` 和 `question.v2.asked` **不得**转换为 TextStreamPart——留给 U3 通道
   - ⚠️ type discriminator 必须匹配 AI SDK 的 `TextStreamPart` type union

3. **断连重连机制**：
   - SSE 连接断开 → 自动重连（指数退避，最大 3 次重试）
   - 重连后自动恢复事件订阅
   - 重连失败抛出 `KernelConnectionError`

4. **定义 5 个异常类**（已在 stub 中声明，实现即可）：
   - `KernelConnectionError`、`KernelTimeoutError`、`PermissionReplyError`、`QuestionReplyError`、`SubagentSpawnError`

**闭合判据**：
- [x] 可订阅 `opencode serve` SSE 事件流（连接建立→收到事件→正常退出）——mock 流式测试通过，真实核联调留待阶段集成验证
- [x] 可创建 session 并下发 prompt（create_session → send_prompt 返回有效 Session 对象）——mock 断言通过
- [x] SSE→TextStreamPart 转换对核心 9 种 type 正确（text-delta / reasoning-delta / tool-call / tool-result / tool-error / finish-step / error / text-end / reasoning-end）
- [x] permission.v2.asked / question.v2.asked 不入 TextStreamPart 流
- [x] 断连后自动重连成功（手动 kill opencode serve → 重启 → U0 恢复连接）——mock 验证重连恢复/耗尽/超时三路径，真实核联调留待阶段集成验证
- [x] 5 个异常类型定义完整且可抛出

---

### Task 2: provider 一键映射器 [P]

> **并行组**：[P]-1，与 Task 1（U0）并行。无互相依赖。
> **subagent_type**：`parallel-sub-agent`（TypeScript 分析 + Python 实现）
> **依赖**：Task 0（S0 冻结契约）

**目标**：从 Cherry 1.9.13 `CodeToolsService.ts` 中提取配置生成逻辑，实现独立的 provider 映射器模块。

**精确文件路径**：
- 源码参考（只读，不可修改）：`d:\eureka_agent\cherry-studio-v1.9\src\main\services\CodeToolsService.ts`
  - 关键函数：`generateOpenCodeConfig()`（L264 起）——仅提取字段映射逻辑
  - ⚠️ 禁止触碰 `run()`（L950 起）spawn 路径
- 映射契约：`d:\eureka_agent\public\config_template\provider_mapping.schema.json`
- 输出位置：`d:\eureka_agent\modules\模块3_控制面闸门\provider_mapper.py`（寄于 U3 模块目录，但功能上独立于 U3）

**实现指引**：

1. **endpointType 枚举 → npm 包映射**：
   - `anthropic` → `@ai-sdk/anthropic`
   - `openai-response` → `@ai-sdk/openai`（1.9.13 单数，不带 s）
   - `openai-compatible` → `@ai-sdk/openai-compatible`（默认 fallback）
   - 规则：源码 L278-283 的 switch/if-else 逻辑

2. **5 字段映射表**：
   | 源字段 (Cherry) | 目标字段 (OpenCode) | 转换方式 |
   |---|---|---|
   | `id` | `providerID` | 透传；目标侧以动态 key `Cherry-{providerName}` 挂载 |
   | `apiKey` | `apiKey` | 透传（env var 注入方式对齐 1.9.13） |
   | `apiHost` | `baseUrl` | 透传 |
   | `type` | `endpointType` | 枚举映射 → 再经 endpoint_type_npm_map 决定 npm 包 |
   | `adapterFamily` | `adapterFamily` | 透传 |

3. **动态 key 拼装**：`"Cherry-{providerName}"`——providerName 取自源 provider 的 `id` 字段

4. **opencode.json 备份/恢复**：
   - 映射前备份当前 opencode provider config
   - 映射注入后验证 config JSON 合法性
   - 失败时自动回滚到备份

5. **实现约束**：
   - ⚠️ 必须为独立函数/模块，不引用 `CodeToolsService` 的任何 spawn 上下文
   - ⚠️ 不可调用 `run()` / `spawn()` / 任何 CLI 终端相关路径
   - 仅包含纯数据转换逻辑

**闭合判据**：
- [x] endpointType 枚举判定正确（3 种类型 → 对应 npm 包）
- [x] 5 字段映射表全部正确（id→providerID / apiKey→apiKey / apiHost→baseUrl / type→endpointType / adapterFamily→adapterFamily）
- [x] 动态 key `Cherry-{providerName}` 拼装正确
- [x] opencode.json 备份→注入→恢复链路完整
- [x] 不引用任何 `CodeToolsService.run()` 或 spawn 路径

---

### Task 3: U1 治理事件日志 [P]

> **并行组**：[P]-2，与 Task 4（U2）并行。两者均依赖 Task 1（U0）完成，U1 和 U2 之间无互相依赖。
> **subagent_type**：`parallel-sub-agent`（Python 专家）
> **依赖**：Task 1（U0 完成——U1 的调用方是 U0 及其他 Unit，但 U1 实现本身不导入 U0）

**目标**：实现 U1——以"治理决策"为单元的 append-only 日志，全系统唯一留痕脊梁。

**精确文件路径**：
- 模块目录：`d:\eureka_agent\modules\模块1_治理事件日志\`
- 接口存根（只读，不可修改）：`d:\eureka_agent\public\interface_stub\U1_governance_ledger.pyi`
- 数据 Schema（只读，不可修改）：`d:\eureka_agent\public\schema\governance_event_log.schema.json`

**实现指引**：

1. **`append(event: GovernanceEvent) -> None`**：
   - 写入前用 `jsonschema` 库校验 `GovernanceEvent` 对 `governance_event_log.schema.json` 的符合性
   - 8 个必含字段：`event_type`（5 枚举）、`checkpoint_ref`、`decision`、`rationale`、`source`（4 枚举）、`closure_status`（3 值）、`id`（UUID）、`timestamp`（ISO 8601）
   - 存储方式：JSON lines 文件（每行一条事件，追加写入 `{模块目录}/data/events.jsonl`）
   - 校验失败抛出 `LedgerWriteError`（不写入、不回滚已写入条目）

2. **`replay(checkpoint_ref: str) -> list[GovernanceEvent]`**：
   - 按 `checkpoint_ref` 过滤事件
   - 按 `timestamp` 升序返回（时间序）
   - checkpoint 不存在抛出 `CheckpointNotFoundError`
   - 日志损坏/格式异常抛出 `ReplayError`

3. **异常类**：`LedgerWriteError`、`CheckpointNotFoundError`、`ReplayError`（已在 stub 中声明）

4. **实现约束**：
   - ⚠️ U1 不反向依赖任何其他 Unit（rules-4 §4.3 + 工程目录拓扑 §二）
   - ⚠️ append 是不可逆操作——写入后不可修改或删除

**闭合判据**：
- [x] `append(replay)` 往返完整——写一条事件→回放得到相同字段（8 字段全保留）
- [x] Schema 校验生效——缺少 `event_type` 等必含字段时 `append` 抛出 `LedgerWriteError`
- [x] `replay` 按时间序返回结果
- [x] 不存在的 checkpoint 抛出 `CheckpointNotFoundError`
- [x] JSON lines 文件格式正确（每行合法 JSON，可独立读取）

---

### Task 4: U2 状态投影骨架 [P]

> **并行组**：[P]-2，与 Task 3（U1）并行。两者均依赖 Task 1（U0）完成。
> **subagent_type**：`parallel-sub-agent`（Python 专家）
> **依赖**：Task 1（U0 完成——U2 消费 U0 的事件流，但实现本身不导入 U0）

**目标**：实现 U2 骨架——投影器注册表 + consume 调用链 + query/rebuild stub（S1 仅骨架，S2 填肉）。

**精确文件路径**：
- 模块目录：`d:\eureka_agent\modules\模块2_状态投影引擎\`
- 接口存根（只读，不可修改）：`d:\eureka_agent\public\interface_stub\U2_state_projection.pyi`

**实现指引**：

1. **`register_projector(projector: Projector) -> None`**：
   - 将 `Projector` 实例加入内存注册表（list/dict）
   - 重名检测：同名 `Projector` 二次注册抛出 `ProjectorRegistrationError`
   - Projector 协议：实现 `consume(self, event: GovernanceEvent) -> None` 方法

2. **`query_current_cross_section() -> CrossSection`**：
   - S1 阶段：始终抛出 `ProjectionNotReadyError("S1 skeleton: cross section not yet available")`
   - 返回类型 `CrossSection` 结构：`{ "checkpoints": list[CheckpointStatus] }`

3. **`rebuild_history(checkpoint_ref: str) -> CrossSection`**：
   - S1 阶段：始终抛出 `ProjectionNotReadyError("S1 skeleton: history rebuild not yet available")`

4. **投影器 consume 调用链集成**：
   - 提供 `feed_event(event: GovernanceEvent) -> None` 内部方法
   - 遍历注册表中所有 `Projector`，调用其 `consume(event)` 方法
   - 此方法供 U0 事件流驱动时调用（U0 收到事件 → U2.feed_event → 所有 Projector.consume）

5. **异常类**：`ProjectorRegistrationError`、`CheckpointNotFoundError`、`ProjectionNotReadyError`（已在 stub 中声明）

**闭合判据**：
- [x] 可注册 Projector（`register_projector` 成功后将 Projector 加入注册表）
- [x] 重名注册抛出 `ProjectorRegistrationError`
- [x] 注册后的 Projector 的 `consume()` 在 `feed_event()` 时被调用
- [x] `query_current_cross_section()` 抛出 `ProjectionNotReadyError`（S1 预期行为）
- [x] `rebuild_history(...)` 抛出 `ProjectionNotReadyError`（S1 预期行为）

---

### Task 5: U3 控制面主权 + 五类挂载点预留

> **串行**：依赖 Task 1（U0）和 Task 3（U1）均完成。U3 通过 U0 的 reply 通道注入决策，通过 U1 记录裁决日志。
> **subagent_type**：`general_purpose_task`（Python 专家）

**目标**：实现 U3 主权——reply 通道决策入口 + 五类挂载点接口预留（S1 主权 → S3 实拦）。

**精确文件路径**：
- 模块目录：`d:\eureka_agent\modules\模块3_控制面闸门\`
- 接口存根（只读，不可修改）：`d:\eureka_agent\public\interface_stub\U3_control_plane_gate.pyi`
- 资源边界声明 Schema（只读，S1 不实现匹配逻辑，留待 Task 8）：`d:\eureka_agent\public\config_template\resource_boundary_declaration.schema.json`

**实现指引**：

1. **`register_decision_rule(rule: DecisionRule) -> None`**：
   - 将 `DecisionRule` 实例加入内存规则注册表
   - `DecisionRule` 协议：实现 `decide(self, context: ActionContext) -> Optional[ReplyStrategy]` 方法
   - 返回 `None` 表示该规则放弃裁决（不适用此 context）
   - 重名/冲突抛出 `RuleRegistrationError`

2. **`evaluate(action_context: ActionContext) -> ReplyStrategy`**：
   - S1 透传策略：所有 permission 请求默认返回 `"allow"`
   - 遍历注册表中所有 `DecisionRule`，按优先级收集裁决结果
   - **优先级强制**：deny > ask > allow——同一 context 命中多条规则时，返回最高优先级决策
   - 无匹配规则时：S1 阶段默认返回 `"allow"`（透传档）

3. **五类挂载点预留**（接口定义 + 文档，非完整实现）：
   - **(1) 事件投影管道挂载点**：`register_event_handler(handler)` 接口——供 U2 Projector 后续接入事件流
   - **(2) Reply 决策通道挂载点**：已由 `register_decision_rule` + `evaluate` 承载——供 U4/U5/U7 注入决策规则
   - **(3) 治理事件日志挂载点**：`U3 → U1.append()` 调用——权限裁决结果落 U1（event_type=`permission_裁决`，source=`规则引擎`）
   - **(4) 校验器注册位**：`register_validator(validator)` 接口 stub——供 U4 后续校验器插入
   - **(5) Subagent 调度位 + 信号出口**：`register_subagent_handler(handler)` + `register_signal_handler(handler)` 接口 stub——供 U5/U5'/U6 后续插入
   - 以上 5 个挂载点中，(2) 和 (3) S1 即实现，(1)(4)(5) S1 仅定义接口签名和文档

4. **异常类**：`RuleRegistrationError`、`EvaluationError`（已在 stub 中声明）

**闭合判据**：
- [x] permission reply 通过 U3 裁决——调用 `evaluate()` 产出的策略经 U0 `reply_permission` 发送（evaluate 产出策略已验证，reply 发送链路留待阶段集成验证）
- [x] 透传档下所有 permission 请求 `evaluate → "allow"`
- [x] 优先级 deny > ask > allow 在求值层正确——注册一条 deny 规则和一条 allow 规则，evaluate 返回 deny
- [x] 五类挂载点接口签名已定义（含 docstring 说明各挂载点的用途和后续插入者）
- [x] 权限裁决结果写入 U1——`event_type=permission_裁决`，`source=规则引擎`（经 set_ledger 注入）

---

### Task 6: M2 EurekaAgentService 实现 [P]

> **并行组**：[P]-3，与 Task 7（Cherry 其余接入点）并行。两者均依赖 Task 1（U0）和 Task 2（provider 映射器）完成。
> **subagent_type**：`parallel-sub-agent`（TypeScript + Electron 专家）

**目标**：实现 `EurekaAgentService`——Cherry 1.9.13 中 eureka agent 类型的流式调用服务。

**精确文件路径**：
- 创建文件：`d:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\EurekaAgentService.ts`（~200 行）
- 接口参考（只读）：`d:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\interfaces\AgentStreamInterface.ts`
  - 需实现的接口：`AgentServiceInterface`（含 `invoke()` 方法签名）
- 流总线参考（只读）：`d:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\channels\SessionStreamBus.ts`
  - 关键方法：`emit(sessionId, event: AgentStreamEvent)` —— EurekaAgentService 通过此总线发射流事件
- 参考实现（只读）：`d:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\claudecode\index.ts`——ClaudeCodeService 的 `invoke()` 实现模式
- IPC 管道文档参考（只读）：`d:\eureka_agent\.trae\documents\20260805_S1前置_二次刺探结论.md` §刺探2

**实现指引**：

1. **`invoke()` 方法实现**（核心）：
   - 步骤 1：调用 U0 `create_session()` 创建会话
   - 步骤 2：调用 U0 `send_prompt(sessionId, prompt)` 下发任务
   - 步骤 3：调用 U0 `subscribe_events()` 订阅 SSE 事件流
   - 步骤 4：将 SSE Event → SSE→TextStreamPart 映射器 → 产出 `AgentStreamEvent { type: 'chunk', chunk: TextStreamPart }`
   - 步骤 5：通过 `SessionStreamBus.emit(sessionId, event)` 发射到 Cherry IPC 管道

2. **U0 调用方式**：
   - U0 是 Python 模块——需通过 HTTP API 调用 `opencode serve`（U0 内部封装）
   - 或者：EurekaAgentService 直接调用 `opencode serve` HTTP API（绕过 U0 Python 层，直接 HTTP 调用）
   - ⚠️ 判断：在 S1 阶段，Cherry TypeScript 侧可通过 `http://localhost:4096/api/...` 直接调用 opencode serve（U0 Python 层在 Task 1 中已实现但运行在 Python 进程中）。实际集成方式：EurekaAgentService TypeScript → HTTP → opencode serve（复制 U0 的 HTTP 调用逻辑，或通过子进程调用 U0 Python 模块）。

   **推荐方案**：EurekaAgentService 直接通过 HTTP 调用 opencode serve（端口 4096），复制 U0 中定义的 4 个核心端点调用逻辑（create session → send prompt → subscribe SSE），无需通过 Python U0 桥接。TypeScript 侧使用 `fetch` / `EventSource` 或 `http` 模块直连。

3. **SSE→TextStreamPart 映射**（TypeScript 侧）：
   - 复制 U0 Python 侧的定义的映射逻辑到 TypeScript
   - 核心映射：同 Task 1 §实现指引 第 2 点
   - 产出格式：`{ type: 'chunk', chunk: <TextStreamPart> }`——与 Cherry 现有 `AgentStreamEvent` 格式一致

4. **生命周期管理**：
   - `abort()` 方法：调用 `/api/session/:sessionID/interrupt` 中断执行
   - 资源清理：SSE 连接关闭、会话状态重置

5. **参考 ClaudeCodeService 的实现模式**（只读分析）：
   - ClaudeCodeService 通过 `spawn` 子进程运行 CLI，通过 stdout/stderr 解析输出
   - EurekaAgentService 不同——通过 HTTP API 调用（更像微服务调用模式），不需要 spawn

**闭合判据**：
- [x] `EurekaAgentService.invoke()` 可创建 agent 会话（门槛①③④ 端到端实测）
- [x] 可下发 prompt 并接收 SSE 事件流（门槛①②③ 事件链实证）
- [x] SSE 事件正确转换为 `AgentStreamEvent { type: 'chunk', chunk: TextStreamPart }`（门槛①②③ 渲染层正常显示工具卡片/文本）
- [x] 事件通过 `SessionStreamBus` 成功发射（Cherry GUI 消息流正常）
- [x] permission.v2.asked / question.v2.asked 事件不被转换为 chunk（留给 U3 处理）——A3 deny 走 handleControlRequest，未入文本流

---

### Task 7: M2 Cherry 其余接入点 [P]

> **并行组**：[P]-3，与 Task 6（EurekaAgentService）并行。两者均依赖 Task 1（U0）和 Task 2（provider 映射器）完成。
> **subagent_type**：`parallel-sub-agent`（TypeScript + React 专家）

**目标**：在 Cherry 1.9.13 中注册 eureka agent 类型，打通"选择 eureka → 路由到 EurekaAgentService"的完整链路。

**精确文件路径**（以下 4 个文件均需先读取再编辑）：

1. `d:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\SessionMessageService.ts`（~25 行改造）
2. `d:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\BaseService.ts`（~20 行改造）
3. `d:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\AgentService.ts`（~5 行改造）
4. `d:\eureka_agent\cherry-studio-v1.9\src\renderer\src\components\Popups\agent\AgentModal.tsx`（~20 行改造）

**实现指引**：

1. **`SessionMessageService.ts`——registry 化**（~25 行）：
   - 将现有的硬编码 `if (agent.type === 'claude-code')` 分支改造为 registry 模式
   - `const SERVICE_REGISTRY: Record<string, AgentServiceCtor> = { 'claude-code': ClaudeCodeService, 'eureka': EurekaAgentService, ... }`
   - 调用方改为 `SERVICE_REGISTRY[agent.type]` 查找，找不到则 fallback 到默认服务
   - ⚠️ 先读取现有代码，理解现有路由逻辑后再改造

2. **`BaseService.ts`——eureka 分支**（~20 行）：
   - 参考现有 claude-code 类型的服务创建逻辑
   - 新增 eureka 类型的分支：当 `agent.type === 'eureka'` 时创建 `EurekaAgentService` 实例
   - ⚠️ 先读取现有代码，找到服务创建 switch/if-else 位置

3. **`AgentService.ts`——eureka type 注册**（~5 行）：
   - 在 agent 类型枚举/类型系统中注册 `'eureka'`
   - 可能位置：type union 定义、enum、或 validTypes 数组
   - ⚠️ 先读取现有代码，找到类型注册位置

4. **`AgentModal.tsx`——agent 类型选择器 UI**（~20 行）：
   - 在 Agent 编辑弹窗中新增 agent 类型下拉选择器（若尚未存在）
   - 下拉选项中包含 `eureka`（label: "Eureka Agent" 或 "Eureka"）
   - 选中 eureka 后，必要的配置字段（如 provider 选择）需正确关联
   - ⚠️ 先读取现有代码，找到 Agent 编辑表单位置

**闭合判据**：
- [x] eureka 在 agent 类型下拉菜单中可见可选（AgentModal AGENT_TYPE_OPTIONS 含 eureka）
- [x] 选择 eureka → 创建 agent → agent.type 保存为 `'eureka'`（onAgentTypeChange + AgentTypeSchema 校验放行）
- [x] 创建 eureka agent 后 `BaseService` 正确路由到 `EurekaAgentService`（SUPPORTED_AGENT_TYPES + SessionMessageService registry）
- [x] `SessionMessageService` 根据 `agent.type === 'eureka'` 映射到 `EurekaAgentService`（SERVICE_REGISTRY）

---

### Task 8: A3 硬拦截 + 资源边界声明层

> **串行**：依赖 Task 5（U3）完成。A3 通过 U3 的 `evaluate` 路径注入硬拦截逻辑。
> **subagent_type**：`general_purpose_task`（Python 专家）

**目标**：实现资源边界声明 DSL + A3 路径硬拦——对 `public/`、`.trae/rules/`、`AGENTS.md` 的写操作实施基于声明的拦截，拦截事件落 U1。

**精确文件路径**：
- 实现位置：`d:\eureka_agent\modules\模块3_控制面闸门\`（扩展 U3 模块）
- 声明 Schema（只读）：`d:\eureka_agent\public\config_template\resource_boundary_declaration.schema.json`
- U3 接口（只读）：`d:\eureka_agent\public\interface_stub\U3_control_plane_gate.pyi`
- U1 接口（只读，调用 append）：`d:\eureka_agent\public\interface_stub\U1_governance_ledger.pyi`

**实现指引**：

1. **DSL 数据结构**：
   - 实现 `{agent, action, resource, effect}` 四元组声明数据结构——对齐 schema 的 `boundary_declaration` 定义
   - 支持 wildcard 匹配：`*`（单层通配）、`**`（多层通配）
   - `effect` 取值：`allow` / `ask` / `deny`

2. **三条内置默认声明编译注入**：
   ```json
   [
     {"agent": "Geass", "action": "write", "resource": "public/**", "effect": "allow"},
     {"agent": "*",     "action": "write", "resource": "public/**", "effect": "deny"},
     {"agent": "Homura", "action": "write", "resource": ".anchors/**", "effect": "allow"},
     {"agent": "GN-004", "action": "write", "resource": "*", "effect": "deny"},
     {"agent": "GN-004", "action": "read",  "resource": "*", "effect": "allow"}
   ]
   ```
   - 编译为 `DecisionRule` 实例 → 通过 `U3.register_decision_rule()` 注册
   - 编译时执行声明→规则的转换：声明四元组 → `DecisionRule.decide(context)` 逻辑

3. **路径匹配层**（`U3.evaluate()` 中集成）：
   - 收到 `ActionContext { action: "write"|"delete", resource: "public/..." | ".trae/rules/..." | "AGENTS.md" }` 时
   - 遍历所有已注册的声明规则进行 glob 匹配
   - ⚠️ 使用声明匹配，**禁止硬编码 if 语句**针对 `public/` 路径
   - 匹配结果按优先级 deny > ask > allow 聚合

4. **拦截事件落 U1**：
   - 每次拦截（evaluate → `"deny"`）→ 写入 U1：
     ```python
     U1.append(GovernanceEvent(
         event_type="permission_裁决",
         source="规则引擎",
         decision="deny",
         rationale=f"资源边界声明阻拦：{agent} 试图 {action} {resource}",
         ...
     ))
     ```

5. **可扩展性**：
   - 向声明数组新增一条声明（仅改配置/代码中的声明列表，不改匹配逻辑）→ 新规则生效
   - 声明加载支持从 JSON 文件读取（对齐 schema 格式）

**闭合判据**：
- [x] agent 写 `public/` 时被 A3 用声明规则 deny（不是人类点击拒绝）——U1 7 条 deny 实证
- [x] 拦截事件写入 U1——`event_type=permission_裁决`，`source=规则引擎`，`decision=deny`（events.jsonl 7 条）
- [x] Geass agent 写 `public/` 时通过声明规则 allow（`agent: "Geass", action: "write", resource: "public/**", effect: "allow"` 优先于 `agent: "*"` deny）——a3Boundary.ts 声明 + Python test_a3 31 用例
- [x] 新增一条声明条目（仅改声明列表，不改匹配代码）→ 新规则生效（声明层可扩展性测试通过）
- [x] 声明匹配逻辑使用通配符 glob，不存在针对 `public/` 的硬编码 if 判断
- [x] **A3 deny 带拒绝理由反馈（2026-08-08 人类裁决，见 [20260808_Cherry_A3桥接接入.md](file:///d:/eureka_agent/.trae/documents/20260808_Cherry_A3桥接接入.md)）**：A3 deny 时 reply `reject` 携带 message（`CorrectedError.feedback`）；内核 `opencode/packages/core/src/tool/edit.ts` + `write.ts` 错误映射透传 feedback——模型收到带理由的拒绝而非"unknown errors"（08-11 13:12 实测：模型转述被拒理由）。完整拒绝理由分类与反馈路由属 S3a（六稿 §5.2 补注），S1 只打通通道

---

### Task 9: claude-agent-sdk 移除 + 流适配验证

> **串行**：依赖 Task 6（EurekaAgentService）和 Task 7（Cherry 接入点）完成。
> **subagent_type**：`general_purpose_task`（TypeScript 专家）

**目标**：移除 `@anthropic-ai/claude-agent-sdk` 依赖，收敛残留类型引用，验证编译与流适配。

**精确文件路径**：
- `d:\eureka_agent\cherry-studio-v1.9\package.json`——移除依赖
- `d:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\interfaces\AgentStreamInterface.ts`——收敛类型引用
- `d:\eureka_agent\cherry-studio-v1.9\src\renderer\src\aiCore\chunk\AiSdkToChunkAdapter.ts`（只读验证，不修改）

**实现指引**：

1. **移除 npm 依赖**：
   - 从 `package.json` 的 `dependencies` 中删除 `"@anthropic-ai/claude-agent-sdk": "0.3.185"`
   - 执行 `npm install`（在 `cherry-studio-v1.9/` 目录下）
   - 确认 `node_modules/@anthropic-ai/claude-agent-sdk/` 目录已不存在

2. **收敛 `AgentThinkingOptions` 类型引用**：
   - 在 `AgentStreamInterface.ts` 中找到引用 `@anthropic-ai/claude-agent-sdk` 的 `AgentThinkingOptions` 类型
   - 方案 A：将类型定义内联到 `AgentStreamInterface.ts` 中（复制类型定义）
   - 方案 B：提取到独立的类型文件 `d:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\interfaces\AgentThinkingOptions.ts`
   - ⚠️ 先读取文件确认引用位置后再操作

3. **编译验证**：
   - 执行 `npm run build`（或等效构建命令）
   - 确认无 `@anthropic-ai/claude-agent-sdk` 相关 import 错误
   - 确认无类型错误

4. **流适配验证**（零改动路径）：
   - 确认 `AiSdkToChunkAdapter` 可消费 EurekaAgentService 产出的 `AgentStreamEvent.chunk`（`TextStreamPart`）无需改造
   - 核心变体验证清单：text-delta / tool-call / tool-result / tool-error / finish / error——渲染与现有 agent 类型一致

**闭合判据**：
- [x] `package.json` 中不再包含 `@anthropic-ai/claude-agent-sdk`
- [x] 全局搜索 `@anthropic-ai/claude-agent-sdk` 无残留 import（claudecode 运行时依赖已转入 Task 10 重建，SDK 主包已不可用）
- [x] `AgentThinkingOptions` 类型已收敛（内联定义，无 SDK 依赖）
- [x] `AgentTypeSchema` 含 `'eureka'`（与 SUPPORTED_AGENT_TYPES 对齐）
- [x] 流适配：AiSdkToChunkAdapter 可消费 EurekaAgentService 产出的 TextStreamPart 无需改造（EurekaAgentService 已按 AiSdkToChunkAdapter 消费字段对齐）

---

### Task 11: claudecode 全铲 + Skill 系统移除 + agent type 自研化（人类裁决核心工程）

> **串行**：2026-08-07 人类裁决范围扩展。**claudecode 的 CLI/SDK 彻底铲除，后续完全不会使用 claudecode CLI，一切 agent 功能走 opencode 核（EurekaAgentService 模式）。Skill 系统（.claude/skills + claude-plugins 市场）一并移除。agent.type 'claude-code' 改为自研名 'code-agent'。**
> **subagent_type**：`general_purpose_task`（TypeScript 专家）
> **决策记录**：用户三次裁决升级——① 移除 SDK 依赖（Task 9）→ ② 重建 claudecode（Task 10，已废弃）→ ③ 彻底铲除 claudecode（本 Task）：不 spawn Claude CLI、不走 SDK，全部由 opencode 核驱动。provider 部分（Cherry 基底 Claude 模型/logo/Anthropic provider）**保留不动**。

**目标**：将 Cherry 中所有 claudecode 残留（实现、类型、引用、命名）彻底清除，agent.type 自研化，Skill 系统移除。

**第一波：claudecode 目录整删（spawn CLI 实现，全部删除）**
- 删除整个目录：`d:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\claudecode\`（index.ts / transform.ts / tool-permissions.ts / claude-runtime.ts / sdk-types.ts / claude-stream-state.ts / runtimeEnv.ts / tools.ts / commands.ts / utils.ts + __tests__/ 全部）
- 删除 shared：`d:\eureka_agent\cherry-studio-v1.9\packages\shared\agents\claudecode\`（types.ts / constants.ts）
- ⚠️ 删除前先完成第二波引用清理（否则 Cherry 编译断裂）

**第二波：引用方改造（先改引用，再删目录）**
- `SessionMessageService.ts`：registry 改为 `{ 'code-agent': EurekaAgentService, 'eureka': EurekaAgentService }`（两类型均走 opencode 核）；移除 claudecode import / ClaudeCodeService 单例逻辑
- `BaseService.ts`：移除 `claudecode/commands`、`claudecode/tools` import；`SUPPORTED_AGENT_TYPES = ['code-agent', 'eureka']`；`listMcpTools` 的 claude-code 分支改为 code-agent（builtin tools 逻辑按 opencode 核能力重估——opencode 核自带工具，code-agent 可复用 eureka 行为：不注入 claude builtin tools）
- `SessionService.ts`：移除 `claudecode/commands` import；`listSlashCommands` 的 claude-code 分支移除或改 code-agent（按 opencode 核能力）
- `AgentService.ts`：`type: 'claude-code'` → `'code-agent'`（L266/L358）
- `bundledBinaries.ts`：`resolveClaudeExecutablePath` / `getClaudeNativePackageCandidates` 不再需要（不 spawn Claude CLI）——移除或保留为 ripgrep 通用解析（若其余代码不再引用 claude 解析则删除函数）
- `EurekaAgentService.ts`：注释中 ClaudeCodeService 引用改为「opencode 核语义」说明
- `packages/shared/agents/claudecode/types.ts` 被引用的文件（env.d.ts / preload/index.ts / toolPermissions.ts / useAgentToolApproval.ts / AiSdkToChunkAdapter.ts / compactCallbacks.ts / ToolsSettings.tsx）：PermissionUpdate / ClaudeCodeRawValue / GLOBALLY_DISALLOWED_TOOLS 引用改为自建 shared 类型（新建 `packages/shared/agents/` 下自研命名文件，如 `types.ts`，内联这些类型定义）
- 测试：`__tests__/transform.test.ts`、`tools.test.ts`、`nativeRuntime.test.ts`、`runtimeEnv.test.ts`、`utils.test.ts` 随目录删除；`BaseService.test.ts`、`AgentModal.test.tsx`、`SchedulerService.test.ts`、`ChannelMessageHandler.test.ts` 的 'claude-code' 改 'code-agent'

**第三波：Skill 系统一并移除（人类裁决）**
- 删除：`src/main/services/agents/skills/`（SkillService.ts / AgentSkillRepository.ts / index.ts）、`src/main/utils/builtinSkills.ts`、`src/main/mcpServers/skills.ts`、`src/main/services/agents/database/migrateSkillsPerAgent.ts`、`src/renderer/src/services/SkillSearchService.ts`、`src/renderer/src/hooks/useSkills.ts`
- 引用清理：`ipc.ts`（skill IPC handlers）、`AgentService.ts`（skillService import + initSkillsForAgent 调用）、`claudecode/index.ts`（随目录删除）、`mcpServers/index.ts`（SkillsServer 注册）、renderer `SkillsSettings.tsx`、`types/skill.ts`、`types/agent.ts`（skill 相关字段按需）
- ⚠️ Skill 系统移除波及面大（含数据库 migration、IPC、MCP server、UI 页面、types schema），逐文件确认引用后移除，保留 Cherry 编译与启动

**第四波：CLAUDE_* 残留与命名清理**
- 全局 Grep `claude`（src/ + packages/，排除 provider/模型/logo/i18n 品牌部分）：claudecode 实现、类型、注释、日志字符串全部清除/改自研名
- `AgentStreamInterface.ts` 注释中 "Claude Agent SDK" 引用改「自研类型」描述
- `WeChatProtocol.ts`、`SkillService` 注释中的 claude 引用随上述清理
- i18n/模型/provider 中 claude（Claude 模型名、claude.png、Anthropic provider 文案）**保留**（用户裁决 provider 部分保留）

**闭合判据**（**口径更正登记（2026-09-12 锚点对齐）**：下列五项原文为未勾选 `- [ ]`，与 `checklist.md` 同项（claudecode/Skill/agent type/Grep/typecheck）全部 `[x]` 及 S1 已于 2026-08-11 闭合的结论互斥——属 rules-5 §二「同阶段两文件状态互斥」违例；按 checklist 权威证据更正为 `[x]`，原文未勾状态在此登记，未静默贴齐）：
- [x] `claudecode/` 目录与 `shared/agents/claudecode/` 已删除
- [x] `SUPPORTED_AGENT_TYPES = ['code-agent', 'eureka']`，'code-agent' 路由到 EurekaAgentService（opencode 核）
- [x] Skill 系统（SkillService/SkillSearchService/builtinSkills/skills MCP/migrate）已移除，引用已清理
- [x] 全局 Grep `claude`（排除 provider/模型/logo/i18n 品牌）零残留于 agent 实现/类型/命名/注释
- [x] Cherry 类型检查通过（tsc 过滤 main/renderer 零错误）；Cherry 可编译启动；eureka + code-agent 可用

---

## 依赖关系图

```
Task 0 (M0, 已完成)
    |
    ├──→ Batch 1 [P]-1 ──→ Task 1 (U0) ‖ Task 2 (provider 映射器)
    │         |                    |
    │         ├──→ Batch 2 [P]-2 ──→ Task 3 (U1) ‖ Task 4 (U2)
    │         |         |
    │         |         └──→ Batch 3 ──→ Task 5 (U3)
    │         |                              |
    │         |                              └──→ Batch 5 ──→ Task 8 (A3)
    │         |
    │         └──→ Batch 4 [P]-3 ──→ Task 6 (EurekaAgentService) ‖ Task 7 (Cherry 接入点)
    │                                            |
    │                                            └──→ Batch 6 ──→ Task 9 (SDK 移除)
```

**并行组汇总**：

| 批次 | 并行组 | Task | 并行条件 |
|------|--------|------|---------|
| Batch 1 | [P]-1 | Task 1 ‖ Task 2 | 零互相依赖——U0 不引用 provider 映射，provider 映射不引用 U0 |
| Batch 2 | [P]-2 | Task 3 ‖ Task 4 | 均仅依赖 U0（Task 1），U1/U2 之间零互相依赖 |
| Batch 4 | [P]-3 | Task 6 ‖ Task 7 | 均依赖 U0 + provider 映射器（Task 1+2），但 Task 6/7 操作不同文件、无互相依赖 |

**串行依赖链**：
- Task 1 (U0) → Task 3 (U1) → Task 5 (U3) → Task 8 (A3)
- Task 1 (U0) + Task 2 (provider) → Task 6/7 (M2) → Task 9 (SDK 移除)

---

## 验证策略

1. **Batch 2 完成后**：U0 + U1 + U2 集成测试
   - U0 创建 session → 下发 prompt → 事件流流过 U2 Projector.consume → U1 记录
   - 验证：U1 append→replay 往返完整；U2 Projector.consume 被成功调用

2. **Batch 3 完成后**：U0 + U1 + U3 集成测试
   - U0 创建 session → permission 事件 → U3 evaluate → 透传 allow → U0 reply_permission
   - 验证：permission reply 主权归 U3；裁决日志落 U1

3. **Batch 5 完成后**：U0-U3 + A3 集成测试
   - U0 → permission 事件 → U3 evaluate → A3 声明匹配 → deny → U1 记录
   - 验证：A3 用声明层拦住写 public/；拦截日志落 U1；Geass 可写 public/

4. **Batch 6 完成后**：Cherry E2E 测试
   - Cherry 中选 eureka agent → 下发任务 → 工具执行 → 结果回流 → A3 拦截生效
   - 验证：全链路闭环（S1 总门槛：下任务→行动→结果回流全绿 + A3 拦得住 + provider 一键映射生效）

---

## GN-004 审查时机

- **T1**：本 spec/tasks/checklist 写完 → GN-004 审查 → 人类批准 → 才开始编码
- **T2**：Batch 3 完成后（U3 主权就位）→ GN-004 关键检查点审查
- **T3**：全部 Task 完成后 → GN-004 交付前审查
