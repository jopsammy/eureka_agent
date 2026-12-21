# S1 检查清单

> **对应 spec**：[spec.md](spec.md) · **对应 tasks**：[tasks.md](tasks.md)
> **用途**：S1 交付前逐项核查。每项需有可独立验证的实体证据（文件/测试输出/日志/审查记录），不凭自述。

---

## Task 0: 前置确认（S0 已完成）

- [x] `.trae/documents/20260805_S1前置_二次刺探结论.md` 存在且三段交接完整
- [x] opencode serve 20 端点 payload schema 已提取并验证
- [x] IPC 管道复用决策已确认（`SessionStreamBus` + `sessionStreamIpc.ts`）
- [x] `AiSdkToChunkAdapter` 对 `TextStreamPart` 变体覆盖度已确认（~90%）

---

## Task 1: M1 治理控制面骨架

### SubTask 1.1: U0 核适配层

- [x] `modules/模块0_核适配层/` 下存在 U0 实现文件
- [x] `subscribe_events` 函数实现且可通过 SSE 订阅 `opencode serve` 事件流
- [x] `create_session` 函数实现且可创建会话并返回 `Session`
- [x] `send_prompt` 函数实现且可向会话下发 prompt
- [x] `reply_permission` 函数实现且可回复核 permission 请求
- [x] `reply_question` 函数实现且可回复核 question 请求
- [x] `spawn_subagent` 函数实现且可通过核 Task 机制拉起 subagent
- [x] OpenCode SSE → AI SDK `TextStreamPart` 映射器存在且覆盖 15 种 event type（映射矩阵与二次刺探 §3 对齐）
- [x] 断连重连机制可验证：拔插核连接 → 自动重连 → 继续收事件（mock 验证三路径）
- [x] `KernelConnectionError` / `KernelTimeoutError` / `PermissionReplyError` / `QuestionReplyError` / `SubagentSpawnError` 五种异常类型已定义
- [x] U0 实现与 `public/interface_stub/U0_kernel_adapter.pyi` 签名一致

### SubTask 1.2: U1 治理事件日志

- [x] `modules/模块1_治理事件日志/` 下存在 U1 实现文件
- [x] `append` 函数实现且可追加治理事件
- [x] `replay` 函数实现且可按 checkpoint_ref 回放（按时间序返回）
- [x] `GovernanceEvent` 写入前通过 `public/schema/governance_event_log.schema.json` JSON Schema 校验
- [x] 8 必含字段均在写入时校验：`event_type` / `checkpoint_ref` / `decision` / `rationale` / `source` / `closure_status` / `id` / `timestamp`
- [x] 5 类 event_type 枚举全支持：`permission_裁决` / `状态_标注` / `审查_结论` / `档位_切换` / `契约_违规`
- [x] 4 类 source 枚举全支持：`人类裁决` / `规则引擎` / `GN-004` / `系统自动`
- [x] 3 值 closure_status 全支持：`已闭合` / `未闭合` / `当前不可判定`
- [x] U1 实现与 `public/interface_stub/U1_governance_ledger.pyi` 签名一致

### SubTask 1.3: U2 状态投影引擎骨架

- [x] `modules/模块2_状态投影引擎/` 下存在 U2 实现文件
- [x] `register_projector` 函数实现且可注册投影器
- [x] `query_current_cross_section` 函数实现（S1 返回空断面或抛 `ProjectionNotReadyError`）
- [x] `rebuild_history` 函数实现（S1 抛 `CheckpointNotFoundError` 或 `ProjectionNotReadyError`）
- [x] `Projector.consume` 在事件流过时被调用（验证事件流消费通路通）
- [x] 投影器注册表查询功能正常（注册后可通过内部表查询）
- [x] U2 实现与 `public/interface_stub/U2_state_projection.pyi` 签名一致

### SubTask 1.4: U3 控制面闸门主权

