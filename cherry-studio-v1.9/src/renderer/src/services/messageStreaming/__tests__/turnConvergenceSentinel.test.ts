// F17 R4 / K-d 回合超时收敛哨兵——状态机机械化单测（GREEN 正向 + RED 反事实两跑制）。
//
// 判据（阈值标定 = R3 设计稿 §一.2；变因对照 = popper-sword 手法 #7）：
//   D_ack（90s 零执行证据）/ D_div（已受理 + 核 idle + 静默 15s）/ D_self（重连证据
//   + 15s 静默）/ D_end（流收口 + 3s 宽限）。
//   RED 跑法：$env:F17_R4_REDFIRST='1'; vitest run <本文件> --testNamePattern RED-FIRST
//   （反事实断言期望 AssertionError = 判据非恒真证据；GREEN 跑法 = 本文件默认全跑）。
//
// 窗口常量复算：全部经注入 now() 手动时钟驱动——无真实等待、无 tick 计数依赖
// （含「kill 期 ~32s 停顿」时间戳差用例，R3 细勘 V-2 的计时纪律）。
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import {
  __disposeAllTurnSentinelsForTest,
  __setTurnSentinelTestConfigForTest,
  buildTurnConvergedError,
  probeKernelBusyFromBridge,
  TurnConvergenceSentinel,
  TURN_SENTINEL_CONSTANTS,
  type KernelBusyProbeResult,
  type TurnConvergenceReason,
  type TurnSentinelOptions
} from '../turnConvergenceSentinel'

const RED_RUN = typeof process !== 'undefined' && process.env?.F17_R4_REDFIRST === '1'

let clock = 0
const now = () => clock

interface Harness {
  sentinel: TurnConvergenceSentinel
  events: TurnConvergenceReason[]
  setActive: (v: boolean) => void
  probeCalls: number
  setProbe: (p: KernelBusyProbeResult) => void
}

const makeHarness = (overrides: Partial<TurnSentinelOptions> = {}): Harness => {
  const events: TurnConvergenceReason[] = []
  let active = true
  let probe: KernelBusyProbeResult = { reachable: true, busyIds: [] }
  const h: Harness = {
    sentinel: null as unknown as TurnConvergenceSentinel,
    events,
    setActive: (v) => {
      active = v
    },
    probeCalls: 0,
    setProbe: (p) => {
      probe = p
    }
  }
  h.sentinel = new TurnConvergenceSentinel({
    isMessageActive: () => active,
    kernelSessionId: () => 'ses_round1',
    bridgeBaseUrl: () => 'http://127.0.0.1:8770',
    probeKernel: async () => {
      h.probeCalls += 1
      return probe
    },
    onConverge: (reason) => events.push(reason),
    now,
    ...overrides
  })
  return h
}

beforeEach(() => {
  clock = 0
  __setTurnSentinelTestConfigForTest({})
})

afterEach(() => {
  __disposeAllTurnSentinelsForTest()
  __setTurnSentinelTestConfigForTest(null)
})

