/**
 * H-13a · 构建产物 smoke（在 vite/vitest 的 ESM interop 下消费 dist）。
 * 证明 H-13b 的真实消费路径可用，且入口 overlay 内嵌真实管线页
 * `http://127.0.0.1:8779/`（窄栏 + 新窗口 + 关闭按钮），不再渲染旧五视图。
 */
import { existsSync, mkdirSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { ReactElement } from 'react'
import { fireClick, mount, waitFor } from './helpers'

const DIST = resolve(process.cwd(), 'dist', 'index.js')
const REPORT = resolve(process.cwd(), '../../../evidence/tasks/f37/hsg/h13/a/dist_smoke.json')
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
  critical_clusters: [],
  oracle: { status: 'match' }
}

beforeEach(() => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => ({ ok: true, status: 200, json: async () => SUMMARY }))
  )
})

describe.skipIf(!existsSync(DIST))('dist bundle smoke', () => {
  it('mounts HsgEntry from dist and embeds the real 8779 constellation page', async () => {
    const mod = (await import(/* @vite-ignore */ '../../../dist/index.js')) as {
      default: (props: { madokaEnabled?: boolean }) => ReactElement
    }
    const Entry = mod.default
    const mounted = await mount(<Entry madokaEnabled />)
    const trigger = mounted.host.querySelector('[data-hsg-trigger]') as HTMLButtonElement
    expect(trigger).toBeTruthy()
    fireClick(trigger)
    const overlay = await waitFor(
      () => mounted.host.querySelector('[data-hsg-overlay]') as HTMLElement | null,
      { label: 'dist overlay open' }
    )

    const frame = overlay.querySelector('iframe') as HTMLIFrameElement | null
    expect(frame).toBeTruthy()
    expect(frame?.getAttribute('src')).toBe(REAL_PAGE)
    expect(frame?.getAttribute('title')).toBe(REAL_PAGE_TITLE)

    expect(overlay.querySelector('[data-hsg-bar]')).toBeNull()
    expect(overlay.querySelector('[data-hsg-title]')).toBeNull()
    expect(overlay.querySelector('[data-hsg-external]')).toBeNull()
    expect(overlay.querySelectorAll('a[target="_blank"]')).toHaveLength(0)

    const close = overlay.querySelector('[data-hsg-close]') as HTMLButtonElement | null
    expect(close).toBeTruthy()
    expect(close?.getAttribute('aria-label')).toBe('关闭星轨图')

    expect(overlay.style.position).toBe('fixed')
    expect(overlay.style.zIndex).toBe('2100')
    expect(overlay.querySelectorAll('[data-hsg-view-tab]')).toHaveLength(0)

    mkdirSync(dirname(REPORT), { recursive: true })
    writeFileSync(
      REPORT,
      `${JSON.stringify(
        {
          ok: true,
          dist: 'dist/index.js',
          default_is_entry: true,
          overlay: overlay.getAttribute('data-hsg-overlay'),
          z: overlay.getAttribute('data-hsg-z'),
          position: overlay.style.position,
          iframe_src: frame?.getAttribute('src') ?? null,
          iframe_title: frame?.getAttribute('title') ?? null,
          bar: overlay.querySelector('[data-hsg-bar]') !== null,
          external: overlay.querySelector('[data-hsg-external]') !== null,
          blank_targets: overlay.querySelectorAll('a[target="_blank"]').length,
          close_aria_label: close?.getAttribute('aria-label') ?? null,
          legacy_view_tabs: overlay.querySelectorAll('[data-hsg-view-tab]').length
        },
        null,
        2
      )}\n`,
      'utf8'
    )

    fireClick(close as Element)
    await waitFor(() => !mounted.host.querySelector('[data-hsg-overlay]'), {
      label: 'dist overlay closed'
    })
    await mounted.unmount()
  })
})
