/**
 * f27 W1-β / G2 / R2-3（2026-10-24）→ R5 功能组 B（2026-10-25）：终止弹层（V10.3 · M13 原子终止）。
 *
 * 契约真相源：`test_reports/f27/v10_3_contract/m13/contract.md` §5 C5
 * + G2 组级契约 `test_reports/f27/r2r3/g2/GROUP_CONTRACT.md` §5。
 *
 * R5 收口（FIX_SPEC3）：
 * - **R5-04**：沙色/纸色与集群树同构（G4_TOKENS）；仅确认按钮保留红色语义；无黑底。
 * - **R5-05**：默认 scope = `node`（仅当前节点）；`subtree`（含下级）为次选；预览随范围变化。
 * - **R5-06**：理由恰四项：方向不对 / 计划/情况有变 / 其他原因 / 不提供理由；
 *   不再提供「证据不够」。reasonCode 映射固定（4 字面量 + null 契约不变）：
 *   direction_drift / human_withdrawal / human_note（其他原因，可填 note）/ null。
 * - **无二次确认**：本弹层是唯一确认面，点 `data-terminate-confirm` 即一次 IPC。
 * - **零父投递**：本组件不含任何父留言输入（`[data-cluster-message-input]` 必须为 0）。
 * - 错误 fail-loud：`data-terminate-error` role=alert 留在弹层内，可重试（幂等键不变）。
 */
import type { MouseEvent } from 'react'
import { createPortal } from 'react-dom'
import styled from 'styled-components'

import { G4_TOKENS } from './CubeNode'
import type { TerminalReasonCode } from './types'

/** 弹层理由选项（R5-06：恰四项；`custom` = 其他原因，`none` = 不提供理由）。 */
export type TerminationPreset = 'direction_drift' | 'human_withdrawal' | 'custom' | 'none'

export interface TerminationPresetOption {
  id: TerminationPreset
  label: string
}

/** R5-06：理由恰四项（顺序 = 人类原话）。 */
export const TERMINATION_PRESETS: TerminationPresetOption[] = [
  { id: 'direction_drift', label: '方向不对' },
  { id: 'human_withdrawal', label: '计划/情况有变' },
  { id: 'custom', label: '其他原因' },
  { id: 'none', label: '不提供理由' }
]

/** R5-06：预设 → reasonCode 固定映射（`custom`/`none` 由 `reasonOfPreset` 处理）。 */
export const REASON_CODE_OF_PRESET: Record<TerminationPreset, TerminalReasonCode | null> = {
  direction_drift: 'direction_drift',
  human_withdrawal: 'human_withdrawal',
  custom: 'human_note',
  none: null
}

/**
 * 预设 → record 载荷映射（M13 §2.2.1：reasonCode 唯一理由码；自由文本归 note）。
 * - 2 预设 ⇒ reasonCode = 预设码；note = null（R5-06：只有「其他原因」可填 note）。
 * - 其他原因 ⇒ reasonCode = `human_note`；note = 文本（必填，≤120）。
 * - 无理由 ⇒ reasonCode = null；note = null（不伪造理由）。
 */
export const reasonOfPreset = (
  preset: TerminationPreset,
  note: string
): { reasonCode: TerminalReasonCode | null; note: string | null } => {
  if (preset === 'none') return { reasonCode: null, note: null }
  const text = note.trim().slice(0, 120)
  if (preset === 'custom') return { reasonCode: 'human_note', note: text === '' ? null : text }
  return { reasonCode: REASON_CODE_OF_PRESET[preset], note: null }
}

/**
 * 后果预览（f39 单按钮 / activity-scoped）：
 * - 全部静默 ⇒ 不提供终止（按钮禁用；文案仍表达「及其下级」边界）；
 * - 有运行下级 ⇒ `将终止该节点及 N 个仍在运行的下级`；
 * - 仅目标自身在运行 ⇒ `将终止该节点及其仍在运行的下级`（不虚报 N）。
 */
export const terminationPreview = (runningDescendantCount: number): string => {
  const n = Number.isFinite(runningDescendantCount) ? Math.max(0, Math.floor(runningDescendantCount)) : 0
  if (n > 0) return `将终止该节点及 ${n} 个仍在运行的下级`
  return '将终止该节点及其仍在运行的下级'
}

export interface TerminationModalProps {
  nodeId: string
  title: string
  open: boolean
  /** f39：子树活动（cherry `subtreeActivity.active`；renderer 只消费）。全静默 = false ⇒ 禁用。 */
  subtreeActive: boolean
  /** f39：活动不可判定（fail-closed：按活动处理，不 no-op）。 */
  subtreeActivityUnknown?: boolean
  /** 仍在运行的下级数量（来自 `subtreeActivity.runningRuns`，排除目标自身）。 */
  runningDescendantCount?: number
  preset: TerminationPreset
  onPresetChange: (preset: TerminationPreset) => void
  note: string
  onNoteChange: (value: string) => void
  descendantCount: number
  busy: boolean
  error: string | null
  onConfirm: (event: MouseEvent<HTMLButtonElement>) => void
  onCancel: (event: MouseEvent<HTMLButtonElement>) => void
}

