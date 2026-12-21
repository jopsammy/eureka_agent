/**
 * f27 WP-B（B2/IS2）：集群树节点呈现（树可视组件的单节点行）。
 *
 * 契约（C2，2026-10-17 主线程冻结，逐字为准；topology §6.1）：
 *   `ClusterTreePanel({ vm, layout, actions, onNavigate })`；
 *   `ClusterTreeViewport({ vm, layout, renderItem, windowLimit })`。
 *   本组件 = WP-E `renderItem` 的默认节点实现（props 以 node + 布局几何为最小面）。
 *
 * 纪律：
 * - 角色视觉一律查 `subagentVisual` 表（`iconForRole` / `accentForRole`），禁止就地硬编码
 *   role → 图标/配色（WP-B brief 禁区）。
 * - 状态桶一律经 WP-A `bucketOfState`（唯一口径经 `subagentState.deriveProjections`），
 *   本组件不自行判定「运行中 / 已收口 / 被终止」。
 * - 本组件不发导航事件、不造导航通路；点进由 `ClusterTreePanel` 经
 *   `EVENT_NAMES.NAVIGATE_SUBAGENT`（含完整 `navChain`）发出（I4）。
 * - F3/F4（2026-10-21 技术收尾）：节点动作只消费 C2 `actions`（WP-D `useClusterTreeActions`），
 *   不重复实现 IPC；失败 fail-loud（role=alert，不伪造成功）。
 *   根节点（= 终止 actor 自身）不提供动作入口（契约严格祖先语义）。
 * - R2-3（2026-10-24，M13 原子终止）：行视图复用同一 `NodeActionPanel`（终止控制器 +
 *   回执抽屉），删除内联 ConfirmBar 与任务书退役的两步父留言输入
 *   （`sendParentMessage` 已退役；`[data-cluster-message-input]` 必须为 0）。
 * - 文案内联中文常量（邻近组件 E19 裁决②先例：locales 文件不属本工作包写面）。
 *
 * 证据：test_reports/f27/wp-b/**（browser 组件测试）；动作面 = test_reports/f27/final_tech/**。
 */
import { ARBITRATION_STATUS_LABELS, type ArbitrationStatus } from '../domain/arbitration'
import {
  bucketOfState,
  type ClusterNodeBucket,
  type ClusterTreeLayoutNode,
  type ClusterTreeNodeVM,
  DEFAULT_CLUSTER_INDENT,
  DEFAULT_CLUSTER_ROW_HEIGHT} from '../domain/clusterTree'
import type { SubagentState, SubtreeActivity } from '../domain/state'
import { accentForRole, iconForRole } from './subagentVisual'
import { type KeyboardEvent, memo, type MouseEvent,useCallback, useState } from 'react'
import styled from 'styled-components'

import type { ClusterTreeActions } from './types'
// 终止门口径（2026-11-26 澄清 · F702 面-A 考古结论）：
// - 本组件只提供**子树级**终止（`NodeActionPanel` → `terminateNode(id,'subtree')`）；子树级门由 f39 activity-scoped 负责。
// - `canTerminateLifecycle`（node-level，仅 `running` 可停）当前**无消费者**；若未来引入节点级终止入口，必须接它。
//   注意：不可接到子树按钮——f39 要求 `unknown` 不得 no-op（unknown 仍应能停后代 run）。
import {
  isNodeLifecycleClickable,
  nodeLifecycleHintOf,
  nodeLifecycleLabel,
  nodeLifecycleOf,
  nodeStoppedReasonLabel,
  subtreeTerminableOf,
  terminateBlockedReasonOf
} from './ClusterTreeCardModel'
import { NodeActionPanel, useSubtreeActivityOf } from './NodeActionPanel'
import { shouldShowPreTerminating, usePreTermination } from './preTerminationOverlay'

/**
 * R15 W2-E2：9 态 → **四态主状态文案**。
 *
 * completed / terminated / failed 只是 `stopped` 的原因，不再作为主状态文案；
 * raw 9 态仍由 `data-cluster-state` 承载（既有断言零改）。
 * 画布 `LabelLayer` 复用本表，值变化即自动跟随四态文案（无需越界改 LabelLayer）。
 */
export const CLUSTER_STATE_LABELS: Record<SubagentState, string> = {
  requested: '在动',
  spawning: '在动',
  running: '在动',
  blocked: '在动',
  settling: '在动',
  succeeded: '停了',
  failed: '停了',
  cancelled: '停了',
  unknown: '状态不明'
}

