# Tasks

> **修订记录 v2（2026-08-04）**：对齐第二轮预思考（六稿）与 Cherry 1.9.13 技术决策——参考源码边界为 `opencode/`（核，零改动）、`cherry-studio-v1.9/`（表现层基底，S1 约 240 行定向改造）、`vscode/`（工程环境技术参考）；U0 存根签名面向 `opencode serve` HTTP API 源码真实路径；provider 映射 endpointType 枚举对齐 1.9.13（`openai-response` 单数）；防漂移检查扩为七项；新增 Task 11（README 就位），原 Task 11/12 顺延为 Task 12/13。
> **GN-004 T1 审查**：本三件套已通过 GN-004 T1 计划审查（2026-08-04），审查结论为警示放行（SOFT_BLOCK 已修正：Task 10 证据锚点补充 + 依赖 DAG 补边）。T3 交付前审查见 Task 13。
>
> **Req→Task 映射**：

| spec.md Requirement | Task |
|---|---|
| 1. 工程根与资产边界冻结 | Task 1 |
| 2. 自建runtime目录拓扑与模块编排冻结 | Task 2 |
| 3. 阶段交付契约冻结 | Task 3 |
| 4. 数据契约冻结 | Task 4 |
| 5. 接口契约冻结 | Task 5 |
| 6. 配置契约冻结 | Task 6 |
| 7. 契约版本化 | Task 7 |
| 8. S阶段spec模板就位 | Task 8 |
| 9. 根级AGENTS.md就位 | Task 9 |
| 10. 根级README.md就位 | Task 11 |
| 11. S0执行记录闭合 | Task 12 |
| 12. 架构防漂移检查通过 | Task 10 |
| 13. GN-004 T3交付前审查 | Task 13 |

## Task 1: 冻结工程根与资产边界

确认 `d:\eureka_agent` 为 Eureka Agent 工程根，明确自建资产、参考源码和施工依据的边界。产出写入 `.trae/documents/S0_筹备记录.md` 的问题分析章。

- [x] SubTask 1.1: 冻结工程根为 `d:\eureka_agent`；S0 自建资产只允许写入根级 `public/`、`.trae/specs/`、`modules/`、`.trae/documents/`、`AGENTS.md`、`README.md`；创建项目根级 `current-note.md`（跨断面状态传递锚点，按 rules-5 七字段初始化）
- [x] SubTask 1.2: 标明参考源码边界——`opencode/`（核参考，零改动）、`cherry-studio-v1.9/`（表现层基底参考，Cherry 1.9.13，S1 定向改造 ~240 行、本体零改动）、`vscode/`（工程环境技术参考，Node/Electron 版本对齐）均不进入 `modules/`、不进入 S0-S5 自建修改范围
- [x] SubTask 1.3: 标明 `工程预思考/`（第一轮 + 第二轮）为施工依据，非 Eukaryon runtime 产出目录

## Task 2: 冻结自建 runtime 目录拓扑与模块编排（s0203）

依据六稿 §4.2 Unit 定义、§4.3 Unit 耦合图和 §4.4 治理行为→Unit 映射，产出自建 runtime 的模块目录树、所有权表、依赖 DAG 和分阶段启用表，写入 `.trae/specs/工程目录拓扑.md`。不新增架构决策。

- [x] SubTask 2.1: 定义 `modules/` 下的模块目录树——每个 Unit（U0-U7 + U5'，共 9 个，资源治理边界声明层寄于 U3 非独立接口 Unit）映射到唯一 `模块N_中文名` 目录；治理 agent 族（Geass/Homura/GN-004）按六稿 §3.2 定位为「带治理配置的 subagent 特例」（独立 `AgentConfig.permissions` + `tools`，非三套代码），其配置与提示词设专属子目录或配置位置
- [x] SubTask 2.2: 编写模块所有权表——每个模块标明职责、可写范围、输入/输出契约引用（指向 `public/` 对应文件）、禁止依赖方向（只有 U0 碰核；U4/U5/U7 不直接碰核；各 Unit 单向写入 U1）
- [x] SubTask 2.3: 构建模块依赖 DAG——主要边：U0→U2/U3/U5/U5'/U6，U2→U4/U5，U4→U3，U5→U3/U6，U3→U6，U7→U3，各 Unit 虚线留痕单向写入 U1（完整耦合图见六稿 §4.3）；标注并行可行组与失败回退锚点
- [x] SubTask 2.4: 编写分阶段启用表——S1: U0/U1/U2骨架/U3骨架+资源边界声明层骨架+provider 映射器；S2: U2填肉/Homura（U6 信号骨架预留）；S3a: U4/U3实拦/Geass；S3b: U5/U5'；S4: U6真IDE（首次自建产出）；S5: U7
- [x] SubTask 2.5: 规划模块级 AGENTS.md 生成策略——S0 只规划策略（哪个模块在哪个 S 阶段首次启用时由 s0301 生成），不预写全部模块级文件
- [x] SubTask 2.6: 明确参考源码隔离（对齐 Task 1.2 冻结的边界，不重新裁决）——`opencode/`、`cherry-studio-v1.9/`、`vscode/` 不进入 `modules/`；`opencode/` 只能由 U0 模块通过已定义外部边界引用；`cherry-studio-v1.9` 仅作为 S1 表现层改造参考基底（`SessionMessageService` registry 化 / `EurekaAgentService` / `BaseService` / `AgentService` 四处定向改造点，禁止触碰 `CodeToolsService` spawn 路径）
- [x] SubTask 2.7: 创建 `modules/` 下的模块骨架空目录（含 `.gitkeep`），使 S1 起有明确落盘位置

