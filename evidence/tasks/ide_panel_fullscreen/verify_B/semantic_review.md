# fs1 · 叶 B 语义审查（独立，只读源码 + 测试）

> 任务 `ide-panel-fullscreen` / 模块8 / 2026-12-05 / 叶 B（独立验收）
> 审查对象：`src/IdePanel.tsx`、`src/IdeEditorPane.tsx`、`src/__tests__/fs1Fullscreen.test.tsx`
> 方法：人工读源码逐点核对 + 对上 spec.md §三设计基线与 §四必测项；对照 15 用例断言是否真实覆盖（非空转）。

## 结论

- **语义审查：PASS**。未发现与 spec §三基线冲突的语义偏差，也未发现测试假绿（断言空转 / 未真正覆盖）。
- 全部 9 项必测点均有对应断言且断言承载实质判据；五轴互斥与「脏组合零容忍」在代码层闭环。

## 逐项核对

### 1. 五轴互斥（editor/terminal/diff maximize × fullscreen） — PASS
- `toggleEditorMaximized`（IdePanel.tsx:509-516）：翻转自身，清 terminalMax/diffMax，并清 editorFull/terminalFull。
- `toggleTerminalMaximized`（518-524）：对称，清 editorMax/diffMax + 双全屏。
- `toggleDiffMaximized`（526-532）：翻转自身，清 editorMax/terminalMax + 双全屏。
- `toggleEditorFullscreen`（535-544）：进入置 editorMaximized=true、editorFullscreen=true，清 terminalFullscreen，并清 terminalMax/diffMax（进入时）；退出置两者=false。
- `toggleTerminalFullscreen`（547-556）：对称。
- **终端 tab maximize/restore 清全屏轴**：`maximizeTerminalBucketProp`（607-615）置 terminalMax、清 editorMax/diffMax + **清 editorFullscreen/terminalFullscreen**；`restoreTerminalFromTabProp`（616-619）清 terminalMax + **清 terminalFullscreen**。→ tab 路径亦清全屏轴，一致。

### 2. 退出全屏回普通全布局（maximized=false） — PASS
- 退出编辑器全屏：`toggleEditorFullscreen` 退出分支 `setEditorMaximized(false)`（539）。
- 退出终端全屏：`toggleTerminalFullscreen` 退出分支 `setTerminalMaximized(false)`（551）。
- 测试 FS1-E2（test:293-307）断言 `editorMaxBtn.data-maximized === 'false'`；FS1-T 退出断言 `data-terminal-maximized === 'false'`。

### 3. 全屏态点 maximize/还原无脏组合（fullscreen=true & maximized=false 零容忍） — PASS
- 遍历全部 maximized 写入点：所有 maximize 切换同时把对应 fullscreen 置 false（509-532）；两个全屏切换把 fullscreen 与 maximized 同步为同一 `next` 值（537-539 / 549-551）；tab maximize/restore 亦同向（609-618）。→ 不存在 `fullscreen=true 且 maximized=false` 的可达状态。
- 测试 FS1-X（362-382）分别验证「终端全屏→终端最大化(还原)」「编辑器全屏→编辑器最大化(还原)」结果为 `fullscreen=none 且 maximized=false`。

### 4. remount 复位（本地态不入 store） — PASS
- `editorFullscreen`/`terminalFullscreen` 为组件 `useState`（250-251），不入 store。
- 测试 FS1-R（411-428）断言 store 无 `editorFullscreen`/`terminalFullscreen` 自有属性，且 unmount→remount 后 `data-fullscreen=none` / `data-editor-fullscreen=false`。

### 5. 按钮无回调不渲染（向后兼容） — PASS
- `IdeEditorPane` 全屏按钮条件 `{onToggleFullscreen && (...)}`（IdeEditorPane.tsx:342-351），仅传回调才渲染；maximize 先例一致。
- 测试 FS1-P（432-436）真实 `IdeEditorPane` 不传 `onToggleFullscreen` → 查询结果 null。