describe('K-d 哨兵状态机（GREEN 正向）', () => {
  it('G-D_ack：零执行证据到 90s ⇒ 收敛（89.999s 不收敛）', async () => {
    const { sentinel, events } = makeHarness()
    clock = TURN_SENTINEL_CONSTANTS.T_ACK_MS - 1
    expect(await sentinel.tick()).toBeNull()
    expect(events).toEqual([])
    clock = TURN_SENTINEL_CONSTANTS.T_ACK_MS
    expect(await sentinel.tick()).toBe('D_ack')
    expect(events).toEqual(['D_ack'])
    expect(sentinel.isDisposed).toBe(true)
    // 幂等：再 tick 不重复收敛
    expect(await sentinel.tick()).toBe('D_ack')
    expect(events).toEqual(['D_ack'])
  })

  it('G-D_ack：init 结构帧不算受理（先于 prompt 发出）⇒ 仍到点收敛', async () => {
    const { sentinel, events } = makeHarness()
    clock = 1_000
    sentinel.noteChunk({ type: 'raw', rawValue: { type: 'init' } })
    clock = TURN_SENTINEL_CONSTANTS.T_ACK_MS
    expect(await sentinel.tick()).toBe('D_ack')
    expect(events).toEqual(['D_ack'])
  })

  it('G-D_ack 不误伤：受理（执行证据）在 80s 到达 ⇒ 不触 D_ack', async () => {
    const { sentinel, events } = makeHarness({ kernelSessionId: () => undefined })
    clock = 80_000
    sentinel.noteChunk({ type: 'text-delta', text: 'hi' })
    clock = 100_000
    expect(await sentinel.tick()).toBeNull()
    expect(events).toEqual([])
  })

  it('G-D_div：已受理 + 核 idle + 静默 ≥15s ⇒ 收敛', async () => {
    const { sentinel, events } = makeHarness()
    clock = 5_000
    sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    clock = 20_000 // 静默恰 15s
    expect(await sentinel.tick()).toBe('D_div')
    expect(events).toEqual(['D_div'])
  })

  it('G-D_div 不误伤①（慢回合核 busy）：核侧有活动证据 ⇒ 不收敛', async () => {
    const h = makeHarness()
    clock = 5_000
    h.sentinel.noteChunk({ type: 'reasoning-delta', text: 'think' })
    h.setProbe({ reachable: true, busyIds: ['ses_round1'] })
    clock = 120_000
    expect(await h.sentinel.tick()).toBeNull()
    expect(h.events).toEqual([])
  })

  it('G-D_div 不误伤②（静默 <15s）：14.999s 不收敛', async () => {
    const { sentinel } = makeHarness()
    clock = 5_000
    sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    clock = 19_999
    expect(await sentinel.tick()).toBeNull()
  })

  it('G-D_div 不误伤③（受理前窗口）：仅 init + 核 idle + 无执行证据 ⇒ 不触 D_div（归 D_ack 域）', async () => {
    const { sentinel, events } = makeHarness()
    clock = 1_000
    sentinel.noteChunk({ type: 'raw', rawValue: { type: 'init' } })
    clock = 20_000
    expect(await sentinel.tick()).toBeNull()
    expect(events).toEqual([])
  })

  it('G-D_div 不误伤④（探针不可达）：无 idle 证据 ⇒ 失败关闭（不收敛）', async () => {
    const h = makeHarness()
    clock = 5_000
    h.sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    h.setProbe({ reachable: false, busyIds: [] })
    clock = 60_000
    expect(await h.sentinel.tick()).toBeNull()
    expect(h.events).toEqual([])
  })

  // ------------------------------------------------------------------
  // F21 R14 Lane A 案5（2026-10-11）【红先证·拆分重写】：本段原用例（重连 busy + 15s ⇒ 收敛）
  // 恰把缺陷当预期——「单拍瞬断即 latch」+「D_self 不查核 busy」两个缺陷所在。
  // 标定：pollInterval=5s（TURN_SENTINEL_CONSTANTS.POLL_INTERVAL_MS）——「瞬断持续 ≥1 拍」
  // = 连续 ≥2 拍不可达观测（claim 断线时长 ≥ 1×pollInterval 的确认级）。
  // ------------------------------------------------------------------
  it('G-D_self【红→绿·R14案5】持续断（≥1拍）+ 重连 + 15s 静默 + 核 busy ⇒ 不收敛', async () => {
    const h = makeHarness()
    clock = 5_000
    h.sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    // 持续断：连续 2 拍不可达（16000→21000 = 1×pollInterval，确认级脱线）
    h.setProbe({ reachable: false, busyIds: [] })
    clock = 16_000
    await h.sentinel.tick()
    clock = 21_000
    await h.sentinel.tick()
    expect(h.events).toEqual([])
    // 恢复拍（重连证据成立）——核仍 busy（D_div 被 busy 抑制；本锚证 D_self 不得落 busy）
    h.setProbe({ reachable: true, busyIds: ['ses_round1'] })
    clock = 26_000
    await h.sentinel.tick()
    expect(h.events).toEqual([])
    // 重连后 15s 静默 ∧ 核 busy ⇒ D_self 不得结算（修前：fire 落「回合中断」= 红）
    clock = 41_000
    expect(await h.sentinel.tick(), 'R14案5：核 busy ⇒ D_self 不得收敛').toBeNull()
    expect(h.events).toEqual([])
  })

  it('G-D_self【红→绿·R14案5】单拍瞬断（blip）不 latch：恢复后 busy 抗性 + 到点 idle ⇒ 落 D_div 而非 D_self', async () => {
    const h = makeHarness()
    clock = 5_000
    h.sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    // 单拍瞬断：仅 1 拍不可达 ⇒ 恢复拍不得 latch 重连（修前：latch ⇒ D_self 抢跑）
    h.setProbe({ reachable: false, busyIds: [] })
    clock = 16_000
    await h.sentinel.tick()
    h.setProbe({ reachable: true, busyIds: ['ses_round1'] })
    clock = 21_000
    await h.sentinel.tick()
    expect(h.events).toEqual([])
    // busy 抗性期（修前 reconnectAt=21000 潜伏；D_div 被 busy 抑制）
    clock = 31_000
    await h.sentinel.tick()
    expect(h.events).toEqual([])
    // 到点 idle：修前 D_self 抢跑（21000+15000）；修后无 latch ⇒ D_div（正确归因）
    h.setProbe({ reachable: true, busyIds: [] })
    clock = 36_000
    expect(await h.sentinel.tick(), '修前：单拍 blip 即 latch ⇒ D_self 抢跑（红）；修后 ⇒ D_div').toBe('D_div')
    expect(h.events).toEqual(['D_div'])
  })

  it('G-D_self 正例（防过度抑制）：持续断确认 + 重连 + 到点 idle ⇒ D_self 收敛', async () => {
    const h = makeHarness()
    clock = 5_000
    h.sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    // 持续断：连续 2 拍不可达（确认级）⇒ 恢复拍 latch 成立
    h.setProbe({ reachable: false, busyIds: [] })
    clock = 16_000
    await h.sentinel.tick()
    clock = 21_000
    await h.sentinel.tick()
    // 恢复拍：核仍 busy（D_div 被 busy 抑制；latch=26000 成立）
    h.setProbe({ reachable: true, busyIds: ['ses_round1'] })
    clock = 26_000
    await h.sentinel.tick()
    expect(h.events).toEqual([])
    // 到点 idle（reconnectAt+15000 = 41000）：D_self 先于 D_div 判定 ⇒ D_self
    h.setProbe({ reachable: true, busyIds: [] })
    clock = 41_000
    expect(await h.sentinel.tick()).toBe('D_self')
    expect(h.events).toEqual(['D_self'])
  })

  it('G-D_self 不误伤：重连后有事件到达 ⇒ 不收敛（D_div 亦被 busy 抑制）', async () => {
    const h = makeHarness()
    clock = 5_000
    h.sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    h.setProbe({ reachable: false, busyIds: [] })
    clock = 16_000
    await h.sentinel.tick()
    clock = 21_000
    await h.sentinel.tick()
    h.setProbe({ reachable: true, busyIds: ['ses_round1'] })
    clock = 26_000
    await h.sentinel.tick()
    clock = 28_000
    h.sentinel.noteChunk({ type: 'text-delta', text: 'b' })
    clock = 43_000
    expect(await h.sentinel.tick()).toBeNull()
    expect(h.events).toEqual([])
  })

  it('G-D_end：流收口 + 3s 宽限仍 processing ⇒ 收敛（宽限内不收敛）', async () => {
    const { sentinel, events } = makeHarness({ bridgeBaseUrl: () => null })
    clock = 1_000
    sentinel.noteStreamFinished()
    clock = 1_000 + TURN_SENTINEL_CONSTANTS.T_END_GRACE_MS - 1
    expect(await sentinel.tick()).toBeNull()
    clock = 1_000 + TURN_SENTINEL_CONSTANTS.T_END_GRACE_MS
    expect(await sentinel.tick()).toBe('D_end')
    expect(events).toEqual(['D_end'])
  })

  it('G-计时纪律：32s 主线程停顿（tick 迟到）后恢复 ⇒ 时间戳差判定仍正确（V-2 纪律）', async () => {
    const { sentinel, events } = makeHarness()
    clock = 5_000
    sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    // kill 期停顿：11.5s → 43.5s 无 tick（模拟 CDP 无响应 32s）
    clock = 43_500
    expect(await sentinel.tick()).toBe('D_div')
    expect(events).toEqual(['D_div'])
  })

  it('G-终态收兵：终态帧到达（noteTerminalFrame）⇒ 停表不收不收敛', async () => {
    const { sentinel, events } = makeHarness()
    clock = 5_000
    sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    sentinel.noteTerminalFrame()
    clock = 1_000_000
    expect(await sentinel.tick()).toBeNull()
    expect(events).toEqual([])
    expect(sentinel.isDisposed).toBe(true)
  })

  it('G-正常终态优先：消息离开活动集 ⇒ 收兵不收不收敛（不覆盖正常 success/error）', async () => {
    const h = makeHarness()
    clock = 95_000
    h.setActive(false)
    expect(await h.sentinel.tick()).toBeNull()
    expect(h.events).toEqual([])
  })

  it('G-收敛文案：buildTurnConvergedError 含原因可读文案', () => {
    expect(buildTurnConvergedError('D_div').message).toContain('中断')
    expect(buildTurnConvergedError('D_ack').message).toContain('受理超时')
  })
})

