# f31 · P1 67 项调查与分类（W3-G）· w3g_p1_67_triage.md

> **锚位**：f31 追加批 **W3-G（f31 P1 67 调查叶）** 交付件——消费 `product_P1_summary.md §三/§七.2` 67 项可切候选清单 + `volume_01_alignment.md §f31 P1 67` + `DECISION_ALIGNMENT.md §二/§六`，产出 **67 行逐项矩阵 + 四类归属 + 就地/待修/呈裁处置**。
> **人类指令（逐字）**：「先调查这六十多项是什么东西。是真问题还是历史残留。根据情况考虑就地修复还是独立呈裁」（`DECISION_SHEET.md` f31 P1 67 行；`volume_01_alignment.md:34/274`）。
> **上承**：`S5_REPLAN_v2.md §W3-G`（W3-G = f31 P1 67 调查；CP6 材料完整；无无声带入）；`DECISION_ALIGNMENT.md §六`（条件升级：调查出架构/契约取舍且不能就地机械修复 → 独立呈裁）。
> **写面**：仅 `.trae/specs/f31-architecture-audit/ledger/**`（本册 + `second_decision_f31.md`）+ `test_reports/f31/w3g/**`（证据）+ f31 四锚 append。**未写** `current-note.md` / `public/**` / `DECISION_SHEET.md` / 用户产品码 / rules / 根 `AGENTS.md` / 其它支线文件。
> **纪律**：**不跑 live / 不起 dev / 不碰核或桥 / 不改 `opencode/**`（§4.2 基线零改动）/ 不改 `cherry-studio-v1.9/**`（未列入 f31 写面）**；不删除/移动/覆盖任何 67 项对象；脚本经 F40 唯一入口（`test_entry_adapter.py`）运行。
> **写前闸门（s0401）**：① `ledger/w3g_p1_67_triage.md` / `ledger/second_decision_f31.md` → 工程交接锚点（spec 附随 ledger，非三件套本体、非 core asset）→ **ALLOWED**；② `test_reports/f31/w3g/**` → 证据域免检 → **ALLOWED**；③ 四锚 append → 本支线锚点，**ALLOWED**。均无受保护资产写入。
> **时间**：2026-11-08（调查/落盘）；执行者：W3-G 委派叶（general）。**wall**：静态只读调查，无 live/dev；两跑证据由适配器执行（GREEN 1.59s / RED 0.56s，均 ≤120s 墙）。

---

## 〇、三段交接（rules-5 §二）

| 段 | 内容 |
|---|---|
| (1) 工程过程 | ① 读 `product_P1_summary.md`（216/67/7/142/0 与 §三 67 行、§七.2 执行批分组）、`volume_01_alignment.md`（f31 P1 67 = X 类，条件升级 R）、`DECISION_ALIGNMENT.md`、`S5_REPLAN_v2.md §W3-G`、`branch_gap_audit.md §二.f31/C12`、f31 四锚 + `cleanup_list.md`（C02-002/007/058）；② **逐项核验 67 项在盘**（核 `opencode/**` 54 项 + 渲染 `cherry-studio-v1.9/src/renderer/src/**` 13 项）；③ 交叉核验构建形态：`kernel_guardian.DEFAULT_KERNEL_BIN = opencode/packages/opencode/dist/opencode-windows-x64/bin/opencode.exe`（运行时 = **编译二进制**，非源码树）→ 核对 `packages/opencode/script/build.ts` 与 `packages/opencode/package.json` 依赖；④ 按人类四类给出 67/67 归属；⑤ 写脚本 `verify_triage.py`，经 F40 适配器跑 GREEN（5 检查）+ RED（4 反事实）落证；⑥ 落本册 + `second_decision_f31.md`（8 项 code/openclaw 架构取舍独立成卷）+ f31 四锚 append。 |
| (2) 交接状态 | **调查 = 已完成（叶级 67/67 有归属）**；**未越级宣称闭合**（越级闭合 / 人类裁决点由上级链执行）。**已修（对象实体）= 0**（67 项均在 `opencode/**` 零改动基线或 cherry 未授权写面内，f31 不可物理改动——**不伪造已修**）。**已更正（判定/文档）= 3**（A-065/A-094「可切≠可删·构建输入」误标纠正 + B-098 §6.3 陈旧状态；证据见 §五/§六）。**待修（执行批 + 授权）= 6**（A-020/B-082/B-086/B-089/B-098 移除 + B-091 契约残留）。**独立呈裁 = 8**（code/openclaw 簇，`second_decision_f31.md`）。**未决 = 0**。 |
| (3) 最终结果 | **67 = 真问题 1 / 历史残留 56 / 重复过期 2 / 需设计裁决 8**；侧 = 核 54 + 渲 13；**67/67 对象当前均在盘**（无一被历史删除）；死代码 3 项 JSX 挂载数 = 0/0/0；构建输入证据 `app_embedded_by_build_ts=true` / `tui_declared_dep=true` / `codemode_declared_dep=true`。证据：`test_reports/f31/w3g/counts.json`、`existence.json`、`runs/green/**`、`runs/red/**`。 |

