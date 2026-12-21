/**
 * 事件流策略编排测试（2026-09-21 修正调优轮）。
 *
 * 覆盖人类裁决的核心行为（变更档 20260921_模块10_事件流与面板四区归因分析.md）：
 * - S1 核事件分类：delta 聚合一行（175 行→1 行的根治）/ suppress 仅计直方图 /
 *   里程碑与未知类型默认成行 / 工具行一行生命周期 / ended 定格带计数时长；
 * - E 区形状对齐：N3/N4 **真实桥接形状 fixture 钉死**（{data:…} 包裹 + pending[]/
 *   events[].event.{event_type,decision}——2026-09-21 实测原样）；
 * - S3 账本差分 + 首观补放 20 条（真实账本时间戳）；
 * - S4 阀门迁移差分 / S5 会话环差分（子会话七态 + 出现/消失）；
 * - 快照 1.2.0：activityHistogram 按底层发生数计数（末桶 = 含 now 的桶）。
 */
import { describe, expect, it } from 'vitest'

import { BlackboxOrchestrator } from '../index'
import type { BlackboxHost, ProbeOutcome, SessionRingSource, SessionStatus } from '../index'

const T0 = 1_789_980_000_000

const OK = (latencyMs = 12, data?: unknown): ProbeOutcome => ({ ok: true, latencyMs, data })

/** 真实桥接 N3 形状（2026-09-21 实测原样：{"data":{"events":[{seq,timestamp,event:{event_type,decision,…}}]}}） */
function ledgerBody(count: number, startSeq = 950): unknown {
  const events = Array.from({ length: count }, (_, i) => ({
    seq: startSeq + i,
    timestamp: new Date(T0 - (count - i) * 1_000).toISOString(),
    event: {
      event_type: i % 3 === 0 ? '状态_标注' : 'permission_裁决',
      decision: i % 3 === 0 ? 'status:idle' : 'dispatch:dispatching',
      checkpoint_ref: 'submission:probe-gov-channel-20260921-01',
      rationale: '{}',
      source: '系统自动',
      closure_status: 'closed'
    }
  }))
  return { data: { events } }
}

/** 真实桥接 N4 形状（实测原样：{"data":{"pending":[{submissionId,status,…}]}}） */
const PENDING_BODY: unknown = {
  data: {
    pending: [
      { submissionId: 'S3a-case4-render-order-20260817-02', sessionId: '', status: 'awaiting_human', version: 2 },
      { submissionId: 'S3a-case4-inplace-final-20260817-02', sessionId: '', status: 'awaiting_human', version: 2 }
    ]
  }
}

interface HostOpts {
  n3?: unknown | (() => unknown)
  n4?: unknown | (() => unknown)
  gateStates?: Array<{ root: string; locked: boolean; reasonKind: string | null }> | null
  sessions?: SessionRingSource
}

function resolve(v: unknown | (() => unknown) | undefined, fallback: unknown): unknown {
  if (v === undefined) return fallback
  return typeof v === 'function' ? v() : v
}

function makeHost(opts: HostOpts = {}): BlackboxHost {
  const sessions: SessionRingSource =
    opts.sessions ??
    {
      async listSessions() {
        return [{ agentSessionId: 'ks-main-1', parentSessionId: null, updatedAtMs: T0 }]
      },
      listActiveKernelSessionIds: () => [],
      childStatus: () => 'idle'
    }
  return {
    executors: {
      async http(endpoint) {
        if (endpoint.includes('ledger-tail')) return OK(10, resolve(opts.n3, ledgerBody(3)))
        if (endpoint.includes('pending')) return OK(10, resolve(opts.n4, PENDING_BODY))
        // 2026-09-21 缺陷③钉死：真实桥接形状（_send_success 包裹）+ 非空正例——
        // 空数组盲区下"形状错配读不到"与"真的没埋点"殊途同归 not_instrumented，测试恒绿掩盖实机断链
        if (endpoint.includes('units'))
          return OK(10, {
            data: {
              units: [
                { unitId: 'U0', lastActivityAtMs: T0 - 1_000 },
                { unitId: 'U3', lastActivityAtMs: T0 - 60_000 }
              ],
              asOfMs: T0
            }
          })
        if (endpoint.includes('healthz')) return OK(10, { data: { pid: 452 } })
        if (endpoint.includes('4096')) return OK(10, { status: 'ok' })
        return OK(10, {})
      },
      async tcp() {
        return OK(5)
      },
      async internal() {
        return OK(3, { elP50Ms: 2, elP99Ms: 3 })
      }
    },
    enabledContext: () => ({ mode: 'dev', watcherHostEnabled: true, implemented: true }),
    nowMs: () => T0,
    uptimeMs: () => 1_000,
    distMd5: () => ({ blackbox: null, idePanel: null }),
    runtimeParams: (source: string) => (source === 'runtime.bridgeActualBase' ? 'http://127.0.0.1:8770' : null),
    channelAlive: () => true,
    sessions,
    governance: {
      lockRoot: () => null,
      gateStates: opts.gateStates === undefined ? undefined : () => opts.gateStates ?? null
    }
  }
}

