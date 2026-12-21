/**
 * f27 WP-A（B1/IS1）：集群树数据/布局纯函数层（clusterTree）。
 *
 * 契约冻结（C1，2026-10-17 主线程冻结，逐字为准；topology §6.1）：
 *   `ClusterTreeVM { rootId; nodes: Record<id,ClusterTreeNodeVM>; order: string[]; stats: ClusterStats }`
 *   `ClusterTreeNodeVM { id; parentId; depth; rootId; role; state; displayName; children; terminated }`
 * R3-1（2026-10-24，W1-β / G3，H3=D）**加性**扩展（旧 C1 九字段保留）：
 *   `ClusterTreeNodeVM` 增 `originInputId / originSource / syntheticContinuation / newTurn`；
 *   `BuildClusterTreeInput` 增 `rootInputId / originOf / rootSyntheticContinuation`；
 *   **禁止** `turnKey` / `turn_key` / `round_*` 存储键。
 * 消费者：WP-B（树可视）/ WP-C（入口呼吸态判定 = `clusterActivity`）/ WP-E（窗化布局坐标 = `layoutClusterTree`）。
 *
 * 纪律（I2/I3，只读消费既有真相源）：
 * - 状态唯一口径：一切「运行中 / 收口 / 被终止」判定经 `subagentState.deriveProjections` 派生；
 *   `stateOf` 仅作读取回调，经 `coerceLegacyState` 归一（词表外/缺失 → 显式 unknown，不冒充）。
 * - 归属与层级唯一口径：父子 / depth / root / children 一律由 `subagentTree.SubagentForest` 派生
 *   （注册期即拒自环/成环 fail-loud），本模块不重算层级、不另建身份判定。
 * - 角色唯一口径：role 经 `subagentSpec.safeResolve` 查表派生（未知/非法 → unknown 中性，不冒充）。
 * - 纯函数：零文件/网络 I/O、零时间/随机源；同输入同输出、不改输入。
 *
 * 口径定义（供复算）：
 * - **stats = 子会话口径**：`vm.order` 中除 `rootId` 外的全部节点（孤儿碎片节点计入）；
 *   6 桶为 9 态全集的全划分——running{spawning,running,settling} / blocked / requested /
 *   completed{succeeded} / terminated{failed,cancelled} / unknown。分区守恒：6 桶和 === total。
 * - VM.nodes / order **含根主会话节点**（depth 0，先序首位）；stats 不含根（「集群活跃」= 子会话活动）。
 * - `terminated`（节点字段）= 该节点已终止（= 桶 terminated = failed/cancelled，含人类中止 failed(human_aborted)）。
 * - displayName 兜底链：`displayName → ref → name → safeResolve(identity).meta.displayName → id`
 *   （f29 命名增强未就绪期间的非阻塞兜底，spec §五 输入 6）；无源数据节点（如自动登记的根）以 id 兜底。
 * - order = 先序（DFS，children 为森林登记序）；孤儿碎片（父缺失，不静默挂根）以独立碎片根显式
 *   出现在 order 尾部（rootId 子树之后）。
 *
 * 变更文档：.trae/documents/20261017_模块0_f27WP-A集群树数据布局纯函数.md
 * 证据：test_reports/f27/wp-a/**（单测全绿 + 红先证两跑 + 器械自检）
 */
import type { ArbitrationOverlay } from './arbitration'
import { isStableTreeNodesEnabled } from './f02R10Switches'
import { safeResolve } from './identity'
import { coerceLegacyState, deriveProjections, type SubagentState } from './state'
import { SubagentForest, type TreeNode } from './forest'

export class ClusterTreeError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'ClusterTreeError'
  }
}

// ============ C1 类型（冻结） ============

/** 集群树节点展示桶（6 桶全划分 9 态；stats 字段名与桶名一一对应）。 */
export type ClusterNodeBucket = 'running' | 'blocked' | 'requested' | 'completed' | 'terminated' | 'unknown'

/**
 * 集群统计（**子会话口径**，不含根主会话；分区守恒：6 桶和 === total）。
 * F1 低调统计行取 `running / completed / terminated / total`；blocked/requested/unknown 为完备性补充。
 */
export interface ClusterStats {
  total: number
  running: number
  blocked: number
  requested: number
  completed: number
  terminated: number
  unknown: number
}

