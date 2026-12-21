/**
 * collector 测试套件（f9 T4）。
 *
 * 覆盖（tasks.md T4 闭合判据②的模块10 侧承载 + §九 预算逐项断言）：
 * - verdict：六条 observation 映射机械应用 + 未声明观测 fail-closed + T_idle 活动区分
 * - 编排：pulse 序号单调 / 链层五节点空间序 / 电平推送（未变不推）/ ABSENT→链面 UNKNOWN
 * - 预算：HTTP 并发 ≤3 实测 in-flight 峰值 / 事件缓冲 2000 有界 / 可见窗 ≤200 /
 *   单帧 ≤48KB 定标与超预算裁剪/overBudget 上报（20260921_模块10_帧预算哨兵值重设计）/ 超时竞速落 tcp_timeout
 * - 隐私：sanitizeSummary 路径只留末段（#9）
 * - 快照：八必填字段齐备 + 模块矩阵 11 格落法表 + 治理区 null+reason 降级
 */
import { describe, expect, it, vi } from 'vitest'

import { CHAIN_ORDER } from '../../shared/spatialOrder'
import { PROBES } from '../../shared/probesRegistry'
import { mapSessionStatusToCanonicalAxes, type SessionStatus } from '../types'
import {
  BlackboxOrchestrator,
  FRAME_PAYLOAD_MAX_BYTES,
  sanitizeSummary,
  isProbeEnabled,
  verdictOf
} from '../index'
import type {
  BlackboxHost,
  EnabledContext,
  ProbeExecutors,
  ProbeOutcome,
  SessionRingSource
} from '../index'

// ------------------------------------------------------------------ 测试宿主

interface ExecutorScript {
  [probeIdOrEndpoint: string]: ProbeOutcome | (() => ProbeOutcome)
}

function makeHost(overrides: {
  httpScript?: ExecutorScript
  internalScript?: ExecutorScript
  tcpScript?: ExecutorScript
  enabled?: Partial<EnabledContext>
  now?: () => number
  channelAlive?: boolean | null
  inFlightCounter?: { current: number; max: number }
  sessions?: SessionRingSource
}): BlackboxHost {
  const enabled: EnabledContext = {
    mode: overrides.enabled?.mode ?? 'dev',
    watcherHostEnabled: overrides.enabled?.watcherHostEnabled ?? true,
    implemented: overrides.enabled?.implemented ?? true
  }
  const pick = (script: ExecutorScript | undefined, key: string): ProbeOutcome => {
    const v = script?.[key]
    const r = typeof v === 'function' ? v() : v
    return r ?? { ok: true, latencyMs: 12 }
  }
  const executors: ProbeExecutors = {
    async http(endpoint, _timeoutMs) {
      const c = overrides.inFlightCounter
      if (c) {
        c.current += 1
        c.max = Math.max(c.max, c.current)
      }
      try {
        await new Promise((r) => setTimeout(r, 5))
        return pick(overrides.httpScript, endpoint)
      } finally {
        if (c) c.current -= 1
      }
    },
    async tcp(endpoint, _timeoutMs) {
      return pick(overrides.tcpScript, endpoint)
    },
    async internal(probeId, _timeoutMs) {
      return pick(overrides.internalScript, probeId)
    }
  }
  const sessions: SessionRingSource = overrides.sessions ?? {
    async listSessions() {
      return [
        { agentSessionId: 'ks-main-1', parentSessionId: null, updatedAtMs: 1_789_719_999_000 },
        { agentSessionId: 'ks-child-1', parentSessionId: 'ks-main-1', updatedAtMs: 1_789_719_998_000 }
      ]
    },
    listActiveKernelSessionIds: () => ['ks-main-1'],
    childStatus: (id) => (id === 'ks-child-1' ? 'running' : 'unknown')
  }
  return {
    executors,
    enabledContext: () => enabled,
    nowMs: overrides.now ?? (() => 1_789_720_000_000),
    uptimeMs: () => 2_531_000,
    distMd5: () => ({ blackbox: 'b'.repeat(32), idePanel: 'a'.repeat(32) }),
    // 运行期参数化（1.2.0 桥口 / 1.3.0 核口）：KRL-HEALTH 经 runtime.kernelActualBase 解析（本用例以 4096 作测试夹具口）。
    runtimeParams: (source: string) =>
      source === 'runtime.bridgeActualBase'
        ? 'http://127.0.0.1:8770'
        : source === 'runtime.kernelActualBase'
          ? 'http://127.0.0.1:4096'
          : null,
    channelAlive: () => overrides.channelAlive ?? true,
    sessions,
    governance: { lockRoot: () => null }
  }
}

const OK = (latencyMs = 12, data?: unknown): ProbeOutcome => ({ ok: true, latencyMs, data })

// ------------------------------------------------------------------ verdict