/** 一次面板轮（panelOpen + runPanelTier） */
async function panelRound(o: BlackboxOrchestrator): Promise<void> {
  o.setPanelOpen(true)
  await o.runPanelTier()
}

describe('S1 核事件策略（delta 聚合 / suppress / 里程碑 / 工具行）', () => {
  it('175 个 delta 只占一行：▸ 计数在跳 → ended 定格 ▪ ×N · 时长（他源行间插不被打断）', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    for (let i = 0; i < 175; i += 1) {
      o.appendKernelEvent({ type: 'session.next.text.delta', atMs: T0 - 5_000 + i * 20, sessionId: 'ses_aaaa1' })
    }
    // 他源里程碑插入不打破聚合行（多行并存是常态演出）
    o.appendKernelEvent({ type: 'session.status', atMs: T0 - 2_000, sessionId: 'ses_aaaa1', status: 'busy' })
    o.appendKernelEvent({ type: 'session.next.text.ended', atMs: T0, sessionId: 'ses_aaaa1' })
    const snap = await o.getSnapshot()
    const events = snap.eventTail.events
    expect(events).toHaveLength(2) // 175 delta + 1 status → 聚合 1 行 + status 1 行
    const stream = events.find((e) => e.type === 'stream')!
    expect(stream.source).toBe('核')
    expect(stream.summary).toBe('▪ 生成 ×175 · 5s')
    expect(events.find((e) => e.type === 'session.status')!.summary).toBe('状态 busy')
  })

  it('suppress 组产聚合计数行（1.4.0 P1-B：不再完全消失）+ 强度仍入直方图', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    o.appendKernelEvent({ type: 'server.heartbeat', atMs: T0 - 1_000 })
    o.appendKernelEvent({ type: 'session.updated', atMs: T0 - 900 })
    o.appendKernelEvent({ type: 'message.part.updated', atMs: T0 - 800 })
    const snap = await o.getSnapshot()
    const sup = snap.eventTail.events.filter((e) => e.type === 'suppressed')
    expect(sup).toHaveLength(1) // P1-B：3s 窗内原位合并为单条聚合计数行（原「不成行」已由本批改变）
    expect(sup[0].summary).toContain('抑制 ×3')
    expect(snap.eventTail.suppressedCount).toBe(3) // 计数行不再消失（P1-B）
    expect(snap.activityHistogram!.buckets[29].bySource.kernel).toBe(3) // 强度仍在
  })

  it('未知类型默认成行（fail-visible）+ 里程碑摘要增量事实', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    o.appendKernelEvent({ type: 'brand.new.kernel.event.v9', atMs: T0 - 500 })
    o.appendKernelEvent({ type: 'session.next.step.ended', atMs: T0 - 400, tokensIn: 1200, tokensOut: 300, cost: 0.12, finish: 'stop' })
    o.appendKernelEvent({ type: 'server.connected', atMs: T0 - 300 })
    const snap = await o.getSnapshot()
    expect(snap.eventTail.events.map((e) => e.type)).toContain('brand.new.kernel.event.v9')
    expect(snap.eventTail.events.find((e) => e.type === 'session.next.step.ended')!.summary).toBe('步完成 tokens=1200/300 cost=$0.12 finish=stop')
    expect(snap.eventTail.events.find((e) => e.type === 'server.connected')!.summary).toBe('通道连接')
  })

  it('工具行一行生命周期：input.started → called → progress → success 定格 ✓ 带时长', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    o.appendKernelEvent({ type: 'session.next.tool.input.started', atMs: T0 - 10_000, sessionId: 'ses_aaaa1', callId: 'call_1', toolName: 'bash' })
    o.appendKernelEvent({ type: 'session.next.tool.input.delta', atMs: T0 - 9_000, callId: 'call_1' })
    o.appendKernelEvent({ type: 'session.next.tool.input.delta', atMs: T0 - 8_000, callId: 'call_1' })
    o.appendKernelEvent({ type: 'session.next.tool.called', atMs: T0 - 7_000, callId: 'call_1', toolName: 'bash' })
    o.appendKernelEvent({ type: 'session.next.tool.progress', atMs: T0 - 5_000, callId: 'call_1' })
    o.appendKernelEvent({ type: 'session.next.tool.success', atMs: T0 - 2_000, callId: 'call_1' })
    const snap = await o.getSnapshot()
    const tools = snap.eventTail.events.filter((e) => e.type === 'tool')
    expect(tools).toHaveLength(1)
    expect(tools[0].summary).toBe('✓ bash · 8s')
  })

  it('工具失败定格带错误名；多会话并行标注 ·多会话', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    o.appendKernelEvent({ type: 'session.next.tool.called', atMs: T0 - 3_000, callId: 'c1', toolName: 'grep' })
    o.appendKernelEvent({ type: 'session.next.tool.failed', atMs: T0, callId: 'c1', errorName: 'ExitCodeError' })
    o.appendKernelEvent({ type: 'session.next.text.delta', atMs: T0 - 500, sessionId: 'ses_aaaa1' })
    o.appendKernelEvent({ type: 'session.next.text.delta', atMs: T0 - 400, sessionId: 'ses_bbbb2' })
    const snap = await o.getSnapshot()
    expect(snap.eventTail.events.find((e) => e.type === 'tool')!.summary).toBe('✗ grep · 3s ExitCodeError')
    expect(snap.eventTail.events.find((e) => e.type === 'stream' && e.summary.includes('▸'))!.summary).toContain('·多会话')
  })
})

