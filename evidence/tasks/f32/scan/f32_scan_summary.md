# f32 scan raw summary

## .opencode/rules/rules-0.md (9 hits)

| line | phrase | text |
|---|---|---|
| 95 | 不得自行拉取 | # 本函数由主线程执行。若当前在 subagent 上下文中，则改为显式提醒主线程拉起 GN-004 和 question，不得自行拉取。 |
| 277 | 主线程专属 | # 本函数为主线程专属动作。若在 subagent 上下文中，subagent 不得自行拉取 GN-004，必须改为显式提醒主线程。 |
| 279 | 主线程专属 | """Spec/Plan模式：写完三件套后必须过GN-004才能notify_user（主线程专属）""" |
| 312 | subagent 不得 | # 本函数由主线程调用。GN-004 审查结果需要主线程处理（阻断→fix→rerun），subagent 不得自行闭环审查循环。 |
| 338 | subagent 不得 | 0. **若当前在 subagent 上下文中且 GN-004 不可用**：subagent 不得自行执行降级路径。subagent 必须显式提醒主线程："当前 subagent 上下文无法拉起 GN-004，请主线程在合适时机对本 subagent 产出执行 GN-004 审查或人工替代审查"。subagent 提醒后，若产出仍需向人类交付，必须附带该提醒。 |
| 350 | 不得自行拉取 | > - **「不得自行拉取 GN-004 / 不得直接 question」是独立性纪律，不是能力缺失。** 子代理可以嵌套（`general` 有 `task` 权限，`subagent_depth` 已启用）；但不得自行发起 GN-004、不得自行调用 `question`。 |
| 351 | 主线程拉起 GN-004 | > - **合法回路**：执行者（含 L2/L3 子代理）遇 `[V]` / GN-004 / 人类裁决点 → 返回**闸门包**（证据 + 选项 + 待决问题 + 当前产物路径 + `parent_task_id`）→ 主线程拉起 GN-004 + `question` → 裁决后按**被续接节点自身的 `task_id`** 续接同一子代理。 |
| 353 | 无 Task 工具 | > - **平台别名**：`parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → `general`；不得在旧名上继续声明「无 Task 工具」等旧平台事实。 |
| 354 | 不具备 | > - **误读判定**：任何「不能 / 无法 / 不存在 / 不具备」句，必须区分引擎能力 / 纪律禁止 / 平台别名 / 历史版本；纪律禁止必须附合法路径。 |

## .opencode/rules/rules-7.md (3 hits)

| line | phrase | text |
|---|---|---|
| 234 | 无 Task 工具 | - **K6 平台别名**：`parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → `general`；不得在旧名上继续声明「无 Task 工具」等旧平台事实。 |
| 238 | 不具备 | - **K10 误读判定**：任何「不能 / 无法 / 不存在 / 不具备 / 没有…工具」句，必须区分引擎能力 / 纪律禁止 / 平台别名 / 历史版本；纪律禁止必须附合法路径。 |
| 240 | 无 Task 工具 | > **禁止**：再以「subagent 无 Task 工具」「不能嵌套」「主线程专属」无续接说明描述本机制。lint 与认知探针见 `test_reports/f32/`。 |

## .opencode/skills/acp-skill-creator-6-1/references/stress-test-environment-guide.md (1 hits)

| line | phrase | text |
|---|---|---|
| 221 | 主线程拉起 GN-004 | 经实测：隔离上下文子代理**不自行发起** GN-004——审查统一由主线程以 `task` 拉起。**f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 `task` 权限，`subagent_depth` 已启用）；遇 `[V]` / GN-004 闸门应返回闸门包，主线程拉起 GN-004 + `question`，裁决后按同一 `task_id` 续接。全部 Skill 已修正为"显 |

## .opencode/skills/anchor-purification/SKILL.md (3 hits)

| line | phrase | text |
|---|---|---|
| 423 | 主线程拉起 GN-004 | - 关键检查点阶段：涉及多锚点批量改写或受保护资产邻近操作时，提醒主线程拉起 GN-004 抽查。 |
| 424 | 主线程拉起 GN-004 | - 所有审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 425 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .opencode/skills/performance-lowering-meta/SKILL.md (2 hits)

| line | phrase | text |
|---|---|---|
| 137 | 主线程拉起 GN-004 | - 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 138 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .opencode/skills/popper-sword-agent/SKILL.md (2 hits)

| line | phrase | text |
|---|---|---|
| 198 | 不得自行拉取 | - 所有 GN-004 审查动作由主线程拉起；subagent 上下文不得自行拉取，须显式提醒主线程。 |
| 199 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .opencode/skills/s0101-requirement-closure-structuring/SKILL.md (2 hits)

