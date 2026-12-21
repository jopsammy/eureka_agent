# S0 筹备阶段——验收 checklist

> **修订记录 v2（2026-08-04）**：对齐第二轮预思考（六稿）与 Cherry 1.9.13 技术决策——参考源码边界为 `opencode/`（核）、`cherry-studio-v1.9/`（表现层基底，S1 约 240 行定向改造）、`vscode/`（工程环境技术参考）；U0 存根签名面向 `opencode serve` HTTP API 源码真实路径；provider 映射 endpointType 枚举对齐 1.9.13（`openai-response` 单数）；防漂移检查扩为七项；新增根级 README.md 验收项。
> **勾选记录（2026-08-05）**：GN-004 T3 交付前审查（结论：警示放行，强制验证 A/B/C/D 全部通过）后，全部验收项经实体证据核验并勾选。

## 工程边界

- [x] **工程根与资产边界冻结**：`d:\eureka_agent` 已定义为工程根；`public/`、`.trae/specs/`、`modules/`、`.trae/documents/`、根级 `AGENTS.md`、根级 `README.md`、根级 `current-note.md` 是 S0 自建资产落点
- [x] **参考资产边界明确**：`opencode/`（核参考，零改动）、`cherry-studio-v1.9/`（表现层基底参考，Cherry 1.9.13，S1 定向改造 ~240 行、本体零改动）、`vscode/`（工程环境技术参考，Node/Electron 版本对齐）均标记为不在 `modules/` 内、不在 S0-S5 自建修改范围；`工程预思考/`（第一轮 + 第二轮）标记为施工依据而非 runtime 产出目录

## 自建 runtime 目录拓扑与模块编排

- [x] **模块目录树就位**：`.trae/specs/工程目录拓扑.md` 存在；`modules/` 下每个 Unit（U0-U7 + U5'，资源边界声明层寄于 U3）映射到唯一 `模块N_中文名` 目录骨架；治理 agent 族（Geass/Homura/GN-004）按六稿 §3.2 定位为「带治理配置的 subagent 特例」，配置有专属子目录或配置位置
- [x] **模块所有权表可追溯**：每个模块标明职责、可写范围、输入/输出契约引用（指向 `public/`）、禁止依赖方向（只有 U0 碰核；U4/U5/U7 不直接碰核；各 Unit 单向写入 U1）
- [x] **模块依赖 DAG 与六稿一致**：主要边 U0→U2/U3/U5/U5'/U6，U2→U4/U5，U4→U3，U5→U3/U6，U3→U6，U7→U3，各 Unit 单向写入 U1（完整耦合图见六稿 §4.3）；与六稿 §4.3 Unit 耦合图一致
- [x] **分阶段启用表就位**：S1: U0/U1/U2骨架/U3骨架+资源边界声明层骨架+provider 映射器；S2: U2填肉/Homura（U6 信号骨架预留）；S3a: U4/U3实拦/Geass；S3b: U5/U5'；S4: U6真IDE（首次自建产出）；S5: U7
- [x] **模块所有权表操作化可验证**：所有权表行数≥9（覆盖 U0-U7 + U5'），每行含职责、可写范围、契约引用、禁止依赖四列
- [x] **模块级 AGENTS.md 生成策略已规划**：S0 只规划策略，不预写全部模块级文件；各模块级 AGENTS.md 在对应 S 阶段首次启用时由 s0301 生成
- [x] **参考源码隔离已明确**：`opencode/`、`cherry-studio-v1.9/`、`vscode/` 不进入 `modules/`；`opencode/` 只能由 U0 模块通过已定义外部边界引用；`cherry-studio-v1.9` 仅作为 S1 表现层定向改造参考基底（`SessionMessageService` registry 化 / `EurekaAgentService` / `BaseService` / `AgentService` 四处，禁止触碰 `CodeToolsService` spawn 路径）

## 阶段交付契约

- [x] **阶段交付契约完整**：`.trae/specs/S阶段缝接表.md` 存在，含 S1-S5 依赖 DAG、每阶段输入/产物/消费者/格式载体/验收责任/阻断与回退；S1 缝接项含 Cherry 1.9.13 表现层接入与 provider 映射器
- [x] **共享数据格式可追溯**：治理事件、checkpoint 信号、状态断面、三段交接、审查结论、EC-7 选项、资源边界、provider 映射均标明生产者/消费者/涉及阶段

## 全局契约

- [x] **数据契约冻结**：`public/schema/` 下两份 schema 已通过 JSON Schema 校验
  - [x] `governance_event_log.schema.json` 存在且通过 schema 校验
  - [x] `stage_seam_contract.schema.json` 存在且通过 schema 校验

