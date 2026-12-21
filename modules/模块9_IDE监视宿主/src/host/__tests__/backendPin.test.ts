// backend 钉死断言（增强B N-10/R7，G-1b）：防 Watchman 跑偏 + ignore 零否定式。
import { describe, expect, it } from 'vitest'

import { DEFAULT_IGNORE_GLOBS, findNegatedGlob } from '../../shared/ignoreRules'
import { WATCHER_BACKEND } from '../engine/backendPin'

describe("backend:'windows' 钉死（增强B N-10 / S-B6 / issue #168）", () => {
  it("WATCHER_BACKEND 恒为 'windows'", () => {
    expect(WATCHER_BACKEND).toBe('windows')
  })

  it('watcherHost 装配占位回报同一钉死值（单一真相源）', async () => {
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
