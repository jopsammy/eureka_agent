/**
 * Marp 幻灯片预览组件（2026-12-07，模块8）。
 *
 * 变更档：.trae/documents/20261207_模块8_Marp预览.md（模块8-20261207-01）。
 *
 * 渲染：Shadow DOM（`attachShadow({ mode: 'open' })`）内注入 Marp 主题 CSS + 本组件
 * 缩放/布局 CSS + 当前页 `<section>`。**不用 iframe**（srcdoc + file:// 相对资源受跨源限制）。
 * 缩放：Marp 基准页尺寸从 CSS 解析（1280×720 / 4:3 960×720），`transform: scale(s)` +
 * 占位尺寸 `W*s × H*s`，ResizeObserver 计算 `s = min(cw/W, ch/H)` 保持比例居中。
 * 工具条：上一页 / 下一页 / 页码；键盘 ArrowLeft/ArrowRight/PageUp/PageDown 翻页。
 */
import { useEffect, useMemo, useRef, useState } from 'react'
import type { KeyboardEvent as ReactKeyboardEvent } from 'react'
import styled from 'styled-components'

import type { IdePanelFileView } from './idePanelStore'
import { dirnameOf, parseSlideSize, rewriteMarpAssetUrls } from './marpAssets'
import { renderMarp, retryMarpLoad } from './marpLoader'

type MarpStatus = 'loading' | 'ready' | 'error'

export interface MarpPreviewProps {
  file: IdePanelFileView
}

/** 页码夹取到 [1, total]；total<=0 → 1。 */
export function clampMarpPage(page: number, total: number): number {
  if (!Number.isFinite(total) || total <= 0) return 1
  if (!Number.isFinite(page)) return 1
  return Math.min(Math.floor(total), Math.max(1, Math.round(page)))
}

/** Shadow DOM 内布局 CSS（与 marp 主题 CSS 分开注入；不依赖 styled-components 类名）。 */
const LAYOUT_CSS = `
:host { display: block; width: 100%; height: 100%; }
.marp-scale-box { position: relative; flex: none; }
.marpit.marp-slide { position: absolute; top: 0; left: 0; }
`

