/**
 * F02-R10 WP2 · 跳过已确认终态节点的 subtree 重探（通道 A 纯判据）。
 *
 * 判据唯一源 = `shouldProbeSubtreeNode`（`hooks/subtreeProbeSkip.ts`）；本文件只钉判据，
 * 不渲染组件、不起 dev、不碰网络。走 renderer（jsdom）project。
 *
 * 覆盖：
 * - 终态节点跳过（有效终态事实 + 无新 run 证据）
 * - 根恒探测（即使根自身有终态事实）
 * - 当前回合复用（reuseIntervals 存在）⇒ 不跳过
 * - 新 run 块（block.createdAt / child.created_at 严格晚于 endedAt）⇒ 不跳过
 * - 非终态节点 / 开关 OFF ⇒ 探测（逐字旧行为）
 * - fail-open：endedAt 不可解析 ⇒ 探测（不假停）
 *
 * T0 红先证：`WP2_R10_RED_FIRST=1` ⇒ 反事实断言（期望终态节点被探测）必须 AssertionError。
 */
import { describe, expect, it } from 'vitest'

import { shouldProbeSubtreeNode } from '@renderer/pages/agents/hooks/subtreeProbeSkip'

const RED_FIRST = process.env.WP2_R10_RED_FIRST === '1'

const ROOT = 'root-session'
const CHILD = 'child-a'
const OTHER = 'child-b'
const ENDED_AT = '2026-11-10T10:00:00.000Z'

const terminal = (id: string) => ({ [id]: { endedAt: ENDED_AT } })
const childEntry = (id: string, createdAt?: string) => ({
  childSessionId: id,
  child: { created_at: createdAt ?? null },
  block: createdAt ? { createdAt } : null
})

const probe = (over: Partial<Parameters<typeof shouldProbeSubtreeNode>[0]> = {}) =>
  shouldProbeSubtreeNode({
    id: CHILD,
    rootSessionId: ROOT,
    terminalFacts: {},
    reuseIntervals: {},
    entries: [],
    enabled: true,
    ...over
  })

describe('R10 WP2 · 终态节点跳过重探', () => {
  it('已确认终态 + 无新 run 证据 ⇒ 跳过（false）', () => {
    expect(probe({ terminalFacts: terminal(CHILD) })).toBe(false)
  })

  it('T0 红先证：判据非恒真（RED=反事实期望探测 ⇒ AssertionError）', () => {
    // 器械自检：该输入确实是「终态且无新证据」样本（两模式都成立）。
    const facts = terminal(CHILD)
    expect(facts[CHILD].endedAt).toBe(ENDED_AT)
    expect(Object.keys(facts)).toEqual([CHILD])
    // RED 模式 = 反事实断言（期望终态节点被探测 ⇒ 实际 false ⇒ AssertionError）。
    expect(probe({ terminalFacts: facts })).toBe(RED_FIRST ? true : false)
  })

  it('根节点恒探测（即使根自身有终态事实）', () => {
    expect(
      probe({ id: ROOT, rootSessionId: ROOT, terminalFacts: terminal(ROOT) })
    ).toBe(true)
  })

  it('无终态事实 ⇒ 探测', () => {
    expect(probe({ terminalFacts: terminal(OTHER) })).toBe(true)
  })

  it('当前回合复用（reuseIntervals[id] 存在）⇒ 不跳过', () => {
    expect(
      probe({
        terminalFacts: terminal(CHILD),
        reuseIntervals: { [CHILD]: { firstSeenAt: 1, lastSeenAt: 2, workTimeMs: 1 } }
      })
    ).toBe(true)
  })

  it('新 run 块严格晚于 endedAt ⇒ 不跳过（block.createdAt）', () => {
    expect(
      probe({
        terminalFacts: terminal(CHILD),
        entries: [childEntry(CHILD, '2026-11-10T10:00:05.000Z')]
      })
    ).toBe(true)
  })

  it('新 run 证据（child.created_at 晚于 endedAt）⇒ 不跳过', () => {
    expect(
      probe({
        terminalFacts: terminal(CHILD),
        entries: [{ childSessionId: CHILD, child: { created_at: '2026-11-10T10:00:09.000Z' }, block: null }]
      })
    ).toBe(true)
  })

  it('同 run 块（createdAt <= endedAt）不构成新 run ⇒ 跳过', () => {
    expect(
      probe({
        terminalFacts: terminal(CHILD),
        entries: [childEntry(CHILD, '2026-11-10T09:59:59.999Z')]
      })
    ).toBe(false)
  })

  it('开关 OFF ⇒ 全量探测（逐字旧行为）', () => {
    expect(probe({ enabled: false, terminalFacts: terminal(CHILD) })).toBe(true)
    expect(probe({ enabled: false, id: ROOT, terminalFacts: terminal(ROOT) })).toBe(true)
  })

  it('fail-open：endedAt 不可解析 ⇒ 探测（不把未知洗成已停）', () => {
    expect(probe({ terminalFacts: { [CHILD]: { endedAt: 'not-a-date' } } })).toBe(true)
  })

  it('多节点混合：仅终态子节点被跳过（稳定顺序无关）', () => {
    const ids = [ROOT, CHILD, OTHER]
    const kept = ids.filter((id) =>
      probe({
        id,
        terminalFacts: { [CHILD]: { endedAt: ENDED_AT } },
        entries: [childEntry(ROOT), childEntry(CHILD), childEntry(OTHER)]
      })
    )
    expect(kept).toEqual([ROOT, OTHER])
  })
})
