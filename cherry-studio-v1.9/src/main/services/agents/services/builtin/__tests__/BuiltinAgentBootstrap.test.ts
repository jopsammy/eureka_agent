import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const {
  mockInitDefaultCherryClawAgent,
  mockInitBuiltinAgent,
  mockInitEurekaAgent,
  mockListSessions,
  mockCreateSession,
  mockEnsureHeartbeatTask
} = vi.hoisted(() => ({
  mockInitDefaultCherryClawAgent: vi.fn(),
  mockInitBuiltinAgent: vi.fn(),
  mockInitEurekaAgent: vi.fn(),
  mockListSessions: vi.fn(),
  mockCreateSession: vi.fn(),
  mockEnsureHeartbeatTask: vi.fn()
}))

vi.mock('../../AgentService', () => ({
  agentService: {
    initDefaultCherryClawAgent: mockInitDefaultCherryClawAgent,
    initBuiltinAgent: mockInitBuiltinAgent,
    initEurekaAgent: mockInitEurekaAgent
  }
}))

vi.mock('../../SessionService', () => ({
  sessionService: {
    listSessions: mockListSessions,
    createSession: mockCreateSession
  }
}))

vi.mock('../../SchedulerService', () => ({
  schedulerService: {
    ensureHeartbeatTask: mockEnsureHeartbeatTask
  }
}))

vi.mock('../BuiltinAgentProvisioner', () => ({
  provisionBuiltinAgent: vi.fn()
}))

