/**
 * R2b：PanelTraceEvent.kind 扩宽（7 工具值 + 保留 'fs'）纯类型/入库测试。
 *
 * 背景：cherry 主进程 traceAggregator.ToolKind 已扩为
 * 'edit'|'write'|'bash'|'grep'|'glob'|'webfetch'|'websearch'，模块8 投影须同步，
 * 否则 cherry 侧赋值产生 TS2322。模块8 无 trace 渲染面（M3-B 时间线已下线），
 * 故此处只钉：① 新 kind 均能通过类型进入 store 且不崩；② 未知名被类型拒绝。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { IdePanelPanelTraceEvent } from '../types'

import { idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'

type TraceKind = IdePanelPanelTraceEvent['kind']

const ALL_KINDS = ['edit', 'write', 'bash', 'grep', 'glob', 'webfetch', 'websearch', 'fs'] as const

const trace = (kind: TraceKind, event_id: string): IdePanelPanelTraceEvent => ({
  kind,
  path: `D:/ws/${event_id}.txt`,
  agent: 'main',
  session_id: 'ses-main',
  summary: event_id,
  ts: '2026-11-30T10:00:00Z',
  event_id
})

describe('R2b PanelTraceEvent.kind 扩宽', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    resetIdePanelStoreForTest()
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('全部 8 值（含新增 4 工具值）均可入库且不崩', () => {
    ALL_KINDS.forEach((kind, i) => idePanelStore.addTraceEvent(trace(kind, `e-${i}`)))
    vi.advanceTimersByTime(300)

    const traces = idePanelStore.getState().traces
    expect(traces).toHaveLength(ALL_KINDS.length)
    expect(traces.map((t) => t.kind)).toEqual([...ALL_KINDS])
  })

  it('新增 kind 在类型上可赋值；未知名被类型拒绝', () => {
    const accepted = ALL_KINDS.map((kind) => trace(kind, `t-${kind}`))
    expect(accepted).toHaveLength(8)

    // @ts-expect-error 'read' 不在 kind 取值域内（类型层拒绝未知名）
    const rejected: TraceKind = 'read'
    expect(rejected).toBe('read')
  })
})
