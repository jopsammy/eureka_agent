# f31 · A-02 表现层落位审计（loc_A02_presentation.md）

> **锚位**：f31 支线（架构审计与清理）Route A 工作包 **A-02「表现层落位审计」** 的交付件（ledger 分册）；第二落点 = `.trae/specs/f31-architecture-audit/ledger/`；证据落点 = `test_reports/f31/vb-a/a02/`。
> **依据**：`topology.md §3.1` A-02 行独立判据；`loc_audit_base.md` 域2 节 + §二 判定口径三级 + §2.4 登记字段；`baseline_snapshot_T0.md` §三-2（T0 现状）+ §一（基准指纹）；`.trae/specs/工程目录拓扑.md` §六 行2（表现层隔离约束，只读对账基准）。
> **范围**：域2 = `cherry-studio-v1.9/**`（只读）+ 异常 `cherry-studio/**`（只读核查）；对账单位 = 授权改造清单逐条 + 契约/挂点逐条 + 顶层对象 + 异常对象专项判定。
> **纪律**：只读核验（对 cherry 两目录**零写入**）；只登记不定性（修复归 C-02，意图判定归 C-01）；判定必挂依据行 + 实体证据（无证据只记「当前不可判定」）；不判「有无用」（B 路）；不自裁架构意图（C-01）。
> **撰写时间**：2026-10-17（T0 同日）；执行者：f31·B1·A-02 委派 subagent。
> **生命期**：append 区修订（文末），不覆写已闭合条目。

---

## 一、本件口径与纪律声明

1. **判定三级 + 未闭合态**：`合规` / `偏差` / `违例` / `当前不可判定`（四值，逐条）。
2. **计数对账锚**：§四 为「授权条目注册表」（注册计数）；§五~§十二 为逐条对账行（覆盖计数）；**注册计数 = 覆盖计数**（§十三 汇总）。
3. **占位词纪律**：checklist §三 行2 所定占位词面（本件不转写其字面，防断言自败）——全 ledger 目录 `*.md` 命中 = 0（机判见 `assert_a02.py`）。
4. **标题纪律**：本件无行首 `## 域` 标题（全局 `loc_*.md` 该标题计数保持 = 6，来源 = `loc_audit_base.md`）。
5. **残名文件记录纪律**：私用区字符残名文件以 `[残名文件-A]` / `[残名文件-B]` 引用，裸字符不逐字写入本件（escape 全形态见 `baseline_snapshot_T0.md` §三-2 专项）。
6. **基准指纹复核**：`.trae/specs/工程目录拓扑.md` SHA256 = `298B7B5B11132726B2096FFA07BA95584E27A6C84FD4DBA9D8C10E6377B9171C`，与 A-00 §3.1 期望值 **MATCH**（复算输出见 §十四）。→ 重开条件未触发。

---

## 二、基准与 T0 快照引用

| 项 | 内容 |
|---|---|
| 主基准 | `工程目录拓扑.md` §六 行2（`cherry-studio-v1.9/`：基线 + S1 定向改造四件 + claudecode 彻底铲除 + Skill 系统移除 + 禁触 CodeToolsService spawn 路径 + f9 六条 add-only）；§四 S2-b/S4/S4.5/F7/f9 行；AGENTS §4.2 |
| T0 快照 | `baseline_snapshot_T0.md` §三-2：v1.9 顶层 76 项全列表 + 残名专项 + 可疑物；非 v1.9 顶层 52 项全列表 |
| 判定口径 | `loc_audit_base.md` §二（三级定义 + 边界细则：授权内差异 ≠ 偏差；L2 须指名条款；缺失亦登记；三值纪律） |
| 判定字段 | `loc_audit_base.md` §2.4（对象 / 基准依据 / 实际观测 / 判定 / 证据 / 备注） |

---

## 三、顶层对象计数对账（实测 vs T0）

| 对象 | T0 | 实测（2026-10-17） | 差异 |
|---|---|---|---|
| `cherry-studio-v1.9/` 顶层 | 76 | **77**（FILES=35 + DIRS=42） | **+1 = `out-offset-11/`**（逐项 diff 零其余差异；mtime 2026-10-17 21:03:37，为 T0 快照后新增；其余 17 个 `out-offset-*` mtime 2026-10-07/08） |
| `cherry-studio/`（非 v1.9）顶层 | 52 | **52**（FILES=33 + DIRS=19） | **0**（逐项 diff 零差异） |

- 证据：`tree_v19.txt`、`tree_nonv19.txt`（单点工具 `f31_tools.py tree` 输出）；逐项 diff = `check_top_counts.txt`（`V19_ADDED=['out-offset-11']`；`NONV19_ADDED=[]`）。
- 计数口径：顶层条目 = 文件 + 目录（含隐藏项；`node_modules` 等仅登记结构不入逐文件对账，`loc_audit_base.md` §一 规则1）。

---

## 四、授权条目注册表（计数对账锚）

> 族说明：`a`=S1 授权改造四件；`b`=claudecode 彻底铲除面；`c`=禁触核验；`d`=薄挂点授权（模块8/9/10 + f9 六条）；`e`=eureka 前端资产归模块8 核验。注册计数 = AUTH 15 + CLAUD 5 + TOUCH 1 = **21**。

