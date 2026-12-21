// F21 R10 / W9（2026-10-08）【先红后绿】initEurekaAgent 确定性默认模型绑定。
//
// 缺陷背景（R10 立案 / W2 finding⑤ + W3 §四-2）：全新实例 eureka 行按 F3 设计建为
// model=''，但 session 建行 schema 拒绝空 model（W9-A 由 agent.w9session.test.ts 修），
// 且 UI 长期显示「未绑定模型」。本测试钉「建行时确定性默认」：
//  - 有可用模型（modelsService.getModels 首个）→ 绑定之（改前 RED：恒 ''）；
//  - 无可用模型 → 保持 ''（F3 核默认路径不破坏）；
//  - 查询异常 → '' 且不阻断建行（失败降级显式）。
//
// 回归保护：AgentService.test.ts 既有 F3 用例（无 modelsService mock 返回 ⇒ ''）。
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const { mockGetModels } = vi.hoisted(() => ({
  mockGetModels: vi.fn()
}))

vi.mock('@main/apiServer/services/mcp', () => ({
  mcpApiService: {
    getServerInfo: vi.fn()
  }
}))

vi.mock('@main/apiServer/utils', () => ({
  validateModelId: vi.fn()
}))

vi.mock('@main/utils', () => ({
  getDataPath: vi.fn(() => '/mock/data')
}))

vi.mock('@main/apiServer/services/models', () => ({
  modelsService: {
    getModels: mockGetModels
  }
}))

vi.mock('@logger', () => ({
  loggerService: {
    withContext: vi.fn(() => ({
      info: vi.fn(),
      warn: vi.fn(),
      error: vi.fn(),
      debug: vi.fn()
    }))
  }
}))

vi.mock('electron', () => ({
  app: {
    getPath: vi.fn(() => '/tmp'),
    getAppPath: vi.fn(() => '/app')
  },
  BrowserWindow: vi.fn(),
  dialog: {},
  ipcMain: {},
  nativeTheme: {
    on: vi.fn(),
    themeSource: 'system',
    shouldUseDarkColors: false
  },
  screen: {},
  session: {},
  shell: {}
}))

vi.mock('@electron-toolkit/utils', () => ({
  is: {
    dev: true,
    macOS: false,
    windows: false,
    linux: true
  }
}))

import { AgentService } from '../AgentService'

function createSelectQuery(rows: unknown[]) {
  return {
    from: vi.fn(() => ({
      where: vi.fn(() => ({
        limit: vi.fn().mockResolvedValue(rows)
      }))
    }))
  }
}

const ORIG_PROJECT_ROOT = process.env.EUREKA_PROJECT_ROOT

describe('F21 R10 W9 · initEurekaAgent 确定性默认模型（先红后绿）', () => {
  const service = AgentService.getInstance()

  beforeEach(() => {
    vi.clearAllMocks()
    process.env.EUREKA_PROJECT_ROOT = '/mock/root'
  })

  afterEach(() => {
    if (ORIG_PROJECT_ROOT === undefined) {
      delete process.env.EUREKA_PROJECT_ROOT
    } else {
      process.env.EUREKA_PROJECT_ROOT = ORIG_PROJECT_ROOT
    }
  })

  it('无 eureka 行 + 有可用模型 -> 建行绑定首个可用模型（改前 RED：恒空绑定）', async () => {
    mockGetModels.mockResolvedValue({
      object: 'list',
      data: [{ id: 'deepseek:deepseek-flash', name: 'deepseek-flash' }]
    })
    const database = { select: vi.fn(() => createSelectQuery([])) }
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)
    const createAgentSpy = vi
      .spyOn(service, 'createAgent')
      .mockResolvedValue({ id: 'agent_eureka_new' } as never)

    const result = await service.initEurekaAgent()

    expect(result).toEqual({ agentId: 'agent_eureka_new' })
    const arg = createAgentSpy.mock.calls[0][0] as unknown as Record<string, unknown>
    expect(arg.type).toBe('eureka')
    expect(arg.model).toBe('deepseek:deepseek-flash')
  })

  it('无 eureka 行 + 无可用模型 -> 保持空绑定（核默认路径不破坏）', async () => {
    mockGetModels.mockResolvedValue({ object: 'list', data: [] })
    const database = { select: vi.fn(() => createSelectQuery([])) }
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)
    const createAgentSpy = vi
      .spyOn(service, 'createAgent')
      .mockResolvedValue({ id: 'agent_eureka_new' } as never)

    await service.initEurekaAgent()

    const arg = createAgentSpy.mock.calls[0][0] as unknown as Record<string, unknown>
    expect(arg.model).toBe('')
  })

  it('无 eureka 行 + 模型查询异常 -> 空绑定降级且建行不阻断（失败显式不阻断面）', async () => {
    mockGetModels.mockRejectedValue(new Error('providers not ready'))
    const database = { select: vi.fn(() => createSelectQuery([])) }
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)
    const createAgentSpy = vi
      .spyOn(service, 'createAgent')
      .mockResolvedValue({ id: 'agent_eureka_new' } as never)

    const result = await service.initEurekaAgent()

    expect(result).toEqual({ agentId: 'agent_eureka_new' })
    const arg = createAgentSpy.mock.calls[0][0] as unknown as Record<string, unknown>
    expect(arg.model).toBe('')
  })

  it('存在未删 eureka 行 -> 幂等返回 existing，不建新行、不查询模型（存量语义不动）', async () => {
    const database = {
      select: vi.fn(() => createSelectQuery([{ id: 'agent_eureka_existing' }]))
    }
    vi.spyOn(service as never, 'getDatabase').mockResolvedValue(database as never)
    const createAgentSpy = vi.spyOn(service, 'createAgent')

    const result = await service.initEurekaAgent()

    expect(result).toEqual({ agentId: 'agent_eureka_existing' })
    expect(createAgentSpy).not.toHaveBeenCalled()
    expect(mockGetModels).not.toHaveBeenCalled()
  })
})
