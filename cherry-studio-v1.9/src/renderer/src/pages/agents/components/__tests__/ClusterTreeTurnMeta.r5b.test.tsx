/**
 * f27 R5 第二批 / L1：根回合 meta 纯函数测试（FIX_SPEC2 §B / §D）。
 *
 * 判据（真实数据，不猜测）：
 * - `startedAt` = 最后一条 `role='user'` 消息 `createdAt`；
 * - `endedAt` = 该 user 之后最后一条 assistant 的 `updatedAt ?? createdAt`；
 * - `turnMs` = running ? now - start : end - start；无起点/终点 ⇒ null；
 * - `toolCount` = user 之后消息引用的 `MessageBlockType.TOOL` 块数（之前的工具不计）；
 * - `formatClock` = 本地 HH:MM:SS；`formatDuration` = mm:ss（≥1h → h:mm:ss），非法 ⇒ null。
 *
 * 红先证：每个核心判据都带一条反事实断言（期望抛 AssertionError），证明判据非恒真。
 */
import { describe, expect, it } from 'vitest'

import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'

import { computeRootTurnMeta, formatClock, formatDuration } from '../../hooks/useRootTurnMeta'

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
    topicId: 'agent-session:s1',
    createdAt: input.createdAt,
    updatedAt: input.updatedAt,
    status: 'success',
    blocks: input.blocks ?? []
  }) as Message

const block = (id: string, messageId: string, type: MessageBlockType, content?: string): MessageBlock =>
  ({
    id,
    messageId,
    type,
    createdAt: T0,
    status: MessageBlockStatus.SUCCESS,
    ...(content !== undefined ? { content } : {})
  }) as MessageBlock

const blocksById = (list: MessageBlock[]): Record<string, MessageBlock | undefined> =>
  Object.fromEntries(list.map((item) => [item.id, item]))

