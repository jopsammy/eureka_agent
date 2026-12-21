# f31 · A-00 审计基准与口径（loc_audit_base.md）

> **锚位**：f31 支线（架构审计与清理）Route A 前置工作包 **A-00「审计基准/范围/口径 + 基准快照」** 的交付件（ledger 分册）；第二落点 = `.trae/specs/f31-architecture-audit/ledger/`。
> **依据**：`topology.md §三` A-00 行独立闭合判据（"六落位域清单 + 落位判定口径（合规/偏差/违例三级）+ 落位基准快照并在案"）；`tasks.md §3.1` VB-A0（含红先证）；`checklist.md §二` A-00 行；`人类S5前备忘笔记.md` 点 18/19；`AGENTS.md §4.1/§4.2/§4.4/§4.5`；`工程目录拓扑.md`（只读对账基准）。
> **快照**：同目录 `baseline_snapshot_T0.md`（基准指纹 + 六域 T0 全量现状——本文件 §三-3.2 的全量明细承载）。
> **纪律**（执行本文件所定口径时生效）：只读对账、不改现状（I1/I3）；A 路只登记不定性（裁定归 C-01）；判定必挂依据行 + 实体证据（I6），无证据只可记「当前不可判定」。
> **生命周期**：基线件（少变）；修订走文末 append 区（新增节），不覆写已闭合口径。
> **撰写时间**：2026-10-17（T0）；执行者：f31·B0·A-00 委派 subagent（只读全仓；只写本目录两件）。

---

## 一、审计范围（六域）

> 备忘 19（落位审计）× 备忘 18（无用清点）**同源**：本文件定义 **Route A（落位审计）的六域边界**；Route B（无用清点）范围由 `debt_intake.md`（B-00）另行定义，两路在 C-01 交叉。
> **域间归属以本表为唯一口径**：各域只对账本域 glob 内对象；同一对象不跨域重复登记（跨域关联在 C-01 去重/合并）。

| 域 | 名称 | 范围（glob） | 基准依据（主） | T0 现状量 | 对账 WP |
|---|---|---|---|---|---|
| **域1** | 核侧 | `opencode/**` | 工程目录拓扑 §六 行1；AGENTS §4.2/§4.4 | 顶层 64 项；`packages/` 30 子项 | A-01 |
| **域2** | 表现层 | `cherry-studio-v1.9/**` + 异常 `cherry-studio/**` | 拓扑 §六 行2；§四 S2-b/S4 行；AGENTS §4.2 | 顶层 76 / 52 项 | A-02 |
| **域3** | modules | `modules/**` | 拓扑 §一~§五（模块树/所有权/DAG/启用表/生成时机） | 12 模块目录 + `.pytest_cache` 杂项 | A-03 |
| **域4** | public | `public/**` | 拓扑 §二 契约引用列；rules-3；AGENTS §4.12 | 45 文件（21+18+6） | A-04 |
| **域5** | `.trae`+`.opencode` | `.trae/**` + `.opencode/**` | AGENTS §4.3 锚点体系；rules 双本 9 对（f23） | 见域5 节 | A-05 |
| **域6** | 根级游离 | 工程根直属文件/目录（上五域之外）+ 隐藏域 | AGENTS §4.1 白名单；拓扑 §六；待对账项 | 24 文件 + 27 目录（全枚举） | A-06 |

**域间与特例规则**：

1. 各域内 `node_modules/`、构建产物随宿主域处理，不逐文件对账（登记结构即可）。
2. `.git/`、`.nodejs/`（根级）为环境/基础设施：**登记存在性，不作清理对象**。
3. `cherry-studio-v1.9/evidence/`、`test-results/`、`playwright-report/` 等归域2（宿主域）登记，不进域6。
4. **f23 为第二对照物**：凡在 f23 判定覆盖范围内的对象（rules/skills 落位/退役/归档、`.eureka/` 落点），以 f23 判定（`renumber_map.md` / `landing_changeset.md` / `.eureka/README.md` 现状清单）为对照——f31 不重复判定，只对账"实际 vs f23 判定"。（f23 就绪性已核验，见 §五-5.2。）
5. 域6 的游离判定基线：**不在五域内**、**非环境基础设施**、且**无从 AGENTS §4.1 详情或历史授权扩张物引出来源**的根级对象 = 游离候选（观测登记；定性归 C-01）。凡引授权来源（如 `test_reports/` 证据域、`ANCHORSHISTORY.md`、`STARTUP.md` 等扩张物）须逐条引证。

