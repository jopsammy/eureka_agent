// F701-a INT-W14 HOST：V2 fact key 选择 + SOFT-1 持久合并 reducer（先红后绿）
//
// 被测对象：`useClusterTerminalFacts.ts` 的纯函数 `pickV2FactKey` / `mergeV2Facts`
//   （renderer 侧，jsdom 纯逻辑；不渲染 hook，规避 React 19 jsdom 环境限制）。
//
// SOFT-1（W14 独立复核）：旧实现每轮 `next={}` 重建 → 同 terminal_id 第二轮
//   被 K-11 判 `idempotent_duplicate`（accepted=false）⇒ 即使会话仍在 /active，
//   confirmed fact 第二轮即消失。修复 = `mergeV2Facts(prev, updates)` 持久合并。
//
// 红线：
// - key 只能是 `cherry_session_id`（非空字符串，trim 后非空）；
// - 缺失 / null / 非字符串 / 空白 ⇒ 返回 null（**不得**回退 kernel id 冒充 cherry id）；
// - V2 facts 持久：duplicate / 会话离开 active / 无 terminal ⇒ **保留已有 fact**；
//   accepted 新 fact 才覆盖同 key；invalid 不加入、不删除已有；
// - 公共形态 `ClusterTerminalFacts` 不变（诊断走单独导出，不污染返回类型）。
//
// 红先证：修复前无 `mergeV2Facts` 导出 ⇒ H14-S1..S7 全红（其余 key 用例保持绿）。

import { describe, expect, it } from 'vitest'

import { mergeV2Facts, pickV2FactKey, type V2FactKeyDiagnostics } from '../useClusterTerminalFacts'

const fact = (endedAt: string, state: 'cancelled' | 'failed' = 'failed') => ({
  state,
  endedAt,
  reasonCode: null,
  note: null,
  frameId: null,
  actor: null,
  scope: null,
  runStartedAt: null,
  runId: null,
  supersededAt: null,
  supersededBy: null
})

describe('INT-W14 HOST · pickV2FactKey', () => {
  it('H14-K1 cherry_session_id 优先（内核 id 不参与 key）', () => {
    expect(pickV2FactKey({ cherry_session_id: 'cherry_a' }, 'ses_kernel_a')).toBe('cherry_a')
  })

  it('H14-K2 缺映射（null）⇒ null，不得回退 kernel id', () => {
    expect(pickV2FactKey({ cherry_session_id: null }, 'ses_kernel_a')).toBeNull()
  })

  it('H14-K3 字段缺失 ⇒ null', () => {
    expect(pickV2FactKey({}, 'ses_kernel_a')).toBeNull()
  })

  it('H14-K4 非字符串 / 空白 ⇒ null（不静默 trim 成合法 id）', () => {
    expect(pickV2FactKey({ cherry_session_id: 42 }, 'ses_kernel_a')).toBeNull()
    expect(pickV2FactKey({ cherry_session_id: '   ' }, 'ses_kernel_a')).toBeNull()
  })
})

describe('INT-W14 SOFT-1 · mergeV2Facts 持久合并', () => {
  it('H14-S1 首轮 accepted fact ⇒ 进入事实表', () => {
    const merged = mergeV2Facts({}, { cherry_a: fact('2026-11-16T10:00:00Z') })
    expect(merged.cherry_a?.endedAt).toBe('2026-11-16T10:00:00Z')
  })

  it('H14-S2 第二轮 duplicate（updates 为空）⇒ 已有 fact 保留（旧重建逻辑在此丢 fact）', () => {
    const first = mergeV2Facts({}, { cherry_a: fact('2026-11-16T10:00:00Z') })
    const second = mergeV2Facts(first, {})
    expect(second).toBe(first) // 引用稳定（不无意义重渲染）
    expect(second.cherry_a?.endedAt).toBe('2026-11-16T10:00:00Z')
  })

  it('H14-S3 新 terminal_id ⇒ 覆盖同 cherry key（取新 fact）', () => {
    const first = mergeV2Facts({}, { cherry_a: fact('2026-11-16T10:00:00Z', 'failed') })
    const second = mergeV2Facts(first, { cherry_a: fact('2026-11-16T11:00:00Z', 'cancelled') })
    expect(second.cherry_a?.endedAt).toBe('2026-11-16T11:00:00Z')
    expect(second.cherry_a?.state).toBe('cancelled')
  })

  it('H14-S4 invalid / 未 accepted（updates 为空）⇒ 不加入、不删除已有', () => {
    const first = mergeV2Facts({}, { cherry_a: fact('2026-11-16T10:00:00Z') })
    const second = mergeV2Facts(first, {})
    expect(Object.keys(second)).toEqual(['cherry_a'])
    expect(second.cherry_a).toBe(first.cherry_a)
  })

  it('H14-S5 会话不在本轮 active（无 update）⇒ 历史 confirmed fact 不删除', () => {
    const first = mergeV2Facts({}, {
      cherry_a: fact('2026-11-16T10:00:00Z'),
      cherry_b: fact('2026-11-16T10:05:00Z', 'cancelled')
    })
    const second = mergeV2Facts(first, {})
    expect(Object.keys(second).sort()).toEqual(['cherry_a', 'cherry_b'])
  })

  it('H14-S6 另一会话新 accepted fact ⇒ 只增/覆盖该 key，不删除其他 key', () => {
    const first = mergeV2Facts({}, { cherry_a: fact('2026-11-16T10:00:00Z') })
    const second = mergeV2Facts(first, { cherry_b: fact('2026-11-16T10:05:00Z') })
    expect(second.cherry_a).toBe(first.cherry_a)
    expect(second.cherry_b?.endedAt).toBe('2026-11-16T10:05:00Z')
  })

  it('H14-S7 不改输入（prev/updates 均保持原样）', () => {
    const prev = { cherry_a: fact('2026-11-16T10:00:00Z') }
    const updates = { cherry_b: fact('2026-11-16T10:05:00Z') }
    const prevSnapshot = JSON.stringify(prev)
    const updatesSnapshot = JSON.stringify(updates)
    mergeV2Facts(prev, updates)
    expect(JSON.stringify(prev)).toBe(prevSnapshot)
    expect(JSON.stringify(updates)).toBe(updatesSnapshot)
  })
})

// 诊断形态不改变公共返回（编译期即可判；运行期只做浅引用检查）。
const _diagnosticsShapeProbe: () => V2FactKeyDiagnostics = (() => ({
  polls: 0,
  mapped: 0,
  unmapped: 0,
  unmappedKernelIds: []
}))
void _diagnosticsShapeProbe

