# OPENCODE_MIGRATION.md — Trae→opencode 能力迁移映射与改写规范

> 2026-10-05 · 人类授权落根（原话：「写入映射改写md。授权。」）
> 状态：执行中——本文件既是迁移规范，也是验收基准。
> 关联留痕：`.trae/documents/20261005_模块0_opencode能力迁移与subagent解锁.md`
> 平台基线：opencode v1.18.34（`opencode --version` 实测）

---

## 0. 目标与边界

**目标**：让 opencode 在本项目内承载 AC 范式 v6 全套能力——rules 常驻（instructions）、27 个 skills 可发现可调用、GN-004 子代理可用、subagent 委派链解锁。

**边界（硬约束）**：

| 区域 | 性质 | 处置 |
|---|---|---|
| `.trae/**` | Trae 侧原文（canonical） | **只读不动**；改写只发生在派生副本 |
| `.opencode/rules/`、`.opencode/skills/` | opencode 侧派生工作副本 | 本规范唯一改写目标 |
| 根 `AGENTS.md` | 项目独有规则入口 | **不写入任何迁移内容**（人类要求：不被非项目工程直接污染） |
| 全局 `~/.config/opencode/opencode.json` | 本机 opencode 配置 | 仅按 §6 解锁项修改，改前备份 |
| `public/`、`.anchors/` | 治理保护资源 | 本次完全不触碰 |

**已知债务登记**：`.trae/rules` 与 `.opencode/rules` 形成双本——后续规则更新须两边同步（本批仅作一次性派生，不同步机制待后续断面裁决）。

---

## 1. 目录映射

| Trae 侧 | opencode 侧 | 机制 |
|---|---|---|
| `.trae/rules/rules-0..8.md` | `.opencode/rules/rules-0..8.md` | 复制 + 工具名改写；由 `.opencode/opencode.json` 的 `instructions: [".opencode/rules/*.md"]` 常驻注入 |
| `.trae/skills/<name>/`（27 件） | `.opencode/skills/<name>/`（27 件） | 复制 + 改写；opencode 默认扫描 `.opencode/skills/**/SKILL.md` |
| `.trae/specs/` | 不动（保留目录约定） | opencode 无平台级 spec；由 skill/rules 驱动读写 |
| `.trae/documents/AC核文件/GN-004.md` | `.opencode/opencode.json` → `agent.GN-004.prompt = {file:...}` | JSON 配置值支持 `{file:}` 替换（源码 `config/variable.ts` 实证；**md agent 正文不支持**） |

---

## 2. 工具名映射（唯一权威替换表）

| # | Trae 工具名 | opencode 目标 | 落地说明 |
|---|---|---|---|
| 1 | `AskUserQuestion` | `question` | 真实工具；参数 `questions:[{question, header, options, multiple}]` |
| 2 | `TodoWrite` | `todowrite` | 真实工具；`todos:[{content, status, priority}]` |
| 3 | `SearchCodebase` | `grep` / `glob` | 内容检索 → `grep`；文件名 → `glob` |
| 4 | `NotifyUser` | `notify_user`（协议语义名） | opencode 无独立工具；落地 = **直接输出文本**；阻塞式请示一律用 `question` |
| 5 | `parallel-sub-agent`（作 subagent_type） | `general` | opencode 内置通用子代理；并行 = 同一消息多 `task` 调用 |
| 6 | `general_purpose_task`（作 subagent_type） | `general` | 同上（Trae 两型在 opencode 归并为一） |
| 7 | `Read` / `Grep` / `Glob` / `Write` / `Edit` / `Bash` / `WebFetch` / `WebSearch` | `read` / `grep` / `glob` / `write` / `edit` / `bash` / `webfetch` / `websearch` | 已有等价；仅在「TRAE 特化命令」等调用语境规范为小写名 |
| 8 | `Skill`（调用） | `skill` | 真实工具：`skill({name})` |

