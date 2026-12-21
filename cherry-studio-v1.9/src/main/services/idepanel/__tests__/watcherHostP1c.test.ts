/**
 * P1-C（E29-β）根归一化 + desired/watched 对照测试。
 * 反事实：畸形根/分隔符形态差在归一化前会造成 rootsDiff 双向非空假差异（E29-α §5.1 实测）。
 */
import { describe, expect, it, vi } from 'vitest'

vi.mock('electron', () => ({
  app: { isPackaged: false, getAppPath: vi.fn(() => '/repo/cherry-studio-v1.9') },
  utilityProcess: { fork: vi.fn() }
}))

import { normalizeRoot, WatcherHostClient } from '../watcher/client/watcherHostClient'

describe('E29-β P1-C：normalizeRoot 与 healthSnapshot rootsDiff', () => {
  it('红①：normalizeRoot 归一 分隔符/盘符大小写/畸形盘符根/尾斜杠', () => {
    expect(normalizeRoot('d:\\ws\\a')).toBe('d:/ws/a')
    expect(normalizeRoot('D:/ws/a/')).toBe('d:/ws/a')
    expect(normalizeRoot('d:sandbox')).toBe('d:/sandbox') // 畸形根：盘符后缺分隔符 → 补
    expect(normalizeRoot('/home/foo/')).toBe('/home/foo')
    expect(normalizeRoot('d:\\ws//a')).toBe('d:/ws/a')
  })

  it('红②：归一化后 desired vs watched 差集——畸形根/分隔符差不再造双向假差异', () => {
    const c = new WatcherHostClient({}, {})
    ;(c as unknown as { lastHeartbeatPayload: unknown }).lastHeartbeatPayload = {
      seq: 1,
      rssBytes: 1,
      watchedRoots: ['d:/ws/a'],
      lastFrameSeq: 0
    }
    ;(c as unknown as { mirror: { addRoots: (r: string[]) => void } }).mirror.addRoots(['d:\\ws\\a', 'd:sandbox'])
    const hs = c.healthSnapshot
    expect(hs.desiredRoots).toEqual(['d:/ws/a', 'd:/sandbox'])
    expect(hs.lastHeartbeat!.watchedRoots).toEqual(['d:/ws/a'])
    expect(hs.rootsDiff).toEqual({ missing: ['d:/sandbox'], extra: [] })
  })
})
