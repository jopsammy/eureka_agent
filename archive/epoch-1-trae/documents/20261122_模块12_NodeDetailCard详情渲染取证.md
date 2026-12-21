---
timestamp: "2026-11-22 02:12:00"
issue_id: "模块12-20261122-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/domain/r12Marks.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/nodeDetailCardMemo.ts"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/__tests__/detailMarks.f02.test.tsx"
  - "d:/eureka_agent/modules/模块12_集群树可视化/src/__tests__/nodeDetailCardMemo.p5.test.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterChildDetail.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/detailUpdateMarks.f02.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/vitest.config.ts"
affected_modules: ["模块12", "模块8"]
---

> **第二轮（2026-11-22，live instrumented 证据后）**：已按 `test_reports/f701a/p5_20261122_renderer/diag_detail/samples.jsonl`
> 的 marks 证据实施 NodeDetailCard memo + detail 通道 `useDeferredValue` 分流；见文末「第二轮」段。
> 上方「本次未实施分流」为首轮取证结论，已被第二轮 supersede。

# 模块12 NodeDetailCard 详情渲染取证（F02 只读 marks）

## 第一章：问题分析

### 问题现象

P5 B_render 收口已冻结：快峰 226–283ms = `ev_gap` 172–205ms（panel/registry 状态渲染）+ facts 52–83ms；`defer-block` 已证伪。CPU profile（narrow+inline）inclusive 前 16 名没有产品函数（全为 react-dom/jsxDEV/tanstack），**无法据此把 flip 提交归因到 `NodeDetailCard`**。

### 影响范围