| line | phrase | text |
|---|---|---|
| 101 | 主线程拉起 GN-004 | - 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 102 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .opencode/skills/s0102-generating-multiple-schemes/SKILL.md (2 hits)

| line | phrase | text |
|---|---|---|
| 118 | 主线程拉起 GN-004 | - 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 119 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .opencode/skills/s0103-merging-schemes/SKILL.md (5 hits)

| line | phrase | text |
|---|---|---|
| 37 | 不具备 | - 硬阻断不是失败——它是合法的终止态，说明当前多方案阶段不具备融合条件。硬阻断时必须输出完整的阻断原因与冲突清单，让人类知道"卡在哪、为什么卡、回去补什么"。 |
| 65 | 主线程拉起 GN-004 | 7. **提醒主线程拉起 GN-004**：融合完成后，必须显式提醒主线程：请主线程拉起 GN-004 对本融合定稿进行独立审查。审查内容至少含： |
| 92 | 主线程拉起 GN-004 | - 已显式提醒主线程拉起 GN-004 审查，且 GN-004 返回无硬阻断。 |
| 124 | 主线程拉起 GN-004 | - 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 125 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .opencode/skills/s0201-generating-global-contracts/SKILL.md (3 hits)

| line | phrase | text |
|---|---|---|
| 61 | 主线程拉起 GN-004 | 8. **提醒主线程拉起 GN-004**：若契约已闭合，必须显式提醒主线程：请主线程拉起 GN-004 对本契约产出进行独立审查，确认无硬阻断后，方可将本契约作为下游唯一边界。在 GN-004 审查通过前，不得将契约下推至 s0202/s0203。 |
| 111 | 主线程拉起 GN-004 | - 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 112 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .opencode/skills/s0202-generating-stable-mocks/SKILL.md (3 hits)

| line | phrase | text |
|---|---|---|
| 60 | 主线程拉起 GN-004 | 7. **提醒主线程拉起 GN-004**：若 Mock 已闭合，必须显式提醒主线程：请主线程拉起 GN-004 对本 Mock 产出进行独立审查，确认无硬阻断后方可将 Mock 作为并行开发的稳定依赖。 |
| 110 | 主线程拉起 GN-004 | - 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 111 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .opencode/skills/s0203-topology-based-module-splitting/SKILL.md (2 hits)

| line | phrase | text |
|---|---|---|
| 112 | 主线程拉起 GN-004 | - 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 113 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .opencode/skills/s0301-generating-agent-rules/SKILL.md (2 hits)

| line | phrase | text |
|---|---|---|
| 108 | 主线程拉起 GN-004 | - 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 109 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .opencode/skills/s0401-safe-file-writing/SKILL.md (2 hits)

| line | phrase | text |
|---|---|---|
| 113 | 主线程拉起 GN-004 | - 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 114 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .opencode/skills/s0402-frontend-triple-gate/SKILL.md (2 hits)

| line | phrase | text |
|---|---|---|
| 118 | 主线程拉起 GN-004 | - 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 119 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .opencode/skills/s0601-adapting-contract-changes/SKILL.md (5 hits)

| line | phrase | text |
|---|---|---|
| 55 | 主线程拉起 GN-004 | 3. 按"必须立即阻断 / 必须同步更新 / 可延后复核"三类分级整理影响面，并识别哪些节点需要重新提醒主线程拉起 GN-004 审查。 |
| 61 | 主线程拉起 GN-004 | 9. 若适配接续清单已闭合，必须显式提醒主线程：请主线程拉起 GN-004 对本适配结论进行独立审查。 |
| 111 | 主线程拉起 GN-004 | - 关键检查点阶段：当契约变更影响到核心边界、并行顺序或交付口径时，应提醒主线程拉起 GN-004 抽查。 |
| 113 | 主线程拉起 GN-004 | - 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 114 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .opencode/skills/s0602-scanning-technical-debt/SKILL.md (4 hits)

| line | phrase | text |
|---|---|---|
| 46 | 主线程拉起 GN-004 | - 后续治理入口：需要新建留痕、需要提醒主线程拉起 GN-004 抽查、需要推迟到后续批次的说明。 |
| 105 | 主线程拉起 GN-004 | - 关键检查点阶段：当高优先级债务已影响执行质量、交付判断或恢复能力时，应提醒主线程拉起 GN-004 抽查。 |
| 107 | 主线程拉起 GN-004 | - 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 108 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .opencode/skills/trae-to-opencode-migration/skill-canvas.md (1 hits)

