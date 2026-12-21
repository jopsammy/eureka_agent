// f14 SB5 / E39：子会话视图语义（navPath）单测。
//
// 变更文档：.trae/documents/20261001_模块0_子会话视图语义与流幂等.md
// 依据：spec §二 A5（视图 = navPath 的纯函数）/§五 IV5（navPath 合法且可枚举）；
//       plans/01 §5.2（消灭单指针族：subagentView → navPath: sessionId[]）。
// 红先证（I8）：本文件在 navPath.ts 存在前全部红（模块缺失 → 收集期导入失败）。

import { describe, expect, it } from 'vitest'

import {
  NavPathError,
  enumerateNavPath,
  isLegalNavPath,
  popNavPath,
  pushNavPath,
  resetNavPath,
  resolveSessionView,
  validateNavPath
} from '../navPath'

// I3.1 合法祖先链的现实世界线：root 为主会话，c1/g1 为逐级子会话。
const PARENT: Record<string, string | null> = { root: null, c1: 'root', g1: 'c1' }
const parentOf = (id: string): string | null => (id in PARENT ? PARENT[id] : undefined as unknown as null)

describe('E39 IV5 navPath 合法且可枚举', () => {
  it('合法祖先链：valid=true 且全链可枚举（深度/根/当前）', () => {
    const d = validateNavPath(['root', 'c1', 'g1'], { parentOf })
    expect(d.valid).toBe(true)
    expect(d.reasons).toEqual([])
    expect(d.hasCycle).toBe(false)
    expect(d.root).toBe('root')
    expect(d.current).toBe('g1')
    expect(d.depth).toBe(2)

    const entries = enumerateNavPath(['root', 'c1', 'g1'], { parentOf })
    expect(entries.map((e) => e.sessionId)).toEqual(['root', 'c1', 'g1'])
    expect(entries.map((e) => e.depth)).toEqual([0, 1, 2])
    expect(entries.filter((e) => e.isRoot).map((e) => e.sessionId)).toEqual(['root'])
    expect(entries.filter((e) => e.isCurrent).map((e) => e.sessionId)).toEqual(['g1'])
  })

  it('非法形态：越父（非直系）与重复（成环）均 valid=false', () => {
    // g1 的父是 c1，不是 root ⇒ 越父
    const skipLevel = validateNavPath(['root', 'g1'], { parentOf })
    expect(skipLevel.valid).toBe(false)
    expect(skipLevel.reasons.length).toBeGreaterThan(0)

    // 反向链（child → ancestor）
    expect(isLegalNavPath(['c1', 'root'], { parentOf })).toBe(false)

    // 重复元素 = 环
    const cyclic = validateNavPath(['root', 'c1', 'root'], { parentOf })
    expect(cyclic.valid).toBe(false)
    expect(cyclic.hasCycle).toBe(true)

    expect(isLegalNavPath([], { parentOf })).toBe(false)
  })

  it('无 oracle 时退化为结构校验（非空 + 无重复）', () => {
    expect(isLegalNavPath(['a', 'b'])).toBe(true)
    expect(isLegalNavPath(['a', 'a'])).toBe(false)
    expect(isLegalNavPath([])).toBe(false)
  })
})

describe('E39 IV5 视图 = navPath 的纯函数（resolveSessionView）', () => {
  it('单元素 = 主会话（非只读）；多元素 = 子会话（只读，末元素为当前）', () => {
    const main = resolveSessionView(['root'])
    expect(main.mode).toBe('main')
    expect(main.currentSessionId).toBe('root')
    expect(main.rootSessionId).toBe('root')
    expect(main.depth).toBe(0)
    expect(main.readOnly).toBe(false)

    const child = resolveSessionView(['root', 'c1'])
    expect(child.mode).toBe('subagent')
    expect(child.currentSessionId).toBe('c1')
    expect(child.rootSessionId).toBe('root')
    expect(child.depth).toBe(1)
    expect(child.readOnly).toBe(true)

    const grand = resolveSessionView(['root', 'c1', 'g1'])
    expect(grand.mode).toBe('subagent')
    expect(grand.currentSessionId).toBe('g1')
    expect(grand.depth).toBe(2)
  })

  it('纯函数：同输入逐位同输出；空 navPath = 无会话', () => {
    const a = resolveSessionView(['root', 'c1'])
    const b = resolveSessionView(['root', 'c1'])
    expect(a).toEqual(b)

    const empty = resolveSessionView([])
    expect(empty.mode).toBe('main')
    expect(empty.currentSessionId).toBeNull()
    expect(empty.rootSessionId).toBeNull()
  })
})

describe('E39 navPath 变迁操作（幂等 / 无环）', () => {
  it('reset / push（幂等，不产生重复即无环）/ pop', () => {
    expect(resetNavPath('root')).toEqual(['root'])
    expect(resetNavPath(null)).toEqual([])

    const p1 = pushNavPath(['root'], 'c1', { parentOf })
    expect(p1).toEqual(['root', 'c1'])
    // 幂等：重复 push 末元素不产生重复（无环）
    expect(pushNavPath(p1, 'c1', { parentOf })).toEqual(['root', 'c1'])
    // 下钻一层
    expect(pushNavPath(p1, 'g1', { parentOf })).toEqual(['root', 'c1', 'g1'])
    // 回退
    expect(popNavPath(['root', 'c1', 'g1'])).toEqual(['root', 'c1'])
    expect(popNavPath(['root'])).toEqual(['root'])
  })

  it('非法 push（越父/旁系）fail-loud', () => {
    // 从 c1 视图直接跳到 root（祖先，非下向）⇒ 非法
    expect(() => pushNavPath(['root', 'c1'], 'root', { parentOf })).toThrow(NavPathError)
    // 从 c1 视图跳到旁系（g1 的兄弟不存在；用 root 的另一个子 sib 模拟，parentOf(sib)=root ≠ c1）
    const parent2 = { ...PARENT, sib: 'root' }
    const parentOf2 = (id: string): string | null => (id in parent2 ? parent2[id] : undefined as unknown as null)
    expect(() => pushNavPath(['root', 'c1'], 'sib', { parentOf: parentOf2 })).toThrow(NavPathError)
  })
})