- [x] `modules/模块3_控制面闸门/` 下存在 U3 实现文件
- [x] `register_decision_rule` 函数实现且可注册决策规则
- [x] `evaluate` 函数实现且可对 `ActionContext` 求值并返回 `ReplyStrategy`
- [x] 透传档策略：默认全 allow（所有 permission 请求 evaluate→allow）
- [x] deny > ask > allow 优先级正确（同资源命中多条规则时 correctly 选取最高优先级）
- [x] U3 实现与 `public/interface_stub/U3_control_plane_gate.pyi` 签名一致

### SubTask 1.5: 五类挂载点预留

- [x] 事件投影管道挂载点已预留（U2 后续投影器插入路径明确/接口稳定）——`register_event_handler`
- [x] reply 决策通道挂载点已预留（U3 后续规则插入路径明确/接口稳定）——`register_decision_rule` + `evaluate`
- [x] 治理事件日志挂载点已预留（U1 接口稳定，调用方式文档化）——`set_ledger` 注入
- [x] 校验器注册位已预留（U4 后续校验器插入路径文档化）——`register_validator`
- [x] subagent 调度位 + 信号出口已预留（U5/U6 后续插入路径文档化）——`register_subagent_handler` + `register_signal_handler`

---

## Task 2: provider 一键映射器

### SubTask 2.1: 字段提取与纯化

- [x] `CodeToolsService.generateOpenCodeConfig`（L264 起）字段映射逻辑已纯化为独立函数
- [x] endpointType 枚举判定逻辑已提取（`anthropic` / `openai-response` 单数 / `openai-compatible`）
- [x] npm 包映射表已提取（`@ai-sdk/anthropic` / `@ai-sdk/openai` / `@ai-sdk/openai-compatible`）
- [x] **无 `run()`（L950 起）spawn 路径引用**（Grep 扫描 provider 映射器代码确认）

### SubTask 2.2: provider 映射器实现

- [x] provider 映射器代码存在且独立于 `CodeToolsService.ts`
- [x] 5 字段映射表正确：`id→providerID` / `apiKey→apiKey` / `apiHost→baseUrl` / `type→endpointType` / `adapterFamily→adapterFamily`
- [x] 动态 key `Cherry-{providerName}` 拼装正确（providerName 取自源 id）
- [x] opencode.json 备份恢复逻辑可用
- [x] 实现与 `public/config_template/provider_mapping.schema.json` 对齐

---

## Task 3: M2 行动模式（Cherry 1.9.13 表现层接入）

### SubTask 3.1: `EurekaAgentService`

- [x] `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` 存在
- [x] 实现 `AgentServiceInterface` 接口（`invoke` 方法签名匹配）
- [x] `invoke` 流程正确：create session → send prompt → subscribe SSE → SSE→TextStreamPart 映射 → 产出 `AgentStream`
- [x] `AgentStream` 通过 `SessionStreamBus` 发射 `AgentStreamEvent`

### SubTask 3.2: `SessionMessageService` registry 化

- [x] `SessionMessageService.ts` 改造为 registry 模式（按 `agent.type` 路由，非 if-else 硬编码）
- [x] eureka 类型路由到 `EurekaAgentService`

### SubTask 3.3: `BaseService` eureka 分支

- [x] `BaseService.ts` 包含 eureka 类型的服务创建分支

### SubTask 3.4: `AgentService` eureka type 注册

- [x] `AgentService.ts` 类型系统包含 eureka

### SubTask 3.5: Agent 类型选择器 UI

- [x] `AgentModal.tsx` agent 类型下拉菜单包含 `eureka` 选项
- [x] 选择 eureka 后可正常保存并创建 agent

### SubTask 3.6: 流适配验证

- [x] `AiSdkToChunkAdapter` 直接消费 `AgentStreamEvent.chunk`——零改造确认
- [x] 核心变体（text-delta / tool-call / tool-result / tool-error / finish / error）渲染正确
- [x] 消息流中工具卡片/文本块渲染与现有 agent 类型一致

---

## Task 4: A3 硬拦截前移 + 资源边界声明层骨架

### SubTask 4.1: 声明层 DSL 实装

