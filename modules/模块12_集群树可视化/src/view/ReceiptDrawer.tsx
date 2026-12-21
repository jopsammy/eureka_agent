/**
 * f27 R2-3 → R5-12 → R7：终止回执（V10.3 · M13 CORE-C3 投影）。
 *
 * R7 人性化收口：
 * - 首屏只给“确定性”：状态、人类可读理由 + 说明、时间、actor/scope；技术字段与证据折叠。
 * - 9s 自动消失（悬停/聚焦暂停）；不 permanent 占据画布。
 * - 仍只读：只投影同一 `TerminalRecord`；record 缺失显示 unknown，不伪造。
 * - 既有机判锚全部保留（data-receipt-* / data-receipt-field / evidence）。
 */
import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import styled, { css, keyframes } from 'styled-components'

import { G4_TOKENS } from './CubeNode'
import type { AffectedRun, TerminalReasonCode, TerminalRecordLike } from './types'

/** 去重保序的字符串数组（affected 计数语义：先 de-dup 再计数）。 */
const uniqueStrings = (values: unknown): string[] => {
  if (!Array.isArray(values)) return []
  const seen = new Set<string>()
  const out: string[] = []
  for (const value of values) {
    if (typeof value !== 'string' || value === '') continue
    if (seen.has(value)) continue
    seen.add(value)
    out.push(value)
  }
  return out
}

/** affectedRuns 去重键 = `(sessionId, runId)`（f39 §2.1；不得按 sessionId 混去重）。 */
const uniqueAffectedRuns = (values: unknown): AffectedRun[] => {
  if (!Array.isArray(values)) return []
  const seen = new Set<string>()
  const out: AffectedRun[] = []
  for (const value of values) {
    const run = value as Partial<AffectedRun> | null | undefined
    if (!run || typeof run.sessionId !== 'string' || run.sessionId === '') continue
    if (typeof run.runId !== 'string' || run.runId === '') continue
    const key = `${run.sessionId}\u0000${run.runId}`
    if (seen.has(key)) continue
    seen.add(key)
    out.push({ ...(run as AffectedRun) })
  }
  return out
}

/** record 的 affected 展示口径（session 去重 + run 去重 + 是否含目标）。 */
const affectedViewOf = (record: TerminalRecordLike) => {
  const sessions = uniqueStrings(record.affected)
  const runs = uniqueAffectedRuns(record.affectedRuns)
  const targetIncluded = typeof record.targetSessionId === 'string' && sessions.includes(record.targetSessionId)
  const runCount = runs.length
  const sessionCount = sessions.length
  const meta =
    runCount > 0
      ? `影响 ${runCount} 个运行（${sessionCount} 个会话${targetIncluded ? '，含目标' : ''}）`
      : sessionCount > 0
        ? `影响 ${sessionCount} 个会话${targetIncluded ? '（含目标）' : ''}`
        : '单节点（无受影响运行）'
  return { sessions, runs, targetIncluded, runCount, sessionCount, meta }
}

const affectedRunsText = (runs: AffectedRun[]): string =>
  runs.length === 0 ? '[]' : runs.map((run) => `${run.sessionId}/${run.runId}:${run.cause}`).join(', ')

export interface ReceiptDrawerProps {
  open: boolean
  record: TerminalRecordLike | null
  onClose: () => void
  /** R7：自动消失时限；缺省 9s。 */
  autoDismissMs?: number
}

export const RECEIPT_AUTO_DISMISS_MS = 9000

const formatValue = (value: unknown): string => {
  if (value === null || value === undefined) return 'null'
  if (Array.isArray(value)) return value.length === 0 ? '[]' : value.join(', ')
  return String(value)
}

/** R5-06 / R5-11：reasonCode → 人类可读文案（契约码不翻译成新码，只做显示）。 */
export const REASON_LABELS: Record<TerminalReasonCode, string> = {
  direction_drift: '方向不对',
  human_withdrawal: '计划/情况有变',
  human_note: '其他原因',
  insufficient_evidence: '证据不够（历史记录）'
}

