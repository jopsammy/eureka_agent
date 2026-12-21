# f33 上游技能清收支线 · 01 全面盘点（分析批·只读）

> 批次：f33 分析批（pre-立案）｜日期：2026-10-19｜性质：**只读盘点**（本批不删/不移/不转化）
> 人类裁决依据（2026-10-18 逐字）：「第一，原有上游的skill应该切掉，不应该直接遗留在cherry仓。第二，这几个skill应该独立立起支线，继续分析。第三，融汇贯通转化为本项目skill，用不上的就删，用得上就转化。然后落地直接是.opencode\skills」
> 上游背景：f31 Q3 审计（C01-005 / C02-005）发现 cherry-studio-v1.9 内 `.claude/skills` + `.agents/skills`（git 跟踪 95 件）为上游自带开发工具链；f31 裁为「待重裁（豁免 / 按字面移除二择）」；2026-10-18 人类裁决落定 = **移除（切掉）+ 独立支线转化**。

## 〇、口径与范围

| # | 项 | 说明 |
|---|---|---|
| 1 | 「cherry 仓」对象 | 工程根下存在**两个** cherry 上游副本：`cherry-studio-v1.9/`（工作基底，AGENTS §4.2 登记）+ `cherry-studio/`（v2.0.0-rc.4 参照副本，**未列入 AGENTS §4.2 资产表**）。本盘点覆盖两者，v2 副本的处置范围=**待决项**（见 05 §四 D1）。 |
| 2 | 两个 git 域事实 | 两个 cherry 副本都是**独立嵌套 git 仓**；eureka 根仓对它们**未跟踪**（`git status` 显示 `?? cherry-studio-v1.9/`、`?? cherry-studio/`）。因此在 cherry 内删除只进 cherry 自己的未提交工作树，**不动 eureka 根仓**。 |
| 3 | 只读取证方式 | `git ls-files`（跟踪面）、`git status`（工作树差异）、目录枚举、文件哈希对照、上游 git log。清单原文落盘：`manifest_v19_tracked.txt`（95 行）/ `manifest_v2_tracked.txt`（102 行）/ `manifest_v19_runtime_resources.txt`（25 行）/ `manifest_v2_runtime_resources.txt`（25 行）。 |
| 4 | HEAD 锚 | v1.9 HEAD = `da22fb797343fd3760e5dd2d467eda9bf0017632`（tag v1.9.13）；v2 HEAD = `03d266e029…`（describe `v2.0.0-rc.4-1-g03d266e029`）。两副本 `.claude`/`.agents` 相对各自 HEAD **零改动**。 |

---

## 一、主对象：cherry-studio-v1.9 开发面技能体系（95 跟踪件）

### 1.1 `.agents/skills/`（真身库，85 跟踪件 / 11 顶层条目）

| # | 名称 | 件数 | 内容构成 | 用途初判 |
|---|------|-----|---------|---------|
| 1 | `cherry-pr-test` | 1 | SKILL.md（269 行） | Cherry PR 检出→debug 启动→CDP(agent-browser) UI 测试→测试报告 |
| 2 | `create-skill` | 1 | SKILL.md | 脚手架：在 `.agents/skills` 新建技能 + 同步/校验工作流 |
| 3 | `gh-create-issue` | 1 | SKILL.md | 按仓库 issue 模板创建 GitHub issue |
| 4 | `gh-create-pr` | 2 | SKILL.md + agents/openai.yaml | 按 PR 模板创建/更新 GitHub PR |
| 5 | `gh-pr-review` | 10 | SKILL.md + agents/openai.yaml + references×8（code/doc-checklist、judgment-matrix、diagnosis、local/pr/teams-review、checklist-evolution） | 多代理对抗式代码审查（reviewer-verifier + 风险分级自动修复；路由 local/pr/teams） |
| 6 | `prepare-release` | 1 | SKILL.md（175 行） | 发布流：收集提交→双语 release notes→改版本→release 分支 + PR |
| 7 | `vercel-react-best-practices` | 65 | SKILL.md + AGENTS.md + README.md + rules×62 | Vercel 官方 React/Next.js 性能规则集（MIT，8 类 62 条） |
| — | 元文件 | 4 | `.gitignore`(自动生成) + `README.md` + `README.zh.md` + `public-skills.txt`(7 公技名单) | 白名单/镜像治理 |
| 合计 | 7 技 | **85** | 1+1+1+2+10+1+65 + 4 | — |

