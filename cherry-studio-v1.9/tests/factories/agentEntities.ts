/**
 * 契约级 mock 工厂（2026-08-26 策略文档 §四 L2 / Batch 1 A3）
 *
 * 渲染层测试（jsdom 与 Browser Mode）中所有 agent/session 载荷必须经 zod schema
 * 生成：手写 mock 与真实 preload/HTTP payload 形状漂移是已登记的病根
 * （「mock 签名与真实 preload 脱钩」）。工厂内 parse 失败即测试失败，
 * mock 永远不可能漂出消费方契约。
 */

import {
  AgentEntitySchema,
  AgentSessionEntitySchema,
  ChildSessionEntitySchema,
  GetAgentSessionResponseSchema,
  ListAgentSessionsResponseSchema,
  type AgentEntity,
  type AgentSessionEntity,
  type ChildSessionEntity,
  type GetAgentSessionResponse,
  type ListAgentSessionsResponse
} from '@types'

const FIXED_NOW = '2026-01-01T00:00:00.000Z'

export function buildAgentEntity(overrides: Partial<AgentEntity> = {}): AgentEntity {
  return AgentEntitySchema.parse({
    id: 'agent-test',
    type: 'code-agent',
    model: 'test-model',
    accessible_paths: [],
    created_at: FIXED_NOW,
    updated_at: FIXED_NOW,
    ...overrides
  })
}

export function buildAgentSessionEntity(overrides: Partial<AgentSessionEntity> = {}): AgentSessionEntity {
  return AgentSessionEntitySchema.parse({
    id: 'session-test',
    agent_id: 'agent-test',
    agent_type: 'code-agent',
    model: 'test-model',
    accessible_paths: [],
    created_at: FIXED_NOW,
    updated_at: FIXED_NOW,
    ...overrides
  })
}

/**
 * 治理子会话形态（方案C registerChildSession 写入的形态）：
 * eureka 类型、带名字的子会话。parent_session_id 是服务端真实行的额外字段
 * （消费方 schema 未声明，zod 剥离）——调用方可自行附加以模拟服务方全量行。
 */
export function buildGovernanceChildSession(overrides: Partial<AgentSessionEntity> = {}): AgentSessionEntity {
  return buildAgentSessionEntity({
    id: 'session-gov-child',
    agent_type: 'eureka',
    name: 'GN-004 独立核验',
    ...overrides
  })
}

/**
 * 委派区子会话数据源形态（F5：sessions 表 parent_session_id 子行，2026-09-05）。
 * 字段对齐 SessionService.listChildSessions 返回 + 渲染端 ChildSessionEntitySchema。
 */
export function buildChildSessionEntity(overrides: Partial<ChildSessionEntity> = {}): ChildSessionEntity {
  return ChildSessionEntitySchema.parse({
    id: 'session-child-test',
    name: 'Homura',
    agent_session_id: null,
    parent_session_id: 'session-parent-test',
    governance_type: 'homura',
    ...overrides
  })
}

export function buildGetAgentSessionResponse(overrides: Partial<GetAgentSessionResponse> = {}): GetAgentSessionResponse {
  return GetAgentSessionResponseSchema.parse({
    ...buildAgentSessionEntity(),
    ...overrides
  })
}

export function buildListAgentSessionsResponse(
  sessions: AgentSessionEntity[],
  page: { limit?: number; offset?: number } = {}
): ListAgentSessionsResponse {
  return ListAgentSessionsResponseSchema.parse({
    data: sessions,
    total: sessions.length,
    limit: page.limit ?? 20,
    offset: page.offset ?? 0
  })
}
