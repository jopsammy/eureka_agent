# f31 · F31-REM 剩余项复算与处置（执行叶交付件）

> **锚位**：f31 追加批 **F31-REM（架构审计执行叶）** 交付件——消费 `ledger/w3g_p1_67_triage.md`、`ledger/f31_a_removal_brief.md`、`ledger/second_decision_f31.md`、`s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2}.md` f31 P1 67 段。
> **性质**：**静态复算 + 处置登记 + 二次裁决草案索引**。**不宣称** f31 / CP6 / P1 67 整体闭合；**接受 ≠ 闭合**。
> **时间**：2026-11-08（本地 09:26 +08:00）。执行者：F31-REM 执行叶。
> **写面（实际）**：`.trae/specs/f31-architecture-audit/ledger/f31_rem_brief.md`（本件）、`ledger/second_decision_f31_rem.md`（SD-2 草案）、`tasks.md`/`note.md`/`checklist.md`（append）、`test_reports/f31/f31rem/**`（证据）。
> **未写**：`public/**`、`current-note.md`、`DECISION_SHEET.md`、rules、根 `AGENTS.md`、`opencode/**`、`CodeToolsService.ts` `run()`、其他支线文件；**未启 dev / 未跑 live / 未碰核 4096 / 桥 8770 / 23333**。
> **纪律**：凡正式测试/typecheck 必须经 F40 唯一入口（`test_reports/_harness/test_entry_adapter.py`）；本批仅静态只读核验。**未按名杀进程**。

---

## 〇、三段交接（rules-5 §二）

| 段 | 内容 |
|---|---|
| (1) 工程过程 | 逐份读四锚原文（spec/topology/tasks/checklist）+ note + `w3g_p1_67_triage.md` + `f31_a_removal_brief.md` + `second_decision_f31.md` + `DECISION_ALIGNMENT.md`/`S5_REPLAN_v2.md` f31 P1 67 段 → 以 W3-G 67 行为基、以 F31-A 删除/修改记录为消解凭据 → 只读复核当前盘面（grep/Test-Path/Get-FileHash）→ 复算 67 − 8 = 59 → 逐项分类与处置 → 评估「可就地机械修复」候选（结论 0）→ 写 SD-2 草案 → 经 F40 跑 GREEN/RED 两跑 → 落本件 + append 三锚/note。 |
| (2) 交接状态 | **复算与处置登记 = 已完成（叶级）**；**未越级宣称闭合**。**已消解 8**（SD-1=A 执行）；**剩余 59**（真问题 1 / 历史残留 56 / 重复过期 2 / 需架构裁决 0〔原 67 内〕）。**已就地修复 = 0**（受写面/破坏性闸门/跨支线限制，逐候选已登记理由）。**条件升 R = 已触发（SD-2）**。 |
| (3) 最终结果 | `verify_rem.py` 经 F40：GREEN 6/6 PASS（1.071s）、RED 4/4 反事实捕获（0.542s）；`counts.json` 固化 59 / 1 / 56 / 2。证据 = `test_reports/f31/f31rem/**`。**CP6 材料缺口已列（§六）**，**未闭合**。 |

---

## 一、复算口径与结果

### 1.1 口径

- **基**：`w3g_p1_67_triage.md` 的 67 项（67/67 在盘、ID 唯一、四类 = 1/56/2/8）。
- **消解凭据**：人类二次裁决 SD-1 = **A（移除 code/openclaw 两簇）**（`second_decision_f31.md`；F31-A 执行）。
- **消解范围**：原「需设计裁决 8 项」= code 簇 4（B-011/016/037/056）+ openclaw 簇 4（B-012/025/039/057）。F31-A 已删路由 + 页面目录 + 侧栏/启动台入口，**当前 0 可达**。
- **口径纠正（承 W3-G）**：P1「可切」= 分发口径，**≠ 可删**；核侧 54 项仍在 `opencode/**` 零改动基线内，**不因「可切」被删**。

