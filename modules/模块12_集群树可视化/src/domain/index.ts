/**
 * Module 12 domain public surface (R9 recovery, 2026-10-27).
 *
 * Pure domain: zero cherry/@renderer/@main imports.
 * Global state machine / arbitration / identity sources stay in cherry; this layer keeps
 * minimal local types and pure projections, with host-injected data (see R0_CONTRACT.md).
 *
 * Explicit re-export of every local domain module (A/B/C recovered in R9).
 * `clusterIso` is a pure barrel over `clusterIsoGeometry` + `clusterIsoLayout` (view
 * imports `baseLForWidth` / `layoutClusterIso` from it), so its export surface is
 * preserved here by exporting the two source modules directly — re-exporting both
 * `./clusterIso` and its sources would duplicate the same names and become ambiguous.
 */
export * from './arbitration'
export * from './state'
export * from './identity'
export * from './forest'
export * from './clusterTree'
export * from './clusterIsoGeometry'
export * from './clusterIsoLayout'
export * from './labelSolver'
export * from './navPath'
export * from './turnArchive'
export * from './governanceGroup'
export * from './rootInput'
export * from './time'
export * from './turnContinuation'
export * from './turnTimeline'
export * from './workTime'

// F701-a INT-W13: K-11 `TerminalView` public surface (host-side consumption; no parallel clone).
export { applyTerminalView } from './isObjectModel'
export type { TerminalViewLike, TerminalSnapshot, TerminalApplyResult } from './isObjectModel'
// F701-a INT-W13: pure `TerminalView` → cancelled/failed fact projection (fail-closed).
export { applyTerminalViewToFact } from './terminalViewFact'
export type {
  SessionStateTerminalLike,
  SessionStateViewLike,
  TerminalFactLike,
  TerminalViewFactResult,
  TerminalViewReason
} from './terminalViewFact'
// 模块17 #8：会话双态显式徽标（生命周期 × 传输标签，transport-never-terminal）。
export {
  DEFAULT_SESSION_TRANSPORT_CHANNELS,
  aggregateTransportHealth,
  computeSessionStatusView,
  lifecycleLabel,
  mapCommStateToTransport,
  transportLabel
} from './sessionStatusView'
export type {
  CommChannelSignal,
  CommChannels,
  CommState,
  Lifecycle,
  Liveness,
  SessionLifecycle,
  SessionStatusInput,
  SessionStatusView,
  SuspendKind,
  TransportHealth
} from './sessionStatusView'
// F701-a INT-W17: V2 confirmed fact run-dimension gate (1C `run_start_seq`; polarity A′).
export { decideV2FactRunGate } from './runGate'
export type {
  V2RunGateDecision,
  V2RunGateFactLike,
  V2RunGateInput,
  V2RunGateRunAffiliation,
  V2RunGateState,
  V2RunGateStateObsLike
} from './runGate'
