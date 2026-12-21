import 'katex/dist/katex.min.css'
import 'katex/dist/contrib/copy-tex'
import 'katex/dist/contrib/mhchem'
import 'remark-github-blockquote-alert/alert.css'

import ImageViewer from '@renderer/components/ImageViewer'
import MarkdownShadowDOMRenderer from '@renderer/components/MarkdownShadowDOMRenderer'
import { useSettings } from '@renderer/hooks/useSettings'
import { useSmoothStream } from '@renderer/hooks/useSmoothStream'
import { fastLane, shouldSkipDelivery } from '@renderer/services/messageStreaming/fastLane'
import type {
  CompactMessageBlock,
  MainTextMessageBlock,
  ThinkingMessageBlock,
  TranslationMessageBlock
} from '@renderer/types/newMessage'
import { isFastLaneEnabled, isFastTailWriteEnabled, isSegmentedMarkdownEnabled } from '@renderer/utils/featureFlags'
import { removeSvgEmptyLines } from '@renderer/utils/formats'
import { processLatexBrackets } from '@renderer/utils/markdown'
import { isEmpty } from 'lodash'
import { type FC, memo, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import ReactMarkdown, { type Components, defaultUrlTransform } from 'react-markdown'
import rehypeKatex from 'rehype-katex'
// @ts-ignore rehype-mathjax is not typed
import rehypeMathjax from 'rehype-mathjax'
import rehypeRaw from 'rehype-raw'
import remarkCjkFriendly from 'remark-cjk-friendly'
import remarkGfm from 'remark-gfm'
import remarkAlert from 'remark-github-blockquote-alert'
import remarkMath from 'remark-math'
import type { Pluggable } from 'unified'

import CodeBlock from './CodeBlock'
import { FastTailController } from './fastTail'
import Link from './Link'
import MarkdownSvgRenderer from './MarkdownSvgRenderer'
import rehypeHeadingIds from './plugins/rehypeHeadingIds'
import rehypeScalableSvg from './plugins/rehypeScalableSvg'
import remarkClickableFilePaths from './plugins/remarkClickableFilePaths'
import remarkDisableConstructs from './plugins/remarkDisableConstructs'
import { splitMarkdownSafe } from './segmentSplit'
import Table from './Table'

const ALLOWED_ELEMENTS =
  /<(style|p|div|span|b|i|strong|em|ul|ol|li|table|tr|td|th|thead|tbody|h[1-6]|blockquote|pre|code|br|hr|svg|path|circle|rect|line|polyline|polygon|text|g|defs|title|desc|tspan|sub|sup|details|summary)/i
const DISALLOWED_ELEMENTS = ['iframe', 'script']

interface Props {
  // message: Message & { content: string }
  block: MainTextMessageBlock | TranslationMessageBlock | ThinkingMessageBlock | CompactMessageBlock
  // 可选的后处理函数，用于在流式渲染过程中处理文本（如引用标签转换）
  postProcess?: (text: string) => string
}

const urlTransform = (value: string): string => {
  if (value.startsWith('data:image/png') || value.startsWith('data:image/jpeg')) return value
  return defaultUrlTransform(value)
}

/** 组件装配（原主组件 useMemo 迁出——分段后每段独立装配，内容恒定时 memo 恒不重跑）。 */
const buildComponents = (blockId: string, content: string): Partial<Components> => {
  const components = {
    a: (props: any) => <Link {...props} />,
    code: (props: any) => <CodeBlock {...props} blockId={blockId} />,
    table: (props: any) => <Table {...props} blockId={blockId} />,
    img: (props: any) => <ImageViewer style={{ maxWidth: 500, maxHeight: 500 }} {...props} />,
    pre: (props: any) => <pre style={{ overflow: 'visible' }} {...props} />,
    p: (props) => {
      const hasImage = props?.node?.children?.some((child: any) => child.tagName === 'img')
      if (hasImage) return <div {...props} />
      return <p {...props} />
    },
    svg: MarkdownSvgRenderer
  } as Partial<Components>
  if (/<style\b[^>]*>/i.test(content)) {
    components.style = MarkdownShadowDOMRenderer as any
  }
  return components
}

interface SegmentProps {
  content: string
  blockId: string
  mathEngine: string
  singleDollar: boolean
  footnoteLabel: string
}

/**
 * F17 R6-St2b：稳定段组件——content（及其余原始入参）逐字相等 ⇒ memo 命中，
 * 完全跳过 remark/rehype 重解析与重渲染。流式期仅「活跃尾段」内容变化。
 */
const StableMarkdownSegment = memo(
  function StableMarkdownSegment({ content, blockId, mathEngine, singleDollar, footnoteLabel }: SegmentProps) {
    const remarkPlugins = useMemo(() => {
      const plugins = [
        [remarkGfm, { singleTilde: false }] as Pluggable,
        remarkClickableFilePaths,
        [remarkAlert] as Pluggable,
        remarkCjkFriendly,
        remarkDisableConstructs(['codeIndented'])
      ]
      if (mathEngine !== 'none') {
        plugins.push([remarkMath, { singleDollarTextMath: singleDollar }] as Pluggable)
      }
      return plugins
    }, [mathEngine, singleDollar])

    const rehypePlugins = useMemo(() => {
      const plugins: Pluggable[] = []
      if (ALLOWED_ELEMENTS.test(content)) {
        plugins.push(rehypeRaw, rehypeScalableSvg)
      }
      plugins.push([rehypeHeadingIds, { prefix: `heading-${blockId}` }])
      if (mathEngine === 'KaTeX') {
        plugins.push(rehypeKatex)
      } else if (mathEngine === 'MathJax') {
        plugins.push(rehypeMathjax)
      }
      return plugins
    }, [mathEngine, content, blockId])

    const components = useMemo(() => buildComponents(blockId, content), [blockId, content])

    return (
      <ReactMarkdown
        rehypePlugins={rehypePlugins}
        remarkPlugins={remarkPlugins}
        components={components}
        disallowedElements={DISALLOWED_ELEMENTS}
        urlTransform={urlTransform}
        remarkRehypeOptions={{
          footnoteLabel,
          footnoteLabelTagName: 'h4',
          footnoteBackContent: ' '
        }}>
        {content}
      </ReactMarkdown>
    )
  },
  (a, b) =>
    a.content === b.content &&
    a.blockId === b.blockId &&
    a.mathEngine === b.mathEngine &&
    a.singleDollar === b.singleDollar &&
    a.footnoteLabel === b.footnoteLabel
)

const Markdown: FC<Props> = ({ block, postProcess }) => {
  const { t } = useTranslation()
  const { mathEngine, mathEnableSingleDollar } = useSettings()

  const isTrulyDone = 'status' in block && block.status === 'success'
  const [displayedContent, setDisplayedContent] = useState(postProcess ? postProcess(block.content) : block.content)
  const [isStreamDone, setIsStreamDone] = useState(isTrulyDone)

  const prevContentRef = useRef(block.content)
  const prevBlockIdRef = useRef(block.id)

  // F17 R6-St2c：活跃段直写（快路径）状态
  const displayedContentRef = useRef(displayedContent)
  displayedContentRef.current = displayedContent
  const markdownRootRef = useRef<HTMLDivElement | null>(null)
  const tailTextNodeRef = useRef<Text | null>(null)
  const fastTailRef = useRef<FastTailController | null>(null)
  const fastTailBlockIdRef = useRef<string | null>(null)
  const fastTailStatsRef = useRef({ hits: 0, syncs: 0 })

  // F17 R6-B2-P1（2026-10-07）：快车道显示道状态（T-R2/T-R3）。
  // laneOwned = 本块本流由显示道供源（期间落后文本不得回写视觉）；laneLatest = 显示道最新值。
  const laneOwnedRef = useRef(false)
  const laneLatestRef = useRef<string | null>(null)
  const fastLaneViewStatsRef = useRef({ deliveries: 0, staleSkips: 0 })

  const locateTailTextNode = useCallback((): void => {
    let n: Node | null = markdownRootRef.current
    while (n && n.lastChild) n = n.lastChild
    tailTextNodeRef.current = n && n.nodeType === 3 ? (n as Text) : null
  }, [])

  // 直写守卫：尾文本节点须位于「朴素文本容器」（P/LI/TD/TH/DIV）且不在强调/链接/代码语境中
  // （否则追加会落进 strong/em/code 等语义内，与全量重解析的字符归属不一致 ⇒ 拒绝直写）。
  const tailNodeWritable = (): boolean => {
    const node = tailTextNodeRef.current
    if (!node || !node.isConnected) return false
    const pel = node.parentElement
    if (!pel) return false
    const tag = pel.tagName
    if (tag !== 'P' && tag !== 'LI' && tag !== 'TD' && tag !== 'TH' && tag !== 'DIV') return false
    if (pel.closest('strong,em,a,code,kbd,pre,svg')) return false
    return true
  }

  const applyDisplayedText = useCallback(
    (finalText: string, src: 'store' | 'lane' = 'store'): void => {
      if (fastTailRef.current === null || fastTailBlockIdRef.current !== block.id) {
        fastTailRef.current = new FastTailController(displayedContentRef.current || '')
        fastTailBlockIdRef.current = block.id
      }
      const ctrl = fastTailRef.current
      // F17 R6-B2-P1（T-R2）：单调守卫——显示道领先期间，落后（前缀）文本不得回写视觉
      // （候选消息源：store 交付链仍在旧节奏投递 + 显示道历史投递）。
      // F17 R6-B2-P2：判据抽至 fastLane.shouldSkipDelivery（纯函数，等价护栏直接复用）。
      if (shouldSkipDelivery(ctrl.text, finalText, laneOwnedRef.current, src)) {
        fastLaneViewStatsRef.current.staleSkips += 1
        return
      }
      if (isFastTailWriteEnabled()) {
        const d = ctrl.push(finalText)
        if (d.mode === 'direct' && tailNodeWritable()) {
          const node = tailTextNodeRef.current as Text
          node.data += d.delta
          fastTailStatsRef.current.hits += 1
          return
        }
        fastTailStatsRef.current.syncs += 1
        setDisplayedContent(finalText)
        return
      }
      ctrl.push(finalText)
      setDisplayedContent(finalText)
    },
    [block.id]
  )

  // F17 R6-B2-P1（T-R2）：显示道订阅——按 blockId 注册投递处理器；注册即追平
  // （组件晚挂载时补投 latest）。T-R4：卸载由返回的注销函数清扫。
  useEffect(() => {
    if (!isFastLaneEnabled()) return
    const unregister = fastLane.register(block.id, (text: string) => {
      laneLatestRef.current = text
      laneOwnedRef.current = true
      fastLaneViewStatsRef.current.deliveries += 1
      applyDisplayedText(text, 'lane')
    })
    return () => {
      unregister()
    }
  }, [block.id, applyDisplayedText])

  // F17 R6-B2-P1（T-R3）：终态交还——完成/停止（status ≠ streaming）后显示权威回 store
  // （终态刷写 A1/A2 保证 store 收敛），并清扫显示道本块残留。
  useEffect(() => {
    if (block.status === 'streaming') return
    laneOwnedRef.current = false
    laneLatestRef.current = null
    fastLane.clear(block.id)
  }, [block.status, block.id])

  // 每次 React 渲染落地后：重定位尾文本节点 + 标记已同步（快路径 dirty 清除）
  useLayoutEffect(() => {
    locateTailTextNode()
    fastTailRef.current?.markSynced()
  }, [displayedContent, locateTailTextNode, block.id])

  // 探针（dev 观测）：直写命中/同步计数（只读引用）
  useEffect(() => {
    ;(globalThis as { __f17_fasttail?: unknown }).__f17_fasttail = fastTailStatsRef.current
    ;(globalThis as { __f17_fastlane_view?: unknown }).__f17_fastlane_view = fastLaneViewStatsRef.current
  }, [])

  const { addChunk, reset } = useSmoothStream({
    onUpdate: (rawText) => {
      // 如果提供了后处理函数就调用，否则直接使用原始文本
      const finalText = postProcess ? postProcess(rawText) : rawText
      applyDisplayedText(finalText)
    },
    streamDone: isStreamDone,
    initialText: block.content
  })

  useEffect(() => {
    const newContent = block.content || ''
    const oldContent = prevContentRef.current || ''

    const isDifferentBlock = block.id !== prevBlockIdRef.current

    const isContentReset = oldContent && newContent && !newContent.startsWith(oldContent)

    if (isDifferentBlock || isContentReset) {
      // F17 R6-B2-P1（T-R4）：块切换/内容重置 = 旧显示道流失效——交还 + 清扫后走既有重置语义
      laneOwnedRef.current = false
      laneLatestRef.current = null
      fastLane.clear(prevBlockIdRef.current)
      if (prevBlockIdRef.current !== block.id) fastLane.clear(block.id)
      reset(newContent)
    } else {
      const delta = newContent.substring(oldContent.length)
      if (delta) {
        addChunk(delta)
      }
    }

    prevContentRef.current = newContent
    prevBlockIdRef.current = block.id

    // 更新 stream 状态
    const isStreaming = block.status === 'streaming'
    setIsStreamDone(!isStreaming)
  }, [block.content, block.id, block.status, addChunk, reset])

  const messageContent = useMemo(() => {
    if ('status' in block && block.status === 'paused' && isEmpty(block.content)) {
      return t('message.chat.completion.paused')
    }
    return removeSvgEmptyLines(processLatexBrackets(displayedContent))
  }, [block, displayedContent, t])

  // F17 R6-St2b：块边界安全切分（旗标默认 ON；off 或不可安全切分 ⇒ 单段恒等现状）。
  const segments = useMemo(() => {
    if (!isSegmentedMarkdownEnabled()) {
      return { segments: [] as string[], tail: messageContent }
    }
    return splitMarkdownSafe(messageContent)
  }, [messageContent])

  const footnoteLabel = t('common.footnotes')

  // F17 R7-B3-P2 消融开关（仅测量用，默认关、零行为变更、可回退）：
  // window.__b3_ablate_mdstub === 1 ⇒ 跳过 ReactMarkdown（含分段/remark/rehype/组件装配），
  // 直接以纯文本 <pre> 呈现同一 messageContent —— 用于判定「78ms 是否落在 markdown 子树渲染」。
  // 放在所有 hooks 之后（不改变 hook 调用序，避免 Rules of Hooks 违规）。
  const __b3AblateMdStub = (globalThis as { __b3_ablate_mdstub?: number }).__b3_ablate_mdstub === 1
  if (__b3AblateMdStub) {
    ;(globalThis as { __b3_abl_hit_mdstub?: number }).__b3_abl_hit_mdstub =
      ((globalThis as { __b3_abl_hit_mdstub?: number }).__b3_abl_hit_mdstub ?? 0) + 1
    return (
      <div className="markdown" ref={markdownRootRef}>
        <pre style={{ whiteSpace: 'pre-wrap', margin: 0 }}>{messageContent}</pre>
      </div>
    )
  }

  return (
    <div className="markdown" ref={markdownRootRef}>
      {segments.segments.map((seg, i) => (
        <StableMarkdownSegment
          key={`seg-${i}`}
          content={seg}
          blockId={block.id}
          mathEngine={mathEngine}
          singleDollar={mathEnableSingleDollar}
          footnoteLabel={footnoteLabel}
        />
      ))}
      <StableMarkdownSegment
        key="tail"
        content={segments.tail}
        blockId={block.id}
        mathEngine={mathEngine}
        singleDollar={mathEnableSingleDollar}
        footnoteLabel={footnoteLabel}
      />
    </div>
  )
}

export default memo(Markdown)
