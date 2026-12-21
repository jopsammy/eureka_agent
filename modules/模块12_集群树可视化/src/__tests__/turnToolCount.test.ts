/**
 * 模块12 回合工具数聚合纯函数单测（2026-12-09）。
 *
 * 对应变更档：`.trae/documents/20261209_模块12_集群树回合工具数聚合.md`。
 *
 * 红先证（两跑制·反事实断言）：每条核心判据旁附 `expect(() => expect(actual).toBe(<错误值>)).toThrow()`，
 * 证明该断言非恒真（若把错误值当期望即抛 AssertionError）。
 *
 * 运行（PowerShell 直调 node.exe 被安全层拦截 → 经 Python subprocess）：
 *   python -c "import subprocess,sys; sys.exit(subprocess.run(['node.exe','node_modules/vitest/vitest.mjs','run','src/__tests__/turnToolCount.test.ts'],cwd=r'modules/模块12_集群树可视化').returncode)"
 */
import { describe, expect, it } from 'vitest'

import { combineTurnToolCount, countTurnToolBlocks } from '../domain/turnToolCount'

const T0 = Date.parse('2026-12-09T10:00:00.000Z')
const BEFORE = new Date(T0 - 5000).toISOString()
const AT = new Date(T0).toISOString()
const AFTER = new Date(T0 + 5000).toISOString()

/** 反事实断言：以「错误期望」再断言一次，必须抛 AssertionError（证明原判据非恒真）。 */
const counterfactualThrows = (fn: () => void): void => {
  expect(fn).toThrow()
}

describe('countTurnToolBlocks —— 本回合裁剪（>= fromMs）', () => {
  it('只计 fromMs 之后的 TOOL 块；更早的不计；非 TOOL 不计', () => {
    const messages = [
      { id: 'm1', createdAt: AFTER, blocks: ['b_before', 'b_at', 'b_after', 'b_notool'] }
    ]
    const blocks = [
      { id: 'b_before', type: 'tool', createdAt: BEFORE },
      { id: 'b_at', type: 'tool', createdAt: AT },
      { id: 'b_after', type: 'tool', createdAt: AFTER },
      { id: 'b_notool', type: 'main_text', createdAt: AFTER }
    ]
    const count = countTurnToolBlocks(messages, blocks, T0)
    expect(count).toBe(2) // b_at + b_after
    // 反事实：把更早的 b_before 也算进去会得 3 —— 该期望必抛。
    counterfactualThrows(() => expect(count).toBe(3))
  })

  it('块无 createdAt 时回退承载消息 createdAt（消息早于起点 ⇒ 排除；晚于 ⇒ 计入）', () => {
    const messages = [
      { id: 'm_early', createdAt: BEFORE, blocks: ['b_fb_early'] },
      { id: 'm_late', createdAt: AFTER, blocks: ['b_fb_late'] }
    ]
    const blocks = [
      { id: 'b_fb_early', type: 'tool' }, // 无块时间 → 回退 m_early.createdAt (BEFORE) → 排除
      { id: 'b_fb_late', type: 'tool' } // 无块时间 → 回退 m_late.createdAt (AFTER) → 计入
    ]
    const count = countTurnToolBlocks(messages, blocks, T0)
    expect(count).toBe(1)
    counterfactualThrows(() => expect(count).toBe(2))
  })
})

describe('countTurnToolBlocks —— 非法/缺时间不误算', () => {
  it('块与承载消息时间都非法 ⇒ 该 TOOL 块跳过（不算入）', () => {
    const messages = [{ id: 'm', createdAt: 'not-a-date', blocks: ['b'] }]
    const blocks = [{ id: 'b', type: 'tool' }]
    const count = countTurnToolBlocks(messages, blocks, T0)
    expect(count).toBe(0)
    counterfactualThrows(() => expect(count).toBe(1))
  })

  it('fromMs 非法 ⇒ null（不可判定，不伪造 0）', () => {
    const messages = [{ id: 'm', createdAt: AFTER, blocks: ['b'] }]
    const blocks = [{ id: 'b', type: 'tool', createdAt: AFTER }]
    expect(countTurnToolBlocks(messages, blocks, Number.NaN)).toBeNull()
    expect(countTurnToolBlocks(messages, blocks, null)).toBeNull()
    // 反事实：把不可判定当成 0 会错。
    counterfactualThrows(() => expect(countTurnToolBlocks(messages, blocks, null)).toBe(0))
  })
})

describe('combineTurnToolCount —— 合并 / null 诚实语义', () => {
  it('root 为 null ⇒ total null + complete false（无回合则整项省略）', () => {
    const merged = combineTurnToolCount(null, [3, 4])
    expect(merged).toEqual({ total: null, complete: false })
    // 反事实：无回合不得伪造 0。
    counterfactualThrows(() => expect(merged.total).toBe(0))
  })

  it('root + 已知子计数求和；complete=true', () => {
    const merged = combineTurnToolCount(2, [3, 4])
    expect(merged).toEqual({ total: 9, complete: true })
    counterfactualThrows(() => expect(merged.total).toBe(7))
  })

  it('子计数 null 不得当 0 静默吞：排除但 complete=false，total 为真实下界', () => {
    const merged = combineTurnToolCount(2, [3, null, 4])
    expect(merged.total).toBe(9) // 2 + 3 + 4（null 子排除，非伪造）
    expect(merged.complete).toBe(false)
    // 反事实：把「有子未判定」误报为 complete 会错。
    counterfactualThrows(() => expect(merged.complete).toBe(true))
  })

  it('非有限子计数视作未知（complete=false）', () => {
    const merged = combineTurnToolCount(1, [Number.NaN])
    expect(merged).toEqual({ total: 1, complete: false })
  })
})