---

## 域1 · 核侧（`opencode/**`）

### 基准要点（应然）

- **基线零改动 + 唯一授权例外**：S1 定向修复 `opencode/packages/core/src/tool/edit.ts` 与 `write.ts`（`CorrectedError.feedback` 透传；2026-08-08 人类裁决）——仅此两文件，其余零改动（拓扑 §六 行1 / AGENTS §4.2）。
- **隔离约束**：不进 `modules/`；只由 U0 经 `opencode serve` HTTP API 引用（AGENTS §4.4；"已知歧路，不得采用"：CLI 终端 spawn 路径）。
- 源码锚点：`opencode/packages/protocol/src/groups/`。

### T0 对象清单（实然，全枚举见快照 §三-1）

- 顶层 **64 项**（含 `.git`/`node_modules` 基建、`packages/`、`sdks/`、`script/`、`specs/`、README 多语言族、`dist_backup_20260925`、`artifacts/`、`perf/` 等——本件只列举，不定性）。
- `packages/` **30 子项**（`app cli client codemode console containers core desktop docs effect-drizzle-sqlite effect-sqlite-node enterprise function http-recorder httpapi-codegen identity llm opencode plugin protocol schema script sdk sdk-next server session-ui slack stats storybook tui ui web`）。

### 对账口径

- 对账单位 = 顶层对象逐一 + `packages/` 逐子项 + 两授权文件**改动状态核对**（是否仅此两文件有改动痕迹）+ 隔离约束核验（`modules/` 无引用核源码证据）。
- 计数基准（T0）：顶层 64；packages 30。

---

## 域2 · 表现层（`cherry-studio-v1.9/**` + 异常 `cherry-studio/**`）

### 基准要点（应然）

- `cherry-studio-v1.9/**` 本体零改动 + **S1 授权改造清单**：`EurekaAgentService`（~200 行）/ `SessionMessageService` registry 化（~25 行）/ `BaseService` eureka 分支（~20 行）/ `AgentService` eureka type（~5 行）；claudecode 彻底铲除；Skill 系统移除（拓扑 §六 行2 / AGENTS §4.2）。
- **禁触**：`CodeToolsService.ts` `run()`（L950 起）spawn 路径。
- **薄挂点授权**（模块8/9/10）：cherry 渲染层 vite alias → 模块8 dist + Dock 入口；模块9 client 薄挂点（O-3）；f9 六条 add-only（主进程 `services/blackbox/`、`IpcChannel.ts` 键、preload 面、`blackboxHost.ts`、`AgentNavbar.tsx` 挂载点、`main/index.ts` 注册行）。
- **异常对象**：`cherry-studio/**`（非 v1.9，邻级同型目录）——落位判定（遗留/在册）待取证（备忘 19 语境）。

### T0 对象清单（实然，全枚举见快照 §三-2）

- `cherry-studio-v1.9/` 顶层 **76 项**；已观测可疑物（观测 ≠ 判定）：私用区字符残名文件 ×2（`[残名文件-A]`/`[残名文件-B]`——escape 全形态见快照 §三-2 专项）、`out-offset-*` 构建输出 ×17、`_tmp_e51_o2_verify.mts`、`evidence/`、`test-results/`、`playwright-report/`。
- `cherry-studio/` 顶层 **52 项**（含 `v2-refactor-temp/`、`DESIGN.md`、`migrations/` 等——均待 A-02 取证）。

### 对账口径

- 对账单位 = 授权改造清单逐条 + 契约/挂点逐条 + 顶层对象 + 异常对象专项判定。
- 计数基准（T0）：76 / 52。
- 禁区：只读核验（A-02 不执行任何 cherry 侧写入）。

---

## 域3 · modules（`modules/**`）

### 基准要点（应然）