---

## 一、口径与四类定义

### 1.1 四类（逐字对齐人类指令）

| 类 | 定义 | 本批判定尺度 |
|---|---|---|
| **真问题（产品/契约/安全/阻塞）** | 现状对 eureka 产品/契约/安全/交付构成实际缺陷或违规 | 需能指出**当前生效**的契约/产品面被违反，且非纯审计标签问题 |
| **测试器械/历史残留** | 测试装置伪影、上游/参考仓遗留、域外构建输入、死代码/空壳——**非 eureka 产品缺陷** | 只读核验：在盘但无当前 eureka 价值 / 无挂载 / 不参与运行时 |
| **重复/过期** | 结论已由既有编号承载（REF），或已过期备份 | 已有 C-02/A-02/D2 编号承载，不重复定性 |
| **需设计裁决** | 涉及架构/契约取舍/不可逆路径，**不能就地机械修复** | 依 `AGENTS §4.11` 呈人类选择题（`second_decision_f31.md`） |

### 1.2 关键口径：**「可切」≠「可删」**（本批核心纠正）

- P1 summary 的「可切」是**产品语境候选判定，非执行授权**（原文已声明）。本批进一步核实：
  - eureka 运行时内核 = **编译二进制** `dist/opencode-windows-x64/bin/opencode.exe`（`kernel_guardian.py:DEFAULT_KERNEL_BIN`），**不是** `opencode/` 源码树；
  - `K-CUT-1「分发不携带」`因此**只表示「不单独分发源码目录」**，**不表示可从构建移除**；
  - `AGENTS §4.2` = 核基线**零改动**，`K-CUT-3 源码切除 = 0`——任何「删核源码」都不在本批授权内。
- **实证**：`packages/opencode/script/build.ts` 把 `packages/app` 构建产物**嵌入二进制**（`createEmbeddedWebUIBundle`，仅 `--skip-embed-web-ui` 可跳过）；`packages/opencode/package.json` 直接依赖 `@opencode-ai/tui`、`@opencode-ai/codemode`；`packages/opencode/src/tool/code-mode.ts` 直接 `import` codemode。⇒ **A-065(app) / A-094(tui) 是活动构建输入，不可删**；A-068(codemode) 为 K-CUT-2「接入不暴露」（不删源码）。

---

## 二、67 行逐项矩阵

> 列义：**来源** = A2（核 114 行）/ B2（渲 102 行）；**类型** = 目录/文件/路由/入口/组件；**现状** = 在盘核验结果（文件存在 / needle 命中 / JSX 挂载数）；**四类** = 真问题 `real` / 历史残留 `residue` / 重复过期 `dup` / 需设计裁决 `sd`；**处置** = 无动作保留 / 判定更正 / 执行批移除 / 契约修复 / 独立呈裁。证据指针省略前缀：核 `test_reports/f31/p1/a1/`，渲 `cherry-studio-v1.9/src/renderer/src/`。

### 2.1 核侧 K-CUT-1「分发不携带」（43）

