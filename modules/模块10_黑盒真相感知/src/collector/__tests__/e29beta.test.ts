/**
 * E29-β 红先证测试（blackbox 导出补面 P1+P2，I8 红先证纪律）。
 *
 * 设计真相源 = .trae/documents/20260929_模块10_blackbox导出覆盖度荟萃与补面设计.md §2.3 P1/P2。
 * 本文件先于实现落地（TDD 红→绿）：
 * - P1-A：回合作用域 turnTrace——prompt.admitted 与 prompted 必须可分（原 milestoneSummary 折叠）。
 * - P1-B：eventTail 丢弃语义四字段 firstSeq/droppedCount/suppressedCount/aggregatedCount；
 *         SUPPRESSED_TYPES 产聚合计数行（不再完全消失）。
 * - 反事实子断言：证明判据非恒真（admitted 与 prompted 摘要必须不等）。
 */
import { describe, expect, it } from 'vitest'

import { milestoneSummary } from '../../shared/eventPolicy'
import { BlackboxOrchestrator, sanitizeSummary } from '../orchestrator'
import type { BlackboxHost } from '../types'

const T0 = 1_789_730_000_000

function makeHost(): BlackboxHost {
  return {
    executors: {
      async http() {
        return { ok: true, latencyMs: 1 }
      },
      async tcp() {
        return { ok: true, latencyMs: 1 }
      },
      async internal() {
        return { ok: true, latencyMs: 1 }
      }
    },
    enabledContext: () => ({ mode: 'dev', watcherHostEnabled: true, implemented: true }),
    nowMs: () => T0,
    uptimeMs: () => 1_000,
    distMd5: () => ({ blackbox: null, idePanel: null }),
    runtimeParams: (source: string) => (source === 'runtime.bridgeActualBase' ? 'http://127.0.0.1:8770' : null),
    channelAlive: () => true,
    sessions: {
      async listSessions() {
        return []
      },
      listActiveKernelSessionIds: () => [],
      childStatus: () => 'unknown'
    },
    governance: { lockRoot: () => null }
  } as BlackboxHost
}

describe('E29-β P1-A：回合作用域 turnTrace（admitted 与 prompted 可分）', () => {
  it('红①：回合环累积——admitted/prompted/firstTool/step/ended 逐项归位', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    o.appendKernelEvent({ type: 'session.next.prompt.admitted', atMs: T0, sessionId: 'ses_a' })
    o.appendKernelEvent({ type: 'session.next.prompted', atMs: T0 + 1200, sessionId: 'ses_a' })
    o.appendKernelEvent({ type: 'session.next.step.started', atMs: T0 + 1300, sessionId: 'ses_a' })
    o.appendKernelEvent({ type: 'session.next.tool.called', atMs: T0 + 2000, sessionId: 'ses_a', callId: 'c1', toolName: 'bash' })
    o.appendKernelEvent({ type: 'session.next.step.ended', atMs: T0 + 5000, sessionId: 'ses_a', finish: 'stop' })
    const s = await o.getSnapshot()
    expect(s.turnTrace).toBeDefined() // 旧实现：undefined → 红
    const t = s.turnTrace!.turns[s.turnTrace!.turns.length - 1]
    expect(t.turnId).toContain('ses_a#')
    expect(t.promptAdmittedAtMs).toBe(T0)
    expect(t.promptModelVisibleAtMs).toBe(T0 + 1200)
    expect(t.firstToolAtMs).toBe(T0 + 2000)
    expect(t.stepCount).toBe(1)
    expect(t.endedAtMs).toBe(T0 + 5000)
    expect(t.endReason).toBe('stop')
  })

  it('红②：内核收到但未送模型 → admitted 有值而 prompted 为 null（可分铁证）', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    o.appendKernelEvent({ type: 'session.next.prompt.admitted', atMs: T0, sessionId: 'ses_b' })
    const s = await o.getSnapshot()
    const t = s.turnTrace!.turns[0]
    expect(t.promptAdmittedAtMs).toBe(T0)
    expect(t.promptModelVisibleAtMs ?? null).toBeNull()
  })

  it('红③（反事实）：admitted 与 prompted 摘要不再折叠为同一串', () => {
    const a = milestoneSummary({ type: 'session.next.prompt.admitted', atMs: 0, sessionId: 'ses_x' })
    const p = milestoneSummary({ type: 'session.next.prompted', atMs: 0, sessionId: 'ses_x' })
    expect(a).not.toBe(p) // 旧实现：两者同串「收到提示」→ 本断言失败（红）
    expect(a).toContain('内核收到')
    expect(p).toContain('送模型')
  })

  it('环容量上限 32（超出淘汰最旧）', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    for (let i = 0; i < 40; i += 1) o.appendKernelEvent({ type: 'session.next.prompt.admitted', atMs: T0 + i, sessionId: `ses_${i}` })
    const s = await o.getSnapshot()
    expect(s.turnTrace!.turns.length).toBe(32)
    expect(s.turnTrace!.turns[0].turnId).toContain('ses_8#') // 前 8 个被淘汰
  })
})

