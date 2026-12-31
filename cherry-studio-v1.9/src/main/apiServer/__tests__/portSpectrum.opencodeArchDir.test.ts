/**
 * 2026-12-29 review #43：`opencodeArchDir(platform, arch)` 单点 helper 单测。
 * 原实现两处（portSpectrum / OpenCodeKernelManager）各写死一份；抽单点后 arch 按传入值派生。
 */
import { describe, expect, it } from 'vitest'

import { opencodeArchDir } from '../portSpectrum'

describe('opencodeArchDir（单点 helper）', () => {
  it('win32 / darwin / linux 按平台派生目录名', () => {
    expect(opencodeArchDir('win32', 'x64')).toBe('opencode-windows-x64')
    expect(opencodeArchDir('darwin', 'arm64')).toBe('opencode-darwin-arm64')
    expect(opencodeArchDir('linux', 'x64')).toBe('opencode-linux-x64')
    expect(opencodeArchDir('linux', 'arm64')).toBe('opencode-linux-arm64')
  })

  it('arch 不再静默折成 x64（ia32 等原样进目录名）', () => {
    expect(opencodeArchDir('linux', 'ia32')).toBe('opencode-linux-ia32')
    expect(opencodeArchDir('win32', 'arm64')).toBe('opencode-windows-arm64')
  })
})
