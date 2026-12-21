import { usePrefersReducedMotion } from '@renderer/hooks/usePrefersReducedMotion'
import { memo, useEffect, useState } from 'react'
import styled, { css, keyframes } from 'styled-components'

/**
 * F21 R15 Lane E（E 案/A1，2026-10-11）：子会话首击「正在加载委派代理」加载演出。
 *
 * 背景（test_reports/f21/r15/m4/REPORT.md）：子会话冷开 GetHistory 全链 0.37–9.6s
 * （共享桥槽饱和排队），期间消息区**零加载演出**（`showSessionLoading` 在 readOnly 分支
 * 不可达）——5–7s 纯空白。本组件在核对账在飞窗内提供轻量演出，起止条件由父级
 * （AgentSessionMessages）经既有状态派生判定，本组件只管呈现。
 *
 * - 结构：呼吸三点（8px；错峰 opacity 呼吸 + 首点外环 animation-pulse）× 文案轮播（2.2s/条）；
 * - 无障碍：`role="status"` + `aria-live="polite"`；机判锚 `data-subagent-loading="true"` +
 *   `data-subagent-loading-phrase`（当前文案，机判可读）+ `data-subagent-loading-motion`
 *   （full|reduced 降级判读，镜像 RunningPulse 口径）；
 * - 降级（prefers-reduced-motion）：动画停、固定第 1 条静态文案；
 * - 起止：条件 true 即挂载（打开子会话即挂）；首内容可见/拉取落位/unavailable/卸载即撤
 *   （父级条件路径，不得残留闪烁）。
 */

// ============ 文案池（首击加载窗轮播） ============
// 2026-10-11 人类审定版（5 条）：与 R14E 工作态文案池同调性（现实映射、隐晦中二）。
// 如需调改此一处。
export const SUBAGENT_LOADING_PHRASES = [
  '正在加载委派代理…',
  '正在调取委派任务记录…',
  '信息回传中…',
  '召回委派记录…',
  '校准委派输出…'
] as const

export const SUBAGENT_LOADING_PHRASE_ROTATE_MS = 2200

const DOT_INDEXES = [0, 1, 2] as const

const breathe = keyframes`
  0%, 100% { opacity: 0.35; }
  50% { opacity: 1; }
`

const SubagentLoadingIndicator = memo(() => {
  const reduced = usePrefersReducedMotion()
  const [phraseIndex, setPhraseIndex] = useState(0)

  useEffect(() => {
    if (reduced) return
    const timer = setInterval(() => {
      setPhraseIndex((prev) => (prev + 1) % SUBAGENT_LOADING_PHRASES.length)
    }, SUBAGENT_LOADING_PHRASE_ROTATE_MS)
    return () => clearInterval(timer)
  }, [reduced])

  const phrase = reduced ? SUBAGENT_LOADING_PHRASES[0] : SUBAGENT_LOADING_PHRASES[phraseIndex]

  return (
    <Root
      data-subagent-loading="true"
      data-subagent-loading-phrase={phrase}
      data-subagent-loading-motion={reduced ? 'reduced' : 'full'}
      role="status"
      aria-live="polite">
      <Dots aria-hidden="true">
        {DOT_INDEXES.map((index) => (
          <Dot key={index} data-subagent-loading-dot="true" $index={index} $reduced={reduced} />
        ))}
      </Dots>
      <Phrase>{phrase}</Phrase>
    </Root>
  )
})

SubagentLoadingIndicator.displayName = 'SubagentLoadingIndicator'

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

export default SubagentLoadingIndicator
