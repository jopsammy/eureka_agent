/**
 * 最终回复漏吐（尾段/整轮）· 反式对账协调器 —— 红先证单测（2026-12-09）。
 *
 * 变更档：.trae/documents/20261209_模块8_最终回复漏吐反式对账修复.md。
 * 证据包：test_reports/final_reply_drop_20261209/run_20261209_2002/（bus 无订阅者丢帧 + markDirty；
 *   丢帧期 count 冻结 ⇒ syncFromKernel effect 不重跑 ⇒ dirty 无人消费）。
 *
 * 判据（本叶首要验收）：已挂载视图 + 发生丢帧(dirty=true) + 无新输入 + 无 count 变化
 *   ⇒ 在有界时间内主动对账（reconcile 被调用）并收敛（dirty 清除后不再重复拉取）。
 * RED（改前/关闭安全网形）：dirty=true 但仅在 count 变化/mount 才对账 ⇒ 定时器路径不触发 reconcile。
 *
 * 纯逻辑（无 React/DOM）：走 jsdom `renderer` project（AGENTS §4.8 纯逻辑例外），无需 vitest.config.ts 改动。
 */
import { describe, expect, it, vi } from 'vitest'

import { DEFAULT_FINAL_REPLY_RECONCILE_POLL_MS, FinalReplyReconciler } from '../finalReplyReconcile'

interface CtxState {
  dirty: boolean
  streaming: boolean
  probe: { running?: boolean; source?: string } | null | undefined
  reconciles: number
  terminalWhileStreaming: number
  active: number
  maxConcurrent: number
  holdReconcile: boolean
  gateResolve: (() => void) | null
}

const makeCtx = (init: Partial<CtxState> = {}) => {
  const state: CtxState = {
    dirty: true,
    streaming: false,
    probe: undefined,
    reconciles: 0,
    terminalWhileStreaming: 0,
    active: 0,
    maxConcurrent: 0,
    holdReconcile: false,
    gateResolve: null,
    ...init
  }
  const isSessionDirty = vi.fn(async (_sid: string) => ({ dirty: state.dirty }))
  const reconcile = vi.fn(async () => {
    state.active += 1
    state.maxConcurrent = Math.max(state.maxConcurrent, state.active)
    if (state.holdReconcile) {
      await new Promise<void>((resolve) => {
        state.gateResolve = resolve
      })
    }
    state.active -= 1
    state.reconciles += 1
    state.dirty = false
  })
  const probeKernelRunning = vi.fn(async (_sid: string) => state.probe)
  const onTerminalWhileStreaming = vi.fn(() => {
    state.terminalWhileStreaming += 1
  })
  const reconciler = new FinalReplyReconciler({
    sessionId: 'session-drop-test',
    isSessionDirty,
    reconcile,
    isStreaming: () => state.streaming,
    probeKernelRunning,
    onTerminalWhileStreaming,
    pollMs: 10
  })
  return { state, reconciler, isSessionDirty, reconcile, probeKernelRunning, onTerminalWhileStreaming }
}

const delay = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

const waitUntil = async (predicate: () => boolean | Promise<boolean>, timeoutMs = 1500, stepMs = 5) => {
  const start = Date.now()
  while (Date.now() - start < timeoutMs) {
    if (await predicate()) return true
    await delay(stepMs)
  }
  return false
}