- **模块树 12 目录**（拓扑 §一）：模块0~7 + 模块5p + 模块8/9/10；命名强制 `模块N_中文名`（rules-2）。
- **所有权表 12 行**（拓扑 §二）：可写范围 / 契约引用（`public/`）/ 禁止依赖方向（U0 唯一碰核；U1 唯一被写；U3 唯一干预口）。
- **依赖 DAG**（拓扑 §三）：含"三条保证低耦合的规则"；模块8/9/10 零依赖边（薄挂点 + 契约交互）。
- **启用表**（拓扑 §四）：S1~S5 分阶段启用史；**生成时机表**（拓扑 §五）：10 行覆盖 12 模块的模块级 `AGENTS.md` 生成时机（由 s0301 生成，禁手动改）。

### T0 对象清单（实然，明细见快照 §三-3）

- **12 模块目录** + 杂项 `.pytest_cache/`（1 项，观察登记）。
- 逐模块条目计数（T0）：模块0=44 / 模块1=7 / 模块2=15 / 模块3=27 / 模块4=6 / 模块5=9 / **模块5p=1（`.gitkeep` 空壳态）** / 模块6=6 / **模块7=1（`.gitkeep` 空壳态）** / 模块8=10 / 模块9=12 / 模块10=11。
- 模块级 `AGENTS.md` 在位矩阵（T0）：模块9 ✓、模块10 ✓；其余模块 T0 未见——**观察项**（与拓扑 §五 生成时机表的关系核验归 A-03；模块8 与拓扑 §十二 v2 记载的出入一并核验——本件不定性）。

### 对账口径

- 对账单位 = 12 目录逐条（命名 / 所有权声明 / 启用态 / 生成时机 / 空壳或填充态 / 禁止依赖）+ `.pytest_cache` 杂项登记。
- 计数基准（T0）：模块目录 = 12。

---

## 域4 · public（`public/**`）

### 基准要点（应然）

- **三层契约**（rules-3 / 拓扑 §二 契约引用列）：`schema/` + `interface_stub/` + `config_template/`；契约变更走 s0601；`public/` 禁删零例外（rules-0 §四-10 / AGENTS §4.3）。
- **只读性**：审计期零改写（I3）；本件及 A-04 不执行任何 public 侧写入。
- eureka 独有 schema 权威落 `public/schema/`（AGENTS §4.12）。

### T0 对象清单（实然，全列表见快照 §三-4）

- `schema/` **21 文件**：顶层 6（`CHANGELOG.md` / `stage_seam_contract` / `sanguo_demo` / `sandbox_cosmology_test` / `governance_selftest` / `governance_event_log`）+ 分组子目录 `subagent/`（4 schema + CHANGELOG）/ `blackbox/`（4 schema + registry + CHANGELOG）/ `ide_panel/`（4 schema）。
- `interface_stub/` **18 文件**：U0~U7+U5p 九件 `.pyi` + `__pycache__/` 九件 `.pyc`（**观察项**：`__pycache__` 位于契约目录内——A-04 核验；本件不定性）。
- `config_template/` **6 schema**。
- 合计 **45 文件**。

### 对账口径

- 对账单位 = 全部契约文件 + 契约引用列逐模块对账（12 行）+ 只读性核验（审计前后哈希对照）。
- 计数基准（T0）：45 = 21 + 18 + 6。

---

## 域5 · `.trae` + `.opencode`（规则/技能/spec/文档/运行时形态域）

### 基准要点（应然）

- **rules 双本**（f23 齐升模型）：`.trae/rules/rules-0..8`（9 本）↔ `.opencode/rules/rules-0..8`（9 本），语义对齐、平台词表映射为设计内差异（f23 RG-1/Q1 裁决：C 模型——`.opencode` 运行时正本 + `.trae` 同文镜像）。
- **锚点体系**（AGENTS §4.3）：本域承载 rules / skills / specs / documents；根级锚点（README / ANCHORSHISTORY / current-note）归域6。
- **skills**：AC 组件 + 外源工具落位与形态（f23 已判定 18 AC / 11 非 AC——判定参照不重复）。
- **specs/documents**：spec 四锚族与变更文档域；`.opencode` 运行时形态（`opencode.json` / `agents/` / `tool/`）。

### T0 对象清单（实然，明细见快照 §三-5）

