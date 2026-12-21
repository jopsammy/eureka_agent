---
timestamp: "2026-11-22 10:30:00"
issue_id: "模块12-20261122-02"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/f02Probe.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/domain/r12Marks.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/nodeFactsStore.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/LabelLayer.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/index.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterChildDetail.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/__tests__/nodeFactsStore.p5.test.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/__tests__/nodeFactsStore.p5.canvas.test.tsx"
affected_modules: ["模块12", "模块8"]
---

# 模块12 per-node facts external store + per-commit marks（P5 收口叶 G）

## 第一章：问题分析

### 问题现象

P5 冻结证据（block-first 仪器样本）：detail 卡已 memo + `useDeferredValue`，但慢峰 facts 提交仍 ≈340ms
（5 样本 B p50 295.6 / max 616.4）。marks：`detail_render +164.5` → `iso_layout +302.7` → `evt +393.5`
→ `commit +725`（facts 提交 330ms）。

### 影响范围

- 终态事实（`terminalFacts`）变化时，宿主重建 VM ⇒ 节点 `state` 变化 ⇒ `ClusterTreePanel` / `ClusterTreeIso`
  / `ClusterTreeCanvas` 整链重渲染；canvas commit 是主要开销。
- 事实只影响目标节点的 state/bucket/terminated 标记，其余节点与几何不变。

### 根因分析

1. **marks 只有 first-write**：`f02Mark` / `r12Mark` 同 stage+id 首次写入后不再覆盖，
   第二次（facts）提交的各段不可见 ⇒ 无法定位第二个提交内的分段耗时。
2. **facts 无 per-id 通道**：`ClusterTreeCanvas` 的 `terminalFacts` 是整表 prop（并在 memo 比较中），
   facts 变化即整画布 re-render；每个节点/标签只能从父层拿到已折叠的 `node.state`，
   没有「只订阅本 id 事实」的路径。

## 第二章：修复方案

### 方案描述

1. **per-commit marks（只读）**：
   - cherry `f02Probe.ts` 新增 `f02MarkLatest(stage, id)`：同 stage+id **覆盖写**（与 first-write
     `f02Mark` 区分），同样受 `isF02InstrumentEnabled()` 门控。
   - module12 `r12Marks.ts` 新增 `r12MarkLatest(stage)` / `r12MarkLatestId(stage, id)`（写入同一
     `__f02m` 结构，覆盖写）。
   - `ClusterTreeIso`（`iso_layout`）、`ClusterLabelLayer`（`label_end` / `label_layout`）、
     `NodeLabel`（`node_label_render`，按 node.id）改用 latest；既有 first-write 不动。
   - cherry `useClusterChildDetail` 的 `detail_update` 改为 `f02MarkLatest`。
2. **per-node facts external store（默认 ON；回滚 `__eureka_p5_node_facts_store=false`）**：
   - 新增 `view/nodeFactsStore.ts`：`setNodeFacts(record)`（按 id 值比较，只写变化 id / 删除消失 id）、
     `subscribeNodeFacts(id, cb)`、`getNodeFact(id)`、`useNodeFact(id)`（`useSyncExternalStore`）、
     `isNodeFactsStoreEnabled()` / `isNodeFactsStoreActive()`（是否已被宿主写过）。
   - 宿主（cherry `ClusterTreePanelHost`）在 `terminalFacts` 变化时 layout effect 调用 `setNodeFacts`；
     只投影**带 terminalId 的有效事实**（不伪造 id；legacy 无 id 的事实仍由 VM 通路展示）。
   - `ClusterTreeCanvas`：store 生效后不再让 `terminalFacts` 参与渲染/memo；节点、rail、标签改为
     per-id 订阅。VM 比较在 store 生效时允许「已被 store 事实覆盖的 state/terminated 差异」，
     使 facts-only VM 重建不再重渲染 canvas。
   - `NodeLabel` / `LabelItem` 增加 per-id 事实订阅（terminal 标记 / bucket）。
   - 开关 OFF ⇒ 不订阅、不写 store、canvas/label 走原 `terminalFacts` prop 旧行为。

