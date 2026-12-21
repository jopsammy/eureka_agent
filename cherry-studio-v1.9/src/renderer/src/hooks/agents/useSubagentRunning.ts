import {
  coerceLegacyState,
  deriveProjections,
  notifyCoalesced,
  readC2Enabled,
  stateFromBlockStatus,
  subagentStateRegistry,
  subscribePerNode
} from '@renderer/services/subagent/subagentState'
import {
  currentRunIdOf,
  currentRunStartOf,
  isRestoredReplayBlock,
  isStaleTerminalDecision,
  isTerminalFactActiveForRun,
  latestTerminalFactOf,
  noteRunStartEvidence,
  subscribeTerminalFacts,
  terminalFactText
} from '@renderer/services/subagent/terminalFacts'
import { MessageBlockStatus, type SubagentMessageBlock } from '@renderer/types/newMessage'
import { useEffect, useMemo, useRef, useState } from 'react'

/**
 * f14 SB2b / E54 补强（GN-004 O-1 接线）：委派「是否运行中」统一读**唯一状态机投影**。
 *
 * 现状（SB2）：判定点直接由块状态经纯函数派生（`isActiveBlockStatus`），注册表只写不读。
 * 本 hook 把委派块状态**同步进状态机（写面）**，并从**状态机投影读取运行中子会话（读面）**，
 * 使「是否运行中」在渲染层收敛为订阅状态机（`plans/01 §3.2`「收敛为订阅该状态机」）。
 *
 * 语义等价性：`ingestBlockStatus('writing')` → 状态机 `running`（isRunning=true）；
 * 终态（done/failed）→ 状态机 `succeeded/failed`（isRunning=false），与纯函数口径一致；
 * 终态不可逆——已收口子会话不被后续陈旧 `writing` 复活（残留卫生）。
 */
interface BlockStore {
  dispatch: (action: unknown) => void
}

/** R8 E4：新 run 证据成立时写回的可见 decision（清掉 stale authority 文案）。 */
const RUN_REACTIVATED_DECISION = 'run 重激活：同一子会话再次委派，运行中'

const parseTimeMs = (value?: string | null): number | null => {
  if (!value) return null
  const ms = Date.parse(value)
  return Number.isFinite(ms) ? ms : null
}

/**
 * R17 C2：terminal fact 快照键——只覆盖影响本 hook 判定的字段。
 * 用于把全局 terminal-facts 订阅收窄为「本 hook 关注 childIds 的事实变化才 bump」。
 * 不变式：无事实 = 空串；同一 fact 同键；任一相关字段变化即键变化。
 */
const terminalFactSnapshotKey = (fact: ReturnType<typeof latestTerminalFactOf>): string => {
  if (!fact) return ''
  return [
    fact.state,
    fact.endedAt,
    fact.runStartedAt ?? '',
    fact.runId ?? '',
    fact.reasonCode ?? '',
    fact.note ?? '',
    fact.supersededAt ?? '',
    fact.supersededBy ?? ''
  ].join('\u0001')
}

/**
 * R8 E4：新 run 证据成立时，把同 child 的终态块写回 WRITING（GROUP_CONTRACT §1 第 3 条）。
 * 终态不可逆只针对「同一 run」；新 run 是新的语义单元，旧块（确定性键复用）必须回到运行态。
 * 块级写入走既有 dispatch 通道（与 reconcileTerminalBlock 同源），registry 重开由合法原语完成。
 */
function reopenChildBlocksAsRunning(childSessionId: string, blocks: SubagentMessageBlock[]): void {
  const store = (window as unknown as { store?: BlockStore }).store
  if (!store) return
  for (const block of blocks) {
    if (block.childSessionId !== childSessionId) continue
    const isTerminal = deriveProjections(coerceLegacyState(block.status)).isTerminal
    // 终态块回 WRITING；活体块只清 stale authority decision（否则「历史重放仍在运行」文案残留）。
    const staleDecision = isStaleTerminalDecision(block.decision)
    if (!isTerminal && !staleDecision) continue
    const changes: Partial<SubagentMessageBlock> = { decision: RUN_REACTIVATED_DECISION }
    // R8 叶 R：真新 run 复用曾由 restored 帧建过的确定性块时清 replay 标记，避免该 child
    // 后续所有 run 的 createdAt 永久不被当真 run 证据（fail-closed 过度压制）。
    if (isRestoredReplayBlock(block)) {
      changes.metadata = { ...(block.metadata ?? {}), eurekaRestored: false }
    }
    if (isTerminal) changes.status = MessageBlockStatus.WRITING
    store.dispatch({ type: 'messageBlocks/updateOneBlock', payload: { id: block.id, changes } })
  }
}