| 条目 ID | 族 | 条目内容 | 授权/依据来源 |
|---|---|---|---|
| A02-AUTH-01 | a | `EurekaAgentService`（S1 授权「~200 行」） | 拓扑 §六 行2；AGENTS §4.2 |
| A02-AUTH-02 | a | `SessionMessageService` registry 化（「~25 行」） | 拓扑 §六 行2；AGENTS §4.2 |
| A02-AUTH-03 | a | `BaseService` eureka 分支（「~20 行」） | 拓扑 §六 行2；AGENTS §4.2 |
| A02-AUTH-04 | a | `AgentService` eureka type（「~5 行」） | 拓扑 §六 行2；AGENTS §4.2 |
| A02-AUTH-05 | d | 模块8 薄挂点：vite alias → 模块8 dist | 拓扑 §六 行2（T14.5 裁决）；AGENTS §4.2 |
| A02-AUTH-06 | d | 模块8 薄挂点：Dock 入口 `import '@ide-panel'` | 拓扑 §六 行2；T14.5 裁决 |
| A02-AUTH-07 | d | 模块9 client 薄挂点（O-3 登记） | 拓扑 §二 模块9 行；§六 行2（F7 Q1 裁决） |
| A02-AUTH-08 | d | f9① `src/main/services/blackbox/` 新增目录 | 拓扑 §六 行2（f9 六条 add-only，2026-09-18 人类批准） |
| A02-AUTH-09 | d | f9② `packages/shared/IpcChannel.ts` 追加 `blackbox:` 键 | 拓扑 §六 行2（f9 六条） |
| A02-AUTH-10 | d | f9③ `src/preload/index.ts` 追加 blackbox 面 | 拓扑 §六 行2（f9 六条） |
| A02-AUTH-11 | d | f9④ `src/renderer/src/pages/agents/blackboxHost.ts` 新增 | 拓扑 §六 行2（f9 六条） |
| A02-AUTH-12 | d | f9⑤ `src/renderer/src/pages/agents/AgentNavbar.tsx` 挂载点 | 拓扑 §六 行2（f9 六条） |
| A02-AUTH-13 | d | f9⑥ `src/main/index.ts` 追加 blackbox 服务注册行 | 拓扑 §六 行2（f9 六条） |
| A02-AUTH-14 | e | cherry `package.json` 无 `monaco-editor` / `@xterm/xterm`（依赖归模块8） | 拓扑 §六 行2（T14.5）；`20260903_模块8_IDE协同面资产收敛.md` L103 |
| A02-AUTH-15 | e | idepanel 以 alias/薄挂点消费（不相对导入模块8 源码） | 拓扑 §二 模块8 行；§六 行2（T14.5） |
| A02-CLAUD-01 | b | `@anthropic-ai/claude-agent-sdk`（+平台可选包 ×8）移除 | AGENTS §4.2（2026-08-07 人类裁决终版）；拓扑 §六 行2 |
| A02-CLAUD-02 | b | claudecode 目录内容整删 | AGENTS §4.2；拓扑 §六 行2 |
| A02-CLAUD-03 | b | Skill 系统移除（src 侧 runtime 面） | AGENTS §4.2；拓扑 §六 行2 |
| A02-CLAUD-04 | b | `@anthropic-ai/sdk` 类型库保留 | AGENTS §4.2；拓扑 §六 行2 |
| A02-CLAUD-05 | b | `.claude/skills` + `.agents/skills` 现状核查（T0 专项） | AGENTS §4.2（「Skill 系统（.claude/skills + claude-plugins）一并移除」）；T0 §三-2 专项 |
| A02-TOUCH-01 | c | `CodeToolsService.ts` `run()`（L950 起）spawn 路径禁触 | 拓扑 §六 行2；AGENTS §4.4（已知歧路，不得采用） |

---

## 五、授权改造清单逐条对账（S1 四件）

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| A02-AUTH-01 | `src/main/services/agents/services/EurekaAgentService.ts` | 拓扑 §六 行2（S1 授权） | 存在（未跟踪新增文件）；**6724 行**；文件头自述 = 经 Python U0 桥接访问 `opencode serve` 核的服务类（默认 `http://127.0.0.1:8770`） | 合规 | `git_status_v19.txt`（`?? …EurekaAgentService.ts`）；行数复算；`key_service_lines.txt`（L1-8） | S1 授权为「~200 行」估算；实际体量系后续多批次授权演化累积（f14/f17/f19/f20/f27 等变更档族在案，测试族 `EurekaAgentService.*.test.ts` ×30 可见演进口径）；逐批归因超本件对账单位，如需可开追加批 |
| A02-AUTH-02 | `src/main/services/agents/services/SessionMessageService.ts` | 拓扑 §六 行2（registry 化「~25 行」） | 已修改（`M`）；`SERVICE_REGISTRY`（L26-27）将 `'code-agent'` 映射至 `EurekaAgentService`（registry 化在位，注释 L18「All agent runtimes are provided by the opencode core」） | 合规 | `git_status_v19.txt`（`M`）；`key_service_lines.txt`（L16-30） | 文件总行 719（存量文件 + 授权增量，非全量新增） |
| A02-AUTH-03 | `src/main/services/agents/BaseService.ts` | 拓扑 §六 行2（eureka 分支「~20 行」） | 已修改（`M`）；`SUPPORTED_AGENT_TYPES = ['code-agent', 'eureka']`（L28）+ 双类型均路由 EurekaAgentService 注释（L22-23） | 合规 | `git_status_v19.txt`（`M`）；`key_service_lines.txt`（L18-30） | 文件总行 360 |
| A02-AUTH-04 | `src/main/services/agents/services/AgentService.ts` | 拓扑 §六 行2（eureka type「~5 行」） | 已修改（`M`）；L47 注释「'eureka' is registered here and routes to EurekaAgentService at stream time」（eureka 注册面在位） | 合规 | `git_status_v19.txt`（`M`）；`key_service_lines.txt`（L44-50） | 文件总行 677 |

