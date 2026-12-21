// DK-1（2026-09-26，变更档 20260926_模块0_D1冷启动回填核未就绪不重试.md）：
// 冷启动差集回填触发锚错配修复——方案甲+乙组合：
//   甲）核就绪事件驱动再武装：KernelManager.ensureReady 成功后触发一次
//       reconcileKernelMirrorSessions（幂等登记器自带短路，重复调用安全）；
//   乙）原 reconcileDelayMs 定时器 fail-closed 后指数退避重试（上限 maxAttempts 次，
//       延迟 ×2 封顶 capMs）——覆盖「核经 GUI 按钮拉起而 ensureReady 路径未被
//       本进程观测」的残余形态。
// 红先证（I8）：实现前全部应红（onKernelReady 未接线 / 无重试循环），
// 证据落 evidence/B8/dk12_fix/red_dk1_*.txt。
//
// 模块加载纪律：同 EurekaAgentService.kernelMirror.test.ts——生产自动接线由
// VITEST 守卫跳过，本测试手动调 startKernelMirrorRegistration 注入 deps。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerKernelMirrorSession: vi.fn()
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerKernelMirrorSession: hoisted.registerKernelMirrorSession
  }
}))

type MirrorModule = typeof import('../EurekaAgentService')

/** 轮询等待条件成立（定时器/事件驱动路径均为异步，窗口化判据防悬挂）。 */
async function waitFor(cond: () => boolean, windowMs = 3000, stepMs = 10): Promise<boolean> {
  const deadline = Date.now() + windowMs
  while (Date.now() < deadline) {
    if (cond()) return true
    await new Promise((r) => setTimeout(r, stepMs))
  }
  return cond()
}

async function loadModule(): Promise<MirrorModule> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

describe('DK-1 甲：核就绪事件驱动再武装（ensureReady 成功 → 触发一次回填）', () => {
  beforeEach(() => {
    hoisted.registerKernelMirrorSession.mockReset()
    hoisted.registerKernelMirrorSession.mockImplementation(async (info: { kernelSessionId: string }) => ({
      cherryId: `session_for_${info.kernelSessionId}`,
      created: true
    }))
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('核未就绪 → 定时器回填 fail-closed 零写入；核就绪事件后回填成功登记', async () => {
    let kernelReady = false
    const listKernelSessions = vi.fn(async () => {
      if (!kernelReady) throw new Error('kernel unreachable')
      return [{ kernelSessionId: 'ses_late', agent: 'eureka', title: '核后启动会话' }]
    })
    let readyListener: (() => void) | null = null
    const onKernelReady = vi.fn((listener: () => void) => {
      readyListener = listener
      return () => {
        readyListener = null
      }
    })

    const mod = await loadModule()
    mod.startKernelMirrorRegistration({ listKernelSessions, reconcileDelayMs: 5, onKernelReady })

    // 核未就绪窗口：定时器（含退避重试）全部 fail-closed，零写入
    await new Promise((r) => setTimeout(r, 200))
    expect(hoisted.registerKernelMirrorSession).not.toHaveBeenCalled()

    // 核就绪事件（ensureReady 成功）→ 再武装触发一次回填 → 差集登记
    kernelReady = true
    expect(readyListener).not.toBeNull()
    readyListener!()

    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length > 0)).toBe(true)
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledWith({
      kernelSessionId: 'ses_late',
      agent: 'eureka',
      title: '核后启动会话'
    })
    mod.stopKernelMirrorRegistration()
  })
})

describe('DK-1 乙：定时器 fail-closed 后指数退避重试（上限封顶）', () => {
  beforeEach(() => {
    hoisted.registerKernelMirrorSession.mockReset()
    hoisted.registerKernelMirrorSession.mockImplementation(async (info: { kernelSessionId: string }) => ({
      cherryId: `session_for_${info.kernelSessionId}`,
      created: true
    }))
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('对账源前两次不可达 → 退避重试第三次成功回填', async () => {
    let calls = 0
    const listKernelSessions = vi.fn(async () => {
      calls++
      if (calls < 3) throw new Error(`kernel unreachable (attempt ${calls})`)
      return [{ kernelSessionId: 'ses_retry' }]
    })

    const mod = await loadModule()
    mod.startKernelMirrorRegistration({
      listKernelSessions,
      reconcileDelayMs: 5,
      reconcileMaxAttempts: 10,
      reconcileRetryCapMs: 50
    })

    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length > 0)).toBe(true)
    expect(listKernelSessions.mock.calls.length).toBeGreaterThanOrEqual(3)
    expect(hoisted.registerKernelMirrorSession).toHaveBeenCalledWith({ kernelSessionId: 'ses_retry' })
    mod.stopKernelMirrorRegistration()
  })

  it('重试上限封顶：恒久不可达时总尝试 = maxAttempts 后静默（不无限重试）', async () => {
    const listKernelSessions = vi.fn(async () => {
      throw new Error('kernel unreachable forever')
    })

    const mod = await loadModule()
    mod.startKernelMirrorRegistration({
      listKernelSessions,
      reconcileDelayMs: 5,
      reconcileMaxAttempts: 3,
      reconcileRetryCapMs: 20
    })

    // 尝试时点 ≈ 5ms / 15ms / 35ms；500ms 窗口远超末次退避，之后不得再有调用
    await new Promise((r) => setTimeout(r, 500))
    expect(listKernelSessions.mock.calls.length).toBe(3)
    expect(hoisted.registerKernelMirrorSession).not.toHaveBeenCalled()
    mod.stopKernelMirrorRegistration()
  })

  it('回填成功后不再重试（成功即收束）', async () => {
    let calls = 0
    const listKernelSessions = vi.fn(async () => {
      calls++
      if (calls === 1) throw new Error('kernel unreachable (first attempt)')
      return [{ kernelSessionId: 'ses_once' }]
    })

    const mod = await loadModule()
    mod.startKernelMirrorRegistration({
      listKernelSessions,
      reconcileDelayMs: 5,
      reconcileMaxAttempts: 5,
      reconcileRetryCapMs: 20
    })

    expect(await waitFor(() => hoisted.registerKernelMirrorSession.mock.calls.length > 0)).toBe(true)
    const callsAfterSuccess = listKernelSessions.mock.calls.length
    await new Promise((r) => setTimeout(r, 300))
    expect(listKernelSessions.mock.calls.length).toBe(callsAfterSuccess)
    mod.stopKernelMirrorRegistration()
  })
})