describe('verdict：判定规则机械应用（registry verdictRuleSet）', () => {
  const n1 = PROBES.find((p) => p.id === 'N1')!
  const n5 = PROBES.find((p) => p.id === 'N5')!
  const now = 1_000_000

  it('确证类观测 → FAILED（tcp_refused / http_5xx）', () => {
    expect(verdictOf(n1, { ok: false, observation: 'tcp_refused', latencyMs: null }, null, now)).toBe('FAILED')
    expect(verdictOf(n1, { ok: false, observation: 'http_5xx', latencyMs: 20 }, null, now)).toBe('FAILED')
  })

  it('不敢断言类观测 → UNKNOWN（tcp_timeout / probe_self_failure）', () => {
    expect(verdictOf(n1, { ok: false, observation: 'tcp_timeout', latencyMs: null }, null, now)).toBe('UNKNOWN')
    expect(verdictOf(n5, { ok: false, observation: 'probe_self_failure', latencyMs: null }, null, now)).toBe('UNKNOWN')
  })

  it('条目未声明的观测 → UNKNOWN（fail-closed，不猜）', () => {
    // N1 verdictRules 不含 field_missing / not_instrumented
    expect(verdictOf(n1, { ok: false, observation: 'field_missing', latencyMs: null }, null, now)).toBe('UNKNOWN')
    expect(verdictOf(n1, { ok: false, observation: 'not_instrumented', latencyMs: null }, null, now)).toBe('UNKNOWN')
  })

  it('应答正常 + T_idle null → 恒 ACTIVE（契约未要求活动区分）', () => {
    expect(verdictOf(n5, OK(), null, now)).toBe('ACTIVE')
  })

  it('应答正常 + T_idle 判定：无活动 → IDLE；余温内 → ACTIVE；超窗 → IDLE', () => {
    expect(verdictOf(n1, OK(), null, now)).toBe('IDLE')
    expect(verdictOf(n1, OK(), now - 5_000, now)).toBe('ACTIVE')
    expect(verdictOf(n1, OK(), now - 10_001, now)).toBe('IDLE')
    expect(verdictOf(n1, OK(), now - 10_000, now)).toBe('ACTIVE') // 边界归 ACTIVE（≤）
  })

  it('enabledWhen 四式求值 + 未知表达式 fail-closed', () => {
    const ctx: EnabledContext = { mode: 'dev', watcherHostEnabled: false, implemented: true }
    expect(isProbeEnabled('always', ctx)).toBe(true)
    expect(isProbeEnabled("mode==='dev'", ctx)).toBe(true)
    expect(isProbeEnabled("mode==='dev'", { ...ctx, mode: 'prod' })).toBe(false)
    expect(isProbeEnabled('implemented===true', ctx)).toBe(true)
    expect(isProbeEnabled('watcher_host_enabled===true', ctx)).toBe(false)
    expect(isProbeEnabled('something_else', ctx)).toBe(false) // 契约外表达式 → 不执行
  })
})

// ------------------------------------------------------------------ 编排

describe('orchestrator：pulse 与链层帧', () => {
  it('pulse 帧序号单调递增（丢拍可检测）', () => {
    const o = new BlackboxOrchestrator(makeHost({}))
    const f0 = o.pulseFrame()
    const f1 = o.pulseFrame()
    expect([f0.seq, f1.seq]).toEqual([0, 1])
    expect(f0.kind).toBe('pulse')
  })

  it('链层 tick：五节点空间序 = CHAIN_ORDER；电平推送（未变 → null）', async () => {
    const o = new BlackboxOrchestrator(makeHost({}))
    const f1 = await o.runChainTier()
    expect(f1).not.toBeNull()
    expect(f1!.nodes.map((n) => n.member)).toEqual([...CHAIN_ORDER])
    expect(f1!.nodes).toHaveLength(5)
    // 链线：主进程侧无判定权 → null + fail-closed broken（渲染层重判覆盖）
    expect(f1!.chainLine).toEqual({ state: 'broken', pulseAgeMs: null })
    const f2 = await o.runChainTier()
    expect(f2).toBeNull() // 语义未变不推
  })

  it('链节点态逐探针来源：KRL tcp_refused → FAILED；N1 无活动 → IDLE', async () => {
    const o = new BlackboxOrchestrator(
      makeHost({
        httpScript: {
          'GET http://127.0.0.1:4096/api/health': { ok: false, observation: 'tcp_refused', latencyMs: null }
        }
      })
    )
    const f = await o.runChainTier()
    const byMember = new Map(f!.nodes.map((n) => [n.member, n.state]))
    expect(byMember.get('KRL')).toBe('FAILED')
    expect(byMember.get('BRG')).toBe('IDLE') // 探针 ok 但无活动注入
    expect(byMember.get('APP')).toBe('ACTIVE') // T_idle null
    expect(byMember.get('RND')).toBe('ACTIVE')
    expect(byMember.get('WCH')).toBe('ACTIVE')
  })

  it('watcher 未启用 → 链面 UNKNOWN（链成员永不为 ABSENT）', async () => {
    const o = new BlackboxOrchestrator(makeHost({ enabled: { watcherHostEnabled: false } }))
    const f = await o.runChainTier()
    expect(f!.nodes.find((n) => n.member === 'WCH')!.state).toBe('UNKNOWN')
  })

  it('活动注入：noteActivity → 节点转 ACTIVE + 余温截止 ≈+400ms；余温过期自清', async () => {
    vi.useFakeTimers()
    try {
      vi.setSystemTime(1_000_000)
      const o = new BlackboxOrchestrator(makeHost({ now: () => Date.now() }))
      o.noteActivity('BRG', Date.now())
      const p1 = o.runChainTier()
      await vi.advanceTimersByTimeAsync(20) // 执行体 5ms 应答 + 轮内分片
      const f1 = await p1
      const brg1 = f1!.nodes.find((n) => n.member === 'BRG')!
      expect(brg1.state).toBe('ACTIVE')
      expect(brg1.warmthUntilMs).toBe(1_000_000 + 400)
      // 余温过期后：warmthUntilMs 归 null 且节点回 IDLE（活动超 T_idle 窗）
      vi.setSystemTime(1_000_000 + 400 + 10_001)
      const p2 = o.runChainTier()
      await vi.advanceTimersByTimeAsync(20)
      const f2 = await p2
      const brg2 = f2!.nodes.find((n) => n.member === 'BRG')!
      expect(brg2.state).toBe('IDLE')
      expect(brg2.warmthUntilMs).toBeNull()
    } finally {
      vi.useRealTimers()
    }
  })

  it('HTTP 探针并发峰值 ≤3（轮内串行分片实测，非声明）', async () => {
    const counter = { current: 0, max: 0 }
    const o = new BlackboxOrchestrator(makeHost({ inFlightCounter: counter }))
    o.setPanelOpen(true)
    await o.runChainTier() // tier2 含 N1 + KRL 两条 http
    await o.runPanelTier() // tier3 含 N2/N3/N4 三条 http
    expect(counter.max).toBeGreaterThan(0)
    expect(counter.max).toBeLessThanOrEqual(3)
  })

  it('探针超时竞速 → tcp_timeout → UNKNOWN（执行体永不返回）', async () => {
    vi.useFakeTimers()
    try {
      const host = makeHost({})
      host.executors = {
        ...host.executors,
        http: () => new Promise<ProbeOutcome>(() => {}) // 悬挂
      }
      const o = new BlackboxOrchestrator(host)
      const pending = o.runChainTier()
      // 轮内串行分片：两条 http 探针各自的超时竞速（300+50）需逐片推进，循环覆盖
      for (let i = 0; i < 12; i++) await vi.advanceTimersByTimeAsync(150)
      const f = await pending
      const states = f!.nodes.map((n) => n.state)
      // N1/KRL 超时 → UNKNOWN（tcp_timeout 映射），internal 三针不受影响
      expect(f!.nodes.find((n) => n.member === 'BRG')!.state).toBe('UNKNOWN')
      expect(f!.nodes.find((n) => n.member === 'KRL')!.state).toBe('UNKNOWN')
      expect(f!.nodes.find((n) => n.member === 'APP')!.state).toBe('ACTIVE')
      expect(states).toHaveLength(5)
    } finally {
      vi.useRealTimers()
    }
  })
})