- [x] **接口契约冻结**：`public/interface_stub/` 下 9 份 `.pyi` 存根全部就位，覆盖六稿 §4.2 的 Unit 对外接口，且通过 mypy/pyright 检查
  - [x] `U0_kernel_adapter.pyi` 签名使用 `opencode serve` HTTP API 源码真实路径（`GET /api/event` SSE、`POST /api/session` 与 `POST /api/session/:sessionID/prompt`、`POST /api/session/:sessionID/permission/:requestID/reply`、`POST /api/session/:sessionID/question/:requestID/reply`），不匹配 CLI spawn 或正文简写

- [x] **配置契约冻结**：`public/config_template/` 下三份配置 schema 已就位，默认值填充逻辑通过 JSON Schema 校验
  - [x] `resource_boundary_declaration.schema.json` 存在（wildcard、deny>ask>allow、内置三条、用户扩展位）
  - [x] `provider_mapping.schema.json` 存在，endpointType 枚举对齐 1.9.13 `CodeToolsService.ts` 实际取值（`anthropic` / `openai-response` 单数 / `openai-compatible`），描述的是字段映射关系，不是 spawn 命令参数
  - [x] `governance_mode_preset.schema.json` 存在

- [x] **契约版本化完整**：全部 14 份契约文件标注 `@version 1.0.0`，`public/schema/CHANGELOG.md` 记录初始版本

## 协作与交接锚点

- [x] **S 阶段 spec 模板就位**：`.trae/specs/S阶段_spec模板.md` 存在，含全部强制章节，且以 `.trae/specs/S阶段缝接表.md` 和 `.trae/specs/工程目录拓扑.md` 为输入契约的第一引用源

- [x] **根级 AGENTS.md 就位**：包含优先级声明、上下文保留声明、AC 通用约束（引用 `.trae/rules/` 为规则权威源，不复制全文）、工程专属约束；明确 `opencode serve` 是唯一核启动方式；`opencode/`、`cherry-studio-v1.9/`、`vscode/` 不在 `modules/` 内；引用 `.trae/specs/工程目录拓扑.md` 为模块目录与所有权真相源；Eukaryon runtime 治理逻辑由治理层代码承载，不在 AGENTS.md 中重复

- [x] **根级 README.md 就位**：列出 S0-S5 全阶段入口 + 关键文档索引（六稿 / S0引导文档 / 决策文档 / 三层契约）+ 快速启动指引；明确 `opencode serve` 是启动方式；CLI spawn 描述为已知歧路，不得出现

- [x] **S0 执行记录闭合**：`.trae/documents/S0_筹备记录.md` 含 YAML 元数据、四章必填内容、三段交接

## 架构防漂移（七项）

- [x] U0 `.pyi` 签名匹配 `opencode serve` HTTP API 源码真实路径（`/session`、`/event` SSE、`/session/:sessionID/permission/:requestID/reply`），不匹配 CLI spawn 或正文简写
- [x] `provider_mapping.schema.json` 是字段映射 schema（非 spawn 命令参数），endpointType 枚举与 1.9.13 `CodeToolsService.ts` 实际取值一致（`openai-response` 单数等）
- [x] Cherry 1.9.13 改造清单已在 S0 产出文档中固化（`SessionMessageService` registry 化 ~25 行 / `EurekaAgentService` ~200 行 / `BaseService` eureka 分支 ~20 行 / `AgentService` eureka type ~5 行），未触碰 `CodeToolsService` spawn 路径
- [x] 工程内未引入 `cherry-studio-v1.9/src/main/services/CodeToolsService.ts` 的 spawn 路径（`run()` L950 起），仅提取 `generateOpenCodeConfig`（L264 起）逻辑
- [x] `AGENTS.md` 与 `README.md` 明确 `opencode serve` 是唯一核启动方式，确认 `opencode/`、`cherry-studio-v1.9/`、`vscode/` 已排除在 `modules/` 外
- [x] S0 产出文档已明确：接入 Cherry 1.9.13 时须移除 `@anthropic-ai/claude-agent-sdk`（0.3.185）并收敛 `AgentStreamInterface.ts` 的类型引用（S1 强制动作，S0 不实际改 Cherry 源码）
- [x] `.trae/specs/工程目录拓扑.md` 的依赖 DAG 与六稿 §4.3 Unit 耦合图一致

## GN-004 审查

- [x] GN-004 T3 交付前审查已执行
- [x] 审查结论为"通过"或"警示放行且已处理"（结论：警示放行；四项警示已处理：current-note 更新 / checklist+Task7 勾选 / 台账回填 / U7.pyi 字段对齐）
- [x] U0 存根签名面向 `opencode serve` HTTP API 源码真实路径而非 CLI spawn 路径
- [x] 目录拓扑与六稿 §4.3 Unit 耦合图一致
- [x] Cherry 1.9.13 改造清单已在产出文档中固化
- [x] `provider_mapping.schema.json` endpointType 枚举对齐 1.9.13 源码