describe('R5b computeRootTurnMeta（根回合开始/结束/耗时/工具数）', () => {
  it('无 user 消息 ⇒ 四项全 null（不猜测）', () => {
    const onlyAssistant = message({
      id: 'a0',
      role: 'assistant',
      createdAt: T0,
      updatedAt: T0,
      blocks: ['t0']
    })
    const blocks = blocksById([block('t0', 'a0', MessageBlockType.TOOL)])

    const meta = computeRootTurnMeta([onlyAssistant], blocks, { running: true, now: Date.parse(T0) + 5000 })
    expect(meta.startedAt, '无 user ⇒ 无起点').toBeNull()
    expect(meta.endedAt, '无 user ⇒ 无终点').toBeNull()
    expect(meta.turnMs, '无起点 ⇒ 无耗时').toBeNull()
    expect(meta.toolCount, '无 user 回合 ⇒ 工具数不可判定（null，不报 0 假值）').toBeNull()

    // 红先证（反事实）：若把未归属工具块计入回合，本断言必抛
    expect(() => expect(meta.toolCount).toBe(1)).toThrow()
  })

  it('user + 2 个 TOOL + assistant ⇒ started/ended/turnMs/toolCount 正确；user 之前的工具不计', () => {
    const before = message({ id: 'a-old', role: 'assistant', createdAt: T0, blocks: ['t-old'] })
    const user = message({ id: 'u1', role: 'user', createdAt: T0 })
    const assistant = message({
      id: 'a1',
      role: 'assistant',
      createdAt: '2026-10-24T10:01:00.000',
      updatedAt: '2026-10-24T10:01:30.000',
      blocks: ['t1', 't2', 'txt']
    })
    const blocks = blocksById([
      block('t-old', 'a-old', MessageBlockType.TOOL),
      block('t1', 'a1', MessageBlockType.TOOL),
      block('t2', 'a1', MessageBlockType.TOOL),
      block('txt', 'a1', MessageBlockType.MAIN_TEXT)
    ])

    const meta = computeRootTurnMeta([before, user, assistant], blocks)
    expect(meta.startedAt, 'startedAt = 最后一条 user createdAt').toBe(T0)
    expect(meta.endedAt, 'endedAt = 其后 assistant 的 updatedAt').toBe('2026-10-24T10:01:30.000')
    expect(meta.turnMs, '完成态耗时 = end - start').toBe(90_000)
    expect(meta.toolCount, '只统计 user 之后的 TOOL 块').toBe(2)
    expect(meta.running, '未传 running ⇒ false').toBe(false)

    // 红先证（反事实）：若把 user 之前的工具也计入，本断言必抛
    expect(() => expect(meta.toolCount).toBe(3)).toThrow()
  })

  it('running + 注入 now ⇒ turnMs = now - start（不等待真实时钟）', () => {
    const user = message({ id: 'u1', role: 'user', createdAt: T0 })
    const meta = computeRootTurnMeta([user], {}, { running: true, now: Date.parse(T0) + 42_000 })
    expect(meta.running).toBe(true)
    expect(meta.startedAt).toBe(T0)
    expect(meta.endedAt, 'running 且无 assistant ⇒ 无终点').toBeNull()
    expect(meta.turnMs, 'running 走 now - start').toBe(42_000)
    expect(meta.toolCount, '无块引用 ⇒ 0（真实无工具，不是未知）').toBe(0)

    // 红先证（反事实）：running 若回落到 end-start，本断言必抛
    expect(() => expect(meta.turnMs).toBeNull()).toThrow()
  })

  it('无 user 消息且非 running ⇒ 全 null（空态不伪造）', () => {
    const meta = computeRootTurnMeta([], {})
    expect(meta).toEqual({
      startedAt: null,
      endedAt: null,
      turnMs: null,
      toolCount: null,
      running: false,
      summary: null,
      boundaries: []
    })
  })

  it('summary = 最后一条 user 的 MAIN_TEXT（多块按 \\n 拼接，不截断）', () => {
    const user = message({ id: 'u1', role: 'user', createdAt: T0, blocks: ['t1', 't2', 'tool1'] })
    const longTail = '尾部' + 'x'.repeat(400)
    const blocks = blocksById([
      block('t1', 'u1', MessageBlockType.MAIN_TEXT, '第一块'),
      block('t2', 'u1', MessageBlockType.MAIN_TEXT, longTail),
      block('tool1', 'u1', MessageBlockType.TOOL)
    ])

    const meta = computeRootTurnMeta([user], blocks)
    expect(meta.summary, '多块 MAIN_TEXT 按 \\n 拼接（TOOL 不入摘要）').toBe(`第一块\n${longTail}`)
    expect(meta.summary?.length, '生产侧不截断摘要').toBeGreaterThan(400)
    expect(meta.summary, '不得把 TOOL 块内容/标记混入').not.toContain('tool1')

    // 红先证（反事实）：若只取首块或截断，本断言必抛
    expect(() => expect(meta.summary).toBe('第一块')).toThrow()
  })

  it('summary 只取最后一条 user；更早 user 文本不参与；无文本 ⇒ null', () => {
    const earlyUser = message({ id: 'u0', role: 'user', createdAt: T0, blocks: ['early'] })
    const assistant = message({ id: 'a1', role: 'assistant', createdAt: T0, blocks: ['reply'] })
    const lateUser = message({ id: 'u1', role: 'user', createdAt: T0, blocks: ['late', 'empty'] })
    const blocks = blocksById([
      block('early', 'u0', MessageBlockType.MAIN_TEXT, '更早的提问'),
      block('reply', 'a1', MessageBlockType.MAIN_TEXT, '助手回复'),
      block('late', 'u1', MessageBlockType.MAIN_TEXT, '最新的提问'),
      block('empty', 'u1', MessageBlockType.MAIN_TEXT, '')
    ])

    const meta = computeRootTurnMeta([earlyUser, assistant, lateUser], blocks)
    expect(meta.summary, '只用最后一条 user 的 MAIN_TEXT（空串块跳过）').toBe('最新的提问')

    // 红先证（反事实）：若把更早 user 文本当摘要，本断言必抛
    expect(() => expect(meta.summary).toBe('更早的提问')).toThrow()

    const noText = message({ id: 'u2', role: 'user', createdAt: T0, blocks: ['tool2'] })
    const noTextMeta = computeRootTurnMeta([noText], blocksById([block('tool2', 'u2', MessageBlockType.TOOL)]))
    expect(noTextMeta.summary, '最后 user 无 MAIN_TEXT ⇒ null（不伪造）').toBeNull()

    // 红先证（反事实）：无文本若回落到空串，本断言必抛
    expect(() => expect(noTextMeta.summary).toBe('')).toThrow()
  })

  it('R5-22：`[治理回传]` user 消息跳过（同回合续接），origin/startedAt 取真实 user', () => {
    const user = message({ id: 'u1', role: 'user', createdAt: T0, blocks: ['txt'] })
    const assistant = message({
      id: 'a1',
      role: 'assistant',
      createdAt: '2026-10-24T10:00:30.000',
      updatedAt: '2026-10-24T10:00:40.000'
    })
    const push = message({ id: 'gov', role: 'user', createdAt: '2026-10-24T10:02:00.000', blocks: ['push'] })
    const blocks = blocksById([
      block('txt', 'u1', MessageBlockType.MAIN_TEXT, '真实提问'),
      block('push', 'gov', MessageBlockType.MAIN_TEXT, '[治理回传] GN-004 已完成')
    ])

    const meta = computeRootTurnMeta([user, assistant, push], blocks, { running: false })
    expect(meta.startedAt, '跳过治理回传，起点仍是真实 user').toBe(T0)
    expect(meta.summary, '摘要取真实 user 文本').toBe('真实提问')
    expect(meta.turnMs, '耗时 = 真实回合 end-start（不是 0）').toBe(40_000)
    expect(meta.boundaries.map((b) => b.originInputId), '治理回传不成为回合边界').toEqual(['u1'])

    // 红先证（反事实）：若治理回传被当作新回合，起点会变成 10:02:00、耗时归零
    expect(() => expect(meta.startedAt).toBe('2026-10-24T10:02:00.000')).toThrow()
  })

  it('R5-16：块时间兜底（起点/终点）；倒挂 ⇒ 耗时 null（不伪造 00:00）', () => {
    const user = message({ id: 'u1', role: 'user', createdAt: '', blocks: ['b'] })
    const blocks = blocksById([block('b', 'u1', MessageBlockType.MAIN_TEXT, '起点在块上')])
    const meta = computeRootTurnMeta([user], blocks, { running: true, now: Date.parse(T0) + 5_000 })
    expect(meta.startedAt, '消息无时间 ⇒ 用块 createdAt 兜底').toBe(T0)
    expect(meta.turnMs, 'running 走 now - start').toBe(5_000)

    // 终点兜底：assistant 消息 createdAt 停在回合首条，真实结束时间在最后块。
    const user2 = message({ id: 'u2', role: 'user', createdAt: T0 })
    const assistant2 = message({
      id: 'a2',
      role: 'assistant',
      createdAt: '2026-10-24T10:00:10.000',
      blocks: ['end']
    })
    const endBlock = {
      ...block('end', 'a2', MessageBlockType.MAIN_TEXT, '完成'),
      createdAt: '2026-10-24T10:00:10.000',
      updatedAt: '2026-10-24T10:01:00.000'
    } as MessageBlock
    const stopped = computeRootTurnMeta([user2, assistant2], blocksById([endBlock]))
    expect(stopped.endedAt, '终点取消息/块最大真实时间').toBe('2026-10-24T10:01:00.000')
    expect(stopped.turnMs, '耗时 = 60s（不是 10s）').toBe(60_000)

    const skewed = computeRootTurnMeta([user], blocks, { running: true, now: Date.parse(T0) - 1_000 })
    expect(skewed.turnMs, '时钟倒挂 ⇒ null（不伪造负值/0）').toBeNull()

    // 红先证（反事实）：若终点只看 message.createdAt，本断言必抛；若倒挂回落到 0，本断言必抛
    expect(() => expect(stopped.turnMs).toBe(10_000)).toThrow()
    expect(() => expect(skewed.turnMs).toBe(0)).toThrow()
  })
})

