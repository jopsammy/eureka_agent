/** H-13a · 真实 DOM 测试：入口门控 / 真实页 iframe overlay / X+Esc / 焦点归还 / 五视图 / 指针下钻 / loading/error/empty。 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { Component, type ReactNode } from 'react'
import { HsgButton, HsgEntry, HsgOverlay } from '../index'
import { HsgErrorBoundary } from '../components/ErrorBoundary'
import {
  clickPointer,
  fireClick,
  fireKey,
  fireKeyOn,
  firePointer,
  mount,
  settle,
  waitFor
} from './helpers'
import { makeArchiveSnapshot, makeEmptySnapshot, makeSnapshot } from './fixtures'

// 默认入口 = 静态页（v3 135）；`?source=prokaryon` 仅作显式 live 诊断。
const REAL_PAGE = 'http://127.0.0.1:8779/'
const REAL_PAGE_TITLE = '全局进展锚点星轨图'

const SUMMARY = {
  schema: 'hsg-summary/v1',
  scope: 'f37/homura-s-gun',
  generated_at: '2026-11-16T14:57:13Z',
  claims: 44,
  settled: 32,
  open: 11,
  unknown: 1,
  conflict: 0,
  critical_clusters: [{ key: 'f37/homura-s-gun::evidence', reasons: ['authority:insufficient'] }],
  oracle: { status: 'match' }
}

beforeEach(() => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => ({ ok: true, status: 200, json: async () => SUMMARY }))
  )
})

afterEach(() => {
  vi.unstubAllGlobals()
})

async function mountReadyOverlay(element = <HsgOverlay onClose={() => undefined} snapshot={makeSnapshot()} />) {
  const mounted = await mount(element)
  await waitFor(() => mounted.host.querySelector('[data-hsg-state="ready"]'), {
    label: 'overlay ready'
  })
  return mounted
}

describe('HsgEntry trigger gating', () => {
  it('renders no trigger when madokaEnabled is false/undefined', async () => {
    const off = await mount(<HsgEntry madokaEnabled={false} />)
    expect(off.host.querySelector('[data-hsg-trigger]')).toBeNull()
    await off.unmount()

    const missing = await mount(<HsgEntry />)
    expect(missing.host.querySelector('[data-hsg-trigger]')).toBeNull()
    await missing.unmount()
  })

  it('opens the real constellation page in an iframe; X closes and returns focus', async () => {
    const onRef = vi.fn()
    const before = document.body.style.overflow
    const mounted = await mount(<HsgEntry madokaEnabled buttonRef={onRef} />)
    const trigger = mounted.host.querySelector('[data-hsg-trigger]') as HTMLButtonElement
    expect(trigger).toBeTruthy()
    expect(trigger.getAttribute('aria-label')).toContain('全局进展锚点星轨图')
    expect(trigger.getAttribute('data-hsg-state')).toBe('ready')
    expect(trigger.textContent).toContain('星轨')

    fireClick(trigger)
    const overlay = (await waitFor(() => mounted.host.querySelector('[data-hsg-overlay]'), {
      label: 'overlay open'
    })) as HTMLElement
    expect(overlay.getAttribute('role')).toBe('dialog')
    expect(overlay.getAttribute('aria-modal')).toBe('true')
    expect(overlay.getAttribute('data-hsg-z')).toBe('2100')
    expect(overlay.style.position).toBe('fixed')
    expect(overlay.style.zIndex).toBe('2100')

    const frame = overlay.querySelector('iframe') as HTMLIFrameElement
    expect(frame).toBeTruthy()
    expect(frame.getAttribute('src')).toBe(REAL_PAGE)
    expect(frame.getAttribute('title')).toBe(REAL_PAGE_TITLE)

    // V2a 删除 40px 深色条、标题与新窗口链接。
    expect(overlay.querySelector('[data-hsg-bar]')).toBeNull()
    expect(overlay.querySelector('[data-hsg-title]')).toBeNull()
    expect(overlay.querySelector('[data-hsg-external]')).toBeNull()
    expect(overlay.querySelectorAll('a[target="_blank"]')).toHaveLength(0)

    const close = overlay.querySelector('[data-hsg-close]') as HTMLButtonElement
    expect(close.getAttribute('aria-label')).toBe('关闭星轨图')
    expect(document.body.style.overflow).toBe('hidden')
    // 旧五视图与旧舞台不再进入入口 overlay。
    expect(overlay.querySelectorAll('[data-hsg-view-tab]')).toHaveLength(0)
    expect(overlay.querySelector('[data-hsg-stage]')).toBeNull()

    fireClick(close)
    await waitFor(() => !mounted.host.querySelector('[data-hsg-overlay]'), { label: 'overlay closed' })
    expect(document.activeElement).toBe(trigger)
    expect(document.body.style.overflow).toBe(before)
    await mounted.unmount()
  })

  it('Esc closes the overlay and returns focus to trigger', async () => {
    const before = document.body.style.overflow
    const mounted = await mount(<HsgEntry madokaEnabled />)
    const trigger = mounted.host.querySelector('[data-hsg-trigger]') as HTMLButtonElement
    fireClick(trigger)
    await waitFor(() => mounted.host.querySelector('[data-hsg-overlay]'), { label: 'overlay open' })
    expect(document.body.style.overflow).toBe('hidden')
    fireKey('Escape')
    await waitFor(() => !mounted.host.querySelector('[data-hsg-overlay]'), { label: 'esc closed' })
    expect(document.activeElement).toBe(trigger)
    expect(document.body.style.overflow).toBe(before)
    await mounted.unmount()
  })

  it('toggles closed on a second trigger click and keeps snapshot/loader as inert props', async () => {
    const before = document.body.style.overflow
    const loader = vi.fn(async () => makeSnapshot())
    const mounted = await mount(
      <HsgEntry madokaEnabled snapshot={makeSnapshot()} loader={loader} />
    )
    const trigger = mounted.host.querySelector('[data-hsg-trigger]') as HTMLButtonElement
    fireClick(trigger)
    const overlay = (await waitFor(() => mounted.host.querySelector('[data-hsg-overlay]'), {
      label: 'overlay open'
    })) as HTMLElement
    expect(overlay.querySelector('iframe')?.getAttribute('src')).toBe(REAL_PAGE)
    expect(loader).not.toHaveBeenCalled()

    fireClick(trigger)
    await waitFor(() => !mounted.host.querySelector('[data-hsg-overlay]'), { label: 'toggled closed' })
    expect(document.body.style.overflow).toBe(before)
    await mounted.unmount()
  })

  it('unreachable summary blocks opening a blank iframe and shows a toast', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => {
        throw new Error('page down')
      })
    )
    const mounted = await mount(<HsgEntry madokaEnabled />)
    const trigger = await waitFor(
      () => mounted.host.querySelector('[data-hsg-trigger][data-hsg-state="unreachable"]'),
      { label: 'unreachable trigger' }
    )
    fireClick(trigger)
    await settle(2)
    expect(mounted.host.querySelector('[data-hsg-overlay]')).toBeNull()
    expect(mounted.host.querySelector('[data-hsg-toast]')?.textContent).toContain('serve.py')
    await mounted.unmount()
  })

  it('hsg:open-document calls the host callback and closes the overlay on ok', async () => {
    const onOpenDocument = vi.fn(() => ({ ok: true }))
    const mounted = await mount(
      <HsgEntry madokaEnabled onOpenDocument={onOpenDocument} />
    )
    const trigger = mounted.host.querySelector('[data-hsg-trigger]') as HTMLButtonElement
    fireClick(trigger)
    const overlay = (await waitFor(() => mounted.host.querySelector('[data-hsg-overlay]'), {
      label: 'overlay open'
    })) as HTMLElement
    const frame = overlay.querySelector('iframe') as HTMLIFrameElement
    expect(frame.contentWindow).toBeTruthy()

    const event = new MessageEvent('message', {
      data: {
        v: 1,
        type: 'hsg:open-document',
        path: 'modules/模块13_Homura-s-gun锚点契约/ui/fixtures/hsg/h14/documents/a.md',
        anchor_id: 'h14.task.a'
      },
      origin: 'http://127.0.0.1:8779',
      source: frame.contentWindow
    })
    window.dispatchEvent(event)
    await waitFor(() => onOpenDocument.mock.calls.length === 1, { label: 'host callback' })
    expect(onOpenDocument).toHaveBeenCalledWith('modules/模块13_Homura-s-gun锚点契约/ui/fixtures/hsg/h14/documents/a.md', undefined)
    await waitFor(() => !mounted.host.querySelector('[data-hsg-overlay]'), {
      label: 'overlay closed after host ok'
    })
    await mounted.unmount()
  })

  it('restores body overflow when unmounted while open', async () => {
    const before = document.body.style.overflow
    const mounted = await mount(<HsgEntry madokaEnabled />)
    fireClick(mounted.host.querySelector('[data-hsg-trigger]') as Element)
    await waitFor(() => mounted.host.querySelector('[data-hsg-overlay]'), { label: 'overlay open' })
    expect(document.body.style.overflow).toBe('hidden')
    await mounted.unmount()
    expect(document.body.style.overflow).toBe(before)
  })
})

describe('HsgButton', () => {
  it('is a standalone trigger with tooltip semantics', async () => {
    const onClick = vi.fn()
    const mounted = await mount(<HsgButton onClick={onClick} />)
    const button = mounted.host.querySelector('[data-hsg-trigger]') as HTMLButtonElement
    expect(button.getAttribute('aria-haspopup')).toBe('dialog')
    expect(button.title).toContain('全局进展锚点星轨图')
    expect(button.getAttribute('data-hsg-state')).toBe('ready')
    expect(mounted.host.querySelector('[data-hsg-trigger-tooltip]')?.textContent).toContain('全局进展锚点星轨图')
    fireClick(button)
    expect(onClick).toHaveBeenCalledTimes(1)
    await mounted.unmount()
  })
})

describe('overlay data / HUD', () => {
  it('shows live source badge + seq + generated_at', async () => {
    const mounted = await mountReadyOverlay()
    const overlay = mounted.host.querySelector('[data-hsg-overlay]') as HTMLElement
    expect(overlay.getAttribute('data-hsg-source')).toBe('live')
    expect(overlay.getAttribute('data-hsg-seq')).toBe('42')
    expect(overlay.getAttribute('data-hsg-generated-at')).toBe('2026-10-30T11:00:00+08:00')
    const source = overlay.querySelector('[data-hsg-source="live"]')
    expect(source?.textContent).toBe('live')
    expect(overlay.querySelector('[data-hsg-seq]')?.textContent).toContain('42')
    expect(overlay.querySelector('[data-hsg-generated-at]')?.textContent).toContain('2026-10-30')
    await mounted.unmount()
  })

  it('renders archive 86 from archive.views: 1 cluster + 86 gems + archive root', async () => {
    const snapshot = makeArchiveSnapshot(86)
    const mounted = await mountReadyOverlay(
      <HsgOverlay onClose={() => undefined} snapshot={snapshot} />
    )
    const overlay = mounted.host.querySelector('[data-hsg-overlay]') as HTMLElement
    expect(overlay.getAttribute('data-hsg-source')).toBe('archive')
    expect(overlay.getAttribute('data-hsg-archived')).toBe('true')
    expect(overlay.getAttribute('data-hsg-archive-total')).toBe('86')
    expect(overlay.getAttribute('data-hsg-archive-root')).toBe(snapshot.archive?.root)
    expect(overlay.querySelectorAll('[data-hsg-node-kind="cluster"]')).toHaveLength(1)
    expect(overlay.querySelectorAll('[data-hsg-node-kind="anchor"]')).toHaveLength(86)
    expect(overlay.querySelector('[data-hsg-empty]')).toBeNull()
    expect(overlay.querySelector('[data-hsg-archive-label]')?.textContent).toBe('归档（非活跃）· 86')
    expect(overlay.querySelectorAll('[data-hsg-archive-label]').length).toBeGreaterThanOrEqual(2)
    expect(overlay.querySelectorAll('[data-hsg-archive-root]').length).toBeGreaterThanOrEqual(2)
    expect(overlay.querySelector('[data-hsg-archive-watermark]')?.textContent).toContain('ARCHIVED')
    expect(overlay.querySelector('[data-hsg-no-active]')?.textContent).toBe('无活跃锚点 / 归档 86')
    await mounted.unmount()
  })

  it('shows archive tab node counts from archive.views', async () => {
    const snapshot = makeArchiveSnapshot(86)
    const mounted = await mountReadyOverlay(
      <HsgOverlay onClose={() => undefined} snapshot={snapshot} />
    )
    const overlay = mounted.host.querySelector('[data-hsg-overlay]') as HTMLElement
    const countOf = (kind: string) =>
      overlay.querySelector(`[data-hsg-view-tab="${kind}"] [data-hsg-tab-count]`)?.textContent
    expect(countOf('constellation')).toBe('87')
    expect(countOf('task')).toBe('88')
    expect(countOf('evidence')).toBe('173')
    expect(countOf('time')).toBe('87')
    expect(countOf('responsibility')).toBe('88')
    await mounted.unmount()
  })

  it('archive detail shows claim/evidence/root and stays archived (no active/SUPPORTED)', async () => {
    const snapshot = makeArchiveSnapshot(86)
    const mounted = await mountReadyOverlay(
      <HsgOverlay onClose={() => undefined} snapshot={snapshot} />
    )
    const overlay = mounted.host.querySelector('[data-hsg-overlay]') as HTMLElement
    const anchor = overlay.querySelector('[data-hsg-node-kind="anchor"]') as HTMLButtonElement
    expect(anchor.getAttribute('data-hsg-node-archived')).toBe('true')
    clickPointer(anchor)
    await settle(2)
    expect(overlay.getAttribute('data-hsg-zoom')).toBe('near')
    const detail = overlay.querySelector('[data-hsg-detail]') as HTMLElement
    expect(detail.getAttribute('data-hsg-detail-archived')).toBe('true')
    expect(detail.querySelector('[data-hsg-detail-archived-label]')?.textContent).toContain('archived')
    expect(detail.querySelector('[data-hsg-claim]')?.textContent).toMatch(/^legacy-/)
    expect(detail.querySelector('[data-hsg-evidence]')?.textContent).toContain('.anchors/')
    expect(detail.querySelector('[data-hsg-root]')?.textContent).toBe(snapshot.archive?.root)
    const labels = detail.querySelector('[data-hsg-labels]')?.textContent?.toLowerCase() ?? ''
    expect(labels).not.toContain('active')
    expect(labels).not.toContain('supported')
    await mounted.unmount()
  })

  it('allows empty state only when archive.total = 0', async () => {
    const mounted = await mountReadyOverlay(
      <HsgOverlay onClose={() => undefined} snapshot={makeEmptySnapshot()} />
    )
    const overlay = mounted.host.querySelector('[data-hsg-overlay]') as HTMLElement
    expect(overlay.getAttribute('data-hsg-archive-total')).toBe('0')
    expect(overlay.querySelector('[data-hsg-no-active]')?.textContent).toBe('无活跃锚点 / 归档 0')
    expect(overlay.querySelector('[data-hsg-empty]')?.textContent).toContain('当前无簇')
    expect(overlay.querySelector('[data-hsg-archive-label]')?.textContent).toContain('归档（非活跃）· 0')
    await mounted.unmount()
  })
})

describe('five views', () => {
  it('switches all five views to distinct layout semantics', async () => {
    const mounted = await mountReadyOverlay()
    const overlay = mounted.host.querySelector('[data-hsg-overlay]') as HTMLElement
    const seen = new Map<string, string>()
    for (const [kind, layout] of [
      ['constellation', 'orbit'],
      ['task', 'layered'],
      ['evidence', 'bipartite'],
      ['time', 'timeline'],
      ['responsibility', 'grouped']
    ] as const) {
      fireClick(overlay.querySelector(`[data-hsg-view-tab="${kind}"]`) as Element)
      await settle(2)
      const stage = overlay.querySelector('[data-hsg-stage]') as HTMLElement
      expect(stage.getAttribute('data-hsg-view')).toBe(kind)
      expect(stage.getAttribute('data-hsg-layout')).toBe(layout)
      seen.set(kind, layout)
    }
    expect(new Set(seen.values()).size).toBe(5)
    await mounted.unmount()
  })

  it('archive five views are all non-empty and use distinct layouts', async () => {
    const snapshot = makeArchiveSnapshot(86)
    const mounted = await mountReadyOverlay(
      <HsgOverlay onClose={() => undefined} snapshot={snapshot} />
    )
    const overlay = mounted.host.querySelector('[data-hsg-overlay]') as HTMLElement
    const layouts = new Set<string>()
    for (const kind of ['constellation', 'task', 'evidence', 'time', 'responsibility'] as const) {
      fireClick(overlay.querySelector(`[data-hsg-view-tab="${kind}"]`) as Element)
      await settle(2)
      const stage = overlay.querySelector('[data-hsg-stage]') as HTMLElement
      layouts.add(stage.getAttribute('data-hsg-layout') as string)
      expect(overlay.querySelectorAll('[data-hsg-node]').length).toBe(
        snapshot.archive?.views[kind].node_count
      )
    }
    expect(layouts.size).toBe(5)
    await mounted.unmount()
  })

  it('shows view error without crashing when a view graph is broken', async () => {
    const broken = makeSnapshot()
    // @ts-expect-error 故意破坏视图（红侧价值）
    broken.views.task.nodes = 'broken'
    const mounted = await mountReadyOverlay(
      <HsgOverlay onClose={() => undefined} snapshot={broken} />
    )
    const overlay = mounted.host.querySelector('[data-hsg-overlay]') as HTMLElement
    fireClick(overlay.querySelector('[data-hsg-view-tab="task"]') as Element)
    await settle(2)
    expect(overlay.querySelector('[data-hsg-view-error]')?.textContent).toContain('视图不可用：task')
    expect(overlay.querySelectorAll('[data-hsg-node]')).toHaveLength(0)
    expect(overlay.getAttribute('data-hsg-state')).toBe('ready')
    await mounted.unmount()
  })
})

describe('real pointer drill-down', () => {
  it('requires pointerdown -> pointerup -> click (click alone does nothing)', async () => {
    const mounted = await mountReadyOverlay()
    const overlay = mounted.host.querySelector('[data-hsg-overlay]') as HTMLElement
    const cluster = overlay.querySelector('[data-hsg-node="cluster:alpha::closure"]') as HTMLButtonElement
    expect(cluster).toBeTruthy()

    fireClick(cluster)
    await settle(1)
    expect(overlay.getAttribute('data-hsg-zoom')).toBe('far')
    expect(overlay.getAttribute('data-hsg-selected')).toBe('')

    firePointer(cluster, 'pointerdown', { clientX: 20, clientY: 20 })
    expect(cluster.dataset.hsgPointerState).toBe('down')
    firePointer(cluster, 'pointerup', { clientX: 21, clientY: 21 })
    expect(cluster.dataset.hsgPointerArmed).toBe('true')
    fireClick(cluster, { clientX: 21, clientY: 21 })

    await settle(2)
    expect(overlay.getAttribute('data-hsg-zoom')).toBe('mid')
    expect(overlay.getAttribute('data-hsg-selected')).toBe('cluster:alpha::closure')
    expect(overlay.querySelector('[data-hsg-detail]')?.textContent).toContain('alpha::closure')
    await mounted.unmount()
  })

  it('drills into an anchor with pointer sequence and shows claim/evidence/root', async () => {
    const mounted = await mountReadyOverlay()
    const overlay = mounted.host.querySelector('[data-hsg-overlay]') as HTMLElement
    // 先下钻簇到 mid，锚点才可见。
    clickPointer(overlay.querySelector('[data-hsg-node="cluster:alpha::closure"]') as Element)
    await settle(2)
    const anchor = await waitFor(
      () => overlay.querySelector('[data-hsg-node="anchor:a1@1"]') as HTMLButtonElement | null,
      { label: 'anchor visible' }
    )
    clickPointer(anchor)
    await settle(2)
    expect(overlay.getAttribute('data-hsg-zoom')).toBe('near')
    expect(overlay.querySelector('[data-hsg-claim]')?.textContent).toBe('a1')
    expect(overlay.querySelector('[data-hsg-evidence]')?.textContent).toContain('evidence/one.md')
    expect(overlay.querySelector('[data-hsg-root]')?.textContent).toBe('sha256:test-root')
    await mounted.unmount()
  })

  it('supports keyboard Enter drill-down', async () => {
    const mounted = await mountReadyOverlay()
    const overlay = mounted.host.querySelector('[data-hsg-overlay]') as HTMLElement
    const cluster = overlay.querySelector('[data-hsg-node="cluster:alpha::closure"]') as HTMLButtonElement
    fireKeyOn(cluster, 'Enter')
    await settle(2)
    expect(overlay.getAttribute('data-hsg-zoom')).toBe('mid')
    await mounted.unmount()
  })
})

describe('loading / error / refresh', () => {
  it('shows loading then ready', async () => {
    let resolve!: (value: ReturnType<typeof makeSnapshot>) => void
    const promise = new Promise<ReturnType<typeof makeSnapshot>>((done) => {
      resolve = done
    })
    const mounted = await mount(
      <HsgOverlay onClose={() => undefined} loader={() => promise} />
    )
    await settle(1)
    const overlay = mounted.host.querySelector('[data-hsg-overlay]') as HTMLElement
    expect(overlay.getAttribute('data-hsg-state')).toBe('loading')
    expect(overlay.querySelector('[data-hsg-loading]')).toBeTruthy()
    resolve(makeSnapshot())
    await waitFor(() => mounted.host.querySelector('[data-hsg-state="ready"]'), { label: 'ready after load' })
    await mounted.unmount()
  })

  it('shows error and retry recovers', async () => {
    let calls = 0
    const loader = async () => {
      calls += 1
      if (calls === 1) throw new Error('snapshot boom')
      return makeSnapshot()
    }
    const mounted = await mount(<HsgOverlay onClose={() => undefined} loader={loader} />)
    const error = await waitFor(() => mounted.host.querySelector('[data-hsg-error]'), {
      label: 'error state'
    })
    expect(error.textContent).toContain('snapshot boom')
    fireClick(mounted.host.querySelector('[data-hsg-retry]') as Element)
    await waitFor(() => mounted.host.querySelector('[data-hsg-state="ready"]'), { label: 'recovered' })
    expect(calls).toBe(2)
    await mounted.unmount()
  })

  it('refresh calls the loader again', async () => {
    const loader = vi.fn(async () => makeSnapshot())
    const mounted = await mount(<HsgOverlay onClose={() => undefined} loader={loader} />)
    await waitFor(() => mounted.host.querySelector('[data-hsg-state="ready"]'), { label: 'initial ready' })
    expect(loader).toHaveBeenCalledTimes(1)
    fireClick(mounted.host.querySelector('[data-hsg-refresh]') as Element)
    await waitFor(() => mounted.host.querySelector('[data-hsg-state="ready"]'), { label: 'refresh ready' })
    expect(loader).toHaveBeenCalledTimes(2)
    await mounted.unmount()
  })
})

describe('local error boundary', () => {
  class Boom extends Component<{ children?: ReactNode }> {
    render(): ReactNode {
      throw new Error('boom-child')
    }
  }

  it('contains a crashing subtree and offers retry/close', async () => {
    const spy = vi.spyOn(console, 'error').mockImplementation(() => undefined)
    const onClose = vi.fn()
    const mounted = await mount(
      <HsgErrorBoundary onClose={onClose}>
        <Boom />
      </HsgErrorBoundary>
    )
    const tombstone = mounted.host.querySelector('[data-hsg-boundary="tombstone"]')
    expect(tombstone).toBeTruthy()
    expect(tombstone?.textContent).toContain('boom-child')
    fireClick(mounted.host.querySelector('[data-hsg-boundary-retry]') as Element)
    await settle(1)
    expect(mounted.host.querySelector('[data-hsg-boundary="tombstone"]')).toBeTruthy()
    fireClick(mounted.host.querySelector('[data-hsg-boundary-close]') as Element)
    expect(onClose).toHaveBeenCalledTimes(1)
    spy.mockRestore()
    await mounted.unmount()
  })

  it('overlay does not use absolute data-insp-path anchors', async () => {
    const mounted = await mountReadyOverlay()
    expect(mounted.host.querySelector('[data-insp-path]')).toBeNull()
    await mounted.unmount()
  })
})
