/**
 * F21 M4-B2 —— 人类终端 PTY 服务单测（通道 A · 逻辑层；PTY 以 mock 替身注入）。
 *
 * 变更文档：.trae/documents/20261009_模块8_人类终端实现.md（模块8-20261009-02）；
 * 提案 = 20261008_模块8_人类终端立案与可行性.md §3.4/§3.5。
 *
 * 覆盖判据（契约提案 §3.5 逐字段）：
 * - spawn：ht- 前缀 terminal_id / pid / cols / rows / shell；UTF-8 前置注入；
 *   cwd 三态（缺省兜底 / 合法传入 / 非法拒绝且不 spawn）；
 * - 上限 8（第 9 个 HumanTerminalLimitError；释放后可再开）；
 * - write/resize 转发；未知/已退出 terminal_id → HumanTerminalGoneError（显式不静默）；
 * - kill 幂等（true→false）且不产 exit 帧（意图关闭抑制）；
 * - 自然退出：data 帧（event_id 递增）/ exit 帧（exit_code/signal）+ 清理 + 后续 write GONE；
 * - 清理钩子：render-process-gone / destroyed / did-start-navigation（仅主 frame）→
 *   按 owner 杀；before-quit → killAll；重复挂接幂等。
 *
 * 红先证（popper-sword-coding 两跑制 + 受控回摆）：见证据 test_reports/f21/r10/m4_b2/。
 */
import { describe, expect, it, vi } from 'vitest'

import {
  HUMAN_TERMINAL_INIT_COMMAND,
  HUMAN_TERMINAL_MAX,
  HumanTerminalGoneError,
  HumanTerminalInvalidCwdError,
  HumanTerminalLimitError,
  HumanTerminalService,
  registerHumanTerminalCleanup,
  type HumanTerminalFrame,
  type PtyLike,
  type PtySpawnOptions
} from '../humanTerminalService'

/** mock PTY 替身（控制面：发射 data/exit；观测面：written/resizes/killed）。 */
class FakePty implements PtyLike {
  pid = 4242
  written: string[] = []
  resizes: Array<[number, number]> = []
  killed = 0
  private dataCb: ((data: string) => void) | null = null
  private exitCb: ((event: { exitCode: number; signal?: number }) => void) | null = null

  onData(cb: (data: string) => void): void {
    this.dataCb = cb
  }

  onExit(cb: (event: { exitCode: number; signal?: number }) => void): void {
    this.exitCb = cb
  }

  write(data: string): void {
    this.written.push(data)
  }

  resize(cols: number, rows: number): void {
    this.resizes.push([cols, rows])
  }

  kill(): void {
    this.killed += 1
  }

  emitData(data: string): void {
    this.dataCb?.(data)
  }

  emitExit(event: { exitCode: number; signal?: number }): void {
    this.exitCb?.(event)
  }
}

interface Harness {
  service: HumanTerminalService
  ptys: FakePty[]
  frames: HumanTerminalFrame[]
  spawnCalls: Array<{ file: string; args: string[]; options: PtySpawnOptions }>
  validateCalls: string[]
}

function makeHarness(overrides: { validate?: (cwd: string) => boolean } = {}): Harness {
  const ptys: FakePty[] = []
  const frames: HumanTerminalFrame[] = []
  const spawnCalls: Array<{ file: string; args: string[]; options: PtySpawnOptions }> = []
  const validateCalls: string[] = []
  const service = new HumanTerminalService({
    spawnPty: (file, args, options) => {
      const pty = new FakePty()
      ptys.push(pty)
      spawnCalls.push({ file, args, options })
      return pty
    },
    emit: (frame) => frames.push(frame),
    validateCwd: (cwd) => {
      validateCalls.push(cwd)
      return overrides.validate ? overrides.validate(cwd) : true
    },
    defaultCwd: () => 'C:/fake-home'
  })
  return { service, ptys, frames, spawnCalls, validateCalls }
}

const spawnInput = { cols: 100, rows: 30 }