/** 状态桶 → 低调标记点色（桶语义来自 WP-A，本表只承担呈现）。 */
const BUCKET_TONE: Record<ClusterNodeBucket, string> = {
  running: 'var(--color-primary, #228be6)',
  blocked: '#d48806',
  requested: '#8a8f98',
  completed: '#52c41a',
  terminated: '#cf1322',
  unknown: '#8a8f98'
}

export interface ClusterTreeNodeProps {
  node: ClusterTreeNodeVM
  /** 布局行（WP-A `clusterTree.layoutClusterTree` 产物）；缺省按 depth 回退缩进。 */
  geometry?: ClusterTreeLayoutNode
  /** 行高（布局 `rowHeight`）；缺省 = WP-A 默认行高。 */
  rowHeight?: number
  /** 激活（点进）回调；导航事件由 Panel 统一发出。 */
  onActivate?: (node: ClusterTreeNodeVM) => void
  /** WP-D 动作面（C2 冻结字段）；缺省 = 无动作入口（F1/F2 最小形态）。 */
  actions?: ClusterTreeActions
  /** 外层容器已提供 data-cluster-node 时，内层节点改用独立锚点，避免重复计数。 */
  dataNodeAttribute?: string
  /**
   * f39 W3：子树活动查找（显式优先；缺省经 `SubtreeActivityContext`）。
   * 返回 undefined/null ⇒ 无聚合，终止门回退节点 run 态（不伪造活动）。
   */
  subtreeActivityOf?: (id: string) => SubtreeActivity | undefined | null
}

