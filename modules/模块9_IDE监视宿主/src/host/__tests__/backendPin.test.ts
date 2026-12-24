// backend 按平台选值断言（增强B N-10/R7，G-1b；2026-12-23 平台化）：
// 防 Watchman 跑偏（win32 必须显式 'windows'）+ 平台表 + 未知回落 + ignore 零否定式。
import { describe, expect, it } from 'vitest'

import { DEFAULT_IGNORE_GLOBS, findNegatedGlob } from '../../shared/ignoreRules'
import {
  resolveWatcherBackend,
  WATCHER_BACKEND,
  WATCHER_BACKEND_BY_PLATFORM
} from '../engine/backendPin'

describe('backend 平台表 + 单点解析（增强B N-10 / S-B6 / issue #168）', () => {
  it("resolveWatcherBackend('win32') === 'windows'（N-10 依据不变：防 Watchman 挂起）", () => {
    expect(resolveWatcherBackend('win32')).toBe('windows')
  })

  it("resolveWatcherBackend('darwin') === 'fs-events'", () => {
    expect(resolveWatcherBackend('darwin')).toBe('fs-events')
  })

  it("resolveWatcherBackend('linux') === 'inotify'", () => {
    expect(resolveWatcherBackend('linux')).toBe('inotify')
  })

  it("未知平台回落 'inotify'（不回落 'default'——'default' 会触发 Watchman 检查）", () => {
    expect(resolveWatcherBackend('freebsd')).toBe('inotify')
    expect(resolveWatcherBackend('aix')).toBe('inotify')
    expect(resolveWatcherBackend('')).toBe('inotify')
  })

  it('平台表三键齐全（单一真相源）', () => {
    expect(WATCHER_BACKEND_BY_PLATFORM).toEqual({
      win32: 'windows',
      darwin: 'fs-events',
      linux: 'inotify'
    })
  })

  it('WATCHER_BACKEND（兼容常量）= 当前 process.platform 的解析值', () => {
    const table: Record<string, string | undefined> = WATCHER_BACKEND_BY_PLATFORM
    expect(WATCHER_BACKEND).toBe(table[process.platform] ?? 'inotify')
    expect(WATCHER_BACKEND).toBe(resolveWatcherBackend())
  })

  it("当前平台若为 win32，WATCHER_BACKEND 仍为 'windows'（既有断言保持为真）", () => {
    if (process.platform === 'win32') {
      expect(WATCHER_BACKEND).toBe('windows')
    }
  })

  it('watcherHost 装配占位回报同一单点值（单一真相源）', async () => {
    const { assembleHost } = await import('../watcherHost')
    expect(assembleHost().backend).toBe(WATCHER_BACKEND)
  })
})

describe('ignore 清单合规（issue #174：否定式使 watcher 完全失效）', () => {
  it('默认 8 条 glob 零否定式前缀', () => {
    expect(findNegatedGlob(DEFAULT_IGNORE_GLOBS)).toBeNull()
    expect(DEFAULT_IGNORE_GLOBS).toHaveLength(8)
  })
})
