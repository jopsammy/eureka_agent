/**
 * f27 R4-2 卡壳 → R4-4 完整化 → R5 R2-C2 详情卡收口：`NodeDetailCard`（V10.3 §七 / C6）。
 *
 * 写面纪律：本文件**不含** `NodeActionPanel` / `registerClusterVm` / `countDescendants` 的既有行为
 * （终止确认弹层仍由 `NodeActionPanel` 承担；纯辅助在 `ClusterTreeCardModel`）。字段与锚点：
 *   `[data-cluster-card]` + `[data-card-field="parent|branch|created|elapsed|tools|lastTool"]`
 *   （`名称` 与标题重复 ⇒ 删除；`分支` 仅 depth>1 且 ≠ 上级；`耗时/工具` 仅子会话详情有值时渲染）
 *   `[data-last-tool-live]`（R5-10：running/spawning 动态，其余静态；无工具整行省略）
 *   `[data-card-output]` / `data-output-kind`（4 类）；`[data-card-detail="open|inline"]`
 *   `[data-review-open="detail"]`（R5-09：**唯一** `详情` 入口 → 右侧全文抽屉，任务/汇报分区）
 *   `data-detail-source="block"`（委派块兜底时诚实标注；子会话消息优先）
 *   `[data-cluster-action="terminate"]`（卡内终止入口；仅 actions + 非根 + 非只读；点击只调宿主回调）
 *   `[data-jump-session]`（真实 eureka 子会话 id；根节点 / 无回调 / 只读 ⇒ disabled + title）
 *   `[data-nav-path]`（根→目标祖先链，由 `ClusterTreePanel.buildClusterNavChain` 提供）
 *   `[data-card-close]` + Esc 阶梯（审阅抽屉 → 终止确认 → 卡片）
 *
 * R5-08：`detailMode`（compact / full）是**两种布局**——
 *   compact = 右下小卡片浮块（288px，字号紧凑，详情走抽屉）；
 *   full = 面板右侧详情列（360px，顶底对齐 40px chrome，任务/汇报全文内联）；
 *   不是同一列框缩放。未传时回落到模块内全屏商店（宿主可显式覆盖）。
 * R5-20：卡片进场淡入 + 位移/缩放（`prefers-reduced-motion: reduce` 关闭）。
 * R5-24：running/spawning 空态 = 「正在链接拟态神经网络集群…」；非运行 = 诚实空态。
 * R5-25：紧凑/全屏分别调字号、间距、分区，消除大块留白。
 *
 * 数据纪律：parent 由 VM 直接可得；branch 由「根下第一层祖先」推导并与上级去重；
 * created 只取真实 `detail.createdAt`；任务/汇报/耗时/工具/最后工具缺源整行省略，禁止编造。
 * R5 详情一致性（2026-10-25）：行标签统一「耗时」；compact 抽屉通过 `meta` / `footer`
 * 补齐上级/分支/创建/耗时/工具/最后工具与跳转/终止（复用卡片按钮与 handler，不重复业务逻辑）。
 */
import type { ClusterTreeNodeVM, ClusterTreeVM } from '../domain/clusterTree'
import { r12MarkId, r12TermId } from '../domain/r12Marks'
import { memo, type MouseEvent, type ReactNode, useEffect, useState } from 'react'
import styled, { keyframes } from 'styled-components'

import type { ClusterChildDetail, ClusterTreeActions, NodeDetailSource } from './types'
import { nodeDetailCardPropsEqual } from './nodeDetailCardMemo'
import { formatDuration } from '../domain/time'
import {
  branchOf,
  createdLabelOf,
  isLiveToolState,
  lastToolOf,
  type NodeDetailMode,
  outputKindOf,
  resolveDetailMode,
  subtreeTerminableOf,
  terminateBlockedReasonOf
} from './ClusterTreeCardModel'
import { useSubtreeActivityOf } from './NodeActionPanel'
import { type ClusterReviewSection, ClusterTreeReviewDrawer, renderMarkdown } from './ClusterTreeReviewDrawer'
import { isTerminationSummaryText, resolveReportSource } from './reportSourceModel'
import { REASON_LABELS } from './ReceiptDrawer'
import { G4_TOKENS } from './CubeNode'
import { useBodyFullscreen } from './ClusterTreeHudStore'

const ROOT_PARENT = '人类（主会话）'

/**
 * 9 态中文状态词（V10.3 卡片顶部；语义与 `ClusterTreeNode.CLUSTER_STATE_LABELS`
 * 逐字一致，9 态集合不变）。此处就地留一份而不从 `./ClusterTreeNode` 反向导入：
 * `ClusterTreeNode` 已从 `NodeActionPanel` 导入，反向导入会形成模块环
 * （Browser Mode 下有 TDZ 风险，见 AGENTS.md §4.8）。
 */
