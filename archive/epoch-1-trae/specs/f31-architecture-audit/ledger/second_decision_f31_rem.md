# f31 · 二次裁决卷 SD-2：code / openclaw 残留孤儿面与 B-091 契约残余（second_decision_f31_rem.md）

> **锚位**：f31 追加批 **F31-REM** 产出的**第二份独立呈裁卷**（承 SD-1 = A 移除两簇入口；对应 `f31_rem_brief.md §五.2`；`DECISION_ALIGNMENT.md §六` 条件升级触发）。
> **性质**：**独立呈裁（SD）卷，不是裁决结果**。本卷只把「判断所需的信息、选项、代价、推荐」摊平；**不代替人类裁决、不宣称闭合、不执行任何删除/移动/IPC 变更**。
> **对象**：SD-1=A 之后**入口已 0 可达、但代码/IPC/状态仍在**的残余面：
> - **B-091**：`CodeToolsService.ts` claude-code 安装/运行分支（`run()` L950 永久禁触）；
> - **R1–R4**：`CodeToolsService` / `OpenClawService` + IPC / `store/openclaw` / `store/codeTools` + `useCodeTools`；
> - **R5–R7**：死映射/死类型（config/sidebar、types、i18n/label、TabContainer、SidebarIconsManager、migrate、NavigateTool、SVGIcon）；
> - **preload 暴露面**：OpenClaw 18 / CodeTools 8。
> **依据**：`AGENTS §4.2`（claudecode 铲除）/ `§4.2.1`（cherry 逐文件写面）/ `§4.4`（CLI spawn 歧路）/ `§4.11`（奠基性取舍呈裁）/ `§4.15`（跨支线协同）；`f31_a_removal_brief.md §六`（R1–R8）；`s5-finalization/cherry-write-surface.md` 禁止项。
> **写面**：仅 `.trae/specs/f31-architecture-audit/ledger/second_decision_f31_rem.md`。**未写**产品码 / `public/**` / `current-note.md` / `DECISION_SHEET.md` / rules / 其它支线文件。
> **纪律**：不跑 live、不启 dev、不碰核/桥、不改 `opencode/**`、不改 `cherry-studio-v1.9/**`。
> **时间**：2026-11-08。

---

## 〇、一句话

SD-1 已经把 `/code` 与 `/openclaw` 的**门牌和房间**拆了（路由/页面/入口 0 可达），但**地下室的水电、旧电表、备用钥匙**还在：`OpenClawService` + 12 个 IPC、`CodeToolsService`（含永久禁触的 `run()`）、两个 store、一个 hook、以及散落在 config/types/i18n/migrate/导航/图标里的死映射。**它们现在不可达，但通道仍开**。要不要在 V6 前继续拆、还是显式接受为架构残余——须人类裁决。

---

## 一、现状证据（只读，2026-11-08 09:26 +08:00）

| 面 | 对象 | 证据 |
|---|---|---|
| UI 可达性 | `/code`、`/openclaw` | **0 可达**（Router/Sidebar/Launchpad 0 命中；两页面目录不存在） |
| 主进程服务 | `CodeToolsService.ts` | 存在，1332 行；`claude` 41 命中；`async run(` L950 |
| 主进程服务 | `OpenClawService.ts` | 存在，974 行 |
| IPC 注册 | `src/main/ipc.ts` | `CodeTools_*` 5 handler；`OpenClaw_*` 12 handler（含 `OpenClaw_Install/StartGateway/StopGateway/PerformUpdate`） |
| preload 暴露 | `src/preload/index.ts` | OpenClaw 18 / CodeTools 8 命中 |
| renderer 调用 | `openClawService|OpenClaw_|CodeTools_|codeToolsService` | **0 命中**（入口删除后无调用者） |
| 状态 | `store/openclaw.ts` | 60 行；`store/index.ts` reducer 仍在 |
| 状态 | `store/codeTools.ts` | 143 行（`claude-code` 键已移除，其余仍在） |
| Hook | `hooks/useCodeTools.ts` | 115 行 |
| 死映射/死类型 | NavigateTool / SVGIcon / config/sidebar / types / i18n/label / migrate | 2 / 2 / 2 / 2 / 4 / 6 命中（均无 UI 入口） |
| B-091 | `CodeToolsPage`（UI） | 已删除；claude-code 选项已消解 |
| B-091 | `CodeToolsService` claude 分支 | **仍在**（安装/解析/运行；含 `run()` 内 L1066-1069、L1177-1192） |

> 证据源：`test_reports/f31/f31rem/state_checks.txt`、`test_reports/f31/f31a_removal/**`、`test_reports/f31/snapshots/20261108_code_openclaw/**`。基线指纹见 `state_checks.txt §四`。

---

## 二、核心问题（人类的判断题）

> **SD-1=A 之后，这些「不可达但仍在」的残余面，V6 前怎么处置？**
>
> - **A 继续退役**：删除/停用孤儿服务、注销 IPC、收窄 preload、清理死映射。
> - **B 显式接受为架构残余**：代码保留、入口保持 0 可达，登记为「人类接受的残余」，V6 后另批。
> - **C 分阶段**：先清理**非服务**死映射/死状态（低风险、无 `run()` 接触），服务/IPC 保持并接受为残余。
>
> 这不是「删几行更干净」，而是「V6 前是否值得为不可达残余承担跨支线写面与 `run()` 红线的代价」。

