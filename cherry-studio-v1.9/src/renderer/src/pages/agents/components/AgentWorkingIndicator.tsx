import { usePrefersReducedMotion } from '@renderer/hooks/usePrefersReducedMotion'
import { memo, useEffect, useState } from 'react'
import styled, { css, keyframes } from 'styled-components'

/**
 * F21 R14 E（案2，2026-10-11）：发送→流式空白期「工作态演出」。
 *
 * 背景（test_reports/f21/r14/l4/REPORT.md）：Enter → 内核首 part 之间空白 4~15s，且无可见
 * 块的助手消息被 `messageHasVisibleContent` 滤除（PlaceholderBlock 不可达）⇒ 期间唯一信号
 * 曾是输入栏停止钮。本组件在空白窗内提供轻量演出，起止条件由父级经**唯一状态机**判定
 * （isTopicRunning / isActiveMessageStatus），本组件只管呈现。
 *
 * - 结构：呼吸三点（8px；错峰 opacity 呼吸 + 首点外环 animation-pulse）× 文案轮播（2.2s/条）；
 * - 无障碍：`role="status"` + `aria-live="polite"`；机判锚 `data-agent-working="true"` +
 *   `data-agent-working-phrase`（当前文案，机判可读）；
 * - 降级（prefers-reduced-motion）：动画停、固定第 1 条静态文案；
 * - 起止：条件 true 即挂载（发送帧）；首可见/失败/中止（条件 false）即卸载（父级路径）。
 */

// ============ 文案池（空白期轮播） ============
// 2026-10-11 人类审定版（7 条）：每条对应真实信息流转环节（发出→连接→凝聚→推演→等待首
// Token→流式成形→响应中），语气隐晦中二。如需再调改此一处。
export const WORKING_PHRASES = [
  '信息已发出…',
  '正在连接拟态神经网络…',
  '思考正在凝聚…',
  '推演准备中…',
  '正在等待一个Token…',
  '流式输出形成中…',
  '拟态神经网络响应中…'
] as const

export const WORKING_PHRASE_ROTATE_MS = 2200

const DOT_INDEXES = [0, 1, 2] as const

const breathe = keyframes`
  0%, 100% { opacity: 0.35; }
  50% { opacity: 1; }
`

export interface AgentWorkingIndicatorProps {
  /** C3（2026-12-09）：内核运行相位（如 'tool_call'）。存在时渲染真实运行条。 */
  phase?: string
  /** C3：正在生成调用的工具名（去重、≤3）。 */
  tools?: string[]
  /** C3：相位起始时间（epoch ms），用于「已 Ns」计时。 */
  startedAtMs?: number
}

const formatPhaseText = (phase: string, tools: string[] | undefined, seconds: number): string => {
  void phase
  const toolLabel = tools && tools.length > 0 ? tools.join('、') : ''
  return toolLabel
    ? `模型正在生成工具调用：${toolLabel}（已 ${seconds}s）`
    : `仍在运行 · 已 ${seconds}s · 暂无可见输出`
}

const AgentWorkingIndicator = memo(({ phase, tools, startedAtMs }: AgentWorkingIndicatorProps) => {
  const reduced = usePrefersReducedMotion()
  const [phraseIndex, setPhraseIndex] = useState(0)
  const [now, setNow] = useState(() => Date.now())
  const phaseActive = typeof phase === 'string' && phase.length > 0

  useEffect(() => {
    if (reduced || phaseActive) return
    const timer = setInterval(() => {
      setPhraseIndex((prev) => (prev + 1) % WORKING_PHRASES.length)
    }, WORKING_PHRASE_ROTATE_MS)
    return () => clearInterval(timer)
  }, [reduced, phaseActive])

  // C3：相位在场时按秒刷新 elapsed（清相位即卸载定时器）。
  useEffect(() => {
    if (!phaseActive) return
    setNow(Date.now())
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [phaseActive, startedAtMs])

  if (phaseActive) {
    const seconds = Math.max(0, Math.floor((now - (startedAtMs ?? now)) / 1000))
    const text = formatPhaseText(phase as string, tools, seconds)
    return (
      <Root data-agent-working="true" data-agent-phase={phase} role="status" aria-live="polite">
        <Dots aria-hidden="true">
          {DOT_INDEXES.map((index) => (
            <Dot key={index} data-agent-working-dot="true" $index={index} $reduced={reduced} />
          ))}
        </Dots>
        <Phrase data-agent-working-phrase={text} data-agent-working-phase={text}>
          {text}
        </Phrase>
      </Root>
    )
  }

  const phrase = reduced ? WORKING_PHRASES[0] : WORKING_PHRASES[phraseIndex]

  return (
    <Root data-agent-working="true" role="status" aria-live="polite">
      <Dots aria-hidden="true">
        {DOT_INDEXES.map((index) => (
          <Dot key={index} data-agent-working-dot="true" $index={index} $reduced={reduced} />
        ))}
      </Dots>
      <Phrase data-agent-working-phrase={phrase}>{phrase}</Phrase>
    </Root>
  )
})

AgentWorkingIndicator.displayName = 'AgentWorkingIndicator'

const Root = styled.div`
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 0 2px;
`

const Dots = styled.div`
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
`

const Dot = styled.span<{ $index: number; $reduced: boolean }>`
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
  background-color: var(--color-primary);
  --pulse-color: 22, 119, 255;
  --pulse-size: 7px;
  ${(p) =>
    p.$reduced
      ? css`
          opacity: 0.8;
          animation: none;
        `
      : p.$index === 0
        ? css`
            animation:
              ${breathe} 1.8s ease-in-out 0s infinite,
              animation-pulse 1.8s infinite;
          `
        : css`
            animation: ${breathe} 1.8s ease-in-out ${p.$index * 0.24}s infinite;
          `}
`

const Phrase = styled.span`
  font-size: 13px;
  line-height: 18px;
  color: var(--color-text-3);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
`

export default AgentWorkingIndicator
