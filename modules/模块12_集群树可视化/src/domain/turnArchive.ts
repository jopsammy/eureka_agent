/**
 * R3-1（W1-β / G3 回合/治理组）：H3=D 回合归档 VM（turnArchive）。
 *
 * 契约真相源：
 * - `test_reports/f27/v10_3_contract/m13/contract.md` §2.1（CORE-C1 / H3=D，T1~T7 + 字段表）
 * - `test_reports/f27/redesign/v10.3-frozen/NOTES.md` §6（当前回合钉住卡 / M0/M1/M2 / 历史只读）
 * - `.trae/documents/20261024_模块0_R2R3终止与回合治理批.md` §2.1 R3-1
 *
 * 纪律（只读消费 + 不新增状态源）：
 * - 本模块**只做派生视图**：回合分组完全由 `ClusterTreeNodeVM.originInputId` 决定；
 *   `createdAt` **只作 history 排序辅助**，不参与 origin 分组。
 * - 无根用户输入证据 ⇒ `currentOrigin=null`、`currentTurn=null`、节点显式进 `unassignedNodeIds`
 *   （**禁止伪造 origin**）。
 * - **禁止** `turnKey` / `turn_key` / `round_*` 存储键（H3=D / R-M13-12）。
 * - 快照一律深拷贝 + 递归冻结（只读）；不改输入、不与 live vm 共享引用。
 * - 跨原点**业务节点** id 交集必须为 0：history 与当前回合混合、或 history 内节点归属冲突 ⇒ fail-loud。
 *   会话根 id（同一会话跨回合恒定，代表会话身份而非回合业务产物）**不计入**该交集，
 *   详见 `intersectTurnIds`。
 *
 * 变更文档：`.trae/documents/20261024_模块0_R2R3终止与回合治理批.md` §2.1 R3-1
 * 证据：`test_reports/f27/r2r3/g3/r3_1/`（RED 先证 + GREEN 全绿 + run_meta.json）
 */
import type { ClusterTreeVM } from './clusterTree'

export class TurnArchiveError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'TurnArchiveError'
  }
}

/** 已归档回合（只读）：origin 分组 + 快照。 */
export interface TurnArchiveRecord {
  originInputId: string | null
  rootInputSummary: string
  /** 排序辅助（null = 未知，排末尾）；**不参与 origin 分组**。 */
  createdAt: string | null
  nodeIds: readonly string[]
  /** 深拷贝 + 递归冻结的只读快照。 */
  snapshot: ClusterTreeVM
}

/** 当前回合视图（派生，不存储）。 */
export interface TurnGroupVM {
  originInputId: string | null
  nodeIds: string[]
  /** 组根：rootId 若在组内，否则首节点；空组为 null。 */
  rootId: string | null
  createdAt: string | null
  newTurn: boolean
  syntheticContinuation: boolean
}

export interface TurnArchiveVM {
  currentOrigin: string | null
  currentTurn: TurnGroupVM | null
  history: readonly TurnArchiveRecord[]
  /** 回放用只读快照（深拷贝 + 递归冻结；与 live vm 不共享引用）。 */
  replay: ClusterTreeVM | null
  /** 显式无原点节点（originSource='unassigned'）；不伪造归属。 */
  unassignedNodeIds: string[]
}

export interface BuildTurnArchiveInput {
  vm: ClusterTreeVM
  /** 根用户输入消息 id（因果原点）；缺省时取根节点非空 originInputId。 */
  rootInputId?: string | null
  history?: readonly TurnArchiveRecord[]
  replayOf?: ClusterTreeVM | null
  /** 排序辅助读取面（仅对组根 id 调用）；缺省 → null。 */
  createdAtOf?: (id: string) => string | null | undefined
  /** 当前回合原始任务摘要（由调用方与 `createTurnSnapshot` 共用；本 VM 不承载该字段）。 */
  rootInputSummary?: string
  /** 当前回合 createdAt 兜底（`createdAtOf` 无值时使用）。 */
  createdAt?: string | null
}

// ============ 深拷贝 + 递归冻结 ============

