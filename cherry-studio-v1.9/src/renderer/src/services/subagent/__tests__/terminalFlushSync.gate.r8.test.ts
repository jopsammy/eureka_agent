/**
 * R8（F02 R8）红先证 / 回归：终态 flushSync 门控。
 *
 * 判据非恒真（红先证两跑制）：
 *   RED  = 断言「默认应为 ON」→ 必须 AssertionError（旧 R7 行为语义）；
 *   GREEN= 断言「默认 OFF + 显式 opt-in ON + 显式 false 压 env」→ 通过。
 * 只测纯门控函数，不拉 React/Dexie 图。
 */
import { afterEach, describe, expect, it } from 'vitest'

import { isTerminalFlushSyncEnabled } from '../terminalFlushSync'

const g = globalThis as unknown as Record<string, unknown>
const proc = (globalThis as { process?: { env?: Record<string, string | undefined> } }).process

afterEach(() => {
  delete g.__eureka_terminal_flush_sync
  if (proc?.env) delete proc.env.EUREKA_TERMINAL_FLUSH_SYNC
})

describe('R8 terminal flushSync gate', () => {
  it('default is OFF (no override, no env)', () => {
    expect(isTerminalFlushSyncEnabled()).toBe(false)
  })

  it('globalThis opt-in turns it ON', () => {
    g.__eureka_terminal_flush_sync = true
    expect(isTerminalFlushSyncEnabled()).toBe(true)
  })

  it('explicit false overrides env=on', () => {
    g.__eureka_terminal_flush_sync = false
    if (proc?.env) proc.env.EUREKA_TERMINAL_FLUSH_SYNC = 'on'
    expect(isTerminalFlushSyncEnabled()).toBe(false)
  })

  it('env opt-in turns it ON when no explicit override', () => {
    if (proc?.env) proc.env.EUREKA_TERMINAL_FLUSH_SYNC = 'on'
    else return // renderer without process: gate is default-OFF only; covered above
    expect(isTerminalFlushSyncEnabled()).toBe(true)
  })

  it('non-"on" env values keep it OFF', () => {
    if (proc?.env) proc.env.EUREKA_TERMINAL_FLUSH_SYNC = 'off'
    expect(isTerminalFlushSyncEnabled()).toBe(false)
  })
})
