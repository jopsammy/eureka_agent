// 2026-12-12 会话二重投影修复（变更档 20261212_模块0_会话二重投影修复.md）：
// persistAgentSessionId 的合并/收敛逻辑已下沉为 SessionService.bindKernelSessionMapping 单一实现，
// 本处只验证委托与「持久化路径不抛（回合不因映射写失败中断）」。
// 合并仲裁（镜像行并入 UI 行 / fail-closed / 孤儿自愈）的断言迁移至
// SessionService.sessionDirectory.test.ts 的「会话二重投影」用例集。

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('electron', () => ({
  app: { getPath: vi.fn(() => '/tmp'), getAppPath: vi.fn(() => '/app') },
  BrowserWindow: vi.fn(),
  ipcMain: { handle: vi.fn(), on: vi.fn(), removeHandler: vi.fn() },
  nativeTheme: { on: vi.fn(), themeSource: 'system', shouldUseDarkColors: false },
  screen: {},
  session: {},
  shell: {}
}))

vi.mock('@electron-toolkit/utils', () => ({
  is: { dev: true, macOS: false, windows: false, linux: true }
}))

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => []),
  validateModelId: vi.fn()
}))

vi.mock('../EurekaAgentService', () => ({
  default: class MockEurekaAgentService {}
}))

vi.mock('../../database/sessionMessageRepository', () => ({
  agentMessageRepository: { persistExchange: vi.fn() }
}))

vi.mock('@main/utils', () => ({
  getDataPath: vi.fn(() => '/mock/data')
}))

vi.mock('d:/eureka_agent/cherry-studio-v1.9/src/main/services/LoggerService.ts', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), error: vi.fn(), warn: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

import { sessionService } from '../SessionService'
import { SessionMessageService } from '../SessionMessageService'

describe('persistAgentSessionId 委托 SessionService.bindKernelSessionMapping（回合不阻断）', () => {
  const service = SessionMessageService.getInstance()

  beforeEach(() => {
    vi.restoreAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  const callPersist = (sessionId: string, kernelId: string) =>
    (service as unknown as { persistAgentSessionId: (s: string, k: string) => Promise<void> }).persistAgentSessionId(
      sessionId,
      kernelId
    )

  it('正常路径：委托 bindKernelSessionMapping(sessionId, kernelId)', async () => {
    const bind = vi.spyOn(sessionService, 'bindKernelSessionMapping').mockResolvedValue(true)

    await callPersist('session_ui', 'ses_k')

    expect(bind).toHaveBeenCalledTimes(1)
    expect(bind).toHaveBeenCalledWith('session_ui', 'ses_k')
  })

  it('空 agentSessionId：短路，不调用 bind', async () => {
    const bind = vi.spyOn(sessionService, 'bindKernelSessionMapping').mockResolvedValue(true)

    await callPersist('session_ui', '')

    expect(bind).not.toHaveBeenCalled()
  })

  it('bind 抛错：persist 吞错不抛（回合持久化容错）', async () => {
    vi.spyOn(sessionService, 'bindKernelSessionMapping').mockRejectedValue(new Error('boom'))

    await expect(callPersist('session_ui', 'ses_k')).resolves.toBeUndefined()
  })
})
