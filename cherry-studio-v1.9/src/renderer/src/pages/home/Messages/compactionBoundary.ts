/**
 * 压缩边界消息定位（纯逻辑，2026-12-10）。
 *
 * 目标：把「压缩完成」落到消息时间线上的**分割位置**，而不是顶部悬浮条。
 * 入参 messages 为 displayMessages（**逆序 / 最新在前**），返回：
 *   - 优先 boundary_message_id（若存在于 messages）；
 *   - 否则取 createdAt <= started_at_ms 的最后一条 user/assistant 消息（按 createdAt 最大者）；
 *   - 无 started_at_ms / 无消息 / 无命中 → null（调用方不得回退到顶部悬浮条）。
 *
 * 不改变消息分组/排序，只做边界 id 计算。
 */

export interface CompactionBoundaryCandidate {
  id: string
  role?: string
  type?: string
  createdAt?: string | number | null
}

function toEpochMs(value: string | number | null | undefined): number | null {
  if (value === null || value === undefined) return null
  if (typeof value === 'number') return Number.isFinite(value) ? value : null
  const ms = Date.parse(value)
  return Number.isFinite(ms) ? ms : null
}

export function findCompactionBoundaryMessageId(
  messages: readonly CompactionBoundaryCandidate[] | null | undefined,
  startedAtMs: number | null | undefined,
  boundaryMessageId?: string | null
): string | null {
  if (!Array.isArray(messages) || messages.length === 0) return null

  if (boundaryMessageId && messages.some((message) => message.id === boundaryMessageId)) {
    return boundaryMessageId
  }

  if (typeof startedAtMs !== 'number' || !Number.isFinite(startedAtMs)) return null

  let bestId: string | null = null
  let bestMs = Number.NEGATIVE_INFINITY
  for (const message of messages) {
    if (message.role !== 'user' && message.role !== 'assistant') continue
    if (message.type) continue // 排除 'clear' 等非对话消息
    const ms = toEpochMs(message.createdAt)
    if (ms === null) continue
    if (ms > startedAtMs) continue
    if (ms > bestMs) {
      bestMs = ms
      bestId = message.id
    }
  }
  return bestId
}