---

## 三、选项详述（含代价、后果、前置）

### 选项 A · 继续退役（删除/停用残余）

- **做什么**：
  - 注销 `ipc.ts` 的 `CodeTools_*` / `OpenClaw_*` handler；收窄 `preload/index.ts` 暴露；
  - 删除 `OpenClawService.ts`、`store/openclaw.ts`、`store/codeTools.ts`、`hooks/useCodeTools.ts`；
  - 清理 `config/sidebar.ts`、`types/index.ts`、`i18n/label.ts`、`TabContainer`、`SidebarIconsManager`、`migrate.ts`、`NavigateTool.tsx`、`SVGIcon.tsx` 死映射；
  - `CodeToolsService.ts`：**不能删 `run()`**（永久红线）。只能保留文件但删除调用方/注销 IPC；或删除整个文件（**等于删除 `run()`，须人类显式解除红线**）。
- **优点**：彻底收敛安全/供应链面；消除「通道仍开」；与 claudecode 铲除裁决一致。
- **代价/风险**：
  - **触碰永久红线**：`CodeToolsService.ts run()` L950；删文件 = 删 run()，需人类**显式解除** `§4.2` 红线，属更大架构分叉；
  - **跨支线写面**：`ipc.ts` / `preload/index.ts` / `store/index.ts` / `types/index.ts` / `i18n/label.ts` / `migrate.ts` / `TabContainer.tsx` / `SVGIcon.tsx` 等**多数未在 `cherry-write-surface.md` 列名**；需逐文件新授权；
  - **回归面**：IPC 删除可能影响其他未发现的调用者；store/migrate 删除涉及持久化迁移；`TabContainer` 归 f25、`Sidebar` 仅 :74 归 f26；
  - 需 G-f31-1（破坏性）+ G-f31-3（跨线）+ 快照 + typecheck。
- **前置**：人类裁决（含是否解除 `run()` 红线）+ 逐文件写面授权 + 跨支线协调（f30/f26/f25）+ 快照。
- **验收**：`ipc.ts`/preload 无 OpenClaw/CodeTools 暴露；无 renderer 调用；死映射 = 0；typecheck 绿；无回归。

### 选项 B · 显式接受为架构残余（推荐）

- **做什么**：不改代码；保留服务/IPC/store/死映射；登记为「人类接受的架构残余」；入口保持 0 可达；后续如需再退役另立支线。
- **优点**：
  - **零写面风险**：不触 `run()`、不触跨支线文件；
  - **代价最低**：当前 renderer 调用 = 0，实际暴露面仅为「preload 暴露但无调用者」；
  - 与 f26 SD-02「接受架构残余」先例一致（`DECISION_ALIGNMENT.md §六 append`）；
  - 不阻塞 V6；技术债留痕可追溯。
- **代价/风险**：
  - 代码/IPC/preload 仍在盘（安全面「通道开但无门牌」）；
  - 若未来 renderer 重新引入调用（如他支线恢复 code 页），会复活外部 CLI/gateway 面；
  - 需在 CP6 材料中**显式**登记「接受 ≠ 闭合」。
- **前置**：人类选择题（接受）+ 本卷留痕；无需写面授权。
- **验收**：CP6 材料含「B-091 + R1–R8 = 人类显式接受残余」；入口仍 0 可达；后续若复活须重开本裁决。

### 选项 C · 分阶段（先清非服务死映射，服务接受残余）

- **做什么**：
  - 先清 **R5–R7 死映射/死类型**（不触 `run()`、不删服务）；
  - R1–R4 服务/IPC/preload 与 B-091 保持并接受为残余。
- **优点**：降低「死映射 → 未来误接」风险；不触红线；可分小批。
- **代价/风险**：仍需逐文件写面授权（config/types/i18n/migrate/TabContainer/SVGIcon 多未列名）；`TabContainer`/`Sidebar` 归他支线；改 `types/index.ts` 可能引发全仓类型连锁；收益主要是「更干净」，非功能/安全实质闭合（因服务仍在）。
- **前置**：人类裁决 + 逐文件写面授权 + 跨支线协调 + G-f31-1 + typecheck。
- **验收**：死映射 = 0；服务/IPC 保持；typecheck 绿；无回归。

### 选项 D · 解除 `run()` 红线后彻底删除（不建议现在）

- **做什么**：人类显式解除 `§4.2` 对 `CodeToolsService.ts run()` 的永久禁触，整文件删除 + 注销 IPC + 收窄 preload。
- **代价/风险**：推翻既有最高优先级裁决；`run()` 是历史 S1 定向修复面，删除需重审 claudecode 铲除链与 provider 面；不可逆性最高。
- **前置**：重开 `§4.2` 红线裁决 + 全量证据 + 独立审查。
- **验收**：文件不存在；IPC/preload 0 暴露；构建绿；无回归；人类终裁留痕。

---

## 四、推荐