| line | phrase | text |
|---|---|---|
| 16 | parallel-sub-agent | \| **Action / 动作执行流** \| 8 步，不可跳步：①**读内置规则** → 确定目标 skill 与模式（新增 / 更新）；②**清单与分类**——枚举源目录全部文件，分「改写范围 / 仅复制」；③**新增模式**：复制全树 → 应用 §2 映射 + 语义改写（`launch(`→`task(`、`response_language`→写进 `prompt`、`parallel-sub-agent` 散文语义保真、`TRAE 特化命令`→`opencode 工具 |

## .opencode/skills/trae-to-opencode-migration/SKILL.md (3 hits)

| line | phrase | text |
|---|---|---|
| 3 | parallel-sub-agent | description: "当 .trae/skills/ 下出现新增或更新的 skill，需要把它迁移/转换成 .opencode/skills/ 的 opencode 适配副本时使用——按包内自包含的工具名映射与改写规范执行转换，产出零残留（AskUserQuestion / TodoWrite / SearchCodebase / NotifyUser / parallel-sub-agent / general_purpose_task）、frontmatter 合规 |
| 50 | parallel-sub-agent | - **语义改写**（不可机械替换）→ 同文件 §2：`launch(subagent_type=…, task=…)` → `task(subagent_type=…, prompt=…)`；`response_language` 删除、语言要求写进 `prompt`；`parallel-sub-agent` 散文处改写为「`task` 工具 + 隔离上下文子代理」（保留真实分叉/并行/隔离语义）；`TRAE 特化命令` → `opencode 工具约定`；search 子 |
| 97 | parallel-sub-agent | \| 5 \| `parallel-sub-agent` / `general_purpose_task`（作 subagent_type） \| `general` \| 并行 = 同一消息多 `task` 调用；散文处按语义改写（见 §2 细则） \| |

## .opencode/skills/trae-to-opencode-migration/evals/trigger-evals.json (1 hits)

| line | phrase | text |
|---|---|---|
| 8 | parallel-sub-agent | {"query": "Check .opencode/skills for AskUserQuestion or parallel-sub-agent leftovers", "should_trigger": true}, |

## .opencode/skills/trae-to-opencode-migration/references/mapping-table.md (7 hits)

| line | phrase | text |
|---|---|---|
| 16 | parallel-sub-agent | \| 5 \| `parallel-sub-agent`（作 `subagent_type`） \| `general` \| 仅 subagent_type 枚举语境机械替换；散文/标题语境走 §2 语义改写 \| |
| 17 | general_purpose_task | \| 5b \| `general_purpose_task`（作 `subagent_type`） \| `general` \| 同上；Trae 两型在 opencode 归并为一型 \| |
| 35 | parallel-sub-agent | - 前：`launch(subagent_type="parallel-sub-agent", task="基于[结构化需求]，以[设计倾向]生成一个完整方案。...")` |
| 38 | parallel-sub-agent | - 前：「通过 `parallel-sub-agent` 在隔离上下文中并行制造至少 3 条真实候选方案」 |
| 41 | parallel-sub-agent | - 降级句：`parallel-sub-agent 不可用` → `task 子代理调度不可用`；`降级为 general_purpose_task 串行生成` → `` 降级为 `general` 子代理串行生成 ``。 |
| 56 | parallel-sub-agent | - description 中的 Trae 机制名（如「parallel-sub-agent」）同样按语义改写（「task 工具并行调度的多个子代理」），保证召回语义与 opencode 现实一致。 |
| 73 | general_purpose_task | 5. **仅复制范围不动**：其余脚本/资产/二进制只复制不改写；发现 `.py` 内工具名断言（如 selftest 表行 `general_purpose_task`）时该文件进入改写范围——**看断言不看扩展名**。 |

## .opencode/skills/trae-to-opencode-migration/references/update-mode-protocol.md (1 hits)

| line | phrase | text |
|---|---|---|
| 40 | parallel-sub-agent | \| **A 预期映射差** \| 两侧仅差 §1/§2 映射规则产物（如 `TodoWrite` ↔ `todowrite`；`parallel-sub-agent` ↔ 语义改写句） \| 不动作；在变更文档登记「A 类 N 处」 \| |

## .eureka/rules/rules-0.md (9 hits)

| line | phrase | text |
|---|---|---|
| 85 | 不得自行拉取 | # 本函数由主线程执行。若当前在 subagent 上下文中，则改为显式提醒主线程拉起 GN-004 和 question，不得自行拉取。 |
| 282 | 主线程专属 | # 本函数为主线程专属动作。若在 subagent 上下文中，subagent 不得自行拉取 GN-004，必须改为显式提醒主线程。 |
| 284 | 主线程专属 | """spec 驱动工作流：写完四件套后必须过 GN-004 才能向人类提呈（主线程专属）""" |
| 322 | subagent 不得 | # 本函数由主线程调用。GN-004 审查结果需要主线程处理（阻断→fix→rerun），subagent 不得自行闭环审查循环。 |
| 348 | subagent 不得 | 0. **若当前在 subagent 上下文中且 GN-004 不可用**：subagent 不得自行执行降级路径。subagent 必须显式提醒主线程："当前 subagent 上下文无法拉起 GN-004，请主线程在合适时机对本 subagent 产出执行 GN-004 审查或人工替代审查"。subagent 提醒后，若产出仍需向人类交付，必须附带该提醒。 |
| 360 | 不得自行拉取 | > - **「不得自行拉取 GN-004 / 不得直接 question」是独立性纪律，不是能力缺失。** 子代理可以嵌套（`general` 有 `task` 权限，`subagent_depth` 已启用）；但不得自行发起 GN-004、不得自行调用 `question`。 |
| 361 | 主线程拉起 GN-004 | > - **合法回路**：执行者（含 L2/L3 子代理）遇 `[V]` / GN-004 / 人类裁决点 → 返回**闸门包**（证据 + 选项 + 待决问题 + 当前产物路径 + `parent_task_id`）→ 主线程拉起 GN-004 + `question` → 裁决后按**被续接节点自身的 `task_id`** 续接同一子代理。 |
| 363 | 无 Task 工具 | > - **平台别名**：`parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → `general`；不得在旧名上继续声明「无 Task 工具」等旧平台事实。 |
| 364 | 不具备 | > - **误读判定**：任何「不能 / 无法 / 不存在 / 不具备」句，必须区分引擎能力 / 纪律禁止 / 平台别名 / 历史版本；纪律禁止必须附合法路径。 |

