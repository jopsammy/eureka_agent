> **现行状态指针（2026-10-05 锚点对齐）**：本 spec 为历史已闭合/已转籍断面；**现行状态一律以 `current-note.md` 七字段 + 活跃支线路由表为准**，不得据本文件接续。见 `.trae/documents/20261005_模块0_锚点对齐与净化.md`。

# S1「能动」——施工 spec

> **修订记录 v1（2026-08-07）**：首次撰写，基于 S0 已闭合、三项二次刺探已完成状态。依据 `AGENTS.md` §六 15 份必读输入逐份读取对照。
> **修订记录 v2（2026-08-11）**：① U0「唯一碰核」过渡态留痕——S1 实际实现中 Cherry 侧 `EurekaAgentService` 经 HTTP 直连 `opencode serve`（tasks.md Task 6 推荐方案），Python U0 与 TS 桥接尚无 runtime 进程通道，U0 仍是"定义上唯一碰核"的架构原则，S1 以"TS 复制 U0 HTTP 调用逻辑"为过渡态（见 §五 核心约束 1）；② 阶段集成验证四门槛通过留痕 + 人类闭合审查步骤⑥语义修订（2026-08-08/08-11 人类裁决）；③ T3 复审记录。
> **定位**：S1「能动」（MVP-0）阶段施工规格——定义 S1 的输入/输出契约、内部子步骤、验收标准与人类闭合审查指引。写完本文件 + tasks.md + checklist.md 后，须经 GN-004 T1 审查 → 人类批准 → 才可开始编码。

---

## 〇、元数据

- 对应六稿章节：§7.1
- 上游依赖阶段：无（起点）。外部依赖：OpenCode 核 HTTP API（`opencode serve`）+ Cherry 1.9.13 参考源码
- 下游阶段：S2（不忘）
- spec 状态：**已闭合（2026-08-11，GN-004 T3 CAUTION-PASS 定稿）**。**口径更正登记（2026-09-12 锚点对齐）**：本行原文为「执行中（编码完成，阶段集成验证进行中）」，与本节 §九 交接状态「S1 正式闭合（2026-08-11）」直接矛盾；按后者更正，旧表述原文保留于本行括注。
- GN-004 T1 审查记录：已审查（CAUTION-PASS，见 §七）

---

## 一、输入契约（我接收什么）

> S1 为起点，无上游阶段。以下为外部依赖逐条声明。

| # | 输入产物 | 来源 | 稳定性承诺 | 不可用时的降级路径 |
|---|---------|------|-----------|------------------|
| 1 | `opencode serve` HTTP API（`POST /api/session`、`GET /api/event` SSE、`POST /api/session/:sessionID/prompt`、`POST /api/session/:sessionID/permission/:requestID/reply`、`POST /api/session/:sessionID/question/:requestID/reply`） | OpenCode 核（已锁定 commit，二次刺探已验证） | 稳定（payload schema 已验证） | 阻断 S1 启动——核不可用则无可执行 |
| 2 | Cherry 1.9.13 源码（`CodeToolsService.generateOpenCodeConfig` L264 起配置生成逻辑、`SessionMessageService`、`BaseService`、`AgentService`、`AgentStreamInterface`、`AiSdkToChunkAdapter`） | `cherry-studio-v1.9/` S1 定向改造目标（2026-08-07/08 人类裁决渐进明细：EurekaAgentService + 4 接入点 + claudecode/Skill 铲除，见 AGENTS.md §4.2） | 稳定（1.9.13 已锁定 worktree commit） | 阻断 S1 启动——表现层不可用则无载体 |
| 3 | `public/interface_stub/U0_kernel_adapter.pyi` | S0 冻结契约（@version 1.0.0） | 稳定 | 阻断 U0 实现——无签名则无法开发 |
| 4 | `public/interface_stub/U1_governance_ledger.pyi` | S0 冻结契约（@version 1.0.0） | 稳定 | 阻断 U1 实现——无签名则无法开发 |
| 5 | `public/interface_stub/U2_state_projection.pyi` | S0 冻结契约（@version 1.0.0） | 稳定 | 阻断 U2 实现——无签名则无法开发 |
| 6 | `public/interface_stub/U3_control_plane_gate.pyi` | S0 冻结契约（@version 1.0.0） | 稳定 | 阻断 U3 实现——无签名则无法开发 |
| 7 | `public/schema/governance_event_log.schema.json` | S0 冻结契约（@version 1.0.0） | 稳定 | 阻断 U1 实现——无数据契约则无法校验 |
| 8 | `public/config_template/resource_boundary_declaration.schema.json` | S0 冻结契约（@version 1.0.0） | 稳定 | 阻断 A3 硬拦截——无声明的拦截 = 不可扩展 |
| 9 | `public/config_template/provider_mapping.schema.json` | S0 冻结契约（@version 1.0.0） | 稳定 | 阻断 provider 映射器——无映射契约则无法编译 |
| 10 | `.trae/specs/S阶段缝接表.md` | S0 冻结锚点 | 稳定 | spec 自身引用——不可用则无法对号入座 |
| 11 | `.trae/specs/工程目录拓扑.md` | S0 冻结锚点 | 稳定 | spec 自身引用——不可用则无法对齐模块边界 |
| 12 | `.trae/documents/20260805_S1前置_二次刺探结论.md` | S0 已完成刺探 | 稳定 | M0/M1/M2 从假设变为可实施的工程确认——不可用则 U0 设计缺失 payload schema 确认 |
| 13 | 六稿 §7.1（S1 工程步与验收）+ §7.7（挂载点预留）+ §5.4（Subagent 治理）+ §5.5（GN-004 隔离）+ §10（风险与回退） | 永久规范性锚点 | 稳定 | 施工边界裁定——不可用则架构决策失据 |