| # | ID | 来源 | 对象 | 类型 | 现状 | 四类 | 处置 | owner / 前置 | 证据 |
|---:|---|---|---|---|---|---|---|---|---|
| 1 | P1-A-015 | A2 | artifacts/ | 目录 | 在盘（glm52-rise-video） | residue | 无动作保留（域外演示产物） | f31/f29（分发）；不改源码 | `a1/kernel_top_tree.txt:17` |
| 2 | P1-A-020 | A2 | dist_backup_20260925/ | 目录 | 在盘（edit.ts.debugstub.bak，678 行；现行 edit.ts 208 行无 stub） | **dup** | 执行批移除（归 C02-002） | C-02；G-f31-1 快照 | `a1:22`；C02-002 |
| 3 | P1-A-033 | A2 | README.ar.md | 文件 | 在盘 | residue | 无动作保留（核文档·域外） | f31/f29；不改源码 | `a1:35` |
| 4 | P1-A-034 | A2 | README.bn.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:36` |
| 5 | P1-A-035 | A2 | README.br.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:37` |
| 6 | P1-A-036 | A2 | README.bs.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:38` |
| 7 | P1-A-037 | A2 | README.da.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:39` |
| 8 | P1-A-038 | A2 | README.de.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:40` |
| 9 | P1-A-039 | A2 | README.es.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:41` |
| 10 | P1-A-040 | A2 | README.fr.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:42` |
| 11 | P1-A-041 | A2 | README.gr.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:43` |
| 12 | P1-A-042 | A2 | README.it.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:44` |
| 13 | P1-A-043 | A2 | README.ja.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:45` |
| 14 | P1-A-044 | A2 | README.ko.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:46` |
| 15 | P1-A-045 | A2 | README.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:47` |
| 16 | P1-A-046 | A2 | README.no.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:48` |
| 17 | P1-A-047 | A2 | README.pl.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:49` |
| 18 | P1-A-048 | A2 | README.ru.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:50` |
| 19 | P1-A-049 | A2 | README.th.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:51` |
| 20 | P1-A-050 | A2 | README.tr.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:52` |
| 21 | P1-A-051 | A2 | README.uk.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:53` |
| 22 | P1-A-052 | A2 | README.vi.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:54` |
| 23 | P1-A-053 | A2 | README.zh.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:55` |
| 24 | P1-A-054 | A2 | README.zht.md | 文件 | 在盘 | residue | 同上 | 同上 | `a1:56` |
| 25 | P1-A-055 | A2 | screenshot-uk.png | 文件 | 在盘 | residue | 同上 | 同上 | `a1:57` |
| 26 | P1-A-057 | A2 | sdks/ | 目录 | 在盘 | residue | 无动作保留（核 SDK·域外） | f31/f29 | `a1:59` |
| 27 | **P1-A-065** | A2 | app/ | 目录 | 在盘；**build.ts 嵌入 Web UI** | residue（**构建输入**） | **判定更正：不可删**（"可切"仅=不单独分发源码） | f31（已更正）；构建取证 | `packages/app/package.json:2`；`build.ts:26-50` |
| 28 | P1-A-066 | A2 | cli/ | 目录 | 在盘 | residue | 无动作保留（§4.4 CLI spawn 歧路） | f31 | `packages/cli/package.json:3` |
| 29 | P1-A-067 | A2 | client/ | 目录 | 在盘 | residue | 无动作保留 | f31 | `packages/client/package.json:3` |
| 30 | P1-A-069 | A2 | console/ | 目录 | 在盘 | residue | 无动作保留 | f31 | `packages/console/app/package.json:2` |
| 31 | P1-A-072 | A2 | desktop/ | 目录 | 在盘 | residue | 无动作保留 | f31 | `packages/desktop/package.json:2` |
| 32 | P1-A-073 | A2 | docs/ | 目录 | 在盘 | residue | 无动作保留 | f31 | `packages/docs/README.md:1` |
| 33 | P1-A-075 | A2 | effect-sqlite-node/ | 目录 | 在盘；core 声明依赖、源码无直接 import | residue（声明依赖·非捆绑） | 无动作保留 | f31/f29 | `packages/core/package.json:93`；`p1_probes/a075/**` |
| 34 | P1-A-076 | A2 | enterprise/ | 目录 | 在盘 | residue | 无动作保留 | f31 | `packages/enterprise/package.json:2` |
| 35 | P1-A-077 | A2 | function/ | 目录 | 在盘 | residue | 无动作保留 | f31 | `packages/function/package.json:2` |
| 36 | P1-A-080 | A2 | identity/ | 目录 | 在盘 | residue | 无动作保留（品牌资产·域外） | f31 | `packages/identity/mark-192x192.png:1` |
| 37 | P1-A-090 | A2 | session-ui/ | 目录 | 在盘 | residue | 无动作保留 | f31 | `packages/session-ui/package.json:2` |
| 38 | P1-A-091 | A2 | slack/ | 目录 | 在盘 | residue | 无动作保留 | f31 | `packages/slack/package.json:2` |
| 39 | P1-A-092 | A2 | stats/ | 目录 | 在盘 | residue | 无动作保留 | f31 | `packages/stats/app/package.json:3` |
| 40 | P1-A-093 | A2 | storybook/ | 目录 | 在盘 | residue | 无动作保留 | f31 | `packages/storybook/package.json:3` |
| 41 | **P1-A-094** | A2 | tui/ | 目录 | 在盘；**packages/opencode 直接 import** | residue（**构建输入**） | **判定更正：不可删** | f31（已更正）；构建取证 | `packages/tui/package.json:3`；`packages/opencode/src/cli/...` |
| 42 | P1-A-095 | A2 | ui/ | 目录 | 在盘 | residue | 无动作保留 | f31 | `packages/ui/package.json:2` |
| 43 | P1-A-096 | A2 | web/ | 目录 | 在盘 | residue | 无动作保留 | f31 | `packages/web/package.json:2` |

