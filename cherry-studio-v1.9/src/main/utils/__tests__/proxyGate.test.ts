import { describe, expect, it } from 'vitest'
import { shouldDisableSystemProxy } from '../proxyGate'

// W91 补丁 B 红先证（2026-12-02）：
//   RED = 未设 env 却被强制 no-proxy 必抛。
// W91_PATCH_B_RED=1 时启用反事实断言（期望失败），正向跑不启用。
const RED = typeof process !== 'undefined' && process.env?.W91_PATCH_B_RED === '1'

describe('W91 补丁 B · Electron 系统代理门控', () => {
  it('未设 env → 不绕过代理（不默认关闭）', () => {
    expect(shouldDisableSystemProxy({})).toBe(false)
    expect(shouldDisableSystemProxy({ NO_PROXY: '', no_proxy: '' })).toBe(false)
  })

  it('NO_PROXY / no_proxy = * → 绕过', () => {
    expect(shouldDisableSystemProxy({ NO_PROXY: '*' })).toBe(true)
    expect(shouldDisableSystemProxy({ no_proxy: '*' })).toBe(true)
  })

  it('NO_PROXY 列表含 * token → 绕过', () => {
    expect(shouldDisableSystemProxy({ NO_PROXY: 'a.com, *' })).toBe(true)
  })

  it('EUREKA_NO_PROXY=1 → 绕过', () => {
    expect(shouldDisableSystemProxy({ EUREKA_NO_PROXY: '1' })).toBe(true)
  })

  it('普通 NO_PROXY 不含 * → 不绕过（不影响正常网络）', () => {
    expect(shouldDisableSystemProxy({ NO_PROXY: 'localhost,127.0.0.1' })).toBe(false)
    expect(shouldDisableSystemProxy({ EUREKA_NO_PROXY: '0' })).toBe(false)
  })

  it('RED counterfactual：未设 env 却被强制 no-proxy 必抛（区分力证明）', () => {
    if (!RED) return
    expect(shouldDisableSystemProxy({})).toBe(true)
  })
})
