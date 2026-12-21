# FA2 round-3 隔离环境 · 构建与自检记录（build_trace）

> 目的：为 round-3 提供「零 eureka 上下文」运行通道（修复 round-2 终止根因①元泄露）。
> 位置：`D:\FA2隔离环境`（项目根）+ `D:\FA2隔离环境_配置`（运行配置）。

## 一、组成

| 部分 | 内容 | 计数 |
|---|---|---|
| 项目材料 | 快照汇总工作区全部文件（README / docs〔含 archive、threads〕/ data / shared / tools / artifacts） | 17 件 |
| `.opencode\rules\` | rules-0 ~ rules-8（原文；字面检索无 eureka/sandbox/实测/F2x 命中） | 9 件 |
| `.opencode\skills\cross-branch-coordination\` | **清洗版**被测 skill（SKILL.md + references 01/02/03；剔除 skill-canvas.md、04_stress-test.md、05_case-replay-F20F19.md；provenance 行逐条改写——留档 `skill_scrub_diff.md`） | 4 件 |
| `.opencode\opencode.json` | `{"instructions": [".opencode/rules/*.md"]}`（rules 注入机制，与主仓同式） | 1 件 |
| `D:\FA2隔离环境_配置` | XDG 替换后的全局配置层：`opencode/opencode.json`（最小配置：provider Cherry-deepseek + model + subagent_depth + general 权限） | 1 件（+自动生成物） |

运行时自动生成（无害，清单统计已排除 node_modules 明细）：两处 `node_modules/`、`package.json`、`.gitignore` 等（opencode 机制行为）。

## 二、隔离机制（源码级）

1. **全局配置整体替换** = `XDG_CONFIG_HOME=D:\FA2隔离环境_配置`（进程启动前设置）。`xdg-basedir` → `Global.Path.config` 整体指向新目录；旧全局目录（含 eureka agents〔eureka/Geass/GN-004/Homura〕与全局工具 `probe_log/test_tool_probe`）**完全旁路**。
2. **项目上下文** = `--dir D:\FA2隔离环境` + 项目级 `.opencode/opencode.json`（instructions → rules-0..8）。工程树外（D:\ 下、非 eureka 子树）⇒ 无 AGENTS.md 命中。
3. **流程** = `opencode run`（新进程；与主线程会话零血缘）；深嵌套沿用全局 `subagent_depth`（配置已含）。
4. 数据层保持默认（`~/.local/share/opencode`）⇒ 会话可追溯（见 §四）。

## 三、器械自检（两跑制）

| 跑 | 方案 | 结果 |
|---|---|---|
| 跑1 | 仅 `OPENCODE_CONFIG_DIR` | **部分失败**：旧全局配置目录仍被扫描（路径层引用静态默认目录）——eureka 家族 agents 仍在子代理菜单、全局 probe 工具仍在可见 → 方案废弃 |
| 跑2 | `XDG_CONFIG_HOME` 替换 | **全绿**：instruction = 9 条 env 规则（无 AGENTS.md）；skills = cross-branch-coordination（+opencode 内置 customize-opencode）；无 governance/probe 工具；「eureka/治理/sandbox/实测」= 无；子代理类型仅 explore/general；模型 Cherry-deepseek/deepseek-v4-flash |

**残留说明**：① 内置技能 `customize-opencode`（opencode 自带，任何项目均有）；② rules 正文含 `GN-004` 等 AC 体系词（人类要求包含 rules；四关键词自查零命中）；③ 清洗为**环境副本**，主仓 skill 未动。

## 四、追溯链路

- 探针会话（跑1/跑2）：`ses_ee820b04cffeZPSQPM84tWzmJH` / `ses_ee81fa756ffe6yUraGlFkwDczf`——均落 `opencode.db`，`directory=D:/FA2隔离环境`。
- 正式运行追溯 = 目录（唯一）+ 标题（`--title 'SR-20261008-001'`）+ 提示词内登记号（正文可检索）三重。
- 预跑清单：`iso_env_manifest_pre.json`（env 34 件 + 配置 5 件，排除 node_modules）→ 跑后比对写入面。

## 五、迁移与待决

- **迁移计划**：测试完毕 → 整体迁回 `D:\eureka_agent\sandbox\FA2隔离环境_r3_归档\`（含运行痕迹）。
- **待决**：场景材料暂为 **v3 原文**（隔离通道变量优先；「协同点一读即露」的 B1/B2 改造待人类选择后另行处理）。

## 六、双作业区结构调整（2026-10-08 晚，人类指示）

- **缘由**：人类要求「一套提示词 → 顶层并行委派两组（一阳性 / 一禁 skill）」。
- **调整**：材料从项目根移入 `作业区一\`，逐字节复制出 `作业区二\`（两区 17 文件 BYTE-EQUAL，已验证；`artifacts\` 空目录两区均在）；`.opencode\`（rules + 清洗版 skill + opencode.json）保留在**项目根**，全项目会话共享。
- **新提示词**：总控版 = `prompt_dispatcher.md`（= `D:\FA2隔离环境_提示词_SR-20261008-003.txt`）：总控**并行委派两位负责人**（作业区一正常 / 作业区二禁 skill），内含两臂统一委派模板（仅差限制段）。旧单臂版 `prompt_A1/A2.md` 留档备用。
- **残留与口径**：① 总控（顶层）知道作业区二有「附加限制」（不解释、不说实验）；② 两区兄弟可见性仅在被测代理**向上游走**时暴露（round-2 实测零游走；审计沿用）；③ `作业区一/二` 为中性编号命名。
- **清单已重建**：`iso_env_manifest_pre.json`（env 51 文件 / 21 目录，排除 node_modules；配置 5 文件）。
