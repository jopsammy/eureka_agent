/**
 * P5（2026-11-22）：`NodeDetailCard` 的 memo 值比较器（纯函数、零 I/O、只读、不抛）。
 *
 * 目标：flip 提交期间，当 **node 值 + detail 值 + 其它可见 props 均未变** 时跳过详情卡重渲染；
 * 分流后的延迟 detail 更新仍能触发一次重渲染（值变 ⇒ false）。
 *
 * 口径：
 * - `node`：全字段浅值比较（复用 `nodeValueEqual`；数组逐元素、对象一层；未知嵌套差异 ⇒ false）。
 * - `detail`：已知字段值比较；`termination` 已知嵌套逐字段；**未知字段若身份不同 ⇒ 保守 false**
 *   （只有 `Object.is` 命中才继续），避免未来新增字段被静默漏比。
 * - `childDetail`：全字段身份/原语比较；未知对象字段身份不同 ⇒ false。
 * - `vm`：NodeDetailCard 只读 `rootId` / `order.length` / 父节点 displayName / `branchOf` 标签，
 *   故按这些**可见值**比较（VM 身份变化但可见值不变 ⇒ 可跳过）；若未来卡片读取更多 vm 字段，
 *   必须同步扩展本比较器。
 * - 其它 props：原语/数组按值；`actions` 只按真值（卡片仅消费 `!!actions`）；回调按身份
 *   （宿主已用稳定回调；`onRequestTerminate` 在 Panel 内 useCallback 稳定）。
 */
import type { ClusterTreeNodeVM, ClusterTreeVM } from '../domain/clusterTree'

import { branchOf } from './ClusterTreeCardModel'
import type { NodeDetailCardProps } from './NodeDetailCard'
import { nodeValueEqual } from './r13PanelMemo'
import type { ClusterChildDetail, NodeDetailSource } from './types'

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value)

/** 一层对象值相等（原语 Object.is；嵌套对象/数组差异 ⇒ false）。 */
const flatObjectEqual = (a: unknown, b: unknown): boolean => {
  if (Object.is(a, b)) return true
  if (!isRecord(a) || !isRecord(b)) return false
  const aKeys = Object.keys(a)
  const bKeys = Object.keys(b)
  if (aKeys.length !== bKeys.length) return false
  for (const key of aKeys) {
    if (!Object.prototype.hasOwnProperty.call(b, key)) return false
    if (!Object.is(a[key], b[key])) return false
  }
  return true
}

const terminationEqual = (
  a: NodeDetailCardProps['termination'],
  b: NodeDetailCardProps['termination']
): boolean => {
  if (Object.is(a, b)) return true
  if (!a || !b) return false
  return (a.reason ?? null) === (b.reason ?? null) && (a.reasonCode ?? null) === (b.reasonCode ?? null)
}

const detailEqual = (a: NodeDetailSource | null | undefined, b: NodeDetailSource | null | undefined): boolean => {
  if (Object.is(a, b)) return true
  if (!a || !b) return false
  const keys = new Set([...Object.keys(a), ...Object.keys(b)])
  for (const key of keys) {
    if (!Object.prototype.hasOwnProperty.call(a, key) || !Object.prototype.hasOwnProperty.call(b, key)) return false
    const av = (a as unknown as Record<string, unknown>)[key]
    const bv = (b as unknown as Record<string, unknown>)[key]
    if (Object.is(av, bv)) continue
    // 唯一已知嵌套结构：termination（reason / reasonCode）。
    if (key === 'termination' && flatObjectEqual(av, bv)) continue
    // 未知字段（含未知对象字段）值/身份不同 ⇒ 保守 false。
    return false
  }
  return true
}

const childDetailEqual = (
  a: ClusterChildDetail | null | undefined,
  b: ClusterChildDetail | null | undefined
): boolean => {
  if (Object.is(a, b)) return true
  if (!a || !b) return false
  const keys = new Set([...Object.keys(a), ...Object.keys(b)])
  for (const key of keys) {
    if (!Object.prototype.hasOwnProperty.call(a, key) || !Object.prototype.hasOwnProperty.call(b, key)) return false
    const av = (a as unknown as Record<string, unknown>)[key]
    const bv = (b as unknown as Record<string, unknown>)[key]
    // 已知字段皆为原语/null；未知对象字段只有在同一身份时才相等（保守）。
    if (!Object.is(av, bv)) return false
  }
  return true
}

const stringArrayEqual = (a: readonly string[] | null | undefined, b: readonly string[] | null | undefined): boolean => {
  if (Object.is(a, b)) return true
  if (!a || !b) return false
  if (a.length !== b.length) return false
  for (let index = 0; index < a.length; index += 1) if (a[index] !== b[index]) return false
  return true
}

const parentNameOf = (node: ClusterTreeNodeVM, vm: ClusterTreeVM): string | null => {
  if (node.parentId === null) return null
  if (node.parentId === vm.rootId) return '主会话'
  return vm.nodes[node.parentId]?.displayName ?? node.parentId
}

const vmViewEqual = (
  prevNode: ClusterTreeNodeVM,
  prevVm: ClusterTreeVM,
  nextNode: ClusterTreeNodeVM,
  nextVm: ClusterTreeVM
): boolean => {
  if (prevVm === nextVm) return true
  if (prevVm.rootId !== nextVm.rootId) return false
  if (prevVm.order.length !== nextVm.order.length) return false
  if (parentNameOf(prevNode, prevVm) !== parentNameOf(nextNode, nextVm)) return false
  const prevBranch = branchOf(prevNode, prevVm)
  const nextBranch = branchOf(nextNode, nextVm)
  if ((prevBranch?.label ?? null) !== (nextBranch?.label ?? null)) return false
  return true
}

export function nodeDetailCardPropsEqual(prev: NodeDetailCardProps, next: NodeDetailCardProps): boolean {
  if (prev === next) return true
  if (prev.readonly !== next.readonly) return false
  if (prev.allowJump !== next.allowJump) return false
  if (prev.inputMarkdown !== next.inputMarkdown) return false
  if (prev.outputMarkdown !== next.outputMarkdown) return false
  if (prev.detailMode !== next.detailMode) return false
  if (!terminationEqual(prev.termination, next.termination)) return false
  if (!!prev.actions !== !!next.actions) return false
  if (prev.onNavigate !== next.onNavigate) return false
  if (prev.onClose !== next.onClose) return false
  if (prev.onRequestTerminate !== next.onRequestTerminate) return false
  if (!stringArrayEqual(prev.navChain, next.navChain)) return false
  if (!nodeValueEqual(prev.node, next.node)) return false
  if (!detailEqual(prev.detail, next.detail)) return false
  if (!childDetailEqual(prev.childDetail, next.childDetail)) return false
  if (!vmViewEqual(prev.node, prev.vm, next.node, next.vm)) return false
  return true
}
