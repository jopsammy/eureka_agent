// F17 R6-B2-P3：退役开关默认语义单测（红先证：翻转前默认 ON ⇒ 首跑 RED——断言失败的
// 原因即「默认仍为旧世界」，随后以默认翻转为修复）。
// 语义（退役口径）：默认（无 localStorage）= 退役 OFF；`featureFlag.X='on'` = 显式回退启用；
// `='off'` = 显式关闭；setter 覆盖（测试/运行时）最高优先。
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import {
  isBurstRevealEnabled,
  isDeltaForceCommitEnabled,
  setBurstRevealEnabled,
  setDeltaForceCommitEnabled
} from '../featureFlags'

const KEYS = ['featureFlag.deltaForceCommit', 'featureFlag.burstReveal']

describe('F17 R6-B2-P3 退役开关（F2 / burstReveal：默认 OFF，"on" 显式回退）', () => {
  beforeEach(() => {
    setDeltaForceCommitEnabled(null)
    setBurstRevealEnabled(null)
    for (const k of KEYS) {
      try {
        localStorage.removeItem(k)
      } catch {
        // 环境无 localStorage：默认解析路径仍应生效
      }
    }
  })

  afterEach(() => {
    setDeltaForceCommitEnabled(null)
    setBurstRevealEnabled(null)
    for (const k of KEYS) {
      try {
        localStorage.removeItem(k)
      } catch {
        // noop
      }
    }
  })

  it('R1 deltaForceCommit：默认（无 localStorage）⇒ 退役 OFF', () => {
    expect(isDeltaForceCommitEnabled()).toBe(false)
  })

  it('R2 deltaForceCommit：localStorage=on ⇒ 显式回退启用', () => {
    localStorage.setItem('featureFlag.deltaForceCommit', 'on')
    expect(isDeltaForceCommitEnabled()).toBe(true)
  })

  it('R3 deltaForceCommit：localStorage=off ⇒ 显式关闭（消融口径不变）', () => {
    localStorage.setItem('featureFlag.deltaForceCommit', 'off')
    expect(isDeltaForceCommitEnabled()).toBe(false)
  })

  it('R4 burstReveal：默认 ⇒ 退役 OFF；on ⇒ 回退启用', () => {
    expect(isBurstRevealEnabled()).toBe(false)
    localStorage.setItem('featureFlag.burstReveal', 'on')
    expect(isBurstRevealEnabled()).toBe(true)
  })

  it('R5 setter 覆盖最高优先（测试/运行时通道）', () => {
    setDeltaForceCommitEnabled(true)
    expect(isDeltaForceCommitEnabled()).toBe(true)
    setBurstRevealEnabled(true)
    expect(isBurstRevealEnabled()).toBe(true)
    setDeltaForceCommitEnabled(null)
    expect(isDeltaForceCommitEnabled()).toBe(false) // 回默认 = 退役态
  })
})
