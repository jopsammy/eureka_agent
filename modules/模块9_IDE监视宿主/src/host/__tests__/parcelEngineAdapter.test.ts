// parcelEngineAdapter 单元测试（@parcel/watcher mocked——配置断言面：
// V1 三项裁决 + S-B7/N-1/N-13；真实事件投递见 engineBehavior.test.ts 双跑）。
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { IGNORE_DIR_NAMES } from '../../shared/ignoreRules'
import type { EngineFault } from '../engine/engineAdapter'

vi.mock('@parcel/watcher', () => ({
  subscribe: vi.fn()
}))

import * as parcelWatcher from '@parcel/watcher'
import { resolveWatcherBackend } from '../engine/backendPin'
import { isInsideAsar, ParcelEngineAdapter } from '../engine/parcelEngineAdapter'

type EventCb = (err: Error | null, events: Array<{ type: string; path: string }>) => void

const subscribeMock = vi.mocked(parcelWatcher.subscribe)

interface Captured {
  dir: string
  opts: Record<string, unknown>
  cb: EventCb
  unsub: ReturnType<typeof vi.fn>
}

let subs: Captured[]

function lastSub(): Captured {
  const s = subs[subs.length - 1]
  if (!s) throw new Error('无订阅记录')
  return s
}

/** 模拟引擎事件投递（path 携 \\?\ 前缀回来——路线 a 生产形态）。 */
function fireEvents(c: Captured, paths: string[], type = 'update'): void {
  c.cb(null, paths.map((p) => ({ type, path: p })))
}

const CONFIG = {
  backend: 'parcel-windows' as const,
  ignoreMode: 'js-early-exit' as const,
  ignoreGlobs: [],
  debounceMs: 100,
  revalidateIntervalMs: 5000,
  revalidateMaxPaths: 100,
  heartbeatIntervalMs: 2000
}

