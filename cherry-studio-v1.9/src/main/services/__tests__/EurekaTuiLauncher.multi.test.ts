/**
 * TUI 多开会话（2026-12-08 人类指令「每按一次就多开一个 tui」）— 通道 A 单测。
 *
 * 判据：删除单例 `current` → `sessions` Map（key = webContents.id）；`spawn()` 每次新建
 * BrowserWindow + node-pty；1:1 按会话路由 input/resize/output；kill(pid) 精确、kill() 清全部；
 * closed 只清自身会话；关闭后重开是新会话（不复活旧状态）。
 *
 * 红先证：本文件先对旧单例实现跑必红（两次 spawn 只复用），实现后转绿。
 */
import { describe, expect, it } from 'vitest'

import { EUREKA_TUI_CHANNELS, EurekaTuiLauncher, type TuiPty } from '../EurekaTuiLauncher'

interface PtyRecord {
  pid: number
  writes: string[]
  resizes: Array<[number, number]>
  kills: number
  emitData: (d: string) => void
  emitExit: (e: { exitCode: number; signal?: number }) => void
}

function makePty(pid: number): { pty: TuiPty; rec: PtyRecord } {
  let dataCb: ((d: string) => void) | null = null
  let exitCb: ((e: { exitCode: number; signal?: number }) => void) | null = null
  const rec: PtyRecord = {
    pid,
    writes: [],
    resizes: [],
    kills: 0,
    emitData: (d) => dataCb?.(d),
    emitExit: (e) => exitCb?.(e)
  }
  const pty: TuiPty = {
    pid,
    onData: (cb) => {
      dataCb = cb
    },
    onExit: (cb) => {
      exitCb = cb
    },
    write: (d) => {
      rec.writes.push(d)
    },
    resize: (cols, rows) => {
      rec.resizes.push([cols, rows])
    },
    kill: () => {
      rec.kills += 1
    }
  }
  return { pty, rec }
}

interface FakeWindow {
  id: number
  focusCount: number
  closeCount: number
  destroyCount: number
  sends: Array<{ channel: string; payload: unknown }>
  fireDidFinishLoad: () => void
  fireClosed: () => void
  isDestroyedNow: () => boolean
  win: any
}

function makeWindow(id: number, pos: { x: number; y: number } = { x: 100, y: 100 }): FakeWindow {
  let destroyed = false
  const closedHandlers: Array<() => void> = []
  let loadHandler: (() => void) | null = null
  const sends: Array<{ channel: string; payload: unknown }> = []
  // 返回同一可变对象（计数在 win 回调内原地自增，不能是快照拷贝）。
  const fake: FakeWindow = {
    id,
    focusCount: 0,
    closeCount: 0,
    destroyCount: 0,
    sends,
    fireDidFinishLoad: () => loadHandler?.(),
    fireClosed: () => {
      destroyed = true
      for (const h of closedHandlers.slice()) h()
    },
    isDestroyedNow: () => destroyed,
    win: null as any
  }
  const webContents = {
    id,
    on: (ev: string, cb: () => void) => {
      if (ev === 'did-finish-load') loadHandler = cb
    },
    send: (channel: string, payload: unknown) => {
      sends.push({ channel, payload })
    },
    isDestroyed: () => destroyed
  }
  const win = {
    webContents,
    isDestroyed: () => destroyed,
    focus: () => {
      fake.focusCount += 1
    },
    close: () => {
      fake.closeCount += 1
      if (!destroyed) {
        destroyed = true
        for (const h of closedHandlers.slice()) h()
      }
    },
    destroy: () => {
      fake.destroyCount += 1
      destroyed = true
      for (const h of closedHandlers.slice()) h()
    },
    on: (ev: string, cb: () => void) => {
      if (ev === 'closed') closedHandlers.push(cb)
    },
    getPosition: () => [pos.x, pos.y] as [number, number],
    setPosition: (x: number, y: number) => {
      pos.x = x
      pos.y = y
    }
  }
  fake.win = win
  return fake
}

