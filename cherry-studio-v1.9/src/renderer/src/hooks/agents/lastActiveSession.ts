/**
 * WP-A（2026-12-14）：上次活动会话持久化（按 agent 存 localStorage）。
 *
 * 背景：runtime slice 在 persist blacklist（重启清空），`activeSessionIdMap` 无法
 * 跨重启保留 → 启动时侧栏按 agent 默认仓自动选首个会话，回跳 `D:\eureka_agent`。
 * 本模块只做轻量读写：不可用 / 异常一律吞掉并退化为旧行为。
 */
const STORAGE_KEY = 'eureka.lastActiveSession.byAgent'

function getStorage(): Storage | null {
  try {
    if (typeof window === 'undefined') return null
    return window.localStorage ?? null
  } catch {
    return null
  }
}

function readMap(): Record<string, string> {
  const storage = getStorage()
  if (!storage) return {}
  try {
    const raw = storage.getItem(STORAGE_KEY)
    if (!raw) return {}
    const parsed = JSON.parse(raw) as unknown
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return {}
    const out: Record<string, string> = {}
    for (const [agentId, sessionId] of Object.entries(parsed as Record<string, unknown>)) {
      if (typeof sessionId === 'string' && sessionId.trim() !== '') out[agentId] = sessionId
    }
    return out
  } catch {
    return {}
  }
}

export function getLastActiveSessionId(agentId: string | null | undefined): string | null {
  if (!agentId) return null
  return readMap()[agentId] ?? null
}

export function rememberLastActiveSessionId(agentId: string, sessionId: string): void {
  if (!agentId || !sessionId) return
  const storage = getStorage()
  if (!storage) return
  try {
    const next = { ...readMap(), [agentId]: sessionId }
    storage.setItem(STORAGE_KEY, JSON.stringify(next))
  } catch {
    // 存储配额/权限异常不影响运行态
  }
}

/** 2026-12-17 R-3：清除失效的持久化会话 id（校验失败后不再阻塞当前仓内首选回退）。 */
export function clearLastActiveSessionId(agentId: string | null | undefined): void {
  if (!agentId) return
  const storage = getStorage()
  if (!storage) return
  try {
    const map = readMap()
    if (!(agentId in map)) return
    delete map[agentId]
    storage.setItem(STORAGE_KEY, JSON.stringify(map))
  } catch {
    // 存储异常不影响运行态
  }
}

/**
 * 2026-12-17 N1：共享纯函数——区分「明确会话不存在」（404/none）与瞬时错误（网络/5xx/限流等）。
 * initializer 与 Sessions 错误态清理共用同一判定，避免瞬时错误触发清持久化/跨仓回退。
 */
export function isSessionNotFoundError(error: unknown): boolean {
  const seen = new Set<unknown>()
  let current: unknown = error
  while (current !== null && typeof current === 'object' && !seen.has(current)) {
    seen.add(current)
    const node = current as {
      status?: unknown
      code?: unknown
      response?: { status?: unknown }
      message?: unknown
      cause?: unknown
    }
    if (node.status === 404 || node.response?.status === 404 || node.code === 404) return true
    if (typeof node.code === 'string' && /NOT_FOUND|SESSION_NOT_FOUND/i.test(node.code)) return true
    if (
      typeof node.message === 'string' &&
      /(^|\D)404(\D|$)|session not found|not found|不存在|已删除/i.test(node.message)
    ) {
      return true
    }
    current = node.cause
  }
  return typeof error === 'string' && /(^|\D)404(\D|$)|not found|不存在|已删除/i.test(error)
}

export const LAST_ACTIVE_SESSION_STORAGE_KEY = STORAGE_KEY