### 6. 全屏隐藏 PanelHeader/ToolbarRow/ChipLegend；编辑器 toolbar 与终端头行保留 — PASS
- PanelHeader、ToolbarRow、ChipLegend 均被 `{!isFullscreen && (...)}` 包裹（IdePanel.tsx:1090-1104 / 1107-1122 / 1423-1429）。
- 编辑器 toolbar 位于 `IdeEditorPane` 内，`MemoEditorPane` 在 `EditorZone` 恒渲染（1238-1251）；编辑器全屏时 editorMax=false/terminalMax=false/diffMax=false，`EditorZone` 不隐藏（1238）→ toolbar 可见，退出按钮可达。
- 终端头行 `TerminalHeaderRow` 在终端全屏时 `$hidden={diffMaximized}`=false（1317-1320）→ 保留；测试 FS1-T（322-323）断言其存在且 `data-hidden=false`。
- 注：`IdeStatusBar`/`IdeSearchBar` 未隐藏——spec §三.1 仅点名 PanelHeader/ToolbarRow/ChipLegend 三个隐藏，未要求隐藏状态条/搜索条，故不构成偏差。

### 7. PanelContainer fixed / inset / 100vw / 100vh / z-index>=1000 — PASS
- `fullscreenOverlayStyle`（1079-1081）= `{position:'fixed', inset:0, top/left/right/bottom:0, width:'100vw', height:'100vh', zIndex:1200}`，isFullscreen 时作为 inline style 施加到 `PanelContainer`（1084-1088）。
- 测试 FS1-E（279-282）断言 `style.position=fixed`、`style.zIndex='1200'`、`width='100vw'`、`height='100vh'`；`inset:0` 亦在 style 对象内（测试未单独断言，代码层覆盖）。

### 8. 数据锚点（PanelContainer data-fullscreen / BodySplit 双全屏属性） — PASS
- `PanelContainer data-fullscreen={fullscreenAxis}`，`fullscreenAxis` 取 `'editor'|'terminal'|'none'`（1077、1087）。
- `BodySplit data-editor-fullscreen` / `data-terminal-fullscreen` = `'true'|'false'`（1230）。
- 与 spec §三.4 冻结锚点一致。

### 9. 全屏沿用既有最大化语义（保挂载 / 卸载） — PASS
- 编辑器全屏：editorMaximized=true → `{!editorMaximized && (...)}` 整块不渲染（终端/diff 卸载），树区 `{!editorMaximized && !terminalMaximized && !diffMaximized && <TreeZone>}` 卸载（1406），编辑器区本体常驻可见。测试 FS1-E 断言 terminal/diff stub null、tree null、editor 可见。
- 终端全屏：terminalMaximized=true → 编辑器区 `EditorZone $hidden`（display:none）保挂载（1238），树卸载（1406），diff 块 `!terminalMaximized` 不渲染；终端头行 + 折叠体（tabs 保留）渲染。测试 FS1-T 断言 editor 仍在 DOM 且 `data-hidden=true`、tree null、diff null、fold 非折叠、terminal header 保留。

## 假绿排查（断言空转 / 未真正覆盖）
- 逐用例检查：无空循环、无恒真断言；关键值均为具体字符串（'none'/'editor'/'terminal'/'true'/'false'/'fixed'/'1200'/'100vw'/'100vh'）或存在性断言。
- 15 用例中 2 个（FS1-I0 diff 前置、FS1-P 无回调）在 RED 阶段即通过——属负向/既有能力断言，符合设计，不构成假绿。
- 必测映射完备：默认态(FS1-D)、编辑器全屏进入(FS1-E)、退出(FS1-E2)、终端全屏进入/退出(FS1-T ×2)、五轴互斥(FS1-X ×5)、脏组合(FS1-X)、remount(FS1-R)、无回调不渲染(FS1-P) 全部覆盖。

## 未闭合 / 观察项（不影响 PASS 判定，供组 lead 参考）
1. jsdom 无布局：rect 覆盖窗口（spec §三.4 的 `getBoundingClientRect()`）不在通道 A 断言，归通道 B（MDLT 叶 D）live 验证；本审查不代其判。
2. 祖先 transform/containing block 可能使 fixed 不覆盖窗口（spec §三.4 风险兜底）——需叶 D live rect 实测确认，代码层已按 fixed+inset+100vw/vh 覆盖实现。
3. `inset:0` 在 (1079-1081) 的 style 对象中存在但测试未单点断言，属测试覆盖小缺口（非语义缺陷）。