describe('E 区形状对齐（真实桥接形状钉死——2026-09-21 实测原样 fixture）', () => {
  it('N4 {data:{pending:[2 条]}} → pendingCount = 2（原读 pendingCount 数字恒 null 的根治）', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    await panelRound(o)
    const snap = await o.getSnapshot()
    expect(snap.governance.pendingCount).toBe(2)
    expect(snap.governance.reason).toBeUndefined()
  })

  it('N3 真实形状 → lastEventSummary = event_type + decision 投影', async () => {
    const o = new BlackboxOrchestrator(makeHost({ n3: ledgerBody(3) }))
    await panelRound(o)
    const snap = await o.getSnapshot()
    expect(snap.governance.lastEventSummary).toBe('permission_裁决 dispatch:dispatching')
  })

  it('N4 未跑 → probe_not_run；取到但形状不符 → payload_shape_mismatch（兜底不再失真）', async () => {
    const o = new BlackboxOrchestrator(makeHost()) // 未跑面板轮 → N4 无结果
    const snap = await o.getSnapshot()
    expect(snap.governance.pendingCount).toBeNull()
    expect(snap.governance.reason).toBe('probe_not_run')
    const o2 = new BlackboxOrchestrator(makeHost({ n4: { data: { something_else: 1 } } }))
    await panelRound(o2)
    expect((await o2.getSnapshot()).governance.reason).toBe('payload_shape_mismatch')
  })
})