const CARD_STATE_LABELS: Record<ClusterTreeNodeVM['state'], string> = {
  requested: '已请求',
  spawning: '启动中',
  running: '运行中',
  blocked: '阻塞',
  settling: '结算中',
  succeeded: '已完成',
  failed: '被终止',
  cancelled: '已取消',
  unknown: '未知'
}

export interface NodeDetailCardProps {
  node: ClusterTreeNodeVM
  vm: ClusterTreeVM
  /** 根 → … → 目标 的祖先链（非法/孤儿 = null，不伪造）。 */
  navChain?: string[] | null
  /** 跳转真实子会话（缺省 ⇒ 跳转禁用，禁止映射会话/造页）。 */
  onNavigate?: (id: string) => void
  onClose: () => void
  /** 只读（历史 / 回放）⇒ 跳转与终止不可用。 */
  readonly?: boolean
  /**
   * R5 详情一致性（归档详情）：`true` ⇒ 只读卡仍允许跳转（终止仍由 `actions` 控制）。
   * 缺省 `false`，保持既有「只读 = 跳转禁用」语义。
   */
  allowJump?: boolean
  /** 真实原始任务 Markdown（父级交办原文）；缺省 = 未接入，不编造。 */
  inputMarkdown?: string | null
  /** 真实最终汇报 Markdown（子会话产物）；缺省 = 未接入，不编造。 */
  outputMarkdown?: string | null
  /** 人类终止信息（理由 / reason_code）；缺省 = 无理由。 */
  termination?: { reason?: string | null; reasonCode?: string | null } | null
  /**
   * 真实数据源（R4-8-C）：`SubagentMessageBlock` + `ChildSessionEntity` 直读。
   * 缺省 ⇒ 无可信字段（`created` 行整行省略，不编造）。
   */
  detail?: NodeDetailSource
  /**
   * R5b：选定子会话的真实消息详情（`useClusterChildDetail`；任务/汇报/工具数/耗时/最后工具）。
   * 缺省 ⇒ 回落 `detail` / `inputMarkdown`（不编造），时间/工具/最后工具行整行省略。
   */
  childDetail?: ClusterChildDetail | null
  /**
   * R5-08：详情形态。宿主（Panel）可显式指定；缺省 ⇒ 跟随模块内全屏商店。
   */
  detailMode?: NodeDetailMode
  /**
   * 动作面（f27 R5 P0-4/P0-11）：提供且非根 / 非只读 ⇒ 卡内渲染终止入口。
   * 终止确认弹层由宿主（Panel/Canvas）承载，卡片**不重复实现**。
   */
  actions?: ClusterTreeActions
  /** 请求终止（点击终止…时调用；只传 id，确认流程归宿主）。 */
  onRequestTerminate?: (id: string) => void
}

/**
 * Card data source moved to `./types` (R1).
 * Re-exported here to keep the existing import surface intact.
 */
export type { NodeDetailSource }