**禁止替换（保留原样）**：

- `.trae/` 开头的**项目路径**（`.trae/documents/`、`.trae/specs/`、`.trae/rules/*` 等）——它们是工程真实目录，不是 Trae 平台痕迹；rules-0 的 `PROTECTED_PATTERNS = ["public/*", ".trae/rules/*"]` 保持不动。
- 专名：`GN-004`、`Geass`、`Homura`、`Madoka`、`Eukaryon`、`AC 范式`、13 条件编号（HC/SC/EC）等。
- 治理通道：`governance_submit`、`governance_query`（本项目自定义工具，已在 `.opencode/tool/` 生效）。

---

## 3. rules 改写规范（9 件）

1. 对 `.opencode/rules/rules-0..8.md` 逐件执行 §2 替换。
2. `subagent_type` 枚举统一：`("parallel-sub-agent", "general_purpose_task", "GN-004")` → `("general", "GN-004")`（涉及 rules-0 L402/L420、rules-7 L105/L135/L150/L161/L173 等）。
3. `launch(subagent_type="parallel-sub-agent", ...)` → `task(subagent_type="general", ...)`。
4. `TRAE 特化命令` 标题（如有）→ `opencode 工具约定`。
5. **不得**改动 `.trae/` 路径引用、业务语义、条件编号体系。
6. 改写后双目录全文零残留 token：`AskUserQuestion|TodoWrite|SearchCodebase|NotifyUser|parallel-sub-agent|general_purpose_task`。

**命中基线（改动前，宽口径）**：rules-0=44 处、rules-1=1、rules-5=11（含 `.trae/documents` 路径噪声，仅工具名需改）、rules-7=9；rules-6 的 9 处全部是 `.trae/` 路径（**不改**）；rules-2/3/4/8=0。
**六 token 实测基线（大小写敏感口径）**：rules-0=36、rules-1=1、rules-5=3、rules-7=9；**验证命令必须加 `-CaseSensitive`**——PowerShell 默认不敏感，会把映射产物 `todowrite` 误报为 `TodoWrite` 残留（R 批已实证）。

---

## 4. skills 改写规范（27 件）

1. 改写范围 = skill 目录内**所有** `.md` 及承载工具名断言的 `scripts/*.py`；其余脚本/资产不动。
2. 执行 §2 替换；`TRAE 特化命令` → `opencode 工具约定`。
3. `parallel-sub-agent` 相关句子按语义改写为「`task` 工具 + 隔离上下文子代理」，保留「真实分叉 / 并行 / 隔离」语义。
4. frontmatter 合规（复核项，允许修正，不得改技能名）：`name` = 目录名且匹配 `^[a-z0-9]+(-[a-z0-9]+)*$`；`description` 长度 1–1024。
5. 改写后零残留 token（同 §3-6）。

**命中文件清单（改动前，30 个文件）**：

| skill | 命中文件（处数） |
|---|---|
| acp-skill-creator-6-1 | SKILL.md(13)、references/stress-test-environment-guide.md(7)、references/tool-usage-guide.md(8)、references/workflow-details.md(3) |
| anchor-purification | SKILL.md(6)、skill-canvas.md(1)、references/diagnosis-playbook.md(2)、references/purification-worth-model.md(1)、scripts/selftest.py(1) |
| impeccable | reference/craft.md(1)、reference/document.md(2) |
| performance-lowering-meta | SKILL.md(5) |
| popper-sword | SKILL.md(3) |
| popper-sword-agent | SKILL.md(2) |
| popper-sword-coding | SKILL.md(4) |
| s0101 | SKILL.md(9) |
| s0102 | SKILL.md(25) |
| s0103 | SKILL.md(8) |
| s0201 | SKILL.md(6) |
| s0202 | SKILL.md(6) |
| s0203 | SKILL.md(12) |
| s0301 | SKILL.md(7) |
| s0401 | SKILL.md(6) |
| s0402 | SKILL.md(6) |
| s0601 | SKILL.md(8) |
| s0602 | SKILL.md(7) |
| gsap-*（8 件）、technical-writing-friction-diagnostics | 0 命中——仅需零残留复核 |

