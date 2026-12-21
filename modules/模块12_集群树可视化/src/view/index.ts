/** Module 12 view public surface (recovered 2026-10-26). */
export { buildClusterNavChain, ClusterTreePanel } from './ClusterTreePanel'
export type { ClusterTreePanelProps } from './ClusterTreePanel'
export { NodeActionPanel } from './NodeActionPanel'
export type { NodeActionPanelProps } from './NodeActionPanel'
export { NodeDetailCard } from './NodeDetailCard'
export type { NodeDetailCardProps } from './NodeDetailCard'
export {
  clusterCamSnapshot,
  clusterFsSnapshot,
  fitClusterCam,
  publishClusterCam,
  registerClusterCamCommands,
  resetClusterCamFocus,
  setClusterFs,
  subscribeClusterCam,
  subscribeClusterFs,
  toggleClusterFs,
  zoomClusterCamBy
} from './ClusterTreeHudStore'
export type { ClusterCamCommands, ClusterCanvasCamState } from './ClusterTreeHudStore'
export { CLUSTER_INSET_BOTTOM, CLUSTER_INSET_TOP } from './ClusterTreeHudMeta'
export type { ClusterScene, ClusterTreeTurnMeta } from './ClusterTreeHudMeta'
export { G4_TOKENS } from './CubeNode'
export type { ClusterChildDetail, ClusterTerminateScope, ClusterTreeActions, NodeDetailSource, RootTerminalRecord, TerminalRecord, TerminalRecordLike, TerminalRecordScope, TerminalReasonCode } from './types'
export type {
  AffectedRun,
  CascadeEntry,
  RunAffectCause,
  RunAffectState,
  TargetTurnSource,
  TerminalRecordRunFields
} from './types'
export { SubtreeActivityProvider, useSubtreeActivityOf } from './NodeActionPanel'
export type { SubtreeActivityLookup } from './NodeActionPanel'
// 已废弃、无消费者（2026-11-02 r4 起）：③-01 改为**根立方体** preparing 呼吸
// （`data-r9-root-breathing`，见 `CubeNode.tsx`）；入口 chip 呼吸唯一由 `clusterActivity` 决定。
// 保留导出仅为历史兼容（@deprecated），不得再接线。
export { deriveEntryBreathing, deriveGeneratingForPhase, deriveRootPhase, rootPhaseLabel } from './rootPhase'
export type { RootPhase, RootPhaseGeneratingInput, RootPhaseInput } from './rootPhase'
// r5（2026-11-03）：根相位进度证据（消费点 add-only；`assistantText` 由宿主注入）。
export {
  PROGRESS_EVIDENCE_ORDER,
  deriveRootPhaseFromEvidence,
  hasProgressEvidence,
  progressEvidenceKinds,
  refineRootPhase
} from './rootPhase'
export type { ProgressEvidence } from './rootPhase'
// r6：ghost→real 真同帧替换（ghost 延续 + overlap 一帧；不改 ghost 状态机）。
export {
  SWAP_CARRY_MAX_MS,
  SWAP_FRAME_BUDGET_MS,
  SWAP_HOLD_MAX_MS,
  childKernelOfIntentKey,
  childSessionOfIntentKey,
  composeRenderedPlacements,
  planReplacement
} from './swapHold'
export type {
  GhostPlacementLike,
  GhostRecord,
  PlanReplacementInput,
  PlanReplacementResult,
  ReplacementMark
} from './swapHold'
export {
  GHOST_FADE_MS,
  GHOST_HOVER_COPY,
  GHOST_HOVER_COPY_CYCLE_MS,
  GHOST_MIN_DWELL_MS,
  GHOST_REVEAL_DELAY_MS,
  GHOST_SLOT_STEP_X,
  GHOST_TIMEOUT_MS,
  SAME_INTENT_COEXIST_WINDOW_MS,
  anchorOf,
  createGhostState,
  ghostSlotDx,
  ghostSlotPlacement,
  ingestCancelled,
  ingestIntent,
  ingestStart,
  isIntentCancelledLike,
  isIntentFrameLike,
  isStartFrameLike,
  mountedGhosts,
  pendingIntentCount,
  tickGhosts
} from './intentGhosts'
export type {
  GhostSlotAnchor,
  IntentCancelledLike,
  IntentFrameLike,
  IntentGhostState,
  IntentGhostVM,
  KernelToCherryIdMap,
  StartFrameLike,
  StartIngestResult
} from './intentGhosts'
export { makeReuseInstanceId, planUsageInstances } from './usageInstances'
export type {
  UsageChildInput,
  UsageEdge,
  UsageInstance,
  UsageInstanceId,
  UsageInstancePlan,
  UsageOriginFallback,
  UsagePlanInput,
  UsageTaskUsageInput,
  UsageTurnInput
} from './usageInstances'
export { annotateUsageNodes } from './usageView'
export type { UsageNodeAnnotation } from './usageView'
export { ClusterIntentGhost } from './ClusterIntentGhost'
export type { ClusterIntentGhostProps, IntentGhostPlacement } from './ClusterIntentGhost'
// P5 叶 G：per-node 终止事实 external store（宿主写 diff；节点/标签按 id 订阅）。
export {
  __resetNodeFactsStoreForTests,
  applyStoreFirstTerminalFacts,
  getNodeFact,
  getNodeFactsCount,
  isNodeFactsStoreActive,
  isNodeFactsStoreEnabled,
  isP5StoreFirstEnabled,
  isUsableNodeFact,
  mergeNodeFacts,
  setNodeFacts,
  subscribeNodeFacts,
  subscribeNodeFactsAll,
  useNodeFact,
  useNodeFactsCount
} from './nodeFactsStore'
export type { NodeFact, NodeFacts, StoreFirstTerminalFact } from './nodeFactsStore'
export type { IsTerminalFact } from './ClusterTreeCanvas'
// 模块17 #8：双态显式徽标（生命周期徽标 + 传输标签；断开不渲染 failed，无「重来」）。
export { SessionStatusStrip } from './SessionStatusStrip'
export type { SessionStatusStripProps } from './SessionStatusStrip'