describe('parcelEngineAdapter 配置断言（V1 三项裁决 + N-10）', () => {
  beforeEach(() => {
    subscribeMock.mockReset()
    subs = []
    subscribeMock.mockImplementation((dir: unknown, cb: unknown, opts: unknown) => {
      const rec: Captured = {
        dir: String(dir),
        cb: cb as EventCb,
        opts: opts as Record<string, unknown>,
        unsub: vi.fn(() => Promise.resolve())
      }
      subs.push(rec)
      return Promise.resolve({ unsubscribe: rec.unsub })
    })
  })

  it('N-10：backend 消费 backendPin 单点（win32=windows / 当前平台解析值；非字面量）', async () => {
    const eng = new ParcelEngineAdapter()
    eng.watchRoots(['d:/ws/a'])
    await eng.settled()
    expect(lastSub().opts.backend).toBe(resolveWatcherBackend())
    if (process.platform === 'win32') {
      expect(lastSub().opts.backend).toBe('windows')
    }
  })

  // 平台维（process.platform 桩）：不依赖宿主平台，直接验证 adapter 经接缝切到 posix 形态。
  for (const [plat, expectedBackend] of [
    ['linux', 'inotify'],
    ['darwin', 'fs-events']
  ] as const) {
    it(`平台维（process.platform 桩=${plat}）：backend=${expectedBackend}、root 正斜杠无前缀、ignore 以 / 拼接`, async () => {
      const desc = Object.getOwnPropertyDescriptor(process, 'platform')
      Object.defineProperty(process, 'platform', { value: plat, configurable: true })
      try {
        const eng = new ParcelEngineAdapter()
        const frames: Array<{ path: string }> = []
        eng.onFrames((f) => frames.push(...f))
        eng.watchRoots(['/home/me/ws/a'])
        await eng.settled()
        const s = lastSub()
        expect(s.opts.backend).toBe(expectedBackend)
        expect(s.dir).toBe('/home/me/ws/a')
        expect(s.dir.startsWith('\\\\?\\')).toBe(false)
        const ignore = s.opts.ignore as string[]
        expect(ignore).toHaveLength(IGNORE_DIR_NAMES.size)
        for (const entry of ignore) {
          expect(entry.startsWith(s.dir + '/')).toBe(true)
        }
        // 出引擎：posix 无前缀，直接归一（小写化 = watcherPlatform 文件头登记的已知偏差）
        fireEvents(s, ['/home/me/ws/a/sub/File.TXT'])
        expect(frames.map((f) => f.path)).toEqual(['/home/me/ws/a/sub/file.txt'])
      } finally {
        if (desc) Object.defineProperty(process, 'platform', desc)
      }
    })
  }

  it('V1① no-glob：引擎配置零 glob 字段（ignore 条目全为绝对路径，无 glob 字符）', async () => {
    const eng = new ParcelEngineAdapter()
    eng.watchRoots(['d:/ws/a'])
    await eng.settled()
    const opts = lastSub().opts
    // 配置键面：只允许 backend + ignore（ignoreGlobs 字段不得出现）
    expect(Object.keys(opts).sort()).toEqual(['backend', 'ignore'])
    const ignore = opts.ignore as string[]
    // 断言口径：剥 '\\?\' 前缀（前缀自身含 '?' 字符）后无任何 glob 元字符
    for (const entry of ignore) {
      const stripped = entry.startsWith('\\\\?\\') ? entry.slice(4) : entry
      expect(stripped).not.toMatch(/[*?\[\]{}]/)
    }
  })

  // 以下 win32 路径形态断言（`\\?\` 前缀 / C:\ 盘符路径）以 win32 守卫——平台维单测见 watcherPlatform.test.ts
  it.skipIf(process.platform !== 'win32')(
    'V1② 入引擎前缀：订阅 root 与 ignorePaths 条目同形带 \\\\?\\ 前缀（前置实证口径）',
    async () => {
      const eng = new ParcelEngineAdapter()
      eng.watchRoots(['d:/ws/a'])
      await eng.settled()
      const s = lastSub()
      expect(s.dir.startsWith('\\\\?\\')).toBe(true)
      expect(s.dir).toContain('d:\\ws\\a')
      const ignore = s.opts.ignore as string[]
      expect(ignore).toHaveLength(IGNORE_DIR_NAMES.size)
      for (const entry of ignore) {
        // 前置实证：条目必须与订阅 root 同形带前缀，否则 C++ 前缀比较永不命中
        expect(entry.startsWith(s.dir + '\\')).toBe(true)
      }
      const names = ignore.map((e) => e.slice(s.dir.length + 1))
      expect(new Set(names)).toEqual(new Set(IGNORE_DIR_NAMES))
    }
  )

  it.skipIf(process.platform !== 'win32')('V1② 出引擎无前缀：带前缀事件路径经剥前缀 + 归一化出帧', async () => {
    const eng = new ParcelEngineAdapter()
    const frames: Array<{ root: string; path: string; kind: string }> = []
    eng.onFrames((f) => frames.push(...f))
    eng.watchRoots(['d:/ws/a'])
    await eng.settled()
    fireEvents(lastSub(), ['\\\\?\\D:\\ws\\a\\sub\\File.TXT'])
    expect(frames).toEqual([{ root: 'd:/ws/a', path: 'd:/ws/a/sub/file.txt', kind: 'change' }])
  })

  it.skipIf(process.platform !== 'win32')('V1③ 混合过滤：嵌套 node_modules 与 *.asar 由 JS 早退 matcher 吸收（引擎级只覆盖 root 层固定目录）', async () => {
    const eng = new ParcelEngineAdapter()
    const frames: Array<{ path: string }> = []
    eng.onFrames((f) => frames.push(...f))
    eng.watchRoots(['d:/ws/a'])
    await eng.settled()
    fireEvents(lastSub(), [
      '\\\\?\\D:\\ws\\a\\src\\ok.ts', // 放行
      '\\\\?\\D:\\ws\\a\\deep\\nested\\node_modules\\pkg\\x.js', // 嵌套目录 → JS matcher 吸收
      '\\\\?\\D:\\ws\\a\\release\\app.asar' // 文件模式 → JS matcher 吸收
    ])
    expect(frames.map((f) => f.path)).toEqual(['d:/ws/a/src/ok.ts'])
  })

  it.skipIf(process.platform !== 'win32')('kind 映射：create/update/delete → add/change/unlink', async () => {
    const eng = new ParcelEngineAdapter()
    const frames: Array<{ kind: string }> = []
    eng.onFrames((f) => frames.push(...f))
    eng.watchRoots(['d:/ws/a'])
    await eng.settled()
    fireEvents(lastSub(), ['\\\\?\\D:\\ws\\a\\a.txt'], 'create')
    fireEvents(lastSub(), ['\\\\?\\D:\\ws\\a\\a.txt'], 'delete')
    expect(frames.map((f) => f.kind)).toEqual(['add', 'unlink'])
  })

  it('watchRoots/unwatchRoots 幂等 + getWatchedRoots 对账', async () => {
    const eng = new ParcelEngineAdapter()
    eng.watchRoots(['d:/ws/a', 'D:\\ws\\A']) // 归一后同 root
    eng.watchRoots(['d:/ws/a'])
    await eng.settled()
    expect(subscribeMock).toHaveBeenCalledTimes(1)
    expect(eng.getWatchedRoots()).toEqual(['d:/ws/a'])
    eng.unwatchRoots(['d:/ws/a'])
    eng.unwatchRoots(['d:/ws/a']) // 未监听条目忽略
    await eng.settled()
    expect(lastSub().unsub).toHaveBeenCalledTimes(1)
    expect(eng.getWatchedRoots()).toEqual([])
  })
})