describe('E29-β P1-B：eventTail 丢弃语义四字段', () => {
  it('红④：suppressedCount / aggregatedCount / droppedCount / firstSeq 四字段齐备', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    o.appendKernelEvent({ type: 'server.heartbeat', atMs: T0 })
    o.appendKernelEvent({ type: 'session.next.text.delta', atMs: T0 + 10, sessionId: 'ses_a' })
    o.appendKernelEvent({ type: 'session.next.text.delta', atMs: T0 + 20, sessionId: 'ses_a' })
    const s = await o.getSnapshot()
    expect(s.eventTail.suppressedCount).toBe(1) // 旧实现：undefined → 红
    expect(s.eventTail.aggregatedCount).toBe(2)
    expect(s.eventTail.droppedCount).toBe(0)
    expect(s.eventTail.firstSeq).toBe(s.eventTail.events[0].seq)
  })

  it('红⑤：droppedCount 随内存环驱逐增长（seq 洞可解释，不静默）', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    for (let i = 0; i < 2100; i += 1) o.appendEvent('U1 账本', 'x', `e${i}`, T0 + i)
    const s = await o.getSnapshot()
    expect(s.eventTail.droppedCount).toBe(100) // 2100 − 2000
    expect(s.eventTail.events.length).toBe(200) // 可见窗
  })

  it('红⑥：SUPPRESSED_TYPES 产聚合计数行（不再完全消失）', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    o.appendKernelEvent({ type: 'server.heartbeat', atMs: T0 })
    o.appendKernelEvent({ type: 'session.updated', atMs: T0 + 100 })
    const s = await o.getSnapshot()
    const sup = s.eventTail.events.filter((e) => e.type === 'suppressed')
    expect(sup).toHaveLength(1) // 旧实现：0 行 → 红
    expect(sup[0].summary).toContain('抑制 ×2')
    expect(s.eventTail.suppressedCount).toBe(2)
  })
})

describe('E29-β P2-B/G9：sanitizeSummary 正斜杠盘符路径修正', () => {
  it('红⑦：d:/eureka_agent/public → public（旧实现漏判正斜杠盘符 → d:public）', () => {
    expect(sanitizeSummary('d:/eureka_agent/public')).toBe('public')
  })
})

/**
 * T9-N6c：V1 等价信号派生（legacy /event 管道无 session.next.prompt.*）。
 * 根因见 orchestrator.trackTurn 派生段注释与 kernel_v2_probe.json（三端点实测无 session.next.*）。
 * 红先证：实现前 turnTrace 恒空 → 本组①必然红。
 */
describe('T9-N6c：V1 等价信号派生（legacy 管道）', () => {
  it('红⑧（先红）：message.updated(role=user) + session.status(busy) → 回合非空且 admitted/prompted 可分', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    o.appendKernelEvent({ type: 'message.updated', atMs: T0, sessionId: 'ses_v1', role: 'user', messageId: 'msg_u1' })
    o.appendKernelEvent({ type: 'session.status', atMs: T0 + 800, sessionId: 'ses_v1', status: 'busy' })
    o.appendKernelEvent({ type: 'session.next.step.started', atMs: T0 + 900, sessionId: 'ses_v1' })
    o.appendKernelEvent({ type: 'session.next.step.ended', atMs: T0 + 5000, sessionId: 'ses_v1', finish: 'stop' })
    const s = await o.getSnapshot()
    expect(s.turnTrace!.turns.length).toBeGreaterThan(0) // 旧实现：0 → 红
    const t = s.turnTrace!.turns[s.turnTrace!.turns.length - 1]
    expect(t.promptAdmittedAtMs).toBe(T0)
    expect(t.promptModelVisibleAtMs).toBe(T0 + 800)
    expect(t.stepCount).toBe(1)
    expect(t.endedAtMs).toBe(T0 + 5000)
  })

  it('红⑨（反事实）：message.updated(role=assistant) 不新开回合', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    o.appendKernelEvent({ type: 'message.updated', atMs: T0, sessionId: 'ses_v2', role: 'assistant', messageId: 'msg_a1' })
    const s = await o.getSnapshot()
    expect(s.turnTrace!.turns.length).toBe(0)
  })

  it('红⑩（去重）：同 messageId 的重复 message.updated 只开一个回合', async () => {
    const o = new BlackboxOrchestrator(makeHost())
    o.appendKernelEvent({ type: 'message.updated', atMs: T0, sessionId: 'ses_v3', role: 'user', messageId: 'msg_dup' })
    o.appendKernelEvent({ type: 'message.updated', atMs: T0 + 50, sessionId: 'ses_v3', role: 'user', messageId: 'msg_dup' })
    const s = await o.getSnapshot()
    expect(s.turnTrace!.turns.length).toBe(1)
  })
})
