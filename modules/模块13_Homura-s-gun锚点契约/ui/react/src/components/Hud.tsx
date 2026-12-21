/**
 * H-13a · HUD 顶 / 中工具条 / 底（顶/底对齐集群树 40px 单行语言）。
 *
 * 顶栏必须可见：brand、来源 badge（live|archive）、seq、generated_at、刷新、关闭。
 * 底栏：真实 counts（无活跃时明确「无活跃锚点 / 归档 N」）、预算/省略、图例、状态行。
 */
import type { Ref } from 'react'
import styled from 'styled-components'
import { HSG, HSG_FONT, HSG_HUD_HEIGHT, HSG_MONO } from '../theme'
import { ZOOM_META } from '../state'
import type { HsgUiSnapshot, HsgViewKind, HsgZoomLevel } from '../types'
import type { Scene, SceneBudget, SceneTab } from '../scene'
import { budgetLabel } from '../scene'

export interface HudTopProps {
  snapshot: HsgUiSnapshot | null
  loading: boolean
  closeRef?: Ref<HTMLButtonElement>
  onClose: () => void
  onRefresh: () => void
  archiveTotal?: number | null
  archiveRoot?: string | null
}

export function HudTop({
  snapshot,
  loading,
  closeRef,
  onClose,
  onRefresh,
  archiveTotal = null,
  archiveRoot = null
}: HudTopProps) {
  const source = snapshot?.source ?? null
  const generatedAt = snapshot?.generated_at ?? null
  const showArchive = source === 'archive' && archiveTotal !== null
  return (
    <TopBar data-hsg-hud="top" data-hsg-hud-height={HSG_HUD_HEIGHT}>
      <Brand>
        <BrandMark aria-hidden="true" />
        <BrandName>Homura-s-gun</BrandName>
        <BrandSub>宝石星座</BrandSub>
      </Brand>
      <TopMeta>
        <SourceBadge
          data-hsg-source={source ?? 'pending'}
          data-hsg-source-live={source === 'live' ? 'true' : 'false'}
          title={source === 'live' ? '实时快照' : source === 'archive' ? '归档快照' : '快照加载中'}>
          {source ?? (loading ? 'loading' : '—')}
        </SourceBadge>
        <MetaItem data-hsg-seq={snapshot ? String(snapshot.seq) : undefined} title="快照序号">
          seq {snapshot ? snapshot.seq : '—'}
        </MetaItem>
        <MetaItem
          data-hsg-generated-at={generatedAt ?? undefined}
          title={generatedAt ? `generated_at ${generatedAt}` : '尚未生成'}>
          {generatedAt ? formatGeneratedAt(generatedAt) : 'generated —'}
        </MetaItem>
        {showArchive ? (
          <>
            <ArchiveLabel data-hsg-archive-label="true" title="只读归档投影（非活跃）">
              归档（非活跃）· {archiveTotal}
            </ArchiveLabel>
            <ArchiveRoot
              data-hsg-archive-root={archiveRoot ?? undefined}
              title={archiveRoot ? `archive.root ${archiveRoot}` : 'archive.root 缺失'}>
              root {shortRoot(archiveRoot)}
            </ArchiveRoot>
          </>
        ) : null}
      </TopMeta>
      <TopActions>
        <SmallButton
          type="button"
          data-hsg-refresh="true"
          title="重新读取 bundled 快照"
          onClick={onRefresh}
          disabled={loading}>
          刷新
        </SmallButton>
        <CloseButton
          ref={closeRef}
          type="button"
          data-hsg-close="true"
          aria-label="关闭宝石星座"
          title="关闭（Esc）"
          onClick={onClose}>
          ×
        </CloseButton>
      </TopActions>
    </TopBar>
  )
}

export interface HudToolbarProps {
  tabs: SceneTab[]
  view: HsgViewKind
  zoom: HsgZoomLevel
  canGoBack: boolean
  breadcrumb: Scene['breadcrumb']
  onView: (kind: HsgViewKind) => void
  onZoom: (level: HsgZoomLevel) => void
  onBack: () => void
  onReset: () => void
}

