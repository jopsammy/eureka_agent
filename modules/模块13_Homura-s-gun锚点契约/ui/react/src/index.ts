/**
 * H-13a · @eureka/hsg-ui 公开导出面（CONTRACT.md 冻结）。
 *
 * - `HsgEntry`：trigger + overlay 完整产品入口（default + named）；
 * - `HsgOverlay`：overlay shell（测试/宿主可单独挂载）；
 * - `HsgButton`：仅 trigger；
 * - 类型 `HsgUiSnapshot` / `HsgUiSource`。
 *
 * 禁止 cherry 侧 import `ui/react/src`；H-13b 只经 `@eureka/hsg-ui` alias 消费 dist。
 */
export { HsgEntry, default } from './components/HsgEntry'
export type { HsgEntryProps } from './components/HsgEntry'
export { HsgOverlay } from './components/HsgOverlay'
export type { HsgOverlayProps } from './components/HsgOverlay'
export { HsgButton } from './components/HsgButton'
export type { HsgButtonProps } from './components/HsgButton'

export type {
  HsgUiSnapshot,
  HsgUiSource,
  HsgUiCounts,
  HsgViewKind,
  HsgZoomLevel,
  HsgViewGraph,
  HsgGraphNode,
  HsgGraphEdge,
  HsgProofRef,
  HsgPushCard,
  HsgPushItem,
  HsgSnapshotLoader,
  HsgArchiveProjection,
  HsgArchiveCluster,
  HsgArchiveClaim,
  HsgSummary,
  HsgTriggerState,
  HsgHostCapabilities,
  HsgOpenDocumentResult
} from './types'

export { HSG_OVERLAY_Z, HSG_HUD_HEIGHT } from './theme'
export {
  assertSnapshot,
  getBundledSnapshot,
  selectRenderSnapshot,
  isArchiveRender,
  SnapshotContractError
} from './snapshot'
export { buildScene, buildSceneSafe, badgeValues, budgetLabel } from './scene'
export type { Scene, SceneNode, SceneEdge, SceneDetail, SceneBudget, SceneTab } from './scene'
export {
  createUiState,
  setView,
  setZoom,
  drillDown,
  goBack,
  resetView,
  zoomBy,
  VIEW_KINDS,
  VIEW_META,
  ZOOM_LEVELS
} from './state'
export type { UiState } from './state'
export { layoutFor, layoutKindFor } from './layout'
export type { LayoutKind, Point } from './layout'
