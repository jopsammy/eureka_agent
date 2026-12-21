# f33 · 03 转化方案（源 → `.opencode/skills` 目标形态）

> 本方案为**草稿**（分析批产出）；转化执行属后续批次（05 执行计划 B1），须先过立案与转化口径裁定。
> 规范依据：`.opencode/skills/trae-to-opencode-migration/`（opencode 适配与改写纪律）+ `acp-skill-creator-6-1`（frontmatter/评测流程）+ f31 C02-028 教训（description ≤1024）。

## 一、源版本选择

| 源 | 用途 |
|---|---|
| **`cherry-studio/`（v2.0.0-rc.4）** | **转化抽取唯一基准**——它是 v1.9 的超集且更新（多 `cherry-electron-dev`/`demand-first-review`；`gh-pr-review`/`cherry-pr-test`/`gh-create-pr` 已演化，哈希对照在案） |
| `cherry-studio-v1.9/` | 仅作子集对照与差异复核（v1.9 独有内容无——已逐件哈希核对） |

## 二、映射表（源 → 目标）

| # | 源（v2 路径） | 目标 `.opencode/skills/<name>` | 变更类型 | 优先级 |
|---|--------------|-------------------------------|---------|--------|
| M1 | `.agents/skills/demand-first-review/` | `demand-first-review/` | 轻改（复制 + frontmatter 规范 + 可选中文 description） | P1 |
| M2 | `.agents/skills/gh-pr-review/` | `code-review/` | 重构裁剪（路由/工具名/references/eureka 语境衔接） | P1 |
| M3 | `.agents/skills/vercel-react-best-practices/` | `react-best-practices/` | 裁剪（去 Next.js/SSR/RSC 专属 ~12-14 条，保留 ~45-50 条 + 适用范围注记） | P2 |
| M4 | `.agents/skills/cherry-electron-dev/references/performance-debugging.md`（+实例节选） | 二择：`electron-dev-instance/`（轻量 skill）**或**族册增补 | 收缩改写（只吸收增量：性能排查 + 借用/替换语义） | P3（待裁） |

> 命名冲突检查：M1-M4 候选名与既有 29 项零冲突（见 02 §三）。

## 三、内容改写原则（对齐 opencode 规范）

### 3.1 frontmatter 铁律

1. `name` == 目录名，kebab-case（`^[a-z0-9]+(-[a-z0-9]+)*$`）；
2. `description` **1–1024 字符**（f31 S-16 实测教训：>1024 触发跨线 scan RED）；双语 description 建议（先中文触发语义、再英文，与 `acp-skill-creator-6-1` 风格一致）；
3. 以 `acp-skill-creator-6-1/scripts/quick_validate.py` 做机械复核（frontmatter 字段/长度/命名）。

### 3.2 Claude Code/Codex 专属 token 映射（本项目自建映射表）

| # | 源 token（语境） | opencode 目标 | 说明 |
|---|-----------------|--------------|------|
| 1 | `AskUserQuestion`（交互对话工具） | `question` | 参数语义按 opencode question 重写 |
| 2 | Agent tool / agent teams / 并行子代理（Claude Code Task） | `task`（`subagent_type=general`；并行=同一消息多 task 调用） | teams-review 类流程须整体重写或删除 |
| 3 | `$ARGUMENTS` / `/skill-name` slash 调用 | 自然语言（「按用户请求的 <参数>」） | 删除 slash 与参数占位语法 |
| 4 | `TodoWrite` | `todowrite` | 如出现 |
| 5 | `Read/Grep/Glob/Write/Edit/Bash/WebFetch`（调用语境） | 小写 `read/grep/glob/write/edit/bash/webfetch` | 仅调用/标题语境；正文普通词不误伤 |
| 6 | `~/.claude/skills`、`.claude/skills`、`.agents/skills`（本体路径引用） | 删除或改为 `.opencode/skills/` / 描述性表述 | `.agents/skills` 体系即将切净，不得留引用 |
| 7 | `npx skills` / skills.sh / `agent-browser` / `gh` CLI（外部工具断言） | 按 skill 处置：直接删（市场流/PR 流）或保留为可选前提（不移植该工具本身） | 只在定制版需要的场景保留 |

