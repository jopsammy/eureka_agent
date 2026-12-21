/**
 * f27 R5 第二批 / L1 → R5 R2-C2：节点卡「详情」右侧抽屉（任务 / 汇报全文，Markdown，可滚）。
 *
 * 契约（FIX_SPEC2 §C.3；R5-09 合并为单一入口）：
 * - props `{ open, section, title, taskText, reportText, emptyText?, source?, onClose }`；
 * - 定位 `absolute; top:40px; bottom:40px; right:0; width:min(520px,46vw); max-width:100%; overflow:auto; z-index:1300`；
 * - 关闭按钮 `[data-review-close]`；两侧 `[data-review-section]` + `[data-review-md]`；被点侧置顶；
 * - `emptyText`：R5-24 运行中/启动中 = 「正在链接拟态神经网络集群…」；非运行 = 诚实空态；
 * - R5-25：字号 / 间距按详情密度收紧，消除大块留白（`data-review-density="dense"`）。
 * - Markdown 复用本文件 `renderMarkdown`（Card 也从此处导入），**不使用 `dangerouslySetInnerHTML`**。
 *
 * 挂载点：宿主 `[data-cluster-panel-root]`（`position:relative`），缺省回落 `document.body`
 * （卡片独立渲染/测试路径）。不要求调用方包 Provider。
 */
import { createPortal } from 'react-dom'
import { useState } from 'react'
import styled from 'styled-components'
import type { ReactNode } from 'react'

import { G4_TOKENS } from './CubeNode'

export type ClusterReviewSection = 'task' | 'report'

export interface ClusterTreeReviewDrawerProps {
  open: boolean
  section: ClusterReviewSection
  title: string
  taskText: string | null
  reportText: string | null
  /** R5-24 / R8 E3：兼容旧调用的统一占位；缺省 = `无汇报`（诚实空态）。 */
  emptyText?: string
  /** R8 E3：任务/汇报各自的诚实空态（读取中 / 读取失败 / 真无）。 */
  taskEmptyText?: string
  reportEmptyText?: string
  /** 分区来源（任务侧 / 汇报侧各自标注；缺省回落 `source`）。 */
  taskSource?: 'message' | 'block'
  reportSource?: 'message' | 'block' | 'termination' | 'none'
  source?: 'message' | 'block' | 'termination' | 'none'
  /** R5 详情一致性：上方元信息（卡片字段/耗时/工具等）；缺省不渲染。 */
  meta?: ReactNode
  /** R5 详情一致性：下方动作区（跳转/终止等）；缺省不渲染。 */
  footer?: ReactNode
  onClose: () => void
}