---

## 六、claudecode 彻底铲除 / Skill 系统移除对账（b 族）

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| A02-CLAUD-01 | 依赖 `@anthropic-ai/claude-agent-sdk` 及平台可选包 | AGENTS §4.2（完全移除） | 已全删：dependencies 移除 1 行 + optionalDependencies 移除平台包 8 行（darwin/linux/win32 全系）；全仓定向扫描 `claude-agent-sdk` **0 命中** | 合规 | `git_diff_packagejson.txt`；`scan_claudesdk.txt`（FILES_SCANNED=2355，MATCHES_TOTAL=0） | — |
| A02-CLAUD-02 | claudecode 目录 | AGENTS §4.2（目录整删） | 内容整删：git 删除清单 15 件（`src/main/services/agents/services/claudecode/**` 13 件含 5 测试 + `packages/shared/agents/claudecode/**` 2 件）；残留**空目录壳** ×2（见 A02-DEV-02） | 合规 | `git_status_v19.txt`（D 清单逐条）；目录枚举（`claudecode/` 仅空 `__tests__/`，0 文件） | 内容层整删成立；空壳残余单列 A02-DEV-02 |
| A02-CLAUD-03 | Skill 系统（src 侧 runtime 面） | AGENTS §4.2（Skill 系统移除） | 已全删：git 删除清单 22 条目（`agents/skills/**` 6、`mcpServers/skills.ts`+测试 2、`utils/builtinSkills.ts`、renderer `useSkills.ts`+测试、`SkillsSettings` ×3、`SkillSearchService`+测试+snapshot、claude-plugins/clawhub/skills-sh 测试 fixtures ×4、`types/skill.ts`）；`claude-plugins` 字符串全仓 **0 命中** | 合规 | `git_status_v19.txt`（D 清单逐条）；`scan_claudeplugins.txt`（FILES_SCANNED=2354，MATCHES_TOTAL=0） | 与 A02-CLAUD-05（上游镜像面）区分：runtime 技能系统确认删除 |
| A02-CLAUD-04 | `@anthropic-ai/sdk` | AGENTS §4.2（类型库保留） | 保留在位：devDependencies `0.93.0`；使用面 13 处（10 文件，均为 type-only 消费或 SDK 客户端基座；含 `packages/shared/anthropic/index.ts`） | 合规 | `scan_anthropic_sdk.txt`；`git_diff_packagejson.txt`（该行未动） | 与 CLAUD-01 对照（sdk 保留 vs claude-agent-sdk 移除） |
| A02-CLAUD-05 | `.claude/skills` + `.agents/skills` | AGENTS §4.2（「Skill 系统（.claude/skills + claude-plugins）一并移除」） | **在存**：`.claude/skills/` = 上游自动生成镜像（7 个镜像存根 33-48B + README×2 + .gitignore 211B；存根内容 = 指向 `../../.agents/skills/<name>` 的相对指针；README 自述「synced mirror…`pnpm skills:sync` 生成」）；`.agents/skills/` = 7 个上游开发技能（SKILL.md 实体，如 cherry-pr-test/create-skill/prepare-release 等）；两目录相对上游 v1.9.13 **零改动痕迹**（git status 无条目）；`claude-plugins` 目录全仓不存在（扫描 0） | 偏差 | `tree_v19.txt`（.claude/.agents 条目）；目录逐件枚举输出；`git_status_v19.txt`（两目录零命中）；`key_service_lines.txt`（存根 + README 回显） | **对账面矛盾成立**（基准述「.claude/skills 一并移除」而实测在存）；内容性质 = 上游开发面镜像（非 eureka runtime 技能系统；后者确已删，见 CLAUD-03）；「是否属移除义务范围 / 是否需处置」口径核对 → C-01；处置归 C-02 |

---

## 七、禁触核验（c 族）

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| A02-TOUCH-01 | `src/main/services/CodeToolsService.ts`（`run()` L950 起 spawn 路径） | 拓扑 §六 行2（禁止触碰）；AGENTS §4.4（已知歧路不得采用） | 与上游 v1.9.13 **完全一致**：git status 零条目（无改动痕迹）；`async run(` 实体位于 **L950**（与基准锚点「L950 起」逐字吻合）；文件总行 1499 | 合规 | `git_status_v19.txt`（无 CodeTools 条目）；行扫描 L950 命中；`key_service_lines.txt`（L946-954） | — |

---

