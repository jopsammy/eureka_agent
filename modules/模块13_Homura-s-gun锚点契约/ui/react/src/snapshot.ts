/**
 * H-13a · bundled 快照入口。
 *
 * 数据源 = H-13c 产出的 `ui/snapshots/live_snapshot.json`（`hsg-ui-snapshot/v1`）。
 * 这里做**静态 import**：P0 不依赖 8779 / 不 fetch、不造 fixture、不重算
 * fold / root / state / meaning。
 *
 * archive 扩展（additive）：`counts.active=0` 时必须提供只读 `archive`；
 * `archive.total>0` 时 claims / clusters / 五视图必须非空且 `status=archived`，
 * 否则显式报错（不 fixture、不把 archived 写成 active）。
 */
import bundled from '../../snapshots/live_snapshot.json'
import type { HsgArchiveProjection, HsgUiSnapshot, HsgViewKind, HsgViewGraph } from './types'
import { VIEW_KINDS } from './state'

const REQUIRED_VIEWS: HsgViewKind[] = [...VIEW_KINDS]
const FORBIDDEN_ARCHIVED_LABELS = new Set(['active', 'supported'])

export class SnapshotContractError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'SnapshotContractError'
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function assertCount(value: unknown, field: string): number {
  if (typeof value !== 'number' || !Number.isFinite(value) || value < 0) {
    throw new SnapshotContractError(`snapshot.counts.${field} must be a non-negative number`)
  }
  return value
}

function assertRoot(value: unknown, field: string): string {
  if (typeof value !== 'string' || value === '') {
    throw new SnapshotContractError(`${field} must be a non-empty string`)
  }
  return value
}

function assertViewGraphs(value: unknown, field: string, requireNonEmpty: boolean): void {
  if (!isRecord(value)) {
    throw new SnapshotContractError(`${field} must be an object`)
  }
  for (const kind of REQUIRED_VIEWS) {
    const graph = value[kind]
    if (!isRecord(graph)) {
      throw new SnapshotContractError(`${field}.${kind} is missing`)
    }
    if (!Array.isArray(graph.nodes) || !Array.isArray(graph.edges)) {
      throw new SnapshotContractError(`${field}.${kind}.nodes/edges must be arrays`)
    }
    if (requireNonEmpty && graph.nodes.length === 0) {
      throw new SnapshotContractError(`${field}.${kind} must be non-empty for archive.total > 0`)
    }
    if (requireNonEmpty) {
      for (const node of graph.nodes) {
        if (!isRecord(node)) {
          throw new SnapshotContractError(`${field}.${kind}.nodes[] must be objects`)
        }
        const labels = Array.isArray(node.labels) ? node.labels : []
        for (const label of labels) {
          if (typeof label === 'string' && FORBIDDEN_ARCHIVED_LABELS.has(label.toLowerCase())) {
            throw new SnapshotContractError(
              `${field}.${kind} contains forbidden label '${label}' (archive must stay archived, never active/SUPPORTED)`
            )
          }
        }
      }
    }
  }
}

function assertArchive(value: unknown, counts: { active: number; archived: number }): HsgArchiveProjection {
  if (!isRecord(value)) {
    throw new SnapshotContractError('snapshot.archive must be an object when counts.active = 0')
  }
  if (value.mode !== 'archive') {
    throw new SnapshotContractError("snapshot.archive.mode must be 'archive'")
  }
  const total = value.total
  if (typeof total !== 'number' || !Number.isFinite(total) || total < 0) {
    throw new SnapshotContractError('snapshot.archive.total must be a non-negative number')
  }
  if (total !== counts.archived) {
    throw new SnapshotContractError(
      `snapshot.archive.total (${total}) must equal counts.archived (${counts.archived})`
    )
  }
  assertRoot(value.root, 'snapshot.archive.root')
  if (!Array.isArray(value.clusters)) {
    throw new SnapshotContractError('snapshot.archive.clusters must be an array')
  }
  if (!Array.isArray(value.claims)) {
    throw new SnapshotContractError('snapshot.archive.claims must be an array')
  }
  if (total > 0) {
    if (value.claims.length !== total) {
      throw new SnapshotContractError(
        `snapshot.archive.claims length (${value.claims.length}) must equal archive.total (${total})`
      )
    }
    if (value.clusters.length === 0) {
      throw new SnapshotContractError('snapshot.archive.clusters must be non-empty when archive.total > 0')
    }
    for (const claim of value.claims) {
      if (!isRecord(claim)) {
        throw new SnapshotContractError('snapshot.archive.claims[] must be objects')
      }
      if (claim.status !== 'archived') {
        throw new SnapshotContractError(
          `snapshot.archive.claims[].status must be 'archived' (got ${String(claim.status)})`
        )
      }
    }
    assertViewGraphs(value.views, 'snapshot.archive.views', true)
    const views = value.views as Record<string, Record<string, unknown>>
    const constellation = views.constellation
    const constellationNodes = Array.isArray(constellation.nodes) ? constellation.nodes : []
    const anchorCount = constellationNodes.filter(
      (node) => isRecord(node) && node.kind === 'anchor'
    ).length
    if (anchorCount !== total) {
      throw new SnapshotContractError(
        `snapshot.archive.views.constellation must contain ${total} anchor gems (got ${anchorCount})`
      )
    }
  } else {
    if (value.claims.length !== 0 || value.clusters.length !== 0) {
      throw new SnapshotContractError('snapshot.archive.total=0 requires empty claims/clusters')
    }
    if (value.views !== undefined) {
      assertViewGraphs(value.views, 'snapshot.archive.views', false)
    }
  }
  return value as unknown as HsgArchiveProjection
}

