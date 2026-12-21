/**
 * E6 main 聚合器测试（S4.5 T14 · Batch 2，设计书 v2/v2.1 E6.2）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C2人机协同交互面落地.md §3.3（先红后绿）。
 *
 * 覆盖（E6.3 验收① + 三态帧语义）：
 * - event_id 去重：同核事件重复投递 → 零重复条目（trace/terminal 双面）；
 * - bash 工具：tool.called → 终端开始帧；tool.success/failed → 结束帧（exit_code）；
 * - edit/write 工具完成级 trace 事件（kind/path/summary）；
 * - 三态帧互斥：开始帧无 chunk/exit_code、结束帧带 exit_code 无 chunk；
 * - chokidar 源：onFsFrame → kind='fs' trace 事件（双源完备性——E6.3 验收⑦数据面）。
 */
import { describe, expect, it, vi } from 'vitest'

import type { IdePanelPanelTraceEvent, IdePanelTerminalStreamEvent } from '@ide-panel/governance'
import { TraceAggregator, type KernelEventLike } from '../traceAggregator'

interface Captured {
  trace: IdePanelPanelTraceEvent[]
  terminal: IdePanelTerminalStreamEvent[]
}

function makeAggregator() {
  const captured: Captured = { trace: [], terminal: [] }
  const unsubscribe = vi.fn()
  const subscribe = vi.fn(() => unsubscribe)
  const aggregator = new TraceAggregator({
    subscribeKernelEvents: subscribe,
    emitTrace: (ev) => captured.trace.push(ev),
    emitTerminal: (ev) => captured.terminal.push(ev),
    resolveAgent: (sessionId) => (sessionId === 'ses_child_1' ? 'GN-004' : 'eureka'),
    now: () => '2026-09-02T00:00:00.000Z',
    newEventId: () => `evt_${captured.trace.length + captured.terminal.length + 1}`
  })
  aggregator.start()
  return { aggregator, captured, subscribe, unsubscribe }
}

let eventCounter = 0
/**
 * 核事件 fixture —— F21 D1（2026-10-06）：默认形态 = **真实桥接信封**（sessionID 在 `data` 内，
 * 即 `u0_kernel_adapter.py` `_mk_mapped_event` 的 `{id,type,data}` 形态）。原 fixture 把
 * sessionID 放顶层，与真实信封不符 → 单测全绿而 live 帧 session_id 恒空（rverifyB §五 D1，
 * fixture 同空间掩盖）。顶层旧形态由 describe「F21 D1 …③ 顶层兜底」显式构造。
 */
function kernelEvent(type: string, data: Record<string, unknown>, sessionID = 'ses_main'): KernelEventLike {
  eventCounter += 1
  return { id: `k-${eventCounter}`, type, data: { ...data, sessionID } }
}

