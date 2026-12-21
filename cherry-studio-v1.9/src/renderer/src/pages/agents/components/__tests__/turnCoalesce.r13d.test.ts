/**
 * R13 D 案4 红先证：`coalesceTurnFragments`——渲染层回合合并纯函数。
 *
 * 变更档：.trae/documents/20261011_模块8_R13D_子会话工具正文分组.md。
 * 根因：一个子代理回合（1 user + N assistant step）在 live 流换代/快照 REPLACE 交错下
 * 可裂成 2+ 条 assistant 消息（各带独立消息头 = 人类所见「两次会话」）；核历史构造器
 * 恒把两 user 间的连续 assistant 合并为一条（EurekaAgentService.ts:2280-2449 头注），
 * 渲染层须恢复同一不变量。
 * 判据：相邻且无 user 分隔的 assistant 消息合并为单一消息——blocks 按序拼接、按 id
 * 去重；id/createdAt/askId = 首片段（核回合锚 = round_<首条 record> 同构）；status
 * = 末片段；跨 user 不合并；单片段/非 assistant 保引用（memo 链零击穿）。
 *
 * RED 侧（修前）：本模块不存在 ⇒ 收集期导入失败（红）；GREEN 侧见普通断言。
 */
import { describe, expect, it } from 'vitest'

import type { Message } from '@renderer/types/newMessage'

import { coalesceTurnFragments } from '../turnCoalesce'

const mk = (id: string, role: Message['role'], blocks: string[], extra: Partial<Message> = {}): Message =>
  ({
    id,
    role,
    assistantId: 'agent-a',
    topicId: 'agent-session:s1',
    createdAt: `2026-10-11T00:00:${id.length.toString().padStart(2, '0')}.000Z`,
    status: 'success',
    blocks,
    ...extra
  }) as unknown as Message

describe('R13D coalesceTurnFragments（回合合并）', () => {
  it('T1 碎片合并：同回合两条 assistant（无 user 分隔）⇒ 单消息 + blocks 按序拼接', () => {
    const a1 = mk('a1', 'assistant', ['t1', 'k1'])
    const a2 = mk('a2', 'assistant', ['k2', 't2'])
    const out = coalesceTurnFragments([mk('u1', 'user', ['ub1']), a1, a2])

    expect(out).toHaveLength(2)
    const merged = out[1]
    expect(merged.role).toBe('assistant')
    expect(merged.id, '回合锚 = 首片段 id（核 round_<首条 record> 同构）').toBe('a1')
    expect(merged.createdAt, '回合时间 = 首片段时间（核构造器同口径）').toBe(a1.createdAt)
    expect(merged.blocks, 'blocks 按真实时序拼接').toEqual(['t1', 'k1', 'k2', 't2'])
    expect(merged.status).toBe('success')
  })

  it('T2 块 id 去重：两片段携带同块引用 ⇒ 仅保留首次出现', () => {
    const out = coalesceTurnFragments([
      mk('a1', 'assistant', ['t1', 'k1']),
      mk('a2', 'assistant', ['k1', 't2'])
    ])
    expect(out).toHaveLength(1)
    expect(out[0].blocks).toEqual(['t1', 'k1', 't2'])
  })

  it('T3 跨 user 不合并：两个回合各自完整', () => {
    const a1 = mk('a1', 'assistant', ['t1'])
    const a2 = mk('a2', 'assistant', ['t2'])
    const out = coalesceTurnFragments([mk('u1', 'user', ['ub1']), a1, mk('u2', 'user', ['ub2']), a2])
    expect(out.map((m) => m.id)).toEqual(['u1', 'a1', 'u2', 'a2'])
    expect(out[1]).toBe(a1)
    expect(out[3]).toBe(a2)
  })

  it('T4 单片段与非 assistant 保引用（memo 链零击穿）', () => {
    const u1 = mk('u1', 'user', ['ub1'])
    const a1 = mk('a1', 'assistant', ['t1'])
    const out = coalesceTurnFragments([u1, a1])
    expect(out[0]).toBe(u1)
    expect(out[1]).toBe(a1)
  })

  it('T5 status 取末片段（回合最新相位；运行中碎片 ⇒ processing 保动画诚实）', () => {
    const a1 = mk('a1', 'assistant', ['t1'])
    const a2 = mk('a2', 'assistant', ['t2'], { status: 'processing' as Message['status'] })
    const out = coalesceTurnFragments([a1, a2])
    expect(out).toHaveLength(1)
    expect(out[0].status).toBe('processing')
  })

  it('T6 askId 取首个非空（下游分组键稳定）', () => {
    const a1 = mk('a1', 'assistant', ['t1'])
    const a2 = mk('a2', 'assistant', ['t2'], { askId: 'ask-x' } as Partial<Message>)
    const out = coalesceTurnFragments([a1, a2])
    expect((out[0] as { askId?: string }).askId).toBe('ask-x')
  })

  it('T7 引用稳定性：同组成同引用 ⇒ 输出数组与合并体引用均复用；状态变化 ⇒ 重建', () => {
    const a1 = mk('a1', 'assistant', ['t1'])
    const a2 = mk('a2', 'assistant', ['t2'])
    const input = [mk('u1', 'user', ['ub1']), a1, a2]
    const out1 = coalesceTurnFragments(input)
    const out2 = coalesceTurnFragments(input)
    expect(out2).toBe(out1)
    expect(out2[1]).toBe(out1[1])

    const a2b = mk('a2', 'assistant', ['t2'], { status: 'processing' as Message['status'] })
    const out3 = coalesceTurnFragments([input[0], a1, a2b])
    expect(out3).not.toBe(out1)
    expect(out3[1]).not.toBe(out1[1])
  })
})
