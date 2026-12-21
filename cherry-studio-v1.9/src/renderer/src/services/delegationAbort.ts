import { loggerService } from '@logger'
import db from '@renderer/databases'
import {
  coerceLegacyState,
  deriveProjections,
  isHumanAborted,
  mapMadokaStatus,
  stateFromChildLifecycle,
  subagentStateRegistry
} from '@renderer/services/subagent/subagentState'
import { updateOneBlock } from '@renderer/store/messageBlock'
import { clearSubagentStopIntent } from '@renderer/store/subagentStopIntent'
import { MessageBlockStatus } from '@renderer/types/newMessage'
import type { SubagentMessageBlock } from '@renderer/types/newMessage'
import type { GovernanceChildStatusResult } from '@shared/agents/types'

const logger = loggerService.withContext('DelegationAbort')

/** 生命周期查询返回形状的最小契约（主进程 `getGovernanceChildLifecycle` 子集）。 */
interface ChildLifecycleSnapshot {
  childSessionId?: string
  state?: string
  reason?: string
  /** M13 H1=A（P1-1）：cancelled 的人类终止 cause（add-only）。 */
  cause?: string
}

/** Redux dispatch 最小签名（避免为本 helper 引入 store 类型耦合）。 */
type Dispatch = (action: unknown) => unknown

/**
 * C1-2 的 1c 轮询参数（协同 MD §4.1，2026-10-07）：500ms × 10 上限（窗口 ~5s）。
 * 标定依据：停链确证最坏 3.4~4.3s + 轮询 ε；上限后 fail-soft——intent 由 TTL 兜底、
 * 呈现由 15s 自愈反查兜底（`AgentChat.runHygienePass` 不动）。
 */
export const STOP_CONFIRM_POLL_INTERVAL_MS = 500
export const STOP_CONFIRM_POLL_MAX_ATTEMPTS = 10

/** 终止确证的缺省 decision 文案（轮询返回主进程 decision 时以其为准）。 */
const HUMAN_ABORT_CONFIRM_DECISION = '停止确证：子会话已被人类中止'

const sleep = (ms: number): Promise<void> => new Promise((resolve) => setTimeout(resolve, ms))

/**
 * f8 支线（2026-09-14）：人类中止收口的生产者。
 *
 * **写入点**：在停 IPC（`interruptGovernanceChild`）的 `.then` 中调用。该点在协调器
 * 停止确认闭环之后——主进程 `stopGovernanceChild` await `childSessionCoordinator.stop(...)`，
 * 后者 interrupt → 轮询核端 busy 后收口（人类终止带上下文 = `cancelled(human_terminated)`；
 * 无上下文/legacy = `failed(human_aborted)`；interrupt error 直落 `unknown`）。
 *
 * **F20 B6-2b / C1-2 升级（2026-10-07，协同 MD §4.1/§6.2-1）**：由「只写 failureReason」升级为
 * **中止确证 ⇒ 写终态 + 副标**：
 * - 确证（生命周期 `failed(human_aborted)`）⇒ 对**可覆写块**（状态机 WRITING/UNKNOWN/legacy
 *   非终态）写 `status: FAILED + decision` + `failureReason`；**写者分权表**：确证级终态写入者
 *   WRITING/UNKNOWN/legacy 可覆、**禁 DONE/FAILED**（终态不被任何后续写入打回——I-3）。
 * - 未确证（unknown / 在途）⇒ 1c 轮询 `getGovernanceChildStatus`（含核真相腿，§9.3-3）至终态：
 *   succeeded 竞态 ⇒ DONE（自然完成先于终止确证，UI 不得误报停止失败）；failed ⇒ FAILED +
 *   human_aborted；**unknown 不写 FAILED（T-13 不放宽）**。上限 500ms×10、fail-soft。
 * - 确证收口后清 stop intent（半终止态随之撤场）；未确证则由 intent TTL 30s 兜底撤场。
 *
 * **持久化（f8 收口：字段级幂等）**：dispatch 进内存态（`updateOneBlock` 浅合并）；落 Dexie 走
 * `persistDelegationBlockFields` —— **字段级 `update`，只写本次拥有的字段，绝不整块回写**。
 * 与其它站点（自愈收口写 status/decision）交错时**互不覆盖**（消除 lost update），同值重复
 * 写入无副作用。
 *
 * **不伪造**：读不到 / 非终态 / unknown ⇒ **不写、不显示**（缺失即不显示）。
 */