> **推荐 B（显式接受为架构残余）**，理由按优先级：
> 1. **实际风险已被入口删除压到最低**：renderer 调用 0；用户不可达；剩余风险是「preload 暴露但无调用者」，而非「用户可触发」。
> 2. **A/D 触碰永久红线**：`CodeToolsService.run()`（L950）不得修改；A 的「删文件」实质等于删 `run()`，须重开 `§4.2` 裁决，属更大架构分叉。
> 3. **A/C 的写面多数未授权**：`ipc.ts`/`preload/index.ts`/`types/index.ts`/`i18n/label.ts`/`migrate.ts`/`TabContainer.tsx`/`SVGIcon.tsx` 等未在 `cherry-write-surface.md` 列名；V6 前逐文件新授权 + 跨线协调成本高。
> 4. **有先例**：f26 SD-02 已用「接受架构残余」处理同类不可彻底关闭面（`ACCEPTED-RESIDUAL`），口径一致且不阻塞 CP6。
>
> **若人类认为「通道仍开」不可接受** → 推荐 **C（先清非服务死映射）** 作为过渡；服务/IPC 仍按 B 接受，待 V6 后另批 A/D。
>
> **不推荐 A/D 现在执行**：收益（不可达代码更干净）与代价（解除 `run()` 红线 + 跨支线写面 + 回归）不成比例。

---

## 五、逐项处置矩阵（B-091 + R1–R8）

| # | 对象 | A 继续退役 | B 接受残余 | C 分阶段 | 备注 |
|---|---|---|---|---|---|
| B-091 | `CodeToolsService.ts` claude 分支 | 需触 `run()` 或删文件 → 须解红线 | **保留** | 保留（服务接受） | `run()` L950 永久禁触 |
| R1 | `CodeToolsService.ts`（1332 行） | 删文件 → 解红线 | **保留** | 保留 | 同上 |
| R2 | `OpenClawService.ts` + 12 IPC | 删服务 + 注销 IPC | **保留** | 保留 | IPC 在 `ipc.ts`；写面未列名 |
| R3 | `store/openclaw.ts` + `store/index.ts` reducer | 删 store + reducer | **保留** | 保留 | 连带 `migrate.ts` |
| R4 | `store/codeTools.ts` + `useCodeTools.ts` | 删 | **保留** | 保留 | claude-code 键已移除 |
| R5 | config/sidebar、types、i18n/label、TabContainer、SidebarIconsManager、migrate | 清死映射 | **保留** | **先清**（需授权） | `TabContainer` 归 f25、`Sidebar` 仅 :74 归 f26 |
| R6 | `NavigateTool.tsx` `ROUTE_LABELS` | 清 2 键 | **保留** | **先清**（需授权） | 低风险 |
| R7 | `SVGIcon.tsx` OpenClaw 图标 | 删图标 | **保留** | **先清**（需授权） | 随 R5/R6 |
| R8 | `AiProvider.ts` claudeCode 系统消息 / `providers.ts` 注释 | **不处置** | **不处置** | **不处置** | 非 claudecode CLI，与本次无关 |
| — | `preload/index.ts` OpenClaw 18 / CodeTools 8 | 收窄 | **保留** | 保留 | 写面未列名；renderer 0 调用 |

---

## 六、影响面 / 前置 / 验收 / 回退

| 维度 | 内容 |
|---|---|
| 牵连项 | B-091 + R1–R8；`ipc.ts` / `preload/index.ts` / `store/index.ts` / `types/index.ts` / `i18n/label.ts` / `migrate.ts` / `TabContainer.tsx` / `SVGIcon.tsx` / `NavigateTool.tsx` / `SidebarIconsManager.tsx` |
| 写面 | 选 B：无；选 C：逐文件新授权（多数未列 `cherry-write-surface.md`）；选 A/D：另含 `run()` 红线解除 |
| 跨线 | f30（品牌/上游清理）、f26（权限模式 / Sidebar :74）、f25（TabContainer 挂点）协同通告（`§4.15` / `cross-branch-coordination`） |
| 前置 | ① 人类裁决（B / C / A / D）；② 若 A/C：逐文件写面授权 + G-f31-1 快照 + G-f31-3 协调；③ 若 A/D：解除 `run()` 红线的人类显式裁决 |
| 验收 | B：CP6 材料含「人类显式接受残余」+ 入口 0 可达；C：死映射 0 + typecheck 绿 + 服务保留；A/D：暴露 0 + 构建绿 + 无回归 |
| 回退 | 不做清理 = 保留现状（f31 I2）；任何执行项失败 = 快照恢复 |
| 不可逆性 | B/C 可逆；A 删除近不可逆（快照兜底）；D 最高（推翻既有裁决） |

---

## 七、不宣称

- 本卷**不是裁决结果**，**不宣称**任何选项已被采纳、**不宣称**任何项已修复/闭合。
- 未改任何产品码 / IPC / preload / 路由 / 入口；未跑 live；未碰核/桥；未写 `current-note.md` / `public/**` / `DECISION_SHEET.md`。
- **接受 ≠ 闭合；暂缓 ≠ 拒绝；条件通过 ≠ 终态**。
