# f32 inventory · opencode

> 全谱文件清单（含零命中）。文件数 = 118；命中条目 = 65；有命中文件 = 22。

| # | 文件 | 命中数 | 发现类 | 处置 | 首个命中 |
|---|---|---|---|---|---|
| 1 | `.opencode/rules/rules-0.md` | 9 | 高：GN-004/主线程专属无续接限定 | 已修复（§8.1 canonical 补注） | L95 `不得自行拉取`：# 本函数由主线程执行。若当前在 subagent 上下文中，则改为显式提醒主线程拉起 GN-004 和 question，不得自行拉取。 |
| 2 | `.opencode/rules/rules-1.md` | 0 | 无命中 | 无需修改 |  |
| 3 | `.opencode/rules/rules-2.md` | 0 | 无命中 | 无需修改 |  |
| 4 | `.opencode/rules/rules-3.md` | 0 | 无命中 | 无需修改 |  |
| 5 | `.opencode/rules/rules-4.md` | 0 | 无命中 | 无需修改 |  |
| 6 | `.opencode/rules/rules-5.md` | 0 | 无命中 | 无需修改 |  |
| 7 | `.opencode/rules/rules-6.md` | 0 | 无命中 | 无需修改 |  |
| 8 | `.opencode/rules/rules-7.md` | 3 | 高：缺嵌套/集群/闸门续接语义 | 已修复（f32 canonical 节） | L234 `无 Task 工具`：- **K6 平台别名**：`parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → `general`；不得在旧名上继续声明「无 Task 工具」等旧平台事实。 |
| 9 | `.opencode/rules/rules-8.md` | 0 | 无命中 | 无需修改 |  |
| 10 | `.opencode/skills/acp-skill-creator-6-1/LICENSE.txt` | 0 | 无命中 | 无需修改 |  |
| 11 | `.opencode/skills/acp-skill-creator-6-1/README.md` | 0 | 无命中 | 无需修改 |  |
| 12 | `.opencode/skills/acp-skill-creator-6-1/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 13 | `.opencode/skills/acp-skill-creator-6-1/agents/analyzer.md` | 0 | 无命中 | 无需修改 |  |
| 14 | `.opencode/skills/acp-skill-creator-6-1/agents/comparator.md` | 0 | 无命中 | 无需修改 |  |
| 15 | `.opencode/skills/acp-skill-creator-6-1/agents/grader.md` | 0 | 无命中 | 无需修改 |  |
| 16 | `.opencode/skills/acp-skill-creator-6-1/config/README.md` | 0 | 无命中 | 无需修改 |  |
| 17 | `.opencode/skills/acp-skill-creator-6-1/config/backend.json` | 0 | 无命中 | 无需修改 |  |
| 18 | `.opencode/skills/acp-skill-creator-6-1/frozen-examples/_汇总反馈报告模板.md` | 0 | 无命中 | 无需修改 |  |
| 19 | `.opencode/skills/acp-skill-creator-6-1/frozen-examples/任务01_需求梳理/context/project/README.md` | 0 | 无命中 | 无需修改 |  |
| 20 | `.opencode/skills/acp-skill-creator-6-1/frozen-examples/任务01_需求梳理/task.md` | 0 | 无命中 | 无需修改 |  |
| 21 | `.opencode/skills/acp-skill-creator-6-1/frozen-examples/任务09_界面验证/context/project/CHANGES.md` | 0 | 无命中 | 无需修改 |  |
| 22 | `.opencode/skills/acp-skill-creator-6-1/frozen-examples/任务09_界面验证/task.md` | 0 | 无命中 | 无需修改 |  |
| 23 | `.opencode/skills/acp-skill-creator-6-1/references/description-four-factor-guide.md` | 0 | 无命中 | 无需修改 |  |
| 24 | `.opencode/skills/acp-skill-creator-6-1/references/eval-layers.md` | 0 | 无命中 | 无需修改 |  |
| 25 | `.opencode/skills/acp-skill-creator-6-1/references/schemas.md` | 0 | 无命中 | 无需修改 |  |
| 26 | `.opencode/skills/acp-skill-creator-6-1/references/stress-test-environment-guide.md` | 1 | 高：旧平台「无 Task 工具」结论 | 已修复（旧结论限定 + 别名映射） | L221 `主线程拉起 GN-004`：经实测：隔离上下文子代理**不自行发起** GN-004——审查统一由主线程以 `task` 拉起。**f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 `task` 权限，`subagent |
| 27 | `.opencode/skills/acp-skill-creator-6-1/references/tool-usage-guide.md` | 0 | 无命中 | 无需修改 |  |
| 28 | `.opencode/skills/acp-skill-creator-6-1/references/workflow-details.md` | 0 | 无命中 | 无需修改 |  |
| 29 | `.opencode/skills/acp-skill-creator-6-1/scripts/example_backend_config.json` | 0 | 无命中 | 无需修改 |  |
| 30 | `.opencode/skills/anchor-purification/HISTORY.md` | 0 | 无命中 | 无需修改 |  |
| 31 | `.opencode/skills/anchor-purification/SKILL.md` | 3 | 中：需复核/已加限定 | 已复核/已修复 | L423 `主线程拉起 GN-004`：- 关键检查点阶段：涉及多锚点批量改写或受保护资产邻近操作时，提醒主线程拉起 GN-004 抽查。 |
| 32 | `.opencode/skills/anchor-purification/references/craft-anchor-purification.md` | 0 | 无命中 | 无需修改 |  |
| 33 | `.opencode/skills/anchor-purification/references/diagnosis-playbook.md` | 0 | 无命中 | 无需修改 |  |
| 34 | `.opencode/skills/anchor-purification/references/purification-worth-model.md` | 0 | 无命中 | 无需修改 |  |
| 35 | `.opencode/skills/anchor-purification/references/write-safety-and-routing.md` | 0 | 无命中 | 无需修改 |  |
| 36 | `.opencode/skills/anchor-purification/skill-canvas.md` | 0 | 无命中 | 无需修改 |  |
| 37 | `.opencode/skills/cross-branch-coordination/HISTORY.md` | 0 | 无命中 | 无需修改 |  |
| 38 | `.opencode/skills/cross-branch-coordination/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 39 | `.opencode/skills/cross-branch-coordination/references/01_protocol.md` | 0 | 无命中 | 无需修改 |  |
| 40 | `.opencode/skills/cross-branch-coordination/references/02_cluster-playbook.md` | 0 | 无命中 | 无需修改 |  |
| 41 | `.opencode/skills/cross-branch-coordination/references/03_anchor-template.md` | 0 | 无命中 | 无需修改 |  |
| 42 | `.opencode/skills/cross-branch-coordination/references/04_stress-test.md` | 0 | 无命中 | 无需修改 |  |
| 43 | `.opencode/skills/cross-branch-coordination/references/05_case-replay-F20F19.md` | 0 | 无命中 | 无需修改 |  |
| 44 | `.opencode/skills/cross-branch-coordination/references/06_listen-and-wait.md` | 0 | 无命中 | 无需修改 |  |
| 45 | `.opencode/skills/cross-branch-coordination/skill-canvas.md` | 0 | 无命中 | 无需修改 |  |
| 46 | `.opencode/skills/gsap-core/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 47 | `.opencode/skills/gsap-frameworks/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 48 | `.opencode/skills/gsap-performance/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 49 | `.opencode/skills/gsap-plugins/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 50 | `.opencode/skills/gsap-react/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 51 | `.opencode/skills/gsap-scrolltrigger/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 52 | `.opencode/skills/gsap-timeline/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 53 | `.opencode/skills/gsap-utils/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 54 | `.opencode/skills/impeccable/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 55 | `.opencode/skills/impeccable/reference/adapt.md` | 0 | 无命中 | 无需修改 |  |
| 56 | `.opencode/skills/impeccable/reference/animate.md` | 0 | 无命中 | 无需修改 |  |
| 57 | `.opencode/skills/impeccable/reference/audit.md` | 0 | 无命中 | 无需修改 |  |
| 58 | `.opencode/skills/impeccable/reference/bolder.md` | 0 | 无命中 | 无需修改 |  |
| 59 | `.opencode/skills/impeccable/reference/brand.md` | 0 | 无命中 | 无需修改 |  |
| 60 | `.opencode/skills/impeccable/reference/clarify.md` | 0 | 无命中 | 无需修改 |  |
| 61 | `.opencode/skills/impeccable/reference/codex.md` | 0 | 无命中 | 无需修改 |  |
| 62 | `.opencode/skills/impeccable/reference/cognitive-load.md` | 0 | 无命中 | 无需修改 |  |
| 63 | `.opencode/skills/impeccable/reference/color-and-contrast.md` | 0 | 无命中 | 无需修改 |  |
| 64 | `.opencode/skills/impeccable/reference/colorize.md` | 0 | 无命中 | 无需修改 |  |
| 65 | `.opencode/skills/impeccable/reference/craft.md` | 0 | 无命中 | 无需修改 |  |
| 66 | `.opencode/skills/impeccable/reference/critique.md` | 0 | 无命中 | 无需修改 |  |
| 67 | `.opencode/skills/impeccable/reference/delight.md` | 0 | 无命中 | 无需修改 |  |
| 68 | `.opencode/skills/impeccable/reference/distill.md` | 0 | 无命中 | 无需修改 |  |
| 69 | `.opencode/skills/impeccable/reference/document.md` | 0 | 无命中 | 无需修改 |  |
| 70 | `.opencode/skills/impeccable/reference/extract.md` | 0 | 无命中 | 无需修改 |  |
| 71 | `.opencode/skills/impeccable/reference/harden.md` | 0 | 无命中 | 无需修改 |  |
| 72 | `.opencode/skills/impeccable/reference/heuristics-scoring.md` | 0 | 无命中 | 无需修改 |  |
| 73 | `.opencode/skills/impeccable/reference/interaction-design.md` | 0 | 无命中 | 无需修改 |  |
| 74 | `.opencode/skills/impeccable/reference/layout.md` | 0 | 无命中 | 无需修改 |  |
| 75 | `.opencode/skills/impeccable/reference/live.md` | 0 | 无命中 | 无需修改 |  |
| 76 | `.opencode/skills/impeccable/reference/motion-design.md` | 0 | 无命中 | 无需修改 |  |
| 77 | `.opencode/skills/impeccable/reference/onboard.md` | 0 | 无命中 | 无需修改 |  |
| 78 | `.opencode/skills/impeccable/reference/optimize.md` | 0 | 无命中 | 无需修改 |  |
| 79 | `.opencode/skills/impeccable/reference/overdrive.md` | 0 | 无命中 | 无需修改 |  |
| 80 | `.opencode/skills/impeccable/reference/personas.md` | 0 | 无命中 | 无需修改 |  |
| 81 | `.opencode/skills/impeccable/reference/polish.md` | 0 | 无命中 | 无需修改 |  |
| 82 | `.opencode/skills/impeccable/reference/product.md` | 0 | 无命中 | 无需修改 |  |
| 83 | `.opencode/skills/impeccable/reference/quieter.md` | 0 | 无命中 | 无需修改 |  |
| 84 | `.opencode/skills/impeccable/reference/responsive-design.md` | 0 | 无命中 | 无需修改 |  |
| 85 | `.opencode/skills/impeccable/reference/shape.md` | 0 | 无命中 | 无需修改 |  |
| 86 | `.opencode/skills/impeccable/reference/spatial-design.md` | 0 | 无命中 | 无需修改 |  |
| 87 | `.opencode/skills/impeccable/reference/teach.md` | 0 | 无命中 | 无需修改 |  |
| 88 | `.opencode/skills/impeccable/reference/typeset.md` | 0 | 无命中 | 无需修改 |  |
| 89 | `.opencode/skills/impeccable/reference/typography.md` | 0 | 无命中 | 无需修改 |  |
| 90 | `.opencode/skills/impeccable/reference/ux-writing.md` | 0 | 无命中 | 无需修改 |  |
| 91 | `.opencode/skills/performance-lowering-meta/SKILL.md` | 2 | 中：需复核/已加限定 | 已复核/已修复 | L137 `主线程拉起 GN-004`：- 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 92 | `.opencode/skills/performance-lowering-meta/evals/evals.json` | 0 | 无命中 | 无需修改 |  |
| 93 | `.opencode/skills/performance-lowering-meta/evals/trigger-eval-results.md` | 0 | 无命中 | 无需修改 |  |
| 94 | `.opencode/skills/performance-lowering-meta/references/alternative-analysis.md` | 0 | 无命中 | 无需修改 |  |
| 95 | `.opencode/skills/performance-lowering-meta/references/evidence-collection.md` | 0 | 无命中 | 无需修改 |  |
| 96 | `.opencode/skills/performance-lowering-meta/references/practice-methodology.md` | 0 | 无命中 | 无需修改 |  |
| 97 | `.opencode/skills/performance-lowering-meta/skill-canvas.md` | 0 | 无命中 | 无需修改 |  |
| 98 | `.opencode/skills/popper-sword-agent/SKILL.md` | 2 | 中：需复核/已加限定 | 已复核/已修复 | L198 `不得自行拉取`：- 所有 GN-004 审查动作由主线程拉起；subagent 上下文不得自行拉取，须显式提醒主线程。 |
| 99 | `.opencode/skills/popper-sword-coding/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 100 | `.opencode/skills/popper-sword/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 101 | `.opencode/skills/s0101-requirement-closure-structuring/SKILL.md` | 2 | 中：需复核/已加限定 | 已复核/已修复 | L101 `主线程拉起 GN-004`：- 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 102 | `.opencode/skills/s0102-generating-multiple-schemes/SKILL.md` | 2 | 中：需复核/已加限定 | 已复核/已修复 | L118 `主线程拉起 GN-004`：- 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 103 | `.opencode/skills/s0103-merging-schemes/SKILL.md` | 5 | 中：需复核/已加限定 | 已复核/已修复 | L37 `不具备`：- 硬阻断不是失败——它是合法的终止态，说明当前多方案阶段不具备融合条件。硬阻断时必须输出完整的阻断原因与冲突清单，让人类知道"卡在哪、为什么卡、回去补什么"。 |
| 104 | `.opencode/skills/s0201-generating-global-contracts/SKILL.md` | 3 | 中：需复核/已加限定 | 已复核/已修复 | L61 `主线程拉起 GN-004`：8. **提醒主线程拉起 GN-004**：若契约已闭合，必须显式提醒主线程：请主线程拉起 GN-004 对本契约产出进行独立审查，确认无硬阻断后，方可将本契约作为下游唯一边界。在 GN-004 审查通过前，不得将契约下推至 s0202/s0203。 |
| 105 | `.opencode/skills/s0202-generating-stable-mocks/SKILL.md` | 3 | 中：需复核/已加限定 | 已复核/已修复 | L60 `主线程拉起 GN-004`：7. **提醒主线程拉起 GN-004**：若 Mock 已闭合，必须显式提醒主线程：请主线程拉起 GN-004 对本 Mock 产出进行独立审查，确认无硬阻断后方可将 Mock 作为并行开发的稳定依赖。 |
| 106 | `.opencode/skills/s0203-topology-based-module-splitting/SKILL.md` | 2 | 中：需复核/已加限定 | 已复核/已修复 | L112 `主线程拉起 GN-004`：- 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 107 | `.opencode/skills/s0301-generating-agent-rules/SKILL.md` | 2 | 中：需复核/已加限定 | 已复核/已修复 | L108 `主线程拉起 GN-004`：- 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 108 | `.opencode/skills/s0401-safe-file-writing/SKILL.md` | 2 | 中：需复核/已加限定 | 已复核/已修复 | L113 `主线程拉起 GN-004`：- 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 109 | `.opencode/skills/s0402-frontend-triple-gate/SKILL.md` | 2 | 中：需复核/已加限定 | 已复核/已修复 | L118 `主线程拉起 GN-004`：- 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 110 | `.opencode/skills/s0601-adapting-contract-changes/SKILL.md` | 5 | 中：需复核/已加限定 | 已复核/已修复 | L55 `主线程拉起 GN-004`：3. 按"必须立即阻断 / 必须同步更新 / 可延后复核"三类分级整理影响面，并识别哪些节点需要重新提醒主线程拉起 GN-004 审查。 |
| 111 | `.opencode/skills/s0602-scanning-technical-debt/SKILL.md` | 4 | 中：需复核/已加限定 | 已复核/已修复 | L46 `主线程拉起 GN-004`：- 后续治理入口：需要新建留痕、需要提醒主线程拉起 GN-004 抽查、需要推迟到后续批次的说明。 |
| 112 | `.opencode/skills/technical-writing-friction-diagnostics/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 113 | `.opencode/skills/technical-writing-friction-diagnostics/evals.md` | 0 | 无命中 | 无需修改 |  |
| 114 | `.opencode/skills/trae-to-opencode-migration/SKILL.md` | 3 | 低：Trae 别名映射/迁移说明 | 保留（不携带能力结论） | L3 `parallel-sub-agent`：description: "当 .trae/skills/ 下出现新增或更新的 skill，需要把它迁移/转换成 .opencode/skills/ 的 opencode 适配副本时使用——按包内自包含的工具名映射与改写规范执行转换，产出零残留（AskUserQuestion / |
| 115 | `.opencode/skills/trae-to-opencode-migration/evals/trigger-evals.json` | 1 | 低：Trae 别名映射/迁移说明 | 保留（不携带能力结论） | L8 `parallel-sub-agent`：{"query": "Check .opencode/skills for AskUserQuestion or parallel-sub-agent leftovers", "should_trigger": true}, |
| 116 | `.opencode/skills/trae-to-opencode-migration/references/mapping-table.md` | 7 | 低：Trae 别名映射/迁移说明 | 保留（不携带能力结论） | L16 `parallel-sub-agent`：\| 5 \| `parallel-sub-agent`（作 `subagent_type`） \| `general` \| 仅 subagent_type 枚举语境机械替换；散文/标题语境走 §2 语义改写 \| |
| 117 | `.opencode/skills/trae-to-opencode-migration/references/update-mode-protocol.md` | 1 | 低：Trae 别名映射/迁移说明 | 保留（不携带能力结论） | L40 `parallel-sub-agent`：\| **A 预期映射差** \| 两侧仅差 §1/§2 映射规则产物（如 `TodoWrite` ↔ `todowrite`；`parallel-sub-agent` ↔ 语义改写句） \| 不动作；在变更文档登记「A 类 N 处」 \| |
| 118 | `.opencode/skills/trae-to-opencode-migration/skill-canvas.md` | 1 | 低：Trae 别名映射/迁移说明 | 保留（不携带能力结论） | L16 `parallel-sub-agent`：\| **Action / 动作执行流** \| 8 步，不可跳步：①**读内置规则** → 确定目标 skill 与模式（新增 / 更新）；②**清单与分类**——枚举源目录全部文件，分「改写范围 / 仅复制」；③**新增模式**：复制全树 → 应用 §2 映射 + 语义改写（ |

> 文件清单独立计数：118 文件。零命中文件 = 96。

