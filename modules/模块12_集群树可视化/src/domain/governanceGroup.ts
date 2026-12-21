/**
 * f27 W1-β / G3 / R3-2：治理族归一 + 治理聚合 VM（C4 契约）。
 *
 * 契约来源：
 * - test_reports/f27/v10_3_contract/m13/contract.md §4 C4：三族 Geass/Homura/GN-004；rel/abs 深度；
 *   主树零治理节点；**unknown 不归 Homura**（unknown 单列）。
 * - test_reports/f27/redesign/v10.3-frozen/NOTES.md §6：治理 dock 3 族 + 9 成员、主画布 `[data-gov-node]=0`。
 * - 计划：.trae/documents/20261024_模块0_R2R3终止与回合治理批.md §2.1 R3-2。
 *
 * 设计纪律：
 * - **只读派生**：不新增状态源、不改 `subagent_state` schema；state 直接取 `ClusterTreeVM`（既有唯一状态口径）；
 * - **族判定优先级**：显式 `governance_type`/`governanceType` > `source==='governance'` > 治理 role（仅判成员）；
 *   **绝不用 role/kind/name 推断族**——无 `governance_type` 的治理成员一律 `unknown`（不得回退 homura）；
 * - **主树零治理**：主树一律由 `partitionClusterTree` 派生（root 永不剔除），本模块不自行裁剪层级；
 * - **纯函数**：不改输入 VM、零 I/O、同输入同输出。
 */
import { partitionClusterTree, type ClusterTreeNodeVM, type ClusterTreeVM } from './clusterTree'
import { isGovernanceRole, normalizeAgentKey, safeResolve } from './identity'
import type { SubagentState } from './state'

export type GovernanceFamily = 'geass' | 'homura' | 'gn004' | 'unknown'

/** 固定四族顺序（空族也占位，便于稳定 UI）。 */
export const GOVERNANCE_FAMILIES: readonly GovernanceFamily[] = ['geass', 'homura', 'gn004', 'unknown']

/** 归一：geass→geass；homura→homura；gn004/gn-004/gn_004/GN004→gn004；其余（含缺失）→unknown。 */
export const normalizeGovernanceType = (raw: unknown): GovernanceFamily => {
  const key = normalizeAgentKey(raw)
  if (key === 'geass') return 'geass'
  if (key === 'homura') return 'homura'
  if (key === 'gn004') return 'gn004'
  return 'unknown'
}

const asRecord = (value: unknown): Record<string, unknown> | null =>
  value !== null && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null

/** 显式 `governance_type` 原文（非空字符串；缺失/畸形 → null）。 */
const explicitGovernanceType = (identity: unknown): string | null => {
  const data = asRecord(identity)
  if (!data) return null
  const raw = data.governance_type ?? data.governanceType
  return typeof raw === 'string' && raw.trim() !== '' ? raw : null
}

/**
 * 治理成员判定 + 族归一。
 * - 非治理节点 → null（不进 governanceGroups）；
 * - 治理节点但无可识别 governance_type → 'unknown'（**绝不回退 homura**）；
 * - 判定证据优先级：显式 governance_type/governanceType > source==='governance'；
 *   identity 的 role 只用于判「是否治理成员」，**不得**用 role 推断族。
 */
export const governanceFamilyOf = (identity: unknown): GovernanceFamily | null => {
  const data = asRecord(identity)
  if (!data) return null
  const explicit = explicitGovernanceType(data)
  if (explicit !== null) return normalizeGovernanceType(explicit)
  if (data.source === 'governance') return 'unknown'
  const role = safeResolve(data).role
  return isGovernanceRole(role) ? 'unknown' : null
}

export type GovernanceEntry = 'governance' | 'task' | 'nested'

export interface GovernanceMemberVM {
  id: string
  family: GovernanceFamily
  /** 派发路径属性（仅展示/筛选；永不参与族判定）。 */
  entry: GovernanceEntry
  absDepth: number
  relDepth: number
  parentId: string | null
  state: SubagentState
  displayName: string
  governanceType: string | null
}

export interface GovernanceGroupVM {
  family: GovernanceFamily
  members: GovernanceMemberVM[]
  count: number
  minAbsDepth: number | null
  maxAbsDepth: number | null
}

