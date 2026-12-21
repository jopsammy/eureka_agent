> ⚠️ **本文件已被 r4 / r4b 回滚或替代（2026-11-03 追加指针，P2-3）**
> 本文描述的 ③-01 **入口 chip 呼吸**（`deriveEntryBreathing` / `data-r9-entry-breathing` / `animation-pulse`）
> 已由 **r4**（人类 2026-11-02 裁定 = 解释 A）整体回滚，实现面改为**根立方体 preparing 呼吸**；
> 其呼吸机制又由 **r4b** 修正为「fill-opacity 通道 ×1.30（0.08 → 0.104，低位 0.896）」。
> 本文仅作历史留痕，**不得作为当前实现依据**。
> 现行依据：`.trae/documents/20261102_模块12_CPV根呼吸口径修正.md` + `test_reports/f27/w1/design_gap_close/r4b/`。

# r3 IMPL NOTES（改动文件:行 + 为何不扩写）

## 一、改动清单

| # | 文件（精确行） | 改动 | 归属 |
|---|---|---|---|
| 1 | `modules/模块12_集群树可视化/src/view/rootPhase.ts:54-64` | 新增纯函数 `deriveEntryBreathing(active, phase)`（`active \|\| phase==='preparing'`；导出在 `:63`） | 模块12 自有 |
| 2 | `modules/模块12_集群树可视化/src/view/index.ts:26` | 导出 `deriveEntryBreathing` | 模块12 自有 |
| 3 | `modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx:119-126` | `CLUSTER_GROWTH_MS` 注释归位（轨窗口）；新增 `REAL_FADE_IN_MS=120`（`:123`）/ `REAL_FADE_IN_FIRST_FRAME_OPACITY=0.6`（`:126`） | 模块12 自有 |
| 4 | 同文件 `:1205-1209` | `clusterGrowIn` → `clusterFadeIn`（`:1206`；`0% opacity .6 → 100% 1`） | 模块12 自有 |
| 5 | 同文件 `:1045-1046` | Canvas 根新增 `data-cluster-fade-ms` / `data-cluster-fade-first-opacity` | 模块12 自有 |
| 6 | 同文件 `:1512-1516` | `&[data-cluster-growth='1'] > svg` 动画改 `${clusterFadeIn} ${REAL_FADE_IN_MS}ms`（`:1515`）；移除已无意义的 `transform-origin` | 模块12 自有 |
| 7 | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:28-29` | import `deriveEntryBreathing` | §4.2.1 **B 组列名** |
| 8 | 同文件 `:133-177`（组件区；`breathing` 派生 `:149`，属性 `:159-161`，视觉分支 `:167-181`） | `data-cluster-tree-breathing` 改派生值；新增 `data-r9-entry-breathing`；active→RunningPulse / preparing→IdleDot+`animation-pulse` / 其余→IdleDot 静态 | 同上 |
| 9 | 同文件 `:1322-1341`（IdleDot） | `.animation-pulse` 分支：`opacity:1` + reduced-motion 停动画 | 同上 |
| 10 | `modules/模块12_集群树可视化/src/__tests__/cpvBreathingFade.r3.test.tsx`（新） | RED/GREEN 判据 + 器械自检打印 | 模块12 自有 |

## 二、为何不扩写

1. **未新增组件 / 未新增几何装置**：preparing 呼吸复用既有全局 `animation-pulse`，不引入第二套指示器、不新增 keyframes 文件、不改 `RunningPulse`（不在授权面）。
2. **未改状态机**：`deriveRootPhase`、`clusterActivity`、`stats` 6 桶、`subagentStateRegistry`、VM 结构、`public/**` 全部零改动；`deriveEntryBreathing` 是独立派生量。
3. **未改其它动画**：连接轨 `clusterRailGrow` 仍 700ms；`growthIds` 清理窗口仍 `CLUSTER_GROWTH_MS=700`，仅为轨服务。节点动画时长与标记窗口解耦（节点 120ms / 标记 700ms）。
4. **未改 cherry 未列名文件**：仅 `ClusterTreeTrigger.tsx`（B 组列名）。`RunningPulse.tsx` 明确未动（其 `data-subagent-running` 语义被保留）。
5. **未改判据快照**：`CP_V_SAMPLES_V2.json` 未改写；`SUP_R9_DISPOSITION.md` 只更新 01/05 状态并保留原文引文。
6. **未启 dev / 未连 CDP / 未碰共享核桥**：仅模块12 自有 vitest（jsdom）+ tsc。

## 三、已知边界

- `data-cluster-growth-ms` 仍为 700，而节点淡入为 120：二者语义已分离（前者=连接轨标记窗口，后者=`data-cluster-fade-ms`）。若后续消费方按旧名假设「节点动画时长」，需改用 `data-cluster-fade-ms`。
- jsdom 不能逐帧采样 opacity；S2-C15 的「前 2 帧 ≥0.6」仍需 live 帧探针。
- cherry chip 的真实 DOM 呼吸（`data-cluster-tree-breathing="true"` 在 preparing 期的实例渲染）需 live 证据；本批只有纯函数 + 源文接线守卫。

## 四、s0401 写前闸门判定（补登记，2026-11-02）

验证对象：`s0401-safe-file-writing`；验证时间：2026-11-02 22:58；frontmatter 合规：通过；description 触发命中：工程交接锚点 + 参考资产（列名授权）语义。

| 目标 | 场景归类 | 判定 | 依据 |
|---|---|---|---|
| `modules/模块12_集群树可视化/**`（view / `__tests__`） | 免检通行区 | **ALLOWED** | 模块自有代码；常规开发流程 + vitest/tsc 兜底 |
| `cherry-studio-v1.9/.../ClusterTreeTrigger.tsx` | 参考资产（逐文件人类授权） | **ALLOWED**（人类显式处理） | `AGENTS.md §4.2.1` B 组 f27 **列名文件**；归属核实命中，未外推 |
| `.trae/documents/20261102_模块12_CPV呼吸与淡入实现.md` | 工程交接锚点 | **ALLOWED**（格式合规） | 命名 `YYYYMMDD_模块N_变更简述.md` ✅；frontmatter 5 字段 ✅；问题分析/方案/步骤/预期+结果 ✅；关联绝对路径 ✅ |
| `.trae/specs/f27-agent-cluster-tree/{checklist,tasks,note}.md` | 工程交接锚点 | **ALLOWED**（append-only） | 未改名、未覆盖既有历史；新节带三值/证据/接续 |
| `test_reports/f27/w1/design_gap_close/r3/**`、`SUP_R9_DISPOSITION.md` | 证据域 | **ALLOWED** | 证据留痕；`SUP_R9_DISPOSITION.md` 仅追加节并保留原文引文 |
| `public/**` / `.trae/rules/**` / 根 `AGENTS.md` / `current-note.md` | — | **未触碰** | 无写入 |

- 无跨模块批量覆盖/删除/移动 ⇒ 无需 `ASK_USER`；`modules/` 日常开发未被误升级为高危。
- 三值：**已闭合**（全部放行，回退锚 = 变更档 §五 改前 SHA256）。