describe('parcelEngineAdapter 鲁棒性（S-B7 / N-1 / N-13 / asar 自检）', () => {
  beforeEach(() => {
    subscribeMock.mockReset()
    subs = []
    subscribeMock.mockImplementation((dir: unknown, cb: unknown, opts: unknown) => {
      const rec: Captured = {
        dir: String(dir),
        cb: cb as EventCb,
        opts: opts as Record<string, unknown>,
        unsub: vi.fn(() => Promise.resolve())
      }
      subs.push(rec)
      return Promise.resolve({ unsubscribe: rec.unsub })
    })
  })

  it('S-B7：帧回调内抛异常不崩进程——收编为 callback-exception fault，后续事件照流', async () => {
    const faults: EngineFault[] = []
    const eng = new ParcelEngineAdapter({ onFault: (f) => faults.push(f) })
    let calls = 0
    eng.onFrames(() => {
      calls++
      throw new Error('listener boom')
    })
    eng.watchRoots(['d:/ws/a'])
    await eng.settled()
    fireEvents(lastSub(), ['\\\\?\\D:\\ws\\a\\a.txt'])
    fireEvents(lastSub(), ['\\\\?\\D:\\ws\\a\\b.txt'])
    expect(calls).toBe(2) // 两次回调均被触发（第一次的异常未中断引擎）
    expect(faults.filter((f) => f.kind === 'callback-exception')).toHaveLength(2)
  })

  it('N-1：Buffer overflow err → engine-overflow fault + 立即 resubscribe', async () => {
    const faults: EngineFault[] = []
    const eng = new ParcelEngineAdapter({ onFault: (f) => faults.push(f) })
    eng.watchRoots(['d:/ws/a'])
    await eng.settled()
    expect(eng.getWatchedRoots()).toEqual(['d:/ws/a'])
    lastSub().cb(new Error('Buffer overflow. Some events may have been lost.'), [])
    await eng.settled()
    expect(faults.some((f) => f.kind === 'engine-overflow' && f.detail.includes('resubscribe'))).toBe(true)
    expect(subscribeMock).toHaveBeenCalledTimes(2) // 初次 + 重订阅
    expect(eng.getWatchedRoots()).toEqual(['d:/ws/a'])
  })

  it('N-13：close 先 unwatchAll 再释放；幂等；帧出口关闭', async () => {
    const eng = new ParcelEngineAdapter()
    const frames: unknown[] = []
    eng.onFrames((f) => frames.push(...f))
    eng.watchRoots(['d:/ws/a', 'd:/ws/b'])
    await eng.settled()
    expect(eng.getWatchedRoots()).toHaveLength(2)
    await eng.close()
    expect(subs.every((s) => s.unsub.mock.calls.length === 1)).toBe(true)
    expect(eng.getWatchedRoots()).toEqual([])
    await eng.close() // 幂等
    fireEvents(subs[0], ['\\\\?\\D:\\ws\\a\\a.txt']) // close 后迟到的回调不产生帧
    expect(frames).toEqual([])
  })

  it('close 与在途 subscribe 竞态：到手订阅立即自拆，零残留', async () => {
    let release: (() => void) | null = null
    subscribeMock.mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          release = () =>
            resolve({ unsubscribe: vi.fn(() => Promise.resolve()) } as never)
        })
    )
    const eng = new ParcelEngineAdapter()
    eng.watchRoots(['d:/ws/a'])
    // 等 subscribe 进入在途（原生调用挂起）再 close——这才是竞态本意
    await vi.waitFor(() => expect(release).not.toBeNull())
    const closed = eng.close()
    release!()
    await closed
    expect(eng.getWatchedRoots()).toEqual([])
  })

  it('asar 自检：原生路径命中 .asar 包内 → start ok=false + detail（fail-visible 不抛出）', async () => {
    const eng = new ParcelEngineAdapter({
      resolveNativePath: () => 'C:\\app\\resources\\app.asar\\node_modules\\@parcel\\watcher-win32-x64\\watcher.node'
    })
    const r = await eng.start(CONFIG)
    expect(r.backend).toBe('parcel-windows')
    expect(r.ok).toBe(false)
    expect(r.detail).toContain('asar')
    expect(r.detail).toContain('asarUnpack')
  })

  it('asar 自检：asar.unpacked 路径放行（\\.asar[\\\\/] 不误伤）+ 行为自检 ok', async () => {
    subscribeMock.mockImplementation((dir: unknown, cb: unknown) => {
      const rec: Captured = {
        dir: String(dir),
        cb: cb as EventCb,
        opts: {},
        unsub: vi.fn(() => Promise.resolve())
      }
      subs.push(rec)
      // 自检订阅：首个事件立即回环
      queueMicrotask(() => (cb as (e: null, ev: Array<{ type: string; path: string }>) => void)(null, []))
      return Promise.resolve({ unsubscribe: rec.unsub })
    })
    const eng = new ParcelEngineAdapter({
      resolveNativePath: () => 'C:\\app\\resources\\app.asar.unpacked\\node_modules\\@parcel\\watcher-win32-x64\\watcher.node'
    })
    const r = await eng.start(CONFIG)
    expect(r.ok).toBe(true)
    expect(r.backend).toBe('parcel-windows')
    expect(typeof r.scanMs).toBe('number')
  })

  it('isInsideAsar 判定单元：.asar/ 命中；.asar.unpacked/ 与普通路径放行', () => {
    expect(isInsideAsar('C:\\x\\app.asar\\node_modules\\w.node')).toBe(true)
    expect(isInsideAsar('C:/x/app.asar/node_modules/w.node')).toBe(true)
    expect(isInsideAsar('C:\\x\\app.asar.unpacked\\node_modules\\w.node')).toBe(false)
    expect(isInsideAsar('D:\\repo\\node_modules\\w.node')).toBe(false)
  })
})
