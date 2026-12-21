import { parseDiffFromFile } from '@pierre/diffs'
import { FileDiff } from '@pierre/diffs/react'
import { useCodeStyle } from '@renderer/context/CodeStyleProvider'
import type { CollapseProps } from 'antd'
import { useMemo } from 'react'

import { truncateOutput } from '../shared/truncateOutput'
import { ClickableFilePath } from './ClickableFilePath'
import { DiffStyleToggle, useDiffStyle } from './DiffStyleToggle'
import { ToolHeader } from './GenericTools'
import type { EditToolInput } from './types'
import { AgentToolsType } from './types'

function EditToolChildren({ input, output }: { input?: EditToolInput; output?: unknown }) {
  const { activeShikiTheme, isShikiThemeDark } = useCodeStyle()
  const { diffStyle, toggleDiffStyle } = useDiffStyle()

  // D-B6-A 双形态归一：核 opencode 运行时 camelCase（filePath/oldString/newString）；
  // 核 Prokaryon edit 入参使用 `path`（局部 cast 读取，不改 types.ts）
  const filePath = input?.file_path ?? input?.filePath ?? (input as { path?: string } | undefined)?.path ?? ''
  const oldString = input?.old_string ?? input?.oldString ?? ''
  const newString = input?.new_string ?? input?.newString ?? ''
  // 核 edit 工具返回结构化 content {path,replacements,bytes,encoding}，不能直接当
  // React child（否则 React #31）；经 truncateOutput 安全归一为可显示字符串。
  const { data: outputText } = truncateOutput(output)
  const fileDiff = useMemo(() => {
    return parseDiffFromFile(
      { name: filePath, contents: oldString },
      { name: filePath, contents: newString }
    )
  }, [filePath, oldString, newString])

  const themeType: 'dark' | 'light' = isShikiThemeDark ? 'dark' : 'light'
  const diffOptions = useMemo(
    () => ({
      disableFileHeader: true,
      diffStyle,
      overflow: 'wrap' as const,
      theme: activeShikiTheme,
      themeType
    }),
    [activeShikiTheme, themeType, diffStyle]
  )

  return (
    <div className="relative">
      <DiffStyleToggle diffStyle={diffStyle} onToggle={toggleDiffStyle} />
      <FileDiff fileDiff={fileDiff} options={diffOptions} />
      {outputText ? (
        <div className="mt-2 whitespace-pre-wrap break-words text-xs text-muted-foreground">{outputText}</div>
      ) : null}
    </div>
  )
}

export function EditTool({
  input,
  output
}: {
  input?: EditToolInput
  output?: unknown
}): NonNullable<CollapseProps['items']>[number] {
  // D-B6-A 双形态归一（与 EditToolChildren 同式；含核 Prokaryon edit 的 `path`）
  const filePath = input?.file_path ?? input?.filePath ?? (input as { path?: string } | undefined)?.path
  const filename = filePath?.split('/').pop()

  return {
    key: AgentToolsType.Edit,
    label: (
      <ToolHeader
        toolName={AgentToolsType.Edit}
        params={filePath ? <ClickableFilePath path={filePath} displayName={filename} /> : undefined}
        variant="collapse-label"
        showStatus={false}
      />
    ),
    children: <EditToolChildren input={input} output={output} />
  }
}
