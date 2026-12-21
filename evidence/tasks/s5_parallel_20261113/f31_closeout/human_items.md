# f31 · CP6 残余「范围外人类项」选择题材料（2026-11-13）

> **性质**：**选择题材料（非裁决结果）**。本文件只把「待决什么、选项、代价、证据」摊平；**不代人类裁决、不宣称任何选项已采纳、不宣称闭合**。
> **范围**：CP6 残余 59 中**不属于 53 条 `candidate_static`** 的 6 条——5 条 `human`（A-020 / B-086 / B-089 / B-098 / B-091）+ 1 条 `void`（B-082，仅作完整性对照）。另附 **53 条聚合接受**的选项。
> **证据口径**：本叶独立复核了 5 项 `human` 与 1 项 `void` 的**在盘事实**（`os.path.exists`），其余机器面判据引用上游原文并标注来源，未自行运行 live。
> **动作边界**：未删除/移动任何文件；未改产品码；未跑 live / CDP / dev。

---

## 一、53 条 `candidate_static` 的聚合接受（CP6 G2）

> **待决的不是 53 次逐项裁决**，而是一次「是否接受这 53 条为『保留 / 无动作 / 不可删』的静态终态」。

| 选项 | 内容 | 后果 | 前置 |
|---|---|---|---|
| **① 聚合接受** | 接受 53 条为「静态可关」：保留现状、无动作；登记为人类接受的残余 | 53 条在 CP6 材料中标记「人类已接受」；**仍不等于删除授权**、不等于 CP6 整体闭合（其余 6 条另决） | 人类一次性确认；无需写面 |
| **② 不接受 / 要求重审** | 指定需重审的 ID（或整类，如「16 项 no_exposure 重审」） | 本叶按指定范围重新取证；53 中未指定项维持候选态 | 人类给出重审范围；若需 live 则另立 CP6 live 批次 |

- 证据：`disposition.json`（53 项逐条：`current_location` / `disposition=register_no_action` / `evidence_refs`）；`counts_check.json`（三源一致）。
- 口径：**接受 ≠ 闭合**；接受也不等于对 `opencode/**` 的删除授权（`REPORT.md §二/§六 R1`）。

---

## 二、H1 · `P1-A-020` — `opencode/dist_backup_20260925/`

| 项 | 内容 |
|---|---|
| 对象 | `opencode/dist_backup_20260925/`（opencode 基线内备份目录） |
| 当前在盘 | **是**（本叶独立 `exists=True`） |
| 账本类 | `dup`（重复/过期） |
| 为何需人类 | 处置 = 删除，属 `opencode/**` **破坏性操作** + 触 `§4.2` 基线零改动；本叶无写权（G-f31-1 / G-f31-4） |
| 机器面证据 | `res59.json#items[P1-A-020]`；`w3g_p1_67_triage.md:53`（`edit.ts.debugstub.bak` 678 行 vs 现行 `edit.ts` 208 行）；`f31_rem_brief.md §3.1` |

**选项（2）**：

| 选项 | 内容 | 代价 / 风险 | 前置 |
|---|---|---|---|
| **H1-A 保留** | 接受为 opencode 基线内备份，不动作 | 零写面风险；备份目录继续占盘 | 人类确认 |
| **H1-B 授权删除** | 删除 `opencode/dist_backup_20260925/` | 触 `§4.2` 红线需人类显式授权；须改前快照 + 删除后构建/回归核验 | G-f31-1 快照 + §4.2 人类显式授权 + （如需）G-f31-3 |

> 本叶不预判；不构成删除授权。

---

## 三、H2 · `P1-B-086` — `PermissionModeDisplay.tsx`

| 项 | 内容 |
|---|---|
| 对象 | `cherry-studio-v1.9/src/renderer/src/pages/home/Messages/PermissionModeDisplay.tsx` |
| 当前在盘 | **是**（本叶独立 `exists=True`） |
| 账本类 | `residue`（死组件；JSX/import 挂载 0） |
| 为何需人类 | 删除须 G-f31-1 + **cherry 逐文件写面授权** + 跨支线（f30/f26）；本叶无该授权 |
| 机器面证据 | `res59.json`；`w3g_p1_67_triage.md:126`（挂载 0）；`f31_rem_brief.md §3.3`；`f31_a_removal_brief.md §六` |

**选项（2）**：

| 选项 | 内容 | 代价 / 风险 | 前置 |
|---|---|---|---|
| **H2-A 保留** | 接受为死组件，不动作 | 零写面风险；仓库留死文件 | 人类确认 |
| **H2-B 授权删除** | 删除该组件文件 | 需 cherry 逐文件列名授权；跨支线协调 f30/f26；删除后 typecheck 回归 | G-f31-1 快照 + 写面授权 + G-f31-3 + typecheck |

> 本叶不预判。

---

## 四、H3 · `P1-B-089` — `EurekaQuickStartButton.tsx`

| 项 | 内容 |
|---|---|
| 对象 | `cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaQuickStartButton.tsx` |
| 当前在盘 | **是**（本叶独立 `exists=True`） |
| 账本类 | `residue`（死 stub；JSX/import 挂载 0） |
| 为何需人类 | 同 H2：写面授权 + 跨支线（f25/f26） |
| 机器面证据 | `res59.json`；`w3g_p1_67_triage.md:127`（`EurekaQuickStartButton.tsx:2,14`；`TabContainer.tsx:367` 挂载 0）；`f31_rem_brief.md §3.3` |

**选项（2）**：