## 八、薄挂点授权对账（d 族：模块8/9/10 + f9 六条）

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| A02-AUTH-05 | 模块8 vite alias（渲染层 → 模块8 dist） | 拓扑 §六 行2（T14.5） | 在位：`electron.vite.config.ts` L150-151 `'@ide-panel/governance'` / `'@ide-panel'` → `resolve('../modules/模块8_IDE协同面/dist/…')`；L61 同名映射（另一段）；含 monaco/xterm 深路径 alias（L171-183 → 模块8 node_modules） | 合规 | `scan_idepanel.txt`（electron.vite.config.ts ×4）；`scan_module8_imports.txt`（L59-68/146-157/168-184 原文） | 深路径 alias 为 T14.5 迁移批修复项（`20260903_模块8_IDE协同面资产收敛.md` L104 在案） |
| A02-AUTH-06 | 模块8 Dock 入口 | 拓扑 §六 行2（T14.5） | 在位：`src/renderer/src/pages/agents/idePanelHost.ts` L9-12——Dock 出口以 alias 消费 `import { initIdePanelHost, IdePanelDock, type IdePanelHostDeps } from '@ide-panel'`（注释自述「Dock 出口——AgentChat 经本文件取得 IdePanelDock」） | 合规 | `scan_idepanel.txt`（idePanelHost.ts 命中）；`key_service_lines.txt` | — |
| A02-AUTH-07 | 模块9 client 薄挂点（O-3） | 拓扑 §二 模块9 行；§六 行2（F7 Q1） | 在位：cherry 主进程 `src/main/services/idepanel/watcher/client/**` 10 文件经 `'@watcher-host'` 消费（encode/decode/看门狗阈值常量零本地复制）；`utilityProcessHost.ts` L17 明示「不 import 模块9 host/ 内部实现」；`electron.vite.config.ts` L64 alias → `模块9_IDE监视宿主/dist/index.js` | 合规 | `scan_watcherhost.txt`（14 文件 29 命中）；`scan_module8_imports.txt`（L64） | O-3 = cherry 主进程 idepanel 服务层留驻登记（见 A02-ASSET-03） |
| A02-AUTH-08 | f9① `src/main/services/blackbox/` | 拓扑 §六 行2（f9 六条 add-only） | 在位：目录 8 条目（`__tests__/`+`index.ts`+`runtime.ts`+`export.ts`+`handlers.ts`+`executors.ts`+`delegationSampling.ts`+`bridgeRuntimeParams.ts`） | 合规 | 目录枚举；`git_status_v19.txt`（`?? src` 族内含） | `index.ts` 自述「黑盒探针层生产装配（f9 T4，cherry 主进程侧）」 |
| A02-AUTH-09 | f9② `IpcChannel.ts` `blackbox:` 键 | 拓扑 §六 行2（f9 六条） | 在位：`packages/shared/IpcChannel.ts` L176-186（`Blackbox_GetSnapshot/ExportDiagnostics/PanelVisibility/RenderReport/Snapshot/Pulse/Chain/ExportProgress`，注释标「f9-blackbox T4，add-only，契约 @1.1.0」） | 合规 | grep 回执（10 命中）；`git_status_v19.txt`（`M packages/shared/IpcChannel.ts`） | — |
| A02-AUTH-10 | f9③ preload blackbox 面 | 拓扑 §六 行2（f9 六条） | 在位：`src/preload/index.ts` L691-696 `blackbox: { … }` 面 + L48-50 type-only 消费 `@eureka/blackbox`（注释标「授权条目③+⑧」） | 合规 | grep 回执（5 命中）；`scan_idepanel.txt`（preload ×7） | — |
| A02-AUTH-11 | f9④ `blackboxHost.ts` | 拓扑 §六 行2（f9 六条） | 在位：`src/renderer/src/pages/agents/blackboxHost.ts`（333 行；L32 `import { ideActivityProbe } from '@ide-panel'`） | 合规 | 文件列出 + 行数；`scan_idepanel.txt`（blackboxHost ×1）；grep 回执 | — |
| A02-AUTH-12 | f9⑤ `AgentNavbar.tsx` 挂载点 | 拓扑 §六 行2（f9 六条） | 在位：L17-18 `import { BlackboxCornerMount } from './blackboxHost'` + L102 注释「生命链挂载点（UpdateAppButton 之后、搜索图标之前）」 | 合规 | grep 回执（4 命中）；`key_service_lines.txt`（L15-19/L99-105） | 位置与基准描述（HStack 插入链：UpdateAppButton 之后、搜索图标之前）吻合 |
| A02-AUTH-13 | f9⑥ `main/index.ts` 注册行 | 拓扑 §六 行2（f9 六条） | 在位：L35-36 `import { registerBlackboxRuntime } from './services/blackbox'`（注释「授权条目⑥」）+ L336 注册调用 | 合规 | grep 回执；`key_service_lines.txt`（L33-37） | — |

---

