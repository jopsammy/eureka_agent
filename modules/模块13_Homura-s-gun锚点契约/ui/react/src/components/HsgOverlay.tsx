/**
 * H-13a · overlay shell。
 *
 * - `role=dialog aria-modal`，`data-hsg-overlay`，z-index 2100（低于终止确认 3000）；
 * - 默认全屏；X (`data-hsg-close`) 与 Esc 关闭；关闭后由 HsgEntry 归还焦点；
 * - 内部 loading / error / empty / refresh；局部 error boundary 不炸主聊天；
 * - 不依赖 8779：默认消费 bundled `hsg-ui-snapshot/v1`。
 */
import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type CSSProperties
} from 'react'
import styled from 'styled-components'
import { HSG, HSG_FONT, HSG_OVERLAY_Z } from '../theme'
import type { HsgSnapshotLoader, HsgUiSnapshot, HsgViewKind, HsgZoomLevel } from '../types'
import {
  createUiState,
  drillDown,
  goBack,
  resetView,
  setView,
  setZoom,
  VIEW_KINDS,
  VIEW_META,
  zoomBy,
  type UiState
} from '../state'
import { buildSceneSafe } from '../scene'
import {
  assertSnapshot,
  getBundledSnapshot,
  isArchiveRender,
  selectRenderSnapshot,
  SnapshotContractError
} from '../snapshot'
import { HsgErrorBoundary } from './ErrorBoundary'
import { HudBottom, HudToolbar, HudTop } from './Hud'
import { HsgStage } from './HsgStage'
import { DetailPanel } from './DetailPanel'
import { PushBanner } from './PushBanner'

export interface HsgOverlayProps {
  onClose: () => void
  className?: string
  /** 测试/宿主注入；缺省使用 bundled H-13c 快照。 */
  snapshot?: HsgUiSnapshot
  /** 测试/宿主注入的加载器（刷新会再次调用）。 */
  loader?: HsgSnapshotLoader
}

type LoadStatus = 'loading' | 'ready' | 'error'

const SCENE_WIDTH = 1000
const SCENE_HEIGHT = 620

const defaultLoader: HsgSnapshotLoader = async () => getBundledSnapshot()