describe('E6 聚合器：核事件 → trace/terminal 帧转换', () => {
  it('bash 工具：called → 开始帧（无 chunk/exit_code）；success → 结束帧 exit_code=0', () => {
    const { aggregator, captured } = makeAggregator()
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.called', { callID: 'c1', tool: 'bash', input: { command: 'npm test' } })
    )
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.success', { callID: 'c1', tool: 'bash', result: 'ok output' })
    )

    // obs⑩ Fix-1 必然连带（Guardrail ⑥ 论证见变更档）：原 ToBe(2) 钉住的是
    // 「result 被无视」的缺陷形态——本用例注入自带 result:'ok output'，按新契约
    // 应为 start + chunk + end 三帧（断言强化：帧序 + chunk 正文 + 三态互斥）。
    expect(captured.terminal).toHaveLength(3)
    const [start, chunk, end] = captured.terminal
    // 开始帧三态互斥：无 chunk 且无 exit_code
    expect(start).toMatchObject({ session_id: 'ses_main', agent: 'eureka', command: 'npm test', stream: 'stdout' })
    expect(start.chunk).toBeUndefined()
    expect(start.exit_code).toBeUndefined()
    // chunk 帧：result 正文原样（无 exit_code）
    expect(chunk.chunk).toBe('ok output')
    expect(chunk.exit_code).toBeUndefined()
    // 结束帧：带 exit_code 无 chunk
    expect(end.exit_code).toBe(0)
    expect(end.chunk).toBeUndefined()

    // 工具完成级 trace（E6.1 摘要档粒度）
    expect(captured.trace).toHaveLength(1)
    expect(captured.trace[0]).toMatchObject({ kind: 'bash', session_id: 'ses_main', agent: 'eureka' })
    expect(captured.trace[0].summary).toContain('npm test')
  })

  it('bash 工具失败 → 结束帧 exit_code=1 + trace summary 呈现失败', () => {
    const { aggregator, captured } = makeAggregator()
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.called', { callID: 'c2', tool: 'bash', input: { command: 'bad-cmd' } })
    )
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.failed', { callID: 'c2', tool: 'bash', error: 'exit 1' })
    )
    const end = captured.terminal.at(-1)!
    expect(end.exit_code).toBe(1)
    expect(captured.trace.at(-1)!.summary).toContain('bad-cmd')
  })

  it('edit/write 工具完成 → kind=edit/write trace 事件（path 取 input.filePath）', () => {
    const { aggregator, captured } = makeAggregator()
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.success', {
        callID: 'c3',
        tool: 'edit',
        input: { filePath: 'D:/w/src/a.ts', oldString: 'x', newString: 'y' }
      })
    )
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.success', {
        callID: 'c4',
        tool: 'write',
        input: { filePath: 'D:/w/out.md', content: 'z' }
      })
    )
    const kinds = captured.trace.map((t) => `${t.kind}:${t.path}`)
    expect(kinds).toContain('edit:D:/w/src/a.ts')
    expect(kinds).toContain('write:D:/w/out.md')
  })

  it('子会话事件（治理 agent）：agent 名经 resolveAgent 解析（GN-004）', () => {
    const { aggregator, captured } = makeAggregator()
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.success', { callID: 'c5', tool: 'bash', input: { command: 'ls' } }, 'ses_child_1')
    )
    expect(captured.trace.at(-1)!.agent).toBe('GN-004')
    expect(captured.terminal.at(-1)!.agent).toBe('GN-004')
  })

  it('非工具事件零转换（text/reasoning delta 不产生面板帧）', () => {
    const { aggregator, captured } = makeAggregator()
    aggregator.handleKernelEvent(kernelEvent('session.next.text.delta', { delta: 'hello' }))
    aggregator.handleKernelEvent(kernelEvent('session.next.step.ended', { finish: 'stop' }))
    expect(captured.trace).toHaveLength(0)
    expect(captured.terminal).toHaveLength(0)
  })
})

describe('E6.3 验收①：event_id 去重（红锚——重复投递零重复条目）', () => {
  it('同核事件（同 id）重复投递 → trace/terminal 双面零重复', () => {
    const { aggregator, captured } = makeAggregator()
    const ev = {
      id: 'evt_dup_1',
      type: 'session.next.tool.success',
      data: { callID: 'c6', tool: 'edit', input: { filePath: 'D:/w/a.ts' } },
      sessionID: 'ses_main'
    } satisfies KernelEventLike
    aggregator.handleKernelEvent(ev)
    aggregator.handleKernelEvent(ev)
    aggregator.handleKernelEvent(ev)
    expect(captured.trace).toHaveLength(1)
    expect(captured.terminal).toHaveLength(0)
  })

  it('bash 开始/结束重复投递同样被吸收', () => {
    const { aggregator, captured } = makeAggregator()
    const called = {
      id: 'evt_dup_2',
      type: 'session.next.tool.called',
      data: { callID: 'c7', tool: 'bash', input: { command: 'echo hi' } },
      sessionID: 'ses_main'
    } satisfies KernelEventLike
    aggregator.handleKernelEvent(called)
    aggregator.handleKernelEvent(called)
    const end = {
      id: 'evt_dup_3',
      type: 'session.next.tool.failed',
      data: { callID: 'c7', tool: 'bash', error: 'x' },
      sessionID: 'ses_main'
    } satisfies KernelEventLike
    aggregator.handleKernelEvent(end)
    aggregator.handleKernelEvent(end)
    expect(captured.terminal).toHaveLength(2)
  })
})

