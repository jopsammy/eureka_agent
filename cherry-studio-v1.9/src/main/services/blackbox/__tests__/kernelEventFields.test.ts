/**
 * kernelEventFields 单测（2026-09-21 修正调优轮批5，根因① v2 envelope 解包）。
 *
 * 实证（导出包 2026-09-21 23:08）：核 v2 事件形状 = {type, data:{sessionID, status,
 * tokens, cost, finish, agent, model, callID, tool, name…}, id, metadata, durable…}
 * ——载荷全部嵌在 data 内层（opencode-v2-openapi.json），原顶层读取除 type 外恒空
 * （52 条 session.status 摘要恒「状态」无值、step.ended 全部无 tokens/cost/finish）。
 * tap 收到的是混合流：核 v2 事件（envelope 带 data）+ cherry 内部事件（扁平，如
 * subagent-start 顶层带 sessionID——既有实证提取到 ses 短 id）→ 必须两者兼容。
 *
 * 环境注：mock 面对齐 EurekaAgentService.timing.test.ts 先例（SessionService 数据库
 * 绑定 / OpenCodeKernelManager 核进程管理 / apiServer utils——index.ts 装配链的
 * 重依赖），kernelEventFields 本体为纯函数零副作用。
 */
import { describe, expect, it, vi } from 'vitest'

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../../agents/services/SessionService', () => ({
  sessionService: {
    listGateSessions: vi.fn(async () => []),
    registerChildSession: vi.fn(),
    getKernelSessionMapping: vi.fn(() => null)
  }
}))

// index.ts 装配链其余重依赖（WindowService→ThemeService 的 electron 具名导入在
// 外部化链上绕过全局 electron mock；ApiServerService/EurekaAgentService 拉起
// fastify/@sapphire 全家桶）——kernelEventFields 为纯函数，装配链全部替身化。
vi.mock('@main/services/WindowService', () => ({
  windowService: { getMainWindow: vi.fn(() => null) }
}))

vi.mock('../../ApiServerService', () => ({
  apiServerService: { isRunning: vi.fn(() => false) }
}))

vi.mock('../../agents/services/EurekaAgentService', () => ({
  globalEventStream: { tap: vi.fn(), isConnected: true },
  childSessionCoordinator: { getStatus: vi.fn(() => ({ state: 'unknown' })) },
  sessionRelay: { listActiveKernelSessionIds: vi.fn(() => []) }
}))

import { kernelEventFields } from '../index'

const AT = 1_789_980_000_000

describe('kernelEventFields（批5 根因①：v2 envelope + 扁平双兼容）', () => {
  it('v2 envelope session.status：data 内层 sessionID/status 提取（原顶层恒空根治）', () => {
    const f = kernelEventFields({ type: 'session.status', data: { sessionID: 'ses_abc123', status: 'busy' } }, AT)
    expect(f.type).toBe('session.status')
    expect(f.atMs).toBe(AT)
    expect(f.sessionId).toBe('ses_abc123')
    expect(f.status).toBe('busy')
  })

  it('v2 envelope session.next.step.ended：data 内层 finish/cost/tokens{input,output} 提取', () => {
    const f = kernelEventFields(
      {
        type: 'session.next.step.ended',
        id: 'evt_1',
        data: { sessionID: 'ses_abc123', finish: 'stop', cost: 0.0123, tokens: { input: 1200, output: 300 } }
      },
      AT
    )
    expect(f.sessionId).toBe('ses_abc123')
    expect(f.finish).toBe('stop')
    expect(f.cost).toBe(0.0123)
    expect(f.tokensIn).toBe(1200)
    expect(f.tokensOut).toBe(300)
  })

  it('v2 envelope session.next.tool.called：data 内层 callID/tool/agent/model 提取', () => {
    const f = kernelEventFields(
      {
        type: 'session.next.tool.called',
        data: { sessionID: 'ses_abc123', callID: 'call_9', tool: 'bash', agent: 'eureka', model: 'claude-x' }
      },
      AT
    )
    expect(f.callId).toBe('call_9')
    expect(f.toolName).toBe('bash')
    expect(f.agent).toBe('eureka')
    expect(f.model).toBe('claude-x')
  })

  it('扁平事件不回归：cherry 内部事件顶层字段仍提取（subagent-start 先例）', () => {
    const f = kernelEventFields({ type: 'subagent-start', sessionID: 'ses_flat99' }, AT)
    expect(f.type).toBe('subagent-start')
    expect(f.sessionId).toBe('ses_flat99')
    expect(f.status).toBeNull()
  })

  it('双层回退：data 在场但缺字段时顶层兜底；data 非对象不误读', () => {
    const f = kernelEventFields({ type: 'session.status', data: {}, sessionID: 'ses_top1', status: 'idle' }, AT)
    expect(f.sessionId).toBe('ses_top1')
    expect(f.status).toBe('idle')
    const g = kernelEventFields({ type: 'session.status', data: 'not-an-object', sessionID: 'ses_top2', status: 'busy' }, AT)
    expect(g.sessionId).toBe('ses_top2')
    expect(g.status).toBe('busy')
  })

  it('V1 message.updated：data.info.role/id 提取（T9-N6c 派生用；枚举 id/角色非内容字段）', () => {
    const f = kernelEventFields(
      { type: 'message.updated', id: 'evt_x', data: { sessionID: 'ses_u1', info: { id: 'msg_u1', role: 'user' } } },
      AT
    )
    expect(f.sessionId).toBe('ses_u1')
    expect(f.role).toBe('user')
    expect(f.messageId).toBe('msg_u1')
    const g = kernelEventFields(
      { type: 'message.updated', data: { sessionID: 'ses_u2', info: { id: 'msg_a1', role: 'assistant' } } },
      AT
    )
    expect(g.role).toBe('assistant')
  })

  it('缺字段如实缺（null 不编造）；type 缺省 unknown', () => {
    const f = kernelEventFields({}, AT)
    expect(f.type).toBe('unknown')
    expect(f.sessionId).toBeNull()
    expect(f.status).toBeNull()
    expect(f.tokensIn).toBeNull()
    expect(f.cost).toBeNull()
  })
})