describe('桥探针解析（probeKernelBusyFromBridge）', () => {
  it('G-正常：{data: string[]} ⇒ reachable', async () => {
    const fetchMock = async () => ({ ok: true, json: async () => ({ data: ['ses_a', 'ses_b'] }) })
    await expect(probeKernelBusyFromBridge('http://x', fetchMock as unknown as typeof fetch)).resolves.toEqual({
      reachable: true,
      busyIds: ['ses_a', 'ses_b']
    })
  })

  it('G-非 2xx / 形状非法 / 网络异常 ⇒ 失败关闭 reachable=false', async () => {
    const notOk = async () => ({ ok: false, json: async () => ({}) })
    const badShape = async () => ({ ok: true, json: async () => ({ data: [1, 2] }) })
    const reject = async () => {
      throw new Error('ECONNREFUSED')
    }
    await expect(probeKernelBusyFromBridge('http://x', notOk as unknown as typeof fetch)).resolves.toEqual({
      reachable: false,
      busyIds: []
    })
    await expect(probeKernelBusyFromBridge('http://x', badShape as unknown as typeof fetch)).resolves.toEqual({
      reachable: false,
      busyIds: []
    })
    await expect(probeKernelBusyFromBridge('http://x', reject as unknown as typeof fetch)).resolves.toEqual({
      reachable: false,
      busyIds: []
    })
  })
})

