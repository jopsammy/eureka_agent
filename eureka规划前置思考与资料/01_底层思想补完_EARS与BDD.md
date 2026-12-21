# 底层思想补完：EARS 与 BDD

> **定位**：本文件补齐 [00_规划框架研究报告.md](00_规划框架研究报告.md) §2 谱系图的"更底层"两源——**EARS**（需求句式方法论）与 **BDD**（行为驱动开发）。
> **产出于**：2026-10-10。
> **结论先行**：
> - **EARS = 底层思想/方法论**（源自 Rolls-Royce 航电需求工程），**没有**"框架"意义上的组合套件，只有零散工具（已收录，见 §3）；因此以本文档承载其正文。
> - **BDD = 有名有姓的框架群**（Cucumber/Gherkin、Behave、pytest-bdd、Reqnroll…），**已全套拉取**（见 §4 与本文件夹 `frameworks/bdd/`）。

---

## 1. 二者在整个体系中的位置

```
需求工程传统（严谨句式）
  ├── EARS (2009, Rolls-Royce)  ── WHEN/WHILE/WHERE/IF … THE SYSTEM SHALL …
  │        └── 被 AWS Kiro 直接采用为 requirements.md 的句式
  │
软件工程传统（可执行规格）
  └── TDD ──► BDD (2003-2006, Dan North) ── Gherkin DSL: Given/When/Then
           └── 被 GitHub Spec Kit 采用为 Acceptance Scenarios 句式
           └── 被 OpenSpec 部分采用（Scenario 用 WHEN/THEN）

二者汇流 ──► SDD 框架（Kiro / Spec Kit / OpenSpec / BMAD / agent-os）
           └──► Trae `/spec`（取 OpenSpec 正文 = 上述句式 + delta 结构）
```

一句话：**EARS 提供"需求该写成什么句式"（规范语言层），BDD 提供"规格如何被执行为测试"（可执行层）**；SDD 框架把两者包进"需求/设计/任务"的规划流程。三者不是同一层的东西。

---

## 2. EARS（Easy Approach to Requirements Syntax）

### 2.1 是什么 / 从哪来

- **性质**：一种**约束自然语言需求**的书写语法（结构化句式 + 规则集），**不是软件框架、不是工具、不是库**。
- **来源**：Alistair Mavin 及同事在 **Rolls-Royce plc** 分析喷气发动机控制系统适航法规时提炼；**2009 年发表于 IEEE RE'09**（International Requirements Engineering Conference）。
- **动机**：无约束的自然语言需求模糊、歧义、冗长；EARS 用少量关键词 + 固定语序（符合时间逻辑）把需求"轻约束"成可读、可测的形式。对非英语母语作者尤其有效。
- **采用者**：Airbus、Bosch、Dyson、Honeywell、Intel、NASA、Rolls-Royce、Siemens 等；多国高校授课。
- **官方指南**：`https://alistairmavin.com/ears/`（作者本人站点）。

### 2.2 通用结构

```
While <可选前置条件>, when <可选触发器>, the <系统名> shall <系统响应>
```

**规则集（必须满足）**：`前置条件 0..n` + `触发器 0..1` + `系统名 = 1` + `系统响应 1..n`。

### 2.3 五种（+复合）模式（EARS 精髓）

| # | 模式 | 关键词 | 句式 | 例 |
|---|---|---|---|---|
| 1 | **Ubiquitous**（普适） | 无 | `The <系统> shall <响应>` | The mobile phone shall have a mass of less than XX grams. |
| 2 | **State-driven**（状态驱动） | `While` | `While <前置>, the <系统> shall <响应>` | While there is no card in the ATM, the ATM shall display "insert card to begin". |
| 3 | **Event-driven**（事件驱动） | `When` | `When <触发>, the <系统> shall <响应>` | When "mute" is selected, the laptop shall suppress all audio output. |
| 4 | **Optional feature**（可选特性） | `Where` | `Where <含特性>, the <系统> shall <响应>` | Where the car has a sunroof, the car shall have a sunroof control panel on the driver door. |
| 5 | **Unwanted behaviour**（异常行为） | `If / then` | `If <触发>, then the <系统> shall <响应>` | If an invalid credit card number is entered, then the website shall display "please re-enter credit card details". |
| 6 | **Complex**（复合） | 组合 | `While <前置>, When <触发>, the <系统> shall <响应>` | While the aircraft is on ground, when reverse thrust is commanded, the engine control system shall enable reverse thrust. |

> 记忆口诀：**普适无词、状态 While、事件 When、可选 Where、异常 If/Then**。

### 2.4 与 SDD 框架的接口

