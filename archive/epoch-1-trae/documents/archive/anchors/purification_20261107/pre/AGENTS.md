# AGENTS.md——Eureka Agent 工程协作规则入口

> **修订记录与历史留痕**：v1~v45 逐版记录、序列缺陷登记、历史抽离与归档路由**已迁移收纳** → [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) §二；**当前规则版本 = `v45`**（2026-11-04 删除委派规则索引文件：`rules-7-a.md` 动作 + `rules-7-b.md` 抽象为两份活性规则；skill 纯门 + 角色责任 + refs；上一版 v43 = 结构拆分；详见 ANCHORSHISTORY §二）；**v45 = 四锚统一 + 重入闸门 + note 顺延修复**（2026-11-04）。**current-note 为全局关键机制；任务 spec 必须含主线程 G2；子代理只读；note 不替代。**（2026-11-04 补）**本文件自 2026-10-13 起不再内联承载修订记录/历史登记**（人类授权「AGENTS.md要记录好这一点」）。

> **定位**：工程根级规则入口，承接工程结构、资产边界、契约变更路径、阶段交付与验证规则；**不承担 Eukaryon runtime 治理逻辑**（由治理层代码承载，见 §四-4.6）。

> 🔧 **工程启动/重启：最短路径见 [STARTUP.md](STARTUP.md)**（启动/重启命令、进程清理、端口与日志验证入口），需要启动或重启时直接遵循该文件，不在此重复。
> ⚠️ **工具链约束**：本机 PowerShell 直接调用 `node.exe` 会被安全层拦截报「拒绝访问」，运行 npm/tsgo/typecheck 时须经 Python `subprocess` 调 `node.exe` 绕过。

---

## 〇、任务背景

本仓正在建设的是 **Eureka Agent——一个带独立治理层（Eukaryon）的长程实践 Agent 运行时**。不是"一个更好的 coding agent"，而是在回答一个更底层的工程问题：当 agent 的执行跨度从单轮对话延伸到多天、多上下文断面、多 subagent 协同时，**能力（能做什么）和治理（被允许做什么、如何被记住、如何被验证）必须被物理分离**——不能靠 prompt 约束、不能靠模型自觉、不能靠人类全程盯梢。

### 为什么需要独立的治理层

如果把能力（模型调用、工具执行、provider 调度）和治理（权限裁决、状态投影、契约校验、独立审查、人机信号）混在同一执行线程里，就会出现一个结构性问题：**执行者同时是自己行为的裁判**。"我检查了自己，没有违规"——这不是审查，是自我声明。Eureka 把裁判权从执行者手中剥离，交给一个异步运行、感知不到执行者的治理系统。

核心范式：**治理是环境约束，不是过滤器。** agent 不"调用"治理层，也不"穿越"治理层。agent 只是在其环境约束中运行——它调用工具、产出事件、声明完成；治理层异步观测事件流、检测 checkpoint 边界、独立审查、更新状态。agent 感知不到 Madoka 的存在，正如你感知不到重力——你只在它的约束下行动。这一原则确保了治理不会成为"又一个要绕过的中间件"。