### 替代方案

- 只做 Canvas memo 值比较（P5 叶 D 已有）：无法覆盖「node.state 变化」的 facts 提交 ⇒ 否决。
- 宿主停止把 terminalFacts 折入 VM：会改动 f39 状态语义与大量既有断言，超出本叶边界 ⇒ 不改；
  store 作为 per-id 第二通道先接入（VM 折入保留，无双写冲突：同值幂等）。

### 风险评估

- store 仅存 UI 派生的有效事实，无持久化、无业务副作用；宿主投影要求 terminalId 非空，缺 id 不伪造。
- 未初始化 store 时（既有用例直接渲染 Canvas）走 legacy prop 路径，回归零变化。
- 新增 latest marks 只在 instrument 开启时写，生产默认 OFF 零行为。

## 第三章：实现步骤

- [ ] 1. `cherry .../services/subagent/f02Probe.ts`：新增 `f02MarkLatest`。
- [ ] 2. `module12 .../domain/r12Marks.ts`：新增 `r12MarkLatest` / `r12MarkLatestId`。
- [ ] 3. 新增 `module12 .../view/nodeFactsStore.ts`。
- [ ] 4. `ClusterTreeCanvas`：per-id 订阅（IsoNode / RailView / facts count marker）、store 生效时
      facts-aware VM 比较、`data-is-terminal-facts` 迁移。
- [ ] 5. `LabelLayer`：`NodeLabel` / `LabelItem` per-id 订阅 + `node_label_render` latest mark。
- [ ] 6. `ClusterTreeIso` / `ClusterTreePanel`：安全区/回调稳定化（避免非 facts 变化破 memo）。
- [ ] 7. cherry `ClusterTreeTrigger` 宿主 layout effect 写 store；`useClusterChildDetail` 改 latest。
- [ ] 8. 新增 store 单测 + canvas/label 渲染计数红先证；跑 module12 全量与 cherry 相关组。

## 第四章：预期效果

### 验证方式

- store 单测：写 1 个 id 只通知该 id；同值不通知；批量 diff（新增/变化/删除）正确。
- 渲染计数：store 生效时 facts-only 更新 ⇒ `canvasRenders` delta = 0（回滚臂 +1）；目标节点
  `isoNodeRenders` +1，非目标 0；label placement 不重解（`labelSolves` 0）。
- 最终一致：facts 写后目标节点 `data-cluster-terminated` / `data-state`、标签 bucket 显示终态。

### 回滚方案

- `globalThis.__eureka_p5_node_facts_store = false` ⇒ 旧 prop 路径（canvas/label 收 facts）。
- 删除 store 调用与订阅即可；无持久化/契约变更。

## 结果

### 已实施（2026-11-22）

- `f02MarkLatest`（cherry `f02Probe.ts`）与 `r12MarkLatest` / `r12MarkLatestId`（模块12 `r12Marks.ts`）：
  同 stage+id 覆盖写；仍受 instrument 门控。
- per-commit marks 落点：
  - `iso_layout` → `ClusterTreeIso.tsx`（useLayoutEffect）
  - `label_end`（render 完成）/ `label_layout`（post-paint 跟手度量）→ `LabelLayer.tsx`
  - `node_label_render`（按 node.id）→ `LabelLayer.NodeLabelImpl`
  - `detail_update` → cherry `useClusterChildDetail.ts`
- `nodeFactsStore.ts`：`setNodeFacts`（值 diff + 删除）/ `subscribeNodeFacts` / `getNodeFact` /
  `useNodeFact`（`useSyncExternalStore`）/ `useNodeFactsCount` / 开关与激活标记。
