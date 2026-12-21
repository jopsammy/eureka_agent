# opencode 与 Trae 能力映射参考（迁移逐条对照）

> 日期：2026-10-05
> 性质：**参考件**（非规则锚点、非变更文档；不承担上下文保留义务）。用于评估 `.trae/` 资产（rules / skills / specs）向 opencode 迁移时的落位与改写。
> 依据：① opencode 官方文档（Agent Skills / Rules / Agents / Commands / Config）；② 本机源码 `opencode/packages/opencode/src/session/instruction.ts`、`src/config/config.ts`；③ 本仓实测（根 AGENTS.md 会话注入已确认；`.opencode/tool/` 自定义工具已生效；全局 `~/.config/opencode/opencode.json` 已定义 eureka/Geass/Homura/GN-004）。

## 〇、结论速览

| 问题 | 结论 |
|---|---|
| 建 `.opencode/` 能否自动继承 `.trae/` 的 rules/skill | **不能**。opencode 完全不扫描 `.trae/` |
| SKILL.md 格式能否迁移 | **格式兼容**（name/description frontmatter 同构）；但 15 个 skill 含 Trae 专有工具名，需翻译 |
| rules 能否常驻 | 需显式配置（`instructions`）或按需 Read；opencode 无 `.trae/rules` 自动加载 |
| 是否有 Trae 式 spec 能力 | **无内建**。以目录约定 + skill/command 自建；社区有 SDD 插件（OpenSpec / opencode-sdd 等） |
| 能否定义固定提示词的专用 agent | **能**。`.opencode/agents/*.md` 或 opencode.json `agent`（本仓已在全局配置 4 个） |

## 一、概念与目录级映射

| Trae 形态 | opencode 对应形态 | 迁移动作 |
|---|---|---|
| `.trae/rules/rules-*.md`（项目规则） | ① 根 `AGENTS.md`（目录级 findUp 自动常驻，首个命中生效）；② 任意 config 的 `instructions`（路径/glob，可指向 `.opencode/rules/*.md`） | 二选一：维持"指针 + 按需 Read"；或缺省常驻则加 `instructions` |
| `.trae/skills/<name>/SKILL.md` | `.opencode/skills/<name>/SKILL.md`（兼容 `.claude/skills/`、`.agents/skills/`；全局在 `~/.config/opencode/skills/`） | 搬目录 / 建 Junction；名称须匹配目录名 |
| `.trae/specs/`（spec/tasks/checklist 三件套） | **无平台级对应**；保留目录约定 + 自建 `.opencode/commands/*.md` 入口；可选社区 SDD 插件 | 维持约定（agent 照常读写） |
| Trae subagent / `parallel-sub-agent` | `task` 工具（`subagent_type`）；并行 = 同一条消息发起多个 task 调用 | 改写调用写法 |
| Trae 角色 agent（固定提示词） | `.opencode/agents/<name>.md` 或 opencode.json `agent.<name>`（`prompt` / `{file:...}`） | 本仓已有 4 个 → 照搬 |
| Trae 项目外挂提示词目录 | opencode 无此概念；等价能力 = config `instructions` 显式列文件 | 显式配置 |

## 二、工具调用逐条映射（写法级）

> 左列 = Trae 文档/旧 skill 中的工具名；右列 = opencode 原生工具与调用写法。命中文件：`s0101`~`s0602` 全系 + `popper-sword` 系 + `acp-skill-creator-6-1` + `performance-lowering-meta` 等 15 项。

| # | Trae 写法 | opencode 写法 | 备注 |
|---|---|---|---|
| 1 | `AskUserQuestion(question=..., options=[...])` | `question({questions:[{question, header, options:[{label, description}], multiple?}]})` | 阻塞式人类裁决；默认附"自定义回答"项 |
| 2 | `TodoWrite(...)` | `todowrite({todos:[{content, status, priority}]})` | status = pending / in_progress / completed / cancelled |
| 3 | `SearchCodebase(pattern)` | 内容 → `grep({pattern, path?, include?})`；文件名 → `glob({pattern, path?})` | 拆成两个工具 |
| 4 | `parallel-sub-agent(任务)` | 同一条消息发多个 `task({description, prompt, subagent_type})` | 并行靠"多 tool call 同帧"实现；可带 `task_id` 续接 |
| 5 | `Read` / `Grep` / `Glob` | `read` / `grep` / `glob` | 同名或近名 |
| 6 | `Write` / `Edit` | `write` / `edit` | 受保护路径由 `permission` deny + 治理上交接管 |
| 7 | `Bash` | `bash` | 本仓既有约束：node.exe 须经 Python subprocess 绕过安全层 |
| 8 | `NotifyUser(L2 通知)` | 无工具 = 直接回复文本 | |
| 9 | `NotifyUser(L3 请示)` / EC-7 | `question` 或本仓治理通道 `governance_submit(submission_type=advisory)` | 本仓优先治理通道 |
| 10 | GN-004 独立审查 | `task(subagent_type="GN-004")` 或本仓 `governance_submit(submission_type="GN-004")` | 本仓现行 = 后者 |
| 11 | `[V]` 双重闸门 | 平台无对应概念；本仓 = `governance_submit` + `question` | 治理层专属 |
| 12 | skill 调用（隐含） | `skill({name:"<skill-name>"})` | 先出现在 `<available_skills>` 才可调用 |
| 13 | `webfetch` / `websearch` | 同名工具 | |

**skill 正文改写规则**：