- `.trae/` 顶层 6：`AC范式架构pipeline/`（观察项）/ `documents/`（642）/ `rules/`（9）/ `skills/`（27）/ `specs/`（43）/ `tmp_leveldb/`（观察项）。
- `.opencode/` 顶层 9：`agents/`（**0 项**）/ `node_modules/` / `opencode.json` / `package.json` / `package-lock.json` / `rules/`（9）/ `skills/`（**29**）/ `tool/`（4：`governance_query` / `governance_submit` / `probe_log_proj` / `proj_tool_probe`）/ `.gitignore`。
- 差异观察（不定性，归 A-05/C-01）：skills 计数 29 vs 27（`.opencode` 多 `cross-branch-coordination`、`trae-to-opencode-migration`）；`.trae/specs` 双目录族（f23/f24/f25/f26 各 ×2，其中 `f23-rules-reconciliation` 为**空目录**）。

### 对账口径

- 对账单位 = rules 双本逐对标 + skills 清单 + specs/documents 顶层结构 + `.opencode` 形态（agents/tool/opencode.json）。
- 计数基准（T0）：rules 9+9；skills 29/27；specs 43；documents 642（顶层计数，不再深展）。

---

## 域6 · 根级游离（工程根直属对象 + 隐藏域）

### 基准要点（应然）

- **自建资产白名单**（AGENTS §4.1）+ 历史授权扩张物（判定时逐条引授权来源；`test_reports/` 属证据域〔F20/W10 episode B §10.3 登记〕）。
- **参考仓不进 `modules/`**（拓扑 §六）；游离对象性质须交叉取证（观测 ≠ 判定；备忘 19 语境）。
- **待对账项**：`evidence/` 与 `test_reports/` 语义分工（note §⑤ U7）；隐藏域（`.anchors/`（Homura 治理位）/ `.eureka/`（f23 落点）/ `.dbg/` / `.eureka-self-iteration/` / `.tsc-verify/` / `__pycache__/` / `skill_tune_env/`）落位。

### T0 对象清单（实然，全枚举）

- **根级文件 24** + **根级目录 27**——全列表逐一见快照 §三-6（A-06 **须全枚举**，不得据拓扑 §十二 候选清单穷尽）。
- 游离候选观察（仅列，不定性）：`1759600000000` / `dummy` / `seq_X1.log`·`seq_X1_err.log`·`seq_X2.log`·`seq_X2_err.log` / `deepseekapi.md`·`deepseekapi-oc.md` / `资本论_读书笔记.md` / `不要阅读的人类备忘.md` / `人类S5前备忘笔记.md` / `人类关于S5启动提示词版.md` / `debug-blackbox-bringup-flash.md`·`debug-u6-question-card-lost.md` / `OPENCODE_MIGRATION.md` / `run_pnpm.py` / `start_dev.py` / `bridge_guardian.py` / `eureka规划前置思考与资料/` / `关于aisdk的useChat与长程实践的理解/` 等。
- 隐藏/杂项域（T0 计数）：`.anchors/`（82）/ `.eureka/`（8）/ `.dbg/`（13）/ `.eureka-self-iteration/`（4）/ `.tsc-verify/`（1）/ `__pycache__/`（2）/ `skill_tune_env/`（6）/ `probe-targets/`（10）/ `sandbox/`（191）/ `evidence/`（2：`T75/`、`T9N/`）/ `test_reports/`（1116）/ `tests/`（12）/ `vscode/`（42）/ `工程预思考/`（3）/ `理论基础/`（3）。

### 对账口径

- 对账单位 = 全枚举逐条（文件 + 目录 + 隐藏域 + 嵌套异常）；每对象判三级或「当前不可判定」；**观察 ≠ 判定**——判 L1/L2 须有实体证据。
- 计数基准（T0）：文件 24 + 目录 27（合计 51 顶层项）。

---

## 二、判定口径（三级：合规 / 偏差 / 违例）

### 2.1 前置原则（六条，先于分级）

