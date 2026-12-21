/**
 * f27 R5 第二批 / L1：子会话详情（任务 / 汇报 / 工具数 / 耗时）测试（FIX_SPEC2 §B / §D）。
 *
 * 判据（真实消息，不猜测）：
 * - `task` = 第一条 user 消息的 MAIN_TEXT 块内容（多块按行拼接）；
 * - `report` = 最后一条 assistant 消息的 MAIN_TEXT 块内容；
 * - `tools` = 全部消息引用的 TOOL 块计数；
 * - `elapsedMs` = 第一条 user createdAt → 最后一条 assistant `updatedAt ?? createdAt`；running ⇒ now - start；
 * - 日期非法 ⇒ 耗时 null（不伪造）；hook 读取失败 ⇒ `status='error'` + 显式错误串，**不抛**。
 *
 * 红先证：核心解析与失败路径各带反事实断言。
 */
import { renderHook, waitFor } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'

import { parseChildSessionDetail, useClusterChildDetail } from '../../hooks/useClusterChildDetail'

const T0 = '2026-10-24T10:00:00.000'

const message = (input: {
  id: string
  role: 'user' | 'assistant'
  createdAt: string
  updatedAt?: string
  blocks?: string[]
}): Message =>
  ({
    id: input.id,
    role: input.role,
    assistantId: 'assistant',
    topicId: 'agent-session:child-1',
    createdAt: input.createdAt,
    updatedAt: input.updatedAt,
    status: 'success',
    blocks: input.blocks ?? []
  }) as Message

const textBlock = (id: string, messageId: string, content: string): MessageBlock =>
  ({
    id,
    messageId,
    type: MessageBlockType.MAIN_TEXT,
    content,
    createdAt: T0,
    status: MessageBlockStatus.SUCCESS
  }) as MessageBlock

const toolBlock = (id: string, messageId: string): MessageBlock =>
  ({
    id,
    messageId,
    type: MessageBlockType.TOOL,
    toolId: 'bash',
    createdAt: T0,
    status: MessageBlockStatus.SUCCESS
  }) as MessageBlock

const FIXTURE = (() => {
  const user = message({ id: 'u1', role: 'user', createdAt: T0, blocks: ['u-txt-1', 'u-txt-2', 'u-tool'] })
  const assistant = message({
    id: 'a1',
    role: 'assistant',
    createdAt: '2026-10-24T10:01:00.000',
    updatedAt: '2026-10-24T10:01:30.000',
    blocks: ['a-txt', 'a-tool-1', 'a-tool-2']
  })
  const blocks: MessageBlock[] = [
    textBlock('u-txt-1', 'u1', '第一条任务描述'),
    textBlock('u-txt-2', 'u1', '第二条任务描述'),
    toolBlock('u-tool', 'u1'),
    textBlock('a-txt', 'a1', '最终汇报内容'),
    toolBlock('a-tool-1', 'a1'),
    toolBlock('a-tool-2', 'a1')
  ]
  return { messages: [user, assistant], blocks }
})()

