import type { ClusterTreeVM } from '../domain/clusterTree'

export const CLUSTER_INSET_TOP = 40
export const CLUSTER_INSET_BOTTOM = 40

export type ClusterScene = 'current' | 'archive'

export interface ClusterTreeTurnMeta {
  start: string | null
  duration: string | null
  tools: number | null
  work?: string | null
  unassigned?: number | null
}

export interface HeaderMeta {
  delegates: number
  maxDepth: number
  leaves: number
}

export const headerMetaOf = (vm: ClusterTreeVM): HeaderMeta => {
  let maxDepth = 0
  let leaves = 0
  for (const id of vm.order) {
    const node = vm.nodes[id]
    if (!node) continue
    if (node.depth > maxDepth) maxDepth = node.depth
    if (node.children.length === 0) leaves += 1
  }
  return { delegates: Math.max(0, vm.order.length - 1), maxDepth, leaves }
}

export const anomalyCountOf = (vm: ClusterTreeVM): number =>
  vm.order.reduce((count: number, id: string) => {
    const node = vm.nodes[id]
    return node && (node.state === 'blocked' || node.state === 'failed' || node.state === 'cancelled')
      ? count + 1
      : count
  }, 0)

export const STAT_TOTAL_LABEL = '总计'

export const BUCKET_ORDER = ['running', 'blocked', 'completed', 'terminated', 'requested', 'unknown'] as const
export type StatusBucket = (typeof BUCKET_ORDER)[number]

export const BUCKET_ZH: Record<StatusBucket, string> = {
  running: '运行',
  blocked: '阻塞',
  completed: '完成',
  terminated: '终止',
  requested: '请求',
  unknown: '未知'
}

export const BUCKET_TITLE: Record<StatusBucket, string> = {
  running: '运行：当前正在执行（含启动/结算）',
  blocked: '阻塞：被治理或依赖阻塞，等待裁决/外部条件',
  completed: '完成：已成功结束',
  terminated: '终止：已终止（取消/失败）',
  requested: '请求：已发起请求但尚未开始执行',
  unknown: '未知：状态无法判定（数据缺失/未登记）'
}

export const hasText = (value: string | null | undefined): value is string =>
  typeof value === 'string' && value !== ''
