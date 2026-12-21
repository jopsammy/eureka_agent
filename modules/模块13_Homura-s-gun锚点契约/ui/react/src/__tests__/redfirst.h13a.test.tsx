/**
 * H-13a · 红先证（两跑制）。
 *
 * RED  = 故意反事实期望必须抛 AssertionError（证明判据有区分力、非恒真）；
 * GREEN= 正向断言必须通过。
 * 结果写入 test_reports/f37/hsg/h13/a/red_first.json。
 */
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { ReactElement } from 'react'
import { HsgEntry, HsgOverlay } from '../index'
import type { HsgUiSnapshot } from '../types'
import { clickPointer, fireClick, fireKey, mount, settle, waitFor } from './helpers'
import { makeArchiveSnapshot, makeEmptySnapshot, makeSnapshot } from './fixtures'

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

afterEach(() => {
  vi.unstubAllGlobals()
})

type Case = {
  name: string
  red: () => Promise<void>
  green: () => Promise<void>
}

// vitest root = ui；`process.cwd()` 由 run_checks.py 固定为 ui。
const REPORT_PATH = resolve(process.cwd(), '../../../evidence/tasks/f37/hsg/h13/a/red_first.json')

async function withOverlay(
  element: ReactElement,
  fn: (host: HTMLElement) => Promise<void>
): Promise<void> {
  const mounted = await mount(element)
  try {
    await fn(mounted.host)
  } finally {
    await mounted.unmount()
  }
}

async function readyHost(host: HTMLElement): Promise<HTMLElement> {
  await waitFor(() => host.querySelector('[data-hsg-state="ready"]'), { label: 'overlay ready' })
  return host.querySelector('[data-hsg-overlay]') as HTMLElement
}

const live = () => makeSnapshot()
const empty = () => makeEmptySnapshot()
const archive = () => makeArchiveSnapshot(86)
const clone = <T,>(value: T): T => JSON.parse(JSON.stringify(value)) as T

