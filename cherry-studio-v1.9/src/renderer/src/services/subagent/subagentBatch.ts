/**
 * 渲染侧子会话并列与聚合（f14 SB4 / E56）——batch 模型 · N 路 · 分节 · 聚合。
 *
 * 变更文档：.trae/documents/20261001_模块0_子会话并列与并发治理.md
 * 依据：plans/01 §5.1（并列语义 DelegationBatch）/§5.2（消灭单指针族）/§5.4（聚合层）；
 *       spec §五 IV1（同一性）。
 *
 * 定位（§5.2 单指针族的呈现侧落点）：
 * - **主键 = `childSessionId`（唯一）**，`ref` 降为审计字段/回退（`ref:` 前缀键）——
 *   一条委派 = 一个 childSessionId；同 ref 多路并列各自成项（不再静默丢块/错配）；
 * - **并列语义**：同父（parentSessionId）的 N 路子会话聚合为 `DelegationBatch`（children 有序）；
 * - **分节**：组内按 `role` 分节（§5.2「按 depth/role 分节」——depth 由森林（subagentTree）承载）；
 * - **聚合层**（§5.4）：`totalCount / activeCount / omittedCount`（窗口化，显式 omitted，不静默丢弃）。
 * - **折叠收纳出口**（F18 E4，2026-10-05 人类裁决：默认归类轴 = role 单轴、`windowLimit`
 *   默认 = 6，均可配注入）：`collapseDelegationSections`——分节 + 窗口折叠，
 *   `omittedBlocks` 显式携带原块可取回（不静默丢）。
 *
 * 复杂度纪律（M1/M2/M3）：纯内存函数、O(n) 单遍，运行期零 I/O、零新身份判定。
 */

/** 委派块最小形状（不依赖组件类型；呈现数据源输入）。 */
export interface DelegationBlockLike {
  id: string
  /** 归属主键（唯一）；缺失 ⇒ 未归属（走 ref 回退键） */
  childSessionId: string | null
  parentSessionId: string | null
  /** 审计字段 / 回退配对键 */
  ref: string
  /** 运行态（active 集合见 ACTIVE_STATUSES） */
  status: string
  /** 职能（role 轴；由 E53 四轴注册表派生后传入） */
  role?: string
}

export interface DelegationBatch {
  batchId: string
  parentId: string | null
  /** childSessionId（或 `ref:<ref>` 回退键）有序，唯一 */
  children: string[]
}

export interface BatchAggregate {
  totalCount: number
  activeCount: number
  omittedCount: number
  truncated: boolean
  byRole: Record<string, { total: number; active: number }>
  byBatch: Record<string, { total: number; active: number }>
}

export interface DelegationSection {
  key: string
  blocks: DelegationBlockLike[]
}

/** 运行中状态集（与唯一状态机投影同口径的呈现侧映射）。 */
export const ACTIVE_STATUSES: ReadonlySet<string> = new Set(['pending', 'writing', 'streaming', 'running'])

const UNATTRIBUTED = '__unattributed__'

/**
 * 单条委派的配对主键：**childSessionId 优先（唯一）**；缺失回退 `ref:` 前缀键。
 * 这是 §5.2「主键 = childSessionId，ref 降审计字段」的呈现侧实现。
 */
export const batchKeyOf = (block: Pick<DelegationBlockLike, 'childSessionId' | 'ref'>): string => {
  const cid = block.childSessionId
  if (typeof cid === 'string' && cid.trim() !== '') return cid
  return `ref:${block.ref ?? ''}`
}

/**
 * 同父 N 路子会话 → `DelegationBatch[]`（§5.1）。
 *
 * - 分组键 = `parentSessionId`（null ⇒ 未归属独立批次，显式不静默）；
 * - children **有序**且按主键去重（幂等键 = childSessionId 唯一）；
 * - 父域 namespace 由 `parentId` 承载（§5.3 隔离在呈现侧的对应面）。
 */
export const groupDelegationsIntoBatches = (blocks: DelegationBlockLike[]): DelegationBatch[] => {
  const order: string[] = []
  const byParent = new Map<string, { parentId: string | null; seen: Set<string>; children: string[] }>()
  for (const block of blocks) {
    const parentKey = block.parentSessionId ?? UNATTRIBUTED
    let entry = byParent.get(parentKey)
    if (!entry) {
      entry = { parentId: block.parentSessionId ?? null, seen: new Set<string>(), children: [] }
      byParent.set(parentKey, entry)
      order.push(parentKey)
    }
    const key = batchKeyOf(block)
    if (!entry.seen.has(key)) {
      entry.seen.add(key)
      entry.children.push(key)
    }
  }
  return order.map((parentKey) => {
    const entry = byParent.get(parentKey)!
    return {
      batchId: `batch:${parentKey}`,
      parentId: entry.parentId,
      children: entry.children
    }
  })
}

