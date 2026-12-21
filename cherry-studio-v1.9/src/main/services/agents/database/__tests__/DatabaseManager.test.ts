/**
 * T-16b 时序故障注入：DatabaseManager.getInstance() 初始化窗口单例竞态（先红后绿）
 *
 * 缺陷证据（立项 §二 P1 T-16）：DatabaseManager.ts:68-78 getInstance() 在
 * `await instance.initialize()` 完成后才赋值 DatabaseManager.instance——
 * 并发调用方在初始化窗口内各自 new 实例、各自跑迁移（2026-08-26 撞主键事故的
 * 上游放大器：两条初始化路径正是这样产生的）。
 *
 * 注入方式：spy initialize 并用人工闸门拉长其执行窗口，Promise.all 并发
 * getInstance()，结构性制造两路同处初始化窗口（非 sleep 撞概率）。
 *
 * 不变量：并发 getInstance 必须共享同一次初始化（单飞去重）——initialize
 * 只执行一次，两路拿到同一实例；初始化失败不得缓存（后续调用可重试）。
 * 本用例无时间窗口断言（闸门确定性放行），无需标定 N。
 */

import { afterEach, describe, expect, it, vi } from 'vitest'

import { DatabaseManager } from '../DatabaseManager'

describe('T-16b DatabaseManager.getInstance 单飞（时序故障注入）', () => {
  afterEach(async () => {
    vi.restoreAllMocks()
    await DatabaseManager.close()
  })

  it('并发 getInstance：initialize 只执行一次，两路共享同一实例', async () => {
    // 注入：闸门拉长 initialize 执行窗口，制造并发交错条件
    let releaseInit!: () => void
    const initGate = new Promise<void>((resolve) => (releaseInit = resolve))
    const initSpy = vi
      .spyOn(DatabaseManager.prototype as never, 'initialize')
      .mockImplementation(async () => {
        await initGate
      })

    const p1 = DatabaseManager.getInstance()
    const p2 = DatabaseManager.getInstance()
    // 给两路微任务机会进入初始化窗口（若存在竞态，两路都已 new 实例并各自 initialize）
    await new Promise((resolve) => setTimeout(resolve, 0))
    releaseInit()
    const [a, b] = await Promise.all([p1, p2])

    // 红归因锚：无单飞时两路各自 new DatabaseManager 并各自 initialize
    // → initSpy 被调 2 次且 a !== b（两个实例各自跑迁移，撞主键的上游来源）。
    expect(initSpy).toHaveBeenCalledTimes(1)
    expect(a).toBe(b)
  })

  it('对照：initialize 失败不缓存，后续 getInstance 可重试', async () => {
    const initSpy = vi
      .spyOn(DatabaseManager.prototype as never, 'initialize')
      .mockRejectedValueOnce(new Error('模拟初始化失败'))
      .mockResolvedValueOnce(undefined)

    await expect(DatabaseManager.getInstance()).rejects.toThrow('模拟初始化失败')
    const instance = await DatabaseManager.getInstance()
    expect(instance).toBeInstanceOf(DatabaseManager)
    expect(initSpy).toHaveBeenCalledTimes(2)
  })
})
