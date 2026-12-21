import { useAppSelector } from '@renderer/store'
import { useAgentRuntimePhase } from '@renderer/services/subagent/agentRuntimePhase'
import { MessageBlockStatus, MessageBlockType, type PlaceholderMessageBlock } from '@renderer/types/newMessage'
import React, { useEffect, useState } from 'react'
import { BeatLoader } from 'react-spinners'
import styled from 'styled-components'

interface PlaceholderBlockProps {
  block: PlaceholderMessageBlock
}

const PlaceholderBlock: React.FC<PlaceholderBlockProps> = ({ block }) => {
  // C3（2026-12-09）：chatbox 运行相位——文本已可见但模型在生成 tool_calls 参数时，
  // 三点之外补真实运行条（`模型正在生成工具调用：write（已 Ns）`）。相位按 kernel 会话 id
  // 存取（与 message.agentSessionId 同源）。
  const agentSessionId = useAppSelector((state) => state.messages.entities[block.messageId]?.agentSessionId)
  const phase = useAgentRuntimePhase(agentSessionId)
  const [now, setNow] = useState(() => Date.now())
  const phaseActive = Boolean(phase?.phase)

  useEffect(() => {
    if (!phaseActive) return
    setNow(Date.now())
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [phaseActive, phase?.atMs])

  if (block.status === MessageBlockStatus.PROCESSING && block.type === MessageBlockType.UNKNOWN) {
    if (phase && phaseActive) {
      const seconds = Math.max(0, Math.floor((now - (phase.atMs || now)) / 1000))
      const toolLabel = phase.tools.length > 0 ? phase.tools.join('、') : ''
      const text = toolLabel
        ? `模型正在生成工具调用：${toolLabel}（已 ${seconds}s）`
        : `仍在运行 · 已 ${seconds}s · 暂无可见输出`
      return (
        <MessageContentLoading data-agent-phase={phase.phase} role="status" aria-live="polite">
          <PhaseText data-agent-working-phase={text}>{text}</PhaseText>
        </MessageContentLoading>
      )
    }
    return (
      <MessageContentLoading>
        <BeatLoader color="var(--color-text-1)" size={8} speedMultiplier={0.8} />
      </MessageContentLoading>
    )
  }
  return null
}

const MessageContentLoading = styled.div`
  display: flex;
  flex-direction: row;
  align-items: center;
  height: 32px;
  margin-top: -5px;
  margin-bottom: 5px;
`

const PhaseText = styled.span`
  font-size: 13px;
  line-height: 18px;
  color: var(--color-text-3);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
`

export default React.memo(PlaceholderBlock)