export function MarpPreview({ file }: MarpPreviewProps) {
  const [status, setStatus] = useState<MarpStatus>('loading')
  const [error, setError] = useState<string | null>(null)
  const [pages, setPages] = useState<string[]>([])
  const [css, setCss] = useState('')
  const [page, setPage] = useState(1)
  const [scale, setScale] = useState(1)
  const [retryNonce, setRetryNonce] = useState(0)

  const hostRef = useRef<HTMLDivElement | null>(null)
  const shadowRef = useRef<ShadowRoot | null>(null)

  const baseDir = useMemo(() => dirnameOf(file.path), [file.path])
  const size = useMemo(() => parseSlideSize(css), [css])
  const total = pages.length
  const currentPage = clampMarpPage(page, total)
  const visible = status === 'ready' && total > 0

  // 渲染：文件身份 / 内容 / 显式重试变化 → 重新解释 Marp 语法（页码复位 1）。
  useEffect(() => {
    let cancelled = false
    setStatus('loading')
    setError(null)
    setPages([])
    setCss('')
    setPage(1)

    const content = file.content ?? ''
    if (content.trim() === '') {
      setStatus('ready')
      return () => {
        cancelled = true
      }
    }

    void renderMarp(content)
      .then((output) => {
        if (cancelled) return
        setPages(output.pages.map((html) => rewriteMarpAssetUrls(html, baseDir)))
        setCss(output.css)
        setStatus('ready')
      })
      .catch((err) => {
        if (cancelled) return
        setStatus('error')
        setError(err instanceof Error ? err.message : String(err))
      })

    return () => {
      cancelled = true
    }
  }, [file.path, file.hash, file.content, baseDir, retryNonce])

  // 总页数变化 → clamp 当前页。
  useEffect(() => {
    setPage((prev) => clampMarpPage(prev, total))
  }, [total])

  // 缩放：监听视口尺寸，保持幻灯片比例居中。
  useEffect(() => {
    const viewport = hostRef.current
    if (!viewport) return
    const compute = (): void => {
      const cw = viewport.clientWidth
      const ch = viewport.clientHeight
      if (cw > 0 && ch > 0) setScale(Math.min(cw / size.width, ch / size.height))
    }
    compute()
    if (typeof ResizeObserver === 'undefined') return
    const observer = new ResizeObserver(() => compute())
    observer.observe(viewport)
    return () => observer.disconnect()
  }, [size.width, size.height, status])

  // Shadow DOM 渲染（仅在 ready 且有页时写入当前页）。
  useEffect(() => {
    const host = hostRef.current
    if (!host) return
    // StrictMode / effect 重跑：复用已有 shadow root，避免二次 attachShadow 抛错。
    if (!shadowRef.current || shadowRef.current.host !== host) {
      shadowRef.current = host.shadowRoot ?? host.attachShadow({ mode: 'open' })
    }
    const shadow = shadowRef.current
    if (status !== 'ready' || total === 0) {
      shadow.innerHTML = ''
      return
    }
    const section = pages[currentPage - 1] ?? ''
    const width = size.width
    const height = size.height
    const scaledWidth = Math.round(width * scale * 1000) / 1000
    const scaledHeight = Math.round(height * scale * 1000) / 1000
    shadow.innerHTML =
      `<style>${css}</style>` +
      `<style>${LAYOUT_CSS}</style>` +
      `<div class="marp-scale-box" style="width:${scaledWidth}px;height:${scaledHeight}px">` +
      `<div class="marpit marp-slide" style="width:${width}px;height:${height}px;transform:scale(${scale});transform-origin:top left;">` +
      `${section}` +
      `</div></div>`
  }, [status, total, pages, currentPage, css, size, scale])

  // 卸载：清空 shadow 内容并释放引用。
  useEffect(() => {
    return () => {
      if (shadowRef.current) {
        shadowRef.current.innerHTML = ''
        shadowRef.current = null
      }
    }
  }, [])

  const goPrev = (): void => setPage((prev) => clampMarpPage(prev - 1, total))
  const goNext = (): void => setPage((prev) => clampMarpPage(prev + 1, total))

  const handleKeyDown = (event: ReactKeyboardEvent<HTMLDivElement>): void => {
    if (status !== 'ready' || total === 0) return
    if (event.key === 'ArrowLeft' || event.key === 'PageUp') {
      event.preventDefault()
      goPrev()
    } else if (event.key === 'ArrowRight' || event.key === 'PageDown') {
      event.preventDefault()
      goNext()
    }
  }

  const retry = (): void => {
    void retryMarpLoad().catch(() => undefined)
    setRetryNonce((n) => n + 1)
  }

  const pageLabel = `第 ${total > 0 ? currentPage : 0} / ${total} 页`

  return (
    <MarpPreviewRoot data-testid="ide-panel-marp-preview" data-page={currentPage} data-num-pages={total} data-scale={String(scale)}>
      <MarpToolbar>
        <ToolButton data-testid="ide-panel-marp-prev" onClick={goPrev} disabled={!visible || currentPage <= 1} title="上一页">
          上一页
        </ToolButton>
        <PageIndicator data-testid="ide-panel-marp-page-indicator">{pageLabel}</PageIndicator>
        <ToolButton data-testid="ide-panel-marp-next" onClick={goNext} disabled={!visible || currentPage >= total} title="下一页">
          下一页
        </ToolButton>
      </MarpToolbar>
      {status === 'loading' && <Hint data-testid="ide-panel-marp-loading">正在加载 Marp 幻灯片…</Hint>}
      {status === 'error' && (
        <ErrorBox data-testid="ide-panel-marp-error">
          <span>无法渲染 Marp 幻灯片</span>
          <ErrorDetail>{error}</ErrorDetail>
          <ToolButton data-testid="ide-panel-marp-retry" onClick={retry}>
            重试
          </ToolButton>
        </ErrorBox>
      )}
      {status === 'ready' && total === 0 && <Hint data-testid="ide-panel-marp-empty">没有可显示的幻灯片</Hint>}
      <MarpViewport
        ref={hostRef}
        data-testid="ide-panel-marp-viewport"
        tabIndex={0}
        onKeyDown={handleKeyDown}
        style={{ display: visible ? 'flex' : 'none' }}
      />
    </MarpPreviewRoot>
  )
}

const MarpPreviewRoot = styled.div`
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  background: var(--color-background);
`

const MarpToolbar = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-bottom: 0.5px solid var(--color-border);
  flex-shrink: 0;
  flex-wrap: wrap;
`

const ToolButton = styled.button`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  background: transparent;
  color: var(--color-text-1);
  font-size: 10px;
  padding: 1px 6px;
  cursor: pointer;
  flex-shrink: 0;

  &:hover:not(:disabled) {
    color: var(--color-primary);
    border-color: var(--color-primary);
  }

  &:disabled {
    opacity: 0.45;
    cursor: default;
  }
`

const PageIndicator = styled.span`
  font-size: 11px;
  color: var(--color-text-2);
  white-space: nowrap;
`

const MarpViewport = styled.div`
  flex: 1;
  min-height: 0;
  align-items: center;
  justify-content: center;
  overflow: auto;
  padding: 12px;
  background: var(--color-background);
`

const Hint = styled.div`
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--color-text-2);
  font-size: 12px;
`

const ErrorBox = styled.div`
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 12px;
  color: var(--color-text-2);
  font-size: 12px;
`

const ErrorDetail = styled.span`
  font-size: 10px;
  color: var(--color-text-3, var(--color-text-2));
  max-width: 360px;
  word-break: break-all;
`
