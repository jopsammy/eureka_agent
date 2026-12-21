/**
 * f27 R0（2026-10-25）：`ClusterTreeCard` 行为中性预拆后的**再导出壳**。
 *
 * 拆分（R0_CONTRACT §1/§4，单一 owner）：
 * - `ClusterTreeCardModel.ts`：`errorMessageOf` / `registerClusterVm` / `countDescendants`
 *   / `outputKindOf` / `previewOf` / `branchOf` / `createdLabelOf` 等纯辅助；
 * - `NodeActionPanel.tsx`：终止动作控制器；
 * - `NodeDetailCard.tsx`：详情卡主渲染。
 *
 * 本文件**只做再导出**，不新增实现；既有 import 面（`./ClusterTreeCard`）保持不变。
 * DOM 锚点 / 样式 / 文案 / 事件 / z-index / 单例语义均未改变。
 */
export type { NodeOutputKind } from '../../../../../../../modules/模块12_集群树可视化/src/view/ClusterTreeCardModel'
export { countDescendants, errorMessageOf, outputKindOf, registerClusterVm } from '../../../../../../../modules/模块12_集群树可视化/src/view/ClusterTreeCardModel'
export type { NodeActionPanelProps } from '../../../../../../../modules/模块12_集群树可视化/src/view/NodeActionPanel'
export { NodeActionPanel } from '../../../../../../../modules/模块12_集群树可视化/src/view/NodeActionPanel'
export type { NodeDetailCardProps, NodeDetailSource } from '../../../../../../../modules/模块12_集群树可视化/src/view/NodeDetailCard'
export { NodeDetailCard } from '../../../../../../../modules/模块12_集群树可视化/src/view/NodeDetailCard'