## 九、eureka 前端资产归模块8 核验（e 族）+ 留驻资产

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| A02-AUTH-14 | cherry 依赖面（monaco/xterm 应归模块8） | 拓扑 §六 行2（T14.5：cherry package.json 不再持有） | `@xterm` 全仓扫描 **0 命中**；`monaco-editor` **无包导入**（仅测试内 DOM 查询 `.monaco-editor` 与 `NotesEditor.tsx` CSS 类名残留）；runtime 解析经 vite 深路径 alias 指向模块8 node_modules（L171-183） | 合规 | `scan_xterm.txt`（0）；`scan_monaco.txt`（22 命中=DOM/CSS 面）；`scan_monaco_imports.txt`（无包导入）；`20260903_…资产收敛.md` L103（移除动作 + lockfile 零残留在案） | `NotesEditor.tsx` 的 `.monaco-editor` CSS 选择器为上游存量（该文件不在 git 改动清单——上游原状） |
| A02-AUTH-15 | idepanel 消费方式（alias/薄挂点 vs 相对导入模块8 源码） | 拓扑 §二 模块8 行；§六 行2 | `'@ide-panel'`/`'@ide-panel/governance'` 命中 51 文件 236 处（消费点 + 测试 mock）；对「from/import …模块8」导入面扫描 = **0 源码相对导入**（命中仅限 config alias 行与注释文字） | 合规 | `scan_idepanel.txt`（51 文件清单）；`scan_module8_imports.txt`（导入面核验） | cherry 主进程另有 `modules/模块0-3` 数据面/prompt 路径引用（非模块8 面）→ 单列 A02-UND-02 |
| A02-ASSET-01 | `src/renderer/src/pages/agents/components/idepanel/MarkdownPreview.tsx` | T14.5 后 F21-E1 变更档（cherry 侧宿主组件，经 idePanelHost deps 注入模块8——模块8 零新依赖） | 在存（183 行；文件头引变更档 `20261005_模块8_E1markdown渲染与开关.md` + R14B/R15A 性能档） | 合规 | 文件头注释（L9-15）；目录枚举 | 属「cherry 宿主 × 模块8」注入面，非模块8 资产越位 |
| A02-ASSET-02 | `…/components/idepanel/__tests__/**`（IdePanel/IdePanelBatch3/E7AdversarialBrowser/MarkdownPreview×3 + `__screenshots__`） | 留驻定性在案（T14.5 资产收敛档 L98） | 在存 6 测试文件 + 截图目录；经 `'@ide-panel'` alias 消费（不触模块8 源码、不引 monaco/xterm 包） | 合规 | `.trae/documents/20260903_模块8_IDE协同面资产收敛.md` L98（「留驻 cherry 的 3 个 browser 测试……定性为『cherry 宿主 × 模块8 dist』集成测试」）；`scan_idepanel_tests_docs.txt`（42 文件 68 命中，含定性与历批回归记录） | 留驻定性 = 「cherry browser-mode 基建 × 模块8 dist」集成测试（等价承载 browser 面 21 用例）；与「仅薄挂点」字面的关系由该定性覆盖——C-01 可复核 |
| A02-ASSET-03 | cherry 主进程 idepanel 服务层（`idePanelIpc`/`idePanelBridge`/`gateState`/`sessionBaseline`/`ripgrepSearch`/`traceAggregator`/`treeList` 等） | 拓扑 §二 模块8 行（O-3 登记留驻修订）；T14.5 裁决 | 在存于 `src/main/services/idepanel/**`（含 `__tests__` 族）；watcher client 子层经 `'@watcher-host'` 薄消费（A02-AUTH-07） | 合规 | `scan_idepanel.txt`（`src/main/services/idepanel/**` 逐文件命中）；拓扑 §二/§六（O-3 登记） | O-3 留驻登记为设计内（主进程服务层不属模块8） |

---

## 十、依赖面对账（package.json 差量逐项）

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| A02-DEP-01 | 新增依赖 ×3 | 逐条授权来源：`@homebridge/node-pty-prebuilt-multiarch@0.14.1` = T14 M4-B 人类终端（`20261009_模块8_人类终端实现.md`：「cherry 定向改造清单同族授权」；`20261008_模块8_人类终端立案与可行性.md`：「依赖变更，需人类批准」）；`@parcel/watcher@2.5.6` = F7 打包奠基（`20260911_模块0_F7G1b打包奠基.md`：「cherry 侧：package.json dependencies +@parcel/watcher@2.5.6」）；`ajv ^8.20.0` = 契约测试（`20260902_模块0_idepanel契约草案.md`：「devDependency 新增 ajv ^8」） | 三项均在位（package.json diff 可逐行复算）；cherry src 对 `@parcel/watcher` 直接导入 = 0（供模块9 宿主 dev 集成解析面） | 合规 | `git_diff_packagejson.txt`；`scan_auth_deps_docs.txt`（授权行逐条命中）；`scan_parcel.txt`（src 导入 0） | 三项均属 cherry 定向改造同族授权面；授权行已逐条引到 |
| A02-DEV-01 | devDependencies `vite` 声明 | AGENTS §4.9（钉扎 = `pnpm override` 固定 `npm:rolldown-vite@7.3.0`，禁止改为官方 vite）；拓扑 §六 行2（改动须授权留痕） | **声明不一致残留**：devDeps `"vite": "^7.3.1"`（官方范围）vs 上游 `npm:rolldown-vite@7.3.0`（L442）；**钉扎机制完好**——`pnpm.overrides.vite = "npm:rolldown-vite@7.3.0"`（L475 在位）；锁文件 importer specifier 与 `node_modules/vite` 生效解析 = **rolldown-vite 7.3.0**（生效面正确） | 偏差 | `git_diff_packagejson.txt`（该行 diff）；`package.json` L442/L475 复算；`pnpm-lock.yaml`（`specifier: npm:rolldown-vite@7.3.0`）；`node_modules/vite` name=rolldown-vite 7.3.0 回显 | 疑为 2026-08-26 官方 vite 尝试的未回退残留（`20260826_模块0_回退rolldown-vite与主进程测试重设计.md` 步骤 1 仅述 override 恢复，未覆盖 devDeps 声明行）；风险 = 后续 `pnpm install` 语义面（生效解析仍受 override 钉扎）；对齐建议 → C-02；若属有意保留需补登记 → C-01 |