| SDD 框架 | EARS 痕迹 |
|---|---|
| **Kiro** | `requirements.md` **直接就是 EARS**：`WHEN … THE SYSTEM SHALL …`（= 模式 3，事件驱动） |
| **OpenSpec** | `#### Scenario:` 用 `- **WHEN** … - **THEN** …`（≈ 模式 3 的简化，动词从 SHALL 弱化为 THEN） |
| **Spec Kit** | `Acceptance Scenarios` 用 Given/When/Then（来自 BDD，见 §4），`Functional Requirements` 用 `System MUST`（= EARS 的 shall 同义 RFC-2119 化） |
| **Trae `/spec`** | 继承 OpenSpec：`SHALL` + `WHEN/THEN` |

### 2.5 EARS 相关"可拉取资料"（已收录）

EARS 本源是方法论，无"套件"，但有轻量工具/资料，已拉取：

| 资源 | 位置 | 说明 |
|---|---|---|
| **EARS-SPECS**（VS Code 扩展） | `frameworks/ears/EARS-SPECS/` | 作者 David Cockson；提供 EARS 语法高亮、**每种 EARS 模式的 snippet 模板**、侧栏自动分类需求。是把"五模式"落成可复用模板的最实用资料 |
| **coolparadox/ears** | `frameworks/ears/ears-coolparadox/` | 一个 EARS 小工具/笔记仓 |
| （参考，未克隆） | `https://speckit-community.github.io/extensions/ears` | Spec Kit 社区 EARS 扩展（author/lint/convert 需求） |
| （参考，未克隆） | `https://alistairmavin.com/ears/` · Wikipedia `Easy_Approach_to_Requirements_Syntax` | 权威定义 + 原始论文索引 |

---

## 3. BDD（Behavior-Driven Development）

### 3.1 是什么 / 从哪来

- **性质**：一套**软件开发方法论 + 配套框架群**（有 DSL、有解析器、有运行器、有生态）。
- **来源**：**Dan North** 于 2003–2006 提出（"Introducing BDD"，2006），从 TDD 演化而来，强调用**领域通用语言（Ubiquitous Language，借自 Eric Evans 的 DDD）**描述行为，让业务与非技术角色能参与。
- **核心主张**：**outside-in**（从外部行为向内驱动实现）；规格即测试（**executable specification**）；对话优先于文档。
- **三实践（Cucumber 归纳）**：**Discovery**（探索，用 Example Mapping 等）→ **Formulation**（用 Gherkin 表述）→ **Automation**（自动化执行）。对应经典"三好友（Three Amigos）"：业务、开发、测试共写验收标准。

### 3.2 Gherkin —— BDD 的规格语言（"底层思想"的可执行形态）

Gherkin 是 BDD 的领域专用语言，`.feature` 文件用关键词结构组织。**关键关键词**：

| 关键词 | 作用 |
|---|---|
| `Feature` | 顶层功能描述（一文件一个） |
| `Rule`（Gherkin 6+） | 一条业务规则，聚合其下 Scenario |
| `Example` / `Scenario` | 一个具体示例（= 一个测试），3–5 步为宜 |
| `Given` | 初始上下文（把系统置于已知状态；过去式） |
| `When` | 事件/动作 |
| `Then` | 期望结果（**只应断言可观测输出**） |
| `And` / `But` / `*` | 连接同类步骤 / 列表化步骤 |
| `Background` | 所有 Scenario 共享的 `Given` |
| `Scenario Outline` / `Scenario Template` + `Examples` / `Scenarios` | 参数化表格驱动的多场景 |
| `"""` / 反引号（Doc Strings）、`|`（Data Tables） | 给步骤传大段文本 / 表格数据 |
| `@tag`、`#` 注释 | 分组、注释 |

**核心结构**：`Given(上下文) → When(事件) → Then(期望结果)`；Gherkin 支持 **70+ 种自然语言**（首行 `# language: xx`）。

> **与 EARS 的关键差异**：EARS 是**需求书写句式**（给人读、给审查），BDD/Gherkin 是**可执行规格**（被运行器解析并绑定 step definition 自动执行）。EARS 的 `WHEN … SHALL …` 是一条需求；BDD 的 `Scenario` 是一个**可运行测试**。

### 3.3 BDD 框架群（已全套拉取）

| 框架 | 语言/平台 | 位置 | 说明 |
|---|---|---|---|
| **Gherkin** | 跨语言（DSL 解析器） | `frameworks/bdd/gherkin/` | **语法/解析器本体**（多语言实现同一套 grammar）——BDD 的"提示词/语法"根基 |
| **Cucumber-js** | JavaScript / Node | `frameworks/bdd/cucumber-js/` | JS 参考实现 |
| **Behave** | Python | `frameworks/bdd/behave/` | 最流行的 Python BDD 框架 |
| **pytest-bdd** | Python | `frameworks/bdd/pytest-bdd/` | 把 Gherkin 场景接进 pytest 生态 |
| **Reqnroll** | .NET | `frameworks/bdd/reqnroll/` | SpecFlow 的社区继任者（.NET BDD 事实标准） |