describe('orchestrator：watcher 帧聚合入流（2026-09-20 变更档 §2.2）', () => {
  const T0 = 1_789_720_000_000

  it('窗口内连续帧原位合并为一行：seq 不变、计数如实增长、atMs=最近帧', async () => {
    const o = new BlackboxOrchestrator(makeHost({}))
    o.appendWatcherFrame('change', 'd:\\x\\y\\a.ts', T0)
    o.appendWatcherFrame('change', 'd:\\x\\y\\b.ts', T0 + 500)
    o.appendWatcherFrame('add', 'd:\\x\\y\\c.ts', T0 + 1500)
    expect(o.eventBufferLength).toBe(1)
    const snap = o.getSnapshot()
    const ev = (await snap).eventTail.events
    expect(ev).toHaveLength(1)
    expect(ev[0].seq).toBe(0)
    expect(ev[0].type).toBe('burst')
    expect(ev[0].atMs).toBe(T0 + 1500)
    expect(ev[0].summary).toBe('×3 add 首1789720000000 末1789720001500 去重3[a.ts,b.ts,c.ts]') // 1.4.0 P1-B：计数 + 首末帧时刻 + 去重 path 集（路径已脱敏）
  })

  it('断流超窗（>3s）后下一帧开新行；他源事件插入后同样开新行', async () => {
    const o = new BlackboxOrchestrator(makeHost({}))
    o.appendWatcherFrame('change', 'a.ts', T0)
    o.appendWatcherFrame('change', 'b.ts', T0 + 1000) // 窗内合并
    o.appendWatcherFrame('change', 'c.ts', T0 + 1000 + 3001) // 超窗 → 新行
    o.appendEvent('U0 核事件流', 'session', 'opened', T0 + 5000) // 他源插入
    o.appendWatcherFrame('change', 'd.ts', T0 + 5500) // 末行已非聚合行 → 新行
    const ev = (await o.getSnapshot()).eventTail.events
    expect(ev).toHaveLength(4)
    expect(ev[0].summary).toBe('×2 change 首1789720000000 末1789720001000 去重2[a.ts,b.ts]')
    expect(ev[1].summary).toBe('×1 change 首1789720004001 末1789720004001 去重1[c.ts]')
    expect(ev[2].source).toBe('U0 核事件流')
    expect(ev[3].summary).toBe('×1 change 首1789720005500 末1789720005500 去重1[d.ts]')
  })

  it('持续帧流（IDE 打开场景）恒占 1 行：100 帧窗内到达 → 缓冲仍 1 行且计数 100', async () => {
    const o = new BlackboxOrchestrator(makeHost({}))
    for (let i = 0; i < 100; i++) o.appendWatcherFrame('change', `f${i}.ts`, T0 + i * 30)
    expect(o.eventBufferLength).toBe(1)
    const ev = (await o.getSnapshot()).eventTail.events // OBS-4：计数断言兑现标题承诺
    expect(ev).toHaveLength(1)
    expect(ev[0].summary).toBe('×100 change 首1789720000000 末1789720002970 去重100[f0.ts,f1.ts,f2.ts,f3.ts,f4.ts…+95]')
  })

  it('聚合不豁免缓冲上界：混入他源事件后仍受 2000 环形约束', () => {
    const o = new BlackboxOrchestrator(makeHost({}))
    for (let i = 0; i < 2100; i++) {
      o.appendEvent('U1 账本', 'x', `ev-${i}`, i)
      o.appendWatcherFrame('change', `f${i}.ts`, i) // 与他源交替 → 每次都开新行
    }
    expect(o.eventBufferLength).toBeLessThanOrEqual(2000)
  })
})

