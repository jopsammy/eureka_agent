/**
 * E7-C 渲染层重放零副作用（S4.5 T14 · Batch 4，设计书 v2 E7.3 验收④）。
 *
 * 变更文档：.trae/documents/20260903_模块0_T14Batch4对抗与三重闸门.md。
 *
 * 定位（与 idePanelStore.test.ts 单事件去重用例的差异化）：
 * - Batch 3 已测「单 event_id 重复投递 → 零重复条目」；本文件按 E7.3 验收④
 *   组织**整段重放**对抗：完整 trace/terminal 序列原样重投（IPC 推送重放/
 *   断连重连同窗形态）→ 条目零新增 + listener 通知零新增（渲染成本零增）；
 * - 重放与新帧混合：仅新帧产生条目与通知（重放不挤占批窗、不吞新帧）。
 *
 * fake timers 同 idePanelStore.test.ts 惯例（BATCH_WINDOW_MS=200 批窗）。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { IdePanelPanelTraceEvent, IdePanelTerminalStreamEvent } from '../types'

import { idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'

const trace = (event_id: string, agent: string, ts: string): IdePanelPanelTraceEvent => ({
  kind: 'edit',
  path: `D:/ws/${event_id}.py`,
  agent,
  session_id: 'ses-main',
  summary: `${agent} ${event_id}`,
  ts,
  event_id
})

const term = (event_id: string, command: string): IdePanelTerminalStreamEvent => ({
  session_id: 'ses-main',
  agent: 'main',
  command,
  stream: 'stdout',
  ts: '2026-09-03T10:00:00Z',
  event_id
})

describe('E7-C 渲染层重放零副作用（整段重放 → 单次渲染）', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    resetIdePanelStoreForTest()
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('C4 trace 整段重放 → 条目零新增 + listener 通知零新增', () => {
    const segment = [trace('e-1', 'main', '2026-09-03T10:00:01Z'), trace('e-2', 'GN-004', '2026-09-03T10:00:02Z'), trace('e-3', 'main', '2026-09-03T10:00:03Z')]
    for (const ev of segment) idePanelStore.addTraceEvent(ev)
    vi.advanceTimersByTime(300)
    expect(idePanelStore.getState().traces).toHaveLength(3)

    let notifications = 0
    const unsub = idePanelStore.subscribe(() => {
      notifications += 1
    })
    // 整段原样重放两遍（推送重放/重连同窗形态）
    for (const ev of [...segment, ...segment]) idePanelStore.addTraceEvent(ev)
    vi.advanceTimersByTime(300)
    unsub()

    expect(idePanelStore.getState().traces).toHaveLength(3)
    expect(notifications).toBe(0) // 重放零渲染成本：不进批窗不触发 state 通知
  })

  it('C5 terminal 整段重放 → 帧零新增 + listener 通知零新增', () => {
    const segment = [
      term('t-1', 'pytest -q'),
      term('t-2', 'pytest -q'), // 带 chunk 的增量帧形态（命令相同 event_id 不同）
      term('t-3', 'pytest -q')
    ]
    for (const ev of segment) idePanelStore.addTerminalFrame(ev)
    vi.advanceTimersByTime(300)
    expect(idePanelStore.getState().terminalFrames).toHaveLength(3)

    let notifications = 0
    const unsub = idePanelStore.subscribe(() => {
      notifications += 1
    })
    for (const ev of [...segment, ...segment]) idePanelStore.addTerminalFrame(ev)
    vi.advanceTimersByTime(300)
    unsub()

    expect(idePanelStore.getState().terminalFrames).toHaveLength(3)
    expect(notifications).toBe(0)
  })

  it('C6 重放与新帧混合：仅新帧产生条目与通知（重放不吞新帧）', () => {
    const segment = [trace('e-1', 'main', '2026-09-03T10:00:01Z'), trace('e-2', 'main', '2026-09-03T10:00:02Z')]
    for (const ev of segment) idePanelStore.addTraceEvent(ev)
    vi.advanceTimersByTime(300)

    let notifications = 0
    const unsub = idePanelStore.subscribe(() => {
      notifications += 1
    })
    // 重放两旧帧 + 一新帧同窗到达
    idePanelStore.addTraceEvent(segment[0])
    idePanelStore.addTraceEvent(segment[1])
    idePanelStore.addTraceEvent(trace('e-new', 'Homura', '2026-09-03T10:00:09Z'))
    vi.advanceTimersByTime(300)
    unsub()

    expect(idePanelStore.getState().traces).toHaveLength(3) // 2 旧 + 1 新
    expect(notifications).toBe(1) // 仅新帧触发一次批通知
    const last = idePanelStore.getState().traces.at(-1)
    expect(last?.event_id).toBe('e-new')
  })
})
