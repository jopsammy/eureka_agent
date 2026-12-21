import type { CollapseProps } from 'antd'
import { useTranslation } from 'react-i18next'

import { truncateOutput } from '../shared/truncateOutput'
import { SkeletonValue, ToolHeader, TruncatedIndicator } from './GenericTools'
import { TerminalOutput } from './TerminalOutput'
import {
  AgentToolsType,
  type BashToolInput as BashToolInputType,
  type BashToolOutput as BashToolOutputType,
  type PowerShellToolInput as PowerShellToolInputType,
  type PowerShellToolOutput as PowerShellToolOutputType
} from './types'

interface TerminalToolProps {
  input?: BashToolInputType | PowerShellToolInputType
  output?: string
  toolName: AgentToolsType.Bash | AgentToolsType.PowerShell
}

function TerminalTool({ input, output, toolName }: TerminalToolProps): NonNullable<CollapseProps['items']>[number] {
  const { t } = useTranslation()
  // 核 Prokaryon bash 入参可为 command / script（+interpreter）/ argv（数组）——
  // BashToolInput 类型不含 script/argv，用局部 cast 读取，保持对外类型不变。
  const rawInput = input as Record<string, unknown> | undefined
  const argv = rawInput?.argv
  const command =
    (rawInput?.command as string | undefined) ??
    (rawInput?.script as string | undefined) ??
    (Array.isArray(argv) ? argv.join(' ') : undefined)
  const { data: truncatedOutput, isTruncated, originalLength } = truncateOutput(output)

  return {
    key: toolName,
    label: (
      <ToolHeader
        toolName={toolName}
        params={<SkeletonValue value={input?.description} width="150px" />}
        variant="collapse-label"
        showStatus={false}
      />
    ),
    children: (
      <div className="flex flex-col gap-3">
        {/* Command 输入区域 */}
        {command && (
          <div>
            <div className="mb-1 font-medium text-muted-foreground text-xs">{t('message.tools.sections.command')}</div>
            <TerminalOutput content={command} commandMode maxHeight="10rem" />
          </div>
        )}

        {/* Output 输出区域 */}
        {truncatedOutput ? (
          <div>
            <div className="mb-1 font-medium text-muted-foreground text-xs">{t('message.tools.sections.output')}</div>
            <TerminalOutput content={truncatedOutput} maxHeight="15rem" />
            {isTruncated && <TruncatedIndicator originalLength={originalLength} />}
          </div>
        ) : (
          <SkeletonValue value={null} width="100%" fallback={null} />
        )}
      </div>
    )
  }
}

export function BashTool({
  input,
  output
}: {
  input?: BashToolInputType
  output?: BashToolOutputType
}): NonNullable<CollapseProps['items']>[number] {
  return TerminalTool({ input, output, toolName: AgentToolsType.Bash })
}

export function PowerShellTool({
  input,
  output
}: {
  input?: PowerShellToolInputType
  output?: PowerShellToolOutputType
}): NonNullable<CollapseProps['items']>[number] {
  return TerminalTool({ input, output, toolName: AgentToolsType.PowerShell })
}