/**
 * R7：registry 已确认终态、父块仍 active 时，把父块同步到终态。
 * 主会话的不只是琥珀条，子代理卡也读块状态；只读 registry 会让卡停在“运行中”。
 */
function reconcileTerminalBlock(
  block: SubagentMessageBlock,
  state: string,
  decision?: string,
  force = false
): void {
  const current = coerceLegacyState(block.status)
  // 真实成功是自然终态，不允许被更早的终止 fact 反写；fact 只修正 stale failed/done 乱序。
  if (current === 'succeeded') return
  if (!force && (current === 'failed' || current === 'cancelled')) return
  const nextState = state === 'succeeded' ? 'succeeded' : state === 'cancelled' ? 'cancelled' : 'failed'
  const decisionNeedsWrite =
    Boolean(decision && decision.trim() !== '') &&
    (block.decision === undefined || isStaleTerminalDecision(block.decision))
  // 幂等：force 只用于“允许从 stale failed/done 修正”，已在目标态且无需改 decision 时不得再 dispatch。
  if (current === nextState && !decisionNeedsWrite) return
  const status = state === 'succeeded' ? 'done' : state === 'cancelled' ? 'cancelled' : 'failed'
  const changes: Record<string, string> = { status }
  if (decisionNeedsWrite) changes.decision = decision as string
  const store = (window as unknown as { store?: BlockStore }).store
  store?.dispatch({ type: 'messageBlocks/updateOneBlock', payload: { id: block.id, changes } })
}