---

## 5. opencode 项目配置（`.opencode/opencode.json`）

```json
{
  "$schema": "https://opencode.ai/config.json",
  "instructions": [".opencode/rules/*.md"],
  "agent": {
    "GN-004": {
      "description": "GN-004 独立验证子代理（本义提示词经文件引用载入，本体不在调度面重写）",
      "mode": "subagent",
      "prompt": "{file:D:/eureka_agent/.trae/documents/AC核文件/GN-004.md}",
      "permission": { "...": "镜像全局 GN-004 权限，task 改为 allow（§6）" }
    }
  }
}
```

- `instructions` 一次性常驻 9 条 rules（~87KB/会话；成本已知，人类已拍板采纳）。
- **`{file:}` 仅在 JSON 配置值内生效**；不要把它写进 `.opencode/agents/*.md` 正文（源码 `config/agent.ts`：md 正文直接作为 prompt，不做替换）。
- 配置改动**不热加载**：保存后须重启 opencode 生效（本机会话为旧配置，用 `opencode debug config` 对新进程验收）。

## 6. 全局解锁（`~/.config/opencode/opencode.json`）

| 项 | 改前 | 改后 |
|---|---|---|
| `subagent_depth` | 1000000 | **999** |
| `agent.eureka.permission.task` | `{"*": "ask"}` | **`{"*": "allow"}`** |
| `agent.GN-004.permission.task` | `"deny"` | **`"allow"`** |

- Geass / Homura 未显式限制 task（默认允许），随 `subagent_depth=999` 获得嵌套委派能力。
- **保持不动**：GN-004 / Geass / Homura 的 write 边界（public/.anchors deny）、GN-004 的 webfetch/websearch deny、eureka 的受保护路径 deny——这些是治理角色语义，不属本次「task 能力解锁」范围。
- 备份：`~/.config/opencode/opencode.json.bak-20261005-migration`。

---

## 7. 验收标准

1. **静态**：`.opencode/rules` + `.opencode/skills` 零残留 token（§3-6 正则）；27 个 `SKILL.md` frontmatter 全绿（name/regex/description 长度）。
2. **配置**：项目根运行 `opencode debug config` → 解析成功；`instructions` 含 `.opencode/rules/*.md`；`agent.GN-004.prompt` 解析为 GN-004 提示词内容；`subagent_depth=999`；`task` 权限为 allow。
3. **通畅性**：`task(subagent_type="GN-004")` 实际调用返回六字段协议输出（当前会话为旧配置加载态，结论按「旧|新」标注；新配置以 debug config + 重启后复测为准）。
4. **复核**：主线程对改写产物抽查不少于 6 个文件（覆盖 rules-0 / s0102 / acp-skill-creator / anchor-purification / popper-sword / rules-7），核对替换语义与零残留。

**实测结果（2026-10-05）**：