export interface GovernanceGroupVMResult {
  /** 固定四族顺序 geass/homura/gn004/unknown（空族 count=0，便于稳定 UI）。 */
  groups: GovernanceGroupVM[]
  members: GovernanceMemberVM[]
  /** 经 partitionClusterTree：主树零治理节点（root 永不剔除）。 */
  main: ClusterTreeVM
  /** 被剔出主树的节点 id（治理根 + 其后代；不含 rootId）。 */
  governanceIds: string[]
  /** family==='unknown' 的 id（单列，不并入 homura）。 */
  unknownFamilyIds: string[]
}

export interface BuildGovernanceGroupVMInput {
  vm: ClusterTreeVM
  /** 节点身份读取（ClusterTreeSourceNode.identity 原样）；缺省 → 不判为治理。 */
  identityOf?: (id: string) => unknown
  /** 显式分类覆盖：返回 family=治理成员；null/undefined=非治理。优先于 identityOf。 */
  classify?: (id: string) => GovernanceFamily | null | undefined
}

const familyOfNode = (input: BuildGovernanceGroupVMInput, id: string): GovernanceFamily | null => {
  if (input.classify) {
    const override = input.classify(id)
    if (override === null || override === undefined) return null
    // 防御性归一（外部误传非法族名 → unknown，不冒充已知族）。
    return normalizeGovernanceType(override)
  }
  return governanceFamilyOf(input.identityOf?.(id))
}

/**
 * 治理族聚合（纯函数）。
 * - `relDepth = absDepth - 该族最小 absDepth`（≥0）；`absDepth = vm.nodes[id].depth`；
 * - 族内成员按 absDepth 升序、同深度按 `vm.order` 序稳定；
 * - `main` 由 `partitionClusterTree(vm, id => 治理根集合)` 派生，主树零治理节点；
 * - root（主会话）永不作为治理成员，也永不被剔除。
 */
export const buildGovernanceGroupVM = (input: BuildGovernanceGroupVMInput): GovernanceGroupVMResult => {
  const { vm } = input
  const orderIndex = new Map<string, number>()
  vm.order.forEach((id, index) => orderIndex.set(id, index))

  const classified: Array<{ id: string; family: GovernanceFamily; node: ClusterTreeNodeVM }> = []
  for (const id of vm.order) {
    if (id === vm.rootId) continue // 主会话根不入治理族
    const node = vm.nodes[id]
    if (!node) continue
    const family = familyOfNode(input, id)
    if (family === null) continue
    classified.push({ id, family, node })
  }
  classified.sort(
    (a, b) =>
      a.node.depth - b.node.depth || (orderIndex.get(a.id) as number) - (orderIndex.get(b.id) as number)
  )

  const members: GovernanceMemberVM[] = classified.map(({ id, family, node }) => {
    const identity = input.identityOf?.(id)
    const identityData = asRecord(identity)
    // entry 只是“为什么它在 dock 里”的说明属性；族判定仍只认 governance_type。
    const entry: GovernanceEntry =
      identityData?.source === 'governance' ? 'governance' : node.depth <= 1 ? 'task' : 'nested'
    return {
      id,
      family,
      entry,
      absDepth: node.depth,
      relDepth: 0,
      parentId: node.parentId,
      state: node.state,
      displayName: node.displayName,
      governanceType: explicitGovernanceType(identity)
    }
  })

  const byFamily = new Map<GovernanceFamily, GovernanceMemberVM[]>()
  for (const family of GOVERNANCE_FAMILIES) byFamily.set(family, [])
  for (const member of members) byFamily.get(member.family)?.push(member)

  const groups: GovernanceGroupVM[] = GOVERNANCE_FAMILIES.map((family) => {
    const list = byFamily.get(family) as GovernanceMemberVM[]
    const minAbsDepth = list.length > 0 ? list[0].absDepth : null
    const maxAbsDepth = list.length > 0 ? list[list.length - 1].absDepth : null
    if (minAbsDepth !== null) {
      for (const member of list) member.relDepth = member.absDepth - minAbsDepth
    }
    return { family, members: list, count: list.length, minAbsDepth, maxAbsDepth }
  })

  const governanceRootIds = new Set(members.map((member) => member.id))
  const partition = partitionClusterTree(vm, (id) => governanceRootIds.has(id))

  return {
    groups,
    members,
    main: partition.main,
    governanceIds: partition.governanceIds,
    unknownFamilyIds: members.filter((member) => member.family === 'unknown').map((member) => member.id)
  }
}
