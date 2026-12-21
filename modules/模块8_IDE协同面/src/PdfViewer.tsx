/**
 * PDF 只读浏览组件（2026-12-05，模块8）。
 *
 * 变更档：.trae/documents/20261205_模块8_PDF浏览.md（模块8-viewer 叶）。
 *
 * 数据来源：file.pdfBase64（IdePanel.handleOpenFile 经 readFileBinary 二进制读入 →
 * atob 逐字节还原 Uint8Array → pdfjs getDocument）。渲染只读，当前页渲染到 canvas。
 * 工具条：上一页 / 下一页 / 页码输入 / 放大 / 缩小 / 适配宽度。
 *
 * 降级与守卫：
 * - pdfjsLoader 加载失败 → error 面（含原始原因 + 重试）；
 * - worker 构造失败 → degraded 横幅（仍尝试主线程渲染）；
 * - jsdom / 无 2d 上下文环境 canvas.getContext('2d') 可能为 null——**null 守卫**：
 *   跳过像素渲染，但页码/工具条照常可用（不崩）。
 * 数学（缩放/适配宽度/页码 clamp）一律走 pdfViewMath 纯函数（组件与测试同源）。
 */
import type { PDFDocumentProxy } from 'pdfjs-dist'
import { useEffect, useRef, useState } from 'react'
import styled from 'styled-components'

import { getPdfLoadState, loadPdfJs, subscribePdfLoadState, type PdfLoadState } from './pdfjsLoader'
import { PDF_DEFAULT_ZOOM, clampPageNumber, fitWidthScale, zoomIn, zoomOut } from './pdfViewMath'
import type { IdePanelFileView } from './idePanelStore'

type PdfStatus = 'loading' | 'ready' | 'error'

/** base64 → Uint8Array（逐字节，避免 atob 的 latin1 字符串被当 UTF-8 破坏）。 */
export function decodeBase64ToBytes(base64: string): Uint8Array {
  const binary = atob(base64)
  const bytes = new Uint8Array(binary.length)
  for (let i = 0; i < binary.length; i += 1) bytes[i] = binary.charCodeAt(i)
  return bytes
}

export interface PdfViewerProps {
  file: IdePanelFileView
}