### 1.2 结果（67 → 8 → 59）

| 项 | 数 | 说明 |
|---|---:|---|
| 原 67 项 | 67 | W3-G 四类：真问题 1 / 历史残留 56 / 重复过期 2 / 需设计裁决 8 |
| 已消解 | **8** | SD-1=A 移除两簇（B-011/012/016/025/037/039/056/057）；证据见 §二 |
| **当前剩余** | **59** | = 54 核侧 + 5 渲染侧 |
| 剩余四类 | **1 / 56 / 2 / 0** | 真问题 1（B-091 残余）/ 历史残留 56 / 重复过期 2（A-020、B-082）/ 需设计裁决 0（原 67 内） |

> **按任务口径映射（真问题 / 历史残留 / 已消解 / 需架构裁决）**：真问题 **1**（B-091 残余）/ 历史残留 **56**（其中「重复过期 2」= A-020、B-082，W3-G 单列子类）/ 已消解 **8**（SD-1=A）/ 需架构裁决 **0**（原 67 内）；另 **SD-2** 覆盖新增残余孤儿面（不计入 67）。
>
> **为什么是 59 而不是 57/58**：B-091 只**部分消解**——`CodeToolsPage`（唯一暴露 claude-code 选项的 UI）+ `store/codeTools.ts` 的 `claude-code` 键已被 F31-A 移除，但 `src/main/services/CodeToolsService.ts` 仍含 `@anthropic-ai/claude-code` 安装/运行分支（41 处 `claude` 命中；`run()` L950 永久禁触），**契约一致性残余仍在**。A-020 复核确认仍在盘（`opencode/dist_backup_20260925/edit.ts.debugstub.bak`，678 行），故仍计入剩余。

---

## 二、已消解 8 项（SD-1=A 执行；证据）

| ID | 对象 | 当前证据 | 状态 |
|---|---|---|---|
| P1-B-011 | `/code` 路由 | `Router.tsx` 对 `/code`/`pages/code` 命中 0 | **已消解** |
| P1-B-012 | `/openclaw` 路由 | `Router.tsx` 对 `/openclaw`/`pages/openclaw` 命中 0 | **已消解** |
| P1-B-016 | `pages/code/**` | `Test-Path` = False | **已消解（对象删除）** |
| P1-B-025 | `pages/openclaw/**` | `Test-Path` = False | **已消解（对象删除）** |
| P1-B-037 | Sidebar `code_tools` | 命中 0 | **已消解** |
| P1-B-039 | Sidebar `openclaw` | 命中 0 | **已消解** |
| P1-B-056 | Launchpad code 卡片 | 命中 0 | **已消解** |
| P1-B-057 | Launchpad openclaw 卡片 | 命中 0 | **已消解** |

> 证据源：`test_reports/f31/f31a_removal/{verify_grep.txt,verify_residual.txt,summary.json}` + 快照 `test_reports/f31/snapshots/20261108_code_openclaw/SHA256_MANIFEST.json`；本批复核见 `test_reports/f31/f31rem/state_checks.txt §一`。

---

## 三、剩余项总表（59）

> 列义：**类别** = 真问题 `real` / 历史残留 `residue` / 重复过期 `dup` / 需架构裁决 `sd`；**处置** = 就地修 / 保留登记 / 条件升 R。

### 3.1 核侧 K-CUT-1「分发不携带」（43）