1. **依据必挂**：每条判定必须引基准依据行（`工程目录拓扑.md §X` / `AGENTS.md §X` / 授权来源行）；引不出依据 → 不得判合规。
2. **证据必挂**：每条判定必须附实体证据（路径命中 / 命令输出 / 差异对照，可复算）；无证据 → 只可记 `当前不可判定`（三值），不得写合规或违例（I6）。
3. **只登记不定性**：A 路只回答"落位/结构对不对"；修复动作归 C-02（清单），"是否符合人类意图"的判断归 C-01 → G-f31-2。A 路不得自裁架构意图（I9）。
4. **零引用不参与落位判定**：是否有用（零引用）是 B 路候选信号；同一对象 A/B 两路结论在 C-01 交叉。
5. **授权例外 = 合规**：凡基准/人类裁决/治理流程**明列**的授权改动（核侧两文件定向修复、cherry 授权改造清单、f9 add-only 六条、模块8/9/10 薄挂点、f23 落位判定）判**合规**——但必须引授权来源；"未在授权清单内"才可能入偏差/违例。
6. **f23 第二对照物**：rules/skills/.eureka 相关对象以 f23 判定为对照（§一 规则4）；对账"实际 vs f23 判定"，不重新做落位/退役判定。

### 2.2 三级定义

| 级 | 名称 | 定义（判据） | 典型形态（示例，非穷尽） | 后续去向 |
|---|---|---|---|---|
| **L0** | **合规** | 对象落位与基准/授权一致（含授权例外） | 12 模块目录在册且命名合规；契约在 `public/` 三目录；核侧授权两文件；f23 已判定已落位对象 | 对账通过，不再流转 |
| **L1** | **偏差** | 与基准存在差异，**未触碰硬约束**（不违反禁写面/禁止依赖/命名强制/契约单一真相源） | 未在册的游离文件/目录；语义重叠目录（同名双 spec 族）；生成物/临时物散落（`out-offset-*` 等）；`evidence/` 与 `test_reports/` 语义边界待梳理；空壳/半空壳模块；模块级 `AGENTS.md` 缺失（若时机已到） | 逐条登记 → C-01（分"有自裁依据/呈 G-f31-2"）→ C-02 清单 |
| **L2** | **违例** | 差异**触碰硬约束**（红线），须能指名被违反的条款 | `public/` 审计期被改写且无授权；模块间直导内部实现（rules-4 §4.3）；非 U0 碰核；`模块N_中文名` 命名强制违反；契约外数据写入 | 逐条登记（醒目标记）→ C-01 优先 → 呈处置（不自行处置） |

### 2.3 边界判定细则（防误判/防漏判）

1. **授权内差异 ≠ 偏差**：判 L0，须引授权来源行（例：核侧 `edit.ts`/`write.ts`；cherry S1 改造四项）。
2. **L2 须指名条款**：不能只因"看起来乱"升 L2；升 L2 必须引"被违反的硬约束条款"（rules/AGENTS/拓扑原文）。引不出 → 回落 L1。
3. **"缺失"亦登记**：基准要求存在而实际缺失（如模块级 `AGENTS.md` 到达生成时机但未生成）→ 登记为 `偏差·缺失`（或违例·缺失，若违反强制条款），不得沉默。
4. **三值纪律**：证据不足 → `当前不可判定`；不得以印象补位（不属三级之一，属未闭合态，须保持显式）。
5. **不涉有用性**：A 路判"落位对不对"；"有没有用"归 B 路（同对象可 A=L1 + B=无用候选 → C-01 交叉裁定）。
6. **域归属**：以 §一 表为唯一口径；跨域引用（如 cherry 内 `evidence/`）归宿主域登记，不重复。

### 2.4 登记字段最低要求（A-01..A-06 逐域分册统一）

| 字段 | 要求 |
|---|---|
| 对象 | 相对路径（文件/目录/结构位） |
| 基准依据 | `工程目录拓扑.md §X` / `AGENTS.md §X` / 授权来源行（必挂） |
| 实际观测 | 存在 / 内容摘要 / 计数 / 差异描述 |
| 判定 | `合规` / `偏差` / `违例` / `当前不可判定`（四选一，逐条） |
| 证据 | 命令 + 输出摘要（或文件行引用）；可复算 |
| 备注 | 待 C-01 事项 / 交叉引用（B 路、f23 判定、他域）等 |

### 2.5 域级闭合信号（对 A-01..A-06）

- 本域对象清单**逐条有判定**（无漏）——计数对 §一/本域"计数基准"。
- 无悬置占位字样（checklist §三 行2 的 0 命中断言——**该断言所列词面不在本目录任何文件中内联出现**，本文件亦不转写其词面，防断言自败）。
- 凡判 L1/L2 的条目均含 依据 + 证据 + 备注。