describe('M4B2-S1：spawn（建 PTY + UTF-8 前置注入 + 返回契约面）', () => {
  it('spawn 成功 → ht- 前缀 id / pid / cols / rows / shell；首写 = UTF-8 注入命令', () => {
    const h = makeHarness()
    const result = h.service.spawn(11, spawnInput)
    expect(result.terminal_id).toMatch(/^ht-/)
    expect(result.pid).toBe(4242)
    expect(result.cols).toBe(100)
    expect(result.rows).toBe(30)
    expect(result.shell).toBeTruthy()
    expect(h.service.size()).toBe(1)
    expect(h.ptys[0].written[0]).toBe(HUMAN_TERMINAL_INIT_COMMAND)
    expect(h.spawnCalls[0].options.cols).toBe(100)
    expect(h.spawnCalls[0].options.rows).toBe(30)
  })

  it('cwd 缺省 → defaultCwd 兜底（不触 validate）；提供合法 cwd → 透传 spawn options', () => {
    const h = makeHarness()
    h.service.spawn(1, spawnInput)
    expect(h.spawnCalls[0].options.cwd).toBe('C:/fake-home')
    expect(h.validateCalls).toHaveLength(0)

    const h2 = makeHarness()
    h2.service.spawn(1, { ...spawnInput, cwd: 'D:/ws' })
    expect(h2.spawnCalls[0].options.cwd).toBe('D:/ws')
    expect(h2.validateCalls).toEqual(['D:/ws'])
  })

  it('cwd 提供但非法 → HumanTerminalInvalidCwdError 且不 spawn（显式拒绝不静默回退）', () => {
    const h = makeHarness({ validate: () => false })
    expect(() => h.service.spawn(1, { ...spawnInput, cwd: 'D:/nope' })).toThrow(HumanTerminalInvalidCwdError)
    expect(h.ptys).toHaveLength(0)
    expect(h.service.size()).toBe(0)
  })
})

describe('M4B2-S2：上限 8（主进程权威 enforce）', () => {
  it('第 9 个 spawn → HumanTerminalLimitError；kill 释放后可再开', () => {
    const h = makeHarness()
    const ids: string[] = []
    for (let i = 0; i < HUMAN_TERMINAL_MAX; i += 1) {
      ids.push(h.service.spawn(1, spawnInput).terminal_id)
    }
    expect(h.service.size()).toBe(HUMAN_TERMINAL_MAX)
    expect(() => h.service.spawn(1, spawnInput)).toThrow(HumanTerminalLimitError)
    expect(h.service.kill(ids[0])).toBe(true)
    expect(h.service.size()).toBe(HUMAN_TERMINAL_MAX - 1)
    expect(() => h.service.spawn(1, spawnInput)).not.toThrow()
  })
})

describe('M4B2-S3：write / resize（转发 + GONE 显式）', () => {
  it('write 转发至 PTY（注入命令后的按键序 = 第二笔）；resize 转发并更新记账', () => {
    const h = makeHarness()
    const { terminal_id } = h.service.spawn(1, spawnInput)
    h.service.write(terminal_id, 'echo M4B2_OK\r')
    expect(h.ptys[0].written).toEqual([HUMAN_TERMINAL_INIT_COMMAND, 'echo M4B2_OK\r'])
    h.service.resize(terminal_id, 120, 40)
    expect(h.ptys[0].resizes).toEqual([[120, 40]])
    // 记账更新后继续可用（无抛错）
    h.service.write(terminal_id, 'next')
    expect(h.ptys[0].written[2]).toBe('next')
  })

  it('未知 terminal_id → HumanTerminalGoneError；已退出 → 同样 GONE', () => {
    const h = makeHarness()
    expect(() => h.service.write('ht-not-exist', 'x')).toThrow(HumanTerminalGoneError)
    expect(() => h.service.resize('ht-not-exist', 80, 24)).toThrow(HumanTerminalGoneError)
    const { terminal_id } = h.service.spawn(1, spawnInput)
    h.ptys[0].emitExit({ exitCode: 0 })
    expect(() => h.service.write(terminal_id, 'x')).toThrow(HumanTerminalGoneError)
  })
})

describe('M4B2-S4：kill（幂等 + 意图关闭抑制 exit 帧）', () => {
  it('kill 首次 true / 再次 false（幂等）；PTY.kill 恰一次；不产 exit 帧', () => {
    const h = makeHarness()
    const { terminal_id } = h.service.spawn(1, spawnInput)
    expect(h.service.kill(terminal_id)).toBe(true)
    expect(h.service.kill(terminal_id)).toBe(false)
    expect(h.ptys[0].killed).toBe(1)
    // 意图关闭后迟到的 onExit 不产 exit 帧（句柄已摘除）
    h.ptys[0].emitExit({ exitCode: 1 })
    expect(h.frames).toHaveLength(0)
    expect(h.service.size()).toBe(0)
  })
})