const cases: Case[] = [
  {
    name: 'trigger_gate_off',
    red: () =>
      withOverlay(<HsgEntry madokaEnabled={false} />, async (host) => {
        expect(host.querySelectorAll('[data-hsg-trigger]')).toHaveLength(1)
      }),
    green: () =>
      withOverlay(<HsgEntry madokaEnabled={false} />, async (host) => {
        expect(host.querySelectorAll('[data-hsg-trigger]')).toHaveLength(0)
      })
  },
  {
    name: 'trigger_gate_on',
    red: () =>
      withOverlay(<HsgEntry madokaEnabled />, async (host) => {
        expect(host.querySelectorAll('[data-hsg-trigger]')).toHaveLength(0)
      }),
    green: () =>
      withOverlay(<HsgEntry madokaEnabled />, async (host) => {
        expect(host.querySelectorAll('[data-hsg-trigger]')).toHaveLength(1)
      })
  },
  {
    name: 'overlay_dialog_role',
    red: () =>
      withOverlay(<HsgOverlay onClose={() => undefined} snapshot={live()} />, async (host) => {
        const overlay = await readyHost(host)
        expect(overlay.getAttribute('role')).toBe('menu')
      }),
    green: () =>
      withOverlay(<HsgOverlay onClose={() => undefined} snapshot={live()} />, async (host) => {
        const overlay = await readyHost(host)
        expect(overlay.getAttribute('role')).toBe('dialog')
        expect(overlay.getAttribute('aria-modal')).toBe('true')
      })
  },
  {
    name: 'overlay_z_2100',
    red: () =>
      withOverlay(<HsgOverlay onClose={() => undefined} snapshot={live()} />, async (host) => {
        const overlay = await readyHost(host)
        expect(overlay.getAttribute('data-hsg-z')).toBe('2000')
      }),
    green: () =>
      withOverlay(<HsgOverlay onClose={() => undefined} snapshot={live()} />, async (host) => {
        const overlay = await readyHost(host)
        expect(overlay.getAttribute('data-hsg-z')).toBe('2100')
      })
  },
  {
    name: 'esc_closes_overlay',
    red: () =>
      withOverlay(<HsgEntry madokaEnabled />, async (host) => {
        fireClick(host.querySelector('[data-hsg-trigger]') as Element)
        await waitFor(() => host.querySelector('[data-hsg-overlay]'), { label: 'open' })
        fireKey('Escape')
        await settle(2)
        expect(host.querySelector('[data-hsg-overlay]')).not.toBeNull()
      }),
    green: () =>
      withOverlay(<HsgEntry madokaEnabled />, async (host) => {
        fireClick(host.querySelector('[data-hsg-trigger]') as Element)
        await waitFor(() => host.querySelector('[data-hsg-overlay]'), { label: 'open' })
        fireKey('Escape')
        await waitFor(() => host.querySelector('[data-hsg-overlay]') === null, { label: 'closed' })
        expect(host.querySelector('[data-hsg-overlay]')).toBeNull()
      })
  },
  {
    name: 'focus_returns_to_trigger',
    red: () =>
      withOverlay(<HsgEntry madokaEnabled />, async (host) => {
        const trigger = host.querySelector('[data-hsg-trigger]') as HTMLButtonElement
        fireClick(trigger)
        await waitFor(() => host.querySelector('[data-hsg-overlay]'), { label: 'open' })
        fireClick(host.querySelector('[data-hsg-close]') as Element)
        await waitFor(() => host.querySelector('[data-hsg-overlay]') === null, { label: 'closed' })
        expect(document.activeElement).not.toBe(trigger)
      }),
    green: () =>
      withOverlay(<HsgEntry madokaEnabled />, async (host) => {
        const trigger = host.querySelector('[data-hsg-trigger]') as HTMLButtonElement
        fireClick(trigger)
        await waitFor(() => host.querySelector('[data-hsg-overlay]'), { label: 'open' })
        fireClick(host.querySelector('[data-hsg-close]') as Element)
        await waitFor(() => host.querySelector('[data-hsg-overlay]') === null, { label: 'closed' })
        expect(document.activeElement).toBe(trigger)
      })
  },
  {
    name: 'entry_iframe_targets_8779',
    // RED 锚定旧 live URL（空页来源），GREEN 锚定默认静态页（135）。
    red: () =>
      withOverlay(<HsgEntry madokaEnabled />, async (host) => {
        fireClick(host.querySelector('[data-hsg-trigger]') as Element)
        const overlay = (await waitFor(() => host.querySelector('[data-hsg-overlay]'), {
          label: 'open'
        })) as HTMLElement
        expect(overlay.querySelector('iframe')?.getAttribute('src') ?? 'none').toBe(
          'http://127.0.0.1:8779/?source=prokaryon'
        )
      }),
    green: () =>
      withOverlay(<HsgEntry madokaEnabled />, async (host) => {
        fireClick(host.querySelector('[data-hsg-trigger]') as Element)
        const overlay = (await waitFor(() => host.querySelector('[data-hsg-overlay]'), {
          label: 'open'
        })) as HTMLElement
        const frame = overlay.querySelector('iframe')
        expect(frame?.getAttribute('src')).toBe('http://127.0.0.1:8779/')
        expect(frame?.getAttribute('title')).toBe('全局进展锚点星轨图')
        expect(overlay.querySelector('[data-hsg-title]')).toBeNull()
      })
  },
  {
    name: 'entry_has_no_new_window_link',
    red: () =>
      withOverlay(<HsgEntry madokaEnabled />, async (host) => {
        fireClick(host.querySelector('[data-hsg-trigger]') as Element)
        const overlay = (await waitFor(() => host.querySelector('[data-hsg-overlay]'), {
          label: 'open'
        })) as HTMLElement
        expect(overlay.querySelectorAll('a[target="_blank"]').length).toBeGreaterThan(0)
      }),
    green: () =>
      withOverlay(<HsgEntry madokaEnabled />, async (host) => {
        fireClick(host.querySelector('[data-hsg-trigger]') as Element)
        const overlay = (await waitFor(() => host.querySelector('[data-hsg-overlay]'), {
          label: 'open'
        })) as HTMLElement
        expect(overlay.querySelector('[data-hsg-external]')).toBeNull()
        expect(overlay.querySelectorAll('a[target="_blank"]')).toHaveLength(0)
      })
  },
  {
    name: 'entry_drops_legacy_five_views',
    red: () =>
      withOverlay(<HsgEntry madokaEnabled />, async (host) => {
        fireClick(host.querySelector('[data-hsg-trigger]') as Element)
        const overlay = (await waitFor(() => host.querySelector('[data-hsg-overlay]'), {
          label: 'open'
        })) as HTMLElement
        expect(overlay.querySelectorAll('[data-hsg-view-tab]').length).toBeGreaterThan(0)
      }),
    green: () =>
      withOverlay(<HsgEntry madokaEnabled />, async (host) => {
        fireClick(host.querySelector('[data-hsg-trigger]') as Element)
        const overlay = (await waitFor(() => host.querySelector('[data-hsg-overlay]'), {
          label: 'open'
        })) as HTMLElement
        expect(overlay.querySelectorAll('[data-hsg-view-tab]')).toHaveLength(0)
        expect(overlay.querySelector('[data-hsg-stage]')).toBeNull()
        expect(overlay.querySelector('[data-hsg-archive-label]')).toBeNull()
      })
  },
  {
    name: 'entry_locks_body_overflow',
    red: () =>
      withOverlay(<HsgEntry madokaEnabled />, async (host) => {
        fireClick(host.querySelector('[data-hsg-trigger]') as Element)
        await waitFor(() => host.querySelector('[data-hsg-overlay]'), { label: 'open' })
        expect(document.body.style.overflow).toBe('')
      }),
    green: async () => {
      const before = document.body.style.overflow
      await withOverlay(<HsgEntry madokaEnabled />, async (host) => {
        fireClick(host.querySelector('[data-hsg-trigger]') as Element)
        await waitFor(() => host.querySelector('[data-hsg-overlay]'), { label: 'open' })
        expect(document.body.style.overflow).toBe('hidden')
        fireClick(host.querySelector('[data-hsg-close]') as Element)
        await waitFor(() => host.querySelector('[data-hsg-overlay]') === null, { label: 'closed' })
        expect(document.body.style.overflow).toBe(before)
      })
    }
  },
  {
    name: 'entry_second_trigger_click_toggles_closed',
    red: () =>
      withOverlay(<HsgEntry madokaEnabled />, async (host) => {
        const trigger = host.querySelector('[data-hsg-trigger]') as Element
        fireClick(trigger)
        await waitFor(() => host.querySelector('[data-hsg-overlay]'), { label: 'open' })
        fireClick(trigger)
        await settle(2)
        expect(host.querySelector('[data-hsg-overlay]')).not.toBeNull()
      }),
    green: () =>
      withOverlay(<HsgEntry madokaEnabled />, async (host) => {
        const trigger = host.querySelector('[data-hsg-trigger]') as Element
        fireClick(trigger)
        await waitFor(() => host.querySelector('[data-hsg-overlay]'), { label: 'open' })
        fireClick(trigger)
        await waitFor(() => host.querySelector('[data-hsg-overlay]') === null, { label: 'closed' })
      })
  },
  {
    name: 'entry_unmount_restores_body_overflow',
    red: async () => {
      const mounted = await mount(<HsgEntry madokaEnabled />)
      fireClick(mounted.host.querySelector('[data-hsg-trigger]') as Element)
      await waitFor(() => mounted.host.querySelector('[data-hsg-overlay]'), { label: 'open' })
      await mounted.unmount()
      expect(document.body.style.overflow).toBe('hidden')
    },
    green: async () => {
      const before = document.body.style.overflow
      const mounted = await mount(<HsgEntry madokaEnabled />)
      fireClick(mounted.host.querySelector('[data-hsg-trigger]') as Element)
      await waitFor(() => mounted.host.querySelector('[data-hsg-overlay]'), { label: 'open' })
      await mounted.unmount()
      expect(document.body.style.overflow).toBe(before)
    }
  },
  {
    name: 'drill_requires_pointer_sequence',
    red: () =>
      withOverlay(<HsgOverlay onClose={() => undefined} snapshot={live()} />, async (host) => {
        const overlay = await readyHost(host)
        fireClick(overlay.querySelector('[data-hsg-node="cluster:alpha::closure"]') as Element)
        await settle(1)
        expect(overlay.getAttribute('data-hsg-zoom')).toBe('mid')
      }),
    green: () =>
      withOverlay(<HsgOverlay onClose={() => undefined} snapshot={live()} />, async (host) => {
        const overlay = await readyHost(host)
        clickPointer(overlay.querySelector('[data-hsg-node="cluster:alpha::closure"]') as Element)
        await settle(2)
        expect(overlay.getAttribute('data-hsg-zoom')).toBe('mid')
        expect(overlay.getAttribute('data-hsg-selected')).toBe('cluster:alpha::closure')
      })
  },
  {
    name: 'five_views_distinct_layouts',
    red: () =>
      withOverlay(<HsgOverlay onClose={() => undefined} snapshot={live()} />, async (host) => {
        const overlay = await readyHost(host)
        const layouts = new Set<string>()
        for (const kind of ['constellation', 'task', 'evidence', 'time', 'responsibility']) {
          fireClick(overlay.querySelector(`[data-hsg-view-tab="${kind}"]`) as Element)
          await settle(1)
          layouts.add(
            (overlay.querySelector('[data-hsg-stage]') as HTMLElement).getAttribute('data-hsg-layout') as string
          )
        }
        expect(layouts.size).toBe(1)
      }),
    green: () =>
      withOverlay(<HsgOverlay onClose={() => undefined} snapshot={live()} />, async (host) => {
        const overlay = await readyHost(host)
        const layouts = new Set<string>()
        for (const kind of ['constellation', 'task', 'evidence', 'time', 'responsibility']) {
          fireClick(overlay.querySelector(`[data-hsg-view-tab="${kind}"]`) as Element)
          await settle(1)
          layouts.add(
            (overlay.querySelector('[data-hsg-stage]') as HTMLElement).getAttribute('data-hsg-layout') as string
          )
        }
        expect(layouts.size).toBe(5)
      })
  },
  {
    name: 'archive_86_visible',
    red: () =>
      withOverlay(<HsgOverlay onClose={() => undefined} snapshot={archive()} />, async (host) => {
        const overlay = await readyHost(host)
        expect(overlay.querySelectorAll('[data-hsg-node-kind="anchor"]')).toHaveLength(0)
      }),
    green: () =>
      withOverlay(<HsgOverlay onClose={() => undefined} snapshot={archive()} />, async (host) => {
        const overlay = await readyHost(host)
        expect(overlay.querySelectorAll('[data-hsg-node-kind="cluster"]')).toHaveLength(1)
        expect(overlay.querySelectorAll('[data-hsg-node-kind="anchor"]')).toHaveLength(86)
        expect(overlay.querySelector('[data-hsg-empty]')).toBeNull()
      })
  },
  {
    name: 'archive_tabs_from_archive_views',
    red: () =>
      withOverlay(<HsgOverlay onClose={() => undefined} snapshot={archive()} />, async (host) => {
        const overlay = await readyHost(host)
        expect(
          overlay.querySelector('[data-hsg-view-tab="constellation"] [data-hsg-tab-count]')?.textContent
        ).toBe('0')
      }),
    green: () =>
      withOverlay(<HsgOverlay onClose={() => undefined} snapshot={archive()} />, async (host) => {
        const overlay = await readyHost(host)
        expect(
          overlay.querySelector('[data-hsg-view-tab="constellation"] [data-hsg-tab-count]')?.textContent
        ).toBe('87')
      })
  },
  {
    name: 'archive_required_when_active_zero',
    red: () =>
      withOverlay(
        <HsgOverlay
          onClose={() => undefined}
          loader={async () => {
            const broken = clone(archive())
            delete broken.archive
            return broken
          }}
        />,
        async (host) => {
          const error = await waitFor(() => host.querySelector('[data-hsg-error]'), { label: 'archive missing error' })
          expect(error).toBeNull()
        }
      ),
    green: () =>
      withOverlay(
        <HsgOverlay
          onClose={() => undefined}
          loader={async () => {
            const broken = clone(archive())
            delete broken.archive
            return broken
          }}
        />,
        async (host) => {
          const error = await waitFor(() => host.querySelector('[data-hsg-error]'), { label: 'archive missing error' })
          expect(error.textContent).toContain('archive is required')
        }
      )
  },
  {
    name: 'archive_cannot_be_written_as_active',
    red: () =>
      withOverlay(
        <HsgOverlay
          onClose={() => undefined}
          loader={async () => {
            const broken = clone(archive())
            broken.archive!.claims[0].status = 'active' as never
            return broken
          }}
        />,
        async (host) => {
          const error = await waitFor(() => host.querySelector('[data-hsg-error]'), { label: 'archive active error' })
          expect(error).toBeNull()
        }
      ),
    green: () =>
      withOverlay(
        <HsgOverlay
          onClose={() => undefined}
          loader={async () => {
            const broken = clone(archive())
            broken.archive!.claims[0].status = 'active' as never
            return broken
          }}
        />,
        async (host) => {
          const error = await waitFor(() => host.querySelector('[data-hsg-error]'), { label: 'archive active error' })
          expect(error.textContent).toContain("must be 'archived'")
        }
      )
  },
  {
    name: 'archive_empty_views_rejected',
    red: () =>
      withOverlay(
        <HsgOverlay
          onClose={() => undefined}
          loader={async () => {
            const broken = clone(archive())
            broken.archive!.views.constellation.nodes = []
            return broken
          }}
        />,
        async (host) => {
          const error = await waitFor(() => host.querySelector('[data-hsg-error]'), { label: 'archive empty views error' })
          expect(error).toBeNull()
        }
      ),
    green: () =>
      withOverlay(
        <HsgOverlay
          onClose={() => undefined}
          loader={async () => {
            const broken = clone(archive())
            broken.archive!.views.constellation.nodes = []
            return broken
          }}
        />,
        async (host) => {
          const error = await waitFor(() => host.querySelector('[data-hsg-error]'), { label: 'archive empty views error' })
          expect(error.textContent).toContain('must be non-empty')
        }
      )
  },
  {
    name: 'archive_truncated_gems_rejected',
    red: () =>
      withOverlay(
        <HsgOverlay
          onClose={() => undefined}
          loader={async () => {
            const broken = clone(archive())
            broken.archive!.views.constellation.nodes = broken.archive!.views.constellation.nodes.filter(
              (node) => node.kind !== 'anchor'
            ).slice(0, 85)
            return broken
          }}
        />,
        async (host) => {
          const error = await waitFor(() => host.querySelector('[data-hsg-error]'), { label: 'truncated error' })
          expect(error).toBeNull()
        }
      ),
    green: () =>
      withOverlay(
        <HsgOverlay
          onClose={() => undefined}
          loader={async () => {
            const broken = clone(archive())
            broken.archive!.views.constellation.nodes = broken.archive!.views.constellation.nodes
              .filter((node) => node.kind !== 'anchor')
              .concat(
                broken.archive!.views.constellation.nodes
                  .filter((node) => node.kind === 'anchor')
                  .slice(0, 85)
              )
            return broken
          }}
        />,
        async (host) => {
          const error = await waitFor(() => host.querySelector('[data-hsg-error]'), { label: 'truncated error' })
          expect(error.textContent).toContain('must contain 86 anchor gems')
        }
      )
  },
  {
    name: 'empty_only_when_archive_total_zero',
    red: () =>
      withOverlay(<HsgOverlay onClose={() => undefined} snapshot={archive()} />, async (host) => {
        const overlay = await readyHost(host)
        expect(overlay.querySelector('[data-hsg-empty]')).not.toBeNull()
      }),
    green: () =>
      withOverlay(<HsgOverlay onClose={() => undefined} snapshot={empty()} />, async (host) => {
        const overlay = await readyHost(host)
        expect(overlay.querySelector('[data-hsg-empty]')?.textContent).toContain('当前无簇')
      })
  },
  {
    name: 'source_badge_from_snapshot',
    red: () =>
      withOverlay(<HsgOverlay onClose={() => undefined} snapshot={live()} />, async (host) => {
        const overlay = await readyHost(host)
        expect(overlay.getAttribute('data-hsg-source')).toBe('archive')
      }),
    green: () =>
      withOverlay(<HsgOverlay onClose={() => undefined} snapshot={live()} />, async (host) => {
        const overlay = await readyHost(host)
        expect(overlay.getAttribute('data-hsg-source')).toBe('live')
        expect(overlay.querySelector('[data-hsg-source="live"]')?.textContent).toBe('live')
      })
  },
  {
    name: 'loading_state_visible',
    red: () =>
      withOverlay(
        <HsgOverlay onClose={() => undefined} loader={async () => live()} />,
        async (host) => {
          await settle(2)
          const overlay = host.querySelector('[data-hsg-overlay]') as HTMLElement
          expect(overlay.getAttribute('data-hsg-state')).toBe('loading')
        }
      ),
    green: async () => {
      let resolve!: (value: HsgUiSnapshot) => void
      const deferred = new Promise<HsgUiSnapshot>((done) => {
        resolve = done
      })
      await withOverlay(
        <HsgOverlay onClose={() => undefined} loader={() => deferred} />,
        async (host) => {
          await settle(1)
          const overlay = host.querySelector('[data-hsg-overlay]') as HTMLElement
          expect(overlay.getAttribute('data-hsg-state')).toBe('loading')
          resolve(live())
          await waitFor(() => host.querySelector('[data-hsg-state="ready"]'), { label: 'ready' })
        }
      )
    }
  },
  {
    name: 'error_state_visible',
    red: () =>
      withOverlay(
        <HsgOverlay
          onClose={() => undefined}
          loader={async () => {
            throw new Error('red boom')
          }}
        />,
        async (host) => {
          await settle(2)
          const overlay = host.querySelector('[data-hsg-overlay]') as HTMLElement
          expect(overlay.getAttribute('data-hsg-state')).toBe('ready')
        }
      ),
    green: () =>
      withOverlay(
        <HsgOverlay
          onClose={() => undefined}
          loader={async () => {
            throw new Error('red boom')
          }}
        />,
        async (host) => {
          const error = await waitFor(() => host.querySelector('[data-hsg-error]'), { label: 'error' })
          expect(error.textContent).toContain('red boom')
        }
      )
  }
]