export function PdfViewer({ file }: PdfViewerProps) {
  const [loadState, setLoadState] = useState<PdfLoadState>(getPdfLoadState)
  const [status, setStatus] = useState<PdfStatus>('loading')
  const [error, setError] = useState<string | null>(null)
  const [pdf, setPdf] = useState<PDFDocumentProxy | null>(null)
  const [numPages, setNumPages] = useState(0)
  const [page, setPage] = useState(1)
  const [pageInput, setPageInput] = useState('1')
  const [scale, setScale] = useState(PDF_DEFAULT_ZOOM)
  // 高 DPI：canvas 位图须按物理像素（viewport * devicePixelRatio）光栅化，否则 DPR>1
  // （缩放屏 / 应用 zoomFactor）下位图被浏览器放大 → 糊。dpr 纳入渲染 effect 依赖。
  const [dpr, setDpr] = useState(() => (typeof window !== 'undefined' && window.devicePixelRatio) || 1)
  const [baseWidth, setBaseWidth] = useState(0)
  const [reloadNonce, setReloadNonce] = useState(0)

  const containerRef = useRef<HTMLDivElement | null>(null)
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const renderTaskRef = useRef<{ cancel?: () => void } | null>(null)

  // loader 降级态订阅（worker 降级横幅）。
  useEffect(() => {
    setLoadState(getPdfLoadState())
    return subscribePdfLoadState(setLoadState)
  }, [])

  // 高 DPI 自适应：监听当前 DPR 对应的 resolution 媒体查询——拖到不同 DPI 屏 / 改应用
  // zoomFactor 时更新 dpr state 触发重渲染（位图尺寸与 transform 随之刷新）。
  // 依赖 dpr：dpr 变化后用新值重建查询并重挂监听；卸载移除监听器。
  useEffect(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return
    const mql = window.matchMedia(`(resolution: ${dpr}dppx)`)
    const onChange = (): void => {
      setDpr((typeof window !== 'undefined' && window.devicePixelRatio) || 1)
    }
    if (typeof mql.addEventListener === 'function') {
      mql.addEventListener('change', onChange)
      return () => mql.removeEventListener('change', onChange)
    }
    // 旧实现兜底（部分环境仅有 addListener/removeListener）
    mql.addListener(onChange)
    return () => mql.removeListener(onChange)
  }, [dpr])

  // 文档加载：pdfBase64 / 文件身份变化或显式重试 → 重读。
  useEffect(() => {
    let cancelled = false
    let doc: PDFDocumentProxy | null = null
    setStatus('loading')
    setError(null)
    setPdf(null)
    setNumPages(0)
    setPage(1)

    const base64 = file.pdfBase64
    if (!base64) {
      setStatus('error')
      setError('无法加载 PDF（缺少文件数据）')
      return
    }

    void (async () => {
      try {
        const pdfjs = await loadPdfJs()
        if (cancelled) return
        const data = decodeBase64ToBytes(base64)
        const loadingTask = pdfjs.getDocument({ data })
        doc = await loadingTask.promise
        if (cancelled) {
          void doc?.destroy?.()
          return
        }
        setPdf(doc)
        setNumPages(doc.numPages)
        setPage(clampPageNumber(1, doc.numPages))
        setStatus('ready')
        setLoadState(getPdfLoadState())
      } catch (err) {
        if (cancelled) return
        setStatus('error')
        setError(err instanceof Error ? err.message : String(err))
      }
    })()

    return () => {
      cancelled = true
      try {
        renderTaskRef.current?.cancel?.()
      } catch {
        // 取消瞬时任务失败可忽略（文档销毁兜底）
      }
      renderTaskRef.current = null
      if (doc) void doc.destroy?.()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [file.pdfBase64, file.path, file.hash, reloadNonce])

  // 当前页渲染：page / scale / 文档变化 → 重绘。
  useEffect(() => {
    if (status !== 'ready' || !pdf) return
    const canvas = canvasRef.current
    if (!canvas) return
    let cancelled = false

    void (async () => {
      try {
        const pageProxy = await pdf.getPage(page)
        if (cancelled) return
        const baseViewport = pageProxy.getViewport({ scale: 1 })
        setBaseWidth(baseViewport.width)
        const viewport = pageProxy.getViewport({ scale })
        // 高 DPI（pdf.js 官方范式）：位图 = viewport * outputScale（物理像素）；
        // CSS 逻辑尺寸 = viewport（否则 DPR>1 时浏览器放大位图 → 糊）。
        const outputScale = dpr > 0 ? dpr : 1
        canvas.width = Math.max(1, Math.floor(viewport.width * outputScale))
        canvas.height = Math.max(1, Math.floor(viewport.height * outputScale))
        canvas.style.width = `${Math.floor(viewport.width)}px`
        canvas.style.height = `${Math.floor(viewport.height)}px`
        const ctx = canvas.getContext('2d')
        // null 守卫：jsdom / 无 2d 上下文 → 跳过像素渲染（页码/工具条照常）。
        if (!ctx) return
        try {
          renderTaskRef.current?.cancel?.()
        } catch {
          // 上一渲染任务取消失败可忽略
        }
        const task = pageProxy.render({
          canvasContext: ctx,
          canvas,
          viewport,
          // 位图已乘 outputScale，渲染上下文同步缩放；DPR=1 时不传（等价 1x）。
          transform: outputScale !== 1 ? [outputScale, 0, 0, outputScale, 0, 0] : undefined
        })
        renderTaskRef.current = task
        await task.promise
      } catch (err) {
        // 渲染取消（RenderingCancelledException）/ 卸载竞态 → 忽略；其余静默降级
        if (!cancelled) console.warn('[IDE_PANEL_PDF_RENDER_FAILED]', err)
      }
    })()

    return () => {
      cancelled = true
      try {
        renderTaskRef.current?.cancel?.()
      } catch {
        // 取消瞬时任务失败可忽略
      }
    }
  }, [pdf, page, scale, status, dpr])

  // 页码输入与状态同步。
  useEffect(() => {
    setPageInput(String(page))
  }, [page])

  const goPrev = () => setPage((p) => clampPageNumber(p - 1, numPages))
  const goNext = () => setPage((p) => clampPageNumber(p + 1, numPages))
  const commitPageInput = (raw: string) => {
    setPageInput(raw)
    if (/^\d+$/.test(raw.trim())) {
      setPage(clampPageNumber(Number.parseInt(raw, 10), numPages))
    }
  }
  const handleFitWidth = () => {
    const width = containerRef.current?.clientWidth ?? 0
    setScale(fitWidthScale(width, baseWidth))
  }
  const retry = () => setReloadNonce((n) => n + 1)

  const pageLabel = numPages > 0 ? `第 ${page} / ${numPages} 页` : '—'

  return (
    <PdfViewerRoot
      ref={containerRef}
      data-testid="ide-panel-pdf-viewer"
      data-page={page}
      data-num-pages={numPages}
      data-zoom={String(scale)}>
      {loadState.workerDegraded && (
        <PdfDegraded data-testid="ide-panel-pdf-degraded" title={loadState.error ?? ''}>
          PDF worker 降级
        </PdfDegraded>
      )}
      <PdfToolbar>
        <ToolButton data-testid="ide-panel-pdf-prev" onClick={goPrev} disabled={numPages === 0 || page <= 1} title="上一页">
          上一页
        </ToolButton>
        <PageInput
          data-testid="ide-panel-pdf-page-input"
          type="text"
          inputMode="numeric"
          value={pageInput}
          onChange={(e) => commitPageInput(e.target.value)}
          aria-label="页码"
        />
        <PageIndicator data-testid="ide-panel-pdf-page-indicator">{pageLabel}</PageIndicator>
        <ToolButton
          data-testid="ide-panel-pdf-next"
          onClick={goNext}
          disabled={numPages === 0 || page >= numPages}
          title="下一页">
          下一页
        </ToolButton>
        <ToolButton data-testid="ide-panel-pdf-zoom-out" onClick={() => setScale(zoomOut(scale))} title="缩小">
          缩小
        </ToolButton>
        <ZoomLevel data-testid="ide-panel-pdf-zoom-level">{Math.round(scale * 100)}%</ZoomLevel>
        <ToolButton data-testid="ide-panel-pdf-zoom-in" onClick={() => setScale(zoomIn(scale))} title="放大">
          放大
        </ToolButton>
        <ToolButton data-testid="ide-panel-pdf-fit-width" onClick={handleFitWidth} title="适配宽度">
          适配宽度
        </ToolButton>
      </PdfToolbar>
      <PdfBody>
        {status === 'loading' && <PdfHint data-testid="ide-panel-pdf-loading">正在加载 PDF…</PdfHint>}
        {status === 'error' && (
          <PdfErrorBox data-testid="ide-panel-pdf-error">
            <span>无法打开 PDF</span>
            <PdfErrorDetail>{error}</PdfErrorDetail>
            <ToolButton data-testid="ide-panel-pdf-retry" onClick={retry}>
              重试
            </ToolButton>
          </PdfErrorBox>
        )}
        <PdfCanvas
          ref={canvasRef}
          data-testid="ide-panel-pdf-canvas"
          style={{ display: status === 'ready' ? 'block' : 'none' }}
        />
      </PdfBody>
    </PdfViewerRoot>
  )
}

const PdfViewerRoot = styled.div`
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  background: var(--color-background);
`

const PdfDegraded = styled.div`
  flex-shrink: 0;
  font-size: 10px;
  color: #d97706;
  border-bottom: 0.5px solid var(--color-border);
  background: rgba(217, 119, 6, 0.08);
  padding: 2px 10px;
`

const PdfToolbar = styled.div`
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

const PageInput = styled.input`
  width: 44px;
  font-size: 11px;
  text-align: center;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  background: transparent;
  color: var(--color-text-1);
  padding: 1px 4px;
`

const PageIndicator = styled.span`
  font-size: 11px;
  color: var(--color-text-2);
  white-space: nowrap;
`

const ZoomLevel = styled.span`
  font-size: 11px;
  color: var(--color-text-2);
  min-width: 36px;
  text-align: center;
`

const PdfBody = styled.div`
  flex: 1;
  min-height: 0;
  overflow: auto;
  display: flex;
  align-items: flex-start;
  justify-content: center;
  padding: 12px;
`

const PdfCanvas = styled.canvas`
  display: block;
  box-shadow: 0 0 8px rgba(0, 0, 0, 0.35);
  background: #fff;
`

const PdfHint = styled.div`
  color: var(--color-text-2);
  font-size: 12px;
`

const PdfErrorBox = styled.div`
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 12px;
  color: var(--color-text-2);
  font-size: 12px;
`

const PdfErrorDetail = styled.span`
  font-size: 10px;
  color: var(--color-text-3, var(--color-text-2));
  max-width: 360px;
  word-break: break-all;
`
