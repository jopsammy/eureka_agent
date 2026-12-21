import { ErrorBoundary } from '@renderer/components/ErrorBoundary'
import { useAppSelector } from '@renderer/store'
import type { ToolPermissionEntry } from '@renderer/store/toolPermissions'
import type { MCPToolResponseStatus } from '@renderer/types'
import type { Message, MessageBlock, ToolMessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { isToolPending } from '@renderer/utils/userConfirmation'
import { Collapse, type CollapseProps } from 'antd'
import { ChevronRight, Wrench } from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'
import React, { useEffect, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import { useToolApproval } from '../Tools/hooks/useToolApproval'
import { getEffectiveStatus, type ToolStatus } from '../Tools/MessageAgentTools/GenericTools'
import MessageTools from '../Tools/MessageTools'
import ToolApprovalActionsComponent from '../Tools/ToolApprovalActions'
import ToolHeader from '../Tools/ToolHeader'
import BlockErrorFallback from './BlockErrorFallback'
import MainTextBlock from './MainTextBlock'
import RepeatToolBlock from './RepeatToolBlock'
import ThinkingBlock from './ThinkingBlock'

// ============ Styled Components ============

const Container = styled.div`
  width: 100%;
  max-width: 100%;

  /* Only style the direct group collapse, not nested tool collapses */
  > .ant-collapse {
    background: transparent;
    border: none;
    width: 100%;

    > .ant-collapse-item {
      border: none !important;
      width: 100%;

      > .ant-collapse-header {
        box-sizing: border-box !important;
        height: 38px !important;
        min-height: 38px !important;
        padding: 0 !important;
        background: var(--color-background);
        border: 0.5px solid var(--color-border);
        border-radius: 10px !important;
        display: flex !important;
        align-items: center !important;

        .ant-collapse-expand-icon {
          width: 40px;
          height: 38px !important;
          padding: 0 !important;
          margin-inline-start: 0 !important;
          display: flex !important;
          align-items: center;
          justify-content: center;
        }

        .ant-collapse-header-text {
          height: 38px !important;
          min-width: 0;
          display: flex !important;
          align-items: center !important;
          flex: 1 !important;
        }
      }

      &.tool-group-waiting-approval > .ant-collapse-header {
        padding: 0 !important;
      }

      > .ant-collapse-content {
        border: none;
        background: transparent;
        width: 100%;

        > .ant-collapse-content-box {
          padding: 10px 0 0 0 !important;
          display: flex;
          flex-direction: column;
          gap: 4px;
          width: 100%;
        }
      }
    }
  }
`

const GroupHeader = styled.div`
  display: flex;
  align-items: center;
  height: 38px;
  width: 100%;
  font-size: 13px;
  font-weight: 500;

  .tool-icon {
    color: var(--color-text-2);
    width: 34px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }

  .tool-count {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    color: var(--color-text-1);
  }
`

const HeaderSeparator = styled.span`
  width: 1px;
  height: 12px;
  background-color: var(--color-border-soft);
`

const ScrollableToolList = styled.div<{ $allCompleted: boolean; $hasWaiting: boolean }>`
  // S3a 修复（2026-08-14）：等待人类裁决（EC-7 / governance_question / 权限请示）时
  // 解除 max-height 与滚动——被问的卡片必须完整、无滚动条遮挡地展示（干净清晰）。
  // 仅全部完成后恢复折叠（此时内部为已完成的块，允许滚动容器收起）。
  max-height: ${(props) => (props.$allCompleted || props.$hasWaiting ? 'none' : '300px')};
  overflow-y: ${(props) => (props.$allCompleted || props.$hasWaiting ? 'visible' : 'auto')};
  display: flex;
  flex-direction: column;
  gap: 10px;
  width: 100%;
`

const ToolItem = styled.div<{ $isCompleted: boolean }>`
  opacity: ${(props) => (props.$isCompleted ? 0.7 : 1)};
  transition: opacity 0.2s;
  width: 100%;

  .message-thought-container {
    margin-bottom: 0;
  }
`

const AnimatedHeaderWrapper = styled(motion.div)`
  display: block;
  width: 100%;
`

const HeaderWithActions = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  justify-content: space-between;
`

const ExpandIcon = styled(ChevronRight)<{ $isActive?: boolean }>`
  transition: transform 0.2s;
  transform: ${({ $isActive }) => ($isActive ? 'rotate(90deg)' : 'rotate(0deg)')};
`

// ============ Types & Helpers ============

interface Props {
  blocks: MessageBlock[]
  role?: Message['role']
}

function isCompletedStatus(status: MCPToolResponseStatus | undefined): boolean {
  return status === 'done' || status === 'error' || status === 'cancelled'
}

function isCompletedBlockStatus(status: MessageBlockStatus): boolean {
  return (
    status === MessageBlockStatus.SUCCESS || status === MessageBlockStatus.ERROR || status === MessageBlockStatus.PAUSED
  )
}

function isCompletedToolBlock(block: ToolMessageBlock): boolean {
  const responseStatus = block.metadata?.rawMcpToolResponse?.status

  if (responseStatus) {
    return isCompletedStatus(responseStatus)
  }

  return isCompletedBlockStatus(block.status)
}

export type RepeatToolRun =
  | { kind: 'repeat'; toolName: string; blocks: ToolMessageBlock[] }
  | { kind: 'single'; block: MessageBlock }

export function getToolBlockName(block: ToolMessageBlock): string {
  return block.toolName || block.metadata?.rawMcpToolResponse?.tool?.name || 'Tool'
}

/**
 * 纯同名工具组判定（2026-12-02 item 3）：
 * 组内**全部**是 TOOL 块、数量 ≥2、且工具名完全一致 → 返回该工具名；
 * 否则 null（保持既有「N 个工具调用」聚合头）。thinking/main_text/委派块出现即不成立。
 */
export function getPureRepeatToolName(blocks: MessageBlock[]): string | null {
  if (blocks.length < 2) return null
  const toolBlocks: ToolMessageBlock[] = []
  for (const block of blocks) {
    if (block.type !== MessageBlockType.TOOL) return null
    toolBlocks.push(block as ToolMessageBlock)
  }
  const name = getToolBlockName(toolBlocks[0])
  return toolBlocks.every((block) => getToolBlockName(block) === name) ? name : null
}

/**
 * 相邻同名 TOOL run 归并（人类 2026-12-02 裁决「工具折叠按工具名」）。
 * - 仅合并「连续、同名、已完成」的 TOOL 块；thinking / main_text / 其它非 TOOL 块即断开 run。
 * - 未完成的 TOOL 块不并入 run（流式期保持逐条现状），并断开前后 run。
 * - run 长度 = 1 时回落为 single（沿用既有逐条渲染）；≥ 2 时输出 repeat 组。
 * - 单次遍历，保持原始顺序。
 */
export function groupRepeatToolRuns(blocks: MessageBlock[]): RepeatToolRun[] {
  const result: RepeatToolRun[] = []
  let run: ToolMessageBlock[] = []
  let runName: string | null = null

  const flush = () => {
    if (run.length === 0) return
    if (run.length === 1) {
      result.push({ kind: 'single', block: run[0] })
    } else {
      result.push({ kind: 'repeat', toolName: runName as string, blocks: run })
    }
    run = []
    runName = null
  }

  for (const block of blocks) {
    if (block.type !== MessageBlockType.TOOL) {
      flush()
      result.push({ kind: 'single', block })
      continue
    }

    const toolBlock = block as ToolMessageBlock
    if (!isCompletedToolBlock(toolBlock)) {
      flush()
      result.push({ kind: 'single', block: toolBlock })
      continue
    }

    const name = getToolBlockName(toolBlock)
    if (run.length > 0 && name !== runName) {
      flush()
    }
    if (run.length === 0) {
      runName = name
    }
    run.push(toolBlock)
  }

  flush()
  return result
}

// Calculate actual waiting state for a block (not depending on hooks)
function getBlockIsWaiting(block: ToolMessageBlock, agentPermissions: Record<string, ToolPermissionEntry>): boolean {
  const toolResponse = block.metadata?.rawMcpToolResponse
  if (!toolResponse || toolResponse.status !== 'pending') return false

  const tool = toolResponse.tool
  // S4.5 T8（2026-09-01）：AskUserQuestion 的 ask_/gq_ 前缀展开特判已移除——
  // 两前缀的合成 tool-call 生产者（renderAskCard/renderGovernanceQuestionCard）已废除，
  // 治理/权限请示卡改经 U6 question_card（渲染层 U6QuestionCard，非 tool block）；
  // 真实工具卡回落通用等待判定（MCP 队列 / toolPermissions 登记）。
  if (tool?.type === 'mcp') {
    // MCP tools: check the global confirmation queue
    return isToolPending(toolResponse.id)
  } else {
    // Agent tools: check Redux store for pending permission
    const permission = Object.values(agentPermissions).find((p) => p.toolCallId === toolResponse.toolCallId)
    return permission?.status === 'pending'
  }
}

// Get effective UI status for a block
function getBlockEffectiveStatus(
  block: ToolMessageBlock,
  agentPermissions: Record<string, ToolPermissionEntry>
): ToolStatus {
  const toolResponse = block.metadata?.rawMcpToolResponse
  const isWaiting = getBlockIsWaiting(block, agentPermissions)
  return getEffectiveStatus(toolResponse?.status, isWaiting)
}

// Animation variants for smooth header transitions
const headerVariants = {
  enter: { x: 20, opacity: 0 },
  center: { x: 0, opacity: 1, transition: { duration: 0.2, ease: 'easeOut' as const } },
  exit: { x: -20, opacity: 0, transition: { duration: 0.15 } }
}

// ============ Sub-Components ============

// Component for rendering a block with approval actions
interface WaitingToolHeaderProps {
  block: ToolMessageBlock
}

const WaitingToolHeader = React.memo(({ block }: WaitingToolHeaderProps) => {
  const approval = useToolApproval(block)
  const toolResponse = block.metadata?.rawMcpToolResponse
  const effectiveStatus = getEffectiveStatus(toolResponse?.status, approval.isWaiting)

  return (
    <HeaderWithActions>
      <ToolHeader block={block} variant="collapse-label" status={effectiveStatus} />
      {(approval.isWaiting || approval.isExecuting) && <ToolApprovalActionsComponent {...approval} compact />}
    </HeaderWithActions>
  )
})
WaitingToolHeader.displayName = 'WaitingToolHeader'

interface GroupHeaderContentProps {
  blocks: MessageBlock[]
  allCompleted: boolean
}

const GroupHeaderContent = React.memo(({ blocks, allCompleted }: GroupHeaderContentProps) => {
  const { t } = useTranslation()
  const agentPermissions = useAppSelector((state) => state.toolPermissions.requests)
  const toolBlocks = blocks.filter((block): block is ToolMessageBlock => block.type === MessageBlockType.TOOL)
  const thinkingBlockCount = blocks.filter((block) => block.type === MessageBlockType.THINKING).length
  const messageBlockCount = blocks.filter((block) => block.type === MessageBlockType.MAIN_TEXT).length
  const groupHeaderParts = [
    toolBlocks.length > 0 ? t('message.tools.groupHeader', { count: toolBlocks.length }) : null,
    thinkingBlockCount > 0 ? t('message.tools.groupHeaderThinking', { count: thinkingBlockCount }) : null,
    messageBlockCount > 0 ? t('message.tools.groupHeaderMessages', { count: messageBlockCount }) : null
  ].filter(Boolean)
  const groupHeader = (
    <>
      {groupHeaderParts.map((part, index) => (
        <React.Fragment key={part}>
          {index > 0 && <HeaderSeparator />}
          <span>{part}</span>
        </React.Fragment>
      ))}
    </>
  )
  // item 3（2026-12-02）：纯同名工具组直接把折叠头显示为「工具名 ×N」，
  // 与用户要求一致；混合组仍用既有聚合文案。
  const pureRepeatName = getPureRepeatToolName(blocks)
  const repeatHeader = pureRepeatName ? (
    <ToolHeader
      toolName={pureRepeatName}
      variant="collapse-label"
      showStatus={false}
      stats={t('message.tools.repeatCount', { count: toolBlocks.length })}
    />
  ) : null

  if (allCompleted) {
    return (
      <GroupHeader>
        {repeatHeader ?? (
          <>
            <Wrench size={14} className="tool-icon" />
            <span className="tool-count">{groupHeader}</span>
          </>
        )}
      </GroupHeader>
    )
  }

  // Find blocks actually waiting for approval (using effective status)
  const waitingBlocks = toolBlocks.filter((block) => getBlockEffectiveStatus(block, agentPermissions) === 'waiting')

  // Prioritize showing waiting blocks that need approval
  const lastWaitingBlock = waitingBlocks[waitingBlocks.length - 1]
  if (lastWaitingBlock) {
    return (
      <AnimatePresence mode="wait">
        <AnimatedHeaderWrapper
          key={lastWaitingBlock.id}
          variants={headerVariants}
          initial="enter"
          animate="center"
          exit="exit">
          <WaitingToolHeader block={lastWaitingBlock} />
        </AnimatedHeaderWrapper>
      </AnimatePresence>
    )
  }

  // Find running blocks (invoking or streaming)
  const runningBlocks = toolBlocks.filter((block) => {
    const status = getBlockEffectiveStatus(block, agentPermissions)
    return status === 'invoking' || status === 'streaming'
  })

  // Get the last running block (most recent) and render with animation
  const lastRunningBlock = runningBlocks[runningBlocks.length - 1]
  if (lastRunningBlock) {
    return (
      <AnimatePresence mode="wait">
        <AnimatedHeaderWrapper
          key={lastRunningBlock.id}
          variants={headerVariants}
          initial="enter"
          animate="center"
          exit="exit">
          <ToolHeader block={lastRunningBlock} variant="collapse-label" />
        </AnimatedHeaderWrapper>
      </AnimatePresence>
    )
  }

  // Fallback
  return (
    <GroupHeader>
      {repeatHeader ?? (
        <>
          <Wrench size={14} className="tool-icon" />
          <span className="tool-count">{groupHeader}</span>
        </>
      )}
    </GroupHeader>
  )
})
GroupHeaderContent.displayName = 'GroupHeaderContent'

// Component for tool list content with auto-scroll
interface ToolListContentProps {
  blocks: MessageBlock[]
  allCompleted: boolean
  hasWaiting: boolean
  role: Message['role']
  scrollRef: React.RefObject<HTMLDivElement | null>
}

const ToolListContent = React.memo(({ blocks, allCompleted, hasWaiting, role, scrollRef }: ToolListContentProps) => {
  const runs = useMemo<RepeatToolRun[]>(() => {
    // item 3（2026-12-02）：纯同名工具组的外层折叠头已显示「工具名 ×N」，
    // 内层不再套 RepeatToolBlock（否则出现重复组头）；展开后直接逐条渲染。
    if (getPureRepeatToolName(blocks)) {
      return blocks.map((block) => ({ kind: 'single' as const, block }))
    }
    return groupRepeatToolRuns(blocks)
  }, [blocks])

  return (
    <ScrollableToolList ref={scrollRef} $allCompleted={allCompleted} $hasWaiting={hasWaiting}>
      {runs.map((run) => {
        if (run.kind === 'repeat') {
          return (
            <RepeatToolBlock key={`${run.toolName}-${run.blocks[0].id}`} toolName={run.toolName} blocks={run.blocks} />
          )
        }

        const block = run.block

        if (block.type === MessageBlockType.THINKING) {
          return (
            <ToolItem key={block.id} data-block-id={block.id} $isCompleted>
              <ErrorBoundary fallbackComponent={BlockErrorFallback}>
                <ThinkingBlock block={block} />
              </ErrorBoundary>
            </ToolItem>
          )
        }

        if (block.type === MessageBlockType.MAIN_TEXT) {
          const citationBlockId = block.citationReferences?.[0]?.citationBlockId

          return (
            <ToolItem key={block.id} data-block-id={block.id} $isCompleted>
              <ErrorBoundary fallbackComponent={BlockErrorFallback}>
                <MainTextBlock block={block} citationBlockId={citationBlockId} role={role} />
              </ErrorBoundary>
            </ToolItem>
          )
        }

        // f8 收口（2026-09-14，人类裁定 1）：原 SUBAGENT 渲染分支已删除——生产不可达
        // （groupCompletedExecutionBlocks 按块类型排除委派，委派恒走 index.tsx 顶层路径），
        // 属死码。委派的显式呈现由顶层路径 + DelegationGroup 承载，不在本折叠组内处理。
        if (block.type !== MessageBlockType.TOOL) {
          return null
        }

        return (
          <ToolItem key={block.id} data-block-id={block.id} $isCompleted={isCompletedToolBlock(block)}>
            <ErrorBoundary fallbackComponent={BlockErrorFallback}>
              <MessageTools block={block} />
            </ErrorBoundary>
          </ToolItem>
        )
      })}
    </ScrollableToolList>
  )
})
ToolListContent.displayName = 'ToolListContent'

// ============ Main Component ============

const ToolBlockGroup: React.FC<Props> = ({ blocks, role = 'assistant' }) => {
  const [activeKey, setActiveKey] = useState<string[]>([])
  const scrollRef = useRef<HTMLDivElement>(null)
  const wasAllCompletedRef = useRef(false)
  const agentPermissions = useAppSelector((state) => state.toolPermissions.requests)
  const toolBlocks = useMemo(
    () => blocks.filter((block): block is ToolMessageBlock => block.type === MessageBlockType.TOOL),
    [blocks]
  )

  const allCompleted = useMemo(() => {
    return toolBlocks.length > 0 && toolBlocks.every(isCompletedToolBlock)
  }, [toolBlocks])

  const currentRunningBlock = useMemo(() => {
    return toolBlocks.find((block) => !isCompletedToolBlock(block))
  }, [toolBlocks])

  const hasWaitingTool = useMemo(() => {
    return toolBlocks.some((block) => getBlockEffectiveStatus(block, agentPermissions) === 'waiting')
  }, [toolBlocks, agentPermissions])

  // f23 E5b-3（2026-10-17）：pending 核原生 question（inline 卡，无 toolPermissions 登记）
  // 视作等待人类输入——与 waiting 同用下方自动展开机制（复用 L434-438/L411-413）。
  // 不改变块级 waiting 判定（getBlockEffectiveStatus 不动——避免误触发 approval 头渲染，
  // question 卡自身承载交互）。
  const hasPendingKernelQuestion = useMemo(() => {
    return toolBlocks.some((block) => {
      const toolResponse = block.metadata?.rawMcpToolResponse
      return toolResponse?.tool?.name === 'question' && toolResponse?.status === 'pending'
    })
  }, [toolBlocks])

  const shouldAutoExpand = hasWaitingTool || hasPendingKernelQuestion

  useEffect(() => {
    if (activeKey.includes('tool-group') && currentRunningBlock && scrollRef.current) {
      const element = scrollRef.current.querySelector(`[data-block-id="${currentRunningBlock.id}"]`)
      element?.scrollIntoView?.({ behavior: 'smooth', block: 'center' })
    }
  }, [activeKey, currentRunningBlock])

  useEffect(() => {
    if (allCompleted && !wasAllCompletedRef.current) {
      setActiveKey([])
    }

    wasAllCompletedRef.current = allCompleted
  }, [allCompleted])

  // S3a 修复（2026-08-14）：等待人类裁决（EC-7 / governance_question / 权限请示）时
  // 强制展开工具组——被问的卡片不能被折叠，必须完整清晰可见；完成后由上方
  // allCompleted 逻辑折叠回收。allCompleted 分支优先级更高：若等待与完成共存
  // （新请示出现在已完成的旧块之后），hasWaiting 仍保证展开。
  // f23 E5b-3：pending 核原生 question（shouldAutoExpand 并入）同用本机制。
  useEffect(() => {
    if (shouldAutoExpand) {
      setActiveKey((prev) => (prev.includes('tool-group') ? prev : ['tool-group']))
    }
  }, [shouldAutoExpand])

  const handleChange = (keys: string | string[]) => {
    const keyArray = Array.isArray(keys) ? keys : [keys]
    setActiveKey(keyArray)
  }

  const items: CollapseProps['items'] = useMemo(() => {
    return [
      {
        key: 'tool-group',
        className: shouldAutoExpand ? 'tool-group-waiting-approval' : undefined,
        label: <GroupHeaderContent blocks={blocks} allCompleted={allCompleted} />,
        children: (
          <ToolListContent
            blocks={blocks}
            allCompleted={allCompleted}
            hasWaiting={shouldAutoExpand}
            role={role}
            scrollRef={scrollRef}
          />
        )
      }
    ]
  }, [blocks, allCompleted, shouldAutoExpand, role])

  return (
    <Container>
      <Collapse
        ghost
        size="small"
        expandIconPosition="end"
        activeKey={activeKey}
        onChange={handleChange}
        items={items}
        expandIcon={({ isActive }) => (
          <ExpandIcon $isActive={isActive} size={18} color="var(--color-text-3)" strokeWidth={1.5} />
        )}
      />
    </Container>
  )
}

export default React.memo(ToolBlockGroup)
