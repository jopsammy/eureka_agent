/**
 * T-15A 时序故障注入：API server post-listen 失败留下孤儿监听（先红后绿）
 *
 * 缺陷证据（立项 §二 P1 T-15A）：apiServer/server.ts start() 的 listen 成功后，
 * this.server 已赋值为正在监听的实例；若随后 config.setPort() 抛错
 * （store 未就绪，dispatch 失败），catch 分支直接 this.server = null 丢弃引用——
 * 底层 server 仍在监听，端口被占且无人可 stop（孤儿监听）。
 *
 * 注入方式：用 blocker 占住配置端口制造 EADDRINUSE → 走 fallback 端口 listen 成功
 * → mock config.setPort 抛错（模拟 store 未就绪），确定性触发 post-listen 失败路径。
 *
 * 不变量：start() 失败退出后不得有监听残留——setPort 收到的实际端口必须可立即
 * 被重新绑定（若孤儿监听仍在，重绑定必抛 EADDRINUSE）。
 * 本用例无时间窗口断言（事件驱动，无定时器），无需标定 N。
 */

import { createServer, type Server } from 'node:http'

import { afterEach, describe, expect, it, vi } from 'vitest'

import { config } from '../config'
import { ApiServer } from '../server'

// express app 装配链（routes→db）不在本测试关注面，替换为最小请求处理器
vi.mock('../app', () => ({
  app: (_req: unknown, res: { statusCode: number; end: (s: string) => void }) => {
    res.statusCode = 200
    res.end('ok')
  }
}))

// config 的 Redux 依赖由用例精确控制（load 返回受控端口；E34 后顺延走 syncRuntimePort
// 仅内存同步，setPort 不再被顺延路径触碰——保留 mock 以钉「顺延不得写穿」契约）
vi.mock('../config', () => ({
  config: {
    load: vi.fn(),
    reload: vi.fn(),
    get: vi.fn(),
    setPort: vi.fn(),
    syncRuntimePort: vi.fn()
  }
}))

// windowService 的 Electron 窗口依赖不在关注面
vi.mock('../../services/WindowService', () => ({
  windowService: { getMainWindow: vi.fn(() => null) }
}))

const mockConfig = config as unknown as {
  load: ReturnType<typeof vi.fn>
  setPort: ReturnType<typeof vi.fn>
  syncRuntimePort: ReturnType<typeof vi.fn>
}

const listenOn = (server: Server, port: number): Promise<void> =>
  new Promise((resolve, reject) => {
    server.once('error', reject)
    server.listen(port, '127.0.0.1', () => resolve())
  })

const closeServer = (server: Server): Promise<void> => new Promise((resolve) => server.close(() => resolve()))

describe('T-15A post-listen 失败不留孤儿监听（时序故障注入）', () => {
  const cleanup: Server[] = []

  afterEach(async () => {
    vi.clearAllMocks()
    for (const server of cleanup.splice(0)) {
      await closeServer(server).catch(() => {})
    }
  })

  it('listen 成功后 post-listen 步骤抛错：start 失败退出且无监听残留（端口可立即重绑定）', async () => {
    // 注入：占住配置端口，迫使 listen 落到 fallback 端口（candidatePort !== configuredPort → 触发 post-listen 同步）
    const blocker = createServer()
    cleanup.push(blocker)
    await listenOn(blocker, 0)
    const occupiedPort = (blocker.address() as { port: number }).port

    mockConfig.load.mockResolvedValue({
      enabled: true,
      port: occupiedPort,
      host: '127.0.0.1',
      apiKey: 'cs-sk-test'
    })
    // 注入：post-listen 步骤失败（E34 后顺延路径唯一 post-listen 步骤为 syncRuntimePort；
    // 真实实现为纯内存同步不抛错，此处 mock 抛错用于结构性触发 try-catch 防线——
    // 防线语义「任何 post-listen 异常都先 stop 再抛」与 T-15A 修复时点一致，不放宽）
    mockConfig.syncRuntimePort.mockImplementation(() => {
      throw new Error('模拟 post-listen 步骤失败')
    })

    const server = new ApiServer()
    await expect(server.start()).rejects.toThrow('模拟 post-listen 步骤失败')
    expect(server.isRunning()).toBe(false)

    // 关键断言：顺延实际监听端口必须可立即重绑定。
    // 红归因锚：若 catch 只丢弃引用不 stop，底层 server 仍在监听
    // → 此处重绑定必抛 EADDRINUSE（证明孤儿监听来自目标缺陷而非测试自身）。
    const actualPort = mockConfig.syncRuntimePort.mock.calls[0][0] as number
    const probe = createServer()
    cleanup.push(probe)
    await expect(listenOn(probe, actualPort)).resolves.toBeUndefined()
  })

  it('对照（E34 加强）：setPort 正常时 fallback 端口启动成功——syncRuntimePort 同步实际口且 setPort 不被顺延触碰', async () => {
    // 上一用例给 syncRuntimePort 注入的 throw 实现不被 clearAllMocks 清除（仅清调用记录），显式重置
    mockConfig.syncRuntimePort.mockReset()
    const blocker = createServer()
    cleanup.push(blocker)
    await listenOn(blocker, 0)
    const occupiedPort = (blocker.address() as { port: number }).port

    mockConfig.load.mockResolvedValue({
      enabled: true,
      port: occupiedPort,
      host: '127.0.0.1',
      apiKey: 'cs-sk-test'
    })

    const server = new ApiServer()
    await server.start()
    expect(server.isRunning()).toBe(true)
    // E34 契约：顺延口仅同步运行时内存（syncRuntimePort），持久化写穿（setPort）禁止
    expect(mockConfig.syncRuntimePort).toHaveBeenCalledWith(occupiedPort + 1)
    expect(mockConfig.setPort).not.toHaveBeenCalled()
    // getActualPort 如实反映真实绑定（导出包 apiPort 数据源）
    expect(server.getActualPort()).toBe(occupiedPort + 1)
    await server.stop()
    expect(server.isRunning()).toBe(false)
    expect(server.getActualPort()).toBeNull()
  })
})
