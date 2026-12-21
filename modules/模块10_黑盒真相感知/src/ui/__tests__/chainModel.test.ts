/**
 * 生命链模型测试（f9 T5）——合成帧馈入的语义等价验证。
 *
 * 对应 tasks.md T5 判据：
 * - ① kill 桥接 → BRG 转赤：以「chain 帧携带 BRG=FAILED」语义等价馈入（TCP 明确拒连
 *   的判定在主进程探针层完成，T4 已实测；本层验证 FAILED → 赤 的呈现映射）。
 * - ② 挂起桥接 → BRG 转暗格而非赤：UNKNOWN → 暗格，且与 FAILED 视觉可分（§2.5 不变式 3）。
 * - ③ 冻结主进程 → 链线转断续：pulse 缺席 → 一次性 deadline 触发 → broken（I5 渲染层本地计时）。
 * - ④ 最小化窗口不得呈现为冻结：hidden 降级只压动效，真值（节点态/链线形态）不变。
 * - ⑤ 零周期定时器：调度面只暴露一次性 arm/disarm，模型源码见 noPeriodicTimer.test.ts。
 *
 * 纪律：本文件不 import jsdom/DOM；node 环境纯逻辑（vitest.config 环境级约束）。
 */
import { describe, expect, it } from 'vitest'

import { CHAIN_ORDER } from '../../shared/spatialOrder'
import { THRESHOLDS } from '../../shared/probesRegistry'
import type { ChainFrame, ChainNodeState, PulseFrame } from '../../collector/types'
import type { ChainMember } from '../../shared/types'
import { ChainModel } from '../chainModel'
import type { DeadlineScheduler } from '../chainModel'

/** 虚拟时钟 + 一次性 deadline 调度器（真实绑定在 cherry blackboxHost.ts，一次性 setTimeout） */
class VirtualScheduler implements DeadlineScheduler {
  now = 1_000_000
  private seq = 0
  private tasks: Array<{ id: number; at: number; cb: () => void }> = []
  arm(delayMs: number, cb: () => void): () => void {
    const id = ++this.seq
    this.tasks.push({ id, at: this.now + delayMs, cb })
    return () => {
      this.tasks = this.tasks.filter((t) => t.id !== id)
    }
  }
  advance(ms: number): void {
    this.now += ms
    const due = this.tasks.filter((t) => t.at <= this.now)
    this.tasks = this.tasks.filter((t) => t.at > this.now)
    for (const t of due) t.cb()
  }
  get pending(): number {
    return this.tasks.length
  }
}

function pulse(s: VirtualScheduler, seq = 0): PulseFrame {
  return { kind: 'pulse', seq, sentAtMs: s.now }
}

function chainFrame(
  s: VirtualScheduler,
  states: Partial<Record<ChainMember, ChainNodeState>>,
  warmth: Partial<Record<ChainMember, number | null>> = {}
): ChainFrame {
  return {
    kind: 'chain',
    nodes: CHAIN_ORDER.map((member) => ({
      member,
      state: states[member] ?? 'ACTIVE',
      warmthUntilMs: warmth[member] ?? null,
      asOfMs: s.now
    })),
    // 主进程侧纪律（T4 定格）：恒 broken + pulseAgeMs 恒 null，最终判定在渲染层
    chainLine: { state: 'broken', pulseAgeMs: null },
    sentAtMs: s.now
  }
}

function makeModel() {
  const s = new VirtualScheduler()
  let changes = 0
  const model = new ChainModel({ nowMs: () => s.now, scheduler: s, onChange: () => changes++ })
  return { s, model, changes: () => changes }
}

