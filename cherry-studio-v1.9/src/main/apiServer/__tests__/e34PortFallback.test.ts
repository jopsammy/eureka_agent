/**
 * E34（2026-09-30）：端口顺延多开鲁棒性（先红后绿；ledger/33 §十.10 E34）
 *
 * 缺陷证据（red2，evidence/T9N/e34/red2_result.json）：
 *  - D2 写穿污染：多开 B 顺延 23334 后 config.setPort 经 dispatch 写穿 store，
 *    load 正常路径 writeDiskCache 落盘 → preset {enabled:true,port:23333} 变
 *    {enabled:false,port:23334}——跨实例/跨代配置漂移（下次单开也去绑 23334）。
 *  - D1' 假漂移 restart：顺延成功 2.5s 后 reevaluateStartupIfFallback 用 peek（含顺延
 *    污染的运行时口）比对 store 真值 → 误判漂移 → 无谓 stop/start。
 *  - D1（机制面）：store 迟就绪时同一 setPort 的 dispatch 10s 超时 → stop 顺延
 *    listener + throw（T-15A 防线路径），顺延实例直接死亡——由 serverTiming.test.ts
 *    钉住；三项同根 = 顺延被耦合到「写穿持久化」。
 *
 * 不变量（三选一之失败关闭 + 对账收口）：
 *  - 顺延成功 = 运行时口仅内存同步（syncRuntimePort），持久化期望口不变；
 *  - 顺延上限耗尽 = 显式 reject（EADDRINUSE 语义），无监听残留（fail-closed 保持）；
 *  - getActualPort（真实绑定）与 getConfiguredPort（load 期望）两源可分且如实。
 * 本文件无时间窗口断言（事件驱动），无需标定 N。
 *
 * 端口策略：受控配置口经 selectMock 注入「先随机占位再释放的口」，避免固定端口段
 * 与并行 worker / 真实 dev 实例碰撞（同 serverTiming 的 listenOn(0) 纪律）。
 */

import { createServer as rawCreateServer, type Server } from 'node:http'

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// —— 真实 ConfigManager（新方法本体测试）；Redux 依赖 mock（同 configTiming 形态）——
const { selectMock, dispatchMock, uuidMock, isStoreReadyMock } = vi.hoisted(() => ({
  selectMock: vi.fn(),
  dispatchMock: vi.fn(),
  uuidMock: vi.fn(),
  isStoreReadyMock: vi.fn()
}))

vi.mock('../../services/ReduxService', () => ({
  reduxService: { select: selectMock, dispatch: dispatchMock, isStoreReady: isStoreReadyMock }
}))

vi.mock('uuid', () => ({ v4: uuidMock }))

import { config } from '../config'
import { ApiServer } from '../server'

vi.mock('../app', () => ({
  app: (_req: unknown, res: { statusCode: number; end: (s: string) => void }) => {
    res.statusCode = 200
    res.end('ok')
  }
}))

vi.mock('../../services/WindowService', () => ({
  windowService: { getMainWindow: vi.fn(() => null) }
}))

const listenOn = (server: Server, port: number): Promise<void> =>
  new Promise((resolve, reject) => {
    server.once('error', reject)
    server.listen(port, '127.0.0.1', () => resolve())
  })

const closeServer = (server: Server): Promise<void> =>
  new Promise((resolve) => server.close(() => resolve()))

/** 随机取一个当前空闲端口（listen(0) → 读 address → 关闭；微小竞位窗口内由调用方立即占用）。 */
async function freeRandomPort(): Promise<number> {
  const probe = rawCreateServer()
  await listenOn(probe, 0)
  const port = (probe.address() as { port: number }).port
  await closeServer(probe)
  return port
}

/**
 * 分配 count 个连续可绑端口（基址随机）：逐口真实 bind 占位，任一口绑定失败
 * （Windows TCP 保留段 EACCES / 已被占 EADDRINUSE——main 全量首轮实测 4822 撞保留段）
 * 则整组回滚换基址重试（≤20 次）。结构性保证「configured..+20 全占」注入的确定性，
 * 不以概率碰运气（保留段宽 ~100/16K 临时口，单次成功率 >99%，20 次重试后失败概率可忽略）。
 */