---

## 十一、异常对象专项：`cherry-studio/`（非 v1.9）落位判定

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| A02-ANOM-01 | `cherry-studio/**`（非 v1.9，邻级同型目录） | `loc_audit_base.md` 域2 节「落位判定（遗留/在册）待取证」；`debt_intake.md` §七 T6（与 A-02 交叉，不单独判） | **落位判定 = 在册·功能宿主**（五条证据）：① **git 宿主**——`cherry-studio-v1.9/.git`（72B 文件）内容 = `gitdir: D:/eureka_agent/cherry-studio/.git/worktrees/cherry-studio-v1.9`，`git worktree list` = 双条（`cherry-studio 03d266e029 [main]` + `cherry-studio-v1.9 da22fb7973 (detached HEAD)`）——删除将破坏 v1.9 的 git 链（v1.9 侧不可独立存活）；② **本体 = 上游 v2.0.0-rc.4 时代主线**（main HEAD `03d266e029`，2026-08-02；含 v2 参考面 `DESIGN.md` 70KB / `v2-refactor-temp/` / `migrations/`）；③ **零改造痕迹**——工作树全净（`git status` 0 行）、src 对 `EurekaAgentService` 扫描 **0 命中**；④ **启动链/配置零引用**（定向 scan：根脚本/modules/拓扑 仅命中介 9/10 depDag 断言的正则字面）；⑤ **历史定性在案**——`20260902_模块0_IDE集成设计T12勘察补强.md` L37：「`cherry-studio/`（旧主仓，已清空为骨架……）+ `cherry-studio-v1.9/`（1.9.13 全功能工作仓）」 | 合规 | ①`.git` 文件内容 + worktree list 回执；②`git -C cherry-studio log/status` 回执（0 行净树）；③`scan_nonv19_eureka.txt`（FILES_SCANNED=4482，0 命中）；④`scan_nonv19_refs.txt`、`scan_nonv19_refs_specs_docs.txt`（引用全景）；⑤T12 档 L37 | 判定「合规」指**落位判定 = 在册**（依据 = 实测功能性；基准未列该对象，判定留 C-01 复核）；「是否属人类意图（保留/清退）」→ C-01 呈裁候选；「有无用」→ B 路（debt_intake T6 已交叉登记，不在此判） |

---

## 十二、其他已观测物逐类登记

