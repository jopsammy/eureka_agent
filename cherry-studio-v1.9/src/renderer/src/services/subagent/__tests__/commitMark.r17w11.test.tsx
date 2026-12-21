/**
 * R17-A3 W11（2026-11-20）：终态 commit 只读 mark（applied_at / committed_at / commit_seq）。
 *
 * 契约（K29）：有值或 `null + reason`；mark 单调且 `applied ≤ committed`；无业务副作用
 *（渲染/通知计数一致，不 setState / 不 notify / 不落持久化 / 不进业务字段）。
 *
 * 纪律：只读插桩默认 OFF；测试显式开启 `__eureka_f02_instrument`。
 * 变更档：.trae/documents/20261120_模块0_R17A3终态commit只读标记.md
 */
import { act, cleanup, render } from '@testing-library/react'
import { useLayoutEffect } from 'react'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { useClusterTerminalFacts } from '../../../pages/agents/hooks/useClusterTerminalFacts'
import {
  __resetR17CommitMarksForTests,
  f02CommitMarkApplied,
  f02CommitMarkCommitted,
  f02CommitMarkCommittedForFacts,
  f02CommitMarkNotified,
  f02CommitMarkOf,
  f02ReadCommitMarks
} from '../f02Probe'
import {
  clearTerminalFacts,
  rememberTerminalFact,
  subscribeTerminalFacts,
  terminalFactOf
} from '../terminalFacts'

const ENDED_AT = '2026-11-20T00:00:10.000Z'
const g = globalThis as unknown as Record<string, unknown>

const clearAll = (): void => {
  clearTerminalFacts()
  __resetR17CommitMarksForTests()
  try {
    window.localStorage.clear()
  } catch {
    /* storage unavailable */
  }
}

beforeEach(() => {
  g.__eureka_f02_instrument = true
  // 生产默认 = 旧 per-hook 路径（shared store OFF）。
  delete g.__eureka_facts_store_shared
  delete g.__eureka_terminal_facts_flush_sync
  clearAll()
})

afterEach(() => {
  cleanup()
  delete g.__eureka_f02_instrument
  delete g.__eureka_facts_store_shared
  delete g.__eureka_terminal_facts_flush_sync
  clearAll()
})

describe('R17-W11 mark store（纯函数）', () => {
  it('W11-MONO applied ≤ committed、committed_seq == applied_seq、commit_seq 单调', () => {
    f02CommitMarkApplied('c1')
    const applied = f02CommitMarkOf('c1')
    expect(applied, 'applied mark 必须存在').not.toBeNull()
    expect(applied!.committed_at, '未提交前 committed 必须为 null').toBeNull()

    f02CommitMarkCommitted('c1')
    const m1 = f02CommitMarkOf('c1')!
    expect(m1.committed_at).not.toBeNull()
    expect(m1.committed_seq).toBe(m1.applied_seq)
    expect(m1.commit_seq).toBe(1)
    expect(m1.committed_at!).toBeGreaterThanOrEqual(m1.applied_at)

    // 同一 applied_seq 重复提交 = no-op（不重复计数）
    f02CommitMarkCommitted('c1')
    expect(f02CommitMarkOf('c1')!.commit_seq).toBe(1)

    // 新一次 applied ⇒ 需要新一次 commit，commit_seq 递增
    f02CommitMarkApplied('c1')
    expect(f02CommitMarkOf('c1')!.committed_at, '新 applied 后 committed 必须重置为 null').toBeNull()
    f02CommitMarkCommitted('c1')
    const m2 = f02CommitMarkOf('c1')!
    expect(m2.commit_seq).toBe(2)
    expect(m2.committed_at!).toBeGreaterThanOrEqual(m2.applied_at)
  })

  it('W11-NOTIFY notified_at 只在 applied 后记首次', () => {
    f02CommitMarkApplied('c2')
    f02CommitMarkNotified('c2')
    const first = f02CommitMarkOf('c2')!.notified_at
    expect(first).not.toBeNull()
    f02CommitMarkNotified('c2')
    expect(f02CommitMarkOf('c2')!.notified_at).toBe(first)
  })

  it('W11-COMMITTED-FACTS 只提交有 pending applied 的 id', () => {
    f02CommitMarkApplied('pending')
    f02CommitMarkApplied('done')
    f02CommitMarkCommitted('done')
    f02CommitMarkCommittedForFacts({ pending: {}, done: {}, unknown: {} })
    expect(f02CommitMarkOf('pending')!.committed_seq).toBe(
      f02CommitMarkOf('pending')!.applied_seq
    )
    expect(f02CommitMarkOf('done')!.commit_seq).toBe(1)
    expect(f02CommitMarkOf('unknown'), '无 applied 的 id 不得凭空提交').toBeNull()
  })

  it('W11-BOUNDED 环形上界 ≤64（淘汰最旧）', () => {
    for (let i = 0; i < 70; i += 1) f02CommitMarkApplied(`s${i}`)
    const store = f02ReadCommitMarks()!
    expect(store.order.length).toBe(64)
    // 70 次 applied，保留最近 64 ⇒ s0..s5 淘汰，s6..s69 保留。
    expect(store.byId.s0).toBeUndefined()
    expect(store.byId.s5).toBeUndefined()
    expect(store.byId.s6).toBeDefined()
    expect(store.byId.s69).toBeDefined()
  })

  it('W11-OFF instrument 关闭 ⇒ 无 mark store（null）', () => {
    delete g.__eureka_f02_instrument
    f02CommitMarkApplied('x')
    expect(f02ReadCommitMarks()).toBeNull()
    expect(f02CommitMarkOf('x')).toBeNull()
  })
})

