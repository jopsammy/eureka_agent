import { loggerService } from '@logger'
import { ErrorBoundary } from '@renderer/components/ErrorBoundary'
import type { RootState } from '@renderer/store'
import { messageBlocksSelectors } from '@renderer/store/messageBlock'
import type {
  ImageMessageBlock,
  Message,
  MessageBlock,
  SubagentMessageBlock,
  ThinkingMessageBlock,
  ToolMessageBlock
} from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { isMainTextBlock, isMessageProcessing, isToolBlock, isVideoBlock } from '@renderer/utils/messageUtils/is'
import { AnimatePresence, motion, type Variants } from 'motion/react'
import React, { useMemo } from 'react'
import { useSelector } from 'react-redux'
import styled from 'styled-components'

import BlockErrorFallback from './BlockErrorFallback'
import CitationBlock from './CitationBlock'
import CompactBlock from './CompactBlock'
import DelegationGroup from './DelegationGroup'
import ErrorBlock from './ErrorBlock'
import FileBlock from './FileBlock'
import ImageBlock from './ImageBlock'
import MainTextBlock from './MainTextBlock'
import PlaceholderBlock from './PlaceholderBlock'
import SubagentBlock from './SubagentBlock'
import ThinkingBlock from './ThinkingBlock'
import ToolBlock from './ToolBlock'
import ToolBlockGroup from './ToolBlockGroup'
import TranslationBlock from './TranslationBlock'
import VideoBlock from './VideoBlock'

const logger = loggerService.withContext('MessageBlockRenderer')

interface AnimatedBlockWrapperProps {
  children: React.ReactNode
  enableAnimation: boolean
}

const blockWrapperVariants: Variants = {
  visible: {
    opacity: 1,
    x: 0,
    transition: { duration: 0.3, type: 'spring', bounce: 0 }
  },
  hidden: {
    opacity: 0,
    x: 10
  },
  static: {
    opacity: 1,
    x: 0,
    transition: { duration: 0 }
  }
}

const AnimatedBlockWrapper: React.FC<AnimatedBlockWrapperProps> = ({ children, enableAnimation }) => {
  return (
    <motion.div
      className="block-wrapper"
      variants={blockWrapperVariants}
      initial={enableAnimation ? 'hidden' : 'static'}
      animate={enableAnimation ? 'visible' : 'static'}>
      <ErrorBoundary fallbackComponent={BlockErrorFallback}>{children}</ErrorBoundary>
    </motion.div>
  )
}

interface Props {
  blocks: string[] // 可以接收块ID数组或MessageBlock数组
  messageStatus?: Message['status']
  message: Message
}

const isCompletedToolBlock = (block: MessageBlock): boolean => {
  if (!isToolBlock(block)) {
    return false
  }

  const status = block.metadata?.rawMcpToolResponse?.status
  if (status) {
    return status === 'done' || status === 'error' || status === 'cancelled'
  }

  return (
    block.status === MessageBlockStatus.SUCCESS ||
    block.status === MessageBlockStatus.ERROR ||
    block.status === MessageBlockStatus.PAUSED
  )
}

const isExecutionDetailBlock = (block: MessageBlock): block is ThinkingMessageBlock | ToolMessageBlock => {
  return block.type === MessageBlockType.THINKING || block.type === MessageBlockType.TOOL
}

// 规则 1（f8 T1，2026-09-14）：委派块类型——执行折叠组**永不收纳**委派（判据按块类型，非块顺序）。
const isDelegationBlock = (block: MessageBlock): boolean => block.type === MessageBlockType.SUBAGENT

// 规则 3（f8 T3，2026-09-14）：委派块类型守卫 + 委派组元素。
// 委派组 = 「同一归属（parentDelegationId）的一组委派」的统一承载单元；分组只依赖归属键，
// 不依赖块位置/顺序（I1）。
const isSubagentBlock = (block: MessageBlock): block is SubagentMessageBlock =>
  block.type === MessageBlockType.SUBAGENT

export interface DelegationGroupElement {
  kind: 'delegation-group'
  /** 归属键（≡ parentDelegationId）：顶层委派为 null */
  parentDelegationId: string | null
  /** 同一归属的委派块，顺序 = 块首次出现顺序 */
  delegations: SubagentMessageBlock[]
}

export type GroupedBlockElement = MessageBlock[] | MessageBlock | DelegationGroupElement