| ID | 对象 | 基准依据 | 实际观测 | 判定 | 证据 | 备注 |
|---|---|---|---|---|---|---|
| A02-DEV-02 | 空目录壳 ×5 | `loc_audit_base.md` §2.3-3（缺失/残余亦登记） | 内容已整删后的空壳残余：`src/main/services/agents/services/claudecode/__tests__/`、`src/main/services/agents/skills/__tests__/`、`packages/shared/agents/claudecode/`、`src/renderer/src/pages/settings/SkillsSettings/`、`src/renderer/src/pages/settings/AgentSettings/components/SkillsSettings/`（均为 0 文件空目录） | 偏差 | 目录枚举（walk 结果 0 文件）；`git_status_v19.txt`（D 清单佐证内容已删） | 空目录不被 git 跟踪（故不在 495 清单）；相对「整删」字面属空壳残余（极小）；处置 → C-02 |
| A02-DEV-03 | 生成物/临时物散落 | `loc_audit_base.md` §二 L1 型（生成物/临时物散落） | `out-offset-*` ×**18**（含 T0 后新增 `out-offset-11`，mtime 2026-10-17 21:03:37；其余 17 个 mtime 2026-10-07/08）；`_tmp_e51_o2_verify.mts`（2264B，文件头自述「临时脚本，验证后即删，不入库」）；`.npmrc`（未跟踪新增 36B，registry 声明） | 偏差 | `tree_v19.txt`；mtime 逐条列表；`git_status_v19.txt`（未跟踪条目） | 均为未跟踪生成物/临时物；清理执行需闸门（G-f31-1）；分级 → C-02 |
| A02-DEV-04 | 残名文件 ×2 | `loc_audit_base.md` §域2（T0 已登记）；AGENTS 语境（非常规文件名） | `[残名文件-A]` / `[残名文件-B]` 在存（私用区字符残名；escape 全形态与形态判读见 `baseline_snapshot_T0.md` §三-2 专项；本件不重写裸字符） | 偏差 | `tree_v19.txt`（两文件条目）；`git_status_v19.txt`（escape 形 un 跟踪条目） | 内容 = 被吞转义的 PowerShell 命令片段残留（T0 判读：`"`→U+F022、`>`→U+F03E、`:`→U+F03A）；处置 → C-02（注意：非常规文件名，处置动作需 G-f31-1 闸门） |
| A02-DEV-05 | eureka 资产落 cherry 树 | `loc_audit_base.md` §一 规则3（宿主域登记）；表现层隔离约束（cherry 树仅授权改动） | `cherry-studio-v1.9/evidence/`（内含 `__neg__/`）；`cherry-studio-v1.9/.trae/documents/f13-infra-sweep/evidence/B2/10_renderer-browser回归对账.json`（f13 证据件；被 cherry `.gitignore` L58 `.trae/*` 掩盖 → git status 不可见） | 偏差 | 目录枚举；`git check-ignore -v` 输出（`.gitignore:58:.trae/*` 命中） | eureka 证据/文档资产落参考仓树内；处置 → C-02；若触及 f13 支线在产面 → 先协调（G-f31-3） |
| A02-OBS-01 | 标准构建/测试生成物目录（结构登记） | `loc_audit_base.md` §一 规则1（生成物随宿主域、只登记结构） | `node_modules/`（273 条目）、`out/`（4）、`dist/`（2）、`.context/vitest-temp/`、`.tsbuildinfo/`（2）、`test-results/`（6）、`playwright-report/`（3） | 合规 | `tree_v19.txt`（条目计数）；cherry `.gitignore`（覆盖 node_modules/dist/out/test-results/playwright-report 等） | `test-results/` 与 `playwright-report/` 为上游 .gitignore 覆盖的标准测试输出；`evidence/` 与 `.trae/` 归 A02-DEV-05 |
| A02-UND-01 | 工作树差异全量（495 条目）逐条授权比对 | A-02 对账单位 = 授权清单逐条（非全量 495） | 已核验面：本件 §五~§十（a/b/c/d/e + 依赖面，均引授权）；未逐条面：其余 src 族（236 未跟踪 + 171 修改 + 37 删除 + 顶层杂项）逐条授权比对 | 当前不可判定 | `git_status_v19.txt`（495 行全清单在案；分类计数见 §十四） | 超出本件对账单位（授权条目 ≠ 全量证据清单）；关键面已覆盖；如需全量逐条归因 → 建议追加批（不静默、不硬判） |
| A02-UND-02 | cherry 主进程对 `modules/模块0-3` 数据面/prompt 路径引用 | 不属 AUTH-15 面（非模块8 源码导入）；涉「模块间仅以契约交互」口径 | `src/main/apiServer/port_spectrum.json`（bridge ledger/log 默认路径）、`portSpectrum.ts`、`BridgeProcessManager.ts`、`OpenCodeKernelManager.ts`（Homura/Geass prompt 绝对路径）、`a3Boundary.ts`、`u6Adjudication.ts`、`EurekaAgentService.ts`（注释面） | 当前不可判定 | `scan_module8_imports.txt`（26 命中全景） | 疑为 eureka 集成既成面（桥/核/治理配置注入；多数为数据路径与 prompt 装载，非源码导入）；授权沿革未在 A-02 范围逐条核到 → C-01 可复核；如需定性可开追加批 |

---

## 十三、计数对账汇总

| 项 | 值 | 核对 |
|---|---|---|
| 授权条目注册计数 | 21（AUTH 15 / CLAUD 5 / TOUCH 1） | §四 |
| 逐条对账覆盖计数 | 21（每 ID 至少 1 行判定） | §五~§八；**注册 = 覆盖**（逐族相等，机判见 `assert_a02.py`） |
| 对账总行数 | **34** | AUTH 15 + CLAUD 5 + TOUCH 1 + DEP 1 + DEV 5 + UND 2 + OBS 1 + ANOM 1 + ASSET 3 |
| 判定分布 | 合规 26 / 偏差 6 / 违例 0 / 当前不可判定 2 | 机判断言锁定 |
| 偏差清单（6） | A02-CLAUD-05、A02-DEV-01、A02-DEV-02、A02-DEV-03、A02-DEV-04、A02-DEV-05 | 无硬约束触碰；去向 C-01/C-02 |
| 未闭合清单（2） | A02-UND-01（495 全量比对面）、A02-UND-02（modules 数据面引用面） | 去向 C-01 |
| 顶层计数对账 | v1.9：77 = 76 + 1（out-offset-11）；非 v1.9：52 = 52 | §三；`check_top_counts.txt` |
| 违例 | 0 | — |

---

## 十四、器械自检与证据清单

**器械自检（观测动作发生性）**：

