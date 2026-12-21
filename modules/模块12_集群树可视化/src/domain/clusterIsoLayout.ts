// R9 子集窄 shim（2026-10-27）：clusterIsoLayout 反拆移出 R9。
// 只保留布局入口，并给 dist 的 JS 实现补本地签名，避免调用点退化为 any。
import { layoutClusterIso as layoutClusterIsoImpl } from '../../dist/index.js'
import type { ClusterTreeVM } from './clusterTree'
import type { ClusterIsoLayout } from './clusterIsoGeometry'

export interface ClusterIsoLayoutOptions {
  baseL?: number
  [key: string]: unknown
}

export const layoutClusterIso = (
  vm: ClusterTreeVM,
  options?: ClusterIsoLayoutOptions
): ClusterIsoLayout => layoutClusterIsoImpl(vm, options) as ClusterIsoLayout