export function HudToolbar({
  tabs,
  view,
  zoom,
  canGoBack,
  breadcrumb,
  onView,
  onZoom,
  onBack,
  onReset
}: HudToolbarProps) {
  return (
    <Toolbar data-hsg-toolbar="true">
      <ViewTabs role="tablist" aria-label="五视图">
        {tabs.map((tab) => (
          <ViewTab
            key={tab.kind}
            type="button"
            role="tab"
            data-hsg-view-tab={tab.kind}
            aria-selected={tab.active ? 'true' : 'false'}
            title={tab.hint}
            onClick={() => onView(tab.kind)}>
            <TabLabel>{tab.label}</TabLabel>
            <TabCount data-hsg-tab-count={tab.nodeCount === null ? '' : String(tab.nodeCount)}>
              {tab.nodeCount === null ? '—' : tab.nodeCount}
            </TabCount>
          </ViewTab>
        ))}
      </ViewTabs>
      <Crumbs data-hsg-breadcrumb="true">
        <CrumbButton type="button" onClick={onReset} title="回到顶层">
          全部
        </CrumbButton>
        {breadcrumb.map((entry, index) => (
          <CrumbPart key={`${entry.id}:${index}`}>
            <CrumbSep>›</CrumbSep>
            <span data-hsg-crumb-label={entry.label}>{entry.label}</span>
          </CrumbPart>
        ))}
      </Crumbs>
      <ZoomGroup aria-label="语义缩放">
        <BackButton type="button" data-hsg-back="true" disabled={!canGoBack} onClick={onBack}>
          返回
        </BackButton>
        {ZOOM_META.map((meta) => (
          <ZoomButton
            key={meta.level}
            type="button"
            data-hsg-zoom-button={meta.level}
            aria-pressed={zoom === meta.level ? 'true' : 'false'}
            title={meta.hint}
            onClick={() => onZoom(meta.level)}>
            {meta.label}
          </ZoomButton>
        ))}
      </ZoomGroup>
    </Toolbar>
  )
}

export interface HudBottomProps {
  snapshot: HsgUiSnapshot | null
  scene: Scene | null
  view: HsgViewKind
  loading: boolean
  error: string | null
  archived?: boolean
  archiveTotal?: number | null
  archiveRoot?: string | null
}

export function HudBottom({
  snapshot,
  scene,
  view,
  loading,
  error,
  archived = false,
  archiveTotal = null,
  archiveRoot = null
}: HudBottomProps) {
  const counts = snapshot?.counts ?? null
  const activeEmpty = counts !== null && counts.active === 0 && !archived
  return (
    <BottomBar data-hsg-hud="bottom" data-hsg-hud-height={HSG_HUD_HEIGHT}>
      <BottomGroup>
        {counts ? (
          <>
            <CountItem data-hsg-count-active={counts.active} title="活跃锚点数">
              活跃 {counts.active}
            </CountItem>
            <CountItem data-hsg-count-archived={counts.archived} title="归档锚点数">
              归档 {counts.archived}
            </CountItem>
            <CountItem data-hsg-count-total={counts.total} title="锚点总数">
              总 {counts.total}
            </CountItem>
          </>
        ) : (
          <CountItem>计数 —</CountItem>
        )}
        {archived ? (
          <>
            <ArchiveLabel data-hsg-archive-label="true" title="只读归档投影（非活跃）">
              归档（非活跃）· {archiveTotal ?? counts?.archived ?? '—'}
            </ArchiveLabel>
            <ArchiveRoot
              data-hsg-archive-root={archiveRoot ?? undefined}
              title={archiveRoot ? `archive.root ${archiveRoot}` : 'archive.root 缺失'}>
              root {shortRoot(archiveRoot)}
            </ArchiveRoot>
            <ActiveEmpty data-hsg-no-active="true">
              无活跃锚点 / 归档 {counts?.archived ?? '—'}
            </ActiveEmpty>
          </>
        ) : null}
        {activeEmpty ? (
          <ActiveEmpty data-hsg-no-active="true">无活跃锚点 / 归档 {counts?.archived ?? '—'}</ActiveEmpty>
        ) : null}
      </BottomGroup>
      <BottomGroup>
        <BudgetNote
          data-hsg-budget={scene?.budget.budget ?? ''}
          data-hsg-budget-omitted={scene?.budget.omitted ?? ''}
          data-hsg-over-budget={scene?.budget.over ? 'true' : 'false'}>
          {scene ? budgetLabel(scene.budget as SceneBudget) : '预算 —'}
        </BudgetNote>
        <LegendText data-hsg-legend="true">{legendFor(view)}</LegendText>
      </BottomGroup>
      <StatusText data-hsg-status="true">
        {loading
          ? '快照加载中…'
          : error
            ? `快照错误：${error}`
            : scene
              ? scene.statusLine
              : '快照未就绪'}
      </StatusText>
    </BottomBar>
  )
}