describe('FinalReplyReconciler（反式对账安全网）', () => {
  it('默认轮询周期落在要求区间 1200–2000ms', () => {
    expect(DEFAULT_FINAL_REPLY_RECONCILE_POLL_MS).toBeGreaterThanOrEqual(1200)
    expect(DEFAULT_FINAL_REPLY_RECONCILE_POLL_MS).toBeLessThanOrEqual(2000)
  })

  it('核心【红锚】dirty=true + 非流式 + 无 count 变化 ⇒ 有界时间内主动对账并收敛', async () => {
    const { state, reconciler } = makeCtx({ dirty: true, streaming: false })
    reconciler.start()
    try {
      const reconciled = await waitUntil(() => state.reconciles >= 1)
      expect(reconciled, 'dirty 驱动：定时器路径必须触发对账（改前仅 count 变化/mount 才拉）').toBe(true)

      // 收敛：reconcile 已清 dirty ⇒ 后续 tick 不再重复拉取（不放大 GetHistory）
      await delay(120)
      expect(state.reconciles, 'dirty 清除后必须收敛，不得无限对账').toBe(1)
    } finally {
      reconciler.stop()
    }
  })

  it('dirty=false ⇒ 不触发对账（不 clobber、无冗余 GetHistory）', async () => {
    const { state, reconciler, isSessionDirty } = makeCtx({ dirty: false })
    reconciler.start()
    try {
      await delay(150)
      expect(isSessionDirty).toHaveBeenCalled()
      expect(state.reconciles).toBe(0)
    } finally {
      reconciler.stop()
    }
  })

  it('流式态 + 核确在跑 ⇒ 延迟，不 clobber 正在流式的正文；结束后补对账', async () => {
    const { state, reconciler } = makeCtx({
      dirty: true,
      streaming: true,
      probe: { running: true, source: 'http' }
    })
    reconciler.start()
    try {
      await delay(120)
      expect(state.reconciles, '回合确在跑时不得覆盖流式正文').toBe(0)
      expect(reconciler.metrics().deferredWhileStreaming).toBeGreaterThanOrEqual(1)

      // 回合结束（loading→false）后下一 tick 补对账
      state.streaming = false
      const reconciled = await waitUntil(() => state.reconciles >= 1)
      expect(reconciled, '终态后必须补对账').toBe(true)
    } finally {
      reconciler.stop()
    }
  })

  it('流式态但核探针确认已非运行（终态帧亦丢）⇒ 收口终态 + 对账', async () => {
    const { state, reconciler, onTerminalWhileStreaming } = makeCtx({
      dirty: true,
      streaming: true,
      probe: { running: false, source: 'no-mapping' }
    })
    reconciler.start()
    try {
      const reconciled = await waitUntil(() => state.reconciles >= 1)
      expect(reconciled).toBe(true)
      expect(onTerminalWhileStreaming, '确认核 idle ⇒ 收回 loading/收口流').toHaveBeenCalledTimes(1)
    } finally {
      reconciler.stop()
    }
  })

  it('流式态 + 核态不可判定(source=unknown) ⇒ 延迟（fail-closed，不冒覆盖风险）', async () => {
    const { state, reconciler } = makeCtx({
      dirty: true,
      streaming: true,
      probe: { running: false, source: 'unknown' }
    })
    reconciler.start()
    try {
      await delay(120)
      expect(state.reconciles).toBe(0)
      expect(reconciler.metrics().deferredWhileStreaming).toBeGreaterThanOrEqual(1)
    } finally {
      reconciler.stop()
    }
  })

  it('单飞：在途对账期间多次 tick 不得并发二次拉取', async () => {
    const { state, reconciler } = makeCtx({ dirty: true, streaming: false, holdReconcile: true })
    reconciler.start()
    try {
      const inFlight = await waitUntil(() => state.active === 1)
      expect(inFlight, '首个对账应进入在途').toBe(true)

      // 在途期间继续走多个 tick
      await delay(120)
      expect(state.maxConcurrent, '在途守卫必须阻止并发二次拉取').toBe(1)

      // 放行在途 ⇒ 收口一次
      state.holdReconcile = false
      state.gateResolve?.()
      const done = await waitUntil(() => state.reconciles >= 1)
      expect(done).toBe(true)
      await delay(60)
      expect(state.maxConcurrent).toBe(1)
    } finally {
      reconciler.stop()
    }
  })

  it('notifyTurnSettled（loading→false 边沿）立即补一次对账', async () => {
    const { state, reconciler } = makeCtx({ dirty: true, streaming: false })
    // 不 start：仅靠终态边沿触发（验证独立于轮询的收口路径）
    reconciler.notifyTurnSettled()
    const reconciled = await waitUntil(() => state.reconciles >= 1)
    expect(reconciled).toBe(true)
    reconciler.stop()
  })

  it('stop() 清理：停止后不再对账', async () => {
    const { state, reconciler } = makeCtx({ dirty: true, streaming: false })
    reconciler.start()
    reconciler.stop()
    await delay(100)
    expect(state.reconciles).toBe(0)
  })
})

