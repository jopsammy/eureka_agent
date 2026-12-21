import type { CollapseProps } from 'antd'
import { useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import Markdown from 'react-markdown'

import { truncateOutput } from '../shared/truncateOutput'
import { SkeletonValue, ToolHeader, TruncatedIndicator } from './GenericTools'
import {
  AgentToolsType,
  type TaskToolInput as TaskToolInputType,
  type TaskToolOutput as TaskToolOutputType
} from './types'

export function TaskTool({
  input,
  output
}: {
  input?: TaskToolInputType
  output?: TaskToolOutputType
}): NonNullable<CollapseProps['items']>[number] {
  const { t } = useTranslation()

  // 核 task 输出双形态：历史 TextOutput[]（逐块）↔ Prokaryon 结构化 {text}。
  const combinedText = useMemo(() => {
    if (Array.isArray(output)) {
      return output.map((item) => item.text ?? '').join('\n\n')
    }
    if (output && typeof (output as { text?: unknown }).text === 'string') {
      return (output as { text: string }).text
    }
    return ''
  }, [output])
  const hasOutput = combinedText.length > 0

  // Combine all text outputs and truncate
  const { truncatedText, isTruncated, originalLength } = useMemo(() => {
    if (!combinedText) return { truncatedText: '', isTruncated: false, originalLength: 0 }
    const result = truncateOutput(combinedText)
    return { truncatedText: result.data, isTruncated: result.isTruncated, originalLength: result.originalLength }
  }, [combinedText])

  return {
    key: AgentToolsType.Task,
    label: (
      <ToolHeader
        toolName={AgentToolsType.Task}
        params={<SkeletonValue value={input?.description} width="150px" />}
        variant="collapse-label"
        showStatus={false}
      />
    ),
    children: (
      <div className="flex flex-col gap-3">
        {/* Prompt 输入区域 */}
        {typeof input?.prompt === 'string' && input.prompt && (
          <div>
            <div className="mb-1 font-medium text-muted-foreground text-xs">{t('message.tools.sections.prompt')}</div>
            <div className="max-h-40 overflow-y-auto rounded-md bg-muted/50 p-2 text-sm">
              <Markdown>{input.prompt}</Markdown>
            </div>
          </div>
        )}

        {/* Output 输出区域 */}
        {hasOutput ? (
          <div>
            <div className="mb-1 font-medium text-muted-foreground text-xs">{t('message.tools.sections.output')}</div>
            <div className="rounded-md bg-muted/30 p-2">
              <Markdown>{truncatedText}</Markdown>
              {isTruncated && <TruncatedIndicator originalLength={originalLength} />}
            </div>
          </div>
        ) : (
          <SkeletonValue value={null} width="100%" fallback={null} />
        )}
      </div>
    )
  }
}