const clonePlain = <T>(value: T): T => {
  if (value === null || typeof value !== 'object') return value
  if (Array.isArray(value)) return value.map((item) => clonePlain(item)) as unknown as T
  const out: Record<string, unknown> = {}
  for (const [key, child] of Object.entries(value as Record<string, unknown>)) {
    out[key] = clonePlain(child)
  }
  return out as T
}

const freezeDeep = (value: unknown): void => {
  if (value === null || typeof value !== 'object') return
  Object.freeze(value)
  for (const child of Object.values(value as Record<string, unknown>)) freezeDeep(child)
}

/** 深拷贝后递归冻结（只读；不原地改输入、不与输入共享引用）。 */
export const deepFreezeTree = (vm: ClusterTreeVM): ClusterTreeVM => {
  const copy = clonePlain(vm)
  freezeDeep(copy)
  return copy
}

// ============ 内部辅助 ============

const nonEmptyId = (value: string | null | undefined): string | null =>
  typeof value === 'string' && value.trim() !== '' ? value : null

/** 同一原点的业务节点（originSource='unassigned' 永不成组——显式缺失不伪造）。 */
const groupNodeIdsOf = (vm: ClusterTreeVM, originInputId: string | null): string[] => {
  if (originInputId === null) return []
  return vm.order.filter((id) => {
    const node = vm.nodes[id]
    return !!node && node.originInputId === originInputId && node.originSource !== 'unassigned'
  })
}

const intersectIds = (a: readonly string[], b: readonly string[]): string[] => {
  const setB = new Set(b)
  return a.filter((id) => setB.has(id))
}

/**
 * 跨回合节点交集（**会话根除外**）。
 *
 * 根节点 = 会话身份，同一会话的所有回合共享同一 `rootId`（`buildClusterTree` 令根
 * `originInputId = rootInputId`）。真实同会话连续回合的快照必然都包含该根 id，
 * 若把根计入 fail-loud 交集，第一笔真实历史就会让 `buildTurnArchive` 抛错。
 * 业务子节点（回合实际产物）仍严格 0 交集，保持 fail-loud。
 */
const intersectTurnIds = (a: readonly string[], b: readonly string[], rootIds: readonly string[]): string[] => {
  const roots = new Set(rootIds)
  return intersectIds(a, b).filter((id) => !roots.has(id))
}

// ============ 快照 ============

/**
 * 生成单个回合的只读快照记录。
 * - `originInputId` 非空：`nodeIds` = 该原点的业务节点（unassigned 不入组）；
 * - `originInputId` 为 null：`nodeIds=[]`（无原点不成组，禁止伪造归属）。
 * - `rootInputSummary` 缺省 → 空串；`createdAt` 缺省 → null（不以当前时间伪造）。
 */
export const createTurnSnapshot = (input: {
  vm: ClusterTreeVM
  originInputId: string | null
  rootInputSummary?: string
  createdAt?: string | null
}): TurnArchiveRecord => {
  const nodeIds = Object.freeze([...groupNodeIdsOf(input.vm, input.originInputId)]) as unknown as readonly string[]
  const record: TurnArchiveRecord = {
    originInputId: input.originInputId,
    rootInputSummary: input.rootInputSummary ?? '',
    createdAt: input.createdAt ?? null,
    nodeIds,
    snapshot: deepFreezeTree(input.vm)
  }
  return Object.freeze(record)
}

// ============ 归档 VM ============

const normalizeRecord = (record: TurnArchiveRecord): TurnArchiveRecord =>
  Object.freeze({
    originInputId: record.originInputId,
    rootInputSummary: record.rootInputSummary,
    createdAt: record.createdAt ?? null,
    nodeIds: Object.freeze([...record.nodeIds]) as unknown as readonly string[],
    // 深拷贝 + 递归冻结：history 记录只读，且不与调用方输入共享引用。
    snapshot: deepFreezeTree(record.snapshot)
  })

