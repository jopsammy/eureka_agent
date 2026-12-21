/**
 * F21 M4-B2 —— 人类终端 store 纯逻辑对抗测试（通道 A · 逻辑层）。
 *
 * 变更文档：.trae/documents/20261009_模块8_人类终端实现.md（模块8-20261009-02）；
 * 提案 = 20261008_模块8_人类终端立案与可行性.md §3.2。
 *
 * 覆盖判据：
 * - appendHumanTerminalFrames：data → 合成 chunk 帧（session_id='__human__'/agent='human'/
 *   invocation_id=terminal_id）；exit → finished/exitCode；未知 terminal_id 丢弃；ring 200；
 *   agent 桶零触碰；
 * - organizeTerminalBuckets：human 组置顶 + 默认展开（有/无 scope 两形态）；human 不混入
 *   flat/self/others；无 human 桶 → human=null（agent 侧行为零回归）；
 * - store：addHumanTerminal（建桶/置 active/折叠自动展开）；addHumanTerminalEvent（批窗 +
 *   event_id 去重 + exit 标 finished）；closeTerminalBucket 移除。
 *
 * 红先证：受控回摆（swing）——实现回摆后本文件新用例红，恢复后绿；
 * 证据 test_reports/f21/r10/m4_b2/（red_swing / green）。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  appendHumanTerminalFrames,
  BATCH_WINDOW_MS,
  HUMAN_TERMINAL_SESSION_ID,
  idePanelStore,
  organizeTerminalBuckets,
  resetIdePanelStoreForTest,
  type IdeTerminalBucket
} from '../idePanelStore'
import type { IdePanelHumanTerminalStreamEvent } from '../types'

const ALIVE_SPAWN = { terminal_id: 'ht-1', pid: 100, cols: 80, rows: 24, shell: 'powershell.exe' }

function makeBucket(over: Partial<IdeTerminalBucket> = {}): IdeTerminalBucket {
  return {
    key: 'ses-x::c1',
    base_key: 'ses-x::c1',
    session_id: 'ses-x',
    agent: 'main',
    invocation_id: 'c1',
    command: 'echo hi',
    seq: 1,
    frames: [],
    finished: false,
    exitCode: null,
    ...over
  }
}

function makeHumanBucket(over: Partial<IdeTerminalBucket> = {}): IdeTerminalBucket {
  return makeBucket({
    key: `${HUMAN_TERMINAL_SESSION_ID}::ht-1`,
    base_key: `${HUMAN_TERMINAL_SESSION_ID}::ht-1`,
    session_id: HUMAN_TERMINAL_SESSION_ID,
    agent: 'human',
    invocation_id: 'ht-1',
    command: '人终端 1',
    source: 'human',
    terminal_id: 'ht-1',
    ...over
  })
}

const dataFrame = (over: Partial<IdePanelHumanTerminalStreamEvent> = {}): IdePanelHumanTerminalStreamEvent =>
  ({ terminal_id: 'ht-1', data: 'hello\n', event_id: 'h1', ...over }) as IdePanelHumanTerminalStreamEvent

const exitFrame = (over: Partial<IdePanelHumanTerminalStreamEvent> = {}): IdePanelHumanTerminalStreamEvent =>
  ({ terminal_id: 'ht-1', exit_code: 0, event_id: 'h2', ...over }) as IdePanelHumanTerminalStreamEvent

const flushBatch = (): void => {
  vi.advanceTimersByTime(BATCH_WINDOW_MS + 10)
}

const bucketsOf = (): IdeTerminalBucket[] => idePanelStore.getState().terminalBuckets

beforeEach(() => {
  vi.useFakeTimers()
  resetIdePanelStoreForTest()
})

afterEach(() => {
  vi.useRealTimers()
})

describe('M4B2-L1：appendHumanTerminalFrames 纯函数（帧合成 + 丢弃 + 隔离）', () => {
  it('data 帧 → 合成 chunk 帧（session_id/agent/invocation_id/stream 齐全）', () => {
    const out = appendHumanTerminalFrames([makeBucket(), makeHumanBucket()], [dataFrame()])
    const human = out.find((b) => b.source === 'human')!
    expect(human.frames).toHaveLength(1)
    expect(human.frames[0]).toMatchObject({
      session_id: HUMAN_TERMINAL_SESSION_ID,
      agent: 'human',
      invocation_id: 'ht-1',
      stream: 'stdout',
      chunk: 'hello\n',
      event_id: 'h1'
    })
    expect(human.finished).toBe(false)
    const agent = out.find((b) => b.source !== 'human')!
    expect(agent.frames, 'agent 桶零触碰').toHaveLength(0)
  })

  it('exit 帧 → 合成 exit 帧 + finished/exitCode（不自动移除）', () => {
    const out = appendHumanTerminalFrames([makeHumanBucket()], [exitFrame({ exit_code: 3 })])
    const human = out[0]
    expect(human.finished).toBe(true)
    expect(human.exitCode).toBe(3)
    expect(human.frames[0]).toMatchObject({ exit_code: 3, event_id: 'h2' })
    expect(out, 'exit 不移除桶').toHaveLength(1)
  })

  it('未知 terminal_id（桶已关/reload 迟到帧）→ 丢弃不复活', () => {
    const out = appendHumanTerminalFrames([makeHumanBucket()], [dataFrame({ terminal_id: 'ht-404' })])
    expect(out[0].frames).toHaveLength(0)
  })

  it('ring 200 尾窗（human 帧同样裁剪）', () => {
    const frames = Array.from({ length: 205 }, (_, i) => dataFrame({ event_id: `r${i}`, data: `d${i}` }))
    const out = appendHumanTerminalFrames([makeHumanBucket()], frames)
    expect(out[0].frames).toHaveLength(200)
    expect(out[0].frames[0].event_id).toBe('r5')
    expect(out[0].frames[199].event_id).toBe('r204')
  })
})

describe('M4B2-L2：organizeTerminalBuckets human 组（置顶 + 默认展开 + 零混流）', () => {
  it('无 scope：human 组在场（kind=human/label 人终端/默认展开）且 flat 不含 human', () => {
    const view = organizeTerminalBuckets([makeBucket(), makeHumanBucket()], null)
    expect(view.human).not.toBeNull()
    expect(view.human!.kind).toBe('human')
    expect(view.human!.label).toBe('人终端')
    expect(view.human!.defaultCollapsed).toBe(false)
    expect(view.human!.buckets.map((b) => b.key)).toEqual([`${HUMAN_TERMINAL_SESSION_ID}::ht-1`])
    expect(view.flat.map((g) => g.kind)).toEqual(['unknown'])
    expect(view.flat.some((g) => g.buckets.some((b) => b.source === 'human')), 'human 不混入 flat').toBe(false)
  })

  it('有 scope：human 与 self/others 并列且不混入 others', () => {
    const scope = { root_session_id: 'ses-root', root_name: '本会话', children: [] }
    const view = organizeTerminalBuckets(
      [makeBucket({ key: 'ses-root::r1', base_key: 'ses-root::r1', session_id: 'ses-root' }), makeHumanBucket()],
      scope
    )
    expect(view.human).not.toBeNull()
    expect(view.self.map((g) => g.kind)).toEqual(['self'])
    expect(view.others.some((g) => g.buckets.some((b) => b.source === 'human'))).toBe(false)
    expect(view.self.some((g) => g.buckets.some((b) => b.source === 'human'))).toBe(false)
  })

  it('无 human 桶 → human=null（agent 侧行为零回归——旧断言面不变）', () => {
    const view = organizeTerminalBuckets([makeBucket()], null)
    expect(view.human).toBeNull()
    expect(view.flat).toHaveLength(1)
  })
})

describe('M4B2-L3：store human 桶动作（建桶/批窗/去重/关闭）', () => {
  it('addHumanTerminal → 建桶（source/terminal_id/命令名）+ 置 active + 折叠自动展开', () => {
    idePanelStore.setTerminalCollapsed(true)
    idePanelStore.addHumanTerminal(ALIVE_SPAWN)
    const buckets = bucketsOf()
    expect(buckets).toHaveLength(1)
    const b = buckets[0]
    expect(b.source).toBe('human')
    expect(b.terminal_id).toBe('ht-1')
    expect(b.key).toBe(`${HUMAN_TERMINAL_SESSION_ID}::ht-1`)
    expect(b.command).toBe('人终端 1')
    expect(b.finished).toBe(false)
    expect(idePanelStore.getState().activeTerminalKey).toBe(b.key)
    expect(idePanelStore.getState().terminalCollapsed, 'spawn 后折叠自动展开').toBe(false)
  })

  it('addHumanTerminalEvent → 批窗后桶 frames 呈现；exit 帧标 finished', () => {
    idePanelStore.addHumanTerminal(ALIVE_SPAWN)
    idePanelStore.addHumanTerminalEvent(dataFrame())
    flushBatch()
    let b = bucketsOf()[0]
    expect(b.frames).toHaveLength(1)
    expect(b.frames[0].chunk).toBe('hello\n')
    idePanelStore.addHumanTerminalEvent(exitFrame())
    flushBatch()
    b = bucketsOf()[0]
    expect(b.finished).toBe(true)
    expect(b.exitCode).toBe(0)
    expect(b.frames).toHaveLength(2)
    expect(idePanelStore.getState().terminalFrames, '派生兼容视图同步').toHaveLength(2)
  })

  it('event_id 去重（同帧两次 → 单次入库）', () => {
    idePanelStore.addHumanTerminal(ALIVE_SPAWN)
    idePanelStore.addHumanTerminalEvent(dataFrame({ event_id: 'dup' }))
    idePanelStore.addHumanTerminalEvent(dataFrame({ event_id: 'dup' }))
    flushBatch()
    expect(bucketsOf()[0].frames).toHaveLength(1)
  })

  it('closeTerminalBucket → 移除 human 桶（kill 归 UI 层接线）', () => {
    idePanelStore.addHumanTerminal(ALIVE_SPAWN)
    const key = bucketsOf()[0].key
    idePanelStore.closeTerminalBucket(key)
    expect(bucketsOf()).toHaveLength(0)
    expect(idePanelStore.getState().activeTerminalKey).toBeNull()
  })
})
