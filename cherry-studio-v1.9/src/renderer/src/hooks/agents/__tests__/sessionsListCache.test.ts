/**
 * 2026-12-17 R-1：sessions infinite key 统一构造 / 缓存扫描纯函数测试。
 */
import { describe, expect, it } from 'vitest'

import {
  buildSessionsInfinitePageKey,
  findCachedSessionsInfiniteLists,
  normalizeWorkspaceKeyForCompare,
  serializeSessionsInfiniteKey,
  workspaceRootOfPaths,
  workspaceRootsEqual
} from '../sessionsListCache'

describe('2026-12-17 sessionsListCache 纯函数', () => {
  it('buildSessionsInfinitePageKey：固定 4 元素且 workspaceKey 缺省归一为 null', () => {
    expect(buildSessionsInfinitePageKey('/base', 0, 20, 'D:/repoA')).toEqual(['/base', 0, 20, 'D:/repoA'])
    expect(buildSessionsInfinitePageKey('/base', 1, 20)).toEqual(['/base', 1, 20, null])
    expect(buildSessionsInfinitePageKey('/base', 0, 20, undefined)).toEqual(['/base', 0, 20, null])
  })

  it('切仓 key 变化：不同 workspaceKey 的 infinite key 不同；同 workspaceKey 稳定', () => {
    const keyA = serializeSessionsInfiniteKey('/v1/agents/a/sessions', 20, 'D:/repoA')
    const keyB = serializeSessionsInfiniteKey('/v1/agents/a/sessions', 20, 'D:/repoB')
    const keyA2 = serializeSessionsInfiniteKey('/v1/agents/a/sessions', 20, 'D:/repoA')
    expect(keyA).not.toBe(keyB)
    expect(keyA).toBe(keyA2)
    expect(keyA.startsWith('$inf$')).toBe(true)
  })

  it('findCachedSessionsInfiniteLists：从第 0 页缓存条目反推各 workspace 的 infinite key', () => {
    const listKey = '/v1/agents/a/sessions'
    const fakeCache = new Map<string, { _k?: unknown }>([
      ['hash-page-0-a', { _k: [listKey, 0, 20, 'D:/repoA'] }],
      ['hash-page-1-a', { _k: [listKey, 1, 20, 'D:/repoA'] }],
      ['hash-page-0-b', { _k: [listKey, 0, 20, 'D:/repoB'] }],
      ['hash-page-0-other-agent', { _k: ['/v1/agents/other/sessions', 0, 20, 'D:/repoA'] }],
      ['$inf$hash', { _k: '$inf$hash' }]
    ])
    const found = findCachedSessionsInfiniteLists(fakeCache, listKey).sort((x, y) =>
      String(x.workspaceKey).localeCompare(String(y.workspaceKey))
    )
    expect(found.map((item) => item.workspaceKey)).toEqual(['D:/repoA', 'D:/repoB'])
    expect(found.map((item) => item.key)).toContain(serializeSessionsInfiniteKey(listKey, 20, 'D:/repoA'))
    expect(found.map((item) => item.key)).toContain(serializeSessionsInfiniteKey(listKey, 20, 'D:/repoB'))
  })

  it('workspaceRootOfPaths：数组首根 trim；空根/null 区分', () => {
    expect(workspaceRootOfPaths(['  D:/repoA  ', 'D:/other'])).toBe('D:/repoA')
    expect(workspaceRootOfPaths([])).toBeNull()
    expect(workspaceRootOfPaths(['   '])).toBeNull()
    expect(workspaceRootOfPaths(undefined)).toBeUndefined()
    expect(workspaceRootOfPaths('D:/repoA')).toBeUndefined()
  })

  it('2026-12-17 #6 normalizeWorkspaceKeyForCompare：反斜杠/尾斜杠/大小写归一后相等', () => {
    expect(normalizeWorkspaceKeyForCompare('D:\\Repo\\Sub\\')).toBe(normalizeWorkspaceKeyForCompare('d:/repo/sub'))
    expect(normalizeWorkspaceKeyForCompare('D:/Repo')).toBe('d:/repo')
    expect(normalizeWorkspaceKeyForCompare('D:\\Repo\\')).toBe(normalizeWorkspaceKeyForCompare('D:/Repo/'))
    expect(normalizeWorkspaceKeyForCompare('  D:/Repo  ')).toBe('d:/repo')
    expect(workspaceRootsEqual('D:\\Repo\\', 'd:/repo')).toBe(true)
    expect(workspaceRootsEqual(null, '')).toBe(true)
    expect(workspaceRootsEqual('D:/repoA', 'D:/repoB')).toBe(false)
  })
})
