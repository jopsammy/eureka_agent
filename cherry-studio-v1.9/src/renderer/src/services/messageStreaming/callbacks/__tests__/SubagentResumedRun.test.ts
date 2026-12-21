/**
 * W2（2026-12-15）：复活/新 run 正向帧契约回归。
 *
 * 冻结契约（与主进程 W1b 共享，逐字一致）：
 *   rawValue: { type:'subagent-start', resumed:true, runId, childSessionId,
 *               childKernelSessionId, parentSessionId }
 *
 * 判据：
 *  - 已存在块（含终态）收到 resumed 帧：noteRunIdEvidence(new-run) → 旧 fact 失活 →
 *    registry 合法重开 running → 块回 WRITING（清 eurekaRestored/stale decision）；
 *    不重复建块；同 (childId, runId) 重复帧无副作用。
 *  - succeeded 旧块（无 terminal fact）收到同 task live-start：按 replay 处理，不得复活。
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

vi.mock('@logger', () => ({
  loggerService: { withContext: () => loggerMocks }
}))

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
  return { table, read: (id: string) => store.get(id), reset: () => store.clear() }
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
  terminalFactOf
} from '@renderer/services/subagent/terminalFacts'
import {
  __resetHandledResumedRunsForTests,
  createSubagentCallbacks
} from '../subagentCallbacks'

const flush = async (ticks = 6) => {
  for (let i = 0; i < ticks; i++) await Promise.resolve()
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
    assistantMsgId: 'msg-resume',
    topicId: 'topic-resume',
    getState: () => ({ messageBlocks: { entities } }) as never
  })
  return { callbacks, entities, handleBlockTransition, smartBlockUpdate }
}

const seedTerminalBlock = (
  entities: Record<string, SubagentMessageBlock>,
  child: string,
  overrides: Partial<SubagentMessageBlock> = {}
): string => {
  const id = `blk_subagent_${child}`
  entities[id] = {
    id,
    messageId: 'msg-resume',
    type: MessageBlockType.SUBAGENT,
    createdAt: '2026-10-25T09:00:00.000Z',
    status: MessageBlockStatus.DONE,
    subagent: { name: 'general', kind: 'task' },
    ref: 'task_1',
    task: '旧 run 任务',
    childSessionId: child,
    metadata: { eurekaRestored: true },
    decision: '旧结束',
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

const liveStartEvent = (child: string, task: string) => ({
  type: 'subagent-start' as const,
  ref: 'task_1',
  subagent: { name: 'general', kind: 'task' },
  childSessionId: child,
  childKernelSessionId: `kernel_${child}`,
  parentSessionId: 'session_parent',
  task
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

describe('W2 复活/新 run 正向帧（resumed）', () => {
  it('RED：终态块 + 旧 fact 收 resumed 帧 ⇒ 旧 fact 失活 + registry running + 块回 WRITING（不重复建块）', async () => {
    const child = 'child-resumed-1'
    const { callbacks, entities, handleBlockTransition, smartBlockUpdate } = setup()
    const blockId = seedTerminalBlock(entities, child)
    rememberTerminalFact(child, {
      state: 'failed',
      endedAt: '2026-10-25T10:00:00.000Z',
      runStartedAt: '2026-10-25T09:00:00.000Z'
    })
    subagentStateRegistry.ingestMadokaStatus(child, 'failed')
    expect(terminalFactOf(child), '前置：旧 fact 当前有效').toBeTruthy()

    callbacks.onRawData(resumedEvent(child))
    await flush()

    expect(handleBlockTransition, 'resumed 不重复建块').not.toHaveBeenCalled()
    expect(entities[blockId].status, '块回 WRITING').toBe(MessageBlockStatus.WRITING)
    expect(entities[blockId].metadata?.eurekaRestored, '清 replay 标记').toBe(false)
    expect(terminalFactOf(child), '旧 fact 失活（历史保留）').toBeUndefined()
    expect(latestTerminalFactOf(child)?.supersededBy).toBe('new-run')
    expect(currentRunIdOf(child)).toBe('rs42')
    expect(subagentStateRegistry.project(child).isRunning, 'registry 合法重开 running').toBe(true)
    expect(smartBlockUpdate).toHaveBeenCalled()

    // 反事实红锚：若旧 fact 仍压制或块未回 WRITING，上一断言已抛。
    expect(() => expect(terminalFactOf(child)).toBeTruthy()).toThrow()
  })

  it('同 (childId, runId) 重复 resumed 帧无副作用（不再写块/不再通知 registry）', async () => {
    const child = 'child-resumed-idem'
    const { callbacks, entities, smartBlockUpdate } = setup()
    seedTerminalBlock(entities, child)
    callbacks.onRawData(resumedEvent(child))
    await flush()
    const updateCalls = smartBlockUpdate.mock.calls.length
    const before = subagentStateRegistry.project(child).state

    let notifications = 0
    const off = subagentStateRegistry.subscribe(() => {
      notifications += 1
    })
    callbacks.onRawData(resumedEvent(child))
    await flush()
    off()

    expect(notifications, '重复 resumed 帧不得触发 registry 状态变更通知').toBe(0)
    expect(smartBlockUpdate.mock.calls.length, '重复 resumed 帧不得再写块').toBe(updateCalls)
    expect(subagentStateRegistry.project(child).state).toBe(before)
    expect(currentRunIdOf(child)).toBe('rs42')
  })

  it('GAP-3 / ADV-1：旧 fact.runId 与 resumed runId 相同 ⇒ 仍强制 supersede，块回 WRITING + registry running', async () => {
    const child = 'child-resumed-samerun'
    const { callbacks, entities } = setup()
    const blockId = seedTerminalBlock(entities, child, { status: MessageBlockStatus.CANCELLED })
    rememberTerminalFact(child, {
      state: 'cancelled',
      endedAt: '2026-10-25T10:00:00.000Z',
      runStartedAt: '2026-10-25T09:00:00.000Z',
      runId: 'rs42'
    })
    // 终止事件先记录 currentRunId=rs42（非 new-run）⇒ 旧 fact 当前有效。
    noteRunIdEvidence(child, 'rs42')
    subagentStateRegistry.ingestMadokaStatus(child, 'cancelled')
    expect(terminalFactOf(child), '前置：同 runId 旧 fact 有效').toBeTruthy()

    callbacks.onRawData(resumedEvent(child, { runId: 'rs42' }))
    await flush()

    expect(entities[blockId].status, 'resumed 重开块 WRITING').toBe(MessageBlockStatus.WRITING)
    expect(terminalFactOf(child), 'ADV-1：旧 fact 必须失活（不得继续压制）').toBeUndefined()
    expect(latestTerminalFactOf(child)?.supersededBy).toBe('new-run')
    expect(subagentStateRegistry.project(child).isRunning, 'registry running').toBe(true)
  })

  it('GAP-4 / ADV-2：resumed 新 run 后旧 finish（无 runId，grace 内）→ 忽略，块仍 WRITING/registry running', async () => {
    const child = 'child-resumed-oldfinish'
    const { callbacks, entities } = setup()
    const blockId = seedTerminalBlock(entities, child)
    callbacks.onRawData(resumedEvent(child, { runId: 'rs44' }))
    await flush()
    expect(entities[blockId].status).toBe(MessageBlockStatus.WRITING)

    callbacks.onRawData({
      type: 'subagent-finish',
      ref: 'task_1',
      childSessionId: child,
      childKernelSessionId: `kernel_${child}`,
      status: 'cancelled',
      decision: 'old run finish'
    })
    await flush()

    expect(entities[blockId].status, '旧 finish 不得误杀新 run').toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)
  })

  it('GAP-4：finish 带不匹配 runId ⇒ 忽略；带匹配 runId ⇒ 正常结算', async () => {
    const child = 'child-resumed-finishrunid'
    const { callbacks, entities } = setup()
    const blockId = seedTerminalBlock(entities, child)
    callbacks.onRawData(resumedEvent(child, { runId: 'rs45' }))
    await flush()

    callbacks.onRawData({
      type: 'subagent-finish',
      ref: 'task_1',
      childSessionId: child,
      childKernelSessionId: `kernel_${child}`,
      runId: 'rs-old',
      status: 'cancelled',
      decision: 'stale run'
    })
    await flush()
    expect(entities[blockId].status).toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)

    callbacks.onRawData({
      type: 'subagent-finish',
      ref: 'task_1',
      childSessionId: child,
      childKernelSessionId: `kernel_${child}`,
      runId: 'rs45',
      status: 'completed',
      decision: 'new run done'
    })
    await flush()
    expect(entities[blockId].status).toBe(MessageBlockStatus.DONE)
    expect(subagentStateRegistry.project(child).state).toBe('succeeded')
  })

  it('GAP-4：resumed 后 grace 窗口过期 ⇒ 无 runId finish 照常结算（兼容既有路径）', async () => {
    vi.useFakeTimers()
    try {
      const t0 = new Date('2026-10-25T10:00:00.000Z').getTime()
      vi.setSystemTime(t0)
      const child = 'child-resumed-grace-expired'
      const { callbacks, entities } = setup()
      const blockId = seedTerminalBlock(entities, child)
      callbacks.onRawData(resumedEvent(child, { runId: 'rs-grace' }))
      expect(entities[blockId].status).toBe(MessageBlockStatus.WRITING)

      vi.setSystemTime(t0 + RESUMED_RUN_STALE_FRAME_GRACE_MS + 1)
      callbacks.onRawData({
        type: 'subagent-finish',
        ref: 'task_1',
        childSessionId: child,
        childKernelSessionId: `kernel_${child}`,
        status: 'cancelled',
        decision: 'late legitimate finish'
      })

      expect(entities[blockId].status).toBe(MessageBlockStatus.CANCELLED)
      expect(subagentStateRegistry.project(child).state).toBe('cancelled')
    } finally {
      vi.useRealTimers()
    }
  })

  it('resumed 无 runId：回退 noteRunStartEvidence(Date.now(), "resumed-frame") 使旧 fact 失活', async () => {
    const child = 'child-resumed-noid'
    const { callbacks, entities } = setup()
    const blockId = seedTerminalBlock(entities, child)
    rememberTerminalFact(child, { state: 'failed', endedAt: '2026-10-25T10:00:00.000Z' })
    subagentStateRegistry.ingestMadokaStatus(child, 'failed')

    callbacks.onRawData(resumedEvent(child, { runId: undefined }))
    await flush()

    expect(entities[blockId].status).toBe(MessageBlockStatus.WRITING)
    expect(currentRunStartOf(child)).not.toBeNull()
    expect(terminalFactOf(child)).toBeUndefined()
    expect(latestTerminalFactOf(child)?.supersededBy).toBe('resumed-frame')
  })

  it('无现存块收 resumed 帧：按正常建块路径落 WRITING 块 + registry running（不丢帧）', async () => {
    const child = 'child-resumed-new'
    const { callbacks, entities, handleBlockTransition } = setup()

    callbacks.onRawData(resumedEvent(child))
    await flush()

    expect(handleBlockTransition).toHaveBeenCalledTimes(1)
    const created = handleBlockTransition.mock.calls[0][0] as SubagentMessageBlock
    expect(created.childSessionId).toBe(child)
    expect(entities[created.id].status).toBe(MessageBlockStatus.WRITING)
    expect(currentRunIdOf(child)).toBe('rs42')
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)
  })
})

describe('R-1：resumed 幂等表跨 callback 实例（模块级有界 FIFO）', () => {
  it('实例 A 消费 resumed（并运行到终态）后，实例 B 收到同 (childId, runId) ⇒ 不再重开/无副作用', async () => {
    const child = 'child-resumed-cross-instance'
    const first = setup()
    const blockId = seedTerminalBlock(first.entities, child)

    first.callbacks.onRawData(resumedEvent(child, { runId: 'rs-cross-1' }))
    await flush()
    expect(first.entities[blockId].status).toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)

    // 模拟该 run 已运行到终态（若跨实例去重失效，旧实例表为空会把终态块再次重开）。
    first.entities[blockId].status = MessageBlockStatus.CANCELLED
    subagentStateRegistry.ingestMadokaStatus(child, 'cancelled')
    expect(subagentStateRegistry.project(child).isRunning).toBe(false)

    // 同进程新 callback 实例（切 topic/重挂载）收到重复 (childId, runId)。
    const second = setup(first.entities)
    second.callbacks.onRawData(resumedEvent(child, { runId: 'rs-cross-1' }))
    await flush()
    expect(second.smartBlockUpdate, '跨实例重复帧不得再写块').not.toHaveBeenCalled()
    expect(first.entities[blockId].status, '终态块不得被重复帧复活').toBe(MessageBlockStatus.CANCELLED)
    expect(subagentStateRegistry.project(child).isRunning).toBe(false)

    // 新 runId 仍可正常重开（去重只锁同 (childId, runId)，不锁 child）。
    second.callbacks.onRawData(resumedEvent(child, { runId: 'rs-cross-2' }))
    await flush()
    expect(first.entities[blockId].status).toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)
  })
})

describe('W2 replay 判据修正：succeeded 旧块（无 fact）同任务 live start 不复活', () => {
  it('RED：已存在 DONE 块（无 terminal fact）+ 同 task live start ⇒ 按 replay 处理，块保持 DONE', async () => {
    const child = 'child-replay-done'
    const { callbacks, entities, handleBlockTransition } = setup()
    const blockId = seedTerminalBlock(entities, child, {
      status: MessageBlockStatus.DONE,
      metadata: undefined,
      decision: '已完成',
      task: 'sleep 300s'
    })

    callbacks.onRawData(liveStartEvent(child, 'sleep 300s'))
    await flush()

    expect(handleBlockTransition, '同 task replay 不得新建块').not.toHaveBeenCalled()
    expect(entities[blockId].status, '旧成功块不得被重启重发复活为 WRITING').toBe(MessageBlockStatus.DONE)
    expect(subagentStateRegistry.project(child).isRunning).toBe(false)
  })

  it('反事实锚：既有 DONE 块 + 新 task live start ⇒ 真新 run（R8 规则保持，允许重开）', async () => {
    const child = 'child-replay-newtask'
    const { callbacks, entities } = setup()
    const blockId = seedTerminalBlock(entities, child, {
      status: MessageBlockStatus.DONE,
      metadata: undefined,
      decision: '已完成',
      task: 'sleep 300s'
    })

    callbacks.onRawData(liveStartEvent(child, '新任务：写 2000 字'))
    await flush()

    expect(entities[blockId].status, '不同 task ⇒ 真新 run 重开').toBe(MessageBlockStatus.WRITING)
    expect(subagentStateRegistry.project(child).isRunning).toBe(true)
  })
})