describe('R5b parseChildSessionDetail（任务 / 汇报 / 工具 / 耗时）', () => {
  it('1 user（2 MAIN_TEXT）+ assistant（1 MAIN_TEXT）+ 3 TOOL ⇒ 任务拼接 / 汇报 / 工具数 / 耗时', () => {
    const parsed = parseChildSessionDetail(FIXTURE.messages, FIXTURE.blocks)

    expect(parsed.task, '任务 = 第一条 user 的 MAIN_TEXT 拼接').toBe('第一条任务描述\n第二条任务描述')
    expect(parsed.report, '汇报 = 最后一条 assistant 的 MAIN_TEXT').toBe('最终汇报内容')
    expect(parsed.tools, '工具数 = 全部消息 TOOL 块计数').toBe(3)
    expect(parsed.startedAt, 'startedAt = 第一条 user createdAt').toBe(T0)
    expect(parsed.endedAt, 'endedAt = 最后 assistant 的 updatedAt').toBe('2026-10-24T10:01:30.000')
    expect(parsed.elapsedMs, 'elapsedMs = end - start').toBe(90_000)

    // 红先证（反事实）：若把首条 user 的两个文本块只取第一个，本断言必抛
    expect(() => expect(parsed.task).toBe('第一条任务描述')).toThrow()
    // 红先证（反事实）：若工具数只算 assistant 一侧，本断言必抛
    expect(() => expect(parsed.tools).toBe(2)).toThrow()
  })

  it('消息数组为 newest-first 时仍按时间序取 first user / last assistant（真实载荷实测形态）', () => {
    const reversed = [...FIXTURE.messages].reverse()
    const parsed = parseChildSessionDetail(reversed, FIXTURE.blocks)
    expect(parsed.task, '任务仍取时间最早 user').toBe('第一条任务描述\n第二条任务描述')
    expect(parsed.report, '汇报仍取时间最晚 assistant 的 MAIN_TEXT').toBe('最终汇报内容')
    expect(parsed.elapsedMs, '耗时仍 = 最晚 assistant - 最早 user').toBe(90_000)

    const unsorted = parseChildSessionDetail(FIXTURE.messages, FIXTURE.blocks)
    expect(parsed.task).toBe(unsorted.task)
    expect(parsed.report).toBe(unsorted.report)
    expect(() => expect(parsed.elapsedMs).toBe(26)).toThrow()
  })

  it('核侧合并 assistant（message.createdAt 在回合首、末块在结尾）⇒ 汇报取末块、耗时按块真实结束', () => {
    const user = message({ id: 'mu', role: 'user', createdAt: '2026-10-24T09:00:00.000', blocks: ['mu-t'] })
    const assistant = message({
      id: 'ma',
      role: 'assistant',
      createdAt: '2026-10-24T09:00:00.100',
      blocks: ['ma-tool', 'ma-text']
    })
    const blocks: MessageBlock[] = [
      textBlock('mu-t', 'mu', '任务原文'),
      { ...toolBlock('ma-tool', 'ma'), createdAt: '2026-10-24T09:00:00.100' } as MessageBlock,
      { ...textBlock('ma-text', 'ma', '末块汇报'), createdAt: '2026-10-24T09:01:30.000' } as MessageBlock
    ]
    const parsed = parseChildSessionDetail([user, assistant], blocks)
    expect(parsed.report, '汇报必须来自末块 MAIN_TEXT').toBe('末块汇报')
    expect(parsed.endedAt, '结束时间取块的真实 createdAt').toBe('2026-10-24T09:01:30.000')
    expect(parsed.elapsedMs, '耗时 = 90s（不是 message.createdAt 的 0.1s）').toBe(90_000)
    expect(() => expect(parsed.elapsedMs).toBe(0)).toThrow()
  })

  it('running + 注入 now ⇒ elapsedMs = now - start（走时口径）', () => {
    const parsed = parseChildSessionDetail(FIXTURE.messages, FIXTURE.blocks, {
      running: true,
      now: Date.parse(T0) + 5_000
    })
    expect(parsed.elapsedMs, 'running 走 now - start').toBe(5_000)
    expect(parsed.endedAt, 'endingAt 仍取已有 assistant 终值（真实存在即可）').toBe('2026-10-24T10:01:30.000')

    // 红先证（反事实）：running 若仍回落到 end-start，本断言必抛
    expect(() => expect(parsed.elapsedMs).toBe(90_000)).toThrow()
  })

  it('空消息 ⇒ task/report/elapsed/start/end 全 null；工具数 0（真实无工具）', () => {
    const parsed = parseChildSessionDetail([], [])
    expect(parsed.task).toBeNull()
    expect(parsed.report).toBeNull()
    expect(parsed.tools, '无消息 ⇒ 0（不是未知）').toBe(0)
    expect(parsed.elapsedMs).toBeNull()
    expect(parsed.startedAt).toBeNull()
    expect(parsed.endedAt).toBeNull()

    // 红先证（反事实）：空态若编造任务文本，本断言必抛
    expect(() => expect(parsed.task).toBe('第一条任务描述')).toThrow()
  })

  it('日期非法 ⇒ elapsedMs null（不伪造耗时）', () => {
    const user = message({ id: 'u1', role: 'user', createdAt: 'bad-date', blocks: ['u-txt'] })
    const assistant = message({ id: 'a1', role: 'assistant', createdAt: 'also-bad', blocks: ['a-txt'] })
    const parsed = parseChildSessionDetail(
      [user, assistant],
      [textBlock('u-txt', 'u1', '任务'), textBlock('a-txt', 'a1', '汇报')]
    )
    expect(parsed.task).toBe('任务')
    expect(parsed.report).toBe('汇报')
    expect(parsed.elapsedMs, '非法日期 ⇒ null').toBeNull()
  })
})

