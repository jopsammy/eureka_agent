# 映射执行细则（mapping-table）

> **权威声明（自包含）**：本文件 + [update-mode-protocol.md](update-mode-protocol.md) 是本 Skill 的**运行时唯一执行权威**（映射表 / 语义改写 / 保留清单 / 陷阱），**不依赖任何外部文档**。
> 历史来源：2026-10-05 一次性迁移批产出的 27 件改写副本与其规范对照（该批规范文档位于工程根，仅作沿革对照，**本 Skill 运行时不读取、不作为依赖**）；样例均取自 `.trae/skills` → `.opencode/skills` 实际 diff。

## §1 机械映射（含语境选择）

以下替换为**调用/描述语境**下的规范写法；同一词作普通语言使用时不得误伤（如正文里的英文 "read" 无需处理，`Read` 作工具调用才映射）。

| # | Trae 侧 token | opencode 侧 | 语境规则与注意 |
|---|---|---|---|
| 1 | `AskUserQuestion` | `question` | 一切「向人类结构式提问／请示」语境；opencode 真实工具。参数结构 `questions:[{question, header, options, multiple}]` |
| 2 | `TodoWrite` | `todowrite` | 任务状态跟踪语境；`todos:[{content, status, priority}]`。**注意大小写**：映射产物 `todowrite` 不是残留（PowerShell 默认大小写不敏感，需 `-CaseSensitive` / 正则精确匹配） |
| 3 | `SearchCodebase` | `grep` / `glob` | **语境二选一**：内容检索 → `grep`；文件名/路径 → `glob`；一句并列时按语义拆开（如「检索用 `read` / `grep` / `glob`」） |
| 4 | `NotifyUser` | `notify_user`（协议语义名） | opencode **无独立工具**：落地 = **直接输出文本**；**阻塞式请示一律 `question`**。引用处保留「notify_user」名并补注「协议语义名，落地 = 直接输出文本」 |
| 5 | `parallel-sub-agent`（作 `subagent_type`） | `general` | 仅 subagent_type 枚举语境机械替换；散文/标题语境走 §2 语义改写 |
| 5b | `general_purpose_task`（作 `subagent_type`） | `general` | 同上；Trae 两型在 opencode 归并为一型 |
| 6 | `Read` `Grep` `Glob` `Write` `Edit` `Bash` `WebFetch` `WebSearch` `Skill`（工具调用/章节标题语境） | `read` `grep` `glob` `write` `edit` `bash` `webfetch` `websearch` `skill` | 仅在工具调用或「工具约定」章节语境规范为小写名；正文叙述中的普通词不处理 |
| 7 | `TRAE 特化命令`（标题） | `工具约定` | 章节标题整体替换 |

**参数名映射**（出现在工具用法的参数说明/示例中）：

| Trae 参数 | opencode 参数 | 说明 |
|---|---|---|
| `task`（子代理任务参数） | `prompt` | `task` 工具的参数名；`launch(subagent_type=…, task=…)` 整体改写见 §2 |
| `query`（task 子代理任务参数） | `prompt` | 仅 task 语境；websearch 的查询参数名保持 `query` |
| `response_language` | （删除） | opencode 无此参数：语言要求写进 `prompt`，如「（用中文回复）」 |
| `num`（websearch 结果数） | `numResults` | 默认 8（Trae 默认 5） |
| `lr`（websearch 语言限制） | （删除） | 语言限制无对应；按需补充 `livecrawl`（`fallback`/`preferred`）与 `type`（`auto`/`fast`/`deep`） |
| —（webfetch 新增） | `format` / `timeout` | `format`: 返回格式（text/markdown/html）；`timeout`: 秒，上限 120 |

## §2 语义改写（不可机械替换，逐处理由）

1. **子代理调用 / 分叉**
   - 前：`launch(subagent_type="parallel-sub-agent", task="基于[结构化需求]，以[设计倾向]生成一个完整方案。...")`
   - 后：`task(subagent_type="general", prompt="基于[结构化需求]，以[设计倾向]生成一个完整方案。...")`
   - 散文处（description / 正文 / 标题）：
     - 前：「通过 `parallel-sub-agent` 在隔离上下文中并行制造至少 3 条真实候选方案」
     - 后：「通过 `task` 工具在隔离上下文中并行调度多个子代理，制造至少 3 条真实候选方案」
     - **语义保真三要素**：真实分叉 / 并行 / 隔离上下文——一个都不能丢。
   - 降级句：`parallel-sub-agent 不可用` → `task 子代理调度不可用`；`降级为 general_purpose_task 串行生成` → `` 降级为 `general` 子代理串行生成 ``。