## Task 3: 冻结阶段交付契约

从六稿 §7 逐节提取 S1-S5 的阶段依赖和交付边界，写入 `.trae/specs/S阶段缝接表.md`，不做新架构判断。

- [x] SubTask 3.1: 提取阶段依赖 DAG（S1→S2→S3a→S3b→S4→S5）
- [x] SubTask 3.2: 逐阶段列出上游输入、交付产物、下游消费者和格式载体；S1 的缝接项须包含 Cherry 1.9.13 表现层接入（`EurekaAgentService` + `SessionMessageService` registry 化）与 provider 映射器（提取 `CodeToolsService.generateOpenCodeConfig` 逻辑）
- [x] SubTask 3.3: 为每条缝接项标注验收责任、上游不可用时的阻断条件和回退锚点
- [x] SubTask 3.4: 列出跨阶段共享数据格式及其生产者/消费者/涉及阶段

## Task 4: 冻结数据契约（s0201）

在 `public/schema/` 下产出 2 份 JSON Schema（draft-07+），每份标注 `@version 1.0.0`。

- [x] SubTask 4.1: 编写 `governance_event_log.schema.json`——五类事件类型 + 必含字段（依据六稿 §7.1 M1 步）
- [x] SubTask 4.2: 编写 `stage_seam_contract.schema.json`——五种跨阶段共享数据格式
- [x] SubTask 4.3: 自测：两份 schema 通过 JSON Schema 校验

## Task 5: 冻结接口契约（s0201）

在 `public/interface_stub/` 下产出 9 份 `.pyi` 存根，每份只声明签名、零实现，标注 `@version 1.0.0`。

- [x] SubTask 5.1: 编写 `U0_kernel_adapter.pyi`——四接口（订阅事件 / 发 prompt / reply 裁决 / 拉 subagent），签名使用 `opencode serve` HTTP API 源码真实路径：`GET /api/event`（SSE）、`POST /api/session` 与 `POST /api/session/:sessionID/prompt`、`POST /api/session/:sessionID/permission/:requestID/reply`、`POST /api/session/:sessionID/question/:requestID/reply`（源码锚点 `opencode/packages/protocol/src/groups/`）；CLI spawn 路径为已知歧路，不得出现
- [x] SubTask 5.2: 编写 U1-U4 四份 `.pyi`——治理日志、状态投影、控制面闸门、契约校验
- [x] SubTask 5.3: 编写 U5、U5' 两份 `.pyi`——独立评测调度、subagent 治理
- [x] SubTask 5.4: 编写 U6-U7 两份 `.pyi`——人机信号网关、档位配置
- [x] SubTask 5.5: 验证全部 9 份 `.pyi` 存根可通过 mypy/pyright 签名检查（零错误）

## Task 6: 冻结配置契约（s0201）

在 `public/config_template/` 下产出 3 份 JSON Schema，每份含默认值，标注 `@version 1.0.0`。

