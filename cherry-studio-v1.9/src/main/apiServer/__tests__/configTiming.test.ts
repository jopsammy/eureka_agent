/**
 * T-15C 时序故障注入：config 并发 load 导致 apiKey 分叉（先红后绿）
 *
 * 缺陷证据（立项 §二 P1 T-15C）：config.ts 的 _loadedFromFallback 自愈机制
 * （2026-08-27 修复）置位期间，多个并发 get()/load() 各自执行 load()，
 * fallback 路径各自 generateApiKey() 生成不同 uuid——并发请求窗口内
 * 鉴权 key 短暂分叉（先到的请求按 key-A 鉴权，后到的按 key-B）。
 *
 * 注入方式：mock reduxService.select 持续抛错（模拟 store 未就绪），
 * Promise.all 并发触发多路 load()，结构性制造在飞窗口重叠（非 sleep 撞概率）。
 *
 * 不变量：并发 load 必须单飞去重——全部调用共享同一次加载结果，
 * uuid 生成器只被调用一次，最终 key 唯一。
 * 本用例无时间窗口断言（微任务交错确定性触发），无需标定 N。
 */

import { beforeEach, describe, expect, it, vi } from 'vitest'

const { selectMock, dispatchMock, uuidMock, isStoreReadyMock } = vi.hoisted(() => ({
  selectMock: vi.fn(),
  dispatchMock: vi.fn(),
  uuidMock: vi.fn(),
  // 2026-09-20 F1：loadInternal 短路判据——false=走 fallback（不等 10s），true=走真实加载
  isStoreReadyMock: vi.fn()
}))

vi.mock('../../services/ReduxService', () => ({
  reduxService: { select: selectMock, dispatch: dispatchMock, isStoreReady: isStoreReadyMock }
}))

let uuidCounter = 0
vi.mock('uuid', () => ({ v4: uuidMock }))

import { config } from '../config'

describe('T-15C config 并发 load 单飞去重（时序故障注入）', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    uuidCounter = 0
    uuidMock.mockImplementation(() => `00000000-0000-4000-8000-${String(++uuidCounter).padStart(12, '0')}`)
  })

  it('并发 load：全部调用共享同一结果，uuid 只生成一次（key 不分叉）', async () => {
    // 注入：store 持续未就绪 → fallback 路径每次 load 都生成新 uuid key
    selectMock.mockRejectedValue(new Error('模拟 store 未就绪'))

    // 并发三路 load（fallback 置位期间 get() 也会各自触发 load，同型竞态）
    const [c1, c2, c3] = await Promise.all([config.load(), config.load(), config.load()])

    // 红归因锚：无单飞时三路各自 load()、各自 generateApiKey()
    // → uuidMock 被调 3 次且 c1/c2/c3 的 apiKey 两两不同（key 分叉实锤）。
    expect(uuidMock).toHaveBeenCalledTimes(1)
    expect(c1.apiKey).toBe(c2.apiKey)
    expect(c2.apiKey).toBe(c3.apiKey)
  })

  it('对照：fallback 后 store 就绪，get() 自愈出真实配置（08-27 自愈机制不回归）', async () => {
    isStoreReadyMock.mockReturnValue(true)
    selectMock.mockResolvedValue({
      apiServer: { enabled: true, apiKey: 'cs-sk-real-key', port: 23333, host: '127.0.0.1' }
    })

    const healed = await config.get()
    expect(healed.apiKey).toBe('cs-sk-real-key')
    expect(healed.enabled).toBe(true)
    // fallback 标记已清除后再次 get() 不再重复加载
    const callCountAfterHeal = selectMock.mock.calls.length
    await config.get()
    expect(selectMock.mock.calls.length).toBe(callCountAfterHeal)
  })
})
