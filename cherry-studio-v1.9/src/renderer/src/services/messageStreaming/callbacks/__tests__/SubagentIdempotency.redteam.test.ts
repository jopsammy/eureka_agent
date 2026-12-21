/**
 * 红队验证（2026-12-15）：渲染层 subagentCallbacks 帧级幂等 / 乱序 / 竞态 / 伪造。
 * 对应剧本 R-A05/A06/A07/A09/A10、R-E02/E03/E09/E10/E11、R-F02/F03/F07/F08（渲染回调面）。
 * 纪律：只读生产代码；本文件仅新增测试；GAP 失败用例保留。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '@renderer/types/newMessage'

const loggerMocks = vi.hoisted(() => ({
  info: vi.fn(),
  warn: vi.fn(),
  error: vi.fn(),
  debug: vi.fn(),
  silly: vi.fn()
}))
vi.mock('@logger', () => ({ loggerService: { withContext: () => loggerMocks } }))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { SUBAGENT_MANIFESTED: 'SUBAGENT_MANIFESTED' },
  EventEmitter: { emit: vi.fn(), on: vi.fn(() => vi.fn()), off: vi.fn() }
}))

const fake = vi.hoisted(() => {
  const store = new Map<string, Record<string, unknown>>()
  const table = {
    async put(record: { id: string }) {
      store.set(record.id, JSON.parse(JSON.stringify(record)))
    },
    async bulkPut(records: Array<{ id: string }>) {
      for (const record of records) store.set(record.id, JSON.parse(JSON.stringify(record)))
    },
    async update(key: string, changes: Record<string, unknown>) {
      const record = store.get(key)
      if (!record) return 0
      store.set(key, { ...record, ...JSON.parse(JSON.stringify(changes)) })
      return 1
    },
    async get(key: string) {
      return store.get(key) ? JSON.parse(JSON.stringify(store.get(key))) : undefined
    }
  }
  return { table, reset: () => store.clear(), read: (id: string) => store.get(id) }
})
vi.mock('@renderer/databases', () => ({
  default: { message_blocks: fake.table },
  db: { message_blocks: fake.table }
}))

import { subagentStateRegistry } from '@renderer/services/subagent/subagentState'
import {
  RESUMED_RUN_STALE_FRAME_GRACE_MS,
  clearTerminalFacts,
  currentRunIdOf,
  currentRunStartOf,
  latestTerminalFactOf,
  noteRunIdEvidence,
  rememberTerminalFact,
  subscribeTerminalFacts,
  terminalFactOf
} from '@renderer/services/subagent/terminalFacts'
import {
  __resetHandledResumedRunsForTests,
  createSubagentCallbacks
} from '../subagentCallbacks'

const flush = async (ticks = 8) => {
  for (let i = 0; i < ticks; i += 1) await Promise.resolve()
  await new Promise((resolve) => setTimeout(resolve, 0))
}

const setup = (existingEntities?: Record<string, SubagentMessageBlock>) => {
  const entities = existingEntities ?? {}
  const handleBlockTransition = vi.fn(async (newBlock: SubagentMessageBlock) => {
    entities[newBlock.id] = { ...newBlock }
  })
  const smartBlockUpdate = vi.fn((id: string, changes: Partial<SubagentMessageBlock>) => {
    entities[id] = { ...(entities[id] ?? ({} as SubagentMessageBlock)), ...changes, id }
  })
  const callbacks = createSubagentCallbacks({
    blockManager: {
      hasInitialPlaceholder: false,
      initialPlaceholderBlockId: null,
      handleBlockTransition,
      smartBlockUpdate
    } as never,
    assistantMsgId: 'msg-rt',
    topicId: 'topic-rt',
    getState: () => ({ messageBlocks: { entities } }) as never
  })
  return { callbacks, entities, handleBlockTransition, smartBlockUpdate }
}

const seedBlock = (
  entities: Record<string, SubagentMessageBlock>,
  child: string,
  overrides: Partial<SubagentMessageBlock> = {}
): string => {
  const id = `blk_subagent_${child}`
  entities[id] = {
    id,
    messageId: 'msg-rt',
    type: MessageBlockType.SUBAGENT,
    createdAt: '2026-10-25T09:00:00.000Z',
    status: MessageBlockStatus.WRITING,
    subagent: { name: 'general', kind: 'task' },
    ref: 'task_1',
    task: '旧 run 任务',
    childSessionId: child,
    ...overrides
  } as SubagentMessageBlock
  return id
}

const resumedEvent = (child: string, overrides: Record<string, unknown> = {}) => ({
  type: 'subagent-start' as const,
  resumed: true,
  runId: 'rs42',
  ref: 'task_1',
  subagent: { name: 'general', kind: 'task' },
  childSessionId: child,
  childKernelSessionId: `kernel_${child}`,
  parentSessionId: 'session_parent',
  task: '旧 run 任务',
  ...overrides
})

const liveStartEvent = (child: string, task = '旧 run 任务', overrides: Record<string, unknown> = {}) => ({
  type: 'subagent-start' as const,
  ref: 'task_1',
  subagent: { name: 'general', kind: 'task' },
  childSessionId: child,
  childKernelSessionId: `kernel_${child}`,
  parentSessionId: 'session_parent',
  task,
  ...overrides
})

const finishEvent = (child: string, overrides: Record<string, unknown> = {}) => ({
  type: 'subagent-finish' as const,
  ref: 'task_1',
  childSessionId: child,
  childKernelSessionId: `kernel_${child}`,
  ...overrides
})

beforeEach(() => {
  fake.reset()
  loggerMocks.info.mockClear()
  loggerMocks.warn.mockClear()
  loggerMocks.error.mockClear()
  loggerMocks.debug.mockClear()
  subagentStateRegistry.clear()
  clearTerminalFacts()
  __resetHandledResumedRunsForTests()
})

// ============ R-A05 ============
describe('R-A05 重复 subagent-finish 幂等 / 终态保护', () => {
  it('R-A05：同 child 同状态重复 finish x5 ⇒ 类型/状态/decision 深等快照不变，registry 单次结算', async () => {
    const child = 'ra05-same'
    const { callbacks, entities, handleBlockTransition } = setup()
    const blockId = seedBlock(entities, child)
    let registryNotices = 0
    const off = subagentStateRegistry.subscribe(() => {
      registryNotices += 1
    })
    callbacks.onRawData(finishEvent(child, { status: 'completed', decision: '完成' }))
    await flush()
    const snap = JSON.stringify({ block: entities[blockId], proj: subagentStateRegistry.project(child).state })
    const noticesAfterFirst = registryNotices
    for (let i = 0; i < 4; i += 1) {
      callbacks.onRawData(finishEvent(child, { status: 'completed', decision: '完成' }))
    }
    await flush()
    off()
    expect(JSON.stringify({ block: entities[blockId], proj: subagentStateRegistry.project(child).state })).toBe(snap)
    expect(registryNotices, '重复 finish 不重复结算/通知').toBe(noticesAfterFirst)
    expect(handleBlockTransition, 'finish 不建块').not.toHaveBeenCalled()
  })

  it('R-A05：cancelled 与 failed 不互相覆盖（无 correction 证据）', async () => {
    const child = 'ra05-terminal-protect'
    const { callbacks, entities } = setup()
    const blockId = seedBlock(entities, child)
    callbacks.onRawData(finishEvent(child, { status: 'cancelled', decision: '人类取消' }))
    await flush()
    expect(entities[blockId].status).toBe(MessageBlockStatus.CANCELLED)
    callbacks.onRawData(finishEvent(child, { status: 'failed', decision: '迟到的失败' }))
    await flush()
    expect(entities[blockId].status, 'CANCELLED 不得被 failed finish 覆盖').toBe(MessageBlockStatus.CANCELLED)
    expect(subagentStateRegistry.project(child).state).toBe('cancelled')
  })

  it('【新增】GAP 候选：终态保护只守 status，不守 decision/anchorPath ⇒ 重复/冲突 finish 覆盖终态展示文案', async () => {
    const child = 'ra05-decision-overwrite'
    const { callbacks, entities } = setup()
    const blockId = seedBlock(entities, child)
    callbacks.onRawData(
      finishEvent(child, { status: 'completed', decision: '新 run 正常完成', anchorPath: '/a' })
    )
    await flush()
    expect(entities[blockId].status).toBe(MessageBlockStatus.DONE)
    const firstDecision = entities[blockId].decision

    // 乱序/重复旧 finish（终态保护应使整帧幂等，含展示字段）
    callbacks.onRawData(
      finishEvent(child, { status: 'cancelled', decision: '旧 run 被取消', anchorPath: '/old' })
    )
    await flush()
    expect(entities[blockId].status, 'status 受保护').toBe(MessageBlockStatus.DONE)
    expect(entities[blockId].decision, '终态已结算后 decision 不得被后续 finish 覆盖').toBe(firstDecision)
    expect(entities[blockId].anchorPath, '终态已结算后 anchorPath 不得被后续 finish 覆盖').toBe('/a')
  })

  it('R-A05：correction=true + failed + 证据 ⇒ 允许 DONE→FAILED 重结算', async () => {
    const child = 'ra05-correction'
    const { callbacks, entities } = setup()
    const blockId = seedBlock(entities, child, { status: MessageBlockStatus.DONE })
    subagentStateRegistry.ingestMadokaStatus(child, 'succeeded')
    callbacks.onRawData(
      finishEvent(child, {
        status: 'failed',
        correction: true,
        decision: '晚到取消原因纠正',
        cause: { reason: 'interrupted', source: 'engine' }
      })
    )
    await flush()
    expect(entities[blockId].status).toBe(MessageBlockStatus.FAILED)
    expect(subagentStateRegistry.project(child).state).toBe('failed')
  })
})

// ============ R-A06 ============
describe('R-A06 乱序旧帧 vs 新 run（runId / grace 边界）', () => {
  it('R-A06：resumed 后旧 finish（无 runId / 错误 runId）grace 内忽略；匹配 runId 正常结算', async () => {
    const child = 'ra06-stale'
    const { callbacks, entities } = setup()
    const blockId = seedBlock(entities, child)
    callbacks.onRawData(resumedEvent(child, { runId: 'rs-new' }))
    await flush()
    expect(entities[blockId].status).toBe(MessageBlockStatus.WRITING)

    callbacks.onRawData(finishEvent(child, { status: 'cancelled', decision: 'old1' }))
    callbacks.onRawData(finishEvent(child, { status: 'cancelled', 'runId': 'rs-old', decision: 'old2' }))
    await flush()
    expect(entities[blockId].status, '旧无 runId 帧（grace 内）忽略').toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)

    callbacks.onRawData(finishEvent(child, { status: 'completed', runId: 'rs-new', decision: 'new done' }))
    await flush()
    expect(entities[blockId].status).toBe(MessageBlockStatus.DONE)
    expect(subagentStateRegistry.project(child).state).toBe('succeeded')
  })

  it('R-A06 边界：grace 精确 3000ms 仍拦截 / 3001ms 放行（fake timers）', async () => {
    vi.useFakeTimers()
    try {
      const t0 = new Date('2026-12-15T00:00:00.000Z').getTime()
      vi.setSystemTime(t0)
      const child = 'ra06-boundary'
      const { callbacks, entities } = setup()
      const blockId = seedBlock(entities, child)
      callbacks.onRawData(resumedEvent(child, { runId: 'rs-b' }))
      vi.setSystemTime(t0 + RESUMED_RUN_STALE_FRAME_GRACE_MS)
      callbacks.onRawData(finishEvent(child, { status: 'cancelled', decision: 'at-boundary' }))
      expect(entities[blockId].status, '== grace 边界仍视为旧帧').toBe(MessageBlockStatus.WRITING)
      vi.setSystemTime(t0 + RESUMED_RUN_STALE_FRAME_GRACE_MS + 1)
      callbacks.onRawData(finishEvent(child, { status: 'cancelled', decision: 'after-grace' }))
      expect(entities[blockId].status, '+1ms 后放行').toBe(MessageBlockStatus.CANCELLED)
    } finally {
      vi.useRealTimers()
    }
  })
})

// ============ R-A07 ============
describe('R-A07 重复 resumed 帧幂等', () => {
  it('R-A07：同 (child,runId) 重复 x5（跨 callback 实例）幂等；新 runId 正常重开', async () => {
    const child = 'ra07-idem'
    const first = setup()
    const blockId = seedBlock(first.entities, child, { status: MessageBlockStatus.DONE })
    first.callbacks.onRawData(resumedEvent(child, { runId: 'rs-1' }))
    await flush()
    expect(first.entities[blockId].status).toBe(MessageBlockStatus.WRITING)
    const updateCalls = first.smartBlockUpdate.mock.calls.length
    for (let i = 0; i < 4; i += 1) {
      first.callbacks.onRawData(resumedEvent(child, { runId: 'rs-1' }))
    }
    await flush()
    expect(first.smartBlockUpdate.mock.calls.length, '同实例重复不重写块').toBe(updateCalls)

    const second = setup({ ...first.entities })
    second.callbacks.onRawData(resumedEvent(child, { runId: 'rs-1' }))
    await flush()
    expect(second.smartBlockUpdate, '跨实例重复（模块级去重）不重写块').not.toHaveBeenCalled()

    second.callbacks.onRawData(resumedEvent(child, { runId: 'rs-2' }))
    await flush()
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)
    expect(currentRunIdOf(child)).toBe('rs-2')
  })

  it('【新增】GAP 候选：模块重载 / 去重表失效后重放同 runId resumed ⇒ 已终止 run 被复活且其终态 fact 被作废', async () => {
    const child = 'ra07-replay-after-terminal'
    const { callbacks, entities } = setup()
    const blockId = seedBlock(entities, child, { status: MessageBlockStatus.CANCELLED })
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: '2026-10-25T10:00:00.000Z',
      runStartedAt: '2026-10-25T09:00:00.000Z',
      runId: 'rs-replay'
    })
    noteRunIdEvidence(child, 'rs-replay') // 终止事件已记录当前 runId（非 new-run）
    subagentStateRegistry.ingestMadokaStatus(child, 'cancelled')
    expect(terminalFactOf(child), '前置：该 run 已确认终止').toBeTruthy()

    // 模拟页面 reload / 模块实例重建（handledResumedRuns 模块级表清空）
    __resetHandledResumedRunsForTests()
    callbacks.onRawData(resumedEvent(child, { runId: 'rs-replay' }))
    await flush()

    expect(entities[blockId].status, '已终止 run 的 resumed 重放不得复活块').toBe(MessageBlockStatus.CANCELLED)
    expect(subagentStateRegistry.project(child).isRunning, 'registry 不得被重放帧重新驱动为 running').toBe(false)
    expect(terminalFactOf(child), '该 run 终态 fact 不得被同 run 重放证据作废').toBeTruthy()
  })

  it('【新增】GAP 候选：resumed 无 runId 且旧 fact endedAt 在未来（时钟偏差）⇒ 块重开但 fact 仍压制', async () => {
    const child = 'ra08-future-resume'
    const { callbacks, entities } = setup()
    const blockId = seedBlock(entities, child, { status: MessageBlockStatus.DONE })
    rememberTerminalFact(child, {
      state: 'failed',
      endedAt: '2099-01-01T00:00:00.000Z',
      runStartedAt: '2026-10-25T09:00:00.000Z'
    })
    subagentStateRegistry.ingestMadokaStatus(child, 'failed')

    callbacks.onRawData(resumedEvent(child, { runId: undefined }))
    await flush()
    expect(entities[blockId].status, 'resumed 帧须重开块').toBe(MessageBlockStatus.WRITING)
    expect(terminalFactOf(child), '正向 resumed 新 run 帧须使旧 fact 失活（不得被未来 endedAt 永久压制）').toBeUndefined()
  })
})

// ============ R-A09/A10 restored ============
describe('R-A09/A10 restored 重放与权威状态戳', () => {
  it('R-A09：succeeded 旧块（无 fact）同 task live start ⇒ 不复活（replay）；新 task ⇒ 真新 run', async () => {
    const child = 'ra09-replay'
    const { callbacks, entities } = setup()
    const blockId = seedBlock(entities, child, {
      status: MessageBlockStatus.DONE,
      metadata: undefined,
      decision: '已完成',
      task: 'sleep 300s'
    })
    callbacks.onRawData(liveStartEvent(child, 'sleep 300s'))
    await flush()
    expect(entities[blockId].status, '同 task replay 不得复活').toBe(MessageBlockStatus.DONE)
    expect(subagentStateRegistry.project(child).isRunning).toBe(false)

    callbacks.onRawData(liveStartEvent(child, '新任务'))
    await flush()
    expect(entities[blockId].status, '不同 task ⇒ 真新 run').toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)
  })

  it('R-A10：restored running（无 fact，既有终态块）⇒ 块回 WRITING + registry running', async () => {
    const child = 'ra10-restored-no-fact'
    const { callbacks, entities } = setup()
    const blockId = seedBlock(entities, child, {
      status: MessageBlockStatus.DONE,
      metadata: undefined,
      decision: '已完成'
    })
    callbacks.onRawData({
      ...liveStartEvent(child, '旧 run 任务'),
      restored: true,
      status: 'running'
    })
    await flush()
    expect(entities[blockId].status).toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)
  })

  it('R-A10：restored running + 旧 fact 仍活跃 ⇒ fail-closed 不复活', async () => {
    const child = 'ra10-restored-active-fact'
    const { callbacks, entities } = setup()
    const blockId = seedBlock(entities, child, {
      status: MessageBlockStatus.DONE,
      metadata: undefined,
      decision: '已完成'
    })
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: '2099-01-01T00:00:00.000Z',
      runStartedAt: '2026-10-25T09:00:00.000Z'
    })
    subagentStateRegistry.ingestMadokaStatus(child, 'cancelled')
    callbacks.onRawData({
      ...liveStartEvent(child, '旧 run 任务'),
      restored: true,
      status: 'running'
    })
    await flush()
    expect(entities[blockId].status).toBe(MessageBlockStatus.DONE)
    expect(subagentStateRegistry.project(child).isRunning).toBe(false)
    expect(terminalFactOf(child)).toBeTruthy()
  })

  it('【新增】GAP 候选：restored running 新建块（无既有块）+ 旧 fact 活跃 ⇒ 块以 WRITING 落 store（与 registry 终态分叉）', async () => {
    const child = 'ra10-restored-newblock-active-fact'
    const { callbacks, entities, handleBlockTransition } = setup()
    rememberTerminalFact(child, {
      state: 'failed',
      endedAt: '2099-01-01T00:00:00.000Z',
      runStartedAt: '2026-10-25T09:00:00.000Z'
    })
    callbacks.onRawData({
      ...liveStartEvent(child, '历史重放任务'),
      restored: true,
      status: 'running'
    })
    await flush()
    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const created = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    expect(subagentStateRegistry.project(child).isRunning, 'registry 按 active fact 落终态').toBe(false)
    expect(
      entities[created.id].status,
      '旧 fact 活跃时新建块不得以 WRITING 落 store（fail-closed，应由读/写面补收口）'
    ).not.toBe(MessageBlockStatus.WRITING)
  })
})

// ============ R-E02/E03 ============
describe('R-E02/E03 复活链路 + 同 runId resumed', () => {
  it('R-E01：完整生命周期 live start→running→finish(completed/cancelled/failed)→重复帧 ⇒ 终态后 UI/registry 清理且重复无副作用', async () => {
    for (const [status, expectedBlock, expectedState] of [
      ['completed', MessageBlockStatus.DONE, 'succeeded'],
      ['cancelled', MessageBlockStatus.CANCELLED, 'cancelled'],
      ['failed', MessageBlockStatus.FAILED, 'failed']
    ] as const) {
      subagentStateRegistry.clear()
      clearTerminalFacts()
      __resetHandledResumedRunsForTests()
      const child = `re01-${status}`
      const { callbacks, entities } = setup()
      callbacks.onRawData(liveStartEvent(child, '生命周期任务'))
      await flush()
      const block = Object.values(entities).find((b) => b.childSessionId === child)
      expect(block, 'start 建块').toBeTruthy()
      expect(block!.status).toBe(MessageBlockStatus.WRITING)
      expect(subagentStateRegistry.project(child).isRunning).toBe(true)

      callbacks.onRawData(finishEvent(child, { status, decision: `终态 ${status}` }))
      await flush()
      expect(entities[block!.id].status).toBe(expectedBlock)
      expect(subagentStateRegistry.project(child).state).toBe(expectedState)
      const snap = JSON.stringify({ block: entities[block!.id], proj: subagentStateRegistry.project(child) })
      callbacks.onRawData(finishEvent(child, { status, decision: `终态 ${status}` }))
      await flush()
      expect(
        JSON.stringify({ block: entities[block!.id], proj: subagentStateRegistry.project(child) }),
        '重复终态帧无副作用'
      ).toBe(snap)
    }
  })

  it('R-E02：旧终态块+旧 fact → resumed 新 runId → 旧帧乱序忽略 → 新终态清干净', async () => {
    const child = 're02-child'
    const { callbacks, entities } = setup()
    const blockId = seedBlock(entities, child, { status: MessageBlockStatus.CANCELLED })
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: '2026-10-25T10:00:00.000Z',
      runStartedAt: '2026-10-25T09:00:00.000Z'
    })
    subagentStateRegistry.ingestMadokaStatus(child, 'cancelled')

    callbacks.onRawData(resumedEvent(child, { runId: 'rs-e02-new' }))
    await flush()
    expect(entities[blockId].status).toBe(MessageBlockStatus.WRITING)
    expect(terminalFactOf(child)).toBeUndefined()
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)

    // 乱序旧帧（无 runId）在 grace 内忽略
    callbacks.onRawData(finishEvent(child, { status: 'failed', decision: 'old failure' }))
    await flush()
    expect(entities[blockId].status).toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)

    // 新终态到达（带新 runId）
    callbacks.onRawData(finishEvent(child, { status: 'completed', runId: 'rs-e02-new', decision: 'new done' }))
    await flush()
    expect(entities[blockId].status).toBe(MessageBlockStatus.DONE)
    expect(subagentStateRegistry.project(child).state).toBe('succeeded')
  })

  it('R-E03：同 runId resumed 重复 3 次 ⇒ 第一次强制 supersede，后续幂等，bar 运行态持续可见（读面口径）', async () => {
    const child = 're03-child'
    const { callbacks, entities, smartBlockUpdate } = setup()
    const blockId = seedBlock(entities, child, { status: MessageBlockStatus.CANCELLED })
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: '2099-01-01T00:00:00.000Z',
      runStartedAt: '2026-10-25T09:00:00.000Z',
      runId: 'rs-same'
    })
    noteRunIdEvidence(child, 'rs-same')
    subagentStateRegistry.ingestMadokaStatus(child, 'cancelled')

    callbacks.onRawData(resumedEvent(child, { runId: 'rs-same' }))
    await flush()
    expect(terminalFactOf(child)).toBeUndefined()
    expect(entities[blockId].status).toBe(MessageBlockStatus.WRITING)
    const writesAfterFirst = smartBlockUpdate.mock.calls.length
    callbacks.onRawData(resumedEvent(child, { runId: 'rs-same' }))
    callbacks.onRawData(resumedEvent(child, { runId: 'rs-same' }))
    await flush()
    expect(smartBlockUpdate.mock.calls.length, '后续重复帧不再写块').toBe(writesAfterFirst)
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)
    expect(terminalFactOf(child)).toBeUndefined()
  })
})

// ============ R-E09 ============
describe('R-E09 帧风暴 / 重复投递有界', () => {
  it('R-E09：同一 resumed 帧 x20 + 多 child 交错 ⇒ 最终状态等于单次投递', async () => {
    const childA = 're09-a'
    const childB = 're09-b'
    const { callbacks, entities } = setup()
    const blockA = seedBlock(entities, childA, { status: MessageBlockStatus.DONE })
    const blockB = seedBlock(entities, childB, { status: MessageBlockStatus.CANCELLED })
    for (let i = 0; i < 20; i += 1) {
      callbacks.onRawData(resumedEvent(childA, { runId: 'ra-new' }))
      callbacks.onRawData(resumedEvent(childB, { runId: 'rb-new' }))
    }
    await flush()
    expect(entities[blockA].status).toBe(MessageBlockStatus.WRITING)
    expect(entities[blockB].status).toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(childA).isRunning).toBe(true)
    expect(subagentStateRegistry.project(childB).isRunning).toBe(true)
    expect(currentRunIdOf(childA)).toBe('ra-new')
    expect(currentRunIdOf(childB)).toBe('rb-new')
  })

  it('【新增】GAP 候选：重复 live-start（同 child 同 task、已活跃）x20 ⇒ 每次刷新 runStart 并重复 notify（非幂等）', async () => {
    const child = 're09-livestart-storm'
    const { callbacks, entities } = setup()
    const blockId = seedBlock(entities, child, { status: MessageBlockStatus.WRITING })
    let calls = 0
    const off = subscribeTerminalFacts(() => {
      calls += 1
    })
    let now = new Date('2026-12-15T00:00:00.000Z').getTime()
    const spy = vi.spyOn(Date, 'now').mockImplementation(() => {
      now += 10
      return now
    })
    try {
      for (let i = 0; i < 20; i += 1) {
        callbacks.onRawData(liveStartEvent(child, '旧 run 任务'))
      }
      await flush()
    } finally {
      spy.mockRestore()
      off()
    }
    expect(entities[blockId].status).toBe(MessageBlockStatus.WRITING)
    expect(calls, '重复 live-start 同 run 不应重复通知/推进 runStart').toBeLessThanOrEqual(1)
  })
})

// ============ R-E10 ============
describe('R-E10 畸形帧 fail-closed', () => {
  it('R-E10：null/空对象/无法配对 finish/超长名 ⇒ 不崩溃、既有真值保持', async () => {
    const child = 're10-child'
    const { callbacks, entities, handleBlockTransition } = setup()
    const blockId = seedBlock(entities, child, { status: MessageBlockStatus.WRITING, decision: '原状态' })
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    const badFrames: unknown[] = [
      null,
      undefined,
      {},
      'text',
      { type: 'subagent-finish', childSessionId: 're10-ghost', status: 'failed', atMs: Number.NaN },
      { type: 'subagent-finish', ref: 'ghost-ref', status: 123 }
    ]
    for (const frame of badFrames) {
      expect(() => callbacks.onRawData(frame)).not.toThrow()
    }
    await flush()
    expect(entities[blockId].status).toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)
    expect(handleBlockTransition, '畸形帧不得为既有 child 建档').not.toHaveBeenCalled()
    // 超长 name 不崩
    expect(() =>
      callbacks.onRawData(liveStartEvent('re10-long', 'x'.repeat(5000), { subagent: { name: 'n'.repeat(50000), kind: 'task' } }))
    ).not.toThrow()
    await flush()
  })

  it('【新增】GAP 候选：畸形 status（NaN/非词表）的 finish 帧把既有 WRITING 块改写为 UNKNOWN', async () => {
    const child = 're10-malformed-status'
    const { callbacks, entities } = setup()
    const blockId = seedBlock(entities, child, { status: MessageBlockStatus.WRITING })
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    callbacks.onRawData(finishEvent(child, { status: Number.NaN }))
    await flush()
    expect(entities[blockId].status, '非法 status 的畸形 finish 不得污染既有运行态').toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)
  })
})

// ============ R-E11 ============
describe('R-E11 竞态：finish 与 resumed 到达顺序', () => {
  const runRace = async (order: 'finish-first' | 'resume-first') => {
    subagentStateRegistry.clear()
    clearTerminalFacts()
    __resetHandledResumedRunsForTests()
    const child = `re11-${order}`
    const { callbacks, entities } = setup()
    const blockId = seedBlock(entities, child, {
      status: MessageBlockStatus.DONE,
      metadata: undefined,
      decision: '旧 run'
    })
    rememberTerminalFact(child, {
      state: 'failed',
      endedAt: '2026-10-25T10:00:00.000Z',
      runStartedAt: '2026-10-25T09:00:00.000Z',
      runId: 'rs-old'
    })
    subagentStateRegistry.ingestMadokaStatus(child, 'succeeded')
    const frameFinish = finishEvent(child, { status: 'completed', runId: 'rs-race', decision: '新 run 完成' })
    const frameResume = resumedEvent(child, { runId: 'rs-race' })
    if (order === 'finish-first') {
      callbacks.onRawData(frameFinish)
      await flush()
      callbacks.onRawData(frameResume)
    } else {
      callbacks.onRawData(frameResume)
      await flush()
      callbacks.onRawData(frameFinish)
    }
    await flush()
    return {
      blockStatus: entities[blockId].status,
      decision: entities[blockId].decision,
      registryState: subagentStateRegistry.project(child).state,
      running: subagentStateRegistry.project(child).isRunning,
      factActive: !!terminalFactOf(child)
    }
  }

  it('【新增】GAP 候选：同 run 的 finish 先于 resumed 到达 ⇒ 两种顺序终态分叉（逆序永久卡 running）', async () => {
    const resumeFirst = await runRace('resume-first')
    const finishFirst = await runRace('finish-first')
    expect(resumeFirst.blockStatus, '基准顺序：resumed→finish 应终态').toBe(MessageBlockStatus.DONE)
    expect(resumeFirst.registryState).toBe('succeeded')
    expect({ finishFirst, resumeFirst }, 'finish/resumed 到达顺序无关（最终收敛同一终态）').toEqual({
      finishFirst: resumeFirst,
      resumeFirst
    })
  })
})

// ============ R-F02/F03 ============
describe('R-F02/F03 伪造 / 越权帧', () => {
  it('R-F02：伪造 resumed（跨 child / 空 runId / 超长 runId）不污染无关 child', async () => {
    const victim = 'rf02-victim'
    const attacker = 'rf02-attacker'
    const { callbacks, entities } = setup()
    const victimBlock = seedBlock(entities, victim, { status: MessageBlockStatus.DONE, ref: 'shared-ref' })
    subagentStateRegistry.ingestMadokaStatus(victim, 'succeeded')
    rememberTerminalFact(victim, {
      state: 'failed',
      endedAt: '2099-01-01T00:00:00.000Z',
      runId: 'rs-v'
    })
    const before = JSON.stringify({ block: entities[victimBlock], fact: latestTerminalFactOf(victim) })

    // 跨 child 伪造
    callbacks.onRawData(resumedEvent(attacker, { runId: 'rs-attack' }))
    await flush()
    // 空/空白 runId 视同缺失
    callbacks.onRawData(resumedEvent(attacker, { runId: '   ' }))
    // 超长 runId
    callbacks.onRawData(resumedEvent(attacker, { runId: 'r'.repeat(2048) }))
    await flush()

    expect(JSON.stringify({ block: entities[victimBlock], fact: latestTerminalFactOf(victim) }), 'victim 状态与 fact 不得被跨 child 帧污染').toBe(before)
    expect(subagentStateRegistry.project(victim).isRunning).toBe(false)
  })

  it('【新增】GAP 候选：缺 childSessionId 的 resumed 帧仅凭 ref 命中既有终态块 ⇒ 重开无关 child（跨 child 污染）', async () => {
    const victim = 'rf02-ref-victim'
    const { callbacks, entities } = setup()
    const victimBlock = seedBlock(entities, victim, { status: MessageBlockStatus.DONE, ref: 'shared-ref' })
    subagentStateRegistry.ingestMadokaStatus(victim, 'succeeded')
    rememberTerminalFact(victim, {
      state: 'failed',
      endedAt: '2099-01-01T00:00:00.000Z',
      runId: 'rs-v'
    })
    const before = JSON.stringify({ block: entities[victimBlock], fact: latestTerminalFactOf(victim) })

    callbacks.onRawData({
      type: 'subagent-start',
      resumed: true,
      runId: 'rs-forged',
      ref: 'shared-ref',
      childSessionId: undefined,
      subagent: { name: 'general', kind: 'task' },
      task: '伪造任务'
    })
    await flush()

    expect(
      JSON.stringify({ block: entities[victimBlock], fact: latestTerminalFactOf(victim) }),
      '缺 child 的伪造 resumed 不得凭 ref 重开既有 child 并作废其 fact'
    ).toBe(before)
    expect(subagentStateRegistry.project(victim).isRunning).toBe(false)
  })

  it('R-F03：无法配对的伪造 finish 不误杀、不崩溃；旧 run 重放被忽略', async () => {
    const child = 'rf03-child'
    const { callbacks, entities } = setup()
    const blockId = seedBlock(entities, child, { status: MessageBlockStatus.WRITING })
    subagentStateRegistry.ingestBlockStatus(child, 'writing')
    noteRunIdEvidence(child, 'rs-cur', 'new-run')
    // 完全不匹配
    callbacks.onRawData({
      type: 'subagent-finish',
      childSessionId: 'unknown-child',
      childKernelSessionId: 'unknown-kernel',
      ref: 'unknown-ref',
      status: 'failed',
      decision: 'ghost'
    })
    // 旧 runId（不匹配当前 runId）
    callbacks.onRawData(finishEvent(child, { runId: 'rs-old', status: 'failed', decision: 'old' }))
    await flush()
    expect(entities[blockId].status).toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)
  })
})

// ============ R-F07 ============
describe('R-F07 幂等空洞检测（DeepEqual 快照两跑）', () => {
  const runScenario = async () => {
    subagentStateRegistry.clear()
    clearTerminalFacts()
    __resetHandledResumedRunsForTests()
    const child = 'rf07-child'
    const { callbacks, entities } = setup()
    seedBlock(entities, child, { status: MessageBlockStatus.CANCELLED })
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: '2026-10-25T10:00:00.000Z',
      runStartedAt: '2026-10-25T09:00:00.000Z',
      runId: 'rs-old'
    })
    callbacks.onRawData(resumedEvent(child, { runId: 'rs-f07' }))
    callbacks.onRawData(resumedEvent(child, { runId: 'rs-f07' }))
    await flush()
    const block = Object.values(entities)[0]
    return {
      block: JSON.parse(JSON.stringify({ status: block.status, decision: block.decision, metadata: block.metadata })),
      projection: subagentStateRegistry.project(child).state,
      runId: currentRunIdOf(child),
      runStart: currentRunStartOf(child),
      factActive: !!terminalFactOf(child)
    }
  }

  it('R-F07：同一操作链两跑 ⇒ 逐字段深等；反事实差异必失败（非恒真）', async () => {
    const a = await runScenario()
    const b = await runScenario()
    expect(a).toEqual(b)
    // 反事实：构造一个节点差异，深等必须失败
    expect(() => expect({ ...a, projection: 'succeeded' }).toEqual(b)).toThrow()
    expect(a.projection).toBe('running')
  })
})

// ============ R-F08 ============
describe('R-F08 多源矛盾仲裁（callback 面）', () => {
  it('R-F08：block WRITING × registry cancelled × fact active ⇒ 新 run resumed 后全部收敛到 running，旧源不再压制', async () => {
    const child = 'rf08-child'
    const { callbacks, entities } = setup()
    const blockId = seedBlock(entities, child, { status: MessageBlockStatus.WRITING })
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: '2099-01-01T00:00:00.000Z',
      runStartedAt: '2026-10-25T09:00:00.000Z'
    })
    subagentStateRegistry.ingestMadokaStatus(child, 'cancelled')

    callbacks.onRawData(resumedEvent(child, { runId: 'rs-rf08' }))
    await flush()
    expect(entities[blockId].status).toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)
    expect(terminalFactOf(child)).toBeUndefined()
    expect(currentRunIdOf(child)).toBe('rs-rf08')
  })
})

// ============ ADV-2（独立验证残余，2026-12-15 加固续） ============
describe('ADV-2 新 live-start 后旧 run finish 重放', () => {
  it('ADV-2：真新 live-start（新 task）后旧 runId finish 重放 stale 忽略；新 run finish 仍正常结算', async () => {
    const child = 'adv2-child'
    const { callbacks, entities } = setup()
    const blockId = seedBlock(entities, child, { status: MessageBlockStatus.WRITING, task: 'run1' })

    // 旧 run 结束（带旧 runId），留下 currentRunId=rs-old + terminal 标记
    callbacks.onRawData(finishEvent(child, { status: 'completed', runId: 'rs-old', decision: 'run1 完成' }))
    await flush()
    expect(entities[blockId].status).toBe(MessageBlockStatus.DONE)
    expect(currentRunIdOf(child)).toBe('rs-old')

    // 真新 live-start（新 task、既有块终态 ⇒ 非 replay）
    callbacks.onRawData(liveStartEvent(child, 'run2'))
    await flush()
    expect(entities[blockId].status, '新 live-start 重开块').toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)

    // 迟到旧 run finish 重放（带旧 runId）⇒ 必须 stale 忽略，不得误结算新 run
    callbacks.onRawData(finishEvent(child, { status: 'cancelled', runId: 'rs-old', decision: '旧 run 取消重放' }))
    await flush()
    expect(entities[blockId].status, '旧 runId finish 不得误杀新 run').toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)

    // 新 run 自己的 finish（新 runId）⇒ 正常结算
    callbacks.onRawData(finishEvent(child, { status: 'completed', runId: 'rs-new', decision: 'run2 完成' }))
    await flush()
    expect(entities[blockId].status, '新 run finish 正常结算').toBe(MessageBlockStatus.DONE)
    expect(subagentStateRegistry.project(child).state).toBe('succeeded')
  })
})