- [x] SubTask 6.1: 编写 `resource_boundary_declaration.schema.json`——wildcard、优先级、内置三条（public→Geass、锚点→Homura、GN-004 产出隔离）、用户扩展位
- [x] SubTask 6.2: 编写 `provider_mapping.schema.json`——字段映射 schema（源格式→目标格式），endpointType 枚举对齐 1.9.13 源码实际取值：`anthropic` / `openai-response`（单数）/ `openai-compatible`（对应 npm 包 `@ai-sdk/anthropic` / `@ai-sdk/openai` / `@ai-sdk/openai-compatible`，见 `cherry-studio-v1.9/src/main/services/CodeToolsService.ts` `generateOpenCodeConfig` L278-283）；spawn 命令参数路径为已知歧路，不得引入
- [x] SubTask 6.3: 编写 `governance_mode_preset.schema.json`——常规档 + 狂奔档 ruleset preset 结构
- [x] SubTask 6.4: 验证全部 3 份配置 schema 的默认值填充逻辑可通过 JSON Schema 校验

## Task 7: 契约版本化

- [x] SubTask 7.1: 编写 `public/schema/CHANGELOG.md`——记录全部 14 份契约的初始版本
- [x] SubTask 7.2: 确认 2 schema、9 .pyi、3 config 文件头部均标注 `@version 1.0.0`

## Task 8: 定义 S 阶段 spec 模板

- [x] SubTask 8.1: 编写 `.trae/specs/S阶段_spec模板.md`，按第二轮 S0引导文档 §步3 包含全部强制章节
- [x] SubTask 8.2: 将 `.trae/specs/S阶段缝接表.md` 和 `.trae/specs/工程目录拓扑.md` 明确为模板输入契约的第一引用源
- [x] SubTask 8.3: 确保模板包含 [P] 可并行与 [V] 价值判断节点说明

## Task 9: 生成根级 AGENTS.md（s0301）

生成工程协作规则入口。Eukaryon runtime 治理逻辑由治理层代码承载，不在 AGENTS.md 中重复。

- [x] SubTask 9.1: 写入优先级声明、上下文保留声明、AC 通用约束、工程专属约束四部分
- [x] SubTask 9.2: 固化工程根与资产边界：`opencode/`、`cherry-studio-v1.9/`、`vscode/` 不在 S0-S5 自建修改范围（`cherry-studio-v1.9` 仅作 S1 表现层定向改造参考基底，本体零改动）且不在 `modules/` 内；`工程预思考/` 仅作依据；自建资产路径受 Task 1 约束
- [x] SubTask 9.3: 固化阶段交付与模块拓扑规则：引用 `.trae/specs/S阶段缝接表.md` 和 `.trae/specs/工程目录拓扑.md`；`public/` 契约变更必须走 s0601
- [x] SubTask 9.4: 明确 OpenCode 核启动与接入使用 `opencode serve` HTTP API；CLI spawn 路径为已知歧路，不得采用

## Task 10: 架构防漂移检查（七项）

每项检查通过后，将结论写入 `.trae/documents/S0_筹备记录.md` 的防漂移检查节（含检查项、对比源文件路径、通过/失败结论）。

- [x] SubTask 10.1: 检查 U0 签名匹配 `/session`、`/event` SSE、`/session/:sessionID/permission/:requestID/reply` 源码真实路径，不匹配 CLI spawn 或正文简写。证据：对比 `.pyi` 存根中的路径字符串与 `opencode/packages/protocol/src/groups/` 源码路由表
- [x] SubTask 10.2: 检查 provider mapping 是字段映射 schema（非 spawn 命令参数），endpointType 枚举与 1.9.13 `CodeToolsService.ts` 实际取值一致（`openai-response` 单数等）。证据：对比 schema 中的 `enum` 值与 `CodeToolsService.ts` L278-283
- [x] SubTask 10.3: 检查 Cherry 1.9.13 改造清单已在 S0 产出文档中固化（`SessionMessageService` registry 化 ~25 行 / `EurekaAgentService` ~200 行 / `BaseService` eureka 分支 ~20 行 / `AgentService` eureka type ~5 行），未触碰 `CodeToolsService` spawn 路径。证据：对比 S0 产出文档中的改造清单与决策文档 §二 的原始清单
- [x] SubTask 10.4: 检查工程内未引入 `cherry-studio-v1.9/src/main/services/CodeToolsService.ts` 的 spawn 路径（`run()` L950 起），仅提取 `generateOpenCodeConfig`（L264 起）逻辑。证据：grep S0 产出全文件确认无 `run()` spawn 路径引用
- [x] SubTask 10.5: 检查 AGENTS.md 与 README.md 明确 `opencode serve` 是唯一核启动方式，确认 `opencode/`、`cherry-studio-v1.9/`、`vscode/` 已排除在 `modules/` 外。证据：grep AGENTS.md / README.md 确认含 `opencode serve` 且无 CLI spawn 描述
- [x] SubTask 10.6: 检查 S0 产出文档已明确：接入 Cherry 1.9.13 时须移除 `@anthropic-ai/claude-agent-sdk`（0.3.185）并收敛 `AgentStreamInterface.ts` 的类型引用（S1 强制动作，S0 不实际改 Cherry 源码）。证据：确认 S0 产出文档中含此声明
- [x] SubTask 10.7: 检查 `.trae/specs/工程目录拓扑.md` 的依赖 DAG 与六稿 §4.3 Unit 耦合图一致。证据：逐边对比拓扑文件的 DAG 与六稿 §4.3 的 Mermaid 图

