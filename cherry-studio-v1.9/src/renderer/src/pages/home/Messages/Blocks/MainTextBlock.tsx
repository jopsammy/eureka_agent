import { useSettings } from '@renderer/hooks/useSettings'
import { getModelUniqId } from '@renderer/services/ModelService'
import type { RootState } from '@renderer/store'
import { selectFormattedCitationsByBlockId } from '@renderer/store/messageBlock'
import { type Model } from '@renderer/types'
import type { MainTextMessageBlock, Message } from '@renderer/types/newMessage'
import { determineCitationSource, withCitationTags } from '@renderer/utils/citation'
import { Flex } from 'antd'
import React, { useCallback, useMemo, useState } from 'react'
import { useSelector } from 'react-redux'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import Markdown from '../../Markdown/Markdown'

interface Props {
  block: MainTextMessageBlock
  citationBlockId?: string
  mentions?: Model[]
  role: Message['role']
}

/**
 * GUI 2026-12-02（条目 6/7）：规划模式消息标记。
 * 发送时 MAIN_TEXT 以该 marker 包裹（含用户输入 + 规划 prompt）；渲染层识别后折叠为「规划模式」。
 * 与 AgentSessionInputbar.buildPlanModeMessage 的 marker 必须逐字一致——本套件用
 * `parsePlanModeContent(buildPlanModeMessage(...).content)` 串联两侧，drift 会被测试捕获。
 */
export const EUREKA_PLAN_MODE_MARKER = '<eureka-plan-mode:v1>'

/**
 * 从 MAIN_TEXT content 中解析规划模式内部文本（marker 之间的内容）。
 * 用于 reload 后 block.metadata.eurekaPlanMode 缺失时的回退；无 marker 返回 null。
 */
export function parsePlanModeContent(content: string): string | null {
  if (typeof content !== 'string' || content.length === 0) {
    return null
  }
  const start = content.indexOf(EUREKA_PLAN_MODE_MARKER)
  if (start === -1) {
    return null
  }
  const innerStart = start + EUREKA_PLAN_MODE_MARKER.length
  const end = content.indexOf(EUREKA_PLAN_MODE_MARKER, innerStart)
  if (end === -1) {
    return null
  }
  return content.slice(innerStart, end)
}

interface PlanModeDisplay {
  prompt: string
  userText: string
}

const MainTextBlock: React.FC<Props> = ({ block, citationBlockId, role, mentions = [] }) => {
  // Use the passed citationBlockId directly in the selector
  const { renderInputMessageAsMarkdown } = useSettings()
  const { t } = useTranslation()
  const [planExpanded, setPlanExpanded] = useState(false)

  const rawCitations = useSelector((state: RootState) => selectFormattedCitationsByBlockId(state, citationBlockId))

  // 规划模式消息：优先读 metadata（正常发送路径写入）；reload 后 metadata 若缺失则回退解析 marker。
  const planModeDisplay = useMemo<PlanModeDisplay | null>(() => {
    const meta = (block.metadata as { eurekaPlanMode?: { prompt?: unknown; userText?: unknown } } | undefined)
      ?.eurekaPlanMode
    if (meta && typeof meta.prompt === 'string') {
      return {
        prompt: meta.prompt,
        userText: typeof meta.userText === 'string' ? meta.userText : ''
      }
    }
    const inner = parsePlanModeContent(block.content)
    if (inner !== null) {
      return { prompt: inner, userText: '' }
    }
    return null
  }, [block.metadata, block.content])

  // 创建引用处理函数，传递给 Markdown 组件在流式渲染中使用
  const processContent = useCallback(
    (rawText: string) => {
      if (!block.citationReferences?.length || !citationBlockId || rawCitations.length === 0) {
        return rawText
      }

      // 确定最适合的 source
      const sourceType = determineCitationSource(block.citationReferences)

      return withCitationTags(rawText, rawCitations, sourceType)
    },
    [block.citationReferences, citationBlockId, rawCitations]
  )

  return (
    <>
      {/* Render mentions associated with the message */}
      {mentions && mentions.length > 0 && (
        <Flex gap="8px" wrap style={{ marginBottom: 10 }}>
          {mentions.map((m) => (
            <MentionTag key={getModelUniqId(m)}>{'@' + m.name}</MentionTag>
          ))}
        </Flex>
      )}
      {planModeDisplay ? (
        <PlanModeFold>
          <PlanModeHeader
            type="button"
            onClick={() => setPlanExpanded((prev) => !prev)}
            aria-expanded={planExpanded}
            data-testid="eureka-plan-mode-toggle">
            <PlanModeBadge>{t('eureka.f25.planEntry.badge')}</PlanModeBadge>
            <PlanModeChevron $expanded={planExpanded}>▸</PlanModeChevron>
          </PlanModeHeader>
          {planExpanded && (
            <PlanModeBody>
              {planModeDisplay.userText ? <PlanModeUserText>{planModeDisplay.userText}</PlanModeUserText> : null}
              <PlanModePrompt>{planModeDisplay.prompt}</PlanModePrompt>
            </PlanModeBody>
          )}
        </PlanModeFold>
      ) : role === 'user' && !renderInputMessageAsMarkdown ? (
        <p className="markdown" style={{ whiteSpace: 'pre-wrap' }}>
          {block.content}
        </p>
      ) : (
        <Markdown block={block} postProcess={processContent} />
      )}
    </>
  )
}

const MentionTag = styled.span`
  color: var(--color-link);
`

const PlanModeFold = styled.div`
  border: 0.5px solid var(--color-border);
  border-radius: 8px;
  padding: 6px 10px;
  background: var(--color-background-mute);
`

const PlanModeHeader = styled.button`
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 0;
  border: none;
  background: transparent;
  cursor: pointer;
  color: var(--color-text);
  text-align: left;
`

const PlanModeBadge = styled.span`
  font-size: 12px;
  font-weight: 600;
  color: var(--color-link);
`

const PlanModeChevron = styled.span<{ $expanded: boolean }>`
  font-size: 11px;
  color: var(--color-text-3);
  transform: rotate(${(props) => (props.$expanded ? '90deg' : '0deg')});
  transition: transform 0.15s ease;
`

const PlanModeBody = styled.div`
  margin-top: 6px;
  padding-top: 6px;
  border-top: 0.5px dashed var(--color-border);
`

const PlanModeUserText = styled.p`
  margin: 0 0 6px;
  white-space: pre-wrap;
  font-size: 13px;
`

const PlanModePrompt = styled.pre`
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
  font-size: 13px;
  font-family: inherit;
  color: var(--color-text-2);
`

export default React.memo(MainTextBlock)