/** M13 §2.3.1 V-UI 回执携带的 record 字段子集（不含 idempotencyKey/targetSessionId/parentSessionId）。 */
const fieldsOf = (record: TerminalRecordLike): Array<[string, unknown]> => {
  const view = affectedViewOf(record)
  return [
    ['frameId', record.frameId],
    ['actor', record.actor],
    ['state', record.state],
    ['cause', record.cause],
    ['requestedAt', record.requestedAt],
    ['confirmedAt', record.confirmedAt],
    ['reasonCode', record.reasonCode],
    ['note', record.note],
    ['tags', Array.isArray(record.tags) ? record.tags : []],
    ['scope', record.scope],
    ['targetRunId', record.targetRunId ?? null],
    ['targetTurnSource', record.targetTurnSource ?? null],
    ['affected', view.sessions],
    ['affectedRuns', affectedRunsText(view.runs)],
    ['kernelOnlySessionIds', uniqueStrings(record.kernelOnlySessionIds)],
    ['cascade', Array.isArray(record.cascade) ? record.cascade.length : 0]
  ]
}

/** IPC 载荷是 unknown；旧生产者/桥异常可能缺 evidence，缺省按空证据显示，不炸整页。 */
const evidenceOf = (record: TerminalRecordLike): TerminalRecordLike['evidence'] =>
  Array.isArray(record.evidence) ? record.evidence : []

