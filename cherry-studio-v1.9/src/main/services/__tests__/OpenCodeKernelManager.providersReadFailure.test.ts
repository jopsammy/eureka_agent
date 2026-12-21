/**
 * T-18 时序故障注入：providers 读取失败必须失败关闭，不得吞成空列表带病继续（先红后绿）
 *
 * 缺陷证据（立项 §二 P1 T-18）：apiServer/utils/index.ts getAvailableProviders
 * 把 Redux 读取失败（renderer 重载窗口期 store 失明，ReduxService.select 抛错）
 * catch 吞掉返回 [] → OpenCodeKernelManager.syncAllProviders 拿到空列表只 warn
 * 就继续 → invoke 带病运行（核缺 provider 配置 → 模型 503/零事件卡死，08-14 同族）。
 *
 * 人类裁决（2026-08-27）：阻断方向——读取失败必须让 ensureReady 直接报错
 * （语义化：配置暂时不可读请重试），不得伪装空列表继续。
 *
 * 注入方式（2026-10-18 P1 复核对齐 rolldown-vite/AGENTS §4.9）：
 * 主进程 project 将 `@main/apiServer/utils` 直钉替身（tests/__mocks__/apiServerUtils.ts），
 * 故本用例把替身导出的 getAvailableProviders 转发到**相对路径加载的真实实现**
 * （../../apiServer/utils，不经别名），再以 vi.spyOn 注入真实 reduxService.select
 * 的 reject/空列表 + CacheService 未命中，保留真实 getAvailableProviders fail-close 链路。
 * （原 vi.mock('@main/services/ReduxService') 在本机 rolldown-vite 下不拦截别名，
 * ReduxService 走真实现返回空 → providers:0，属测试夹具失效而非产品缺陷。）
 *
 * 不变量：
 * 1. 读取失败 → ensureReady 必须 reject 语义化错误（失败关闭），不得 resolve 继续；
 * 2. 真·空列表（用户确实未配置 provider，select 正常返回 []）→ 不阻断，
 *    维持既有 warn + 空列表口径（守护：只阻读取失败，不误伤真空列表）。
 * 本用例无时间窗口断言（mock 确定性抛错/返回），无需标定 N。
 */

import { beforeEach, describe, expect, it, vi, type MockInstance } from 'vitest'

import { getAvailableProviders as utilsStubGetAvailableProviders } from '@main/apiServer/utils'
import { CacheService } from '@main/services/CacheService'
import { reduxService } from '@main/services/ReduxService'

// 上游替身：真实链路的 Logger/formatter 不加载外部依赖
vi.mock('@main/services/LoggerService', () => ({
  loggerService: {
    withContext: vi.fn(() => ({
      debug: vi.fn(),
      info: vi.fn(),
      warn: vi.fn(),
      error: vi.fn()
    }))
  }
}))
vi.mock('@main/aiCore/provider/providerConfig', () => ({
  formatProviderApiHost: vi.fn(async (p: unknown) => p)
}))
vi.mock('@shared/config/providers', () => ({
  isSiliconAnthropicCompatibleModel: vi.fn(() => false)
}))

import { getAvailableProviders as realGetAvailableProviders } from '../../apiServer/utils'
import { OpenCodeKernelManager } from '../OpenCodeKernelManager'

/** 真实 utils 经相对路径加载，替身导出转发到真实实现（配置级别名替身的注入缝）。 */
function wireRealProvidersChain(): void {
  vi.mocked(utilsStubGetAvailableProviders).mockImplementation(
    realGetAvailableProviders as unknown as typeof utilsStubGetAvailableProviders
  )
}

/** 隔离核 config 读写与核进程动作（本用例断言调度口径，不断言落盘/核进程）。 */
function stubKernelIo(manager: OpenCodeKernelManager): void {
  vi.spyOn(manager as any, 'readConfig').mockReturnValue({})
  vi.spyOn(manager as any, 'writeConfig').mockImplementation(() => {})
  vi.spyOn(manager, 'ensureRunning').mockResolvedValue(undefined)
  vi.spyOn(manager, 'restart').mockResolvedValue(undefined)
}

describe('T-18 providers 读取失败阻断（时序故障注入）', () => {
  let selectSpy: MockInstance

  beforeEach(() => {
    vi.clearAllMocks()
    wireRealProvidersChain()
    selectSpy = vi.spyOn(reduxService, 'select')
    vi.spyOn(CacheService, 'get').mockReturnValue(undefined)
    vi.spyOn(CacheService, 'set').mockImplementation(() => {})
  })

  it('Redux 读取抛错 → ensureReady 失败关闭报语义化错误，不得伪装空列表继续', async () => {
    // 注入：renderer 重载窗口期 store 失明，select 抛错
    selectSpy.mockRejectedValue(new Error('Timeout waiting for Redux store to be ready'))

    const manager = new OpenCodeKernelManager()
    stubKernelIo(manager)
    // 红归因锚：真实 getAvailableProviders 的 catch 必须抛语义化错误
    // （若退回「吞错返回 []」，本断言以「resolved 而非 rejected」失败暴露缺陷）
    await expect(manager.ensureReady()).rejects.toThrow(/配置暂时不可读|temporarily unreadable/i)
  })

  it('对照：Redux 正常返回真·空列表（用户未配置 provider）→ 不阻断，维持既有口径', async () => {
    selectSpy.mockResolvedValue([])

    const manager = new OpenCodeKernelManager()
    stubKernelIo(manager)
    const ensureRunningSpy = vi.spyOn(manager, 'ensureRunning')

    const result = await manager.ensureReady()
    expect(result).toEqual({ restarted: false, providers: 0 })
    expect(ensureRunningSpy).toHaveBeenCalledTimes(1)
  })
})