describe('orchestrator：事件缓冲与快照', () => {
  it('事件缓冲有界 2000（硬要求）：注入 2100 → 保留最新 2000，seq 连续单调', () => {
    const o = new BlackboxOrchestrator(makeHost({}))
    for (let i = 0; i < 2100; i++) o.appendEvent('U1 账本', 'x', `ev-${i}`, i)
    expect(o.eventBufferLength).toBe(2000)
  })

  it('sanitizeSummary：路径只留末段（#9 隐私口径）', () => {
    expect(sanitizeSummary('写入 d:\\eureka_agent\\modules\\模块10\\src\\collector\\x.ts 完成')).toBe('写入 x.ts 完成')
    expect(sanitizeSummary('read /home/user/project/src/main.ts ok')).toBe('read main.ts ok')
    expect(sanitizeSummary('无路径摘要')).toBe('无路径摘要')
  })

  it('面板收起 → 面板层 tick 返回 null（订阅归零，链层不饿死另行断言）', async () => {
    const o = new BlackboxOrchestrator(makeHost({}))
    expect(await o.runPanelTier()).toBeNull()
  })

  it('快照八必填字段齐备 + 模块矩阵 13 格落法表 + as-of 自证', async () => {
    const o = new BlackboxOrchestrator(
      makeHost({
        httpScript: {
          'GET http://127.0.0.1:8770/api/blackbox/units': OK(9, {
            units: [{ unitId: 'U0', lastActivityAtMs: 1_789_719_999_000 }],
            asOfMs: 1_789_720_000_000
          }),
          'GET http://127.0.0.1:8770/api/blackbox/pending': OK(8, {
            // 2026-09-21 形状对齐：真实桥接 = {data:{pending:[…]}}（清单数组；实测钉死）
            data: {
              pending: [
                { submissionId: 'sub-1', sessionId: '', status: 'awaiting_human', version: 1 },
                { submissionId: 'sub-2', sessionId: '', status: 'awaiting_human', version: 1 }
              ]
            }
          }),
          'GET http://127.0.0.1:8770/api/blackbox/ledger-tail?n=200': OK(8, {
            // 2026-09-21 形状对齐：真实桥接 = {data:{events:[{seq,event:{event_type,decision,…}}]}}
            data: {
              events: [{ seq: 9, timestamp: '2026-09-21T15:00:00Z', event: { event_type: 'permission_裁决', decision: 'human:approved' } }],
              seqCursor: 9,
              corruptLines: 0
            }
          })
        }
      })
    )
    await o.runChainTier()
    o.setPanelOpen(true)
    const r = await o.runPanelTier()
    expect(r).not.toBeNull()
    const s = r!.frame.snapshot
    // 八必填
    for (const k of ['meta', 'processBus', 'chainLine', 'sessionRing', 'moduleMatrix', 'governance', 'eventTail', 'selfState']) {
      expect(s).toHaveProperty(k)
    }
    expect(s.processBus).toHaveLength(6)
    expect(s.processBus.map((r2) => r2.member)).toEqual(['APP', 'KRL', 'BRG', 'RND', 'WCH', 'DEV'])
    expect(s.meta.schemaVersion).toBe('1.10.0')
    expect(s.selfState.blackboxOnline).toBe(true)
    // 模块矩阵 13 格（既有 11 + madoka 子部分 HSG / CUI）
    expect(s.moduleMatrix.cells).toHaveLength(13)
    const cell = (id: string) => s.moduleMatrix.cells.find((c) => c.unitId === id)!
    expect(cell('U0').state).toBe('ACTIVE') // 末次活动 1s 前 < T_idle
    expect(cell('U1').state).toBe('UNKNOWN') // not_instrumented 诚实呈现
    expect(cell('U4').state).toBe('UNKNOWN')
    expect(cell('U7').state).toBe('ABSENT')
    expect(cell('U7').enabledWhen).toBeTruthy()
    expect(cell('U5p').state).toBe('ABSENT')
    expect(cell('M8').state).toBe('UNKNOWN') // #23 登记：M8 活动真相面待补
    // madoka 子部分：默认 executor（ok 无 data）→ ACTIVE；HSG liveness 探针不冒充活动
    expect(cell('HSG').state).toBe('ACTIVE')
    expect(cell('HSG').lastActivityAtMs).toBeNull()
    expect(cell('CUI').state).toBe('ACTIVE')
    // 治理区
    expect(s.governance.pendingCount).toBe(2)
    expect(s.governance.lastEventSummary).toBe('permission_裁决 human:approved') // 2026-09-21 形状对齐：event_type + decision 投影路径已脱敏
    // 会话环：主会话 running（活跃 turn）+ 子会话 running（协调器七态）；1.1.0 三计数齐备
    expect(s.sessionRing.sessions).toHaveLength(2)
    expect(s.sessionRing.sessions[0]).toMatchObject({ kind: 'main', status: 'running' })
    expect(s.sessionRing.sessions[1]).toMatchObject({ kind: 'child', status: 'running', parentSessionId: 'ks-main-1' })
    expect(s.sessionRing.totalCount).toBe(2)
    expect(s.sessionRing.activeCount).toBe(2)
    expect(s.sessionRing.omittedCount).toBe(0)
    // eventTail
    expect(s.eventTail.channelAlive).toBe(true)
    expect(s.eventTail.events.length).toBeLessThanOrEqual(200)
    // 帧预算：常规快照远低于 48KB（20260921_模块10_帧预算哨兵值重设计 §一重定标）
    expect(r!.bytes).toBeLessThanOrEqual(FRAME_PAYLOAD_MAX_BYTES)
    expect(r!.overBudget).toBe(false)
    // 电平：S3 差分首轮补放账本行（seq9）→ 第二轮快照含新行推帧一次；第三轮语义稳定 → null
    expect(await o.runPanelTier()).not.toBeNull()
    expect(await o.runPanelTier()).toBeNull()
  })

  it('N2 不可达 → 仪表格 U0–U3/U6 落 UNKNOWN + reason（不省略不填默认值）', async () => {
    const o = new BlackboxOrchestrator(
      makeHost({
        httpScript: {
          'GET http://127.0.0.1:8770/api/blackbox/units': { ok: false, observation: 'tcp_timeout', latencyMs: null }
        }
      })
    )
    o.setPanelOpen(true)
    const r = await o.runPanelTier()
    const s = r!.frame.snapshot
    for (const id of ['U0', 'U1', 'U2', 'U3', 'U6']) {
      const c = s.moduleMatrix.cells.find((x) => x.unitId === id)!
      expect(c.state).toBe('UNKNOWN')
      expect(c.lastActivityAtMs).toBeNull()
      expect(c.reason).toBeTruthy()
    }
  })

  it('N4 不可达 → pendingCount null + reason（降级规则：不填默认值）', async () => {
    const o = new BlackboxOrchestrator(
      makeHost({
        httpScript: {
          'GET http://127.0.0.1:8770/api/blackbox/pending': { ok: false, observation: 'tcp_refused', latencyMs: null }
        }
      })
    )
    o.setPanelOpen(true)
    const r = await o.runPanelTier()
    const g = r!.frame.snapshot.governance
    expect(g.pendingCount).toBeNull()
    expect(g.reason).toBeTruthy()
  })

  // ---- madoka 子部分存活：HSG-HEALTH / CUI-PRODUCER → moduleMatrix cells（snapshot 1.10.0） ----
  // HSG = 模块13 锚点星轨 serve.py liveness（http，不冒充活动）；CUI = 崔判官 producer（internal，ageMs 推导活动时刻）。

  describe('moduleMatrix 子部分：HSG-HEALTH / CUI-PRODUCER', () => {
    const NOW = 1_789_720_000_000
    const cellOf = async (o: BlackboxOrchestrator, id: 'HSG' | 'CUI') => {
      o.setPanelOpen(true)
      const s = (await o.runPanelTier())!.frame.snapshot
      return s.moduleMatrix.cells.find((c) => c.unitId === id)!
    }

    it('HSG-HEALTH 正常 → HSG ACTIVE；liveness 探针 lastActivityAtMs=null（不把探活时刻冒充活动）', async () => {
      const o = new BlackboxOrchestrator(
        makeHost({
          now: () => NOW,
          httpScript: { 'GET http://127.0.0.1:8779/api/summary': OK(8, { ok: true, anchors: 3 }) }
        })
      )
      const hsg = await cellOf(o, 'HSG')
      expect(hsg.state).toBe('ACTIVE')
      expect(hsg.lastActivityAtMs).toBeNull()
    })

    it('CUI-PRODUCER 正常 → CUI ACTIVE 且 lastActivityAtMs = asOfMs − data.ageMs', async () => {
      const o = new BlackboxOrchestrator(
        makeHost({
          now: () => NOW,
          internalScript: {
            'CUI-PRODUCER': OK(0, { status: 'running', ageMs: 5000, watchdog: { state: 'alive' }, restartCount: 2 })
          }
        })
      )
      const cui = await cellOf(o, 'CUI')
      expect(cui.state).toBe('ACTIVE')
      expect(cui.lastActivityAtMs).toBe(NOW - 5000)
    })

    it('缺 probe 结果 → HSG/CUI 均 UNKNOWN / probe_not_run（getSnapshot 未采样）', async () => {
      const o = new BlackboxOrchestrator(makeHost({ now: () => NOW }))
      const s = await o.getSnapshot()
      const hsg = s.moduleMatrix.cells.find((c) => c.unitId === 'HSG')!
      const cui = s.moduleMatrix.cells.find((c) => c.unitId === 'CUI')!
      expect(hsg).toMatchObject({ state: 'UNKNOWN', lastActivityAtMs: null, reason: 'probe_not_run' })
      expect(cui).toMatchObject({ state: 'UNKNOWN', lastActivityAtMs: null, reason: 'probe_not_run' })
    })

    it('HSG refused → FAILED；CUI stale(field_missing) → UNKNOWN + 透传 reason', async () => {
      const o = new BlackboxOrchestrator(
        makeHost({
          now: () => NOW,
          httpScript: {
            'GET http://127.0.0.1:8779/api/summary': { ok: false, observation: 'tcp_refused', latencyMs: null }
          },
          internalScript: {
            'CUI-PRODUCER': { ok: false, observation: 'field_missing', latencyMs: null, reason: 'cui_status_stale' }
          }
        })
      )
      o.setPanelOpen(true)
      const s = (await o.runPanelTier())!.frame.snapshot
      const hsg = s.moduleMatrix.cells.find((c) => c.unitId === 'HSG')!
      const cui = s.moduleMatrix.cells.find((c) => c.unitId === 'CUI')!
      expect(hsg.state).toBe('FAILED')
      expect(hsg.lastActivityAtMs).toBeNull()
      expect(cui.state).toBe('UNKNOWN')
      expect(cui.lastActivityAtMs).toBeNull()
      expect(cui.reason).toBe('cui_status_stale')
    })
  })

  // ---- N4 待裁决 48h 新鲜窗口（2026-09-21 人类裁决方案A：消费侧过滤，症状③恒 12 根治） ----
  // makeHost 默认 nowMs 固定 → ISO fixture 相对该确定性基准动态生成，无时钟精度问题

  it('N4 明细混含新鲜与陈账 → pendingCount 只数 48h 窗内条数', async () => {
    const NOW = 1_789_720_000_000
    const iso = (offsetMs: number) => new Date(NOW + offsetMs).toISOString()
    const o = new BlackboxOrchestrator(
      makeHost({
        httpScript: {
          'GET http://127.0.0.1:8770/api/blackbox/pending': OK(8, {
            data: {
              pending: [
                { submissionId: 'sub-fresh', status: 'awaiting_human', updatedAt: iso(-3_600_000) }, // 1h 前 → 新鲜
                { submissionId: 'sub-stale-1', status: 'awaiting_human', updatedAt: iso(-72 * 3_600_000) }, // 72h 前 → 陈账
                { submissionId: 'sub-stale-2', status: 'awaiting_human', updatedAt: iso(-30 * 24 * 3_600_000) } // 30 天前 → 陈账
              ]
            }
          })
        }
      })
    )
    o.setPanelOpen(true)
    const r = await o.runPanelTier()
    expect(r!.frame.snapshot.governance.pendingCount).toBe(1)
  })

  it('N4 全部陈账 → pendingCount = 0（顶栏不再显示，陈账不催办）', async () => {
    const NOW = 1_789_720_000_000
    const iso = (offsetMs: number) => new Date(NOW + offsetMs).toISOString()
    const o = new BlackboxOrchestrator(
      makeHost({
        httpScript: {
          'GET http://127.0.0.1:8770/api/blackbox/pending': OK(8, {
            data: {
              pending: [
                { submissionId: 'sub-stale-1', status: 'awaiting_human', updatedAt: iso(-17 * 24 * 3_600_000) },
                { submissionId: 'sub-stale-2', status: 'awaiting_human', updatedAt: iso(-35 * 24 * 3_600_000) }
              ]
            }
          })
        }
      })
    )
    o.setPanelOpen(true)
    const r = await o.runPanelTier()
    const g = r!.frame.snapshot.governance
    expect(g.pendingCount).toBe(0)
    expect(g.reason).toBeUndefined() // 0 是真实观测值，不是降级 null
  })

  it('updatedAt 缺失/非法字符串 → 计入新鲜（诚实原则：不确定不静默吞）', async () => {
    const NOW = 1_789_720_000_000
    const iso = (offsetMs: number) => new Date(NOW + offsetMs).toISOString()
    const o = new BlackboxOrchestrator(
      makeHost({
        httpScript: {
          'GET http://127.0.0.1:8770/api/blackbox/pending': OK(8, {
            data: {
              pending: [
                { submissionId: 'sub-fresh', status: 'awaiting_human', updatedAt: iso(-1_000) }, // 新鲜
                { submissionId: 'sub-bad', status: 'awaiting_human', updatedAt: 'not-an-iso-date' }, // Date.parse → NaN → 计入
                { submissionId: 'sub-nodate', status: 'awaiting_human' }, // 字段缺失 → 计入
                { submissionId: 'sub-stale', status: 'awaiting_human', updatedAt: iso(-72 * 3_600_000) } // 唯一陈账
              ]
            }
          })
        }
      })
    )
    o.setPanelOpen(true)
    const r = await o.runPanelTier()
    expect(r!.frame.snapshot.governance.pendingCount).toBe(3)
  })

  it('满窗宽行帧 48KB 定标：200 行 × ~147B 宽行全量直出不裁剪（20260921_模块10_帧预算哨兵值重设计 §一）', async () => {
    // 定标锚（变更档 §一算式，2026-09-21 人类"空气开关"裁决）：
    //   正常负载结构性上界 ≈43.5KB = 200 行×176B 宽行上界（实测 max 147B×1.2）+ 会话环 3.9KB + 直方图 2KB + 固定区 2.5KB
    //   哨兵 49152B（48KB = 6×8192）= 上界 × 1.10 余量 → 满载通过、无界膨胀显著跳闸（overBudget 自证链路不变）
    // 构造：每行 summary 42 汉字（126B）+ 字段结构 ≈170B/行，贴实测 max 147B 宽行口径且 ≤176B 假设上界；
    // 满窗 200 行 eventTail + 会话环/直方图/固定区 → 帧体 ≈40KB：旧哨兵 8192 下必裁（红证据），
    // 48KB 下满载含余量通过——本用例即"空气开关换闸"语义的机械化钉死。
    const o = new BlackboxOrchestrator(makeHost({}))
    const wideSummary = '爆发期会话事件宽行摘要压测语料'.repeat(3) // 14 字 ×3 = 42 汉字 ≈126B
    for (let i = 0; i < 200; i++) o.appendEvent('U1', 'ev', wideSummary, i)
    expect(o.eventBufferLength).toBe(200) // 满窗（EVENT_BUFFER_VISIBLE_LINES=200）
    o.setPanelOpen(true)
    const r = await o.runPanelTier()
    expect(r).not.toBeNull()
    // 满窗全量直出：一行不裁（8KB 时代此值被裁到 ~25 行 = 爆发期漏行根因）
    expect(r!.frame.snapshot.eventTail.events.length).toBe(200)
    // 48KB 定标字面钉死（防常量未来再变时本用例默默漂移）
    expect(r!.bytes).toBeLessThanOrEqual(49152)
    expect(r!.overBudget).toBe(false)
  })

  it('单帧超预算 → 事件窗裁剪至合预算；裁不动则 overBudget 上报（不静默）', async () => {
    // 裁剪能力测试（非定标测试）：默认预算已重定标 48KB（20260921_模块10_帧预算哨兵值重设计 §一：
    // 200 宽行满窗 ≈40KB 属正常负载不再触发裁剪），注入小预算 8192 构造确定触发，断言语义不变
    const o = new BlackboxOrchestrator(makeHost({}), 8192)
    // 注入 200 条大摘要事件撑爆预算
    for (let i = 0; i < 200; i++) o.appendEvent('U1 账本', 'big', `S${'x'.repeat(200)}`, i)
    o.setPanelOpen(true)
    const r = await o.runPanelTier()
    expect(r).not.toBeNull()
    if (r!.overBudget) {
      expect(r!.bytes).toBeGreaterThan(8192) // 裁不动如实上报（相对注入预算）
    } else {
      expect(r!.bytes).toBeLessThanOrEqual(8192)
      expect(r!.frame.snapshot.eventTail.events.length).toBeLessThan(200) // 确实裁了
    }
  })

  it('二级裁剪（裁决③结构性保险）：事件窗裁空仍超 → 裁会话环尾部 + omittedCount 同步（「裁不动」卡死态不再可能）', async () => {
    // 构造超重帧：30 条会话（sessionId 极长）+ 事件窗本来为空 → 唯一可裁对象 = sessionRing
    // 二级裁剪能力测试：默认预算已重定标 48KB（20260921_模块10_帧预算哨兵值重设计 §一），
    // 30×~230B≈6.9KB 环帧在 48KB 下属正常不触发；注入 8192 旧哨兵量级使二级裁剪确定触发
    const longId = 'ks-' + 'z'.repeat(220)
    const o = new BlackboxOrchestrator(
      makeHost({
        now: () => NOW,
        sessions: ringHost(
          Array.from({ length: 30 }, (_, i) => ({ id: `${longId}-${i}`, updatedAtMs: NOW - (i + 1) * 600_000 })),
          []
        )
      }),
      8192
    )
    o.setPanelOpen(true)
    const r = await o.runPanelTier()
    expect(r).not.toBeNull()
    const ring = r!.frame.snapshot.sessionRing
    // 30 条 ×~230B ≈ 6.9KB 环 + 其余区 → 必触发二级裁剪（事件窗 n=0，相对注入预算 8192）
    // 钉死断言无条件执行（O-R2-2）：环必须已被裁过（<30），omitted 同步不变式恒成立
    expect(ring.sessions.length).toBeLessThan(30)
    if (r!.bytes > 8192) {
      // 仍超预算（环已裁尽）：overBudget 如实上报
      expect(r!.overBudget).toBe(true)
    }
    expect(ring.omittedCount).toBe((ring.totalCount ?? 30) - ring.sessions.length) // 同步不变式
    // 结构性保证：事件窗为空（唯一第一级对象缺位）时二级裁剪确实接管
    expect(r!.frame.snapshot.eventTail.events.length).toBe(0)
  })

  it('二级裁剪 O-R2-1 边界：单条会话（n=1）仍超预算 → 清空收束（不挂死）', async () => {
    // 默认预算已重定标 48KB（20260921_模块10_帧预算哨兵值重设计 §一）→ 注入 8192 构造超限
    const o = new BlackboxOrchestrator(
      makeHost({
        now: () => NOW,
        sessions: ringHost([{ id: 'ks-' + 'y'.repeat(9_000), updatedAtMs: NOW - 60_000 }], [])
      }),
      8192
    )
    o.setPanelOpen(true)
    // 单条 9KB sessionId 必超注入预算 8192；n=1 砍半不变长 → 清空分支必须接管，否则 while 挂死（本用例即超时转红）
    const r = await o.runPanelTier()
    expect(r).not.toBeNull()
    expect(r!.frame.snapshot.sessionRing.sessions).toHaveLength(0)
    expect(r!.frame.snapshot.sessionRing.omittedCount).toBe(1)
    // 环清空后其余区 ~2.4KB → 帧合预算、哨兵归零（清空收束成功；「环清空仍超」仅在其余区膨胀场景）
    expect(r!.overBudget).toBe(false)
    expect(r!.bytes).toBeLessThanOrEqual(8192)
  })

  it('getSnapshot 不经电平闸门（invoke 按需，面板收起也可取）', async () => {
    const o = new BlackboxOrchestrator(makeHost({}))
    const s1 = await o.getSnapshot()
    const s2 = await o.getSnapshot()
    expect(s1.meta.schemaVersion).toBe('1.10.0')
    expect(s2).toBeTruthy()
  })

  // -------------------------------------------------- 会话环 1.1.0 活跃分层有界
  const NOW = 1_789_720_000_000
  const ringHost = (
    mains: Array<{ id: string; updatedAtMs: number | null; active?: boolean }>,
    children: Array<{ id: string; parent: string; updatedAtMs: number | null; state: 'idle' | 'opening' | 'running' | 'stopping' | 'succeeded' | 'failed' | 'unknown' }>
  ): SessionRingSource => ({
    async listSessions() {
      return [
        ...mains.map((m) => ({ agentSessionId: m.id, parentSessionId: null, updatedAtMs: m.updatedAtMs })),
        ...children.map((c) => ({ agentSessionId: c.id, parentSessionId: c.parent, updatedAtMs: c.updatedAtMs }))
      ]
    },
    listActiveKernelSessionIds: () => mains.filter((m) => m.active).map((m) => m.id),
    childStatus: (id) => children.find((c) => c.id === id)?.state ?? 'unknown'
  })

  it('会话环分层：A 在跑（主会话核映射 + 子会话非终态）优先入窗，计数按全量', async () => {
    const o = new BlackboxOrchestrator(
      makeHost({
        now: () => NOW,
        sessions: ringHost(
          [
            { id: 'm-active', updatedAtMs: NOW - 60_000, active: true },
            { id: 'm-warm', updatedAtMs: NOW - 120_000 }, // 2min 前 → B 余温
            { id: 'm-cold', updatedAtMs: NOW - 3_600_000 } // 1h 前 → C 沉睡
          ],
          [{ id: 'c-run', parent: 'm-cold', updatedAtMs: NOW - 3_600_000, state: 'running' }] // A 层子会话
        )
      })
    )
    o.setPanelOpen(true)
    const r = await o.runPanelTier()
    const ring = r!.frame.snapshot.sessionRing
    const ids = ring.sessions.map((s) => s.sessionId)
    // A 层两条在前（层内 recency 倒序：m-active 60s 前 > c-run 1h 前），再 B，再 C
    expect(ids).toEqual(['m-active', 'c-run', 'm-warm', 'm-cold'])
    expect(ring.totalCount).toBe(4)
    expect(ring.activeCount).toBe(2)
    expect(ring.omittedCount).toBe(0)
  })

  it('会话环有界：176 条（复现实机根因量级）→ 窗 30 + omittedCount=146，帧仍合预算', async () => {
    const o = new BlackboxOrchestrator(
      makeHost({
        now: () => NOW,
        sessions: ringHost(
          Array.from({ length: 176 }, (_, i) => ({ id: `m-${String(i).padStart(3, '0')}`, updatedAtMs: NOW - (i + 1) * 600_000 })),
          []
        )
      })
    )
    o.setPanelOpen(true)
    const r = await o.runPanelTier()
    const ring = r!.frame.snapshot.sessionRing
    expect(ring.sessions.length).toBeLessThanOrEqual(30)
    expect(ring.totalCount).toBe(176)
    expect(ring.activeCount).toBe(0)
    expect(ring.omittedCount).toBe(176 - ring.sessions.length)
    // 全部 idle 主会话超 5min → 全 C 层，窗内取最近 30 条（recency 倒序 = m-000 最先）
    expect(ring.sessions[0].sessionId).toBe('m-000')
    // 关键断言：176 条量级下帧不超预算（根因修复的机械化钉死）
    expect(r!.overBudget).toBe(false)
    expect(r!.bytes).toBeLessThanOrEqual(FRAME_PAYLOAD_MAX_BYTES)
  })

  it('会话环 A 层上界 64：70 条在跑 → 窗内全 A，activeCount=70 按全量，omitted 计入溢出', async () => {
    const o = new BlackboxOrchestrator(
      makeHost({
        now: () => NOW,
        sessions: ringHost(
          Array.from({ length: 70 }, (_, i) => ({ id: `a-${i}`, updatedAtMs: NOW - i * 1000, active: true })),
          []
        )
      })
    )
    o.setPanelOpen(true)
    const r = await o.runPanelTier()
    const ring = r!.frame.snapshot.sessionRing
    expect(ring.sessions.length).toBe(30) // 总窗 30（A 上界 64 > 30，窗先满）
    expect(ring.activeCount).toBe(70) // 「N 运行」按全量，不被窗口截断
    expect(ring.omittedCount).toBe(70 - 30)
    expect(ring.sessions.every((s) => s.status === 'running')).toBe(true)
  })
})