### 1.2 `.claude/skills/`（镜像层，10 跟踪件）

- 7 个 **mode 120000 git 符号链接**（`cherry-pr-test` / `create-skill` / `gh-create-issue` / `gh-create-pr` / `gh-pr-review` / `prepare-release` / `vercel-react-best-practices`）→ 指向 `../../.agents/skills/<name>`；
- 3 个实体文件：`.gitignore`(211B 自动生成) / `README.md` / `README.zh.md`（自述 = "synced mirror，由 `pnpm skills:sync` 生成"）；
- **Windows 落盘形态**：cherry 仓 `core.symlinks=false` → 符号链接在磁盘上是 33–48B 的**指针文本文件**（内容 = `../../.agents/skills/<name>`）。切净时按普通文件删除即可，**不要**在 Windows 上尝试重建链接。

### 1.3 机制与命令（配套基建，属「切掉」对象）

| 对象 | 路径 | 事实 |
|---|---|---|
| 同步/校验脚本 ×3 | `scripts/skills-sync.ts` / `skills-check.ts` / `skills-common.ts` | 生成两份 `.gitignore`、同步镜像链接、白名单校验（`git ls-files` 对齐 + symlink 目标校验） |
| npm 命令 ×2 | `package.json` L49-50 | `skills:sync` / `skills:check` |
| CI 链嵌入 | `package.json` L80 | `ci:basic-check` 末尾含 `&& pnpm skills:check` |
| CI 步骤 | `.github/workflows/ci.yml` L145 | `run: pnpm skills:check` |
| 引用面 | `.github/workflows/prepare-release.yml` L40（读 `.agents/skills/prepare-release/SKILL.md`）｜`.github/pull_request_template.md` L57（链接 `/gh-pr-review`）｜`CLAUDE.md` L20/L36（fallback 读 `gh-create-pr`/`gh-create-issue` SKILL.md） | 均为上游原版文件（git log 有上游 PR 编号演进史），eureka 未改 |
| gitignore 白名单 | `.gitignore` L53-55 | `.claude/*` 忽略 + `!.claude/skills/` + `!.claude/skills/**` 白名单（专门为镜像开口） |

> 注：`claude-plugins` 目录**全仓不存在**（f31 已证 0 命中；本次复查同样 0）。「claude-plugins 遗留」实指 = §三-2 的 `plugins.json`（产品面）。

---

## 二、参照副本：cherry-studio（v2.0.0-rc.4）开发面技能体系（102 跟踪件）

- `.agents/skills/`：**90 跟踪件 / 13 顶层条目** = v1.9 的 7 技全部在 + **新增 2 技** + 元文件 4：
  - `cherry-electron-dev`（3 件：SKILL.md + references/electron-instance.md + references/performance-debugging.md）——Electron dev 实例台账管理（instance.json / CDP 精确绑定 / 借用-替换纪律）+ 性能排查 playbook；
  - `demand-first-review`（1 件）——「需求优先」审查法（审查新增共享面：root outcome→demand→owning layer→contract→consumer 因果链 + 反合理化护栏）；
  - `gh-pr-review` 已演化（11 件，+`references/cherry-review-guidance.md`；对 v1.9 同族 9 文件哈希对照：7 DIFF / 2 SAME）；`cherry-pr-test`、`gh-create-pr` 的 SKILL.md 亦 DIFF；其余 4 技 SAME。
- `.claude/skills/`：**12 跟踪件** = 9 链接 + 3 实体文件（多 `cherry-electron-dev`、`demand-first-review` 两条）。
- 配套基建同族：`scripts/skills-{common,check,sync}.ts`；`package.json` L50-51 + L89；`ci.yml` L155-156（`- name: Skills Check`）；`prepare-release.yml` L40；`pull_request_template.md` L54；`CLAUDE.md` L90/L98；`.gitignore` L56-58。

> **源版本选择结论（转化用）**：v2 副本为**超集且更新**（多 2 技；3 技已演化）→ 转化抽取以 **v2 为准**，v1.9 仅作对照。

---

