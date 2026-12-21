/**
 * f8-delegation-presentation · 中止副标落地 —— 先红后绿资产（人类裁定 2026-09-14）。
 *
 * 变更文档：.trae/documents/20260914_模块8_中止副标落地.md
 * 来源断面：spec.md §四不变量 **I4 失败显式**、§十.1（副标为何未落地）；
 *           tasks.md §四硬性纪律；上游档 20260914_模块8_死码清除与中止副标.md（裁定 2）。
 *
 * 人类裁定：加「人类中止」副标，**由真实可得信号驱动**；**不精确被接受**（渲染层无法区分
 * 自身失败与人类终止是预期结果）；**不得伪造**；**读不到信号 = 不显示副标**。
 *
 * 本文件断言三条：
 *   A. **UI 呈现**：`SubagentBlock` 在 `status === FAILED && failureReason === 'human_aborted'`
 *      时渲染副标；`failureReason` 缺失 / `'error'` / 非 FAILED 态 ⇒ **不渲染**（负例）。
 *   B. **生产者写入**：`reconcileDelegationHumanAbort` 仅在生命周期查询返回
 *      `failed(human_aborted)` 时把 `failureReason` 写进块（dispatch）并落 Dexie；
 *      否则（error / unknown / 接口缺失）**不写**（不伪造、缺失即不显示）。
 *   C. **C1-2 确证级收口（F20 B6-2b，2026-10-07）**：human_aborted 确证除副标外写
 *      `status: FAILED + decision`（**写者分权表**：WRITING/UNKNOWN/legacy 可覆、禁
 *      DONE/FAILED）；unknown/在途态经 1c 轮询 `getGovernanceChildStatus`（500ms×10、
 *      fail-soft）确证终态才写；**unknown 不写 FAILED（T-13）**；确证后清 stop intent。
 */
import { render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  reconcileDelegationHumanAbort,
  STOP_CONFIRM_POLL_INTERVAL_MS,
  STOP_CONFIRM_POLL_MAX_ATTEMPTS
} from '@renderer/services/delegationAbort'
import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import { isSubagentStopIntentActive, markSubagentStopIntents, resetSubagentStopIntents } from '@renderer/store/subagentStopIntent'
import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'
import SubagentBlock from '../SubagentBlock'

// 跳转事件桩（SubagentBlock 依赖 EventEmitter）
vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT' },
  EventEmitter: { on: vi.fn(() => vi.fn()), emit: vi.fn() }
}))

// i18n 恒等桩：断言落在 i18n 键上（文案归属 locale 文件，非组件职责）
vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (key: string) => key }) }))

// 生产者（B）用例：Dexie 桩——仅断言 dispatch + **字段级落库**，不触真实 IndexedDB
// （f8 收口：整块 bulkPut 已改字段级 update；mock 同步暴露 put 以断言「无整块写入」）
const dbMocks = vi.hoisted(() => ({
  get: vi.fn(),
  bulkPut: vi.fn(),
  put: vi.fn(),
  update: vi.fn()
}))
vi.mock('@renderer/databases', () => {
  const messageBlocks = { get: dbMocks.get, bulkPut: dbMocks.bulkPut, put: dbMocks.put, update: dbMocks.update }
  return { default: { message_blocks: messageBlocks }, db: { message_blocks: messageBlocks } }
})

const HUMAN_ABORTED_KEY = 'message.subagent.humanAborted'

const makeBlock = (overrides: Partial<SubagentMessageBlock> = {}): SubagentMessageBlock => ({
  id: 'blk-1',
  messageId: 'msg-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-09-14T00:00:00.000Z',
  status: MessageBlockStatus.WRITING,
  subagent: { name: 'Homura', kind: 'governance' },
  ref: 'S2:步1',
  childSessionId: 'child-1',
  task: '写入治理锚点 S2:步1',
  ...overrides
})

