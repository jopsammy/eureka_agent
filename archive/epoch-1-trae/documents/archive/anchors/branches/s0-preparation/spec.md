> **现行状态指针（2026-10-05 锚点对齐）**：本 spec 为历史已闭合/已转籍断面；**现行状态一律以 `current-note.md` 七字段 + 活跃支线路由表为准**，不得据本文件接续。见 `.trae/documents/20261005_模块0_锚点对齐与净化.md`。

# S0 筹备阶段——施工 spec

> **【闭合注记（2026-08-05）】**：S0 已闭合——GN-004 T3 交付前审查「警示放行」+ 四项警示已处理 + 人类批准（见 [tasks.md](file:///d:/eureka_agent/.trae/specs/s0-preparation/tasks.md) Task 13 与 [checklist.md](file:///d:/eureka_agent/.trae/specs/s0-preparation/checklist.md) §GN-004 审查）。本 spec 为**已闭合阶段**的施工规格，**非现行未闭合项**；其产出（契约/目录拓扑/缝接表/模板）已由后续阶段消费。

> **修订记录 v2（2026-08-04）**：对齐第二轮预思考（六稿）与 Cherry 1.9.13 技术决策——参考源码边界为 `opencode/`（核，零改动）、`cherry-studio-v1.9/`（表现层基底，S1 约 240 行定向改造）、`vscode/`（工程环境技术参考）；U0 存根签名面向 `opencode serve` HTTP API 源码真实路径；provider 映射 endpointType 枚举对齐 1.9.13（`openai-response` 单数）；防漂移检查扩为七项；新增根级 README.md 产出。

## Why

Eureka Agent 的六稿纲领（`最小可行形态计划（六稿）.md`）已将架构决策全部闭合——含 2026-08-04 的**表现层技术决策**（Cherry 1.9.13 为唯一基底，opencode desktop 降级为性能基准，Cherry 2.0 路径放弃），但缺少形式化的工程契约、阶段缝接定义和自建 runtime 目录拓扑。S0 是从纲领到可施工状态之间的唯一筹备步——产出四类锚定物：工程根与模块目录拓扑、阶段交付契约、全局契约、S 阶段 spec 模板。这四类产出之间存在顺序依赖（工程根 → 目录拓扑 → 阶段契约 → 全局契约），详见 [tasks.md](file:///d:/eureka_agent/.trae/specs/s0-preparation/tasks.md) 的依赖 DAG。完成后各 S 阶段可独立开 spec 并行施工。

## What Changes

- **新增** `public/schema/` 下 2 份数据契约 JSON Schema（治理事件日志 + 阶段缝接契约）
- **新增** `public/interface_stub/` 下 9 份 `.pyi` 接口存根
- **新增** `public/config_template/` 下 3 份配置契约 JSON Schema（资源边界声明 + provider 映射 + 档位配置）
- **新增** `.trae/specs/S阶段_spec模板.md`——后续 S1-S5 的 spec 统一模板
- **新增** `.trae/specs/S阶段缝接表.md`——S1-S5 阶段交付契约与依赖 DAG
- **新增** `.trae/specs/工程目录拓扑.md`——自建 runtime 模块树、模块所有权表、依赖 DAG 与分阶段启用表
- **新增** `AGENTS.md`——工程协作规则入口（不承担 Eukaryon runtime 治理）
- **新增** `README.md`——独立仓用户向入口锚点（S0-S5 阶段入口 + 文档索引 + 快速启动）
- **新增** `.trae/documents/S0_筹备记录.md`——S0 执行过程留痕
- **新增** `public/schema/CHANGELOG.md`——契约版本记录

## Impact

- Affected specs: 无（S0 是首个 spec）
- Affected code: 无代码产出，仅契约文件（schema / .pyi / config template）和工程规则/阶段交付文档
- 工程根目录：`d:\eureka_agent`；S0 自建资产写在根目录的 `public/`、`.trae/specs/`、`.trae/documents/`、根级 `AGENTS.md`、根级 `README.md`、根级 `current-note.md` 和 `modules/` 下的模块骨架目录
- 参考资产：
  - `d:\eureka_agent\opencode\`——**核参考源码**（session 引擎、事件溯源、permission、question、provider、ACP、LSP），零改动，仅由 U0 经 `opencode serve` HTTP API 引用
  - `d:\eureka_agent\cherry-studio-v1.9\`——**表现层基底参考源码**（Cherry 1.9.13），S1 表现层接入做定向改造 \~240 行（`SessionMessageService` registry 化 \~25 行 + `EurekaAgentService` \~200 行 + `BaseService` eureka 分支 \~20 行 + `AgentService` eureka type \~5 行），本体零改动，排除在 `modules/` 之外
  - `d:\eureka_agent\vscode\`——**工程环境技术参考**（Node/Electron 版本对齐，决策文档 §4.2），零改动，不进 `modules/`
  - `d:\eureka_agent\工程预思考\`（第一轮 + 第二轮）——施工依据，不属于 Eukaryon 自建 runtime
- **S0 完工后目录总览**（`[已有]` = S0 前已存在，`[S0]` = S0 产出，`[S1+]` = S0 仅建骨架、后续阶段填肉；所有路径相对于工程根 `d:\eureka_agent\`）：
  ```
  d:\eureka_agent/                          # 工程根目录
  │
  ├── 📄 AGENTS.md                          # [S0] 工程协作规则入口
  ├── 📄 README.md                          # [S0] 用户向入口锚点
  ├── 📄 current-note.md                    # [S0] 跨断面状态传递锚点
  │
  ├── 📁 public/                            # [S0] 全局契约（只读真相源）
  │   ├── schema/                           #   [S0] 数据契约 JSON Schema（2 份）
  │   ├── interface_stub/                   #   [S0] 接口契约 .pyi 存根（9 份）
  │   └── config_template/                  #   [S0] 配置契约 JSON Schema（3 份）
  │
  ├── 📁 modules/                           # [S0 骨架] 自建 runtime 模块（空目录+.gitkeep）
  │   ├── 模块0_核适配层/                   #   [S1+] U0 对应，S1 起填肉
  │   ├── 模块1_治理事件日志/               #   [S1+] U1
  │   └── ...                               #   U2-U7 + U5'，共 9 模块 + 治理 agent 配置位
  │
  ├── 📁 opencode/                          # [已有·参考] 核源码，零改动
  │   └── packages/protocol/src/groups/     #   serve HTTP API 端点定义源
  │
  ├── 📁 cherry-studio-v1.9/                # [已有·参考] 表现层基底（1.9.13）
  │   └── src/main/services/agents/         #   S1 定向改造 ~240 行，仅四处接入点
  │
  ├── 📁 vscode/                            # [已有·参考] 工程环境技术参考
  │
  ├── 📁 工程预思考/                         # [已有·依据] 施工依据，非 runtime 产出
  │   ├── 第一轮预思考文档/
  │   └── （第二轮）预思考文档/
  │
  ├── 📁 理论基础/                           # [已有·依据] 三篇核心论文
  │
  └── 📁 .trae/                             # [已有] TRAE 管控
      ├── rules/                            #   AC 范式规则
      ├── skills/                           #   AC 范式技能
      ├── specs/                            #   [S0 在此新增] 阶段 spec 与工程拓扑
      │   ├── s0-preparation/               #     [已有] S0 spec 三件套
      │   ├── S阶段_spec模板.md              #     [S0] S1-S5 spec 统一模板
      │   ├── S阶段缝接表.md                 #     [S0] 阶段交付契约与依赖 DAG
      │   └── 工程目录拓扑.md                #     [S0] 自建 runtime 模块树
      └── documents/                        #   [已有] 变更留痕 + [S0] S0_筹备记录
  ```
  **关键物理关系**：自建目录（`modules/`、`public/`）与参考仓（`opencode/`、`cherry-studio-v1.9/`、`vscode/`）是工程根下的**平级目录**。自建代码不嵌入任何参考仓，参考仓的整体文件树不受 S0-S5 改动（`cherry-studio-v1.9` 的 S1 改造仅触及上述四处接入点，其余文件原样保留）。
- 上游依据：
  - `工程预思考/（第二轮）预思考文档/`——最小可行形态计划（六稿）、S0引导文档、工程前刺探推演、治理行为清册与工程映射
  - `.trae/documents/20260804_工程预思考_Cherry架构深度刺探与Eureka路径评估.md`——表现层技术决策
  - `理论基础/` 下三篇核心论文（正式标题，.tex 源文件路径；不得替换）：
    - 《从黑圣杯到令咒系统：长程实践的离散本质与Agent治理边界》
      .tex 源 → `d:\eureka_agent\理论基础\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\`
    - 《面向长程实践的锚点与契约：AC范式V6技术报告（TRAE特调）》
      .tex 源 → `d:\eureka_agent\理论基础\AC技术报告\CN\`
    - 《长程实践：超越单次能力的结构下限》
      .tex 源 → `d:\eureka_agent\理论基础\长程实践：超越单次能力的结构下限\CN\`
- 下游消费：S1-S5 各阶段 spec 以 `.trae/specs/S阶段缝接表.md`、`.trae/specs/工程目录拓扑.md` 和 `public/` 冻结契约为输入契约
- **术语约定**：本文档中的「冻结」指变更必须走 s0601 正式流程（经 GN-004 审查与人类批准），不意为永远不可修改。冻结后的契约仍可变更，但必须经过正式流程，不得直接编辑。

## ADDED Requirements

### Requirement: 工程根与资产边界冻结

系统 SHALL 冻结 Eureka Agent 的实际工程根目录、参考资产边界与自建资产落盘规则，防止 S1 起将参考源码或预思考材料误当作自建 runtime 修改目标。

#### Scenario: 工程边界明确

- **GIVEN** 当前工作区为 `d:\eureka_agent`
- **WHEN** S0 定义工程资产边界
- **THEN** 明确 `d:\eureka_agent` 是工程根；`opencode/` 是核参考源码（零改动）、`cherry-studio-v1.9/` 是表现层基底参考源码（1.9.13，S1 有 \~240 行定向改造点、本体零改动）、`vscode/` 是工程环境技术参考（Node/Electron 版本对齐），三者均不在 `modules/` 内；`工程预思考/` 是施工依据；S0 自建资产只写入根级 `public/`、`.trae/specs/`、`.trae/documents/`、`AGENTS.md`、`README.md` 与 `modules/` 下的模块骨架

### Requirement: 自建 runtime 目录拓扑与模块编排冻结

系统 SHALL 在 `.trae/specs/工程目录拓扑.md` 冻结 Eukaryon 自建 runtime 的模块目录树、模块所有权表、模块依赖 DAG 和分阶段启用表。模块划分依据来自六稿 §4.2 的 Unit 定义和 §4.4 的治理行为→Unit 映射，不新增架构决策。

#### Scenario: 模块目录树映射 Unit 定义

- **GIVEN** 六稿 §4.2 定义了 U0-U7 + U5' 共 9 个 Unit（资源治理边界声明层寄于 U3，非独立接口 Unit）
- **WHEN** S0 冻结目录拓扑
- **THEN** `.trae/specs/工程目录拓扑.md` 定义 `modules/` 下的模块目录树，每个模块按 `模块N_中文名` 命名，每个 Unit 映射到唯一模块目录；治理 agent 族（Geass/Homura/GN-004）按六稿 §3.2 定位为「带治理配置的 subagent 特例」（独立 `AgentConfig.permissions` + `tools`，非三套代码），配置与提示词设专属子目录或配置位置

#### Scenario: 模块所有权表可追溯

- **GIVEN** 六稿 §4.4 定义了 24 条治理行为→Unit 映射
- **WHEN** S0 冻结模块所有权表
- **THEN** 每个模块目录标明：职责、可写范围、输入/输出契约引用（指向 `public/` 对应文件）、禁止依赖方向（如 U4/U5/U7 不直接碰核、只有 U0 碰核）

#### Scenario: 模块依赖 DAG 与分阶段启用

- **GIVEN** 六稿 §4.3 定义了 Unit 耦合图，§7 定义了 S1-S5 各阶段首次启用 Unit
- **WHEN** S0 冻结依赖 DAG 与启用表
- **THEN** 拓扑文件包含模块间依赖方向（U0→U2/U3/U5/U5'/U6；U2→U4/U5；U4→U3；U5→U3/U6；U3→U6；U7→U3；各 Unit 虚线留痕单向写入 U1），且标注每个模块在哪个 S 阶段首次启用（S1: U0/U1/U2骨架/U3骨架+资源边界声明层骨架+provider 映射器；S2: U2填肉/Homura/U6 信号骨架；S3a: U4/U3实拦/Geass；S3b: U5/U5'；S4: U6真IDE；S5: U7）

#### Scenario: 参考源码隔离与模块级 AGENTS.md 策略

- **GIVEN** `opencode/`、`cherry-studio-v1.9/`、`vscode/` 是参考源码/技术参考，rules-4 §三 要求模块级 AGENTS.md 绑定单个模块边界
- **WHEN** S0 冻结目录拓扑
- **THEN** 拓扑文件明确三者不进入 `modules/`；`cherry-studio-v1.9` 是 S1 表现层改造的参考基底（仅 `SessionMessageService` registry 化、`EurekaAgentService`、`BaseService`、`AgentService` 四处定向改造，禁止触碰 `CodeToolsService` spawn 路径）；`opencode/` 只能由 U0 模块通过已定义的外部边界引用；拓扑文件规划各模块级 `AGENTS.md` 的生成时机（S0 只规划策略，不预写全部模块级文件——模块级 AGENTS.md 在对应 S 阶段模块首次启用时由 s0301 生成）

### Requirement: 阶段交付契约冻结

系统 SHALL 在 `.trae/specs/S阶段缝接表.md` 提供集中、可验收的阶段交付契约。从六稿 §7 各节提取 S1-S5 每个阶段的上游输入、交付产物、下游消费者、格式载体、验收责任和上游不可用时的阻断/回退路径，使后续 spec 可以据此定义"我接收什么、我交付什么、何时不得继续"。

#### Scenario: 缝接表完整覆盖

- **GIVEN** 六稿 §7 定义了 S1-S5 五个阶段（含 Cherry 1.9.13 表现层接入与 provider 映射器在 S1 的工程步）
- **WHEN** S0 执行步 1 冻结阶段交付契约
- **THEN** 每个阶段的上游输入和下游产出可逐条对号；每条缝接项标明生产阶段、消费阶段、形式化载体、验收责任、阻断与回退；跨阶段共享数据格式（治理事件日志条目、checkpoint 信号、状态断面查询结果、三段交接结构、GN-004 审查结论、EC-7 请示结构化选项、资源边界声明条目、provider 映射配置）均已列出生产者/消费者/涉及阶段

### Requirement: 数据契约冻结

系统 SHALL 在 `public/schema/` 下提供形式化的 JSON Schema（draft-07+），定义治理事件日志和阶段缝接契约的数据格式。每份 schema 包含 `@version` 语义版本号。

#### Scenario: 治理事件日志 schema 可用

- **GIVEN** 六稿 §7.1 M1 步定义了五类事件类型
- **WHEN** 执行 s0201 数据契约形式化
- **THEN** `governance_event_log.schema.json` 定义 `event_type`（`permission_裁决 | 状态_标注 | 审查_结论 | 档位_切换 | 契约_违规`）、`checkpoint_ref`、`decision`、`rationale`、`source`（`人类裁决 | 规则引擎 | GN-004 | 系统自动`）、`closure_status`（`已闭合 | 未闭合 | 当前不可判定`）、`id`、`timestamp`（ISO 8601）

#### Scenario: 阶段缝接契约 schema 可用

- **GIVEN** 跨阶段共享数据格式已识别
- **WHEN** 执行 s0201 数据契约形式化
- **THEN** `stage_seam_contract.schema.json` 定义 checkpoint 信号、状态断面查询结果、GN-004 审查结论（三态）、EC-7 请示结构化选项、三段交接结构 五种数据格式

### Requirement: 接口契约冻结

系统 SHALL 在 `public/interface_stub/` 下提供 9 份 `.pyi` 存根文件，每份只声明对外接口签名（方法名、参数类型、返回值类型、异常），零实现。签名覆盖六稿 §4.2 定义的全部 Unit 对外接口。每份 `.pyi` 标注 `@version`。

#### Scenario: 全部 9 份接口存根就位

- **GIVEN** 六稿 §4.2 定义了 U0-U7 + U5' 共 9 个 Unit 的对外接口
- **WHEN** 执行 s0201 接口契约形式化
- **THEN** `U0_kernel_adapter.pyi` 至 `U7_mode_configurator.pyi`（含 `U5p_subagent_governance.pyi`）全部就位，签名使用目标语言的类型系统，含异常声明

#### Scenario: U0 签名面向 `opencode serve` HTTP API 而非 CLI spawn

- **GIVEN** 架构防漂移清单（第二轮 S0引导文档 §2.5.3/§2.5.5）已定义正确接入方式
- **WHEN** U0 存根签名被审查
- **THEN** 签名使用 `opencode serve` HTTP API 的源码真实路径（`GET/POST /api/session`、`POST /api/session/:sessionID/prompt`、`GET /api/event` SSE、`POST /api/session/:sessionID/permission/:requestID/reply`、`POST /api/session/:sessionID/question/:requestID/reply`），源码锚点 `opencode/packages/protocol/src/groups/`；CLI spawn 路径为已知歧路，不得以 `opencode` CLI 替代 `opencode serve` HTTP API

### Requirement: 配置契约冻结

系统 SHALL 在 `public/config_template/` 下提供 3 份配置 JSON Schema，定义资源治理边界声明 DSL、provider 映射契约、治理档位配置契约的结构。每份 schema 包含默认值。

#### Scenario: 资源边界声明 DSL schema 可用

- **GIVEN** 六稿 §5.2 定义了 `{agent, action, resource, effect}` 声明格式
- **WHEN** 执行 s0201 配置契约形式化
- **THEN** `resource_boundary_declaration.schema.json` 支持 wildcard 匹配、`deny > ask > allow` 优先级、内置长程三条（public→Geass、锚点→Homura、GN-004 产出隔离）、用户扩展位

#### Scenario: provider 映射 schema 可用

- **GIVEN** 六稿 §5.3 定义了 provider 透传+一键映射需求；1.9.13 源码 `cherry-studio-v1.9/src/main/services/CodeToolsService.ts` 的 `generateOpenCodeConfig`（L264 起）为映射实现参考
- **WHEN** 执行 s0201 配置契约形式化
- **THEN** `provider_mapping.schema.json` 定义为字段映射 schema（源格式→目标格式），endpointType 枚举对齐 1.9.13 源码实际取值：`anthropic` / `openai-response`（单数，不带 s）/ `openai-compatible`（对应 npm 包 `@ai-sdk/anthropic` / `@ai-sdk/openai` / `@ai-sdk/openai-compatible`）；此 schema 描述的是数据映射关系，spawn 命令参数路径为已知歧路

#### Scenario: 档位配置 schema 可用

- **GIVEN** 六稿 §7.6 S5 定义了常规/狂奔档位切换
- **WHEN** 执行 s0201 配置契约形式化
- **THEN** `governance_mode_preset.schema.json` 定义常规档（全量 EC-7 + 默认 ask）和狂奔档（全 allow + EC-7 关闭 + 自主续跑 + 审查庭在岗）的 ruleset preset 结构

### Requirement: S 阶段 spec 模板就位

系统 SHALL 在 `.trae/specs/` 下提供一份统一的 S 阶段 spec 模板文件，后续每个 S 阶段（S1-S5）独立开 spec 时复制使用，确保输出格式一致、下游可消费。

#### Scenario: 模板包含全部强制章节

- **GIVEN** 第二轮 S0引导文档 §步3 定义了 spec 模板结构
- **WHEN** 模板文件写入
- **THEN** 模板包含：元数据、输入契约、输出契约、内部子步骤、验收、Agent 执行要点、风险与降级、GN-004 审查记录、交接状态

### Requirement: 根级 AGENTS.md 就位

系统 SHALL 在工程根目录提供 `AGENTS.md`，作为后续协同执行的工程规则入口。它承接工程结构、资产边界、契约变更路径、阶段交付与验证规则。Eukaryon runtime 的运行时治理逻辑由治理层代码承载，不在 AGENTS.md 中重复。

#### Scenario: 工程协作规则可执行

- **GIVEN** 工程根与资产边界、S0 契约与阶段交付规则已明确
- **WHEN** 根级 `AGENTS.md` 写入
- **THEN** 文件包含优先级声明、上下文保留声明、AC 通用约束、工程专属约束；AC 通用约束引用 `.trae/rules/` 作为规则权威来源（不复制已有规则全文）；明确 `opencode/`、`cherry-studio-v1.9/`、`vscode/` 不在 S0-S5 自建修改范围（`cherry-studio-v1.9` 仅作为 S1 表现层定向改造参考基底），`工程预思考/` 仅作依据；明确 `public/` 契约变更走 s0601；引用 `.trae/specs/S阶段缝接表.md` 作为阶段交付真相源、`.trae/specs/工程目录拓扑.md` 作为模块目录与所有权真相源；明确 `opencode serve` 是唯一核启动方式

### Requirement: 根级 README.md 就位

系统 SHALL 在工程根目录提供 `README.md`，作为独立仓用户向入口锚点，列出 S0-S5 全阶段入口、关键文档索引与快速启动指引。

#### Scenario: 用户向入口可导航

- **GIVEN** S0 闭合判据要求 README 就位（第二轮 S0引导文档 §三）
- **WHEN** 根级 `README.md` 写入
- **THEN** 文件列出 S0-S5 全阶段入口 + 关键文档索引（六稿 / S0引导文档 / 决策文档 / 三层契约）+ 快速启动指引，明确 `opencode serve` 是启动方式；CLI spawn 描述为已知歧路，不得出现

### Requirement: S0 执行记录闭合

系统 SHALL 在 `.trae/documents/S0_筹备记录.md` 中记录 S0 执行全过程，按 rules-6 模板填写元数据和必填章节，闭合时写入三段交接。

#### Scenario: S0 执行记录完整

- **GIVEN** rules-6 定义了变更追踪文档模板
- **WHEN** S0 闭合
- **THEN** 记录包含 YAML 元数据、四章必填内容（问题分析/修复方案/实现步骤/预期效果）、三段交接（工程过程/交接状态/最终结果）

### Requirement: 架构防漂移检查通过

系统 SHALL 在 S0 闭合前执行七项架构防漂移检查，确保产出物没有引入已知歧路且目录拓扑与六稿一致。

#### Scenario: 七项防漂移检查全部通过

- **GIVEN** 第二轮 S0引导文档 §2.5.5 定义了六项检查，另有"目录拓扑 DAG 与六稿 §4.3 一致"为强化项
- **WHEN** S0 闭合前
- **THEN** 确认下列七项（逐项，原文未改）：
  - ① U0 存根签名匹配 `opencode serve` HTTP API 源码真实路径（`/session`、`/event` SSE、`/session/:sessionID/permission/:requestID/reply`），不匹配 CLI spawn 或正文简写
  - ② `provider_mapping.schema.json` 是字段映射 schema（非 spawn 参数），endpointType 枚举与 1.9.13 `CodeToolsService.ts` 实际取值一致（`openai-response` 单数等）
  - ③ Cherry 1.9.13 改造清单已在 S0 产出文档中固化（`SessionMessageService` registry 化 \~25 行、`EurekaAgentService` \~200 行、`BaseService` eureka 分支 \~20 行、`AgentService` eureka type \~5 行），未触碰 `CodeToolsService` spawn 路径
  - ④ 工程内未引入 `cherry-studio-v1.9/src/main/services/CodeToolsService.ts` 的 spawn 路径（`run()` L950 起），仅提取 `generateOpenCodeConfig`（L264 起）逻辑
  - ⑤ `AGENTS.md` 与 `README.md` 明确 `opencode serve` 是唯一核启动方式，确认 `opencode/`、`cherry-studio-v1.9/`、`vscode/` 已排除在 `modules/` 外
  - ⑥ S0 产出文档已明确：接入 Cherry 1.9.13 时须移除 `@anthropic-ai/claude-agent-sdk`（0.3.185）并收敛 `AgentStreamInterface.ts` 的类型引用（S1 强制动作，S0 不实际改 Cherry 源码）
  - ⑦ `.trae/specs/工程目录拓扑.md` 的模块依赖 DAG 与六稿 §4.3 Unit 耦合图一致

### Requirement: 契约版本化

系统 SHALL 对每个契约文件标注 `@version`（MAJOR.MINOR.PATCH），并在 `public/schema/CHANGELOG.md` 记录变更。

#### Scenario: 契约版本号可追溯

- **GIVEN** rules-3 §六 定义了契约版本化规则
- **WHEN** 契约文件产出
- **THEN** 每个 schema/.pyi/config 文件头部含 `@version` 标注，CHANGELOG.md 记录初始版本

### Requirement: GN-004 T3 交付前审查

系统 SHALL 在 S0 全部产出就位后，拉起 GN-004 做 T3 交付前审查，验证契约无内部矛盾、缝接表与六稿自洽、目录拓扑与 Unit 耦合图一致、U0 存根签名面向正确 API 路径、Cherry 1.9.13 改造清单与 provider 枚举对齐源码。

#### Scenario: GN-004 审查通过后 S0 闭合

- **GIVEN** S0 全部闭合判据已满足（含 README 就位）
- **WHEN** GN-004 T3 审查执行
- **THEN** 审查结论为"通过"或"警示放行且已处理"后，S0 闭合；GN-004 须额外验证：U0 存根签名面向 `opencode serve` HTTP API 源码真实路径、目录拓扑与六稿 §4.3 一致、Cherry 1.9.13 改造清单已在产出文档中固化、`provider_mapping.schema.json` endpointType 枚举对齐 1.9.13 源码

