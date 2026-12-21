/**
 * R9 T3 · H（2026-10-27）：跨回合 usage 装配纯函数（通道 A）。
 *
 * 覆盖（PLAN.md C-3）：
 * - `task_id` 双形态（object / JSON 字符串）+ 非法形态跳过；
 * - 回合归属：按消息顺序落在最后一条非续接 user 之后（turnId = originInputId）；
 * - 创建 origin 保留 + 当前回合复用实例（instanceId ≠ sessionId，nodeId 仍是 sessionId）；
 * - HUD 工时 = usage 区间或 null（**不得用旧 created_at**）；
 * - 非 task 工具 / 非法载荷 / 无边界 ⇒ 空计划（不伪造）。
 *
 * 红先证：每个用例内置反事实断言（期望 AssertionError）；文件级 RED 见 H_REPORT。
 */
import { describe, expect, it } from 'vitest'

import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'

import {
  collectTaskUsages,
  parseTaskIdArgument,
  planHostUsage
} from '../../hooks/useClusterUsageInstances'

const CHILD = 'ses_child_r9_1'

const msg = (id: string, role: 'user' | 'assistant', blocks: string[]): Message =>
  ({ id, role, blocks, createdAt: '2026-10-27T10:00:00.000Z' }) as unknown as Message

const taskBlock = (id: string, args: unknown, createdAt: string): MessageBlock =>
  ({
    id,
    type: MessageBlockType.TOOL,
    toolName: 'task',
    arguments: args,
    createdAt
  }) as unknown as MessageBlock

const textBlock = (id: string, createdAt: string): MessageBlock =>
  ({ id, type: MessageBlockType.MAIN_TEXT, content: 'x', createdAt }) as unknown as MessageBlock

/**
 * R9 G2-U：真实 renderer 形态——`ToolMessageBlock` 从不写顶层 `arguments`，
 * 参数只落在 `metadata.rawMcpToolResponse.arguments`（toolCallbacks.ts L42/L51/L74/L96/L147）。
 */
const metadataTaskBlock = (
  id: string,
  args: unknown,
  createdAt: string,
  tool: { toolName?: string; metadataToolName?: string } = {}
): MessageBlock =>
  ({
    id,
    type: MessageBlockType.TOOL,
    ...(tool.toolName === undefined ? {} : { toolName: tool.toolName }),
    metadata: {
      rawMcpToolResponse: {
        tool: { name: tool.metadataToolName ?? 'task' },
        arguments: args
      }
    },
    createdAt
  }) as unknown as MessageBlock

const BOUNDARIES = [
  { originInputId: 'u1', startedAt: '2026-10-27T10:00:00.000Z', summary: null },
  { originInputId: 'u2', startedAt: '2026-10-27T10:05:00.000Z', summary: null }
] as const

const mustThrow = (fn: () => void): void => {
  let name = ''
  try {
    fn()
  } catch (error) {
    name = (error as Error).name
  }
  expect(name, '红先证：反事实断言必须抛 AssertionError').toBe('AssertionError')
}

describe('parseTaskIdArgument', () => {
  it('object / JSON 字符串 / 裸 id 三种形态', () => {
    expect(parseTaskIdArgument({ task_id: CHILD })).toBe(CHILD)
    expect(parseTaskIdArgument(JSON.stringify({ task_id: CHILD }))).toBe(CHILD)
    expect(parseTaskIdArgument(` ${CHILD} `)).toBe(CHILD)
    mustThrow(() => expect(parseTaskIdArgument({ task_id: CHILD })).toBe('other'))
  })

  it('非法 / 缺失 ⇒ null（不猜）', () => {
    expect(parseTaskIdArgument(null)).toBeNull()
    expect(parseTaskIdArgument(undefined)).toBeNull()
    expect(parseTaskIdArgument({})).toBeNull()
    expect(parseTaskIdArgument({ task_id: '   ' })).toBeNull()
    expect(parseTaskIdArgument('{not-json')).toBeNull()
    expect(parseTaskIdArgument(42)).toBeNull()
    mustThrow(() => expect(parseTaskIdArgument({})).toBe(CHILD))
  })
})