/**
 * H3=D 因果原点来源（R3-1；渲染层 VM 派生证据标签，不跨进程、不持久化）。
 * - `root_input`：根主会话节点，原点 = 本轮根用户输入消息 id；
 * - `spawn_inherited`：后代 spawn 继承父原点（只继承、不改写）；
 * - `synthetic_inherited`：root 自身 auto-repacing continuation 继承原点（H4=A 窄例外）；
 * - `derived`：由可复算证据派生（必须带 evidence id，否则 fail-closed 为 unassigned）；
 * - `unassigned`：无根用户输入证据，显式缺失（不得伪造）。
 */
export type ClusterOriginSource =
  | 'root_input'
  | 'spawn_inherited'
  | 'synthetic_inherited'
  | 'derived'
  | 'unassigned'

/** H3=D 原点派生结果（内部/导出通用；节点四字段来源）。 */
export interface ClusterNodeOrigin {
  originInputId: string | null
  originSource: ClusterOriginSource
  syntheticContinuation: boolean
  newTurn: boolean
}

/** 集群树节点视图模型（C1 九字段 + R3-1 H3=D 四字段）。 */
export interface ClusterTreeNodeVM {
  id: string
  parentId: string | null
  depth: number
  rootId: string
  role: string
  state: SubagentState
  displayName: string
  children: string[]
  terminated: boolean
  /** H3=D：因果原点（根用户输入消息 id）；缺失显式 null（禁止伪造）。 */
  originInputId: string | null
  /** H3=D：原点证据来源；缺失必须 `unassigned`。 */
  originSource: ClusterOriginSource
  /** H4=A：是否 root 自身 auto-repacing continuation（仅 root 可为 true；子节点一律 false）。 */
  syntheticContinuation: boolean
  /** H3=D：纯派生视图（不存储）——该节点是否因 originInputId 变化而开启新回合。 */
  newTurn: boolean
  /** B6（F34 仲裁联动）：叠加注记（可选；不替代 `state`）。 */
  arbitration?: ArbitrationOverlay
}

/** 集群树视图模型（C1 冻结四字段）。 */
export interface ClusterTreeVM {
  rootId: string
  nodes: Record<string, ClusterTreeNodeVM>
  order: string[]
  stats: ClusterStats
}

// ============ 构建输入 ============

/** 树数据源节点（呈现数据源适配层；归属 parentId 由调用方从委派数据映射）。 */
export interface ClusterTreeSourceNode {
  id: string
  parentId: string | null
  /** 展示名兜底链首位（可选）。 */
  displayName?: string | null
  /** 委派 ref（审计字段；兜底链第二位）。 */
  ref?: string | null
  /** 会话名（兜底链第三位）。 */
  name?: string | null
  /** 身份记录（`subagentSpec.safeResolve` 输入；缺省 → unknown 中性角色，不冒充）。 */
  identity?: unknown
}

/** 状态读取返回形态：状态机 state / 投影记录（project() 结果）/ 原始串（经词表归一）。 */
export type ClusterStateRead = SubagentState | { state?: string | null } | string | null | undefined

/** 状态读取回调（唯一状态口径的读取面；典型：`(id) => subagentStateRegistry.project(id).state`）。 */
export type ClusterStateSource = (id: string) => ClusterStateRead

/**
 * H3=D 原点证据覆盖（`originOf` 返回形态）。
 * - 返回 `undefined` → 按继承规则派生（root=rootInputId / 后代=父原点）；
 * - 返回对象且 `originInputId` 非空 → 采用该原点；`originSource='derived'` 时必须带 `evidenceId`，
 *   否则 fail-closed 为 `unassigned`（禁止无证据的 derived）；
 * - 返回对象且 `originInputId` 为空/null → 显式 `unassigned`（不继承、不伪造）。
 */
export interface ClusterOriginEvidence {
  originInputId?: string | null
  originSource?: ClusterOriginSource
  /** `derived` 的可复算证据 id（如根用户输入消息 id / 派发记录 id）。 */
  evidenceId?: string
}