function formatGeneratedAt(value: string): string {
  const ms = Date.parse(value)
  if (!Number.isFinite(ms)) return `生成 ${value}`
  const date = new Date(ms)
  const pad = (n: number): string => String(n).padStart(2, '0')
  return `生成 ${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(
    date.getHours()
  )}:${pad(date.getMinutes())}`
}

function shortRoot(root: string | null): string {
  if (!root) return '—'
  const body = root.startsWith('sha256:') ? root.slice(7) : root
  return body.length > 14 ? `${body.slice(0, 8)}…${body.slice(-6)}` : body
}

function legendFor(view: HsgViewKind): string {
  switch (view) {
    case 'task':
      return '分层=范围深度 · 右移=子范围'
    case 'evidence':
      return '左=锚点 · 右=证据 · 虚线=缺失/过期'
    case 'time':
      return '横轴=时间 · 泳道=对象类型 · 顶部=回滚'
    case 'responsibility':
      return '列=owner/authority · 虚线环=冲突'
    case 'constellation':
    default:
      return '大小=影响 · 亮度=覆盖 · 脉冲=变化 · 虚线=缺失/过期'
  }
}

const TopBar = styled.header`
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 0 0 ${HSG_HUD_HEIGHT}px;
  min-height: ${HSG_HUD_HEIGHT}px;
  max-height: ${HSG_HUD_HEIGHT}px;
  padding: 0 10px 0 14px;
  border-bottom: 1px solid ${HSG.panelBorder};
  background: linear-gradient(180deg, rgba(16, 24, 48, 0.98), rgba(10, 17, 36, 0.94));
  color: ${HSG.text};
  font-family: ${HSG_FONT};
  overflow: hidden;
`
const Brand = styled.div`
  display: flex;
  align-items: baseline;
  gap: 7px;
  flex: none;
  white-space: nowrap;
`
const BrandMark = styled.span`
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: radial-gradient(circle at 32% 28%, #fff, #8ab4ff 30%, #6d28d9 64%, transparent 74%);
  box-shadow: 0 0 14px rgba(138, 180, 255, 0.7);
  align-self: center;
`
const BrandName = styled.span`
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.05em;
`
const BrandSub = styled.span`
  font-size: 10.5px;
  color: ${HSG.muted};
`
const TopMeta = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  overflow: hidden;
`
const SourceBadge = styled.span`
  flex: none;
  border: 1px solid rgba(138, 180, 255, 0.42);
  border-radius: 999px;
  padding: 2px 9px;
  font-size: 10px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #bfe0ff;

  &[data-hsg-source='archive'] {
    color: ${HSG.warn};
    border-color: rgba(251, 191, 36, 0.5);
  }
  &[data-hsg-source='live'] {
    color: ${HSG.ok};
    border-color: rgba(74, 222, 128, 0.5);
  }
  &[data-hsg-source='pending'] {
    color: ${HSG.muted};
    border-color: ${HSG.panelBorder};
  }
`
const MetaItem = styled.span`
  flex: none;
  color: ${HSG.muted};
  font-size: 10px;
  font-variant-numeric: tabular-nums;
  font-family: ${HSG_MONO};
  white-space: nowrap;
`
const ArchiveLabel = styled.span`
  flex: none;
  border: 1px solid rgba(251, 191, 36, 0.55);
  border-radius: 999px;
  padding: 2px 9px;
  color: ${HSG.warn};
  background: rgba(251, 191, 36, 0.08);
  font-size: 10px;
  font-weight: 600;
  white-space: nowrap;
`
const ArchiveRoot = styled.span`
  flex: 0 1 auto;
  min-width: 0;
  max-width: 220px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: rgba(142, 160, 200, 0.9);
  font-family: ${HSG_MONO};
  font-size: 9px;
`
const TopActions = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  margin-left: auto;
`
const SmallButton = styled.button`
  border: 1px solid ${HSG.panelBorder};
  border-radius: 7px;
  background: rgba(20, 30, 60, 0.72);
  color: ${HSG.text};
  font-size: 10.5px;
  padding: 3px 9px;
  cursor: pointer;
  &:hover:not(:disabled) {
    border-color: ${HSG.accent};
  }
  &:disabled {
    opacity: 0.45;
    cursor: default;
  }
`
const CloseButton = styled.button`
  display: grid;
  place-items: center;
  width: 28px;
  height: 28px;
  border: 1px solid ${HSG.panelBorder};
  border-radius: 8px;
  background: rgba(20, 30, 60, 0.72);
  color: ${HSG.text};
  font-size: 18px;
  line-height: 1;
  cursor: pointer;
  &:hover {
    border-color: ${HSG.critical};
    color: ${HSG.critical};
  }
`

