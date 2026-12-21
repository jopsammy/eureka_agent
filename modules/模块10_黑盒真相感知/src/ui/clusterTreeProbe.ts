/**
 * ui/clusterTreeProbe.ts——集群树（模块12）UI 观测面读数（2026-10-25，add-only）。
 *
 * 依赖边界（模块10 AGENTS.md §3.2）：**不 import 模块12 源码**——只读模块12 已冻结的
 * add-only DOM 机判锚。本文件保持零 Electron / 零 Node 特有 API（可注入 DocumentLike，
 * node 环境直接单测），且不含周期定时器（由既有 rendererReport 1Hz 节拍调用）。
 *
 * 诚实口径：
 * - 集群树 UI 锚点完全缺席 → 返回 null（上报器不写键，I3「未知即未知」）；
 * - 面板关闭 → open=false + 全零计数，绝不残留/伪造节点；
 * - 只读静态提示（title/aria-label）与 id/计数，不采集任何会话正文/提示词文本。
 */
import type { ClusterTreeBucket, ClusterTreeReading } from '../collector/types'

/** 最小 DOM 面（浏览器 Document/Element 结构兼容；测试用假 DOM 实现）。 */
export interface ClusterTreeElementLike {
  getAttribute(name: string): string | null
  querySelector(selector: string): ClusterTreeElementLike | null
  querySelectorAll(selector: string): ArrayLike<ClusterTreeElementLike>
}

export interface ClusterTreeDomLike {
  querySelector(selector: string): ClusterTreeElementLike | null
  querySelectorAll(selector: string): ArrayLike<ClusterTreeElementLike>
}

const BUCKETS: readonly ClusterTreeBucket[] = [
  'running',
  'blocked',
  'requested',
  'completed',
  'terminated',
  'unknown'
]

const BUCKET_SET = new Set<string>(BUCKETS)

const TRIGGER_SELECTOR = '[data-cluster-tree-trigger]'
const PANEL_SELECTOR = '[data-cluster-tree-panel]'
const PANEL_ROOT_SELECTOR = '[data-cluster-panel-root]'
const NODE_SELECTOR = '[data-cluster-node]'
const SELECTED_SELECTOR = '[data-cluster-node][data-selected="1"]'
const CARD_SELECTOR = '[data-cluster-card]'
const SOLVER_SELECTOR = '[data-cluster-solver="true"]'
const ARCHIVE_COUNT_SELECTOR = '[data-archive-history-count]'

function attr(el: ClusterTreeElementLike | null, name: string): string | null {
  if (el === null) return null
  const v = el.getAttribute(name)
  return v === null || v === '' ? null : v
}

function all(root: ClusterTreeElementLike, selector: string): ClusterTreeElementLike[] {
  const list = root.querySelectorAll(selector)
  const out: ClusterTreeElementLike[] = []
  for (let i = 0; i < list.length; i++) out.push(list[i])
  return out
}

function emptyBuckets(): Record<ClusterTreeBucket, number> {
  return { running: 0, blocked: 0, requested: 0, completed: 0, terminated: 0, unknown: 0 }
}

interface NodeProjection {
  id: string
  depth: string | null
  bucket: ClusterTreeBucket | null
  terminated: boolean
}

/**
 * 读取集群树 UI 真值。
 * @param doc 浏览器 document（或结构兼容的假 DOM）；null/undefined → null（不可判定）。
 * @returns 读数；集群树 UI 锚点完全缺席 → null（禁止伪造 present:false）。
 */
export function readClusterTree(doc: ClusterTreeDomLike | null | undefined): ClusterTreeReading | null {
  if (doc === null || doc === undefined) return null
  const trigger = doc.querySelector(TRIGGER_SELECTOR)
  const panelShell = doc.querySelector(PANEL_SELECTOR)
  const panelRoot = doc.querySelector(PANEL_ROOT_SELECTOR)
  // 锚点完全缺席 = UI 未挂载/未接线 → null（不写键），不是「观测到关闭」。
  if (trigger === null && panelShell === null && panelRoot === null) return null

  const present = panelShell !== null || panelRoot !== null
  const openAttr = attr(trigger, 'data-cluster-tree-open')
  const open = openAttr === 'true' || (trigger === null && present)
  const triggerStateRaw = attr(trigger, 'data-cluster-tree-trigger')
  const triggerState = triggerStateRaw === 'active' || triggerStateRaw === 'idle' ? triggerStateRaw : null
  const triggerTip = attr(trigger, 'title') ?? attr(trigger, 'aria-label')

  const scope = panelRoot ?? panelShell
  const nodes: NodeProjection[] = []
  const byId = new Map<string, NodeProjection>()
  if (present && open && scope !== null) {
    for (const el of all(scope, NODE_SELECTOR)) {
      const id = attr(el, 'data-cluster-node')
      if (id === null) continue
      let entry = byId.get(id)
      if (entry === undefined) {
        entry = { id, depth: null, bucket: null, terminated: false }
        byId.set(id, entry)
        nodes.push(entry)
      }
      const depth = attr(el, 'data-cluster-depth')
      if (depth !== null) entry.depth = depth
      const bucket = attr(el, 'data-cluster-bucket')
      if (bucket !== null && BUCKET_SET.has(bucket)) entry.bucket = bucket as ClusterTreeBucket
      if (attr(el, 'data-cluster-terminated') === 'true') entry.terminated = true
    }
  }

  const buckets = emptyBuckets()
  let terminalFactsCount = 0
  for (const n of nodes) {
    if (n.bucket !== null) buckets[n.bucket] += 1
    if (n.terminated) terminalFactsCount += 1
  }

  let activeRootId: string | null = null
  for (const n of nodes) {
    if (n.depth === '0') {
      activeRootId = n.id
      break
    }
  }
  if (activeRootId === null && present && open && scope !== null) {
    activeRootId = attr(scope.querySelector(SOLVER_SELECTOR), 'data-cluster-node')
  }

  let selectedNodeId: string | null = null
  if (present && open && scope !== null) {
    selectedNodeId =
      attr(scope.querySelector(SELECTED_SELECTOR), 'data-cluster-node') ??
      attr(scope.querySelector(CARD_SELECTOR), 'data-cluster-card')
  }

  let archivedSnapshotCount = 0
  if (present && open && scope !== null) {
    const raw = attr(scope.querySelector(ARCHIVE_COUNT_SELECTOR), 'data-archive-history-count')
    if (raw !== null) {
      const n = Number.parseInt(raw, 10)
      if (Number.isFinite(n) && n >= 0) archivedSnapshotCount = n
    }
  }

  return {
    present,
    open,
    triggerState,
    triggerTip,
    activeRootId,
    nodeCount: nodes.length,
    runningCount: buckets.running,
    terminatedCount: buckets.terminated,
    selectedNodeId,
    terminalFactsCount,
    archivedSnapshotCount,
    buckets
  }
}