describe('E6 双源：chokidar fs 帧接入（双源完备性）', () => {
  it('onFsFrame → kind=fs trace 事件（agent=filesystem，无 session 语义）', () => {
    const { aggregator, captured } = makeAggregator()
    aggregator.onFsFrame({ root: 'D:/w', path: 'D:/w/a.ts', kind: 'change' })
    const t = captured.trace.at(-1)!
    expect(t.kind).toBe('fs')
    expect(t.path).toBe('D:/w/a.ts')
    expect(typeof t.agent).toBe('string')
    expect(t.summary).toContain('change')
  })

  it('同 path+kind 短窗重复 fs 帧去重（debounce 后管道层已合并，聚合器二次兜底）', () => {
    const { aggregator, captured } = makeAggregator()
    aggregator.onFsFrame({ root: 'D:/w', path: 'D:/w/a.ts', kind: 'change' })
    aggregator.onFsFrame({ root: 'D:/w', path: 'D:/w/a.ts', kind: 'change' })
    // fs 源无核 event_id —— 以 path+kind 为幂等键（200ms 窗内合并语义）
    expect(captured.trace.filter((t) => t.kind === 'fs')).toHaveLength(1)
  })
})

describe('聚合器生命周期', () => {
  it('start 订阅 / stop 注销（tap 生命周期对称）', () => {
    const { aggregator, subscribe, unsubscribe } = makeAggregator()
    expect(subscribe).toHaveBeenCalledTimes(1)
    aggregator.stop()
    expect(unsubscribe).toHaveBeenCalledTimes(1)
  })
})

