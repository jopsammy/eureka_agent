// G-6a 故障注入族·溢出注入（6a-3 ⑤，GN-004 G-6a 出口审查 keypoint：N-1 重订阅实测）。
//
// 注入点与归因边界（显式登记，不掩盖）：
// - OS/napi 层物理溢出（ReadDirectoryChangesW 内核缓冲撑爆 / fs.watch 队列溢出）
//   在本测试环境无确定性注入点（内核行为，概率性）——登记「当前不可判定」；
// - 「溢出信号到达 JS 层」以降的全链（err 回调 → onEngineError → fault-report +
//   N-1 即时全量复验 + resubscribe）用**真函数调用**确定性注入：
//   (engine as any).onParcelEvents(root, new Error('... Buffer overflow ...'), [])
//   / (engine as any).onFsEvent(root, 'rename', null)——调的是产品真代码的
//   真错误处理路径（TS private 仅编译期修饰），非 mock 假死。
//
// 「即时复验」的确定性判别设计（禁用计时撞概率）：
// - 改动落在**引擎盲区**（路径含 node_modules 段：parcel 引擎级 ignorePaths +
//   fs.watch JS 早退 matcher 双侧盲区）→ 引擎永不发该路径事件，帧到达的唯一
//   来源 = 复验地板；
// - 复验周期拉长到 T=2000ms：周期路径最早 2000ms 后检出；N-1 即时复验
//   （reportEngineFault 同步触发 revalidateNow）预期 <50ms（G-1a 实测 per-path
//   stat ≤0.1ms + 小文件 hash <1ms + 调度 <20ms，×3 余量）。断言窗 1000ms
//   = T/2——两侧各留 ≥3× 余量，干净分离「即时」与「周期」。
// - 重订阅第二证据源：① subs Map 记录对象更换（状态快照）② resubscribe 后
//   写引擎**可见**文件真帧到达（行为证据——新订阅功能正常的最强判据）。
// - ENGINE_EVENT_TIMEOUT_MS = 5000：真引擎事件回环底噪窗（同断流族标定）。
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { normalizePath } from '../../../shared/pathNorm'
import { PROTOCOL_VERSION } from '../../../shared/protocol'
import type { EngineFault } from '../../engine/engineAdapter'
import { FsWatchAdapter } from '../../engine/fsWatchAdapter'
import { ParcelEngineAdapter } from '../../engine/parcelEngineAdapter'
import { HostRuntime, type HostPortLike } from '../../hostRuntime'

const T = 2000
const IMMEDIATE_ASSERT_MS = 1000 // = T/2；即时复验预期 <50ms（×3 余量），周期路径 ≥2000ms
const ENGINE_EVENT_TIMEOUT_MS = 5000

class FakePort implements HostPortLike {
  readonly sent: Array<{ type: string; payload: Record<string, unknown> }> = []
  private readonly listeners: Record<'message' | 'close', Array<(arg?: unknown) => void>> = {
    message: [],
    close: []
  }
  on(event: 'close' | 'message', listener: (arg?: unknown) => void): void {
    this.listeners[event].push(listener)
  }
  postMessage(message: unknown): void {
    this.sent.push(message as { type: string; payload: Record<string, unknown> })
  }
  emitMessage(raw: unknown): void {
    for (const cb of this.listeners.message) cb(raw)
  }
}

const byType = (port: FakePort, type: string) => port.sent.filter((m) => m.type === type)
const framesOf = (port: FakePort) =>
  byType(port, 'frame-batch').flatMap(
    (m) => (m.payload as { frames: Array<Record<string, unknown>> }).frames
  )
const faultsOf = (port: FakePort, kind: string) =>
  byType(port, 'fault-report').filter((m) => (m.payload as { kind: string }).kind === kind)
const msg = (type: string, payload: unknown, id: string) => ({
  version: PROTOCOL_VERSION,
  type,
  id,
  payload
})

const sleep = (ms: number) => new Promise((res) => setTimeout(res, ms))

async function waitFor(cond: () => boolean, timeoutMs: number, stepMs = 10): Promise<number> {
  const t0 = Date.now()
  while (!cond()) {
    if (Date.now() - t0 > timeoutMs) throw new Error(`waitFor 超时（${timeoutMs}ms）`)
    await sleep(stepMs)
  }
  return Date.now() - t0
}

