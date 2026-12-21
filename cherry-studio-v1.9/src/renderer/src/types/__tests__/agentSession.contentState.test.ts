/**
 * 2026-11-16 内容面（archived 会话显式标记）——渲染层类型契约。
 *
 * 变更档：.trae/documents/20261116_模块0_会话列表翻页修复.md（§六 内容面小节）
 * 背景（dev-58 实证）：2375 根里 1397 条 content_state='archived'（历史 DB 丢失、无 kernel id），
 * 点击仍会 404。渲染层需按 content_state 做显式标记 ⇒ 该字段必须能被 schema 接受，
 * 且缺失时不得毒化整行（旧行/缺字段 = 未标记）。
 *
 * 判据：可选（缺省通过）/ 两值合法 / 其它值被拒 / List 与 Get 响应继承。
 */
import { describe, expect, it } from 'vitest'

import {
  AgentSessionEntitySchema,
  GetAgentSessionResponseSchema,
  ListAgentSessionsResponseSchema
} from '@renderer/types/agent'

const baseSession = {
  id: 'session-x',
  agent_id: 'agent-a',
  agent_type: 'eureka' as const,
  accessible_paths: ['d:\\eureka_agent'],
  model: 'deepseek-flash',
  created_at: '2026-11-16T00:00:00.000Z',
  updated_at: '2026-11-16T00:00:00.000Z'
}

describe('AgentSessionEntitySchema.content_state（2026-11-16 内容面）', () => {
  it('接受 content_state=archived / available，并保留取值', () => {
    const archived = AgentSessionEntitySchema.parse({ ...baseSession, content_state: 'archived' })
    expect(archived.content_state, 'archived 必须被 schema 保留（否则 UI 无法标记）').toBe('archived')

    const available = AgentSessionEntitySchema.parse({ ...baseSession, content_state: 'available' })
    expect(available.content_state).toBe('available')
  })

  it('缺省通过（optional，不毒化旧行）且解析结果为 undefined', () => {
    const parsed = AgentSessionEntitySchema.safeParse(baseSession)
    expect(parsed.success, '缺 content_state 的旧行必须仍可解析').toBe(true)
    expect(parsed.success && parsed.data.content_state).toBeUndefined()
  })

  it('非法取值被拒（不得静默接受未知状态）', () => {
    const bad = AgentSessionEntitySchema.safeParse({ ...baseSession, content_state: 'ghost' })
    expect(bad.success).toBe(false)
  })

  it('ListAgentSessionsResponseSchema 逐行继承 content_state', () => {
    const parsed = ListAgentSessionsResponseSchema.parse({
      data: [
        { ...baseSession, id: 's-avail', content_state: 'available' },
        { ...baseSession, id: 's-arch', content_state: 'archived' }
      ],
      total: 2,
      limit: 20,
      offset: 0
    })
    expect(parsed.data.map((row) => row.content_state)).toEqual(['available', 'archived'])
  })

  it('GetAgentSessionResponseSchema 继承 content_state（点击路径同一口径）', () => {
    const parsed = GetAgentSessionResponseSchema.parse({ ...baseSession, content_state: 'archived' })
    expect(parsed.content_state).toBe('archived')
  })
})
