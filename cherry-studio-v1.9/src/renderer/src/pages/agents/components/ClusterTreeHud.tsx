/**
 * f27 R0（2026-10-25）：`ClusterTreeHud` 行为中性预拆后的**再导出壳**。
 *
 * 拆分（R0_CONTRACT §1/§4，单一 owner）：
 * - `ClusterTreeHudStore.ts`：fs 单例 + camera 商店/命令总线；
 * - `ClusterTreeHudMeta.ts`：`headerMetaOf` / `ClusterTreeTurnMeta` / 纯格式化辅助；
 * - `ClusterTreeHudTopBar.tsx`：顶栏（含兼容导出 `ClusterTreeHeader`）；
 * - `ClusterTreeHudBottomBar.tsx`：底栏 + `ClusterTreeStatsRow`。
 *
 * 本文件**只做再导出**，不新增实现；既有 import 面（`./ClusterTreeHud`）保持不变。
 * DOM 锚点 / 样式 / 文案 / 事件 / z-index / 单例语义均未改变。
 */
export type { ClusterTreeBottomBarProps } from '../../../../../../../modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar'
export { ClusterTreeBottomBar, ClusterTreeStatsRow } from '../../../../../../../modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar'
export type { ClusterScene, ClusterTreeTurnMeta } from '../../../../../../../modules/模块12_集群树可视化/src/view/ClusterTreeHudMeta'
export { CLUSTER_INSET_BOTTOM, CLUSTER_INSET_TOP } from '../../../../../../../modules/模块12_集群树可视化/src/view/ClusterTreeHudMeta'
export type { ClusterCamCommands, ClusterCanvasCamState } from '../../../../../../../modules/模块12_集群树可视化/src/view/ClusterTreeHudStore'
export {
  clusterCamSnapshot,
  clusterFsSnapshot,
  fitClusterCam,
  publishClusterCam,
  registerClusterCamCommands,
  resetClusterCamFocus,
  setClusterFs,
  subscribeClusterCam,
  subscribeClusterFs,
  toggleClusterFs,
  zoomClusterCamBy
} from '../../../../../../../modules/模块12_集群树可视化/src/view/ClusterTreeHudStore'
export type { ClusterTreeTopBarProps } from '../../../../../../../modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar'
export { ClusterTreeHeader, ClusterTreeTopBar } from '../../../../../../../modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar'