function assertActiveViewGraphs(value: unknown): asserts value is Record<string, HsgViewGraph> {
  if (!isRecord(value)) {
    throw new SnapshotContractError('snapshot.views must be an object')
  }
  for (const kind of REQUIRED_VIEWS) {
    const graph = value[kind]
    if (!isRecord(graph)) {
      throw new SnapshotContractError(`snapshot.views.${kind} is missing`)
    }
    // nodes/edges 的数组形态由 scene.buildSceneSafe 在**视图级**兜底：
    // 单视图损坏 => 「视图不可用：<kind>」并清空旧画布，而不是整份快照不可用。
  }
}

export function assertSnapshot(value: unknown): HsgUiSnapshot {
  if (!isRecord(value)) {
    throw new SnapshotContractError('snapshot must be an object')
  }
  if (value.schema !== 'hsg-ui-snapshot/v1') {
    throw new SnapshotContractError(
      `snapshot.schema must be 'hsg-ui-snapshot/v1' (got ${String(value.schema)})`
    )
  }
  if (value.source !== 'live' && value.source !== 'archive') {
    throw new SnapshotContractError("snapshot.source must be 'live' or 'archive'")
  }
  if (typeof value.generated_at !== 'string' || value.generated_at === '') {
    throw new SnapshotContractError('snapshot.generated_at must be a non-empty ISO-8601 string')
  }
  if (typeof value.seq !== 'number' || !Number.isFinite(value.seq)) {
    throw new SnapshotContractError('snapshot.seq must be a number')
  }
  if (!isRecord(value.counts)) {
    throw new SnapshotContractError('snapshot.counts must be an object')
  }
  const counts = {
    active: assertCount(value.counts.active, 'active'),
    archived: assertCount(value.counts.archived, 'archived'),
    total: assertCount(value.counts.total, 'total')
  }
  if (counts.active + counts.archived !== counts.total) {
    throw new SnapshotContractError(
      `snapshot.counts must satisfy active + archived = total (${counts.active} + ${counts.archived} != ${counts.total})`
    )
  }

  assertActiveViewGraphs(value.views)

  if (!isRecord(value.push)) {
    throw new SnapshotContractError('snapshot.push must be an object')
  }
  if (typeof value.push.ok !== 'boolean' || typeof value.push.status !== 'string') {
    throw new SnapshotContractError('snapshot.push.ok/status are required')
  }

  if (counts.active === 0) {
    if (!isRecord(value.archive)) {
      throw new SnapshotContractError(
        'snapshot.archive is required when counts.active = 0 (archive 86 must be visualised, no fixture)'
      )
    }
    assertArchive(value.archive, counts)
  } else if (value.archive !== undefined) {
    // live 快照若带 archive 扩展，同样校验，防止把 archived 写活。
    assertArchive(value.archive, counts)
  }

  return value as unknown as HsgUiSnapshot
}

/** bundled 快照（已在模块加载期做契约校验；缺失/违约即抛错）。 */
export const BUNDLED_SNAPSHOT: HsgUiSnapshot = assertSnapshot(bundled)

export function getBundledSnapshot(): HsgUiSnapshot {
  return BUNDLED_SNAPSHOT
}

/**
 * 选择 UI 实际渲染的视图集：
 * - `source=archive` 且 archive.total>0：使用 `archive.views`（独立只读归档投影）；
 * - 否则使用 active `views`。
 * 不修改快照本身，仅返回一个视图替换后的只读视图对象。
 */
export function selectRenderSnapshot(snapshot: HsgUiSnapshot): HsgUiSnapshot {
  if (snapshot.source === 'archive' && snapshot.archive && snapshot.archive.total > 0) {
    return { ...snapshot, views: snapshot.archive.views }
  }
  return snapshot
}

export function isArchiveRender(snapshot: HsgUiSnapshot | null | undefined): boolean {
  return Boolean(snapshot && snapshot.source === 'archive' && snapshot.archive && snapshot.archive.total > 0)
}