/** createdAt 降序（null 最后）；同值保持输入稳定序。 */
const sortHistoryDesc = (records: readonly TurnArchiveRecord[]): TurnArchiveRecord[] =>
  records
    .map((record, index) => ({ record, index }))
    .sort((a, b) => {
      const ca = a.record.createdAt
      const cb = b.record.createdAt
      if (ca === null && cb === null) return a.index - b.index
      if (ca === null) return 1
      if (cb === null) return -1
      if (ca === cb) return a.index - b.index
      return ca < cb ? 1 : -1 // ISO8601 字典序 = 时间序；降序
    })
    .map((entry) => entry.record)

/**
 * 构建回合归档视图（当前回合 / 历史 / 回放 / 未分配节点）。
 *
 * 不变量：
 * - `currentOrigin`：非空 `rootInputId` → 根节点非空 `originInputId` → null；
 * - `currentTurn`：origin 非空时按原点分组；origin 为 null 时显式 `null`；
 * - `history`：`createdAt` 降序（null 最后），跨原点节点交集为 0（否则 `TurnArchiveError`）；
 * - `replay`：`replayOf ?? vm` 的深拷贝 + 递归冻结；
 * - 输出对象与快照冻结；不改输入。
 */
export const buildTurnArchive = (input: BuildTurnArchiveInput): TurnArchiveVM => {
  const vm = input.vm
  const rootInputId = nonEmptyId(input.rootInputId)
  const rootNode = vm.nodes[vm.rootId]
  const currentOrigin = rootInputId ?? nonEmptyId(rootNode?.originInputId) ?? null

  const unassignedNodeIds = vm.order.filter((id) => vm.nodes[id]?.originSource === 'unassigned')

  let currentTurn: TurnGroupVM | null = null
  if (currentOrigin !== null) {
    const nodeIds = groupNodeIdsOf(vm, currentOrigin)
    const rootId = nodeIds.includes(vm.rootId) ? vm.rootId : (nodeIds[0] ?? null)
    const groupRoot = rootId === null ? undefined : vm.nodes[rootId]
    const createdAt = (rootId === null ? undefined : input.createdAtOf?.(rootId)) ?? input.createdAt ?? null
    currentTurn = Object.freeze({
      originInputId: currentOrigin,
      nodeIds: Object.freeze([...nodeIds]) as unknown as string[],
      rootId,
      createdAt,
      newTurn: groupRoot?.newTurn === true,
      syntheticContinuation: groupRoot?.syntheticContinuation === true
    })
  }

  const history = (input.history ?? []).map((record) => normalizeRecord(record))

  // 跨原点隔离（fail-loud，不静默混合实时/历史）
  for (const record of history) {
    if (record.originInputId === currentOrigin) {
      throw new TurnArchiveError(
        `buildTurnArchive: history 记录 originInputId(${String(record.originInputId)}) 与当前回合相同——历史与实时不得混树`
      )
    }
    if (currentTurn) {
      const overlap = intersectTurnIds(record.nodeIds, currentTurn.nodeIds, [vm.rootId, record.snapshot.rootId])
      if (overlap.length > 0) {
        throw new TurnArchiveError(
          `buildTurnArchive: history 记录与当前回合节点交集非 0（${overlap.join(',')}）——跨原点业务节点 id 交集必须为 0`
        )
      }
    }
  }
  for (let i = 0; i < history.length; i += 1) {
    for (let j = i + 1; j < history.length; j += 1) {
      const overlap = intersectTurnIds(history[i].nodeIds, history[j].nodeIds, [
        history[i].snapshot.rootId,
        history[j].snapshot.rootId
      ])
      if (overlap.length > 0) {
        throw new TurnArchiveError(
          `buildTurnArchive: 历史记录 ${String(history[i].originInputId)} 与 ${String(history[j].originInputId)} 节点交集非 0（${overlap.join(',')}）——跨原点业务节点 id 交集必须为 0`
        )
      }
    }
  }

  return Object.freeze({
    currentOrigin,
    currentTurn,
    history: Object.freeze(sortHistoryDesc(history)),
    replay: deepFreezeTree(input.replayOf ?? vm),
    unassignedNodeIds: Object.freeze([...unassignedNodeIds]) as unknown as string[]
  })
}
