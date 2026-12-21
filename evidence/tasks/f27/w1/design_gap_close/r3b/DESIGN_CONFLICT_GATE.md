# ③-01 语义冲突闸门包（f27 r3b · 2026-11-02）

> **性质**：本文件是**呈上级 / 人类裁决的闸门包**，不是裁定书。
> **本叶不代裁、不改设计正本**（`CP_V_DESIGN.md` / `CP_V_ERRATA.md` / `CP_V_REVISION.md` 一字未改）。
> **来源**：GN-004 r3 复审（`ses_e6324fa5cffe5A63rQt3Oo0jzk`）= 警示放行、无 SOFT_BLOCK、无 P0，**P1-1** 指出实现与冻结设计正本冲突。
> **输入证据**：r3 实现 = `r3/IMPL_NOTES.md`；本批离线复核 = `r3b/module12_vitest.log`、`r3b/cherry_tests.log`、`r3b/guard_counterfactual.log`。

---

## 一、冲突事实（逐字引原文 + 现实现）

### 1.1 设计正本原文（逐字，未改）

**`CP_V_DESIGN.md:138`（§3.3 入口 chip · 呼吸行）**：

> | 呼吸 | **沿用 F5 唯一源 `clusterActivity`，本样张不改阈值、不改呼吸规则**；根 preparing 不计入 running，因此 chip 可能「有文案变化但不呼吸」——这是允许的（F5 语义未被改写） |

**`CP_V_ERRATA.md:88`（§四 第 7 条）**：

> 7. **无第二个活动指示器**：入口呼吸仍唯一由 `clusterActivity` 决定；chip 只变文案，不新增灯。

**`CP_V_ERRATA.md:98-103`（SUP-R9-01，变体 A 定稿）**——注意其作用域是**根节点呈现**：

> ### SUP-R9-01 根 preparing 参数（变体 A，**定稿**）
> - **作用域**：`[本实例]` 根节点呈现。
> - **取值**：呼吸振幅 ×1.30；文案集 =「准备中」（chip）/「准备上下文」「建立工作区」（节点副文案）；真实 `mm:ss` elapsed（既有）；**不渲染任何外环弧**（外弧只归属 running / settling，preparing 复用 = 状态几何扩张）。
> - **基线关系**：P-1/P-3；只复用既有 running 呼吸参数 + 既有 label，**无几何新增、无新弧**。

### 1.2 人类 S1 授权原文（既有锚点记录，逐字）

`.trae/specs/f27-agent-cluster-tree/checklist.md:438` 与 `tasks.md:658`：

> 授权：人类 2026-11-02 裁 **S1 = 两项残余都实现（不作废）**。

而同批 `SUP_R9_DISPOSITION.md §一 第 1 行` 对 ③-01 残余的描述是：

> **呼吸未验证/未实现**——preparing 期无 running 子节点 ⇒ `clusterActivity(running)` 返回 `active=false`…⇒ **`IdleDot` 不呼吸**

> **原文口径**：S1 授权文本只写「两项残余都实现」，**未逐字指定** ③-01 的实现面是「根立方体振幅 ×1.30」还是「入口 chip 呼吸」。这正是歧义来源。

### 1.3 现实现（r3，本批只做 add-only 解耦，未改语义）

| 项 | 现状 | 位置 |
|---|---|---|
| 派生 | `deriveEntryBreathing(active, phase) = active === true \|\| phase === 'preparing'` | `modules/模块12_集群树可视化/src/view/rootPhase.ts:63-64` |
| 入口 chip 新锚 | `data-r9-entry-breathing={breathing ? 'true' : undefined}` | `cherry .../ClusterTreeTrigger.tsx:167` |
| 既有锚（本批已复原） | `data-cluster-tree-breathing={active ? 'true' : 'false'}`（**= `active`**，add-only） | 同文件 `:163` |
| 视觉 | `active` ⇒ `RunningPulse`；`preparing` ⇒ `IdleDot` + 全局 `animation-pulse`；其余 ⇒ 静态 `IdleDot` | 同文件 `:174-185` |
| `clusterActivity` | **零改动**（`active = stats.running >= threshold`） | `modules/12/src/domain/clusterTree.ts:490-496` |
| 根立方体振幅 ×1.30 | **未实现**（全树 0 命中） | — |