const inlineNodes = (text: string, keyPrefix: string): ReactNode[] => {
  const nodes: ReactNode[] = []
  const pattern = /(`[^`]+`|\*\*[^*]+\*\*)/g
  let last = 0
  let match: RegExpExecArray | null
  let index = 0
  while ((match = pattern.exec(text)) !== null) {
    if (match.index > last) nodes.push(text.slice(last, match.index))
    const token = match[0]
    if (token.startsWith('`')) {
      nodes.push(<code key={`${keyPrefix}-c${index}`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:56:18:code" >{token.slice(1, -1)}</code>)
    } else {
      nodes.push(<b key={`${keyPrefix}-b${index}`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:58:18:b" >{token.slice(2, -2)}</b>)
    }
    last = match.index + token.length
    index += 1
  }
  if (last < text.length) nodes.push(text.slice(last))
  return nodes
}

/**
 * 内置极小 Markdown 渲染器（h4 / ul / li / p / `code` / **b**）；纯 React 文本节点，
 * React 渲染期转义标签，原文中的 `<script>`/`<img onerror>` 不会产生元素。
 */
export const renderMarkdown = (src: string | null | undefined): ReactNode => {
  if (!src || src.trim() === '') return null
  const blocks: ReactNode[] = []
  let items: ReactNode[] = []
  const flushList = () => {
    if (items.length > 0) {
      blocks.push(<ul key={`ul-${blocks.length}`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:77:19:ul" >{items}</ul>)
      items = []
    }
  }
  src.split('\n').forEach((raw, lineIndex) => {
    const line = raw.trimEnd()
    if (line.trim() === '') {
      flushList()
      return
    }
    const heading = /^#{1,4}\s+(.*)$/.exec(line)
    if (heading) {
      flushList()
      blocks.push(<h4 key={`h-${lineIndex}`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:90:19:h4" >{inlineNodes(heading[1], `h${lineIndex}`)}</h4>)
      return
    }
    const listItem = /^[-*]\s+(.*)$/.exec(line)
    if (listItem) {
      items.push(<li key={`li-${lineIndex}`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:95:18:li" >{inlineNodes(listItem[1], `li${lineIndex}`)}</li>)
      return
    }
    flushList()
    if (line.startsWith('>')) {
      blocks.push(
        <p key={`p-${lineIndex}`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:101:9:p" >{inlineNodes(line.replace(/^>\s?/, ''), `p${lineIndex}`)}</p>
      )
      return
    }
    blocks.push(<p key={`p-${lineIndex}`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:105:17:p" >{inlineNodes(line, `p${lineIndex}`)}</p>)
  })
  flushList()
  return blocks
}

const resolveHost = (): HTMLElement | null => {
  if (typeof document === 'undefined') return null
  const panelRoot = document.querySelector('[data-cluster-panel-root]') as HTMLElement | null
  return panelRoot ?? document.body
}

const sourceLabelOf = (source: 'message' | 'block' | 'termination' | 'none' | undefined): string | null => {
  if (source === 'block') return '数据来源：委派块（真实子→父投递）'
  if (source === 'message') return '数据来源：子会话消息'
  if (source === 'termination') return '终止摘要（无真实子会话汇报）'
  return null
}

/** R7：超过此长度先折叠；显式「展开全文」而不是隐式截断。 */
const LONG_TEXT_THRESHOLD = 900
const COLLAPSED_MAX_HEIGHT_PX = 220

const DrawerSection = ({
  kind,
  label,
  text,
  emptyText,
  source
}: {
  kind: ClusterReviewSection
  label: string
  text: string | null
  emptyText: string
  source?: 'message' | 'block' | 'termination' | 'none'
}) => {
  const sourceLabel = sourceLabelOf(source)
  const [expanded, setExpanded] = useState(false)
  const charCount = typeof text === 'string' ? text.length : 0
  const long = charCount > LONG_TEXT_THRESHOLD
  const collapsed = long && !expanded
  return (
    <Section data-review-section={kind} data-detail-source={source} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:147:5:Section" >
      <SectionHead data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:148:7:SectionHead">
        <SectionTitle data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:149:9:SectionTitle">{label}</SectionTitle>
        {sourceLabel ? <SourceNote data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:150:24:SourceNote">{sourceLabel}</SourceNote> : null}
        {charCount > 0 ? <SourceNote data-review-chars={charCount} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:151:26:SourceNote" >{charCount} 字</SourceNote> : null}
      </SectionHead>
      <SectionBody
        data-review-md="true"
        data-review-overflow={collapsed ? 'collapsed' : long ? 'expanded' : 'none'}
        $collapsed={collapsed} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:153:7:SectionBody" >
        {text && text.trim() !== '' ? renderMarkdown(text) : <p data-review-empty="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:157:62:p" >{emptyText}</p>}
        {collapsed ? <FadeMask aria-hidden="true"  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:158:22:FadeMask" /> : null}
      </SectionBody>
      {long ? (
        <ExpandButton
          type="button"
          data-review-expand="true"
          data-review-expanded={expanded ? 'true' : 'false'}
          onClick={() => setExpanded((value) => !value)} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:161:9:ExpandButton" >
          {expanded ? '收起' : `展开全文（${charCount} 字）`}
        </ExpandButton>
      ) : null}
    </Section>
  )
}

export const ClusterTreeReviewDrawer = ({
  open,
  section,
  title,
  taskText,
  reportText,
  emptyText = '无汇报',
  taskEmptyText,
  reportEmptyText,
  taskSource,
  reportSource,
  source,
  meta,
  footer,
  onClose
}: ClusterTreeReviewDrawerProps) => {
  if (!open) return null
  const host = resolveHost()
  if (!host) return null

  const task = {
    kind: 'task' as const,
    label: '任务',
    text: taskText,
    // R8 P：任务/汇报来源各自独立；仅当调用方**完全没有**提供分区来源时才回落到
    // 旧的整体 `source`。否则终止摘要（report source=termination）会错误标注到任务区。
    source: taskSource ?? (reportSource === undefined ? source : undefined),
    emptyText: taskEmptyText ?? emptyText
  }
  const report = {
    kind: 'report' as const,
    label: '汇报',
    text: reportText,
    source: reportSource ?? (taskSource === undefined ? source : undefined),
    emptyText: reportEmptyText ?? emptyText
  }
  const ordered = section === 'report' ? [report, task] : [task, report]

  return createPortal(
    <DrawerRoot
      data-review-drawer="true"
      data-review-density="dense"
      role="dialog"
      aria-label={`${title} 详情`}
      data-review-source={source ?? 'none'} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:212:5:DrawerRoot" >
      <DrawerHead data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:218:7:DrawerHead">
        <span className="title" title={title} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:219:9:span" >
          {title}
        </span>
        <CloseButton type="button" data-review-close="true" aria-label="关闭详情" title="关闭详情（Esc）" onClick={onClose} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:222:9:CloseButton" >
          ×
        </CloseButton>
      </DrawerHead>
      <ScrollArea data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:226:7:ScrollArea">
        {meta ? <DrawerMeta data-review-meta="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:227:17:DrawerMeta" >{meta}</DrawerMeta> : null}
        {ordered.map((entry) => (
          <DrawerSection
            key={entry.kind}
            kind={entry.kind}
            label={entry.label}
            text={entry.text}
            emptyText={entry.emptyText}
            source={entry.source}
           data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:229:11:DrawerSection" />
        ))}
      </ScrollArea>
      {footer ? <DrawerFooter data-review-footer="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeReviewDrawer.tsx:239:17:DrawerFooter" >{footer}</DrawerFooter> : null}
    </DrawerRoot>,
    host
  )
}

export default ClusterTreeReviewDrawer

const DrawerRoot = styled.aside`
  position: absolute;
  top: 40px;
  bottom: 40px;
  right: 0;
  z-index: 1300;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  width: min(520px, 46vw);
  max-width: 100%;
  overflow: auto;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 10px 0 0 10px;
  background: ${G4_TOKENS.stage1};
  color: ${G4_TOKENS.ink};
  box-shadow: -10px 0 28px rgba(90, 74, 52, 0.16);
  font-size: 10.5px;
  line-height: 1.5;
  pointer-events: auto;
`

const DrawerHead = styled.div`
  position: sticky;
  top: 0;
  z-index: 1;
  flex: none;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 9px;
  border-bottom: 1px solid ${G4_TOKENS.panelLine};
  background: ${G4_TOKENS.stage1};

  .title {
    flex: 1 1 auto;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: 11.5px;
    font-weight: 650;
  }
`

const CloseButton = styled.button`
  flex: none;
  width: 22px;
  height: 22px;
  padding: 0;
  border: 0;
  border-radius: 5px;
  background: transparent;
  color: ${G4_TOKENS.muted};
  font-size: 14px;
  line-height: 1;
  cursor: pointer;

  &:hover {
    color: ${G4_TOKENS.ink};
    background: ${G4_TOKENS.raised};
  }
`

const ScrollArea = styled.div`
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
  padding: 7px 9px 9px;
`

/** R5 详情一致性：元信息区（与任务/汇报同宽，轻分隔）。 */
const DrawerMeta = styled.div`
  margin: 0 0 8px;
  padding: 0 0 7px;
  border-bottom: 1px solid ${G4_TOKENS.panelLine};
`

/** R5 详情一致性：底部动作区（常驻可见，不随正文滚动）。 */
const DrawerFooter = styled.div`
  flex: none;
  padding: 7px 9px 8px;
  border-top: 1px solid ${G4_TOKENS.panelLine};
  background: ${G4_TOKENS.stage1};
`

/** R5-25：分区之间只留 8px；不再用大块空白分隔。 */
const Section = styled.section`
  margin: 0 0 8px;

  &:last-child {
    margin-bottom: 0;
  }
`

const SectionHead = styled.div`
  display: flex;
  align-items: baseline;
  gap: 7px;
  margin: 0 0 3px;
`

const SectionTitle = styled.b`
  font-size: 10.5px;
  font-weight: 700;
`

const SourceNote = styled.span`
  color: ${G4_TOKENS.muted};
  font-size: 8.5px;
`

const SectionBody = styled.div<{ $collapsed?: boolean }>`
  position: relative;
  padding: 6px 8px;
  border: 1px solid ${G4_TOKENS.panelLine};
  border-radius: 7px;
  background: ${G4_TOKENS.raised};
  font-size: 10.5px;
  line-height: 1.55;
  word-break: break-word;
  overflow-wrap: anywhere;
  overscroll-behavior: contain;
  ${(p) =>
    p.$collapsed
      ? `
          max-height: ${COLLAPSED_MAX_HEIGHT_PX}px;
          overflow: hidden;
        `
      : `
          max-height: none;
          overflow: visible;
        `}

  &::-webkit-scrollbar {
    width: 8px;
  }
  &::-webkit-scrollbar-thumb {
    border-radius: 8px;
    background: ${G4_TOKENS.lineStrong};
  }

  h4 {
    margin: 1px 0 3px;
    font-size: 10.5px;
    font-weight: 700;
  }
  p {
    margin: 0 0 3px;
  }
  p:last-child {
    margin-bottom: 0;
  }
  ul {
    margin: 0 0 3px;
    padding-left: 14px;
  }
  li {
    margin: 0 0 1px;
  }
  code {
    padding: 0 3px;
    border-radius: 3px;
    background: ${G4_TOKENS.raised2};
    font-family: ui-monospace, Consolas, monospace;
    font-size: 9px;
  }
`

const FadeMask = styled.div`
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 34px;
  background: linear-gradient(transparent, ${G4_TOKENS.raised});
  pointer-events: none;
`

const ExpandButton = styled.button`
  margin-top: 3px;
  padding: 1px 0;
  border: 0;
  background: transparent;
  color: ${G4_TOKENS.rustDeep};
  font-size: 9.5px;
  cursor: pointer;
  text-decoration: underline;
  text-underline-offset: 2px;

  &:hover {
    color: ${G4_TOKENS.ink};
  }
`
