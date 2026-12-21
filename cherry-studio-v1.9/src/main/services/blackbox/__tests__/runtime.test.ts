/**
 * BlackboxRuntime 单元测试（f9 T4 判据② cherry 运行时侧：§九 节拍三层级恒定性）。
 *
 * 覆盖：
 * - ① pulse + ② 链层采样恒 500ms 常驻（面板开合不改变；收起舞板链层不饿死）；
 * - ③ 面板层随 panelVisibility 开合起停（open=true 才采，open=false 立即停）；
 * - start / panelVisibility 幂等；
 * - 采样重入闸门（一轮未跑完不叠跑）；
 * - tick 异常不抛穿主进程（log 显式 + 下一拍继续）；
 * - stop 全量释放。
 *
 * 环境注：runtime.ts 零 electron import（deps 全注入），本测试用真 BlackboxOrchestrator
 * （@eureka/blackbox dist）+ stub BlackboxHost，与生产共享同一份编排代码（不做镜像 mock）。
 * tier2（链层）= N5/N6/WCH internal + N1/KRL http；tier3（面板）= N2/N3/N4/BRG-HIST/BRG-ABORT/HSG http
 * + N7 tcp + CUI internal（probes 1.4.0 新增 HSG/CUI tier3）。
 */
import type { BlackboxHost, ChainFrame, ProbeOutcome, PulseFrame, SnapshotFrame } from '@eureka/blackbox'
import { CHAIN_SAMPLE_INTERVAL_MS, PANEL_SAMPLE_INTERVAL_MS, PULSE_INTERVAL_MS } from '@eureka/blackbox'
import { IpcChannel } from '@shared/IpcChannel'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { BlackboxRuntime } from '../runtime'

const OK: ProbeOutcome = { ok: true, latencyMs: 1, data: {} }

type FrameRecord = { channel: IpcChannel; frame: PulseFrame | ChainFrame | SnapshotFrame }

function makeFixture() {
  const calls = { http: 0, tcp: 0, internal: 0 }
  const frames: FrameRecord[] = []
  const logs: string[] = []
  const host: BlackboxHost = {
    executors: {
      http: vi.fn(async () => {
        calls.http++
        return OK
      }),
      tcp: vi.fn(async () => {
        calls.tcp++
        return OK
      }),
      internal: vi.fn(async () => {
        calls.internal++
        return OK
      })
    },
    enabledContext: () => ({ mode: 'dev', watcherHostEnabled: true, implemented: true }),
    nowMs: () => Date.now(),
    uptimeMs: () => 1000,
    distMd5: () => ({ blackbox: null, idePanel: null }),
    // 运行期参数双注入（对齐生产 bridgeRuntimeParams）：桥/核 base 均解析——缺则 KRL-HEALTH
    // 落 not_instrumented→UNKNOWN 而不执行 http（tier2 http 会少 1，非本测试意图）。
    runtimeParams: (source: string) =>
      source === 'runtime.bridgeActualBase'
        ? 'http://127.0.0.1:8770'
        : source === 'runtime.kernelActualBase'
          ? 'http://127.0.0.1:23336'
          : null,
    channelAlive: () => true,
    sessions: {
      listSessions: async () => [],
      listActiveKernelSessionIds: () => [],
      childStatus: () => 'unknown'
    },
    governance: { lockRoot: () => null }
  }
  const emitFrame = vi.fn((channel: IpcChannel, frame: FrameRecord['frame']) => {
    frames.push({ channel, frame })
  })
  const log = vi.fn((line: string) => {
    logs.push(line)
  })
  const rt = new BlackboxRuntime({ host, emitFrame, log })
  const pulses = () => frames.filter((f) => f.channel === IpcChannel.Blackbox_Pulse)
  const snapshots = () => frames.filter((f) => f.channel === IpcChannel.Blackbox_Snapshot)
  return { rt, calls, frames, logs, pulses, snapshots, emitFrame, log }
}

