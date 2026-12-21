/**
 * f26 W4-M1c（C5）· 主进程 madoka 门控读取面单测（main project，不渲染 React）。
 *
 * 覆盖：
 * - env 显式覆盖（0/false/off → off；1/true/on → on）；
 * - 状态文件 enabled 真假 + 嵌套 `state.enabled`；
 * - 文件缺失 / 非法 JSON / 未知形状 ⇒ 向后兼容 true；
 * - `assertMadokaEnabled` 在 chat 态抛 `MadokaInactiveError`（带 capability），eureka 态不抛；
 * - `madokaInactiveResult` 结构化失败载荷；
 * - `resolveMadokaStatePath` env / projectRoot 解析；
 * - 红先证：反事实（chat 态仍判 enabled / 仍不抛）必须失败。
 */
import { afterEach, describe, expect, it } from 'vitest'

import {
  assertMadokaEnabled,
  getMadokaEnabledOverride,
  isMadokaEnabled,
  MADOKA_INACTIVE_CODE,
  madokaInactiveResult,
  MadokaInactiveError,
  readMadokaEnabled,
  resolveMadokaStatePath,
  setMadokaEnabledOverride
} from '../madokaActivity'

afterEach(() => {
  setMadokaEnabledOverride(null)
})

const RED_FIRST = process.env.F26_RED_FIRST === '1'

function readFrom(content: string) {
  return () => content
}

describe('readMadokaEnabled (env override)', () => {
  it('EUREKA_MADOKA_ENABLED=0/false/off → chatbox', () => {
    for (const value of ['0', 'false', 'off']) {
      expect(readMadokaEnabled({ env: { EUREKA_MADOKA_ENABLED: value }, readFile: readFrom('{}') })).toBe(false)
    }
  })

  it('EUREKA_MADOKA_ENABLED=1/true/on → eureka', () => {
    for (const value of ['1', 'true', 'on']) {
      expect(readMadokaEnabled({ env: { EUREKA_MADOKA_ENABLED: value }, readFile: readFrom('') })).toBe(true)
    }
  })

  it('env 覆盖优先于状态文件', () => {
    const readFile = readFrom(JSON.stringify({ enabled: false, phase: 'chatbox' }))
    expect(readMadokaEnabled({ env: { EUREKA_MADOKA_ENABLED: '1' }, readFile })).toBe(true)
  })
})

describe('readMadokaEnabled (state file)', () => {
  it('enabled=false → chatbox', () => {
    const readFile = readFrom(JSON.stringify({ enabled: false, phase: 'chatbox' }))
    expect(readMadokaEnabled({ env: {}, readFile })).toBe(false)
  })

  it('enabled=true → eureka', () => {
    const readFile = readFrom(JSON.stringify({ enabled: true, phase: 'eureka' }))
    expect(readMadokaEnabled({ env: {}, readFile })).toBe(true)
  })

  it('嵌套 state.enabled 兼容', () => {
    const readFile = readFrom(JSON.stringify({ state: { enabled: false } }))
    expect(readMadokaEnabled({ env: {}, readFile })).toBe(false)
  })

  it('文件缺失 / 非法 JSON / 未知形状 ⇒ 向后兼容 true', () => {
    expect(
      readMadokaEnabled({
        env: {},
        readFile: () => {
          throw new Error('ENOENT')
        }
      })
    ).toBe(true)
    expect(readMadokaEnabled({ env: {}, readFile: readFrom('not-json') })).toBe(true)
    expect(readMadokaEnabled({ env: {}, readFile: readFrom(JSON.stringify({ foo: 'bar' })) })).toBe(true)
  })
})

describe('assertMadokaEnabled', () => {
  it('chatbox ⇒ 抛 MadokaInactiveError（带 capability / code）', () => {
    const deps = { env: { EUREKA_MADOKA_ENABLED: '0' } }
    expect(() => assertMadokaEnabled('eureka-agent-routing', deps)).toThrow(MadokaInactiveError)
    try {
      assertMadokaEnabled('eureka-agent-routing', deps)
    } catch (error) {
      expect((error as MadokaInactiveError).code).toBe(MADOKA_INACTIVE_CODE)
      expect((error as MadokaInactiveError).capability).toBe('eureka-agent-routing')
    }
  })

  it('eureka ⇒ 不抛', () => {
    expect(() => assertMadokaEnabled('eureka-agent-routing', { env: { EUREKA_MADOKA_ENABLED: '1' } })).not.toThrow()
  })
})

describe('madokaInactiveResult', () => {
  it('结构化失败载荷（success=false + code + 可读理由）', () => {
    const result = madokaInactiveResult('multi-instance')
    expect(result.success).toBe(false)
    expect(result.code).toBe(MADOKA_INACTIVE_CODE)
    expect(result.error).toContain('multi-instance')
  })
})

describe('resolveMadokaStatePath', () => {
  it('env 覆盖优先', () => {
    expect(resolveMadokaStatePath({ env: { EUREKA_MADOKA_STATE_PATH: 'C:/tmp/state.json' } })).toBe('C:/tmp/state.json')
  })

  it('projectRoot 推导含模块3 路径', () => {
    const resolved = resolveMadokaStatePath({ env: {}, projectRoot: 'D:/root' })
    expect(resolved.replace(/\\/g, '/')).toContain('modules/模块3_控制面闸门/data/logs/madoka_state.json')
  })
})

describe('per-instance 覆盖 + 跨实例安全', () => {
  it('setMadokaEnabledOverride(false) 优先于状态文件', () => {
    setMadokaEnabledOverride(false)
    expect(getMadokaEnabledOverride()).toBe(false)
    const readFile = readFrom(JSON.stringify({ enabled: true }))
    expect(readMadokaEnabled({ env: {}, readFile })).toBe(false)
  })

  it('setMadokaEnabledOverride(null) 清除覆盖', () => {
    setMadokaEnabledOverride(true)
    setMadokaEnabledOverride(null)
    expect(getMadokaEnabledOverride()).toBeNull()
  })

  it('默认不读工程级共享状态文件（无显式 env / 未注入 readFile ⇒ true）', () => {
    // 不传 readFile、不设 EUREKA_MADOKA_STATE_PATH：不得读全局 shared 文件（会被他实例污染）。
    expect(readMadokaEnabled({ env: {} })).toBe(true)
  })
})

describe('红先证（判据非恒真）', () => {
  it('反事实：chat 态仍判 enabled（应失败）', () => {
    if (!RED_FIRST) return
    const readFile = readFrom(JSON.stringify({ enabled: false }))
    expect(isMadokaEnabled({ env: {}, readFile })).toBe(true)
  })

  it('反事实：chat 态仍不抛（应失败）', () => {
    if (!RED_FIRST) return
    expect(() => assertMadokaEnabled('eureka-agent-routing', { env: { EUREKA_MADOKA_ENABLED: '0' } })).not.toThrow()
  })
})
