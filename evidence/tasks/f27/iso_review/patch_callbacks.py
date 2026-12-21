from pathlib import Path
p = Path(r'D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\services\messageStreaming\callbacks\subagentCallbacks.ts')
s = p.read_text(encoding='utf-8')
s = s.replace(
'''  childKernelSessionId?: string | null
  anchorPath?: string
  status?: string
  decision?: string
}''',
'''  childKernelSessionId?: string | null
  anchorPath?: string
  status?: string
  decision?: string
  /** A 1.1.0：晚到 cancelReason 的纠正帧（终态重置须 cancel_reason 证据）。 */
  correction?: boolean
  cause?: { reason?: string; source?: string; sessionId?: string; silenceMs?: number }
}'''
)
start = s.index('  const settleFinishOnBlock = (blockId: string, event: SubagentFinishRawValue): void => {')
end = s.index('  /**\n   * 孤儿 finish 归位', start)
new = '''  const failureKindFromFinishCause = (event: SubagentFinishRawValue): 'human_aborted' | 'timeout' | 'error' => {
    const reason = event.cause?.reason
    if (reason === 'hung' || reason === 'timeout' || reason === 'timed_out') return 'timeout'
    if (reason === 'interrupted') return event.cause?.source === 'engine' ? 'error' : 'human_aborted'
    return 'error'
  }

  const settleFinishOnBlock = (blockId: string, event: SubagentFinishRawValue): void => {
    const ref = event.ref || ''
    // C（2026-10-21 1.1.0）：finish 帧 status 如实映射；终态默认不可逆。
    // 唯一例外：correction=true + 失败 + 已有 DONE，且携带 cancel_reason 证据（晚到 cause）。
    const prior = getState().messageBlocks.entities[blockId] as SubagentMessageBlock | undefined
    const priorTerminal =
      prior?.status === MessageBlockStatus.DONE || prior?.status === MessageBlockStatus.FAILED
    const eventFailed =
      event.status === 'failed' || event.status === 'cancelled' || event.status === 'error'
    const correctionAllowed = event.correction === true && eventFailed && priorTerminal
    const nextStatus = priorTerminal && !correctionAllowed
      ? prior!.status
      : eventFailed
        ? MessageBlockStatus.FAILED
        : event.status === 'unknown'
          ? MessageBlockStatus.UNKNOWN
          : MessageBlockStatus.DONE
    const changes: Partial<SubagentMessageBlock> = {
      status: nextStatus,
      anchorPath: event.anchorPath,
      decision: event.decision
    }
    blockManager.smartBlockUpdate(blockId, changes, MessageBlockType.SUBAGENT, true)
    const updatedBlock = getState().messageBlocks.entities[blockId] as SubagentMessageBlock | undefined
    if (updatedBlock) {
      persistSubagentBlockFinished(blockId, changes, updatedBlock)
      if (updatedBlock.childSessionId) {
        if (correctionAllowed) {
          const at = Date.now()
          subagentStateRegistry.reconcileTerminalFromEvidence(
            updatedBlock.childSessionId,
            failureKindFromFinishCause(event),
            {
              kind: 'cancel_reason',
              id: `finish:${updatedBlock.childSessionId}:${at}`,
              source: event.cause?.source || 'bridge_task_part',
              at
            }
          )
        } else {
          subagentStateRegistry.ingestBlockStatus(updatedBlock.childSessionId, nextStatus)
        }
      }
    } else {
      logger.warn('SUBAGENT block missing from store on finish', { ref, blockId })
    }
    const finishedChildId = updatedBlock?.childSessionId ?? event.childSessionId ?? null
    if (finishedChildId) childToBlockIdMap.delete(finishedChildId)
    const finishedKernelId = normalizeOwnershipKey(event.childKernelSessionId)
    if (finishedKernelId) childKernelToBlockIdMap.delete(finishedKernelId)
    refToBlockIdMap.delete(ref)
    logger.info('SUBAGENT block updated (done)', {
      ref,
      childSessionId: finishedChildId,
      anchorPath: event.anchorPath,
      correction: correctionAllowed
    })
  }

'''
s = s[:start] + new + s[end:]
p.write_text(s, encoding='utf-8')
print('callbacks updated')