function setupLauncher(pids: number[], winCount = pids.length) {
  const ptys: PtyRecord[] = []
  const windows: FakeWindow[] = []
  let spawnCount = 0
  for (let i = 0; i < pids.length; i += 1) {
    const made = makePty(pids[i])
    ptys.push(made.rec)
    ;(ptys as any)[i].__pty = made.pty
  }
  for (let i = 0; i < winCount; i += 1) {
    windows.push(makeWindow(1000 + i))
  }
  const winQueue = windows.slice()
  const launcher = new EurekaTuiLauncher({
    spawnPty: () => {
      const made = (ptys[spawnCount] as any).__pty as TuiPty
      spawnCount += 1
      return made
    },
    createWindow: () => {
      const w = winQueue.shift()!
      return w.win
    },
    projectRoot: () => 'C:/proj',
    resolveBridgeUrl: () => 'http://127.0.0.1:8770',
    binaryExists: () => true,
    isPackaged: () => false,
    userDataPath: () => 'C:/userData'
  })
  return { launcher, ptys, windows }
}

describe('TUI 多开 · spawn 每次新建独立会话', () => {
  it('连续 spawn 两次 → 两个不同 pid、两次 PTY spawn、首个窗口未被 focus', () => {
    const { launcher, ptys, windows } = setupLauncher([111, 222])
    const r1 = launcher.spawn()
    const r2 = launcher.spawn()
    expect(r1.pid).toBe(111)
    expect(r2.pid).toBe(222)
    expect(r1.pid).not.toBe(r2.pid)
    expect(ptys.length).toBe(2)
    // 旧单例会 focus 复用第一个窗口；多开实现绝不 focus 复用。
    expect(windows[0].focusCount).toBe(0)
    // 两个窗口都被使用。
    expect(windows[1].closeCount).toBe(0)
    launcher.kill()
  })

  it('连续 spawn 3 次 → 级联位置 base / base+24 / base+48（相对最近创建会话，不再彼此重叠）', () => {
    const { launcher, windows } = setupLauncher([111, 222, 333], 3)
    launcher.spawn()
    launcher.spawn()
    launcher.spawn()
    const base = windows[0].win.getPosition() as [number, number]
    expect(base).toEqual([100, 100])
    expect(windows[1].win.getPosition()).toEqual([base[0] + 24, base[1] + 24])
    expect(windows[2].win.getPosition()).toEqual([base[0] + 48, base[1] + 48])
    launcher.kill()
  })

  it('关闭中间窗口后再 spawn → 基准取仍存活的最近会话（win3），不在旧基准上重叠', () => {
    const { launcher, windows } = setupLauncher([111, 222, 333, 444], 4)
    launcher.spawn()
    launcher.spawn()
    launcher.spawn()
    const win3Pos = windows[2].win.getPosition() as [number, number]
    expect(win3Pos).toEqual([148, 148])
    // 关闭中间窗口（win2）→ 最近存活会话变为 win3。
    windows[1].fireClosed()
    launcher.spawn()
    expect(windows[3].win.getPosition()).toEqual([win3Pos[0] + 24, win3Pos[1] + 24])
    launcher.kill()
  })

  it('PTY1 输出只下发 win1，win2 不收（按会话隔离）', () => {
    const { launcher, ptys, windows } = setupLauncher([111, 222])
    launcher.spawn()
    launcher.spawn()
    ptys[0].emitData('hello-from-1')
    // 载入完成后 flush 缓冲 → 只发送到会话 1 的窗口。
    windows[0].fireDidFinishLoad()
    windows[1].fireDidFinishLoad()
    const win1Data = windows[0].sends.filter((s) => s.channel === EUREKA_TUI_CHANNELS.data)
    const win2Data = windows[1].sends.filter((s) => s.channel === EUREKA_TUI_CHANNELS.data)
    expect(win1Data.length).toBe(1)
    expect(win1Data[0].payload).toBe('hello-from-1')
    expect(win2Data.length).toBe(0)
    launcher.kill()
  })

  it('sender=win2 的 input/resize 只写 pty2，不写 pty1', () => {
    const { launcher, ptys, windows } = setupLauncher([111, 222])
    launcher.spawn()
    launcher.spawn()
    ;(launcher as any).onRendererInput({ sender: windows[1].win.webContents }, 'typed')
    ;(launcher as any).onRendererResize({ sender: windows[1].win.webContents }, { cols: 120, rows: 40 })
    expect(ptys[1].writes).toEqual(['typed'])
    expect(ptys[0].writes).toEqual([])
    expect(ptys[1].resizes).toEqual([[120, 40]])
    expect(ptys[0].resizes).toEqual([])
    launcher.kill()
  })

  it('kill(pid1) 只杀 pty1/关 win1，pty2 存活 win2 未关；kill() 清全部', () => {
    const { launcher, ptys, windows } = setupLauncher([111, 222])
    launcher.spawn()
    launcher.spawn()
    const res = launcher.kill(111)
    expect(res.killed).toEqual([111])
    expect(ptys[0].kills).toBe(1)
    expect(windows[0].closeCount).toBe(1)
    expect(windows[0].isDestroyedNow()).toBe(true)
    expect(ptys[1].kills).toBe(0)
    expect(windows[1].closeCount).toBe(0)
    expect(windows[1].isDestroyedNow()).toBe(false)
    // 剩余会话仍可 input。
    ;(launcher as any).onRendererInput({ sender: windows[1].win.webContents }, 'still-alive')
    expect(ptys[1].writes).toEqual(['still-alive'])
    // 全量清理。
    const all = launcher.kill()
    expect(all.killed).toEqual([222])
    expect(ptys[1].kills).toBe(1)
    expect(windows[1].closeCount).toBe(1)
  })

  it('win1 closed 只清会话1，会话2 仍可 input', () => {
    const { launcher, ptys, windows } = setupLauncher([111, 222])
    launcher.spawn()
    launcher.spawn()
    windows[0].fireClosed()
    expect(ptys[0].kills).toBe(1)
    ;(launcher as any).onRendererInput({ sender: windows[1].win.webContents }, 'session-2-ok')
    expect(ptys[1].writes).toEqual(['session-2-ok'])
    // 已关闭会话的 sender 被忽略（不误写他人）。
    ;(launcher as any).onRendererInput({ sender: windows[0].win.webContents }, 'stale')
    expect(ptys[1].writes).toEqual(['session-2-ok'])
    expect(ptys[0].writes).toEqual([])
    launcher.kill()
  })

  it('spawn → close → 再 spawn 仍是新会话（不复活旧状态）', () => {
    const { launcher, ptys, windows } = setupLauncher([111, 222], 2)
    const r1 = launcher.spawn()
    expect(r1.pid).toBe(111)
    windows[0].fireClosed()
    const r2 = launcher.spawn()
    expect(r2.pid).toBe(222)
    // 新会话可正常 input（旧状态未复活、新 pty 接线完成）。
    ;(launcher as any).onRendererInput({ sender: windows[1].win.webContents }, 'new-session')
    expect(ptys[1].writes).toEqual(['new-session'])
    expect(ptys[0].writes).toEqual([])
    launcher.kill()
  })
})