**冲突点**：`CP_V_DESIGN.md:138` / `CP_V_ERRATA.md:88` 明写「入口呼吸仍唯一由 `clusterActivity` 决定 / chip 可能不呼吸——这是允许的」；现实现让**入口 chip 在 preparing 期呼吸**，即**改了设计语义**，而 `CP_V_ERRATA.md` **未登记**该改动。

---

## 二、两种可能解释

### 解释 A：S1 要的是「根立方体呼吸参数」（SUP-R9-01 原义）

- **依据**：`SUP-R9-01` 的作用域逐字为「根节点呈现」，取值逐字为「呼吸振幅 ×1.30」；`CP_V_DESIGN.md:138` / `CP_V_ERRATA.md:88` 明确入口呼吸不改。
- **含义**：本批实现面**错误**——把「根立方体振幅」实现成了「入口 chip 呼吸」。
- **后续工作量**：① 另批实现根立方体 preparing 呼吸（振幅 ×1.30，`CubeNode.tsx` / `ClusterTreeCanvas.tsx` 侧，属模块12 自有写面）；② 撤销/降级 `deriveEntryBreathing` 与 `data-r9-entry-breathing`（或保留为「显式超出设计」的已有锚，需人类确认）；③ 重跑模块12 + cherry 回归；④ 重跑 live 根立方体视觉证据。
- **影响面**：模块12 `view/CubeNode.tsx` / `ClusterTreeCanvas.tsx`（根节点渲染路径）+ 可能新增机判锚；`CP_V_ERRATA.md` 需为「根振幅」补登记（原 SUP-R9-01 已含，不必新增条目）；入口 chip 相关新锚需撤回或标注。

### 解释 B：S1 要的是「入口 chip 在 preparing 时呼吸」

- **依据**：③-01 的**残余判据**在 `SUP_R9_DISPOSITION.md` / `checklist.md` 中被记录为「preparing 期 chip 不呼吸」；S1 的原话是「两项残余都实现」，其被裁对象就是**这条残余**。
- **含义**：本批实现面**正确**；需要**正式修订设计正本**以消除冲突。
- **后续工作量**：① 在 `CP_V_ERRATA.md` 追加 SUP 条目（建议 `SUP-R9-09`，或作为 `SUP-R9-01` 的**入口 chip 补充**），正式登记「入口呼吸源扩展为 `clusterActivity || preparing`」；② 保留 `CP_V_DESIGN.md:138` 原文引文并追加「已被 SUP 条目修订」标注；③ 把「唯一源」表述扩展为 `clusterActivity || preparing`；④ `data-cluster-tree-breathing` 维持 `= active`（本批已按 add-only 复原），preparing 语义只走新锚；⑤ 补 live chip DOM/视觉证据。
- **影响面**：仅设计正本（ERRATA + DESIGN 引文标注）+ 证据链；**无新增产品写面**（实现已在）；不影响 `clusterActivity` / 6 桶 / 状态机。

### 2.3 本批的临时处理（不预设解释）

为避免「实现偷偷改设计语义」，本批已把**既有锚点语义复原**：

- `data-cluster-tree-breathing` 恢复 `= active`（add-only，`CP_V_DESIGN.md:438 §8.1`）；
- preparing 呼吸**只**由 add-only 新锚 `data-r9-entry-breathing` 承载；
- 视觉分支仍按 S1 意图保留 preparing 呼吸——**视觉 ≠ 既有锚语义**，二者已解耦。

即：**无论最终裁 A 还是 B，既有锚点语义都不再被改写**；剩余差异只在「preparing chip 是否应呼吸」这一设计语义本身。

