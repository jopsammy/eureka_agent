/**
 * AgentApiClient zod 契约测试（2026-08-26 策略文档 Batch 1 A1）
 *
 * 背景：2026-08-26 S3b ④a 活测中，主进程 registerChildSession 少写一个字段
 * （accessible_paths），一条治理子会话行毒化整个 listSessions 响应，
 * 渲染端报「获取会话失败」13 连发。该逃逸的根因是 HTTP 边界上
 * 「生产者输出 ↔ 消费者 schema」无人钉住。本文件把这条边界钉死：
 * 合法载荷（含治理子会话形态）必须过，毒化载荷必须在边界被拒。
 *
 * 2026-09-27 逐行容错防毒化（变更档 20260927_模块0_zod逐行容错防毒化.md；
 * ledger/33 §二 E4 方向④ + §五 E4 判据，人类预批）：
 * 两列表端点（listSessions/listChildSessions）从「整数组 safeParse 一毒全崩」
 * 改为「包络 fail-closed + 行级隔离剔除 + warn 留痕」——毒化行仍在边界被拒，
 * 但拒绝粒度从整列降为单行，健康行照常返回；getSession 单行严格校验维持不变。
 */

import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ZodError } from 'zod'

import { ChildSessionEntitySchema } from '@renderer/types'

import {
  buildAgentSessionEntity,
  buildChildSessionEntity,
  buildGetAgentSessionResponse,
  buildGovernanceChildSession
} from '../../../../../tests/factories/agentEntities'
import { AgentApiClient } from '../agent'

const mocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
  put: vi.fn(),
  patch: vi.fn(),
  delete: vi.fn()
}))

// warn 探针：毒化行隔离事件必须可观测（无日志的过滤 = fail-open，判 FAIL）
const loggerMocks = vi.hoisted(() => ({
  info: vi.fn(),
  warn: vi.fn(),
  error: vi.fn(),
  debug: vi.fn(),
  silly: vi.fn()
}))

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => loggerMocks
  }
}))

vi.mock('axios', () => ({
  default: {
    create: vi.fn(() => ({
      get: mocks.get,
      post: mocks.post,
      put: mocks.put,
      patch: mocks.patch,
      delete: mocks.delete
    }))
  },
  isAxiosError: (error: unknown) => Boolean((error as { isAxiosError?: boolean } | undefined)?.isAxiosError)
}))

const createClient = () =>
  new AgentApiClient({ baseURL: 'http://localhost:23333', headers: { Authorization: 'Bearer test-key' } })

