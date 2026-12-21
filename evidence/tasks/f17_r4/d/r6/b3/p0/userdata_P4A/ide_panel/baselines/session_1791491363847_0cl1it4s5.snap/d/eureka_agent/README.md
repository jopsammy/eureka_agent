# Eureka Agent

Eureka Agent 是一个带独立治理层（Eukaryon）的长程实践 Agent 运行时：能力层（Prokaryon）透传 OpenCode 核，治理层以可插拔中间层形态接入，表现层基于 Cherry 1.9.13 定向改造。项目架构与决策依据见「最小可行形态计划（六稿）」。

> **当前状态**：S1「能动」/ S2「不忘」/ S2-b / S3a「拦得住」已闭合；S3b「审得出」已冻结吸收进 S4.5。**S4.5「统一闭合」（=S4 协同 MVP-1）收尾**：T1-T15 全闭合（2026-09-03，17 task GN-004 二次审查 17/17 CAUTION-PASS）+ T16 静态部分收口；**T17 四场坐签由 f13 支线机械活测承载**（逐案对照表 14 达成 / 8 部分达成 / 0 无对应证据；人类 2026-09-30 批准认可并授权代录）；**未闭合 = T16 残余 + T17 8 项部分达成 + T18 收口 [V]**。**F7 支线**：G-0~G-6b 全闭合（G-6b 人类 V2 批准，2026-09-12；M7 维持黄档）、**G-7a 机械回归实测闭合**、**G-7b 联合活测 R1 三段 + R2（D-1/D-2 修复）全通过**（GN-004 CAUTION-PASS）；人类 2026-09-14 裁「**暂当 F7 完毕**」；**renderer OOM 缺陷（曾阻塞 G-7b）已于 2026-09-14 定位并修复**（根因 = React 19 dev 埋点 `performance.measure` 无界累积，修复 A+C 红绿对照验证）。
> **支线状态**：**f8-delegation-presentation** 已闭合（**有条件闭合**：端到端活测未复验 + s0402 闸门 2/3 未跑）；**f9-blackbox 已闭合**（2026-09-22 人类 [V] 批准，支线全面收官；遗留观察项 O-2/O-5/O-7/O-8 登记备查）；**f10-website-progress-tree** 已闭合（2026-09-20 项目内闭合）；**dev 启动提速 + F11 深度优化** 已闭合（2026-09-20）；**F12「锚点体系建立」已闭合**（2026-09-22：T1~T10 全闭合 + 检查点 C1 四轮 / C2 / C3 全部警示放行、无 `[SOFT_BLOCK]`；产出 = 《锚点分析与分类理论》总纲 + [`rules-8`](file:///d:/eureka_agent/.trae/rules/rules-8.md)（AC 范式下一代规则能力初版）+ `AGENTS.md §4.3` 四级登记 + 锚点净化技能「工艺层识别与抽离 + 接驳」+ 工艺锚点族独立收纳点；**同日分册校正微调** = 理论存档点与工艺族收纳点**分置**）；**f13「基建全谱扫测（T17 增强执行体）」已闭合**（2026-09-30：T10′〔E31~E37〕全闭合 + T8⑤H2 人类签收 + GN-004 终审 `ledger/48` 警示放行）；**f14「会话层抽象与子会话呈现统一」已闭合**（2026-10-04 人类批准闭合）。**近期待办 = 回主干 T18 收口 [V]**（回归总对账 + 缝接表 v5；吸收 f13 映射表 + 呈人类项 7 条）。
> **唯一权威现状源 = [current-note.md](file:///d:/eureka_agent/current-note.md) 七字段。**
> **口径更正登记（2026-09-22）**：本段**原表述**停在「F7 G-7b 联合活测窗口进行中（段1/2/3 完成 + R2 修 D-1/D-2）+ f9-blackbox 当前断点 = 实机验收窗口 → [V] 人类最终批准」，**未含 f8 / f9 / f10 / dev 提速 / F11 / F12 的闭合登记**（陈旧，与 `current-note.md` 互打）；原文保真 → [改前快照](file:///d:/eureka_agent/.trae/documents/archive/assets/entry/20260923_改前快照_锚点对齐复查/README.md)。
> **口径更正登记（2026-10-04）**：上条为 2026-09-22 版。本段 2026-10-04 版重写 = 登记 **f13 / f14 支线闭合**、T17 口径更新为「由 f13 机械活测承载」；重写前原文（2026-10-04 前）保真 → [改前快照](file:///d:/eureka_agent/.trae/documents/archive/assets/entry/20261004_改前快照/README.md)。
> **口径更正登记（2026-10-05 晚）**：**新增登记 S4.5 收敛 task `converge-s45-render-alignment`（支线 F16~F21）= 执行中——F16（活测手法与观测面重建·全局前置门）已闭合（2026-10-05 人类复呈终审批准）；F18（委派区呈现）已闭合（2026-10-05 人类终审 [V]，craft 11 条入工艺锚点族手册）；F17 / F19 / F20 / F21 执行中**（各族 note 为唯一进度源）。**近期待办修正**：原「近期待办 = 回主干 T18 收口 [V]」为先决条件口径——现为「收敛 task 六支线陆续闭合 → 合流收口 → 回主干 T18 收口 [V]」。改前快照 → [20261005_锚点对齐二_改前快照](file:///d:/eureka_agent/.trae/documents/archive/assets/entry/20261005_锚点对齐二_改前快照/README.md)；方案档 = `20261005_模块0_锚点现状对齐与更新.md`。
> **口径更正登记（2026-10-07）**：上条为 2026-10-05 晚版。**新增登记：F19（委派状态与子会话生命周期）已闭合（2026-10-07 人类终裁「批准闭合」）**——Task 0~11 执行面全闭合 + GN-004 八道全警示放行（无 [SOFT_BLOCK]）+ craft 批2 通道审查（值得更新 18/18）+ 终裁复呈已呈报；闭合时挂起 = P2c（待 s0601 + 授权）/ craft H4（待批准）/ 呈裁项。**近期待办维持**：收敛 task 其余支线（F17 / F20 / F21）陆续闭合 → 合流收口 → 回主干 T18 收口 [V]。改前快照 → [20261007_F19闭合登记_改前快照](file:///d:/eureka_agent/.trae/documents/archive/assets/entry/20261007_F19闭合登记_改前快照/README.md)；方案档 = `20261007_模块0_F19闭合登记.md`。

---

## 一、S0-S5 全阶段入口

| 阶段 | 目标 | 对应六稿 | spec 入口 | 状态 |
|------|------|---------|----------|------|
| S0 | 筹备（工程边界/拓扑/阶段契约/全局契约/模板） | §七 前置 | [s0-preparation](file:///d:/eureka_agent/.trae/specs/s0-preparation/spec.md) | ✅ 已闭合 |
| S1 | 能动（MVP-0）——它能替我干活了 | §7.1 | [s1-activation](file:///d:/eureka_agent/.trae/specs/s1-activation/spec.md) | ✅ 已闭合（2026-08-11） |
| S2 | 不忘（连续性）——它跨轮不会忘记做到哪了 | §7.2 | [s2-continuity](file:///d:/eureka_agent/.trae/specs/s2-continuity/spec.md) | ✅ 已闭合（2026-08-13） |
| S2-b | 委派显式展示——subagent 在表现层可感知可审查 | S2 子阶段 | [s2-b-delegation](file:///d:/eureka_agent/.trae/specs/s2-b-delegation/spec.md) | ✅ 已闭合（2026-08-13） |
| S3a | 拦得住（权力治理）——它想乱改契约会被拦 | §7.3 | [s3a-power-control](file:///d:/eureka_agent/.trae/specs/s3a-power-control/spec.md)（历史）→ [converge-s3a-runtime](file:///d:/eureka_agent/.trae/specs/converge-s3a-runtime/spec.md)（现行） | ✅ 已闭合（2026-08-21） |
| S3b | 审得出（GN-004 审查机制拉通）——它糊弄会被审出来 | §7.4 | [s3b-independent-review](file:///d:/eureka_agent/.trae/specs/s3b-independent-review/spec.md) | 已冻结吸收进 S4.5（2026-08-31 人类裁决；④-a/④-b 实质证据通过，残余 ④-c/④-d+7.2 由 S4.5 T16 承接） |
| S4.5 | 统一闭合（=S4 协同 MVP-1：治理信号统一 + 幂等支线残余 + IDE 集成 + S3b 残余 + 四场活测） | §7.5 | [converge-s45-unified](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md) | 收尾：T1-T15 全闭合（17 task 二次审查全过，2026-09-03）；T16 静态部分收口；**T17 四场坐签由 f13 机械活测承载**（14 达成 / 8 部分达成 / 0 无证据；人类 2026-09-30 批准认可并授权代录）；**未闭合 = T16 残余 + T17 8 项部分达成 + T18 收口 [V]**。**F7 支线**：G-0~G-6b 全闭合（[f7 spec](file:///d:/eureka_agent/.trae/specs/f7-watcher-optimization/spec.md)；G-6b 已通过 V2、M7 黄档维持）、G-7a 机械回归实测闭合、**G-7b R1 三段 + R2（D-1/D-2 修复）全通过**；人类 2026-09-14 裁「暂当 F7 完毕」。**renderer OOM 缺陷已于 2026-09-14 定位并修复**（根因 = React 19 dev 埋点 `performance.measure` 无界累积，修复 A+C——见 [变更文档](file:///d:/eureka_agent/.trae/documents/20260914_模块0_OOM消融测量方法修复.md)）。**支线闭合面**：f8（有条件闭合）/ **f9（2026-09-22 人类 [V] 批准收官）** / f10（2026-09-20）/ dev 提速 + F11（2026-09-20）/ **F12 锚点体系建立（2026-09-22）** / **f13 基建全谱扫测（2026-09-30）** / **f14 会话层抽象（2026-10-04）**。详见 [current-note.md](file:///d:/eureka_agent/current-note.md) 七字段 |
| S4 | 协同（MVP-1）——我能有依据地管它 | §7.5 | 由 S4.5「统一闭合」承接（见上行） | 见 S4.5 |
| S5 | 可裁（收尾）——一键切自主程度 | §7.6 | `specs/S5_可裁_spec.md` | 未开始 |

> 每个 S 阶段 spec 写完 → GN-004 T1 审查 → 人类批准 → 才可开始写代码（模板使用规则见 [S阶段_spec模板.md](file:///d:/eureka_agent/.trae/specs/S阶段_spec模板.md)）。

## 二、关键文档索引

| 文档 | 路径 | 用途 |
|------|------|------|
| 架构纲领（六稿） | `工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md` | 全部架构决策的定稿真相源 |
| S0 引导文档 | `工程预思考/（第二轮）预思考文档/S0引导文档.md` | S0 执行方法、防漂移清单、spec 模板结构 |
| 表现层技术决策 | `.trae/documents/20260804_工程预思考_Cherry架构深度刺探与Eureka路径评估.md` | Cherry 1.9.13 唯一基底、改造清单（~240 行） |
| 阶段交付契约 | `.trae/specs/S阶段缝接表.md` | S1-S5 阶段依赖、输入/输出、验收责任、阻断与回退 |
| 模块目录与所有权 | `.trae/specs/工程目录拓扑.md` | `modules/` 模块树、所有权表、依赖 DAG、分阶段启用表 |
| S 阶段 spec 模板 | `.trae/specs/S阶段_spec模板.md` | S1-S5 统一模板 |
| 工程协作规则 | [AGENTS.md](file:///d:/eureka_agent/AGENTS.md) | AI 侧规则入口（优先级/上下文保留/AC 通用约束/工程专属约束） |
| 三层契约 | [public/](file:///d:/eureka_agent/public) | `schema/`（数据）、`interface_stub/`（接口）、`config_template/`（配置）共 14 份，首次冻结 `@version 1.0.0`，后续演进见 `public/schema/CHANGELOG.md`（如 governance_submission 已 2.0.0 MAJOR） |
| S0 执行记录 | `.trae/documents/S0_筹备记录.md` | S0 全过程留痕与三段交接 |
| S1 spec 三件套 | `.trae/specs/s1-activation/`（spec.md / tasks.md / checklist.md） | S1 执行期主锚点（含人类裁决的 claudecode 全铲与 Skill 移除） |
| S1 变更文档 | `.trae/documents/20260807_*.md` | S1 各 Task 交付记录 + 环境手动处理清单 |
| 实现工艺锚点类规则 | [`.trae/rules/rules-8.md`](file:///d:/eureka_agent/.trae/rules/rules-8.md) | **AC 范式下一代规则能力初版**（本工程启用）；实现工艺锚点的**收纳 / 写入 / 路由的规范约束正本** |
| 锚点分析与分类理论总纲 | [`.trae/documents/理论存档_锚点体系/00_核心理论_锚点分析与分类理论.md`](file:///d:/eureka_agent/.trae/documents/理论存档_锚点体系/00_核心理论_锚点分析与分类理论.md) | **描述性原理正本**（覆盖面 = 全部锚点）；**理论原型与后续 paper 的独立承接存档点** |
| 实现工艺锚点族实例 | [`.trae/documents/工艺锚点族/10_机器活测与对账手册.md`](file:///d:/eureka_agent/.trae/documents/工艺锚点族/10_机器活测与对账手册.md) | 机器活测（MDLT）手法 / 陷阱 / 探针资产 + cherry↔核 幂等性对账用法；**本类独立收纳点 = `.trae/documents/工艺锚点族/`**（**与理论存档点分置、不得混置**） |
| 锚点体系建立支线（已闭合） | [`.trae/specs/f12-anchor-system/`](file:///d:/eureka_agent/.trae/specs/f12-anchor-system/spec.md) · [变更档](file:///d:/eureka_agent/.trae/documents/20260922_模块0_锚点体系建立.md) · [分册校正档](file:///d:/eureka_agent/.trae/documents/20260922_模块0_锚点体系分册校正.md) | F12 三件套 + 两个已关闭变更档（分册校正微调 = 理论存档点 / 工艺锚点族**分置**） |

## 三、快速启动指引

**核启动（唯一方式）**：`opencode serve`——headless HTTP 服务器（默认端口 4096），对外暴露完整 HTTP API：`GET /api/event`（SSE）、`POST /api/session`、`POST /api/session/:sessionID/prompt`、`POST /api/session/:sessionID/permission/:requestID/reply`、`POST /api/session/:sessionID/question/:requestID/reply`。U0 核适配层（`modules/模块0_核适配层/`）是唯一碰核的入口。

- ⚠️ **已知歧路，不得采用**：`opencode` CLI 终端 spawn 路径；`cherry-studio-v1.9/src/main/services/CodeToolsService.ts` 的 `run()`（L950 起）spawn 路径。
- 系统启动流程（S1 起）：`opencode serve` 起核 → U0 接入 `opencode serve` HTTP API → 治理层（U1-U7）经 U0 边界运作 → 表现层（Cherry 1.9.13）接入对话与工作台。

## 四、工程边界速览

- 自建资产只写入：根级 `public/`、`.trae/specs/`、`modules/`、`.trae/documents/`、根级 `AGENTS.md`/`README.md`/`current-note.md`
- 参考资产（基线零改动 + 定向改造、不进 `modules/`）：`opencode/`（核，基线零改动 + S1 定向修复 edit/write feedback 透传）、`cherry-studio-v1.9/`（表现层基底，Cherry 1.9.13，基线 + S1 定向改造含 claudecode/Skill 铲除）、`vscode/`（工程环境技术参考，零改动）——详见根级 `AGENTS.md` §4.2
- 施工依据（非 runtime 产出）：`工程预思考/`、`理论基础/`
