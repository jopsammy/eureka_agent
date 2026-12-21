/**
 * T-15B 时序故障注入：fallback enabled=false 后启动决策永不重评估（先红后绿）
 *
 * 缺陷证据（立项 §二 P1 T-15B）：index.ts:207-246 启动链在 store 未就绪时经
 * config.get() 拿到 fallback enabled=false → 不启动 API server；store 就绪后
 * config 自愈出 enabled=true，但启动链只跑一次、无任何 store-ready 重评估挂点
 * → 用户明明开了 API server 却永不启动（静默假关闭，fail-open 同族）。
 *
 * 注入方式：mock config 处于 fallback 态 + 自愈后 enabled=true，
 * 调用启动重评估入口，断言 apiServer.start 被触发。
 *
 * 不变量：store 就绪后若 config 仍处于 fallback 态且自愈出 enabled=true，
 * 必须触发一次启动重评估补启动；非 fallback 态 / 已在运行 / 自愈仍为
 * enabled=false 时不得误启动。
 * 本用例无时间窗口断言（直接调用重评估入口），无需标定 N。
 */

import { beforeEach, describe, expect, it, vi } from 'vitest'

const { startMock, restartMock, isRunningMock, getMock, fallbackMock, peekMock, getConfiguredPortMock } = vi.hoisted(() => ({
  startMock: vi.fn(),
  restartMock: vi.fn(),
  isRunningMock: vi.fn(),
  getMock: vi.fn(),
  fallbackMock: vi.fn(),
  // 2026-09-20 F1 补：自愈前快照「实际用于启动的配置」
  peekMock: vi.fn(),
  // E34（2026-09-30）：漂移判定的比对源 = load 配置期望口（与顺延运行时口分离）
  getConfiguredPortMock: vi.fn()
}))

vi.mock('../../apiServer', () => ({
  apiServer: {
    start: startMock,
    stop: vi.fn(),
    restart: restartMock,
    isRunning: isRunningMock
  }
}))

vi.mock('../../apiServer/config', () => ({
  config: {
    get: getMock,
    wasLoadedFromFallback: fallbackMock,
    peek: peekMock,
    getConfiguredPort: getConfiguredPortMock
  }
}))

import { ApiServerService } from '../ApiServerService'