describe('A. SubagentBlock 人类中止副标（I4 失败显式）', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('正例：FAILED + failureReason=human_aborted ⇒ 渲染「人类中止」副标', () => {
    const { container } = render(
      <SubagentBlock block={makeBlock({ status: MessageBlockStatus.FAILED, failureReason: 'human_aborted' })} />
    )
    expect(screen.getByText(HUMAN_ABORTED_KEY)).toBeInTheDocument()
    expect(container.querySelector('[data-delegation-human-aborted="true"]')).not.toBeNull()
  })

  it('负例：FAILED + 无 failureReason ⇒ 不渲染副标', () => {
    render(<SubagentBlock block={makeBlock({ status: MessageBlockStatus.FAILED, decision: '核端异常' })} />)
    expect(screen.queryByText(HUMAN_ABORTED_KEY)).not.toBeInTheDocument()
  })

  it('负例：FAILED + failureReason=error（自身失败）⇒ 不渲染副标', () => {
    render(<SubagentBlock block={makeBlock({ status: MessageBlockStatus.FAILED, failureReason: 'error' })} />)
    expect(screen.queryByText(HUMAN_ABORTED_KEY)).not.toBeInTheDocument()
  })

  it('负例：DONE + failureReason=human_aborted ⇒ 不渲染副标（仅 FAILED 呈现）', () => {
    render(<SubagentBlock block={makeBlock({ status: MessageBlockStatus.DONE, failureReason: 'human_aborted' })} />)
    expect(screen.queryByText(HUMAN_ABORTED_KEY)).not.toBeInTheDocument()
  })

  it('负例：WRITING + failureReason=human_aborted ⇒ 不渲染副标（未终局）', () => {
    render(<SubagentBlock block={makeBlock({ status: MessageBlockStatus.WRITING, failureReason: 'human_aborted' })} />)
    expect(screen.queryByText(HUMAN_ABORTED_KEY)).not.toBeInTheDocument()
  })
})

