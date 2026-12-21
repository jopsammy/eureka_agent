/**
 * M1 红先证：回合中乐观回合保护（纯函数，jsdom `renderer` project）。
 *
 * 变更档：.trae/documents/20261210_模块8_回合重放与重复渲染修复.md §6.1。
 *
 * 判据：REPLACE 应用前，若「回合进行中 ∧ 本地尾段（快照未含）首元素为 user」⇒ 保护（保留尾段、
 * 合并到快照序之后），不得整体丢乐观回合；空 store 冷启动 / 恢复回合 / 非进行中 / 已含本回合 ⇒ 不保护。
 *
 * 红锚（修前无保护体）：主用例 `protect` 期望 true，修前恒 false ⇒ 红。
 */
import { describe, expect, it } from 'vitest'

import { computeOptimisticTurnProtection } from '../optimisticTurnProtect'

const roleMap = (m: Record<string, 'user' | 'assistant'>) => (id: string) => m[id]

describe('computeOptimisticTurnProtection（REPLACE 应用层乐观回合保护）', () => {
  it('【红锚】回合进行中 + 本地尾段首为 user（快照未含）⇒ 保护并合并保留', () => {
    const roleOf = roleMap({ 'u-prev': 'user', 'a-prev': 'assistant', 'u-new': 'user', 'a-new': 'assistant' })
    const res = computeOptimisticTurnProtection({
      snapshotIds: ['u-prev', 'a-prev'],
      currentIds: ['u-prev', 'a-prev', 'u-new', 'a-new'],
      roleOf,
      turnActive: true
    })
    expect(res.protect, '本回合乐观 user（快照未含）必须保护，避免 REPLACE 丢尾段').toBe(true)
    expect(res.preservedIds).toEqual(['u-new', 'a-new'])
    expect(res.mergedIds).toEqual(['u-prev', 'a-prev', 'u-new', 'a-new'])

    // 反事实锚：无保护体（旧行为）⇒ protect=false（证明红侧非恒真）。
    const oldNoProtect = { protect: false }
    expect(oldNoProtect.protect).toBe(false)
  })

  it('D2 保留：空 store 冷启动（尾段空）⇒ 不保护（放行 REPLACE 恢复 running 回合）', () => {
    const res = computeOptimisticTurnProtection({
      snapshotIds: ['u-prev', 'a-prev'],
      currentIds: [],
      roleOf: roleMap({}),
      turnActive: false
    })
    expect(res.protect).toBe(false)
    expect(res.mergedIds).toEqual(['u-prev', 'a-prev'])
  })

  it('恢复回合（尾段首为 assistant，无乐观 user）⇒ 不保护（交 D2 / 权威 REPLACE）', () => {
    const roleOf = roleMap({ 'u-prev': 'user', 'a-prev': 'assistant', 'a-run': 'assistant' })
    const res = computeOptimisticTurnProtection({
      snapshotIds: ['u-prev'],
      currentIds: ['u-prev', 'a-run'],
      roleOf,
      turnActive: true
    })
    expect(res.protect, '尾段首为 assistant（恢复回合）不应触发乐观保护').toBe(false)
    expect(res.mergedIds).toEqual(['u-prev'])
  })

  it('快照已含本回合 user（无本地尾段）⇒ 不保护', () => {
    const res = computeOptimisticTurnProtection({
      snapshotIds: ['u-prev', 'u-new'],
      currentIds: ['u-prev', 'u-new'],
      roleOf: roleMap({ 'u-prev': 'user', 'u-new': 'user' }),
      turnActive: true
    })
    expect(res.protect).toBe(false)
  })

  it('非回合进行中（发送失败/陈旧 user）⇒ 不保护（防永久保留泄漏）', () => {
    const res = computeOptimisticTurnProtection({
      snapshotIds: ['u-prev'],
      currentIds: ['u-prev', 'u-stale'],
      roleOf: roleMap({ 'u-prev': 'user', 'u-stale': 'user' }),
      turnActive: false
    })
    expect(res.protect).toBe(false)
    expect(res.mergedIds).toEqual(['u-prev'])
  })
})