### 3.3 cherry/上游专属内容剔除

CherryHQ 仓库名、`Cherry Studio` 产品行为（迁移向导等）、`electron-builder.yml`/`release/v*` 发布链、`.github` 模板与 workflow、Windows 符号链接镜像机制、`pnpm skills:sync|check` 工作流——**一律剔除或替换为 eureka 对应物**（eureka 侧无 → 删除该分支语义）。

### 3.4 语义保真与分层衔接

1. reviewer-verifier 对抗机制、需求因果链等**核心语义不得翻译丢失**（改写只做平台适配）；
2. 与 eureka 既有资产显式衔接：`code-review` 中写明与 **GN-004（治理独立审查）** 的分工与顺序（本 skill = 提交前开发面自审；GN-004 = 独立核验），避免与 `popper-sword-*` 双词表冲突；
3. `react-best-practices` 加「适用范围」节：Electron + React 19 renderer（模块8 / cherry 渲染层薄挂点），Next.js 条目已裁剪；
4. 中文为主、英文保留原文术语（与现有 `.opencode/skills` 惯例一致）。

### 3.5 残留扫描（自检判据，供 B1 批执行）

转化后对每个新 skill 目录执行**零残留扫描**（自建 mini token 表，case-sensitive + 说明性提及白名单机制）：

```
AskUserQuestion | TodoWrite | \$ARGUMENTS | Agent tool | agent teams |
\.claude/skills | \.agents/skills | skills:sync | skills:check |
CherryHQ | cherry-studio | npx skills | /gh-pr-review | /prepare-release
```

判据：硬命中 = 0（说明性提及需行内注记 `port-check-waive: <理由>` 并逐条登记）；另跑 frontmatter 校验 + 文件对齐（源-目标件数对照表）。

## 四、各目标 draft 结构

### M1 `demand-first-review/`
```
SKILL.md   # 全文移植（106 行）；description 规范；正文零工具名（已核对）
```
### M2 `code-review/`
```
SKILL.md                     # 路由重写：local（工作树）/ commit / files；去 PR/teams/gh
references/
  code-checklist.md          # 保留（代码清单）
  doc-checklist.md           # 保留（文档清单）
  judgment-matrix.md         # 保留（危害分级判据）
  diagnosis.md               # 保留（诊断流程）
  local-review.md            # 重写为 opencode 语境（question/task 映射）
  （pr-review.md / teams-review.md / cherry-review-guidance.md / checklist-evolution.md / agents/openai.yaml → 删除或降为附录）
```
### M3 `react-best-practices/`
```
SKILL.md                     # 重写索引（优先级表保留，去 Next.js 分类或标注）
rules/                       # 62 → 保留 ~45-50（剔除 server-*/hydration-*/script-defer 等）
```
### M4（如裁转化）`electron-dev-instance/`
```
SKILL.md                     # 实例台账 + CDP 精确绑定 + 借用/替换纪律（eureka 语境：offset 端口谱）
references/perf-debugging.md # 由 performance-debugging.md 改写（去 Cherry/macOS 专属；链 eureka CDP 端口）
```
（若裁族册增补：性能排查手法 → `.trae/documents/工艺锚点族/10_机器活测与对账手册.md` §B，同册内循「增强入口」纪律。）

## 五、转化批闭合判据（B1）

- [ ] 目标目录存在且仅含 SKILL.md（+ references/rules 按 draft）；
- [ ] `quick_validate.py` frontmatter 全绿（name==目录名、kebab、description ≤1024）；
- [ ] 残留扫描 = 0 硬命中（waived 条目逐条登记）；
- [ ] 文件对齐：源→目标件数对照无缺（M2/M3 有裁剪说明清单）；
- [ ] 与既有 29 项零命名冲突（复算）；
- [ ] 留痕：`.trae/documents/YYYYMMDD_模块0_…md`（rules-6 模板）+ 本目录转化记录。