export const TerminationModal = ({
  nodeId,
  title,
  open,
  subtreeActive,
  subtreeActivityUnknown = false,
  runningDescendantCount = 0,
  preset,
  onPresetChange,
  note,
  onNoteChange,
  descendantCount,
  busy,
  error,
  onConfirm,
  onCancel
}: TerminationModalProps) => {
  if (!open) return null
  // R5b C.4 / FIX_SPEC2 §C.4：弹层必须脱离 Canvas World（stage/panel 的 overflow:hidden
  // 会裁剪 absolute 弹层）。经 `createPortal` 挂到 body，固定层居中；SSR / 无 document ⇒ 不渲染。
  if (typeof document === 'undefined' || !document.body) return null
  // R5-06：只有「其他原因」可填 note（要求非空，避免 human_note + null 的空理由）。
  const showNote = preset === 'custom'
  const noteRequired = preset === 'custom'
  // f39：按子树活动启用/禁用——只有全部静默才禁用；activityUnknown fail-closed 按活动处理。
  const terminateDisabled = busy || !subtreeActive
  const confirmDisabled = terminateDisabled || (noteRequired && note.trim() === '')
  // 全静默时不得展示「N 个仍在运行的下级」（计数必须服从活动门）。
  const effectiveRunningDescendants = subtreeActive ? runningDescendantCount : 0

  return createPortal(
    <PortalRoot data-termination-portal="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/TerminationModal.tsx:119:5:PortalRoot" >
      <Modal
        data-cluster-confirm={nodeId}
        data-terminate-modal="true"
        data-terminate-subtree-active={subtreeActive ? 'true' : 'false'}
        data-terminate-activity-unknown={subtreeActivityUnknown ? 'true' : undefined}
        data-cluster-action-busy={busy ? 'true' : undefined}
        role="group"
        aria-label={`终止 ${title}`}
        // Portal 仍挂在 React 树里：pointer 事件必须在此截断，否则 Stage 的
        // pointerdown 会 setPointerCapture，pointerup/click 被改派到 Stage ⇒
        // 取消按钮的 click 反被 handleStageClick 当空白点击关掉卡片。
        onPointerDown={(event) => event.stopPropagation()}
        onPointerMove={(event) => event.stopPropagation()}
        onPointerUp={(event) => event.stopPropagation()}
        onPointerCancel={(event) => event.stopPropagation()}
        onClick={(event) => event.stopPropagation()} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/TerminationModal.tsx:120:7:Modal" >
        <Head data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/TerminationModal.tsx:134:9:Head">
          <Title data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/TerminationModal.tsx:135:11:Title">终止 {title}</Title>
          <Sub data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/TerminationModal.tsx:136:11:Sub">
            终止该节点及其下级中仍在运行的 run；空闲/已完成后代保持原终态，不改写历史。不会写入父会话的对话消息，也不会打断父线程。
          </Sub>
        </Head>

        <Sect data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/TerminationModal.tsx:163:9:Sect">理由</Sect>
        <Row data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/TerminationModal.tsx:164:9:Row">
          {TERMINATION_PRESETS.map((option) => (
            <PresetButton
              key={option.id}
              type="button"
              data-terminate-preset={option.id}
              aria-pressed={preset === option.id}
              disabled={busy}
              onClick={() => onPresetChange(option.id)} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/TerminationModal.tsx:166:13:PresetButton" >
              {option.label}
            </PresetButton>
          ))}
        </Row>

        {showNote ? (
          <NoteInput
            data-terminate-note="true"
            aria-label={noteRequired ? '终止原因（必填，≤120 字）' : '补充说明（可选，≤120 字）'}
            placeholder={noteRequired ? '用一两句话说明原因（≤120 字）' : '补充说明（可选，≤120 字）'}
            maxLength={120}
            value={note}
            disabled={busy}
            onClick={(event) => event.stopPropagation()}
            onChange={(event) => onNoteChange(event.target.value)}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/TerminationModal.tsx:179:11:NoteInput" />
        ) : null}

        <Sect data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/TerminationModal.tsx:191:9:Sect">后果预览</Sect>
        <Preview data-terminate-preview="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/TerminationModal.tsx:192:9:Preview" >{terminationPreview(effectiveRunningDescendants)}</Preview>
        {!subtreeActive ? (
          <Hint data-terminate-hint="all-silent" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/TerminationModal.tsx:193:11:Hint">
            {descendantCount > 0
              ? '该节点及其下级均已静默（无运行中的 run），无需终止。'
              : '该节点已静默（无运行中的 run），无需终止。'}
          </Hint>
        ) : subtreeActivityUnknown ? (
          <Hint data-terminate-hint="activity-unknown" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/TerminationModal.tsx:193:11:Hint">
            子树活动不可判定（查询失败/超时）；按保守口径可终止，结果以核确认为准。
          </Hint>
        ) : null}

        {error ? (
          <ErrorBox data-terminate-error="true" data-cluster-action-error="true" role="alert" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/TerminationModal.tsx:195:11:ErrorBox" >
            {error}
          </ErrorBox>
        ) : null}

        <Row data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/TerminationModal.tsx:200:9:Row">
          <ConfirmButton
            type="button"
            data-terminate-entry="true"
            data-terminate-confirm="true"
            data-terminate-disabled={terminateDisabled ? 'true' : undefined}
            data-cluster-action-confirm="true"
            disabled={confirmDisabled}
            onClick={onConfirm} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/TerminationModal.tsx:201:11:ConfirmButton" >
            {busy ? '终止中…' : '确认终止'}
          </ConfirmButton>
          <CancelButton
            type="button"
            data-terminate-cancel="true"
            data-cluster-action-cancel="true"
            disabled={busy}
            onClick={onCancel} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/TerminationModal.tsx:209:11:CancelButton" >
            取消
          </CancelButton>
        </Row>
      </Modal>
    </PortalRoot>,
    document.body
  )
}