## 三、产品面孤立资源（两个副本内各一套，各 25 跟踪件 = 删除对象 24 + 观察项 1）

这两组是**运行时产品的打包资源**，其消费方已于 S1「claudecode 全铲」（2026-08-07）删除 → 现为**随包携带、无人读取的孤儿资源**（只读调研复核：当前工作区零活跃消费）。

### 3.1 `resources/skills/`（19 件/副本）

| 名称 | 件数 | 内容 | 消费方状态 |
|---|---|---|---|
| `find-skills` | 1 | SKILL.md（skills.sh 市场发现/安装流） | 已删：`src/main/utils/builtinSkills.ts`（worktree D） |
| `skill-creator` | 18 | SKILL.md + LICENSE + agents×3 + assets×1 + eval-viewer×2 + references×1 + scripts×9（含 run_eval / aggregate_benchmark 等） | 同上；**本体已被本项目吸收为 `acp-skill-creator-6-1`**（结构同源：eval-viewer/references/scripts 对位） |

### 3.2 `resources/builtin-agents/cherry-assistant/.claude/`（5 件/副本）

- `plugins.json`（4 个 skill 的注册清单）+ `skills/`×4：`cherry-assistant-guide` / `faq-collector` / `issue-reporter` / `skills-manager`（Cherry 产品客服域，中文触发语）。
- 消费方链：上游 HEAD 由 `BuiltinAgentProvisioner.ts`「复制 `.claude/` 到工作区 + Claude Agent SDK 自动发现」消费；**该拷贝逻辑已随 S1 移除（worktree diff 实证）**。当前 `cherry-assistant` builtin agent 仍注册启动，但只读 `agent.json`（`type: "claude-code"` 与 `skills: [...]` 元数据亦不再被消费——观察项）。

---

## 四、关联项（S1 已删-未提交的同族残留，供切净批一并核对）

v1.9 工作树「已删除但 git 仍跟踪」的技能同族件（**均非 f33 新增对象，属 S1 遗留待提交面**）：

| 对象 | 跟踪件 | 工作树 | 说明 |
|---|---|---|---|
| `src/main/services/agents/skills/` | 6 | 文件已 D（留空 `__tests__/` 壳） | 运行时技能仓库/安装器（SkillService/SkillInstaller/SkillRepository/AgentSkillRepository） |
| `src/main/services/agents/services/claudecode/` | 13 | 文件已 D（留空 `__tests__/` 壳） | claudecode 运行时（S1 全铲对象） |
| `packages/shared/agents/claudecode/` | 2 | 文件已 D（空目录） | claudecode 类型/常量 |
| 空壳目录 | — | `__tests__` 空壳 ×2 + `packages/shared/agents/claudecode` 空壳 | 与 f31 C02-007「cherry 空目录壳 ×5」族**可能重叠**，执行前提请联动核对 |

> 另：v1.9 树内 `evidence/`（`??`）与 `.trae/documents/f13-infra-sweep/…` 为 f31 C02-010 在案对象，与技能无关，不并入。

---

## 五、总数汇总

| 对象集 | v1.9 | v2 副本 | 备注 |
|---|---|---|---|
| `.agents/skills` 跟踪件 | **85** | **90** | 7 技 vs 9 技 |
| `.claude/skills` 跟踪件 | **10** | **12** | 链接镜像 + 3 元文件 |
| 小计（开发面技能） | **95** | **102** | = f31 所报 95 的精确构成 |
| 配套基建 | scripts×3 + package.json（2 命令+1 链）+ ci.yml 1 步 + 3 引用面文件 + .gitignore 2 行 | 同族（行号见 §二） | 删除时须联动清引用 |
| 产品面孤儿资源 | **25** = 19（resources/skills）+ 5（.claude/）+ 1（agent.json 观察项） | **25** 同构 | 删除对象 = 24/副本；独立处置批（05 §四 D3） |
| 关联 S1 残留（已 D） | 21 跟踪件 | —（v2 无此改造史） | 供切净批核对，不新增动作 |

清单落盘（本目录）：`manifest_v19_tracked.txt`、`manifest_v2_tracked.txt`、`manifest_v19_runtime_resources.txt`、`manifest_v2_runtime_resources.txt`、`v19_head.txt`、`v2_head.txt`。