### 2.2 核侧 K-CUT-2「接入不暴露」（11）

| # | ID | 来源 | 对象 | 类型 | 现状 | 四类 | 处置 | owner / 前置 | 证据 |
|---:|---|---|---|---|---|---|---|---|---|
| 44 | P1-A-097 | A2 | agent.ts（server.agent） | 文件 | 在盘；桥/适配器 0 命中 | residue | 变更档登记（现状不暴露，无动作） | f31/U0；桥路由零命中复核（已 0） | `packages/protocol/src/groups/agent.ts:7` |
| 45 | P1-A-098 | A2 | command.ts（server.command） | 文件 | 在盘；0 命中 | residue | 同上 | f31/U0 | `command.ts:7` |
| 46 | P1-A-099 | A2 | credential.ts（server.credential） | 文件 | 在盘；0 命中 | residue | 同上 | f31/U0 | `credential.ts:6` |
| 47 | P1-A-101 | A2 | fs.ts（server.fs） | 文件 | 在盘；0 命中 | residue | 同上 | f31/U0 | `fs.ts:20` |
| 48 | P1-A-103 | A2 | integration.ts（server.integration） | 文件 | 在盘；0 命中 | residue | 同上 | f31/U0 | `integration.ts:10` |
| 49 | P1-A-104 | A2 | location.ts（server.location） | 文件 | 在盘；0 命中 | residue | 同上 | f31/U0 | `location.ts:29` |
| 50 | P1-A-108 | A2 | project-copy.ts（server.projectCopy） | 文件 | 在盘；0 命中 | residue | 同上 | f31/U0 | `project-copy.ts:23` |
| 51 | P1-A-110 | A2 | pty.ts（server.pty） | 文件 | 在盘；0 命中 | residue | 同上 | f31/U0 | `pty.ts:21` |
| 52 | P1-A-112 | A2 | reference.ts（server.reference） | 文件 | 在盘；0 命中 | residue | 同上 | f31/U0 | `reference.ts:7` |
| 53 | P1-A-114 | A2 | skill.ts（server.skill） | 文件 | 在盘；0 命中 | residue | 同上 | f31/U0 | `skill.ts:7` |
| 54 | P1-A-068 | A2 | codemode/（tool） | 目录 | 在盘；探针 `codemode_hits=0`；**tool/code-mode.ts 仍 import（构建依赖）** | residue（无动作确认） | 变更档登记；**不可删源码** | f31/U0；code-mode 启用时重判 | `p1_probes/a068/a068_probe.json`；`src/tool/code-mode.ts:4` |

