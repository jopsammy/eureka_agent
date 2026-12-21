/**
 * tier③ 租约闸门协调器测试（f9 T6；spec §八 T5-3 协调结论的机械断言面）。
 *
 * 语义：两处写者（T5 演出期 bringup 租约 / T6 面板 panel 租约）写同一闸门，
 * 真值 = 租约集 OR；IPC 仅在 OR 翻转时发出（幂等去重）；上报失败回滚记账、
 * 下一次租约操作自然重试。
 */
import { describe, expect, it } from 'vitest'

import { createVisibilityGate } from '../visibilityGate'

function makeGate(fail = false) {
  const calls: boolean[] = []
  const gate = createVisibilityGate((open) => {
    calls.push(open)
    return fail ? Promise.reject(new Error('ipc down')) : Promise.resolve({ applied: true })
  })
  return { gate, calls }
}

describe('visibilityGate —— 租约制 OR 闸门（T5-3 协调）', () => {
  it('初始闭合；首个租约 → 一次 true 上报；重复持租幂等不上报', async () => {
    const { gate, calls } = makeGate()
    expect(gate.open).toBe(false)
    await gate.acquire('bringup')
    expect(calls).toEqual([true])
    expect(gate.open).toBe(true)
    await gate.acquire('bringup') // 幂等
    expect(calls).toEqual([true])
  })

  it('T5-3 交叠场景：bringup 收束写 false 时 panel 仍开 → 闸门保持 true（零 IPC）', async () => {
    const { gate, calls } = makeGate()
    await gate.acquire('bringup') // 演出活跃期（T5 语义扩展）
    await gate.acquire('panel') // 人类打开面板
    expect(calls).toEqual([true]) // OR 未翻转，不上报
    await gate.release('bringup') // 演出收束（T5 的 panelVisibility(false) 映射）
    expect(calls).toEqual([true]) // 面板仍开 → 零上报，tier③ 继续采样
    expect(gate.open).toBe(true)
    await gate.release('panel') // 面板关闭
    expect(calls).toEqual([true, false]) // OR 翻转 → 停采
    expect(gate.open).toBe(false)
  })

  it('反向交叠：面板先开，演出后收束 → 同样收敛到 OR', async () => {
    const { gate, calls } = makeGate()
    await gate.acquire('panel')
    await gate.acquire('bringup')
    await gate.release('panel')
    expect(calls).toEqual([true])
    expect(gate.open).toBe(true)
    await gate.release('bringup')
    expect(calls).toEqual([true, false])
  })

  it('未持有租约的 release 幂等不上报', async () => {
    const { gate, calls } = makeGate()
    await gate.release('panel')
    expect(calls).toEqual([])
  })

  it('上报失败 → 记账回滚，下一次租约操作自然重试（不静默丢失）', async () => {
    const { gate, calls } = makeGate(true)
    const r = await gate.acquire('bringup') // 上报 true 失败
    expect(calls).toEqual([true])
    expect(gate.open).toBe(false) // 记账已回滚
    expect(r.applied).toBe(false)
    await gate.release('bringup') // want=false === applied=false → 无需上报
    expect(calls).toEqual([true])
    await gate.acquire('panel') // want=true ≠ applied=false → 重试
    expect(calls).toEqual([true, true])
  })

  it('并发 acquire/release 串行结算（永不并发打 IPC）', async () => {
    let inflight = 0
    let maxInflight = 0
    const gate = createVisibilityGate((open) => {
      inflight++
      maxInflight = Math.max(maxInflight, inflight)
      return new Promise((res) =>
        setTimeout(() => {
          inflight--
          res({ applied: open })
        }, 1)
      )
    })
    await Promise.all([gate.acquire('a'), gate.acquire('b'), gate.release('a')])
    expect(maxInflight).toBe(1)
    expect(gate.open).toBe(true) // b 仍持有
  })
})