export const ClusterTreeNode = memo(
  ({ node, geometry, rowHeight, onActivate, actions, dataNodeAttribute, subtreeActivityOf }: ClusterTreeNodeProps) => {
    const [confirming, setConfirming] = useState(false)
    const contextSubtreeActivityOf = useSubtreeActivityOf()
    const lookupSubtreeActivity = subtreeActivityOf ?? contextSubtreeActivityOf ?? undefined
    const subtreeActivity = lookupSubtreeActivity?.(node.id) ?? null
    // O8：预终止 overlay（显式非终态）。真实终态/已完成优先，绝不复用终态属性。
    const preTermination = usePreTermination(node.id)
    const showPreTerminating = shouldShowPreTerminating(Boolean(preTermination), node)

    const Icon = iconForRole(node.role)
    const accent = accentForRole(node.role)
    const bucket = bucketOfState(node.state)
    // R15 W2-E2：主状态 = 四态；9 态只作 raw 属性/原因（stopped 原因不得冒充主状态）。
    const lifecycleView = nodeLifecycleOf(node, subtreeActivity)
    const lifecycle = lifecycleView.lifecycle
    const stateLabel = nodeLifecycleLabel(lifecycleView)
    const stoppedReasonLabel = nodeStoppedReasonLabel(lifecycleView.stoppedReason)
    const lifecycleHint = nodeLifecycleHintOf(lifecycleView)
    const clickable = isNodeLifecycleClickable(lifecycle)
    const indent = geometry ? geometry.x : node.depth * DEFAULT_CLUSTER_INDENT
    const height = typeof rowHeight === 'number' && rowHeight > 0 ? rowHeight : DEFAULT_CLUSTER_ROW_HEIGHT
    const title = node.displayName || node.id
    const canAct = Boolean(actions) && node.parentId !== null && clickable
    const arbitrationStatus: ArbitrationStatus | undefined = node.arbitration?.status
    const actionBlocked = arbitrationStatus === 'arbitrating' || arbitrationStatus === 'terminated'
    // f39 W3：终止门 = 子树活动（activity-scoped）；无聚合才回退 run 态（唯一口径见 CardModel）。
    const subtreeTerminable = subtreeTerminableOf(node, subtreeActivity)
    // preparing（占位）不可停；真实节点保持 f39 activity-scoped（父 stopped + 后代 running 仍可停）。
    const terminateDisabled = actionBlocked || !subtreeTerminable || !clickable
    const stateReason = terminateBlockedReasonOf(node.state)
    const actionLabel = actionBlocked
      ? arbitrationStatus === 'arbitrating'
        ? '仲裁中'
        : '已终止'
      : subtreeTerminable
        ? '终止'
        : lifecycle === 'stopped'
          ? '已停'
          : lifecycle === 'unknown'
            ? '状态不明'
            : '不可终止'

    const openConfirm = useCallback((event: MouseEvent<HTMLButtonElement>) => {
      event.stopPropagation()
      setConfirming(true)
    }, [])

    const closeConfirm = useCallback(() => {
      setConfirming(false)
    }, [])

    const handleKeyDown = useCallback(
      (event: KeyboardEvent<HTMLDivElement>) => {
        if (event.target !== event.currentTarget) return
        if (!clickable) return
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault()
          onActivate?.(node)
        }
      },
      [clickable, node, onActivate]
    )

    const handleActivate = useCallback(() => {
      if (!clickable) return
      onActivate?.(node)
    }, [clickable, node, onActivate])

    return (
      <>
        <Row
          role={clickable ? 'button' : undefined}
          tabIndex={clickable ? 0 : -1}
          title={`${title}（${stateLabel}${stoppedReasonLabel ? ` · ${stoppedReasonLabel}` : ''}）`}
          aria-label={`${title}（${stateLabel}${stoppedReasonLabel ? ` · ${stoppedReasonLabel}` : ''}）`}
          {...{ [dataNodeAttribute ?? 'data-cluster-node']: node.id }}
          data-cluster-node-kind="real"
          data-cluster-depth={node.depth}
          data-cluster-row={geometry ? geometry.row : undefined}
          data-cluster-role={node.role}
          data-cluster-state={node.state}
          data-cluster-bucket={bucket}
          data-cluster-lifecycle={lifecycle}
          data-cluster-stopped-reason={lifecycleView.stoppedReason ?? undefined}
          data-cluster-revivable={lifecycle === 'stopped' ? 'true' : undefined}
          data-cluster-lifecycle-hint={lifecycleHint ?? undefined}
          data-cluster-clickable={clickable ? 'true' : 'false'}
          data-cluster-terminated={node.terminated ? 'true' : 'false'}
          data-pre-terminating={showPreTerminating ? 'true' : undefined}
          data-terminate-request-id={showPreTerminating ? preTermination?.requestId : undefined}
          data-cluster-can-act={canAct && subtreeTerminable ? 'true' : 'false'}
          data-cluster-arbitration={arbitrationStatus}
          data-cluster-arbitration-silence={
            node.arbitration?.silenceMs !== undefined ? String(node.arbitration.silenceMs) : undefined
          }
          $indent={indent}
          $height={height}
          $terminated={node.terminated}
          onClick={handleActivate}
          onKeyDown={handleKeyDown} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx:121:9:Row" >
          <RoleIcon data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx:143:11:RoleIcon">
            <Icon size={13} strokeWidth={1.8} color={accent} aria-hidden="true"  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx:144:13:Icon" />
          </RoleIcon>
          <NodeName $terminated={node.terminated} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx:146:11:NodeName" >{title}</NodeName>
          {node.role !== 'unknown' ? <RoleTag data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx:147:38:RoleTag">{node.role}</RoleTag> : null}
          <StateDot $tone={BUCKET_TONE[bucket]} aria-hidden="true"  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx:148:11:StateDot" />
          <StateText data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx:149:11:StateText">{stateLabel}</StateText>
          {showPreTerminating ? (
            <PreTermTag
              data-cluster-pre-terminating-badge="true"
              title="终止请求已发出，等待真实终态确认（非终态）">
              终止中…
            </PreTermTag>
          ) : null}
          {arbitrationStatus ? (
            <ArbitrationTag
              $tone={arbitrationStatus}
              data-cluster-arbitration-badge={arbitrationStatus}
              title={`${ARBITRATION_STATUS_LABELS[arbitrationStatus]}（叠加态，不替代会话状态）`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx:151:13:ArbitrationTag" >
              {ARBITRATION_STATUS_LABELS[arbitrationStatus]}
            </ArbitrationTag>
          ) : null}
          {canAct ? (
            <ActionGroup data-cluster-actions="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx:159:13:ActionGroup" >
              <ActionButton
                type="button"
                data-cluster-action="terminate"
                data-cluster-action-target={node.id}
                aria-label={terminateDisabled ? `不可终止 ${title}` : `终止 ${title} 及其下级`}
                disabled={terminateDisabled}
                title={
                  arbitrationStatus === 'arbitrating'
                    ? '仲裁中（仲裁流程已接管终止）'
                    : arbitrationStatus === 'terminated'
                      ? '已终止（仲裁已确认）'
                      : subtreeTerminable
                        ? '终止该节点及其下级中仍在运行的 run'
                        : node.terminated
                          ? '已终止（终态不可逆）'
                          : stateReason ?? '该节点及其下级均已静默（无运行中的 run）'
                }
                data-cluster-action-blocked={
                  actionBlocked ? arbitrationStatus : !subtreeTerminable ? 'all_silent' : undefined
                }
                onClick={openConfirm} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx:160:15:ActionButton" >
                {actionLabel}
              </ActionButton>
            </ActionGroup>
          ) : null}
        </Row>
        <NodeActionPanel
          node={node}
          title={title}
          actions={actions}
          subtreeActivity={subtreeActivity}
          actionBlocked={actionBlocked}
          arbitrationStatus={arbitrationStatus}
          open={confirming}
          onClose={closeConfirm}
         data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx:192:9:NodeActionPanel" />
      </>
    )
  }
)

ClusterTreeNode.displayName = 'ClusterTreeNode'

export default ClusterTreeNode

const Row = styled.div<{ $indent: number; $height: number; $terminated: boolean }>`
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100%;
  height: ${(p) => p.$height}px;
  padding: 0 10px 0 ${(p) => p.$indent + 10}px;
  border: none;
  background: transparent;
  color: inherit;
  font-size: 12px;
  line-height: 1;
  text-align: left;
  cursor: pointer;
  opacity: ${(p) => (p.$terminated ? 0.72 : 1)};

  &:hover {
    background: var(--color-list-item-hover, rgba(127, 127, 127, 0.08));
  }

  &:focus-visible {
    outline: 1px solid var(--color-primary, #228be6);
    outline-offset: -1px;
  }
`

const RoleIcon = styled.span`
  display: inline-flex;
  align-items: center;
  flex-shrink: 0;
`

const NodeName = styled.span<{ $terminated: boolean }>`
  flex: 1 1 auto;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--color-text-1, inherit);
  text-decoration: ${(p) => (p.$terminated ? 'line-through' : 'none')};
`

const RoleTag = styled.span`
  flex-shrink: 0;
  padding: 0 4px;
  border: 1px solid var(--color-border, rgba(127, 127, 127, 0.28));
  border-radius: 3px;
  color: var(--color-text-3, #8a8f98);
  font-size: 10px;
  line-height: 14px;
`

const StateDot = styled.span<{ $tone: string }>`
  flex-shrink: 0;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background-color: ${(p) => p.$tone};
`

const StateText = styled.span`
  flex-shrink: 0;
  min-width: 34px;
  color: var(--color-text-2, #8a8f98);
  font-size: 11px;
  text-align: right;
`

/** O8：预终止（非终态）徽标——与终态红色区分（琥珀/中性），不参与状态桶。 */
const PreTermTag = styled.span`
  flex-shrink: 0;
  padding: 0 4px;
  border: 1px dashed #d48806;
  border-radius: 3px;
  color: #d48806;
  font-size: 10px;
  line-height: 14px;
  animation: eureka-preterm-pulse 1.2s ease-in-out infinite;

  @keyframes eureka-preterm-pulse {
    0%,
    100% {
      opacity: 0.55;
    }
    50% {
      opacity: 1;
    }
  }
`

const ArbitrationTag = styled.span<{ $tone: ArbitrationStatus }>`
  flex-shrink: 0;
  padding: 0 4px;
  border: 1px solid
    ${(p) => (p.$tone === 'terminated' ? '#cf1322' : p.$tone === 'arbitrating' ? '#8fa3c8' : '#d48806')};
  border-radius: 3px;
  color: ${(p) => (p.$tone === 'terminated' ? '#cf1322' : p.$tone === 'arbitrating' ? '#8fa3c8' : '#d48806')};
  font-size: 10px;
  line-height: 14px;
`

const ActionGroup = styled.span`
  display: inline-flex;
  align-items: center;
  flex-shrink: 0;
  margin-left: 2px;
`

const ActionButton = styled.button`
  height: 20px;
  padding: 0 6px;
  border: 1px solid var(--color-border, rgba(127, 127, 127, 0.32));
  border-radius: 4px;
  background: transparent;
  color: var(--color-text-2, #8a8f98);
  font-size: 10px;
  line-height: 18px;
  cursor: pointer;

  &:hover:not(:disabled) {
    border-color: #cf1322;
    color: #cf1322;
  }

  &:disabled {
    cursor: not-allowed;
    opacity: 0.5;
  }
`