---

## 三、基准快照与哈希（防私改 · I4）

### 3.1 对账基准文件指纹（T0 冻结）

| 项 | 值 |
|---|---|
| 文件 | `.trae/specs/工程目录拓扑.md` |
| 大小 | 26161 bytes ｜ 行数 225 ｜ mtime 2026-10-15 12:43:02 |
| **SHA256** | `298B7B5B11132726B2096FFA07BA95584E27A6C84FD4DBA9D8C10E6377B9171C` |
| MD5 | `0F0A16C17C02575002AD76DD296377B2` |
| 修订记录（文首自述） | v1（2026-08-05 首冻）→ v2（2026-09-03 模块8）→ v3（2026-09-11 模块9）→ v4（2026-09-18 模块10） |

**复算命令**：
```powershell
Get-FileHash -LiteralPath "D:\eureka_agent\.trae\specs\工程目录拓扑.md" -Algorithm SHA256
```
```python
import hashlib
print(hashlib.sha256(open(r"D:/eureka_agent/.trae/specs/工程目录拓扑.md","rb").read()).hexdigest().upper())
```

### 3.2 快照件

- 全量 T0 现状（六域目录树 + 计数 + 采集命令）→ 同目录 `baseline_snapshot_T0.md`。

### 3.3 防私改规则（I4）

- 审计期**只读对账**；本支线（含 A-01..A-06 / C-01..C-03）不得修改基准文件。
- 后续任何时点复算哈希 ≠ §3.1 值 ⇒ 基准已变 ⇒ **触发重开条件**（topology §十三 行1 / checklist §六 行1）：重评 A 路全部分册与 C-01。
- 基准确需修订 → **另走闸门**（涉模块树变更 → s0601 / 人类裁决），不由审计线程就地改。

---

## 四、红先证计划（预删一域 → 断言须红）

> 对齐 `AGENTS.md §4.13` 红先证全案强制纪律 + `tasks.md §3.1` A-00 行："基准快照存在 + 六域清单齐 + 判定口径三级"——红先证 = **预删一域 → 断言须红**（两跑制）。

### 4.1 断言集（A-00 闭合断言，三条）

| # | 断言 | 口径 |
|---|---|---|
| A0-1 | 基准快照存在且非空 | `loc_audit_base.md` 与 `baseline_snapshot_T0.md` 均存在、字节 > 0 |
| A0-2 | 六域清单齐 | 本文件 `^## 域\d` 标题数 == 6；且 ledger `loc_*.md` 的 `^## 域` 全计数 == 6（T0 时无其他 loc_* 分册） |
| A0-3 | 判定口径三级 + 哈希在案 | 本文件含 `合规`/`偏差`/`违例` 三字面 + 基准 SHA256 十六进制串在案 |

### 4.2 复算命令（VB-A0 固化草案）

```powershell
# 域计数（应 6）
(Select-String -Path ".trae/specs/f31-architecture-audit/ledger/loc_audit_base.md" -Pattern "^## 域\d" | Measure-Object).Count
# 悬置词扫描（0 命中断言）：命令以 checklist §三 行2 为准（此处不内联该词面，防断言自败）
```

```python
# A00 断言（正式版落 test_reports/f31/vb_a0/assert_a00.py；此处为等价草案）
import re, pathlib
t = pathlib.Path(r"D:/eureka_agent/.trae/specs/f31-architecture-audit/ledger/loc_audit_base.md").read_text(encoding="utf-8")
assert len(re.findall(r"(?m)^## 域\d", t)) == 6
for k in ("合规", "偏差", "违例"):
    assert k in t
assert "298B7B5B11132726B2096FFA07BA95584E27A6C84FD4DBA9D8C10E6377B9171C" in t
print("A00 OK")
```

### 4.3 两跑制（RED / GREEN）

| 跑 | 输入 | 期望 |
|---|---|---|
| **RED** | 变异体：**预删一域**（删除末域 `## 域6 …` 节切片） | 断言 A0-2 抛出 `AssertionError`（域计数 = 5 ≠ 6）——判据证明"能红" |
| **GREEN** | 原样文件 | 三条断言全过——判据证明"非恒真" |