describe('AgentApiClient 会话边界契约', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  describe('listSessions', () => {
    it('接受含治理子会话形态的合法数组（服务端额外字段被剥离）', async () => {
      const parent = buildAgentSessionEntity({ id: 's-parent', agent_id: 'agent-a', name: '主会话' })
      const child = buildGovernanceChildSession({ id: 's-child', agent_id: 'agent-a' })
      mocks.get.mockResolvedValue({
        data: {
          // 服务端真实行带 parent_session_id（消费方 schema 未声明，应被 zod 剥离而非报错）
          data: [{ ...parent }, { ...child, parent_session_id: 's-parent' }],
          total: 2,
          limit: 20,
          offset: 0
        }
      })

      const result = await createClient().listSessions('agent-a')

      expect(result.data).toHaveLength(2)
      expect(result.data[1].id).toBe('s-child')
      expect(result.data[1].agent_type).toBe('eureka')
      expect(result.total).toBe(2)
    })

    it('隔离剔除 accessible_paths 缺失的毒化行，健康行照常返回（2026-09-27 逐行容错）', async () => {
      const valid = buildAgentSessionEntity({ id: 's-ok', agent_id: 'agent-a' })
      const poisoned = { ...buildAgentSessionEntity({ id: 's-poison', agent_id: 'agent-a' }), accessible_paths: undefined }
      mocks.get.mockResolvedValue({
        data: { data: [valid, poisoned], total: 2, limit: 20, offset: 0 }
      })

      const result = await createClient().listSessions('agent-a')

      // 独立反查：返回行数 = 输入行数 − 毒化行数（2 输入 − 1 毒化 = 1 返回）
      expect(result.data.map((s) => s.id)).toEqual(['s-ok'])
      expect(result.total).toBe(2)
      // 毒化行隔离事件可观测（warn 留痕，非静默吞没）
      expect(loggerMocks.warn).toHaveBeenCalledTimes(1)
      expect(String(loggerMocks.warn.mock.calls[0][0])).toContain('毒化')
    })

    it('隔离剔除字段类型错误的毒化行（accessible_paths 非数组）', async () => {
      const valid = buildAgentSessionEntity({ id: 's-ok2', agent_id: 'agent-a' })
      const poisoned = { ...buildAgentSessionEntity({ id: 's-poison2', agent_id: 'agent-a' }), accessible_paths: 'not-an-array' }
      mocks.get.mockResolvedValue({
        data: { data: [valid, poisoned], total: 2, limit: 20, offset: 0 }
      })

      const result = await createClient().listSessions('agent-a')

      expect(result.data.map((s) => s.id)).toEqual(['s-ok2'])
      expect(loggerMocks.warn).toHaveBeenCalledTimes(1)
    })

    it('拒绝非数组/缺分页字段的畸形响应（包络 fail-closed 维持）', async () => {
      mocks.get.mockResolvedValue({ data: { data: 'not-an-array' } })
      await expect(createClient().listSessions('agent-a')).rejects.toThrow('Failed to list sessions.')
    })
  })

  describe('listChildSessions（2026-09-27 逐行容错，委派区数据源）', () => {
    it('健康子会话全返回；毒化行（缺 name）隔离剔除 + warn 留痕', async () => {
      const valid1 = buildChildSessionEntity({ id: 'c-ok1', name: 'Homura' })
      const valid2 = buildChildSessionEntity({ id: 'c-ok2', name: 'GN-004 独立核验' })
      const poisoned = { ...buildChildSessionEntity({ id: 'c-poison' }), name: undefined }
      mocks.get.mockResolvedValue({
        data: { data: [valid1, poisoned, valid2], total: 3 }
      })

      const result = await createClient().listChildSessions('agent-a', 's-parent')

      // 独立反查：3 输入 − 1 毒化 = 2 返回，且健康行顺序不变
      expect(result.data.map((c) => c.id)).toEqual(['c-ok1', 'c-ok2'])
      expect(result.total).toBe(3)
      expect(loggerMocks.warn).toHaveBeenCalledTimes(1)
      expect(String(loggerMocks.warn.mock.calls[0][0])).toContain('毒化')
    })

    it('包络畸形（data 非数组）仍整列拒绝（fail-closed 维持）', async () => {
      mocks.get.mockResolvedValue({ data: { data: 'not-an-array' } })
      await expect(createClient().listChildSessions('agent-a', 's-parent')).rejects.toThrow(
        'Failed to list child sessions.'
      )
    })

    it('R3-1 created_at 投影：含/缺两种合法载荷双通过；非法 created_at 双拒绝（防双源漂移）', async () => {
      const withCreatedAt = {
        ...buildChildSessionEntity({ id: 'c-created' }),
        created_at: '2026-10-24T00:00:00.000Z'
      }
      const withoutCreatedAt = buildChildSessionEntity({ id: 'c-no-created' })
      const invalidCreatedAt = { ...buildChildSessionEntity({ id: 'c-bad-created' }), created_at: 123 }

      // ① schema 侧：含/缺 created_at 均合法（可选、向后兼容）；非字符串拒绝。
      expect(ChildSessionEntitySchema.safeParse(withCreatedAt).success).toBe(true)
      expect(ChildSessionEntitySchema.safeParse(withoutCreatedAt).success).toBe(true)
      expect(ChildSessionEntitySchema.safeParse(invalidCreatedAt).success).toBe(false)

      // ② API 边界侧：合法行全返回且 created_at 不被剥离；缺省行不报错；非法行被隔离剔除 + warn。
      mocks.get.mockResolvedValue({
        data: { data: [withCreatedAt, withoutCreatedAt, invalidCreatedAt], total: 3 }
      })
      const result = await createClient().listChildSessions('agent-a', 's-parent')
      expect(result.data.map((c) => c.id)).toEqual(['c-created', 'c-no-created'])
      expect(result.data[0].created_at).toBe('2026-10-24T00:00:00.000Z')
      expect(result.data[1].created_at).toBeUndefined()
      expect(result.total).toBe(3)
      expect(loggerMocks.warn).toHaveBeenCalledTimes(1)

      // 反事实：若 schema 未收录 created_at，则含值样例解不出 created_at（本断言必红）。
      expect(() => expect(result.data[0].created_at).toBeUndefined()).toThrow()
    })
  })

  describe('getSession（校验已启用，见 api/agent.ts 裁决注释）', () => {
    it('对合法会话（含治理子会话形态）返回解析结果', async () => {
      const session = buildGetAgentSessionResponse({ id: 's-child', agent_id: 'agent-a', agent_type: 'eureka' })
      mocks.get.mockResolvedValue({ data: { ...session, parent_session_id: 's-parent' } })

      const result = await createClient().getSession('agent-a', 's-child')

      expect(result.id).toBe('s-child')
      expect(result.accessible_paths).toEqual([])
    })

    it('对 accessible_paths 缺失的毒化行抛 ZodError（与 listSessions 同一契约）', async () => {
      const poisoned = { ...buildGetAgentSessionResponse({ id: 's-poison' }), accessible_paths: undefined }
      mocks.get.mockResolvedValue({ data: poisoned })

      await expect(createClient().getSession('agent-a', 's-poison')).rejects.toBeInstanceOf(ZodError)
    })

    it('响应 id 与请求 id 不一致时抛错', async () => {
      mocks.get.mockResolvedValue({ data: buildGetAgentSessionResponse({ id: 's-other' }) })
      await expect(createClient().getSession('agent-a', 's-mine')).rejects.toThrow('Failed to get session.')
    })

    it('2026-12-22：可选 workspaceKey 经 query 透传（非默认仓目录回退定位）', async () => {
      const session = buildGetAgentSessionResponse({ id: 's-ws', agent_id: 'agent-a', agent_type: 'eureka' })
      mocks.get.mockResolvedValue({ data: session })

      await createClient().getSession('agent-a', 's-ws', 'D:/Repo B')

      const [, config] = mocks.get.mock.calls[0]
      expect(config.params).toMatchObject({ workspaceKey: 'D:/Repo B' })
    })
  })

  describe('D1 来源字段与来源过滤透传（2026-09-25 变更档 子件④渲染层）', () => {
    it('listSessions 保留合法 source 字段值（如 delegation）', async () => {
      const delegated = {
        ...buildAgentSessionEntity({ id: 's-del', agent_id: 'agent-a' }),
        source: 'delegation'
      }
      mocks.get.mockResolvedValue({ data: { data: [delegated], total: 1, limit: 20, offset: 0 } })

      const result = await createClient().listSessions('agent-a')

      expect(result.data[0].source).toBe('delegation')
    })

    it('source 缺失时按 default 兜底为 user（防单行脏数据毒化，data_0004 教训）', async () => {
      // 模拟服务端旧行/脏行缺 source 字段：显式构造无 source 的原始载荷
      const raw = JSON.parse(
        JSON.stringify(buildAgentSessionEntity({ id: 's-nosrc', agent_id: 'agent-a' }))
      ) as Record<string, unknown>
      delete raw.source
      mocks.get.mockResolvedValue({ data: { data: [raw], total: 1, limit: 20, offset: 0 } })

      const result = await createClient().listSessions('agent-a')

      expect(result.data[0].source).toBe('user')
    })

    it('非法 source 值行被隔离剔除（枚举越界 = 毒化行，与 accessible_paths 同一契约口径）', async () => {
      const valid = buildAgentSessionEntity({ id: 's-good', agent_id: 'agent-a' })
      const bad = {
        ...buildAgentSessionEntity({ id: 's-bad', agent_id: 'agent-a' }),
        source: 'alien-origin'
      }
      mocks.get.mockResolvedValue({ data: { data: [valid, bad], total: 2, limit: 20, offset: 0 } })

      const result = await createClient().listSessions('agent-a')

      // 枚举越界行不得流入 UI；健康行不受连坐；隔离事件可观测
      expect(result.data.map((s) => s.id)).toEqual(['s-good'])
      expect(loggerMocks.warn).toHaveBeenCalledTimes(1)
    })

    it('listSessions 透传 includeAllSources 查询参数（truthy 即返回全部来源）', async () => {
      // 回归钉：axios 以 { params: options } 全量透传，本用例钉住参数名口径
      mocks.get.mockResolvedValue({ data: { data: [], total: 0, limit: 20, offset: 0 } })

      await createClient().listSessions('agent-a', { limit: 20, offset: 0, includeAllSources: true })

      const [, config] = mocks.get.mock.calls[0]
      expect(config.params).toMatchObject({ includeAllSources: true })
    })
  })

  describe('updateSession', () => {
    it('对合法响应返回解析结果', async () => {
      const updated = buildGetAgentSessionResponse({ id: 's-1', agent_id: 'agent-a', name: '改名后' })
      mocks.patch.mockResolvedValue({ data: updated })

      const result = await createClient().updateSession('agent-a', { id: 's-1', name: '改名后' })

      expect(result.name).toBe('改名后')
    })

    it('对毒化响应抛 ZodError', async () => {
      mocks.patch.mockResolvedValue({
        data: { ...buildGetAgentSessionResponse({ id: 's-1' }), accessible_paths: undefined }
      })
      await expect(createClient().updateSession('agent-a', { id: 's-1', name: 'x' })).rejects.toBeInstanceOf(ZodError)
    })
  })
})