| ID | 对象（相对 `opencode/`） | 类别 | 现状证据 | 处置 |
|---|---|---|---|---|
| P1-A-015 | `artifacts/` | residue | 在盘（演示产物） | 保留登记（域外） |
| P1-A-020 | `dist_backup_20260925/` | **dup** | 在盘；`edit.ts.debugstub.bak` 678 行（现行 `edit.ts` 208 行） | **保留登记**（执行批归 C-02；触 `opencode/**` 禁写，需授权） |
| P1-A-033 | `README.ar.md` | residue | 在盘 | 保留登记（域外文档） |
| P1-A-034 | `README.bn.md` | residue | 在盘 | 保留登记 |
| P1-A-035 | `README.br.md` | residue | 在盘 | 保留登记 |
| P1-A-036 | `README.bs.md` | residue | 在盘 | 保留登记 |
| P1-A-037 | `README.da.md` | residue | 在盘 | 保留登记 |
| P1-A-038 | `README.de.md` | residue | 在盘 | 保留登记 |
| P1-A-039 | `README.es.md` | residue | 在盘 | 保留登记 |
| P1-A-040 | `README.fr.md` | residue | 在盘 | 保留登记 |
| P1-A-041 | `README.gr.md` | residue | 在盘 | 保留登记 |
| P1-A-042 | `README.it.md` | residue | 在盘 | 保留登记 |
| P1-A-043 | `README.ja.md` | residue | 在盘 | 保留登记 |
| P1-A-044 | `README.ko.md` | residue | 在盘 | 保留登记 |
| P1-A-045 | `README.md` | residue | 在盘 | 保留登记 |
| P1-A-046 | `README.no.md` | residue | 在盘 | 保留登记 |
| P1-A-047 | `README.pl.md` | residue | 在盘 | 保留登记 |
| P1-A-048 | `README.ru.md` | residue | 在盘 | 保留登记 |
| P1-A-049 | `README.th.md` | residue | 在盘 | 保留登记 |
| P1-A-050 | `README.tr.md` | residue | 在盘 | 保留登记 |
| P1-A-051 | `README.uk.md` | residue | 在盘 | 保留登记 |
| P1-A-052 | `README.vi.md` | residue | 在盘 | 保留登记 |
| P1-A-053 | `README.zh.md` | residue | 在盘 | 保留登记 |
| P1-A-054 | `README.zht.md` | residue | 在盘 | 保留登记 |
| P1-A-055 | `screenshot-uk.png` | residue | 在盘 | 保留登记 |
| P1-A-057 | `sdks/` | residue | 在盘 | 保留登记（域外 SDK） |
| P1-A-065 | `packages/app` | residue | 在盘；`build.ts` 嵌入 Web UI | 保留登记（**活动构建输入·不可删**） |
| P1-A-066 | `packages/cli` | residue | 在盘 | 保留登记（§4.4 CLI spawn 歧路；不改源码） |
| P1-A-067 | `packages/client` | residue | 在盘 | 保留登记 |
| P1-A-069 | `packages/console` | residue | 在盘 | 保留登记 |
| P1-A-072 | `packages/desktop` | residue | 在盘 | 保留登记 |
| P1-A-073 | `packages/docs` | residue | 在盘 | 保留登记 |
| P1-A-075 | `packages/effect-sqlite-node` | residue | 在盘；core 声明依赖 | 保留登记 |
| P1-A-076 | `packages/enterprise` | residue | 在盘 | 保留登记 |
| P1-A-077 | `packages/function` | residue | 在盘 | 保留登记 |
| P1-A-080 | `packages/identity` | residue | 在盘 | 保留登记（品牌域外） |
| P1-A-090 | `packages/session-ui` | residue | 在盘 | 保留登记 |
| P1-A-091 | `packages/slack` | residue | 在盘 | 保留登记 |
| P1-A-092 | `packages/stats` | residue | 在盘 | 保留登记 |
| P1-A-093 | `packages/storybook` | residue | 在盘 | 保留登记 |
| P1-A-094 | `packages/tui` | residue | 在盘；`packages/opencode` 直接 import | 保留登记（**硬构建依赖·不可删**） |
| P1-A-095 | `packages/ui` | residue | 在盘 | 保留登记 |
| P1-A-096 | `packages/web` | residue | 在盘 | 保留登记 |

### 3.2 核侧 K-CUT-2「接入不暴露」（11）

