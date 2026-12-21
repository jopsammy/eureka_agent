# Eureka Agent

Eureka Agent 是一个带独立治理层（Eukaryon）的长程实践 Agent 运行时：能力层（Prokaryon）透传 OpenCode 核，治理层以可插拔中间层形态接入，表现层基于 Cherry 1.9.13 定向改造。项目架构与决策依据见「最小可行形态计划（六稿）」。

> **当前状态**：**S4.5「统一闭合」（=S4 协同 MVP-1）已闭合（2026-10-13 人类裁决「S4.5正式全部闭合」）**：T1~T18 全闭合（T1-T15 = 17 task GN-004 二次审查 17/17 CAUTION-PASS〔2026-09-03〕+ T16 静态收口；**T17 四场坐签由 f13 支线机械活测承载**——逐案对照表 14 达成 / 8 部分达成 / 0 无对应证据；人类 2026-09-30 批准认可并授权代录；T18 收口 = 2026-10-13 收口批）；**S4.5 收敛 task `converge-s45-render-alignment`（F16~F22 全部闭合；2026-10-13 冷藏收纳 → S4.5 spec §九）**；**F20 运行态修复批 1~4 已闭合（2026-10-13）**。**F7 支线**：G-0~G-6b 全闭合（G-6b 人类 V2 批准，2026-09-12；M7 维持黄档）、**G-7a 机械回归实测闭合**、**G-7b 联合活测 R1 三段 + R2（D-1/D-2 修复）全通过**（GN-004 CAUTION-PASS）；人类 2026-09-14 裁「**暂当 F7 完毕**」；**renderer OOM 缺陷（曾阻塞 G-7b）已于 2026-09-14 定位并修复**（根因 = React 19 dev 埋点 `performance.measure` 无界累积，修复 A+C 红绿对照验证）。S3b「审得出」已冻结吸收进 S4.5；S1「能动」/ S2「不忘」/ S2-b / S3a「拦得住」已闭合。
> **支线状态**：**f8~f14 全闭合**（f8 = 有条件闭合 / f9 = 2026-09-22 人类 [V] 批准 / f10 = 2026-09-20 / dev 提速 + F11 = 2026-09-20 / F12 锚点体系建立 = 2026-09-22 / f13 基建全谱扫测 = 2026-09-30 / f14 会话层抽象 = 2026-10-04）；明细与历史登记 → [current-note.md](file:///d:/eureka_agent/current-note.md) 七字段 + [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md)；（原文见改前快照 `20261013_深化净化_改前快照/README.md`）。
> **唯一权威现状源 = [current-note.md](file:///d:/eureka_agent/current-note.md) 七字段。**
> **历史口径更正与留痕** → [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) §四-4（2026-09-22 / 2026-10-04 / 2026-10-05 / 2026-10-07 / 2026-10-13 五次口径更正登记原文；2026-10-13 起本段不再内联累积）。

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
| S4.5 | 统一闭合（=S4 协同 MVP-1：治理信号统一 + 幂等支线残余 + IDE 集成 + S3b 残余 + 四场活测） | §7.5 | [converge-s45-unified](file:///d:/eureka_agent/.trae/specs/converge-s45-unified/spec.md) | ✅ 已闭合（2026-10-13 人类裁决「S4.5正式全部闭合」= MVP-1 达成；T1~T18 全闭合；F7 暂当完毕；f8~f14 全闭合；F16~F22 收敛全闭合）。详见 [current-note.md](file:///d:/eureka_agent/current-note.md) 七字段 |
| S4 | 协同（MVP-1）——我能有依据地管它 | §7.5 | 由 S4.5「统一闭合」承接（见上行） | 见 S4.5 |
| S5 | 收尾（广义：AC 全谱融汇迁移 / 规划体系 / 模式与启闭 / 集群树 / 能力融汇 / 运行时配置 / 品牌表现层 / 架构审计） | §7.6 | [s5-finalization](file:///d:/eureka_agent/.trae/specs/s5-finalization/spec.md) | **阶段 E 已启动**：W0 f23 已闭合（2026-10-17；2026-10-18 重开更正 E6/E6b 批——`S0-*`/`S1-*` 三件 + 升级层微调 + M4 补 TSL 缩写，人类批准「批准批核」）；**W1 {f24,f27,f30,f31} 已续启（2026-10-17；首批 B0/R0 完成，裁决门已裁）**；**W1 主线条件闭合（2026-10-21）**——f24 条件闭合、f31 审计闭合、f30/f33 已闭合、T5/f35 B0 设计闭合；**F24-β 预留**（S5 全部支线闭合后、分发前最终基线复跑/再冻结）；W1-β（f36/F34/f27）独立推进；**一级事故整改支线 [f32-guidance-reconciliation](file:///d:/eureka_agent/.trae/specs/f32-guidance-reconciliation/spec.md) 已闭合（2026-10-18 人类批准「批准F32闭合」）**——T3 第四次=警示放行；事故档 = [20261017_模块0_规则载体误导一级事故.md](file:///d:/eureka_agent/.trae/documents/20261017_模块0_规则载体误导一级事故.md) |
| 下一阶段 | S5 W2/W3 推进（f25/f26/f28/f29）与 W1-β 收口；**F24-β 在 S5 全部支线闭合后、分发前执行**（最终基线复跑/再冻结）；f32 已闭合（2026-10-18）；F15 已关闭（并入 f27 集群树） | — | — | — |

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
| 锚点历史与留痕路由中枢 | [ANCHORSHISTORY.md](file:///d:/eureka_agent/ANCHORSHISTORY.md) | 修订记录/闭合登记/口径更正/归档路由总账（2026-10-13 人类授权新建；回溯按需读） |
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

- 自建资产只写入：根级 `public/`、`.trae/specs/`、`modules/`、`.trae/documents/`、根级 `AGENTS.md`/`README.md`/`current-note.md`、根级 `ANCHORSHISTORY.md`（2026-10-13 人类授权——留痕与路由中枢）
- 参考资产（基线零改动 + 定向改造、不进 `modules/`）：`opencode/`（核，基线零改动 + S1 定向修复 edit/write feedback 透传）、`cherry-studio-v1.9/`（表现层基底，Cherry 1.9.13，基线 + S1 定向改造含 claudecode/Skill 铲除）、`vscode/`（工程环境技术参考，零改动）——详见根级 `AGENTS.md` §4.2
- 施工依据（非 runtime 产出）：`工程预思考/`、`理论基础/`