## Task 11: 生成根级 README.md

- [x] SubTask 11.1: 编写根级 `README.md`——列出 S0-S5 全阶段入口 + 关键文档索引（六稿 / S0引导文档 / 决策文档 / 三层契约）+ 快速启动指引
- [x] SubTask 11.2: 明确 `opencode serve` 是唯一核启动方式；CLI spawn 描述为已知歧路，不得出现

## Task 12: S0 执行记录闭合

- [x] SubTask 12.1: 回填 `.trae/documents/S0_筹备记录.md` 的 YAML 元数据和四章必填内容
- [x] SubTask 12.2: 写入三段交接（工程过程 / 交接状态 / 最终结果）

## Task 13: [V] GN-004 T3 交付前审查 + 人类裁决

- [x] SubTask 13.1: 组装审查上下文（spec 三件套、S0 全部产出、执行记录）
- [x] SubTask 13.2: 拉起 GN-004 执行 T3 审查（含目录拓扑与六稿 §4.3 Unit 耦合图一致性、U0 存根签名面向 `opencode serve` HTTP API 源码真实路径、Cherry 1.9.13 改造清单已在产出文档中固化、`provider_mapping.schema.json` endpointType 枚举对齐 1.9.13），处理阻断→修正→重审循环
- [x] SubTask 13.3: [V] 审查通过后，以 AskUserQuestion 请求人类批准 S0 闭合

# Task Dependencies

- Task 2 依赖 Task 1。
- Task 3 依赖 Task 1/2（缝接表的格式载体需对齐目录拓扑中的模块边界）。
- Task 4/5/6 依赖 Task 3；三者可并行 [P]。
- Task 7 依赖 Task 4/5/6。
- Task 8 依赖 Task 2/3；Task 9 依赖 Task 1/2/3/4/5/6；Task 8/9 可并行 [P]。
- Task 10 依赖 Task 1/2/3/5/6/9/11（SubTask 10.3 需 Task 3 缝接表中的改造清单；SubTask 10.5 需 Task 9/11 的 AGENTS.md/README.md 产出；SubTask 10.7 需 Task 2 的目录拓扑）。
- Task 11 依赖 Task 1/3（README 含阶段索引与核启动表述，无需等待 Task 9 AGENTS.md）。
- Task 12 依赖 Task 1-11；Task 13 [V] 依赖 Task 1-12。

# Subagent 执行台账

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 失败回退点 | 状态 |
|---------|-------|--------------|---------|----------------|---------|-----------|------|
| S0/Task-13 [V] | — | GN-004 | S0 T3 交付前审查结论 | 缺失（Task 工具返回未见系统 `Agent ID:` 提示，按 rules-7 记当前不可判定） | `.trae/documents/`（审查报告：`20260805_S0_GN004_T3审查报告.md`） | Task 12 | 已完成（T3 警示放行→四项警示修复→人类批准→S0 闭合） |
| S0/Task-4/5/6 [P] | P1 | general_purpose_task（3 个并行子代理：数据契约/接口契约/配置契约） | 三层冻结契约（2 schema + 9 .pyi + 3 config） | 缺失（Task 工具返回未见系统 `Agent ID:` 提示，按 rules-7 记当前不可判定） | `public/` | Task 3 | 已完成 |
| S0/Task-8/9 [P] | P2 | general_purpose_task（2 个并行子代理：spec 模板 / AGENTS.md） | S阶段 spec 模板 + 根级 AGENTS.md | 缺失（Task 工具返回未见系统 `Agent ID:` 提示，按 rules-7 记当前不可判定） | `.trae/specs/` + 根目录 | Task 3 | 已完成 |
| S0/Task-11 | — | 主线程（非subagent） | 根级 README.md | 主线程（非subagent，无 agent id） | 根目录 | Task 9 | 已完成 |