### 2.3 渲染侧（13）

| # | ID | 来源 | 对象 | 类型 | 现状 | 四类 | 处置 | owner / 前置 | 证据 |
|---:|---|---|---|---|---|---|---|---|---|
| 55 | P1-B-011 | B2 | `/code`（CodeToolsPage） | 路由 | 在盘·live（`Router.tsx:66`） | **sd** | 独立呈裁（SD-1） | f31→人类；§4.11 + cherry 写面授权 | `Router.tsx:66`；`CodeToolsPage.tsx:36` |
| 56 | P1-B-012 | B2 | `/openclaw`（OpenClawPage） | 路由 | 在盘·live（`Router.tsx:67`） | **sd** | 独立呈裁（SD-1） | 同上 | `Router.tsx:67`；`OpenClawPage.tsx:59` |
| 57 | P1-B-016 | B2 | pages/code | 目录 | 在盘（CodeToolsPage.tsx + __tests__ + index.ts） | **sd** | 独立呈裁（SD-1） | 同上 | `pages/code/` |
| 58 | P1-B-025 | B2 | pages/openclaw | 目录 | 在盘（OpenClawPage.tsx + components + index.ts） | **sd** | 独立呈裁（SD-1） | 同上 | `pages/openclaw/` |
| 59 | P1-B-037 | B2 | code_tools → `/code` | 入口 | 在盘·live（`Sidebar.tsx:145,157`） | **sd** | 独立呈裁（SD-1） | 同上 | `Sidebar.tsx:145,157` |
| 60 | P1-B-039 | B2 | openclaw → `/openclaw` | 入口 | 在盘·live（`Sidebar.tsx:146,159`） | **sd** | 独立呈裁（SD-1） | 同上 | `Sidebar.tsx:146,159` |
| 61 | P1-B-056 | B2 | code（Launchpad） | 入口 | 在盘·live（`LaunchpadPage.tsx:58-61`） | **sd** | 独立呈裁（SD-1） | 同上 | `LaunchpadPage.tsx:57-62` |
| 62 | P1-B-057 | B2 | openclaw（Launchpad） | 入口 | 在盘·live（`LaunchpadPage.tsx:64-67`） | **sd** | 独立呈裁（SD-1） | 同上 | `LaunchpadPage.tsx:63-68` |
| 63 | **P1-B-091** | B2 | CodeTools claude-code 选项 | 入口 | 在盘（`CodeToolsPage.tsx:85`；store `claude-code`；Service 仍含安装/运行逻辑） | **real** | 契约修复（随 code 簇移除，或单独移除选项） | f30/D2（+cherry 授权）；前置：SD-1 或新写面授权 | `CodeToolsPage.tsx:85`；`store/codeTools.ts:54,91`；`CodeToolsService.ts:89-113` |
| 64 | P1-B-082 | B2 | settings/SkillsSettings/（空壳） | 组件 | 在盘·empty（0 文件） | **dup** | 执行批移除（归 C02-007） | C-02；G-f31-1 快照 | `loc_A02_presentation.md:156`；C02-007 |
| 65 | P1-B-086 | B2 | PermissionModeDisplay | 组件 | 在盘·dead（JSX 挂载 0） | residue | 执行批移除 | f30/f26 + cherry 授权；G-f31-1 | `PermissionModeDisplay.tsx:42,84` |
| 66 | P1-B-089 | B2 | EurekaQuickStartButton | 组件 | 在盘·dead stub（JSX 挂载 0） | residue | 执行批移除 | f26/f25（U3d）+ G-f31-1/3 | `EurekaQuickStartButton.tsx:2,14`；`TabContainer.tsx:367` |
| 67 | P1-B-098 | B2 | UpdateAppButton | 组件 | 在盘·dead（JSX 挂载 0） | residue | 执行批移除 | f30（C-U）+ cherry 授权；G-f31-1 | `UpdateAppButton.tsx:10,53`；`p1_probes/b098/**` |

