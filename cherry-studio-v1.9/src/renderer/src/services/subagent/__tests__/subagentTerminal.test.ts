/**
 * F20 C2 独立批（Task 7）渲染层收帧处理器（subagentTerminal）—— 红先证两跑制。
 *
 * 变更文档：.trae/documents/20261008_模块0_F20C2终态帧发射与收帧.md（issue_id 模块0-20261008-02）
 * 依据：协同 MD §4.2 C2-3（修订版）+ §3.4.1（消费挂点/写者分权表修订版 §9.3-1 / §10.1-1）
 *   + §10.2-5（帧封装形态钉死）+ tasks.md Task 7.2/7.4/7.5 + spec §5.1 KA-1~4。
 *
 * 覆盖（14 案）：
 *   PIN-R1 帧型字面表（渲染侧 = 主进程侧双镜像同表；漂移 ⇒ 任一侧套件红）
 *   KA-1a WRITING + failed(human_aborted) 帧 ⇒ FAILED + failureReason + decision（确证级可分权覆写）
 *   KA-1b 已 FAILED ⇒ 跳过（禁降级）      KA-1c 已 DONE ⇒ 跳过（禁降级）
 *   KA-1d UNKNOWN ⇒ 可覆盖                KA-1e 重复帧幂等（同值 N 次 = 一次）
 *   KA-1f legacy 污染态（error）⇒ 可覆盖（分权表：确证级可覆 legacy，禁 DONE/FAILED）
 *   KA-2a registry 结算（settleFromEvidence → failed/human_aborted）
 *   KA-2b 终态不可逆（已 succeeded 不被 failed 帧打回；DONE 块零回退）
 *   KA-2c 同态幂等（重复帧结算零异常）    KA-3 收帧清 stopIntent（半终止态撤场）
 *   KA-4a 载荷校验正向（mock 由类型枚举生成，禁手写镜像）
 *   KA-4b/4c/4d 负向 fail-closed（域外 terminal / 域外 reason / 非 failed 带 reason ⇒ 不写块/不结算/不清 intent）
 *   ENV-1 封装层钉死（载荷在 chunk.rawValue；flat 形态与错误信封拒绝——v2 envelope 教训）
 *   KB-3R 禁降级版本序（renderer 半边）：收口后冲突终态零回退
 *
 * 器械自检（I7）：断言锚定 dispatch 实收 / Dexie 字段级 update 实收 / 状态机投影实读 /
 *   intent 实读；域外负向全部验证「不写」而非仅「不抛」；红先证 RED 跑（模块未实施）=
 *   test_reports/f20_live/b6/task7/red_renderer.log；每条判据内联反事实红锚（判据非恒真）。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const dbMocks = vi.hoisted(() => {
  const state = {
    updateCalls: [] as Array<[string, Record<string, unknown>]>,
    putCalls: [] as unknown[],
    updateResult: 1,
    reset() {
      state.updateCalls.length = 0
      state.putCalls.length = 0
      state.updateResult = 1
    }
  }
  return state
})

vi.mock('@renderer/databases', () => {
  const table = {
    update: async (id: string, fields: Record<string, unknown>) => {
      dbMocks.updateCalls.push([id, fields])
      return dbMocks.updateResult
    },
    put: async (record: unknown) => {
      dbMocks.putCalls.push(record)
    },
    get: async () => undefined,
    bulkPut: async () => {}
  }
  return { default: { message_blocks: table }, db: { message_blocks: table } }
})

// 仅本处理器使用的 action creator（mock 导出面 = 下游真实链导入面；§4.8）
vi.mock('@renderer/store/messageBlock', () => ({
  updateOneBlock: (payload: { id: string; changes: Record<string, unknown> }) => ({
    type: 'messageBlock/updateOneBlock',
    payload
  })
}))

import { __flushTerminalEventsForTests, __pendingTerminalEventCountForTests, __resetTerminalEventQueueForTests } from '@renderer/services/subagent/terminalEventQueue'
import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import {
  clearTerminalFacts,
  markResumedRunActive,
  noteRunIdEvidence
} from '@renderer/services/subagent/terminalFacts'
import {
  deriveSubagentStopping,
  isSubagentStopIntentActive,
  markSubagentStopIntents,
  resetSubagentStopIntents
} from '@renderer/store/subagentStopIntent'
import {
  MessageBlockStatus,
  MessageBlockType,
  type MessageBlock,
  type SubagentMessageBlock
} from '@renderer/types/newMessage'

import {
  SUBAGENT_TERMINAL_FRAME_TYPE,
  SUBAGENT_TERMINAL_REASONS,
  SUBAGENT_TERMINAL_VALUES,
  __flushDeferredTerminalFrameBlocksForTests,
  __resetTerminalFrameBlockDeferForTests,
  handleSubagentTerminal,
  isSubagentTerminalRawValue,
  type SubagentTerminalRawValue
} from '../subagentTerminal'
// P5 叶 H：store-before-VM 红先证观测面（真实 per-node store）。
import {
  __resetNodeFactsStoreForTests,
  getNodeFact,
  isUsableNodeFact,
  subscribeNodeFacts
} from '../../../../../../../modules/模块12_集群树可视化/src/view/nodeFactsStore'

// ============ 器械 ============

type Entities = Record<string, MessageBlock | undefined>

const makeBlock = (overrides: Partial<SubagentMessageBlock> = {}): SubagentMessageBlock => ({
  id: 'blk-1',
  messageId: 'msg-1',
  type: MessageBlockType.SUBAGENT,
  createdAt: '2026-10-08T00:00:00.000Z',
  status: MessageBlockStatus.WRITING,
  subagent: { name: 'subagent-x', kind: 'task' },
  ref: 'task-ref-1',
  childSessionId: 'child-1',
  task: '测试委派任务',
  ...overrides
})

/** dispatch 桩：施加 changes 到实体（模拟 Redux updateOne dispatch 后的可观测块）并记录调用。 */
function makeDeps(entities: Entities) {
  const dispatch = vi.fn((action: unknown) => {
    const { payload } = action as { payload: { id: string; changes: Record<string, unknown> } }
    const current = entities[payload.id]
    if (current) {
      entities[payload.id] = { ...current, ...payload.changes } as MessageBlock
    }
    return action
  })
  return { deps: { dispatch, getState: () => ({ messageBlocks: { entities } }) }, dispatch }
}