export async function reconcileDelegationHumanAbort(
  dispatch: Dispatch,
  blocks: SubagentMessageBlock[],
  childSessionId: string | null | undefined,
  actorSessionId?: string
): Promise<void> {
  if (!childSessionId) return

  const streamApi = window.api?.agentSessionStream
  if (!streamApi || typeof streamApi.getGovernanceChildLifecycle !== 'function') {
    // 接口缺失（如测试桩/旧 preload）：静默 no-op，不伪造副标
    return
  }

  let snapshot: ChildLifecycleSnapshot | undefined
  try {
    // f14 SB4b / O1：携带 actor（当前视图根会话，「谁在发起」）——缺 actor 主进程 fail-loud。
    snapshot = await streamApi.getGovernanceChildLifecycle(childSessionId, actorSessionId)
  } catch (error) {
    logger.warn('生命周期查询失败，不写中止副标', {
      childSessionId,
      error: error instanceof Error ? error.message : String(error)
    })
    return
  }

  // M13 H1=A（GN-004 R2R3 P1-1）：主进程人类终止终态 = cancelled（cause=human_terminated）。
  // 必须先于旧 failed(human_aborted) 分支；旧分支保留给 global stop / legacy 形态。
  if (snapshot.state === 'cancelled') {
    subagentStateRegistry.settleFromEvidence(childSessionId, 'cancelled', undefined, undefined, {
      allowTerminalNoop: true
    })
    await writeAbortTerminal(dispatch, blocks, childSessionId, {
      // 受控 cast：MessageBlockStatus 枚举本批不扩（GN-004 P1-1 约束）；'cancelled' 是统一
      // 状态机终态字面，块层按 legacy 非终态可覆写路径写入。
      status: 'cancelled' as unknown as AbortTerminalPayload['status'],
      decision: '人类终止（已取消）'
    })
    clearSubagentStopIntent(childSessionId)
    return
  }

  // f14 SB2 / E54：判据经唯一状态机派生（协调器生命周期作「对账事件源」回灌状态机）。
  if (isHumanAborted(snapshot)) {
    subagentStateRegistry.settleFromEvidence(childSessionId, 'failed', 'human_aborted', undefined, { allowTerminalNoop: true })
    await writeAbortTerminal(dispatch, blocks, childSessionId, {
      status: MessageBlockStatus.FAILED,
      failureReason: 'human_aborted',
      decision: HUMAN_ABORT_CONFIRM_DECISION
    })
    clearSubagentStopIntent(childSessionId)
    return
  }

  const lifecycleState = stateFromChildLifecycle(snapshot.state)
  if (deriveProjections(lifecycleState).isTerminal && lifecycleState !== 'unknown') {
    // 已终态但非 human_aborted（自然完成 / 自身失败竞态）：非本链职责 ⇒ 意图作废（fail-soft），
    // 由既有 finish 帧 / 自愈反查完成呈现收口。
    clearSubagentStopIntent(childSessionId)
    return
  }

  // unknown / 在途（stopping/running）⇒ 核真相腿轮询终态（§9.3-3：unknown 的后续确证依赖
  // getGovernanceChildStatus，其含 settleTaskChildFromKernelTruth 核真相腿）。
  if (typeof streamApi.getGovernanceChildStatus !== 'function') return
  await pollAbortConfirmation(dispatch, blocks, childSessionId, actorSessionId)
}

/** 确证级终态写入载荷（写者分权：仅可覆写非终态块；受保护块只落 failureReason）。 */
interface AbortTerminalPayload {
  /** M13 H1=A：人类终止为 cancelled（枚举本批不扩，受控 cast 写入）。 */
  status: MessageBlockStatus.FAILED | MessageBlockStatus.DONE | 'cancelled'
  failureReason?: 'human_aborted'
  decision?: string
}

/**
 * 1c 轮询：至终态才写（500ms×10，fail-soft）。
 * - 每次轮询均经 `mapMadokaStatus` + 唯一状态机终态判定；非终态 / 无证据（含桥答 unknown）继续；
 * - 终态 succeeded（竞态）⇒ DONE + decision；failed ⇒ FAILED + human_aborted + decision；
 * - 上限耗尽仍无终态证据 ⇒ 静默返回（**不写 FAILED**——T-13；intent 由 TTL 兜底）。
 */