describe('M4B2-S5：自然退出（data/exit 帧 + 清理）', () => {
  it('data 帧（event_id 递增）；exit 帧（exit_code/signal）；退出后 size 归零', () => {
    const h = makeHarness()
    const { terminal_id } = h.service.spawn(1, spawnInput)
    h.ptys[0].emitData('hello')
    h.ptys[0].emitData(' world')
    expect(h.frames).toHaveLength(2)
    expect(h.frames[0]).toMatchObject({ terminal_id, data: 'hello' })
    expect(h.frames[1]).toMatchObject({ terminal_id, data: ' world' })
    const id0 = (h.frames[0] as { event_id: string }).event_id
    const id1 = (h.frames[1] as { event_id: string }).event_id
    expect(id0).not.toBe(id1)
    h.ptys[0].emitExit({ exitCode: 3, signal: 15 })
    const exitFrame = h.frames[2] as { terminal_id: string; exit_code: number; signal?: number }
    expect(exitFrame.terminal_id).toBe(terminal_id)
    expect(exitFrame.exit_code).toBe(3)
    expect(exitFrame.signal).toBe(15)
    expect(h.service.size()).toBe(0)
  })

  it('exit 后重复 emitExit 不再产帧（去重幂等）', () => {
    const h = makeHarness()
    h.service.spawn(1, spawnInput)
    h.ptys[0].emitExit({ exitCode: 0 })
    h.ptys[0].emitExit({ exitCode: 0 })
    expect(h.frames).toHaveLength(1)
  })
})

describe('M4B2-S6：清理钩子（owner 生命周期 → 杀其名下全部）', () => {
  class FakeWebContents {
    handlers = new Map<string, (...args: unknown[]) => void>()
    constructor(public id: number) {}
    on(event: string, listener: (...args: unknown[]) => void): void {
      this.handlers.set(event, listener)
    }
    fire(event: string, ...args: unknown[]): void {
      this.handlers.get(event)?.(...args)
    }
  }

  function makeCleanupHarness() {
    const h = makeHarness()
    const appEvents = new Map<string, (...args: unknown[]) => void>()
    const existing: FakeWebContents[] = []
    const appLike = {
      on: vi.fn((event: string, listener: (...args: unknown[]) => void) => {
        appEvents.set(event, listener)
        return appLike
      })
    }
    registerHumanTerminalCleanup({ app: appLike, listWebContents: () => existing, service: h.service })
    return { h, appEvents, existing }
  }

  it('render-process-gone → 杀该 owner 终端（不误伤他 owner）', () => {
    const { h, appEvents } = makeCleanupHarness()
    const wc7 = new FakeWebContents(7)
    const wc8 = new FakeWebContents(8)
    appEvents.get('web-contents-created')?.(null, wc7)
    appEvents.get('web-contents-created')?.(null, wc8)
    h.service.spawn(7, spawnInput)
    h.service.spawn(8, spawnInput)
    wc7.fire('render-process-gone')
    expect(h.service.size()).toBe(1)
  })

  it('did-start-navigation 仅主 frame（isMainFrame=true）杀；destroyed → 杀', () => {
    const { h, appEvents } = makeCleanupHarness()
    const wc7 = new FakeWebContents(7)
    appEvents.get('web-contents-created')?.(null, wc7)
    h.service.spawn(7, spawnInput)
    wc7.fire('did-start-navigation', {}, 'http://x/', false, false)
    expect(h.service.size(), 'iframe 导航不杀').toBe(1)
    wc7.fire('did-start-navigation', {}, 'http://x/', false, true)
    expect(h.service.size(), '主 frame 导航（含 reload）杀').toBe(0)
    h.service.spawn(7, spawnInput)
    wc7.fire('destroyed')
    expect(h.service.size()).toBe(0)
  })

  it('注册时补挂既有 webContents；before-quit → killAll；重复注册同 wc 不重复挂接', () => {
    const { h, appEvents, existing } = makeCleanupHarness()
    const wc9 = new FakeWebContents(9)
    existing.push(wc9)
    // 再注册一次（幂等——WeakSet 去重）并触发既有面挂接
    const appLike2 = { on: vi.fn(() => undefined) }
    registerHumanTerminalCleanup({ app: appLike2, listWebContents: () => existing, service: h.service })
    h.service.spawn(9, spawnInput)
    h.service.spawn(7, spawnInput)
    wc9.fire('render-process-gone')
    expect(h.service.size(), '既有 webContents 已补挂（owner 9 被清）').toBe(1)
    appEvents.get('before-quit')?.()
    expect(h.service.size(), 'before-quit → killAll').toBe(0)
  })
})