## .eureka/rules/rules-1.md (1 hits)

| line | phrase | text |
|---|---|---|
| 18 | 不具备 | **分形复现条款**：本秩序在**多尺度复现**——① **构筑尺度**：实践实例级（本章 8 类依次是最外层检查点类）；② **执行尺度**：检查点级/子实践级——单个检查点若自身构成子实践，其内部同样经「定向→…→核验→闭合」小链推进；③ **集群尺度**：每个被委派的分支/叶运行同一同构小链。"顶层有规划、底层靠临场发挥"不是合法形态——执行层若不具备同类结构，构筑层的连续性会被局部断裂反噬。 |

## .eureka/rules/rules-7.md (3 hits)

| line | phrase | text |
|---|---|---|
| 350 | 无 Task 工具 | - **K6 平台别名**：`parallel-sub-agent` / `general_purpose_task` = Trae 时代别名 → `general`；不得在旧名上继续声明「无 Task 工具」等旧平台事实。 |
| 354 | 不具备 | - **K10 误读判定**：任何「不能 / 无法 / 不存在 / 不具备 / 没有…工具」句，必须区分引擎能力 / 纪律禁止 / 平台别名 / 历史版本；纪律禁止必须附合法路径。 |
| 356 | 无 Task 工具 | > **禁止**：再以「subagent 无 Task 工具」「不能嵌套」「主线程专属」无续接说明描述本机制。lint 与认知探针见 `test_reports/f32/`。 |

## .eureka/skills/G1-geass-contract-forge/references/变更适配卡.md (1 hits)

| line | phrase | text |
|---|---|---|
| 50 | 主线程拉起 GN-004 | - 接续清单闭合后 → 提醒主线程拉起 GN-004 独立审查（审查动作由主线程执行，本卡不暗示自行拉取）。 |

## .eureka/skills/G1-geass-contract-forge/references/生成卡.md (2 hits)

| line | phrase | text |
|---|---|---|
| 16 | 主线程拉起 GN-004 | 8. **提醒主线程拉起 GN-004**：若契约已闭合，必须显式提醒主线程——请主线程拉起 GN-004 对本契约产出进行独立审查，确认无硬阻断后，方可将本契约作为下游唯一边界。在 GN-004 审查通过前，不得将契约下推至 `S2-generating-stable-mocks` / `S3-topology-based-module-splitting`。 |
| 34 | 主线程拉起 GN-004 | - **GN-004 提醒（硬性）**：契约闭合后、下推下游前，提醒主线程拉起 GN-004 独立审查（审查动作由主线程执行，本卡不暗示自行拉取）。 |

## .eureka/skills/M3-popper-sword-agent/SKILL.md (2 hits)