---

## 三、统计

### 3.1 四类归属

| 类 | 数 | ID |
|---|---:|---|
| **真问题（产品/契约/安全/阻塞）** | **1** | P1-B-091（CLAUD 铲除残留·契约一致性） |
| **测试器械/历史残留** | **56** | K-CUT-1 40 + K-CUT-2 11 + 渲染死代码/退役 3（B-086/089/098）+ 构建输入 2（A-065/A-094，已标"不可删"） |
| **重复/过期** | **2** | P1-A-020（REF:C02-002）、P1-B-082（REF:A-02/DEV-02 / C02-007） |
| **需设计裁决** | **8** | code 簇 4（B-011/016/037/056）+ openclaw 簇 4（B-012/025/039/057） |
| **合计** | **67** | 核 54 + 渲 13 |

> 细分：K-CUT-1 = 43（含 A-020 重复 1、构建输入 2）；K-CUT-2 = 11（无动作确认）；渲染 = 13（SD 8 / 真问题 1 / 重复 1 / 死代码 3）。

### 3.2 处置与执行状态

| 处置 | 数 | 说明 |
|---|---:|---|
| **无动作保留（域外/无动作确认）** | **51** | 核 K-CUT-1 非构建非重复 40 + K-CUT-2 11；不改源码（§4.2） |
| **判定更正（文档；对象不动）** | **2** | A-065(app) / A-094(tui)：由"可切"更正为"构建输入·不可删" |
| **执行批移除** | **5** | A-020、B-082（归 C-02）+ B-086、B-089、B-098（组件移除） |
| **契约/残留修复** | **1** | B-091（claude-code 选项） |
| **独立呈裁** | **8** | code/openclaw 簇 → `second_decision_f31.md` |
| **合计** | **67** | — |

### 3.3 已修 / 待修 / 呈裁 / 未决

| 项 | 数 | 明细 |
|---|---:|---|
| **已修（对象实体）** | **0** | 67 项均在核零改动基线 / cherry 未授权写面；f31 无物理写权——**不伪造已修** |
| **已更正（判定/文档）** | **3** | A-065、A-094 构建输入误标 + B-098 §6.3 陈旧状态（见 §五） |
| **待修（执行批 + 授权）** | **6** | A-020/B-082（C-02）、B-086/B-089/B-098（组件）、B-091（契约） |
| **独立呈裁** | **8** | SD-1（code/openclaw） |
| **未决** | **0** | 67/67 有归属 |

---

## 四、关键发现（调查结论）

### 4.1 P1「可切」是**分发口径**，不是**可删授权**（2 项须更正）

- **运行时形态**：`kernel_guardian.py` 的 `DEFAULT_KERNEL_BIN = opencode/packages/opencode/dist/opencode-windows-x64/bin/opencode.exe`（已验证二进制存在）⇒ eureka 跑的是**编译二进制**，源码树只是构建输入。
- **A-065(app)**：`packages/opencode/script/build.ts` 的 `createEmbeddedWebUIBundle()` 把 `packages/app` 的 Web UI **嵌入二进制**（仅 `--skip-embed-web-ui` 可跳过）⇒ app 是活动构建输入；"不单独分发源码"成立，但**不可从构建移除**。
- **A-094(tui)**：`packages/opencode/package.json` 依赖 `@opencode-ai/tui`，且 `src/cli/**`、`src/config/tui*.ts`、`src/util/{error,locale,record}.ts` 直接 import ⇒ tui 是硬构建依赖。
- **A-068(codemode)**：`packages/opencode/src/tool/code-mode.ts:4` 直接 `import ... from "@opencode-ai/codemode"`；K-CUT-2「接入不暴露」成立（探针 0 命中），但**不可删源码**。
- **结论**：这些是**域外构建输入/无动作确认**，**非 eureka 产品缺陷**；但 P1 的"可切"标签若被读成"可删/可从构建剔除"，会破坏内核构建——已在本文更正口径，并建议分发打包（C02-058）时按"源码只作构建输入、运行时用二进制"对账。

