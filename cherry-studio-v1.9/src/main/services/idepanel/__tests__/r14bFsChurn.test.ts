/**
 * F21 R14 Lane B —— fs/trace 噪声治理（热点④）对抗测试（通道 A · cherry main）。
 *
 * 变更档：.trae/documents/20261011_模块8_R14B_IDE卡顿性能.md（模块8-20261011-05）。
 *
 * 红先证（两跑制——改前 RED → 修后 GREEN）：
 * - 改前：`traceAggregator.ts:271-286` 每帧即时 emit——repo 持续写入（实测 ~4 帧/s
 *   单路径）逐帧进渲染层 store 批链（噪声传导链）。
 * - 修后：热路径合并（同路径 2s 窗发射 ≥3 次判热 → 帧并入 pendingFs，500ms trailing
 *   flush 合并为 1 条/路径；冷却后恢复即时）；语义不变 = 事件字段形态零改、无路径过滤、
 *   原 path|kind 200ms 幂等窗原样。
 *
 * 窗口标定（可复算）：合并窗 500ms = L3/R12A 实测同路径帧间隔 ~256ms（~3.9 帧/s）×
 * 安全系数 ~2；热窗 2000ms / 阈值 3 = 「>1.5Hz 持续」阈值——人类保存/编辑器写入远低。
 * 负向对照：异路径帧不得被合并（RED 判别格 = 若实现为跨路径/全局节流则必红——见消融档）。
 */
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { IdePanelPanelTraceEvent, IdePanelTerminalStreamEvent } from '@ide-panel/governance'
import { TraceAggregator } from '../traceAggregator'

interface Captured {
  trace: IdePanelPanelTraceEvent[]
  terminal: IdePanelTerminalStreamEvent[]
}

function makeAggregator() {
  const captured: Captured = { trace: [], terminal: [] }
  const aggregator = new TraceAggregator({
    subscribeKernelEvents: () => () => undefined,
    emitTrace: (ev) => captured.trace.push(ev),
    emitTerminal: (ev) => captured.terminal.push(ev),
    now: () => new Date().toISOString(),
    newEventId: () => `evt_${captured.trace.length + captured.terminal.length + 1}`
  })
  aggregator.start()
  const fsCount = () => captured.trace.filter((t) => t.kind === 'fs').length
  return { aggregator, captured, fsCount }
}

const CHURN = 'D:/ws/logs/churn.log'

