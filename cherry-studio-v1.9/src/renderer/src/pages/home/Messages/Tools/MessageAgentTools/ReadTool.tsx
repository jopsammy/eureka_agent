import CodeViewer from '@renderer/components/CodeViewer'
import { getLanguageByFilePath } from '@renderer/utils/code-language'
import { formatFileSize } from '@renderer/utils/file'
import type { CollapseProps } from 'antd'
import { useTranslation } from 'react-i18next'

import { truncateOutput } from '../shared/truncateOutput'
import { ClickableFilePath } from './ClickableFilePath'
import { SkeletonValue, ToolHeader, TruncatedIndicator } from './GenericTools'
import type { ReadToolInput as ReadToolInputType, ReadToolOutput as ReadToolOutputType, TextOutput } from './types'
import { AgentToolsType } from './types'

const removeSystemReminderTags = (text: string): string => {
  return text.replace(/<system-reminder>[\s\S]*?<\/system-reminder>/gi, '')
}

/**
 * Strip line number prefixes from Read tool output.
 * The model returns lines like: "     1→content" or "    10→content"
 * Pattern: optional spaces + digits + arrow (→) + actual content
 */
const stripLineNumbers = (text: string): string => {
  return text.replace(/^ *\d+→/gm, '')
}

const normalizeOutputString = (output?: unknown): string | null => {
  if (output === null || output === undefined) return null

  const toText = (item: TextOutput) => removeSystemReminderTags(item.text)

  if (Array.isArray(output)) {
    return (output as TextOutput[])
      .filter((item): item is TextOutput => !!item && typeof item === 'object' && item.type === 'text')
      .map(toText)
      .join('')
  }

  if (typeof output === 'string') return removeSystemReminderTags(output)

  // 核 Prokaryon read 返回结构化对象，正文在 `text`
  if (typeof output === 'object' && typeof (output as { text?: unknown }).text === 'string') {
    return removeSystemReminderTags((output as { text: string }).text)
  }

  return null
}

const getOutputStats = (outputString: string | null) => {
  if (!outputString) return null

  return {
    lineCount: outputString.split('\n').length,
    fileSize: new Blob([outputString]).size
  }
}

export function ReadTool({
  input,
  output
}: {
  input?: ReadToolInputType
  output?: ReadToolOutputType
}): NonNullable<CollapseProps['items']>[number] {
  const { t } = useTranslation()
  const outputString = normalizeOutputString(output)
  const stats = getOutputStats(outputString)
  // 双形态归一：核 Prokaryon 用 `path`；历史 snake_case（file_path）/ camelCase（filePath）
  const filePath = input?.file_path ?? input?.filePath ?? (input as { path?: string } | undefined)?.path
  const filename = filePath?.split('/').pop()
  const language = getLanguageByFilePath(filePath ?? '')
  const { data: truncatedOutput, isTruncated, originalLength } = truncateOutput(outputString)
  const strippedOutput = truncatedOutput ? stripLineNumbers(truncatedOutput) : null

  return {
    key: AgentToolsType.Read,
    label: (
      <ToolHeader
        toolName={AgentToolsType.Read}
        params={
          <SkeletonValue
            value={filePath ? <ClickableFilePath path={filePath} displayName={filename} /> : undefined}
            width="120px"
          />
        }
        stats={
          stats
            ? `${t('message.tools.units.line', { count: stats.lineCount })}, ${formatFileSize(stats.fileSize)}`
            : undefined
        }
        variant="collapse-label"
        showStatus={false}
      />
    ),
    children: strippedOutput ? (
      <div>
        <CodeViewer
          value={strippedOutput}
          language={language}
          expanded={false}
          wrapped={false}
          maxHeight={240}
          options={{ lineNumbers: true }}
        />
        {isTruncated && <TruncatedIndicator originalLength={originalLength} />}
      </div>
    ) : (
      <SkeletonValue value={null} width="100%" fallback={null} />
    )
  }
}