describe('H-13a red-first two-run harness', () => {
  it('every criterion can be red and green', async () => {
    const results = []
    for (const item of cases) {
      let redRaised = false
      let redError: string | null = null
      try {
        await item.red()
      } catch (error) {
        redRaised = (error as Error)?.name === 'AssertionError'
        redError = redRaised ? null : String((error as Error)?.stack ?? error)
      }
      let greenPassed = false
      let greenError: string | null = null
      try {
        await item.green()
        greenPassed = true
      } catch (error) {
        greenError = String((error as Error)?.stack ?? error)
      }
      results.push({
        case: item.name,
        red_raised: redRaised,
        green_passed: greenPassed,
        red_error: redError,
        green_error: greenError
      })
      expect(redRaised, `${item.name} red must raise AssertionError`).toBe(true)
      expect(greenPassed, `${item.name} green must pass`).toBe(true)
    }

    const payload = {
      total: results.length,
      red_raised: results.filter((item) => item.red_raised).length,
      green_passed: results.filter((item) => item.green_passed).length,
      failed: results.filter((item) => !item.red_raised || !item.green_passed).length,
      cases: results
    }
    mkdirSync(dirname(REPORT_PATH), { recursive: true })
    writeFileSync(REPORT_PATH, `${JSON.stringify(payload, null, 2)}\n`, 'utf8')
  }, 120_000)
})