const isDelegationGroupElement = (element: GroupedBlockElement): element is DelegationGroupElement =>
  !Array.isArray(element) && (element as { kind?: string }).kind === 'delegation-group'

const hasOutputAfterLastExecutionDetail = (blocks: MessageBlock[]): boolean => {
  const lastExecutionIndex = blocks.findLastIndex(isExecutionDetailBlock)

  if (lastExecutionIndex === -1) {
    return false
  }

  return blocks.slice(lastExecutionIndex + 1).some((block) => isMainTextBlock(block) && block.content.trim().length > 0)
}

const shouldCollapseExecutionDetails = (blocks: MessageBlock[], allowCollapseExecutionDetails: boolean): boolean => {
  if (!allowCollapseExecutionDetails) {
    return false
  }

  const toolBlocks = blocks.filter(isToolBlock)
  const hasExecutionDetails = blocks.some(isExecutionDetailBlock)
  const allToolBlocksCompleted = toolBlocks.length > 0 && toolBlocks.every(isCompletedToolBlock)
  const hasOutputAfter = hasOutputAfterLastExecutionDetail(blocks)

  const result = hasExecutionDetails && allToolBlocksCompleted && hasOutputAfter

  return result
}

// 导出供渲染层分组红锚测试直接喂块序列（非行为改动，仅测试缝）
export const groupCompletedExecutionBlocks = (
  blocks: MessageBlock[],
  allowCollapseExecutionDetails: boolean
): (MessageBlock[] | MessageBlock)[] => {
  if (!shouldCollapseExecutionDetails(blocks, allowCollapseExecutionDetails)) {
    return blocks
  }

  const firstExecutionIndex = blocks.findIndex(isExecutionDetailBlock)
  const lastExecutionIndex = blocks.findLastIndex(isExecutionDetailBlock)

  if (firstExecutionIndex === -1 || lastExecutionIndex === -1) {
    return blocks
  }

  // 规则 1（f8 T1，2026-09-14）：折叠判据由「块顺序」改为「块类型」——执行折叠组只
  // 收纳工具/思考等执行细节，**永不收纳委派（SUBAGENT）块**。治理委派（S2-b）必须在
  // 主线消息流中显式呈现、首屏顶层可见（spec §验收 A-①；红线 1「主线消息流中看不到
  // 任何委派标记」），而折叠组默认收起（ToolBlockGroup 的 activeKey 初值为 []）会把
  // 委派框吞掉。故在折叠区间内**按 SUBAGENT 切分**：委派块恒为顶层元素、保持原始
  // 顺序，由本组件以顶层路径渲染（见下方 case SUBAGENT → SubagentBlock）；
  // 归属只由类型决定 ⇒ 尾随/中间/交叉排列一律不随顺序变化（f8 §四 I1）。
  const out: (MessageBlock[] | MessageBlock)[] = [...blocks.slice(0, firstExecutionIndex)]
  let foldRun: MessageBlock[] = []
  const flushFoldRun = () => {
    if (foldRun.length > 0) {
      out.push(foldRun)
      foldRun = []
    }
  }
  for (let i = firstExecutionIndex; i <= lastExecutionIndex; i++) {
    const block = blocks[i]
    if (isDelegationBlock(block)) {
      flushFoldRun()
      out.push(block) // 委派块永不进折叠组
    } else {
      foldRun.push(block)
    }
  }
  flushFoldRun()
  out.push(...blocks.slice(lastExecutionIndex + 1))

  return out
}

