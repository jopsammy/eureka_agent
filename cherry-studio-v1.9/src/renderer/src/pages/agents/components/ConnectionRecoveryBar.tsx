/**
 * F17 R5 / D4（2026-10-06，B4+B5 批）：连接恢复条（人类可见 + 可打断 + 无缝续写）。
 *
 * 设计对照（R5 设计稿 §2.7）：
 *  - 数据源 = 协调器只读视图（`connectionRecoveryCoordinator.getView` + `subscribe`，
 *    useSyncExternalStore）——**不新增持久化**。
 *  - 文案：`连接中断 · 自动恢复中（第 N 次）· <阶段文案>`；核 busy 时
 *    「内核执行中，正在重新连接…」（人类体感：活干着没停）。
 *  - 「停止自动恢复」= coordinator.stop(sessionId)（Q-R5-9 独立停止：停恢复不杀核 turn）；
 *    停止态条变停止样式 + 提供「继续」。
 *  - 「继续/重试」= coordinator.retry(sessionId)（重置预算入队新一轮；不杀核）。
 *  - 锚点 `data-recovery-bar`（B6/D5 机判用）。
 *
 * 变更档：.trae/documents/20261006_模块0_F17R5B4B5断线自愈动作与UI.md。
 */
import {
  connectionRecoveryCoordinator,
  type RecoveryPhase,
  type RecoveryView
} from '@renderer/services/messageStreaming/connectionRecoveryCoordinator'
import { useSyncExternalStore } from 'react'
import styled from 'styled-components'

type Props = {
  sessionId: string
  readOnly?: boolean
}

/** 阶段 → 中文文案（设计稿 §2.7.1 映射：探测/等待内核/拉回会话内容/重新订阅/重新发送）。 */
const phaseText = (view: RecoveryView): string => {
  const phase: RecoveryPhase = view.phase
  switch (phase) {
    case 'reattaching':
      return '重新订阅'
    case 'requeueing':
      return '重新发送'
    case 'pulling':
      return '拉回会话内容'
    case 'observing':
      return '重新连接'
    case 'waiting-human':
      return '等待处理'
    case 'paused':
      return '已停止自动恢复'
    case 'probing':
      return view.lastAttribution === 'unreachable' ? '等待内核' : '探测'
    default:
      return '探测'
  }
}

const ConnectionRecoveryBar = ({ sessionId, readOnly = false }: Props) => {
  const view = useSyncExternalStore(
    (onChange) => connectionRecoveryCoordinator.subscribe(onChange),
    () => connectionRecoveryCoordinator.getView(sessionId)
  )

  if (!view || view.phase === 'idle') return null

  const stopped = view.stopped || view.phase === 'paused'
  const attempt = Math.max(1, view.attempt)
  const kernelBusyHint = view.lastAttribution === 'busy' && !stopped
  const headline = stopped
    ? '连接中断 · 已停止自动恢复（会话内容保留）'
    : kernelBusyHint
      ? `内核执行中，正在重新连接…（第 ${attempt} 次 · ${phaseText(view)}）`
      : `连接中断 · 自动恢复中（第 ${attempt} 次）· ${phaseText(view)}`

  return (
    <RecoveryBar data-recovery-bar data-recovery-phase={view.phase} $stopped={stopped}>
      <span>{headline}</span>
      {!readOnly && (
        <Actions>
          {stopped ? (
            <button
              type="button"
              data-testid="connection-recovery-retry"
              onClick={() => connectionRecoveryCoordinator.retry(sessionId)}>
              继续
            </button>
          ) : (
            <button
              type="button"
              data-testid="connection-recovery-stop"
              onClick={() => connectionRecoveryCoordinator.stop(sessionId)}>
              停止自动恢复
            </button>
          )}
        </Actions>
      )}
    </RecoveryBar>
  )
}

// 样式先例 = HistoryUnavailableBanner（AgentSessionMessages.tsx:647-675）——sticky 常驻槽位形态，
// 低干扰（非错误红）；停止态以次要色/虚线区分。
const RecoveryBar = styled.div<{ $stopped?: boolean }>`
  position: sticky;
  top: 0;
  z-index: 3;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-shrink: 0;
  padding: 6px 12px;
  font-size: 12px;
  color: ${(props) => (props.$stopped ? 'var(--color-text-3)' : 'var(--color-text-2)')};
  background: var(--color-background);
  border-bottom: 0.5px dashed var(--color-border);
  opacity: ${(props) => (props.$stopped ? 0.85 : 1)};
`

const Actions = styled.div`
  flex-shrink: 0;

  button {
    font-size: 12px;
    color: var(--color-primary);
    background: none;
    border: none;
    padding: 0 2px;
    cursor: pointer;

    &:hover {
      text-decoration: underline;
    }
  }
`

export default ConnectionRecoveryBar