describe('TUI 多开 · 假窗口缺 setPosition 时安全跳过级联偏移', () => {
  it('createWindow 返回无 getPosition/setPosition 的窗口不崩、第二次 spawn 仍成功', () => {
    const made: TuiPty[] = []
    const ptys: PtyRecord[] = []
    for (const pid of [111, 222]) {
      const m = makePty(pid)
      made.push(m.pty)
      ptys.push(m.rec)
    }
    let i = 0
    const minimalWin = (n: number) => ({
      webContents: { id: n, on: () => {}, send: () => {}, isDestroyed: () => false },
      isDestroyed: () => false,
      focus: () => {},
      close: () => {},
      destroy: () => {},
      on: () => {}
    })
    let w = 1000
    const launcher = new EurekaTuiLauncher({
      spawnPty: () => made[i++],
      createWindow: () => minimalWin(w++) as any,
      projectRoot: () => 'C:/proj',
      resolveBridgeUrl: () => 'http://127.0.0.1:8770',
      binaryExists: () => true,
      isPackaged: () => false,
      userDataPath: () => 'C:/userData'
    })
    expect(() => {
      launcher.spawn()
      launcher.spawn()
    }).not.toThrow()
    expect(ptys.length).toBe(2)
    expect(() => launcher.kill()).not.toThrow()
  })
})