// ============================================================================================
// 2026-12-10 GN-004 返回后 GUI 冻结残修 B：安全网「停滞触发 + 追加式合并」
// --------------------------------------------------------------------------------------------
// 新增 deps：visibleSignature / mergeStalledTurn / stallMs / mergeIntervalMs / maxStallMergeAttempts。
// 判据：回合未收口（streaming 或 turnInProgress）∧ 核 running===true ∧ 可见签名在 stallMs 内
//   未变化 ⇒ 调 mergeStalledTurn（区间节流 + 每回合尝试上限 + 单飞）；**不得走 REPLACE**。
//   签名变化 / 回合终态 / 核非 running ⇒ 重置停滞计数；running=false 走既有 dirty 路径。
// 红先证：未接线停滞分支时 mergeStalledTurn 调用恒 0 ⇒ 用例 ①/④/⑤ 必红。
// ============================================================================================
interface StallCtxInit {
  dirty?: boolean
  streaming?: boolean
  turnInProgress?: boolean
  running?: boolean
  source?: string
  signature?: string
  stallMs?: number
  mergeIntervalMs?: number
  max?: number
}

const makeStallCtx = (init: StallCtxInit = {}) => {
  const state = {
    dirty: init.dirty ?? false,
    streaming: init.streaming ?? true,
    turnInProgress: init.turnInProgress ?? true,
    running: init.running ?? true,
    source: init.source ?? 'mirror',
    signature: init.signature ?? 'sig-1',
    reconciles: 0,
    merges: 0,
    mergeResult: { appended: 2, updated: 0 }
  }
  const isSessionDirty = vi.fn(async (_sid: string) => ({ dirty: state.dirty }))
  const reconcile = vi.fn(async () => {
    state.reconciles += 1
    state.dirty = false
  })
  const mergeStalledTurn = vi.fn(async () => {
    state.merges += 1
    return state.mergeResult
  })
  const probeKernelRunning = vi.fn(async (_sid: string) => ({ running: state.running, source: state.source }))
  const onTerminalWhileStreaming = vi.fn()
  const reconciler = new FinalReplyReconciler({
    sessionId: 'session-stall-test',
    isSessionDirty,
    reconcile,
    isStreaming: () => state.streaming,
    isTurnInProgress: () => state.turnInProgress,
    probeKernelRunning,
    visibleSignature: () => state.signature,
    mergeStalledTurn,
    stallMs: init.stallMs ?? 0,
    mergeIntervalMs: init.mergeIntervalMs ?? 0,
    maxStallMergeAttempts: init.max ?? 10,
    onTerminalWhileStreaming,
    pollMs: 10
  })
  return { state, reconciler, reconcile, mergeStalledTurn, onTerminalWhileStreaming, probeKernelRunning }
}

