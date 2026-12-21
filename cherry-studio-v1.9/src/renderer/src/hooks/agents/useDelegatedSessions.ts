import { useRuntime } from '@renderer/hooks/useRuntime'
import { batchKeyOf } from '@renderer/services/subagent/subagentBatch'
import type { ChildSessionEntity } from '@renderer/types'
import type { SubagentMessageBlock } from '@renderer/types/newMessage'
import { useMemo } from 'react'

import { useChildSessions } from './useChildSessions'
import { useDelegatedSubagentBlocks } from './useDelegatedSubagentBlocks'

/**
 * F18 A3.2（2026-10-05）——E3 数据源侧口径统一：统一委派视图。
 *
 * 变更档：.trae/documents/20261005_模块0_F18A3数据源口径统一hook层.md
 * 定位：左栏委派列表数据源 = **DB 直接子 ∪ block 面委派会话**（消息流/状态条可见全集），
 * 以 `childSessionId` 为唯一去重键（复用 `subagentBatch.batchKeyOf`：childSessionId 优先、
 * 缺失回退 `ref:<ref>` 显式键）。条目展示数据 **DB 行优先**；block-only 条目用 block 载荷
 * 兜底（不伪造 id）；未归属（childSessionId 缺失）条目显式 `unattributed=true`（不冒充、
 * 不静默丢）。`origin` 字段 = 两源对账锚（db / block / both）。
 * 不改 `useDelegatedSubagentBlocks` 的「不去重」语义（服务消息流逐次展示）——去重只发生在本出口。
 */

export interface DelegatedSessionItem {
  /** 唯一去重键：childSessionId 优先；缺失回退 `ref:<ref>`（batchKeyOf 同口径） */
  key: string
  /** 归属子会话 id（≡ DB 行 id / block childSessionId，同 id 空间）；未归属 = null（显式，不冒充） */
  childSessionId: string | null
  /** 两源对账锚：db=仅 sessions 表直接子 / block=仅消息流委派块 / both=两源同现 */
  origin: 'db' | 'block' | 'both'
  /** 展示名：DB 行优先（name）；block-only 用 block 载荷兜底（subagent.name → ref → '未知子会话'） */
  displayName: string
  /** DB 行（origin 含 db 时存在）——消费方取 source/governance_type 等权威字段 */
  child: ChildSessionEntity | null
  /** block 载荷（origin 含 block 时存在；同 childSessionId 多块时挂首个）——ref/status 等 */
  block: SubagentMessageBlock | null
  /** 未归属显式标记（childSessionId 缺失 ⇒ true；DB 行恒 false） */
  unattributed: boolean
}

/**
 * 统一视图合并（纯函数）：DB 直接子 ∪ block 面委派，按 childSessionId 去重、稳定排序。
 * 排序：DB 段保持传入序（主进程 created_at），block-only 段保持 block 面（消息）序。
 * 同 childSessionId 双源同现 ⇒ 归并单条 origin='both'（DB 行优先，挂首个匹配块）；
 * 同 childSessionId 多块 ⇒ 去重为单条（消息流逐次展示语义不在本出口）；
 * 未归属（childSessionId 缺失）⇒ `ref:<ref>` 显式回退键 + unattributed=true（不伪造 id）。
 */
export const mergeDelegatedSessions = (
  childSessions: ChildSessionEntity[],
  delegatedBlocks: SubagentMessageBlock[]
): DelegatedSessionItem[] => {
  const items: DelegatedSessionItem[] = []
  const indexByKey = new Map<string, number>()

  // DB 段：直接子（主进程 created_at 序保持）——DB 行为权威展示数据
  for (const child of childSessions) {
    indexByKey.set(child.id, items.length)
    items.push({
      key: child.id,
      childSessionId: child.id,
      origin: 'db',
      displayName: child.name,
      child,
      block: null,
      unattributed: false
    })
  }

  // block 段：消息流/状态条可见委派——DB 直接子缺席者并入（block 载荷兜底，不伪造 id）
  for (const block of delegatedBlocks) {
    const key = batchKeyOf({ childSessionId: block.childSessionId ?? null, ref: block.ref })
    const existing = indexByKey.get(key)
    if (existing !== undefined) {
      const item = items[existing]
      item.origin = item.origin === 'db' ? 'both' : item.origin
      if (!item.block) item.block = block
      continue
    }
    const childSessionId =
      typeof block.childSessionId === 'string' && block.childSessionId.trim() !== ''
        ? block.childSessionId
        : null
    indexByKey.set(key, items.length)
    items.push({
      key,
      childSessionId,
      origin: 'block',
      displayName: block.subagent?.name?.trim() || block.ref || '未知子会话',
      child: null,
      block,
      unattributed: childSessionId === null
    })
  }

  return items
}

/**
 * 统一委派视图 hook：DB 侧（useChildSessions）与 block 侧（useDelegatedSubagentBlocks）
 * 经同一 activeSessionId（useRuntime.activeSessionIdMap[agentId]）锁定同一主会话后合并。
 * reload 透传 DB 侧重拉（block 面随消息流自更新）。
 */
export const useDelegatedSessions = (
  agentId: string | null
): { delegatedSessions: DelegatedSessionItem[]; reload: () => Promise<void> } => {
  const { chat } = useRuntime()
  const activeSessionId = agentId ? (chat.activeSessionIdMap[agentId] ?? null) : null
  const { childSessions, reload } = useChildSessions(agentId, activeSessionId)
  const delegatedBlocks = useDelegatedSubagentBlocks(agentId)
  const delegatedSessions = useMemo(
    () => mergeDelegatedSessions(childSessions, delegatedBlocks),
    [childSessions, delegatedBlocks]
  )
  return { delegatedSessions, reload }
}