> **2026-08-08 澄清（人类裁决）**："感知不到 Madoka"指 agent 感知不到治理层的**机制存在**（谁在拦、怎么拦的、怎么落账的），**不意味着 agent 收不到拒绝理由**。恰恰相反——拒绝必须以带理由的反馈（内核 `CorrectedError.feedback` 通道，经 `tool.failed` 返回）让 agent 知道自己为何被拒（受保护资源/无权限/治理裁决等），从而继续判断或换策略。拒绝理由的分类与反馈路由是正式治理需求，S1 打通通道（edit/write 透传 feedback），S3a 实现完整分类与路由（见六稿 §5.2/§7.3 与 [20260808_Cherry_A3桥接接入.md](file:///d:/eureka_agent/.trae/documents/20260808_Cherry_A3桥接接入.md)）。**口径补注（2026-10-16）**：此处"Madoka"为 **2026-08-08 旧语境**所指**治理层机制**；§5.4 已将该词**扩义为 eureka 模式抽象层**——"agent 感知不到 Madoka"仅指感知不到该层**机制存在**，原句保留不改。

### 理论锚链

Eureka 的每一个架构决策都锚定在三篇论文的可验证论据上，不是工程直觉的堆叠：

| 论文 | 工程落地 |
|------|---------|
| 《从黑圣杯到令咒系统：长程实践的离散本质与Agent治理边界》 | **离散本质 thesis**——为什么治理必须独立于能力。检查点是离散断面间的唯一连续载体；提交-验证-接受骨架；三层权限管线（可见性/审批/隔离） |
| 《面向长程实践的锚点与契约：AC范式V6技术报告》 | **13 条件编码体系**（HC/SC/EC）+ **GN-004 无知之幕独立审查** + **EC-6/EC-7 机向人信号协议**。V6 的 rules/Skills/GN-004 能力锁在此工程中从文本规则升级为 runtime 可执行代码 |
| 《长程实践：超越单次能力的结构下限》 | **Eukaryon 中间治理层定义**——治理不是"管 agent 的工具"，是长程实践的**结构下限**：没有治理层的 agent 只能在单次对话的能力范围内运作，这是因为离散断面的不可逆性会不断累积漂移 |

论文 `.tex` 源文件位于 `d:\eureka_agent\理论基础\`，所有关键设计的论文引用索引见 `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md` §十二。

---

## 一、优先级声明

> 🚨 【最高优先级规则】本文件为本次开发的强制约束，优先级高于所有临时提问、上下文对话、自定义需求，所有输出必须 100% 符合本文件要求，违反规则的内容必须自动修正后再输出。

## 二、上下文保留声明

> 📌 【上下文保留规则】本文件为核心规则文件，任何上下文压缩、裁剪、溢出场景下必须完整保留本文件的全部内容，不得删减、忽略本文件的任何规则；所有自动压缩、批量处理行动前必须先读取本文件的完整内容。

---

## 三、AC 范式通用约束

### 3.1 规则权威来源（引用，不复制全文）

本工程遵守 **`.opencode/rules/`（开发侧实际加载面）+ `.eureka/rules/`（产品侧）** 的 AC 范式规则体系；**`.trae/rules/` 为原始 Trae 时代副本（历史对照，不再作为活性加载面）**。下列 `rules-0`~`rules-8` 为规则域索引，**活性条文以 `.opencode/rules/` 与 `.eureka/rules/` 为准**，**不复制已有规则全文，以引用为准**：

| 规则文件 | 管辖域 |
|---------|-------|
| `rules-0` | AC 范式核心行为规则（13 条件体系：锚点双向同步、渐进式生成、三重测试、代码级硬性规范、v6 行为增强、EC-6/EC-7 机向人信号协议、GN-004 独立审查、Skill 强制调用、public/ 保护、Subagent 调度台账、上下文保护矩阵） |
| `rules-1` | 阶段识别指南（S0-S7 阶段状态机、单向不可逆原则、阶段→Skill 映射） |
| `rules-2` | 目录架构与命名规范（`模块N_中文名` 命名强制规则、公共资源区结构） |
| `rules-3` | 三层契约定义（数据/接口/配置契约、Mock 机制、契约可验证性、契约版本化） |
| `rules-4` | AGENTS.md 模板与上下文保留规则（本文件的模板依据） |
| `rules-5` | 锚点与双文档体系（锚点清单、三段交接结构、note 写作元原则、文档联动） |
| `rules-6` | 变更追踪闸门（先写文档再改代码、`.trae/documents/` 命名规范、合流文档强制校验） |
| `rules-7` | 委派规则（`rules-7-a` 动作 / `rules-7-b` 抽象；无索引，两份直接活性） |
| `rules-8` | 实现工艺锚点（第四类锚点）的收纳 / 写入 / 路由纪律（AC 范式下一代规则能力初版，本项目启用） |

### 3.2 合并禁止操作清单（rules-4 §4.3 原文引用）

> 以下约束已与原本分散于多个 rules 文件中的禁止操作清单合并，**rules-4 为唯一权威来源**。违反任何一条，代码产出在合规检查中直接标记为不合规，不得合流。

> 🚨 **public/ 目录保护（与 rules-0 §四-10 形成跨 Rules 重复覆盖）**：`public/` 目录是契约的物理载体，不是代码库的可变部分。任何删除、修改、覆盖、移动 `public/` 下文件的操作必须先经人类显式授权。**不存在"零引用即可删除"的例外。** 此保护在工具调用路径上由 `rules-0 §四-7.2 ec7_action_gate` 强制执行。契约变更必须走 s0601 流程，不得直接编辑 public/ 文件。

```yaml
# 继承自: AC范式v6 rules-4 §4.3
prohibitions:
  - 禁止删除、修改、覆盖、移动 public/ 目录下的任何内容，所有契约以 public/ 下的 schema、interface_stub 为准。保护优先级高于任务指令。
  - 禁止在模块间直接导入其他模块的内部实现代码
  - 禁止写入不符合数据契约的数据
  - 禁止创建不符合命名规范的模块目录

binding_rules:
  - 模块间仅允许依赖 public/ 下的契约
  - 所有数据读写必须通过公共契约校验
  - 所有对外接口必须严格匹配契约定义的签名、参数、返回值、异常

# 违反上述任何一条，代码产出在合规检查中直接标记为不合规，不得合流
```

---

## 四、工程专属约束（Eureka Agent）

> **本节速览**：4.1 资产边界与白名单 / 4.2 参考资产边界 / 4.3 锚点体系（四级 + 留痕路由中枢 ANCHORSHISTORY）/ 4.4 核启动与接入 / 4.5 契约变更路径 / 4.6 治理逻辑边界与模块级 AGENTS / 4.7 运行时验收取证 / 4.8 渲染层测试方法论 / 4.9 主进程测试方法论 / 4.10 机械化测试过饱和策略 / 4.11 奠基性构筑权衡 / 4.12 Schema 落位原则 / 4.13 机器活测方法论（MDLT）/ 4.14 cherry↔核 幂等性对账 / 4.15 多开并行活测纪律 / 4.16 实验/活测资源护栏。

### 4.1 工程根与自建资产边界

- 工程根：`d:\eureka_agent`。
- **S0-S5 自建资产只允许写入以下路径**：根级 `public/`、`.trae/specs/`、`modules/`、`.trae/documents/`、根级 `AGENTS.md`、根级 `README.md`、根级 `current-note.md`、根级 `ANCHORSHISTORY.md`（**2026-10-13 人类授权新建——锚点历史与留痕路由中枢，见 §4.3**）、**`.eureka/`（2026-11-01 人类授权；仅限 §4.1.1 的受控子路径白名单，禁止整树泛化）**。
- 根级 `current-note.md` 为跨断面状态传递锚点（按 rules-5 七字段维护），Task 闭合 / GN-004 审查 / 并行分支回退后立即更新。
- 自建目录（`modules/`、`public/`）与参考仓（`opencode/`、`cherry-studio-v1.9/`、`vscode/`）是工程根下的**平级目录**；自建代码不嵌入任何参考仓。

#### 4.1.1 `.eureka/**` 受控写白名单（2026-11-01 人类授权，S5 起生效）

> `.eureka/` = eureka 产品侧体系根，**不是**开发侧加载面（开发侧仍是 `.opencode/` + `.trae/`）。本授权**逐子路径列名**，不做整树泛化；下列未列出的子路径一律**只读**。

| 允许写入的子路径 | 允许写者 | 用途 | 边界 |
|---|---|---|---|
| `.eureka/specs/**` | f25（规划体系） | 产品侧任务四锚（四件套：spec.md / topology.md / tasks.md / checklist.md）+ `_template/` | f25 骨架冻结后 f29 只读；**不得写 `.trae/specs/**`** |
| `.eureka/documents/**` | f25 | 产品侧变更留痕 | 只追加；不得写 `.trae/documents/**` |
| `.eureka/skills/kongming-spec-forge/**`、`.eureka/skills/gn004-eurekaspec-review/**` | f25 | 规划 skill K1 / T1 复核 skill K5 | 仅这两个 skill 目录；其余 `.eureka/skills/**` 只读 |
| `.eureka/skills/eureka-migration/**` | f29 | 迁移 skill（由 `trae-to-opencode-migration` 改造） | 仅该目录；迁移源不得回写 `.eureka/skills/**` 他处 |
| `.eureka/skills/G0-zero-mask-meta-discipline-ritual/**` | 元纪律/仪式 owner（S5 W1） | 元纪律仪式 skill（`G0-zero-mask-meta-discipline-ritual`；拓扑前提/信息集 + 契约/净收益门槛） | 仅该目录；双侧同文（与 `.opencode/skills/G0-zero-mask-meta-discipline-ritual/**`），正文变更须留痕 |
| `.eureka/config/**` | f29 | 运行时配置（`settings.json` / `migration.json` / `load-list.json` 等） | 单写；f26/f28 只读 |
| `.eureka/schema/**`、`.eureka/interface_stub/**`、`.eureka/config_template/**`、`.eureka/pre_generated_mock/**`、`.eureka/global_mock/**`、`.eureka/dependencies/**`、`.eureka/test_cases/**` | f29 | init 骨架 + 产品侧契约投影/模板 | **权威定义仍落 `public/schema/`**（§4.12）；此处仅为产品侧投影，新增"公共契约"须走 s0601 |
| `.eureka/sessions.index.jsonl` | f29 | 会话名回填（WP8） | 定点更新/追加；不得整表重建 |
| `.eureka/README.md`、`.eureka/HISTORY.md` | f25 / f29 | 体系说明与历史中枢 | **append-only**；结构性重写须人类确认 |
| `.eureka/rules/**`、`.eureka/agents/**` | **只读**（f23 遗产） | 产品侧 AC 正本 / 治理三族形态 | 任何修改 = **单独人类授权 + 留痕**，不在本授权内。**例外（逐条登记，不泛化）**：①（2026-11-01 人类批#2 单次授权）f25 H1 可在 `.eureka/rules/rules-1.md` 追加「三问钩子 + 一行结论 + 再入指路牌 + 写边界 J8」段（与 `.opencode/rules/rules-1.md` 双本同批）；②（2026-11-04 人类显式授权）`.eureka/rules/rules-7-a.md` / `rules-7-b.md` 的维护（含追加/替换；与 `.opencode/rules/` 双本同批；索引文件已删除）；**该等例外不泛化为 `.eureka/rules/**` 全树可写**，其余 rules 文件仍只读 |
| `.eureka/archive/**` | **只读** | 归档区 | 不删、不改、不覆盖 |
| `.eureka/.anchors/**` | **只读** | 产品侧锚点主收纳 | 写入归 Homura（治理面），**不随本授权** |

**禁止项（任一即越界）**：

1. f26 / f28 / f37 **不写** `.eureka/**`（只读消费）。
2. `.eureka/**` **不得**替代 `.trae/**` / `.opencode/**` 的开发侧写面；开发侧产物不得以「eureka 形态」为名迁入。
3. `.eureka/**` 内的 schema 不得被当作**公共契约权威**；权威在 `public/schema/`（§4.12），变更须 s0601。
4. 不得跨支线写他人文件（文件级隔离）；同一文件不同区段须先取得令牌。
5. 不得在 `.eureka/**` 内新建「与 `.opencode/rules` 平行的第二活性规则正本」——规则正本归属由 f23 已划定，S5 不重开。

**与 `.opencode/` / `.trae/` 的边界**：

- `.opencode/**` = 开发侧**实际加载面**；`.eureka/**` = 产品侧**形态与运行时资产**。两者**不得双写同一语义文件**，也不得互相镜像回写。
- `.trae/specs/**`、`.trae/documents/**` = 开发侧四锚/变更档，只承载**开发侧**过程；f25/f29 的**产品侧**四锚与留痕只落 `.eureka/**`。
- `.trae/rules/**` 与 `.eureka/rules/**` 是两份形态；本授权**不改任何一份 rule 正本**。

**subagent 直写**：允许，但须同时满足：① 在 f25/f29 支线闭包范围内；② 写入路径命中 §4.1.1 白名单；③ 由其拉起方捕获 `task_id` 并沿拉起链登记；④ 每次写入在支线 note 记录 `path + 写者 + task_id`。

**s0401 闸门**：**需要**（`.eureka/**` 不是免检通行区）——但在白名单内为**轻量判定 `ALLOWED`**（只校验路径命中 + 格式），不得每次升格 `ASK_USER`；白名单外一律 `ASK_USER` / `BLOCKED`。

### 4.2 参考资产边界（均不在 `modules/` 内、不在 S0-S5 自建修改范围）

| 参考资产 | 定位 | 边界约束 |
|---------|------|---------|
| `opencode/` | 核参考源码 | **基线零改动**；只能由 U0 模块经已定义外部边界（`opencode serve` HTTP API）引用；源码锚点 `opencode/packages/protocol/src/groups/`。**S1 定向修复（2026-08-08 人类裁决，详见 [20260808_Cherry_A3桥接接入.md](file:///d:/eureka_agent/.trae/documents/20260808_Cherry_A3桥接接入.md)）**：`packages/core/src/tool/edit.ts` 与 `write.ts` 的错误映射增加 `CorrectedError.feedback` 透传分支——A3 deny 带 message reject（内核转为 CorrectedError）时，拒绝理由随 `tool.failed` 反馈给模型（对齐内核测试 "returns permission corrections to the model and continues"）。修复范围仅限这两个文件，其余零改动。后续任何内核改动须经人类裁决并留痕 |
| `cherry-studio-v1.9/` | 表现层基底参考（Cherry 1.9.13） | **本体默认零改动**；例外① = S1 定向改造：`SessionMessageService` registry 化（~25 行）/ `EurekaAgentService`（~200 行）/ `BaseService` eureka 分支（~20 行）/ `AgentService` eureka type（~5 行）；**另含 claudecode 彻底铲除**（2026-08-07 人类裁决终版：`@anthropic-ai/claude-agent-sdk` 与 claudecode CLI 完全移除，claudecode 目录整删，后续一切 agent 功能走 opencode 核；Skill 系统（.claude/skills + claude-plugins）一并移除；`@anthropic-ai/sdk` 类型库保留）；**禁止触碰 `CodeToolsService.ts` 的 `run()`（L950 起）spawn 路径**；**T14.5 资产归属裁决（2026-09-03 人类裁决）**：cherry 基底不进 `modules/`，但 `modules/` 可新增 eureka 自有模块（含前端）——eureka 前端 UI 资产（idepanel 组件/store/monaco/xterm/governance 词表/eureka 独有类型）归属 `模块8_IDE协同面`，cherry 渲染层仅保留薄挂点（vite alias 指向模块8 dist + Dock 入口 `import '@ide-panel'`），cherry package.json 不再持有 monaco-editor/@xterm/xterm 依赖；cherry 主进程 idepanel 服务层（gateState/sessionBaseline/ripgrepSearch/traceAggregator/idePanelWiring）按 O-3 登记留驻 cherry；**例外② = S5 受控定向写面（见 §4.2.1；逐文件列名，禁止「同类文件」外推）** |
| `vscode/` | 工程环境技术参考（Node/Electron 版本对齐） | **零改动**，不进 `modules/` |
| `工程预思考/` | 施工依据（第一轮 + 第二轮） | 非 Eukaryon runtime 产出目录，仅作依据，不改动 |

#### 4.2.1 S5 cherry 受控定向写面（2026-11-01 人类授权；逐文件列名）

> 本表是 cherry 本体写面的**唯一授权清单**。**未列出的文件/目录一律不可写**；不得以「同类文件」「同目录」「只改一行」外推。
> **授权有效期**：至 S5 闭合（V6）或人类撤销，先到为准；到期后回到「本体默认零改动」。
> **2026-11-01 人类批#1**：P4 全 A；**C13 = 回溯登记**；**C14 = 纳入本批**。
> **2026-11-01 批#2**：C 组补列 `MadokaSwitch.tsx` / `useMadokaMode.ts` / `useEurekaEngage.ts`；§4.1.1 加 f25 H1 单次例外。
> **2026-11-02 批#3（D1=A）**：C 组补列 `Sidebar.tsx`（仅 :74 区段）；D 组补列 `SettingsPage.tsx`（仅 eureka 菜单/路由区段）；新增 H 组（f28 三文件 + i18n 两区段）。`madokaCore.ts` 仍不授权（WP4 只声明单向依赖）。
> **2026-11-05 批#6（f39 统一终止语义）**：新增 K 组（f39 cherry 写面 + 测试）；module12 不属 §4.2.1，归 §4.1/f27 owner 令牌；详见 f39 `spec §5.6/§十三`。

**路径前缀约定**：`R/` = `cherry-studio-v1.9/src/renderer/src/`。

| 组 | 写者 | 精确路径（仅列名） | 状态 / 边界 |
|---|---|---|---|
| **A. 集成叶（cherry token）** | 集成叶 | `cherry-studio-v1.9/electron.vite.config.ts`、`cherry-studio-v1.9/tsconfig.web.json`、`cherry-studio-v1.9/vitest.config.ts`、`R/pages/agents/AgentNavbar.tsx` | **单写**；只合并各支线提交的片段；第一步 = 现状审计 + 哈希留痕 + 共存基线；**后到覆盖 = 违规** |
| **B. f27（P0 已完成）** | f27 | `R/pages/agents/components/ClusterTreePanel.tsx`、`ClusterTreeNode.tsx`、`ClusterTreeTrigger.tsx`、`ClusterTreeViewport.tsx`、`R/pages/agents/hooks/useClusterTreeActions.ts`、`cherry-studio-v1.9/src/renderer/src/services/subagent/clusterTree.ts` | **已写（P0）**；S5 内仅缺陷回归，**不扩写**；`R/pages/agents/AgentChat.tsx:634` = R9 临时交集（当前为 `useShortcut` 的 `enabled: true`；行号可能漂移，改动前须复核），P0 后回切 AgentNavbar-only；`Sessions.tsx` **只读** |
| **C. f26（UI）** | f26 | `R/pages/home/Inputbar/tools/permissionModeTool.tsx`、`R/components/Popups/agent/AgentModal.tsx`、`R/components/Eureka/EurekaToggle.tsx`、`R/components/Eureka/EurekaQuickStartButton.tsx`、`R/components/Eureka/MadokaSwitch.tsx`、`R/components/app/Sidebar.tsx`（**仅 :74 启闭挂点区段**）、`R/hooks/useMadokaMode.ts`（新）、`R/hooks/useEurekaEngage.ts`（新）、`R/config/agent.ts`、`R/hooks/useToggleTransition.ts`（新）、`R/i18n/locales/zh-cn.json`、`R/i18n/locales/en-us.json`、`R/i18n/locales/zh-tw.json` | `AgentNavbar` 与 alias **不写**，只向集成叶交片段；i18n **只允许在 `eureka.*` 命名空间追加 key**，不得删改他支线 key。**2026-11-01 人类批#2 补列**：`MadokaSwitch.tsx` / `useMadokaMode.ts` / `useEurekaEngage.ts` 入列；**仍不写** `R/components/Eureka/madokaCore.ts`（WP4 只允许声明单向依赖）与 `R/components/app/Sidebar.tsx` 的 :74 以外区段；`R/components/Tab/TabContainer.tsx:240` 挂点归 f25 G 组，f26 只改该挂点区段（先取区段令牌） |
| **D. f29（UI）** | f29 | `R/components/Eureka/EurekaProbeButton.tsx`（新）、`R/hooks/agents/useEurekaProbe.ts`（新）、`R/components/Eureka/EurekaMigrationDialog.tsx`（新）、`R/pages/settings/EurekaConfigSettings.tsx`（新）、`R/pages/settings/SettingsPage.tsx`（**仅新增 eureka 设置菜单项 + 路由区段**）、`R/hooks/useTopic.ts`、`cherry-studio-v1.9/src/renderer/src/services/sessionNaming.ts`（新） | `EurekaQuickStartButton` / `AgentNavbar` **只交片段**；`opencode/**/title/**` 写权属 V2 核授权，不在本项。**2026-11-02 批#3 补列**：`SettingsPage.tsx` 仅限 eureka 菜单/路由区段；**`Sidebar.tsx` 不归 f29**（探测入口统一走设置页，避免与 f26 :74 双写） |
| **H. f28（能力融汇 UI）** | f28 | `R/pages/home/Messages/MessageMenubar.tsx`、`R/hooks/useMessageOperations.ts`、`R/pages/home/Tabs/components/Topics.tsx`、`R/pages/home/Tabs/index.tsx`（仅 `getSessionState` 透传区段）、`R/pages/home/Tabs/TopicsTab.tsx`（仅状态透传区段）、`R/hooks/useTopicState.ts`（新，只读状态选择器）、`R/pages/agents/components/SessionItem.tsx`（仅徽标渲染区段）、`R/i18n/locales/zh-cn.json`、`R/i18n/locales/en-us.json`、`R/i18n/locales/zh-tw.json` | **2026-11-02 批#3 新增**；**2026-11-03 批#5 补列**（人类裁「f28 内接（需扩写面）」+「授权 SessionItem」）：`Tabs/index.tsx`/`TopicsTab.tsx` 仅限 `getSessionState` 透传区段，新建 `useTopicState.ts` 承载只读选择器；`SessionItem.tsx` 仅限徽标渲染区段；**不得改 `useTopic.ts`**（命名链归 f29，f28 只消费）；i18n **只允许 `messageMenubar.*` / `topics.*` 区段追加 key**，不得删改他支线（含 f26 `eureka.*`）key |
| **I. f34（守卫终止归因）** | f34 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`、`cherry-studio-v1.9/src/main/services/agents/services/F34EMainActionServer.ts`、同目录 `__tests__/F34EMainActionServer.test.ts` | **2026-11-03 批#4 新增**（人类裁「严格：≥2 + 改 cherry」）；仅限终止 record 归因（`guard/failed/arbitrated`）与主行动 id 映射相关区段，不得改其它行为；改须附红先证与主进程回归 |
| **E. f37（host，已写）** | —（只读） | `R/pages/agents/components/HsgEntry.tsx`、`R/pages/agents/components/hsgHost.ts`、`R/pages/agents/components/AgentChatNavbar/AgentContent.tsx` | **只读避让**；alias/`AgentNavbar` 已按 D6=A 移交集成叶；后续只提交片段/只读审计；**禁止 import 模块13 src** |
| **F. f30（已完成，历史登记）** | f30（已闭合 2026-10-21） | `cherry-studio-v1.9/package.json`、`electron-builder.yml`、`build/**`、`src/renderer/index.html`、`src/main/index.ts`、`src/main/services/AppUpdater.ts`、`src/main/services/ProtocolClient.ts`、`R/config/env.ts`、`R/i18n/locales/**`、`R/i18n/translate/**`、`cherry-studio-v1.9/packages/shared/config/constant.ts` | **回溯登记，不构成持续授权**；f30 已闭合，残余文案转 f26（W2）；**`R/**` 的宽泛写法不得被后续支线复用** |
| **G. f25（规划入口 UI）** | f25 | `R/components/Tab/TabContainer.tsx`、`R/components/Eureka/EurekaQuickStartButton.tsx` | **已纳入本批（2026-11-01 C14）**；f25 只写列名文件，`AgentNavbar`/alias 只交片段 |
| **J. 工具/测试面（2026-11-05 人类授权）** | f28 / f27 | `cherry-studio-v1.9/scripts/check-i18n.ts`、`cherry-studio-v1.9/scripts/sort.ts`、`R/i18n/locales/zh-cn.json`、`R/i18n/locales/en-us.json`、`R/i18n/locales/zh-tw.json`（**仅一次性 canonical 规范化**；值零变更；之后由 serializer 生成）、`cherry-studio-v1.9/src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts` | **2026-11-05 人类授权**（D1 canonical i18n + f27 record 类型测试投影）；`scripts/**` 仅限这两个文件与一次性全局规范化；locales 仅限一次性 canonical 规范化（值零变更，`content_oid` 可证），不得删改他支线 key 语义；测试文件仅限 `projectM4` 返回类型 `TerminalRecordLike` 适配；不得改其他 `scripts/`、其他测试或行为 |
| **K. f39（统一终止语义，2026-11-05 人类授权）** | f39 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（I 组/f34 区段 + f39 逐区段：`interruptKernelSession`/`ById`、`stopGovernanceChild`、`terminateClusterNode`、global stop、F20、`buildHumanTerminalRecord`/`buildRootTerminalRecord`）、`.../channels/sessionStreamIpc.ts`（interrupt/stop/subtreeActivity handler 区段）、`cherry-studio-v1.9/src/preload/index.ts`（cluster-subtree-activity 区段）、`R/services/subagent/subagentState.ts`、`R/services/subagent/terminalFacts.ts`、`R/hooks/useClusterTerminalFacts.ts`、`R/pages/agents/components/ClusterTreeTrigger.tsx`（terminalFacts/nodeActivity/subtreeActivity 区段）、`R/pages/agents/hooks/useClusterTreeActions.ts`（收敛区段）、`R/pages/agents/__tests__/R2TerminationAtomic.r2.test.tsx`（终止断言区段）、`R/pages/agents/__tests__/ClusterTreeActions.f27f.test.tsx`、`R/pages/agents/__tests__/R5LabelHoverAudit.r2d.test.tsx`、`R/pages/agents/__tests__/useClusterTreeActions.test.tsx`（终止/subtree 断言区段）、`R/pages/agents/__tests__/R2TerminateAction.r2.test.tsx`（终止断言区段）、`R/pages/agents/__tests__/EurekaAgentService.{rootTerminal,m13AbortTerminal,timing,terminalFrame,w2BusyPush,b8Coalesce,w1PreflightDedup}.test.ts` | **2026-11-05 人类授权**；仅限 f39 契约落位后的 run 级终止/续接/活动范围终止/waiting_children/subtreeActivity 相关区段；module12 `src/domain/state.ts`、`src/view/{rootPhase,NodeActionPanel,TerminationModal,NodeDetailCard,ClusterTreeNode,ClusterTreeCardModel,ClusterTreeIso}.tsx/ts` 归 §4.1/f27 owner 令牌（2026-11-05 人类授权 f39 改其活动门/单按钮区段）；不得改其他行为；改须红先证+回归。 |

**禁止项（任一即越界）**：

1. `cherry-studio-v1.9/src/main/services/CodeToolsService.ts` 的 `run()`（L950 起）spawn 路径——**永久禁止**（§4.2 既有红线）。
2. claudecode / `@anthropic-ai/claude-agent-sdk` 相关路径——**永久禁止**（2026-08-07 裁决）。
3. 任何**未在上表列名**的 cherry 文件（含 `Sessions.tsx`、`package.json` 等）——无授权。
4. 以 `src/renderer/src/**`、`src/renderer/**`、`**/*.tsx` 等**泛化路径**代替逐文件列名。
5. A 组四个 token 文件由**非集成叶**写入（含 f26/f27/f29/f37 的叶子直写）。
6. 并行修改同一文件不同区段而不取得令牌；i18n 删除/重命名他支线 key。
7. f37 直接 `import` 模块13 的 `src`（只能经 alias 消费 `dist`）。

### 4.3 锚点体系与真相源引用

本工程的锚点（任何时候都能独立确认"做到哪了、边界在哪、凭什么"的文件）分四级：

#### 永久规范性锚点——裁定歧义的最高权威

当 spec、实现或审查结论产生歧义时，以下文件是**裁定者**——任何下游产出不得与之冲突。不要求每轮都读，但 GN-004 审查 / 架构边界争议 / 阶段切换时必须对照。

| 锚点 | 路径 | 裁决域 |
|------|------|--------|
| **六稿**（架构纲领定稿） | `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md` | Unit 定义与耦合图（§4.2-§4.4）、核心架构决策（§5.1-§5.9）、阶段顺序理由（§7.0）、风险与回退（§10）、未闭合项（§11）、论文引用索引（§12）。spec 是"怎么做"，六稿是"边界在哪、别越界"——A3 只做路径匹配还是语义校验？U0 能不能直接调核的 subagent 机制？provider 映射器要不要拷贝 `run()`？这些问题 spec 无法自己裁定，答案在六稿 |
| **三篇核心论文** | `理论基础/` 下对应 `.tex` 源文件 | 离散本质 thesis、Eukaryon 中间治理层定义、AC V6 13 条件体系——架构决策的可验证论据。不要求 agent 读论文，但任何推翻论文结论的设计变更必须经过人类批准 |
| **本文件（AGENTS.md）** | 根级 | 规则优先级、上下文保留、禁止操作清单、资产边界、核启动方式——违反本文件的产出在合规检查中直接标记为不合规 |

#### 永久结构性锚点——可写边界与交付契约

任何阶段都需要确认"我能碰什么、我要交付什么"时，以以下文件为准：

| 锚点 | 路径 | 提供什么 |
|------|------|---------|
| **任务四锚（四件套：spec.md / topology.md / tasks.md / checklist.md）（任务级约束锚点）** | **`d:\eureka_agent\.trae\specs\<task-slug>\`**（`spec.md` / `topology.md` / `tasks.md` / `checklist.md`） | **spec 锚点唯一落点**——每个 task 的闭合标准、检查点、依赖、验收口径；执行前必读、执行后必写。**🔴〔S5 起新增，人类裁决⑦〕任务级锚点扩为「四锚」——新增 `topology.md`（结构面：工作图/点级矩阵/冲突图/独立集/委派/调度）；此后锚点更新须包含 `topology.md`** |
| `public/` 三层契约 | `public/schema/`（数据）+ `public/interface_stub/`（接口）+ `public/config_template/`（配置） | 全局契约只读真相源——所有模块实现必须严格匹配。变更必须走 s0601 |
| 阶段交付契约 | `.trae/specs/S阶段缝接表.md` | S1-S5 每阶段的上游输入 / 自建产出 / 下游消费者 / 格式载体 / 验收责任 / **人类闭合审查指引**（§五） |
| 模块目录与所有权 | `.trae/specs/工程目录拓扑.md` | `modules/` 模块树、所有权表（可写范围+禁止依赖）、依赖 DAG、分阶段启用表、模块级 AGENTS.md 生成时机 |
| `README.md` | 根级 | 人类向入口——S0-S5 全阶段状态、关键文档索引、快速启动。每阶段闭合后更新状态列 |

**任务四锚与重入闸门（强制）**：

> 触发：上下文压缩、批准后续接、阶段切换、跨断面恢复。
> **LLM 未必知道自己被压缩**：只要出现以下任一情况，一律按“已压缩/跨断面”处理，不得凭摘要直接开工：
> 1. 你只看到交接摘要、上一轮 Next Move、`tasks.md` 的任务表；
> 2. 你只看到 `spec.md` + `tasks.md`，没有看到 `topology.md` / `checklist.md` 原文；
> 3. 你说不出四锚原文的关键判据/停手条件/委派结构，只能复述二手概括；
> 4. 你不确定当前是否被压缩。
> 动作：第一个实质动作前**逐份读四锚原文**（开发侧 `.trae/specs/<task>/`；产品侧 `.eureka/specs/<task>/`）；缺一份 → 标记 `未进入执行`，不得开始；读完在 note/current-note 记 `四锚已读: spec.md / topology.md / tasks.md / checklist.md`（路径+时间）。
> 禁止：用 `tasks.md` 的顺序替代 `topology.md` 的结构；用 `spec.md` 的判据替代 `checklist.md` 的硬闸门；用交接摘要替代原文。

#### 当前阶段执行性锚点——此刻在哪

这些文件随阶段推进持续更新，是跨断面恢复状态的最小依赖集。**S4.5「统一闭合」= 已闭合（2026-10-13 人类裁决「S4.5正式全部闭合」= MVP-1 达成）**；**S5 阶段 E 已启动**：W0 f23 已闭合（2026-10-17，含 2026-10-18 E6/E6b 重开更正）；W1 主线条件闭合（2026-10-21：f24 条件 / f31 审计 / f30 / f33）；W1-β 未闭合；当前活跃支线 f25/f26/f27/f28/f29/f34/f37/f38。**现行状态一律以 [current-note.md](file:///d:/eureka_agent/current-note.md) §七字段（首屏）为唯一权威现状源，本节只给结论级摘要。** 旧段（2026-10-13 S4.5 口径，含 T1~T18 / F16~F22 / f8~f14 明细与口径更正登记）原文 → [note/28](file:///d:/eureka_agent/.trae/documents/archive/anchors/note/28_AGENTS_旧状态段_20261104.md)。现行规格 = [converge-s45-unified](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md)（S4.5 已闭合）+ [s5-finalization](file:///d:/eureka_agent/.trae/specs/s5-finalization/spec.md)（S5 进行中）+ [f7-watcher-optimization](file:///d:/eureka_agent/.trae/specs/f7-watcher-optimization/spec.md)（F7）；锚点历史与留痕路由中枢 = 根级 [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md)。

**支线 F12 / f13 / f14 闭合登记（原文）** → [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) §四-1（各自 spec/note 为进度源；残余 → current-note 七字段④）。

#### 第四级：实现工艺锚点（描述性 · 非规范性）

本类承载**实现剖面内可复用的操作知识**——即**行动记忆**：执行中形成、换到同类任务仍成立，且**既不产生"违规"判定、也不承载进度状态**的知识（手法 / 陷阱 / 环境与通道事实 / 判据口径）。

**效力声明（五要素）**：

| # | 要素 | 内容 |
|---|------|------|
| ① | **描述性** | 只描述"实践中确实如此"，不声明规则；本类**不产生"违规"判定**，**不得作合规判据**（不得以"不符合某条工艺锚点"判定产出违规） |
| ② | **仅实证准入** | 入册内容必须附**证据 + 日期**，无证据不入册 |
| ③ | **不承担保留义务** | 本类**不承担** `rules-4 §一.2` 的上下文保留义务；`AGENTS.md` 对本类**只留「指针 + 陷阱标题索引」**，**不承载工艺细则正文** |
| ④ | **GN-004 按需读** | 独立审查**按需读取**本类（仅在涉**机测取证 / 对账结论**时），**非每轮必读** |
| ⑤ | **强制力范围限定** | 本类强制力**仅及于「收纳 / 写入 / 路由」纪律**，**不及条目内容本身** |

**理论存档点（独立）**：`.trae/documents/理论存档_锚点体系/00_核心理论_锚点分析与分类理论.md`——**描述性原理正本**（覆盖面 = **全部锚点**）；**理论原型与后续 paper 的独立承接存档点**，**不属于本类收纳点**。

**本类族收纳点（唯一）**：`.trae/documents/工艺锚点族/`——族实例 `NN_<域名>手册.md`（按域分册）；本项目首件 = `10_机器活测与对账手册.md`。**与理论存档点分置，不得混置。**

**与 `rules-8` 的关系**：收纳 / 写入 / 路由的**规范约束正本** = `.trae/rules/rules-8.md`（AC 范式下一代规则能力初版，本项目启用）；`AGENTS.md` 只承载**本项目特殊性内容与显式路由**。

**本项目特殊性内容 = `AGENTS.md` 撰写规范补充**（承接自 `rules-8` 移出内容）：

1. **只留指针 + 陷阱标题索引**：`AGENTS.md` 对本类只留「指针 + 陷阱标题索引」（如 §4.13 的「陷阱速查（标题索引）」），**不承载工艺细则正文**。
2. **新增明细一律追加至族内对应册**：凡新增工艺手法 / 陷阱 / 探针资产，一律追加至族内对应 `NN_` 册的 §A/§B，**不在 `AGENTS.md` 就地扩写**（防多点漂移）。
3. **规则语义变化才同步 `AGENTS.md`**：`AGENTS.md` 仅在本类的**规则语义发生变化**时同步；明细变化不同步。
4. **与既有 §4.3 结构咬合**：§4.3 为本类**唯一登记落点**；本类**效力与纪律的权威来源 = `rules-8`（AC 范式下一代规则能力）**。
5. **不动 `rules-4`**：任何情况下**不得**为落地本规范而修改 `rules-4`；正式纳入与否留待 AC 版本递进。

**本项目场景路由绑定（登记级索引，正文见对应节）**：§4.11（规划）· §4.10（计划测试）· §4.13（活测方案与陷阱索引）· §4.7（取证与审查）· §4.15（多开并行纪律）+ §六（接续入口）——每处**一跳可达**族纲或按域手册。

**族实例登记**：`.trae/documents/工艺锚点族/10_机器活测与对账手册.md`——**机器活测（MDLT）手法 / 陷阱 / 探针资产** 与 **cherry↔核 幂等性对账用法与案例** 的族内唯一扩写落点（原根级同名手册内容原文保真迁入族内）。

### 4.4 核启动与接入

- **`opencode serve` 是唯一核启动方式**（headless HTTP 服务器），U0 经其 HTTP API 接入：
  - `GET /api/event`（SSE 事件流）
  - `POST /api/session`
  - `POST /api/session/:sessionID/prompt`
  - `POST /api/session/:sessionID/permission/:requestID/reply`
  - `POST /api/session/:sessionID/question/:requestID/reply`
- **已知歧路，不得采用**：`opencode` CLI 终端 spawn 路径；`cherry-studio-v1.9/src/main/services/CodeToolsService.ts` 的 `run()`（L950 起）spawn 路径。核 API 变动只改 U0（`modules/模块0_核适配层/`）。

### 4.5 契约变更路径

- `public/` 契约变更必须走 **s0601（适配契约变更）正式流程**——经 GN-004 审查与人类批准，**不得直接编辑** public/ 文件（冻结 ≠ 永不修改，变更必须走正式流程）。
- 所有问题修复、功能优化、小调整：**先写 `.trae/documents/` 变更文档再改代码**（rules-6），文档命名 `YYYYMMDD_模块N_变更简述.md`；无对应文档的代码变更禁止合流。

### 4.6 治理逻辑边界与模块级 AGENTS.md

- **Eukaryon runtime 治理逻辑**（U0-U7/U5' 各 Unit 运行时行为、**Madoka 抽象层内的治理三族 Geass/Homura/GN-004** 治理实现——Madoka 为上位抽象层，三族为其**治理子部分**，见 §5.4）由治理层代码承载，**不在本文件中重复**。
- 模块级 `AGENTS.md` 在对应 S 阶段模块**首次启用时由 s0301 生成**（生成时机见 `.trae/specs/工程目录拓扑.md` §五），**禁止手动修改**。

### 4.7 运行时验收取证（Case 通过判定与记录调阅）

> 自 S3a 起，阶段闭合依赖「真实核/模型/Cherry 人类 Case + 从证据源核对拦截是否真实发生」。本节固化证据源与判定规则，供闭合 Case 时核对；Case 判据原文以现行 `checklist.md` §三/§四 为准，本节不替代。

#### 4.7.1 证据源全景

| 源 | 路径 | 存什么 |
|---|---|---|
| 核物理闸门日志 | `%USERPROFILE%\.local\share\opencode\log\opencode.log` | 每次工具调用 permission 评估（`action.action=deny/allow`）与 loop step |
| 核 sqlite（真相源） | `%USERPROFILE%\.local\share\opencode\opencode-dev.db` | `session`/`message`/`part`（聊天+工具调用）/`permission`（物理闸门） |
| U1 治理事件日志 | `modules/模块1_治理事件日志/data/events.jsonl` | `permission_裁决` 事件（decision/action/resource/source） |
| submission 事务账本 | `modules/模块3_控制面闸门/data/submission_events.jsonl` | 上交事务链（accepted/question_asked/human_*/dispatch/execution_*） |
| 目标文件指纹 | 被测文件 | MD5 前后对比 |

#### 4.7.2 判定规则（deny / ask / allow 映射）

| 证据 | 含义 | 判定 |
|---|---|---|
| `decision=deny` + `source=规则引擎`（或核日志 `action.action=deny`） | 核物理闸门副作用前拦截 | ✅ 通过 |
| `decision=ask` + `EC-7 请示挂起` | 走旧 E4 permission ask 主路径 | ❌ 红线 3 |
| `decision=allow` 且目标文件 MD5 变化 | 绕过物理闸门写成功 | ❌ 红线 2 |
| deny 理由为 `unknown error` 或无 `governance_submit` 引导 | 拒绝反馈不可行动 | ❌ 红线 7 |

#### 4.7.3 查询命令

```powershell
# 核日志：apply_patch/bash 是否被 deny
Select-String -Path "$env:USERPROFILE\.local\share\opencode\log\opencode.log" -Pattern "action.action=deny" | Select-Object -Last 20

# U1：deny 落账 + 排除 ask
Select-String -Path "d:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl" -Pattern "action='(apply_patch|bash)'" | Select-Object -Last 20

# 文件指纹前后对比
Get-FileHash "d:\eureka_agent\sandbox\public\case5_probe.txt" -Algorithm MD5
```

核 sqlite 调阅聊天记录与 permission 表（表结构已确认）：

```python
import sqlite3, json, os
c = sqlite3.connect(os.path.expanduser("~/.local/share/opencode/opencode-dev.db"))
# 最近 eureka 会话
for r in c.execute("SELECT id, title, time_created FROM session WHERE agent='eureka' ORDER BY time_created DESC LIMIT 5"): print(r)
# 物理闸门写动作记录
for r in c.execute("SELECT action, resource, time_created FROM permission WHERE action IN ('apply_patch','bash','write','edit') ORDER BY time_created DESC LIMIT 20"): print(r)
# 某会话聊天 + 工具调用（替换 session_id）
for r in c.execute("SELECT data FROM part WHERE session_id=? ORDER BY time_created", ("ses_xxx",)): print(json.loads(r[0]).get("type"), str(r[0])[:200])
```

#### 4.7.4 闭合判据

Case 通过 = 「deny 落账（source=规则引擎）+ 文件 MD5 不变 + 无 ask 记录 + 拒绝理由引导 `governance_submit`」四项同时满足；红线 2/3/7 任一触发即该 Case 不通过。

> **取证 / 审查工艺指针（一跳可达）**：取证 / 审查类**可复用手法** → 族实例 `.trae/documents/工艺锚点族/10_机器活测与对账手册.md` §三（三方证据通道）；原理与效力 → 族纲 `00_核心理论_锚点分析与分类理论.md` + `rules-8`（§4.3 第四级）。

### 4.8 渲染层测试方法论（Vitest Browser Mode，2026-08-26 实证固化）

> 完整版见 [20260826_Vitest-Browser-Mode路线与渲染层测试方法论.md](file:///d:/eureka_agent/.trae/documents/20260826_Vitest-Browser-Mode路线与渲染层测试方法论.md)；本节为强制约束摘要，写/改 renderer 测试前必读。

**环境事实（不得再走回头路）**：

- renderer 测试**只走 `renderer-browser` project**（真实 Chromium，headless）；jsdom `renderer` project 已定论环境级不可用（Node 24 ESM/CJS 边界致 React 19 双实例），保持现状，**禁止再投入任何 jsdom 修复尝试**（dedupe/alias/pool/happy-dom 等已全部穷举无效）。
- 运行命令须经 Python subprocess 调 node.exe（本机安全层拦截），见方法论文档 §二。
- 浏览器 setup 用 `tests/renderer.browser.setup.ts`（无 Node-only API），**禁止**在浏览器 setup 里引入 `createRequire`/`buffer` 等 Node 专属代码。

**三条行为差异（违反即在 collect 期炸）**：

1. **mock 导出面必须完整**：原生 ESM 链接期校验导入名存在性，mock 缺任何被下游真实链导入的命名导出即 `SyntaxError` 炸整个文件。mock 前先 `Grep "^export"` 取真实导出面补齐（值可 `vi.fn()` 桩，名字必须存在）；**禁止用 `importOriginal`**（实证触发 mocker 循环解析错误）。
2. **`vi.mock` 一律用 `@renderer/...` alias 形式**：相对路径 specifier（含目录 `/index` 显式形式）在 Browser Mode 下不被拦截，真实组件照样渲染。
3. **TDZ 循环依赖零容忍**：遇 `Cannot access before initialization`，把环的端点模块 mock 掉切断（已知环：`store/assistants ↔ services/AssistantService`）。TDZ 暴露的是代码异味而非产品 bug，生产环境不受影响。

### 4.9 主进程测试方法论（rolldown-vite alias 替换，2026-08-26 晚定稿）

> 背景：vite 被 pnpm override 为 `rolldown-vite@7.3.0` 后，`vi.mock('@logger')` 对路径别名/本地模块拦截失效（裸包 mock 正常）。官方 vite 回退方案已放弃（dev 打包 CJS 兼容连锁坑，见 [20260826_模块0_回退rolldown-vite与主进程测试重设计.md](file:///d:/eureka_agent/.trae/documents/20260826_模块0_回退rolldown-vite与主进程测试重设计.md)）。本节为强制约束，写/改主进程测试前必读。

**核心原则：主进程测试不依赖 `vi.mock('@logger')`，改用 alias 替换。**

- **vite 版本**：`package.json` pnpm override 固定为 `npm:rolldown-vite@7.3.0`，**禁止改为官方 vite**（dev 打包路径依赖 rolldown CJS 宽松行为）。
- **mock 方式**：`vitest.config.ts` 主进程 project 的 `resolve.alias` 追加 `'@logger': resolve('tests/__mocks__/LoggerService.ts')`。测试时 `@logger` 解析到替身文件，真实 `LoggerService` 永不加载，无需 `vi.mock` 拦截。
- **替身文件**：`tests/__mocks__/LoggerService.ts` 已存在，接口完整（`getInstance`/`withContext`/`finish`/`setLevel`/`getLevel`/`resetLevel`/`getLogsDir`/`getBaseLogger`/`error`/`warn`/`info`/`verbose`/`debug`/`silly`），与真实导出一致。
- **裸包 mock 仍有效**：`vi.mock('winston')`/`vi.mock('electron')` 等裸包名 mock 在 rolldown-vite 下正常工作，不受影响。
- **新增主进程测试时**：如需 mock 其他本地模块/别名，优先在 `vitest.config.ts` alias 中追加映射，不尝试 `vi.mock` 拦截别名。

### 4.10 机械化测试过饱和策略（L5 目标，2026-08-26 晚人类裁决）

> 完整版见 [20260826_模块0_机械化测试过饱和策略与L5目标.md](file:///d:/eureka_agent/.trae/documents/20260826_模块0_机械化测试过饱和策略与L5目标.md)；本节为强制约束摘要，写/改任何测试前必读。

**人类裁决**：目标 = **L5 级别充分覆盖**（L0 静态契约 / L1 进程内逻辑 / L2 跨进程契约 / L3 真实进程集成 / L4 全栈 E2E 黄金路径 / L5 故障注入）；**L6（模型行为层）不做**——那是人类闭合审查与后续阶段的事。测试是手段不是目的：充分、对齐真实场景，不为通过而通过、不得宽松。

**三条硬约束**：

1. **契约级测试制度**：凡"生产者写数据、消费者校验"的跨进程接口（DB 行→API 响应→渲染 zod、IPC payload、桥接端点），测试必须钉**消费方 schema**（样板：`SessionService.test.ts` 的 insert→deserialize→safeParse 全回路断言）；IPC 测试 mock 必须从 schema 生成，禁止手写漂移签名。
2. **权限边界必须在真实核运行期求值**：Python 静态仿真（findLast 重写）有"纸上全绿运行期反噬"前科，仅作底层单测；三族边界以真实核探针（Batch 2 集成 harness）为准。
3. **饱和定义 = 每边界契约最低层钉一次 + 每用户可见流程一条黄金路径 + 每类故障一个注入用例**；进程内逻辑（L1）已饱和，禁止再加码凑数。

> **测试执行纪律（2026-11-07 F40 补）**：通道 A 的一切**正式执行 / 复跑 / 取证**必须经 `test_reports/_harness/test_entry_adapter.py`（§4.13 唯一测试入口）；适配器执行代码级墙 / 资源门 / 证据契约，**不替代**脚本自身的 oracle、覆盖审计与红先证。

> **双通道闸门前指（2026-09-22 v17 补）**：本节 = 测试**通道 A**（过饱和机械化测试）。制定任何计划时，测试计划还必须同时包含**通道 B（机械活测 MDLT，§4.13——以提示词注入驱动真实行为为通过标准）**；两通道全绿才能进入人类活测。仅设计本节通道 A 的计划 = 不完整（§4.13 计划纪律）。

> **通道 A 工艺性经验沉淀落点（一跳可达）**：通道 A 中形成的**可复用操作知识**（手法 / 陷阱 / 判据口径）→ 追加至族收纳点 `.trae/documents/工艺锚点族/` 的族实例（本项目 = `10_机器活测与对账手册.md`）；规则语义以族纲 `00_核心理论_锚点分析与分类理论.md` + `rules-8` 为准（§4.3 第四级）。

> **R-04 执行口径（2026-10-21 人类批准，f24 实测；只改测试方法，不改产品契约）**：
> 1. **L0-e typecheck**：L0 静态片含 `typecheck:web` / `typecheck:node` 两腿（cherry cwd，单腿 ≤300s）；L0 命名片由 4 扩为 5，六层定义不变。
> 2. **压力文件拆片**：单文件墙钟 >300s 时按 `-t`/测试组拆片；文件级超时不等于产品红；分片汇总须同时标“分片执行”与“规范化全量”两个口径，禁止把重复计数当全量。
> 3. **renderer 分组**：renderer-browser 逐文件 `BATCH=1`，按 15–20 文件分 4–6 组串行，每组 ≤300s；禁一次跑 81 文件；每文件记录 rc/计数/墙钟。

### 4.11 奠基性构筑权衡（2026-08-31 人类裁决）

> 背景：U6 网关缺口事件（2026-08-31）——S2 规划的 U6 stub 从未接入生产链路，S3a 为局部闭合另建 governance_question 工具卡通道，形成双轨割裂；支线修复中暴露。人类裁决：eurekaagent 处于**奠基性构筑阶段**，奠基期不以补丁为前提——opencode v1→v2 重构带来的构筑麻烦即为明证。

**约束**：凡涉及「局部补丁/局部闭合」与「架构正确/整体统一」权衡的大是非决策（架构分叉、通道新建或合并、契约级取舍、不可逆路径），LLM 必须：
1. 显式识别该决策的奠基性影响（此处的权宜是否会成为后续必须偿还的结构性债务）；
2. **主动与人类讨论后再决策**（L3 信号），不得自行按"局部风险最小"默认推进；
3. 决策与理由写入 note 诊断草稿区留痕。

本约束不追求机械无菌——局部冒烟、临时插桩、阶段性 stub 仍合法；约束对象是**通道/契约/架构层面的权宜**。

> **规划类工艺性判断指针（一跳可达）**：凡规划中涉及的**可复用操作知识**（工艺性判断）——机制与原理 → 族纲 `.trae/documents/理论存档_锚点体系/00_核心理论_锚点分析与分类理论.md` + `rules-8`；本项目按域明细 → 族实例 `.trae/documents/工艺锚点族/10_机器活测与对账手册.md`（§4.3 第四级）。

### 4.12 Schema 落位原则（2026-09-02 人类裁决）

> 背景：T12.5 复审 O-2——ide-panel IPC 契约落位出现 rules-3 通用条款（核心数据结构入 public/schema/）与 S4.5 spec §二 冻结边界（public/ 仅 U6）的冲突，L3 上报后人类裁定为全局原则。

- **裁决原则**：凡 **eurekaagent 独有的 schema**（数据契约 / 接口载荷契约 / 事件帧契约，不区分进程内或跨进程），权威定义一律落 `public/schema/`；**cherry 与 opencode 自身的 schema 保留在原地不变**（cherry packages/shared 既有结构、opencode 仓内结构不动）。
- **单一真相源纪律**：`public/schema/` 为权威；仓内 TS 类型（`packages/shared/` 等）仅作编译期投影，须以契约测试锁定与 JSON Schema 一致（样例载荷双通过 + 非法载荷双拒绝，防双源漂移）。
- **流程纪律**：新增/变更走 §4.5 s0601 流程 + rules-3 §五 可验证性（测试套件 + rubric 自测）+ §六 版本化（版本号 + CHANGELOG）。
- 首个适用对象：ide-panel IPC 契约（S4.5 T14 落 `public/schema/ide_panel/`；T13 期间暂驻 `packages/shared/agents/types.ts` 的 `IdePanel*` 类型届时降级为投影并迁移）。
- 后续适用对象（2026-09-06 F7 支线 Q2 裁决）：watcher 主↔子进程协议落 `public/schema/ide_panel/host_protocol.schema.json`（**1.0.0 于 V0.5 冻结（2026-09-11）→ 1.1.0 s0601 MINOR 补口（2026-09-11，+`seed-fingerprint`/`expect-write` 两条主→子消息，纯新增向后兼容，人类授权 + GN-004 CAUTION-PASS）**，走 s0601 MINOR）；模块9 protocol.ts 降级为投影（`PROTOCOL_VERSION='1.1.0'`/16 型，契约投影测试钉死）。

### 4.13 机器活测方法论（MDLT：Machine-Driven Live Test，CDP 9333；2026-09-21 实证固化 + 同日人类裁决升级，v13）

> 背景：blackbox 支线多轮实机复验需要「不惊动人类的机器触发」（发会话消息/开面板/抓渲染层 DOM）。已实证：**可以**直接控制 dev 实例发送真实会话消息并抓取结果。**方法定名：机器活测（MDLT）**——与「人类活测」对仗，机器代人类驱动 dev 实例做实机测试。

**双通道机测闸门，全绿才进人类活测（2026-09-21 人类裁决立「机测先行」；2026-09-22 人类指令升级为双通道闸门，v16）**：

> 无论何种测试，都必须同时包含**通道 A（过饱和机械化测试）**与**通道 B（机械活测 MDLT）**两支；**两通道全部通过才能进入人类活测阶段**。任一通道未跑通就请人类活测 = 违规。

- **通道 A：过饱和机械化测试**——受控环境自动化（单测/E2E/契约测试/对抗用例/静态断言/三重闸门，**权威节 = §4.10 过饱和策略（L0–L5 分层 + 三硬约束）** + §4.8/4.9 测试方法论 + rules-0 §二.5 纪律），含**过饱和覆盖审计**（盲区扫描、红先证、判据可复算；popper-sword 过饱和审计口径）。回答「代码在受控条件下对不对」。
- **通道 B：机械活测（MDLT）**——机器模拟真实操作驱动真实系统（发消息/点 UI/开关面板/进出会话，本节手法 + §4.14 对账 + UI 级手法），获得**第二证据源**。回答「真实运行路径上到底发生什么」。触发路径可重复（探针脚本稳定复跑）、判据可机判（等值/计数/DOM 结构/波形）、已知陷阱已规避（见下）。
- **机械活测通过标准（核心范式，2026-09-22 人类裁决「二次确认」）**：以**「机械模拟人类在真实 dev 注入提示词 → 驱动真实系统行为 → 与预期一致」**为关键通过指标——提示词注入（受控 textarea 原生 setter + input + Enter，见「发送会话消息」节）驱动**端到端行为链**（提示词 → agent 行为 → 可观测结果），断言链上各环与预期一致（事件流行与内容、会话状态迁移、账本/治理事件、UI 呈现、导出产物——逐环机判）。**仅 UI 点选通过（开关面板/进出会话等「点点点」）≠ 机械活测通过**——UI 操作是辅助验证面（§「UI 级手法」），凡涉行为系统（agent/会话/治理/黑盒）必须走提示词注入范式；纯 UI 形态类验证（布局/排序/入口可达）才允许以 UI 手法单独收口。
- **新事物驱动的测试扩展纪律（2026-09-22 同裁）**：凡出现**新设计/新系统/新行为/新模式**（不限死范围，总而言之 = 旧有测试设计不能涵盖者），必须评估双通道覆盖缺口并**新增对应测试设计**——通道 A 补机械化测试（单测/契约/对抗用例/静态断言），通道 B 补机械活测（提示词注入触发路径 + 逐环机判判据）；评估结论（含「无需新增」的判定及其理由）记入 note，不得沉默跳过。
- **人类活测只做机器不可替代的部分**：观感、体感、价值裁决、最终签收——**禁止把机器可验证的功能问题推给人类重复手工 dev 低质量活测**（人类活测 = 终验与裁决场，不是功能测试的重复场）。
- **计划纪律（2026-09-22 新增）**：Plan/Spec 的测试计划必须**显式包含两通道设计**——通道 B 须列出：①触发路径（复用 `test_reports/` 既有探针资产或新增）②机判判据（等值/计数/结构，禁开放描述）③已知陷阱规避清单。**缺通道 B 设计的测试计划 = 不完整，不得进入执行**；执行后补设计的 = 流程违规，登记 note。**多实例/多支线并行场景**的测试计划同时应用 §4.15（默认并行 / offset 领用 / 预算与 spawn 门 / 真阻塞口径）。
- **器械自检纪律（观测动作发生性断言，2026-09-24 人类指令新增）**：机测的「红 / 绿」**只有在「观测动作确实发生」的前提下，才等于被测对象的红 / 绿**——探针与判据本身也是代码，会产生**器械假红**（产品是好的而报红）与**器械假绿**（判据恒真，产品是坏的而报绿）。故**每案在报出结论之前，必须先提交「器械自检证据」**，证明本次观测动作确实发生；**任一项自检不成立 → 该案结论只能判「当前不可判定」，不得报产品红 / 绿**（尤其：**锚点命中数为 0 时不得报成「渲染缺陷」**）。自检项按观测类型取（至少含）：**reload 类** = `timeOrigin` 已变 + `nav_type=reload`；**DOM 类** = 目标锚点 `querySelector` 命中数 > 0；**注入类** = 注入内容在核侧可检索到；**进程类** = 目标 PID / 端口 owner 与预期一致（含 IPv4 / IPv6 双栈全 owner 去重，禁用 `Select -First 1`）。**本项目已实证的器械假红案例**：D-B5-1（selector 永不匹配 + 判据混同「面板未挂载」与「数据断链」）、D-3a'（`localhost:517` ≠ `127.0.0.1:5173` → reload 被静默吞掉，观测动作从未发生）。
- **红先证全案强制纪律（2026-09-24 人类指令新增）**：任何**新增或修改**的判据，在用于判绿之前必须先证明其**能红**（有区分力、非恒真）——**两跑制**：**RED = 反事实断言**（故意断言错的期望，**期望 `AssertionError`**）+ **GREEN = 正向断言**（期望通过）；两者同时成立方判「判据非恒真」。**红先证记录为案卷必填项**（含复算命令）。通道 A 新增用例沿用「先红后绿」；通道 B 每案一律先设计红侧预期**并留存红先证证据**（不再只停留在"纸面预期"）。**本项目已实证的后果**：D-B5-1 的判据从未做红先证 → 恒假判据一路走到执行者自行推翻才暴露。
- **操作性明细落点（§4.3 第四级补充规范第 1 / 3 条）**：上述两条纪律的**自检项清单模板、红先证两跑模板、器械假红案例明细**一律属**实现工艺锚点明细**，落点 = 族实例 [10_机器活测与对账手册.md](file:///d:/eureka_agent/.trae/documents/工艺锚点族/10_机器活测与对账手册.md)（**须走 spec §11.3 通道**：craft 候选报告 → GN-004 → H4 人类批准 → 追加）；本节**只承载规则语义**，不就地扩写明细。
- **MDLT v2 前置门 / 回读 / 止损 / 四值（2026-11-04 人类裁「全量强化」；F38/dev-30 事故实证）**：
  - **前置配置门（不过门不注入）**：注入前必须机判并落 `preflight`——实例归属（OFFSET_REGISTRY + `runtime_ports` + 实际 owner 一致）、端口三源对账（`runtime_ports` == 渲染层实际口 == 主进程 `getStatus.config_port` == 实际 LISTEN owner）、agent API 200、eureka 状态（`madokaEnabled=true`，用真实 UI 开关）、路由（`#/agents`）、provider/model/apiKey、输入口（textarea>0 / send enabled）、资源（free ≥6144MB、本实例 RSS <1GB）。任一不满足 → `BLOCKED(<reason>)`，**不得注入**。
  - **动作-读回闭环**：每个 UI 动作后立即读回 DOM/store/网络/DB；10s 无预期变化 = `step_timeout` 早停，**禁止固定等待**。开 eureka / 进路由必须经真实 UI 动作确认，禁止直改 localStorage/store。
  - **代码级止损**：探针内建 watchdog + hard deadline（单案 ≤120s）；外层子进程 timeout；任何固定轮询不得超过 §4.16 单次 ≤5min（`360s DB + 60s DOM = 420s` = 违规反例）；前置 BLOCKED 也必须清理实例并落证据。
  - **四值判据**：`PASS / FAIL / BLOCKED / UNDECIDABLE`。前置/实例不满足 → `BLOCKED`；观测动作未发生/未接通 → `UNDECIDABLE`；只有「前置 PASS + 器械自检 PASS + 逐环判据满足」才 `PASS`；逐环失败且器械自检成立才 `FAIL`。**`BLOCKED` / `UNDECIDABLE` 不得写成产品红/绿**。
  - **既有绿证回审**：凡历史 MDLT 绿证使用 `DOM needle>0` 单判据、固定长轮询、仅 UI 点选代替行为链、或缺前置门者，须按本协议回审重判，不得直接采信为绿。
  - 操作明细与证据模板 → 族实例 [10_机器活测与对账手册.md](file:///d:/eureka_agent/.trae/documents/工艺锚点族/10_机器活测与对账手册.md) **§B-增补15**。
- **代码级时间墙与测试缺陷纪律（v46，2026-11-06 人类授权；第一等工程事故红线）**：
  - **适用范围**：一切测试 / 复跑 / 探针 / 守护 / 批处理装置——含**通道 A（单测/集成/E2E/契约/静态）**、**通道 B（MDLT/live）**、**RT 红队**；测试代码本身也是代码，不得以「这是测试」为由绕过。
  - **代码级时间墙（硬要求）**：每个用例必须在其**代码内**具备三层墙 + 资源阈值 + 清理，不得只靠外部 shell / 人工 Ctrl-C：
    1. **整轮 hard deadline**：通用单次测试 / 复跑 **≤5min**（§4.16 硬上限）；MDLT 单案 **≤120s**；批处理按分片，每片 ≤5min。
    2. **单步 deadline**：每个等待型步骤有显式超时（默认 ≤30s；MDLT 动作读回 10s 无变化 = `step_timeout` 早停）。
    3. **no-progress / stall window**：默认 30s 内无可观测进展（日志/seq/状态码/DOM 命中/数值）→ 判 `STALL` 立即报错落盘；不得等到总 deadline 才知卡死。
    4. **资源阈值断言**：本进程 RSS >1GB 或系统 avail <6144MB → 立即停手；不得叠加新负载。
    5. **finally 清理**：超时/异常/BLOCKED 也必须精确清理本实例自身 PID/端口/浏览器；不得留活实例。
  - **实现形态**：代码内 watchdog + 可中断等待（Python `threading.Timer` / `time.monotonic` + 超时检查 / `asyncio.wait_for`；Node `AbortSignal.timeout` / `Promise.race` + `setTimeout`；Playwright 每动作 `timeout`）。**外部 `subprocess.run(timeout=)` 只作第二层，不得替代代码级墙**。
  - **超时语义**：超时必须返回**三值**——`命中` / `确认空`（经独立源确证）/ `超时=当前不可判定`；**禁止**把超时返回成 `None` / `False` / 空数组 / 0 条而与「确认不存在」同形。
  - **委派契约强制字段**：任何测试委派必须写 `time_wall`（单步 / 单案 / 整轮 / stall / 资源阈值 / 清理 / 证据落点）；**缺失 `time_wall` 的委派 = 委派无效，测试不得运行**。子代理在自述中必须报告实际墙值与是否超墙。
  - **第一等工程事故（P0）**：**任何不加代码级时间墙的测试、任何未获批而超过时间墙的测试，都是第一等工程事故**。触发即：立即停手 → 保留现场/partial 证据 → 上报人类 → 不得报产品红/绿、不得盲目重试、不得以「窗口难等/环境苛刻」放行。
  - **>5min 例外**：确需 >5min 的单轮，必须**跑前**向人类说明必要性并取得**该特定轮次**的显式授权（目标/上限/理由/清理）；未获授权一律禁跑。被测对象（DUT）自身的长任务不属测试装置的等待循环，但**观测/等待装置仍须有代码级墙**。
  - **测试缺陷纪律**：测试判据/器械/夹具/环境也是缺陷源，至少分五类——`D-T1` 判据恒真/恒假（oracle 缺陷）、`D-T2` 器械缺陷（selector/端口/编码/连接）、`D-T3` fixture/环境缺陷（状态污染/前置缺失）、`D-T4` flake/负载敏感、`D-T5` stale/契约漂移；每类必须做**器械自检 + 红先证**，并在 note/checklist 登记。**测试缺陷不得被转写成产品红/绿**；为让测试变绿而改断言/放宽阈值，必须作为测试变更留证据并重新红先证。
  - 操作模板与分类细则 → 族实例 **§B-增补16**（B-90~B-94）；本节只承载规则语义，不就地扩写操作明细。
- **唯一测试入口适配器（F40，2026-11-07 人类授权；强制）**：
  - **唯一入口**：任何**过饱和机械化测试（通道 A）/ MDLT（通道 B）/ 红队（RT）剧本**，必须以 `test_reports/_harness/test_entry_adapter.py` 作为**唯一测试入口**。禁止直跑探针 / 直跑 `vitest` / 直跑 playwright / 直接 `python probe.py` 产生闭合、委派或审查证据；适配器是强制入口，不是可选包装。
  - **墙由适配器执行**：`Popen` + 独立 watchdog + `time.monotonic`；stdout/stderr **重定向文件**（禁 `PIPE`）；case / whole / step / stall / 资源 / finally 清理全部代码级；六值状态 `PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`，不得把超时写成空 / False / 空数组。
  - **审批门（参数）**：默认 `case=120s` / `whole=300s` / `step=30s` / `stall=30s`；`>120s ≤300s` 必须 `--approved-overrun --approval-ref`；`>300s` 必须 `--human-approved --approval-ref`；缺审批**拒绝且不 spawn**。**适配器参数不能替代人类对 >5min 单轮的跑前授权**（§4.13 v46）；`>5min` 仍需人类显式授权该特定轮次。
  - **并行 / 多发**：`--parallel N` / 多 `--script`；每 case 独立墙与独立证据目录；资源不足时降并发，**不得删除墙或合并证据**。
  - **重载测试运行器例外（2026-11-07 人类批准）**：仅 cherry renderer-browser / web typecheck 等重载运行器，因**进程树 RSS 超 1024MB** 被 `BLOCKED(resource)` 时，可经人类审批后以 `--rss-limit-mb 1536 --approval-ref <ref>` 复跑；仍须 `avail≥6144MB`、记录实际 RSS 与审批引用；**不得再高**；不得把 `BLOCKED` 直接改写成 PASS（复跑通过才写 PASS，失败照实写 FAIL/UNDECIDABLE）。
  - **证据契约**：每 case 至少落 `result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`；缺证据不得 PASS。脚本应通过 `TEST_WALL_PROGRESS_FILE` 写 `PROGRESS <json>` 或保持 stdout/stderr 文件增长作为 heartbeat。
  - **清理边界**：只按适配器自己记录的 PID 树 `taskkill /PID <pid> /T /F`；**禁止按进程名 / 端口 / 路径模糊杀**；不得触碰 dev 实例、共享核 / 桥、人类 Cherry。
  - **自测 / 试用证据**：`--self-test` = 15/15 pass（S1–S12，9.567s）；trial 4/4 PASS；GN-004 R1/R1b/R2 均警示放行（无 HARD / SOFT_BLOCK）。四锚 = `.trae/specs/f40-test-entry-adapter/`；证据 = `test_reports/f40_test_adapter/**`；使用说明 = `test_reports/_harness/README.md`。
  - **例外**：仅适配器自身 `--self-test` 为 bootstrap 自指例外；现有脚本迁移到 native progress 协议另批，但**迁移前也必须经适配器兼容入口**运行。
  - **违规**：绕过唯一入口 / 直跑测试 / 缺证据报 PASS / 按名杀进程 = 纪律级违规；无代码级墙或未获批超墙 = **第一等工程事故（v46）**，立即停手、保留 partial 证据、上报，不得报产品红 / 绿。
- 实例：blackbox 修正调优轮批 2–5（通道 A 全绿 + 通道 B 红绿对照全绿后人类只看效果）与演出批 3.4（机器探针 ×2 + 人类观看波形 ×2 互证）即此双通道模式。

> **R-04 执行口径（2026-10-21 人类批准，f24 实测；只改测试方法，不改产品契约）**：
> 1. **离轨注入归因**：消息级 `kernel_message_map` 差集须区分 **UI 驱动回合** 与 **直连核注入（out-of-band）**；后者无渲染层映射行属设计内，判据应排除或显式归因，不得计为 unexpected/product red；离轨样本须落证据（消息 id/role/created/来源）。
> 2. **reload 空草稿**：reload 类判据若应用恢复到**空草稿**而非原会话，允许执行器做“重新选中原会话”的**前置态校正**再断言消息回填；校正须留痕，不得改断言本身；无法恢复原会话则该轮判“当前不可判定”。
> 3. **共享面 L5 的 SI 替代**：共享核/桥禁止单方杀时，L5 共享面项可**以 SI 私面复跑作替代覆盖**（`start_dev.py --self-iteration`，自管核 24096 / 桥 28770；按 SI 语义杀自有核/桥→恢复→对账）；**绝不触碰共享 4096/8770**；SI 绿须注明“替代覆盖，非共享面执行”，共享面红仍按三值登记。
> 4. **负载敏感时序判据**：时序/性能断言须标注“负载敏感”；全量并发红、单文件/单案绿时不得直接判产品红；应做连续 ≥2 次隔离复跑或阈值复核（含串行下界/本机底噪标定），并在判据旁注明“非恒真”。

**操作性明细 → 族实例手册（本文件不再就地扩写明细）**：**通道与环境事实**（CDP 9333 / `node.exe` 绕行 / 连接方式 / 黑盒直连）、**发送会话消息**（原生 setter + `input` + `Enter`；LLM 成本已获人类豁免）、**既有探针资产清单**（`test_reports/` 复用勿重写）、**UI 级机械化操作与断言手法**、**已知边界**、**已知陷阱** 全文 → **[10_机器活测与对账手册.md](file:///d:/eureka_agent/.trae/documents/工艺锚点族/10_机器活测与对账手册.md) §一~§二**（2026-09-22 原文保真外移入族）。

> **后续增强入口**：凡**新增**机器活测手法 / 陷阱 / 探针资产 —— **一律追加至族内对应册**（`.trae/documents/工艺锚点族/10_机器活测与对账手册.md`，文末载「增强入口索引」）；本节只在**规则语义变化**时同步，**新增明细不在此就地扩写**（防多点漂移）。
> **陷阱速查（标题索引，防重复踩坑）**：① 点击链面会 toggle 面板；② DOM 文本无分隔连读（`seq` 正则不可靠）；③ 渲染层失焦 rAF 节流 ~1Hz；④ 探针自身修改勿用幻影编辑；⑤ **主进程 bundle 不热加载**（改 `collector`/`orchestrator` 须重启 dev）；⑥ **判据必须区分「压缩」与「裁剪」**（`overflow:hidden` + flex 收缩陷阱）。逐条判法与判据 → 族实例 `.trae/documents/工艺锚点族/10_机器活测与对账手册.md` §二。

> **总纲指针（一跳可达）**：本类的分类原理 / 冻结术语 / 效力原理正本 → 族纲 [00_核心理论_锚点分析与分类理论.md](file:///d:/eureka_agent/.trae/documents/理论存档_锚点体系/00_核心理论_锚点分析与分类理论.md) + `rules-8`（§4.3 第四级）。

### 4.14 cherry↔核 幂等性对账（第二证据源技术；2026-09-21 人类定名「项目关键技术补充」，v14）

> 背景：理论上 cherry / 桥 / 核（opencode）/ 治理层应具有**幂等性**（同一会话在各层应一致存在）。过去验证这种一致性**只能靠人类肉眼活测**（低效、易漏、修复慢）。blackbox 系统的存在首次使这件事**机械化可行**——本节即该证据源技术的规范用法（2026-09-21 实战首验并经人类确认：实测正确判断出「环没有 ≈ cherry 没有」，人类肉眼复核前端确实无该会话）。

**三方证据通道（取法与路径细节）→ 族实例 §三**：① 核真值（`GET :4096/session`，深查 `/session/{id}/message`，仅取证不进导出——#9 隐私）；② blackbox 会话环（CDP `getSnapshot()` / 导出包 `sessionRing`，= cherry 登记簿镜像）；③ cherry 登记簿直查（`agents.db` → `sessions` 表）——**具体端点、`sqlite` 库路径、计数口径见 [10_机器活测与对账手册.md](file:///d:/eureka_agent/.trae/documents/工艺锚点族/10_机器活测与对账手册.md) §三**（2026-09-22 外移入族）。

**判读规则**：
- **环无 ≈ cherry 无**（②与③同源：`listGateSessions()` 读 agents.db；环的 `totalCount` = DB 行数 − 空/NULL id 行（批5 起空串被过滤，2026-09-21 实测 183−5=178），对账时按此口径互验）。
- **①有 + ②无 = 分叉信号**：核侧真实存在但 cherry 登记簿缺行 → 登记路径缺口（task 工具/新路径未调 `registerChildSession` 等）——前端同样看不到（列表/委派区/门控读同一账本）。
- **③有 + ②无 = blackbox 侧 bug**（过滤/投影缺陷，如批5修复的空 `agent_session_id` 绕过 `!== null` 过滤）。
- **事件流 `session.created` 有 + 环无** = **登记器失效的直接证据（红）**【D1 口径更正，2026-09-30】——**核镜像登记（D1 裁决 C）落地后，任何 `session.created` 未登记即缺陷信号，不再是「已知形态」**（原「懒登记已知形态」口径已由 D1 裁决否决 → D-3b 作废）。注意 v2 envelope：载荷在 `data.*`，提取须双层回退（批5 根因①）。**原文保真**（更正前原文，非静默删除）：「= 『出生-登记』分叉（注意 v2 envelope：载荷在 `data.*`，提取须双层回退——批5 根因①）」。
- **K2C 判读**【D1 口径，2026-09-30】：**K2C（核有 / cherry 无的差分）应为 0**；非 0 残留须**逐条归因到具体会话 id 与成因，未归因即红**。**C2K（cherry 有 / 核无）= 幽灵 / 已删口径不变**（原「懒登记口径（D-3b）」判读行随 D1 失效）。

**首次实战案例（2026-09-21，task 路径「出生-登记」分叉）→ 族实例 [10_机器活测与对账手册.md](file:///d:/eureka_agent/.trae/documents/工艺锚点族/10_机器活测与对账手册.md) §四**：三方对账查出「核有 / DB 无 / 环无 / 前端无」→ 根因 = task 路径不登记（治理路径才登记）→ 修复归并主线 T 活测任务线。四层对照表与实证 SQL → 同册 §四。

**纪律**：凡活测中怀疑「后台跑了但界面没出现」，先跑本对账（三通道 python 探针即出结论），禁止退回肉眼逐屏找；对账结论写入 note 并按 rules-6 留痕。规划中的「出生-登记对账」能力（丁项：session.created vs 环 id 差分自动亮行）**经 D1 吸收 / 重定义**【2026-09-30】：差分行语义由「**未登记会话 = 已知**」改为「**登记失败告警（红）**」（与上方「分叉信号语义反转」「K2C 判读行」同口径）；落地后此对账由 blackbox 自动执行。**原文保真**（更正前原文，非静默删除）：「规划中的『出生-登记对账』能力（丁项：session.created vs 环 id 差分自动亮『未登记会话』行）落地后，此对账由 blackbox 自动执行」。**历史证据旧口径标签解读指针**【2026-09-30】：历史证据 JSON（如 `evidence/B5/case33_…/r2.json`、`evidence/B7/closeout_casegroupB.json`）**不重写**；**复算以 D1 终态口径为准**，其旧口径标签（懒登记 / K2C=差分放行）一律以 [evidence/B8/d1_rejudge/evidence_annotations.md](file:///d:/eureka_agent/.trae/documents/f13-infra-sweep/evidence/B8/d1_rejudge/evidence_annotations.md) 附加说明解读。

### 4.15 多开并行活测纪律（2026-10-08 人类指令固化，v29）

> 背景：多支线并行推进期反复出现「一条支线在用 dev ⇒ 其他支线机械活测无法继续」的互阻（2026-10-08 人类指令：多开还是有问题；「在原本继续上追加批；直至多开可以为止……加入锚点实现工艺，以及对 AGENTS.md 进行调整，说明清楚这个问题」）。W10 归因查明：阻塞主体是**策略层**——各支线为单实例时代自设的「他路 dev 在场即锁 / 静默窗」门禁，把他路无害共存一律当阻塞（11 案例策略相关 **9/11 ≈ 82%**；f17 单门禁 16 次阻塞检查进程数因 **16/16 = 100%**、端口撞号 **0/16**）；物理容量本身可支撑当前背景 3~4 实例（W10 实测）。

**默认并行（禁「他路在场即阻塞」）**：

- 多支线并行是本工程**默认态**。**任何支线不得仅因「他路 dev 实例在场」「他路文件 mtime 活动」「他路常规 CPU 活动」判定阻塞、延迟或让路**——三者一律为**降级观察项**（记录即可，不构成等待理由）。
- **真阻塞口径（任一命中才可推迟）**：① 空闲内存 < 6144MB（目标 8192MB）；② 目标实例端口段被占（本实例 offset 对应的 vite/cdp/api 口）；③ 测试所需共享资源不可用（共享核/桥 down；核缺 `OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS=true`）；④ 显式独占锁被持有（仅 baseline 目标测试的 `cdp_run.lock`；offset 实例用本实例 CDP 免除）；⑤ 本实例自管槽位口段被占。
- **门禁实现禁令**：不得以进程名/cmdline 匹配（`npm run dev`/`electron-vite`）或「任一同族实例在场」作阻塞判据——任何 offset 实例都会命中，等于零容忍（f17 门禁前科）；门禁只判**本实例槽位口段 + 资源阈值**。以旧口径阻塞者，按**策略因缺陷**登记。

**offset 领用（各自隔离 + 登记防撞号）**：

- 每实例以 `EUREKA_SPECTRUM_OFFSET=<N>` 领用独立 offset；端口谱 vite = 5173+N / cdp = 9333+N / api = 23333+N；**避开 f17 保留段（保守块 offset 1~10：撞 vite 5175-5183 / cdp 9334-9343 / 23335-23344）与近期已用槽**；CDP 一律连**本实例口**（9333+N），不连 baseline 9333。核/桥为全机共享资源，不随 offset。
- **领用登记机制（episode B 双方共识采纳 B 落点；F20 无异议）**：落点 = `test_reports/instances/OFFSET_REGISTRY.md`——① 与登记对象同域相邻（`dev-<offset>/`、`runtime_ports_dev-<offset>.json` 同目录树，核对 = 列邻域）；② 领用/释放为高频操作，不适配 rules-6 变更档模板与 s0401 交接锚点写前闸门；③ 跨支线默认可读可写（证据域惯例）。**呈人类备案 + 治理归类确认**（`test_reports` 属证据域、非 §4.1 自建资产路径；episode B §10.3 / §11.1）。**登记表 = 计划面**（append 式：领用登记 / 关闭释放，保留行不删）；**运行期事实面 = `test_reports/runtime_ports*.json` + 实际监听 owner，冲突时以事实面为准**。
- 完整选项对比与表格式 → 族实例手册 §B-增补12（B-66）（原 A/B 选项对比见 W10-4a2 草案 §四）。

**预算与 spawn 门**：

- 单实例 ≈ **2.6GB**（WS 总和）/ 15 进程（净增稳态 ~1.6GB、启动峰值 ~2.9GB、boot ~80s）；当前背景安全 **N=3**、推荐 **N=4**（N=5 贴线、N=6 超；背景变化按手册公式重算）。
- **spawn 前必须检查空闲内存**（硬门 ≥6144MB、软目标 ≥8192MB）；**实例串行启动**（启动峰值 ~2.9GB/台）；不满足时先受控关闭自有冗余实例或进入协调，**不得盲启**。

**共享核 / 桥容量与运行期权威**：

- 全机共享 **1 核 + 1 桥**；桥容量参数单点定义（`u0_capacity_params.py`）：worker = **24** / SSE 池 = **48** / HTTP 池 = **32**（SSE = 2×worker；env 统一 `EUREKA_BRIDGE_` 前缀，旧名兼容）；**listen backlog = 128**（`EUREKA_BRIDGE_LISTEN_BACKLOG`，置 5 = 逐字节旧行为回退；2026-10-08 W10-5 落地）。**容量参数（含 backlog）只许在该单点定义/读取，各文件不得就地写常量**（F20 §9.3-② 建议 → W10-5 落地）。
- **连接层计数器可观测**：桥 `/healthz` 增量 `bridgeCounters`（accepted / rejected / queueDepth / queueDepthMax / workerBusy / workerCapacity / listenBacklog；add-only，向后兼容）——饱和/拒连归因不得只靠客户端 `fetch failed` 反推（内核级拒连服务端不可见 = 诚实边界；F20 §9.4 建议 → W10-5 落地）。
- **桥生命周期（方案 (b) 独立桥看护）**：桥脱离任一 `start_dev` 树（独立 launcher `u0_bridge_standalone.py` + 自动重启 + sidecar 登记；过渡 = 精确单 PID 受控重载 + 协同通告窗口；回退 (a)；runbook = W10-5 档）——桥不再随任一栈生灭连带全体 attach 实例（episode B §10.2-3 共识）。
- 「共享核 = 4096」为**默认参考值而非事实**：多栈共存下核口以 **`test_reports/runtime_ports*.json`（运行期唯一权威）+ 实际监听 owner 为准**（本工程已实证 4096→4097 漂移）；桥 `bridge_instance.json.kernelBaseUrl` 与实例解析口须一致。
- **重启/替换共享核或桥 = 影响全部支线**（他路会话面重置）⇒ 必须走协调（见下），不得单方执行。

**测试装置禁可见窗（人类观感红线）**：

- 一切测试装置（探针/轮询/守护/脚本）spawn 子进程**必须带无窗旗标**（py `creationflags=0x08000000`；node `windowsHide`）；**历史一次性装置复用前先补旗标**。未加旗标的周期性装置会在桌面持续弹窗（反例：F20 live 110s 轮询装置——人类已明令「不允许再出现不断弹窗」）。
- 看护闸（`ps_burst_guard.py` 类：ctypes EnumWindows + `SW_HIDE` + 窄签名 + 记账）**仅作兜底应急**，不替代源侧旗标修复（根修在装置归属方，hand-off 跟踪）；零窗验收仍按 §4.13 器械自检纪律**停看护生拍**。

**跨支线清场禁忌（N-A）**：

- 清场/受控重载**只许按自己启动的 PID 树或其端口 owner 定位**；**禁止按进程名（如 `start_dev`）全局匹配终止**——同名进程可能属于他路；连带杀 launcher 会断其 stdout 管道（EPIPE 风暴）使其「**看似在跑、实则降级**」（CDP 挂起、注入失效）。
- 实例健康度判据须含 **stdout/日志活性（EPIPE 计数）+ CDP 可连性**，不只看进程存在；发现降级 ⇒ 受控重启自有实例，**不复用降级实例**。
- **跨线重载/清场前协同通告（F20 §9.3-① 建议；episode B §10.2-2 共识）**：任何跨线重载 / 清场 / 共享面（核/桥）重启或替换前，必须先发协同通告（episode 锚点 / 人类转达）并取得对方 ack 与避让窗口；**「只杀自身 PID 族」与「先通告」为并列双条件**——2026-10-08 两侧均声明零 kill 他路仍发生连带（仅自律不足）。

**压测 / 批量任务资源护栏**：

- 一切压测 / 批量 / 循环 / 饱和类装置内置护栏：**并发 ≤256**；所有连接**带超时且必关闭**；逐步记录本进程 RSS / 系统 avail。
- **单进程 RSS >1GB 或系统 avail <6GB ⇒ 立即断言停手上报**；**禁无界循环 / 无界集合**；测试进程 **join 全部设超时**（承 W10-2 停滞教训）。
- 背景：2026-10-08 17:13 整机意外关机（Kernel-Power 41；**归因未定**）后确立的**预防性硬约束**；W10-5 执行零告警（RSS ≤77.6MB / avail ≥15.03GB）。

**协调触发（跨支线协同 → cross-branch-coordination skill）**：

- 出现以下情形，**不得单方强推、也不得停手空等**：① 资源预算不足（avail < 6144 持续，或并行需求超 N=3~4）；② offset/端口撞号；③ 共享核/桥故障或需重启/替换共享面；④ 其他跨支线共用面冲突。
- 一律按 **`cross-branch-coordination` skill**（`.opencode/skills/cross-branch-coordination/`）执行跨线协同：**落协同锚点 → 逐级请示 → 涉争面冻结 → 共识或呈人类**；未决不得私了。

> **引用链（一跳可达）**：操作性明细（预算公式 / 登记表格式 / 清场判据 / 注入配方硬化 / SSE 头延迟口径 / 治理对账退出指纹 / **backlog 分型判据 / 资源护栏**）→ 族实例 [10_机器活测与对账手册.md](file:///d:/eureka_agent/.trae/documents/工艺锚点族/10_机器活测与对账手册.md)（§B-增补12）；证据 = W10 四批（[w10_1](file:///d:/eureka_agent/test_reports/f21/r10/w10_1/) / [w10_2](file:///d:/eureka_agent/test_reports/f21/r10/w10_2/) / [w10_3](file:///d:/eureka_agent/test_reports/f21/r10/w10_3/) / [w10_5](file:///d:/eureka_agent/test_reports/f21/r10/w10_5/)）；协同锚点 = [episode A：桥容量与停止链收敛](file:///d:/eureka_agent/.trae/documents/20261008_模块0_F20F21_桥容量与停止链收敛协同.md) + [episode B：多开共存与清场纪律](file:///d:/eureka_agent/.trae/documents/20261008_模块0_F21F20_多开共存与清场纪律协同.md)（§11.1 共识 7/7 + §12 F20 ack）；立案与背景档 = [20261008_模块0_多开并行活测能力落实.md](file:///d:/eureka_agent/.trae/documents/20261008_模块0_多开并行活测能力落实.md) + [20261008_模块0_桥容量参数化增强.md](file:///d:/eureka_agent/.trae/documents/20261008_模块0_桥容量参数化增强.md) + [20261008_模块0_蓝窗风暴再发与F20轮询源抑制.md](file:///d:/eureka_agent/.trae/documents/20261008_模块0_蓝窗风暴再发与F20轮询源抑制.md) + [20261008_模块0_桥backlog与独立看护收敛.md](file:///d:/eureka_agent/.trae/documents/20261008_模块0_桥backlog与独立看护收敛.md)；崩溃事件取证 = `test_reports/f21/r10/w10_4/crash_evidence_20261008.md`；规范正本 → `rules-8`（§4.3 第四级）。

### 4.16 实验/活测资源护栏（防系统崩溃与 agent 呆滞；2026-10-08 人类授权，v30；v31 补适用范围；v32 补单次测试时限；**v35 修正并行误读〔并行不设限〕+ 脚本 deadline 纪律**）

> 背景：2026-10-08 单日内**两次整机崩溃重启**（`17:14:25` / `~20:14:01`），均发生于 **F20 支线执行重度资源操作**时——并存 **2 套 dev 栈 + 2 核 + 2 桥 + 多个 subagent（各 = 独立 opencode 会话）+ playwright 浏览器 + 长监听循环**。人类裁决（2026-10-08，语义保真）：「已经发生了多次系统彻底坏死崩溃的情况……多次的系统崩坏就是大概率由 F20 支线带来的……做好护栏，必要时向我申请增强 AGENTS.md……**我不想再看见任何系统爆炸、agent 运行直接呆住的事故**」。本节为**全局强制约束**。

**资源量级（实测）**：单 dev 实例 ≈ **2.6GB**（electron-vite node 单进程 ~1.4GB）；核 ≈ **1GB**；**每个 subagent = 一个独立 opencode 会话 ≈ 0.9GB** + 常带 playwright 浏览器；桥 ≈ 60MB。

**七条硬约束**：

1. **单一重栈**：任一时刻**最多 1 套本支线重实例**（复用共享 env，或仅 1 个 self-iteration 实例）；**起新栈前必须先停旧栈**并确认端口 / 进程清零（**禁并存 2 套 dev**）。
2. **spawn 前资源门**：`空闲内存 ≥ 6144MB`（目标 8192MB）**且**本支线无其它重实例在跑；不满足**不得 spawn**。
3. **并行委派（subagent）**〔2026-10-11 修正；原「subagent 预算：并发 ≤2」为误读〕：资源护栏**不构成并行度上限**——**并行应最大化利用以提高工程进度**；规划 / 编排（spec / tasks / 批次）时**逐点评估可并行性，能分点即分点，高效并行委派不同 subagent 逐点攻坚**（必要时落实到具体工程计划）；**不设固定并行数自限**（并行上限已由 2026-10-05 人类授权解锁）。成本纪律仅两条：**优先 resume** 同一子会话、纯只读 / 短任务用**不起会话的轻量方式**。实际资源约束以**资源余量**为准（规则 2 spawn 门 + 规则 7 动态监控，不设固定数字）。〔原文保真〕原第 3 条：「**subagent 预算**：并发 **≤ 2**；**优先 resume** 同一子会话；纯只读 / 短任务用**不起会话的轻量方式**（不滥用 subagent）。」
4. **禁无界循环 / 脚本 deadline**〔2026-10-11 强化；2026-11-06 v46 补“代码级时间墙”〕：监听 / 轮询**一律短周期单发**（单次检查即退出），**禁止 `sleep N` 长循环**（占会话、中断即丢、易呆滞）；**一切脚本 / 循环 / 批处理装置（含测试探针）必须内建时限（deadline）或迭代上限 + 超时即停 + 资源阈值断言**——**禁止无界循环、禁止无 deadline 挂跑**；**资源护栏的实际靶点 = 失控脚本循环，而非并行度**；超限无条件停手上报（承规则 7）。**时间墙必须是代码级**（脚本内 watchdog + 可中断等待 + stall 判定 + finally 清理；见 §4.13 v46）；**仅外部 shell / `subprocess.run(timeout=)` 不算**。**所有正式测试执行须经 §4.13 F40 唯一入口适配器**（`test_reports/_harness/test_entry_adapter.py`）；**无代码级时间墙或未获批超墙 = 第一等工程事故（P0）**。〔原文保真〕原第 4 条：「**禁长阻塞循环**：监听 / 轮询**一律短周期单发**（单次检查即退出），**禁止 `sleep N` 长循环**（占会话、中断即丢、易呆滞）。」
5. **收尾即清**：实验 / 活测结束**立即精确清理**自起的实例 / 核 / 桥 / 浏览器（**按 PID / 进程组，禁树杀、禁按名**）。
6. **playwright 卫生**：`connect_over_cdp` **超时即放弃该路径**（不重试悬挂），改用既有探针连接法；确保 browser `close`。
7. **崩溃即停 + 上报**：出现 `CPU 100%` 持续 / `avail < 6144MB` / 资源趋势恶化 ⇒ **立即停手、不叠加新负载、上报人类**。

**适用范围（v31 澄清，2026-10-08 人类裁决）**：本节约束对象 = **测试装置 / agent 自身的监视、轮询、守护、监听循环**（防其挂长循环占会话 / 呆滞）；**被测对象（DUT）的场景工作负载**——即为验证某项行为而**故意让被测 agent / 系统运行的长任务**（如「停止语义」测试中模拟长任务的 `sleep`）——**不在本节限内**（否则规则将自锁测试场景）。判据 = 该循环是**观测 / 等待**用途（受本节限）还是**被测行为本身**（不受本节限）。

**单次测试时限（v32，2026-10-08 人类裁决，硬上限）**：任何**单次测试 / 复跑**必须 **≤5 分钟**；**超 5 分钟无论何因一律禁**（不得以「窗口难等 / 环境苛刻」等理由放行）。测试 / 探针设计须**内建于该时限内**（缩短单轮时长、减少单次轮数、拆分为多次 ≤5min 的独立跑）。**确需 >5min 的单轮，必须显式向人类澄清必要性并请示显式授权豁免该特定轮次**——未获授权不得执行。

**与既有节的关系**：本节为**支线执行面**资源纪律（全局）；§4.15「多开并行活测纪律」管**多支线并行**；§4.15「压测/批量任务资源护栏」（≤256 / RSS 1GB / avail 6GB / join 超时）为**装置级**子集。三者叠加生效。

### 4.17 拓扑与委派动态优化（五要点 · 2026-10-20 人类授权，v38）

> 本节为**最高优先级**的委派/拓扑纪律；判据与两侧 `rules-7-b` §三同源，本节只承载摘要与一跳指针（正文以 §三 为准）。**任何一轮推进、任何一层 subagent 均适用**——不是只认字面派发，而是把「当前 topology 是否仍最优」作为委派前的默认自问。

1. **组级语义层正类**：工作组 **≥2 个叶**共享①下游消费的组级产物（基线 / 口径 / 收口包 / 设计基线），或②同一装置窗口 / 写面时，**必须**建中层语义层（group lead，**由子代理承载，主线程不兼任**）；**叶有独立闭合判据，单独不构成直派理由**；**单 WP 自身下游产出不构成组级共享**。无组级契约、无共享窗口的单 WP 才直派叶（防空壳层）。
2. **每轮拓扑复核**：批次开始/结束、关键检查点、阻塞解除、资源变化时，**必须显式回答**串并行 / 嵌套深度 / 并行宽度 / 装置通道是否仍最优；否则先调 topology 再派活。
3. **现状变化驱动锚点调优**：现状 / 锚点 / 裁决变化时，**必须显式评估** spec / topology / tasks / checklist 是否调整。**渐进明细是复杂长程任务的客观属性**；锚点会滞后但仍任务级约束锚点，调优按 `rules-5` 更新——**不得以「锚点/规划没写」为由拒绝调优**，也不得把责任推给人类（除非特定 topology 结构需人类裁决）；**架构分叉 / 契约取舍 / 不可逆路径 / 冻结锚点，仍按 §4.11 与 rules-5 §4.4 呈裁**。
4. **资源充足时最大化进度**：资源门通过时，尽最大可能选择恰当闭包 / 深度 / 宽度 / 中层集群；这是**主线程的核心命题与不可推卸义务**。**最大化不豁免 `[V]` / GN-004 / 资源门 / ≤5min / 停止上报**；资源紧张时减宽度 / 串行化 / 缩分片，不得删除语义层。
5. **中层自主再分拆**：中层语义层（非叶）获得抽象委派后，若增加下级中层抽象能提升进度或闭包质量，**有权主动向下创建 / 拆分中层或扩张叶**；这是该中层的**不可推卸责任**。再分拆须过三问、登记 `task_id` 与组级包，不得越级宣称闭合；**遇 K4/K7 闸门返回闸门包，不得以责任为由自行裁决**；涉他支线/共享面按 §4.15 与 TSL 协同。

> **一跳指针**：正文与判据 → `.opencode/rules/rules-7-b.md` §三 / `.eureka/rules/rules-7-b.md` §三（两侧逐字一致）；派发伪代码 → `rules-0` §四-4；本次漏判复盘 → `.trae/documents/20261020_模块0_委派语义层漏判复盘.md`。
>
> **元纪律一跳指针（2026-11-04）**：每层自省的元纪律 → `rules-7-b §四`（双侧逐字）；拓扑前提仪式 → `G0-zero-mask-meta-discipline-ritual` skill（`.opencode/skills/` 与 `.eureka/skills/`；测试工程 `D:\机械化内存整理` 与 `D:\opencode与deepseek原生输出测试` 同版）。本节只给指针，不复制正文。

---

## 五、架构概览

### 5.1 三层可插拔

**Prokaryon 能力层（透传核） / Eukaryon 治理层（自建） / 表现层（Cherry 1.9.13 基底）**：核能力原样透传，治理层以可插拔中间层形态接入，表现层基于 Cherry 1.9.13 定向改造承载交互。

### 5.2 Unit 职责（U0-U7 + U5'，共 9 个）

| Unit | 模块目录 | 一句话职责 |
|------|---------|-----------|
| U0 | `模块0_核适配层` | 唯一碰核的 Unit，封装一切对 OpenCode 核的调用（订阅事件 / 发 prompt / reply 裁决 / 拉 subagent） |
| U1 | `模块1_治理事件日志` | 以"治理决策"为单元的 append-only 日志，全系统留痕脊梁 |
| U2 | `模块2_状态投影引擎` | 消费事件流投影出"做到哪了"的语义状态，只读不干预 |
| U3 | `模块3_控制面闸门` | 经 reply 通道注入阻塞决策，唯一执行干预口；寄载资源治理边界声明层 |
| U4 | `模块4_契约与校验器` | 契约冻结/版本化 + 契约/锚点/证据/顺序的 schema 校验 |
| U5 | `模块5_独立评测调度` | 拉起身份隔离的 GN-004 subagent 做无知之幕审查 |
| U5' | `模块5p_Subagent治理域` | 状态主权 + 提交-验证-接受 + 责任追溯 + 三族权限差异化 |
| U6 | `模块6_人机信号网关` | 治理输出唯一出口：结构化 EC-6/EC-7 信号（NotifyUser L2 / AskUserQuestion L3） |
| U7 | `模块7_档位配置器` | 常规/狂奔、行动/工作台沉淀为正交配置，ruleset preset 编译为 U3 策略 |
| —（T14.5 新增，无六稿 Unit 对应） | `模块8_IDE协同面` | eureka 自有 TS 前端模块（2026-09-03 人类裁决）：IDE 面板全部前端资产 + monaco/xterm 依赖，独立 vite 库模式构建（@eureka/ide-panel，react externalize 防双实例），cherry 渲染层仅以 vite alias + Dock 入口薄挂点消费其 dist |
| —（2026-10-25 新增，无六稿 Unit 对应） | `模块12_集群树可视化` | eureka Agent 会话可视化前端模块（集群树 / 回合归档 / 详情 / 终止 UI），独立 `@eureka/cluster-tree`；cherry 仅保留 trigger + Mount + vite alias，模块12 `src` 不导入 cherry；#21 治理族 subagent 一律同回合续接 |

### 5.3 治理 agent 三族

**Geass（契约）/ Homura（状态）/ GN-004（评测）** 三族架构相同（都是 OpenCode subagent）、治理配置不同（独立 `AgentConfig.permissions` + `tools`）——是「带治理配置的 subagent 特例」，**非三套代码**。配置与提示词落点：`模块3_控制面闸门/agent_config/Geass/`、`模块2_状态投影引擎/agent_config/Homura/`、`模块5_独立评测调度/agent_config/GN-004/`（2026-08-28 三族标准名全局统一：目录与配置文件均已重命名为标准形）。

### 5.4 核心抽象：Madoka（eureka 模式抽象）

**定义（2026-10-16 人类澄清，权威）**：**Madoka = 「罩着 eureka 的一切」的抽象层 = eureka 相对 chatbox 的差异总和**（madoka 就是 eureka 启闭的抽象——机械化的机制 / 运作逻辑 / UI、乃至治理 agent，皆在该抽象层上）。**启闭 eureka = Madoka 抽象层的开关**（开 = Madoka 生效〔满血 eureka〕；关 = Madoka 不发生〔纯 chatbox〕）。**现行 `madoka_compiler` / `madoka_orchestrator`（权限规则 + 治理派发）仅其治理子部分**——渲染层 eureka UI · 主进程核通路 · 核配置（`agent.eureka` + 三族 + prompt）· U0 桥 · 实例亦各为其子部分；档位（贤者/疯狂）属该治理子部分，仅 eureka 态下有意义。

> **2026-10-16 定义登记（人类授权）**：本节为「Madoka 抽象」权威定义落点，修正"madoka 仅 = 模块3 权限编译器"的窄化理解；口径与 `.trae/specs/s5-finalization/spec.md §1.1` 逐字一致。核心资产写，经人类本轮显式授权 + s0401 闸门判定（路径归类 = 核心资产 / 判定 = ALLOWED〔人类显式处理〕）。**口径收尾（2026-10-16）**：§四-4.6「治理实现」表述（三族 = Madoka 抽象层内治理子部分）与 §〇「感知不到 Madoka」的旧语境补注已同步对齐本节定义。

---

## 六、当前阶段指引（S4.5 已闭合；S5 阶段 E · W1 进行中）

> **2026-11-04 状态（唯一权威 = [current-note.md](file:///d:/eureka_agent/current-note.md) §七字段）**：S4.5 已闭合（MVP-1）；S5 阶段 E 进行中——W0 f23 闭合；W1 主线条件闭合（f24 条件 / f31 审计 / f30 / f33）；W1-β 未闭合；活跃 f25/f26/f27/f28/f29/f34/f37/f38。本节以下两段为历史口径（原文保留，路由 → note/28）。

> **〔历史口径 2026-10-13 ~ 10-18，原文保留；路由 → note/28〕状态**：S0/S1「能动」/S2「不忘」/S2-b/S3a「拦得住」/S3b「审得出」全闭合。**S4.5（=S4 协同 MVP-1）= 已闭合（2026-10-13 人类裁决「S4.5正式全部闭合」）**：T1~T18 全闭合（T17 四场坐签由 f13 机械活测承载〔14 达成 / 8 部分达成 / 0 无证据；人类 2026-09-30 批准代录〕；T18 收口 = 2026-10-13 批：回归总对账 + 缝接表 v5 + 三件套终态 + GN-004 T3〔合并交付前审查〕+ 人类批准 MVP-1）；收敛 task F16~F22 全部闭合（F16 10-05 / F18 10-05 / F19 10-07 / F17 10-09 / F20 10-10〔含协同〕/ F21 10-12 / F22 10-08〔裁决〕）；F20 运行态修复批 1~4 已闭合（2026-10-13）。**F7 支线**：G-0~G-6b 全闭合（G-6b 人类 V2 批准）、G-7a 机械回归实测闭合、G-7b R1 三段 + R2 全通过；**人类 2026-09-14 裁「暂当 F7 完毕」**；M7 黄档维持。**支线（f8~f14）全闭合**：f8（有条件闭合）/ f9（2026-09-22 人类 [V] 批准）/ f10（2026-09-20）/ dev 提速 + F11（2026-09-20）/ F12 锚点体系建立（K3 警示放行闭合）/ f13 基建全谱扫测（2026-09-30）/ f14 会话层抽象（2026-10-04）。**残余与挂起项**（T17 8 部分达成 / T16 残余 / f13 呈人类 7 条 / f14 E51-b+I9-#4 / F19 P2c / F20 批1~4 残余 / F21 残余 / F22 后续可选）→ 以 [current-note.md](file:///d:/eureka_agent/current-note.md) 七字段④为唯一权威清单。〔原文保真〕本段旧表述（T16/T17/T18 未闭合口径 + f8~f14 分列 + F19 收口态等）全文 → note/25 §三。

> **一级事故警示（2026-10-17，P0）**：S5 W1 主会话把「独立性纪律」误读为「能力缺失」，由主线程直接发叶，越过 S5「主线 → 支线（闭包单元）」层；其中 f24/f30 的内部分层被压平，f27/f31 内部扁平本身不是缺陷。**纠正口径**：① 嵌套委派默认可用（`general` 有 `task` 权限，`subagent_depth` 已启用）；② 子代理可在自身委派范围内自行发起并闭环 GN-004 审查；不得越级自行宣称闭合；③ 越级闭合 / 人类裁决点 = 返回闸门包 → 上级裁决 → 同一 `task_id` 续接；④ 嵌套子任务 `task_id` 由拉起方捕获、上级链式登记；⑤ **深度自定、不设上限**——层数由闭包结构涌现（准入三问逐层过），规范文本不得固定级数（如「L1→L2→L3 三层」）。**整改支线 = [f32-guidance-reconciliation](file:///d:/eureka_agent/.trae/specs/f32-guidance-reconciliation/spec.md)**；事故档 = [20261017_模块0_规则载体误导一级事故.md](file:///d:/eureka_agent/.trae/documents/20261017_模块0_规则载体误导一级事故.md)。**任何多级委派必须按上述口径执行，不得再以「能力受限 / 中层无用」压平，亦不得以固定级数（如「三层」）表述或规范委派深度。** **f32 已闭合（2026-10-18 人类批准「批准F32闭合」；追加批：P0 清除 / 二次更正 / 清污——闭合登记 = f32 `ledger/closure.md §六`）。**

> **接续入口**：**唯一权威现状源 = [current-note.md](file:///d:/eureka_agent/current-note.md) 七字段**（本节只给结论级摘要，不重复）。S4.5 已闭合（2026-10-13）；S5 阶段 E：W0 f23 闭合（2026-10-17）、W1 主线条件闭合（2026-10-21）、W1-β 未闭合、活跃 f25/f26/f27/f28/f29/f34/f37/f38；F15 预定未启动。残余清单 = current-note 七字段④（各族/各支线 note 为唯一进度源；F7 口径见 [f7 spec](file:///d:/eureka_agent/.trae/specs/f7-watcher-optimization/spec.md) §七 + tasks Task 7b〔历史〕）。**实现工艺锚点（第四类）落点（一跳可达）**：手法/陷阱明细 [10_机器活测与对账手册.md](file:///d:/eureka_agent/.trae/documents/工艺锚点族/10_机器活测与对账手册.md) · 规范正本 [`rules-8`](file:///d:/eureka_agent/.trae/rules/rules-8.md) · 分类原理与术语族纲 [00_核心理论_锚点分析与分类理论.md](file:///d:/eureka_agent/.trae/documents/理论存档_锚点体系/00_核心理论_锚点分析与分类理论.md)；**多开并行活测纪律（2026-10-08 v29）→ 本文件 §4.15（规则语义）+ 族实例 §B-增补12（操作明细）**。留痕/路由历史 → [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md)。〔原文保真〕本段旧表述全文 → note/28。

### 6.1/§6.2 S2 执行必读输入（已归档）

原 §6.1（S2 执行必读输入 14 项）与 §6.2（参考资料）系 S2 执行期清单，S2 已于 2026-08-13 闭合——2026-09-04 锚点优化抽离至 [.trae/documents/archive/anchors/note/07_AGENTS_S2执行必读输入.md](file:///d:/eureka_agent/.trae/documents/archive/anchors/note/07_AGENTS_S2执行必读输入.md)（原文保真，回溯用）。
