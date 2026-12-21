# f33 · 02 逐件评估矩阵（分析批）

> 源 = cherry 上游技能（**转化抽取以 v2.0.0-rc.4 副本为准**，v1.9 为子集对照）。
> 分类口径：①可直接用 ②需改造适配 ③弃用（不转化）。
> 计数：**①1 / ②3 / ③11 = 15 件**（开发面 9 + 产品面 6）。

## 一、评估矩阵总表

| # | 名称（源） | 路径（源） | 功能摘要 | 分类 | 依据与备注（②给改造方向草稿） |
|---|-----------|-----------|---------|------|------------------------------|
| 1 | `demand-first-review` | v2 `.agents/skills/demand-first-review/`（1 件，106 行） | 「需求优先」审查法：审查**新增共享面**（API/IPC/参数/类型/配置/扩展点）是否由真实需求承载——因果链 `root outcome → demand → owning layer → contract → consumer` + 消费者合法性分级 + 五条架构需求测试 + 反合理化护栏表 | **①可直接用** | 纯方法论文本，无任何 Claude/Codex 专属工具名与命令；与 eureka「奠基性构筑」(AGENTS §4.11)、契约纪律、f31 式审计（消费者/归属审查）**同构互补**。转化动作 = 复制 + frontmatter 合规核对（name/description ≤1024）+ 可选补中文 description。目标 `.opencode/skills/demand-first-review/`。 |
| 2 | `gh-pr-review`（v2 演化版） | v2 `.agents/skills/gh-pr-review/`（11 件） | 多代理对抗式代码审查：reviewer-verifier 对抗机制 + 风险分级自动修复；路由 = diag / PR / local / teams；附 code-checklist、doc-checklist、judgment-matrix、diagnosis、cherry-review-guidance | **②需改造** | 改造方向：目标形态 `.opencode/skills/code-review/`——①路由重写：删 gh/PR/teams 依赖，保留「本地工作树 / 提交 / 文件」审查径（eureka 无 GitHub 流程、无远程仓）；②工具名映射：`AskUserQuestion`→`question`、Agent teams→`task` 并行子代理、`$ARGUMENTS`/slash 调用→自然语言；③references 裁剪：保留 `code-checklist`/`doc-checklist`/`judgment-matrix`/`diagnosis`，`local-review` 重写为 opencode 语境，`pr-review`/`teams-review` 删除或降为可选；④eureka 语境衔接：明示与 **GN-004 治理审查**分工（本 skill = 提交前开发面自审；GN-004 = 独立治理核验）与 popper-sword 关系。价值 = 降低 GN-004 前的基础缺陷率；成本 = 中。 |
| 3 | `vercel-react-best-practices` | v2 `.agents/skills/vercel-react-best-practices/`（65 件，~194KB，MIT） | Vercel 官方 React/Next.js 性能规则集：8 类 62 条（waterfalls/bundle/server/client/rerender/rendering/js/advanced），逐条含反例-正例与量化 | **②需改造** | 改造方向：目标形态 `.opencode/skills/react-best-practices/`（SKILL.md + rules/ 裁剪版）——①**剔除 Next.js/SSR/RSC 专属**：`server-*` 8 条、`rendering-hydration-no-flicker`/`rendering-hydration-suppress-warning`、`rendering-script-defer-async`、`async-api-routes`（Next 语境）、`bundle-dynamic-imports`（改为动态 import 通用表述或删）、`client-swr-dedup`（视依赖）；②保留 ~45-50 条通用 React/JS/渲染规则（rerender/rendering/js/client 类为主）；③加适用范围注记：eureka = Electron + React 19 renderer（模块8 + cherry 渲染层薄挂点），无 Next.js。价值 = eureka 前端资产（模块8）已有开发面，直接受益；成本 = 低-中（裁剪 + 说明）。 |
| 4 | `cherry-electron-dev` | v2 `.agents/skills/cherry-electron-dev/`（3 件） | Electron dev 实例台账管理（instance.json 记录/校验、CDP 精确目标绑定、借用-替换纪律）+ 性能排查 playbook（Performance.getMetrics / 交互 trace / 内存与分配 / 启动分析；Playwright connectOverCDP） | **②需改造（低优先）** | 改造方向（二择，待裁）：**(a)** 族册增补——把 `performance-debugging.md` 的探查手法折叠进 `.trae/documents/工艺锚点族/10_机器活测与对账手册.md` §A/§B（推荐：与既有 MDLT 手册同域收敛，避免双源）；**(b)** 轻量 skill `.opencode/skills/electron-dev-instance/`（只留实例记账+CDP 绑定+性能基线纪律）。注意：实例管理部分已被本项目更深体系覆盖（STARTUP.md / start_dev.py / OFFSET_REGISTRY / §4.13 器械自检），**转化只应吸收增量**（性能排查 + 借用/替换语义）。 |
| 5 | `gh-create-pr` | v1.9/v2 `.agents/skills/gh-create-pr/`（2 件） | 按仓库 PR 模板创建/更新 GitHub PR（模板合规、发布说明勾选） | **③弃用** | eureka 无远程仓、无 GitHub、无 PR 流程（根仓 `git remote -v` 空、无 `.github/`）。将来若引入 PR 流程再从上游演化版重取。 |
| 6 | `gh-create-issue` | `.agents/skills/gh-create-issue/`（1 件） | 按仓库 issue 模板创建 GitHub issue | **③弃用** | 同上；eureka 的变更记录载体是 `.trae/documents/`（rules-6），非 GitHub issue。 |
| 7 | `cherry-pr-test` | `.agents/skills/cherry-pr-test/`（1 件，269 行） | Cherry PR 检出→`pnpm debug` 启动→CDP(agent-browser) UI 测试→报告 | **③弃用** | 与本项目 **MDLT/族册体系重叠**（eureka 的 CDP 9333+offset、探针资产、器械自检/红先证更深），且工具链（agent-browser、端口 9222/5173、`pkill`、迁移向导）为 cherry/macOS 专属。若发现增量手法 → 走族册增补，不立 skill。 |
| 8 | `prepare-release` | `.agents/skills/prepare-release/`（1 件，175 行） | 发布流：提交收集→双语 release notes→改 `package.json`/`electron-builder.yml`→release 分支 + PR | **③弃用（现时）** | 全链绑 cherry 发布设施（electron-builder.yml releaseNotes、`release/v*` 分支、上游 CI 触发链、gh PR）。eureka 产品发布流程尚未进入议程；将来需要时从上游演化版重取再改造（双语 release-note 生成子流程可复用）。 |
| 9 | `create-skill` | `.agents/skills/create-skill/`（1 件） | 脚手架：`.agents/skills` 新建技能 + `skills:sync`/`skills:check` 工作流 | **③弃用** | 与本项目 `acp-skill-creator-6-1`（Canvas 四格 / 三层评测 / viewer）与 `trae-to-opencode-migration`（opencode 映射规范）**双覆盖且更先进**；其绑定的 `.agents/skills` 体系本身即切净对象。 |
| 10 | `find-skills`（产品面） | `resources/skills/find-skills/`（1 件） | skills.sh 市场发现/安装流（npx skills / 捆绑 bun） | **③弃用** | eureka 技能面 = 项目内策展（`.opencode/skills`），无市场发现需求；消费方已随 S1 删除。 |
| 11 | `skill-creator`（产品面） | `resources/skills/skill-creator/`（18 件，含 eval 脚本） | 通用技能创建 + eval/benchmark 工具链 | **③弃用（已吸收）** | **其本体已被吸收进本项目 `acp-skill-creator-6-1`**（同构目录：eval-viewer / references / scripts / agents 对位；本项目版含中文语境与 eureka 工具映射）。保留 cherry 侧副本无增量。 |
| 12 | `cherry-assistant-guide` | `resources/builtin-agents/cherry-assistant/.claude/skills/` | Cherry 产品知识库/源码索引/导航 | **③弃用** | cherry 产品客服域，eureka 无消费者（builtin agent 现只读 agent.json）。 |
| 13 | `faq-collector` | 同上 | FAQ 收录工作流 | **③弃用** | 同上。 |
| 14 | `issue-reporter` | 同上 | GitHub issue / 本地存档 双模提交 | **③弃用** | 同上。 |
| 15 | `skills-manager` | 同上 | skills.sh 搜索/安装/创建管理 | **③弃用** | 同上。 |

