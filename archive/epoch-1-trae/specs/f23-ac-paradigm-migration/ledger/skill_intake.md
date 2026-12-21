---
timestamp: "2026-10-16"
wp: "f23-ac-paradigm-migration / B0 前置批 / S-00"
submission: "skill intake（清点 / 分类 / 退役核查）"
write_face: "本文件（唯一写入面）"
evidence_face: "d:/eureka_agent/.opencode/skills/（全程只读）"
status: "已闭合"
counts: { total: 29, ac: 18, ac_s_matrix: 11, ac_methodology: 7, non_ac: 11, retired_hits: 0 }
---

# f23 · S-00 skill intake（清点 / 分类 / 退役核查）

> **头注**：清点日期 = **2026-10-16**；方法 = **目录枚举（`Get-ChildItem -Force` 全量）+ 29×`SKILL.md` frontmatter 阅读（`name` / `description`）+ 全树文件名/内容检索**；计数总计 = **AC=18 / 非AC=11 / 退役命中=0**（总计 29，与规划期计数 29 一致，差异 = 0）。
> **执行**：f23 S-00 WP（B0 前置批）；task_id 由主线按 rules-7 回填 tasks.md 台账（L3-S-00）。
> **约束遵守**：`.opencode/skills/**` 全程只读（零修改/删除/覆盖）；本文件为唯一写入面（s0401 归类 = 工程交接锚点 → 放行；非核心资产、非破坏性动作）。

## 〇、三段交接（rules-5）

| 段 | 内容 |
|----|------|
| (1) 工程过程 | ① 全量目录枚举：29 条目 = 29 目录 + 0 顶层散件文件（`-Force`）；② 29/29 目录含 `SKILL.md`；frontmatter 全量提取（58 行 = 29×2：name + description）；③ 全树 137 文件文件名扫描 + 安全判别/退役词面内容检索；④ 与规划计数对账（实测 29 vs 规划 29，差异 = 0） |
| (2) 交接状态 | **已闭合**（本 WP：29 行分类 + 退役核查结论齐备；复算命令见 §五，供主线核对；若复算不符即回退本 WP）。未闭合项：无 |
| (3) 最终结果 | AC=18（s 矩阵 11 + 方法论 7）/ 非AC=11 / 退役命中=0；明细 = §二（29 行）/ §三（退役结论）/ §四（外源清单，供 D7） |

## 一、全量清点

