// R9 子集窄 barrel（2026-10-27）：clusterIsoLayout 反拆移出 R9。
// view 只消费 baseLForWidth / layoutClusterIso / ClusterIsoPoint / ClusterIsoLayout，
// 这里显式转发到已恢复的 geometry 与窄 shim，避免 `export *` 把 dist 全量再导出
// 造成的同名冲突与类型 any 化。
export { ISO_LABEL_HEIGHT, baseLForWidth } from './clusterIsoGeometry'
export type { ClusterIsoLayout, ClusterIsoPoint } from './clusterIsoGeometry'
export { layoutClusterIso } from './clusterIsoLayout'
