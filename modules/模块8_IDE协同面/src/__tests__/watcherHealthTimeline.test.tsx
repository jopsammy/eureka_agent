/**
 * F7 §七 降级可见性——模块8 状态条呈现用例（M3-B 迁移：时间线 → IdeStatusBar；先红后绿）。
 *
 * 变更文档：.trae/documents/20260914_模块8_watcher降级可见性.md（原始落地）+
 * .trae/documents/20261008_模块8_时间线下线与diff认知重造.md（模块8-20261008-05，
 * M3-B 承接迁移：人类阉掉时间线，F7 §七 硬承诺改由治理信号条承接）。
 *
 * 判据：watcher 宿主降级事件（{ state, kind, detail, atMs }）进入 store 后，人类必须
 * 明确读出「watcher 子进程不可用 / 自动恢复中 / 已恢复」，且条目携带治理语义标记
 * （data-gov-block=governance-push）——与治理信号条同区隔。
 *
 * M3-B 语义：状态条 = 当前态（最新帧）；历史帧保留于 store（WATCHER_HEALTH_MAX）。
 * 「无治理信号且无降级帧 → 整行不渲染」的 R9-3 按需语义保持。
 *
 * 红先证：改前 IdeStatusBar 不消费 watcherHealth（时间线才是唯一渲染面）——
 * 首案起全部降级断言失败（RED）；实施后 GREEN（证据
 * test_reports/f21/r10/m3_b_panel/red|green/red|green_watcher_statusbar.txt）。
 *
 * 文案经 i18n defaultValue 承载：本测试 i18n resources 为空 → 渲染 defaultValue 中文，
 * 生产经 cherry zh-cn.json 资源命中同义文案（键已同步落 locale）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, beforeEach, describe, expect, it } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest } from '../deps'
import { GOV_BLOCK_ATTR, GOV_BLOCK_CLASS } from '../governance'
import { idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'
import { IdeStatusBar } from '../IdeStatusBar'
import type { IdePanelWatcherHealthFrame } from '../types'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

beforeAll(async () => {
  if (!i18n.isInitialized) {
    await i18n.use(initReactI18next).init({ lng: 'zh-CN', fallbackLng: 'zh-CN', resources: {} })
  }
  initIdePanelHost({
    useSession: () => ({ session: null }),
    useTheme: () => ({ theme: 'dark' }),
    useU6SignalBuckets: () => ({ bySignalId: {}, governanceStatus: [], awaitingHuman: [] }),
    foldAwaitingEntries: () => [],
    logger: { warn: () => undefined }
  })
})

afterAll(() => {
  resetIdePanelHostForTest()
})

beforeEach(() => {
  resetIdePanelStoreForTest()
})

let container: HTMLDivElement
let root: Root | null = null

async function mount(): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(<IdeStatusBar />)
  })
  return container
}

async function unmount() {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
}

const degraded = (state: IdePanelWatcherHealthFrame['state'], kind: IdePanelWatcherHealthFrame['kind']): IdePanelWatcherHealthFrame => ({
  state,
  kind,
  atMs: 1_700_000_000_000
})

describe('F7 §七 降级可见性——模块8 IdeStatusBar 承接（M3-B）', () => {
  it('BACKOFF → 显式「watcher 子进程不可用，自动恢复中」条目', async () => {
    idePanelStore.addWatcherHealth(degraded('BACKOFF', 'state-change'))
    const el = await mount()
    expect(el.textContent).toContain('watcher 子进程不可用')
    expect(el.textContent).toContain('自动恢复中')
    const item = el.querySelector('[data-testid="ide-panel-watcher-health"]')
    expect(item, '改前红：状态条不消费 watcherHealth（时间线为唯一渲染面）').not.toBeNull()
    expect(item!.getAttribute('data-state')).toBe('BACKOFF')
    await unmount()
  })

  it('QUIESCED 熔断 → 显式「watcher 子进程不可用」条目（无自动恢复）', async () => {
    idePanelStore.addWatcherHealth(degraded('QUIESCED', 'state-change'))
    const el = await mount()
    expect(el.textContent).toContain('watcher 子进程不可用')
    expect(el.querySelector('[data-testid="ide-panel-watcher-health"]')!.getAttribute('data-state')).toBe('QUIESCED')
    await unmount()
  })

  it('recovered → 显式「watcher 已恢复」条目（降级后恢复必须可读）', async () => {
    idePanelStore.addWatcherHealth(degraded('RUNNING', 'recovered'))
    const el = await mount()
    expect(el.textContent).toContain('已恢复')
    expect(el.querySelector('[data-testid="ide-panel-watcher-health"]')!.getAttribute('data-kind')).toBe('recovered')
    await unmount()
  })

  it('fault → 显式「watcher 子进程不可用」条目（透传 detail）', async () => {
    idePanelStore.addWatcherHealth({ state: 'RUNNING', kind: 'fault', detail: 'crash-signature', atMs: 1 })
    const el = await mount()
    expect(el.textContent).toContain('watcher 子进程不可用')
    expect(el.textContent).toContain('crash-signature')
    await unmount()
  })

  it('治理区隔：降级条目携带 gov-block 语义标记（governance-push）+ 状态条根标记不变', async () => {
    idePanelStore.addWatcherHealth(degraded('BACKOFF', 'state-change'))
    const el = await mount()
    const bar = el.querySelector('[data-testid="ide-panel-status-bar"]')!
    expect(bar.classList.contains(GOV_BLOCK_CLASS)).toBe(true)
    expect(bar.getAttribute(GOV_BLOCK_ATTR)).toBe('ide-status-bar')
    const item = el.querySelector('[data-testid="ide-panel-watcher-health"]')!
    expect(item.classList.contains(GOV_BLOCK_CLASS)).toBe(true)
    expect(item.getAttribute(GOV_BLOCK_ATTR)).toBe('governance-push')
    await unmount()
  })

  it('多帧（BACKOFF→recovered）→ 条目呈现最新帧（当前态语义）', async () => {
    idePanelStore.addWatcherHealth(degraded('BACKOFF', 'state-change'))
    idePanelStore.addWatcherHealth(degraded('RUNNING', 'recovered'))
    const el = await mount()
    const item = el.querySelector('[data-testid="ide-panel-watcher-health"]')!
    expect(item.getAttribute('data-kind')).toBe('recovered')
    expect(el.textContent).toContain('已恢复')
    expect(el.textContent).not.toContain('自动恢复中')
    await unmount()
  })

  it('无治理信号且无降级帧 → 整行不渲染（R9-3 按需语义保持）', async () => {
    const el = await mount()
    expect(el.querySelector('[data-testid="ide-panel-status-bar"]')).toBeNull()
    expect(el.querySelector('[data-testid="ide-panel-watcher-health"]')).toBeNull()
    await unmount()
  })

  it('store：addWatcherHealth 入态（数据面保留——历史帧全量落 store）', () => {
    idePanelStore.addWatcherHealth(degraded('BACKOFF', 'state-change'))
    idePanelStore.addWatcherHealth(degraded('RUNNING', 'recovered'))
    const state = idePanelStore.getState()
    expect(state.watcherHealth.length).toBe(2)
    expect(state.watcherHealth[0].state).toBe('BACKOFF')
    expect(state.watcherHealth[1].kind).toBe('recovered')
  })
})
