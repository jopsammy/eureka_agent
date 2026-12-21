/**
 * H-13a · 器械自检（观测动作发生性断言）。
 * 证明 DOM 锚点真实存在、指针三事件真实发生、焦点确实移动。
 * 写入 test_reports/f37/hsg/h13/a/selfcheck.json。
 */
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { getBundledSnapshot, HsgEntry, HsgOverlay } from '../index'
import { clickPointer, fireClick, fireKey, firePointer, mount, settle, waitFor } from './helpers'
import { makeSnapshot } from './fixtures'

const REPORT_PATH = resolve(process.cwd(), '../../../evidence/tasks/f37/hsg/h13/a/selfcheck.json')
const SUMMARY = {
  schema: 'hsg-summary/v1',
  scope: 'f37/homura-s-gun',
  generated_at: '2026-11-16T14:57:13Z',
  claims: 44,
  settled: 32,
  open: 11,
  unknown: 1,
  conflict: 0,
  critical_clusters: [],
  oracle: { status: 'match' }
}

beforeEach(() => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => ({ ok: true, status: 200, json: async () => SUMMARY }))
  )
})

describe('H-13a instrument self-check', () => {
  it('observes real DOM anchors, iframe framing and focus movement', async () => {
    // 1) 入口焦点链：真实 trigger -> 真实页 iframe overlay -> Esc -> trigger。
    const entry = await mount(<HsgEntry madokaEnabled />)
    const trigger = entry.host.querySelector('[data-hsg-trigger]') as HTMLButtonElement
    const triggerCount = entry.host.querySelectorAll('[data-hsg-trigger]').length
    expect(triggerCount).toBe(1)
    const overflowBefore = document.body.style.overflow

    fireClick(trigger)
    const entryOverlay = (await waitFor(() => entry.host.querySelector('[data-hsg-overlay]'), {
      label: 'entry overlay'
    })) as HTMLElement
    const frames = entryOverlay.querySelectorAll('iframe')
    const frame = frames[0] as HTMLIFrameElement
    expect(frames.length).toBe(1)
    expect(frame.getAttribute('src')).toBe('http://127.0.0.1:8779/')
    expect(frame.getAttribute('title')).toBe('全局进展锚点星轨图')
    expect(entryOverlay.querySelector('[data-hsg-bar]')).toBeNull()
    expect(entryOverlay.querySelector('[data-hsg-external]')).toBeNull()
    const closeNode = entryOverlay.querySelector('[data-hsg-close]')
    expect(closeNode).not.toBeNull()
    const focusOnOpen = entryOverlay.ownerDocument.activeElement === closeNode
    const overflowWhileOpen = document.body.style.overflow
    expect(overflowWhileOpen).toBe('hidden')
    fireKey('Escape')
    await waitFor(() => entry.host.querySelector('[data-hsg-overlay]') === null, { label: 'entry closed' })
    const focusReturned = document.activeElement === trigger
    expect(focusReturned).toBe(true)
    const overflowRestored = document.body.style.overflow === overflowBefore
    expect(overflowRestored).toBe(true)
    await entry.unmount()

    // 2) 五视图 / 指针下钻：注入测试快照（真实 DOM，非 mock DOM）。
    const mounted = await mount(
      <HsgOverlay onClose={() => undefined} snapshot={makeSnapshot()} />
    )
    await waitFor(() => mounted.host.querySelector('[data-hsg-state="ready"]'), { label: 'overlay ready' })
    const overlay = mounted.host.querySelector('[data-hsg-overlay]') as HTMLElement
    const counts = {
      trigger: triggerCount,
      overlay: mounted.host.querySelectorAll('[data-hsg-overlay]').length,
      dialog: mounted.host.querySelectorAll('[role="dialog"]').length,
      close: overlay.querySelectorAll('[data-hsg-close]').length,
      view_tabs: overlay.querySelectorAll('[data-hsg-view-tab]').length,
      nodes_far: overlay.querySelectorAll('[data-hsg-node]').length,
      edges_far: overlay.querySelectorAll('[data-hsg-edge]').length,
      hud_top: overlay.querySelectorAll('[data-hsg-hud="top"]').length,
      hud_bottom: overlay.querySelectorAll('[data-hsg-hud="bottom"]').length
    }
    expect(counts.overlay).toBe(1)
    expect(counts.dialog).toBe(1)
    expect(counts.close).toBe(1)
    expect(counts.view_tabs).toBe(5)
    expect(counts.nodes_far).toBeGreaterThan(0)

    const cluster = overlay.querySelector('[data-hsg-node="cluster:alpha::closure"]') as HTMLButtonElement
    expect(cluster).toBeTruthy()
    firePointer(cluster, 'pointerdown', { clientX: 30, clientY: 30 })
    const afterDown = cluster.dataset.hsgPointerState
    firePointer(cluster, 'pointerup', { clientX: 31, clientY: 31 })
    const afterUp = cluster.dataset.hsgPointerState
    const armed = cluster.dataset.hsgPointerArmed
    fireClick(cluster, { clientX: 31, clientY: 31 })
    await settle(2)
    const zoomAfter = overlay.getAttribute('data-hsg-zoom')
    const selectedAfter = overlay.getAttribute('data-hsg-selected')

    expect(afterDown).toBe('down')
    expect(afterUp).toBe('up')
    expect(armed).toBe('true')
    expect(zoomAfter).toBe('mid')
    expect(selectedAfter).toBe('cluster:alpha::closure')

    const midNodes = overlay.querySelectorAll('[data-hsg-node]').length
    expect(midNodes).toBeGreaterThan(counts.nodes_far)

    const proof = {
      ok: true,
      entry_frame: {
        iframe_count: frames.length,
        iframe_src: frame.getAttribute('src'),
        iframe_title: frame.getAttribute('title'),
        bar_present: entryOverlay.querySelector('[data-hsg-bar]') !== null,
        external_present: entryOverlay.querySelector('[data-hsg-external]') !== null,
        legacy_view_tabs: entryOverlay.querySelectorAll('[data-hsg-view-tab]').length,
        overlay_position: entryOverlay.style.position,
        overlay_z_index: entryOverlay.style.zIndex
      },
      dom_anchors: counts,
      pointer_events: {
        pointerdown_observed: afterDown === 'down',
        pointerup_observed: afterUp === 'up',
        click_armed_observed: armed === 'true',
        zoom_after_click: zoomAfter,
        selected_after_click: selectedAfter,
        nodes_mid: midNodes
      },
      focus: {
        focus_on_open_close_button: focusOnOpen,
        focus_returned_to_trigger: focusReturned,
        body_overflow_while_open: overflowWhileOpen,
        body_overflow_restored: overflowRestored
      },
      snapshot_source: overlay.getAttribute('data-hsg-source'),
      snapshot_seq: overlay.getAttribute('data-hsg-seq')
    }
    mkdirSync(dirname(REPORT_PATH), { recursive: true })
    writeFileSync(REPORT_PATH, `${JSON.stringify(proof, null, 2)}\n`, 'utf8')
    await mounted.unmount()
  })

  it('observes real bundled archive 86 DOM (1 cluster + 86 gems), tabs, root and archived detail', async () => {
    const snapshot = getBundledSnapshot()
    const archiveTotal = snapshot.archive?.total ?? 0
    const archiveViews = snapshot.archive?.views
    const mounted = await mount(
      <HsgOverlay onClose={() => undefined} snapshot={snapshot} />
    )
    await waitFor(() => mounted.host.querySelector('[data-hsg-state="ready"]'), { label: 'archive ready' })
    const overlay = mounted.host.querySelector('[data-hsg-overlay]') as HTMLElement
    const counts = {
      clusters: overlay.querySelectorAll('[data-hsg-node-kind="cluster"]').length,
      anchors: overlay.querySelectorAll('[data-hsg-node-kind="anchor"]').length,
      gems_total: overlay.querySelectorAll('[data-hsg-node]').length,
      edges: overlay.querySelectorAll('[data-hsg-edge]').length,
      archive_labels: overlay.querySelectorAll('[data-hsg-archive-label]').length,
      archive_roots: overlay.querySelectorAll('[data-hsg-archive-root]').length,
      empty_states: overlay.querySelectorAll('[data-hsg-empty]').length
    }
    expect(counts.clusters).toBe(1)
    expect(counts.anchors).toBe(archiveTotal)
    expect(counts.gems_total).toBe(archiveTotal + 1)
    expect(counts.edges).toBe(archiveViews?.constellation.edge_count)
    expect(counts.archive_labels).toBeGreaterThanOrEqual(2)
    expect(counts.archive_roots).toBeGreaterThanOrEqual(2)
    expect(counts.empty_states).toBe(0)

    const tabs: Record<string, string | null> = {}
    for (const kind of ['constellation', 'task', 'evidence', 'time', 'responsibility'] as const) {
      const tab = overlay.querySelector(`[data-hsg-view-tab="${kind}"] [data-hsg-tab-count]`)
      tabs[kind] = tab?.textContent ?? null
      expect(tabs[kind]).toBe(String(archiveViews?.[kind].node_count))
    }

    const styles = Array.from(document.querySelectorAll('style'))
      .map((style) => style.outerHTML)
      .join('\n')
    const pageOf = (body: string): string =>
      `<!doctype html><html><head><meta charset="utf-8">${styles}</head><body>${body}</body></html>\n`
    // 默认归档视图（1 簇 + 86 宝石）的 DOM/截图源，必须在点击下钻之前捕获。
    const defaultHtml = pageOf(overlay.outerHTML)

    const anchor = overlay.querySelector('[data-hsg-node-kind="anchor"]') as HTMLButtonElement
    clickPointer(anchor)
    await settle(2)
    const detail = overlay.querySelector('[data-hsg-detail]') as HTMLElement
    const detailProof = {
      claim: detail.querySelector('[data-hsg-claim]')?.textContent ?? null,
      evidence: detail.querySelector('[data-hsg-evidence]')?.textContent ?? null,
      root: detail.querySelector('[data-hsg-root]')?.textContent ?? null,
      archived_chip: detail.querySelector('[data-hsg-detail-archived-label]')?.textContent ?? null,
      labels: detail.querySelector('[data-hsg-labels]')?.textContent ?? null
    }
    expect(detailProof.claim).toBeTruthy()
    expect(detailProof.claim).not.toBe('—')
    expect(detailProof.evidence).toContain('.anchors/')
    expect(detailProof.root).toBe(snapshot.archive?.root)

    const report = {
      ok: true,
      source: overlay.getAttribute('data-hsg-source'),
      archive_total: overlay.getAttribute('data-hsg-archive-total'),
      archive_root: overlay.getAttribute('data-hsg-archive-root'),
      archive_label: overlay.querySelector('[data-hsg-archive-label]')?.textContent ?? null,
      dom: counts,
      tabs,
      detail: detailProof,
      archived_watermark: overlay.querySelector('[data-hsg-archive-watermark]')?.textContent ?? null,
      no_empty_state: counts.empty_states === 0
    }
    mkdirSync(dirname(REPORT_PATH), { recursive: true })
    writeFileSync(
      resolve(process.cwd(), '../../../evidence/tasks/f37/hsg/h13/a/archive_dom.json'),
      `${JSON.stringify(report, null, 2)}\n`,
      'utf8'
    )
    writeFileSync(
      resolve(process.cwd(), '../../../evidence/tasks/f37/hsg/h13/a/archive_dom.html'),
      defaultHtml,
      'utf8'
    )
    writeFileSync(
      resolve(process.cwd(), '../../../evidence/tasks/f37/hsg/h13/a/archive_dom_detail.html'),
      pageOf(overlay.outerHTML),
      'utf8'
    )
    await mounted.unmount()
  })
})
