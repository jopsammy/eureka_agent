---
name: trae-to-opencode-migration
description: "当 .trae/skills/ 下出现新增或更新的 skill、或 .trae/rules/ 有同名规则需同步到 .opencode/rules/（仅 1:1 同名文件）、或需检查并补齐 .opencode/agents 下 GN-004 / Geass / Homura 三个治理 agent、或需核查 .opencode/opencode.json 的 instructions 是否加载 .opencode/rules/*.md 时使用——按包内自包含映射与语义改写规范执行转换，产出零残留（AskUserQuestion / TodoWrite / SearchCodebase / NotifyUser / parallel-sub-agent / general_purpose_task）、frontmatter 合规、文件对齐的副本并附机械校验证据；rules 仅支持 1:1 同名文件，结构分歧（如 rules-7 单文件对 rules-7-a/rules-7-b）停手请示；agents 缺失才复制、绝不覆盖、差异只报告；加载通道缺失须显式人类授权。不适用于从零创建 skill（用 acp-skill-creator），亦不写 .eureka/**。"
---

# trae→opencode Skill 迁移（trae-to-opencode-migration）

> 把 opencode 适配固化为可复用的转换流程：trae 侧 skill 新增/更新时，按内置规范转换到 `.opencode/skills/`，并附机械校验证据。设计依据见同目录 [skill-canvas.md](skill-canvas.md)；转换产物示例 = 2026-10-05 迁移批的 27 件改写副本。

## 硬规则（不可违反）

1. **自包含权威**：本 Skill 包内 [references/mapping-table.md](references/mapping-table.md)（映射与语义改写细则）+ [references/update-mode-protocol.md](references/update-mode-protocol.md)（更新模式协议）是**运行时唯一执行权威**；不依赖任何外部文档。工程根 `OPENCODE_MIGRATION.md` 仅为历史来源（本 Skill 即其固化产物），**不读取、不作为依赖**。
2. **边界**：`.trae/` 源侧（skills/rules 等）只读不动；改写落点限定为 `.opencode/skills/**`（skill 分支）、`.opencode/rules/**`（rules 1:1 分支）、`.opencode/agents/**`（agents 分支，**仅目标缺失时补建**）；`.trae/documents/**` 仅限「留痕 / 改前快照」两类受控写入；`public/`、`.anchors/`、根 `AGENTS.md`、`.eureka/**` 零触碰（**不写 `.eureka/**`**）。
3. **脚本只验不改**：`scripts/port_check.py` 无任何写路径；禁止用它或本 Skill 自动改写文件。
4. **未知即停**：遇到映射规则之外的 Trae 特化 token / 工具名 / 参数名，**停下并用 `question` 请示**，不得猜映射、不得照抄。
5. **残留即阻断**：命中六个 Trae token 或**赋值/调用形态**的语义残留 = 硬命中 → 不得交付，命中原样记录；**说明性提及**（禁止/严禁/不允许/无此 语境）降级 soft、**已裁误报**（行内 `port-check-waive: <理由>` 注记 + 留痕登记）降级 waived——两类均须逐条检视并登记，不静默；**用 waiver 掩盖真残留 = 违规**。
6. **先留痕后动手**（rules-6）：先写 `.trae/documents/` 变更文档；覆盖既有副本前必须有改前快照。
7. **不重命名技能**；frontmatter 允许修正格式，不得改技能名。
8. **rules 仅 1:1**：rules 迁移只支持 `.trae/rules → .opencode/rules` 的**同名同扩展 1:1 文件**；结构分歧（单文件↔多文件、多文件↔单文件、非映射性内容差异、多文件交叉引用）→ **停手并回报人类裁决**，不得自动拆分/合并（细则 §5.2）。
9. **加载通道不擅改**：`.opencode/opencode.json` 的 `instructions` 缺失/未覆盖 `.opencode/rules/` 时，**不得自行修改**，显式要求人类授权后再打通（细则 §7）。
10. **agents 不覆盖**：`.opencode/agents` 下已有 agent **绝不覆盖**；仅目标缺失才从包内 `references/agents/` 复制；已存在文件有差异**只报告**，不写、不回写源（细则 §6）。
11. **收尾义务**：成功收尾必须**原样输出固定文案** `已确认，完成AC范式v6.99版本/Eureka Agent套件残血版加载安装；请重启 opencode 以完整加载`（字符串不得改写；重启提醒已并入文案，不得拆分/省略；见本文末「固定完成文案」）。