describe('D 区 N2 真实桥接形状（缺陷③：{"data":{"units":[…]}} 包裹未解包 → 实机恒 not_instrumented）', () => {
  it('面板轮后 U0=ACTIVE（1s ≤ T_idle_ms=10000）/ U3=IDLE（60s 超窗），均带真实 lastActivityAtMs', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    await panelRound(o)
    const snap = await o.getSnapshot()
    const cell = (id: string) => snap.moduleMatrix.cells.find((c) => c.unitId === id)!
    expect(cell('U0').state).toBe('ACTIVE')
    expect(cell('U0').lastActivityAtMs).toBe(T0 - 1_000)
    expect(cell('U3').state).toBe('IDLE')
    expect(cell('U3').lastActivityAtMs).toBe(T0 - 60_000)
    // 未出现在 units 里的埋点单元仍诚实 not_instrumented（语义不因解包收窄）
    expect(cell('U1').state).toBe('UNKNOWN')
    expect(cell('U1').reason).toBe('not_instrumented')
  })
})

describe('E 区 lastEventSummary 记忆（缺陷②：消费式账本本轮空 → 保持最近观测值）', () => {
  it('第二轮账本 {data:{events:[]}} → lastEventSummary 保持第一轮非空值（不再恒 null）', async () => {
    let n3Body: unknown = ledgerBody(3)
    const o = new BlackboxOrchestrator(makeHost({ n3: () => n3Body }))
    await panelRound(o)
    const first = await o.getSnapshot()
    expect(first.governance.pendingCount!).toBeGreaterThan(0)
    expect(first.governance.lastEventSummary).toBeTruthy()
    // 第二轮：N3 账本被消费式读走（空账本）→ 最近裁决投影不得丢
    n3Body = { data: { events: [] } }
    await panelRound(o)
    const second = await o.getSnapshot()
    expect(second.governance.lastEventSummary).toBe(first.governance.lastEventSummary)
    expect(second.governance.lastEventSummary).toBe('permission_裁决 dispatch:dispatching')
  })
})

describe('S3 治理账本差分 + 首观补放', () => {
  it('首观补放最近 20 条（真实账本时间戳）；后续轮仅新增 seq 入流', async () => {
    let body: unknown = ledgerBody(25, 950)
    const o = new BlackboxOrchestrator(makeHost({ n3: () => body }))
    await panelRound(o)
    let snap = await o.getSnapshot()
    const gov = snap.eventTail.events.filter((e) => e.source === '治')
    expect(gov).toHaveLength(20) // 25 条只补放最近 20
    expect(gov[19].summary).toContain('状态_标注 status:idle') // 25 条末位 i=24：i%3===0 → 标注类
    // 行时间戳 = 账本真实时间戳（ISO 解析），非到达时刻
    expect(gov[19].atMs).toBe(Date.parse(new Date(T0 - 1_000).toISOString()))
    // 第二轮：账本尾部新增 2 条（seq 975/976）→ 仅 2 行新入流
    body = ledgerBody(27, 950)
    await panelRound(o)
    snap = await o.getSnapshot()
    expect(snap.eventTail.events.filter((e) => e.source === '治')).toHaveLength(22)
  })
})

describe('S4 阀门迁移差分', () => {
  it('首观建基线不出行；锁定迁移成行；解锁迁移成行', async () => {
    const states: Array<{ root: string; locked: boolean; reasonKind: string | null }> = [
      { root: 'd:/eureka_agent/workspace', locked: false, reasonKind: null }
    ]
    const o = new BlackboxOrchestrator(makeHost({ gateStates: states, n3: ledgerBody(0) }))
    await panelRound(o)
    let snap = await o.getSnapshot()
    expect(snap.eventTail.events.filter((e) => e.source === '阀')).toHaveLength(0) // 首观基线
    states[0] = { root: 'd:/eureka_agent/workspace', locked: true, reasonKind: 'source_unavailable' }
    await panelRound(o)
    snap = await o.getSnapshot()
    const locked = snap.eventTail.events.filter((e) => e.source === '阀')
    expect(locked).toHaveLength(1)
    expect(locked[0].summary).toBe('锁定 workspace') // 1.4.0 P2-B/G9：正斜杠盘符路径修正后只留末段（原 '锁定 d:workspace' 为漏判残缺）
    states[0] = { root: 'd:/eureka_agent/workspace', locked: false, reasonKind: null }
    await panelRound(o)
    snap = await o.getSnapshot()
    expect(snap.eventTail.events.filter((e) => e.source === '阀').map((e) => e.summary)).toEqual(['锁定 workspace', '解锁 workspace'])
  })
})