describe('BlackboxRuntime §九 节拍三层级（cherry 运行时侧恒定性）', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })
  afterEach(() => {
    vi.useRealTimers()
  })

  it('常量投影：三层级周期均恒 500ms（单一消费点 = dist cadence）', () => {
    expect(PULSE_INTERVAL_MS).toBe(500)
    expect(CHAIN_SAMPLE_INTERVAL_MS).toBe(500)
    expect(PANEL_SAMPLE_INTERVAL_MS).toBe(500)
  })

  it('start 后 ① pulse + ② 链层常驻 500ms：10 拍 = 10 pulse + 10 轮链层采样（每轮 3 internal + 2 http）', async () => {
    const f = makeFixture()
    f.rt.start()
    for (let i = 0; i < 10; i++) await vi.advanceTimersByTimeAsync(500)
    expect(f.pulses().length).toBe(10)
    expect(f.calls.internal).toBe(30)
    expect(f.calls.http).toBe(20)
    expect(f.calls.tcp).toBe(0) // tier3 不采（面板未开）
    expect(f.rt.timerSnapshot).toEqual({ pulse: true, chain: true, panel: false })
    f.rt.stop()
  })

  it('pulse 帧序号单调递增且无条件发送（唯一用途 = 渲染层量 PULSE AGE）', async () => {
    const f = makeFixture()
    f.rt.start()
    for (let i = 0; i < 5; i++) await vi.advanceTimersByTimeAsync(500)
    const seqs = f.pulses().map((p) => (p.frame as PulseFrame).seq)
    expect(seqs).toEqual([0, 1, 2, 3, 4])
    f.rt.stop()
  })

  it('③ 面板开合闸门：open=true 起面板层 500ms（tier3 = 6 http + 1 tcp + 1 internal/拍）；open=false 立即停采且 ①② 不被触碰', async () => {
    const f = makeFixture()
    f.rt.start()
    f.rt.handlePanelVisibility(true)
    expect(f.rt.timerSnapshot).toEqual({ pulse: true, chain: true, panel: true })

    await vi.advanceTimersByTimeAsync(500)
    // 一拍内：链层 2 http + 3 internal；面板层 6 http + 1 tcp + 1 internal
    // 【probes 1.4.0 新增 HSG/CUI tier3】HSG-HEALTH（http）使 tier3 http 5→6；
    // CUI-PRODUCER（internal）使 tier3 internal 0→1（原面板层无 internal 探针）。
    // 【Guardrail ⑥ 连带论证（E35 / probes 1.1.0）】tier3 http 3→5 = 契约扩面必然连带
    // （registry probes 9→11，新增 BRG-HIST-ERRSEM / BRG-ABORT-ERRSEM 均 cadenceTier 3 http），
    // 非放宽——每拍全量计数钉定保留（防未来探静默漏调度），enabledWhen 闸门另由模块10
    // e35errsem「implemented=false → ABSENT」用例钉死。
    expect(f.calls.http).toBe(2 + 6)
    expect(f.calls.tcp).toBe(1)
    expect(f.calls.internal).toBe(3 + 1)
    expect(f.snapshots().length).toBe(1) // 首帧语义签名为空 → 必发

    f.rt.handlePanelVisibility(false)
    expect(f.rt.timerSnapshot).toEqual({ pulse: true, chain: true, panel: false })
    const httpAt = f.calls.http
    const tcpAt = f.calls.tcp
    const snapAt = f.snapshots().length
    for (let i = 0; i < 4; i++) await vi.advanceTimersByTimeAsync(500)
    // 面板层归零：http 只剩链层每拍 2；tcp 不再增长；snapshot 不再发
    expect(f.calls.http).toBe(httpAt + 4 * 2)
    expect(f.calls.tcp).toBe(tcpAt)
    // 停止前内部调用基线 = 链层 3 + 面板 CUI 1 = 4；停后每拍仅链层 3（不饿死）
    expect(f.calls.internal).toBe(4 + 4 * 3)
    expect(f.snapshots().length).toBe(snapAt)
    expect(f.pulses().length).toBe(5)
    f.rt.stop()
  })

  it('start 幂等：重复调用不叠加定时器（pulse 计数不翻倍）', async () => {
    const f = makeFixture()
    f.rt.start()
    f.rt.start()
    f.rt.start()
    for (let i = 0; i < 4; i++) await vi.advanceTimersByTimeAsync(500)
    expect(f.pulses().length).toBe(4)
    expect(f.calls.internal).toBe(12)
    f.rt.stop()
  })

  it('handlePanelVisibility(true) 幂等：重复 open 不叠加面板定时器（每拍仍一轮 tier3）', async () => {
    const f = makeFixture()
    f.rt.start()
    f.rt.handlePanelVisibility(true)
    f.rt.handlePanelVisibility(true)
    await vi.advanceTimersByTimeAsync(500)
    expect(f.calls.tcp).toBe(1) // 若叠加则为 2
    f.rt.stop()
  })

  it('采样重入闸门：chainBusy 置位期间链层 tick 不叠跑，复位后恢复（白盒闸门语义）', async () => {
    const f = makeFixture()
    f.rt.start()
    // 白盒：直接置位私有闸门（一轮未跑完的运行时形态）
    ;(f.rt as unknown as { chainBusy: boolean }).chainBusy = true
    for (let i = 0; i < 4; i++) await vi.advanceTimersByTimeAsync(500)
    expect(f.calls.internal).toBe(0) // 链层一轮都没跑
    expect(f.calls.http).toBe(0)
    expect(f.pulses().length).toBe(4) // ① pulse 不受闸门影响
    ;(f.rt as unknown as { chainBusy: boolean }).chainBusy = false
    await vi.advanceTimersByTimeAsync(500)
    expect(f.calls.internal).toBe(3) // 恢复采样
    f.rt.stop()
  })

  it('tick 异常不抛穿：pulse 发送面抛错 → log 显式记录 + 下一拍继续', async () => {
    const f = makeFixture()
    let throwing = true
    f.emitFrame.mockImplementation((channel: IpcChannel, frame: FrameRecord['frame']) => {
      if (throwing && channel === IpcChannel.Blackbox_Pulse) throw new Error('webContents destroyed')
      f.frames.push({ channel, frame })
    })
    f.rt.start()
    await vi.advanceTimersByTimeAsync(1000)
    expect(f.logs.filter((l) => l.includes('pulse tick 异常')).length).toBe(2)
    throwing = false
    await vi.advanceTimersByTimeAsync(500)
    expect(f.pulses().length).toBe(1) // 恢复发送
    f.rt.stop()
  })

  it('tick 异常不抛穿：链层发送面抛错 → log 显式 + 闸门经 finally 释放（下一拍照常采样）', async () => {
    const f = makeFixture()
    let throwing = true
    f.emitFrame.mockImplementation((channel: IpcChannel, frame: FrameRecord['frame']) => {
      if (throwing && channel === IpcChannel.Blackbox_Chain) throw new Error('webContents destroyed')
      f.frames.push({ channel, frame })
    })
    f.rt.start()
    await vi.advanceTimersByTimeAsync(500)
    await vi.advanceTimersByTimeAsync(500)
    expect(f.logs.filter((l) => l.includes('chain tick 异常')).length).toBeGreaterThanOrEqual(1)
    expect(f.calls.internal).toBe(6) // 两拍两轮：闸门未卡死
    f.rt.stop()
  })

  it('stop 全量释放（幂等）：三定时器清零，之后无任何采样与发送', async () => {
    const f = makeFixture()
    f.rt.start()
    f.rt.handlePanelVisibility(true)
    f.rt.stop()
    f.rt.stop()
    expect(f.rt.timerSnapshot).toEqual({ pulse: false, chain: false, panel: false })
    await vi.advanceTimersByTimeAsync(3000)
    expect(f.frames.length).toBe(0)
    expect(f.calls.http + f.calls.tcp + f.calls.internal).toBe(0)
  })
})