describe('collectTaskUsages', () => {
  const messages = [
    msg('u1', 'user', []),
    msg('a1', 'assistant', ['b1']),
    msg('u2', 'user', []),
    msg('a2', 'assistant', ['b2', 'b3'])
  ]
  const blocks: Record<string, MessageBlock> = {
    b1: taskBlock('b1', { task_id: CHILD }, '2026-10-27T10:00:30.000Z'),
    b2: taskBlock('b2', JSON.stringify({ task_id: CHILD }), '2026-10-27T10:05:30.000Z'),
    b3: taskBlock('b3', { task_id: 'ses_other' }, '2026-10-27T10:05:40.000Z')
  }

  it('按消息顺序归到 last boundary；object + JSON 字符串双形态都收', () => {
    const rows = collectTaskUsages(messages, blocks, BOUNDARIES)
    expect(rows).toHaveLength(3)
    expect(rows[0]).toMatchObject({ childSessionId: CHILD, turnId: 'u1' })
    expect(rows[1]).toMatchObject({ childSessionId: CHILD, turnId: 'u2' })
    expect(rows[2]).toMatchObject({ childSessionId: 'ses_other', turnId: 'u2' })
    expect(Date.parse('2026-10-27T10:00:30.000Z')).toBe(rows[0].atMs)
    mustThrow(() => expect(rows).toHaveLength(2))
  })

  it('非 task 工具 / 非法参数 / 无边界 ⇒ 跳过', () => {
    const mixed: Record<string, MessageBlock> = {
      b1: { ...taskBlock('b1', { task_id: CHILD }, '2026-10-27T10:00:30.000Z'), toolName: 'bash' } as MessageBlock,
      b2: taskBlock('b2', '{oops', '2026-10-27T10:05:30.000Z'),
      b3: textBlock('b3', '2026-10-27T10:05:40.000Z')
    }
    expect(collectTaskUsages(messages, mixed, BOUNDARIES)).toHaveLength(0)
    expect(collectTaskUsages(messages, blocks, [])).toHaveLength(0)
    mustThrow(() => expect(collectTaskUsages(messages, mixed, BOUNDARIES)).toHaveLength(1))
  })
})