| 项 | 回执 |
|---|---|
| 基准指纹复算 | SHA256 `298B7B5B…B9171C` 与 A-00 §3.1 **MATCH**（python hashlib 复算） |
| 顶层枚举非空 + 计数 | `tree_v19.txt`（FILES=35 DIRS=42）/ `tree_nonv19.txt`（FILES=33 DIRS=19）；逐项 diff = `check_top_counts.txt`（STATUS=OK） |
| 授权文件确被读取（回显） | 行数：EurekaAgentService 6724 / SessionMessageService 719 / BaseService 360 / AgentService 677 / CodeToolsService 1499（run() L950 命中）；实体行回显 = `key_service_lines.txt`（12,113 bytes） |
| 扫描 FILES_SCANNED（>0） | xterm 2354 / monaco 2354 / idepanel 2212 / watcherhost 2210 / parcel 2210 / claudesdk 2355 / anthropic-sdk 2355 / claudeplugins 2354 / nonv19-eureka 4482 / module8-imports 2355 / nonv19-refs 439 / spec-docs-refs 1631 / auth-deps-docs 1409 / idepanel-tests-docs 1409 |
| git 回执 | `git_status_v19.txt`（495 行）；worktree list 双条；`git -C cherry-studio status` 0 行（全净）；check-ignore 回执（.trae/* 掩盖） |

**证据文件清单**（`test_reports/f31/vb-a/a02/`）：

| 文件 | 内容 |
|---|---|
| `tree_v19.txt` / `tree_nonv19.txt` | 顶层枚举（单点工具 tree 输出） |
| `check_top_counts.py` / `check_top_counts.txt` | T0 vs 实测逐项 diff（漂移恰 +1） |
| `git_status_v19.txt` | 工作树 vs 上游 v1.9.13 全量差异（495 条） |
| `git_diff_packagejson.txt` | package.json 逐行差量（依赖面） |
| `key_service_lines.txt` | 授权对象/挂点实体行回显 |
| `scan_xterm.txt` / `scan_monaco.txt` / `scan_monaco_imports.txt` | 前端依赖残留扫描 |
| `scan_idepanel.txt` / `scan_module8_imports.txt` | alias 消费面 + 模块8 导入面 |
| `scan_watcherhost.txt` / `scan_parcel.txt` | 模块9 消费面 + parcel 导入面 |
| `scan_claudesdk.txt` / `scan_claudeplugins.txt` / `scan_anthropic_sdk.txt` | claudecode/Skill 铲除核验 |
| `scan_nonv19_eureka.txt` / `scan_nonv19_refs.txt` / `scan_nonv19_refs_specs_docs.txt` | 异常对象（非 v1.9）痕迹与引用全景 |
| `scan_auth_deps.txt` / `scan_auth_deps_docs.txt` | 依赖新增授权来源 |
| `scan_idepanel_tests_docs.txt` | 留驻测试定性溯源 |
| `dump_key_lines.py` | 取证脚本（可复跑） |
| `assert_a02.py` / `red.txt` / `green.txt` / `selfcheck.md` | 通道 A 断言 + 红先证两跑 + 器械自检汇总（见下） |

**复算命令（固化）**：

```powershell
# 1) 基准指纹
python -c "import hashlib;print(hashlib.sha256(open(r'D:/eureka_agent/.trae/specs/工程目录拓扑.md','rb').read()).hexdigest().upper())"
# 2) 顶层计数对账（本目录）
python test_reports/f31/vb-a/a02/check_top_counts.py
# 3) 通道 A 断言（GREEN 全过）
python test_reports/f31/vb-a/a02/assert_a02.py
# 4) 单点扫描复用示例（xterm 残留）
python test_reports/f31/tools/f31_tools.py scan --pattern "@xterm" --roots cherry-studio-v1.9/src cherry-studio-v1.9/packages
```

---

## 十五、闭合信号核对 / 未闭合项 / 接续

- **独立闭合判据对照**（topology §3.1 A-02 原文：对账 + 本体零改动（仅授权清单）+ eureka 前端资产归模块8 + 非 v1.9 落位判定 + 偏差逐条登记）：
  - ① 授权改造清单 a/d/e 逐条对账（15/15 覆盖）✅；② claudecode/Skill 移除核验（5/5）✅；③ 禁触核验 ✅；④ 顶层对象计数对账（77/52，漂移 1 已证）✅；⑤ 异常对象落位判定（在册·功能宿主）✅；⑥ 偏差逐条登记（6 条）✅；⑦ 违例 0 ✅。
- **未闭合项（显式）**：A02-UND-01、A02-UND-02（各附证据与去向 C-01）；偏差 6 条待 C-01/C-02 流转；`A02-CLAUD-05` 的口径归属待 C-01 复核。
- **接续入口**：C-01 按 §十三 偏差/未闭合清单汇总；C-02 按 §十二 生成物/残余面分级；其余 A 路分册以本件 §四 注册表为对齐口径。
- **写面声明**：本件只读核验（cherry 两目录零写入）；本 WP 仅写 `ledger/loc_A02_presentation.md` + `test_reports/f31/vb-a/a02/**`。

---

## 十六、append 区（修订留痕）

- v1（2026-10-17）：初版——授权条目注册表 21 + 对账总行 34（合规 26 / 偏差 6 / 违例 0 / 当前不可判定 2）；顶层计数 77/52 + 漂移证据；红先证两跑与断言见 `test_reports/f31/vb-a/a02/`。
- v1.1（2026-10-17，同批）：通道 A 红先证执行完毕——GREEN 全过（exit=0，`STATUS=ALL_PASS`）；RED×4 全部抛 `AssertionError` 且红因逐一对应设计预期（删节→AUTH 覆盖 14≠15；占位词注入→命中 1；域标题注入→计数 7≠6；机读块篡改→77 vs 78）。记录：`test_reports/f31/vb-a/a02/red.txt` + `green.txt`；器械自检汇总：`selfcheck.md`。

<!-- A02-MACHINE-BLOCK
V19_TOP=77
V19_TOP_T0=76
NONV19_TOP=52
AUTH_ROWS=15
CLAUD_ROWS=5
TOUCH_ROWS=1
TOTAL_ROWS=34
DEV_ROWS=6
UND_ROWS=2
VIOLATION_ROWS=0
END-A02-MACHINE-BLOCK -->