// obs⑩ Fix-1（2026-10-06）：success 携带 data.result（bash 输出全文，桥接 :1125 已转发）
// → 结束帧之前以 chunk 帧流至面板。变更档：.trae/documents/20261006_模块0_终端stdout流式修复.md
// 契约：TerminalStreamEventDelta（types.schema.json——chunk 帧带 chunk 无 exit_code，public 只读未动）。
describe('obs⑩ Fix-1：success result → stdout 正文 chunk 帧（先于 exit 帧）', () => {
  it('success 带 result → chunk 帧含正文 + exit 帧序在其后（start → chunk* → exit）', () => {
    const { aggregator, captured } = makeAggregator()
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.called', {
        callID: 'o10-1',
        tool: 'bash',
        input: { command: 'python -c "print(\'OBS10\' + \'B\' * 20)"' }
      })
    )
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.success', {
        callID: 'o10-1',
        tool: 'bash',
        result: 'OBS10-BBBBBBBBBBBBBBBBBBBB\n'
      })
    )

    const frames = captured.terminal
    // 帧序不变量：exit 帧最后；其前 ≥1 个 chunk 帧（现状缺陷 = 零 chunk）
    const exitIdx = frames.findIndex((f) => typeof f.exit_code === 'number')
    expect(exitIdx).toBe(frames.length - 1)
    expect(exitIdx).toBeGreaterThanOrEqual(2) // start + ≥1 chunk + exit
    const chunkFrames = frames.filter((f) => typeof f.chunk === 'string')
    expect(chunkFrames.length).toBeGreaterThanOrEqual(1)
    // 正文无损：chunk 拼接 = result 原文（分片策略不得改写内容）
    expect(chunkFrames.map((f) => f.chunk).join('')).toBe('OBS10-BBBBBBBBBBBBBBBBBBBB\n')
    // chunk 帧全部先于 exit 帧
    for (const cf of chunkFrames) {
      expect(frames.indexOf(cf)).toBeLessThan(exitIdx)
    }
    // chunk 帧契约形态：无 exit_code（三态互斥）、stream='stdout'（V1 result 合流如实）、command 在场
    for (const cf of chunkFrames) {
      expect(cf.exit_code).toBeUndefined()
      expect(cf.stream).toBe('stdout')
      expect(cf.command).toBe('python -c "print(\'OBS10\' + \'B\' * 20)"')
    }
    // event_id 全局互异（chunk 后缀防撞 start/exit）
    const ids = new Set(frames.map((f) => f.event_id))
    expect(ids.size).toBe(frames.length)
    // 既有语义不破坏：trace 面照旧 1 条
    expect(captured.trace).toHaveLength(1)
  })

  it('多行大文本 → 行边界聚合分片（单帧 ≤8192）+ 拼接无损 + 不在行中撕裂', () => {
    const { aggregator, captured } = makeAggregator()
    const result = `${'x'.repeat(100)}\n`.repeat(300) // ~30KB / 300 行
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.called', { callID: 'o10-2', tool: 'bash', input: { command: 'big-output' } })
    )
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.success', { callID: 'o10-2', tool: 'bash', result })
    )

    const chunkFrames = captured.terminal.filter((f) => typeof f.chunk === 'string')
    expect(chunkFrames.length).toBeGreaterThan(1) // 30KB 必须分片（单帧有界）
    for (const cf of chunkFrames) {
      expect(cf.chunk!.length).toBeLessThanOrEqual(8192) // IPC 载荷有界（契约常量，改值须过本用例）
      // 行边界对齐：每帧以 \n 收尾（不撕裂行——单行 ≤101 字符远小于上限）
      expect(cf.chunk!.endsWith('\n')).toBe(true)
    }
    expect(chunkFrames.map((f) => f.chunk).join('')).toBe(result) // 无损
  })

  it('超长单行（无换行）→ 上限硬切有界 + 拼接无损', () => {
    const { aggregator, captured } = makeAggregator()
    const result = 'y'.repeat(20_000)
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.called', { callID: 'o10-3', tool: 'bash', input: { command: 'no-newline' } })
    )
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.success', { callID: 'o10-3', tool: 'bash', result })
    )
    const chunkFrames = captured.terminal.filter((f) => typeof f.chunk === 'string')
    expect(chunkFrames.length).toBeGreaterThanOrEqual(3) // 20000/8192 → ≥3 帧
    for (const cf of chunkFrames) {
      expect(cf.chunk!.length).toBeLessThanOrEqual(8192)
    }
    expect(chunkFrames.map((f) => f.chunk).join('')).toBe(result)
    // exit 帧仍最后（收口序不因分片数变化）
    expect(typeof captured.terminal.at(-1)!.exit_code).toBe('number')
  })

  it('result 空/缺失/非字符串 → 零 chunk 帧（守卫：无过度发射）', () => {
    const { aggregator, captured } = makeAggregator()
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.called', { callID: 'o10-4a', tool: 'bash', input: { command: 'silent-cmd' } })
    )
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.success', { callID: 'o10-4a', tool: 'bash' }) // 无 result
    )
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.called', { callID: 'o10-4b', tool: 'bash', input: { command: 'empty-cmd' } })
    )
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.success', { callID: 'o10-4b', tool: 'bash', result: '' }) // 空 result
    )
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.success', {
        callID: 'o10-4c',
        tool: 'bash',
        input: { command: 'odd-cmd' },
        result: 12345 // 非字符串（核 output 异常形态）——asString 归空
      })
    )
    const chunkFrames = captured.terminal.filter((f) => typeof f.chunk === 'string')
    expect(chunkFrames).toHaveLength(0)
    // start/end 帧语义照旧（o10-4a/o10-4b 两回合各 2 帧 + o10-4c 无 called 记忆但有 input）
    expect(captured.terminal.filter((f) => typeof f.exit_code === 'number')).toHaveLength(3)
  })

  it('failed 事件（error 无 result）→ 零 chunk 帧（行为不变）', () => {
    const { aggregator, captured } = makeAggregator()
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.called', { callID: 'o10-5', tool: 'bash', input: { command: 'bad-cmd' } })
    )
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.failed', { callID: 'o10-5', tool: 'bash', error: 'exit 1' })
    )
    expect(captured.terminal.filter((f) => typeof f.chunk === 'string')).toHaveLength(0)
    expect(captured.terminal.at(-1)!.exit_code).toBe(1)
  })

  it('同核 success 事件重放 → chunk+exit 零重复（dedup 父键保护）', () => {
    const { aggregator, captured } = makeAggregator()
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.called', { callID: 'o10-6', tool: 'bash', input: { command: 'replay-cmd' } })
    )
    const success = {
      id: 'evt_o10_replay',
      type: 'session.next.tool.success',
      data: { callID: 'o10-6', tool: 'bash', input: { command: 'replay-cmd' }, result: 'out line\n' },
      sessionID: 'ses_main'
    } satisfies KernelEventLike
    aggregator.handleKernelEvent(success)
    aggregator.handleKernelEvent(success) // SSE 重放
    aggregator.handleKernelEvent(success) // tap 重连
    const frames = captured.terminal
    const chunkFrames = frames.filter((f) => typeof f.chunk === 'string')
    expect(chunkFrames).toHaveLength(1) // 零重复
    expect(frames.filter((f) => typeof f.exit_code === 'number')).toHaveLength(1)
    const ids = new Set(frames.map((f) => f.event_id))
    expect(ids.size).toBe(frames.length)
  })
})