**正式执行**：VB-A0（执行期）；两跑输出存档 → `test_reports/f31/vb_a0/`（tasks §3.3）；并入 C-03 案卷。

### 4.4 即时预检记录（A-00 撰写时，2026-10-17；in-memory 变异对照）

> 声明：本预检为撰写期自检（同判据函数、内存变异，等价于"预删一域"——断言仅消费文本）；**正式两跑（含物理变异体留痕）在 VB-A0 固化**——本节即时记录不作最终闭合证据，仅证判据区分力。

**执行记录（2026-10-17，即时）**：

**判据函数（与 §4.2 等价，unicode-escape 形）**：

```python
import re
DOM='\u57df'
OK=['\u5408\u89c4','\u504f\u5dee','\u8fdd\u4f8b']
def check(s):
    ds=re.findall('(?m)^## '+DOM+r'\d',s)
    assert len(ds)==6, 'domain count = %d (expected 6)'%len(ds)
    for k in OK: assert k in s, 'missing keyword'
    assert '298B7B5B11132726B2096FFA07BA95584E27A6C84FD4DBA9D8C10E6377B9171C' in s
    return len(ds)
```

**实际执行输出（2026-10-17）**：

```text
READ base bytes=23890
base sha256=A1B4DB310502FB753335F7D55F064DE9F319372DED7BBD8AA957BBB15FB31604
snapshot bytes=15683
snapshot banned-scan hits=0 (expect 0)
base banned-scan hits=0 (expect 0)
GREEN: pass domains=6
RED: AssertionError as expected -> domain count = 5 (expected 6)
```

> 注：`READ` 行为回填本节**前**的原文读取记录（回填后本文件哈希自然变化，属预期；判据只消费文本内容，不依赖本文件自身哈希）。

**结论**：判据非恒真（RED 能红：预删末域 → 计数 5 → `AssertionError`；GREEN 全过：域计数 6 / 三级词面 / 哈希在案 / 两件禁词扫描 0 命中）。**正式两跑（物理变异体留痕）在 VB-A0 固化**（见 §4.3）。

---

## 五、器械自检与案卷状态

### 5.1 器械自检（观测动作发生性——A-00 撰写期）

| 项 | 证据 |
|---|---|
| 基准文件确被读取 | 指纹复算成功（SHA256/MD5 与 §3.1 一致；命令回执见快照 §一） |
| T0 枚举确发生 | 六域 dir 枚举输出（快照 §三；计数均 > 0） |
| 快照件字节 | `baseline_snapshot_T0.md` > 0 字节（见 §4.4） |
| 判据非恒真 | §4.4 即时预检 RED/GREEN 两跑记录 |

### 5.2 案卷状态（三值）

- 本件（A-00 产出）：**已落盘**；闭合信号齐备（六域清单 ✅ / 口径三级 ✅ / 基准快照+哈希 ✅）——待主线程核对 + VB-A0 正式两跑。
- 输入核验：f23 落位/退役判定**已就绪**（`closure_20261017.md`；U9 关闭，见快照 §四）。
- 未闭合项（显式）：
  1. VB-A0 正式两跑未执行（计划在案，§4.2/§4.3）——流程性待办（执行期）。
  2. 域2 私用区字符残名文件 ×2 的成因/归属取证 → 归 A-02。
  3. 模块8 顶层 `AGENTS.md` 与拓扑 §十二 v2 记载存在出入 → 观察项，归 A-03 取证（本件不定性）。
  4. 双 f23/f24/f25/f26 spec 目录族 + `f23-rules-reconciliation` 空目录 → 归 A-05/C-01。

### 5.3 交接口（接续者）

- A-01..A-06：按 §一 六域 + §二 口径逐域对账；域级分册命名 `loc_A0N_*.md`；先复核 §3.1 哈希未变。
- B-00：Route B 范围另有 `debt_intake.md`；两路交叉在 C-01。
- C-01..C-03：本件 §一/§二 为汇总口径来源。

---

## 六、append 区（修订留痕）