describe('FinalReplyReconciler（停滞触发 + 追加式合并，残修 B）', () => {
  it('① 停滞触发 merge 且 REPLACE=0（dirty=false 也能补）', async () => {
    const { state, reconciler } = makeStallCtx({ dirty: false, streaming: true, running: true, signature: 'sig-1' })
    await reconciler.attempt() // 建立签名基线
    await reconciler.attempt() // 签名未变 + 核 running ⇒ 停滞 merge
    expect(state.merges, '停滞必须触发追加式合并').toBeGreaterThanOrEqual(1)
    expect(state.reconciles, '停滞合并不得走 REPLACE').toBe(0)
    expect(reconciler.metrics().stalledMergeAttempts).toBeGreaterThanOrEqual(1)
    expect(reconciler.metrics().stalledMergeApplied).toBeGreaterThanOrEqual(1)
  })

  it('② 可见签名变化 ⇒ 不触发 merge（真在推进）', async () => {
    const { state, reconciler } = makeStallCtx({ dirty: false, streaming: true, running: true })
    state.signature = 'sig-1'
    await reconciler.attempt()
    state.signature = 'sig-2'
    await reconciler.attempt()
    state.signature = 'sig-3'
    await reconciler.attempt()
    expect(state.merges, '签名持续变化 ⇒ 视为有进展，不合并').toBe(0)
  })

  it('③ 核 running=false ⇒ 走既有路径收口对账，不误 merge', async () => {
    const { state, reconciler, onTerminalWhileStreaming } = makeStallCtx({
      dirty: true,
      streaming: true,
      running: false,
      source: 'http'
    })
    await reconciler.attempt() // dirty 路径：running=false 确认 ⇒ 收口 + REPLACE
    expect(state.reconciles, 'running=false 走既有收口对账').toBe(1)
    expect(state.merges, '核非运行不得触发停滞合并').toBe(0)
    expect(onTerminalWhileStreaming).toHaveBeenCalled()
    // 第二次：签名基线在场且核非运行 ⇒ 停滞分支重置，不 merge
    await reconciler.attempt()
    expect(state.merges).toBe(0)
  })

  it('④ 每回合尝试上限生效', async () => {
    const { state, reconciler } = makeStallCtx({
      dirty: false,
      streaming: true,
      running: true,
      stallMs: 0,
      mergeIntervalMs: 0,
      max: 2
    })
    await reconciler.attempt() // 基线
    await reconciler.attempt() // merge 1
    await reconciler.attempt() // merge 2
    await reconciler.attempt() // 达上限 ⇒ 不再 merge
    await reconciler.attempt()
    expect(state.merges).toBe(2)
  })

  it('⑤ 区间节流生效（mergeIntervalMs 内不重复合并）', async () => {
    const { state, reconciler } = makeStallCtx({
      dirty: false,
      streaming: true,
      running: true,
      stallMs: 0,
      mergeIntervalMs: 60_000,
      max: 10
    })
    await reconciler.attempt() // 基线
    await reconciler.attempt() // merge 1
    await reconciler.attempt() // 节流窗内 ⇒ 跳过
    await reconciler.attempt()
    expect(state.merges).toBe(1)
  })
})

// ============================================================================================
// 2026-12-18 回修（独立复核 round3 中等问题）：notifyTurnSettled 终态边沿即时补查
// 不得被最小对账间隔/无变化退避门拦截（既有语义 = loading true→false 时立即补一次对账）；
// 仅绕过冷却门一次，仍保留 inFlight / 流式 / 回合进行中 / dirty / 错误守卫；
// 定时 tick 冷却行为不变；绕过不得永久打开。
// 红先证：修前冷却窗内 notifyTurnSettled 被 deferredWhileCooldown 挡下、reconciles 不增。
// ============================================================================================
const makeCooldownNotifyCtx = (
  init: {
    streaming?: boolean
    holdReconcile?: boolean
    probe?: { running?: boolean; source?: string }
  } = {}
) => {
  const state = {
    dirty: true,
    streaming: init.streaming ?? false,
    reconciles: 0,
    active: 0,
    maxConcurrent: 0,
    nowMs: 0,
    signature: 'sig-1',
    hold: init.holdReconcile ?? false,
    release: null as null | (() => void)
  }
  const isSessionDirty = vi.fn(async (_sid: string) => ({ dirty: state.dirty }))
  const reconcile = vi.fn(async () => {
    state.active += 1
    state.maxConcurrent = Math.max(state.maxConcurrent, state.active)
    if (state.hold) {
      await new Promise<void>((resolve) => {
        state.release = resolve
      })
    }
    state.active -= 1
    state.reconciles += 1
  })
  const probeKernelRunning = vi.fn(
    async (_sid: string) => init.probe ?? { running: true, source: 'http' }
  )
  const reconciler = new FinalReplyReconciler({
    sessionId: 'session-cooldown-notify',
    isSessionDirty,
    reconcile,
    isStreaming: () => state.streaming,
    probeKernelRunning,
    visibleSignature: () => state.signature,
    minReconcileIntervalMs: 5000,
    maxReconcileBackoffMs: 20000,
    now: () => state.nowMs,
    pollMs: 10
  })
  return { state, reconciler, reconcile, isSessionDirty, probeKernelRunning }
}

