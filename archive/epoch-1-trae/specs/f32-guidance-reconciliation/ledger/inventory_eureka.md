# f32 inventory · eureka

> 全谱文件清单（含零命中）。文件数 = 68；命中条目 = 38；有命中文件 = 13。

| # | 文件 | 命中数 | 发现类 | 处置 | 首个命中 |
|---|---|---|---|---|---|
| 1 | `.eureka/agents/GN-004/prompt.md` | 0 | 无命中 | 无需修改 |  |
| 2 | `.eureka/agents/Geass/prompt.md` | 0 | 无命中 | 无需修改 |  |
| 3 | `.eureka/agents/Homura/prompt.md` | 0 | 无命中 | 无需修改 |  |
| 4 | `.eureka/rules/rules-0.md` | 9 | 高：GN-004/主线程专属无续接限定 | 已修复（§8.1 canonical 补注） | L85 `不得自行拉取`：# 本函数由主线程执行。若当前在 subagent 上下文中，则改为显式提醒主线程拉起 GN-004 和 question，不得自行拉取。 |
| 5 | `.eureka/rules/rules-1.md` | 1 | 低：普通「不具备」语义（非 subagent 能力断言） | 保留（非误导） | L18 `不具备`：**分形复现条款**：本秩序在**多尺度复现**——① **构筑尺度**：实践实例级（本章 8 类依次是最外层检查点类）；② **执行尺度**：检查点级/子实践级——单个检查点若自身构成子实践，其内部同样经「定向→…→核验→闭合」小链推进；③ **集群尺度**：每个被委派的分支/ |
| 6 | `.eureka/rules/rules-2.md` | 0 | 无命中 | 无需修改 |  |
| 7 | `.eureka/rules/rules-3.md` | 0 | 无命中 | 无需修改 |  |
| 8 | `.eureka/rules/rules-4.md` | 0 | 无命中 | 无需修改 |  |
| 9 | `.eureka/rules/rules-5.md` | 0 | 无命中 | 无需修改 |  |
| 10 | `.eureka/rules/rules-6.md` | 0 | 无命中 | 无需修改 |  |
| 11 | `.eureka/rules/rules-7.md` | 3 | 高：缺嵌套/集群/闸门续接语义 | 已修复（f32 canonical 节） | L350 `无 Task 工具`：- **K6 平台别名**：`parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → `general`；不得在旧名上继续声明「无 Task 工具」等旧平台事实。 |
| 12 | `.eureka/rules/rules-8.md` | 0 | 无命中 | 无需修改 |  |
| 13 | `.eureka/skills/G1-geass-contract-forge/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 14 | `.eureka/skills/G1-geass-contract-forge/references/变更适配卡.md` | 1 | 低：GN-004 主线程提醒（无能力断言） | 保留（正确表述；rules-7 canonical 覆盖） | L50 `主线程拉起 GN-004`：- 接续清单闭合后 → 提醒主线程拉起 GN-004 独立审查（审查动作由主线程执行，本卡不暗示自行拉取）。 |
| 15 | `.eureka/skills/G1-geass-contract-forge/references/契约格式卡.md` | 0 | 无命中 | 无需修改 |  |
| 16 | `.eureka/skills/G1-geass-contract-forge/references/替身规范卡.md` | 0 | 无命中 | 无需修改 |  |
| 17 | `.eureka/skills/G1-geass-contract-forge/references/生成卡.md` | 2 | 低：GN-004 主线程提醒（无能力断言） | 保留（正确表述；rules-7 canonical 覆盖） | L16 `主线程拉起 GN-004`：8. **提醒主线程拉起 GN-004**：若契约已闭合，必须显式提醒主线程——请主线程拉起 GN-004 对本契约产出进行独立审查，确认无硬阻断后，方可将本契约作为下游唯一边界。在 GN-004 审查通过前，不得将契约下推至 `S2-generating-stable-mock |
| 18 | `.eureka/skills/G2-homura-agentsmd-forge/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 19 | `.eureka/skills/G2-homura-agentsmd-forge/references/三查清单.md` | 0 | 无命中 | 无需修改 |  |
| 20 | `.eureka/skills/G2-homura-agentsmd-forge/references/模板宏骨架卡.md` | 0 | 无命中 | 无需修改 |  |
| 21 | `.eureka/skills/G2-homura-agentsmd-forge/references/稽核口径.md` | 0 | 无命中 | 无需修改 |  |
| 22 | `.eureka/skills/G2-homura-agentsmd-forge/references/自我认知生成规范.md` | 0 | 无命中 | 无需修改 |  |
| 23 | `.eureka/skills/M1-popper-sword/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 24 | `.eureka/skills/M2-popper-sword-coding/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 25 | `.eureka/skills/M3-popper-sword-agent/SKILL.md` | 2 | 中：需复核/已加限定 | 已复核/已修复 | L198 `不得自行拉取`：- 所有 GN-004 审查动作由主线程拉起；subagent 上下文不得自行拉取，须显式提醒主线程。 |
| 26 | `.eureka/skills/M4-tenstoneheartslaws/HISTORY.md` | 0 | 无命中 | 无需修改 |  |
| 27 | `.eureka/skills/M4-tenstoneheartslaws/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 28 | `.eureka/skills/M4-tenstoneheartslaws/references/01_protocol.md` | 0 | 无命中 | 无需修改 |  |
| 29 | `.eureka/skills/M4-tenstoneheartslaws/references/02_cluster-playbook.md` | 0 | 无命中 | 无需修改 |  |
| 30 | `.eureka/skills/M4-tenstoneheartslaws/references/03_anchor-template.md` | 0 | 无命中 | 无需修改 |  |
| 31 | `.eureka/skills/M4-tenstoneheartslaws/references/04_stress-test.md` | 0 | 无命中 | 无需修改 |  |
| 32 | `.eureka/skills/M4-tenstoneheartslaws/references/05_case-replay-F20F19.md` | 0 | 无命中 | 无需修改 |  |
| 33 | `.eureka/skills/M4-tenstoneheartslaws/references/06_listen-and-wait.md` | 0 | 无命中 | 无需修改 |  |
| 34 | `.eureka/skills/M4-tenstoneheartslaws/skill-canvas.md` | 0 | 无命中 | 无需修改 |  |
| 35 | `.eureka/skills/S2-generating-stable-mocks/SKILL.md` | 3 | 中：需复核/已加限定 | 已复核/已修复 | L71 `主线程拉起 GN-004`：7. **提醒主线程拉起 GN-004**：若 Mock 已闭合，必须显式提醒主线程：请主线程拉起 GN-004 对本 Mock 产出进行独立审查，确认无硬阻断后方可将 Mock 作为并行开发的稳定依赖。 |
| 36 | `.eureka/skills/S3-topology-based-module-splitting/SKILL.md` | 2 | 中：需复核/已加限定 | 已复核/已修复 | L113 `主线程拉起 GN-004`：- 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 37 | `.eureka/skills/S5-multi-evidence-closure/SKILL.md` | 2 | 中：需复核/已加限定 | 已复核/已修复 | L273 `主线程拉起 GN-004`：- 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 38 | `.eureka/skills/S5-multi-evidence-closure/references/前端实例章-三重闸门细则.md` | 0 | 无命中 | 无需修改 |  |
| 39 | `.eureka/skills/S5-multi-evidence-closure/references/多证据源布局手法.md` | 0 | 无命中 | 无需修改 |  |
| 40 | `.eureka/skills/S7-adapting-contract-changes/SKILL.md` | 5 | 中：需复核/已加限定 | 已复核/已修复 | L68 `主线程拉起 GN-004`：3. 按"必须立即阻断 / 必须同步更新 / 可延后复核"三类分级整理影响面，并识别哪些节点需要重新提醒主线程拉起 GN-004 审查。 |
| 41 | `.eureka/skills/S7-scanning-technical-debt/SKILL.md` | 4 | 中：需复核/已加限定 | 已复核/已修复 | L46 `主线程拉起 GN-004`：- 后续治理入口：需要新建留痕、需要提醒主线程拉起 GN-004 抽查、需要推迟到后续批次的说明。 |
| 42 | `.eureka/skills/X1-anchor-purification/HISTORY.md` | 0 | 无命中 | 无需修改 |  |
| 43 | `.eureka/skills/X1-anchor-purification/SKILL.md` | 3 | 中：需复核/已加限定 | 已复核/已修复 | L423 `主线程拉起 GN-004`：- 关键检查点阶段：涉及多锚点批量改写或受保护资产邻近操作时，提醒主线程拉起 GN-004 抽查。 |
| 44 | `.eureka/skills/X1-anchor-purification/references/craft-anchor-purification.md` | 0 | 无命中 | 无需修改 |  |
| 45 | `.eureka/skills/X1-anchor-purification/references/diagnosis-playbook.md` | 0 | 无命中 | 无需修改 |  |
| 46 | `.eureka/skills/X1-anchor-purification/references/purification-worth-model.md` | 0 | 无命中 | 无需修改 |  |
| 47 | `.eureka/skills/X1-anchor-purification/references/write-safety-and-routing.md` | 0 | 无命中 | 无需修改 |  |
| 48 | `.eureka/skills/X1-anchor-purification/skill-canvas.md` | 0 | 无命中 | 无需修改 |  |
| 49 | `.eureka/skills/X2-acp-skill-creator/LICENSE.txt` | 0 | 无命中 | 无需修改 |  |
| 50 | `.eureka/skills/X2-acp-skill-creator/README.md` | 0 | 无命中 | 无需修改 |  |
| 51 | `.eureka/skills/X2-acp-skill-creator/SKILL.md` | 0 | 无命中 | 无需修改 |  |
| 52 | `.eureka/skills/X2-acp-skill-creator/agents/analyzer.md` | 0 | 无命中 | 无需修改 |  |
| 53 | `.eureka/skills/X2-acp-skill-creator/agents/comparator.md` | 0 | 无命中 | 无需修改 |  |
| 54 | `.eureka/skills/X2-acp-skill-creator/agents/grader.md` | 0 | 无命中 | 无需修改 |  |
| 55 | `.eureka/skills/X2-acp-skill-creator/config/README.md` | 0 | 无命中 | 无需修改 |  |
| 56 | `.eureka/skills/X2-acp-skill-creator/config/backend.json` | 0 | 无命中 | 无需修改 |  |
| 57 | `.eureka/skills/X2-acp-skill-creator/frozen-examples/_汇总反馈报告模板.md` | 0 | 无命中 | 无需修改 |  |
| 58 | `.eureka/skills/X2-acp-skill-creator/frozen-examples/任务01_需求梳理/context/project/README.md` | 0 | 无命中 | 无需修改 |  |
| 59 | `.eureka/skills/X2-acp-skill-creator/frozen-examples/任务01_需求梳理/task.md` | 0 | 无命中 | 无需修改 |  |
| 60 | `.eureka/skills/X2-acp-skill-creator/frozen-examples/任务09_界面验证/context/project/CHANGES.md` | 0 | 无命中 | 无需修改 |  |
| 61 | `.eureka/skills/X2-acp-skill-creator/frozen-examples/任务09_界面验证/task.md` | 0 | 无命中 | 无需修改 |  |
| 62 | `.eureka/skills/X2-acp-skill-creator/references/description-four-factor-guide.md` | 0 | 无命中 | 无需修改 |  |
| 63 | `.eureka/skills/X2-acp-skill-creator/references/eval-layers.md` | 0 | 无命中 | 无需修改 |  |
| 64 | `.eureka/skills/X2-acp-skill-creator/references/schemas.md` | 0 | 无命中 | 无需修改 |  |
| 65 | `.eureka/skills/X2-acp-skill-creator/references/stress-test-environment-guide.md` | 1 | 高：旧平台「无 Task 工具」结论 | 已修复（旧结论限定 + 别名映射） | L221 `主线程拉起 GN-004`：经实测：隔离上下文子代理不自行拉起 GN-004——审查统一由主线程以 `task` 拉起。全部 Skill 已修正为"显式提醒主线程拉起 GN-004"。主 agent 在每批次完成后主动判断是否拉 GN-004。GN-004 不可用时：L2 通知人类 → 人工 checkli |
| 66 | `.eureka/skills/X2-acp-skill-creator/references/tool-usage-guide.md` | 0 | 无命中 | 无需修改 |  |
| 67 | `.eureka/skills/X2-acp-skill-creator/references/workflow-details.md` | 0 | 无命中 | 无需修改 |  |
| 68 | `.eureka/skills/X2-acp-skill-creator/scripts/example_backend_config.json` | 0 | 无命中 | 无需修改 |  |

> 文件清单独立计数：68 文件。零命中文件 = 55。

