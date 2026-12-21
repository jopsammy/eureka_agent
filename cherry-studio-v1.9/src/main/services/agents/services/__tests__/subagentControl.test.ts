/**
 * §5.5 越权执行侧闸门 —— 先红后绿用例（f14 SB4 / E56；GN-004 指派 F14a_44 SB3-O1）。
 *
 * 变更文档：.trae/documents/20261001_模块0_子会话并列与并发治理.md
 * 依据：plans/01 §5.5（`canControl := canObserve := isAncestorOf` 严格祖先；越权 fail-loud + 审计）；
 *       spec §五 可见性模型（V-5.5）。
 *
 * 红主断言（修前红）：SB3 已备森林侧求值 `assertCanControl`，但**无执行侧接线**（`subagentControl`
 * 模块不存在 ⇒ 结构性导入红；接线前 `assertCanControl` 在全仓零调用）。
 *
 * 观测面：森林 `auditLog()`（求值 + 审计）；参照通道：期望终态（严格祖先语义）。
 * 窗口常量：纯函数单测，无时间窗。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@logger', () => ({
  loggerService: { withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn() }) }
}))

import {
  assertChildAction,
  authorizeChildAction,
  isControlForestWired,
  setSubagentControlForest,
  SubagentControlError
} from '../subagentControl'
import { SubagentForest } from '../subagentTree'

/** 构造深度链 main(0) → d1(1) → d2(2) → d3(3) → d4(4)。 */
const buildForest = (): SubagentForest => {
  const f = new SubagentForest()
  f.register({ id: 'main', parentId: null })
  f.register({ id: 'd1', parentId: 'main' })
  f.register({ id: 'd2', parentId: 'd1' })
  f.register({ id: 'd3', parentId: 'd2' })
  f.register({ id: 'd4', parentId: 'd3' })
  return f
}

describe('§5.5 越权执行侧闸门（canControl/canObserve := isAncestorOf）', () => {
  let forest: SubagentForest

  beforeEach(() => {
    forest = buildForest()
    setSubagentControlForest(forest)
  })

  afterEach(() => {
    setSubagentControlForest(null)
  })

  it('森林已接线（单一真相源）', () => {
    expect(isControlForestWired()).toBe(true)
  })

  it('越权：depth=4 控制 depth=2 ⇒ fail-loud 拒绝（祖先，非下向）', () => {
    const res = authorizeChildAction('d4', 'd2', 'control')
    expect(res.ok).toBe(false)
    if (!res.ok) expect(res.error.code).toBe('FORBIDDEN')
    // 审计：拒绝被记录（allowed=false）
    expect(forest.auditLog().some((e) => e.actor === 'd4' && e.target === 'd2' && e.allowed === false)).toBe(true)
  })

  it('越权：depth=4 查阅 depth=2 ⇒ fail-loud 拒绝', () => {
    const res = authorizeChildAction('d4', 'd2', 'observe')
    expect(res.ok).toBe(false)
  })

  it('越权（旁系）：d2 控制 d3 的兄弟子树? —— d2 不含 d4 的反向；同级不可控', () => {
    // d3 不是 d4 的祖先 ⇒ d3 观测 d4 允许（下向）；d4 观测 d3 拒绝（上向不可）
    expect(authorizeChildAction('d3', 'd4', 'control').ok).toBe(true)
    expect(authorizeChildAction('d4', 'd3', 'control').ok).toBe(false)
  })

  it('合法：main 控制/查阅任意后代（下向 · 限子树）', () => {
    expect(authorizeChildAction('main', 'd4', 'control').ok).toBe(true)
    expect(authorizeChildAction('main', 'd2', 'observe').ok).toBe(true)
    expect(authorizeChildAction('d1', 'd3', 'control').ok).toBe(true)
  })

  it('严格祖先（不含自身）：d2 控制 d2 ⇒ 拒绝', () => {
    expect(authorizeChildAction('d2', 'd2', 'control').ok).toBe(false)
  })

  it('缺 actor ⇒ MISSING_ACTOR（fail-loud，不 fail-open）', () => {
    const res = authorizeChildAction(undefined, 'd2', 'observe')
    expect(res.ok).toBe(false)
    if (!res.ok) expect(res.error.code).toBe('MISSING_ACTOR')
    const res2 = authorizeChildAction('', 'd2', 'observe')
    expect(res2.ok).toBe(false)
  })

  it('assertChildAction 抛 SubagentControlError（fail-loud 版）', () => {
    expect(() => assertChildAction('d4', 'd2', 'control')).toThrow(SubagentControlError)
    expect(() => assertChildAction('main', 'd4', 'control')).not.toThrow()
  })

  it('森林未接线 ⇒ NO_FOREST（fail-loud，不 fail-open）', () => {
    setSubagentControlForest(null)
    const res = authorizeChildAction('main', 'd2', 'observe')
    expect(res.ok).toBe(false)
    if (!res.ok) expect(res.error.code).toBe('NO_FOREST')
  })
})