| line | phrase | text |
|---|---|---|
| 198 | 不得自行拉取 | - 所有 GN-004 审查动作由主线程拉起；subagent 上下文不得自行拉取，须显式提醒主线程。 |
| 199 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .eureka/skills/S2-generating-stable-mocks/SKILL.md (3 hits)

| line | phrase | text |
|---|---|---|
| 71 | 主线程拉起 GN-004 | 7. **提醒主线程拉起 GN-004**：若 Mock 已闭合，必须显式提醒主线程：请主线程拉起 GN-004 对本 Mock 产出进行独立审查，确认无硬阻断后方可将 Mock 作为并行开发的稳定依赖。 |
| 121 | 主线程拉起 GN-004 | - 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 122 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .eureka/skills/S3-topology-based-module-splitting/SKILL.md (2 hits)

| line | phrase | text |
|---|---|---|
| 113 | 主线程拉起 GN-004 | - 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 114 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .eureka/skills/S5-multi-evidence-closure/SKILL.md (2 hits)

| line | phrase | text |
|---|---|---|
| 273 | 主线程拉起 GN-004 | - 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 274 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .eureka/skills/S7-adapting-contract-changes/SKILL.md (5 hits)

| line | phrase | text |
|---|---|---|
| 68 | 主线程拉起 GN-004 | 3. 按"必须立即阻断 / 必须同步更新 / 可延后复核"三类分级整理影响面，并识别哪些节点需要重新提醒主线程拉起 GN-004 审查。 |
| 74 | 主线程拉起 GN-004 | 9. 若适配接续清单已闭合，必须显式提醒主线程：请主线程拉起 GN-004 对本适配结论进行独立审查。 |
| 124 | 主线程拉起 GN-004 | - 关键检查点阶段：当契约变更影响到核心边界、并行顺序或交付口径时，应提醒主线程拉起 GN-004 抽查。 |
| 126 | 主线程拉起 GN-004 | - 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 127 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .eureka/skills/S7-scanning-technical-debt/SKILL.md (4 hits)

| line | phrase | text |
|---|---|---|
| 46 | 主线程拉起 GN-004 | - 后续治理入口：需要新建留痕、需要提醒主线程拉起 GN-004 抽查、需要推迟到后续批次的说明。 |
| 105 | 主线程拉起 GN-004 | - 关键检查点阶段：当高优先级债务已影响执行质量、交付判断或恢复能力时，应提醒主线程拉起 GN-004 抽查。 |
| 107 | 主线程拉起 GN-004 | - 所有 gn004_touchpoints 段落中的审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 108 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .eureka/skills/X1-anchor-purification/SKILL.md (3 hits)

| line | phrase | text |
|---|---|---|
| 423 | 主线程拉起 GN-004 | - 关键检查点阶段：涉及多锚点批量改写或受保护资产邻近操作时，提醒主线程拉起 GN-004 抽查。 |
| 424 | 主线程拉起 GN-004 | - 所有审查动作均为主线程拉起 GN-004，不得暗示 subagent 可自行拉取。 |
| 425 | 主线程拉起 GN-004 | - **f32 canonical 补注（2026-10-17）**：这是**独立性纪律**，不是能力缺失；子代理可嵌套（`general` 有 task 权限，`subagent_depth` 已启用）；遇 `[V]`/GN-004 闸门返回闸门包，主线程拉起 GN-004 + question，裁决后按同一 `task_id` 续接。 |

## .eureka/skills/X2-acp-skill-creator/references/stress-test-environment-guide.md (1 hits)

| line | phrase | text |
|---|---|---|
| 221 | 主线程拉起 GN-004 | 经实测：隔离上下文子代理不自行拉起 GN-004——审查统一由主线程以 `task` 拉起。全部 Skill 已修正为"显式提醒主线程拉起 GN-004"。主 agent 在每批次完成后主动判断是否拉 GN-004。GN-004 不可用时：L2 通知人类 → 人工 checklist 自检 → 标注"已人工替代" → 写入 `current-note.md`。不得伪装已执行。 |

## AGENTS.md (1 hits)

| line | phrase | text |
|---|---|---|
| 473 | 不能嵌套 | > **一级事故警示（2026-10-17，P0）**：S5 W1 主会话把「subagent 不得自行拉取 GN-004 / 不得直接问人类」误读为「不能拉 / 不能嵌套」，由主线程直接发叶，越过 S5「主线 → 支线（闭包单元）」层；其中 f24/f30 的内部分层被压平，f27/f31 内部扁平本身不是缺陷。**纠正口径**：① 嵌套委派默认可用（`general` 有 `task` 权限，`subagent_depth` 已启用）；②「不得自行拉取」是独立性纪律，不是 |

