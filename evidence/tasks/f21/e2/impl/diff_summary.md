# F21-E2 实施批 —— diff 摘要（改动行定位，2026-10-05）

> 基线：16 files / 138 tests 全绿（`baseline_before_e2_138.txt`）。
> 实施：B3 按需浮现（主）+ B2 可折叠（辅），CP2 定稿口径。

## 改动文件与行号

### 1. `modules/模块8_IDE协同面/src/idePanelStore.ts`（add-only，E1 字段零触碰）

| 行 | 内容 |
|---|---|
| :127-129 | `IdePanelState` 追加 `diffCollapsed` / `timelineCollapsed`（纯 UI 态注释，不入 public 契约） |
| :177-178 | 初始 state 补 `diffCollapsed: false, timelineCollapsed: false`（默认展开） |
| :385-393 | `setDiffCollapsed` / `setTimelineCollapsed` setter（E1 `setMarkdownPreview` 同款） |
| :423-424 | `resetForTest` 同步补齐两字段（测试隔离一致性） |

### 2. `modules/模块8_IDE协同面/src/IdePanel.tsx`（`:430-443` 分支内部，外层最大化条件未动）

| 行 | 内容 |
|---|---|
| :79 | store 解构追加 `diffCollapsed, timelineCollapsed` |
| :307-314 | `toggleDiffCollapsed` / `toggleTimelineCollapsed` 稳定回调（useCallback 空依赖，C 项 memo 纪律） |
| :445-460 | **B3+B2 diff 区**：外包 `(ctx?.affectedFiles?.length ?? 0) > 0`（ctx 通道判据——调研 §1.3 精化）；ZoneLabel → `CollapseHeader`（testid `ide-panel-diff-collapse`，data-collapsed）；`!diffCollapsed && MemoDiffPanel` |
| :464-481 | **B3+B2 时间线区**：外包 `(traces.length > 0 || watcherHealth.length > 0)`；新增 `CollapseHeader`（testid `ide-panel-timeline-collapse`）；`!timelineCollapsed && MemoTraceTimeline` |
| :701-729 | `CollapseHeader` styled.button（ZoneLabel 同款视觉 + cursor/hover）+ `CollapseArrow`（$collapsed 旋转箭头，styled-components transient prop） |

- 子组件空态（IdeDiffPanel/IdeTraceTimeline）保留兜底未动；`IdeEditorPane.tsx` 零触碰（E1 文件面）；编辑器 fontSize 维持 12（与 E3 终端 12px 对齐防倒挂——决策登记于变更档第二章）。

### 3. `modules/模块8_IDE协同面/src/__tests__/e2DefaultFace.test.tsx`（新增，16 用例永久回归资产）

I7 器械自检 1 + R1/R2 按需浮现红 3 + R3 有数据对照 5（绿 3 + 红 2）+ R4 折叠交互/持久/字段 4（红）+ R5 maximized 幂等 3（绿 1 + 红 2）。

## 红绿对照

| 跑 | 结果 | 证据 |
|---|---|---|
| RED（改前直证） | **11 failed / 5 passed**（红全可归因：stub 在场=占位实证 / 折叠头 null / store 字段 undefined；绿=对照基线） | `red_e2.txt` |
| GREEN（实施后） | **16 passed / 0 failed** | `green_e2.txt` |
| 全量回归 | **17 files / 154 passed / 0 failed**（138 基线 + 16 新增） | `full_suite_e2.txt` |
| typecheck | `tsc --noEmit` exit 0 | `typecheck.txt` |