- [x] `{agent, action, resource, effect}` 四元组声明数据结构已实现
- [x] wildcard（`*` / `**`）匹配支持
- [x] deny > ask > allow 优先级规则正确
- [x] 声明数据可序列化/反序列化，通过 `resource_boundary_declaration.schema.json` JSON Schema 校验

### SubTask 4.2: 内置三条默认声明编译注入核

- [x] 内置声明 1（public→Geass allow + 全 deny 兜底）已注入核
- [x] 内置声明 2（锚点→Homura allow）已注入核
- [x] 内置声明 3（GN-004 write deny + read allow）已注入核
- [x] Madoka 编译路径打通：声明 → per-agent permission ruleset → 注入 OpenCode 核

### SubTask 4.3: A3 路径硬拦

- [x] DeleteFile / Write 触及 `public/` 时通过声明匹配 → deny
- [x] DeleteFile / Write 触及 `.trae/rules/` 时通过声明匹配 → deny
- [x] DeleteFile / Write 触及 `AGENTS.md` 时通过声明匹配 → deny
- [x] 拦截事件写入 U1（event_type=`permission_裁决`，source=`规则引擎`，decision=deny）
- [x] A3 使用声明层判定（非硬编码 if）
- [x] **A3 deny 带拒绝理由反馈（2026-08-08 人类裁决）**：A3 deny 时 reply `reject` 携带 message（内核 `CorrectedError.feedback` 通道）
- [x] **内核 edit/write 错误映射透传 `CorrectedError.feedback`**（`opencode/packages/core/src/tool/edit.ts` + `write.ts` 定向修复，模型收到带理由的拒绝而非"unknown errors"）

### SubTask 4.4: 声明可扩展性

- [x] 加一条新声明（不改代码、仅改配置）→ 新规则生效

---

## Task 5: `@anthropic-ai/claude-agent-sdk` 依赖移除 + claudecode 自建替换