/**
 * F21 B1（2026-10-06，契约 1.1.0）：TerminalStreamEvent 三态帧携带 invocation_id
 * （= 桥接 callID——多终端实例键）。变更档 = 20261006_模块8_多终端标签页与invocation契约.md。
 * callID 早已在 (:166) 提取（bashCommands 记忆用），本批将其透传进帧载荷——补上「最后一跳」。
 */
describe('F21 B1：invocation_id 契约透传（called/chunk/exit 三态帧面）', () => {
  it('三态帧均携带 invocation_id（= callID）——透传不得漏态', () => {
    const { aggregator, captured } = makeAggregator()
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.called', { callID: 'inv-1', tool: 'bash', input: { command: 'npm test' } })
    )
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.success', { callID: 'inv-1', tool: 'bash', result: 'out\n' })
    )
    const frames = captured.terminal
    expect(frames.length).toBeGreaterThanOrEqual(3) // start + chunk + exit
    for (const f of frames) {
      expect(f.invocation_id, `frame ${f.event_id} 须带 invocation_id`).toBe('inv-1')
    }
    // 三态齐备（start/chunk/exit）——逐态守卫
    expect(frames.some((f) => f.chunk === undefined && f.exit_code === undefined)).toBe(true)
    expect(frames.some((f) => typeof f.chunk === 'string')).toBe(true)
    expect(frames.some((f) => typeof f.exit_code === 'number')).toBe(true)
  })

  it('无 callID 异常帧 → invocation_id 缺省（不产空串——1.1.0 minLength 契约守卫）', () => {
    const { aggregator, captured } = makeAggregator()
    aggregator.handleKernelEvent(kernelEvent('session.next.tool.called', { tool: 'bash', input: { command: 'echo hi' } }))
    const start = captured.terminal[0]
    expect(start).toBeDefined()
    expect(start.invocation_id).toBeUndefined()
    expect('invocation_id' in start, '缺省字段不入帧载荷（空串违反 minLength 1）').toBe(false)
  })
})

/**
 * F21 D1（2026-10-06）：终端/trace 帧 session_id **双层回退**（data 优先、顶层兜底）。
 * 变更档 = .trae/documents/20261006_模块0_终端帧sessionID双层回退修复.md。
 * 缺陷（rverifyB §五 D1）：原实现只读顶层 → 真实桥接信封（sessionID 在 data 内）下
 * live 帧 session_id 恒空 → 会话分组退化跨会话混组、xterm agent 标签 (未命名)。
 * 判据非恒真：反事实两跑见 test_reports/f21/d1fix/（RED=反事实断言，期望 AssertionError）。
 */
