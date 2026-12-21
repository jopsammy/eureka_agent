/**
 * 订阅配平控制器（2026-12-10 D1 验证回修）——注入式接线红先证。
 *
 * 背景（VERDICT_AFTER_FIX D1）：A 的 IPC refcount 语义要求「每次成功 subscribe 有配对 unsubscribe」。
 * 旧组件 `reattach` 每次 subscribe 却无配对退订；卸载仍是无条件单次 unsubscribe，且
 * `compensateSubscriptionIfCancelled` 双重 drain 恒 0（空转）——计数单调增长、listener 泄漏、
 * 永久抑制 `no-subscriber→dirty`。
 *
 * 本测试直接驱动**组件 effect 所调用的同一控制器**（`subscribeMount` / `subscribeReattach` /
 * `release` / `releaseIfCancelled`），注入 mock subscribe/unsubscribe 断言计数与退订配平；
 * 组件级真实挂载断言另见 `AgentSessionMessages.r15f.test.tsx` 的 D1 用例。
 *
 * 红先证：把 `release()` 退化为「无条件单次 unsubscribe」或将 `releaseIfCancelled` 写成双重 drain
 * 时，用例①②④必红（应为 N 次退订却只 1 次 / 0 次）。
 */
import { describe, expect, it, vi } from 'vitest'

import { createSessionSubscriptionController } from '../sessionSubscriptionLedger'

describe('createSessionSubscriptionController（D1 订阅配平）', () => {
  it('① mount 1 + reattach 2 ⇒ release 逐次退订 3 次（配平，pending 归零）', async () => {
    const subscribe = vi.fn(async () => {})
    const unsubscribe = vi.fn()
    const controller = createSessionSubscriptionController({ subscribe, unsubscribe })

    expect(await controller.subscribeMount()).toBe(true)
    expect(await controller.subscribeReattach()).toBe(true)
    expect(await controller.subscribeReattach()).toBe(true)
    expect(controller.pending()).toBe(3)

    expect(controller.release()).toBe(3)
    expect(unsubscribe).toHaveBeenCalledTimes(3)
    expect(controller.pending()).toBe(0)
    expect(subscribe).toHaveBeenCalledTimes(3)
  })

  it('② subscribe 抛错不计数（mount 失败 + reattach 成功 ⇒ release 只退订 1 次）', async () => {
    let call = 0
    const subscribe = vi.fn(async () => {
      call += 1
      if (call === 1) throw new Error('ipc down')
    })
    const unsubscribe = vi.fn()
    const controller = createSessionSubscriptionController({ subscribe, unsubscribe })

    expect(await controller.subscribeMount()).toBe(false) // 抛错 ⇒ 不计数
    expect(await controller.subscribeReattach()).toBe(true) // 成功 ⇒ 计数 1
    expect(controller.pending()).toBe(1)
    expect(controller.release()).toBe(1)
    expect(unsubscribe).toHaveBeenCalledTimes(1)
    expect(subscribe).toHaveBeenCalledTimes(2)
  })

  it('③ release 幂等：二次 release 恒 0 次退订（不重复 drain）', async () => {
    const subscribe = vi.fn(async () => {})
    const unsubscribe = vi.fn()
    const controller = createSessionSubscriptionController({ subscribe, unsubscribe })

    await controller.subscribeMount()
    await controller.subscribeReattach()
    expect(controller.release()).toBe(2)
    expect(unsubscribe).toHaveBeenCalledTimes(2)
    expect(controller.release()).toBe(0)
    expect(unsubscribe).toHaveBeenCalledTimes(2)
  })

  it('④ releaseIfCancelled：未取消不消费计数；已取消只补偿一次（无双重 drain/空转）', async () => {
    const subscribe = vi.fn(async () => {})
    const unsubscribe = vi.fn()
    const controller = createSessionSubscriptionController({ subscribe, unsubscribe })

    await controller.subscribeMount()
    await controller.subscribeMount()
    // 未取消：不释放，保留计数 2
    expect(controller.releaseIfCancelled(() => false)).toBe(0)
    expect(controller.pending()).toBe(2)
    expect(unsubscribe).not.toHaveBeenCalled()
    // 已取消：只 drain 一次、逐次退订 2 次
    expect(controller.releaseIfCancelled(() => true)).toBe(2)
    expect(unsubscribe).toHaveBeenCalledTimes(2)
    expect(controller.pending()).toBe(0)
    // 再次已取消：0 次（幂等，无二次 drain）
    expect(controller.releaseIfCancelled(() => true)).toBe(0)
    expect(unsubscribe).toHaveBeenCalledTimes(2)
  })

  it('⑤ 单次退订抛错 fail-soft：其余退订仍逐次执行', async () => {
    const subscribe = vi.fn(async () => {})
    let n = 0
    const unsubscribe = vi.fn(() => {
      n += 1
      if (n === 1) throw new Error('unsub boom')
    })
    const controller = createSessionSubscriptionController({ subscribe, unsubscribe })
    await controller.subscribeMount()
    await controller.subscribeReattach()
    expect(controller.release()).toBe(2)
    expect(unsubscribe).toHaveBeenCalledTimes(2)
    expect(controller.pending()).toBe(0)
  })
})