2. **search 子代理禁止**
   - 前：「search subagent仅用于纯搜索任务，无法编辑/写入文件」
   - 后：「纯搜索任务优先用 `grep` / `glob` / `read` 完成，无需为此拉起子代理」
   - 硬规则（保留）：`subagent_type="search"` 在 opencode 侧**任何时候不允许**。

3. **语言与参数**
   - `response_language="中文"` → 删除参数，`prompt` 内注「（用中文回复）」；降级重试改英文 → 「改用英文 `prompt` 重试」。

4. **API 章节**
   - 标题：`## AskUserQuestion / NotifyUser / TodoWrite / Task（Subagent） / WebSearch / WebFetch` → `## question / notify_user / todowrite / task（Subagent） / websearch / webfetch`。
   - `NotifyUser` 节补说明行：「协议语义名——opencode 无独立工具，落地 = 直接输出文本；阻塞式请示一律用 `question`。」

5. **frontmatter / 正文里的触发词**
   - description 中的 Trae 机制名（如「parallel-sub-agent」）同样按语义改写（「task 工具并行调度的多个子代理」），保证召回语义与 opencode 现实一致。

## §3 保留清单（禁止替换）

| 保留项 | 例 | 理由 |
|---|---|---|
| `.trae/` 开头的项目路径 | `.trae/documents/`、`.trae/specs/`、`.trae/rules/*` | 工程真实目录，不是 Trae 平台痕迹；`rules-0` 的 `PROTECTED_PATTERNS = ["public/*", ".trae/rules/*"]` 原样 |
| 专名 | `GN-004`、`Geass`、`Homura`、`Madoka`、`Eukaryon`、`AC 范式`、HC/SC/EC 条件编号 | 本体不可翻译/改写 |
| 治理通道 | `governance_submit`、`governance_query` | 本项目自定义工具，已在 `.opencode/tool/` 生效 |
| `subagent_type="GN-004"` 等治理子代理引用 | — | 治理链路原样；GN-004 拉起路径按模式（dev `task`；产品 eureka 治理链 `governance_submit`）；子代理可在自身委派范围内自行发起并闭环 GN-004 审查（不得越级自行宣称闭合）；越级 / 人类裁决点返回闸门包 → 上级裁决 → 同一 `task_id` 续接 |

## §4 陷阱（迁移批实证，防重复踩坑）

1. **大小写陷阱**：PowerShell 默认大小写不敏感——`todowrite`（映射产物）会被误报为 `TodoWrite` 残留。校验必须 case-sensitive（`-CaseSensitive` 或 Python 精确正则）。扫描器已内置该样例自检。
2. **`.trae/` 路径不是残留**：`rules-6` 的 9 处命中全部是 `.trae/documents` 路径（不要改）；仅工具名需要改。
3. **`general` 语境敏感**：只在 `subagent_type` 枚举/调用语境替换；散文里的「general」不随便改，散文改写走 §2。
4. **`question` 是普通词**：不得把正文里所有 "question" 都当 `AskUserQuestion` 处理；仅映射源 token 的精确串。
5. **仅复制范围不动**：其余脚本/资产/二进制只复制不改写；发现 `.py` 内工具名断言（如 selftest 表行 `general_purpose_task`）时该文件进入改写范围——**看断言不看扩展名**。
6. **frontmatter 双口径**：`name` == 目录名 + `^[a-z0-9]+(-[a-z0-9]+)*$`；`description` 1–1024 字符；**不得改技能名**，只修格式。
7. **签发者噪声**：迁移批遗留观察项（`model_runner.py` Claude 工具名断言、`schemas.md` 指标键等）挂起待裁——转换新 skill 时如触碰同类内容，登记而不是擅改。
8. **说明性提及 ≠ 残留**：语义模式的「禁止/严禁/不允许/不得/无此/不存在」语境（如「opencode 无 `response_language` 参数」「严禁 `subagent_type="search"`」）是**合法说明**，校验器降级为 soft；**赋值/调用形态**（`response_language=`、裸调用 `launch(`——实现口径 `(?<![\w.])launch\s*\(`，`x.launch(` 库方法调用不判）才判硬。校准依据 = 迁移批产物实测假红三例（`acp-skill-creator` 的禁令说明），2026-10-05 第一轮修正；第二轮校准（2026-10-05）：Playwright 库方法调用假红两例（`p.chromium.launch(headless=True)`、JS `chromium.launch()`），判据收窄 + selftest 补负样例。
9. **扫描豁免有界**：`trae-to-opencode-migration` 目录整体豁免源侧 token 扫描（本 Skill 文档按职责保留 token 名作映射说明），豁免在输出中**显式报告**；豁免外的文件一律照常判。frontmatter 校验对所有目录**不豁免**。
10. **库方法调用 ≠ 残留**：`x.launch(`（Playwright / Puppeteer 等）结构上不构成 Trae 残留（Trae 侧为**裸工具调用**），判据只捕裸调用、不判方法调用；实证两例见第 8 条（2026-10-05 第二轮校准）。
11. **已裁误报通道**：确证为扫描器误报的行 → 行内 `port-check-waive: <理由>` 注记（降级 waived、不阻断、输出逐条列出）+ `.trae/documents/` 登记；**用 waiver 掩盖真残留 = 违规**；属判据缺陷的应回修 `port_check.py` 并补 selftest，不以 waiver 长期兜底。