export interface BuildClusterTreeInput {
  /** 树根（主会话 id）；不在 nodes 中时按既有口径显式登记为根（parentId=null）。 */
  rootId: string
  nodes: readonly ClusterTreeSourceNode[]
  /** 状态读取回调；缺省 → 全部显式 unknown（读路径降级，不冒充）。 */
  stateOf?: ClusterStateSource
  /** B6：仲裁叠加注记读取回调；缺省 → 不附加（既有形状不变）。 */
  arbitrationOf?: (id: string) => ArbitrationOverlay | undefined | null
  /**
   * H3=D：根用户输入消息 id（因果原点）。缺省/空串 → 显式 null + `unassigned`
   * （**禁止伪造**；Trigger 必须注入真实 `block.messageId` 或等价真实来源）。
   */
  rootInputId?: string | null
  /** H3=D：节点原点证据覆盖（derived 必须带 evidenceId；缺省走继承规则）。 */
  originOf?: (id: string) => ClusterOriginEvidence | null | undefined
  /** H4=A：root 自身 auto-repacing continuation（仅 root 可为 true；继承原点、newTurn=false）。 */
  rootSyntheticContinuation?: boolean
}

// ============ 派生口径 ============

/** 状态 → 展示桶（唯一口径：运行/阻塞/终态经 deriveProjections；终态细分按封闭枚举）。 */
export const bucketOfState = (state: SubagentState): ClusterNodeBucket => {
  const proj = deriveProjections(state)
  if (proj.isRunning) return 'running'
  if (proj.isBlocked) return 'blocked'
  if (proj.isTerminal) {
    if (state === 'succeeded') return 'completed'
    if (state === 'failed' || state === 'cancelled') return 'terminated'
    return 'unknown'
  }
  return 'requested'
}

/** 状态读取归一（唯一口径：经状态机词表；词表外/畸形/缺失 → unknown）。 */
const readState = (source: ClusterStateSource | undefined, id: string): SubagentState => {
  if (!source) return 'unknown'
  const raw = source(id)
  if (typeof raw === 'string') return coerceLegacyState(raw)
  if (raw !== null && typeof raw === 'object' && 'state' in raw) {
    const s = (raw as { state?: unknown }).state
    return typeof s === 'string' ? coerceLegacyState(s) : 'unknown'
  }
  return 'unknown'
}

const firstNonEmpty = (candidates: Array<string | null | undefined>, fallback: string): string => {
  for (const c of candidates) {
    if (typeof c === 'string' && c.trim() !== '') return c
  }
  return fallback
}

// ============ R15 W2-E1：节点身份边界（usage 实例 id 不是节点身份） ============

/**
 * usage 实例 id 前缀（`reuse:<usageOriginInputId>:<childSessionId>`）。
 *
 * 这些 id 只属于 renderer C1 的 usage **历史/可见回合元数据**；节点 id 恒为 `childSessionId`。
 * 本常量与判定**不导出**（domain 导出面受 `domainParity` 冻结基线约束；边界只在本构建入口生效）。
 */
const USAGE_INSTANCE_ID_PREFIX = 'reuse:'

/**
 * usage 实例 id 判定（纯函数）。
 *
 * 节点身份边界：usage（origin/reuse）**不生成节点**；任何以 `reuse:` 开头的 id 在节点构建入口
 * 一律不作为会话身份（Fail-closed：宁可少一个 usage 节点，不得伪造 / 重复真实会话节点，F-4）。
 */
const isUsageInstanceId = (id: unknown): boolean =>
  typeof id === 'string' && id.startsWith(USAGE_INSTANCE_ID_PREFIX)

// ============ F02-R10 WP3：结构/状态分段（稳定节点对象复用） ============

/**
 * 完整字段值相等（不裁剪）：
 * - 原始值走 `Object.is`（NaN 等价、+0/-0 区分）；
 * - 数组逐项递归；纯对象逐键递归（键集必须一致，`{a:undefined}` ≠ `{}`）；
 * - 非纯对象（Date/Map/类实例等）保守判不等 ⇒ 用新对象（宁可少复用，绝不陈旧）。
 *
 * 该判据是节点复用的**唯一**依据：任一 VM 字段（含后续 add-only 字段）不同即不复用。
 */
