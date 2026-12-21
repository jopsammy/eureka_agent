# eureka 规划前置思考与资料

本文件夹用于归纳 eureka 规划体系（spec 三件套 / plan / GN-004 审查 / 锚点）演进的**前置研究资料**——把外部知名规划（SDD）框架的全套件拉下来，配上对 Trae `/spec` 提示词的原文副本，以及一份全面分析报告。

> **性质**：研究资料区，**非** eureka S0-S5 自建资产。克隆仓为外部参考（只读），不并入 `modules/`，不改动工程契约。
> **建立日期**：2026-10-10

## 目录

| 路径 | 内容 |
|---|---|
| [`00_规划框架研究报告.md`](00_规划框架研究报告.md) | **主报告**：SDD 谱系、5 框架逐项分析、横向对比、Trae 血缘定位、对 eureka 的启示 |
| [`01_底层思想补完_EARS与BDD.md`](01_底层思想补完_EARS与BDD.md) | **底层两源**：EARS（需求句式方法论 · 五模式）与 BDD（行为驱动 · Gherkin 框架群），及其与 SDD 的接口 |
| [`02_S5_Spec方法论建设总纲.md`](02_S5_Spec方法论建设总纲.md) | **S5 建设指导（关键）**：spec 方法论全盘总纲——本质/逻辑链/四锚点/T1 审查/六组件/裁决记录/开放项；S5 spec 部分建设的第一参考 |
| `trae-笔记副本/` | Trae `/spec`、`/plan` 完整提示词**原文副本**（取自 `TRAE关键工具资料文档_0422.md`） |
| `frameworks/openspec/` | **OpenSpec**（Fission-AI）全套：CLI + 13 skills + schema + 19 个 workflow 提示词 + docs + 自举 spec |
| `frameworks/spec-kit/` | **GitHub Spec Kit** 全套：10 commands + 5 templates + constitution + presets/extensions/bundles |
| `frameworks/bmad-method/` | **BMAD-METHOD** 全套：30+ skills + docs/plan + Python tools |
| `frameworks/agent-os/` | **agent-os**（Builder Methods）全套：5 commands + profiles + scripts |
| `frameworks/kiro/` | **AWS Kiro**（闭源，仅文档调研笔记） |
| `frameworks/bdd/` | **BDD 框架群**（全套）：gherkin（DSL 本体）+ cucumber-js + behave + pytest-bdd + reqnroll |
| `frameworks/ears/` | **EARS 工具**：EARS-SPECS（VS Code 扩展，五模式 snippet）+ coolparadox/ears |

## 各框架深度分析报告（独立 subagent 产出）

每个框架由一个独立 subagent 通读套件后撰写，讲人话、可快速吸收精髓。调度台账见 [`SUBAGENT_LEDGER.md`](SUBAGENT_LEDGER.md)。

| 框架 | 深度分析报告 |
|---|---|
| OpenSpec | [`frameworks/openspec/框架分析报告.md`](frameworks/openspec/框架分析报告.md) |
| Spec Kit | [`frameworks/spec-kit/框架分析报告.md`](frameworks/spec-kit/框架分析报告.md) |
| BMAD-METHOD | [`frameworks/bmad-method/框架分析报告.md`](frameworks/bmad-method/框架分析报告.md) |
| agent-os | [`frameworks/agent-os/框架分析报告.md`](frameworks/agent-os/框架分析报告.md) |
| BDD 框架群 | [`frameworks/bdd/框架分析报告.md`](frameworks/bdd/框架分析报告.md) |
| EARS | [`frameworks/ears/框架分析报告.md`](frameworks/ears/框架分析报告.md) |
| Kiro | [`frameworks/kiro/框架分析报告.md`](frameworks/kiro/框架分析报告.md) |

## 快速结论

- **Trae `/spec` 的正文格式直接来自 OpenSpec**（proposal 的 Why/What/Impact + delta 的 ADDED/MODIFIED/REMOVED Requirements，逐字同构）。
- 所有框架共享祖先：**EARS 需求句式 + "需求→设计→任务"三件套**（Kiro 奠基）。
- **delta 结构是 OpenSpec 独有指纹**；**Spec Kit 是最重的阶段门派**；**BMAD/agent-os 走多角色 / 规范注入路线**。
- **EARS 是底层方法论（无套件，仅有轻量工具）；BDD 是真框架群（Gherkin/Behave/pytest-bdd…）**——见 `01_` 文档。
- opencode 原生无 spec，但有 OpenSpec 社区插件（`opencode-openspec` 等）。

详见 [`00_规划框架研究报告.md`](00_规划框架研究报告.md) 与 [`01_底层思想补完_EARS与BDD.md`](01_底层思想补完_EARS与BDD.md)。

## 复现抓取命令（备查）

```powershell
git clone --depth 1 https://github.com/Fission-AI/OpenSpec.git      frameworks/openspec
git clone --depth 1 https://github.com/github/spec-kit.git          frameworks/spec-kit
git clone --depth 1 https://github.com/bmad-code-org/BMAD-METHOD.git frameworks/bmad-method
git clone --depth 1 https://github.com/buildermethods/agent-os.git   frameworks/agent-os
# Kiro 为闭源，文档来源：https://kiro.dev/docs/specs/
# BDD 框架群（Gherkin DSL + 4 语言实现）
git clone --depth 1 https://github.com/cucumber/gherkin.git     frameworks/bdd/gherkin
git clone --depth 1 https://github.com/cucumber/cucumber-js.git frameworks/bdd/cucumber-js
git clone --depth 1 https://github.com/behave/behave.git        frameworks/bdd/behave
git clone --depth 1 https://github.com/pytest-dev/pytest-bdd.git frameworks/bdd/pytest-bdd
git clone --depth 1 https://github.com/reqnroll/Reqnroll.git    frameworks/bdd/reqnroll
# EARS 工具（方法论本源无套件）
git clone --depth 1 https://github.com/davidcockson-compliance/EARS-SPECS.git frameworks/ears/EARS-SPECS
git clone --depth 1 https://github.com/coolparadox/ears.git      frameworks/ears/ears-coolparadox
```