// ---------------------------------------------------------------------------
// RED-FIRST（反事实，期望 AssertionError）——证明上述 GREEN 判据非恒真。
// 跑法：$env:F17_R4_REDFIRST='1'; vitest run <本文件> --testNamePattern RED-FIRST
// ---------------------------------------------------------------------------
describe.runIf(RED_RUN)('RED-FIRST 反事实（期望 AssertionError）', () => {
  it('RED-FIRST 1：D_ack 到点必须「不收敛」（反事实——实际收敛 ⇒ 断言失败）', async () => {
    const { sentinel, events } = makeHarness()
    clock = TURN_SENTINEL_CONSTANTS.T_ACK_MS
    await sentinel.tick()
    expect(events, '反事实：到点收敛实为正确行为，此处断言 empty 应失败').toEqual([])
  })

  it('RED-FIRST 2：D_div 条件齐备必须「不收敛」（反事实）', async () => {
    const { sentinel, events } = makeHarness()
    clock = 5_000
    sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    clock = 20_000
    await sentinel.tick()
    expect(events, '反事实：核 idle + 静默 15s 收敛实为正确行为').toEqual([])
  })

  it('RED-FIRST 3【R14案5 反事实】：重连+15s+核 busy 断言「收敛为 D_self」应失败（修后不收敛）', async () => {
    const h = makeHarness()
    clock = 5_000
    h.sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    h.setProbe({ reachable: false, busyIds: [] })
    clock = 16_000
    await h.sentinel.tick()
    clock = 21_000
    await h.sentinel.tick()
    h.setProbe({ reachable: true, busyIds: ['ses_round1'] })
    clock = 26_000
    await h.sentinel.tick()
    clock = 41_000
    await h.sentinel.tick()
    // 反事实：断言「核 busy 下收敛」——修复后不收敛（events=[]）⇒ 本断言必 AssertionError
    expect(h.events, '反事实：busy 盲区修复后不得收敛，此处断言收敛应失败').toEqual(['D_self'])
  })

  it('RED-FIRST 4【R14案5 反事实】：单拍 blip 断言「latch 并 D_self 抢跑」应失败（修后判 D_div）', async () => {
    const h = makeHarness()
    clock = 5_000
    h.sentinel.noteChunk({ type: 'text-delta', text: 'a' })
    h.setProbe({ reachable: false, busyIds: [] })
    clock = 16_000
    await h.sentinel.tick()
    h.setProbe({ reachable: true, busyIds: [] })
    clock = 21_000
    await h.sentinel.tick()
    clock = 36_000
    await h.sentinel.tick()
    // 反事实：断言「单拍瞬断即 latch 重连并 D_self 抢跑」——修复后为 D_div ⇒ 本断言必 AssertionError
    expect(h.events, '反事实：blip 加固后应判 D_div，此处断言 D_self 抢跑应失败').toEqual(['D_self'])
  })
})
