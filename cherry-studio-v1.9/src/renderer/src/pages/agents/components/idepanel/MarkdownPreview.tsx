import { memo, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import type { Components } from 'react-markdown'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import styled from 'styled-components'

import MermaidPreview from '@renderer/components/Preview/MermaidPreview'

/**
 * F21-E1：IDE 面板 markdown 预览薄封装（cherry 侧宿主组件，经 idePanelHost deps
 * 注入模块8——模块8 零新依赖）。
 *
 * 变更文档：.trae/documents/20261005_模块8_E1markdown渲染与开关.md；
 * F21 R14 Lane B（2026-10-11）：.trae/documents/20261011_模块8_R14B_IDE卡顿性能.md；
 * F21 R15 Lane A（2026-10-11）：.trae/documents/20261011_模块8_R15A_卡顿主犯修复.md。
 *
 * 设计（E1 调研 A3 定稿 + 探针 P-A 实证）：
 * - 入参 = 裸字符串 content（**不引消息 block**——cherry Markdown.tsx 与消息流/
 *   Redux 强耦合不可直用；本组件即「薄封装」本体，先例 = MarkdownEditor/index.tsx）；
 * - remark-gfm（表格/删除线/任务列表）；```mermaid 代码块经既有 MermaidPreview
 *   （裸字符串入参）渲染——mermaid 走 useMermaid 模块级惰性单例，与 cherry 主界面
 *   零双份（调研 P-B 实证）；解析失败由 MermaidPreview 的 PreviewError 降级
 *   （错误面上屏，组件不炸——探针 P-A 降级格实证）；
 * - 容器 className="markdown" 白捡 cherry 全局排版样式（assets/styles/markdown.css）。
 *
 * R14 Lane B 性能修复（热点①，L3 剖面：父重渲即全量 ReactMarkdown 重解析
 * remark `go` 27.3ms self + 配套 ~20ms）：
 * - `memo`：props={content} 浅等即整树跳过——IDE 面板 store 任一 setState
 *   （trace 批/gate/fs 噪声）不再触发重解析（点击长任务主块的直接消除面）；
 * - 内容键缓存（`useMemo([content])`）：content 未变时 `ReactMarkdown` 元素身份
 *   稳定——对未来附加 props 共存的重渲保持同一「不重解析」保证（当前 props 面
 *   memo 已先行截断）；content 变化必须重解析（负向对照见
 *   MarkdownPreview.r14b.test.tsx——不得恒跳过）。
 * 诚实边界：重挂载（预览开关切换/面板重开）会重建组件实例并重解析一次——
 * 缓存不跨挂载（ReactMarkdown 解析发生在其 render 内，缓存元素不阻止 render，
 * 故不做模块级伪缓存；登记于变更档）。
 *
 * F21 R15 Lane A（2026-10-11）：**首开解析延后**——修前 `md 首开`（打开新文件/重挂载）
 * 在点击任务内同步全量解析（活测：AGENTS.md 91KB → 单任务 213ms，含 remark ~97ms +
 * 元素树/提交；R14B 的 memo 只防「同内容重复解析」，防不了首开）：
 * - **idle 延后 + 可读中间态**：超阈值（≥20KB）内容首开先渲染**源码原文**
 *   （data-testid=`ide-md-preview-fallback`，white-space:pre-wrap 可读），
 *   `requestIdleCallback(timeout=250)` 到点后在独立任务内解析并无缝替换——
 *   点击/挂载任务不再包含解析重块；
 * - **流式档（同文件内容刷新）**：已持有该文件快照时不回落原文（stale-while-revalidate
 *   ——旧解析结果保持到新快照就绪，防逐帧闪烁）；`filePath` 用于区分「换文件（回落
 *   新文件原文）」与「同文件刷新（保旧快照）」；
 * - **滚动锚点稳定**：替换前捕获最近可滚动祖先（生产 = 模块8 IdeEditorPane PreviewBody）
 *   的 scrollTop，同一提交内（useLayoutEffect）恢复——中间态→解析态不跳位；
 * - **阈值以下不延后**（解析 <20ms 级，延后无收益）；`filePath` 缺省（旧注入点）时
 *   按「内容变化即回落」保守退化（向后兼容）。
 * 诚实边界：延后只改变「解析发生的任务」与「首开观感」，不减少解析总成本（总成本由
 * 内容量决定）；流式刷新的重解析仍在每次内容变化时发生（去抖/合并属 fs 噪声治理面）。
 */
interface MarkdownPreviewProps {
  content: string
  /** F21 R15A：文件路径（可选）——区分「换文件（回落新文件原文中间态）」与
   * 「同文件流式刷新（保旧快照）」。旧注入点不传时退化为按内容判定（保守）。 */
  filePath?: string
}

/** F21 R15A：首开解析延后阈值（字符数）。标定：≈20KB 以上 md 的首次全量解析在
 * dev 实测 100–300ms 级（AGENTS.md 91KB → 点击任务 213ms）；阈值以下解析 <20ms 级，
 * 延后无收益且引入多余中间态。 */
export const MD_PREVIEW_DEFER_THRESHOLD = 20_000

/** F21 R15A：idle 延后解析的单次等待上限（ms）——长忙时保证替换不晚于该时限。 */
export const MD_PREVIEW_IDLE_TIMEOUT_MS = 250

/** F21 R15A：最近可滚动祖先（scrollTop 捕获/恢复对象）。 */
function findScrollParent(el: HTMLElement | null): HTMLElement | null {
  let p = el?.parentElement ?? null
  while (p) {
    const overflowY = getComputedStyle(p).overflowY
    if (overflowY === 'auto' || overflowY === 'scroll') return p
    p = p.parentElement
  }
  return null
}

/** 组件映射（模块级常量——身份稳定，避免每解析重建对象）。 */
const mdComponents: Components = {
  code({ className, children }) {
    const lang = /language-(\w+)/.exec(className || '')?.[1]
    if (lang === 'mermaid') {
      return <MermaidPreview>{String(children).trim()}</MermaidPreview>
    }
    return <code className={className}>{children}</code>
  }
}

/** F21 R15A：已解析快照（含文件归属与内容——流式刷新保旧 / 换文件回落靠它判定）。 */
interface ParsedSnapshot {
  content: string
  filePath: string | undefined
}

const MarkdownPreview = memo(function MarkdownPreview({ content, filePath }: MarkdownPreviewProps) {
  const shouldDefer = content.length > MD_PREVIEW_DEFER_THRESHOLD
  const [parsed, setParsed] = useState<ParsedSnapshot | null>(null)
  const containerRef = useRef<HTMLDivElement>(null)
  const preSwapScrollTopRef = useRef(0)

  const hasParsedForFile = parsed !== null && parsed.filePath === filePath
  const hasFreshSnapshot = parsed !== null && parsed.filePath === filePath && parsed.content === content
  const needsParse = shouldDefer && !hasFreshSnapshot
  // 首开（该文件尚无已解析快照）：先出可读中间态（源码原文）；同文件流式刷新：保旧快照。
  const showFallback = shouldDefer && !hasParsedForFile
  const renderSource = shouldDefer ? (parsed !== null && parsed.filePath === filePath ? parsed.content : null) : content

  // F21 R15A：解析调度（idle 单发；内容/文件变化重调度——cleanup 取消陈旧任务）。
  useEffect(() => {
    if (!needsParse) return
    let cancelled = false
    const run = () => {
      if (cancelled) return
      // 替换前捕获滚动位置（解析替换后同一提交内恢复——滚动锚点稳定）
      preSwapScrollTopRef.current = findScrollParent(containerRef.current)?.scrollTop ?? 0
      setParsed({ content, filePath })
    }
    let idleId: number | undefined
    let timeoutId: number | undefined
    if (typeof window.requestIdleCallback === 'function') {
      idleId = window.requestIdleCallback(run, { timeout: MD_PREVIEW_IDLE_TIMEOUT_MS })
    } else {
      // 兜底（无 idle API 环境）：下一宏任务（仍与挂载任务分离）
      timeoutId = window.setTimeout(run, 0)
    }
    return () => {
      cancelled = true
      if (idleId !== undefined && typeof window.cancelIdleCallback === 'function') window.cancelIdleCallback(idleId)
      if (timeoutId !== undefined) window.clearTimeout(timeoutId)
    }
  }, [needsParse, content, filePath])

  // F21 R15A：中间态→解析态替换的同一提交内恢复滚动位置（防错位）。
  useLayoutEffect(() => {
    const target = preSwapScrollTopRef.current
    if (target <= 0) return
    const scrollParent = findScrollParent(containerRef.current)
    if (scrollParent && scrollParent.scrollTop !== target) scrollParent.scrollTop = target
  }, [parsed])

  // 内容键缓存（R14B）：content 键控复用 ReactMarkdown 元素（key 不变则元素身份稳定）；
  // R15A：解析源取「快照内容」（流式刷新窗口内为旧快照——保旧防闪烁）。
  const rendered = useMemo(
    () =>
      renderSource === null ? null : (
        <ReactMarkdown remarkPlugins={[remarkGfm]} components={mdComponents}>
          {renderSource}
        </ReactMarkdown>
      ),
    [renderSource]
  )

  return (
    <PreviewContainer ref={containerRef} className="markdown" data-testid="ide-md-preview">
      {showFallback ? (
        <PreviewPending data-testid="ide-md-preview-fallback" aria-busy="true">
          {content}
        </PreviewPending>
      ) : (
        rendered
      )}
    </PreviewContainer>
  )
})

/** 纵向滚动容器（挂载于模块8 PreviewBody 内——高度由外层 flex 约束）。 */
const PreviewContainer = styled.div`
  min-height: 100%;
`

/** F21 R15A：可读中间态（源码原文先行——解析在 idle 任务内完成前的内容面）。 */
const PreviewPending = styled.div`
  white-space: pre-wrap;
  word-break: break-word;
  font-size: 12px;
  line-height: 1.6;
  color: var(--color-text-2, inherit);
`

export default MarkdownPreview
