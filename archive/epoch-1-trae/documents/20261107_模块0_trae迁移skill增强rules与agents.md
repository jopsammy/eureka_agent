---
timestamp: "2026-11-07 00:00:00"
issue_id: "模块0-20261107-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/.opencode/skills/trae-to-opencode-migration/SKILL.md"
  - "d:/eureka_agent/.opencode/skills/trae-to-opencode-migration/skill-canvas.md"
  - "d:/eureka_agent/.opencode/skills/trae-to-opencode-migration/references/mapping-table.md"
  - "d:/eureka_agent/.opencode/skills/trae-to-opencode-migration/references/agents/GN-004/prompt.md"
  - "d:/eureka_agent/.opencode/skills/trae-to-opencode-migration/references/agents/Geass/prompt.md"
  - "d:/eureka_agent/.opencode/skills/trae-to-opencode-migration/references/agents/Homura/prompt.md"
  - "d:/eureka_agent/.opencode/skills/trae-to-opencode-migration/evals/trigger-evals.json"
affected_modules: ["模块0"]
---

# trae→opencode 迁移 Skill 增强：rules / agents / 加载通道

## 第一章：问题分析

### 问题现象

`trae-to-opencode-migration` 当前只覆盖 `.trae/skills/` → `.opencode/skills/`，在 SKILL.md「何时触发 / 何时不触发」与 skill-canvas 待确认项 1 中**显式排除 rules 迁移**，也没有 opencode 加载通道（`instructions`）、三个治理 agent（GN-004 / Geass / Homura）的检查与安装动作。

人类本轮指令要求：该 Skill 应覆盖 rules（仅 1:1 同名文件），检查 `.opencode/opencode.json` 是否真的加载 `.opencode/rules`（缺失须请示人类授权打通），把三个 agent 纳入包内 references 并在 `.opencode/agents` 缺失时复制补齐，最后提醒重启 opencode 并输出指定完成文案。

### 影响范围

- 仅影响 `.opencode/skills/trae-to-opencode-migration/**`（Skill 自身资产）与 `.trae/documents/` 留痕。
- 不改 `.trae/rules/**`、`.opencode/rules/**`、`.opencode/agents/**`、`public/**`、`.anchors/**`、根 `AGENTS.md`。

### 根因分析

Skill 首版（v1，2026-10-05）按「一次性迁移批遗留范围」把 rules 划出边界；当时 `.trae/rules` 9 件与 `.opencode/rules` 9 件接近 1:1。现状已漂移：`.opencode/rules` 10 件（rules-7 拆为 rules-7-a / rules-7-b），rules-0/1/5 含非映射性增补。因此不能沿用纯机械转换，需按人类裁决收窄为 **1:1 同名文件**，结构分歧一律停手请示。

## 第二章：修复方案

### 方案描述

