// F21 K5（2026-10-05）：resolveInstanceBuildPlane 纯函数单测。
// 钉死两条分支：① 默认分支（env 缺失/'0'/非数）→ 非隔离、路径全 undefined（基线零行为变化硬约束）；
// ② 隔离分支（E4 offset=100 / E5 自迭代 offset=20000+100i）→ out/cacheDir/electronEntry 派生正确。
import { describe, expect, it } from 'vitest'

import { INSTANCE_BUILD_PLANE_OFFSET_ENV, resolveInstanceBuildPlane } from '../instanceBuildPlane'

const ROOT = process.platform === 'win32' ? 'D:\\root' : '/root'

describe('resolveInstanceBuildPlane', () => {
  it('env 缺失 → 非隔离，路径字段全 undefined（默认分支）', () => {
    const plane = resolveInstanceBuildPlane({}, ROOT)
    expect(plane).toEqual({ offset: 0, isolated: false })
    expect(plane.outDir).toBeUndefined()
    expect(plane.cacheDir).toBeUndefined()
    expect(plane.electronEntry).toBeUndefined()
  })

  it("env='0'（基线实例 start_dev.py 恒注入）→ 非隔离（默认分支）", () => {
    const plane = resolveInstanceBuildPlane({ [INSTANCE_BUILD_PLANE_OFFSET_ENV]: '0' }, ROOT)
    expect(plane.isolated).toBe(false)
    expect(plane.outDir).toBeUndefined()
    expect(plane.cacheDir).toBeUndefined()
    expect(plane.electronEntry).toBeUndefined()
  })

  it('env 非数（abc）→ 非隔离（默认分支）', () => {
    const plane = resolveInstanceBuildPlane({ [INSTANCE_BUILD_PLANE_OFFSET_ENV]: 'abc' }, ROOT)
    expect(plane.isolated).toBe(false)
    expect(plane.outDir).toBeUndefined()
  })

  it('env=100（E4 多开）→ out-offset-100 / .vite-offset-100 / electronEntry 指向其 main', () => {
    const plane = resolveInstanceBuildPlane({ [INSTANCE_BUILD_PLANE_OFFSET_ENV]: '100' }, ROOT)
    expect(plane.offset).toBe(100)
    expect(plane.isolated).toBe(true)
    expect(plane.outDir).toMatch(/out-offset-100$/)
    expect(plane.cacheDir).toMatch(/node_modules[\\/]\.vite-offset-100$/)
    expect(plane.electronEntry).toMatch(/out-offset-100[\\/]main[\\/]index\.js$/)
    // 派生面不得回落共享面
    expect(plane.outDir).not.toMatch(/[\\/]out$/)
    expect(plane.cacheDir).not.toMatch(/[\\/]\.vite$/)
  })

  it('env=20100（E5 自迭代 20000+100·i，无特例）→ out-offset-20100 / .vite-offset-20100', () => {
    const plane = resolveInstanceBuildPlane({ [INSTANCE_BUILD_PLANE_OFFSET_ENV]: '20100' }, ROOT)
    expect(plane.isolated).toBe(true)
    expect(plane.outDir).toMatch(/out-offset-20100$/)
    expect(plane.cacheDir).toMatch(/\.vite-offset-20100$/)
    expect(plane.electronEntry).toMatch(/out-offset-20100[\\/]main[\\/]index\.js$/)
  })

  it('outDir/cacheDir/electronEntry 均为 rootDir 下绝对路径（rules-0 §三 禁相对路径）', () => {
    const plane = resolveInstanceBuildPlane({ [INSTANCE_BUILD_PLANE_OFFSET_ENV]: '100' }, ROOT)
    for (const p of [plane.outDir, plane.cacheDir, plane.electronEntry]) {
      expect(p).toBeDefined()
      expect(p!.startsWith(ROOT)).toBe(true)
    }
  })
})