describe('R17-W11 生产接线（terminalFacts 写事实 ⇒ applied）', () => {
  it('W11-WIRING rememberTerminalFact 实际写入后记录 applied', () => {
    const stored = rememberTerminalFact('w1', {
      state: 'cancelled',
      endedAt: ENDED_AT,
      reasonCode: 'human_withdrawal',
      note: null,
      frameId: null,
      actor: null,
      scope: null,
      runStartedAt: null,
      runId: null
    })
    expect(stored).toBeDefined()
    const mark = f02CommitMarkOf('w1')
    expect(mark, '事实写入 store 必须记录 applied').not.toBeNull()
    expect(mark!.applied_at).toBeGreaterThan(0)
    // 业务事实本身不被污染
    expect(terminalFactOf('w1')?.state).toBe('cancelled')
    expect(Object.keys(terminalFactOf('w1') ?? {})).not.toContain('applied_at')
  })
})

describe('R17-W11 零副作用（渲染/通知计数一致）', () => {
  let renderCount = 0

  const Probe = ({ root }: { root: string }) => {
    renderCount += 1
    const facts = useClusterTerminalFacts(root)
    useLayoutEffect(() => {
      f02CommitMarkCommittedForFacts(facts)
    }, [facts])
    return null
  }

  const runOnce = async (root: string, child: string): Promise<{ renders: number; notifies: number }> => {
    renderCount = 0
    const notify = { n: 0 }
    const unsubscribe = subscribeTerminalFacts(() => {
      notify.n += 1
    })
    const view = render(<Probe root={root} />)
    await act(async () => {
      await Promise.resolve()
    })
    await act(async () => {
      window.dispatchEvent(
        new CustomEvent('eureka:cluster-terminal', {
          detail: { id: child, state: 'cancelled', endedAt: ENDED_AT, reasonCode: 'human_withdrawal' }
        })
      )
    })
    await act(async () => {
      await Promise.resolve()
    })
    const result = { renders: renderCount, notifies: notify.n }
    view.unmount()
    unsubscribe()
    return result
  }

  it('W11-ZERO-SIDE-EFFECT 同交互下渲染/通知次数与改前（instrument OFF）一致', async () => {
    delete g.__eureka_f02_instrument
    const off = await runOnce('root-off', 'child-off')
    expect(f02ReadCommitMarks(), 'OFF 时不得产生 mark').toBeNull()

    clearAll()
    g.__eureka_f02_instrument = true
    const on = await runOnce('root-on', 'child-on')

    expect(on.renders, 'mark 不得引入额外渲染').toBe(off.renders)
    expect(on.notifies, 'mark 不得触发额外通知').toBe(off.notifies)

    const mark = f02CommitMarkOf('child-on')
    expect(mark, 'ON 时 committed 必须由 React 提交后落地').not.toBeNull()
    expect(mark!.committed_at).not.toBeNull()
    expect(mark!.committed_at!).toBeGreaterThanOrEqual(mark!.applied_at)
    expect(mark!.commit_seq).toBeGreaterThanOrEqual(1)

    // mark 不得进入持久化/业务字段
    const stored = JSON.parse(window.localStorage.getItem('eureka:cluster-terminal-facts:root-on') ?? '{}')
    const storedFact = stored['child-on'] ?? {}
    for (const bad of ['applied_at', 'committed_at', 'commit_seq', 'commit_mark']) {
      expect(Object.keys(storedFact), `持久化事实不得含 ${bad}`).not.toContain(bad)
    }
  })
})