- `ClusterTreeCanvas`：IsoNode / RailView / NodeFactsMarker 改为 per-id 订阅；store 生效后
  `terminalFacts` 不参与渲染 / memo；facts-aware VM 比较（只允许 VM 收敛到 store 事实的终态差异）；
  `excludeIds` 改值比较。
- `LabelLayer`：`NodeLabel` / `LabelItem` per-id 订阅（terminal 标记 / bucket），placement 不变。
- 宿主：cherry `ClusterTreePanelHost` layout effect 写 store（仅投影带 terminalId 的有效事实）；
  `subtreeActivityOf` ref 稳定；`ClusterTreePanel` 的 `onCloseConfirm` 稳定化。
- 开关：`__eureka_p5_node_facts_store === false` ⇒ store no-op；消费者回退 legacy `terminalFacts` prop。

### 验证方式（本机）

- 新增：`nodeFactsStore.p5.test.ts` 4/4；`nodeFactsStore.p5.canvas.test.tsx` 4/4；
  `perCommitMarks.p5.test.ts` 3/3。
- 关键红/绿：store 写入 ⇒ `canvasRenders` delta **0**、`isoNodeRenders` 仅目标 **+1**；
  facts-only prop / VM 收敛 ⇒ canvas **0**；回滚臂（store OFF）同一 facts prop 变化 ⇒ canvas **+1**；
  label placement `labelSolves` **0**、目标 `labelItemRenders` **+1**、非目标 bucket 不变。
- module12 全量：**564 passed / 3 failed**（3 项 = 改前基线：`domainParity.r9` dist 陈旧、
  `terminalViewFact` import.meta URL、`isNodeEdgeIncremental` 13>12）。
- module12 `tsc --noEmit`：RC=0。
- cherry renderer-browser 相关组：**19 files / 194 tests 全绿**（ClusterTreeTrigger.* /
  ClusterTreePanel* / ClusterTreeActions / ClusterTreeDetail / ClusterTreeReplay / ClusterTreeReuse /
  ClusterTreeTurnMeta / ClusterTreeViewport / ClusterTreeArbitration / ClusterTreeStateIntegration /
  ClusterTreeDragGuard / NodeDetail* / R4CardJump / detailUpdateMarks）。
- cherry `typecheck:web`：RC=2，仅既有 `ClusterTreeNode.tsx:41 'canTerminateLifecycle' declared but never read`。

### 回滚方案

- 运行期：`globalThis.__eureka_p5_node_facts_store = false`（store no-op，canvas/label 走 prop 旧通路）。
- 代码：删除 store 调用 / 订阅与 latest marks 调用即可；无持久化、无契约变更、不改 `public/`。

### 剩余风险

1. **首拍竞争**：宿主在 layout effect 写 store，而 VM 折叠事实发生在同一 render 的 props 计算中；
   若 harness 读取的是「VM 首次折叠事实」的那一次提交，store 尚未写入 ⇒ 该次 canvas 仍会重渲染
   （后续 facts-only 提交已可 bail）。如需消掉首拍，应在宿主 render 期做静默 store 同步再于
   layout effect 通知（涉及 React 渲染期副作用纪律，未在本叶实施）。
2. **非 V2 legacy 事实**（无 terminalId）：不写入 store（不伪造 id），仍由 VM 通路显示；
   `data-is-terminal-facts` 在 store 生效后移入隐藏子节点 marker（active 首次提交后才会出现）。
3. **label/detail 延迟一致性**：store 通知在 layout effect 后触发一次同步重渲染；detail 通道仍由
   既有 `useDeferredValue` 控制。二者可能相差一帧（任务允许「同一帧后更新」）。
4. **多 root 面板**：store 为渲染进程单例，跨 root 后写覆盖；当前生产仅一个集群面板，若未来多面板
   需按 root 分桶。
5. **dist 未重建**：cherry dev alias 指向模块12 `src`；走 `dist` 的构建路径需重建（与既有基线一致）。

### task_id

以拉起方（P5 renderer 收口 lead）记录为准；本叶不自报身份、不写 `current-note`。