describe('R5b formatClock / formatDuration 边界', () => {
  it('formatClock：本地 HH:MM:SS；空/非法 ⇒ null', () => {
    expect(formatClock('2026-10-24T03:04:05'), '本地时间 HH:MM:SS').toBe('03:04:05')
    expect(formatClock('2026-10-24T23:59:59.900'), '秒截断').toBe('23:59:59')
    expect(formatClock(''), '空串 ⇒ null').toBeNull()
    expect(formatClock(null), 'null ⇒ null').toBeNull()
    expect(formatClock(undefined), 'undefined ⇒ null').toBeNull()
    expect(formatClock('not-a-date'), '非法 ISO ⇒ null').toBeNull()

    // 红先证（反事实）：非法值若被格式化为 00:00:00，本断言必抛
    expect(() => expect(formatClock('not-a-date')).toBe('00:00:00')).toThrow()
  })

  it('formatDuration：mm:ss；≥1h → h:mm:ss；非法/负数/不足 1s ⇒ null', () => {
    expect(formatDuration(null), 'null ⇒ null').toBeNull()
    expect(formatDuration(undefined), 'undefined ⇒ null').toBeNull()
    expect(formatDuration(-1), '负数 ⇒ null').toBeNull()
    expect(formatDuration(Number.NaN), 'NaN ⇒ null').toBeNull()
    // R5-16：<1s 的 00:00 是误导，省略而不是伪造。
    expect(formatDuration(0), '0 ⇒ null（不伪造 00:00）').toBeNull()
    expect(formatDuration(65_000), '65s ⇒ 01:05').toBe('01:05')
    expect(formatDuration(3_599_000), '59:59 边界').toBe('59:59')
    expect(formatDuration(3_600_000), '1h ⇒ 1:00:00').toBe('1:00:00')
    expect(formatDuration(3_661_000), '1h1m1s ⇒ 1:01:01').toBe('1:01:01')

    // 红先证（反事实）：65s 若输出 65:00（未换算），本断言必抛
    expect(() => expect(formatDuration(65_000)).toBe('65:00')).toThrow()
  })
})