describe('R14B（热点④）：fs 热路径合并（不改变语义，只合并频率）', () => {
  afterEach(() => {
    vi.useRealTimers()
  })

  it('≥3 发射/2s → 入热：同路径帧并入 500ms 批（改前红：逐帧即时发射）', () => {
    vi.useFakeTimers()
    const { aggregator, captured, fsCount } = makeAggregator()

    // 冷相：3 帧（间隔 256ms，越过既有 200ms 幂等窗）→ 逐帧即时（既有语义不变）+ 入热
    aggregator.onFsFrame({ root: 'D:/ws', path: CHURN, kind: 'change' })
    vi.advanceTimersByTime(256)
    aggregator.onFsFrame({ root: 'D:/ws', path: CHURN, kind: 'change' })
    vi.advanceTimersByTime(256)
    aggregator.onFsFrame({ root: 'D:/ws', path: CHURN, kind: 'change' })
    expect(fsCount(), '冷相逐帧即时（既有语义）').toBe(3)

    // 热相：2 帧同路径（500ms 合并窗内）→ 并入 pending，不即时发射
    vi.advanceTimersByTime(256)
    aggregator.onFsFrame({ root: 'D:/ws', path: CHURN, kind: 'change' })
    vi.advanceTimersByTime(256)
    aggregator.onFsFrame({ root: 'D:/ws', path: CHURN, kind: 'change' })
    expect(fsCount(), '改前红：热路径未合并（2 帧即时发射 → 5）——修复后应仍为 3').toBe(3)

    // 越过 trailing flush（500ms 窗）→ 合并发射 1 条（内容 = 最新帧形态）
    vi.advanceTimersByTime(256)
    expect(fsCount(), '2 帧合并为 1 条发射').toBe(4)
    const last = captured.trace.filter((t) => t.kind === 'fs').at(-1)!
    expect(last.path).toBe(CHURN)
    expect(last.summary).toContain('change')
    expect(last.agent).toBe('filesystem')

    aggregator.stop()
  })

  it('冷却恢复：热态静默 >2s 后新帧即时发射（热记忆不粘滞——不得引入常驻延迟）', () => {
    vi.useFakeTimers()
    const { aggregator, fsCount } = makeAggregator()

    for (let i = 0; i < 3; i++) {
      aggregator.onFsFrame({ root: 'D:/ws', path: CHURN, kind: 'change' })
      vi.advanceTimersByTime(256)
    }
    // 热相合并判据（改前红前置：逐帧即时 → 此刻为 4）
    vi.advanceTimersByTime(256)
    aggregator.onFsFrame({ root: 'D:/ws', path: CHURN, kind: 'change' })
    expect(fsCount(), '改前红：热相未合并（新帧即时 → 4）').toBe(3)
    vi.advanceTimersByTime(600) // flush（合并发射 1 条）
    const hotPhase = fsCount()
    expect(hotPhase, '合并发射后 = 4').toBe(4)

    vi.advanceTimersByTime(2100) // 静默越过 2s 热窗
    aggregator.onFsFrame({ root: 'D:/ws', path: CHURN, kind: 'change' })
    expect(fsCount(), '冷却后新帧即时发射（同步 +1，不进 pending）').toBe(hotPhase + 1)

    const afterCool = fsCount()
    vi.advanceTimersByTime(700) // 越过一个 flush 窗——不得再补发（proves 未粘滞）
    expect(fsCount(), '无 trailing 残留（冷却即真即时）').toBe(afterCool)

    aggregator.stop()
  })

  it('负向对照（非恒真——RED 判别格）：异路径帧即时发射、互不合并（无语义过滤/无全局节流）', () => {
    vi.useFakeTimers()
    const { aggregator, captured, fsCount } = makeAggregator()

    // 先打热一条路径
    for (let i = 0; i < 3; i++) {
      aggregator.onFsFrame({ root: 'D:/ws', path: CHURN, kind: 'change' })
      vi.advanceTimersByTime(256)
    }

    // 同期其它路径（含同 root 其它文件 + 其它 root）逐帧即时
    for (let i = 0; i < 5; i++) {
      aggregator.onFsFrame({ root: 'D:/ws', path: `D:/ws/other-${i}.md`, kind: 'change' })
    }
    expect(fsCount(), '异路径 5 帧即时在场（若实现跨路径/全局合并 → 本判据必红）').toBe(3 + 5)
    const others = captured.trace.filter((t) => t.kind === 'fs' && t.path !== CHURN)
    expect(others.map((t) => t.path).sort()).toEqual(
      ['D:/ws/other-0.md', 'D:/ws/other-1.md', 'D:/ws/other-2.md', 'D:/ws/other-3.md', 'D:/ws/other-4.md'].sort()
    )

    aggregator.stop()
  })

  it('stop() 零丢失：pending 帧在停表前 flush（热相收尾事件不得吞）', () => {
    vi.useFakeTimers()
    const { aggregator, fsCount } = makeAggregator()

    for (let i = 0; i < 3; i++) {
      aggregator.onFsFrame({ root: 'D:/ws', path: CHURN, kind: 'change' })
      vi.advanceTimersByTime(256)
    }
    aggregator.onFsFrame({ root: 'D:/ws', path: CHURN, kind: 'change' }) // 入 pending（热相）
    expect(fsCount()).toBe(3)

    aggregator.stop()
    expect(fsCount(), 'stop 前 flush pending（零丢失——若 pending 未 flush 则恒 3）').toBe(4)
  })
})