> 附：`resources/builtin-agents/cherry-assistant/.claude/plugins.json` 为 #12-15 的注册清单，随组弃用。

## 二、重点件摘要

- **最有价值的转化候选 = `demand-first-review`（①）与 `gh-pr-review`（②）**：前者零成本直接增量（补齐 eureka「新增共享面审查」的方法论层）；后者提供提交前审计的对抗式审查框架，与 GN-004/popper-sword 形成「开发面自审 → 治理面独立核验」分层。
- **`vercel-react-best-practices`（②）**：内容资产成色高（Vercel 官方、62 条带量化），但需要裁掉约 1/5 的 Next.js/SSR 专属条目以适配 Electron+React。
- **`cherry-electron-dev`（②低优先）**：唯一建议**慎转**的候选——实例管理部分与 eureka 既有体系重叠，转化范围应收缩到「性能排查 playbook」这一增量。
- 其余 11 件均：**cherry/GitHub/市场流专属，或已被本项目更强资产覆盖** → 不转化，随切净批删除。

## 三、与 .opencode/skills 既有 29 项的命名冲突检查

既有 29 项：`acp-skill-creator-6-1`、`anchor-purification`、`cross-branch-coordination`、`gsap-core`、`gsap-frameworks`、`gsap-performance`、`gsap-plugins`、`gsap-react`、`gsap-scrolltrigger`、`gsap-timeline`、`gsap-utils`、`impeccable`、`performance-lowering-meta`、`popper-sword`、`popper-sword-agent`、`popper-sword-coding`、`s0101-…`~`s0602-…`（11 件〔已更正，GN-004 观察④〕）、`technical-writing-friction-diagnostics`、`trae-to-opencode-migration`。

候选名对照：`demand-first-review` / `code-review`(+备用名 `pr-review`) / `react-best-practices`（或保留 `vercel-react-best-practices`）/ `electron-dev-instance` —— **与既有 29 项零冲突**（无同名、无前缀近似冲突）。