## 何时触发 / 何时不触发

**触发**（任一）：
- `.trae/skills/<name>/` 有 skill，`.opencode/skills/<name>/` 无副本 → **skill 新增模式**；
- 既有 skill 在 trae 侧已更新 → **skill 更新模式**（差异对照最小改动）；
- `.trae/rules/` 有 **1:1 同名同扩展**规则需同步到 `.opencode/rules/` → **rules 分支**（仅 `.trae/rules → .opencode/rules`）；
- 需检查 / 补齐 `.opencode/agents` 下 GN-004 / Geass / Homura 三个治理 agent → **agents 分支**（缺失才复制，不覆盖）；
- 需核查 `.opencode/opencode.json` 的 `instructions` 是否加载 `.opencode/rules/`（缺失须人类授权）→ **加载通道分支**；
- 人类/agent 显式要求迁移某个 trae skill，或要求上述 rules/agents/加载通道动作。

**不触发**（或触发后必停手，见下）：
- 从零创建 skill → 用 `acp-skill-creator-6-1`；
- **反向 / 横向 rules 同步**（`.eureka/rules` ↔ `.trae/rules`、`.opencode` → `.trae`）→ 范围外，不写 `.eureka/**`；
- **rules 结构分歧**（如 `.trae/rules/rules-7.md` 对 `.opencode/rules/rules-7-a.md` + `rules-7-b.md`）→ 属本 Skill 触发域但**必须停手**，回报人类裁决，**不得自动拆分/合并**；
- 纯 agent prompt 内容改写 / 新建治理 agent → 范围外（本 Skill 只做缺失补齐与差异报告，不改已有 agent）。

## 动作流

> 按任务选择分支：**分支 A（skills）**为主线 8 步；**分支 B（rules）/ C（agents）/ D（加载通道）/ E（收尾）**为独立分支，按需触发、互不替代。人类裁决（2026-11-07）：rules 仅 1:1、agents 缺失才复制、加载通道缺失须授权。

### 分支 A：skills 迁移（8 步，不可跳步）

### 步骤 1：读内置规则 + 定模式
- 读包内 [references/mapping-table.md](references/mapping-table.md)（映射与语义改写细则）；更新模式另读 [references/update-mode-protocol.md](references/update-mode-protocol.md)。
- 确认目标 `<name>`，判定模式：
  - **新增**：`.opencode/skills/<name>/` 不存在；
  - **更新**：两边都存在；
  - **停**：目标存在但源缺失（无法重派生），或意图不明 → `question`。

### 步骤 2：清单与分类
- 枚举源目录**全部**文件（含子目录），逐件分类：
  - **改写范围**：所有 `.md` + 承载工具名断言的 `scripts/*.py`；
  - **仅复制**：其余脚本 / 资产 / 数据 / 二进制。
- 清单（相对路径 + 分类）留档；同时作为步骤 5 文件对齐基准。

### 步骤 3：新增模式转换
1. 整树复制 `.trae/skills/<name>/` → `.opencode/skills/<name>/`（保持相对结构）。
2. 对改写范围文件执行：
   - **机械映射**（含语境选择）→ [references/mapping-table.md](references/mapping-table.md) §1；
   - **语义改写**（不可机械替换）→ 同文件 §2：`launch(subagent_type=…, task=…)` → `task(subagent_type=…, prompt=…)`；`response_language` 删除、语言要求写进 `prompt`；`parallel-sub-agent` 散文处改写为「`task` 工具 + 隔离上下文子代理」（保留真实分叉/并行/隔离语义）；`TRAE 特化命令` → `工具约定`；search 子代理引用 → `grep`/`glob`/`read`（纯搜索不拉子代理）；
   - **保留不动** → 同文件 §3：`.trae/` 路径、专名、`governance_*`。
3. frontmatter 合规：`name` == 目录名且匹配 `^[a-z0-9]+(-[a-z0-9]+)*$`；`description` 1–1024 字符；允许修正格式，**不得改技能名**。