describe('S5 会话环差分（子会话七态 / 出现消失；主会话不与核重复）', () => {
  it('子会话 opening→running 成行；新会话出现成行', async () => {
    let childState: SessionStatus = 'opening'
    let extraSession = false
    const sessions: SessionRingSource = {
      async listSessions() {
        const rows = [
          { agentSessionId: 'ks-main-1', parentSessionId: null, updatedAtMs: T0 },
          { agentSessionId: 'ks-child-1', parentSessionId: 'ks-main-1', updatedAtMs: T0 }
        ]
        if (extraSession) rows.push({ agentSessionId: 'ks-main-2', parentSessionId: null, updatedAtMs: T0 })
        return rows
      },
      listActiveKernelSessionIds: () => [],
      childStatus: () => childState
    }
    const o = new BlackboxOrchestrator(makeHost({ sessions, n3: ledgerBody(0) }))
    await panelRound(o)
    let snap = await o.getSnapshot()
    expect(snap.eventTail.events.filter((e) => e.source === '环')).toHaveLength(0) // 首观基线
    childState = 'running'
    extraSession = true
    await panelRound(o)
    snap = await o.getSnapshot()
    const ring = snap.eventTail.events.filter((e) => e.source === '环').map((e) => e.summary)
    expect(ring).toContain('子会话 ses_ld-1 opening→running') // slice(-4) 短 id 口径与 B 区一致
    expect(ring).toContain('会话出现 ses_in-2')
  })
})

describe('批5 调优：plugin.added 抑制（根因②）', () => {
  it('plugin.added 不成行但强度入直方图；目录真值由 catalog.updated 承载（先红：改前 24 条成行）', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    // 实证形态：2026-09-21 导出包 24 条 plugin.added 挤在 0.349s（一次目录刷新全量重报每插件一条）
    for (let i = 0; i < 24; i += 1) {
      o.appendKernelEvent({ type: 'plugin.added', atMs: T0 - 1_000 + i * 10, sessionId: 'ses_aaaa1' })
    }
    o.appendKernelEvent({ type: 'catalog.updated', atMs: T0 - 500 })
    const snap = await o.getSnapshot()
    expect(snap.eventTail.events.filter((e) => e.type === 'plugin.added')).toHaveLength(0)
    expect(snap.eventTail.events.find((e) => e.type === 'catalog.updated')).toBeDefined()
    expect(snap.activityHistogram!.buckets[29].bySource.kernel).toBe(25) // 行没有，强度在（承载面换位）
  })
})