| ID | 对象（相对 `opencode/`） | 类别 | 现状证据 | 处置 |
|---|---|---|---|---|
| P1-A-097 | `packages/protocol/src/groups/agent.ts` | residue | 在盘；桥/适配器 0 命中 | 保留登记（无动作确认） |
| P1-A-098 | `.../command.ts` | residue | 在盘；0 命中 | 保留登记 |
| P1-A-099 | `.../credential.ts` | residue | 在盘；0 命中 | 保留登记 |
| P1-A-101 | `.../fs.ts` | residue | 在盘；0 命中 | 保留登记 |
| P1-A-103 | `.../integration.ts` | residue | 在盘；0 命中 | 保留登记 |
| P1-A-104 | `.../location.ts` | residue | 在盘；0 命中 | 保留登记 |
| P1-A-108 | `.../project-copy.ts` | residue | 在盘；0 命中 | 保留登记 |
| P1-A-110 | `.../pty.ts` | residue | 在盘；0 命中 | 保留登记 |
| P1-A-112 | `.../reference.ts` | residue | 在盘；0 命中 | 保留登记 |
| P1-A-114 | `.../skill.ts` | residue | 在盘；0 命中 | 保留登记 |
| P1-A-068 | `packages/codemode/` | residue | 在盘；探针 0 命中；`tool/code-mode.ts` 仍 import | 保留登记（**不可删源码**） |

### 3.3 渲染侧（5）

| ID | 对象 | 类别 | 现状证据 | 处置 |
|---|---|---|---|---|
| **P1-B-091** | claude-code 契约残留 | **real** | UI 已消解（`pages/code` 不存在）；`CodeToolsService.ts` 仍含 claude 分支（41 命中）+ `run()` L950 | **保留登记 + 条件升 R（SD-2）**；`run()` 永久禁触，不得就地修 |
| P1-B-082 | `pages/settings/SkillsSettings/` 空壳 | **dup** | 目录在盘，递归文件数 0；grep `SkillsSettings` = 0 | **保留登记**（执行批归 C02-007；删除须 G-f31-1 + 写面授权） |
| P1-B-086 | `PermissionModeDisplay.tsx` | residue | 在盘；JSX/import 挂载 0 | **保留登记**（执行批；owner f30/f26 + G-f31-1 + 写面授权） |
| P1-B-089 | `EurekaQuickStartButton.tsx` | residue | 在盘（`MadokaSwitch` 再导出 stub）；挂载 0 | **保留登记**（owner f25/f26 + G-f31-1） |
| P1-B-098 | `UpdateAppButton.tsx` | residue | 在盘；挂载 0 | **保留登记**（owner f30 + G-f31-1） |

---

## 四、已就地修复清单 = **0**（不伪造）

> 逐候选评估结论：**剩余 59 项均不满足「明确、低风险、有写面授权、非破坏性」四条件**；按「拿不准是否越界 → 不修，登记」处置。

| 候选 | 是否可就地修 | 理由 |
|---|---|---|
| 核侧 54（含 A-020） | **否** | `opencode/**` §4.2 基线零改动；本任务明确禁写。A-020 删除属 `opencode/**` 破坏性操作，交 C-02 + 授权。 |
| B-082 空壳目录 | **否** | 删除属破坏性动作，须 **G-f31-1（人类逐项选择题）** + cherry 写面授权；本叶无该授权。 |
| B-086 / B-089 / B-098 死组件 | **否** | 均不在 `cherry-write-surface.md` 逐文件列名内；owner 属 f30/f26/f25；删除须跨支线协调（G-f31-3）+ G-f31-1。 |
| 死映射/死类型（R5–R7） | **否** | `config/sidebar.ts`、`types/index.ts`、`i18n/label.ts`、`store/migrate.ts`、`NavigateTool.tsx`、`SVGIcon.tsx`、`SidebarIconsManager.tsx`、`TabContainer.tsx` 均**未在 cherry 写面列名**（`TabContainer` 归 f25 区段、`Sidebar` 仅 :74 归 f26）；跨支线活动面，不得外推。 |
| B-091 主进程残留 | **否** | `CodeToolsService.ts` 非渲染写面；`run()`（L950）**永久禁触**；属契约级取舍 → SD-2。 |
| 孤儿服务 R1–R4（CodeToolsService/OpenClawService/store/useCodeTools） | **否** | 主进程 + 渲染跨面；删除/退役影响预加载 IPC 暴露面与供应链安全，属架构取舍 → SD-2。 |