### 步骤 4：更新模式（差异对照最小改动）
> 细则（协议全文）→ [references/update-mode-protocol.md](references/update-mode-protocol.md)。核心五步：
1. **改前快照**（无 VCS 必须做；落点与命名见协议 §2）。
2. `python scripts/port_check.py pair <trae_dir> <opencode_dir>` 产出差异报告。
3. **三分类**逐 hunk 处置：预期映射差（不动作）/ 真漂移（最小搬迁）/ 本地性修改（保留并说明）。裁定权在 agent；拿不准 → `question`。
4. **最小改动**：只编辑受影响行/文件，禁止整文件覆盖；确需整段重写 → 按新增模式重写 + 快照 + 说明理由。
5. 改动后**复验**（步骤 5）并登记分类结论。

### 步骤 5：机械校验
```
python scripts/port_check.py scan .opencode/skills/<name>
python scripts/port_check.py pair .trae/skills/<name> .opencode/skills/<name>
```
- `scan`：六 Trae token（**case-sensitive**）+ 语义残留 + frontmatter（name==目录名、kebab-case、≤64；description 1–1024 且无尖括号）；硬命中即红；说明性提及降级 soft、已裁误报（`port-check-waive: <理由>` 行内注记）降级 waived（两类均须逐条检视与登记）；`launch(` 硬判**仅捕裸调用**（`x.launch(` 库方法调用不判）；
- `pair`：文件清单对齐 + 差异线索标注（`expected-ish` / `mixed` / `review`）——`expected-ish` 为归一化后等价的预期转换；`mixed` 需逐行判定；`review` 为无映射线索的差异（真漂移或语义改写）；
- 输出**原文**进留痕文档（步骤 7）。
- 豁免说明：扫描器对 `trae-to-opencode-migration` 目录整体豁免（其文档按职责保留源侧 token 名作映射说明），豁免在输出中**显式报告**，不静默。

### 步骤 6：器械自检（观测动作发生性 + 红先证）
- 先 `python scripts/port_check.py --selftest`：证明判据**能红能绿**（含 case-sensitive、库方法调用 `x.launch(` 防假阳性、waiver 降级样例）。
- 自检不过 → 本次结论**「当前不可判定」**，不得报绿、不得报红。
- 纪律来源：根 `AGENTS.md` §4.13（器械自检 + 红先证）。

### 步骤 7：留痕
- 写 `.trae/documents/YYYYMMDD_模块0_<简述>.md`（rules-6 模板），必含：
  - 模式（新增/更新）、源与目标路径、文件清单与分类；
  - 改写清单（文件:行 → 规则）；语义改写逐处理由（更新模式含三分类结论）；
  - 校验命令 + 输出原文；文件对齐结果；
  - 未决项（未知 token 请示记录、需人工判定的差异）。
- 脚本**不写**留痕；由 agent 写。

### 步骤 8：交接摘要
回报：模式 / 文件数（改写 N + 复制 M）/ 校验四态（零残留、frontmatter、文件对齐、自检）/ 未决项。
**四态未全绿不得称「转换完成」**；未决项必须显式列出（不得沉默）。

### 分支 B：rules 迁移（仅 1:1 同名文件）

> 细则 → [references/mapping-table.md](references/mapping-table.md) §5。人类裁决：仅 `.trae/rules → .opencode/rules`；只支持 1:1 同名文件；结构分歧停手；不写 `.eureka/**`。

1. **枚举与配对**：列 `.trae/rules/*.md` 与 `.opencode/rules/*.md`；建立同名同扩展 1:1 集。
2. **结构分歧闸门（先判后做）**：命中 §5.2 任一（单↔多、多↔单、非映射性差异、交叉引用、结构性缺失/多余）→ **停手**，作闸门包回报（现状 + 候选选项 + 待决问题），**不自动拆分/合并、不写目标**。
3. **映射改写**：对 1:1 文件按 §1 机械映射 + §2 语义改写执行；§3 保留清单照常（`.trae/` 路径、专名、`governance_*` 不动）。
4. **差异对照**：目标已存在时按 [update-mode-protocol.md](references/update-mode-protocol.md) 做改前快照 + 三分类（A/B/C），只搬 B 类真漂移。
5. **写入**：只写 `.opencode/rules/**`；`.trae/rules/**` 只读；`.eureka/**` 零触碰。
6. **复验**：`python scripts/port_check.py pair .trae/rules .opencode/rules`（复用，不新增子命令）；剩余差异须全为 A/C 或 §5.2 停手项；1:1 文件名集合一致；输出原文进留痕。

### 分支 C：agents 检查 / 安装（GN-004 / Geass / Homura）

> 细则 → [references/mapping-table.md](references/mapping-table.md) §6。包内副本 = `references/agents/<Name>/prompt.md`。

