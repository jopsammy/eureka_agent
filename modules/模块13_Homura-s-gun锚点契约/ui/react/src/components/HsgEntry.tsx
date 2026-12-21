/**
 * V2a · 全局进展锚点星轨图入口。
 *
 * `madokaEnabled === true` 才渲染 trigger；overlay 承载真实管线页
 * (`http://127.0.0.1:8779/`) 的 iframe 与一个角落关闭按钮。
 * 默认入口 = serve.py 的静态页（v3 快照：计数由当前扫描的机械头推导；
 * 2026-11-20 批次为 global 135 / unclosed 19 / archive 116，rings 30/18/1，archive band 86）。
 * live 诊断仍可手动打开 `http://127.0.0.1:8779/?source=prokaryon`（bridge 空态显式
 * 标注 "确认空（0）"，不回退、不伪装成有数据）。
 * 页面与宿主通过 `hsg:*` postMessage 协议通信：ready / close / open-document /
 * refreshed。IDE 不可用时页面只复制路径，不新开窗口。
 */
import { useCallback, useEffect, useRef, useState, type Ref } from 'react'
import type {
  HsgOpenDocumentResult,
  HsgSnapshotLoader,
  HsgSummary,
  HsgTriggerState,
  HsgUiSnapshot
} from '../types'
import { HSG, HSG_FONT, HSG_OVERLAY_Z } from '../theme'
import { HsgButton } from './HsgButton'

export interface HsgEntryProps {
  madokaEnabled?: boolean
  className?: string
  buttonRef?: Ref<HTMLButtonElement>
  /** 保留（不再使用）：历史快照注入点。 */
  snapshot?: HsgUiSnapshot
  /** 保留（不再使用）：历史加载器注入点。 */
  loader?: HsgSnapshotLoader
  /** 宿主回调：把仓库相对路径交给 IDE 面板定位。 */
  onOpenDocument?: (path: string, repoRoot?: string) => HsgOpenDocumentResult
  /**
   * 星轨页未启动时的自愈重探基准间隔（ms）。
   * 失败后按此基准温和退避重探（上限 5000ms），成功后停止；默认 1500。
   * 仅用于可测性（测试传小值），不改变既有对外必填 props。
   */
  summaryRetryMs?: number
  /** 当前工程仓绝对路径；携带 `?repo=` 给 HSG 服务，按仓返回数据。 */
  repoRoot?: string
  /** HSG 服务基地址（如 http://127.0.0.1:8779/）；缺省 8779（向后兼容）。 */
  hsgBaseUrl?: string
}

// 默认静态入口（计数随扫描推导）；`?source=prokaryon` 仅供显式 live 诊断，不作默认。
const DEFAULT_PAGE_URL = 'http://127.0.0.1:8779/'

function normalizeBaseUrl(raw?: string): string {
  const value = (raw ?? '').trim()
  if (!value) return DEFAULT_PAGE_URL
  try {
    const parsed = new URL(value)
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') return DEFAULT_PAGE_URL
    return parsed.toString().endsWith('/') ? parsed.toString() : `${parsed.toString()}/`
  } catch {
    return DEFAULT_PAGE_URL
  }
}

const PAGE_TITLE = '全局进展锚点星轨图'
const READY_TIMEOUT_MS = 6000
const SUMMARY_TIMEOUT_MS = 4000
// GN1 · 星轨页未启动粘滞态自愈：失败后按基准间隔重探，温和退避到上限。
const SUMMARY_RETRY_MS = 1500
const SUMMARY_RETRY_MAX_MS = 5000
// 稳定 marker：group lead 构建后对 ui/dist / out/renderer grep 该串，验证自愈逻辑已进包。
const SELFHEAL_MARKER = 'hsg-selfheal-v2'
const PROTOCOL_V = 1

type PageState = 'loading' | 'ready' | 'timeout'
type SummaryState = 'loading' | 'ready' | 'unreachable'

function assignRef(ref: Ref<HTMLButtonElement> | undefined, node: HTMLButtonElement | null): void {
  if (!ref) return
  if (typeof ref === 'function') {
    ref(node)
    return
  }
  ;(ref as { current: HTMLButtonElement | null }).current = node
}