- **实测目录计数 = 29**（规划期计数 = 29 → **一致，无不足/超出，差异 = 0**）。
- 枚举口径：`d:\eureka_agent\.opencode\skills\` 全量条目（含隐藏，`-Force`）：**Dirs=29 / 顶层文件=0 / TotalEntries=29**。
- 29/29 目录均含 `SKILL.md`（逐一存在性核验）；全树文件总数 = **137**（含 `references/`、`scripts/`、`evals/` 等子目录内容）。
- 完整目录清单 = **§二 分类表 29 行**（与实测枚举一一对应）。

## 二、分类（29 行，每目录一行）

### 2.1 AC 组件 · s 矩阵（11）

| # | 目录 | 分类 | 判定依据（一句话） |
|---|------|------|--------------------|
| 1 | `s0101-requirement-closure-structuring` | AC · s矩阵 | s 编号组件（S0 需求收束），属 AC v6 阶段→Skill 映射在册项（对齐 rules-1）。 |
| 2 | `s0102-generating-multiple-schemes` | AC · s矩阵 | s 编号组件（多方案强行分叉）；正文显式引用 `rules-0 §四-4`（并行上限口径）。 |
| 3 | `s0103-merging-schemes` | AC · s矩阵 | s 编号组件（方案融合收束）；召回语义与 AC 阶段映射 S1 对齐。 |
| 4 | `s0201-generating-global-contracts` | AC · s矩阵 | s 编号组件（三层契约生成），rules-3 §七 映射在册。 |
| 5 | `s0202-generating-stable-mocks` | AC · s矩阵 | s 编号组件（预生成 Mock 稳定替身），rules-3 §七 映射在册。 |
| 6 | `s0203-topology-based-module-splitting` | AC · s矩阵 | s 编号组件（拓扑化模块拆分）；正文引用 `rules-0 §四-12`（未保护上下文隔离）。 |
| 7 | `s0301-generating-agent-rules` | AC · s矩阵 | s 编号组件（AGENTS.md 模板宏）；正文含「AC 范式通用约束」四要件。 |
| 8 | `s0401-safe-file-writing` | AC · s矩阵 | s 编号组件（写前闸门）；正文明示「AC 范式高危资产防火墙」定位与 s0601 引流路径。 |
| 9 | `s0402-frontend-triple-gate` | AC · s矩阵 | s 编号组件（前端三重闸门）；正文引用 `.trae/documents/` 证据落盘规范。 |
| 10 | `s0601-adapting-contract-changes` | AC · s矩阵 | s 编号组件（契约变更适配）；正文引用 `current-note.md` / `.trae/documents/` 留痕路径。 |
| 11 | `s0602-scanning-technical-debt` | AC · s矩阵 | s 编号组件（技术债扫描）；正文引用 `.trae/documents/` 治理入口。 |

### 2.2 AC 组件 · 方法论（7）

| # | 目录 | 分类 | 判定依据（一句话） |
|---|------|------|--------------------|
| 12 | `acp-skill-creator-6-1` | AC · 方法论 | AC 范式 skill 创建/评测器（acp = AC Paradigm）；正文引用「AC 范式 V6 压测」与 `rules-0 §四-8` GN-004 协议。 |
| 13 | `anchor-purification` | AC · 方法论 | 锚点净化方法论；SKILL.md 自述「本技能为 AC 系工程（`.trae` 体系）构件」，引用 rules-8 / 理论存档 / 工艺锚点族。 |
| 14 | `cross-branch-coordination` | AC · 方法论 | 跨支线协同纪律（本工程 F20/F21 实战产物）；HISTORY 挂 `.trae/documents/` 变更档，AGENTS §4.15 指定执行。 |
| 15 | `popper-sword` | AC · 方法论 | 波普尔之剑域无关骨架（先红后绿/过饱和审计/假闭合判据）；正文含 GN-004 审查链。 |
| 16 | `popper-sword-agent` | AC · 方法论 | 波普尔之剑 agent 域适配层（诚实性×可预测性两缺口）；主/子线程 GN-004 义务在文。 |
| 17 | `popper-sword-coding` | AC · 方法论 | 波普尔之剑 coding 域适配层；正文引用 `rules-0/5/6` 与回归资产入库纪律。 |
| 18 | `trae-to-opencode-migration` | AC · 方法论 | `.trae/skills/` → `.opencode/skills/` 迁移器（本工程 S5 迁移基建）；引用 rules-6 留痕与 `port_check.py` 校验。 |

### 2.3 非 AC 外源（11）

| # | 目录 | 分类 | 判定依据（一句话） |
|---|------|------|--------------------|
| 19 | `gsap-core` | 非AC外源 | GSAP 官方 skill（description 自述 "Official GSAP skill"）：核心 API 动画，GreenSock 第三方生态。 |
| 20 | `gsap-frameworks` | 非AC外源 | GSAP 官方 skill：Vue/Svelte 等非 React 框架动画适配。 |
| 21 | `gsap-performance` | 非AC外源 | GSAP 官方 skill：动画性能优化（transforms/批处理）。 |
| 22 | `gsap-plugins` | 非AC外源 | GSAP 官方 skill：插件注册与插件族。 |
| 23 | `gsap-react` | 非AC外源 | GSAP 官方 skill：React / useGSAP 用法。 |
| 24 | `gsap-scrolltrigger` | 非AC外源 | GSAP 官方 skill：ScrollTrigger 滚动动画。 |
| 25 | `gsap-timeline` | 非AC外源 | GSAP 官方 skill：时间线编排。 |
| 26 | `gsap-utils` | 非AC外源 | GSAP 官方 skill：`gsap.utils` 工具函数。 |
| 27 | `impeccable` | 非AC外源 | 第三方前端设计综合 skill（23 命令 UI 塑造/审计/精修）；与 AC 组件体系无交集。 |
| 28 | `performance-lowering-meta` | 非AC外源 | 通用性能下移决策元路由工具；不属 AC v6 组件体系（无 s 编号、非锚点/契约/规划组件）；spec §六 列为「非 AC 外源工具」→ D7 不纳入。 |
| 29 | `technical-writing-friction-diagnostics` | 非AC外源 | 通用技术写作摩擦诊断工具；与 AC 组件体系无交集；spec §六 列为「非 AC 外源工具」→ D7 不纳入。 |

> **备注（归因保真）**：`performance-lowering-meta` 文本中含 opencode 适配痕迹（`gn004_touchpoints` 提及 GN-004 3 处、`question`/`todowrite` 约定）；不改变本 intake 的「非 AC 组件体系」归类——spec §六 明确归入「非 AC 外源工具（gsap×8 / impeccable / performance-lowering-meta / technical-writing）不纳入」清单，最终处置 = D7。

## 三、退役核查（「已退役的安全判别 skill」）

- **结论：0 例（逐目录核查无命中）** —— 29/29 目录逐一核查完毕，`.opencode/skills/` 下**不存在**「安全判别 / security check / 安全审查类」对象（无论活跃或已退役形态）。
- **核查动作与证据链（覆盖全部 29 目录 + 全树 137 文件）**：
  - **A. 目录名核查（29/29）**：全部 29 个目录名（清单见 §二）逐一比对安全判别/安全审查/security 语义 → **无命中**。
  - **B. frontmatter 核查（29/29）**：29×`SKILL.md` 的 `name` + `description` 全量提取（58 行 = 29×2）检索安全判别/审查语义 → **无命中**。
  - **C. 文件树文件名核查（全树 137 文件）**：扫描 `secur|安全|safety|退役|retire` → 仅 1 命中 = `anchor-purification/references/write-safety-and-routing.md`；已读取核实 = 「写入安全与归档路由（防覆盖事故工艺）」，属**写入安全**（防数据覆盖事故），**非安全判别/安全审查对象**。
  - **D. 全树内容核查**：检索 `安全判别|安全审查|安全检查|安全校验|security check/audit/review|safety check/gate` → **0 命中**；检索 `退役|retired|deprecated|已废弃` → 1 命中 = `trae-to-opencode-migration/scripts/port_check.py` L53 正则字面量（`NEGATION_RX` 否定词表内的「已弃用|deprecated」），与退役 skill 无关。
  - **E. 顶层散件核查**：`-Force` 枚举顶层 = 0 文件（无残留索引/README/归档指向已删 skill）。
- **上下文对照**：spec §六 D5 定义该对象（「已退役的安全判别 skill → 删除（D5）——本支线须在 S-00 intake 显式核查」）；note D-07 先前核查亦为「未命中」；本 intake 独立复核**维持未命中（0 例）**。
- **最近义项说明（防混淆）**：`s0401-safe-file-writing`（活跃 AC 组件，「写前闸门」）与 `anchor-purification/references/write-safety-and-routing.md`（写入安全工艺）均**非**安全判别/安全审查类对象，不得作为「命中」误报。

## 四、非 AC 外源清单（11 个，供 D7 不纳入判定消费）

1. `gsap-core`
2. `gsap-frameworks`
3. `gsap-performance`
4. `gsap-plugins`
5. `gsap-react`
6. `gsap-scrolltrigger`
7. `gsap-timeline`
8. `gsap-utils`
9. `impeccable`
10. `performance-lowering-meta`
11. `technical-writing-friction-diagnostics`

> 合计 = **11**（gsap×8 + impeccable + performance-lowering-meta + technical-writing-friction-diagnostics），与 spec §「非 AC 外源工具」预期构成一致。

## 五、复算命令（原文）

① 目录枚举 + 计数（主命令，产出 TotalEntries=29 / Dirs=29 / Files=0）：

```powershell
$all = Get-ChildItem -LiteralPath "d:\eureka_agent\.opencode\skills" -Force; "TotalEntries=$($all.Count)"; "Dirs=$(($all | Where-Object PSIsContainer).Count)"; "Files=$(($all | Where-Object { -not $_.PSIsContainer }).Count)"; $all | ForEach-Object { "{0}`t{1}" -f $_.Mode, $_.Name }
```

② `SKILL.md` 存在性核验（29/29 = True）：

```powershell
Get-ChildItem -LiteralPath "d:\eureka_agent\.opencode\skills" -Directory | ForEach-Object { $p = Join-Path $_.FullName "SKILL.md"; "{0}`t{1}" -f $_.Name, (Test-Path -LiteralPath $p) }
```

③ 全树文件清单 + 总数（137）：

```powershell
Get-ChildItem -LiteralPath "d:\eureka_agent\.opencode\skills" -Recurse -Force -File | ForEach-Object { $_.FullName.Substring("d:\eureka_agent\.opencode\skills\".Length) }; "---total=" + (Get-ChildItem -LiteralPath "d:\eureka_agent\.opencode\skills" -Recurse -Force -File).Count
```

④ 退役文件名扫描（仅 1 命中：write-safety-and-routing.md）：

```powershell
Get-ChildItem -LiteralPath "d:\eureka_agent\.opencode\skills" -Recurse -Force | Where-Object { $_.Name -match "secur|安全|safety|退役|retire" } | ForEach-Object { $_.FullName }; "---name-scan-done---"
```

⑤ 每目录文件数 + 子目录清单（§二 表的结构佐证）：

```powershell
Get-ChildItem -LiteralPath "d:\eureka_agent\.opencode\skills" -Directory | ForEach-Object { $n = (Get-ChildItem -LiteralPath $_.FullName -Recurse -Force -File).Count; $subs = ((Get-ChildItem -LiteralPath $_.FullName -Directory -Force).Name) -join ","; "{0}`tfiles={1}`tsubs=[{2}]" -f $_.Name, $n, $subs }
```

⑥ frontmatter 提取（grep 工具，命中 58 行 = 29×2）——pattern `^(name|description):\s*.+`，include `SKILL.md`，path `.opencode/skills`。

⑦ 内容检索（grep 工具）——`安全判别|安全审查|安全检查|安全校验|security[ _-]?(check|audit|review)|safety[ _-]?(check|gate)` → 0 命中；`退役|retired|deprecated|已废弃` → 1 命中（`port_check.py` L53，已归因）。

---

> **落盘说明**：本文件由 f23 S-00 WP 执行者写入；`.opencode/skills/**` 全程零写操作；写入前文件不存在（新建，非覆盖）。