---

## §5 rules 迁移（仅 1:1 同名文件）

> **人类裁决（2026-11-07）**：rules 迁移范围 = **仅 `.trae/rules → .opencode/rules`**；**只支持 1:1 同名文件**；结构分歧一律**停手并回报需人类裁决**，不得自动拆分/合并。**不得写 `.eureka/**`**（产品侧规则不在本 Skill 范围）。

### §5.1 适用范围与文件集

| 项 | 口径 |
|---|---|
| 方向 | **单向**：`.trae/rules/<file>` → `.opencode/rules/<file>`。反向（`.eureka`↔`.trae`、`.opencode`→`.trae`）**不在本 Skill** |
| 判定 | 两侧**同名同扩展**才算 1:1：`.trae/rules/rules-N.md` ↔ `.opencode/rules/rules-N.md` |
| 源侧清单 | 运行时枚举 `.trae/rules/*.md`；目标 `.opencode/rules/*.md` 作对照 |
| 迁移动作 | 对 1:1 文件：读源 → 按 §1 机械映射 + §2 语义改写 → 与既有目标**差异对照**（更新模式协议）→ 最小改动或新增 |
| 复验 | 复用 `scripts/port_check.py`（**不新增子命令**）：`pair .trae/rules .opencode/rules` + 对目标文件逐件人工核对 frontmatter 无关（rules 无 frontmatter）；1:1 文件名必须完全一致 |

### §5.2 结构分歧停手条件（硬闸门）

满足**任一**即属结构分歧 → **停止该分支、不自动拆分/合并**，作为闸门包回报人类裁决：

1. 源侧**单文件**对应目标侧**多文件**（实证：`.trae/rules/rules-7.md` ↔ `.opencode/rules/rules-7-a.md` + `rules-7-b.md`）；
2. 源侧**多文件**对应目标侧**单文件**；
3. 同名文件存在**无法用 §1/§2 解释**的内容差异（如整节增删、非映射性语义分叉）；
4. 源侧存在目标侧**完全缺失**的 rule 文件，或反之（`pair` 报 `missing in target` / `extra in target`）且一方为结构性新增/删除；
5. 两侧存在**多文件交叉引用**（拆分后互相引用），无法确定谁是正本。

**停手处置**：登记《现状（文件清单 + 差异摘要）→ 候选选项（人工裁决拆分/合并/维持）→ 待决问题》，**不写入目标侧**；由人类裁决后另批执行。

### §5.3 1:1 文件迁移流程

1. **枚举与配对**：列出 `.trae/rules/*.md` 与 `.opencode/rules/*.md`；建立同名 1:1 集；非 1:1 项 → §5.2 停手。
2. **映射改写**：1:1 文件按 §1（机械映射）+ §2（语义改写）执行；**§3 保留清单照常适用**（`.trae/` 路径、专名、`governance_*` 不动）。
3. **差异对照（更新模式）**：目标已存在时按 [update-mode-protocol.md](update-mode-protocol.md) 做改前快照 + 三分类（A 预期映射差 / B 真漂移 / C 本地性修改），只搬 B；A/C 登记。
4. **写入边界**：只写 `.opencode/rules/**`（本 Skill 的 rules 分支允许写此处；**`.trae/rules/**` 只读**）。**`.eureka/**` 零触碰。**
5. **复验**：`python scripts/port_check.py pair .trae/rules .opencode/rules`；
   - 剩余差异须全部为 A/C 类或 §5.2 已停手项；
   - 1:1 文件名集合完全一致；
   - 输出原文进留痕文档。

