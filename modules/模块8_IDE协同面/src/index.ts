/**
 * 模块8_IDE协同面 入口（S4.5 T14.5）。
 *
 * 导出面：idepanel 全部面板组件 + store + refChip 纯函数 + monaco 加载器 +
 * 宿主依赖注入面（deps）+ IPC 类型化访问面（hostApi）+ 治理词表与类型投影
 * （governance 子路径同款，供 cherry 主进程/preload 纯消费）。
 */
export * from './types'
export * from './governance'
export * from './deps'
export * from './hostApi'
export * from './refChip'
export * from './idePanelContext'
export * from './idePanelStore'
export * from './activityProbe'
export * from './monacoLoader'
export { IdePanel, type IdePanelProps } from './IdePanel'
export { IdePanelDock, type IdePanelDockProps } from './IdePanelDock'
export { IdeEditorPane, IDE_REVEAL_LINE_CLASS, type IdeEditorPaneProps } from './IdeEditorPane'
export { IdeDiffPanel, type IdeDiffPanelProps } from './IdeDiffPanel'
export { IdeDiffView, type IdeDiffViewProps } from './IdeDiffView'
export { IdeFileTree, IDE_REF_DRAG_MIME, treeNodesToDataNodes, type IdeFileTreeProps } from './IdeFileTree'
export { IdeSearchBar, type IdeSearchBarProps } from './IdeSearchBar'
export { IdeStatusBar } from './IdeStatusBar'
export { IdeTerminal, writeTerminalFrame, type IdeTerminalProps } from './IdeTerminal'
export { IdeHumanTerminal, type IdeHumanTerminalProps } from './IdeHumanTerminal'
export { IdeTerminalTabs, truncateTerminalCommand, type IdeTerminalTabsProps } from './IdeTerminalTabs'
// M3-B：IdeTraceTimeline 下线（组件删除）——时间线呈现面退役；降级可见性由
// IdeStatusBar 治理信号条承接（见变更档 20261008_模块8_时间线下线与diff认知重造.md）。
export { useIdeRefChips, type IdeRefChips } from './RefChipsBar'