async function pollAbortConfirmation(
  dispatch: Dispatch,
  blocks: SubagentMessageBlock[],
  childSessionId: string,
  actorSessionId?: string
): Promise<void> {
  const streamApi = window.api?.agentSessionStream
  if (!streamApi || typeof streamApi.getGovernanceChildStatus !== 'function') return

  for (let attempt = 0; attempt < STOP_CONFIRM_POLL_MAX_ATTEMPTS; attempt += 1) {
    if (attempt > 0) {
      await sleep(STOP_CONFIRM_POLL_INTERVAL_MS)
    }
    let result: GovernanceChildStatusResult | undefined
    try {
      // f14 SB4b / O1：actor = 发起停止的视图根会话
      result = await streamApi.getGovernanceChildStatus(childSessionId, actorSessionId)
    } catch (error) {
      logger.warn('停止确证轮询失败（fail-soft）', {
        childSessionId,
        error: error instanceof Error ? error.message : String(error)
      })
      continue
    }
    if (!result || !result.ok || !result.status) continue // 无证据（含桥答 unknown）⇒ 不写（T-13）
    const settle = mapMadokaStatus(result.status)
    if (!settle || !deriveProjections(settle.to).isTerminal || settle.to === 'unknown') continue

    if (settle.to === 'succeeded') {
      // succeeded 竞态（自然完成先于终止确证——同属终止路径的合法出口；UI 不得误报停止失败）
      subagentStateRegistry.settleFromEvidence(childSessionId, 'succeeded')
      await writeAbortTerminal(dispatch, blocks, childSessionId, {
        status: MessageBlockStatus.DONE,
        decision: result.decision
      })
    } else {
      subagentStateRegistry.settleFromEvidence(childSessionId, 'failed', 'human_aborted', undefined, { allowTerminalNoop: true })
      await writeAbortTerminal(dispatch, blocks, childSessionId, {
        status: MessageBlockStatus.FAILED,
        failureReason: 'human_aborted',
        decision: result.decision ?? HUMAN_ABORT_CONFIRM_DECISION
      })
    }
    clearSubagentStopIntent(childSessionId)
    return
  }
}

/**
 * 确证级终态写入（写者分权，协同 MD §6.2-1）：
 * - 可覆写块（状态机非终态：WRITING/UNKNOWN/legacy）⇒ status + decision（+ failureReason）；
 * - 受保护块（DONE/FAILED/cancelled，含 legacy success/error）⇒ 仅落 failureReason，
 *   **不覆写终态**（I-3 禁降级）。
 */
async function writeAbortTerminal(
  dispatch: Dispatch,
  blocks: SubagentMessageBlock[],
  childSessionId: string,
  payload: AbortTerminalPayload
): Promise<void> {
  const matched = blocks.filter((block) => block.childSessionId === childSessionId)
  for (const block of matched) {
    const blockState = coerceLegacyState(block.status)
    const terminalProtected = blockState === 'succeeded' || blockState === 'failed' || blockState === 'cancelled'
    const changes: Partial<SubagentMessageBlock> = {}
    if (payload.failureReason) {
      changes.failureReason = payload.failureReason
    }
    if (!terminalProtected) {
      // 'cancelled' 为 M13 H1=A 终态字面（枚举本批不扩）：受控 cast 写入块状态。
      changes.status = payload.status as unknown as MessageBlockStatus
      if (payload.decision !== undefined) {
        changes.decision = payload.decision
      }
    }
    if (Object.keys(changes).length === 0) continue
    dispatch(updateOneBlock({ id: block.id, changes }))
    try {
      // 字段级写入：只写本站点本次拥有的字段，绝不整块回写
      await persistDelegationBlockFields(block.id, changes, block)
    } catch (error) {
      logger.warn('委派块中止终态落库失败', { blockId: block.id, error })
    }
  }
}

/**
 * f8 收口（字段级幂等写入）：委派块的**字段级**落库 helper。
 *
 * - **主路径** `db.message_blocks.update(id, fields)`：Dexie 字段级浅合并，**只动给定 key**。
 *   不同站点各写自有字段（生产者写 `failureReason`；自愈收口写 `status`/`decision`），
 *   即使交错也不会互相覆盖 ⇒ 从根上消除整块回写导致的 lost update。
 * - **幂等**：同值重复调用 N 次，字段值稳定、记录数不变、不产生整块写入。
 * - **兜底 upsert**：仅当 `update` 返回 0（**记录不存在**）时才 `put({...fallback, ...fields})`
 *   —— 此时不存在可被覆盖的他人字段，不构成 lost update；同时保住原 `bulkPut` 的 upsert 行为
 *   （SUBAGENT 块为桥接合成事件，必须本地可持久化）。
 */
export async function persistDelegationBlockFields(
  blockId: string,
  fields: Partial<SubagentMessageBlock>,
  fallback?: SubagentMessageBlock | null
): Promise<void> {
  const updated = await db.message_blocks.update(blockId, fields)
  if (updated === 0 && fallback) {
    await db.message_blocks.put({ ...fallback, ...fields })
  }
}