describe('FinalReplyReconciler（终态边沿 notifyTurnSettled 绕过冷却一次，2026-12-18 回修）', () => {
  it('冷却窗口内 notifyTurnSettled 立即执行一次 reconcile；定时 tick 冷却不变且不永久打开', async () => {
    const { state, reconciler } = makeCooldownNotifyCtx()
    await reconciler.attempt() // t=0：首次对账（建立冷却窗）
    expect(state.reconciles).toBe(1)

    state.nowMs = 1000
    await reconciler.attempt() // 冷却窗内普通 tick/attempt 仍被拦截
    expect(state.reconciles, '冷却窗内定时 tick 不得对账').toBe(1)
    expect(reconciler.metrics().deferredWhileCooldown).toBe(1)

    reconciler.notifyTurnSettled() // 终态边沿：绕过冷却一次，立即补对账
    const bypassed = await waitUntil(() => state.reconciles === 2, 200)
    expect(bypassed, '终态边沿必须立即补一次对账（不得延迟到退避窗后）').toBe(true)
    expect(state.reconciles).toBe(2)

    // 绕过仅一次、不永久打开：其后冷却窗内普通 attempt 仍被拦截
    state.nowMs = 2000
    await reconciler.attempt()
    expect(state.reconciles, 'notify 后冷却门必须恢复生效').toBe(2)
    expect(reconciler.metrics().deferredWhileCooldown).toBe(2)

    // 下一次终态边沿仍可再绕过一次
    reconciler.notifyTurnSettled()
    const bypassedAgain = await waitUntil(() => state.reconciles === 3, 200)
    expect(bypassedAgain).toBe(true)
    expect(state.reconciles).toBe(3)
  })

  it('notifyTurnSettled 绕过冷却但仍受 inFlight 守卫约束（不并发二次拉取、不排队补跑）', async () => {
    const { state, reconciler } = makeCooldownNotifyCtx({ holdReconcile: true })
    const first = reconciler.attempt()
    const inFlight = await waitUntil(() => state.active === 1, 200)
    expect(inFlight).toBe(true)

    state.nowMs = 1000
    reconciler.notifyTurnSettled()
    await delay(40)
    expect(state.maxConcurrent, 'inFlight 期间 notify 不得并发二次对账').toBe(1)
    expect(state.reconciles).toBe(0)

    state.hold = false
    state.release?.()
    await first
    const done = await waitUntil(() => state.reconciles === 1, 200)
    expect(done).toBe(true)
    await delay(40)
    expect(state.reconciles, 'inFlight 期间被吞掉的 notify 不得在之后排队补跑').toBe(1)
    expect(state.maxConcurrent).toBe(1)
  })

  it('notifyTurnSettled 绕过冷却但仍受流式守卫约束（核 running=true ⇒ 延迟）', async () => {
    const { state, reconciler } = makeCooldownNotifyCtx({
      streaming: true,
      probe: { running: true, source: 'http' }
    })
    reconciler.notifyTurnSettled()
    await delay(80)
    expect(state.reconciles, '流式态核确在跑时终态边沿不得 clobber').toBe(0)
    expect(reconciler.metrics().deferredWhileStreaming).toBeGreaterThanOrEqual(1)
    expect(reconciler.metrics().deferredWhileCooldown).toBe(0)
  })
})