- 六 token 全仓（`.opencode/rules` + `.opencode/skills`）case-sensitive 零残留 ✅；语义残留 `launch(` / `resume` / `response_language` / `"query"` 同步清零 ✅
- 27/27 `SKILL.md` frontmatter 全绿（name==目录名、regex、description 长度 114–359）✅
- `opencode debug config`（新进程）rc=0：`instructions=[".opencode/rules/*.md"]`、`subagent_depth=999`、GN-004 `prompt` 经 `{file:}` 解析为 `AC核文件/GN-004.md` 全文、eureka/GN-004 `task=allow`、GN-004 `webfetch=deny` 保持 ✅
- 规则注入实证（决定性）：新进程 eureka **未调用任何工具**，被问「上下文中是否存在字面量 `POST_TASK_ID_GATE`」→ 答 `YES` 并原样引用行 `` `POST_TASK_ID_GATE:` ``（该 token 仅存在于注入的 rules-7）。**结论：新进程常驻 = AGENTS.md + 9 条 rules 全部注入** ✅（早前「答出 general/GN-004」试探为弱证——可被 task 工具描述旁证，已由本测试取代）
- **生效边界（回答「新开 session 仍只见 AGENTS.md」）**：opencode 配置**不热加载**——已在运行的进程内新开 session 仍沿用启动时加载的旧配置（只有 AGENTS.md）；**必须整体退出并重启 opencode 进程**，`.opencode/opencode.json` 的 instructions 才会常驻。判别方法：重启后问 agent「引用注入规则中 `POST_TASK_ID_GATE` 所在行」，能原样引用即生效。
- GN-004 通畅性（新配置）：新进程 eureka → `task(subagent_type=GN-004)` → 子会话 `ses_ef7e7a9bbffeNtVcPiq95Kx9jf` 返回 `GN-004-CHANNEL-OK-FRESH`，事件流 `tool_use` 为硬证据 ✅；本会话直调（旧配置加载态）亦通 ✅
- **器械自检登记（假绿拦截）**：首次 `opencode run --agent GN-004` 被 CLI 拒绝（"subagent, not a primary agent"）回退 build，其输出的 `GN-004-CHANNEL-OK` 是假绿；已弃用该路径，改用主代理委派路径取得真证据。
- 规范外追加修正（已执行）：rules-7 `resume`/`Agent ID` 机制全量改写为 opencode `task_id` 机制；rules-0 四处 `launch(` → `task(`；rules-0 台账字段 `actual agent id` 注记 "opencode = task 工具返回的 `task_id`"。

## 8. 回退

- 整体回退：删除 `.opencode/rules/`、`.opencode/skills/`、`.opencode/opencode.json` 即回到迁移前（`.trae/**` 从未被触碰）。
- 全局回退：`Copy-Item ~/.config/opencode/opencode.json.bak-20261005-migration ~/.config/opencode/opencode.json -Force`。
- 根 md：删除本文件即回退（人类已授权新增）。

## 9. 委派与改写台账（执行后回填）

| 批次 | 委派对象 | 范围 | 状态 | 证据 |
|---|---|---|---|---|
| R | general | .opencode/rules 9 件 | ✅ 完成 | 六 token case-sensitive 零残留（含假阳性口径更正） |
| S1 | general | S 系列 skills 11 件 | ✅ 完成 | 11 文件零残留；11/11 frontmatter 绿 |
| S2 | general | acp / anchor / impeccable / performance 4 件（12 文件） | ✅ 完成 | 零残留 + py_compile OK + selftest 22/22 组 130 项 |
| S3 | general | popper×3 改写 + 9 目录复核 | ✅ 完成 | 零残留；清洁件核查无遗漏 |
| R2 | 主线程 | rules-7 task_id 全量重写 / rules-0 launch→task / 台账字段注记 | ✅ 完成 | 语义扫描零残留 |
| C | 主线程 | 项目配置 + 全局解锁 | ✅ 完成 | debug config rc=0；备份 `opencode.json.bak-20261005-migration` |
| V | 主线程 | 静态校验 + GN-004 双通道测试 | ✅ 完成 | 见 §7 实测结果（含假绿拦截登记） |
| H | — | 人类复核（重启后）：`<available_skills>` 27 项可见性、规则常驻观感 | ⏳ 待人类 | 重启 opencode 后生效 |
| 待裁 | — | ① AGENTS.md §3.1「三类 subagent」旧表述（核心资产未触碰）② acp 子件观察项（model_runner.py Claude 工具名断言 / schemas.md 指标键 / diagnosis-playbook「search 型」） | ⏳ 挂起 | 不影响主链，待人类裁决 |