export function HsgOverlay({ onClose, className, snapshot, loader }: HsgOverlayProps) {
  const [data, setData] = useState<HsgUiSnapshot | null>(null)
  const [status, setStatus] = useState<LoadStatus>('loading')
  const [error, setError] = useState<string | null>(null)
  const [refreshKey, setRefreshKey] = useState(0)
  const [ui, setUi] = useState<UiState>(() => createUiState())
  const closeRef = useRef<HTMLButtonElement | null>(null)

  // 初始焦点放在关闭钮（对话框入口）；Esc 可直接退出。
  useEffect(() => {
    closeRef.current?.focus()
  }, [])

  // 打开期间锁定宿主滚动；关闭即恢复。
  useEffect(() => {
    const previous = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.body.style.overflow = previous
    }
  }, [])

  // 加载 / 刷新（refreshKey 变化 => 重新调用 loader）。
  useEffect(() => {
    let cancelled = false
    setStatus('loading')
    setError(null)
    const run = async (): Promise<void> => {
      try {
        const next = snapshot ?? (await (loader ?? defaultLoader)())
        assertSnapshot(next)
        if (cancelled) return
        setData(next)
        setStatus('ready')
        setUi((prev) => {
          // 刷新不重置人当前视图；初次加载使用快照默认星座 / 远景。
          if (data === null) return createUiState()
          return prev
        })
      } catch (cause) {
        if (cancelled) return
        const message =
          cause instanceof SnapshotContractError
            ? `${cause.message}（快照缺失/违约是阻断条件，不使用 fixture 顶替）`
            : cause instanceof Error
              ? cause.message
              : String(cause)
        setStatus('error')
        setError(message)
      }
    }
    void run()
    return () => {
      cancelled = true
    }
    // data 只在首次加载判定时读取，不参与依赖。
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [snapshot, loader, refreshKey])

  // Esc 关闭 + 1–5 / +/- / 0 快捷操作。
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent): void => {
      if (event.key === 'Escape') {
        event.preventDefault()
        event.stopPropagation()
        onClose()
        return
      }
      const index = Number(event.key) - 1
      if (index >= 0 && index < VIEW_KINDS.length) {
        event.preventDefault()
        setUi((prev) => setView(prev, VIEW_KINDS[index]))
        return
      }
      if (event.key === '+' || event.key === '=') {
        event.preventDefault()
        setUi((prev) => zoomBy(prev, 1))
      } else if (event.key === '-' || event.key === '_') {
        event.preventDefault()
        setUi((prev) => zoomBy(prev, -1))
      } else if (event.key === '0') {
        event.preventDefault()
        setUi((prev) => resetView(prev))
      }
    }
    window.addEventListener('keydown', onKeyDown, true)
    return () => window.removeEventListener('keydown', onKeyDown, true)
  }, [onClose])

  const archived = isArchiveRender(data)
  const renderSnapshot = useMemo(
    () => (data ? selectRenderSnapshot(data) : null),
    [data]
  )

  const scene = useMemo(() => {
    if (!renderSnapshot) return null
    return buildSceneSafe(renderSnapshot, ui, { width: SCENE_WIDTH, height: SCENE_HEIGHT })
  }, [renderSnapshot, ui])

  const handleDrill = useCallback((node: { id: string; label: string; kind: string }) => {
    setUi((prev) => drillDown(prev, node))
  }, [])

  const handlePushItem = useCallback(
    (key: string) => {
      if (!renderSnapshot) return
      const graph = renderSnapshot.views.constellation
      const node = (graph?.nodes ?? []).find((item) => item.id === `cluster:${key}`)
      setUi((prev) => {
        const next = prev.view === 'constellation' ? prev : setView(prev, 'constellation')
        return node ? drillDown(next, node) : next
      })
    },
    [renderSnapshot]
  )

  const handleMember = useCallback((id: string, label: string, kind: string) => {
    setUi((prev) => drillDown(prev, { id, label, kind }))
  }, [])

  const handleView = useCallback((kind: HsgViewKind) => {
    setUi((prev) => setView(prev, kind))
  }, [])

  const handleZoom = useCallback((level: HsgZoomLevel) => {
    setUi((prev) => setZoom(prev, level))
  }, [])

  const handleBack = useCallback(() => {
    setUi((prev) => goBack(prev))
  }, [])

  const handleReset = useCallback(() => {
    setUi((prev) => resetView(prev))
  }, [])

  const refresh = useCallback(() => setRefreshKey((value) => value + 1), [])

  const tabs = scene?.tabs ?? fallbackTabs(ui.view)
  const overlayStyle = { zIndex: HSG_OVERLAY_Z } as CSSProperties
  const activeCount = data?.counts.active ?? null
  const archivedCount = data?.counts.archived ?? null
  const archiveTotal = data?.archive?.total ?? null
  const archiveRoot = data?.archive?.root ?? null

  return (
    <Overlay
      data-hsg-overlay="true"
      data-hsg-state={status}
      data-hsg-z={HSG_OVERLAY_Z}
      data-hsg-view={ui.view}
      data-hsg-zoom={ui.zoom}
      data-hsg-selected={ui.selectedId ?? ''}
      data-hsg-source={data?.source ?? 'pending'}
      data-hsg-seq={data ? String(data.seq) : undefined}
      data-hsg-generated-at={data?.generated_at}
      data-hsg-active-count={activeCount ?? undefined}
      data-hsg-archived-count={archivedCount ?? undefined}
      data-hsg-archived={archived ? 'true' : 'false'}
      data-hsg-archive-total={archiveTotal ?? undefined}
      data-hsg-archive-root={archiveRoot ?? undefined}
      role="dialog"
      aria-modal="true"
      aria-label="Homura-s-gun 宝石星座"
      className={className}
      style={overlayStyle}>
      <HsgErrorBoundary onClose={onClose}>
        <HudTop
          snapshot={data}
          loading={status === 'loading'}
          closeRef={closeRef}
          onClose={onClose}
          onRefresh={refresh}
          archiveTotal={archiveTotal}
          archiveRoot={archiveRoot}
        />
        {scene ? (
          <HudToolbar
            tabs={tabs}
            view={ui.view}
            zoom={ui.zoom}
            canGoBack={ui.trail.length > 0 || ui.selectedId !== null}
            breadcrumb={scene.breadcrumb}
            onView={handleView}
            onZoom={handleZoom}
            onBack={handleBack}
            onReset={handleReset}
          />
        ) : null}

        {status === 'loading' && !data ? (
          <Loading data-hsg-loading="true">
            <Spinner aria-hidden="true" />
            <span>正在读取 bundled hsg-ui-snapshot/v1…</span>
          </Loading>
        ) : status === 'error' ? (
          <ErrorPanel data-hsg-error="true" role="alert">
            <strong>快照不可用</strong>
            <span>{error}</span>
            <Retry type="button" data-hsg-retry="true" onClick={refresh}>
              重试
            </Retry>
          </ErrorPanel>
        ) : data && scene ? (
          <>
            {archived ? (
              <ArchiveBanner data-hsg-archive-banner="true">
                <strong data-hsg-archive-label="true">
                  归档（非活跃）· {archiveTotal ?? data.counts.archived}
                </strong>
                <span data-hsg-archive-root={archiveRoot ?? undefined}>
                  archive root: {archiveRoot ?? '—'}
                </span>
              </ArchiveBanner>
            ) : data.counts.active === 0 ? (
              <NoActive data-hsg-no-active-body="true">
                无活跃锚点 / 归档 {data.counts.archived}
              </NoActive>
            ) : null}
            {/* 归档只读：不展示 active push 的 meaning/action。 */}
            {archived ? null : <PushBanner push={scene.push} onItem={handlePushItem} />}
            <Workspace>
              <StageWrap>
                <HsgStage scene={scene} onDrill={handleDrill} archived={archived} />
                <BudgetRow data-hsg-budget-row="true">
                  <span>{scene.budget.text || '全部对象已展开'}</span>
                  <span data-hsg-omitted={scene.budget.omitted ?? ''}>
                    已省略 {scene.budget.omitted ?? '—'}
                  </span>
                </BudgetRow>
              </StageWrap>
              <DetailPanel
                detail={scene.detail}
                onDrillMember={handleMember}
                archived={archived}
              />
            </Workspace>
          </>
        ) : null}

        <HudBottom
          snapshot={data}
          scene={scene}
          view={ui.view}
          loading={status === 'loading'}
          error={status === 'error' ? error : null}
          archived={archived}
          archiveTotal={archiveTotal}
          archiveRoot={archiveRoot}
        />
      </HsgErrorBoundary>
    </Overlay>
  )
}