**产品文件改动 = 0；改前/改后指纹同一**（基线指纹见 `test_reports/f31/f31rem/state_checks.txt §四`）。**无代码变更 → 无 rules-6 变更档需求**（本批只写锚点/证据文档）。

---

## 五、保留 / 升 R 清单

### 5.1 保留登记（58 项）

- **核侧 53**（K-CUT-1 非重复 42 + K-CUT-2 11）：保留现状，**无动作**（域外文档/构建输入/无暴露端点）。
- **执行批待授权 5**：A-020（opencode 备份目录）、B-082（空壳目录）、B-086/B-089/B-098（死组件）——逐项需 **G-f31-1 + 写面授权 + 跨支线协调**。
- 合计 **58 项保留登记**；**B-091 = 1 项升 R**（见 §5.2），59 = 58 + 1。

### 5.2 条件升 R（已触发）→ `ledger/second_decision_f31_rem.md`（SD-2）

触发依据：`DECISION_ALIGNMENT.md §六` ——「f31 P1 67 的调查发现架构/契约级取舍（如 code/openclaw 两簇 8 项）且不能就地机械修复」→ 升 R。SD-1 已处理两簇**可达入口**；SD-2 处理**残留孤儿面**（入口已删，服务/IPC/状态/死映射仍在）。

覆盖对象：
1. **B-091 契约残余**：`CodeToolsService.ts` claude-code 安装/运行分支（`run()` 禁触）。
2. **R1** `CodeToolsService`（1332 行，孤儿）、**R2** `OpenClawService`（974 行）+ 12 个 IPC handler、**R3** `store/openclaw.ts`、**R4** `store/codeTools.ts` + `hooks/useCodeTools.ts`。
3. **R5–R7** 死映射/死类型（config/sidebar、types、i18n/label、TabContainer、SidebarIconsManager、migrate、NavigateTool、SVGIcon）。
4. **preload 暴露面**：`preload/index.ts` OpenClaw 18 / CodeTools 8 命中；renderer 调用 0（当前不可达但通道仍开）。

---

## 六、CP6 材料缺口

> 依据：`s5-finalization/checklist.md` C12 行——「落位审计报告 + 清理清单闭合；**f31 执行残余（P1 67 项）不并入审计闭合，须在 CP6 前关闭或人类显式接受**」；CP6 行——「C1–C12 + C2b + C8 + CP6b；剩余 = 人类集中裁决/签收 + F24-β + GN-004 T3 + 人类活测/新问题回归 + V6」。

| # | CP6 前缺口 | 当前状态 | 需谁 | 前置 |
|---|---|---|---|---|
| G1 | 剩余 59 项「关闭或显式接受」 | **未闭合**（8 已消解） | 人类 | 本件 §三/§五；可批量接受核侧 53、逐项处置执行批 5、SD-2 裁 1 |
| G2 | 核侧 53 项无动作接受 | 待显式接受 | 人类 | 口径：「源码=构建输入 / 运行时=二进制」；A-065/A-094 不可删 |
| G3 | 执行批 5（A-020/B-082/B-086/B-089/B-098） | 未执行 | f31 + 人类授权 | G-f31-1 快照 + cherry/opencode 写面授权 + G-f31-3 跨线（f30/f26/f25） |
| G4 | B-091 契约残余 | 未裁 | 人类（SD-2） | `second_decision_f31_rem.md` |
| G5 | R1–R8 孤儿服务/死映射 | 未裁 | 人类（SD-2） | 同上 |
| G6 | CP6b / F37-SYS、C1–C12 其余、V6、F24-β、GN-004 T3 | **非 f31 面** | 各 owner | 不在本件处置 |

