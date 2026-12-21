/**
 * T-10 时序故障注入：OpenCodeKernelManager.ensureReady 无互斥（先红后绿）
 *
 * 缺陷证据（立项 §二 P1 T-10）：OpenCodeKernelManager.ts ensureReady()/restart()
 * 全程无互斥——每次 invoke 都调 ensureReady()（ipc.ts:654、EurekaAgentService.ts:556），
 * 两个并发 invoke 可同时进入 restart()：双方各自 killExisting()+spawnKernel()，
 * killExisting 按端口杀不分敌我（L335-370），竞态结果不可预测。
 *
 * 注入方式：spy restart 并用人工闸门拉长其执行窗口，结构性制造并发交错
 * （非 sleep 撞概率——闸门保证两路都进入 restart 窗口后才放行）。
 *
 * 不变量：并发 ensureReady 必须共用同一次在飞就绪结果（单飞去重），
 * restart 只执行一次完整周期，事件序列不得出现 [start, start] 交错。
 * 本用例无时间窗口断言（闸门确定性放行），无需标定 N。
 *
 * 「在飞会话保护」（config 变更时不 kill 在飞回合）不在本测试范围——立项已登记 P2。
 */

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { OpenCodeKernelManager } from '../OpenCodeKernelManager'

// getAvailableProviders 链路（Redux/Cache）不在本测试关注面，整体替身
vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(async () => [])
}))

describe('T-10 ensureReady 并发互斥（时序故障注入）', () => {
  const prevSelfIteration = process.env.EUREKA_SELF_ITERATION

  beforeEach(() => {
    vi.clearAllMocks()
    // f36 W3：非 SI config 变更不再走 restart（改为 reload + attach-only）；本用例
    // 验证「单飞只触发一次完整周期」，故固定在 SI（仍走 restart kill+spawn 语义）。
    process.env.EUREKA_SELF_ITERATION = '1'
  })

  afterEach(() => {
    if (prevSelfIteration === undefined) delete process.env.EUREKA_SELF_ITERATION
    else process.env.EUREKA_SELF_ITERATION = prevSelfIteration
  })

  it('并发双 invoke 触发 ensureReady：restart 只执行一次完整周期且两路共享同一结果', async () => {
    const manager = new OpenCodeKernelManager()
    // 注入：config 判定为已变化 → ensureReady 走 restart 分支
    vi.spyOn(manager, 'syncAllProviders').mockResolvedValue(1)

    const events: string[] = []
    let releaseRestart!: () => void
    const restartGate = new Promise<void>((resolve) => (releaseRestart = resolve))
    const restartSpy = vi.spyOn(manager, 'restart').mockImplementation(async () => {
      events.push('restart:start')
      await restartGate // 注入：拉长 restart 执行窗口，制造并发交错条件
      events.push('restart:end')
    })

    const p1 = manager.ensureReady()
    const p2 = manager.ensureReady()
    // 给两路微任务机会进入 restart 窗口（若存在竞态，两路都已 start）
    await new Promise((resolve) => setTimeout(resolve, 0))
    releaseRestart()
    const [r1, r2] = await Promise.all([p1, p2])

    // 竞态指纹：无互斥时 restart 被调用 2 次，序列呈 [start, start, end, end] 交错
    expect(restartSpy).toHaveBeenCalledTimes(1)
    expect(events).toEqual(['restart:start', 'restart:end'])
    // 并发两路必须共享同一次就绪结果
    expect(r1).toEqual(r2)
  })

  it('串行调用不去重：首次完成后再次 ensureReady 正常重新执行完整周期', async () => {
    const manager = new OpenCodeKernelManager()
    vi.spyOn(manager, 'syncAllProviders').mockResolvedValue(1)
    const restartSpy = vi.spyOn(manager, 'restart').mockResolvedValue(undefined)

    await manager.ensureReady()
    await manager.ensureReady()

    // 单飞只合并"在飞窗口"内的并发；已完成后的新调用必须独立执行
    expect(restartSpy).toHaveBeenCalledTimes(2)
  })
})