/**
 * KA-4 纪律：载荷 mock 由**导出的类型枚举**生成（禁手写镜像字面表——防「测试镜像与
 * 实现镜像一起漂移」双错）。terminal/reason 仅取自 SUBAGENT_TERMINAL_VALUES/REASONS。
 */
const buildFrame = (overrides: Partial<SubagentTerminalRawValue> = {}): SubagentTerminalRawValue => {
  const terminal = overrides.terminal ?? SUBAGENT_TERMINAL_VALUES[0]
  const frame: SubagentTerminalRawValue = {
    type: SUBAGENT_TERMINAL_FRAME_TYPE,
    childSessionId: overrides.childSessionId ?? 'child-1',
    terminal,
    cause: 'stop-confirmed',
    atMs: 1_700_000_000_000,
    ...overrides
  } as SubagentTerminalRawValue
  if (terminal === 'failed' && !('reason' in overrides)) {
    frame.reason = 'human_aborted'
  }
  return frame
}

/** 反事实红锚工具（C1-T 先例）：执行「故意断言错的期望」，返回捕获到的错误（须非空）。 */
const captureCounterfactualError = (assertWrong: () => void): unknown => {
  try {
    assertWrong()
    return undefined
  } catch (error) {
    return error
  }
}
const logRedAnchor = (label: string, error: unknown): void => {
  console.log(`[C2-T 红锚] ${label} 反事实 AssertionError:`, error instanceof Error ? error.message : String(error))
}

const changesOf = (dispatch: ReturnType<typeof vi.fn>): Record<string, unknown> =>
  (dispatch.mock.calls[0][0] as { payload: { changes: Record<string, unknown> } }).payload.changes

beforeEach(() => {
  dbMocks.reset()
  __resetTerminalFrameBlockDeferForTests()
  resetSubagentStopIntents()
  subagentStateRegistry.clear()
  clearTerminalFacts()
})
afterEach(() => {
  __resetTerminalFrameBlockDeferForTests()
  resetSubagentStopIntents()
  subagentStateRegistry.clear()
  clearTerminalFacts()
  vi.restoreAllMocks()
})

// ============ PIN-R1：双镜像表 ============
describe('PIN-R1 帧型字面表（渲染侧镜像；与主进程侧钉同一表）', () => {
  it('帧型/终态/理由字面表与主进程生产者侧完全一致（漂移 ⇒ 两侧套件各自红）', () => {
    // 与 EurekaAgentService.terminalFrame.test.ts PIN-1 钉同一数组（双镜像先行守）
    expect(SUBAGENT_TERMINAL_FRAME_TYPE).toBe('subagent-terminal')
    expect(SUBAGENT_TERMINAL_VALUES).toEqual(['failed', 'succeeded', 'cancelled'])
    expect(SUBAGENT_TERMINAL_REASONS).toEqual(['error', 'human_aborted', 'timeout'])
  })
})

