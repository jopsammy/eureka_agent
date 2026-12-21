// F17 R6-St2 a2：克隆缓存身份稳定性单测（含消融红侧 = 判据区分力证明）。
//
// 目标（St1b 定谳根因）：getGroupedMessages 逐消息克隆必须在「消息对象与位次不变」时
// **复用同一克隆体**，否则下游 memo 链（MessageItem→MessageContent→MessageBlockRenderer）
// 被逐环击穿 ⇒ 全消息扇出重渲染。
// 红先证：G3 用消融开关（__st2_ablate_a2）走旧行为，断言身份不稳定——证明 G1 断言
// 具有区分力（非恒真）。
import type { Message } from '@renderer/types/newMessage'
import { afterEach, describe, expect, it } from 'vitest'

import { filterUsefulMessages, getGroupedMessages } from '../filters'

const mk = (id: string, extra: Partial<Message> = {}): Message =>
  ({ id, role: 'assistant', blocks: [], ...extra }) as unknown as Message

afterEach(() => {
  delete (globalThis as { __st2_ablate_a2?: boolean }).__st2_ablate_a2
})

const firstOf = (groups: ReturnType<typeof getGroupedMessages>): (Message & { index: number })[] =>
  Object.values(groups)[0]

describe('F17 R6-St2 a2 clone 身份稳定性', () => {
  it('G1 同 (message,index) 两次分组 ⇒ 逐引用复用（memo 链可拦）', () => {
    const m1 = mk('a')
    const m2 = mk('b')
    const g1 = getGroupedMessages([m1, m2])
    const g2 = getGroupedMessages([m1, m2])
    const a1 = Object.values(g1)
    const a2 = Object.values(g2)
    expect(a2.length).toBe(a1.length)
    expect(a2[0][0]).toBe(a1[0][0])
    expect(a2[1][0]).toBe(a1[1][0])
  })

  it('G2 消息对象变化（store 更新）⇒ 新克隆（真更新不被缓存吞掉）', () => {
    const m1 = mk('a')
    const g1 = getGroupedMessages([m1])
    const m1b = { ...m1 } as Message // 新对象 = 模拟 entity 替换
    const g2 = getGroupedMessages([m1b])
    expect(firstOf(g2)[0]).not.toBe(firstOf(g1)[0])
  })

  it('G3 消融侧红对照：__st2_ablate_a2=true ⇒ 每次全新克隆（证判据有区分力）', () => {
    ;(globalThis as { __st2_ablate_a2?: boolean }).__st2_ablate_a2 = true
    const m1 = mk('a')
    const g1 = getGroupedMessages([m1])
    const g2 = getGroupedMessages([m1])
    expect(firstOf(g2)[0]).not.toBe(firstOf(g1)[0]) // 旧行为：身份不稳定（G1 的反面）
  })

  it('G4 位次变化 ⇒ 新克隆且 index 语义保留', () => {
    const m1 = mk('a')
    const m2 = mk('b')
    const g1 = getGroupedMessages([m1, m2])
    const g2 = getGroupedMessages([m2, m1]) // m1 的 index 0 → 1
    const a1 = Object.values(g1).flat()
    const a2 = Object.values(g2).flat()
    const oldM1 = a1.find((x) => x.id === 'a')!
    const newM1 = a2.find((x) => x.id === 'a')!
    expect(newM1).not.toBe(oldM1)
    expect(newM1.index).toBe(1)
  })

  it('G5 filterUsefulMessages 回归护栏：仍按原引用工作（分组克隆不污染过滤语义）', () => {
    const ask = 'ask-1'
    const useful = mk('u1', { askId: ask, useful: true, role: 'assistant' } as Partial<Message>)
    const other = mk('u2', { askId: ask, role: 'assistant' } as Partial<Message>)
    const out = filterUsefulMessages([useful, other])
    expect(out.length).toBe(1)
    expect(out[0]).toBe(useful) // 返回原引用（非克隆体）
  })
})
