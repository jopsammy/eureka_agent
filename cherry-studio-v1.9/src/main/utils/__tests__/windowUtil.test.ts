import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// 2026-08-26 重写：原实现每个用例 resetModules + doMock + 动态重导入，在
// rolldown-vite 大套件下偶发拿到上一用例的模块实例（翻车实证：isWin=false
// 用例返回 'mica'）。windowUtil 是在函数体内读取 isWin（调用期求值），
// 故改用 getter 可变 mock，一次导入、逐用例翻状态，确定性成立。
const mockState = { isWin: true }

vi.mock('../../constant', () => ({
  get isDev() {
    return false
  },
  get isWin() {
    return mockState.isWin
  }
}))

import { getWindowsBackgroundMaterial } from '../windowUtil'

const originalGetSystemVersion = process.getSystemVersion

function mockSystemVersion(version: string) {
  Object.defineProperty(process, 'getSystemVersion', {
    value: vi.fn(() => version),
    configurable: true
  })
}

beforeEach(() => {
  mockState.isWin = true
})

afterEach(() => {
  Object.defineProperty(process, 'getSystemVersion', {
    value: originalGetSystemVersion,
    configurable: true
  })
})

describe('getWindowsBackgroundMaterial', () => {
  it('returns mica on Windows 11 22H2 and newer', () => {
    mockSystemVersion('10.0.22621')
    expect(getWindowsBackgroundMaterial()).toBe('mica')
  })

  it('returns undefined below the Windows 11 22H2 build threshold', () => {
    mockSystemVersion('10.0.22000')
    expect(getWindowsBackgroundMaterial()).toBeUndefined()
  })

  it('returns undefined when the system version cannot be parsed', () => {
    mockSystemVersion('Windows 11')
    expect(getWindowsBackgroundMaterial()).toBeUndefined()
  })

  it('returns undefined on non-Windows platforms', () => {
    mockState.isWin = false
    mockSystemVersion('10.0.22621')
    expect(getWindowsBackgroundMaterial()).toBeUndefined()
  })
})