> **结论**：CP6 的 f31 材料缺口 = **G1–G5**（f31 可直接推进 = 写 SD-2 + 执行批授权；不可自行闭合 = G1/G2 需人类显式接受）。G6 不归 f31。

---

## 七、F40 证据与复算

### 7.1 唯一入口执行（已跑）

```powershell
# GREEN（6 检查）
python test_reports\_harness\test_entry_adapter.py --script test_reports\f31\f31rem\verify_rem.py --script-arg=--green --script-arg=--emit-json --case-timeout-s 60 --whole-timeout-s 120 --stall-s 30 --evidence-dir test_reports\f31\f31rem\runs\green

# RED（4 反事实，期望 AssertionError）
python test_reports\_harness\test_entry_adapter.py --script test_reports\f31\f31rem\verify_rem.py --script-arg=--red --case-timeout-s 60 --whole-timeout-s 120 --stall-s 30 --evidence-dir test_reports\f31\f31rem\runs\red
```

| 跑次 | 结果 | wall | 证据 |
|---|---|---|---|
| GREEN | **PASS**（6/6） | 1.071s | `test_reports/f31/f31rem/runs/green/**` |
| RED | **PASS**（4/4 反事实捕获） | 0.542s | `test_reports/f31/f31rem/runs/red/**` |

### 7.2 证据索引

| 内容 | 路径 |
|---|---|
| 复算器 | `test_reports/f31/f31rem/verify_rem.py` |
| 机器可读计数 | `test_reports/f31/f31rem/counts.json`（resolved 8 / remaining 59 / 1-56-2） |
| 只读状态取证 + 基线指纹 | `test_reports/f31/f31rem/state_checks.txt` |
| F40 GREEN 证据 | `test_reports/f31/f31rem/runs/green/**`（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans） |
| F40 RED 证据 | `test_reports/f31/f31rem/runs/red/**` |
| 本件 | `.trae/specs/f31-architecture-audit/ledger/f31_rem_brief.md` |
| SD-2 草案 | `.trae/specs/f31-architecture-audit/ledger/second_decision_f31_rem.md` |

> 器械自检：GREEN/RED 均真实 spawn（`cmd.json` 有 argv、`stdout.log` 有 CHECK 行、`progress.txt` 有 PROGRESS）；orphans = 0；无可见窗（适配器默认 `CREATE_NO_WINDOW`）；无 >5min 轮次。

---

## 八、未闭合项 / 接续

| # | 未闭合项 | 性质 | 接续入口 |
|---|---|---|---|
| U1 | 剩余 59 项未「关闭或人类显式接受」 | CP6 前置 | 本件 §三/§五；呈人类批量接受 |
| U2 | 执行批 5 项未执行 | 执行态 | G-f31-1 快照 + 授权；A-020（opencode）/ B-082·086·089·098（cherry） |
| U3 | B-091 残余 + R1–R8 孤儿面 | 架构/契约裁 | `second_decision_f31_rem.md`（SD-2） |
| U4 | 台账 task_id（W3-G / F31-A / F31-REM） | 流程 | 由拉起方从 task 工具结果逐字回填 |
| U5 | `spec.md`/`topology.md` 本批未 append | 写面边界 | 本批写面仅列 `ledger/tasks/note/checklist`；如四锚需同步，由主线程另行授权 |

---

## 九、不宣称

- **不宣称** f31 闭合；**不宣称** CP6 闭合；**不宣称** P1 67 整体闭合。
- **已修对象实体 = 0**（不伪造）；**已消解 8** 仅指 SD-1=A 移除两簇入口。
- 本批未启 dev、未跑 live、未跑 electron-vite 全量 build；仅静态只读核验 + F40 静态两跑。
- **接受 ≠ 闭合；暂缓 ≠ 拒绝；条件通过 ≠ 终态**。