export const deepValueEqual = (a: unknown, b: unknown): boolean => {
  if (Object.is(a, b)) return true
  if (typeof a !== typeof b) return false
  if (a === null || b === null || typeof a !== 'object' || typeof b !== 'object') return false

  if (Array.isArray(a) || Array.isArray(b)) {
    if (!Array.isArray(a) || !Array.isArray(b) || a.length !== b.length) return false
    for (let index = 0; index < a.length; index += 1) {
      if (!deepValueEqual(a[index], b[index])) return false
    }
    return true
  }

  const aProto = Object.getPrototypeOf(a)
  const bProto = Object.getPrototypeOf(b)
  if (aProto !== bProto || (aProto !== Object.prototype && aProto !== null)) return false

  const aRecord = a as Record<string, unknown>
  const bRecord = b as Record<string, unknown>
  const aKeys = Object.keys(aRecord)
  const bKeys = Object.keys(bRecord)
  if (aKeys.length !== bKeys.length) return false
  for (const key of aKeys) {
    if (!Object.prototype.hasOwnProperty.call(bRecord, key)) return false
    if (!deepValueEqual(aRecord[key], bRecord[key])) return false
  }
  return true
}

/** 每 root 只保留**上一版**节点表（有界 LRU：最多 8 个 root，避免长会话泄漏）。 */
const MAX_STABLE_TREE_ROOTS = 8
const stableNodesByRoot = new Map<string, Record<string, ClusterTreeNodeVM>>()

/**
 * 节点对象复用（值相等才复用；不跨 root）：
 * 新构建节点与上一版同 id 节点做完整字段值比较，全等 ⇒ 返回旧对象引用；否则用新对象。
 * 纯值语义不变（返回值逐字段与输入构建结果相同，仅对象身份可复用）。
 */
const reuseStableNodes = (
  rootId: string,
  next: Record<string, ClusterTreeNodeVM>
): Record<string, ClusterTreeNodeVM> => {
  const previous = stableNodesByRoot.get(rootId)
  const stable: Record<string, ClusterTreeNodeVM> = {}
  for (const id of Object.keys(next)) {
    const prior = previous?.[id]
    stable[id] = prior !== undefined && deepValueEqual(prior, next[id]) ? prior : next[id]
  }
  // LRU：刷新当前 root 的位置；超界淘汰最旧 root（每 root 仅一版）。
  stableNodesByRoot.delete(rootId)
  stableNodesByRoot.set(rootId, stable)
  if (stableNodesByRoot.size > MAX_STABLE_TREE_ROOTS) {
    const oldest = stableNodesByRoot.keys().next().value
    if (oldest !== undefined) stableNodesByRoot.delete(oldest)
  }
  return stable
}

// ============ 树构建 ============

/**
 * 由树数据源构建 C1 集群树视图模型（纯函数）。
 *
 * - 层级（depth/rootId/children/order）经 `SubagentForest` 派生（I3）；成环/自环 fail-loud（SubagentTreeError）；
 * - 状态经 `stateOf` 读取并归一（I2）；缺省/词表外 → unknown；
 * - 孤儿（父缺失）不静默挂根、不静默丢弃——保留悬挂 parentId，以碎片根显式入 order；
 * - 畸形条目（无合法 id）跳过（噪声容忍）；重复 id 首次登记优先；空串 parentId 视为 null（同委派口径）；
 * - **R15 W2-E1（身份边界）**：usage 实例 id（`reuse:<origin>:<child>`）**不是节点身份**——
 *   usage 历史行一律不登记为节点（F-4：usage 不生成新节点；真实 child 由会话数据源提供）。
 */