describe('ChainModel —— 生命链渲染层模型（T5）', () => {
  it('初始（无帧）：fail-closed——5 节点全 UNKNOWN 暗格、链线 broken、pulseAgeMs=null', () => {
    const { model } = makeModel()
    const v = model.view()
    expect(v.nodes.map((n) => n.member)).toEqual([...CHAIN_ORDER])
    expect(v.nodes).toHaveLength(5)
    for (const n of v.nodes) {
      expect(n.state).toBe('UNKNOWN')
      expect(n.visual).toBe('unknown') // 暗格
    }
    expect(v.line).toBe('broken') // 未收到 pulse 绝不称畅通（I5 fail-closed）
    expect(v.pulseAgeMs).toBeNull()
    expect(v.degraded).toBe(false)
  })

  it('判据①语义等价：chain 帧 BRG=FAILED（kill 桥接 → TCP 拒连）→ BRG 转赤，其余在位', () => {
    const { s, model } = makeModel()
    model.ingestPulse(pulse(s))
    model.ingestChain(chainFrame(s, { BRG: 'FAILED' }))
    const v = model.view()
    const brg = v.nodes.find((n) => n.member === 'BRG')!
    expect(brg.visual).toBe('failed') // 赤色实心
    expect(brg.state).toBe('FAILED')
    for (const n of v.nodes.filter((x) => x.member !== 'BRG')) {
      expect(n.visual).toBe('present')
    }
    expect(v.line).toBe('continuous') // pulse 刚到达，通路畅通
  })

  it('判据②语义等价：BRG=UNKNOWN（挂起桥接 → 超时）→ 暗格而非赤色', () => {
    const { s, model } = makeModel()
    model.ingestPulse(pulse(s))
    model.ingestChain(chainFrame(s, { BRG: 'UNKNOWN' }))
    const v = model.view()
    const brg = v.nodes.find((n) => n.member === 'BRG')!
    expect(brg.visual).toBe('unknown') // 暗格
    expect(brg.visual).not.toBe('failed') // 绝不是赤色——「不敢断言」与「确证死亡」的分水岭
  })

  it('判据③语义等价：pulse 缺席 → deadline 触发 → 链线转断续；pulse 恢复 → 回连续', () => {
    const { s, model } = makeModel()
    model.ingestPulse(pulse(s))
    expect(model.view().line).toBe('continuous')
    expect(s.pending).toBe(1) // 一次性 deadline 已武装（非周期）
    // 冻结主进程：pulse 不再到达；推进虚拟时钟越过 T_path_ok，deadline 触发
    s.advance(THRESHOLDS.T_PATH_OK_MS + 1)
    expect(model.view().line).toBe('broken')
    expect(s.pending).toBe(0) // 触发后解除武装——不重新武装（非周期、非常驻）
    expect(model.view().pulseAgeMs).toBeGreaterThan(THRESHOLDS.T_PATH_OK_MS)
    // 恢复：下一帧 pulse 到达 → 连续 + 重新武装
    model.ingestPulse(pulse(s, 1))
    expect(model.view().line).toBe('continuous')
    expect(s.pending).toBe(1)
  })

  it('链线阈值边界（§4.3 冻结口径）：age == T_path_ok 判连续（≤ 归畅通）', () => {
    const { s, model } = makeModel()
    model.ingestPulse(pulse(s))
    s.advance(THRESHOLDS.T_PATH_OK_MS) // deadline 恰在边界触发
    expect(model.view().pulseAgeMs).toBe(THRESHOLDS.T_PATH_OK_MS)
    expect(model.view().line).toBe('continuous')
  })

  it('判据④语义等价：hidden 降级只压动效，真值不变（最小化不得呈现为冻结）', () => {
    const { s, model } = makeModel()
    model.ingestPulse(pulse(s))
    model.ingestChain(chainFrame(s, { KRL: 'FAILED' }, { APP: s.now + 400 }))
    model.setHidden(true)
    const v = model.view()
    expect(v.degraded).toBe(true)
    // 真值不变：FAILED 仍赤、链线仍按 PULSE AGE 判定
    expect(v.nodes.find((n) => n.member === 'KRL')!.visual).toBe('failed')
    expect(v.line).toBe('continuous')
    // 降级压动效：余温不呈现
    expect(v.nodes.find((n) => n.member === 'APP')!.warm).toBe(false)
    model.setHidden(false)
    const v2 = model.view()
    expect(v2.degraded).toBe(false)
    expect(v2.nodes.find((n) => n.member === 'APP')!.warm).toBe(true)
  })

  it('余温（动效清单 #3）：事件驱动 warmthUntilMs 未过期 → warm；过期/无 → 不 warm', () => {
    const { s, model } = makeModel()
    model.ingestPulse(pulse(s))
    model.ingestChain(chainFrame(s, {}, { BRG: s.now + 400 }))
    expect(model.view().nodes.find((n) => n.member === 'BRG')!.warm).toBe(true)
    // 余温熄灭由主进程下一帧（电平签名变化）携带 null 呈现，渲染层零定时器
    model.ingestChain(chainFrame(s, {}, { BRG: null }))
    expect(model.view().nodes.find((n) => n.member === 'BRG')!.warm).toBe(false)
  })

  it('I4 链面投影：异常态绝不映射「在位」；「不明」与「不在」可分', () => {
    const { s, model } = makeModel()
    model.ingestPulse(pulse(s))
    model.ingestChain(
      chainFrame(s, { APP: 'IDLE', KRL: 'UNKNOWN', BRG: 'FAILED', RND: 'ACTIVE', WCH: 'UNKNOWN' })
    )
    const v = model.view()
    const byMember = Object.fromEntries(v.nodes.map((n) => [n.member, n.visual]))
    expect(byMember.APP).toBe('present')
    expect(byMember.RND).toBe('present')
    expect(byMember.KRL).toBe('unknown')
    expect(byMember.WCH).toBe('unknown')
    expect(byMember.BRG).toBe('failed')
    // 三值互不相交（§2.5 不变式 1/3 在链面模型的投影）
    expect(new Set([byMember.KRL, byMember.BRG, byMember.APP]).size).toBe(3)
  })

  it('每帧到达各通知一次 onChange（事件驱动刷新的可观测面）', () => {
    const { s, model, changes } = makeModel()
    const before = changes()
    model.ingestPulse(pulse(s))
    model.ingestChain(chainFrame(s, {}))
    expect(changes()).toBe(before + 2)
  })

  it('attach/detach：订阅帧源生效；detach 后帧不再改变视图', () => {
    const { s, model } = makeModel()
    const pulses: Array<(f: PulseFrame) => void> = []
    const chains: Array<(f: ChainFrame) => void> = []
    const source = {
      onPulse: (cb: (f: PulseFrame) => void) => {
        pulses.push(cb)
        return () => void pulses.splice(pulses.indexOf(cb), 1)
      },
      onChain: (cb: (f: ChainFrame) => void) => {
        chains.push(cb)
        return () => void chains.splice(chains.indexOf(cb), 1)
      }
    }
    model.attach(source)
    expect(pulses).toHaveLength(1)
    expect(chains).toHaveLength(1)
    pulses[0](pulse(s))
    chains[0](chainFrame(s, { BRG: 'FAILED' }))
    expect(model.view().nodes.find((n) => n.member === 'BRG')!.visual).toBe('failed')
    model.detach()
    expect(pulses).toHaveLength(0)
    expect(chains).toHaveLength(0)
    model.dispose()
    expect(s.pending).toBe(0) // dispose 解除 deadline 武装
  })
})