describe('T-15B store 就绪后的启动重评估（时序故障注入）', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    isRunningMock.mockReturnValue(false)
    startMock.mockResolvedValue(undefined)
  })

  it('fallback 态 + 自愈出 enabled=true：重评估触发启动', async () => {
    // 注入：启动时 store 未就绪（fallback 置位），store 就绪后自愈出 enabled=true
    fallbackMock.mockReturnValue(true)
    getMock.mockResolvedValue({ enabled: true, port: 23333, host: '127.0.0.1', apiKey: 'cs-sk-real' })

    const service = new ApiServerService() as unknown as {
      reevaluateStartupIfFallback?: () => Promise<boolean>
    }
    // 红归因锚：当前 ApiServerService 无 reevaluateStartupIfFallback，
    // index.ts 启动链也无任何 store-ready 重评估挂点（index.ts:207-246 只评估一次）
    // → 此调用为 no-op，start 永不被触发（用户开了 API server 却不启动）。
    const started = await service.reevaluateStartupIfFallback?.()

    expect(started).toBe(true)
    expect(startMock).toHaveBeenCalledTimes(1)
  })

  it('fallback 态 + 自愈后 enabled=false：不启动（用户确实没开）', async () => {
    fallbackMock.mockReturnValue(true)
    getMock.mockResolvedValue({ enabled: false, port: 23333, host: '127.0.0.1', apiKey: 'cs-sk-real' })

    const service = new ApiServerService() as unknown as {
      reevaluateStartupIfFallback?: () => Promise<boolean>
    }
    const started = await service.reevaluateStartupIfFallback?.()

    expect(started ?? false).toBe(false)
    expect(startMock).not.toHaveBeenCalled()
  })

  it('非 fallback 态：不重复评估（启动链已基于真实配置决策）', async () => {
    fallbackMock.mockReturnValue(false)

    const service = new ApiServerService() as unknown as {
      reevaluateStartupIfFallback?: () => Promise<boolean>
    }
    const started = await service.reevaluateStartupIfFallback?.()

    expect(started ?? false).toBe(false)
    expect(startMock).not.toHaveBeenCalled()
    expect(getMock).not.toHaveBeenCalled()
  })

  it('已在运行且配置一致：不重复启动', async () => {
    isRunningMock.mockReturnValue(true)
    fallbackMock.mockReturnValue(true)
    peekMock.mockReturnValue({ enabled: true, port: 23333, host: '127.0.0.1', apiKey: 'cs-sk-real' })
    getMock.mockResolvedValue({ enabled: true, port: 23333, host: '127.0.0.1', apiKey: 'cs-sk-real' })

    const service = new ApiServerService() as unknown as {
      reevaluateStartupIfFallback?: () => Promise<boolean>
    }
    const started = await service.reevaluateStartupIfFallback?.()

    expect(started ?? false).toBe(false)
    expect(startMock).not.toHaveBeenCalled()
    expect(restartMock).not.toHaveBeenCalled()
  })

  it('2026-09-20 F1 补：已按 fallback 配置运行但端口漂移（23333→23334）：重启纠正，不被 isRunning 短路', async () => {
    // 注入：磁盘缓存缺省（首启）按默认 23333 起了服务；store 就绪后自愈出真实 23334
    isRunningMock.mockReturnValue(true)
    fallbackMock.mockReturnValue(true)
    peekMock.mockReturnValue({ enabled: false, port: 23333, host: '127.0.0.1', apiKey: 'cs-sk-fallback' })
    getConfiguredPortMock.mockReturnValue(23333)
    getMock.mockResolvedValue({ enabled: true, port: 23334, host: '127.0.0.1', apiKey: 'cs-sk-real' })
    restartMock.mockResolvedValue(undefined)

    const service = new ApiServerService() as unknown as {
      reevaluateStartupIfFallback?: () => Promise<boolean>
    }
    const corrected = await service.reevaluateStartupIfFallback?.()

    expect(corrected).toBe(true)
    expect(restartMock).toHaveBeenCalledTimes(1)
    expect(startMock).not.toHaveBeenCalled()
  })

  it('E34（2026-09-30）红①：多开顺延态（期望 23333 / 运行时 23334 / store 真值 23333）——不重启（假漂移防回归）', async () => {
    // 场景 = red2 实证形态：多开 B 按期望口 23333 启动遇 EADDRINUSE 顺延 23334，
    // syncRuntimePort 使 peek.port=23334（运行时口）；store 就绪后自愈出的真值仍是 23333
    // （用户没改配置）→ 期望口 23333 == store 23333，无漂移，不得 restart。
    // 修复前（用 peek.port 比对）：23334 ≠ 23333 → 误判漂移 → restart（红=restart 被调）
    isRunningMock.mockReturnValue(true)
    fallbackMock.mockReturnValue(true)
    peekMock.mockReturnValue({ enabled: true, port: 23334, host: '127.0.0.1', apiKey: 'cs-sk-fallback' })
    getConfiguredPortMock.mockReturnValue(23333)
    getMock.mockResolvedValue({ enabled: true, port: 23333, host: '127.0.0.1', apiKey: 'cs-sk-fallback' })

    const service = new ApiServerService() as unknown as {
      reevaluateStartupIfFallback?: () => Promise<boolean>
    }
    const corrected = await service.reevaluateStartupIfFallback?.()

    expect(corrected ?? false).toBe(false)
    expect(restartMock).not.toHaveBeenCalled()
    expect(startMock).not.toHaveBeenCalled()
  })
})