1. **先查**：对每个 Name 检查 `.opencode/agents/<Name>/prompt.md` 是否存在。
2. **存在 → 绝不覆盖**：可选 MD5 比对；一致记「存在·一致」；不一致**只报告差异**（源/目标 MD5），不写目标、不回写源。
3. **缺失 → 复制**：从包内 `references/agents/<Name>/prompt.md` 复制，保持目录结构；复制后校验 MD5 与源一致。
4. **包内副本缺失/损坏 →** 停：Skill 包不完整，不得凭记忆重写 agent prompt；`question`。

### 分支 D：加载通道检查（`.opencode/opencode.json` → `instructions`）

> 细则 → [references/mapping-table.md](references/mapping-table.md) §7。人类裁决：缺失不得自行修改，须显式人工授权。

1. **读取** `.opencode/opencode.json` 的 `instructions` 数组。
2. **判定** 是否存在等价覆盖 `.opencode/rules/` 的条目（精确 `.opencode/rules/*.md` 或等价 glob）。
3. **命中** → PASS（记录实际条目原文）。
4. **缺失** → **停手，不修改配置**；作闸门包要求人类授权后再打通（现状 + 建议条目 + 待决问题）。

### 分支 E：收尾（输出内含重启提醒的固定文案）

> 任一分支成功收尾都必须执行。

1. **重启提醒已并入固定文案**（config / agents / rules 变更不热加载）；输出时**不得拆分、不得省略原文案**。
2. **原样输出固定文案**（字符串不得改写）：

```
已确认，完成AC范式v6.99版本/Eureka Agent套件残血版加载安装；请重启 opencode 以完整加载
```

---

## 映射速查（执行以本表 + [references/mapping-table.md](references/mapping-table.md) 为准，自包含）

| # | Trae 侧 | opencode 侧 | 语境要点 |
|---|---|---|---|
| 1 | `AskUserQuestion` | `question` | 参数 `questions:[{question, header, options, multiple}]` |
| 2 | `TodoWrite` | `todowrite` | `todos:[{content, status, priority}]` |
| 3 | `SearchCodebase` | `grep` / `glob` | 内容检索 → `grep`；文件名 → `glob` |
| 4 | `NotifyUser` | `notify_user`（协议语义名） | 落地 = 直接输出文本；**阻塞式请示一律 `question`** |
| 5 | `parallel-sub-agent` / `general_purpose_task`（作 subagent_type） | `general` | 并行 = 同一消息多 `task` 调用；散文处按语义改写（见 §2 细则） |
| 6 | 工具名 `Read/Grep/Glob/Write/Edit/Bash/WebFetch/WebSearch/Skill`（调用语境） | 小写名 `read/grep/glob/write/edit/bash/webfetch/websearch/skill` | 仅在调用/标题语境规范，正文普通词不误伤 |
| 7 | `TRAE 特化命令`（标题） | `工具约定` | — |

**禁止替换**：`.trae/` 开头的项目路径（工程真实目录）；专名 `GN-004`/`Geass`/`Homura`/`Madoka`/`Eukaryon`/`AC 范式`/HC·SC·EC 条件编号；`governance_submit`/`governance_query`。详见 [references/mapping-table.md](references/mapping-table.md) §3。

## 红线（违反即停止本批）

- 对 `.trae/` 源侧（skills/rules 等）、`public/`、`.anchors/`、根 `AGENTS.md`、`.eureka/**` 的任何写入/删除/移动（**唯一例外**：`.trae/documents/**` 的留痕与改前快照两类受控写入）；
- **rules 结构分歧自动拆分/合并**（单↔多 / 多↔单 / 非映射性差异 / 交叉引用）——必须停手回报人类裁决；
- **未获人类授权修改加载通道**（`.opencode/opencode.json` 的 `instructions`）；
- **覆盖既有 agent**（`.opencode/agents` 已存在的 prompt 不得覆盖；差异只报告）；
- 未处理残留就声明完成 / 未跑自检就报红绿结论；
- 改技能名 / 改业务语义 / 翻译专名；
- 用脚本自动改写（含「顺手修复」）；
- 无快照覆盖既有副本；
- 把「需人工判定」的差异沉默跳过。

## 失败与降级