describe('6a-3 故障注入·溢出（N-1 重订阅实测）', () => {
  let dir: string
  let port: FakePort

  beforeEach(() => {
    dir = mkdtempSync(join(tmpdir(), 'g6a-overflow-'))
    port = new FakePort()
  })
  afterEach(() => {
    rmSync(dir, { recursive: true, force: true })
  })

  /** 引擎盲区文件（node_modules 段：parcel ignorePaths + fs.watch JS 早退双盲区）。 */
  function blindSpotFile(): string {
    const d = join(dir, 'node_modules')
    mkdirSync(d, { recursive: true })
    const f = join(d, 'probe.txt')
    writeFileSync(f, 'v1')
    return f
  }

  it('绿·parcel 形态：Buffer overflow 注入 → fault-report + N-1 即时复验 + 重订阅真实发生', async () => {
    let runtime!: HostRuntime
    const engine = new ParcelEngineAdapter({
      onFault: (f: EngineFault) => runtime?.reportEngineFault(f)
    })
    runtime = new HostRuntime(port, engine, {
      exit: () => undefined,
      enablePipeline: true,
      pipeline: { debounceMs: 20, revalidateIntervalMs: T }
    })
    await runtime.start()
    expect(byType(port, 'engine-self-check')[0].payload).toMatchObject({ ok: true, backend: 'parcel-windows' })

    port.emitMessage(msg('watch-roots', { roots: [dir] }, 'ov-watch'))
    await waitFor(() => byType(port, 'ack').length > 0, ENGINE_EVENT_TIMEOUT_MS)
    await (engine as { settled(): Promise<void> }).settled()
    const rootKey = normalizePath(dir)
    const subBefore = (engine as unknown as { subs: Map<string, unknown> }).subs.get(rootKey)
    expect(subBefore).toBeDefined()

    // seed 盲区文件入兴趣集（溢出丢事件的兜底靶标）
    const blind = blindSpotFile()
    port.emitMessage(msg('seed-fingerprint', { path: blind }, 'ov-seed'))
    // 重订阅行为证据靶标：引擎可见文件预先存在并 seed——Guard 语义下首见文件只建
    // 基线不出帧（E2 电平），须先建基线，resubscribe 后的改动才产帧。
    const visible = join(dir, 'visible-after-resub.txt')
    writeFileSync(visible, 'v1-baseline')
    port.emitMessage(msg('seed-fingerprint', { path: visible }, 'ov-seed-visible'))
    await waitFor(
      () =>
        runtime.observedPipeline!.getInterest().includes(normalizePath(blind)) &&
        runtime.observedPipeline!.getInterest().includes(normalizePath(visible)),
      ENGINE_EVENT_TIMEOUT_MS
    )

    // 溢出注入（真函数调用真 err 路径）+ 同步盲区改动（模拟溢出窗口丢事件）
    writeFileSync(blind, 'v2-during-overflow')
    ;(engine as unknown as {
      onParcelEvents(root: string, err: Error, events: unknown[]): void
    }).onParcelEvents(rootKey, new Error('readDirectoryChanges error: Buffer overflow'), [])

    // 断言1：fault-report(engine-overflow) 到达（N-1 上报真路径）
    await waitFor(() => faultsOf(port, 'engine-overflow').length > 0, ENGINE_EVENT_TIMEOUT_MS)
    const fault = faultsOf(port, 'engine-overflow')[0].payload as { detail?: string }
    expect(String(fault.detail)).toMatch(/resubscribe/)

    // 断言2：N-1 即时全量复验——帧在 <T/2 内到达（周期路径 ≥T=2000ms，干净分离）
    const framesBefore = framesOf(port).length
    const elapsed = await waitFor(() => framesOf(port).length > framesBefore, IMMEDIATE_ASSERT_MS)
    expect(elapsed).toBeLessThan(IMMEDIATE_ASSERT_MS)
    expect(framesOf(port)[framesOf(port).length - 1]).toMatchObject({
      path: normalizePath(blind),
      kind: 'change'
    })
    console.log(
      `[6a-3⑤绿·parcel] 溢出→fault-report + 即时复验：盲区帧收敛=${elapsed}ms(<T/2=${IMMEDIATE_ASSERT_MS}，` +
        `周期路径≥${T}ms 不可能——即时性确定性判别）`
    )

    // 断言3：重订阅真实发生（双证据源）
    await (engine as { settled(): Promise<void> }).settled()
    const subAfter = (engine as unknown as { subs: Map<string, unknown> }).subs.get(rootKey)
    expect(subAfter).toBeDefined()
    expect(subAfter).not.toBe(subBefore) // 证据①：订阅记录对象更换
    const framesBeforeVisible = framesOf(port).length
    writeFileSync(visible, 'v2-proof-new-subscription-works')
    await waitFor(() => framesOf(port).length > framesBeforeVisible, ENGINE_EVENT_TIMEOUT_MS)
    const visibleFrames = framesOf(port).slice(framesBeforeVisible)
    expect(visibleFrames.some((f) => f.path === normalizePath(visible))).toBe(true)
    console.log(
      `[6a-3⑤绿·parcel·重订阅] subs记录更换=${subAfter !== subBefore} + resubscribe 后可见文件真帧到达` +
        `（新订阅功能正常的行为证据）`
    )
    await engine.close()
  }, 30000)

  it('绿·fs.watch 形态：filename=null 疑溢出（F-2）→ fault-report + N-1 即时复验兜底', async () => {
    let runtime!: HostRuntime
    const engine = new FsWatchAdapter({
      onFault: (f: EngineFault) => runtime?.reportEngineFault(f)
    })
    runtime = new HostRuntime(port, engine, {
      exit: () => undefined,
      enablePipeline: true,
      pipeline: { debounceMs: 20, revalidateIntervalMs: T }
    })
    await runtime.start()
    expect(byType(port, 'engine-self-check')[0].payload).toMatchObject({
      ok: true,
      backend: 'fs-watch-recursive'
    })

    port.emitMessage(msg('watch-roots', { roots: [dir] }, 'ovf-watch'))
    await waitFor(() => byType(port, 'ack').length > 0, ENGINE_EVENT_TIMEOUT_MS)

    const blind = blindSpotFile()
    port.emitMessage(msg('seed-fingerprint', { path: blind }, 'ovf-seed'))
    await waitFor(
      () => runtime.observedPipeline!.getInterest().includes(normalizePath(blind)),
      ENGINE_EVENT_TIMEOUT_MS
    )

    // F-2 疑溢出注入（fs.watch 无显式 err 信号形态：filename=null = 诊断上报点）
    writeFileSync(blind, 'v2-during-overflow')
    ;(engine as unknown as { onFsEvent(root: string, t: string, f: string | null): void }).onFsEvent(
      normalizePath(dir),
      'rename',
      null
    )

    await waitFor(() => faultsOf(port, 'engine-overflow').length > 0, ENGINE_EVENT_TIMEOUT_MS)
    const fault = faultsOf(port, 'engine-overflow')[0].payload as { detail?: string }
    expect(String(fault.detail)).toMatch(/filename=null/)

    const framesBefore = framesOf(port).length
    const elapsed = await waitFor(() => framesOf(port).length > framesBefore, IMMEDIATE_ASSERT_MS)
    expect(elapsed).toBeLessThan(IMMEDIATE_ASSERT_MS)
    expect(framesOf(port)[framesOf(port).length - 1]).toMatchObject({
      path: normalizePath(blind),
      kind: 'change'
    })
    console.log(
      `[6a-3⑤绿·fs.watch] F-2 null 事件→fault-report + 即时复验：盲区帧收敛=${elapsed}ms(<T/2=${IMMEDIATE_ASSERT_MS})` +
        `（fs.watch 无 resubscribe 语义——F-2 设计：丢事件防线 = 复验地板，无重订阅断言项）`
    )
    await engine.close()
  }, 30000)

  it('红：溢出注入 + 无复验地板（enablePipeline=false 直通形态）→ fault 上报在但盲区改动超窗零帧', async () => {
    // 无防护形态 = G-2/G-3a 直通路径（pipeline 缺省关闭）：fault-report 照常上报，
    // 但 N-1 即时复验不存在（reportEngineFault 内 this.pipeline=null）——
    // 证明「有 fault 上报 ≠ 有兜底」，即时复验是必要件。
    let runtime!: HostRuntime
    const engine = new FsWatchAdapter({
      onFault: (f: EngineFault) => runtime?.reportEngineFault(f)
    })
    runtime = new HostRuntime(port, engine, { exit: () => undefined }) // enablePipeline 缺省 false
    await runtime.start()

    port.emitMessage(msg('watch-roots', { roots: [dir] }, 'ovr-watch'))
    await waitFor(() => byType(port, 'ack').length > 0, ENGINE_EVENT_TIMEOUT_MS)

    const blind = blindSpotFile()
    writeFileSync(blind, 'v2-during-overflow')
    ;(engine as unknown as { onFsEvent(root: string, t: string, f: string | null): void }).onFsEvent(
      normalizePath(dir),
      'rename',
      null
    )

    // fault-report 仍到达（上报链不依赖 pipeline）
    await waitFor(() => faultsOf(port, 'engine-overflow').length > 0, ENGINE_EVENT_TIMEOUT_MS)
    // 盲区改动：无复验地板 → 超窗零帧（引擎盲区 + 无兜底 = 永久丢失）
    const framesBefore = framesOf(port).length
    const staleMs = IMMEDIATE_ASSERT_MS + 500
    await sleep(staleMs)
    expect(framesOf(port)).toHaveLength(framesBefore)
    console.log(
      `[6a-3⑤红] 无复验地板形态：fault-report 到达但盲区改动 ${staleMs}ms 零帧（溢出丢事件永久丢失，` +
        `证明 N-1 即时复验是兜底必要件而非装饰）`
    )
    await engine.close()
  }, 30000)
})