describe('bootstrapBuiltinAgents', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.useFakeTimers()
    vi.resetModules()
    mockListSessions.mockResolvedValue({ total: 0 })
    mockCreateSession.mockResolvedValue({ id: 'session_1' })
    mockEnsureHeartbeatTask.mockResolvedValue(undefined)
    // F21 Wave3 F3：eureka 默认 deleted（既有用例的 session 断言不受 +1 建行干扰）
    mockInitEurekaAgent.mockResolvedValue({ agentId: null, skippedReason: 'deleted' })
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('retries built-in bootstrap when no model is available yet', async () => {
    mockInitDefaultCherryClawAgent
      .mockResolvedValueOnce({ agentId: null, skippedReason: 'no_model' })
      .mockResolvedValueOnce({ agentId: 'cherry-claw-default' })
    mockInitBuiltinAgent.mockResolvedValue({ agentId: null, skippedReason: 'deleted' })

    const { bootstrapBuiltinAgents } = await import('../BuiltinAgentBootstrap')

    await bootstrapBuiltinAgents()
    expect(mockInitDefaultCherryClawAgent).toHaveBeenCalledTimes(1)
    expect(mockCreateSession).not.toHaveBeenCalled()

    await vi.advanceTimersByTimeAsync(5000)

    expect(mockInitDefaultCherryClawAgent).toHaveBeenCalledTimes(2)
    expect(mockListSessions).toHaveBeenCalledWith('cherry-claw-default', { limit: 1 })
    expect(mockCreateSession).toHaveBeenCalledWith('cherry-claw-default', {})
    expect(mockEnsureHeartbeatTask).toHaveBeenCalledWith('cherry-claw-default', 30)
  })

  it('T-16c：初始化抛异常（catch 路径）同样调度重试，不静默放弃', async () => {
    // 缺陷证据（立项 §二 P1 T-16）：BuiltinAgentBootstrap.ts:106-108/123-125 的
    // catch 只 log.warn 不 scheduleRetry——initCherryClaw/initCherryAssistant 在
    // Promise.all 双路启动编排中败方异常被静默吞掉，永不重试（scheduleRetry 只在
    // result 无 agentId 时触发）。
    // 注入：首调直接 reject（模拟 DB 初始化竞态失败），次调成功。
    mockInitDefaultCherryClawAgent
      .mockRejectedValueOnce(new Error('模拟 DB 初始化竞态失败'))
      .mockResolvedValueOnce({ agentId: 'cherry-claw-default' })
    mockInitBuiltinAgent.mockResolvedValue({ agentId: null, skippedReason: 'deleted' })

    const { bootstrapBuiltinAgents } = await import('../BuiltinAgentBootstrap')

    await bootstrapBuiltinAgents()
    expect(mockInitDefaultCherryClawAgent).toHaveBeenCalledTimes(1)

    // 窗口化断言：N=5000ms = RETRY_DELAYS_MS[0]（重试阶梯首档，代码常量）。
    // 红归因锚：catch 路径不 scheduleRetry → 推进 5000ms 后仍只有 1 次调用。
    await vi.advanceTimersByTimeAsync(5000)
    expect(mockInitDefaultCherryClawAgent).toHaveBeenCalledTimes(2)
    expect(mockCreateSession).toHaveBeenCalledWith('cherry-claw-default', {})
  })

  it('does not retry built-in agents deleted by the user', async () => {
    mockInitDefaultCherryClawAgent.mockResolvedValue({ agentId: null, skippedReason: 'deleted' })
    mockInitBuiltinAgent.mockResolvedValue({ agentId: null, skippedReason: 'deleted' })

    const { bootstrapBuiltinAgents } = await import('../BuiltinAgentBootstrap')

    await bootstrapBuiltinAgents()
    await vi.advanceTimersByTimeAsync(60000)

    expect(mockInitDefaultCherryClawAgent).toHaveBeenCalledTimes(1)
    expect(mockInitBuiltinAgent).toHaveBeenCalledTimes(1)
    expect(mockCreateSession).not.toHaveBeenCalled()
    expect(mockEnsureHeartbeatTask).not.toHaveBeenCalled()
  })

  // ── F21 Wave3 F3：eureka 首启建行接线（2026-10-07） ────────────────────────

  it('F3：eureka 行首启建行成功 -> 建默认会话，与双 code-agent 并行且互不干扰', async () => {
    mockInitDefaultCherryClawAgent.mockResolvedValue({ agentId: null, skippedReason: 'deleted' })
    mockInitBuiltinAgent.mockResolvedValue({ agentId: null, skippedReason: 'deleted' })
    mockInitEurekaAgent.mockResolvedValue({ agentId: 'agent_eureka_1' })

    const { bootstrapBuiltinAgents } = await import('../BuiltinAgentBootstrap')

    await bootstrapBuiltinAgents()
    await vi.advanceTimersByTimeAsync(60000)

    expect(mockInitEurekaAgent).toHaveBeenCalledTimes(1)
    expect(mockListSessions).toHaveBeenCalledWith('agent_eureka_1', { limit: 1 })
    expect(mockCreateSession).toHaveBeenCalledWith('agent_eureka_1', {})
  })

  it('F3：eureka init 抛异常 -> catch 路径同样调度重试（T-16c 同构，不静默放弃）', async () => {
    mockInitDefaultCherryClawAgent.mockResolvedValue({ agentId: null, skippedReason: 'deleted' })
    mockInitBuiltinAgent.mockResolvedValue({ agentId: null, skippedReason: 'deleted' })
    mockInitEurekaAgent
      .mockRejectedValueOnce(new Error('模拟 DB 初始化竞态失败'))
      .mockResolvedValueOnce({ agentId: 'agent_eureka_1' })

    const { bootstrapBuiltinAgents } = await import('../BuiltinAgentBootstrap')

    await bootstrapBuiltinAgents()
    expect(mockInitEurekaAgent).toHaveBeenCalledTimes(1)

    // 窗口化断言：N=5000ms = RETRY_DELAYS_MS[0]（重试阶梯首档，代码常量）。
    await vi.advanceTimersByTimeAsync(5000)
    expect(mockInitEurekaAgent).toHaveBeenCalledTimes(2)
    expect(mockCreateSession).toHaveBeenCalledWith('agent_eureka_1', {})
  })
})