/** 内部实现（**不**经 `view/index.ts` 导出）；memo 包壳见文件末尾。 */
export const NodeDetailCardImpl = ({
  node,
  vm,
  navChain,
  onNavigate,
  onClose,
  readonly = false,
  allowJump = false,
  inputMarkdown,
  outputMarkdown,
  termination,
  detail,
  childDetail,
  detailMode,
  actions,
  onRequestTerminate
}: NodeDetailCardProps) => {
  // F02 只读取证（默认 OFF）：仅当「本次终态样本目标 == 本卡节点」时，在渲染入口写
  // `detail_render`（first-write-wins）。不看 `__f02TermId` 历史值、不进状态、不 await、不抛；
  // 未开启 instrument ⇒ `r12MarkId` 直接返回。目的：用 `--render-decomp` 的 `__f02m` 读回，
  // 判定 flip 提交（t_decide→t_ui）内是否包含详情卡渲染。
  if (r12TermId() === node.id) r12MarkId('detail_render', node.id)
  const fullscreen = useBodyFullscreen()
  const mode = resolveDetailMode(detailMode, fullscreen)
  const [reviewSection, setReviewSection] = useState<ClusterReviewSection | null>(null)
  const outputKind = outputKindOf(node.state)
  const name = node.displayName || node.id
  const parentName = node.parentId
    ? node.parentId === vm.rootId
      ? '主会话'
      : (vm.nodes[node.parentId]?.displayName ?? node.parentId)
    : ROOT_PARENT
  const branchCandidate = branchOf(node, vm)
  // R5b：`分支` 只在 depth>1 且与上级不同义时显示（depth1 与上级同义 ⇒ 去重不渲染）。
  const branch = branchCandidate && branchCandidate.label !== parentName ? branchCandidate : null
  const createdLabel = createdLabelOf(detail?.createdAt)
  const isRoot = node.parentId === null
  const canTerminate = !!actions && !readonly && node.parentId !== null
  const arbitrationStatus = node.arbitration?.status
  const terminateBlocked = arbitrationStatus === 'arbitrating' || arbitrationStatus === 'terminated'
  // f39 W3：终止门 = 子树活动（activity-scoped）；无聚合才回退节点 run 态（唯一口径见 CardModel）。
  const lookupSubtreeActivity = useSubtreeActivityOf()
  const subtreeActivity = lookupSubtreeActivity?.(node.id) ?? null
  const stateTerminable = subtreeTerminableOf(node, subtreeActivity)
  const terminateDisabled = terminateBlocked || !stateTerminable
  const terminateLabel = arbitrationStatus === 'arbitrating'
    ? '仲裁中'
    : arbitrationStatus === 'terminated'
      ? '已终止'
      : stateTerminable
        ? '终止…'
        : node.terminated
          ? '已终止'
          : node.state === 'succeeded'
            ? '已完成'
            : '不可终止'
  const terminateTitle = arbitrationStatus === 'arbitrating'
    ? '仲裁中（仲裁流程已接管终止）'
    : arbitrationStatus === 'terminated'
      ? '已终止（仲裁已确认）'
      : stateTerminable
        ? `终止该节点及其下级（${name}）`
        : node.terminated
          ? '已终止（终态不可逆）'
          : terminateBlockedReasonOf(node.state) ?? '该节点及其下级均已静默（无运行中的 run）'
  const navigationBlocked = !onNavigate
  const jumpDisabled = (readonly && !allowJump) || isRoot || navigationBlocked
  const jumpTitle = readonly && !allowJump
    ? '历史 / 回放只读，跳转与终止不可用'
    : isRoot
      ? '根节点即主会话自身，无需跳转'
      : navigationBlocked
        ? '宿主未提供导航回调，跳转不可用（不伪造会话/不造页）'
        : `跳转到子会话 ${node.id}`

  // 节点切换 ⇒ 审阅抽屉复位（不把上一个节点的抽屉带到新卡片）。
  useEffect(() => {
    setReviewSection(null)
  }, [node.id])

  // Esc 阶梯（V10.3 `returnOne` → R5b 审阅层）：
  //   审阅抽屉 → 终止确认（点取消）→ 卡片；抽屉层 stopPropagation，防止面板 window 监听越级关闭。
  useEffect(() => {
    const onKeyDown = (event: globalThis.KeyboardEvent) => {
      if (event.key !== 'Escape') return
      if (reviewSection !== null) {
        event.stopPropagation()
        setReviewSection(null)
        return
      }
      const confirm = document.querySelector('[data-cluster-confirm]')
      if (confirm) {
        const cancel = confirm.querySelector('[data-terminate-cancel]') as HTMLElement | null
        if (cancel) {
          event.stopPropagation()
          cancel.click()
          return
        }
      }
      onClose()
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [onClose, reviewSection])

  const childTask = childDetail?.task && childDetail.task.trim() !== '' ? childDetail.task : null
  const childReport = childDetail?.report && childDetail.report.trim() !== '' ? childDetail.report : null
  const providedInput = inputMarkdown && inputMarkdown.trim() !== '' ? inputMarkdown : null
  const providedOutput = outputMarkdown && outputMarkdown.trim() !== '' ? outputMarkdown : null
  const blockTask = detail?.task && detail.task.trim() !== '' ? detail.task : null
  // R8 P：终止摘要 / 真实投递的裁决统一交给 `resolveReportSource`（按文本 + 来源），
  // 这里只做空值归一化——不得先按 decisionSource 把原文丢掉（无终止事实的历史终止回执
  // 仍需作为 termination 原文展示）。
  const blockDecision = detail?.decision && detail.decision.trim() !== '' ? detail.decision : null

  const hasTerminationInfo = Boolean(termination ?? detail?.termination)
  const inputMd = providedInput ?? childTask ?? blockTask
  const inputSource: 'block' | null = !providedInput && !childTask && blockTask ? 'block' : null
  const taskSource: 'message' | 'block' | undefined =
    inputSource === 'block' ? 'block' : childTask ? 'message' : undefined

  // R8 E3：任务空态区分「读取中 / 读取失败 / 真无」，不再一律 `数据未接入`。
  const childDetailStatus = childDetail?.status ?? null
  const childDetailError = childDetail?.error ?? null
  const livePlaceholder = isLiveToolState(node.state) ? '正在链接拟态神经网络集群…' : null
  const taskPlaceholder =
    childDetailStatus === 'loading'
      ? '正在读取子会话…'
      : childDetailStatus === 'error'
        ? `数据未接入（读取失败：${childDetailError ?? '未知原因'}）`
        : (livePlaceholder ?? '无任务信息')

  const elapsedFallbackMs = (() => {
    if (!childDetail?.endedAt || !detail?.createdAt) return null
    const start = Date.parse(detail.createdAt)
    const end = Date.parse(childDetail.endedAt)
    return Number.isFinite(start) && Number.isFinite(end) && end >= start ? end - start : null
  })()
  const elapsedLabel = formatDuration(childDetail?.elapsedMs) ?? formatDuration(elapsedFallbackMs)
  const toolsCount = childDetail?.tools ?? detail?.tools ?? null
  const lastTool = lastToolOf(childDetail)
  const lastToolLive = isLiveToolState(node.state)

  const anchorPath = detail?.anchorPath && detail.anchorPath.trim() !== '' ? detail.anchorPath : null
  const terminationInfo = termination ?? detail?.termination ?? null
  const terminationReason = terminationInfo?.reason?.trim() ?? ''
  const terminationCode = terminationInfo?.reasonCode ?? null
  const terminationLabel = terminationCode
    ? (REASON_LABELS[terminationCode as keyof typeof REASON_LABELS] ?? null)
    : null
  const terminationDetail = [terminationLabel, terminationReason]
    .filter((part): part is string => typeof part === 'string' && part.trim() !== '')
    .join(' · ')
  const terminationText = `人类终止${terminationDetail ? ` · ${terminationDetail}` : '（无理由）'}\nreason_code = ${terminationCode ?? 'null'}`

  // R8 E3：汇报 = 上级实际收到的信息。严格按 GROUP_CONTRACT §3：
  //   子会话消息 last assistant > 块真实 decision > 终止摘要 > none。
  // 协调器通用对账文案 / 终止回执不得冒充真实汇报；无来源时诚实显示「无汇报」。
  // R8 P：无终止事实但块本身是终止回执时，不得生成泛化「人类终止（无理由）」
  // 覆盖回执原文（O-2）；有终止事实时仍由事实摘要提供更完整的理由。
  const blockDecisionIsTerminationReceipt =
    blockDecision !== null && isTerminationSummaryText(blockDecision)
  const terminationSummaryText = hasTerminationInfo
    ? '（无最终汇报；终止原因见「终止」行）'
    : outputKind === 'terminated' && !blockDecisionIsTerminationReceipt
      ? terminationText
      : null
  const reportModel = resolveReportSource({
    childReport,
    childDetailStatus,
    childDetailError,
    blockDecision,
    decisionSource: detail?.decisionSource ?? null,
    termination: terminationInfo,
    terminationText: terminationSummaryText,
    fallbackPlaceholder: outputKind === 'failed' ? '执行失败，无最终汇报' : null
  })
  const outputDisplay = providedOutput ?? reportModel.text
  const outputPlaceholder = providedOutput
    ? null
    : reportModel.placeholder === '无汇报'
      ? (livePlaceholder ?? '无汇报')
      : reportModel.placeholder
  const reportSource: 'message' | 'block' | 'termination' | 'none' | undefined = providedOutput
    ? undefined
    : reportModel.source
  const detailSource: 'message' | 'block' | 'termination' | 'none' | undefined =
    providedOutput || providedInput ? undefined : reportModel.source

  const renderOutputBody = (): ReactNode =>
    outputDisplay ? (
      renderMarkdown(outputDisplay)
    ) : (
      <p data-output-placeholder="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:305:7:p" >{outputPlaceholder ?? '无汇报'}</p>
    )

  const taskSourceTitle = inputSource === 'block' ? '任务数据来源：委派块（子会话消息未就绪时的兜底）' : undefined
  const reportSourceTitle =
    reportSource === 'termination'
      ? '无真实子会话汇报；此处为终止摘要（理由/说明见「终止」行）'
      : reportSource === 'block'
        ? '汇报数据来源：委派块（真实子→父投递）'
        : reportSource === 'none'
          ? '无真实汇报（诚实空态；读取失败会显式标注原因）'
          : undefined

  const handleJump = () => {
    if (jumpDisabled) return
    onNavigate?.(node.id)
  }

  const handleTerminate = (event: MouseEvent<HTMLButtonElement>) => {
    event.stopPropagation()
    if (terminateDisabled) return
    onRequestTerminate?.(node.id)
  }

  /** R5 详情一致性：compact 抽屉补齐卡片元信息（缺源整行省略，不编造）。 */
  const drawerMeta = mode === 'compact' ? (
    <>
      <CardRows $mode="compact" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:332:7:CardRows" >
        <CardRow data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:333:9:CardRow">
          <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:334:11:span">上级</span>
          <b data-review-field="parent" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:335:11:b" >{parentName}</b>
        </CardRow>
        {branch ? (
          <CardRow data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:338:11:CardRow">
            <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:339:13:span">分支</span>
            <b data-review-field="branch" title={branch.title} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:340:13:b" >
              {branch.label}
            </b>
          </CardRow>
        ) : null}
        {createdLabel ? (
          <CardRow data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:346:11:CardRow">
            <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:347:13:span">创建</span>
            <b data-review-field="created" title={detail?.createdAt ?? undefined} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:348:13:b" >
              {createdLabel}
            </b>
          </CardRow>
        ) : null}
        {elapsedLabel ? (
          <CardRow data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:354:11:CardRow">
            <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:355:13:span">耗时</span>
            <b data-review-field="elapsed" title={`子会话运行时长 ${elapsedLabel}`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:356:13:b" >
              {elapsedLabel}
            </b>
          </CardRow>
        ) : null}
        {toolsCount !== null && toolsCount !== undefined ? (
          <CardRow data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:362:11:CardRow">
            <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:363:13:span">工具</span>
            <b data-review-field="tools" title={`工具调用 ${toolsCount} 次`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:364:13:b" >
              {String(toolsCount)}
            </b>
          </CardRow>
        ) : null}
        {terminationInfo ? (
          <CardRow data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:370:11:CardRow">
            <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:371:13:span">终止</span>
            <b data-review-field="termination" title={terminationText} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:372:13:b" >
              {terminationText}
            </b>
          </CardRow>
        ) : null}
      </CardRows>
      {lastTool ? (
        <LastToolRow
          data-review-field="lastTool"
          data-last-tool-live={lastToolLive ? 'true' : undefined}
          title={`最后工具：${lastTool}`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:379:9:LastToolRow" >
          <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:383:11:span">最后工具</span>
          <b data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:384:11:b">{lastTool}</b>
        </LastToolRow>
      ) : null}
    </>
  ) : null

  /** R5 详情一致性：compact 抽屉 footer 复用卡片按钮组件与 handler（不重复业务逻辑）。 */
  const drawerFooter = mode === 'compact' ? (
    <CardActions data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:392:5:CardActions">
      <CardJump type="button" data-jump-session="true" disabled={jumpDisabled} title={jumpTitle} onClick={handleJump} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:393:7:CardJump" >
        跳转会话
      </CardJump>
      {canTerminate ? (
        <CardTerminate
          type="button"
          data-cluster-action="terminate"
          data-cluster-action-target={node.id}
          data-cluster-action-blocked={terminateBlocked ? arbitrationStatus : undefined}
          disabled={terminateDisabled}
          title={terminateTitle}
          onClick={handleTerminate} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:397:9:CardTerminate" >
          {terminateLabel}
        </CardTerminate>
      ) : null}
    </CardActions>
  ) : null

  return (
    <CardRoot
      data-cluster-card={node.id}
      data-detail-mode={mode}
      data-output-kind={outputKind}
      data-nav-path={navChain && navChain.length > 0 ? navChain.join(' > ') : undefined}
      data-readonly={readonly ? 'true' : undefined}
      role="dialog"
      aria-label={`节点详情 ${name}`}
      $mode={mode} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:412:5:CardRoot" >
      <CardTop data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:421:7:CardTop">
        <CardTitle title={name} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:422:9:CardTitle" >{name}</CardTitle>
        <CardState data-card-state={node.state} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:423:9:CardState" >{CARD_STATE_LABELS[node.state] ?? node.state}</CardState>
        {readonly ? <CardReadonly data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:424:21:CardReadonly">只读</CardReadonly> : null}
        <CardClose
          type="button"
          data-card-close="true"
          aria-label="关闭节点卡"
          title="关闭（Esc）"
          onClick={onClose} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:425:9:CardClose" >
          ×
        </CardClose>
      </CardTop>
      <CardRows $mode={mode} data-card-rows="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:434:7:CardRows" >
        <CardRow data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:435:9:CardRow">
          <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:436:11:span">上级</span>
          <b data-card-field="parent" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:437:11:b" >{parentName}</b>
        </CardRow>
        {branch ? (
          <CardRow data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:440:11:CardRow">
            <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:441:13:span">分支</span>
            <b data-card-field="branch" data-field-state="wired" title={branch.title} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:442:13:b" >
              {branch.label}
            </b>
          </CardRow>
        ) : null}
        {createdLabel ? (
          <CardRow data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:448:11:CardRow">
            <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:449:13:span">创建</span>
            <b data-card-field="created" data-field-state="wired" title={detail?.createdAt ?? undefined} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:450:13:b" >
              {createdLabel}
            </b>
          </CardRow>
        ) : null}
        {elapsedLabel ? (
          <CardRow data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:456:11:CardRow">
            <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:457:13:span">耗时</span>
            <b data-card-field="elapsed" data-field-state="wired" title={`子会话运行时长 ${elapsedLabel}`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:458:13:b" >
              {elapsedLabel}
            </b>
          </CardRow>
        ) : null}
        {toolsCount !== null && toolsCount !== undefined ? (
          <CardRow data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:464:11:CardRow">
            <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:465:13:span">工具</span>
            <b data-card-field="tools" data-field-state="wired" title={`工具调用 ${toolsCount} 次`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:466:13:b" >
              {String(toolsCount)}
            </b>
          </CardRow>
        ) : null}
        {anchorPath ? (
          <CardRow data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:472:11:CardRow">
            <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:473:13:span">证据</span>
            <b data-card-anchor="true" title={anchorPath} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:474:13:b" >
              {anchorPath}
            </b>
          </CardRow>
        ) : null}
        {terminationInfo ? (
          <CardRow data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:480:11:CardRow">
            <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:481:13:span">终止</span>
            <b data-card-field="termination" title={terminationText} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:482:13:b" >
              {terminationText}
            </b>
          </CardRow>
        ) : null}
      </CardRows>
      {lastTool ? (
        <LastToolRow
          data-card-field="lastTool"
          data-last-tool-live={lastToolLive ? 'true' : undefined}
          title={`最后工具：${lastTool}`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:489:9:LastToolRow" >
          <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:493:11:span">最后工具</span>
          <b data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:494:11:b">{lastTool}</b>
        </LastToolRow>
      ) : null}
      {childDetail?.status === 'loading' ? (
        <DetailNote data-child-detail-status="loading" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:498:9:DetailNote" >正在读取子会话…</DetailNote>
      ) : null}
      {childDetail?.status === 'error' ? (
        <DetailNote data-child-detail-error="true" title={childDetail.error ?? undefined} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:501:9:DetailNote" >
          {childDetail.error ?? '子会话读取失败'}
        </DetailNote>
      ) : null}
      {/* R5-08：全屏 = 右侧详情列，任务/汇报全文内联（信息完整）。 */}
      {mode === 'full' ? (
        <CardInlineDetail data-card-detail="inline" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:507:9:CardInlineDetail" >
          <InlineGroupTitle data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:508:11:InlineGroupTitle">详情</InlineGroupTitle>
          <InlineSection
            data-card-section="task"
            data-detail-source={taskSource}
            title={taskSourceTitle} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:509:11:InlineSection" >
            <InlineHead data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:513:13:InlineHead">
              <b data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:514:15:b">任务</b>
              {inputSource === 'block' ? <em data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:515:42:em">委派块</em> : null}
            </InlineHead>
            <InlineBody data-card-md="task" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:517:13:InlineBody" >
              {inputMd ? renderMarkdown(inputMd) : <p data-card-empty="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:518:52:p" >{taskPlaceholder}</p>}
            </InlineBody>
          </InlineSection>
          <InlineSection
            data-card-section="report"
            data-output-kind={outputKind}
            data-detail-source={reportSource}
            title={reportSourceTitle} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:521:11:InlineSection" >
            <InlineHead data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:526:13:InlineHead">
              <b data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:527:15:b">汇报</b>
              {reportSource === 'block' ? <em data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:528:43:em">委派块</em> : null}
              {reportSource === 'termination' ? <em data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:529:49:em">终止摘要</em> : null}
            </InlineHead>
            <InlineBody data-card-md="report" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:531:13:InlineBody" >{renderOutputBody()}</InlineBody>
          </InlineSection>
        </CardInlineDetail>
      ) : null}
      {/* R5-09：单一「详情」入口；任务+汇报全文在抽屉内分区（不再两条摘要条）。 */}
      {mode === 'compact' ? (
        <CardActions data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:537:9:CardActions">
          <DetailButton
            type="button"
            data-card-detail="open"
            data-review-open="detail"
            aria-haspopup="dialog"
            title="详情（任务与汇报全文）"
            onClick={(event) => {
              event.preventDefault()
              event.stopPropagation()
              setReviewSection('task')
            }} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:538:11:DetailButton" >
            详情
          </DetailButton>
          <CardJump
            type="button"
            data-jump-session="true"
            disabled={jumpDisabled}
            title={jumpTitle}
            onClick={handleJump} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:551:11:CardJump" >
            跳转会话
          </CardJump>
          {canTerminate ? (
            <CardTerminate
              type="button"
              data-cluster-action="terminate"
              data-cluster-action-target={node.id}
              data-cluster-action-blocked={terminateBlocked ? arbitrationStatus : undefined}
              disabled={terminateDisabled}
              title={terminateTitle}
              onClick={handleTerminate} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:560:13:CardTerminate" >
              {terminateLabel}
            </CardTerminate>
          ) : null}
        </CardActions>
      ) : (
        <CardActions data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:573:9:CardActions">
          <CardJump
            type="button"
            data-jump-session="true"
            disabled={jumpDisabled}
            title={jumpTitle}
            onClick={handleJump} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:574:11:CardJump" >
            跳转会话
          </CardJump>
          {canTerminate ? (
            <CardTerminate
              type="button"
              data-cluster-action="terminate"
              data-cluster-action-target={node.id}
              data-cluster-action-blocked={terminateBlocked ? arbitrationStatus : undefined}
              disabled={terminateDisabled}
              title={terminateTitle}
              onClick={handleTerminate} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:583:13:CardTerminate" >
              {terminateLabel}
            </CardTerminate>
          ) : null}
        </CardActions>
      )}
      <ClusterTreeReviewDrawer
        open={reviewSection !== null}
        section={reviewSection ?? 'task'}
        title={name}
        taskText={inputMd}
        reportText={outputDisplay}
        taskEmptyText={taskPlaceholder}
        reportEmptyText={outputPlaceholder ?? '无汇报'}
        taskSource={taskSource}
        reportSource={reportSource}
        source={detailSource}
        meta={drawerMeta}
        footer={drawerFooter}
        onClose={() => setReviewSection(null)}
       data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeDetailCard.tsx:596:7:ClusterTreeReviewDrawer" />
    </CardRoot>
  )
}

/**
 * P5：memo 包壳。同 node 值 + 同 detail 值 + 同可见 props ⇒ 跳过重渲染；
 * 分流后的延迟 detail 更新（值变）仍会触发一次重渲染。比较器见 `./nodeDetailCardMemo`。
 */
export const NodeDetailCard = memo(NodeDetailCardImpl, nodeDetailCardPropsEqual)
NodeDetailCard.displayName = 'NodeDetailCard'

/** R5-20：紧凑卡片进场（淡入 + 轻微上浮/缩放）。 */
const cardPopIn = keyframes`
  from {
    opacity: 0;
    transform: translateY(6px) scale(0.985);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
`

/** R5-20：全屏详情列从右侧轻微滑入（仍属同一层，不闪跳）。 */
const cardSlideIn = keyframes`
  from {
    opacity: 0;
    transform: translateX(10px);
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
`

const CardRoot = styled.aside<{ $mode: NodeDetailMode }>`
  position: absolute;
  z-index: 1260;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: auto;
  overflow-y: auto;
  overflow-x: hidden;
  border: 1px solid ${G4_TOKENS.line};
  background: ${G4_TOKENS.stage1};
  color: ${G4_TOKENS.ink};
  word-break: break-word;
  pointer-events: auto;
  animation: ${(props) => (props.$mode === 'full' ? cardSlideIn : cardPopIn)} 180ms
    cubic-bezier(0.2, 0.7, 0.3, 1) both;

  @media (prefers-reduced-motion: reduce) {
    animation: none;
  }

  ${(props) =>
    props.$mode === 'full'
      ? `
    top: 40px;
    right: 0;
    bottom: auto;
    width: 360px;
    max-width: 100%;
    max-height: calc(100% - 80px);
    padding: 10px 12px 10px;
    border-radius: 0;
    border-right: 0;
    box-shadow: -10px 0 28px rgba(90, 74, 52, 0.12);
    font-size: 10.5px;
    line-height: 1.45;
  `
      : `
    right: 8px;
    bottom: 48px;
    width: 288px;
    max-width: calc(100% - 16px);
    max-height: calc(100% - 96px);
    padding: 8px 9px 7px;
    border-radius: 10px;
    box-shadow: 0 14px 38px rgba(90, 74, 52, 0.18);
    font-size: 9.5px;
    line-height: 1.4;
  `}
`

const CardTop = styled.div`
  position: sticky;
  top: 0;
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  background: ${G4_TOKENS.stage1};
`

const CardTitle = styled.span`
  font-size: 12px;
  font-weight: 650;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
`

const CardState = styled.span`
  flex: none;
  margin-left: auto;
  color: ${G4_TOKENS.muted};
  font-size: 9px;
`

const CardReadonly = styled.span`
  flex: none;
  padding: 0 5px;
  border: 1px solid ${G4_TOKENS.line};
  border-radius: 4px;
  color: ${G4_TOKENS.muted};
  font-size: 8.5px;
`

const CardClose = styled.button`
  flex: none;
  width: 18px;
  height: 18px;
  border: 0;
  border-radius: 4px;
  background: transparent;
  color: ${G4_TOKENS.muted};
  font-size: 13px;
  line-height: 1;
  cursor: pointer;

  &:hover {
    color: ${G4_TOKENS.ink};
    background: ${G4_TOKENS.raised};
  }
`

/** R5-25：两列紧凑网格（消除逐行大留白；标签不换行）。 */
const CardRows = styled.div<{ $mode: NodeDetailMode }>`
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: ${(props) => (props.$mode === 'full' ? '4px 10px' : '3px 8px')};
  margin: ${(props) => (props.$mode === 'full' ? '9px 0 6px' : '7px 0 5px')};
  font-size: ${(props) => (props.$mode === 'full' ? '10px' : '9px')};
`

const DetailNote = styled.div`
  margin: 0 0 5px;
  padding: 3px 5px;
  border-left: 2px solid ${G4_TOKENS.lineStrong};
  background: ${G4_TOKENS.raised};
  color: ${G4_TOKENS.muted};
  font-size: 9px;
  line-height: 1.4;

  &[data-child-detail-error='true'] {
    border-left-color: ${G4_TOKENS.rust};
    color: ${G4_TOKENS.rust};
  }
`

const CardRow = styled.div`
  display: flex;
  gap: 5px;
  min-width: 0;

  span {
    flex: none;
    color: ${G4_TOKENS.muted};
  }
  b {
    min-width: 0;
    font-weight: 500;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
`

/** R5-10：最后工具恒单行 + ellipsis（running 动态、非运行静态；无工具整行省略）。 */
const LastToolRow = styled.div`
  display: flex;
  gap: 6px;
  min-width: 0;
  margin: 0 0 5px;
  padding-top: 5px;
  border-top: 1px solid ${G4_TOKENS.panelLine};
  font-family: ui-monospace, Consolas, monospace;
  font-size: 8.5px;
  line-height: 1.4;

  span {
    flex: none;
    color: ${G4_TOKENS.muted};
    font-family: inherit;
  }
  b {
    min-width: 0;
    font-weight: 500;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &[data-last-tool-live='true'] b {
    color: ${G4_TOKENS.ink};
  }
`

/** R5-08：全屏详情列的内联分区（任务 / 汇报全文）。 */
const CardInlineDetail = styled.div`
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 2px 0 6px;
  min-height: 0;
`

const InlineGroupTitle = styled.div`
  margin: 1px 0 0;
  color: ${G4_TOKENS.muted};
  font-size: 9.5px;
  font-weight: 600;
  letter-spacing: 0.04em;
`

const InlineSection = styled.section`
  border: 1px solid ${G4_TOKENS.panelLine};
  border-radius: 7px;
  background: ${G4_TOKENS.raised};
  overflow: hidden;

  &[data-output-kind='terminated'] {
    border-color: rgba(165, 84, 62, 0.45);
  }
  &[data-output-kind='terminated'] > div:first-child b {
    color: ${G4_TOKENS.rust};
  }
`

const InlineHead = styled.div`
  display: flex;
  align-items: baseline;
  gap: 6px;
  padding: 5px 8px 4px;
  border-bottom: 1px solid ${G4_TOKENS.panelLine};

  b {
    font-size: 10px;
    font-weight: 650;
  }
  em {
    color: ${G4_TOKENS.muted};
    font-size: 8.5px;
    font-style: normal;
  }
`

const InlineBody = styled.div`
  max-height: 42vh;
  overflow: auto;
  overscroll-behavior: contain;
  padding: 6px 8px 7px;
  color: ${G4_TOKENS.ink};
  font-size: 10px;
  line-height: 1.5;
  overflow-wrap: anywhere;

  &::-webkit-scrollbar {
    width: 8px;
  }
  &::-webkit-scrollbar-thumb {
    border-radius: 8px;
    background: ${G4_TOKENS.lineStrong};
  }
  word-break: break-word;

  h4 {
    margin: 2px 0 3px;
    font-size: 10px;
    font-weight: 700;
  }
  p {
    margin: 0 0 4px;
  }
  ul {
    margin: 0 0 4px;
    padding-left: 14px;
  }
  li {
    margin: 0 0 2px;
  }
  code {
    padding: 0 3px;
    border-radius: 3px;
    background: ${G4_TOKENS.raised2};
    font-family: ui-monospace, Consolas, monospace;
    font-size: 9px;
  }
`

const CardActions = styled.div`
  display: flex;
  align-items: center;
  gap: 5px;
  margin-top: 2px;
`

/** R5-09：唯一 `详情` 入口（打开右侧全文抽屉；任务/汇报分区）。 */
const DetailButton = styled.button`
  flex: none;
  height: 20px;
  padding: 0 8px;
  border: 1px solid ${G4_TOKENS.line};
  border-radius: 5px;
  background: transparent;
  color: ${G4_TOKENS.ink};
  font-size: 9.5px;
  line-height: 1;
  cursor: pointer;

  &:hover {
    border-color: ${G4_TOKENS.amberDeep};
    background: ${G4_TOKENS.raised};
  }
`

const CardJump = styled.button`
  margin-left: auto;
  height: 20px;
  padding: 0 8px;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 5px;
  background: transparent;
  color: ${G4_TOKENS.ink};
  font-size: 9.5px;
  cursor: pointer;

  &:hover:not(:disabled) {
    border-color: ${G4_TOKENS.amberDeep};
  }
  &:disabled {
    cursor: not-allowed;
    opacity: 0.45;
  }
`

/** 卡内终止入口（唯一入口；立方体上不再有终止热区）。 */
const CardTerminate = styled.button`
  height: 20px;
  padding: 0 8px;
  border: 1px solid rgba(165, 84, 62, 0.5);
  border-radius: 5px;
  background: transparent;
  color: ${G4_TOKENS.rust};
  font-size: 9.5px;
  cursor: pointer;

  &:hover:not(:disabled) {
    border-color: ${G4_TOKENS.rust};
    background: rgba(165, 84, 62, 0.08);
  }
  &:disabled {
    cursor: not-allowed;
    opacity: 0.45;
  }
`