describe('R8 P 汇报来源（多 assistant / 末条空正文）', () => {
  it('末条 assistant 无正文时回溯最后一条有正文的 assistant（有向上信息不得误判为空）', () => {
    const u1 = message({ id: 'u1', role: 'user', createdAt: '2026-10-25T09:00:00.000', blocks: ['u1-t'] })
    const a1 = message({ id: 'a1', role: 'assistant', createdAt: '2026-10-25T09:01:00.000', blocks: ['a1-t'] })
    const u2 = message({ id: 'u2', role: 'user', createdAt: '2026-10-25T09:02:00.000', blocks: ['u2-t'] })
    const a2 = message({ id: 'a2', role: 'assistant', createdAt: '2026-10-25T09:03:00.000', blocks: ['a2-tool'] })
    const blocks: MessageBlock[] = [
      textBlock('u1-t', 'u1', '首轮任务'),
      textBlock('a1-t', 'a1', '首轮真实汇报'),
      textBlock('u2-t', 'u2', '重激活后的新任务'),
      toolBlock('a2-tool', 'a2')
    ]

    const parsed = parseChildSessionDetail([u1, a1, u2, a2], blocks)
    expect(parsed.report, '末条 assistant 只有工具块，不得抹掉更早真实汇报').toBe('首轮真实汇报')
    expect(() => expect(parsed.report).toBeNull()).toThrow()
  })

  it('末条 assistant 有正文时仍取末条（不会回退到旧回合汇报）', () => {
    const u1 = message({ id: 'u1', role: 'user', createdAt: '2026-10-25T09:00:00.000', blocks: ['u1-t'] })
    const a1 = message({ id: 'a1', role: 'assistant', createdAt: '2026-10-25T09:01:00.000', blocks: ['a1-t'] })
    const u2 = message({ id: 'u2', role: 'user', createdAt: '2026-10-25T09:02:00.000', blocks: ['u2-t'] })
    const a2 = message({ id: 'a2', role: 'assistant', createdAt: '2026-10-25T09:03:00.000', blocks: ['a2-t'] })
    const blocks: MessageBlock[] = [
      textBlock('u1-t', 'u1', '首轮任务'),
      textBlock('a1-t', 'a1', '首轮真实汇报'),
      textBlock('u2-t', 'u2', '新任务'),
      textBlock('a2-t', 'a2', '最新真实汇报')
    ]

    const parsed = parseChildSessionDetail([u1, a1, u2, a2], blocks)
    expect(parsed.report, '最新正文优先').toBe('最新真实汇报')
    expect(() => expect(parsed.report).toBe('首轮真实汇报')).toThrow()
  })

  it('无任何 assistant 正文时仍为 null（不得编造）', () => {
    const u = message({ id: 'u', role: 'user', createdAt: '2026-10-25T09:00:00.000', blocks: ['u-t'] })
    const a = message({ id: 'a', role: 'assistant', createdAt: '2026-10-25T09:01:00.000', blocks: ['a-tool'] })
    const parsed = parseChildSessionDetail(
      [u, a],
      [textBlock('u-t', 'u', '任务'), toolBlock('a-tool', 'a')]
    )
    expect(parsed.report).toBeNull()
    expect(() => expect(parsed.report).toBe('首轮真实汇报')).toThrow()
  })
})