/** 全屏固定层：只做居中定位，本身不拦事件（弹层本体 `pointer-events: auto`）。 */
const PortalRoot = styled.div`
  position: fixed;
  inset: 0;
  z-index: 3000;
  display: flex;
  align-items: center;
  justify-content: center;
  pointer-events: none;
`

const Modal = styled.div`
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 5px;
  width: min(420px, 92vw);
  max-height: 80vh;
  overflow: auto;
  padding: 10px;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 9px;
  background: ${G4_TOKENS.stageSolid};
  box-shadow: 0 14px 38px rgba(90, 74, 52, 0.18);
  color: ${G4_TOKENS.ink};
  font-size: 10px;
  pointer-events: auto;
`

const Head = styled.div`
  display: flex;
  flex-direction: column;
  gap: 2px;
`

const Title = styled.div`
  font-size: 11px;
  font-weight: 600;
`

const Sub = styled.div`
  color: ${G4_TOKENS.muted};
  font-size: 9px;
  line-height: 1.4;
`

const Sect = styled.div`
  margin-top: 2px;
  color: ${G4_TOKENS.muted};
  font-size: 9px;
`

const Row = styled.div`
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
`

const PresetButton = styled.button`
  height: 20px;
  padding: 0 6px;
  border: 1px solid ${G4_TOKENS.line};
  border-radius: 4px;
  background: transparent;
  color: ${G4_TOKENS.inkSoft};
  font-size: 9px;
  cursor: pointer;

  &[aria-pressed='true'] {
    border-color: ${G4_TOKENS.rust};
    background: ${G4_TOKENS.raised};
    color: ${G4_TOKENS.rustDeep};
  }
  &:disabled {
    cursor: not-allowed;
    opacity: 0.55;
  }
`

const NoteInput = styled.textarea`
  width: 100%;
  min-height: 40px;
  padding: 4px 5px;
  border: 1px solid ${G4_TOKENS.line};
  border-radius: 4px;
  background: ${G4_TOKENS.right};
  color: ${G4_TOKENS.ink};
  font-size: 9px;
  line-height: 1.45;
  resize: vertical;
`

const Preview = styled.div`
  padding: 3px 5px;
  border-left: 2px solid ${G4_TOKENS.amber};
  background: ${G4_TOKENS.pool};
  color: ${G4_TOKENS.inkSoft};
  font-size: 9px;
  line-height: 1.45;
`

const Hint = styled.div`
  color: ${G4_TOKENS.muted};
  font-size: 9px;
  line-height: 1.45;
`

const ErrorBox = styled.div`
  padding: 3px 5px;
  border-left: 2px solid ${G4_TOKENS.rust};
  background: rgba(165, 84, 62, 0.1);
  color: ${G4_TOKENS.rustDeep};
  font-size: 9px;
  line-height: 1.45;
  word-break: break-word;
`

const ConfirmButton = styled.button`
  height: 20px;
  padding: 0 8px;
  border: none;
  border-radius: 4px;
  background: #b4453b;
  color: #fff;
  font-size: 9px;
  cursor: pointer;

  &:disabled {
    cursor: not-allowed;
    opacity: 0.6;
  }
`

const CancelButton = styled.button`
  height: 20px;
  padding: 0 8px;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 4px;
  background: transparent;
  color: ${G4_TOKENS.muted};
  font-size: 9px;
  cursor: pointer;

  &:disabled {
    cursor: not-allowed;
    opacity: 0.55;
  }
`

export default TerminationModal
