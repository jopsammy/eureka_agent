/**
 * f27 WP-B（R4-0 纯结构拆分 2026-10-23）→ W1-β / G2 / R2-3（2026-10-24）：节点动作控制器。
 *
 * M13 原子终止：`NodeActionPanel` 自含终止控制器（理由 / 说明 / 范围 / busy / error /
 * 回执 / record 缺失），只调一次 `actions.terminateNode(...)`；**不再有第二步父留言**
 * （`sendParentMessage` 已退役，UI 无 `[data-cluster-message-input]`）。
 *
 * 契约真相源：`test_reports/f27/v10_3_contract/m13/contract.md` §2.2/§2.3/§5 C5
 * + G2 组级契约 `test_reports/f27/r2r3/g2/GROUP_CONTRACT.md` §1/§2/§4.1/§5。
 *
 * 纪律：
 * - 单步：弹层提交 = 一次 IPC，`note/tags/reasonCode/idempotencyKey` 与终态同帧。
 * - 幂等：每次打开弹层生成稳定 `term:<nodeId>:<requestId>`；重试/双击复用同一键。
 * - record 驱动：`result.record` 存在 ⇒ 打开回执抽屉；缺失 ⇒ 显示 `unknown`（不伪造）。
 * - fail-loud：`ok=false` / rejection ⇒ 弹层保留 + `data-terminate-error`（可重试）。
 * - 后果预览的 N = 已登记后代计数（经 `clusterVmOf` 索引；fallback 行视图同样可得）。
 *
 * R0（2026-10-25）：行为中性预拆出 `ClusterTreeCard.tsx`；DOM/样式/事件/文案不变。
 */
import type { ArbitrationStatus } from '../domain/arbitration'
import type { ClusterTreeNodeVM } from '../domain/clusterTree'
import { subtreeActivityIsActive, type SubtreeActivity } from '../domain/state'
import { createContext, type MouseEvent,useCallback, useContext, useEffect, useRef, useState } from 'react'
import styled from 'styled-components'

import type { ClusterTreeActions, TerminalRecordLike } from './types'
import {
  clusterVmOf,
  countDescendants,
  errorMessageOf,
  isTerminableState,
  nodeLifecycleHintOf,
  nodeLifecycleOf,
  recordStateLabel
} from './ClusterTreeCardModel'
import { G4_TOKENS } from './CubeNode'
import { clearPreTerminating, markPreTerminating } from './preTerminationOverlay'
import { REASON_LABELS, ReceiptDrawer } from './ReceiptDrawer'
import { reasonOfPreset, TerminationModal, type TerminationPreset } from './TerminationModal'

/**
 * f39 W3：子树活动查找（cherry 聚合结果注入）。
 *
 * - Panel 根部以 Provider 注入 `subtreeActivityOf`（来自 cherry `cluster-subtree-activity`
 *   IPC / Trigger 缓存；renderer 只消费，不自行 BFS）；
 * - Canvas / 行视图 / 卡片内的 `NodeActionPanel` 共享同一查找，避免逐层改 props；
 * - 缺省（无 Provider / 返回 undefined）⇒ `NodeActionPanel` 回退到节点自身 run 态，
 *   并标记为「聚合不可用」（W3 未完成项 / BLOCKED，见返回报告）。
 */
export type SubtreeActivityLookup = (id: string) => SubtreeActivity | undefined | null

export const SubtreeActivityContext = createContext<SubtreeActivityLookup | null>(null)

export const useSubtreeActivityOf = (): SubtreeActivityLookup | null => useContext(SubtreeActivityContext)

export const SubtreeActivityProvider = SubtreeActivityContext.Provider

/** R7：回执入口与 aria 通知都不永久驻留；技术详情仍可从节点卡重开。 */
const RECEIPT_ENTRY_TTL_MS = 15_000
const NOTICE_TTL_MS = 6_000

export interface NodeActionPanelProps {
  node: ClusterTreeNodeVM
  title: string
  /** 动作面（M13：唯一键 `terminateNode`）；缺省 = 无动作入口。 */
  actions?: ClusterTreeActions
  /** 已登记后代计数；缺省按 `clusterVmOf(node)` 反查（无索引 ⇒ 0）。 */
  descendantCount?: number
  /** f39：子树活动（显式传入优先；缺省经 `SubtreeActivityContext` 查；再无 ⇒ run 态回退）。 */
  subtreeActivity?: SubtreeActivity | null
  actionBlocked: boolean
  arbitrationStatus?: ArbitrationStatus
  open: boolean
  onClose: () => void
}