describe('批5 调优：session.status 同值合并（根因③，P1 原子单位=有意义的变化）', () => {
  it('同 sessionId 同值 3s 内原位合并 ×N（atMs=最新）；值变化/超窗开新行；空值不合并（fail-visible）', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    o.appendKernelEvent({ type: 'session.status', atMs: T0 - 10_000, sessionId: 'ses_aaaa1', status: 'busy' })
    o.appendKernelEvent({ type: 'session.status', atMs: T0 - 9_000, sessionId: 'ses_aaaa1', status: 'busy' })
    o.appendKernelEvent({ type: 'session.status', atMs: T0 - 8_000, sessionId: 'ses_aaaa1', status: 'busy' })
    // 值变化（busy→idle）→ 开新行
    o.appendKernelEvent({ type: 'session.status', atMs: T0 - 7_000, sessionId: 'ses_aaaa1', status: 'idle' })
    // 超窗（距前一行 3500ms > 3000ms）→ 开新行
    o.appendKernelEvent({ type: 'session.status', atMs: T0 - 3_500, sessionId: 'ses_aaaa1', status: 'idle' })
    // status 为空（v2 缺值如实缺）→ 不合并，逐条成行
    o.appendKernelEvent({ type: 'session.status', atMs: T0 - 2_000, sessionId: 'ses_aaaa1' })
    o.appendKernelEvent({ type: 'session.status', atMs: T0 - 1_000, sessionId: 'ses_aaaa1' })
    const snap = await o.getSnapshot()
    const rows = snap.eventTail.events.filter((e) => e.type === 'session.status')
    expect(rows).toHaveLength(5)
    expect(rows[0].summary).toBe('状态 busy ×3')
    expect(rows[0].atMs).toBe(T0 - 8_000) // 原位更新末行，atMs=最新
    expect(rows[1].summary).toBe('状态 idle')
    expect(rows[2].summary).toBe('状态 idle')
    expect(rows[3].summary).toBe('状态')
    expect(rows[4].summary).toBe('状态')
    // seq 取最新：3 次合并 + 5 行 = 7 个 seq 消耗，seqCursor = 6（0 起）
    expect(snap.eventTail.seqCursor).toBe(6)
  })

  it('同值不同会话背靠背不合并（3s 内也开新行）', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    o.appendKernelEvent({ type: 'session.status', atMs: T0 - 2_000, sessionId: 'ses_aaaa1', status: 'busy' })
    o.appendKernelEvent({ type: 'session.status', atMs: T0 - 1_000, sessionId: 'ses_bbbb2', status: 'busy' })
    const snap = await o.getSnapshot()
    expect(snap.eventTail.events.filter((e) => e.type === 'session.status')).toHaveLength(2)
  })

  it('合并链被他源事件打断（末行非 status 行 → 开新行）', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    o.appendKernelEvent({ type: 'session.status', atMs: T0 - 2_000, sessionId: 'ses_aaaa1', status: 'busy' })
    o.appendKernelEvent({ type: 'server.connected', atMs: T0 - 1_500 })
    o.appendKernelEvent({ type: 'session.status', atMs: T0 - 1_000, sessionId: 'ses_aaaa1', status: 'busy' })
    const snap = await o.getSnapshot()
    const rows = snap.eventTail.events.filter((e) => e.type === 'session.status')
    expect(rows).toHaveLength(2)
    expect(rows[0].summary).toBe('状态 busy') // 无 ×N（未合并）
  })
})

describe('批5 调优：会话环空串过滤（根因④）', () => {
  it('agentSessionId 空串/null 均不入环（agents.db 存量空串历史遗留；先红：改前空串入环）', async () => {
    const sessions: SessionRingSource = {
      async listSessions() {
        return [
          { agentSessionId: 'ks-main-1', parentSessionId: null, updatedAtMs: T0 },
          { agentSessionId: '', parentSessionId: null, updatedAtMs: T0 },
          { agentSessionId: null, parentSessionId: null, updatedAtMs: T0 },
          { agentSessionId: 'ks-main-2', parentSessionId: null, updatedAtMs: T0 }
        ]
      },
      listActiveKernelSessionIds: () => [],
      childStatus: () => 'idle'
    }
    const o = new BlackboxOrchestrator(makeHost({ sessions, n3: ledgerBody(0) }))
    const snap = await o.getSnapshot()
    expect(snap.sessionRing.sessions.map((s) => s.sessionId)).toEqual(['ks-main-1', 'ks-main-2'])
    expect(snap.sessionRing.totalCount).toBe(2)
  })
})

describe('快照 1.2.0：活动直方图（强度真相与缓冲驱逐解耦）', () => {
  it('kernel/watcher/governance 分源计数；末桶 = 含 now 的桶；schemaVersion = 1.10.0', async () => {
    const o = new BlackboxOrchestrator(makeHost({ n3: ledgerBody(25) }))
    o.appendKernelEvent({ type: 'session.next.text.delta', atMs: T0 - 1_000, sessionId: 's1' })
    o.appendKernelEvent({ type: 'session.next.text.delta', atMs: T0 - 900, sessionId: 's1' })
    o.appendWatcherFrame('change', 'd:/x/长路径/file.txt', T0 - 800)
    await panelRound(o) // 触发账本补放（governance 计数，时间戳分布在近 20s 三桶）
    const snap = await o.getSnapshot()
    expect(snap.meta.schemaVersion).toBe('1.10.0')
    expect(snap.activityHistogram!.bucketMs).toBe(10_000)
    const buckets = snap.activityHistogram!.buckets
    expect(buckets).toHaveLength(30)
    expect(buckets[29].bySource.kernel).toBe(2)
    expect(buckets[29].bySource.watcher).toBe(1)
    const govTotal = buckets.reduce((s, b) => s + (b.bySource.governance ?? 0), 0)
    expect(govTotal).toBe(20)
  })
})