describe('F21 D1：session_id 双层回退（真实信封 + 跨会话隔离 + 向后兼容）', () => {
  it('① 真实信封（sessionID 在 data 内）→ terminal/trace 帧 session_id 取真值', () => {
    const { aggregator, captured } = makeAggregator()
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.called', { callID: 'd1-1', tool: 'bash', input: { command: 'echo s1' } })
    )
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.success', { callID: 'd1-1', tool: 'bash', result: 'out\n' })
    )
    expect(captured.terminal.length).toBeGreaterThanOrEqual(3) // start + chunk + exit
    for (const f of captured.terminal) {
      expect(f.session_id, `frame ${f.event_id} 须取 data.sessionID 真值`).toBe('ses_main')
    }
    expect(captured.trace).toHaveLength(1)
    expect(captured.trace[0].session_id).toBe('ses_main')
  })

  it('② 跨会话（两路不同 session 的 bash）→ 帧 session_id 互不相同（防混组回归锚）', () => {
    const { aggregator, captured } = makeAggregator()
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.called', { callID: 'd1-a', tool: 'bash', input: { command: 'echo A' } }, 'ses_A')
    )
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.success', { callID: 'd1-a', tool: 'bash', result: 'a\n' }, 'ses_A')
    )
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.called', { callID: 'd1-b', tool: 'bash', input: { command: 'echo B' } }, 'ses_B')
    )
    aggregator.handleKernelEvent(
      kernelEvent('session.next.tool.success', { callID: 'd1-b', tool: 'bash', result: 'b\n' }, 'ses_B')
    )
    const framesA = captured.terminal.filter((f) => f.command === 'echo A')
    const framesB = captured.terminal.filter((f) => f.command === 'echo B')
    expect(framesA.length).toBeGreaterThanOrEqual(3)
    expect(framesB.length).toBeGreaterThanOrEqual(3)
    // 隔离锚：组内单值 + 组间互异（跨会话混组退化的直接反义）
    for (const f of framesA) expect(f.session_id).toBe('ses_A')
    for (const f of framesB) expect(f.session_id).toBe('ses_B')
    expect(new Set(framesA.map((f) => f.session_id)).size).toBe(1)
    expect(new Set(framesB.map((f) => f.session_id)).size).toBe(1)
    expect(framesA[0].session_id).not.toBe(framesB[0].session_id)
    const tracesA = captured.trace.filter((t) => t.summary.includes('echo A'))
    const tracesB = captured.trace.filter((t) => t.summary.includes('echo B'))
    expect(tracesA[0].session_id).toBe('ses_A')
    expect(tracesB[0].session_id).toBe('ses_B')
  })

  it('③ 顶层兜底（旧信封形态 {..., sessionID}）→ 向后兼容取值', () => {
    const { aggregator, captured } = makeAggregator()
    const called: KernelEventLike = {
      id: 'd1-legacy-1',
      type: 'session.next.tool.called',
      data: { callID: 'd1-l', tool: 'bash', input: { command: 'echo legacy' } },
      sessionID: 'ses_legacy'
    }
    const success: KernelEventLike = {
      id: 'd1-legacy-2',
      type: 'session.next.tool.success',
      data: { callID: 'd1-l', tool: 'bash', result: 'ok\n' },
      sessionID: 'ses_legacy'
    }
    aggregator.handleKernelEvent(called)
    aggregator.handleKernelEvent(success)
    expect(captured.terminal.length).toBeGreaterThanOrEqual(3)
    for (const f of captured.terminal) expect(f.session_id).toBe('ses_legacy')
    expect(captured.trace[0].session_id).toBe('ses_legacy')
  })

  it('④ data 与顶层都缺 / 非字符串 → session_id 空串（不编造）', () => {
    const { aggregator, captured } = makeAggregator()
    aggregator.handleKernelEvent({
      id: 'd1-none-1',
      type: 'session.next.tool.called',
      data: { callID: 'd1-n', tool: 'bash', input: { command: 'echo none' } }
    })
    aggregator.handleKernelEvent({
      id: 'd1-none-2',
      type: 'session.next.tool.success',
      data: { callID: 'd1-n', tool: 'bash', result: 'ok\n', sessionID: 12345 }
    })
    expect(captured.terminal.length).toBeGreaterThanOrEqual(3)
    for (const f of captured.terminal) expect(f.session_id).toBe('')
    expect(captured.trace[0].session_id).toBe('')
  })
})