export const useRunningChildSessions = (
  blocks: SubagentMessageBlock[],
  c2Selector: boolean = readC2Enabled()
): Set<string> => {
  // R17 C2 默认参数：省略第二参的调用方自动进入 C2 ON 语义（readC2Enabled 显式 OFF 仍回旧全局行为）。
  // 默认参数在调用时求值一次；此处保存为局部常量，函数内判定统一复用，避免重复读取开关。
  const c2Enabled = c2Selector
  const [version, setVersion] = useState(0)
  // R16.6 C2（H-2，default OFF）：逐 node 订阅面所需的去重 id 集（OFF 时不参与订阅）。
  const childIds = useMemo(() => {
    const ids: string[] = []
    const seen = new Set<string>()
    for (const block of blocks) {
      const id = block.childSessionId
      if (!id || seen.has(id)) continue
      seen.add(id)
      ids.push(id)
    }
    return ids
  }, [blocks])
  // 内容键：blocks 常换引用，按「id 集合内容」稳定依赖，避免 ON 时每渲染重装订阅。
  const childIdsKey = childIds.join('\u0000')

  // R17 C2：per-node registry 与 terminal-facts 两条通道共用同一 coalesced notify
  //（同一 microtask 内多次通知只 flush 一次）；OFF 时为 null，保持原全局行为。
  const c2Notify = useMemo(
    () => (c2Enabled ? notifyCoalesced(() => setVersion((v) => v + 1)) : null),
    [c2Enabled]
  )

  // 读面：订阅唯一状态机（状态变更 → 触发重算；消除「只写不读」）
  useEffect(() => {
    // R17 C2：ON 时由下方 per-node effect 接管（OFF = 原全局订阅，语义零变化）
    if (c2Enabled) return
    return subagentStateRegistry.subscribe(() => setVersion((v) => v + 1))
  }, [c2Enabled])
  // R17 C2（H-2）：只订阅本集群树节点；通知经共享 coalesced notify 合并。
  useEffect(() => {
    if (!c2Enabled || !c2Notify) return
    const ids = childIdsKey ? childIdsKey.split('\u0000') : []
    const unsubs = ids.map((id) => subscribePerNode(id, c2Notify))
    return () => {
      for (const unsub of unsubs) unsub()
    }
  }, [c2Enabled, c2Notify, childIdsKey])
  // R7：终止事实从 sessionStorage 恢复时也触发重算（reload 后不能等 registry 重建）。
  // R17 C2：ON 时收窄为「本 hook 关注 childIds 的终态事实变化才 bump」；OFF 保持全局行为逐字等价。
  useEffect(() => {
    if (!c2Enabled) {
      return subscribeTerminalFacts(() => setVersion((v) => v + 1))
    }
    if (!c2Notify) return
    const notify = c2Notify
    const ids = childIdsKey ? childIdsKey.split('\u0000') : []
    // 订阅时记录每个 child 的 fact 快照；回调只在快照变化时触发同一 coalesced notify。
    const snapshots = new Map<string, string>()
    for (const id of ids) snapshots.set(id, terminalFactSnapshotKey(latestTerminalFactOf(id)))
    return subscribeTerminalFacts(() => {
      let changed = false
      for (const id of ids) {
        const next = terminalFactSnapshotKey(latestTerminalFactOf(id))
        if (next !== snapshots.get(id)) {
          snapshots.set(id, next)
          changed = true
        }
      }
      if (changed) notify()
    })
  }, [c2Enabled, c2Notify, childIdsKey])

  // W2（2026-12-15）写面回灌治理：块状态内容键——只有块内容真实变化（或 registry 通知
  // 触发 version bump）才运行写面；父组件无关重渲染（blocks 新引用、内容不变）不得以陈旧
  // WRITING 快照反复回灌 registry（修前无依赖数组每渲染回灌 ⇒ 权威 blocked 被 blocked→running
  // 合法边冲回 running，症状1 振荡根因）。
  const blocksRef = useRef(blocks)
  blocksRef.current = blocks
  const blocksContentKey = useMemo(
    () =>
      blocks
        .map((block) =>
          [
            block.id,
            block.childSessionId ?? '',
            block.parentSessionId ?? '',
            block.status ?? '',
            block.createdAt ?? '',
            block.updatedAt ?? '',
            block.decision ?? '',
            // R-2：仅 metadata.eurekaRestored 变化（decision/status 不变）也须触发写面同步
            block.metadata && (block.metadata as Record<string, unknown>).eurekaRestored === true ? '1' : '0'
          ].join('\u0001')
        )
        .join('\u0002'),
    [blocks]
  )

  // 写面：块状态 → 状态机（携带 updatedAt 作 asOf，供残留卫生对账）
  // U1a canonical 边界：interrupted(resumable=true) 的 registry 等待态为 blocked（非终态，
  // isTerminal=false）→ 不被 reconcileTerminalBlock 落终态；块保持 WRITING，由 resumed 帧重开 running。
  useEffect(() => {
    const currentBlocks = blocksRef.current
    for (const block of currentBlocks) {
      if (!block.childSessionId) continue
      // R7 幂等：宿主确认的终止事实（含 reload 前 sessionStorage）优先于任何 stale registry/block。
      // R8 E4：只有**对该 run 有效**的 fact 才压制；新 run 块（createdAt 晚于 fact.endedAt）
      // 是新 run 证据 ⇒ supersede 旧 fact（历史保留）+ 合法重开 registry + 块回 WRITING。
      const rawFact = latestTerminalFactOf(block.childSessionId)
      // run 起点 = max(块 createdAt, 已持久化的新 run 证据)——reload 后块未必被重建，
      // 但 run-start 证据（localStorage）仍在，不能退回只用旧 createdAt 而把新 run 判回旧 run。
      // R8 叶 R：restored/replay 块的 createdAt 是重放建块时刻，不得当新 run 证据
      //（否则历史 restored running 帧会复活已终止 run；见 isRestoredReplayBlock 注）。
      const blockCreatedAt = isRestoredReplayBlock(block) ? null : parseTimeMs(block.createdAt)
      const knownRunStart = currentRunStartOf(block.childSessionId)
      const blockStartedAt =
        blockCreatedAt === null ? knownRunStart : knownRunStart === null ? blockCreatedAt : Math.max(blockCreatedAt, knownRunStart)
      if (
        rawFact &&
        isTerminalFactActiveForRun(rawFact, blockStartedAt, currentRunIdOf(block.childSessionId))
      ) {
        reconcileTerminalBlock(block, rawFact.state, terminalFactText(rawFact), true)
        continue
      }
      // RG-13（2026-12-15）：仅对**尚未 superseded** 的旧 fact 以块起点证据作新 run 激活；
      // 旧 fact 已被 supersede 后不得在每次 version 变更时把 registry 终态重新 reopen 回 running
      //（新 run 有自己的终态；仅正向新 run 证据如 resumed/权威 running 可再触发）。
      if (!isRestoredReplayBlock(block) && rawFact && !rawFact.supersededAt && blockStartedAt !== null) {
        noteRunStartEvidence(block.childSessionId, blockStartedAt, 'block-createdAt')
        const current = subagentStateRegistry.get(block.childSessionId)
        if (!subagentStateRegistry.has(block.childSessionId) || deriveProjections(current.state).isTerminal) {
          subagentStateRegistry.reopenMadokaStatus(block.childSessionId, 'running')
        }
        reopenChildBlocksAsRunning(block.childSessionId, currentBlocks)
      }
      const record = subagentStateRegistry.get(block.childSessionId)
      if (record && deriveProjections(record.state).isTerminal && record.state !== 'unknown') {
        reconcileTerminalBlock(block, record.state)
        continue
      }
      // W2 回灌守卫：权威 blocked / 已终态（非 unknown）不得被 stale 块投影冲回 running。
      // （终态另有 reconcileTerminalBlock 处理；此处主要阻断 blocked→running 合法边被块快照
      //  反向驱动；块若真实变为终态/unknown 仍放行同步。）
      const incomingState = stateFromBlockStatus(block.status)
      const incomingActive = !deriveProjections(incomingState).isTerminal
      const authoritativeProtected =
        subagentStateRegistry.has(block.childSessionId) &&
        (record.state === 'blocked' || deriveProjections(record.state).isTerminal)
      if (authoritativeProtected && incomingActive) continue
      // C1（2026-12-17）：权威 blocked（已中断·可续）不得被 restored 重放第三态块冲成 unknown。
      if (record.state === 'blocked' && incomingState === 'unknown' && isRestoredReplayBlock(block)) continue
      // E51-c（修1，缺口2a）：asOf 回退链 updatedAt ?? createdAt。
      // createSubagentBlock 只设 createdAt 不设 updatedAt（create.ts:359-376），会话复用回灌的
      // WRITING 残块若仅因缺 updatedAt 就回退 now，会被 reconcile 洗成「新鲜运行中」永不收敛
      //（T6 疾病：subWriting 恒真 + 提交锁死）。createdAt 才是这类块的真实时序锚；
      // 两者皆缺（非法形态）才维持 now 兜底（undefined → 状态机内部 nowFn()）。
      const asOfRaw = block.updatedAt ?? block.createdAt
      const parsed = asOfRaw ? Date.parse(asOfRaw) : NaN
      try {
        subagentStateRegistry.ingestBlockStatus(
          block.childSessionId,
          block.status,
          Number.isFinite(parsed) ? parsed : undefined
        )
      } catch {
        /* illegal stale edge is rejected by the state machine; the confirmed terminal state wins */
      }
    }
  }, [blocksContentKey, version])

  // 读面：由状态机投影派生「运行中 childSessionId 集合」
  return useMemo(() => {
    const running = new Set<string>()
    for (const block of blocks) {
      if (!block.childSessionId) continue
      // R8 E4：对该 run 有效的 fact 才排除；旧 run 的 fact 不压制新 run。
      const rawFact = latestTerminalFactOf(block.childSessionId)
      const createdAt = isRestoredReplayBlock(block) ? null : parseTimeMs(block.createdAt)
      const knownRunStart = currentRunStartOf(block.childSessionId)
      const runStartedAt =
        createdAt === null ? knownRunStart : knownRunStart === null ? createdAt : Math.max(createdAt, knownRunStart)
      if (
        rawFact &&
        isTerminalFactActiveForRun(rawFact, runStartedAt, currentRunIdOf(block.childSessionId))
      ) {
        continue
      }
      if (subagentStateRegistry.project(block.childSessionId).isRunning) {
        running.add(block.childSessionId)
      }
    }
    return running
    // version 为订阅回填触发器（状态机变更后重算）；blocks 为数据源
  }, [blocks, version])
}

export default useRunningChildSessions
