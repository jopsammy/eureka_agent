/**
 * H-13a · @eureka/hsg-ui 契约类型。
 *
 * 数据形态由 `test_reports/f37/hsg/h13/CONTRACT.md` 冻结：
 * - `hsg-ui-snapshot/v1` 的 `views` 必须原样来自 H-09 `ViewGraph.to_dict()`；
 * - `source / generated_at / seq / counts` 必须透传到 HUD；
 * - UI 不重算 fold / root / state / meaning / action。
 */

export type HsgUiSource = 'live' | 'archive'

export type HsgViewKind =
  | 'constellation'
  | 'task'
  | 'evidence'
  | 'time'
  | 'responsibility'

export type HsgZoomLevel = 'far' | 'mid' | 'near'

export interface HsgProofRef {
  claim: string | null
  evidence: string[]
  root: string | null
}

export interface HsgGraphNode {
  id: string
  kind: string
  label: string
  labels?: string[]
  color?: string | null
  impact?: number
  brightness?: number | null
  pulse?: boolean
  owner?: string | null
  timestamp?: string | null
  state?: Record<string, string> | null
  proof?: Partial<HsgProofRef> | null
  attributes?: Record<string, unknown>
}

export interface HsgGraphEdge {
  source: string
  target: string
  kind: string
  dashed?: boolean
  attributes?: Record<string, unknown>
}

export interface HsgViewGraph {
  view: string
  scope?: string | null
  scope_known?: boolean | null
  depth?: number
  nodes: HsgGraphNode[]
  edges: HsgGraphEdge[]
  root?: string | null
  omitted?: number
  note?: string
  legend?: Record<string, string>
  budget?: number
  node_count?: number
  edge_count?: number
  counts_by_kind?: Record<string, number>
  lines?: string[]
}

export interface HsgPushItem {
  key: string
  scope?: string
  claim_type?: string
  members?: number
  state?: Record<string, string>
  critical?: boolean
  hot?: boolean
  severity?: string
  condition?: string
  meaning?: string
  action?: string
  authority_ok?: boolean
  delta?: Record<string, unknown> | null
}

export interface HsgPushCard {
  boundary?: string
  at?: string | null
  ok: boolean
  status: string
  lines?: string[]
  items?: HsgPushItem[]
  total_clusters?: number
  total_leaves?: number
  state?: Record<string, string>
  remaining?: number
  note?: string
  root?: string | null
  proof_ref?: Record<string, unknown> | null
  budget?: number
  meaning?: string
  action?: string
  line_count?: number
  over_expected?: boolean
  over_reason?: string | null
  authority_insufficient?: number
}

export interface HsgUiCounts {
  active: number
  archived: number
  total: number
}

export interface HsgArchiveCluster {
  key: string
  scope?: string
  claim_type?: string
  members: number
  status_counts?: Record<string, number>
  bucket_counts?: Record<string, number>
}

export interface HsgArchiveClaim {
  id: string
  anchor_id?: string
  generation?: number
  scope?: string
  claim_type?: string
  status: 'archived'
  asserted_status?: string
  bucket?: string
  source_file?: string
  evidence_ref?: string
  evidence_hash?: string
  content_hash?: string
}

export interface HsgArchiveProjection {
  mode: 'archive'
  total: number
  root: string
  buckets?: Record<string, number>
  status_counts?: Record<string, number>
  clusters: HsgArchiveCluster[]
  claims: HsgArchiveClaim[]
  views: Record<HsgViewKind, HsgViewGraph> & Partial<Record<string, HsgViewGraph>>
}

export interface HsgUiSnapshot {
  schema: 'hsg-ui-snapshot/v1'
  source: HsgUiSource
  generated_at: string
  seq: number
  counts: HsgUiCounts
  views: Record<HsgViewKind, HsgViewGraph> & Partial<Record<string, HsgViewGraph>>
  push: HsgPushCard
  /** active=0 时必须提供的只读归档投影（additive；archive.total=0 才允许空态）。 */
  archive?: HsgArchiveProjection
}

export type HsgSnapshotLoader = () => Promise<HsgUiSnapshot>

/** `/api/summary` projection consumed by the trigger (V2a). */
export interface HsgSummary {
  schema: 'hsg-summary/v1'
  scope: string | null
  generated_at: string | null
  claims: number
  settled: number
  open: number
  unknown: number
  conflict: number
  critical_clusters: Array<{ key: string | null; reasons: string[] }>
  oracle: { status: string }
}

export type HsgTriggerState = 'ready' | 'unreachable' | 'stale'

export interface HsgHostCapabilities {
  openDocument?: boolean
  close?: boolean
}

export interface HsgOpenDocumentResult {
  ok: boolean
  reason?: string
  copied?: boolean
}