// 规则 3（f8 T3，2026-09-14）：委派组——按**归属**把同一宿主消息内的委派块聚合成组。
// 分组键 = `parentSessionId ?? null`（≡ parentDelegationId；顶层委派为 null），**不依赖块位置**：
// 无论委派块处于尾随/中间/交叉位置，同一归属的成员必落同一组（I1 顺序无关在呈现层的延续）。
// 成员 ≥2 才建组：单个委派的退化组无信息增量（本就占 1 行，不违背 I3）。
// 同一归属键的成员由**首个出现位置**的组元素统一代表，其余成员从主线移除（不重复出现）。
// F21 R13-C（2026-10-11，变更档 20261011_模块8_R13C_委派双渲染.md §1.3 次因）：按 **block id**
// 去重——同一消息 blocks 数组对同一块 id 的重复引用（重放/脏数据残留；现场实证 [SUB,SUB] 相邻）
// 只收一份，防「单委派被渲染为两条 + data-delegation-total=2 假计数」。不同 id 的同 ref 多次
// 委派（既有语义）不受影响。
export const groupDelegations = (elements: (MessageBlock[] | MessageBlock)[]): GroupedBlockElement[] => {
  const groups = new Map<string | null, SubagentMessageBlock[]>()
  for (const element of elements) {
    if (Array.isArray(element) || !isSubagentBlock(element)) continue
    const key = element.parentSessionId ?? null
    const bucket = groups.get(key)
    if (bucket) {
      if (!bucket.some((existing) => existing.id === element.id)) {
        bucket.push(element)
      }
    } else {
      groups.set(key, [element])
    }
  }

  const emittedKeys = new Set<string | null>()
  const out: GroupedBlockElement[] = []
  for (const element of elements) {
    if (!Array.isArray(element) && isSubagentBlock(element)) {
      const key = element.parentSessionId ?? null
      if (emittedKeys.has(key)) continue // 已由该归属的组元素统一代表
      emittedKeys.add(key)
      const bucket = groups.get(key) ?? [element]
      out.push(bucket.length >= 2 ? { kind: 'delegation-group', parentDelegationId: key, delegations: bucket } : element)
      continue
    }
    out.push(element)
  }
  return out
}

const groupSimilarBlocks = (
  blocks: MessageBlock[],
  allowCollapseExecutionDetails: boolean
): GroupedBlockElement[] => {
  const executionGroupedBlocks = groupCompletedExecutionBlocks(blocks, allowCollapseExecutionDetails)
  // 规则 3（f8 T3）：在执行折叠分组之后追加「委派按归属聚组」一层——两层判据正交
  // （执行层按块类型、委派层按归属键），互不干扰。
  const delegationGroupedBlocks = groupDelegations(executionGroupedBlocks)

  return delegationGroupedBlocks.reduce((acc: GroupedBlockElement[], currentBlock) => {
    if (Array.isArray(currentBlock)) {
      acc.push(currentBlock)
      return acc
    }

    if (isDelegationGroupElement(currentBlock)) {
      acc.push(currentBlock)
      return acc
    }

    if (currentBlock.type === MessageBlockType.IMAGE) {
      // 对于IMAGE类型，按连续分组
      const prevGroup = acc[acc.length - 1]
      if (Array.isArray(prevGroup) && prevGroup[0].type === MessageBlockType.IMAGE) {
        prevGroup.push(currentBlock)
      } else {
        acc.push([currentBlock])
      }
    } else if (currentBlock.type === MessageBlockType.VIDEO) {
      // 对于VIDEO类型，按相同filePath分组
      if (!isVideoBlock(currentBlock)) {
        logger.warn('Block type is VIDEO but failed type guard check', currentBlock)
        acc.push(currentBlock)
        return acc
      }
      const videoBlock = currentBlock
      const existingGroup = acc.find(
        (group) =>
          Array.isArray(group) &&
          group[0].type === MessageBlockType.VIDEO &&
          isVideoBlock(group[0]) &&
          group[0].filePath === videoBlock.filePath
      ) as MessageBlock[] | undefined

      if (existingGroup) {
        existingGroup.push(currentBlock)
      } else {
        acc.push([currentBlock])
      }
    } else if (currentBlock.type === MessageBlockType.TOOL) {
      // 对于TOOL类型，按连续分组
      const prevGroup = acc[acc.length - 1]
      if (Array.isArray(prevGroup) && prevGroup[0].type === MessageBlockType.TOOL) {
        prevGroup.push(currentBlock)
      } else {
        acc.push([currentBlock])
      }
    } else {
      acc.push(currentBlock)
    }
    return acc
  }, [])
}

// F17 R7-B3-ABL：AnimatePresence 消融直通替身（仅当 window.__b3_ablate_presence===1 时启用）。
// 带命中计数（window.__b3_abl_hit_presence）供器械自检：证明消融路径确实被渲染（非静默未生效）。
const B3PresencePassThrough: React.FC<{ children?: React.ReactNode }> = ({ children }) => {
  ;(globalThis as { __b3_abl_hit_presence?: number }).__b3_abl_hit_presence =
    ((globalThis as { __b3_abl_hit_presence?: number }).__b3_abl_hit_presence ?? 0) + 1
  return <>{children}</>
}

