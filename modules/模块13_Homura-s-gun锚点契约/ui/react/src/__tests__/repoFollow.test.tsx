/**
 * HSG repo-follow props contract: repoRoot + hsgBaseUrl drive summary URL,
 * iframe src (repo query) and reload on repo change; defaults stay 8779.
 */
import { act } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { HsgEntry } from '../components/HsgEntry'
import { fireClick, mount, waitFor } from './helpers'

const SUMMARY = {
  schema: 'hsg-summary/v1',
  scope: 'repo:test',
  generated_at: '2026-12-14T00:00:00Z',
  claims: 1,
  closed: 0,
  open: 1,
  unknown: 0,
  critical_clusters: [],
  oracle: { status: 'unknown' }
}

describe('HsgEntry repoRoot + hsgBaseUrl', () => {
  let fetchMock: ReturnType<typeof vi.fn>

  beforeEach(() => {
    fetchMock = vi.fn(async () => ({ ok: true, status: 200, json: async () => SUMMARY }))
    vi.stubGlobal('fetch', fetchMock)
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('defaults to 127.0.0.1:8779 without repo (backward compatible)', async () => {
    const mounted = await mount(<HsgEntry madokaEnabled />)
    try {
      await waitFor(() => fetchMock.mock.calls.length > 0, { label: 'summary fetched' })
      expect(fetchMock.mock.calls[0][0]).toBe('http://127.0.0.1:8779/api/summary')
      const trigger = mounted.host.querySelector('[data-hsg-trigger]') as HTMLButtonElement
      fireClick(trigger)
      const overlay = await waitFor(
        () => mounted.host.querySelector('[data-hsg-overlay]') as HTMLElement | null,
        { label: 'overlay open' }
      )
      const frame = overlay.querySelector('iframe') as HTMLIFrameElement
      expect(frame.getAttribute('src')).toBe('http://127.0.0.1:8779/')
    } finally {
      await mounted.unmount()
    }
  })

  it('carries repo param to summary/iframe and uses provided hsgBaseUrl', async () => {
    const mounted = await mount(
      <HsgEntry
        madokaEnabled
        hsgBaseUrl="http://127.0.0.1:8786"
        repoRoot="D:/workspace/repo-a"
      />
    )
    try {
      const expectedRepo = encodeURIComponent('D:/workspace/repo-a')
      await waitFor(() => fetchMock.mock.calls.length > 0, { label: 'summary fetched' })
      expect(fetchMock.mock.calls[0][0]).toBe(
        `http://127.0.0.1:8786/api/summary?repo=${expectedRepo}`
      )
      const trigger = mounted.host.querySelector('[data-hsg-trigger]') as HTMLButtonElement
      fireClick(trigger)
      const overlay = await waitFor(
        () => mounted.host.querySelector('[data-hsg-overlay]') as HTMLElement | null,
        { label: 'overlay open' }
      )
      const frame = overlay.querySelector('iframe') as HTMLIFrameElement
      expect(frame.getAttribute('src')).toBe(
        `http://127.0.0.1:8786/?repo=${expectedRepo}`
      )
    } finally {
      await mounted.unmount()
    }
  })

  it('refreshes summary when repoRoot changes', async () => {
    const mounted = await mount(<HsgEntry madokaEnabled repoRoot="D:/repos/a" />)
    try {
      const expectedA = encodeURIComponent('D:/repos/a')
      await waitFor(
        () => fetchMock.mock.calls.some((call) => String(call[0]).includes(expectedA)),
        { label: 'repo a summary' }
      )
      await act(async () => {
        mounted.root.render(<HsgEntry madokaEnabled repoRoot="D:/repos/b" />)
      })
      const expectedB = encodeURIComponent('D:/repos/b')
      await waitFor(
        () => fetchMock.mock.calls.some((call) => String(call[0]).includes(expectedB)),
        { label: 'repo b summary' }
      )
    } finally {
      await mounted.unmount()
    }
  })
})