### §5.4 rules 迁移自检清单

- [ ] 1:1 文件集已枚举，非 1:1 项已按 §5.2 停手（未擅自拆分/合并）
- [ ] 映射 + 语义改写已按 §1/§2 执行；§3 保留项未误伤
- [ ] 更新模式下已做改前快照 + 三分类登记
- [ ] `pair` 复验：无未分类 review hunk / 无意外 `missing in target`
- [ ] 未写 `.trae/rules/**`、`.eureka/**`

---

## §6 agents 安装（三个治理 agent：GN-004 / Geass / Homura）

> **人类裁决（2026-11-07）**：三个治理 agent 的 prompt 已内置本 Skill `references/agents/`（`references/agents/<Name>/prompt.md`，保持可直接复制回的目录结构）。运行时检查目标 `.opencode/agents`，**缺失才复制，已存在绝不覆盖，有差异只报告**。

### §6.1 内置来源与目标

| Name | 包内副本（源） | 目标（opencode 运行时） |
|---|---|---|
| GN-004 | `references/agents/GN-004/prompt.md` | `.opencode/agents/GN-004/prompt.md` |
| Geass | `references/agents/Geass/prompt.md` | `.opencode/agents/Geass/prompt.md` |
| Homura | `references/agents/Homura/prompt.md` | `.opencode/agents/Homura/prompt.md` |

### §6.2 运行时安装动作（先查后补、不覆盖）

对每个 Name 依次判定：

1. **目标存在** → **绝不覆盖**。可选比对哈希（MD5）：
   - 一致 → 记录「存在·一致」；
   - 不一致 → **只报告差异**（源/目标 MD5 + 建议人工核对），**不得写目标、不得回写源**；
2. **目标缺失**（目录或 `prompt.md` 不存在）→ 从包内 `references/agents/<Name>/prompt.md` **复制**（保持目录结构）→ 复制后校验 MD5 与源一致；
3. **包内副本缺失/损坏** → 停：Skill 包不完整，不得凭记忆重写 agent prompt；`question`。

### §6.3 agents 安装自检清单

- [ ] 三份包内副本均存在（`references/agents/{GN-004,Geass,Homura}/prompt.md`）
- [ ] 运行时已对三目标做「存在/缺失」判定
- [ ] 已存在文件的 MD5 差异仅**报告**、未覆盖
- [ ] 缺失文件复制后 MD5 == 包内副本

---

## §7 加载通道检查（`.opencode/opencode.json` → `instructions`）

> **人类裁决（2026-11-07）**：必须检查 `.opencode/opencode.json` 的 `instructions` 是否包含 `.opencode/rules/*.md`（或等价覆盖 `.opencode/rules/` 的 glob）。**缺失 → 不得自行修改，显式要求人类授权后再打通。**

### §7.1 判定口径

1. 读取 `.opencode/opencode.json`，取 `instructions` 数组；
2. 判定是否存在条目**等价覆盖** `.opencode/rules/`：
   - 精确串 `.opencode/rules/*.md`；
   - 或等价 glob（如 `.opencode/rules/**`、`./.opencode/rules/*.md` 等——以「实际覆盖 `.opencode/rules` 下 `.md` 文件」为准）；
3. **命中** → 加载通道 PASS（记录实际条目原文）；
4. **缺失** → 加载通道 FAIL → **停手，不修改配置文件**；作为闸门包要求人类授权后再打通（给出现状 + 建议条目 + 待决问题）。

### §7.2 配置不热加载 → 重启

- opencode 的 `instructions` / agents / rules 变更**不热加载**；任何安装/补齐动作完成后，必须输出含「请重启 opencode 以完整加载」的固定完成文案（见文末）。
- 本 Skill 不自动重启 opencode；重启提醒已并入固定文案，输出时不得拆分/省略。

### §7.3 加载通道自检清单

- [ ] 已读取 `.opencode/opencode.json` 的 `instructions`
- [ ] 已判定是否等价覆盖 `.opencode/rules/`（记录命中条目原文）
- [ ] 缺失时**未擅自修改**配置，已作闸门包要求人类授权

---

## 固定完成文案（收尾必须原样输出）

成功收尾时，必须原样输出以下固定文案（**字符串不得改写**；重启提醒已并入文案，**不得拆分/省略**）：

```
已确认，完成AC范式v6.99版本/Eureka Agent套件残血版加载安装；请重启 opencode 以完整加载
```