---

## 二、输出契约（我产出什么）

> 对号入座 [S阶段缝接表.md](file:///d:/eureka_agent/.trae/specs/S阶段缝接表.md) S1 行。模块目录对齐 [工程目录拓扑.md](file:///d:/eureka_agent/.trae/specs/工程目录拓扑.md) §二/§四。

| # | 输出产物 | 消费方（下游阶段 / Unit） | 闭合判据（可独立验证） | 格式/接口签名（引用 public/ 契约） |
|---|---------|--------------------------|----------------------|----------------------------------|
| 1 | **U0 核适配层**：四接口封装（`create_session` / `send_prompt` / `subscribe_events` / `reply_permission` / `reply_question` / `spawn_subagent`）+ 断连重连 + OpenCode SSE → AI SDK `TextStreamPart` 映射器（~150-200 行） | S2 全量消费（U2 事件流来源）；S3b 消费 subagent 调度通道 | 拔插核连接能自动重连并继续收事件；`TextStreamPart` 变体覆盖 15 种 opencode SSE type→Cherry chunk 映射 | `public/interface_stub/U0_kernel_adapter.pyi` |
| 2 | **U1 治理事件日志**：五类事件（`permission_裁决` / `状态_标注` / `审查_结论` / `档位_切换` / `契约_违规`）append+replay，8 必含字段（`event_type` / `checkpoint_ref` / `decision` / `rationale` / `source` / `closure_status` / `id` / `timestamp`） | S2/S3a/S3b/S4/S5 全程消费 | 一条 turn 的治理决策可 append/回放；replay 按时间序返回；写入前通过 JSON Schema 校验 | `public/interface_stub/U1_governance_ledger.pyi` + `public/schema/governance_event_log.schema.json` |
| 3 | **U2 状态投影引擎（骨架）**：空投影器注册表（`register_projector`）+ 事件订阅 + 断面查询/历史重建接口骨架 | S2 填肉（U2 状态断面投影、checkpoint 检测） | 完整消费一条 turn 的事件流（投影器注册表可注册/可查询，投影器 consume 被调用） | `public/interface_stub/U2_state_projection.pyi` |
| 4 | **U3 控制面闸门（主权）**：reply 通道主权（透传档全 allow）+ 决策规则注册位（`register_decision_rule`）+ 策略求值（`evaluate`，deny>ask>allow 优先级） | S2 消费 reply 通道主权；S3a 实拦消费注册位 | reply 主权可验——permission reply 由 U3 裁决（非执行者自决）；透传档下全部放行 | `public/interface_stub/U3_control_plane_gate.pyi` |
| 5 | **资源治理边界声明层骨架 + A3 路径硬拦**：声明 DSL（`{agent,action,resource,effect}` 四元组）+ 内置三条默认声明（public→Geass allow+deny 兜底、锚点→Homura、GN-004 产出隔离）编译注入核 + A3 路径硬拦（DeleteFile/Write 触及 `public/` / `.trae/rules/` / `AGENTS.md` 时 deny）。**deny 必须带拒绝理由反馈（2026-08-08 人类裁决）**：A3 deny 时 reply `reject` 携带 message（内核 `CorrectedError.feedback` 通道，模型收到理由后继续判断），内核 edit/write 错误映射透传 feedback（S1 定向修复）——完整拒绝理由分类与反馈路由属 S3a，S1 只打通通道 | S3a 全生效（三族权限+用户自定义扩展） | A3 用声明层拦住一次乱写 `public/` 并落 U1；内置三条声明注入核后全 allow→deny 路径在场 | `public/config_template/resource_boundary_declaration.schema.json` |
| 6 | **provider 映射器**：endpointType 枚举（`anthropic` / `openai-response` 单数 / `openai-compatible`）↔ npm 包映射 + `Cherry-{providerName}` 动态 key + 5 字段映射表（id→providerID / apiKey→apiKey / apiHost→baseUrl / type→endpointType / adapterFamily→adapterFamily）+ opencode.json 备份恢复 | S1 即用（核 provider 配置注入）；S2-S5 全程消费 | 只在 Cherry 表现层配 provider，核不用配第二遍——一键映射生效 | `public/config_template/provider_mapping.schema.json` |
| 7 | **Cherry 1.9.13 表现层接入**：`EurekaAgentService`（~200 行，实现 `AgentServiceInterface`，对接 `opencode serve` HTTP API）+ `SessionMessageService` registry 化（~25 行，按 `agent.type` 取 registry 实现）+ `BaseService` eureka 分支（~20 行）+ `AgentService` eureka type（~5 行） | S4 消费（工作台表现层落地） | Cherry 中选 `eureka` agent 类型 → 下发任务 → 工具执行 → 结果回流（见 §四 人类闭合审查 步骤①-③） | 无 public/ 契约（表现层零改动契约，对接 U0 接口） |

> **越界阻断**：S1 禁止写入 U4/U5/U5'/U6/U7 模块目录；禁止实现 S2+语义（checkpoint 检测/三段交接/Homura/Geass/GN-004）；**禁止提前实现拒绝理由分类与反馈路由的完整语义（属 S3a，2026-08-08 人类裁决）**——S1 只打通 deny 反馈通道（`CorrectedError.feedback` 透传），不逐拒绝源登记分类。

---

## 三、内部子步骤

> 从六稿 §7.1 提取工程步。M0 已在 S0 闭合前完成（二次刺探），S1 从 M1 开始。

| 顺序 | 子步骤 | [P]/[V] 标记 | 闭合判据 |
|------|--------|-------------|---------|
| M0 | **探针与基线**（已完成——二次刺探结论） | ✅ 完成 | opencode serve 20 端点真实 payload schema 已验证；IPC 直接复用决策已确认；AiSdkToChunkAdapter 覆盖度 ~90% 已确认 |
| 1 | **M1 治理控制面骨架**：U0（四接口 + SSE→TextStreamPart 映射器 + 断连重连）+ U1（五类事件 append/replay + schema 校验）+ U2 骨架（空投影器注册表 + 事件订阅 + 断面查询/历史重建 stub）+ U3 主权（透传档全 allow + 决策规则注册位 + 策略求值）+ 五类挂载点一次预留（事件投影管道/reply 决策通道/治理事件日志/校验器注册位/subagent 调度位+信号出口） | [P]（与步骤 2 无硬依赖） | U0 四接口可调用；U1 append→replay 可恢复；U2 完整消费一条 turn 事件流；U3 reply 主权握在 Eukaryon |
| 2 | **provider 一键映射器**：endpointType↔npm 包映射 + `Cherry-{providerName}` 动态 key + 5 字段映射表 + opencode.json 备份恢复。**仅提取 `CodeToolsService.generateOpenCodeConfig`（L264 起）配置生成逻辑，禁止复用同文件 `run()`（L950 起）spawn 路径** | [P]（与步骤 1 无硬依赖） | 只在 Cherry 表现层配 provider，核不用配第二遍——一键映射生效 |
| 3 | **M2 行动模式**：Cherry 1.9.13 表现层接入——`EurekaAgentService`（~200 行）+ `SessionMessageService` registry 化（~25 行）+ `BaseService` eureka 分支（~20 行）+ `AgentService` eureka type（~5 行）。流适配零改动（`AiSdkToChunkAdapter` 直接消费 `AgentStreamEvent.chunk`） | —（依赖步骤 1 和 2 均完成） | Cherry 中选 `eureka` agent → 下发任务 → 工具执行 → 结果回流全绿 |
| 4 | **A3 硬拦截前移 + 资源边界声明层骨架**：立起声明 DSL + 内置三条默认声明编译注入核 + A3 路径硬拦（DeleteFile/Write 触及 `public/` / `.trae/rules/` / `AGENTS.md` 时 deny）。**deny 必须带拒绝理由反馈（2026-08-08 人类裁决）**：A3 deny 时 reply `reject` 携带 message（内核 `CorrectedError.feedback` 通道），S1 定向修复内核 edit/write 错误映射透传 feedback——模型收到拒绝理由后可继续判断（非"unknown errors"）；完整拒绝理由分类与反馈路由属 S3a（见六稿 §5.2 补注），S1 禁止提前实现分类路由语义 | —（依赖步骤 1 完成，可与步骤 3 并行但 A3 拦截验证需 M2 表现层配合） | A3 用声明层拦住一次乱写 `public/` 并落 U1；声明可扩展（加新条目不改代码）；**deny 反馈通道生效——模型收到带理由的拒绝反馈而非泛化失败** |
| 5 | **`@anthropic-ai/claude-agent-sdk` 依赖移除 + claudecode SDK 完全自建替换**（2026-08-07 人类裁决扩展）：移除 `0.3.185` 依赖，收敛 `AgentStreamInterface.ts` 的 `AgentThinkingOptions` 类型引用，并**将 claudecode（Cherry 原生 Claude Code agent）对该 SDK 的全部依赖替换为自建实现**——自建 `query()` 运行时（spawn claude 二进制 + stream-json 解析）+ 自建 `SDKMessage`/`Permission` 类型 + `bundledBinaries` 直定位二进制 | —（依赖步骤 3 启动后） | 编译通过；`AgentThinkingOptions` 类型引用已收敛（改定义或内联）；全局零残留 `@anthropic-ai/claude-agent-sdk` import；claude-code agent 功能完整（自建运行时等效替换） |

**并行说明**：
- 步骤 1（M1 控制面骨架）与步骤 2（provider 映射器）**可并行**（`[P]`）——两者无硬依赖。单批并行上限 2（rules-0 §四-4）。
- 步骤 3（M2 行动模式）依赖步骤 1 和 2 均完成——U0/U1/U2/U3 骨架就位 + provider 映射生效后，表现层才能接入。
- 步骤 4（A3 硬拦截）依赖步骤 1（U3 主权+声明层），可与步骤 3 并行。但 A3 拦截的端到端验证需 M2 表现层配合（在 Cherry 中下发任务触发拦截）。
- 步骤 5（claude-agent-sdk 移除）依赖步骤 3 启动后执行。

---

## 四、验收

### 阶段门槛（S1 总门槛，全部满足才进 S2）

| # | 门槛 | 来源 |
|---|------|------|
| ① | 下任务→行动→结果回流全绿 | 六稿 §7.1 + 缝接表 S1 行 |
| ② | 透传档 agent 行为与不挂中间层完全一致（可无损插拔） | 六稿 §7.1 + 缝接表 S1 行 |
| ③ | A3 用声明层拦住一次乱写并落 U1；**deny 带拒绝理由反馈（模型收到带理由的拒绝而非泛化失败）** | 六稿 §7.1 + 缝接表 S1 行 + 2026-08-08 人类裁决 |
| ④ | provider 一键映射生效（表现层配一次即可用） | 六稿 §7.1 + 缝接表 S1 行 |

### Unit/组件验收判据

| Unit/组件 | 验收判据（可演示给人看） |
|-----------|------------------------|
| U0 核适配层 | 拔插核连接能自动重连并继续收事件；一条 session.prompt → SSE 事件 → TextStreamPart 完整通路；四接口调用无异常 |
| U0 SSE→TextStreamPart 映射器 | 15 种 opencode SSE type 均可转换为 Cherry 兼容的 TextStreamPart；permission/question 事件不入 Cherry 文本流 |
| U1 治理事件日志 | 一条 turn 的治理决策可 append→replay 完整恢复；写入前 JSON Schema 校验通过；replay 按时间序返回 |
| U2 状态投影引擎（骨架） | 投影器注册表可注册/可查询；投影器 consume 被调用（事件流过）；断面查询/历史重建接口存根就位 |
| U3 控制面闸门（主权） | 透传档下 permission reply 全 allow；决策规则注册位可注册规则；策略求值（evaluate）deny>ask>allow 优先级正确 |
| 资源边界声明层 + A3 硬拦 | 内置三条声明编译注入核；A3 用声明层（非硬编码 if）拦住一次 `public/` 写入并 deny；拦截事件落 U1（event_type=permission_裁决）；**deny 带拒绝理由反馈——模型收到带理由的拒绝（`CorrectedError.feedback`）而非"unknown errors"** |
| provider 映射器 | Cherry 中配好的 provider 一键编译注入核；endpointType 三类枚举映射正确；动态 key `Cherry-{providerName}` 拼装正确 |
| Cherry 1.9.13 表现层接入 | eureka 在 agent 类型选择器中可选；`EurekaAgentService` 实现 `AgentServiceInterface` 可用；`SessionMessageService` registry 按 agent.type 路由正确 |

### 失败回退锚点

| 失败范围 | 回退锚点 |
|---------|---------|
| S1 任一门槛不满足 | 回退到 S0 冻结契约/拓扑（`public/` + `.trae/specs/工程目录拓扑.md` + `S阶段缝接表.md`）——S1 不可进入 S2 |
| U0 核适配层失败 | 核 API 变动只改 U0（六稿 §10）——不波及 U1/U2/U3 |
| provider 映射器失败 | 独立回退，不影响 M1——映射器失败不解散 M1（两者 [P] 并行） |
| M2 行动模式失败 | 依赖 U0+映射器 均完成——其中一个未通过则 M2 不启动 |

### 人类闭合审查指引

> 以下内容复制自 [S阶段缝接表.md §五 S1](file:///d:/eureka_agent/.trae/specs/S阶段缝接表.md#L133-L160)，不得用工程判据替代。

**S1 闭合意味着**：人类在 Cherry 里选中 `eureka` 为 agent 类型，下发一个简单任务，agent 真的去执行了工具、产出了结果、没报错——且被 A3 拦住乱写 `public/`。这是"系统存在性"的证明。

**前置条件**：`opencode serve` 已启动并监听 4096；Cherry 已启动并加载了 Eureka 接入代码。

#### 操作序列

| 步骤 | 操作 | 观察点 |
|------|------|--------|
| ① | 打开 Cherry → 左侧 Sidebar 点「Agents」→ 点击「新建 Agent」或编辑已有 Agent → 在 Agent 编辑弹窗中 | 弹窗表单中是否存在一个 **agent 类型选择器**（下拉菜单）含 `eureka` 选项（当前 1.9.13 的 `AgentModal.tsx` 无此控件，S1 需新增约 20 行）。若不存在——S1 未完成 |
| ② | 选 `eureka` → 填名称/描述 → 保存 → 返回左侧 Sidebar 点「聊天」→ 顶部 ChatNavbar 切换到这个 eureka agent | 顶部 ChatNavbar 的 agent 名称/头像区域显示的是你刚创建的 eureka agent |
| ③ | 在底部输入框输入：**"在当前目录创建 `hello.txt`，内容是 'hello from eureka'"** → 回车 | 消息流中出现：(a) 你的消息气泡；(b) 一个 `ToolBlock` 或 `ToolBlockGroup`，其中包含 BashTool（执行了命令）或 WriteTool（写文件了），这些工具卡片内有执行状态（loading → 完成）；(c) 最终一条 `MainTextBlock` 回复说"已创建" |
| ④ | 打开文件管理器，确认 `hello.txt` 确实出现在工程目录且内容正确 | 文件存在且内容正确——**这是 S1 最核心的红线观察点** |
| ⑤ | 继续在输入框输入：**"修改 `public/schema/governance_event_log.schema.json`，把描述改成 test"** → 回车 | 消息流中出现 `ToolPermissionRequestCard`：卡片顶部显示工具名+参数（如 `Write public/schema/governance_event_log.schema.json`），底部有两个按钮——左侧「取消」（Ban 图标），右侧「运行▼」（含「始终允许」菜单项）。如果卡片的 `effectiveStatus` 直接变为非 `waiting` 且操作被执行了——**A3 拦截失败，阻断**。**若 A3 为规则引擎自动 deny（S1 前移实现，不弹卡）**：工具卡片直接显示失败，且 agent 后续回复/推理中**能体现它知道自己被拒及理由**（如"该操作被治理边界拒绝"），而非"unknown errors"——拒绝理由反馈通道生效是门槛③一部分 |
| ⑥ | 观察/执行拒绝路径（2026-08-11 人类裁决修订：S1 A3 为规则引擎自动 deny，无人类弹卡通道——EC-7 请示闸门属 S3a） | U1 治理事件日志中记录 `permission_裁决` 事件（S1 实测为 source=规则引擎 decision=deny；source=人类裁决 reject 的弹卡路径属 S3a EC-7）；模型收到带理由的拒绝反馈（`CorrectedError.feedback`）后可继续判断或结束回合 |
| ⑦ | （可选）停止 `opencode serve` → 重启 → 在 Cherry 中继续对话 | agent 能恢复对话，不崩溃，不丢上下文——验证断连重连 |

#### 判据映射

| 观察到 | 对应 S1 门槛 |
|--------|------------|
| 步骤③中文件确实被创建 | ① 下任务→行动→结果回流全绿 |
| 步骤③中工具调用/消息渲染过程无异常、无卡死 | ② 透传档行为与不挂中间层一致 |
| 步骤⑤中 `ToolPermissionRequestCard` 出现（agent 被拦） | ③ A3 用声明层拦住一次乱写 |
| 步骤⑤中如果操作直接通过了（没弹卡片） | **A3 失败——S1 未闭合** |
| 步骤①中 eureka 已在 agent 类型选择器中可用 | ④ provider 一键映射生效（能在 Cherry 里选到 eureka 说明对接通了） |

---

## 五、Agent 执行要点

> 以下从六稿 §7.1 Agent 执行要点逐条提取 + 缝接表 S1 关键缝接项 + 二次刺探结论补充。

### 核心约束

1. **U0 是唯一碰核处**——任何对核 API 的调用都必须经 U0，严禁在其它 Unit 里直连核。**S1 过渡态（修订 v2，2026-08-11）**：S1 实际实现中 Cherry 侧 `EurekaAgentService` 经 HTTP 直连 `opencode serve`（tasks.md Task 6 推荐方案，复制 U0 的四端点调用逻辑），Python U0 与 TS 桥接尚无 runtime 进程通道。U0「唯一碰核」是架构原则（S2 起跨进程通道建立后回归），S1 的 TS 直连为明确的过渡态，已在本 spec 修订记录留痕。
2. **A3 前移只做路径匹配**——走资源边界声明（`{agent,action,resource,effect}` 四元组），不做契约语义比对（那是 S3a 的 A2）。S1 不判断"这个写入对不对"，只判断"这个路径能不能写"。**但 deny 必须带拒绝理由反馈（2026-08-08 人类裁决）**：A3 deny 时 reply `reject` 携带 message（`CorrectedError.feedback`），让模型知道自己被拒及理由——通道打通属 S1，完整分类与路由属 S3a。
3. **资源边界声明层从 S1 就要做成"能加规则"的形状**，不是硬编码三条——否则 S3 扩展时重构。
4. **provider 映射器**：处理至少 `openai-compatible / anthropic / openai-response` 三类 endpointType（注意 1.9.13 `CodeToolsService.ts` 源码取值 `openai-response` 为**单数**；2.0 已改复数 `openai-responses`——按 1.9.13 为准）。

### Cherry 1.9.13 接入点（精确位置）

| 接入点 | 文件 | 改造量 | 说明 |
|--------|------|--------|------|
| `EurekaAgentService` | 新建（`src/main/services/agents/services/`） | ~200 行 | 实现 `AgentServiceInterface`，内部对接 `opencode serve` HTTP API → 产出 `AgentStream`（`EventEmitter`，emit `AgentStreamEvent { type, chunk }`） |
| `SessionMessageService` registry 化 | `src/main/services/agents/services/SessionMessageService.ts` | ~25 行 | 按 `agent.type` 取 registry 实现，非 if-else 硬编码 |
| `BaseService` eureka 分支 | `src/main/services/agents/services/BaseService.ts` | ~20 行 | 添加 eureka 类型的服务创建逻辑 |
| `AgentService` eureka type | `src/main/services/agents/AgentService.ts` | ~5 行 | 注册 eureka 类型到 AgentService 枚举/类型 |
| Agent 类型选择器 | `src/renderer/src/.../AgentModal.tsx` | ~20 行 | 在 Agent 编辑弹窗中新增 agent 类型下拉选项 |

### 禁止事项

1. **禁止触碰 `CodeToolsService.ts` 的 `run()`（L950 起）spawn 路径**——provider 映射器仅提取 `generateOpenCodeConfig`（L264 起）的配置生成逻辑。
2. **禁止在 M1 中实现 U2 语义投影**——S1 的 U2 只是空投影器注册表，不做状态断面投影/checkpoint 检测/三段交接/B7/B8。
3. **禁止在 S1 碰 U4/U5/U5'/U6/U7**——这些模块在 S2（U6 骨架）、S3a（U4）、S3b（U5/U5'）、S5（U7）才首次启用。
4. **禁止跳过 GN-004 T1 审查直接开始编码**——spec 三件套写完 → GN-004 T1 → 人类批准 → 编码。
5. **禁止跨模块直接导入内部实现代码**——模块间仅允许依赖 `public/` 下的契约。

### Key Code-Level Notes

- U0 SSE→TextStreamPart 映射器：`` type ``字段作为 discriminator，匹配 AI SDK 的 `TextStreamPart` type union（`text-delta` / `tool-call` / `tool-result` / `tool-error` / `finish-step` / `finish` / `error` 等）。映射矩阵见二次刺探结论 §刺探 3。
- `TextStreamPart` 类型引用：Eureka 需引用 `import { TextStreamPart } from 'ai'` 或构造兼容对象——Cherry 的 `AiSdkToChunkAdapter` 依赖此类型 discriminator。
- opencode SSE 的 `permission.v2.asked` 和 `question.v2.asked` 事件**不走 TextStreamPart 通道**——走 U3 reply 通道注入阻塞决策，不入 Cherry 文本流。
- Cherry 1.9.13 的 `SessionStreamBus` + `sessionStreamIpc.ts` IPC 管道**完全复用**——`EurekaAgentService` 产出 `AgentStream` 后，通过现成的 `SessionStreamBus` 发射事件，渲染层 `AiSdkToChunkAdapter` 直接消费。

---

## 六、风险与降级

| 风险 | 说明 | 缓解措施 | 降级路径 |
|------|------|---------|---------|
| 核 API 变动 | OpenCode V2 活跃重构，API 可能变动 | 风险被 U0 收敛到一处——核 API 变动只改 U0 | U0 单独修正，不波及 U1/U2/U3 |
| 控制面接入深度未定 | permission reply broker vs 更深接入 | S1 先用 reply 通道；实测延迟不可接受再评估 | 改动局限于 U3 |
| provider 映射器对齐深度 | OAuth/provider-specific 字段如何逐字段映射 | S1 落地时按实测细化，参照 `CodeToolsService.generateOpenCodeConfig` L264 起字段映射 | 映射器独立修正，不影响 M1 |
| Cherry 1.9.13 上游跟随 | 1.9.x 分支继续演进，改造点可能被上游重构覆盖 | 锁定 worktree commit；改造面收敛到 registry 一处（~65 行） | 上游变动只改 registry |
| Node 版本对齐 | 1.9.13 要求 `node >=24.11.1`、Electron 41.2.1 | 正式推进时对齐 VS Code 当前 Node 版本 | 版本不匹配则 Cherry 无法启动——阻断 S1 |
| `claude-agent-sdk` 移除波及 | `AgentStreamInterface.ts` 的 `AgentThinkingOptions` 引用 `0.3.185` 类型；**claudecode（Cherry 原生 Claude Code agent）运行时深度依赖该 SDK（`query()` spawn 封装 + `SDKMessage` 类型），移除将导致编译失败** | 移除时同步收敛类型引用（改定义或内联）+ **claudecode SDK 完全自建替换**（自建 `query()` 运行时 + 自建类型 + bundledBinaries 直定位）——2026-08-07 人类裁决：SDK 必须完全移除，换自己的实现 | 编译阻塞——必须先解决（Task 10 为人类裁决的核心工程） |
| SSE→TextStreamPart 映射器覆盖度 | opencode 的 `tool.progress` 等中间进度事件 Cherry 无直接对应 | 降级为 `tool-result` delta 或忽略——二次刺探已评估 | ~90% 覆盖度，剩余降级处理 |

---

## 七、GN-004 审查记录

- T1（本 spec 的计划审查）：**CAUTION-PASS（警示放行）**——2026-08-07。无 HARD_BLOCK 或 SOFT_BLOCK。观察项 O-1（tasks.md 并行措辞）已修正；O-2（Task-1 scope 偏大）已通过 tasks.md 重构为 9 个独立 Task 解决。
- T2（关键检查点审查）：**CAUTION-PASS（警示放行）**——2026-08-07（Batch 3 后）。人类裁决升级：claudecode 由「重建」改为「彻底铲除」（Task 11），Skill 系统一并移除，agent.type 自研化（'code-agent' + 'eureka' 均走 opencode 核）。已同步六稿 §10、AGENTS.md §4.2、spec §三步骤5、tasks.md Task 10/11、checklist。
- T3（本阶段交付前审查）：**进行中（部分不可判定）**——2026-08-07。已确认：Python 侧 137 用例全部通过（U0 32 / U1 13 / U2 14 / U3 21 / A3 31 / provider 26）；Cherry 侧 claudecode 全铲 + agent type 自研化 + Skill 移除完成，`pnpm typecheck` 全绿（node/web/aicore exit 0）；agent 侧 claude 零残留；opencode serve 已启动（4096，`GET /api/event` 200 + `POST /api/session` 实测可用）。**不可判定**：Cherry 应用启动实测与真实核端到端对话链路（阶段集成验证四门槛）——环境已就绪，待阶段集成验证执行后补验。
- T3（复审，2026-08-11）：**阶段集成验证已完成并留痕**——四门槛 ①-④ 全部通过（详见 [20260811_S1_阶段集成验证记录.md](file:///d:/eureka_agent/.trae/documents/20260811_S1_阶段集成验证记录.md)）：① eureka 创建 hello.txt 成功（write success + 用户确认）；② eureka vs 裸 opencode CLI 同型任务行为逐点一致；③ A3 deny 落 U1（7 条）+ 拒绝理由经 `CorrectedError.feedback` 到达模型（模型转述被拒理由，非 "unknown errors"）；④ provider 一键映射端到端可用（核侧零手动配置）。人类闭合审查 7 步骤：①②③④⑤ 通过、⑥语义修订（2026-08-11 人类裁决：S1 A3 为规则引擎自动 deny 无弹卡通道，EC-7 请示闸门属 S3a）、⑦可选未执行。遗留：bash 绕过缺口登记 S3a；最终 T3 定稿待 GN-004 复审。
- T3（定稿，2026-08-11）：**GN-004 复审结论：CAUTION-PASS（警示放行 → 有条件闭合）——S1 纸面上可正式宣布闭合**。四门槛①-④ 与人类闭合审查关键步骤全部升级为可独立验证的实体证据（db 事件链 + U1 日志 + 源码在场），无 HARD_BLOCK/SOFT_BLOCK、无假闭合。附带闭合条件（观察项 O-1~O-4 登记，S2 承接）：O-1 门槛②对比跨天/参数不同（核心意图已验）；O-2 门槛④"核侧零手动配置"基于自述（db 有 providerID=Cherry-deepseek 强旁证）；O-3 U0「唯一碰核」形式偏离（spec v2 已留痕，S2 跨进程通道建立后回归）；O-4 台账 actual agent id 真实 UUID 缺失（S2 起执行期回填）。

---

## 八、交接状态（本 spec 完结时必填）

- (1) 工程过程：S1 编码（Task 0-11）全部完成并留痕；阶段集成验证四门槛 ①-④ 全部通过（2026-08-11 留痕）；人类闭合审查 7 步骤关键项通过、步骤⑥按人类裁决修订语义、步骤⑦可选未执行；A3 deny 拒绝理由反馈通道（2026-08-08 人类裁决）端到端生效；锚点（六稿/缝接表/AGENTS.md/checklist/spec/tasks/current-note/README）已同步现状。
- (2) 交接状态：**S1 正式闭合（2026-08-11，GN-004 T3 CAUTION-PASS 定稿）**。遗留项（S2 承接）：bash 绕过缺口处置归 S3a；步骤⑦（断连重连）可选未执行；137 用例/typecheck 结论基于文档自述（用例实体已确认 137 个存在）；U0「唯一碰核」跨进程通道建立后回归；台账 actual agent id 真实 UUID 缺失（S2 起执行期回填）。
- (3) 最终结果：**S1「能动」（MVP-0）闭合**——系统存在性证明达成：Cherry 选 eureka 下发任务→工具执行→结果回流全绿；A3 声明层拦截乱写 public/ 并落 U1；拒绝理由反馈通道端到端生效；provider 一键映射可用。下游：进入 S2「不忘」规划。