describe('planHostUsage', () => {
  const messages = [msg('u1', 'user', []), msg('a1', 'assistant', ['b1']), msg('u2', 'user', []), msg('a2', 'assistant', ['b2'])]
  const blocks: Record<string, MessageBlock> = {
    b1: taskBlock('b1', { task_id: CHILD }, '2026-10-27T10:00:30.000Z'),
    b2: taskBlock('b2', JSON.stringify({ task_id: CHILD }), '2026-10-27T10:05:30.000Z')
  }
  const children = [
    { childSessionId: CHILD, createdAtMs: Date.parse('2026-10-27T10:00:10.000Z') }
  ]

  it('origin 保留 + 当前回合复用实例（instanceId≠sessionId；nodeId 仍是 sessionId）', () => {
    const plan = planHostUsage({ messages, blocksById: blocks, boundaries: [...BOUNDARIES], children })
    expect(plan.currentTurnOrigin).toBe('u2')
    expect(plan.currentReuseSessionIds).toEqual([CHILD])
    const annotation = plan.annotations[CHILD]
    expect(annotation, '当前回合复用注记').toBeDefined()
    // CP-V S6 / P-2：`reuse:<本次使用 origin>:<child>`（origin 实例仍锚在创建回合 u1）。
    expect(annotation.instanceId).toBe(`reuse:u2:${CHILD}`)
    expect(annotation.instanceId).not.toBe(annotation.sessionId)
    expect(annotation.sessionId).toBe(CHILD)
    expect(plan.usageInstanceCount).toBe(1)
    // origin 实例仍在（不迁移、不改写）
    const origin = plan.instances.find((instance) => instance.instanceId === CHILD)
    expect(origin?.usageOriginInputId).toBe('u1')
    mustThrow(() => expect(annotation.instanceId).toBe(CHILD))
  })

  it('HUD 工时 = usage 区间或 null（不得用旧 created_at）', () => {
    const plan = planHostUsage({ messages, blocksById: blocks, boundaries: [...BOUNDARIES], children })
    const interval = plan.reuseIntervals[CHILD]
    expect(interval, '当前回合复用区间').toBeDefined()
    expect(interval.workTimeMs).toBeNull()
    expect(interval.workTimeMs).not.toBe(0)
    // 反例：若误用 created_at（10:00:10）到回合终点（10:05:00）会得到 290000ms
    expect(() => expect(interval.workTimeMs).toBe(290_000)).toThrow()
  })

  it('同回合多次使用 ⇒ 合并到 origin（不产复用实例）', () => {
    const sameTurnBlocks: Record<string, MessageBlock> = {
      b1: taskBlock('b1', { task_id: CHILD }, '2026-10-27T10:00:30.000Z'),
      b2: taskBlock('b2', { task_id: CHILD }, '2026-10-27T10:01:30.000Z')
    }
    const plan = planHostUsage({
      messages: [msg('u1', 'user', []), msg('a1', 'assistant', ['b1', 'b2'])],
      blocksById: sameTurnBlocks,
      boundaries: [BOUNDARIES[0]],
      children
    })
    expect(plan.currentReuseSessionIds).toEqual([])
    expect(plan.instances).toHaveLength(1)
    expect(plan.instances[0].instanceId).toBe(CHILD)
    expect(plan.instances[0].usageCount).toBe(2)
    mustThrow(() => expect(plan.currentReuseSessionIds).toEqual([CHILD]))
  })

  it('无边界 / 无 usage ⇒ 无注记（不伪造当前回合复用）', () => {
    expect(planHostUsage({ messages, blocksById: {}, boundaries: [], children }).usageInstanceCount).toBe(0)
    const plan = planHostUsage({ messages, blocksById: {}, boundaries: [...BOUNDARIES], children })
    expect(plan.annotations).toEqual({})
    expect(plan.currentReuseSessionIds).toEqual([])
    expect(plan.usageInstanceCount).toBe(0)
    mustThrow(() => expect(plan.annotations[CHILD]).toBeDefined())
  })
})

/**
 * R9 G2-U（2026-10-27）：真实 renderer usage 形态 + origin 显式 unassigned。
 *
 * 根因：`ToolMessageBlock` 真实写入路径只把参数放进 `metadata.rawMcpToolResponse.arguments`；
 * 旧 `argumentOf()` 只读顶层 `arguments ?? input` ⇒ 永远 null ⇒ usage 恒 0（L-LIVE 实测）。
 */