describe('B. 生产者：reconcileDelegationHumanAbort（结算后回写，不伪造）', () => {
  const setLifecycle = (impl: () => Promise<unknown>) => {
    ;(window as unknown as { api: unknown }).api = {
      agentSessionStream: { getGovernanceChildLifecycle: impl }
    }
  }

  beforeEach(() => {
    vi.clearAllMocks()
    dbMocks.get.mockReset().mockResolvedValue(undefined)
    dbMocks.bulkPut.mockReset().mockResolvedValue(undefined)
    dbMocks.put.mockReset().mockResolvedValue(undefined)
    dbMocks.update.mockReset().mockResolvedValue(1)
  })

  it('正例：failed(human_aborted) ⇒ 仅对同 childSessionId 块 dispatch failureReason 并字段级落库', async () => {
    setLifecycle(async () => ({ childSessionId: 'child-1', state: 'failed', reason: 'human_aborted' }))
    const dispatch = vi.fn()
    const blocks = [
      makeBlock({ id: 'blk-1', status: MessageBlockStatus.FAILED }),
      // 非本 childSessionId：归属隔离，不得被写
      makeBlock({ id: 'blk-other', childSessionId: 'child-2', status: MessageBlockStatus.FAILED })
    ]
    await reconcileDelegationHumanAbort(dispatch, blocks, 'child-1')

    expect(dispatch).toHaveBeenCalledTimes(1)
    expect(dispatch.mock.calls[0][0]).toMatchObject({
      payload: { id: 'blk-1', changes: { failureReason: 'human_aborted' } }
    })
    // 字段级写入：只写本站点拥有的 failureReason；不整块回写
    expect(dbMocks.update).toHaveBeenCalledTimes(1)
    expect(dbMocks.update).toHaveBeenCalledWith('blk-1', { failureReason: 'human_aborted' })
    expect(dbMocks.bulkPut).not.toHaveBeenCalled()
    expect(dbMocks.put).not.toHaveBeenCalled()
  })

  it('负例：failed(error)（自身失败）⇒ 不写、不显示', async () => {
    setLifecycle(async () => ({ childSessionId: 'child-1', state: 'failed', reason: 'error' }))
    const dispatch = vi.fn()
    await reconcileDelegationHumanAbort(dispatch, [makeBlock({ id: 'blk-1', status: MessageBlockStatus.FAILED })], 'child-1')
    expect(dispatch).not.toHaveBeenCalled()
    expect(dbMocks.update).not.toHaveBeenCalled()
    expect(dbMocks.bulkPut).not.toHaveBeenCalled()
    expect(dbMocks.put).not.toHaveBeenCalled()
  })

  it('负例：非终态（stopping/unknown）⇒ 不写（读不到即不显示）', async () => {
    setLifecycle(async () => ({ childSessionId: 'child-1', state: 'unknown' }))
    const dispatch = vi.fn()
    await reconcileDelegationHumanAbort(dispatch, [makeBlock({ id: 'blk-1', status: MessageBlockStatus.FAILED })], 'child-1')
    expect(dispatch).not.toHaveBeenCalled()
    expect(dbMocks.update).not.toHaveBeenCalled()
  })

  it('负例：查询接口缺失 ⇒ 静默 no-op（不伪造）', async () => {
    ;(window as unknown as { api: unknown }).api = { agentSessionStream: {} }
    const dispatch = vi.fn()
    await reconcileDelegationHumanAbort(dispatch, [makeBlock({ id: 'blk-1', status: MessageBlockStatus.FAILED })], 'child-1')
    expect(dispatch).not.toHaveBeenCalled()
    expect(dbMocks.update).not.toHaveBeenCalled()
  })

  it('字段级写入：仅写 failureReason，不读库、无整块写（无读-改-写窗口）', async () => {
    // 库中已有他人字段（status/metadata）——字段级 update 只动 failureReason，无覆盖风险
    dbMocks.get.mockResolvedValue({ id: 'blk-1', status: MessageBlockStatus.FAILED, metadata: { topicId: 'topic-x' } })
    setLifecycle(async () => ({ childSessionId: 'child-1', state: 'failed', reason: 'human_aborted' }))
    const dispatch = vi.fn()
    await reconcileDelegationHumanAbort(dispatch, [makeBlock({ id: 'blk-1', status: MessageBlockStatus.FAILED })], 'child-1')
    expect(dbMocks.update).toHaveBeenCalledWith('blk-1', { failureReason: 'human_aborted' })
    expect(dbMocks.get).not.toHaveBeenCalled() // 无需读库 ⇒ 不存在 get→write 交错窗口
    expect(dbMocks.bulkPut).not.toHaveBeenCalled()
    expect(dbMocks.put).not.toHaveBeenCalled()
  })
})

