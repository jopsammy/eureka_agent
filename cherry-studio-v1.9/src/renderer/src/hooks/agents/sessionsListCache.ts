/**
 * 2026-12-17：会话列表 SWR infinite key 单一构造点（防 3/4 元素失配漂移）。
 *
 * 背景（R-1）：`useSessions` 的 getKey 为 4 元素 `[base, pageIndex, pageSize, workspaceKey ?? null]`，
 * 而 `useUpdateSession` 曾用 3 元素 `unstable_serialize(() => [listKey, 0, pageSize])` → 乐观更新 /
 * 成功写回 / 错误回滚全部写入不存在的 cache key。统一由本模块构造与扫描，杜绝再次失配。
 */
import { DEFAULT_SESSION_PAGE_SIZE } from '@renderer/api/agent'
import { unstable_serialize } from 'swr/infinite'

export type SessionsInfinitePageKey = [string, number, number, string | null]

export function buildSessionsInfinitePageKey(
  listKey: string,
  pageIndex: number,
  pageSize: number = DEFAULT_SESSION_PAGE_SIZE,
  workspaceKey?: string | null
): SessionsInfinitePageKey {
  return [listKey, pageIndex, pageSize, workspaceKey ?? null]
}

/** 与 useSWRInfinite 的 infiniteKey 同构（`$inf$` + 首页 key 的 stable hash）。 */
export function serializeSessionsInfiniteKey(
  listKey: string,
  pageSize: number = DEFAULT_SESSION_PAGE_SIZE,
  workspaceKey?: string | null
): string {
  return unstable_serialize(() => buildSessionsInfinitePageKey(listKey, 0, pageSize, workspaceKey))
}

export interface SessionsListCacheLike {
  keys(): Iterable<string>
  get(key: string): unknown
}

export interface CachedSessionsInfiniteList {
  key: string
  workspaceKey: string | null
  pageSize: number
}

/**
 * 从 SWR 缓存里找出该 listKey 下已存在的各 workspace infinite 列表 key。
 * 通过第 0 页缓存条目的 `_k = [listKey, 0, pageSize, workspaceKey]` 反推 infiniteKey；
 * 这样无需知道全部 workspace 即可对齐旧/新仓缓存（搬仓收敛依赖此扫描）。
 */
export function findCachedSessionsInfiniteLists(
  cache: SessionsListCacheLike | null | undefined,
  listKey: string
): CachedSessionsInfiniteList[] {
  if (!cache || typeof cache.keys !== 'function') return []
  const found = new Map<string, CachedSessionsInfiniteList>()
  for (const cacheKey of cache.keys()) {
    const entry = cache.get(cacheKey) as { _k?: unknown } | undefined
    const k = entry?._k
    if (!Array.isArray(k) || k.length < 3) continue
    if (k[0] !== listKey) continue
    if (k[1] !== 0) continue
    const pageSize = typeof k[2] === 'number' ? k[2] : DEFAULT_SESSION_PAGE_SIZE
    const workspaceKey = typeof k[3] === 'string' ? k[3] : null
    const key = serializeSessionsInfiniteKey(listKey, pageSize, workspaceKey)
    if (!found.has(key)) found.set(key, { key, workspaceKey, pageSize })
  }
  return [...found.values()]
}

/**
 * accessible_paths → 当前有效工程仓根（渲染层与 main workspaceKeyOf 同源口径：取 [0] trim）。
 * 非数组 → undefined（无信息）；数组但首根为空 → null（显式未选工程仓）。
 */
export function workspaceRootOfPaths(paths: unknown): string | null | undefined {
  if (!Array.isArray(paths)) return undefined
  const first = typeof paths[0] === 'string' ? paths[0].trim() : ''
  return first || null
}

const RENDERER_WIN32 = (() => {
  try {
    if (typeof process !== 'undefined' && typeof process.platform === 'string') {
      return process.platform === 'win32'
    }
  } catch {
    // ignore
  }
  try {
    if (typeof navigator !== 'undefined' && typeof navigator.platform === 'string') {
      return /win/i.test(navigator.platform)
    }
  } catch {
    // ignore
  }
  return false
})()

/**
 * 2026-12-17 #6：跨仓比较用 key 归一化（与 main `workspaceKeyOf` 对齐语义，不改显示路径）。
 * trim + 反斜杠→正斜杠 + 去尾分隔符 + 盘符小写 + Windows 路径全小写（win32 语义）。
 */
export function normalizeWorkspaceKeyForCompare(input: string): string {
  let s = (input ?? '').trim()
  if (s === '') return ''
  s = s.replace(/\\/g, '/')
  s = s.replace(/\/+$/, '')
  const hasWindowsDrive = /^[A-Za-z]:($|\/)/.test(s)
  if (hasWindowsDrive) s = s[0].toLowerCase() + s.slice(1)
  if (RENDERER_WIN32 || hasWindowsDrive) s = s.toLowerCase()
  return s
}

/** null（显式空仓）与缺失根比较：归一为空串后相等；其余按 key 归一比较。 */
export function workspaceRootsEqual(a: string | null, b: string | null): boolean {
  return normalizeWorkspaceKeyForCompare(a ?? '') === normalizeWorkspaceKeyForCompare(b ?? '')
}