describe('R9 G2-U：metadata 形态 usage + origin unassigned', () => {
  const CHILD_U = CHILD
  const messages = [
    msg('u1', 'user', []),
    msg('a1', 'assistant', ['b1']),
    msg('u2', 'user', []),
    msg('a2', 'assistant', ['b2'])
  ]
  const children = [{ childSessionId: CHILD_U, createdAtMs: Date.parse('2026-10-27T10:00:10.000Z') }]
  const blocks = {
    b1: metadataTaskBlock('b1', { task_id: CHILD_U }, '2026-10-27T10:00:30.000Z'),
    b2: metadataTaskBlock('b2', JSON.stringify({ task_id: CHILD_U }), '2026-10-27T10:05:30.000Z')
  }

  it('a. 块无顶层 arguments、仅 metadata.rawMcpToolResponse.arguments ⇒ 仍被识别', () => {
    const rows = collectTaskUsages([messages[0], messages[1]], { b1: blocks.b1 }, [BOUNDARIES[0]])
    expect(rows).toHaveLength(1)
    expect(rows[0]).toMatchObject({ childSessionId: CHILD_U, turnId: 'u1' })
    expect(rows[0].atMs).toBe(Date.parse('2026-10-27T10:00:30.000Z'))
    mustThrow(() => expect(rows).toHaveLength(0))
  })

  it('b. late fill 两跑：metadata 参数先空后补齐 ⇒ usage 0→1（判据非恒真）', () => {
    const emptyBlocks = { b1: metadataTaskBlock('b1', {}, '2026-10-27T10:00:30.000Z') }
    const filledBlocks = { b1: metadataTaskBlock('b1', { task_id: CHILD_U }, '2026-10-27T10:00:30.000Z') }
    const scope = [messages[0], messages[1]] as const
    const beforeRows = collectTaskUsages(scope, emptyBlocks, [BOUNDARIES[0]])
    const afterRows = collectTaskUsages(scope, filledBlocks, [BOUNDARIES[0]])
    const before = planHostUsage({
      messages: scope,
      blocksById: emptyBlocks,
      boundaries: [BOUNDARIES[0]],
      children
    })
    const after = planHostUsage({
      messages: scope,
      blocksById: filledBlocks,
      boundaries: [BOUNDARIES[0]],
      children
    })
    // 纯函数 usage 行：空参数 ⇒ 0 行；补齐后 ⇒ 1 行（同序列、同边界）。
    expect(beforeRows).toHaveLength(0)
    expect(afterRows).toHaveLength(1)
    // 计划层 usage 计数（origin 实例始终存在，因为 children 显式给了创建证据）。
    const usageCountOf = (plan: ReturnType<typeof planHostUsage>): number =>
      plan.instances.reduce((sum, instance) => sum + instance.usageCount, 0)
    expect(before.instances).toHaveLength(1)
    expect(usageCountOf(before)).toBe(0)
    expect(after.instances).toHaveLength(1)
    expect(usageCountOf(after)).toBe(1)
    // 两跑不同值（块更新后重算 ⇒ 后补齐可见）。
    expect(usageCountOf(after)).not.toBe(usageCountOf(before))
    // 两跑制：两侧错误期望都必须抛（证明判据有区分力、非恒真）。
    mustThrow(() => expect(usageCountOf(before)).toBe(1))
    mustThrow(() => expect(usageCountOf(after)).toBe(0))
  })

  it('c. metadata 内 object / JSON 字符串双形态都收（toolName 仅 metadata.tool.name）', () => {
    const rows = collectTaskUsages(messages, blocks, [...BOUNDARIES])
    expect(rows).toHaveLength(2)
    expect(rows.map((row) => row.turnId)).toEqual(['u1', 'u2'])
    expect(rows.every((row) => row.childSessionId === CHILD_U)).toBe(true)
    expect(rows[1].atMs).toBe(Date.parse('2026-10-27T10:05:30.000Z'))
    mustThrow(() => expect(rows).toHaveLength(1))
  })

  it('d. 同回合 2 个 task 块 ⇒ 合并为 1 个复用实例（usageCount=2），复用 child 仍 1', () => {
    const blocksMany = {
      b1: metadataTaskBlock('b1', { task_id: CHILD_U }, '2026-10-27T10:00:30.000Z'),
      b2: metadataTaskBlock('b2', { task_id: CHILD_U }, '2026-10-27T10:05:10.000Z'),
      b3: metadataTaskBlock('b3', JSON.stringify({ task_id: CHILD_U }), '2026-10-27T10:05:40.000Z')
    }
    const plan = planHostUsage({
      messages: [
        msg('u1', 'user', []),
        msg('a1', 'assistant', ['b1']),
        msg('u2', 'user', []),
        msg('a2', 'assistant', ['b2', 'b3'])
      ],
      blocksById: blocksMany,
      boundaries: [...BOUNDARIES],
      children
    })
    const reuseInstances = plan.instances.filter((instance) => instance.instanceId.startsWith('reuse:'))
    expect(reuseInstances).toHaveLength(1)
    expect(reuseInstances[0].instanceId).toBe(`reuse:u2:${CHILD_U}`)
    expect(reuseInstances[0].usageCount).toBe(2)
    // 总实例 = origin(u1) + 1 个复用实例；当前回合被复用 child 仍只有 1 个。
    expect(plan.instances).toHaveLength(2)
    expect(plan.currentReuseSessionIds).toEqual([CHILD_U])
    mustThrow(() => expect(plan.currentReuseSessionIds).toHaveLength(2))
    mustThrow(() => expect(reuseInstances[0].usageCount).toBe(1))
  })

  it('e. 旧 created_at 复用：origin 仍在 u1；工时不得等于 u2.start - child.createdAt', () => {
    const plan = planHostUsage({ messages, blocksById: blocks, boundaries: [...BOUNDARIES], children })
    const origin = plan.instances.find((instance) => instance.instanceId === CHILD_U)
    expect(origin?.usageOriginInputId).toBe('u1')
    expect(plan.annotations[CHILD_U].instanceId).toBe(`reuse:u2:${CHILD_U}`)
    const interval = plan.reuseIntervals[CHILD_U]
    expect(interval).toBeDefined()
    const forbidden = Date.parse('2026-10-27T10:05:00.000Z') - Date.parse('2026-10-27T10:00:10.000Z')
    expect(forbidden).toBe(290_000)
    // 只允许 null 或真实 usage 区间，禁止 created_at → 回合起点 的伪工时。
    expect(interval.workTimeMs !== null && interval.workTimeMs === forbidden).toBe(false)
    mustThrow(() => expect(interval.workTimeMs).toBe(forbidden))
  })

  it('f. 创建 origin 不可解析 ⇒ 显式 unassigned，不产实例（绝不冒充当前回合）', () => {
    const earlyChildren = [
      { childSessionId: CHILD_U, createdAtMs: Date.parse('2026-10-27T09:00:00.000Z') }
    ]
    const plan = planHostUsage({
      messages,
      blocksById: blocks,
      boundaries: [...BOUNDARIES],
      children: earlyChildren
    })
    // 显式 unassigned：不得把复用回合冒充创建 origin。
    expect(plan.unassignedUsageChildIds).toEqual([CHILD_U])
    expect(plan.instances.filter((instance) => instance.instanceId === CHILD_U)).toHaveLength(0)
    // 解耦（GN-004 r7 P1-2）：reuse 实例仍按本次使用回合生成，不被 origin 缺失吞掉。
    expect(plan.instances.map((instance) => instance.instanceId)).toEqual([
      `reuse:u1:${CHILD_U}`,
      `reuse:u2:${CHILD_U}`
    ])
    expect(plan.instances.every((instance) => instance.childSessionId === CHILD_U)).toBe(true)
    expect(plan.currentReuseSessionIds).toEqual([CHILD_U])
    expect(plan.annotations[CHILD_U].instanceId).toBe(`reuse:u2:${CHILD_U}`)
    expect(plan.usageInstanceCount).toBe(1)
    mustThrow(() => expect(plan.currentReuseSessionIds).toEqual([]))
    mustThrow(() => expect(plan.unassignedUsageChildIds).toEqual([]))
  })

  it('g. unassignedUsageChildIds 空数组 ⇒ 既有语义不受影响', () => {
    const plan = planHostUsage({ messages, blocksById: blocks, boundaries: [...BOUNDARIES], children })
    expect(plan.unassignedUsageChildIds).toEqual([])
    expect(plan.currentReuseSessionIds).toEqual([CHILD_U])
    expect(plan.annotations[CHILD_U].instanceId).toBe(`reuse:u2:${CHILD_U}`)
    expect(plan.instances.find((instance) => instance.instanceId === CHILD_U)?.usageOriginInputId).toBe('u1')
    mustThrow(() => expect(plan.unassignedUsageChildIds).toEqual([CHILD_U]))
  })

  it('h2. F39-LIVE-1b：turn2 arguments={} 时从 task response `<task id=ses_*>` 取 child（核 id → cherry）', () => {
    const KERNEL = 'ses_e4e925315ffeFZ50XyOdnl6q0N'
    const CHERRY = 'session_1793978118441_d9mfzv4eu'
    const responseTaskBlock = (
      id: string,
      response: string | undefined,
      createdAt: string,
      args: unknown
    ): MessageBlock =>
      ({
        id,
        type: MessageBlockType.TOOL,
        toolName: 'task',
        metadata: {
          rawMcpToolResponse: {
            tool: { name: 'task' },
            arguments: args,
            ...(response === undefined ? {} : { response })
          }
        },
        createdAt
      }) as unknown as MessageBlock
    const liveMessages = [
      msg('u1', 'user', []),
      msg('a1', 'assistant', ['b1']),
      msg('u2', 'user', []),
      msg('a2', 'assistant', ['b2'])
    ]
    const liveBlocks = {
      // turn1 新 spawn：arguments 无 task_id，response 未持久化（真实 live 形态）
      b1: responseTaskBlock('b1', undefined, '2026-10-27T10:00:30.000Z', { description: 'spawn' }),
      // turn2 续接：arguments 被清空 {}，只有 response 携带 child 核 id（真实 live 形态）
      b2: responseTaskBlock(
        'b2',
        '<task id="' + KERNEL + '" state="completed">\n<task_result>OK</task_result>\n</task>',
        '2026-10-27T10:05:30.000Z',
        {}
      )
    }
    const liveChildren = [
      {
        childSessionId: CHERRY,
        kernelSessionId: KERNEL,
        createdAtMs: Date.parse('2026-10-27T10:00:10.000Z')
      }
    ]
    const rows = collectTaskUsages(liveMessages, liveBlocks, [...BOUNDARIES])
    // 修复前：response 未被读取 ⇒ 0 行（红先证）。
    expect(rows).toHaveLength(1)
    expect(rows[0]).toMatchObject({ childSessionId: KERNEL, turnId: 'u2' })
    const plan = planHostUsage({
      messages: liveMessages,
      blocksById: liveBlocks,
      boundaries: [...BOUNDARIES],
      children: liveChildren
    })
    // 核 id → cherry：origin 锚在创建回合（createdAt 落 u1），当前回合产生 reuse 实例。
    expect(plan.currentReuseSessionIds).toEqual([CHERRY])
    expect(plan.annotations[CHERRY].instanceId).toBe(`reuse:u2:${CHERRY}`)
    expect(plan.annotations[CHERRY].sessionId).toBe(CHERRY)
    mustThrow(() => expect(plan.currentReuseSessionIds).toEqual([]))
    mustThrow(() => expect(plan.annotations[CHERRY].instanceId).toBe(`reuse:u2:${KERNEL}`))
  })

  it('h. 顶层空 arguments / 空字符串不得遮蔽 metadata（GN-004 r7 P2-1）', () => {
    const shadowed = {
      b1: {
        ...metadataTaskBlock('b1', { task_id: CHILD_U }, '2026-10-27T10:00:30.000Z'),
        arguments: {}
      } as unknown as MessageBlock,
      b2: {
        ...metadataTaskBlock('b2', { task_id: CHILD_U }, '2026-10-27T10:05:30.000Z'),
        arguments: ''
      } as unknown as MessageBlock
    }
    const rows = collectTaskUsages(messages, shadowed, [...BOUNDARIES])
    expect(rows).toHaveLength(2)
    expect(rows.map((row) => row.childSessionId)).toEqual([CHILD_U, CHILD_U])
    mustThrow(() => expect(rows).toHaveLength(1))
  })
})