async function allocateContiguousPorts(count: number, cleanup: Server[]): Promise<number> {
  for (let attempt = 0; attempt < 20; attempt++) {
    const base = await freeRandomPort()
    const group: Server[] = []
    let ok = true
    for (let i = 0; i < count; i++) {
      const s = rawCreateServer()
      try {
        await listenOn(s, base + i)
        group.push(s)
      } catch {
        ok = false
        break
      }
    }
    if (ok) {
      cleanup.push(...group)
      return base
    }
    for (const s of group) await closeServer(s).catch(() => {})
  }
  throw new Error(`allocateContiguousPorts(${count}) 重试 20 次未获连续可绑口组（环境端口异常）`)
}

/** 让真实 config.load() 经 store-ready 分支拿到受控配置口（apiKey 非空 → 无 dispatch 副作用）。 */
function seedConfiguredPort(port: number) {
  isStoreReadyMock.mockReturnValue(true)
  selectMock.mockResolvedValue({
    apiServer: { enabled: true, port, host: '127.0.0.1', apiKey: 'cs-sk-e34-test' }
  })
}

describe('E34：ConfigManager 期望口与运行时口分离', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    uuidMock.mockReturnValue('00000000-0000-4000-8000-00000000000e')
  })

  it('syncRuntimePort 更新 peek 运行时口，getConfiguredPort 期望口不变（两源可分）', async () => {
    const port = await freeRandomPort()
    seedConfiguredPort(port)
    const loaded = await config.load()
    expect(loaded.port).toBe(port)

    config.syncRuntimePort(port + 1)
    expect(config.peek()?.port).toBe(port + 1) // 运行时口 = 顺延口（GetStatus/GetConfig 如实）
    expect(config.getConfiguredPort()).toBe(port) // 期望口不随顺延漂移（reevaluate 比对源）
  })

  it('syncRuntimePort 不 dispatch、不触碰持久化（red2 D2 反事实：修复前写穿）', async () => {
    const port = await freeRandomPort()
    seedConfiguredPort(port)
    await config.load()
    dispatchMock.mockClear()

    config.syncRuntimePort(port + 1)
    expect(dispatchMock).not.toHaveBeenCalled() // 无 settings/setApiServerPort 写穿
  })
})

describe('E34：顺延 fail-closed 与真实绑定观测', () => {
  const cleanup: Server[] = []

  beforeEach(() => {
    vi.clearAllMocks()
    uuidMock.mockReturnValue('00000000-0000-4000-8000-00000000000e')
  })

  afterEach(async () => {
    for (const s of cleanup.splice(0)) {
      await closeServer(s).catch(() => {})
    }
  })

  it('全部候选口被占（configured..+20）：start 显式 reject 且无监听残留（fail-closed 保持）', async () => {
    // 连续占满 configured..configured+20（PORT_FALLBACK_LIMIT=20 → 共 21 个候选口）；
    // 连续口组分配规避 Windows TCP 保留段（EACCES）——见 allocateContiguousPorts 注
    const base = await allocateContiguousPorts(21, cleanup)
    seedConfiguredPort(base)

    const server = new ApiServer()
    await expect(server.start()).rejects.toThrow()
    expect(server.isRunning()).toBe(false)
    expect(server.getActualPort()).toBeNull() // 无监听残留，未伪造端口
  })

  it('getActualPort：未启动 = null；顺延启动后 = 真实绑定口（≠ 配置期望口）', async () => {
    const base = await freeRandomPort()
    seedConfiguredPort(base)

    const server = new ApiServer()
    expect(server.getActualPort()).toBeNull()

    const blocker = rawCreateServer()
    cleanup.push(blocker)
    await listenOn(blocker, base) // 占住配置口 → 顺延 base+1

    await server.start()
    expect(server.isRunning()).toBe(true)
    expect(server.getActualPort()).toBe(base + 1)
    expect(config.getConfiguredPort()).toBe(base) // 期望口与运行时口可分
    await server.stop()
    expect(server.getActualPort()).toBeNull()
  })
})
