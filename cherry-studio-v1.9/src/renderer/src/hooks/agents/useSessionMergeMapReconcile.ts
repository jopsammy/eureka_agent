/**
 * B3 P0-1 data_0005（2026-09-01）：合并映射消费——被删行 topicId 对应渲染层缓存
 * 在迁移后首轮启动时失效重建（冻结条款第 3 步）
 *
 * 语义：
 * - Dexie message_blocks 中 metadata.topicId = `agent-session:{removedId}` 的行
 *   （SUBAGENT 委派块为桥接合成事件、核内无对应数据，是「完全依赖 opencode」的
 *   唯一本地持久化例外）重指到主行 topicId——主行历史以 opencode 内核为权威源
 *   经 AgentMessageDataSource.fetchMessages 重建，重指后的委派块随主行还原。
 * - Redux store 中被删行 topicId 的消息实体为内存态，进程重启自清，无需代码处理；
 *   bus 频道键 / relay 内存映射同理（主进程内存态，重启自清）。
 * - 消费成功后标记快照 appliedAt（幂等防重放）；失败不标记 → 下次启动重试。
 */

import { loggerService } from '@logger'
import db from '@renderer/databases'
import { persistDelegationBlockFields } from '@renderer/services/delegationAbort'
import type { SubagentMessageBlock } from '@renderer/types/newMessage'
import { useEffect } from 'react'

const logger = loggerService.withContext('useSessionMergeMapReconcile')

/** module 级 once：整个渲染进程生命周期只消费一次 */
let reconcileStarted = false

export function useSessionMergeMapReconcile(): void {
  useEffect(() => {
    if (reconcileStarted) return
    reconcileStarted = true

    void (async () => {
      try {
        const map = await window.api.agentSessionStream.getSessionMergeMap()
        if (!map || map.merges.length === 0) return

        let repointedBlocks = 0
        for (const merge of map.merges) {
          const removedTopicId = `agent-session:${merge.removedId}`
          const keptTopicId = `agent-session:${merge.keptId}`
          const all = await db.message_blocks.toArray()
          const orphans = all.filter((b) => b.metadata?.topicId === removedTopicId)
          if (orphans.length === 0) continue
          // f8 收口：字段级写入——本站点唯一目的是重指 metadata.topicId（委派块为
          // agent-session 路由下的本地持久化例外，metadata 仅承载 topicId），
          // 绝不整块回写（否则会以旧快照覆盖 status/failureReason 等他人字段）。
          // 复用既有字段级原语：`db.message_blocks.update(id, fields)` 浅合并；
          // 仅记录不存在时兜底 put，保留原一次性启动期语义。
          for (const orphan of orphans) {
            await persistDelegationBlockFields(orphan.id, { metadata: { ...orphan.metadata, topicId: keptTopicId } }, orphan as SubagentMessageBlock)
          }
          repointedBlocks += orphans.length
        }

        await window.api.agentSessionStream.markSessionMergeMapApplied()
        logger.info('Session merge map reconciled (Dexie blocks repointed to kept sessions)', {
          pairs: map.merges.length,
          repointedBlocks
        })
      } catch (error) {
        // 不标记 applied：下次启动重试；孤儿 blocks 无功能危害（主行历史不依赖它们）
        logger.warn('Session merge map reconcile failed, will retry on next launch', {
          error: error instanceof Error ? error.message : String(error)
        })
      }
    })()
  }, [])
}