1. **SKILL.md**：扩展 description 与触发边界；新增 rules 1:1 迁移、agents 安装检查、加载通道检查、重启提醒与完成文案；补红线与自检项。
2. **references/mapping-table.md**：新增 §5 rules（1:1 限定 + 停手条件）、§6 agents（只复制不覆盖）、§7 加载通道（缺失须人类授权）与完成文案。
3. **references/agents/**：内置三份 agent prompt 副本（GN-004 / Geass / Homura），供 `.opencode/agents` 缺失时复制。
4. **skill-canvas.md**：v1.3 更新四格与待确认项 1。
5. **evals/trigger-evals.json**：rules 同文件同步改为应触发；新增加载通道 / agents 触发例；新增范围外反例。
6. **不改** `scripts/port_check.py`（人类裁决：仅文档流程，不新增 rules 子命令）。

### 替代方案

- 增加 `port_check.py rules` 子命令：被人类否决（仅文档流程）。
- 三向同步（含写 `.eureka/rules`）：被人类否决（仅 trae→opencode）。

### 风险评估

- 风险：Skill 文档中提及 Trae token 被扫描器误报 → 现有「本目录整体豁免 + 显式报告」机制已覆盖。
- 风险：把 1:1 规则迁移误扩为结构拆分 → 红线明确「结构分歧停手 + question」。
- 风险：擅改 opencode 加载通道 → 红线明确「缺失须显式人类授权」。

## 第三章：实现步骤

- [x] 步骤 1：写本变更文档（rules-6 先写后改）
- [x] 步骤 2：新增 `references/agents/{GN-004,Geass,Homura}/prompt.md` 副本
- [x] 步骤 3：更新 `references/mapping-table.md`（§5–§7）
- [x] 步骤 4：更新 `SKILL.md`（description / 触发 / 动作流 / 红线 / 自检）
- [x] 步骤 5：更新 `skill-canvas.md`（v1.3）
- [x] 步骤 6：更新 `evals/trigger-evals.json`
- [x] 步骤 7：运行 `port_check.py --selftest` + 结构校验（description 长度、文件存在）

## 第四章：预期效果

### 验证方式

- `python scripts/port_check.py --selftest` → 13/13 PASS（器械不受本轮文档修改影响）。
- 解析 SKILL.md frontmatter → name == 目录名、kebab-case、description 1–1024 且无尖括号。
- `Test-Path` 三份 agent 副本与三个目标 agent 目录。
- 人工核对触发例覆盖 rules / agents / 加载通道。

### 回滚方案

删除本文件并回退上述 7 个文件到改前内容（无 VCS 时以 `.trae/documents/archive/assets/` 快照为准；本轮仅 Skill 文档与新增副本，不涉核心资产）。

## 第五章：实际结果

### 5.1 实际改动文件清单

- `.opencode/skills/trae-to-opencode-migration/SKILL.md`：description 扩展（rules 1:1 / agents / 加载通道语义，删除「rules 迁移不适用」旧表述）；硬规则新增 8–11；「何时触发/不触发」重写；动作流改为分支制（A skills 8 步 + B rules + C agents + D 加载通道 + E 收尾）；红线 / 失败降级 / 技能关系 / 自检清单同步。
- `.opencode/skills/trae-to-opencode-migration/references/mapping-table.md`：新增 §5 rules（1:1 限定 / 文件集 / 结构分歧停手 / 复验）、§6 agents（目标 / 缺失才复制 / 不覆盖 / 差异报告）、§7 加载通道（instructions 判定 / 缺失须授权 / 不热加载→重启）、固定完成文案。
- `.opencode/skills/trae-to-opencode-migration/skill-canvas.md`：新增 v1.3 版本记录；四格覆盖 rules/agents/加载通道；待确认项 1 更新（rules 已 1:1 覆盖；结构分歧与双本同步机制仍不在本 Skill）。
- `.opencode/skills/trae-to-opencode-migration/evals/trigger-evals.json`：`把 .trae/rules/rules-0 同步到 .opencode/rules` 改为 `should_trigger=true`；新增 1 条 true（加载通道 + 三 agents 检查）与 1 条 false（`.eureka/rules`→`.trae/rules`）；现 22 条（12 true / 10 false）。
- `.opencode/skills/trae-to-opencode-migration/references/agents/GN-004/prompt.md`：从 `.opencode/agents/GN-004/prompt.md` 字节级复制。
- `.opencode/skills/trae-to-opencode-migration/references/agents/Geass/prompt.md`：从 `.opencode/agents/Geass/prompt.md` 字节级复制。
- `.opencode/skills/trae-to-opencode-migration/references/agents/Homura/prompt.md`：从 `.opencode/agents/Homura/prompt.md` 字节级复制。
- `.trae/documents/20261107_模块0_trae迁移skill增强rules与agents.md`：本变更档追加第五章、status→已完成。
- `scripts/port_check.py`：**未改**（人类裁决：仅文档流程，复用 scan/pair）。

### 5.2 加载通道检查结果

- 读取 `.opencode/opencode.json`：`instructions` = `[".opencode/rules/*.md"]` → **命中**，等价覆盖 `.opencode/rules/` 下 `.md` 文件。
- 结论：**PASS（通过）**；命中条目原文 `.opencode/rules/*.md`；无需修改配置、无需人类授权。

### 5.3 agents 检查结果（存在/缺失/差异）

| Name | 目标 `.opencode/agents/<Name>/prompt.md` | 处置 | refs 副本 MD5 一致性 |
|---|---|---|---|
| GN-004 | 存在 | 不覆盖 | match=True（`23028D1B9FFC47DDEA0AFCF981F8D68C`） |
| Geass | 存在 | 不覆盖 | match=True（`F807E5FAB2B45A4AB20AFB55BC2E15F9`） |
| Homura | 存在 | 不覆盖 | match=True（`EFB92B6ED07AD399DF594A9E454AB0C5`） |

- 三份均**已存在**，本轮**未写 `.opencode/agents/**`**；refs 副本与源逐字节一致（MD5 全部相等）。

### 5.4 rules 1:1 集合（供后续迁移参考；本轮不迁移 rules 本体）

- 1:1 同名集（8）：`rules-0/1/2/3/4/5/6/8.md`。
- 结构分歧停手项：`.trae/rules/rules-7.md` ↔ `.opencode/rules/rules-7-a.md` + `rules-7-b.md` → 属 §5.2 停手，需人类裁决；本轮未迁移、未自动拆分/合并。

### 5.5 校验命令与输出摘要

```
python .../scripts/port_check.py --selftest
→ SELFTEST PASS (13/13)

python .../scripts/port_check.py scan <skill_dir>
→ [ OK ] frontmatter SKILL.md
→ [豁免] 9 file(s)（含 references/agents 三份；内含源侧 token/语义命中 61 处·信息性）
→ RESULT: GREEN (0 hard, 0 soft, 0 waived)

JSON 校验: entries=22, true=12, false=10（合法）

Hash 校验: GN-004 / Geass / Homura 三份 src == refs，全部 match=True
```

### 5.6 未决项

- **rules-7 结构分歧**：`.trae/rules/rules-7.md` 与 `.opencode/rules/rules-7-a.md` + `rules-7-b.md` 的拆分/合并须人类裁决；本 Skill 已按闸门停手，未自动处理。
- **rules 自动双本同步机制**：仍不在本 Skill（机制批）。
- 说明：本轮为 Skill 资产增强，未实际迁移任何 rules；rules 分支为流程能力，后续按需触发。

### 5.7 收尾文案修订（2026-11-07，人类指令）

人类指令「把重启 opencode 也加进固定文案内」。已将固定完成文案由
`已确认，完成AC范式v6.99版本/Eureka Agent套件残血版加载安装`
改为
`已确认，完成AC范式v6.99版本/Eureka Agent套件残血版加载安装；请重启 opencode 以完整加载`
并同步：`SKILL.md`（硬规则 11 / 分支 E 标题与内容 / 自检清单）、`skill-canvas.md`（v1.3 记录 / Context ⑬⑭ / Action E）、`references/mapping-table.md`（§7.2 / 固定完成文案）。重启提醒不再作为独立输出项，改为并入文案且不得拆分/省略。

### 5.8 全量打包（2026-11-07，skill-creator 步骤 7）

- 命令（workdir = `acp-skill-creator-6-1`，需 `PYTHONIOENCODING=utf-8` 规避 Windows GBK 控制台）：
  `python -m scripts.package_skill "D:\eureka_agent\.opencode\skills\trae-to-opencode-migration" "D:\eureka_agent\.opencode\skills\dist" --include-evals`
- 校验：`validate_skill` ✅；包内 9 条目、`testzip()` 通过、逐条目 MD5 与源 `ALL-MATCH`；产物 44,942 字节。
- 产物：`D:\eureka_agent\.opencode\skills\dist\trae-to-opencode-migration.skill`（含 evals / references/agents / scripts）。
