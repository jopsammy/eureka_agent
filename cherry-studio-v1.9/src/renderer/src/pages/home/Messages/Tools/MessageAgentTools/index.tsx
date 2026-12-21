import { useAppSelector } from '@renderer/store'
import { selectPendingPermission } from '@renderer/store/toolPermissions'
import type { NormalToolResponse } from '@renderer/types'
import type { CollapseProps } from 'antd'
import { Collapse } from 'antd'
import { ChevronRight } from 'lucide-react'
import { parse as parsePartialJson } from 'partial-json'
import { useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

// 导出所有类型
export * from './types'

// 导入所有渲染器
import { AskUserQuestionCard } from '../AskUserQuestionCard'
import ToolPermissionRequestCard from '../ToolPermissionRequestCard'
import { BashOutputTool } from './BashOutputTool'
import { BashTool, PowerShellTool } from './BashTool'
import { EditTool } from './EditTool'
import { ExitPlanModeTool } from './ExitPlanModeTool'
import { getEffectiveStatus, StreamingContext, type ToolStatus, ToolStatusIndicator } from './GenericTools'
import { GlobTool } from './GlobTool'
import { GrepTool } from './GrepTool'
import { MultiEditTool } from './MultiEditTool'
import { NavigateToolInline } from './NavigateTool'
import { NotebookEditTool } from './NotebookEditTool'
import { ReadTool } from './ReadTool'
import { SearchTool } from './SearchTool'
import { SkillTool } from './SkillTool'
import { TaskTool } from './TaskTool'
import { ToolSearchTool } from './ToolSearchTool'
import type { SearchReceipt, SearchReceiptVerdict, ToolInput, ToolOutput } from './types'
import {
  AgentToolsType,
  classifySearchReceipt,
  isScanIncomplete,
  normalizeSearchOutput,
  resolveAgentToolType
} from './types'
import { UnknownToolRenderer } from './UnknownToolRenderer'
import { WebFetchTool } from './WebFetchTool'
import { WebSearchTool } from './WebSearchTool'
import { WriteTool } from './WriteTool'

// 创建工具渲染器映射
export const toolRenderers = {
  [AgentToolsType.Read]: ReadTool,
  [AgentToolsType.Task]: TaskTool,
  [AgentToolsType.Bash]: BashTool,
  [AgentToolsType.PowerShell]: PowerShellTool,
  [AgentToolsType.Search]: SearchTool,
  [AgentToolsType.Glob]: GlobTool,
  [AgentToolsType.WebSearch]: WebSearchTool,
  [AgentToolsType.Grep]: GrepTool,
  [AgentToolsType.Write]: WriteTool,
  [AgentToolsType.WebFetch]: WebFetchTool,
  [AgentToolsType.Edit]: EditTool,
  [AgentToolsType.MultiEdit]: MultiEditTool,
  [AgentToolsType.BashOutput]: BashOutputTool,
  [AgentToolsType.NotebookEdit]: NotebookEditTool,
  [AgentToolsType.ExitPlanMode]: ExitPlanModeTool,
  [AgentToolsType.Skill]: SkillTool,
  [AgentToolsType.ToolSearch]: ToolSearchTool
}

/**
 * Type-safe tool renderer invocation function.
 * Use this function to call a tool renderer with proper type checking,
 * avoiding the need for `as any` type assertions at call sites.
 *
 * @param toolName - The name of the tool (must be a valid AgentToolsType)
 * @param input - The input for the tool (accepts various input formats)
 * @param output - Optional output from the tool
 * @returns The rendered collapse item
 */
export function renderTool(
  toolName: AgentToolsType,
  input: ToolInput | Record<string, unknown> | string | undefined,
  output?: ToolOutput | unknown
): NonNullable<CollapseProps['items']>[number] {
  const renderer = toolRenderers[toolName] as
    | ((props: { input?: unknown; output?: unknown }) => NonNullable<CollapseProps['items']>[number])
    | undefined
  // 纵深防御：某些规范类型（如 TodoWrite）无专用渲染器；若走到这里仍缺失渲染器，
  // 退回 UnknownToolRenderer 而非 `renderer(...)` 抛 TypeError（问题6 次生根因）。
  if (!renderer) {
    return UnknownToolRenderer({ toolName, input, output })
  }
  return renderer({ input, output })
}

// 类型守卫函数
export function isValidAgentToolsType(toolName: unknown): toolName is AgentToolsType {
  return typeof toolName === 'string' && Object.values(AgentToolsType).includes(toolName as AgentToolsType)
}

function ToolContent({
  toolName,
  input,
  output,
  isStreaming = false,
  status,
  hasError = false
}: {
  toolName?: string
  input?: ToolInput | Record<string, unknown>
  output?: ToolOutput | unknown
  isStreaming?: boolean
  status?: ToolStatus
  hasError?: boolean
}) {
  // 渲染解析层做小写工具名 → 规范工具类型归一（核工具名为小写：task/bash/grep/…）；
  // 仅用于选择渲染器，block 上 `toolName` 原值不变（下游 cluster 消费原值）。
  const resolvedToolType = resolveAgentToolType(toolName)
  // WPD/WFTS 搜索回执：识别到回执时把内嵌部分结果作为字符串交给原渲染器（Glob/Grep 零回归），
  // 未识别时原样透传 output。回执 badge/banner 叠加在展开区顶部。
  const normalizedSearch = normalizeSearchOutput(output)
  const rendererOutput = normalizedSearch.receipt ? normalizedSearch.displayText : output
  const renderedItem = resolvedToolType
    ? renderTool(resolvedToolType, (input ?? {}) as Record<string, unknown>, rendererOutput)
    : UnknownToolRenderer({ toolName: toolName ?? 'Tool', input, output })

  const receiptBanner = normalizedSearch.receipt ? (
    <SearchReceiptBanner receipt={normalizedSearch.receipt} />
  ) : null

  const toolContentItem: NonNullable<CollapseProps['items']>[number] = {
    ...renderedItem,
    label: (
      <div className="flex w-full items-center justify-between gap-2">
        <div className="min-w-0 flex-1">{renderedItem.label}</div>
        <div className="flex shrink-0 items-center gap-2">
          {normalizedSearch.receipt && <SearchReceiptBadge receipt={normalizedSearch.receipt} />}
          {status && <ToolStatusIndicator status={status} hasError={hasError} />}
        </div>
      </div>
    ),
    children: receiptBanner ? (
      <>
        {receiptBanner}
        {renderedItem.children}
      </>
    ) : (
      renderedItem.children
    ),
    classNames: {
      body: 'bg-foreground-50 p-2 text-foreground-900 dark:bg-foreground-100 max-h-96 overflow-scroll'
    }
  }

  return (
    <StreamingContext value={isStreaming}>
      <ToolCollapse
        expandIconPosition="end"
        size="small"
        defaultActiveKey={toolName === AgentToolsType.TodoWrite ? [AgentToolsType.TodoWrite] : []}
        items={[toolContentItem]}
        expandIcon={({ isActive }) => (
          <ExpandIconContainer $isActive={isActive}>
            <ChevronRight size={18} color="var(--color-text-3)" strokeWidth={1.5} />
          </ExpandIconContainer>
        )}
      />
    </StreamingContext>
  )
}

const ToolCollapse = styled(Collapse)`
  width: 100%;
  max-width: 100%;
  border: 0.5px solid var(--color-border) !important;
  border-radius: 10px !important;
  overflow: hidden;

  > .ant-collapse-item {
    border-bottom: none !important;
  }

  > .ant-collapse-item > .ant-collapse-header {
    box-sizing: border-box !important;
    height: 38px !important;
    min-height: 38px !important;
    padding: 0 !important;
    display: flex !important;
    align-items: center !important;
  }

  > .ant-collapse-item > .ant-collapse-header .ant-collapse-expand-icon {
    height: 38px !important;
    width: 40px;
    padding: 0 !important;
    margin-inline-start: 0 !important;
    color: var(--color-text-3) !important;
    display: flex !important;
    align-items: center;
    justify-content: center;
  }

  > .ant-collapse-item > .ant-collapse-header .ant-collapse-header-text {
    height: 38px !important;
    min-width: 0;
    display: flex !important;
    align-items: center !important;
    flex: 1 !important;
  }

  > .ant-collapse-item > .ant-collapse-content {
    border-top: 0.5px solid var(--color-border) !important;
  }
`

const ExpandIconContainer = styled.div<{ $isActive?: boolean }>`
  width: 18px;
  height: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--color-text-3);
  transition: transform 150ms;
  transform: ${({ $isActive }) => ($isActive ? 'rotate(90deg)' : 'rotate(0deg)')};
  flex-shrink: 0;

  svg {
    color: var(--color-text-3);
    stroke: var(--color-text-3);
  }
`

type ReceiptTone = 'success' | 'warning' | 'neutral'

const RECEIPT_VERDICT_TONE: Record<SearchReceiptVerdict, ReceiptTone> = {
  found: 'success',
  found_partial: 'warning',
  absent_complete: 'neutral',
  absent_not_proven: 'warning',
  incomplete: 'warning'
}

const SearchReceiptBannerContainer = styled.div<{ $tone: ReceiptTone }>`
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
  padding: 4px 8px;
  border-radius: 6px;
  font-size: 12px;
  line-height: 1.4;
  border: 1px solid
    ${({ $tone }) =>
      $tone === 'success'
        ? 'var(--color-primary)'
        : $tone === 'warning'
          ? 'var(--color-status-warning, #faad14)'
          : 'var(--color-border)'};
  color: var(--color-text-1);
`

const SearchReceiptChip = styled.span<{ $tone: ReceiptTone }>`
  font-weight: 600;
  color: ${({ $tone }) =>
    $tone === 'success'
      ? 'var(--color-primary)'
      : $tone === 'warning'
        ? 'var(--color-status-warning, #faad14)'
        : 'var(--color-text-2)'};
`

/**
 * 搜索回执 badge/banner（WPD / WFTS 产品侧消费）。
 * 语义红线：INCOMPLETE / absent_not_proven 只显示"未完成 / 可继续 / 可缩小"，
 * 绝不渲染成"没有找到"；ABSENT 只有完整覆盖才显示"已完整搜索、无匹配"。
 * 渲染 `data-search-receipt-*` DOM 锚点，供机械活测（MDLT）器械自检命中。
 */
function SearchReceiptBanner({ receipt }: { receipt: SearchReceipt }) {
  const { t } = useTranslation()
  const verdict = classifySearchReceipt(receipt)
  const tone = RECEIPT_VERDICT_TONE[verdict]
  const coverage = receipt.coverage
  const nextAction = receipt.next_action
  const scanIncomplete = isScanIncomplete(receipt)
  const messageText =
    typeof receipt.message === 'string' && receipt.message.length > 0 ? receipt.message : undefined
  const isPartial = coverage?.path_complete === false || coverage?.content_complete === false
  return (
    <SearchReceiptBannerContainer
      $tone={tone}
      data-search-receipt-detail="1"
      data-search-receipt-state={receipt.state}
      data-search-receipt-verdict={verdict}>
      <SearchReceiptChip $tone={tone}>{t(`message.tools.search.verdict.${verdict}`)}</SearchReceiptChip>
      {scanIncomplete && (
        <span data-search-receipt-scan-incomplete="1" title={t('message.tools.search.scanIncomplete')}>
          {t('message.tools.search.scanIncomplete')}
        </span>
      )}
      {isPartial && <span data-search-receipt-partial="1">{t('message.tools.search.coverage.partial')}</span>}
      {coverage?.stale && <span>{t('message.tools.search.coverage.stale')}</span>}
      {typeof coverage?.scanned === 'number' && (
        <span data-search-receipt-scanned={coverage.scanned}>
          {t('message.tools.search.coverage.scanned', { count: coverage.scanned })}
        </span>
      )}
      {typeof coverage?.candidates === 'number' && (
        <span data-search-receipt-candidates={coverage.candidates}>
          {t('message.tools.search.coverage.candidates', { count: coverage.candidates })}
        </span>
      )}
      {nextAction && (
        <span data-search-receipt-next-action={nextAction}>{t(`message.tools.search.nextAction.${nextAction}`)}</span>
      )}
      {receipt.resume != null && (
        <span data-search-receipt-resume="1">{t('message.tools.search.coverage.resumable')}</span>
      )}
      {messageText && (
        <span data-search-receipt-message="1" title={messageText}>
          {t('message.tools.search.message')}: {messageText}
        </span>
      )}
    </SearchReceiptBannerContainer>
  )
}

/**
 * 折叠态 header 上的紧凑回执徽标（label 恒渲染，展开区 banner 懒渲染）。
 * 语义同 banner：INCOMPLETE / absent_not_proven 显示"未完成"而非"没有找到"。
 */
function SearchReceiptBadge({ receipt }: { receipt: SearchReceipt }) {
  const { t } = useTranslation()
  const verdict = classifySearchReceipt(receipt)
  return (
    <SearchReceiptChip
      $tone={RECEIPT_VERDICT_TONE[verdict]}
      data-search-receipt="1"
      data-search-receipt-state={receipt.state}
      data-search-receipt-verdict={verdict}>
      {t(`message.tools.search.verdict.${verdict}`)}
    </SearchReceiptChip>
  )
}

// 统一的组件渲染入口
export function MessageAgentTools({ toolResponse }: { toolResponse: NormalToolResponse }) {
  const { arguments: args, response, tool, status, partialArguments } = toolResponse

  const pendingPermission = useAppSelector((state) =>
    selectPendingPermission(state.toolPermissions, toolResponse.toolCallId)
  )

  const parsedPartialArgs = useMemo(() => {
    if (!partialArguments) return undefined
    try {
      return parsePartialJson(partialArguments)
    } catch {
      return undefined
    }
  }, [partialArguments])

  // Navigate tool renders as a simple inline button, not a tool card
  if (tool?.name === 'mcp__assistant__navigate') {
    return <NavigateToolInline input={args ?? parsedPartialArgs} output={response} />
  }

  // AskUserQuestion uses a unified card for both pending and completed states
  if (tool?.name === AgentToolsType.AskUserQuestion) {
    const isLoading = status === 'streaming' || status === 'invoking'
    return (
      <StreamingContext value={isLoading}>
        <AskUserQuestionCard toolResponse={toolResponse} />
      </StreamingContext>
    )
  }

  // f23 E5b-3（2026-10-17，B1 路线）：核原生 question 工具（opencode 核工具名小写）
  // 同卡呈现——V7d 已修核字段 multiple 兼容（parse 归一）；kernel 模式（双出口按钮 +
  // string[][] 回答载荷）由卡内按 tool 名分流。修前落 UnknownToolRenderer（无交互）。
  if (tool?.name === 'question') {
    const isLoading = status === 'streaming' || status === 'invoking'
    return (
      <StreamingContext value={isLoading}>
        <AskUserQuestionCard toolResponse={toolResponse} />
      </StreamingContext>
    )
  }

  // TodoWrite tools are always shown in PinnedTodoPanel, never in message stream.
  // 用别名解析而非仅 PascalCase 精确匹配——核工具名为小写 `todowrite`，经
  // resolveAgentToolType 归一为 TodoWrite；否则会落到 renderTool(TodoWrite) 而该
  // 类型无专用渲染器（问题6 次生根因之一）。
  if (resolveAgentToolType(tool?.name) === AgentToolsType.TodoWrite) {
    return null
  }

  const effectiveStatus = getEffectiveStatus(status, !!pendingPermission)

  if (effectiveStatus === 'waiting') {
    return <ToolPermissionRequestCard toolResponse={toolResponse} />
  }

  const isLoading = effectiveStatus === 'streaming' || effectiveStatus === 'invoking'
  return (
    <ToolContent
      toolName={tool?.name}
      input={args ?? parsedPartialArgs}
      output={isLoading ? undefined : response}
      isStreaming={isLoading}
      status={effectiveStatus}
      hasError={status === 'error'}
    />
  )
}