// ============ C. C1-2 确证级终态写入（F20 B6-2b；写者分权 + 1c 轮询）============
describe('C. C1-2 确证级终态写入（写者分权 + 1c 轮询）', () => {
  const setStreamApi = (api: Record<string, unknown>) => {
    ;(window as unknown as { api: unknown }).api = { agentSessionStream: api }
  }

  const changesOf = (dispatch: ReturnType<typeof vi.fn>): Record<string, unknown> =>
    (dispatch.mock.calls[0][0] as { payload: { changes: Record<string, unknown> } }).payload.changes

  beforeEach(() => {
    vi.clearAllMocks()
    dbMocks.get.mockReset().mockResolvedValue(undefined)
    dbMocks.bulkPut.mockReset().mockResolvedValue(undefined)
    dbMocks.put.mockReset().mockResolvedValue(undefined)
    dbMocks.update.mockReset().mockResolvedValue(1)
    resetSubagentStopIntents()
  })

  afterEach(() => {
    vi.useRealTimers()
    resetSubagentStopIntents()
  })

  it('C1 WRITING 块 + failed(human_aborted) ⇒ 写 status FAILED + failureReason + decision（可分权覆写 WRITING）', async () => {
    setStreamApi({ getGovernanceChildLifecycle: async () => ({ childSessionId: 'child-1', state: 'failed', reason: 'human_aborted' }) })
    const dispatch = vi.fn()
    await reconcileDelegationHumanAbort(dispatch, [makeBlock({ id: 'blk-w', status: MessageBlockStatus.WRITING })], 'child-1')

    expect(dispatch).toHaveBeenCalledTimes(1)
    expect(changesOf(dispatch)).toMatchObject({
      status: MessageBlockStatus.FAILED,
      failureReason: 'human_aborted',
      decision: expect.any(String)
    })
    // 字段级落库：与 dispatch 同一 changes（status/decision/failureReason 三字段）
    expect(dbMocks.update).toHaveBeenCalledWith('blk-w', {
      status: MessageBlockStatus.FAILED,
      failureReason: 'human_aborted',
      decision: expect.any(String)
    })
  })

  it('C2 DONE 块（终态受保护）⇒ 禁覆写：仅写 failureReason，不写 status/decision', async () => {
    setStreamApi({ getGovernanceChildLifecycle: async () => ({ childSessionId: 'child-1', state: 'failed', reason: 'human_aborted' }) })
    const dispatch = vi.fn()
    await reconcileDelegationHumanAbort(dispatch, [makeBlock({ id: 'blk-d', status: MessageBlockStatus.DONE })], 'child-1')

    expect(dispatch).toHaveBeenCalledTimes(1)
    expect(changesOf(dispatch)).toEqual({ failureReason: 'human_aborted' })
    expect(changesOf(dispatch).status).toBeUndefined()
    expect(changesOf(dispatch).decision).toBeUndefined()
  })

  it('C3 unknown 态 + 轮询得终态 failed ⇒ 写 FAILED + human_aborted + 主进程 decision（核真相腿确证）', async () => {
    const poll = vi.fn().mockResolvedValue({
      ok: true,
      status: 'execution_failed',
      decision: '核态对账：task 类子会话被人类中止（协调器观测）'
    })
    setStreamApi({
      getGovernanceChildLifecycle: async () => ({ childSessionId: 'child-1', state: 'unknown' }),
      getGovernanceChildStatus: poll
    })
    const dispatch = vi.fn()
    await reconcileDelegationHumanAbort(dispatch, [makeBlock({ id: 'blk-u', status: MessageBlockStatus.WRITING })], 'child-1')

    expect(poll, 'unknown ⇒ 1c 轮询核真相腿').toHaveBeenCalledTimes(1)
    expect(changesOf(dispatch)).toMatchObject({
      status: MessageBlockStatus.FAILED,
      failureReason: 'human_aborted',
      decision: '核态对账：task 类子会话被人类中止（协调器观测）'
    })
  })

  it('C4 unknown 态 + 轮询始终无终态证据 ⇒ 上限（500ms×10）后不写（T-13：unknown 不写 FAILED）', async () => {
    vi.useFakeTimers()
    const poll = vi.fn().mockResolvedValue({ ok: false, error: { code: 'KERNEL_UNREACHABLE', message: '桥接不可达' } })
    setStreamApi({
      getGovernanceChildLifecycle: async () => ({ childSessionId: 'child-1', state: 'unknown' }),
      getGovernanceChildStatus: poll
    })
    const dispatch = vi.fn()
    const run = reconcileDelegationHumanAbort(dispatch, [makeBlock({ id: 'blk-u2', status: MessageBlockStatus.WRITING })], 'child-1')
    await vi.advanceTimersByTimeAsync(STOP_CONFIRM_POLL_INTERVAL_MS * STOP_CONFIRM_POLL_MAX_ATTEMPTS + 100)
    await run

    expect(poll).toHaveBeenCalledTimes(STOP_CONFIRM_POLL_MAX_ATTEMPTS)
    expect(dispatch).not.toHaveBeenCalled()
    expect(dbMocks.update).not.toHaveBeenCalled()
  })

  it('C5 确证收口 ⇒ 清 stop intent（半终止态随之撤场）', async () => {
    markSubagentStopIntents(['child-1'])
    expect(isSubagentStopIntentActive('child-1')).toBe(true)
    setStreamApi({ getGovernanceChildLifecycle: async () => ({ childSessionId: 'child-1', state: 'failed', reason: 'human_aborted' }) })
    const dispatch = vi.fn()
    await reconcileDelegationHumanAbort(dispatch, [makeBlock({ id: 'blk-c5', status: MessageBlockStatus.WRITING })], 'child-1')
    expect(isSubagentStopIntentActive('child-1')).toBe(false)
  })
})