### 4.2 B-091 是唯一的**真问题（契约一致性）**

- `AGENTS §4.2` 人类终裁要求 claudecode **彻底铲除**；但 `CodeToolsService.ts` 仍保留 `@anthropic-ai/claude-code` 的安装/运行分支（`claude-code` 选项、`getClaudeCodeCommand` 等），`CodeToolsPage.tsx:85` 仍暴露该选项。
- 这不是"历史残留（无害）"：它是**可被用户选中的外部 agent CLI 入口**，与"核为唯一 agent runtime / Madoka 治理"及 claudecode 铲除裁决冲突。
- **约束**：`AGENTS §4.2` 明令 **禁止触碰 `CodeToolsService.ts run()`（L950 起 spawn 路径）** ⇒ 修复只能在渲染/选项层（移除选项），或随 code 簇整体移除。B-091 与 SD-1 强耦合。
- **owner**：f30/D2（CLAUD 族）+ cherry 写面授权；若 SD-1 选"移除 code 簇"，B-091 自动消解。

### 4.3 B-098 陈旧状态（文档纠正）

- `product_P1_summary.md §6.3` 仍记 `P1-B-098 = 当前不可判定`；但 §五（2026-10-21 探针已执行）与 §2.2（组件移除 4）已判为**可切（组件移除）**。
- 本批以新卷为准，并在 `product_P1_summary.md` append v1.4 登记该陈旧点（不改 §三 机器可解析列，保 `assert_p1c.py` 兼容）。

### 4.4 code/openclaw 两簇 = **架构级取舍**（独立呈裁）

- 二者是 **Cherry 上游遗留的"外部 agent 形态"**：`/code`（CodeTools，外部 CLI：claude-code/codex 等 + bun 安装 + 终端）与 `/openclaw`（第三方 gateway：`docs.openclaw.ai`、gateway start/stop）。
- 与 `AGENTS §4.4`（CLI spawn = 已知歧路）、`§4.2`（claudecode 铲除）、`§5.4`（Madoka = eureka 差异总和）、"核为唯一 agent runtime" 冲突。
- 属 `AGENTS §4.11` 奠基性/不可逆取舍，**不能静默机械修复** → `second_decision_f31.md`（SD-1）。

---

## 五、已更正项（文档/判定，含证据）

| # | 项 | 更正前 | 更正后 | 证据 |
|---:|---|---|---|---|
| C1 | P1-A-065（app） | 「可切 K-CUT-1」 | 「域外构建输入；"可切"仅=不单独分发源码，**不可从构建移除**」 | `build.ts:26-50`；二进制在盘 |
| C2 | P1-A-094（tui） | 「可切 K-CUT-1」 | 「硬构建依赖；**不可删**」 | `packages/opencode/package.json`；多处 import |
| C3 | P1-B-098（§6.3 陈旧） | 「当前不可判定」 | 「可切（组件移除）」（以 §五/§2.2 为准；§6.3 旧值为探针前时点） | `p1_probes/result.md`；§五 |

> 更正落点：本册（权威）+ `product_P1_summary.md §十 append v1.4`（原文保真，不改 §三 机器列）。**不修改任何被测对象**。

---

## 六、器械自检 + 红先证（通道 A 静态）

### 6.1 器械自检（观测动作发生性）

| # | 观测动作 | 取法 | 实测回显 |
|---|---|---|---|
| S1 | 67 项确被解析且唯一 | 脚本 `check_items` | 67 行；ID 唯一 |
| S2 | 四类计数确被复算 | 同上 | real 1 / residue 56 / dup 2 / sd 8 |
| S3 | 对象存在性确被逐项核验 | `os.path` + needle | 67/67 在盘（`missing=[]`） |
| S4 | 死代码挂载确被扫描 | `<Name` / import 扫描 | B-086/089/098 = 0/0/0 |
| S5 | 构建输入证据确被读取 | `build.ts` + `package.json` | app_embedded=true / tui_dep=true / codemode_dep=true |

> 全部成立 → 本批结论不是"观测未发生"。

### 6.2 红先证（两跑制；4 反事实 ≥3）