/** 去重后的运行 descendant 计数（按 sessionId；排除目标自身）。 */
const runningDescendantCountOf = (activity: SubtreeActivity | null, targetId: string): number => {
  if (!activity) return 0
  const ids = new Set<string>()
  for (const run of activity.runningRuns ?? []) {
    if (!run || typeof run.sessionId !== 'string' || run.sessionId === '') continue
    if (run.sessionId === targetId) continue
    ids.add(run.sessionId)
  }
  return ids.size
}

/** target 当前运行 run 的 runId（target 空闲 ⇒ undefined，不伪造）。 */
const targetRunIdOf = (activity: SubtreeActivity | null, targetId: string): string | undefined => {
  if (!activity) return undefined
  for (const run of activity.runningRuns ?? []) {
    if (run?.sessionId === targetId && typeof run.runId === 'string' && run.runId !== '') return run.runId
  }
  return undefined
}

export const NodeActionPanel = ({
  node,
  title,
  actions,
  descendantCount,
  subtreeActivity,
  actionBlocked,
  open,
  onClose
}: NodeActionPanelProps) => {
  const lookup = useSubtreeActivityOf()
  const activity = subtreeActivity ?? lookup?.(node.id) ?? null
  // R15 W2-E2：四态投影（preparing/unknown 不得执行已停语义；activity-scoped 停仍由 f39 门负责）。
  const lifecycleView = nodeLifecycleOf(node, activity)
  const lifecycle = lifecycleView.lifecycle
  const lifecycleHint = nodeLifecycleHintOf(lifecycleView)
  // f39：按子树活动启用/禁用；聚合缺省 ⇒ 节点自身 run 态回退（单节点口径，已标注 BLOCKED）。
  const subtreeActive = activity
    ? subtreeActivityIsActive(activity)
    : !node.terminated && isTerminableState(node.state)
  const runningDescendantCount = runningDescendantCountOf(activity, node.id)
  const targetRunId = targetRunIdOf(activity, node.id)

  const [preset, setPreset] = useState<TerminationPreset>('none')
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [record, setRecord] = useState<TerminalRecordLike | null>(null)
  const [recordAbsent, setRecordAbsent] = useState(false)
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [entryVisible, setEntryVisible] = useState(false)
  const idempotencyRef = useRef<string | null>(null)
  const busyRef = useRef(false)

  useEffect(() => {
    if (!open) return
    setPreset('none')
    setNote('')
    setBusy(false)
    setError(null)
    setNotice(null)
    setRecord(null)
    setRecordAbsent(false)
    setDrawerOpen(false)
    setEntryVisible(false)
    idempotencyRef.current = null
    busyRef.current = false
  }, [open, node.id])

  useEffect(() => {
    if (drawerOpen || (!record && !recordAbsent)) return
    // R7：技术详情入口从**回执关闭**起保留 15s（不在抽屉开启时与抽屉同到期）。
    setEntryVisible(true)
    const timer = setTimeout(() => setEntryVisible(false), RECEIPT_ENTRY_TTL_MS)
    return () => clearTimeout(timer)
  }, [drawerOpen, record, recordAbsent])

  useEffect(() => {
    if (!notice) return
    const timer = setTimeout(() => setNotice(null), NOTICE_TTL_MS)
    return () => clearTimeout(timer)
  }, [notice])

  // O8：真实终态（静态终态 / terminated）永远优先——到达即清除非终态 overlay。
  useEffect(() => {
    if (node.terminated || node.state === 'cancelled' || node.state === 'failed' || node.state === 'succeeded') {
      clearPreTerminating(node.id)
    }
  }, [node.id, node.state, node.terminated])

  const descendants = descendantCount ?? countDescendants(clusterVmOf(node), node.id)

  const cancel = useCallback(
    (event: MouseEvent<HTMLButtonElement>) => {
      event.stopPropagation()
      if (busyRef.current) return
      onClose()
    },
    [onClose]
  )

  const confirm = useCallback(
    (event: MouseEvent<HTMLButtonElement>) => {
      event.stopPropagation()
      if (!actions || node.parentId === null || busyRef.current || actionBlocked) return
      // R15 W2-E2：preparing（占位）不得停止；真实节点仍走 f39 activity-scoped 门。
      if (lifecycle === 'preparing') return
      // f39：全静默（子树无运行 run）⇒ 不发起终止（activity-scoped no-op；UI 已禁用）。
      if (!subtreeActive) return
      if (preset === 'custom' && note.trim() === '') return
      // 幂等键：同一次打开（含失败重试 / 双击）复用同一值。
      if (!idempotencyRef.current) {
        idempotencyRef.current = `term:${node.id}:${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`
      }
      const { reasonCode, note: recordNote } = reasonOfPreset(preset, note)
      // O8：确认即同步置「终止中…」非终态 overlay（先于 IPC await）；真实终态到达后清除。
      markPreTerminating(node.id, idempotencyRef.current as string)
      busyRef.current = true
      setBusy(true)
      setError(null)
      void (async () => {
        try {
          // f39：activity-scoped——产品路径恒 `subtree`；`targetRunId` 可选（target 空闲时省略）。
          const result = await (actions as ClusterTreeActions).terminateNode(node.id, 'subtree', {
            reasonCode,
            note: recordNote,
            idempotencyKey: idempotencyRef.current as string,
            ...(targetRunId !== undefined ? { targetRunId } : {})
          })
          if (!result.ok) {
            setError(`终止未确证（state=${result.state}${result.reason ? ` · ${result.reason}` : ''}）`)
            return
          }
          if (result.record) {
            setRecord(result.record)
            setRecordAbsent(false)
            setEntryVisible(true)
            const reason = result.record.reasonCode ? ` · 理由：${REASON_LABELS[result.record.reasonCode]}` : ''
            setNotice(`已确认终态（${recordStateLabel(result.record.state)}${reason}）`)
          } else {
            // record 缺失：显示 unknown，不伪造终态（R-M13-25）。
            setRecord(null)
            setRecordAbsent(true)
            setEntryVisible(true)
            setNotice('终止结果未确证（record 缺失 · unknown）')
          }
          setDrawerOpen(true)
          onClose()
        } catch (terminateError) {
          setError(errorMessageOf(terminateError))
        } finally {
          busyRef.current = false
          setBusy(false)
          // O8：请求结束（成功/失败/异常）后清除 overlay；真实终态仍由 record/facts 投影接管。
          clearPreTerminating(node.id)
        }
      })()
    },
    [actionBlocked, actions, lifecycle, node.id, node.parentId, note, onClose, preset, subtreeActive, targetRunId]
  )

  const openReceipt = useCallback((event: MouseEvent<HTMLButtonElement>) => {
    event.stopPropagation()
    setDrawerOpen(true)
  }, [])

  const closeReceipt = useCallback((event?: MouseEvent<HTMLElement>) => {
    event?.stopPropagation()
    setDrawerOpen(false)
  }, [])

  return (
    <>
      <TerminationModal
        nodeId={node.id}
        title={title}
        open={open}
        subtreeActive={subtreeActive}
        subtreeActivityUnknown={activity?.activityUnknown === true}
        runningDescendantCount={runningDescendantCount}
        preset={preset}
        onPresetChange={setPreset}
        note={note}
        onNoteChange={setNote}
        descendantCount={descendants}
        busy={busy}
        error={error}
        onConfirm={confirm}
        onCancel={cancel}
       data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeActionPanel.tsx:174:7:TerminationModal" />
      {lifecycleHint ? (
        <Feedback
          data-node-lifecycle={lifecycle}
          data-node-stopped-reason={lifecycleView.stoppedReason ?? undefined}
          data-node-lifecycle-hint={lifecycleHint}
          role="status"
          data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeActionPanel.tsx:lifecycle-status">
          {lifecycleHint}
        </Feedback>
      ) : null}
      {!open && entryVisible && (record || recordAbsent) ? (
        <ReceiptEntry
          type="button"
          data-receipt-open="true"
          title="查看终止回执（技术详情）"
          onClick={openReceipt} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeActionPanel.tsx:191:9:ReceiptEntry" >
          回执
        </ReceiptEntry>
      ) : null}
      <ReceiptDrawer open={drawerOpen} record={record} onClose={closeReceipt}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeActionPanel.tsx:199:7:ReceiptDrawer" />
      {notice ? (
        <Feedback data-cluster-action-notice="true" role="status" $tone="notice" onClick={(event) => event.stopPropagation()} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/NodeActionPanel.tsx:201:9:Feedback" >
          {notice}
        </Feedback>
      ) : null}
    </>
  )
}

const ReceiptEntry = styled.button`
  position: absolute;
  top: 27px;
  left: 0;
  z-index: 8;
  height: 18px;
  padding: 0 6px;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 4px;
  background: ${G4_TOKENS.stageSolid};
  color: ${G4_TOKENS.amberDeep};
  font-size: 9px;
  cursor: pointer;

  &:hover {
    background: ${G4_TOKENS.raised};
  }
`

/** R7：终止反馈视觉由回执卡承担；这里只保留无障碍 live 区，避免双反馈。 */
const Feedback = styled.div<{ $tone?: 'notice' }>`
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  clip-path: inset(50%);
  white-space: nowrap;
`