const timeOf = (iso: string | undefined): string => {
  if (!iso) return ''
  const ms = Date.parse(iso)
  if (!Number.isFinite(ms)) return iso
  return new Date(ms).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

export const ReceiptDrawer = ({
  open,
  record,
  onClose,
  autoDismissMs = RECEIPT_AUTO_DISMISS_MS
}: ReceiptDrawerProps) => {
  const [paused, setPaused] = useState(false)

  // R7：默认自动消失；悬停/聚焦暂停，离开后重新计时（阅读优先，但不永久驻留）。
  useEffect(() => {
    if (!open) {
      setPaused(false)
      return
    }
    if (paused) return
    const timer = setTimeout(onClose, Math.max(1000, autoDismissMs))
    return () => clearTimeout(timer)
  }, [autoDismissMs, onClose, open, paused])

  // R5-12：Esc 关闭回执（capture + 阻止冒泡，避免越级关卡片 / 关面板）。
  useEffect(() => {
    if (!open || typeof document === 'undefined') return
    const onKeyDown = (event: globalThis.KeyboardEvent) => {
      if (event.key !== 'Escape') return
      event.preventDefault()
      event.stopPropagation()
      event.stopImmediatePropagation()
      onClose()
    }
    document.addEventListener('keydown', onKeyDown, true)
    return () => document.removeEventListener('keydown', onKeyDown, true)
  }, [open, onClose])

  if (!open) return null
  if (typeof document === 'undefined' || !document.body) return null

  const pause = () => setPaused(true)
  const resume = () => setPaused(false)

  const body = !record ? (
    <Panel
      data-receipt="true"
      data-terminal-record-state="unknown"
      data-receipt-auto-dismiss="true"
      role="status"
      aria-live="polite"
      aria-label="终止回执（未确证）"
      onPointerDown={(event) => event.stopPropagation()}
      onClick={(event) => event.stopPropagation()}
      onPointerEnter={pause}
      onPointerLeave={resume}
      onFocusCapture={pause}
      onBlurCapture={resume} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:107:5:Panel" >
      <Head data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:120:7:Head">
        <StatusBadge $state="unknown" data-record-absent-unknown="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:121:9:StatusBadge" >
          unknown
        </StatusBadge>
        <Title data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:124:9:Title">终止回执</Title>
        <Sub data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:125:9:Sub">未确证</Sub>
        <CloseX type="button" data-receipt-close-x="true" aria-label="关闭回执" title="关闭（Esc）" onClick={onClose} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:126:9:CloseX" >
          ×
        </CloseX>
      </Head>
      <Lead data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:130:7:Lead">未收到终止记录——不伪造已终止，不发送父消息。</Lead>
      <Hint data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:131:7:Hint">可稍后重试，或从节点详情查看当前真实状态。</Hint>
      <CloseButton type="button" data-receipt-close="true" onClick={onClose} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:132:7:CloseButton" >
        关闭
      </CloseButton>
    </Panel>
  ) : (
    <Panel
      data-receipt="true"
      data-receipt-kind="task_terminated"
      data-terminal-record="true"
      data-frame-id={record.frameId}
      data-receipt-auto-dismiss="true"
      role="status"
      aria-live="polite"
      aria-label="终止回执"
      onPointerDown={(event) => event.stopPropagation()}
      onClick={(event) => event.stopPropagation()}
      onPointerEnter={pause}
      onPointerLeave={resume}
      onFocusCapture={pause}
      onBlurCapture={resume} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:137:5:Panel" >
      <Head data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:152:7:Head">
        <StatusBadge $state={record.state} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:153:9:StatusBadge" >{record.state === 'failed' ? '失败' : '已终止'}</StatusBadge>
        <Title data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:154:9:Title">{record.actor === 'human' ? '人类终止' : '终止确认'}</Title>
        <Sub data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:155:9:Sub">{timeOf(record.confirmedAt)}</Sub>
        <CloseX type="button" data-receipt-close-x="true" aria-label="关闭回执" title="关闭（Esc）" onClick={onClose} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:156:9:CloseX" >
          ×
        </CloseX>
      </Head>
      <ReasonLine data-receipt-reason={record.reasonCode ?? 'none'} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:160:7:ReasonLine" >
        <b data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:161:9:b">{record.reasonCode ? REASON_LABELS[record.reasonCode] : '未提供理由'}</b>
        {record.note ? <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:162:24:span">{record.note}</span> : null}
      </ReasonLine>
      <MetaLine
        data-receipt-affected-count={affectedViewOf(record).sessionCount}
        data-receipt-affected-run-count={affectedViewOf(record).runCount}
        data-receipt-affected-includes-target={affectedViewOf(record).targetIncluded ? 'true' : 'false'}
        data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:164:7:MetaLine">
        {record.actor} · {record.scope} · {affectedViewOf(record).meta}
      </MetaLine>
      <Progress $paused={paused} $durationMs={Math.max(1000, autoDismissMs)} aria-hidden="true"  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:167:7:Progress" />
      <Details data-receipt-details="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:168:7:Details" >
        <summary data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:169:9:summary">技术详情</summary>
        <FieldList data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:170:9:FieldList">
          {fieldsOf(record).map(([key, value]) => (
            <FieldRow key={key} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:172:13:FieldRow" >
              <FieldName data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:173:15:FieldName">{key}</FieldName>
              <FieldValue data-receipt-field={key} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:174:15:FieldValue" >{formatValue(value)}</FieldValue>
            </FieldRow>
          ))}
        </FieldList>
        <Sect data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:178:9:Sect">证据（{evidenceOf(record).length}）</Sect>
        <EvidenceList data-receipt-evidence="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:179:9:EvidenceList" >
          {evidenceOf(record).map((item, index) => (
            <EvidenceItem
              key={`${item.kind}:${item.id}:${index}`}
              data-evidence-kind={item.kind}
              data-evidence-source={item.source}
              data-evidence-id={item.id} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:181:13:EvidenceItem" >
              {item.kind} · {item.source} · {item.id}
            </EvidenceItem>
          ))}
        </EvidenceList>
        <Badges data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:190:9:Badges">
          <Badge data-receipt-badge="user-messages" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:191:11:Badge" >user_messages_added: 0</Badge>
          <Badge data-receipt-badge="delivery" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:192:11:Badge" >delivery=tool_result</Badge>
        </Badges>
      </Details>
      <CloseButton type="button" data-receipt-close="true" onClick={onClose} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:195:7:CloseButton" >
        关闭
      </CloseButton>
    </Panel>
  )

  return createPortal(
    <PortalRoot data-receipt-portal="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ReceiptDrawer.tsx:202:5:PortalRoot" >{body}</PortalRoot>,
    document.body
  )
}

/** R5-12：右下角受限面板，不遮挡集群树主视图；R7 更窄、更短、自动消失。 */
const PortalRoot = styled.div`
  position: fixed;
  right: 14px;
  bottom: 14px;
  z-index: 3200;
  display: flex;
  align-items: flex-end;
  justify-content: flex-end;
  max-width: calc(100vw - 28px);
  pointer-events: none;
`

const Panel = styled.aside`
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 5px;
  box-sizing: border-box;
  width: min(300px, 92vw);
  max-height: min(42vh, 360px);
  overflow: auto;
  padding: 8px 9px;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 10px;
  background: ${G4_TOKENS.stageSolid};
  box-shadow: 0 10px 28px rgba(90, 74, 52, 0.18);
  color: ${G4_TOKENS.ink};
  font-size: 10.5px;
  line-height: 1.45;
  pointer-events: auto;
`

const Head = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
`

const StatusBadge = styled.span<{ $state: string }>`
  flex: none;
  padding: 1px 6px;
  border-radius: 999px;
  background: ${(p) => (p.$state === 'failed' ? 'rgba(165, 84, 62, 0.14)' : 'rgba(74, 120, 88, 0.14)')};
  color: ${(p) => (p.$state === 'failed' ? G4_TOKENS.rustDeep : G4_TOKENS.ok)};
  font-size: 9px;
  font-weight: 700;
`

const Title = styled.div`
  font-size: 11.5px;
  font-weight: 700;
`

const Sub = styled.span`
  margin-left: auto;
  color: ${G4_TOKENS.muted};
  font-size: 9px;
`

const Lead = styled.div`
  color: ${G4_TOKENS.inkSoft};
  font-weight: 600;
`

const Hint = styled.div`
  color: ${G4_TOKENS.muted};
  font-size: 9.5px;
`

const CloseX = styled.button`
  margin-left: 2px;
  flex: none;
  width: 18px;
  height: 18px;
  padding: 0;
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

const ReasonLine = styled.div`
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 3px 6px;
  padding: 5px 7px;
  border-left: 2px solid ${G4_TOKENS.rust};
  background: rgba(165, 84, 62, 0.07);

  b {
    flex: none;
    color: ${G4_TOKENS.rustDeep};
    font-weight: 700;
  }

  span {
    min-width: 0;
    color: ${G4_TOKENS.ink};
    word-break: break-word;
  }
`

const MetaLine = styled.div`
  color: ${G4_TOKENS.muted};
  font-size: 9px;
`

const shrink = keyframes`
  from { transform: scaleX(1); }
  to { transform: scaleX(0); }
`

const Progress = styled.div<{ $paused: boolean; $durationMs: number }>`
  height: 2px;
  border-radius: 2px;
  background: ${G4_TOKENS.panelLine};
  overflow: hidden;

  &::after {
    content: '';
    display: block;
    height: 100%;
    background: ${G4_TOKENS.inkSoft};
    transform-origin: left center;
    animation: ${shrink} ${(p) => p.$durationMs}ms linear forwards;
    animation-play-state: ${(p) => (p.$paused ? 'paused' : 'running')};
    ${(p) =>
      p.$paused
        ? css`
            opacity: 0.5;
          `
        : ''}
  }
`

const Details = styled.details`
  border-top: 1px solid ${G4_TOKENS.panelLine};
  padding-top: 4px;

  summary {
    cursor: pointer;
    color: ${G4_TOKENS.muted};
    font-size: 9px;
    user-select: none;
  }
`

const FieldList = styled.div`
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 1px 8px;
  margin-top: 4px;
`

const FieldRow = styled.div`
  display: flex;
  gap: 4px;
  min-width: 0;
`

const FieldName = styled.span`
  flex: 0 0 auto;
  color: ${G4_TOKENS.muted};
  font-size: 8.5px;
`

const FieldValue = styled.span`
  flex: 1 1 auto;
  min-width: 0;
  overflow: hidden;
  color: ${G4_TOKENS.inkSoft};
  font-size: 8.5px;
  text-overflow: ellipsis;
  white-space: nowrap;
`

const Sect = styled.div`
  margin-top: 4px;
  color: ${G4_TOKENS.muted};
  font-size: 9px;
`

const EvidenceList = styled.div`
  display: flex;
  flex-direction: column;
  gap: 1px;
`

const EvidenceItem = styled.span`
  color: ${G4_TOKENS.inkSoft};
  font-size: 8.5px;
  word-break: break-word;
`

const Badges = styled.div`
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 4px;
`

const Badge = styled.span`
  padding: 0 4px;
  border: 1px solid ${G4_TOKENS.line};
  border-radius: 4px;
  color: ${G4_TOKENS.muted};
  font-size: 8.5px;
`

const CloseButton = styled.button`
  align-self: flex-end;
  height: 20px;
  padding: 0 9px;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 5px;
  background: transparent;
  color: ${G4_TOKENS.muted};
  font-size: 9.5px;
  cursor: pointer;

  &:hover {
    color: ${G4_TOKENS.ink};
    background: ${G4_TOKENS.raised};
  }
`

export default ReceiptDrawer