function fallbackTabs(active: HsgViewKind) {
  return VIEW_META.map((meta) => ({
    kind: meta.kind,
    label: meta.label,
    hint: meta.hint,
    active: meta.kind === active,
    nodeCount: null,
    omitted: null
  }))
}

const Overlay = styled.div`
  position: fixed;
  inset: 0;
  z-index: ${HSG_OVERLAY_Z};
  display: flex;
  flex-direction: column;
  background:
    radial-gradient(1200px 700px at 20% -10%, rgba(88, 120, 255, 0.2), transparent 60%),
    radial-gradient(900px 600px at 110% 10%, rgba(190, 90, 255, 0.14), transparent 60%),
    linear-gradient(160deg, ${HSG.bg}, ${HSG.bg2} 60%, #050813);
  color: ${HSG.text};
  font-family: ${HSG_FONT};
`
const Workspace = styled.main`
  display: flex;
  flex: 1 1 auto;
  gap: 12px;
  min-height: 0;
  padding: 10px 14px;
`
const StageWrap = styled.section`
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
  min-height: 0;
`
const BudgetRow = styled.div`
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex: none;
  min-height: 16px;
  color: ${HSG.muted};
  font-size: 10px;
`
const NoActive = styled.div`
  flex: none;
  margin: 6px 14px 0;
  padding: 6px 10px;
  border: 1px solid rgba(251, 191, 36, 0.45);
  border-radius: 9px;
  background: rgba(251, 191, 36, 0.08);
  color: ${HSG.warn};
  font-size: 11.5px;
  font-weight: 600;
`
const ArchiveBanner = styled.div`
  display: flex;
  align-items: baseline;
  gap: 10px;
  flex: none;
  margin: 6px 14px 0;
  padding: 6px 10px;
  border: 1px solid rgba(251, 191, 36, 0.5);
  border-radius: 9px;
  background: rgba(251, 191, 36, 0.08);
  color: ${HSG.warn};
  font-size: 11.5px;

  strong {
    font-weight: 650;
  }
  span {
    color: ${HSG.muted};
    font-family: ${HSG_FONT};
    font-size: 9.5px;
    word-break: break-all;
  }
`
const Loading = styled.div`
  display: grid;
  place-items: center;
  align-content: center;
  gap: 10px;
  flex: 1 1 auto;
  color: ${HSG.muted};
  font-size: 12px;
`
const Spinner = styled.span`
  width: 26px;
  height: 26px;
  border-radius: 50%;
  border: 2px solid rgba(138, 180, 255, 0.24);
  border-top-color: ${HSG.accent};
  animation: hsg-spin 900ms linear infinite;

  @keyframes hsg-spin {
    to {
      transform: rotate(360deg);
    }
  }
  @media (prefers-reduced-motion: reduce) {
    animation: none;
  }
`
const ErrorPanel = styled.div`
  display: grid;
  place-items: center;
  align-content: center;
  gap: 8px;
  flex: 1 1 auto;
  padding: 24px;
  color: #ffd9df;
  font-size: 12px;
  strong {
    color: ${HSG.critical};
    font-size: 14px;
  }
  span {
    max-width: 560px;
    text-align: center;
    font-family: ${HSG_FONT};
    opacity: 0.86;
  }
`
const Retry = styled.button`
  border: 1px solid rgba(248, 113, 113, 0.55);
  border-radius: 8px;
  background: rgba(248, 113, 113, 0.12);
  color: ${HSG.text};
  font-size: 11px;
  padding: 5px 12px;
  cursor: pointer;
  &:hover {
    border-color: ${HSG.critical};
  }
`