| 选项 | 内容 | 代价 / 风险 | 前置 |
|---|---|---|---|
| **H3-A 保留** | 接受为死 stub，不动作 | 零写面风险 | 人类确认 |
| **H3-B 授权删除** | 删除该组件文件 | cherry 写面授权；f25（TabContainer 挂点）/f26 协调；typecheck 回归 | G-f31-1 + 写面授权 + G-f31-3 + typecheck |

> 本叶不预判。

---

## 五、H4 · `P1-B-098` — `UpdateAppButton.tsx`

| 项 | 内容 |
|---|---|
| 对象 | `cherry-studio-v1.9/src/renderer/src/pages/home/components/UpdateAppButton.tsx` |
| 当前在盘 | **是**（本叶独立 `exists=True`） |
| 账本类 | `residue`（死组件；挂载 0） |
| 为何需人类 | 同 H2/H3：写面授权 + 跨支线（f30） |
| 机器面证据 | `res59.json`；`w3g_p1_67_triage.md:128`（`UpdateAppButton.tsx:10,53`；`p1_probes/b098/**`；挂载 0）；`f31_rem_brief.md §3.3` |

**选项（2）**：

| 选项 | 内容 | 代价 / 风险 | 前置 |
|---|---|---|---|
| **H4-A 保留** | 接受为死组件，不动作 | 零写面风险 | 人类确认 |
| **H4-B 授权删除** | 删除该组件文件 | cherry 写面授权；f30 协调；typecheck 回归 | G-f31-1 + 写面授权 + G-f31-3 + typecheck |

> 本叶不预判。

---

## 六、H5 · `P1-B-091` — `CodeToolsService.ts` claude-code 残余（SD-2）

| 项 | 内容 |
|---|---|
| 对象 | `cherry-studio-v1.9/src/main/services/CodeToolsService.ts`（claude-code 安装/运行分支；`run()` L950 永久红线） |
| 当前在盘 | **是**（本叶独立 `exists=True`；res59 记 58474B / 1499 行 / `claude` cs=33 / `async run(` 在） |
| 账本类 | `real`（真问题·契约一致性） |
| 为何需人类 | 处置涉「永久红线段保留/解除」与架构契约取舍；SD-2 终裁（`§4.11`） |
| 机器面证据 | `res59.json#b091`；`second_decision_f31_rem.md`（现状 §一 / 选项 §三 / 逐项矩阵 §五）；`f31_rem_brief.md §3.3`；`w3g_p1_67_triage.md:124` |

### SD-2 选项（4；来源 `second_decision_f31_rem.md §三/§四`）

| 选项 | 内容 | 优点 | 代价 / 风险 | 前置 / 验收 |
|---|---|---|---|---|
| **A 继续退役** | 注销 IPC、收窄 preload、删孤儿服务/store/hook、清死映射；`CodeToolsService` 不能删 `run()`（删文件 = 删 run()，须解红线） | 彻底收敛安全/供应链面；与 claudecode 铲除裁决一致 | 触永久红线；多数文件未在 `cherry-write-surface.md` 列名；跨支线 + 回归 | 人类裁决（含是否解红线）+ 逐文件授权 + G-f31-3 + 快照；验收 = 暴露 0 / 死映射 0 / typecheck 绿 |
| **B 显式接受为架构残余**（上游推荐，非人类已裁） | 不改代码；保留服务/IPC/store/死映射；登记为人类接受残余；入口保持 0 可达 | 零写面风险；renderer 调用 0；不阻塞 V6；有 f26 SD-02 先例 | 代码/IPC/preload 仍在盘（「通道开但无门牌」）；未来若复活调用须重开裁决 | 人类选择题（接受）；验收 = CP6 材料含「人类显式接受残余」+ 入口 0 可达 |
| **C 分阶段** | 先清 R5–R7 非服务死映射/死类型；R1–R4 服务/IPC/preload 与 B-091 接受为残余 | 降低「死映射→误接」风险；不触红线 | 仍需逐文件写面授权；`TabContainer`/`Sidebar` 归他支线；改 `types` 可能连锁 | 人类裁决 + 逐文件授权 + G-f31-3 + G-f31-1；验收 = 死映射 0 + 服务保留 + typecheck 绿 |
| **D 解红线彻底删**（不建议现在） | 人类显式解除 `§4.2` 对 `run()` 的禁触，整文件删除 + 注销 IPC + 收窄 preload | 最彻底 | 推翻既有最高优先级裁决；不可逆性最高；需重审 claudecode 铲除链 | 重开 `§4.2` 红线裁决 + 全量证据 + 独立审查；验收 = 文件不存在 / 暴露 0 / 构建绿 |

> **上游推荐 = B**（`second_decision_f31_rem.md §四`），但**推荐不是裁决**；本叶只转述，不代裁。
> 若人类认为「通道仍开」不可接受 → 上游给 C 作过渡；A/D 现在执行代价与收益不成比例（上游判断，仅供参照）。

---

## 七、完整性对照 · `P1-B-082`（`void`，不属 human）

| 项 | 内容 |
|---|---|
| 对象 | `cherry-studio-v1.9/src/renderer/src/pages/settings/SkillsSettings/` |
| 当前在盘 | **否**（本叶独立 `exists=False`） |
| 分类 | `void`：对象不在盘 → 无剩余技术含义 |
| 待决（记录项，非裁决） | 主线程确认：是否将该「消失」记为**已消解**（归因未留痕） |
| 证据 | `res59.json#missing`；`cp6_residual_20261112/REPORT.md §3.4/F1` |

---

## 八、不宣称

- 本文件**不是裁决结果**；**不宣称**任何选项已采纳、任何项已修复/闭合。
- 未改任何产品码 / IPC / preload / 路由 / 入口；未跑 live；未碰核/桥。
- **接受 ≠ 闭合；暂缓 ≠ 拒绝；推荐 ≠ 裁决**。
