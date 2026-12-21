import { describe, expect, it } from 'vitest'
import {
  DEFAULT_IGNORE_GLOBS,
  IGNORE_DIR_NAMES,
  IGNORE_FILE_SUFFIXES,
  findNegatedGlob,
  shouldIgnoreEarlyExit
} from '../ignoreRules'
import { normalizePath } from '../pathNorm'

describe('ignoreRules（schema ConfigPayload.ignoreGlobs 投影 + no-glob 早退 matcher）', () => {
  it('默认清单 8 条且与段集/后缀投影自洽', () => {
    expect(DEFAULT_IGNORE_GLOBS).toHaveLength(8)
    // 目录型 glob（'**/X/**'）逐条对应段集条目
    const dirGlobs = DEFAULT_IGNORE_GLOBS.filter((g) => g.endsWith('/**'))
    expect(dirGlobs).toHaveLength(7)
    for (const g of dirGlobs) {
      const name = g.slice(3, -3) // 剥 '**/' 前缀与 '/**' 后缀
      expect(IGNORE_DIR_NAMES.has(name)).toBe(true)
    }
    // 文件型 glob 对应后缀投影
    expect(IGNORE_FILE_SUFFIXES).toContain('.asar')
  })

  it('早退 matcher：目录段命中（任意深度）', () => {
    expect(shouldIgnoreEarlyExit(normalizePath('D:/repo/node_modules/pkg/index.js'))).toBe(true)
    expect(shouldIgnoreEarlyExit(normalizePath('D:/repo/a/b/.git/HEAD'))).toBe(true)
    expect(shouldIgnoreEarlyExit(normalizePath('D:/repo/packages/web/dist/bundle.js'))).toBe(true)
  })

  it('早退 matcher：.asar 后缀命中（F7 asar 陷阱面）', () => {
    expect(shouldIgnoreEarlyExit(normalizePath('D:/repo/foo.asar'))).toBe(true)
    expect(shouldIgnoreEarlyExit(normalizePath('D:/repo/x/y/z.asar'))).toBe(true)
  })

  it('早退 matcher：正常源码路径不命中（含易混段名）', () => {
    expect(shouldIgnoreEarlyExit(normalizePath('D:/repo/src/main.ts'))).toBe(false)
    // 'distribution'/'building' 等前缀相似段不得误命中（段集是全等匹配非前缀）
    expect(shouldIgnoreEarlyExit(normalizePath('D:/repo/distribution/a.ts'))).toBe(false)
    expect(shouldIgnoreEarlyExit(normalizePath('D:/repo/building/a.ts'))).toBe(false)
  })

  it('否定式 glob 禁用校验（issue #174）', () => {
    expect(findNegatedGlob(DEFAULT_IGNORE_GLOBS)).toBeNull()
    expect(findNegatedGlob(['**/dist/**', '!**/keep/**'])).toBe('!**/keep/**')
  })
})