const MessageBlockRenderer: React.FC<Props> = ({ blocks, message }) => {
  // 始终调用useSelector，避免条件调用Hook
  // F17 R6-St2 a1（2026-10-07）：订阅窄化落为产品修复态——equality 只比较「本消息 blocks ids」
  // 的逐 id 恒等（别的块变化不触发本实例；本消息块内容/到达变化照常触发）。
  // 消融开关（仅测量用）：window.__st2_ablate_a1 === true ⇒ undefined = 旧默认引用比较。
  const blockEntities = useSelector(
    (state: RootState) => messageBlocksSelectors.selectEntities(state),
    (globalThis as { __st2_ablate_a1?: boolean }).__st2_ablate_a1 === true
      ? undefined
      : (a: any, b: any) => (blocks as string[]).every((id) => a[id] === b[id])
  )
  // 根据blocks类型处理渲染数据
  const renderedBlocks = blocks.map((blockId) => blockEntities[blockId]).filter(Boolean)
  // Check if message is still processing
  const isProcessing = isMessageProcessing(message)
  const allowCollapseExecutionDetails = !(message.role === 'assistant' && isProcessing)
  const groupedBlocks = useMemo(
    () => groupSimilarBlocks(renderedBlocks, allowCollapseExecutionDetails),
    [renderedBlocks, allowCollapseExecutionDetails]
  )

  // F17 R7-B3-ABL（2026-10-09）：波普尔消融开关（仅测量用，默认关、零行为变更、可回退）。
  // window.__b3_ablate_presence === 1 ⇒ 目标 AnimatePresence 退化为直通（<>{children}</>）：
  // 其 PresenceChild 向 motion 消费者提供的 context 每渲染换身份；直通后子树读取 motion 模块级
  // 默认 context（身份稳定），用于判定「放大器 vs 触发源」。undefined（默认）⇒ 与改前逐字一致。
  const __b3AblatePresence = (globalThis as { __b3_ablate_presence?: number }).__b3_ablate_presence === 1
  const Presence: typeof AnimatePresence = __b3AblatePresence
    ? (B3PresencePassThrough as unknown as typeof AnimatePresence)
    : AnimatePresence

  return (
    <Presence mode="sync">
      {groupedBlocks.map((block) => {
        // 规则 3（f8 T3）：委派组——同一归属的多个委派收成一个组元素（计数 + 收起/展开 + 下钻/递归）。
        // 组 key 以归属键为锚，成员增减不重挂组件（保住组内展开态与运行态动画）。
        if (isDelegationGroupElement(block)) {
          return (
            <AnimatedBlockWrapper
              key={`delegation-group-${block.parentDelegationId ?? 'root'}`}
              enableAnimation={message.status.includes('ing')}>
              <DelegationGroup delegations={block.delegations} parentDelegationId={block.parentDelegationId} />
            </AnimatedBlockWrapper>
          )
        }

        if (Array.isArray(block)) {
          const groupKey = block.map((b) => b.id).join('-')

          if (block.some(isExecutionDetailBlock)) {
            if (block.length === 1 && isToolBlock(block[0])) {
              return (
                <AnimatedBlockWrapper key={groupKey} enableAnimation={message.status.includes('ing')}>
                  <ToolBlock key={block[0].id} block={block[0]} />
                </AnimatedBlockWrapper>
              )
            }

            return (
              <AnimatedBlockWrapper
                key={`execution-group-${groupKey}`}
                enableAnimation={message.status.includes('ing')}>
                <ToolBlockGroup blocks={block} role={message.role} />
              </AnimatedBlockWrapper>
            )
          }

          if (block[0].type === MessageBlockType.IMAGE) {
            if (block.length === 1) {
              return (
                <AnimatedBlockWrapper key={groupKey} enableAnimation={message.status.includes('ing')}>
                  <ImageBlock key={block[0].id} block={block[0]} isSingle={true} />
                </AnimatedBlockWrapper>
              )
            }
            // 多张图片使用 ImageBlockGroup 包装
            return (
              <AnimatedBlockWrapper key={groupKey} enableAnimation={message.status.includes('ing')}>
                <ImageBlockGroup count={block.length}>
                  {block.map((imageBlock) => (
                    <ImageBlock key={imageBlock.id} block={imageBlock as ImageMessageBlock} isSingle={false} />
                  ))}
                </ImageBlockGroup>
              </AnimatedBlockWrapper>
            )
          } else if (block[0].type === MessageBlockType.VIDEO) {
            // 对于相同路径的video，只渲染第一个
            if (!isVideoBlock(block[0])) {
              logger.warn('Expected video block but got different type', block[0])
              return null
            }
            const firstVideoBlock = block[0]
            return (
              <AnimatedBlockWrapper key={groupKey} enableAnimation={message.status.includes('ing')}>
                <VideoBlock key={firstVideoBlock.id} block={firstVideoBlock} />
              </AnimatedBlockWrapper>
            )
          } else if (block[0].type === MessageBlockType.TOOL) {
            // 对于连续的TOOL，使用分组显示
            if (block.length === 1) {
              // 单个工具调用，直接渲染
              if (!isToolBlock(block[0])) {
                logger.warn('Expected tool block but got different type', block[0])
                return null
              }
              return (
                <AnimatedBlockWrapper key={groupKey} enableAnimation={message.status.includes('ing')}>
                  <ToolBlock key={block[0].id} block={block[0]} />
                </AnimatedBlockWrapper>
              )
            }
            // 多个工具调用，使用分组组件
            const toolBlocks = block.filter(isToolBlock)
            // Use first block ID as stable key to prevent remounting when new blocks are added
            const stableGroupKey = `tool-group-${toolBlocks[0].id}`
            return (
              <AnimatedBlockWrapper key={stableGroupKey} enableAnimation={message.status.includes('ing')}>
                <ToolBlockGroup blocks={toolBlocks} />
              </AnimatedBlockWrapper>
            )
          }
          return null
        }

        let blockComponent: React.ReactNode = null

        switch (block.type) {
          case MessageBlockType.UNKNOWN:
            break
          case MessageBlockType.MAIN_TEXT:
          case MessageBlockType.CODE: {
            if (!isMainTextBlock(block)) {
              logger.warn('Expected main text block but got different type', block)
              break
            }
            const mainTextBlock = block
            // Find the associated citation block ID from the references
            const citationBlockId = mainTextBlock.citationReferences?.[0]?.citationBlockId

            blockComponent = (
              <MainTextBlock
                key={block.id}
                block={mainTextBlock}
                // Pass only the ID string
                citationBlockId={citationBlockId}
                role={message.role}
              />
            )
            break
          }
          case MessageBlockType.IMAGE:
            blockComponent = <ImageBlock key={block.id} block={block} />
            break
          case MessageBlockType.FILE:
            blockComponent = <FileBlock key={block.id} block={block} />
            break
          case MessageBlockType.TOOL:
            blockComponent = <ToolBlock key={block.id} block={block} />
            break
          case MessageBlockType.CITATION:
            blockComponent = <CitationBlock key={block.id} block={block} />
            break
          case MessageBlockType.ERROR:
            blockComponent = <ErrorBlock key={block.id} block={block} message={message} />
            break
          case MessageBlockType.THINKING:
            blockComponent = <ThinkingBlock key={block.id} block={block} />
            break
          case MessageBlockType.SUBAGENT:
            blockComponent = <SubagentBlock key={block.id} block={block} />
            break
          case MessageBlockType.TRANSLATION:
            blockComponent = <TranslationBlock key={block.id} block={block} />
            break
          case MessageBlockType.VIDEO:
            blockComponent = <VideoBlock key={block.id} block={block} />
            break
          case MessageBlockType.COMPACT:
            blockComponent = <CompactBlock key={block.id} block={block} />
            break
          default:
            logger.warn('Unsupported block type in MessageBlockRenderer:', (block as any).type, block)
            break
        }

        return (
          <AnimatedBlockWrapper key={block.id} enableAnimation={message.status.includes('ing')}>
            {blockComponent}
          </AnimatedBlockWrapper>
        )
      })}
      {isProcessing && (
        <AnimatedBlockWrapper key="message-loading-placeholder" enableAnimation={true}>
          <PlaceholderBlock
            block={{
              id: `loading-${message.id}`,
              messageId: message.id,
              type: MessageBlockType.UNKNOWN,
              status: MessageBlockStatus.PROCESSING,
              createdAt: new Date().toISOString()
            }}
          />
        </AnimatedBlockWrapper>
      )}
    </Presence>
  )
}

export default React.memo(MessageBlockRenderer)

const ImageBlockGroup = styled.div<{ count: number }>`
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  max-width: 100%;
`