**其余知名实现（未克隆，备查）**：cucumber-jvm（Java）、cucumber-ruby、JBehave、Serenity BDD、Behat（PHP）、Codeception、Gauge、Karate（API BDD）、FIT/FitNesse 系。

### 3.4 BDD 与 SDD 的接口

| SDD 框架 | 借自 BDD 的部分 |
|---|---|
| **Spec Kit** | `spec.md` 的 **Acceptance Scenarios: Given … When … Then …** 直接是 Gherkin 句式 |
| **OpenSpec / Trae** | `#### Scenario:` 是 BDD 的 Scenario 概念，但句式简化为 WHEN/THEN（更接近 EARS） |
| **Kiro** | Scenario 用 EARS 而非 Given/When/Then |

---

## 4. 查漏补缺：还漏了哪些"知名规划框架"？

为"补完整个体系"，下列与已收录框架同级的知名项一并登记（多数未整仓克隆，按需再拉）：

| 名称 | 类别 | 与已收录的关系 | 参考 |
|---|---|---|---|
| **BMAD** | 敏捷多角色 SDD | 已收录 `frameworks/bmad-method/` | — |
| **agent-os** | 规范抽取注入 | 已收录 `frameworks/agent-os/` | — |
| **Kiro** | 商业 IDE SDD | 已收录文档 `frameworks/kiro/` | — |
| **Spec Kit** | 阶段化 SDD | 已收录 | — |
| **OpenSpec** | 增量 SDD | 已收录 | — |
| **Gauge / Behat / Serenity / JBehave / Codeception** | BDD 其他实现 | 同类，未克隆 | 各 GitHub 仓 |
| **FIT / FitNesse** | 表驱动验收测试（BDD 前身） | 思想源流，未克隆 | `fitnesse.org` |
| **EARS（Mavin）** | 需求句式方法论 | 观点源流，见 §2 | `alistairmavin.com/ears/` |
| **Cucumber（mono）** | BDD 参考实现总仓 | `cucumber/gherkin`+`cucumber-js` 已取；如需可补 `cucumber/cucumber` | — |

---

## 5. 整合谱系总图（补完版）

```
【需求工程传统】                      【软件工程传统】
EARS (2009, Rolls-Royce/Mavin)        TDD ──► BDD (2006, Dan North)
5 模式句式: While/When/Where/If…      Gherkin: Given/When/Then
"THE SYSTEM SHALL …"                  "executable specification"
        │                                      │
        │  句式                                 │  场景/可执行
        └──────────────┬───────────────────────┘
                       ▼
              SDD 规划框架（2025-2026）
   ┌───────────────┬────────────────┬──────────────┐
   │ Kiro (EARS)   │ Spec Kit       │ OpenSpec     │  BMAD / agent-os
   │ req/design/   │ (Given/When/   │ proposal +   │  (角色协作 / 规范注入)
   │ tasks         │  Then, FR/SC)  │ delta spec   │
   └───────┬───────┴───────┬────────┴──────┬───────┘
           │               │               │
           └───────────────┴──────► Trae `/spec`（取 OpenSpec 正文格式）
                                          └─► eureka 现有 spec 三件套
```

**关键定位（回到用户问题）**：
- **EARS**：底层思想（需求书写方法论）→ 已用本文 §2 补齐；工具做了"招式合集"（EARS-SPECS snippets）已拉取。
- **BDD**：真框架群 → 已拉取 5 套（Gherkin/Cucumber-js/Behave/pytest-bdd/Reqnroll）。
- 二者共同构成 SDD 框架的"句式与可执行"两块底料；SDD 框架再叠加"规划流程（需求→设计→任务）"。

---

## 6. 对 eureka 的落地建议（承接 00 报告 §7）

1. **用 EARS 五模式强化 spec 的 Requirement 写法**：现行 `System SHALL …` 可细化为 While/When/Where/If 五型，让边界/异常/可选特性成为一等句式（尤其 eureka 大量做"边界/护栏/拒绝"语义，`If … then … SHALL` 与 `While …` 极契合）。
2. **Scenario 落到 BDD 可执行层**：eureka 已有过饱和测试（通道 A）与机械活测（通道 B），可把 spec 的 Scenario 用 **Gherkin/Behave/pytest-bdd** 落成 `.feature`，实现"规格即测试"的闭环（Behave/pytest-bdd 与现有 Python 测试栈同源）。
3. **区分两层**：需求句式（EARS）用于"写清楚要什么"；BDD 用于"把规格变成会红会绿的测试"。二者不可互相替代。
```