- `modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx:373/389` 渲染 `NodeDetailCard`；
- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:1662` 的 `useClusterChildDetail` 提供 detail；`childDetailWithTerminal` 由 `terminalFacts` 派生，终态事实写入时会换新对象并随 flip 提交下发；
- 若详情卡参与 flip 紧急提交，`useDeferredValue` 的分流才可能有收益；无证据直接分流属于「按直觉改热路径」。

### 根因分析

CPU profile 只能给 self/inclusive 热度，不能回答「某次 flip 提交内是否包含详情卡渲染」；需要**时间锚点**：在详情卡渲染入口与 detail 拉取完成处写只读 marks，再用既有 `--render-decomp` 的 `__f02m` 读回，与 `t_decide` / `t_ui` / `commit` 对齐。

## 第二章：修复方案

### 方案描述

1. **仅新增只读取证 marks（默认 OFF，零产品行为）**：
   - `NodeDetailCard` 渲染入口：当「本次终态样本目标 == 本卡节点」时写 `detail_render`（按节点/`selectedSessionId` 归键，first-write-wins）。用 `__f02TermId` 门控，避免把「终止点击前预开卡」的挂载误判为 flip 窗口内。
   - `useClusterChildDetail` 拉取完成：写 `detail_update`（按 `childSessionId` 归键）。
   - 只写 `globalThis.__f02m`；不 setState、不 await、不抛；未开启 `__eureka_f02_instrument` 时直接返回。
2. **最小分流：本次未实施**。理由：本叶被禁止连 CDP / 启停栈，无法产出 live marks 读回；按 popper「证据支持才做」，不得在无 `detail_render`/`detail_update` 窗口证据时改热路径。分流开关与落点已记录为后续一步（见剩余风险）。

### 替代方案

- 直接按 `childDetailWithTerminal` 派生自 `terminalFacts` 做静态推断并上 `useDeferredValue`：**否决**——代码路径只能说明「可能参与」，不能给出窗口占比；与任务「必须用 mark 取证」冲突。
- 用 CPU profile 归因 `NodeDetailCard`：**否决**——已冻结证据显示 top16 无产品函数，无可归因信号。

### 风险评估

- marks 仅新增只读字段；instrument 默认 OFF，生产/回归零行为变化。
- `detail_render` 用 `__f02TermId` 门控后，只在终态样本活跃期间记录；不改变任何渲染结果。
- 新测试含反事实断言；不改/不放宽既有断言。

## 第三章：实现步骤

- [x] 1. `modules/模块12_集群树可视化/src/domain/r12Marks.ts`：新增 `r12TermId()` / `r12MarkId(stage, id)`（与既有 `__f02m` 结构、first-write 语义、默认 OFF 一致）。
- [x] 2. `modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx`：渲染入口在 `__f02TermId === node.id` 时写 `detail_render`。
- [x] 3. `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterChildDetail.ts`：load resolve 后写 `detail_update`。
- [x] 4. 新增 `detailMarks.f02.test.tsx`（module12）与 `detailUpdateMarks.f02.test.ts`（cherry renderer-browser），覆盖 OFF / 开 / 非目标 / first-write / 失败不写 / 紧急提交 +1 基线。
- [x] 5. `cherry-studio-v1.9/vitest.config.ts`：把新 hook 测试登记进 `renderer-browser` include（遵循 AGENTS §4.8）。

## 第四章：预期效果

### 验证方式

- module12：新增 5 测全绿；全量 545 passed / 3 failed（3 项为改前基线：`domainParity.r9` dist 陈旧、`terminalViewFact` import.meta URL、`isNodeEdgeIncremental` 13>12）。
- cherry renderer-browser：新测试 3/3；相关既有组 9 文件 129/129 全绿（含 AgentSessionMessages.historyPaging、ClusterTreeTrigger.*、NodeDetail*、R4CardJump、ClusterTreeDetail）。
- module12 `pnpm typecheck` RC=0。
- `detail_render`/`detail_update` 不进入产品状态；默认 OFF 下 `__f02m` 不创建。

### 回滚方案

删除本档列出的 marks 调用与两个测试文件即可；`r12TermId`/`r12MarkId` 为独立新增导出，移除调用后无副作用。无需回滚 `dist`（dev alias 指向 module12 `src`）。

## 结果

- **证据结论**：`detail_render`/`detail_update` 是否落入 flip 窗口 = **当前不可判定（BLOCKED by leaf mandate：不连 CDP / 不启停栈）**。marks 已就绪，lead 跑一次 `--render-decomp` 即可读回；本次**未实施分流**。
- **红/绿关键行**：
  - 红（当前旧行为）：`detail` 更新在紧急提交内使 `NodeDetailCard` 提交 +1；反事实断言 `expect(updates).toBe(0)` 必抛。
  - 绿：`detail_render` 仅在 `__f02TermId === node.id` 时写入且 first-write-wins；`detail_update` 仅 load resolve 写、reject 不写；instrument OFF 全程不写。
- **剩余风险**：live 窗口占比未知；若 lead 读回显示 `detail_render` 落在 `[t_decide, t_ui]` 且占比显著，下一步在 `ClusterTreeTrigger` 用 `useDeferredValue(childDetailWithTerminal)`（开关 `globalThis.__eureka_p5_detail_defer !== false`，默认 ON，回滚 false）并补「紧急提交 0 次 / 延迟 flush +1」的红先证。
- **task_id**：以拉起方（P5 renderer 收口 lead）记录为准；本叶不自报身份。

---

## 第二轮：live 证据后实施分流（2026-11-22）

### 证据（lead 提供，`test_reports/f701a/p5_20261122_renderer/diag_detail/samples.jsonl`）

慢峰样本 `B=663.7ms`，marks 相对 confirm click：`detail_render +164.5`（帧提交内）、`iso_layout +302.7`、`evt +393.5`、`commit +725.0`（facts 提交 330ms）。结论：`NodeDetailCard` 确实在 flip（帧）提交里渲染，facts 提交同样重渲染（`detail_render` first-write 看不到第二次）⇒ 分流有证据支持。

### 实施

1. `NodeDetailCard` 改为 `memo(NodeDetailCardImpl, nodeDetailCardPropsEqual)`：
   - `node` 全字段浅值比较（复用 `nodeValueEqual`）；
   - `detail` 已知字段值比较（`termination` 嵌套逐字段）；未知字段身份不同 ⇒ 保守 false；
   - `childDetail` 全字段身份/原语比较；
   - `vm` 只比较卡片实际读取的可见值（`rootId` / `order.length` / 父 displayName / `branchOf` 标签），VM 身份变化但可见值相同 ⇒ 可跳过；
   - `actions` 只按真值（卡片仅消费 `!!actions`）；回调按身份；`ClusterTreePanel` 内 `onRequestTerminate` 改 `useCallback` 稳定。
2. `ClusterTreeTrigger.ClusterTreePanelHost`：
   - `detailOf` 与 `childDetailWithTerminal` 各包 `useDeferredValue`；
   - 开关 `globalThis.__eureka_p5_detail_defer !== false`（默认 ON；false = 直接传原值，旧行为）；
   - `vm` / `layout` / `actions` / `selectedId` 不动。

### 红/绿（本轮机测）

- 旧行为对照：`NodeDetailCardImpl`（未 memo）同值新 detail 对象 ⇒ +1 次提交；memo 版同值 ⇒ 0 次。
- 分流 ON：紧急提交（`flushSync`）卡片提交计数不变、DOM 仍显示旧 detail；延迟 flush 后 +1，DOM 显示终态 detail（tools 7 / lastTool 更新）。
- 分流 OFF：紧急提交即 +1（旧行为）；后台延迟渲染同值被 memo 命中，不再 +1。
- 未知 detail 字段对象身份变化 ⇒ 保守 false ⇒ +1（防未来字段漏比）。

### 回归

- module12 新测试：`nodeDetailCardMemo.p5.test.tsx` **8/8**；全量 **553 passed / 3 failed**（3 项为改前基线：`domainParity.r9` dist 陈旧、`terminalViewFact` import.meta URL、`isNodeEdgeIncremental` 13>12）。
- module12 `pnpm typecheck`：RC=0。
- cherry `renderer-browser` 相关组：**10 files / 132 tests 全绿**（`AgentSessionMessages.historyPaging`、`ClusterTreeTrigger.*`、`NodeDetail*`、`R4CardJump`、`ClusterTreeDetail`、`detailUpdateMarks`）。
- cherry `typecheck:web`：RC=2，仅既有 `ClusterTreeNode.tsx:41 'canTerminateLifecycle' declared but never read`（与本轮无关）。

### 剩余风险

- **值比较漏判风险**：`vm` 只比较卡片当前读取的可见字段；若未来 NodeDetailCard 新增对 vm 的读取，必须同步扩展 `nodeDetailCardMemo.vmViewEqual`。未知 `detail` 字段对象身份变化已保守判 false，但同身份对象内部可变字段不会触发重渲染（与 React 身份语义一致）。
- **detailOf 非卡片消费者**：当前 `detailOf` 在模块12 Panel 内仅被 NodeDetailCard 使用（`ClusterTreePanel.tsx:378/400`），延迟仅影响卡片；host 内 `detailOf` 仍以原值参与 `childDetailWithTerminal` 计算。若未来有非卡片消费者直接消费 `detailOf`，需改为显式接收未延迟值，避免被本开关间接延迟。
- **跨节点选择瞬时旧 detail**：`useDeferredValue(childDetailWithTerminal)` 在切换选中节点时可能让新卡短暂沿用旧 detail 至延迟 flush（`useClusterChildDetail` 本身在 selection 变更首帧也保留旧 raw，属既有瞬态）。终态由延迟渲染收敛；若人类观感要求零瞬态，可加「selectedSessionId 变化时绕过 defer」的 guard。
- **生产构建**：cherry dev alias 指向模块12 `src`；若走 module12 `dist` 的构建路径，需重建 dist 才包含本轮实现。
- **task_id**：以拉起方（P5 renderer 收口 lead）记录为准；本叶未写 `current-note`。