describe('R5-01 多回合根卡不得混用历史回合', () => {
  it('指定 originInputId 后 task/report/tools/time 全部只取当前回合', () => {
    const u1 = message({ id: 'u1', role: 'user', createdAt: '2026-10-24T10:00:00.000', blocks: ['u1-t'] })
    const a1 = message({
      id: 'a1',
      role: 'assistant',
      createdAt: '2026-10-24T10:01:00.000',
      updatedAt: '2026-10-24T10:01:30.000',
      blocks: ['a1-t']
    })
    const u2 = message({ id: 'u2', role: 'user', createdAt: '2026-10-24T10:02:00.000', blocks: ['u2-t'] })
    const a2 = message({
      id: 'a2',
      role: 'assistant',
      createdAt: '2026-10-24T10:03:00.000',
      updatedAt: '2026-10-24T10:03:30.000',
      blocks: ['a2-t', 'a2-tool']
    })
    const blocks: MessageBlock[] = [
      textBlock('u1-t', 'u1', '第一回合任务'),
      textBlock('a1-t', 'a1', '第一回合汇报'),
      { ...toolBlock('a2-tool', 'a2'), toolName: 'bash', arguments: { command: 'echo 2' } } as MessageBlock,
      textBlock('u2-t', 'u2', '第二回合任务'),
      textBlock('a2-t', 'a2', '第二回合汇报')
    ]
    const parsed = parseChildSessionDetail([u1, a1, u2, a2], blocks, { originInputId: 'u2' })
    expect(parsed.task).toBe('第二回合任务')
    expect(parsed.report).toBe('第二回合汇报')
    expect(parsed.tools).toBe(1)
    expect(parsed.startedAt).toBe('2026-10-24T10:02:00.000')
    expect(parsed.endedAt).toBe('2026-10-24T10:03:30.000')
    expect(parsed.elapsedMs).toBe(90_000)
    expect(parsed.lastTool).toContain('bash')

    // 红先证：不传 origin 时旧口径会把第一回合 task + 第二回合 report 混在一张卡。
    const mixed = parseChildSessionDetail([u1, a1, u2, a2], blocks)
    expect(mixed.task).toBe('第一回合任务')
    expect(mixed.report).toBe('第二回合汇报')
    expect(() => expect(mixed.task).toBe('第二回合任务')).toThrow()
  })
})

describe('R5b useClusterChildDetail（injected load；失败不抛）', () => {
  it('load resolve ⇒ status=ready + source=message + 解析结果', async () => {
    const load = async () => ({ messages: FIXTURE.messages, blocks: FIXTURE.blocks })
    const { result } = renderHook(() =>
      useClusterChildDetail('child-1', { load, running: true, now: Date.parse(T0) + 5_000 })
    )

    await waitFor(() => expect(result.current.status).toBe('ready'))
    expect(result.current.source).toBe('message')
    expect(result.current.error).toBeNull()
    expect(result.current.task).toContain('第一条任务描述')
    expect(result.current.report).toBe('最终汇报内容')
    expect(result.current.tools).toBe(3)
    expect(result.current.elapsedMs, 'running now 注入生效').toBe(5_000)
  })

  it('load reject ⇒ status=error + 显式错误串（不抛、不伪装 ready）', async () => {
    const load = async () => {
      throw new Error('boom')
    }
    const { result } = renderHook(() => useClusterChildDetail('child-2', { load }))

    await waitFor(() => expect(result.current.status).toBe('error'))
    expect(result.current.error, '错误串必须显式可读').toContain('boom')
    expect(result.current.task, '失败时不得伪造任务').toBeNull()
    expect(result.current.report, '失败时不得伪造汇报').toBeNull()
    expect(result.current.tools, '失败时不得伪造工具数').toBeNull()
    expect(result.current.source, '失败时无来源').toBeNull()

    // 红先证（反事实）：失败若被静默吞掉（status 保持 ready/idle），本断言必抛
    expect(() => expect(result.current.status).toBe('ready')).toThrow()
  })

  it('null id / disabled ⇒ status=idle 且全 null（不发起读取）', () => {
    const load = async () => ({ messages: FIXTURE.messages, blocks: FIXTURE.blocks })
    const { result } = renderHook(() => useClusterChildDetail(null, { load }))
    expect(result.current.status).toBe('idle')
    expect(result.current.task).toBeNull()
    expect(result.current.error).toBeNull()
  })
})