---

## 三、请 GL / 人类裁决（选择题）

| 选项 | 内容 | 结果 |
|---|---|---|
| **A** | S1 原义 = 根立方体振幅 ×1.30 ⇒ 本批入口 chip 呼吸属**实现面错误** | 另批实现根立方体；入口 chip 呼吸撤回/标注 |
| **B** | S1 原义 = 入口 chip 在 preparing 呼吸 ⇒ 本批实现面正确 | 由授权方在 `CP_V_ERRATA.md` 追加 SUP 条目正式修订（保留 `CP_V_DESIGN.md:138` 原文引文），「唯一源」扩展为 `clusterActivity \|\| preparing` |
| **其它** | 两者都要 / 都不要 / 另有口径 | 请给出裁决原文，本叶按裁决另批执行 |

**本叶已做且不再变化的边界**：

- 未改 `CP_V_DESIGN.md` / `CP_V_ERRATA.md` / `CP_V_REVISION.md`；
- 未改 `clusterActivity` / `deriveRootPhase` / 6 桶 / 状态机；
- 既有锚 `data-cluster-tree-breathing` = `active`（add-only）；
- 不宣称 ③-01 闭合、不宣称 CP-V-Design 闭合、不代签 [V]。

---

## 四、复算

```powershell
# 设计正本原文（只读）
Select-String -Path "D:\eureka_agent\test_reports\f27\r9\cp_v\CP_V_DESIGN.md"   -Pattern "沿用 F5 唯一源|clusterActivity"
Select-String -Path "D:\eureka_agent\test_reports\f27\r9\cp_v\CP_V_ERRATA.md"   -Pattern "入口呼吸仍唯一|呼吸振幅"
# 现实现（只读）
Select-String -Path "D:\eureka_agent\modules\模块12_集群树可视化\src\view\rootPhase.ts" -Pattern "deriveEntryBreathing|phase === 'preparing'"
Select-String -Path "D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\ClusterTreeTrigger.tsx" -Pattern "data-cluster-tree-breathing|data-r9-entry-breathing|deriveEntryBreathing"
# 本批反事实证据
python "D:\eureka_agent\test_reports\f27\w1\design_gap_close\r3b\guard_counterfactual.py"
```

---

## 五、2026-11-02 人类裁定 = 解释 A（根立方体）→ 已按 A 修正，见 r4

> **裁定原文（语义）**：S1「两项都实现」不变；**③-01 原义 = 根（root cube）preparing 呼吸，不是 chip**。上轮实现落在 chip 并新增入口呼吸锚，与设计正本冲突，须回滚并按正本实现。
> **本文件性质不变**：仍为 r3b 的冲突闸门包；本节只登记裁定结果与修正去向，不重写上文冲突事实。

| 项 | 处置 |
|---|---|
| ③-01 实现面 | **解释 A**：根立方体 preparing 呼吸 |
| chip 呼吸 | **回滚**：`data-cluster-tree-breathing` = `active`；`data-r9-entry-breathing` 删除；preparing 不呼吸 |
| 根呼吸 | `data-r9-root-breathing="1"`（仅 root && preparing）；`scale(1.026)` = 0.02 × 1.30；3.2s ease-in-out infinite；无外环弧 / 新几何 |
| 设计正本 | **未改**（`CP_V_DESIGN.md` / `CP_V_ERRATA.md` / `CP_V_REVISION.md` 一字未动） |
| 证据 | `test_reports/f27/w1/design_gap_close/r4/`（RED/GREEN/SELFCHECK/BEFORE_AFTER/IMPL_NOTES/回归日志） |
| 变更档 | `.trae/documents/20261102_模块12_CPV根立方体呼吸修正.md` |
| 三值 | ③-01 = 实现达成（离线）/ 待 live；**CP-V-Design = 未闭合**（GN-004 r4 复审 + live 未取） |