| 跑次 | 反事实动作 | 期望 | 实测 |
|---|---|---|---|
| RED-1 | 删一项 → 计数断言 | `AssertionError` | PASS |
| RED-2 | A-020 改成 `real` → 类别计数断言 | `AssertionError` | PASS |
| RED-3 | B-011 needle 改不存在串 → 存在性断言 | `AssertionError` | PASS |
| RED-4 | A-015 路径改不存在 → 存在性断言 | `AssertionError` | PASS |
| GREEN | 原件全量（5 检查） | 全 PASS / exit 0 | PASS（1.59s） |

> 判据非恒真；GREEN 正向全过。**脚本本身不作产品红/绿**——只证"67 项是什么"。

### 6.3 复算命令（固化）

```powershell
# GREEN（5 检查；经 F40 唯一入口）
python test_reports\_harness\test_entry_adapter.py --script test_reports\f31\w3g\verify_triage.py --script-arg=--green --case-timeout-s 60 --whole-timeout-s 120 --evidence-dir test_reports\f31\w3g\runs\green

# RED（4 反事实）
python test_reports\_harness\test_entry_adapter.py --script test_reports\f31\w3g\verify_triage.py --script-arg=--red --case-timeout-s 60 --whole-timeout-s 120 --evidence-dir test_reports\f31\w3g\runs\red
```

### 6.4 机器可读计数块

```
<!-- W3G-MACHINE-BLOCK
TOTAL=67
CLASS_REAL=1
CLASS_RESIDUE=56
CLASS_DUP=2
CLASS_SD=8
SIDE_KERNEL=54
SIDE_RENDERER=13
ALL_EXIST=true
MISSING=0
DEAD_CODE_MOUNTS=0
BUILD_INPUT_APP=true
BUILD_INPUT_TUI=true
BUILD_INPUT_CODEMODE_DEP=true
FIXED_OBJECT=0
CORRECTED_DOC=3
PENDING_EXEC=6
SD_ITEMS=8
UNDECIDED=0
GREEN_WALL_S=1.59
RED_WALL_S=0.56
END-W3G-MACHINE-BLOCK -->
```

---

## 七、未闭合项与接续

| # | 未闭合项 | 性质 | 接续入口 |
|---|---|---|---|
| W1 | 67 项「可切」均为候选，非执行授权 | 判定边界 | 执行批另立 + 逐项 G-f31-1/2/4 + 快照 |
| W2 | 5 项执行批移除未执行（A-020/B-082/B-086/B-089/B-098） | 未执行 | C-02（A-020/B-082）+ f30/f26 组件移除（086/089/098）；前置 = cherry 授权 + 快照 |
| W3 | B-091 契约残留未修 | 未执行 | SD-1 裁决（移除 code 簇）或单独移除选项（需授权） |
| W4 | 8 项 code/openclaw 待人类裁决 | 呈裁 | `second_decision_f31.md`（SD-1）；§4.11 |
| W5 | 分发打包形态未静态核验（U4 承） | 口径风险 | C02-058；按"源码=构建输入 / 运行时=二进制"对账 |
| W6 | `tasks.md` 台账 `task_id` 回填 | 流程项 | 由拉起方从 task 工具结果逐字捕获回填 |

---

## 八、写面核验

- **本叶实际写入**：`.trae/specs/f31-architecture-audit/ledger/w3g_p1_67_triage.md`、`.trae/specs/f31-architecture-audit/ledger/second_decision_f31.md`、`test_reports/f31/w3g/{verify_triage.py,counts.json,existence.json,runs/**}`、f31 四锚 append、`product_P1_summary.md §十 append`。
- **未写**：`current-note.md`、`DECISION_SHEET.md`、`public/**`、`opencode/**`、`cherry-studio-v1.9/**`、`modules/**`、rules、根 `AGENTS.md`、其它支线文件。
- **未执行**：任何删除/移动/覆盖 67 项对象；未启实例；未碰核/桥；未跑 live。
- **声明**：本册**不宣称**任何支线/S5 闭合；**接受≠闭合**；对象实体修复 = 0（**不伪造已修**）。