/**
 * 聚合层（§5.4）：`totalCount / activeCount / omittedCount`（窗口化显式）。
 *
 * 沿用 blackbox `totalCount/activeCount/omittedCount` 雏形；**omittedCount 显式**
 * （`totalCount > windowLimit` 时 = 超出量），不静默丢弃。
 */
export const aggregateDelegationBatches = (
  blocks: DelegationBlockLike[],
  options: { windowLimit?: number } = {}
): BatchAggregate => {
  const byRole: Record<string, { total: number; active: number }> = {}
  const byBatch: Record<string, { total: number; active: number }> = {}
  let active = 0
  for (const block of blocks) {
    const isActive = ACTIVE_STATUSES.has(block.status)
    if (isActive) active += 1
    const role = block.role ?? 'unknown'
    const batchKey = block.parentSessionId ?? UNATTRIBUTED
    for (const [table, key] of [
      [byRole, role],
      [byBatch, batchKey]
    ] as const) {
      const row = (table[key] ??= { total: 0, active: 0 })
      row.total += 1
      if (isActive) row.active += 1
    }
  }
  const totalCount = blocks.length
  const windowLimit = options.windowLimit
  const truncated = typeof windowLimit === 'number' && totalCount > windowLimit
  const omittedCount = truncated ? totalCount - windowLimit! : 0
  return { totalCount, activeCount: active, omittedCount, truncated, byRole, byBatch }
}

/**
 * 组内分节（§5.2「按 depth/role 分节」）：按 role 分节，保持首次出现序。
 * depth 维由森林（subagentTree）承载；如需按 depth 分节，`classify` 可改为按 depth 键。
 */
export const sectionDelegations = (
  blocks: DelegationBlockLike[],
  classify: (block: DelegationBlockLike) => string = (block) => block.role ?? 'unknown'
): DelegationSection[] => {
  const order: string[] = []
  const byKey = new Map<string, DelegationBlockLike[]>()
  for (const block of blocks) {
    const key = classify(block)
    let arr = byKey.get(key)
    if (!arr) {
      arr = []
      byKey.set(key, arr)
      order.push(key)
    }
    arr.push(block)
  }
  return order.map((key) => ({ key, blocks: byKey.get(key)! }))
}

/** 折叠收纳后的委派分节（F18 E4：omitted 显式可取回，不静默丢）。 */
export interface CollapsedDelegationSection {
  key: string
  /** 前 windowLimit 条可见块（未触发折叠时 = 全量） */
  visibleBlocks: DelegationBlockLike[]
  /** 超出窗口的被省略块——显式携带原块对象，展开可取回（J4b 纯函数层） */
  omittedBlocks: DelegationBlockLike[]
  omittedCount: number
  totalCount: number
}

/** 折叠窗口默认阈值（2026-10-05 人类裁决定格 = 6；4/8 被否）。 */
export const DEFAULT_DELEGATION_WINDOW_LIMIT = 6

/**
 * 按类型归类收纳（F18 E4 纯函数层出口）：先按 `sectionDelegations` 分节
 * （默认 classify = role 单轴，`role ?? 'unknown'`；可注入自定义轴），
 * **全库条目总数 > windowLimit（默认 `DEFAULT_DELEGATION_WINDOW_LIMIT` = 6）** 时，
 * 各节折叠为「前 windowLimit 条 `visibleBlocks` + 其余进 `omittedBlocks`」；
 * 总数 ≤ 阈值时不折叠（全部可见、omitted=0）。
 * omitted 显式携带原块对象可取回，不静默丢。纯内存、O(n) 单遍、零 I/O。
 */
export const collapseDelegationSections = (
  blocks: DelegationBlockLike[],
  options: {
    windowLimit?: number
    classify?: (block: DelegationBlockLike) => string
  } = {}
): CollapsedDelegationSection[] => {
  const windowLimit = options.windowLimit ?? DEFAULT_DELEGATION_WINDOW_LIMIT
  const collapsed = blocks.length > windowLimit
  return sectionDelegations(blocks, options.classify).map((section) => {
    if (!collapsed) {
      return {
        key: section.key,
        visibleBlocks: section.blocks,
        omittedBlocks: [],
        omittedCount: 0,
        totalCount: section.blocks.length
      }
    }
    const visibleBlocks = section.blocks.slice(0, windowLimit)
    const omittedBlocks = section.blocks.slice(windowLimit)
    return {
      key: section.key,
      visibleBlocks,
      omittedBlocks,
      omittedCount: omittedBlocks.length,
      totalCount: section.blocks.length
    }
  })
}