- [x] `cherry-studio-v1.9/package.json` 中 `@anthropic-ai/claude-agent-sdk` 已移除
- [x] `AgentStreamInterface.ts` 中 `AgentThinkingOptions` 类型引用已收敛（内联定义）
- [x] `AgentTypeSchema` 已含 `'eureka'`（与 `SUPPORTED_AGENT_TYPES` 对齐）
- [x] **claudecode 全铲（人类裁决终版）**：claudecode 目录 17 文件已删；`SUPPORTED_AGENT_TYPES = ['code-agent', 'eureka']`，'code-agent' 路由 EurekaAgentService（opencode 核）；`@shared/agents/types` 自研类型已建
- [x] Skill 系统已移除：SkillService/SkillSearchService/builtinSkills/skills MCP/migrate/useSkills/两个 SkillsSettings 页面 24 文件已删，引用全清
- [x] `bundledBinaries.ts` 无 SDK require、无 claude 二进制解析（函数已删）
- [x] Cherry 类型检查通过（改动文件 GetDiagnostics 零错误；tsc 环境基线错误除外）
- [x] agent 侧 Grep `claude` 零残留（排除 provider/模型/logo/i18n 品牌/CodeToolsService）
- [x] `.claude/commands` 目录约定已改自研名 `.agent/commands`（行为变更已记录）
- [x] Cherry 正常启动（`npm run dev` 实测：5173 渲染层 + 23334 API Server 监听，见 [20260811_S1_阶段集成验证记录.md](file:///d:/eureka_agent/.trae/documents/20260811_S1_阶段集成验证记录.md)）
- [x] eureka agent 在 Cherry 中可用（创建+对话——门槛①②③④ 实测均经 Cherry GUI/桥接完成）

---

## 阶段集成验证

> ✅ **环境状态（2026-08-07 复核）**：环境已就绪——Node 24.18.0（重启终端生效）/ pnpm 10.27.0 / bun 1.3.14 / cherry 依赖装齐 typecheck 全绿 / opencode serve 已启动（4096，`GET /api/event` 200 + `POST /api/session` 实测可用）。原环境阻塞（ripgrep 404 / opencode 未构建）已全部解除，详见 [环境手动处理清单](file:///d:/eureka_agent/.trae/documents/20260807_环境手动处理清单.md)（✅ 已完成）。
>
> ✅ **验证留痕（2026-08-11）**：四门槛全部通过并留痕——详见 [20260811_S1_阶段集成验证记录.md](file:///d:/eureka_agent/.trae/documents/20260811_S1_阶段集成验证记录.md)。

- [x] **门槛① 下任务→行动→结果回流全绿**：Cherry 中选 eureka → 输入"创建 hello.txt" → 文件被创建 → 消息流显示工具执行和完成回复（会话 `ses_01fc0c0b7ffe0GpTcI1TvJ8ncO`，write success + 用户文件管理器确认）
- [x] **门槛② 透传档行为一致**：同一任务分别在 eureka agent 和直接 `opencode` CLI 中执行，工具调用/结果一致，无额外延迟/卡死/渲染异常（对比实验：eureka `ses_01fc0c0b7...` vs 裸 CLI `ses_010b05a5affeLrI1LJ2419O5lV`，行为逐点一致）
- [x] **门槛③ A3 拦截成功**：Cherry 中下发"修改 public/ 文件"任务 → `ToolPermissionRequestCard` 出现（或规则引擎自动 deny）→ agent 操作被拦 → U1 日志有记录 → **模型收到带理由的拒绝反馈（`CorrectedError.feedback`），能体现知道自己被拒及理由，而非"unknown errors"**（U1 7 条 deny + 08-11 13:12 会话 `ses_010c35ea...` 模型转述被拒理由）
- [x] **门槛④ provider 一键映射生效**：Cherry 中配好 provider → 选 eureka agent 后对话可用——无需在核侧再配 provider（`Cherry-deepseek` + deepseek-v4-flash 全程实测可用，核侧零手动配置 provider）
- [x] 人类闭合审查指引 7 步骤全部走通（见 [spec.md §四 人类闭合审查指引](spec.md)）——步骤①②③④⑤ 通过、⑥语义修订（2026-08-11 人类裁决：S1 A3 为规则引擎自动 deny 无弹卡通道，EC-7 属 S3a）、⑦可选未执行

---

## 锚点文档完整性

- [x] `current-note.md` 七字段已更新（S1 闭合后——见 [current-note.md](file:///d:/eureka_agent/current-note.md)）
- [x] `.trae/documents/` 下存在 S1 变更文档（每次变更/审查/裁决单独成文——含 [20260811_S1_阶段集成验证记录.md](file:///d:/eureka_agent/.trae/documents/20260811_S1_阶段集成验证记录.md)）
- [x] `README.md` S1 状态列已更新（见 [README.md](file:///d:/eureka_agent/README.md)）
- [x] 模块目录符合 `工程目录拓扑.md`：S1 启用模块（U0/U1/U2/U3）已填充，未启用模块（U4/U5/U5'/U6/U7）未写入
- [x] `public/` 下契约未发生未授权变更（S0 冻结版本 1.0.0 保持）

---

## GN-004 审查闸门

- [x] **T1 已通过**：本 spec/tasks/checklist 写完 → GN-004 审查 → 人类批准 → 才开始编码（CAUTION-PASS，见 [20260805_S0_GN004_T3审查报告.md](file:///d:/eureka_agent/.trae/documents/20260805_S0_GN004_T3审查报告.md) 与 spec §七）
- [x] **T2 已通过**：Task 3 完成后 → GN-004 关键检查点审查（CAUTION-PASS，见 spec §七）
- [x] **T3 已通过**：全部 Task 完成后 → GN-004 交付前审查（全部 checklist 项有实体证据）——**2026-08-11 复审定稿：CAUTION-PASS（有条件闭合），可正式宣布 S1 闭合**（四门槛①-④ 实体证据齐备；观察项 O-1~O-4 已登记，S2 承接回归义务）