export const buildClusterTree = (input: BuildClusterTreeInput): ClusterTreeVM => {
  const rootId =
    typeof input.rootId === 'string' && !isUsageInstanceId(input.rootId) ? input.rootId : ''
  const forest = new SubagentForest()
  const registered = new Set<string>()

  // 根优先显式登记（主会话不在子会话块集合内的既有口径）；若 nodes 含根，以首次登记为准（去重）。
  if (rootId !== '' && !registered.has(rootId)) {
    registered.add(rootId)
    forest.register({ id: rootId, parentId: null })
  }

  const sources = new Map<string, ClusterTreeSourceNode>()
  for (const item of input.nodes) {
    if (!item || typeof item.id !== 'string' || item.id === '') continue // 畸形条目跳过（无合法键位）
    // R15 W2-E1（F-4）：usage 实例 id 是历史/可见回合元数据，**不是**节点身份。
    // 一律不登记为节点（防同一 child 因 usage 实例数量变化而增减节点）。
    if (isUsageInstanceId(item.id)) continue
    if (sources.has(item.id)) continue // 重复 id 首次登记优先（幂等去重）
    sources.set(item.id, item) // 源数据照常捕获（含根条目的 displayName/identity——登记去重不代表丢源）
    if (registered.has(item.id)) continue // 森林登记去重（根已优先登记）
    registered.add(item.id)
    // C3 孤儿 fail-loud：`null` = 显式根；**空串/空白 parent 不再是根**——保留为悬挂父
    // （`''` 不是合法会话 id），以碎片根显式入 order，绝不静默挂根。
    const rawParent = item.parentId
    const parentId = typeof rawParent === 'string' ? (rawParent.trim() === '' ? '' : rawParent) : null
    forest.register({ id: item.id, parentId })
  }

  // 先序（DFS）：rootId 子树在前；其余碎片（孤儿链）以碎片根显式续后（不静默挂根、不静默丢）。
  const order: string[] = []
  const visited = new Set<string>()
  const visit = (id: string): void => {
    if (visited.has(id)) return
    visited.add(id)
    order.push(id)
    for (const childId of forest.childrenOf(id)) visit(childId)
  }
  if (rootId !== '' && forest.has(rootId)) visit(rootId)
  for (const rid of forest.enumerateRoots()) visit(rid)
  for (const t of forest.toDoc().nodes) {
    if (visited.has(t.id)) continue
    let top = t.id
    let cur: TreeNode = t
    const guard = new Set<string>([cur.id])
    while (cur.parentId !== null && forest.has(cur.parentId)) {
      const parentId = cur.parentId
      if (guard.has(parentId)) break
      guard.add(parentId)
      top = parentId
      cur = forest.toTreeNode(parentId)
    }
    visit(top)
  }

  // ---- H3=D 因果原点（不存 turnKey；只存/派生 originInputId 证据） ----
  const rootInputId =
    typeof input.rootInputId === 'string' && input.rootInputId.trim() !== '' ? input.rootInputId : null
  const syntheticRoot = input.rootSyntheticContinuation === true
  const originCache = new Map<string, ClusterNodeOrigin>()
  const unassignedOrigin = (): ClusterNodeOrigin => ({
    originInputId: null,
    originSource: 'unassigned',
    syntheticContinuation: false,
    newTurn: false
  })
  const resolveOrigin = (id: string): ClusterNodeOrigin => {
    const cached = originCache.get(id)
    if (cached) return cached
    let resolved: ClusterNodeOrigin
    const override = input.originOf?.(id)
    if (override && typeof override === 'object') {
      const oid =
        typeof override.originInputId === 'string' && override.originInputId.trim() !== ''
          ? override.originInputId
          : null
      if (oid === null) {
        // 显式缺失：不继承、不伪造。
        resolved = unassignedOrigin()
      } else {
        let source: ClusterOriginSource = override.originSource ?? 'derived'
        if (source === 'derived' && !(typeof override.evidenceId === 'string' && override.evidenceId.trim() !== '')) {
          source = 'unassigned' // derived 必须带可复算证据 id；无证据 fail-closed
        }
        if (source === 'unassigned') {
          resolved = unassignedOrigin()
        } else {
          const parentId = id === rootId ? null : forest.toTreeNode(id).parentId
          const parentOrigin = parentId !== null && forest.has(parentId) ? resolveOrigin(parentId) : null
          resolved = {
            originInputId: oid,
            originSource: source,
            syntheticContinuation: id === rootId && syntheticRoot,
            // newTurn 是纯派生视图：原点相对父节点发生变化才为 true；
            // synthetic continuation 永远不算新回合（H4=A / T4），含 originOf 覆盖路径。
            newTurn: id === rootId && syntheticRoot ? false : oid !== (parentOrigin?.originInputId ?? null)
          }
        }
      }
    } else if (id === rootId) {
      resolved =
        rootInputId === null
          ? unassignedOrigin()
          : {
              originInputId: rootInputId,
              originSource: syntheticRoot ? 'synthetic_inherited' : 'root_input',
              syntheticContinuation: syntheticRoot,
              // synthetic continuation 不算新回合（H4=A / T4）。
              newTurn: !syntheticRoot
            }
    } else {
      const parentId = forest.toTreeNode(id).parentId
      const parentOrigin = parentId !== null && forest.has(parentId) ? resolveOrigin(parentId) : null
      resolved =
        !parentOrigin || parentOrigin.originInputId === null
          ? unassignedOrigin()
          : {
              originInputId: parentOrigin.originInputId,
              originSource: 'spawn_inherited', // 子节点只继承；synthetic 仅 root（H4=A）
              syntheticContinuation: false,
              newTurn: false
            }
    }
    originCache.set(id, resolved)
    return resolved
  }

  const nodes: Record<string, ClusterTreeNodeVM> = {}
  const stats: ClusterStats = {
    total: 0,
    running: 0,
    blocked: 0,
    requested: 0,
    completed: 0,
    terminated: 0,
    unknown: 0
  }
  for (const id of order) {
    const t = forest.toTreeNode(id)
    const source = sources.get(id)
    const identity = safeResolve(source?.identity ?? {})
    const state = readState(input.stateOf, id)
    const arbitration = input.arbitrationOf?.(id) ?? undefined
    const origin = resolveOrigin(id)
    nodes[id] = {
      id,
      parentId: t.parentId,
      depth: t.depth,
      rootId: t.rootId,
      role: identity.role,
      state,
      displayName: source
        ? firstNonEmpty([source.displayName, source.ref, source.name, identity.meta.displayName], id)
        : id,
      children: [...t.children],
      terminated: bucketOfState(state) === 'terminated',
      originInputId: origin.originInputId,
      originSource: origin.originSource,
      syntheticContinuation: origin.syntheticContinuation,
      newTurn: origin.newTurn,
      // add-only：无 overlay 时不写键（保持基础字段形状）。
      ...(arbitration ? { arbitration } : {})
    }
    if (id !== rootId) {
      stats.total += 1
      stats[bucketOfState(state)] += 1
    }
  }

  // F02-R10 WP3：开关 ON ⇒ 值相等节点复用旧引用（memo 生效）；OFF ⇒ 完全旧行为（每次新对象、不缓存）。
  if (!isStableTreeNodesEnabled()) {
    stableNodesByRoot.clear()
    return { rootId, nodes, order, stats }
  }
  return { rootId, nodes: reuseStableNodes(rootId, nodes), order, stats }
}