const Toolbar = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 0 0 40px;
  min-height: 40px;
  padding: 0 14px;
  border-bottom: 1px solid ${HSG.panelBorder};
  background: rgba(8, 14, 30, 0.72);
  color: ${HSG.text};
  font-family: ${HSG_FONT};
  overflow: hidden;
`
const ViewTabs = styled.nav`
  display: flex;
  align-items: center;
  gap: 4px;
  flex: none;
`
const ViewTab = styled.button`
  display: inline-flex;
  align-items: center;
  gap: 5px;
  border: 1px solid transparent;
  border-radius: 999px;
  background: transparent;
  color: ${HSG.muted};
  font-size: 11px;
  padding: 4px 10px;
  cursor: pointer;
  white-space: nowrap;

  &:hover {
    background: rgba(255, 255, 255, 0.05);
    color: ${HSG.text};
  }
  &[aria-selected='true'] {
    color: ${HSG.text};
    border-color: rgba(160, 190, 255, 0.72);
    background: linear-gradient(120deg, rgba(83, 112, 255, 0.36), rgba(150, 80, 255, 0.26));
  }
`
const TabLabel = styled.span``
const TabCount = styled.span`
  font-size: 9.5px;
  color: ${HSG.muted};
  background: rgba(255, 255, 255, 0.08);
  border-radius: 999px;
  padding: 0 5px;
`
const Crumbs = styled.div`
  display: flex;
  align-items: center;
  gap: 3px;
  min-width: 0;
  overflow: hidden;
  font-size: 10.5px;
  color: ${HSG.muted};
`
const CrumbButton = styled.button`
  border: 0;
  background: none;
  color: ${HSG.muted};
  font: inherit;
  cursor: pointer;
  padding: 2px 5px;
  border-radius: 5px;
  &:hover {
    color: ${HSG.text};
    background: rgba(255, 255, 255, 0.06);
  }
`
const CrumbPart = styled.span`
  display: inline-flex;
  gap: 3px;
  white-space: nowrap;
`
const CrumbSep = styled.span`
  opacity: 0.45;
`
const ZoomGroup = styled.div`
  display: flex;
  align-items: center;
  gap: 3px;
  margin-left: auto;
  flex: none;
`
const ZoomButton = styled.button`
  border: 1px solid ${HSG.panelBorder};
  border-radius: 7px;
  background: rgba(20, 30, 60, 0.6);
  color: ${HSG.text};
  font-size: 10px;
  padding: 3px 8px;
  cursor: pointer;
  &[aria-pressed='true'] {
    border-color: ${HSG.accent};
    background: rgba(80, 120, 255, 0.26);
  }
`
const BackButton = styled(ZoomButton)`
  &:disabled {
    opacity: 0.35;
    cursor: default;
  }
`

const BottomBar = styled.footer`
  display: flex;
  align-items: center;
  gap: 14px;
  flex: 0 0 ${HSG_HUD_HEIGHT}px;
  min-height: ${HSG_HUD_HEIGHT}px;
  max-height: ${HSG_HUD_HEIGHT}px;
  padding: 0 14px;
  border-top: 1px solid ${HSG.panelBorder};
  background: linear-gradient(0deg, rgba(16, 24, 48, 0.98), rgba(10, 17, 36, 0.94));
  color: ${HSG.muted};
  font-family: ${HSG_FONT};
  font-size: 10px;
  overflow: hidden;
`
const BottomGroup = styled.div`
  display: flex;
  align-items: center;
  gap: 9px;
  min-width: 0;
  white-space: nowrap;
`
const CountItem = styled.span`
  font-variant-numeric: tabular-nums;
  color: ${HSG.muted};
`
const ActiveEmpty = styled.strong`
  color: ${HSG.warn};
  font-weight: 600;
  padding-left: 6px;
  border-left: 1px solid rgba(251, 191, 36, 0.4);
`
const BudgetNote = styled.span`
  color: ${HSG.muted};
  &[data-hsg-over-budget='true'] {
    color: ${HSG.warn};
  }
`
const LegendText = styled.span`
  color: rgba(142, 160, 200, 0.85);
`
const StatusText = styled.span`
  margin-left: auto;
  color: ${HSG.muted};
  overflow: hidden;
  text-overflow: ellipsis;
`