describe('canonical 词汇对齐（2026-12-15 U1b）：观测域原值 + 映射，不判死/不写终态', () => {
  const NOW2 = 1_789_720_000_000
  const statusHost = (childStatus: SessionStatus): SessionRingSource => ({
    async listSessions() {
      return [
        { agentSessionId: 'main-1', parentSessionId: null, updatedAtMs: NOW2 - 60_000 },
        { agentSessionId: 'child-1', parentSessionId: 'main-1', updatedAtMs: NOW2 - 30_000 }
      ]
    },
    listActiveKernelSessionIds: () => [],
    childStatus: (id) => (id === 'child-1' ? childStatus : 'unknown')
  })

  it('cancelled 原值透传且 canonical 映射 interrupted(resumable=false)；不计入 activeCount', async () => {
    const o = new BlackboxOrchestrator(makeHost({ now: () => NOW2, sessions: statusHost('cancelled') }))
    o.setPanelOpen(true)
    const r = await o.runPanelTier()
    const ring = r!.frame.snapshot.sessionRing
    const child = ring.sessions.find((s) => s.sessionId === 'child-1')!
    expect(child.status).toBe('cancelled')
    expect(child.status).not.toBe('failed')
    expect(ring.activeCount).toBe(0)
    expect(mapSessionStatusToCanonicalAxes(child.status)).toEqual({
      lifecycle: 'interrupted',
      terminalResumable: false,
      observationOnly: true
    })
  })

  it('unknown 原值透传且映射 lifecycle=null（观测未知非死亡/非终态）', async () => {
    const o = new BlackboxOrchestrator(makeHost({ now: () => NOW2, sessions: statusHost('unknown') }))
    o.setPanelOpen(true)
    const r = await o.runPanelTier()
    const ring = r!.frame.snapshot.sessionRing
    const child = ring.sessions.find((s) => s.sessionId === 'child-1')!
    expect(child.status).toBe('unknown')
    expect(child.status).not.toBe('failed')
    expect(ring.activeCount).toBe(0)
    expect(mapSessionStatusToCanonicalAxes(child.status).lifecycle).toBeNull()
  })
})