// ============ R3-2 / R3-3：治理分列 + 诊断计数（additive；不改基树语义） ============

export interface ClusterTreePartition {
  /** 业务主树：治理节点及其后代已剔除（主树零治理节点）。 */
  main: ClusterTreeVM
  /** 被剔出主树的节点 id（治理根 + 其后代；不含 rootId）。 */
  governanceIds: string[]
}

const recomputeStats = (rootId: string, nodes: Record<string, ClusterTreeNodeVM>, order: readonly string[]): ClusterStats => {
  const stats: ClusterStats = {
    total: 0,
    running: 0,
    blocked: 0,
    requested: 0,
    completed: 0,
    terminated: 0,
    unknown: 0
  }
  for (const id of order) {
    if (id === rootId) continue
    stats.total += 1
    stats[bucketOfState(nodes[id].state)] += 1
  }
  return stats
}

/**
 * 业务/治理分列（C4）：把治理节点及其后代从主树 `nodes/order/stats` 剔除。
 * 纯函数：不改输入；治理根由调用方判定（`governanceGroup.ts` 为唯一分类源）。
 * rootId 永不被剔除（主会话是业务树根）。
 */
export const partitionClusterTree = (
  vm: ClusterTreeVM,
  isGovernance: (id: string) => boolean
): ClusterTreePartition => {
  const remove = new Set<string>()
  const addSubtree = (id: string): void => {
    if (remove.has(id) || id === vm.rootId) return
    remove.add(id)
    for (const childId of vm.nodes[id]?.children ?? []) addSubtree(childId)
  }
  for (const id of vm.order) {
    if (id !== vm.rootId && isGovernance(id)) addSubtree(id)
  }
  if (remove.size === 0) {
    return { main: vm, governanceIds: [] }
  }
  const order = vm.order.filter((id) => !remove.has(id))
  const nodes: Record<string, ClusterTreeNodeVM> = {}
  for (const id of order) {
    const node = vm.nodes[id]
    const children = node.children.filter((childId) => !remove.has(childId))
    // F02-R10 WP3：children 未变 ⇒ 直接复用输入节点（不破坏稳定引用）；变了才换新对象。
    nodes[id] = children.length === node.children.length ? node : { ...node, children }
  }
  const main: ClusterTreeVM = {
    rootId: vm.rootId,
    nodes,
    order,
    stats: recomputeStats(vm.rootId, nodes, order)
  }
  return { main, governanceIds: vm.order.filter((id) => remove.has(id)) }
}