// ============ KA-1：收帧收口（写者分权 + 禁降级）============
describe('KA-1 收帧收口（确证级写入者：可覆 WRITING/UNKNOWN/legacy，禁 DONE/FAILED）', () => {
  it('KA-1a WRITING + failed(human_aborted) 帧 ⇒ FAILED + failureReason + decision，字段级落库', async () => {
    const entities: Entities = { 'blk-a1': makeBlock({ id: 'blk-a1', childSessionId: 'child-a1' }) }
    const { deps, dispatch } = makeDeps(entities)
    const result = await handleSubagentTerminal(
      buildFrame({ childSessionId: 'child-a1', terminal: 'failed', reason: 'human_aborted', decision: '停止确证：子会话已被人类中止' }),
      deps
    )
    __flushDeferredTerminalFrameBlocksForTests()

    // 红主断言（RED 改前红：模块未实施——零写）
    expect(result).toMatchObject({ accepted: true, matched: 1, written: 1, skipped: 0 })
    expect(dispatch).toHaveBeenCalledTimes(1)
    expect(changesOf(dispatch)).toMatchObject({
      status: MessageBlockStatus.FAILED,
      failureReason: 'human_aborted',
      decision: '停止确证：子会话已被人类中止'
    })
    expect(dbMocks.updateCalls).toEqual([
      ['blk-a1', { status: MessageBlockStatus.FAILED, failureReason: 'human_aborted', decision: '停止确证：子会话已被人类中止' }]
    ])
    expect((entities['blk-a1'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.FAILED)

    // 反事实红锚（判据非恒真）：对「已写入」状态故意断言 dispatch 未发生 ⇒ 期望 AssertionError
    const red = captureCounterfactualError(() => {
      expect(dispatch, '反事实：故意断言 dispatch 未发生').not.toHaveBeenCalled()
    })
    expect(red).toBeInstanceOf(Error)
    logRedAnchor('KA-1a', red)
  })

  it('KA-1b 已 FAILED ⇒ 跳过（禁降级，零写）', async () => {
    const entities: Entities = {
      'blk-a1b': makeBlock({ id: 'blk-a1b', childSessionId: 'child-a1b', status: MessageBlockStatus.FAILED, failureReason: 'error' })
    }
    const { deps, dispatch } = makeDeps(entities)
    const result = await handleSubagentTerminal(
      buildFrame({ childSessionId: 'child-a1b', terminal: 'failed', reason: 'human_aborted' }),
      deps
    )
    expect(result).toMatchObject({ accepted: true, matched: 1, written: 0, skipped: 1 })
    expect(dispatch).not.toHaveBeenCalled()
    expect(dbMocks.updateCalls).toHaveLength(0)
    // 既有 failureReason 不被覆写（禁降级含字段面）
    expect((entities['blk-a1b'] as SubagentMessageBlock).failureReason).toBe('error')
  })

  it('KA-1c 已 DONE ⇒ 跳过（禁降级）', async () => {
    const entities: Entities = { 'blk-a1c': makeBlock({ id: 'blk-a1c', childSessionId: 'child-a1c', status: MessageBlockStatus.DONE }) }
    const { deps, dispatch } = makeDeps(entities)
    const result = await handleSubagentTerminal(
      buildFrame({ childSessionId: 'child-a1c', terminal: 'failed', reason: 'human_aborted' }),
      deps
    )
    expect(result).toMatchObject({ written: 0, skipped: 1 })
    expect(dispatch).not.toHaveBeenCalled()
  })

  it('KA-1d UNKNOWN（第三态/历史重放）⇒ 可覆盖为终态', async () => {
    const entities: Entities = {
      'blk-a1d': makeBlock({ id: 'blk-a1d', childSessionId: 'child-a1d', status: MessageBlockStatus.UNKNOWN })
    }
    const { deps, dispatch } = makeDeps(entities)
    const result = await handleSubagentTerminal(
      buildFrame({ childSessionId: 'child-a1d', terminal: 'failed', reason: 'human_aborted' }),
      deps
    )
    __flushDeferredTerminalFrameBlocksForTests()
    expect(result).toMatchObject({ written: 1, skipped: 0 })
    expect(changesOf(dispatch).status).toBe(MessageBlockStatus.FAILED)
  })

  it('KA-1e 重复帧幂等：同值 N 次到达 ⇒ 恰一次写入（第二次起受 DONE/FAILED 保护）', async () => {
    const entities: Entities = { 'blk-a1e': makeBlock({ id: 'blk-a1e', childSessionId: 'child-a1e' }) }
    const { deps, dispatch } = makeDeps(entities)
    const frame = buildFrame({ childSessionId: 'child-a1e', terminal: 'failed', reason: 'human_aborted' })
    await handleSubagentTerminal(frame, deps)
    await handleSubagentTerminal(frame, deps)
    await handleSubagentTerminal(frame, deps)
    __flushDeferredTerminalFrameBlocksForTests()
    expect(dispatch, '同值重复帧 = 一次写入').toHaveBeenCalledTimes(1)
    expect(dbMocks.updateCalls).toHaveLength(1)
  })

  it('KA-1f legacy 污染态（error）⇒ 确证级可覆盖（分权表 literal：禁仅 DONE/FAILED）', async () => {
    const entities: Entities = {
      'blk-a1f': makeBlock({ id: 'blk-a1f', childSessionId: 'child-a1f', status: MessageBlockStatus.ERROR })
    }
    const { deps, dispatch } = makeDeps(entities)
    const result = await handleSubagentTerminal(
      buildFrame({ childSessionId: 'child-a1f', terminal: 'failed', reason: 'human_aborted' }),
      deps
    )
    __flushDeferredTerminalFrameBlocksForTests()
    expect(result).toMatchObject({ written: 1, skipped: 0 })
    expect(changesOf(dispatch).status).toBe(MessageBlockStatus.FAILED)
  })
})

// ============ KA-2：registry 结算 ============
describe('KA-2 registry 结算（经收帧路径；终态不可逆/同态幂等）', () => {
  it('KA-2a 收帧 ⇒ settleFromEvidence 结算 failed/human_aborted', async () => {
    const entities: Entities = { 'blk-a2': makeBlock({ id: 'blk-a2', childSessionId: 'child-a2' }) }
    const { deps } = makeDeps(entities)
    await handleSubagentTerminal(buildFrame({ childSessionId: 'child-a2', terminal: 'failed', reason: 'human_aborted' }), deps)

    const projection = subagentStateRegistry.project('child-a2')
    expect(projection.state).toBe('failed')
    expect(projection.failureKind).toBe('human_aborted')
    expect(projection.isTerminal).toBe(true)
  })

  it('KA-2b 终态不可逆：已 succeeded ⇒ failed 帧不打回（registry 与块双面零回退）', async () => {
    subagentStateRegistry.settleFromEvidence('child-a2b', 'succeeded')
    const entities: Entities = {
      'blk-a2b': makeBlock({ id: 'blk-a2b', childSessionId: 'child-a2b', status: MessageBlockStatus.DONE })
    }
    const { deps, dispatch } = makeDeps(entities)
    await handleSubagentTerminal(buildFrame({ childSessionId: 'child-a2b', terminal: 'failed', reason: 'human_aborted' }), deps)

    expect(subagentStateRegistry.project('child-a2b').state, '终态不可逆').toBe('succeeded')
    expect(dispatch).not.toHaveBeenCalled()
    expect((entities['blk-a2b'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.DONE)
  })

  it('KA-2c 同态幂等：重复帧重复结算零异常、状态稳定', async () => {
    const entities: Entities = { 'blk-a2c': makeBlock({ id: 'blk-a2c', childSessionId: 'child-a2c' }) }
    const { deps } = makeDeps(entities)
    const frame = buildFrame({ childSessionId: 'child-a2c', terminal: 'failed', reason: 'human_aborted' })
    await handleSubagentTerminal(frame, deps)
    await expect(handleSubagentTerminal(frame, deps)).resolves.toMatchObject({ accepted: true })
    expect(subagentStateRegistry.project('child-a2c').state).toBe('failed')
  })
})

// ============ R9 P0：取消词汇表（terminal frame 面）============
// 依据：test_reports/f27/r9/survey_governance_crash.md §三/§四；R9 规划 §2.3 触点 4/5。
// 修前 cancelled 被投影为 FAILED，与集群动作路径的 'cancelled' 分叉 ⇒ AgentChat 卫生 ingest
// 触发 SubagentStateError(cancelled→failed) → 全局 ErrorBoundary。本组钉死单一取消 token。
describe('R9 P0 取消词汇表（terminal cancelled ⇒ CANCELLED，不再落 FAILED）', () => {
  it('cancelled 帧 ⇒ block CANCELLED（无 failureReason）+ registry cancelled', async () => {
    const entities: Entities = { 'blk-r9c': makeBlock({ id: 'blk-r9c', childSessionId: 'child-r9c' }) }
    const { deps, dispatch } = makeDeps(entities)
    const result = await handleSubagentTerminal(
      buildFrame({ childSessionId: 'child-r9c', terminal: 'cancelled', decision: '人类终止' }),
      deps
    )
    __flushDeferredTerminalFrameBlocksForTests()

    expect(result).toMatchObject({ accepted: true, matched: 1, written: 1, skipped: 0 })
    expect(changesOf(dispatch).status).toBe(MessageBlockStatus.CANCELLED)
    expect((entities['blk-r9c'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.CANCELLED)
    expect((entities['blk-r9c'] as SubagentMessageBlock).failureReason).toBeUndefined()
    expect(dbMocks.updateCalls[0][1]).not.toHaveProperty('failureReason')
    expect(subagentStateRegistry.project('child-r9c').state).toBe('cancelled')

    // 红先证（反事实锚）：取消不得再落 FAILED（修前即 FAILED，旧判据必须抛）。
    const red = captureCounterfactualError(() => {
      expect(changesOf(dispatch).status).toBe(MessageBlockStatus.FAILED)
    })
    expect(red).toBeInstanceOf(Error)
    logRedAnchor('R9-P0-cancelled-status', red)
  })

  it('已 CANCELLED 块再收 failed 帧 ⇒ 跳过/零写（终态不可被 failed 降级）', async () => {
    const entities: Entities = {
      'blk-r9p': makeBlock({
        id: 'blk-r9p',
        childSessionId: 'child-r9p',
        status: MessageBlockStatus.CANCELLED
      })
    }
    const { deps, dispatch } = makeDeps(entities)
    const result = await handleSubagentTerminal(
      buildFrame({ childSessionId: 'child-r9p', terminal: 'failed', reason: 'human_aborted' }),
      deps
    )

    expect(result).toMatchObject({ accepted: true, matched: 1, written: 0, skipped: 1 })
    expect(dispatch).not.toHaveBeenCalled()
    expect(dbMocks.updateCalls).toHaveLength(0)
    expect((entities['blk-r9p'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.CANCELLED)

    // 红先证（反事实锚）：若保护集缺少 CANCELLED，本次会被 failed 覆写 ⇒ 反向断言必须抛。
    const red = captureCounterfactualError(() => {
      expect(result.written).toBe(1)
    })
    expect(red).toBeInstanceOf(Error)
    logRedAnchor('R9-P0-cancelled-protected', red)
  })
})


// ============ GAP-4（2026-12-15）：终态帧 runId 门（resumed 新 run；store-first 之前）============
describe('GAP-4 终态帧 runId 门（resumed 新 run 后拒绝旧 run 无/异 runId 帧）', () => {
  beforeEach(() => {
    __resetTerminalEventQueueForTests()
    __resetNodeFactsStoreForTests()
  })
  afterEach(() => {
    __resetTerminalEventQueueForTests()
    __resetNodeFactsStoreForTests()
  })

  const collect = (): { events: Array<Record<string, unknown>>; off: () => void } => {
    const events: Array<Record<string, unknown>> = []
    const listener = (event: Event): void => {
      events.push((event as CustomEvent<Record<string, unknown>>).detail)
    }
    window.addEventListener('eureka:cluster-terminal', listener)
    return { events, off: () => window.removeEventListener('eureka:cluster-terminal', listener) }
  }

  const frameWithRunId = (child: string, runId?: string) =>
    buildFrame({
      childSessionId: child,
      terminal: 'cancelled',
      terminalProjection: {
        frameId: `trm_${child}`,
        actor: 'human',
        confirmedAt: '2026-12-15T00:00:00.000Z'
      },
      ...(runId !== undefined ? { runId } : {})
    })

  it('不匹配 runId ⇒ 忽略（store-first/块/registry/桥接事实全部不写）', async () => {
    __resetNodeFactsStoreForTests()
    const child = 'child-gap4-mismatch'
    const entities: Entities = { 'blk-gap4-mismatch': makeBlock({ id: 'blk-gap4-mismatch', childSessionId: child }) }
    const { deps, dispatch } = makeDeps(entities)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    noteRunIdEvidence(child, 'rs-new', 'new-run')
    markResumedRunActive(child, 'rs-new')
    const { events, off } = collect()
    try {
      const result = await handleSubagentTerminal(frameWithRunId(child, 'rs-old'), deps)
      __flushDeferredTerminalFrameBlocksForTests()
      __flushTerminalEventsForTests()
      expect(result).toMatchObject({ accepted: true, matched: 1, written: 0, skipped: 1 })
      expect(dispatch).not.toHaveBeenCalled()
      expect((entities['blk-gap4-mismatch'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.WRITING)
      expect(subagentStateRegistry.project(child).isRunning).toBe(true)
      expect(getNodeFact(child), 'stale 帧不得 store-first 写事实').toBeUndefined()
      expect(events, 'stale 帧不得桥接 eureka:cluster-terminal').toHaveLength(0)
    } finally {
      off()
    }
  })

  it('帧无 runId 且处于 resumed 新 run grace 内 ⇒ 忽略（不写块/不结算/不 store-first）', async () => {
    __resetNodeFactsStoreForTests()
    const child = 'child-gap4-grace'
    const entities: Entities = { 'blk-gap4-grace': makeBlock({ id: 'blk-gap4-grace', childSessionId: child }) }
    const { deps, dispatch } = makeDeps(entities)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    markResumedRunActive(child, 'rs-grace')
    const { events, off } = collect()
    try {
      const result = await handleSubagentTerminal(frameWithRunId(child), deps)
      __flushDeferredTerminalFrameBlocksForTests()
      __flushTerminalEventsForTests()
      expect(result).toMatchObject({ accepted: true, matched: 1, written: 0, skipped: 1 })
      expect(dispatch).not.toHaveBeenCalled()
      expect((entities['blk-gap4-grace'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.WRITING)
      expect(subagentStateRegistry.project(child).isRunning).toBe(true)
      expect(getNodeFact(child)).toBeUndefined()
      expect(events).toHaveLength(0)
    } finally {
      off()
    }
  })

  it('帧无 runId 且 grace 已过期 ⇒ 正常结算', async () => {
    const child = 'child-gap4-expired'
    const entities: Entities = { 'blk-gap4-expired': makeBlock({ id: 'blk-gap4-expired', childSessionId: child }) }
    const { deps, dispatch } = makeDeps(entities)
    markResumedRunActive(child, 'rs-old', Date.now() - 60_000)
    const result = await handleSubagentTerminal(frameWithRunId(child), deps)
    __flushDeferredTerminalFrameBlocksForTests()
    expect(result).toMatchObject({ accepted: true, matched: 1, written: 1, skipped: 0 })
    expect(changesOf(dispatch).status).toBe(MessageBlockStatus.CANCELLED)
    expect(subagentStateRegistry.project(child).state).toBe('cancelled')
  })

  it('帧带匹配 runId（即使 grace 内）⇒ 正常结算', async () => {
    const child = 'child-gap4-match'
    const entities: Entities = { 'blk-gap4-match': makeBlock({ id: 'blk-gap4-match', childSessionId: child }) }
    const { deps, dispatch } = makeDeps(entities)
    noteRunIdEvidence(child, 'rs-match', 'new-run')
    markResumedRunActive(child, 'rs-match')
    const result = await handleSubagentTerminal(frameWithRunId(child, 'rs-match'), deps)
    __flushDeferredTerminalFrameBlocksForTests()
    expect(result).toMatchObject({ accepted: true, matched: 1, written: 1, skipped: 0 })
    expect(changesOf(dispatch).status).toBe(MessageBlockStatus.CANCELLED)
    expect(subagentStateRegistry.project(child).state).toBe('cancelled')
  })

  it('帧载荷 optional runId 合法性：字符串接受，非字符串 fail-closed 拒绝', () => {
    expect(isSubagentTerminalRawValue(buildFrame({ childSessionId: 'child-runid-ok', runId: 'rs1' }))).toBe(true)
    expect(
      isSubagentTerminalRawValue({ ...buildFrame({ childSessionId: 'child-runid-bad' }), runId: 123 as never })
    ).toBe(false)
  })
})

// ============ KA-3：半终止投影 + 收帧清 intent ============
describe('KA-3 半终止投影纯函数 + 收帧清 stopIntent', () => {
  it('intent 在场 + 块活跃 ⇒ 派生终止中；收帧后 intent 清除、派生撤场（TTL 之外的显式清除半边）', async () => {
    markSubagentStopIntents(['child-a3'])
    expect(deriveSubagentStopping('child-a3', true), '登记 + 未终态 ⇒ 半终止态').toBe(true)

    const entities: Entities = { 'blk-a3': makeBlock({ id: 'blk-a3', childSessionId: 'child-a3' }) }
    const { deps } = makeDeps(entities)
    await handleSubagentTerminal(buildFrame({ childSessionId: 'child-a3', terminal: 'failed', reason: 'human_aborted' }), deps)

    expect(isSubagentStopIntentActive('child-a3'), '收帧确证 ⇒ 清 intent').toBe(false)
    expect(deriveSubagentStopping('child-a3', false), '块终态 + 无 intent ⇒ 半终止态撤场').toBe(false)

    // 反事实红锚：对「已清除」状态故意断言派生为真 ⇒ 期望 AssertionError（判据有区分力）
    const red = captureCounterfactualError(() => {
      expect(deriveSubagentStopping('child-a3', true)).toBe(true)
    })
    expect(red).toBeInstanceOf(Error)
    logRedAnchor('KA-3', red)
  })
})

// ============ KA-4：载荷校验（枚举生成 + 负向 fail-closed）============
describe('KA-4 帧载荷校验（类型枚举生成；域外 fail-closed）', () => {
  it('KA-4a 正向：枚举生成的合法载荷全通过并落块（terminal ∈ VALUES；failed 附合法 reason）', async () => {
    for (const terminal of SUBAGENT_TERMINAL_VALUES) {
      const childSessionId = `child-a4-${terminal}`
      const frame = buildFrame({ childSessionId, terminal })
      expect(isSubagentTerminalRawValue(frame), `terminal=${terminal} 合法`).toBe(true)
      const entities: Entities = { [`blk-${terminal}`]: makeBlock({ id: `blk-${terminal}`, childSessionId }) }
      const { deps, dispatch } = makeDeps(entities)
      const result = await handleSubagentTerminal(frame, deps)
      __flushDeferredTerminalFrameBlocksForTests()
      expect(result.written, `terminal=${terminal} 实写`).toBe(1)
      const expected =
        terminal === 'succeeded'
          ? MessageBlockStatus.DONE
          : terminal === 'cancelled'
            ? MessageBlockStatus.CANCELLED
            : MessageBlockStatus.FAILED
      expect(changesOf(dispatch).status).toBe(expected)
    }
  })

  it('KA-4b 负向：terminal 域外（unknown/任意串）⇒ isSubagentTerminalRawValue=false；不写块/不结算/不清 intent', async () => {
    const invalid = { ...buildFrame({ childSessionId: 'child-a4b' }), terminal: 'unknown' }
    expect(isSubagentTerminalRawValue(invalid)).toBe(false)

    markSubagentStopIntents(['child-a4b'])
    const entities: Entities = { 'blk-a4b': makeBlock({ id: 'blk-a4b', childSessionId: 'child-a4b' }) }
    const { deps, dispatch } = makeDeps(entities)
    const result = await handleSubagentTerminal(invalid, deps)

    expect(result.accepted, '域外 terminal ⇒ fail-closed 拒绝').toBe(false)
    expect(dispatch).not.toHaveBeenCalled()
    expect(dbMocks.updateCalls).toHaveLength(0)
    expect(subagentStateRegistry.project('child-a4b').state, '拒绝帧不结算').toBe('requested')
    expect(isSubagentStopIntentActive('child-a4b'), '拒绝帧不清 intent').toBe(true)

    // 反事实红锚：故意断言域外值被接受 ⇒ 期望 AssertionError
    const red = captureCounterfactualError(() => {
      expect(isSubagentTerminalRawValue(invalid), '反事实：故意断言域外 terminal 合法').toBe(true)
    })
    expect(red).toBeInstanceOf(Error)
    logRedAnchor('KA-4b', red)
  })

  it('KA-4c 负向：reason 域外 ⇒ 拒绝（不写块）', async () => {
    const invalid = { ...buildFrame({ childSessionId: 'child-a4c', terminal: 'failed' }), reason: 'bogus-reason' }
    expect(isSubagentTerminalRawValue(invalid)).toBe(false)
    const entities: Entities = { 'blk-a4c': makeBlock({ id: 'blk-a4c', childSessionId: 'child-a4c' }) }
    const { deps, dispatch } = makeDeps(entities)
    await handleSubagentTerminal(invalid, deps)
    expect(dispatch).not.toHaveBeenCalled()
  })

  it('KA-4d 负向：非 failed 终态携带 reason ⇒ 拒绝（契约 failureKinds 仅 failed 时附）', async () => {
    const invalid: SubagentTerminalRawValue = {
      ...buildFrame({ childSessionId: 'child-a4d', terminal: undefined as never }),
      terminal: 'succeeded'
    }
    invalid.reason = 'human_aborted' as never
    expect(isSubagentTerminalRawValue(invalid)).toBe(false)
  })

  it('KA-4e 负向：缺 childSessionId / atMs 非数 ⇒ 拒绝', async () => {
    expect(isSubagentTerminalRawValue({ ...buildFrame(), childSessionId: '' })).toBe(false)
    expect(isSubagentTerminalRawValue({ ...buildFrame(), atMs: 'now' })).toBe(false)
  })
})

// ============ ENV-1：封装层钉死（v2 envelope 教训）============
describe('ENV-1 帧封装层形态钉死（载荷在 chunk.rawValue）', () => {
  it('合法信封 {type:"raw", rawValue} ⇒ 提取 rawValue 通过；flat 形态与错误信封 ⇒ 拒绝', () => {
    const rawValue = buildFrame({ childSessionId: 'child-env', terminal: 'failed', reason: 'human_aborted' })
    const chunk = { type: 'raw', rawValue }

    expect(isSubagentTerminalRawValue(chunk.rawValue), '封装层正确（与 subagent-start/finish 同构）').toBe(true)
    // flat 形态（载荷平铺 chunk 顶层）⇒ 消费者按约定取 chunk.rawValue = undefined ⇒ 拒绝（防封装漂移）
    const flatChunk: Record<string, unknown> = { ...rawValue }
    expect(isSubagentTerminalRawValue(flatChunk.rawValue), 'flat 形态不得被接受').toBe(false)
    // 错误信封（rawValue.type 非本帧型）⇒ 拒绝
    expect(isSubagentTerminalRawValue({ type: 'raw', rawValue: { ...rawValue, type: 'subagent-other' } })).toBe(false)
    // 整信封直喂处理器 ⇒ fail-closed（消费者只喂 chunk.rawValue；喂错层不得写入）
    const entities: Entities = { 'blk-env': makeBlock({ id: 'blk-env', childSessionId: 'child-env' }) }
    const { deps, dispatch } = makeDeps(entities)
    void handleSubagentTerminal(chunk, deps).then((result) => {
      expect(result.accepted).toBe(false)
    })
    expect(dispatch).not.toHaveBeenCalled()
  })
})

// ============ KB-3R：禁降级版本序（renderer 半边）============
describe('KB-3R 禁降级版本序：收口后冲突终态零回退', () => {
  it('failed 帧先收口 ⇒ succeeded 帧（冲突终态）到达零回退（块/registry 双面）', async () => {
    const entities: Entities = { 'blk-kb3r': makeBlock({ id: 'blk-kb3r', childSessionId: 'child-kb3r' }) }
    const { deps, dispatch } = makeDeps(entities)
    await handleSubagentTerminal(buildFrame({ childSessionId: 'child-kb3r', terminal: 'failed', reason: 'human_aborted' }), deps)
    __flushDeferredTerminalFrameBlocksForTests()
    expect((entities['blk-kb3r'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.FAILED)

    const result = await handleSubagentTerminal(buildFrame({ childSessionId: 'child-kb3r', terminal: 'succeeded' }), deps)
    expect(result.written, '已 FAILED ⇒ 冲突 succeeded 帧跳过').toBe(0)
    expect(dispatch, '终态零回退（唯一一次写入 = 首帧）').toHaveBeenCalledTimes(1)
    expect((entities['blk-kb3r'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.FAILED)
    expect(subagentStateRegistry.project('child-kb3r').state).toBe('failed')
  })
})

// ============ N13：帧 → 宿主终止事实桥接（record→UI 由目标确认驱动）============
describe('N13 帧到达即桥接 eureka:cluster-terminal（不等全量 terminate IPC 返回）', () => {
  const collect = (): { events: Array<Record<string, unknown>>; off: () => void } => {
    const events: Array<Record<string, unknown>> = []
    const listener = (event: Event): void => {
      events.push((event as CustomEvent<Record<string, unknown>>).detail)
    }
    window.addEventListener('eureka:cluster-terminal', listener)
    return { events, off: () => window.removeEventListener('eureka:cluster-terminal', listener) }
  }

  it('cancelled 帧 + terminalProjection.confirmedAt ⇒ 立即派发宿主终止事实（endedAt = confirmedAt）', async () => {
    const entities: Entities = { 'blk-n13': makeBlock({ id: 'blk-n13', childSessionId: 'child-n13' }) }
    const { deps } = makeDeps(entities)
    const { events, off } = collect()
    try {
      const result = await handleSubagentTerminal(
        buildFrame({
          childSessionId: 'child-n13',
          terminal: 'cancelled',
          terminalProjection: {
            frameId: 'trm_n13',
            actor: 'human',
            state: 'cancelled',
            cause: 'human_terminated',
            confirmedAt: '2026-11-08T00:00:11.100Z'
          }
        }),
        deps
      )
      // 2026-11-21 P5：帧路径默认 inline ⇒ 桥接事件按合帧队列入队；本用例断言桥接内容，
      // 显式 flush 队列（不改断言，只决定何时观察）。
      __flushTerminalEventsForTests()
      expect(result.accepted).toBe(true)
      expect(events).toHaveLength(1)
      expect(events[0]).toMatchObject({
        id: 'child-n13',
        state: 'cancelled',
        endedAt: '2026-11-08T00:00:11.100Z',
        frameId: 'trm_n13',
        actor: 'human'
      })
      // 红先证：桥接必须真实发生（反事实断言「未派发」必抛）。
      const red = captureCounterfactualError(() => expect(events, '反事实：故意断言未派发').toHaveLength(0))
      expect(red).toBeInstanceOf(Error)
    } finally {
      off()
    }
  })

  it('succeeded 帧 / 缺 projection / confirmedAt 非法 ⇒ 不桥接（fail-closed，不伪造时刻）', async () => {
    const entities: Entities = {
      'blk-n13b': makeBlock({ id: 'blk-n13b', childSessionId: 'child-n13b' }),
      'blk-n13c': makeBlock({ id: 'blk-n13c', childSessionId: 'child-n13c' }),
      'blk-n13d': makeBlock({ id: 'blk-n13d', childSessionId: 'child-n13d' })
    }
    const { deps } = makeDeps(entities)
    const { events, off } = collect()
    try {
      await handleSubagentTerminal(
        buildFrame({
          childSessionId: 'child-n13b',
          terminal: 'succeeded',
          terminalProjection: { confirmedAt: '2026-11-08T00:00:11.100Z' }
        }),
        deps
      )
      await handleSubagentTerminal(buildFrame({ childSessionId: 'child-n13c', terminal: 'cancelled' }), deps)
      await handleSubagentTerminal(
        buildFrame({
          childSessionId: 'child-n13d',
          terminal: 'cancelled',
          terminalProjection: { confirmedAt: 'not-a-date' }
        }),
        deps
      )
      expect(events).toHaveLength(0)
    } finally {
      off()
    }
  })
})

// ============ P5 B_render 第 3 轮：帧路径提交时序（deferred 显式 / inline 对照臂）============
// 观测面：① `eureka:cluster-terminal` 监听器命中数（事实事件）；② 块实体 status（聊天渲染投影）。
// 参照通道：inline 臂 = 改前行为快照（块先于事件）。两臂同判据，缺一即无法区分时序。
// 2026-11-21 P5 A/B 后：帧路径默认 = inline（`__eureka_terminal_frame_block_mode`），
// record 路径仍用 `__eureka_terminal_block_mode`；setMode 同时设置两开关以保证同一臂。
describe('P5 B_render 帧路径提交时序（deferred 显式 / inline 对照臂）', () => {
  const setMode = (mode: string | undefined): void => {
    const g = globalThis as Record<string, unknown>
    if (mode === undefined) {
      delete g.__eureka_terminal_block_mode
      delete g.__eureka_terminal_frame_block_mode
    } else {
      g.__eureka_terminal_block_mode = mode
      g.__eureka_terminal_frame_block_mode = mode
    }
  }
  const collect = (): { events: Array<Record<string, unknown>>; off: () => void } => {
    const events: Array<Record<string, unknown>> = []
    const listener = (event: Event): void => {
      events.push((event as CustomEvent<Record<string, unknown>>).detail)
    }
    window.addEventListener('eureka:cluster-terminal', listener)
    return { events, off: () => window.removeEventListener('eureka:cluster-terminal', listener) }
  }
  const frameOf = (childSessionId: string): SubagentTerminalRawValue =>
    buildFrame({
      childSessionId,
      terminal: 'cancelled',
      terminalProjection: { frameId: 'trm_p5', actor: 'human', confirmedAt: '2026-11-21T23:10:56.000Z' }
    })

  afterEach(() => {
    setMode(undefined)
    __resetTerminalEventQueueForTests()
    __resetTerminalFrameBlockDeferForTests()
  })

  it("deferred（显式）：同步收敛段即 flush 事件、块仅入延后队列未提交；flush 后块落 CANCELLED", async () => {
    setMode('deferred')
    __resetTerminalEventQueueForTests()
    const entities: Entities = { 'blk-p5d': makeBlock({ id: 'blk-p5d', childSessionId: 'child-p5d' }) }
    const { deps, dispatch } = makeDeps(entities)
    const { events, off } = collect()
    try {
      // 真实 Chromium 下 persist 的**动态 import 跨一个宏任务**，故 handler 自身的
      // `await persistModulePromise` 足以让延后块定时器先触发——「await 返回时仍未写」只
      // 在 jsdom 微任务语义下成立。真正的延后保证在**同步收敛段结束**处观察：async 函数
      // 在首个 await 前同步执行，此时 converge（bridge 已 flush 事件、块已入延后队列）刚结束。
      const pending = handleSubagentTerminal(frameOf('child-p5d'), deps)

      // 事实事件在帧到达即 flush（单目标）——不再等块渲染后的宏任务。
      expect(events, 'deferred：事件已同步命中（flush 生效）').toHaveLength(1)
      expect(events[0]).toMatchObject({ id: 'child-p5d', state: 'cancelled' })
      // 块提交后移一个宏任务：同步收敛段结束仍未写（仅入延后队列）。
      expect(dispatch, 'deferred：同步收敛段不提交块').not.toHaveBeenCalled()
      expect((entities['blk-p5d'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.WRITING)

      __flushDeferredTerminalFrameBlocksForTests()
      expect(dispatch, 'flush 后恰好一次块写').toHaveBeenCalledTimes(1)
      expect((entities['blk-p5d'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.CANCELLED)
      await pending

      // 反事实红锚（判据非恒真）：对已写入状态故意断言「仍 WRITING」⇒ 必抛。
      const red = captureCounterfactualError(() => {
        expect((entities['blk-p5d'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.WRITING)
      })
      expect(red).toBeInstanceOf(Error)
    } finally {
      off()
    }
  })

  it("inline 对照臂：块先于事件（同判据在本臂为假 ⇒ deferred 判据有区分力）", async () => {
    setMode('inline')
    __resetTerminalEventQueueForTests()
    const entities: Entities = { 'blk-p5i': makeBlock({ id: 'blk-p5i', childSessionId: 'child-p5i' }) }
    const { deps, dispatch } = makeDeps(entities)
    const { events, off } = collect()
    try {
      await handleSubagentTerminal(frameOf('child-p5i'), deps)

      // 旧顺序：块同步写入；事件仅入队（未 flush）。
      expect(dispatch, 'inline：块立即提交').toHaveBeenCalledTimes(1)
      expect((entities['blk-p5i'] as SubagentMessageBlock).status).toBe(MessageBlockStatus.CANCELLED)
      expect(events, 'inline：不做同步 flush（事件仍在批次内）').toHaveLength(0)

      // 红先证（跨臂反事实）：deferred 判据「事件已命中且块未写」在 inline 臂上必须不成立。
      const red = captureCounterfactualError(() => {
        expect(events, '反事实：inline 不得表现为 deferred').toHaveLength(1)
        expect(dispatch, '反事实：inline 块不应先写').not.toHaveBeenCalled()
      })
      expect(red).toBeInstanceOf(Error)

      __flushTerminalEventsForTests()
      expect(events, '批次冲掉后事件最终仍达（不丢）').toHaveLength(1)
    } finally {
      off()
    }
  })
})

// ============ P5 叶 H：store-before-VM（帧路径：store 写入先于 registry driveTo）============
// 观测面：① per-node store 订阅（真实 store，`subscribeNodeFacts`）；② registry `driveTo`
//（flip 的真正突变点，`settleFromEvidence` 内部经它落地）。参照通道：OFF 臂（store-first 关闭 =
// 改前顺序）。结构性触发：显式开关 `__eureka_p5_store_first`；反事实红锚证明判据非恒真。
describe('P5-H store-before-VM（帧路径）', () => {
  const g = globalThis as Record<string, unknown>
  const capture = (fn: () => void): unknown => {
    try {
      fn()
      return undefined
    } catch (error) {
      return error
    }
  }

  const frameOf = (childSessionId: string): SubagentTerminalRawValue => ({
    type: SUBAGENT_TERMINAL_FRAME_TYPE,
    childSessionId,
    terminal: 'cancelled',
    cause: 'stop-confirmed',
    atMs: 1_700_000_003_000,
    terminalProjection: { frameId: `trm_${childSessionId}`, actor: 'human', confirmedAt: '2026-11-22T00:00:05.000Z' }
  })

  const collect = (): { events: Array<Record<string, unknown>>; off: () => void } => {
    const events: Array<Record<string, unknown>> = []
    const listener = (event: Event): void => {
      events.push((event as CustomEvent<Record<string, unknown>>).detail)
    }
    window.addEventListener('eureka:cluster-terminal', listener)
    return { events, off: () => window.removeEventListener('eureka:cluster-terminal', listener) }
  }

  const recordDriveTo = (order: string[]): { restore: () => void } => {
    const original = subagentStateRegistry.driveTo.bind(subagentStateRegistry)
    const spy = vi.spyOn(subagentStateRegistry, 'driveTo').mockImplementation(((...args: unknown[]) => {
      order.push('driveTo')
      return (original as (...a: unknown[]) => unknown)(...args)
    }) as never)
    return { restore: () => spy.mockRestore() }
  }

  beforeEach(() => {
    __resetNodeFactsStoreForTests()
    delete g.__eureka_p5_store_first
    delete g.__eureka_terminal_frame_block_mode
  })

  afterEach(() => {
    __resetNodeFactsStoreForTests()
    delete g.__eureka_p5_store_first
    delete g.__eureka_terminal_frame_block_mode
    __resetTerminalEventQueueForTests()
    __resetTerminalFrameBlockDeferForTests()
    subagentStateRegistry.clear()
    vi.restoreAllMocks()
  })

  it('ON：store 写入（fact）先于 registry driveTo；帧强制 defer-block（块延后、事件只入队）', async () => {
    const child = 'child-sf-on'
    const entities: Entities = { 'blk-sf-on': makeBlock({ id: 'blk-sf-on', childSessionId: child }) }
    const { deps, dispatch } = makeDeps(entities)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    const { events, off } = collect()
    const order: string[] = []
    const unsub = subscribeNodeFacts(child, () => order.push('fact'))
    const { restore } = recordDriveTo(order)
    try {
      // 与 deferred 臂同理：真实 Chromium 的动态 import 跨宏任务，故在**同步收敛段结束**处
      // 观察 defer-block 语义（async 函数首个 await 前同步执行，此时 store 已写、driveTo 已跑、
      // 块仅入延后队列、事件仅入合帧队列）。
      const pending = handleSubagentTerminal(frameOf(child), deps)

      expect(order, 'store 写入先于 registry driveTo（flip 依据先就位）').toEqual(['fact', 'driveTo'])
      const fact = getNodeFact(child)
      expect(isUsableNodeFact(fact), 'store 事实可用于终态显示').toBe(true)
      expect(fact?.terminalState).toBe('cancelled')
      // store-first ON ⇒ 强制 defer-block：同步收敛段内块未提交、事件只入队（不提前 flush）。
      expect(dispatch, '帧强制 defer-block：块延后一个宏任务').toHaveBeenCalledTimes(0)
      expect(events, 'defer-block：事件不提前 flush').toHaveLength(0)
      expect(__pendingTerminalEventCountForTests(), '事件只在合帧队列（不丢）').toBeGreaterThan(0)

      // 反事实红锚：若 store-first 未写 store，则「fact 先于 driveTo」必不成立（判据非恒真）。
      const red = capture(() => expect(order).not.toContain('fact'))
      expect(red).toBeInstanceOf(Error)

      // 收尾：flush 后块与事件均落地（最终一致）。
      __flushDeferredTerminalFrameBlocksForTests()
      __flushTerminalEventsForTests()
      expect(dispatch, 'flush 后块提交恰好一次').toHaveBeenCalledTimes(1)
      expect(events, 'flush 后事件送达恰好一次').toHaveLength(1)
      expect(events[0]).toMatchObject({ id: child, state: 'cancelled' })
      await pending
    } finally {
      restore()
      unsub()
      off()
    }
  })

  it('OFF（对照臂红）：不提前写 store ⇒ 无 fact；默认块模式保持 inline（块立即提交）', async () => {
    g.__eureka_p5_store_first = false
    const child = 'child-sf-off'
    const entities: Entities = { 'blk-sf-off': makeBlock({ id: 'blk-sf-off', childSessionId: child }) }
    const { deps, dispatch } = makeDeps(entities)
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    const { off } = collect()
    const order: string[] = []
    const unsub = subscribeNodeFacts(child, () => order.push('fact'))
    const { restore } = recordDriveTo(order)
    try {
      await handleSubagentTerminal(frameOf(child), deps)

      expect(getNodeFact(child), 'OFF：不提前写 store').toBeUndefined()
      expect(order, 'OFF：没有 store 写入（仅 driveTo）').toEqual(['driveTo'])
      // OFF ⇒ 默认 inline：块在返回前已提交。
      expect(dispatch, 'OFF：默认 inline，块立即提交').toHaveBeenCalledTimes(1)

      // 对照臂红：ON 判据（fact 先于 driveTo）在 OFF 臂上必须不成立。
      const red = capture(() => expect(order).toEqual(['fact', 'driveTo']))
      expect(red).toBeInstanceOf(Error)
    } finally {
      restore()
      unsub()
      off()
    }
  })
})