// ============ D. P1-1（M13 H1=A）：cancelled 分支先于旧 failed(human_aborted) 分支 ============
// 旧分支保留（global stop / legacy）；本组只新增「主进程 lifecycle = cancelled」的收口路径。
describe('D. H1=A cancelled 收口（P1-1）', () => {
  const setStreamApi = (api: Record<string, unknown>) => {
    ;(window as unknown as { api: unknown }).api = { agentSessionStream: api }
  }
  const changesOf = (dispatch: ReturnType<typeof vi.fn>): Record<string, unknown> =>
    (dispatch.mock.calls[0][0] as { payload: { changes: Record<string, unknown> } }).payload.changes

  beforeEach(() => {
    vi.clearAllMocks()
    dbMocks.get.mockReset().mockResolvedValue(undefined)
    dbMocks.bulkPut.mockReset().mockResolvedValue(undefined)
    dbMocks.put.mockReset().mockResolvedValue(undefined)
    dbMocks.update.mockReset().mockResolvedValue(1)
    resetSubagentStopIntents()
    subagentStateRegistry.clear()
  })

  it('cancelled + human_terminated ⇒ registry cancelled；dispatch status=cancelled + decision；无 failureReason', async () => {
    markSubagentStopIntents(['child-1'])
    setStreamApi({
      getGovernanceChildLifecycle: async () => ({
        childSessionId: 'child-1',
        state: 'cancelled',
        cause: 'human_terminated'
      })
    })
    const dispatch = vi.fn()
    await reconcileDelegationHumanAbort(
      dispatch,
      [makeBlock({ id: 'blk-cancel', status: MessageBlockStatus.WRITING })],
      'child-1'
    )

    expect(dispatch, '自检：终态写入发生').toHaveBeenCalledTimes(1)
    expect(changesOf(dispatch)).toMatchObject({ status: 'cancelled', decision: expect.any(String) })
    expect(changesOf(dispatch).failureReason, 'R-M13-06：不写 failureReason').toBeUndefined()
    expect(dbMocks.update).toHaveBeenCalledWith('blk-cancel', {
      status: 'cancelled',
      decision: expect.any(String)
    })
    expect(subagentStateRegistry.project('child-1').state, 'registry 终态 = cancelled').toBe('cancelled')
    expect(isSubagentStopIntentActive('child-1')).toBe(false)
    // 红先证：故意断言「按旧 failed(human_aborted) 收口」——必须抛（判据有区分力）
    expect(() => expect(changesOf(dispatch)).toMatchObject({ failureReason: 'human_aborted' })).toThrow()
  })

  it('旧分支保留：failed(human_aborted) 仍写 FAILED + failureReason（global stop / legacy）', async () => {
    setStreamApi({
      getGovernanceChildLifecycle: async () => ({ childSessionId: 'child-1', state: 'failed', reason: 'human_aborted' })
    })
    const dispatch = vi.fn()
    await reconcileDelegationHumanAbort(
      dispatch,
      [makeBlock({ id: 'blk-legacy', status: MessageBlockStatus.WRITING })],
      'child-1'
    )
    expect(changesOf(dispatch)).toMatchObject({
      status: MessageBlockStatus.FAILED,
      failureReason: 'human_aborted'
    })
  })
})