export interface ClusterTreeDiagnostics {
  /** originInputId 缺失（originSource='unassigned'）的节点数（含根；可复算）。 */
  unassigned: number
  /** 悬挂父（父 id 不在 nodes 中；含空串 parent）的节点 id——fail-loud 可见，不静默挂根。 */
  orphans: string[]
  /** 节点总数（= order.length）。 */
  total: number
}

/** R3 诊断计数（纯函数，不新增 VM 顶层字段，保持 C1 四字段形状）。 */
export const clusterTreeDiagnostics = (vm: ClusterTreeVM): ClusterTreeDiagnostics => {
  let unassigned = 0
  const orphans: string[] = []
  for (const id of vm.order) {
    const node = vm.nodes[id]
    if (!node) continue
    if (node.originSource === 'unassigned') unassigned += 1
    if (node.parentId !== null && !vm.nodes[node.parentId]) orphans.push(id)
  }
  return { unassigned, orphans, total: vm.order.length }
}

// ============ 呼吸态判定（WP-C 唯一源） ============

/**
 * 活跃阈值默认值（**暂定口径 = over-threshold(running ≥ 1)**，note §三 未闭合项 4）。
 * ⚠️ `[V]` 价值判断：阈值具体值待人类坐签③裁决（f27 BV 门）；本常量仅默认值。
 */
export const CLUSTER_ACTIVITY_DEFAULT_THRESHOLD = 1

export interface ClusterActivityResult {
  active: boolean
  running: number
  threshold: number
}

/**
 * 集群活跃判定（over-threshold：`running >= threshold`；判定输入 = `buildClusterTree` 的 stats，
 * 不就地另判状态——I2 唯一口径）。F5 呼吸态的唯一判定源。
 */
export const clusterActivity = (
  stats: ClusterStats,
  threshold: number = CLUSTER_ACTIVITY_DEFAULT_THRESHOLD
): ClusterActivityResult => {
  const t = typeof threshold === 'number' && Number.isFinite(threshold) ? threshold : CLUSTER_ACTIVITY_DEFAULT_THRESHOLD
  return { active: stats.running >= t, running: stats.running, threshold: t }
}

// ============ 布局（纯函数） ============

export const DEFAULT_CLUSTER_ROW_HEIGHT = 28
export const DEFAULT_CLUSTER_INDENT = 18

export interface ClusterTreeLayoutOptions {
  rowHeight?: number
  indent?: number
  x0?: number
  y0?: number
}

export interface ClusterTreeLayoutNode {
  id: string
  depth: number
  row: number
  x: number
  y: number
}

export interface ClusterTreeLayout {
  rootId: string
  nodes: ClusterTreeLayoutNode[]
  rowHeight: number
  indent: number
  width: number
  height: number
}

/**
 * 布局纯函数（同输入同输出、不改输入）：row = 先序序位（与 `vm.order` 全对齐）；
 * `x = x0 + depth·indent`；`y = y0 + row·rowHeight`。
 * fail-loud：order 引用缺失节点 / 重复节点 / nodes 与 order 数量不一致（不静默丢）。
 */
export const layoutClusterTree = (vm: ClusterTreeVM, options: ClusterTreeLayoutOptions = {}): ClusterTreeLayout => {
  const rowHeight = options.rowHeight ?? DEFAULT_CLUSTER_ROW_HEIGHT
  const indent = options.indent ?? DEFAULT_CLUSTER_INDENT
  const x0 = options.x0 ?? 0
  const y0 = options.y0 ?? 0
  if (Object.keys(vm.nodes).length !== vm.order.length) {
    throw new ClusterTreeError(
      `layoutClusterTree: nodes(${Object.keys(vm.nodes).length}) 与 order(${vm.order.length}) 数量不一致（不静默丢）`
    )
  }
  const layoutNodes: ClusterTreeLayoutNode[] = []
  const seen = new Set<string>()
  let maxDepth = 0
  for (let row = 0; row < vm.order.length; row += 1) {
    const id = vm.order[row]
    const node = vm.nodes[id]
    if (!node) throw new ClusterTreeError(`layoutClusterTree: order 引用了未登记节点 ${id}`)
    if (seen.has(id)) throw new ClusterTreeError(`layoutClusterTree: order 含重复节点 ${id}`)
    seen.add(id)
    if (node.depth > maxDepth) maxDepth = node.depth
    layoutNodes.push({ id, depth: node.depth, row, x: x0 + node.depth * indent, y: y0 + row * rowHeight })
  }
  return {
    rootId: vm.rootId,
    nodes: layoutNodes,
    rowHeight,
    indent,
    width: layoutNodes.length > 0 ? x0 + maxDepth * indent : 0,
    height: layoutNodes.length > 0 ? y0 + layoutNodes.length * rowHeight : 0
  }
}