- v1（2026-10-17）：初版——A-00 产出（六域范围/对象清单/三级口径/基准指纹/红先证计划/即时预检）。
- v2（2026-10-17，B1 回填同步）：§域1「packages/ 30 子项」计数口径修正——T0 自列表与 A-01 实测均为 **32 子项**（同一名称集，无对象漂移；原文计数为笔误）。详情与证据 → `loc_A01_kernel.md` §一-1.2（F-01）+ `test_reports/f31/vb-a/a01/`；L1 收口复算（`test_reports/f31/vb-common/green.txt`，实测 `opencode_packages_dirs=32`）再次印证。本处不覆写原文，以本条为口径修订记录。

### 3.4 基准漂移复评（H1 · 2026-10-20 GN-004 T3 阻断修正）

> **触发**：GN-004 T3-H1——当前拓扑 SHA256 ≠ T0（`298B7B5B…`）。本支线未按重开条件自动重评。

| 项 | T0 | 当前（2026-10-20） |
|---|---|---|
| SHA256 | `298B7B5B11132726B2096FFA07BA95584E27A6C84FD4DBA9D8C10E6377B9171C` | **`BBAC6036A777BC9FE012F5D48E80A7E1366066B897661397A52EC9ED7B607069`** |
| 大小 | 26161 B | **26253 B** |
| mtime | 2026-10-15 12:43:02 | **2026-10-19 23:22:38** |

**变更来源**：`.trae/documents/20261019_模块0_并行上限残留澄清与收敛.md` L21/L34 记载残留点 = `.trae/specs/工程目录拓扑.md` **L214**（并行约束措辞，§七「并行可行组与失败回退锚点」），与模块树/所有权表/DAG/启用表**无关**。

**字节级旧副本检索**：扫描 `.trae/documents` / `test_reports/f31` / `test_reports/snapshots` / 本支线目录共 **1,619** 个候选文件（.md/.txt/.json/.bak，大小窗 ±20KB），按 SHA256 比对 **0 命中** → **如实登记：无字节级旧副本**。

**结构面复评（等价重跑 A 域结构断言）**：脚本 `test_reports/f31/static_lead/c03/topology_reeval.py`（复用 C-03 `check_topology_baseline`），输出 `topology_reeval.json`：

| 结构面 | 期望（T0 要点） | 实测 |
|---|---|---|
| 模块目录树 | 12（含 5p/8/9/10） | **12** |
| 所有权表行 | 12 | **12** |
| 依赖 DAG | 12 实线 + 6 虚线 | **12 + 6** |
| 分阶段启用表行 | 10（S1~S5 + S2-b + S4.5 + F7 + f9） | **10** |
| 命名 `模块N_中文名` | 全部合规 | **true** |
| §七 并行约束 | 含「不设固定上限」（漂移行） | **true** |

**结论**：漂移**仅限 §七 L214 措辞**；四类结构面（模块树/所有权/DAG/启用表）与 T0 要点一致，**无结构改动** ⇒ A-01..A-06 / C-01 无需重跑（已按 H1「等价脚本」路径证明）。**新基线 = 当前 SHA256 `BBAC6036…`**（S15 起以此为漂移判据；首次记录于本条）。

### 3.5 Post-closure 结构新增（2026-10-21，f30 模块11）

- **来源**：f30 H1 人类终裁（2026-10-21）新建 `modules/模块11_品牌资产/`（纯资产模块，无运行时依赖、不参与构建），并更新 `工程目录拓扑.md`（模块 12→13、所有权表 12→13、DAG 注记 v5、启用表新增 f30 行、生成时机表新增模块11）。
- **新基线**：SHA256 `A9AD4AABD9E8F5BEEBF6270814D748C0E37715DEDF24A10B8F7E9793B0144D77` / **28,170 B**（含 v5 修订记录；v5 前中间值 `A52D6D14…` 不作最终基线）。
- **结构面复评**：modules **13** / ownership **13** / DAG 实线 **12** + 虚线 **6** / enable rows **11**（S15 正则已纳入 f30）/ generation rows **11**。
- **性质**：**f31 审计闭合后的结构新增**（f30 终裁驱动），不是 f31 审计偏差；f31 审计快照仍以 pre-change 为准，**F24-β 将在分发前重新冻结基线**。S15 判据已重钉到新基线；**C-03 已重跑 green（16/16；S15 实测 13/13/12+6/11）**。