function asSummary(raw: unknown): HsgSummary | null {
  if (!raw || typeof raw !== 'object') return null
  const value = raw as Record<string, unknown>
  return {
    schema: 'hsg-summary/v1',
    scope: typeof value.scope === 'string' ? value.scope : null,
    generated_at: typeof value.generated_at === 'string' ? value.generated_at : null,
    claims: Number(value.claims) || 0,
    settled: Number(value.settled ?? value.closed) || 0,
    open: Number(value.open) || 0,
    unknown: Number(value.unknown) || 0,
    conflict: Number(value.conflict) || 0,
    critical_clusters: Array.isArray(value.critical_clusters)
      ? (value.critical_clusters as HsgSummary['critical_clusters'])
      : [],
    oracle:
      value.oracle && typeof value.oracle === 'object'
        ? (value.oracle as HsgSummary['oracle'])
        : { status: 'unknown' }
  }
}

export function HsgEntry({
  madokaEnabled,
  className,
  buttonRef,
  onOpenDocument,
  summaryRetryMs,
  repoRoot,
  hsgBaseUrl
}: HsgEntryProps) {
  const baseUrl = normalizeBaseUrl(hsgBaseUrl)
  const repo = (repoRoot ?? '').trim()
  const pageUrl = repo ? `${baseUrl}?repo=${encodeURIComponent(repo)}` : baseUrl
  const pageOrigin = new URL(baseUrl).origin
  const summaryUrl = repo
    ? `${pageOrigin}/api/summary?repo=${encodeURIComponent(repo)}`
    : `${pageOrigin}/api/summary`
  const [open, setOpen] = useState(false)
  const [pageState, setPageState] = useState<PageState>('loading')
  const [frameNonce, setFrameNonce] = useState(0)
  const [summary, setSummary] = useState<HsgSummary | null>(null)
  const [summaryState, setSummaryState] = useState<SummaryState>('loading')
  const [message, setMessage] = useState('')

  const internalRef = useRef<HTMLButtonElement | null>(null)
  const iframeRef = useRef<HTMLIFrameElement | null>(null)
  const closeRef = useRef<HTMLButtonElement | null>(null)
  const readyTimerRef = useRef<number | null>(null)
  const messageTimerRef = useRef<number | null>(null)
  // GN1 自愈：重探定时器 / 退避步数 / 卸载守卫 / 可被定时器回调的探测入口。
  const retryTimerRef = useRef<number | null>(null)
  const retryStepRef = useRef(0)
  const disposedRef = useRef(false)
  const probeRef = useRef<() => void>(() => undefined)
  const summarySeqRef = useRef(0)

  const setRef = useCallback(
    (node: HTMLButtonElement | null) => {
      internalRef.current = node
      assignRef(buttonRef, node)
    },
    [buttonRef]
  )

  const clearReadyTimer = useCallback(() => {
    if (readyTimerRef.current !== null) {
      window.clearTimeout(readyTimerRef.current)
      readyTimerRef.current = null
    }
  }, [])

  const clearRetryTimer = useCallback(() => {
    if (retryTimerRef.current !== null) {
      window.clearTimeout(retryTimerRef.current)
      retryTimerRef.current = null
    }
  }, [])

  const showMessage = useCallback((text: string) => {
    setMessage(text)
    if (messageTimerRef.current !== null) window.clearTimeout(messageTimerRef.current)
    messageTimerRef.current = window.setTimeout(() => setMessage(''), 4200)
  }, [])

  const handleClose = useCallback(() => {
    setOpen(false)
    internalRef.current?.focus()
  }, [])

  // 自愈重探调度：单发 setTimeout（非无界 setInterval），到 ready / 卸载即停。
  const scheduleRetry = useCallback(() => {
    if (disposedRef.current) return
    if (retryTimerRef.current !== null) return
    const base = summaryRetryMs && summaryRetryMs > 0 ? summaryRetryMs : SUMMARY_RETRY_MS
    const delay = Math.max(base, Math.min(base * 2 ** retryStepRef.current, SUMMARY_RETRY_MAX_MS))
    retryTimerRef.current = window.setTimeout(() => {
      retryTimerRef.current = null
      retryStepRef.current += 1
      probeRef.current()
    }, delay)
  }, [summaryRetryMs])

  const loadSummary = useCallback(() => {
    clearRetryTimer()
    const seq = summarySeqRef.current + 1
    summarySeqRef.current = seq
    if (typeof fetch !== 'function') {
      setSummaryState('unreachable')
      scheduleRetry()
      return
    }
    const controller = typeof AbortController !== 'undefined' ? new AbortController() : null
    const timer = window.setTimeout(() => controller?.abort(), SUMMARY_TIMEOUT_MS)
    fetch(summaryUrl, { cache: 'no-store', signal: controller ? controller.signal : undefined })
      .then((response) => {
        if (!response.ok) throw new Error(`summary HTTP ${response.status}`)
        return response.json()
      })
      .then((data) => {
        const next = asSummary(data)
        if (!next) throw new Error('bad summary shape')
        if (disposedRef.current || seq !== summarySeqRef.current) return
        setSummary(next)
        setSummaryState('ready')
        retryStepRef.current = 0
        clearRetryTimer()
      })
      .catch(() => {
        if (disposedRef.current || seq !== summarySeqRef.current) return
        setSummaryState('unreachable')
        scheduleRetry()
      })
      .finally(() => window.clearTimeout(timer))
  }, [clearRetryTimer, scheduleRetry, summaryUrl])

  useEffect(() => {
    probeRef.current = loadSummary
    return () => {
      probeRef.current = () => undefined
    }
  }, [loadSummary])

  useEffect(() => {
    retryStepRef.current = 0
    loadSummary()
  }, [loadSummary])

  useEffect(() => {
    if (!open) return
    setPageState('loading')
    // 打开即把焦点放到角落关闭按钮（Esc/键盘有出口）；ready 后再交给 iframe。
    closeRef.current?.focus()
    window.clearTimeout(readyTimerRef.current ?? undefined)
    readyTimerRef.current = window.setTimeout(() => {
      setPageState('timeout')
    }, READY_TIMEOUT_MS)
    return () => {
      clearReadyTimer()
    }
  }, [open, frameNonce, pageUrl, clearReadyTimer])

  useEffect(() => {
    if (!open) return
    const previous = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.body.style.overflow = previous
    }
  }, [open])

  useEffect(() => {
    if (!open) return
    const onKeyDown = (event: KeyboardEvent): void => {
      if (event.key === 'Escape') handleClose()
    }
    window.addEventListener('keydown', onKeyDown, true)
    return () => window.removeEventListener('keydown', onKeyDown, true)
  }, [open, handleClose])

  useEffect(() => {
    if (!open) return
    const onMessage = (event: MessageEvent): void => {
      const frame = iframeRef.current
      if (!frame || event.source !== frame.contentWindow) return
      if (event.origin !== pageOrigin) return
      const data = event.data as Record<string, unknown> | null
      if (!data || typeof data !== 'object' || data.v !== PROTOCOL_V) return

      if (data.type === 'hsg:ready') {
        clearReadyTimer()
        setPageState('ready')
        const next = asSummary(data.summary)
        if (next) {
          setSummary(next)
          setSummaryState('ready')
        }
        frame.focus()
        return
      }
      if (data.type === 'hsg:close') {
        handleClose()
        return
      }
      if (data.type === 'hsg:refreshed') {
        loadSummary()
        return
      }
      if (data.type === 'hsg:open-document') {
        const path = typeof data.path === 'string' ? data.path : ''
        const repoRoot =
          typeof data.repo_root === 'string' && data.repo_root ? data.repo_root : undefined
        let result: HsgOpenDocumentResult
        try {
          result = onOpenDocument
            ? onOpenDocument(path, repoRoot)
            : { ok: false, reason: 'ide_unavailable' }
        } catch (error) {
          result = { ok: false, reason: 'jump_failed' }
        }
        frame.contentWindow?.postMessage(
          {
            v: PROTOCOL_V,
            type: 'hsg:open-document-result',
            ok: result.ok,
            reason: result.reason,
            path,
            copied: !result.ok
          },
          pageOrigin
        )
        if (result.ok) {
          // 先回执、再卸载，保证页面能收到失败/成功结果。
          window.setTimeout(() => handleClose(), 0)
        }
      }
    }
    window.addEventListener('message', onMessage)
    return () => window.removeEventListener('message', onMessage)
  }, [open, onOpenDocument, handleClose, clearReadyTimer, loadSummary, pageOrigin])

  useEffect(() => {
    disposedRef.current = false
    return () => {
      disposedRef.current = true
      clearReadyTimer()
      clearRetryTimer()
      if (messageTimerRef.current !== null) window.clearTimeout(messageTimerRef.current)
    }
  }, [clearReadyTimer, clearRetryTimer])

  if (madokaEnabled !== true) return null

  const triggerState: HsgTriggerState =
    summaryState === 'unreachable' ? 'unreachable' : 'ready'

  const handleTrigger = (): void => {
    if (!open && summaryState === 'unreachable') {
      showMessage('星轨页未启动：请运行 serve.py')
      return
    }
    setOpen((value) => !value)
  }

  const handleFrameLoad = (): void => {
    iframeRef.current?.contentWindow?.postMessage(
      {
        v: PROTOCOL_V,
        type: 'hsg:host',
        capabilities: { openDocument: Boolean(onOpenDocument), close: true }
      },
      pageOrigin
    )
  }

  const retryHandshake = (): void => {
    setPageState('loading')
    setFrameNonce((value) => value + 1)
  }

  return (
    <>
      <HsgButton
        buttonRef={setRef}
        open={open}
        className={className}
        state={triggerState}
        summary={summary}
        message={message}
        onClick={handleTrigger}
      />
      {open ? (
        <div
          data-hsg-overlay="true"
          data-hsg-z={HSG_OVERLAY_Z}
          data-hsg-state={triggerState}
          data-hsg-selfheal={SELFHEAL_MARKER}
          role="dialog"
          aria-modal="true"
          aria-label={PAGE_TITLE}
          style={{
            position: 'fixed',
            inset: 0,
            zIndex: HSG_OVERLAY_Z,
            background: '#F3ECDF',
            fontFamily: HSG_FONT
          }}>
          <iframe
            key={frameNonce}
            ref={iframeRef}
            data-hsg-frame="true"
            src={pageUrl}
            title={PAGE_TITLE}
            onLoad={handleFrameLoad}
            style={{ width: '100%', height: '100%', border: 0, display: 'block' }}
          />
          <button
            ref={closeRef}
            type="button"
            data-hsg-close="true"
            aria-label="关闭星轨图"
            title="关闭星轨图"
            onClick={handleClose}
            style={{
              position: 'absolute',
              top: 10,
              right: 10,
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              width: 24,
              height: 24,
              padding: 0,
              border: '1px solid rgba(90, 74, 52, 0.24)',
              borderRadius: 6,
              background: 'rgba(247, 241, 229, 0.92)',
              color: '#5A4A34',
              fontSize: 14,
              lineHeight: 1,
              cursor: 'pointer'
            }}>
            ×
          </button>
          {pageState === 'timeout' ? (
            <div
              data-hsg-handshake="timeout"
              role="status"
              style={{
                position: 'absolute',
                left: 12,
                bottom: 12,
                display: 'inline-flex',
                alignItems: 'center',
                gap: 6,
                padding: '4px 8px',
                border: `1px solid ${HSG.panelBorder}`,
                borderRadius: 6,
                background: 'rgba(247, 241, 229, 0.96)',
                color: HSG.muted,
                fontSize: 11
              }}>
              <span>星轨页未响应</span>
              <button type="button" onClick={retryHandshake} style={{ color: HSG.accent }}>
                重试
              </button>
              <button type="button" onClick={handleClose} style={{ color: HSG.muted }}>
                关闭
              </button>
            </div>
          ) : null}
        </div>
      ) : null}
    </>
  )
}

export default HsgEntry