// ============ F02-R10 WP3：布局结构签名缓存 ============

/** 布局缓存按 root 保留（有界 LRU：最多 8 个 root）。 */
const MAX_STABLE_LAYOUTS = 8
const layoutByRoot = new Map<string, { signature: string; layout: ClusterTreeLayout }>()

/**
 * 结构签名 = rootId + nodes 键数 + order 序列（id + depth）+ 规范化 options。
 * 只含布局真正依赖的量：状态/displayName/children 等变化**不**使布局失效。
 * 同时编码 nodes/order 计数——畸形输入不会命中缓存（首次调用即 fail-loud）。
 */
const layoutSignatureOf = (
  vm: ClusterTreeVM,
  rowHeight: number,
  indent: number,
  x0: number,
  y0: number
): string =>
  JSON.stringify({
    rootId: vm.rootId,
    nodeCount: Object.keys(vm.nodes).length,
    order: vm.order.map((id) => [id, vm.nodes[id]?.depth ?? null]),
    // String 归一，避免 NaN/null 在 JSON 中同形（NaN ⇒ "NaN"）。
    rowHeight: String(rowHeight),
    indent: String(indent),
    x0: String(x0),
    y0: String(y0)
  })

/**
 * 带结构签名缓存的布局（F02-R10 WP3；默认读本模块开关）。
 *
 * - 签名不变 ⇒ 复用上一版 layout 引用（状态 tick 不重算、不换对象）；
 * - order / depth / options 变化 ⇒ 走原 `layoutClusterTree` 并换新对象；
 * - `enabled=false` ⇒ 逐字回退到 `layoutClusterTree`（不读、不写、清本 root 缓存）。
 *
 * 与原纯函数值语义一致：缓存命中返回的 layout 与重新计算逐字段相同。
 */
export const memoizedLayoutClusterTree = (
  vm: ClusterTreeVM,
  options: ClusterTreeLayoutOptions = {},
  enabled: boolean = isStableTreeNodesEnabled()
): ClusterTreeLayout => {
  if (!enabled) {
    layoutByRoot.delete(vm.rootId)
    return layoutClusterTree(vm, options)
  }
  const rowHeight = options.rowHeight ?? DEFAULT_CLUSTER_ROW_HEIGHT
  const indent = options.indent ?? DEFAULT_CLUSTER_INDENT
  const x0 = options.x0 ?? 0
  const y0 = options.y0 ?? 0
  const signature = layoutSignatureOf(vm, rowHeight, indent, x0, y0)
  const cached = layoutByRoot.get(vm.rootId)
  if (cached && cached.signature === signature) return cached.layout

  const layout = layoutClusterTree(vm, { rowHeight, indent, x0, y0 })
  layoutByRoot.delete(vm.rootId)
  layoutByRoot.set(vm.rootId, { signature, layout })
  if (layoutByRoot.size > MAX_STABLE_LAYOUTS) {
    const oldest = layoutByRoot.keys().next().value
    if (oldest !== undefined) layoutByRoot.delete(oldest)
  }
  return layout
}

// ============ F34-R13（N++）：结构/状态分离公共入口（纯再导出，不改既有行为） ============

/**
 * 结构/状态分离工具的单入口再导出（宿主/画布从 `domain/clusterTree` 直接引用，
 * 实现正本在 `domain/structureState.ts`，签名语义冻结）。
 *
 * - `structuralKeyOf` / `stateKeyOf`：布局键 vs 状态键；
 * - `stabilizeClusterTree` = `reuseEqualClusterNodes` 的别名（单入口稳定对象复用）；
 * - `descendantCountsOf`：一次预计算后代数（禁止每节点 BFS）。
 *
 * 注意：本段仅追加导出，不改变 `buildClusterTree` / 布局函数的任何既有行为。
 */
export {
  structuralKeyOf,
  stateKeyOf,
  reuseEqualClusterNodes,
  reuseEqualClusterNodes as stabilizeClusterTree,
  descendantCountsOf
} from './structureState'