| 情形 | 处置 |
|---|---|
| `port_check.py` 不可运行（缺 Python 等） | 记录原因 → 按 mapping-table §1/§2 **手工核对**，留痕标注「脚本不可用，已手工替代」；**不得伪装机械校验已执行** |
| 遇到未知 token / 参数名 | 停 → `question` 请示（给出现状 + 候选处置）→ 按裁决执行并登记 |
| `scan` 命中经确证为**扫描器误报**（如第三方库/本地函数的 `launch(` 调用） | 行内加 `port-check-waive: <理由>` + `.trae/documents/` 登记（文件:行、理由、裁决）→ 复验；属判据缺陷 → 回修 `port_check.py` 并补 selftest 负样例 |
| 内置 references 缺失或损坏 | 停：Skill 包不完整，不得凭记忆执行映射；`question` |
| `pair` 差异无法分类 | 标「需人工判定」并交人裁决，不虚构归类 |
| frontmatter 不合规但不涉技能名 | 修正格式 → 复验；涉技能名 → 阻断面（不得改） |
| 目标副本已存在且源侧被删除 | 停；保留现状，请示「维持 / 删除」裁决 |
| rules 结构分歧（单↔多 / 多↔单 / 非映射性差异 / 交叉引用） | **停手** → 闸门包（现状 + 候选选项 + 待决问题）回报上级/人类；不自动拆分/合并、不写目标侧 |
| 请求迁移 `.eureka/rules` 或反向（`.opencode`→`.trae`） | 范围外：不写 `.eureka/**`、不回写 `.trae/**`；登记并回报 |
| `.opencode/agents/<Name>/prompt.md` 已存在但与包内副本不一致 | **只报告差异**（源/目标 MD5），不覆盖、不回写源 |
| 加载通道未覆盖 `.opencode/rules/` | **停手不修改配置**；作闸门包要求人类授权后再打通 |

## 与其他技能的关系

| 技能 | 关系 |
|---|---|
| `acp-skill-creator-6-1` | 从零创建/重构 skill 走它；本 Skill 只管「trae 侧既有内容的转换（skill / rules 1:1）+ agents 补齐 + 加载通道检查」。其 `quick_validate.py` 可作为 frontmatter 二次复核（非必需） |
| `s0601-adapting-contract-changes` | 不适用：本转换不产生 `public/` 契约变更 |
| rules-6 留痕 | 本 Skill 每次转换以 `.trae/documents/` 变更文档为强制产出 |
| `s0602-scanning-technical-debt` | 若扫描发现迁移批遗留观察项（Claude 工具名断言等），登记给 s0602/GN-004 裁决链，不在本 Skill 内擅自处理 |
| rules 双本同步机制 | **rules 1:1 迁移已纳入本 Skill（分支 B）**；但「`.trae/rules` ↔ `.opencode/rules` 的**自动双本同步机制**」与**结构分歧拆分/合并裁决**仍不在本 Skill——前者属机制批，后者须人类裁决 |

## 自检清单（交付前逐项）

- [ ] 已读包内 references（mapping-table + 按需 update-mode-protocol）且模式判定明确
- [ ] 文件清单完整：改写范围 / 仅复制分类无遗漏
- [ ] 改写范围文件全部过映射（含语境选择）与语义改写
- [ ] 保留清单未误伤（`.trae/` 路径、专名、`governance_*`）
- [ ] 更新模式：快照已做；三分类结论逐条登记
- [ ] `--selftest` 红绿双过（先自检后扫描）
- [ ] `scan` 零未裁硬命中；waived 条目均有留痕登记；豁免目录已显式报告
- [ ] `pair` 文件对齐无缺失；差异均有分类结论
- [ ] frontmatter 全绿且技能名未变
- [ ] `.trae/documents/` 留痕文档已写（含校验输出原文 + 未决项）
- [ ] 交接摘要四态齐全，未决项显式列出
- [ ] **（rules 分支）** 1:1 文件集已枚举；结构分歧已停手（未自动拆分/合并）；`pair` 复验无未分类差异；未写 `.trae/rules/**`、`.eureka/**`
- [ ] **（agents 分支）** 三份包内副本存在；三目标已判「存在/缺失」；已存在差异仅报告未覆盖；缺失复制后 MD5 == 包内副本
- [ ] **（加载通道分支）** 已读 `opencode.json` 的 `instructions` 并判定是否覆盖 `.opencode/rules/`；缺失时未擅改、已作闸门包
- [ ] **（收尾）** 已原样输出固定完成文案（含「请重启 opencode 以完整加载」，字符串未改写、未拆分）