- 将 "TRAE 特化命令" 段标题改为 "opencode 工具约定"；
- 逐词替换：`AskUserQuestion` → `question`；`TodoWrite` → `todowrite`；`SearchCodebase` → `grep`/`glob`；`parallel-sub-agent` → `task`；`NotifyUser` → 文本输出（阻塞场景用 `question`）；
- 触发条件、判据、输出契约属方法论内容，**无需改动**。

## 三、项目级常驻提示词的三种落位（含 .opencode 内侧写法）

opencode 的"常驻"注入通道（源码 `session/instruction.ts`）：

1. **根/目录级 AGENTS.md（自动）**：从当前目录向上 findUp `AGENTS.md`（次选 `CLAUDE.md`；`CONTEXT.md` 已废弃），**首个命中生效**；读取某子目录文件时会带出其目录链上的 AGENTS.md（实测：读 `opencode/` 源码时该仓 AGENTS.md 被自动附加）。
2. **config `instructions`（显式）**：任意生效的 config（根 `opencode.json` 或 **`.opencode/opencode.json`**）中：

   ```json
   {
     "$schema": "https://opencode.ai/config.json",
     "instructions": [".opencode/rules/*.md", ".trae/rules/rules-3.md"]
   }
   ```

   路径相对工程根；支持 glob 与远程 URL；文件可物理位于 `.opencode/` 内 → **这就是"`.opencode` 内侧的常驻规则"的实现方式**。
3. **全局层**：`~/.config/opencode/AGENTS.md`（跨项目常驻）。

**不存在**：`.opencode/rules/` 自动扫描、`.opencode/AGENTS.md` 自动加载、`.trae/rules` 自动加载。

**成本提示**：9 个 rules 合计约 87KB（rules-0 26.5KB + rules-8 20.4KB）。全量走 `instructions` 会每会话注入；建议维持"AGENTS.md 指针 + 按需 Read"或只注入高频小文件。

## 四、固定提示词 agent 的两种写法

**A. Markdown 文件**（`~/.config/opencode/agents/<name>.md` 或本项目 `.opencode/agents/<name>.md`）：

```markdown
---
description: 一句话说明何时使用
mode: subagent            # primary | subagent | all
model: Cherry-deepseek/deepseek-v4-pro
temperature: 0.1
permission:
  edit: deny
  bash: deny
---
你是一个……（正文即系统提示词）
```

文件名即 agent 名；子代理经 `task` 工具或 `@名字` 调用；`permission.task` 控制可调度范围。

**B. JSON 配置**（任意 config 的 `agent` 键；本仓现用形态）：

```jsonc
"agent": {
  "Geass": {
    "description": "契约管理者代理",
    "mode": "subagent",
    "prompt": "{file:D:/eureka_agent/modules/模块3_控制面闸门/agent_config/Geass/<提示词文件>}",
    "permission": { "write": { "public/**": "allow", "**": "deny" } }
  }
}
```

- `{file:...}` 用外部文件承载长提示词（本仓 GN-004 即此形态，指向 `.trae/documents/` 下提示词档）；
- `hidden: true` 隐藏 @ 菜单；`steps` 限制迭代；`subagent_depth` 控制嵌套深度（本仓全局设为 1000000）。

## 五、spec 能力对照

| Trae spec 要素 | opencode 对应 |
|---|---|
| spec/tasks/checklist 三件套 | 无平台支持；纯目录约定（`.trae/specs/` 可原样保留） |
| spec 阶段机 / `[V]` 闸门 | 无；本仓由治理层（governance_submit）+ rules-0/1 承载 |
| spec 生成入口（如 /spec） | 自建 `.opencode/commands/*.md`（模板可用 `$ARGUMENTS` 注入）；或挂社区插件（OpenSpec / opencode-sdd / spec-kit 等） |

**建议**：保留 `.trae/specs/` 为真相源；把"新建 spec / 收尾对账"做成 1~2 个 command + skill，其余流程语义不变。

## 六、迁移检查清单

- [ ] `.opencode/skills/` 建立（Junction/拷贝 `.trae/skills`，27 项）
- [ ] 15 个含 Trae 工具名的 skill 逐条翻译（§二）
- [ ] rules 注入策略拍板（全量 instructions vs 指针+按需 Read；成本见 §三）
- [ ] 根 AGENTS.md 增补一句强制懒加载指令（opencode 不解析 AGENTS.md 内的 @引用）：  
      "凡遇引用（`@/file://` 或 §3.1 规则表），必须用 read 工具按需加载，不得凭记忆假设其内容"
- [ ] 验证：新会话 `<available_skills>` 出现 27 项；`instructions` 目标文件出现在系统提示
- [ ] spec 入口 command（可选）

## 七、来源

- opencode 文档：`/docs/skills`、`/docs/rules`、`/docs/agents`、`/docs/commands`、`/docs/config`（2026-10-03 版）
- 本机源码：
  - `opencode/packages/opencode/src/session/instruction.ts`（L60-68 全局/项目文件链；L122-133 首个命中；L135 起 instructions 展开）
  - `opencode/packages/opencode/src/config/config.ts`（L425-426 `.opencode` 目录内 `opencode.json/jsonc` 加载；L140 根候选名 `opencode.jsonc/opencode.json/config.json`）
- 本仓实测（2026-10-05）：根 AGENTS.md 已注入本会话；`.opencode/tool/` 4 个自定义工具已生效；`.opencode/skills/` 尚不存在；27 个 `.trae/skills` 全部未加载。
