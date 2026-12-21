/**
 * R9 / G2-T（2026-10-27）：归档按 usage 实例 id 分组的投影（纯函数，view 层）。
 *
 * 契约（CP-V S6 权威 / G2-T 任务）：
 * - **只投影、不回写**：真实节点 id 恒 = `childSessionId`；`instanceId`
 *   只活在归档分组用的投影 VM 里，绝不作 nodeId 写回真实树 / history。
 * - 只对 `usageByNodeId[id]` 存在、`instanceId` 非空且 `!== id` 的节点替换 id；
 *   同步重写 `nodes` 键、`node.id`、`node.parentId`、`node.children`、`order`；
 *   `rootId` 若被映射也同步（正常 root 无注记）。
 * - `instanceToNodeId` 记录 instanceId → 原 node id（归档缩略图反向映射回真实节点）。
 * - 原 VM 不改：结构逐层浅拷贝（节点对象 / children 数组 / order / stats 均新建）。
 * - 无注记（缺省 / null / 空 / `instanceId === id`）⇒ 等价投影（VM 同形、映射空）。
 * - 同 instanceId 冲突取 `vm.order` 首个命中（确定性，与对象键序无关）。
 *
 * 依赖方向：view → domain（单向）；本文件不 import domain 的运行时实现，仅类型。
 */
import type { ClusterTreeNodeVM, ClusterTreeVM } from '../domain/clusterTree'

/** usage 注记的最小投影输入（`UsageNodeAnnotation` 结构性兼容）。 */
export interface UsageInstanceIdSource {
  instanceId: string
  sessionId?: string
}

export interface UsageInstanceProjection {
  /** annotated 节点的 id 被替换为 instanceId 的投影 VM（只供归档分组）。 */
  vm: ClusterTreeVM
  /** instanceId → 原 node id（反向映射：缩略图仍渲染真实节点）。 */
  instanceToNodeId: Record<string, string>
}

/**
 * 把 usage 注记节点投影为 instanceId 键的等价 VM（纯函数、不改输入）。
 *
 * 仅用于 `buildTurnArchive` 的当前回合分组；**不得**用于真实渲染（真实树 nodeId 恒为 childSessionId）。
 */
export const projectUsageInstanceIds = (
  vm: ClusterTreeVM,
  usageByNodeId?: Readonly<Record<string, UsageInstanceIdSource>> | null
): UsageInstanceProjection => {
  const instanceToNodeId: Record<string, string> = {}
  const replacements = new Map<string, string>()

  if (usageByNodeId) {
    for (const id of vm.order) {
      const annotation = usageByNodeId[id]
      if (!annotation) continue
      const instanceId = typeof annotation.instanceId === 'string' ? annotation.instanceId.trim() : ''
      // 只替换「真实存在 / 非空 / 不等于自身」的节点（origin 实例 instanceId === id 不替换）。
      if (instanceId === '' || instanceId === id) continue
      if (!vm.nodes[id]) continue
      // GN-004 r7 P2-2：投影 id 不得撞既有真实节点键（会覆盖节点对象并留下悬空引用）。
      // 生产 instanceId 恒带 `reuse:` 前缀、不可达；纯函数仍显式防御。
      if (vm.nodes[instanceId]) continue
      if (Object.prototype.hasOwnProperty.call(instanceToNodeId, instanceId)) continue
      replacements.set(id, instanceId)
      instanceToNodeId[instanceId] = id
    }
  }

  const mapId = (id: string): string => replacements.get(id) ?? id

  const nodes: Record<string, ClusterTreeNodeVM> = {}
  for (const [id, node] of Object.entries(vm.nodes)) {
    const nextId = mapId(id)
    nodes[nextId] = {
      ...node,
      id: nextId,
      parentId: node.parentId === null ? null : mapId(node.parentId),
      children: node.children.map((childId) => mapId(childId)),
      // 根身份也随映射同步（正常 root 无注记；保持投影 VM 内部自洽）。
      rootId: mapId(node.rootId)
    }
  }

  return {
    vm: {
      rootId: mapId(vm.rootId),
      nodes,
      order: vm.order.map(mapId),
      stats: { ...vm.stats }
    },
    instanceToNodeId
  }
}
