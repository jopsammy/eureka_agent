/**
 * F701-a INT-W13 · TerminalView → 终止事实纯映射（`src/domain/terminalViewFact.ts`）
 *
 * 两跑制（红先证 / 变因对照）：
 * - 默认（`TV_FACT_IMPL` 未设）→ 断言产品实现；必须全绿。
 * - `TV_FACT_IMPL=bad` → 注入**反事实映射**（pending/failed 当 terminal、用 accepted_at 冒充
 *   confirmed_at、不复用幂等状态机）；契约断言必须命中失败。
 *   若 bad 下仍全绿 ⇒ 判据恒真（D-T1），本组判据作废。
 * - 导出面判据（E1）在 `applyTerminalView` 未从 barrel 导出时必然红——本组先跑红再补导出。
 *
 * 纪律：只覆盖 domain 纯函数与 barrel 导出面；不测视图层、不跑 live、不改 cherry/public。
 */
import { readFileSync } from 'node:fs'

import { describe, expect, it } from 'vitest'

import * as product from '../domain/terminalViewFact'
import { applyTerminalView as deepApplyTerminalView } from '../domain/isObjectModel'
import type {
  SessionStateTerminalLike as PublicSessionStateTerminalLike,
  TerminalApplyResult as PublicTerminalApplyResult,
  TerminalFactLike as PublicTerminalFactLike,
  TerminalSnapshot as PublicTerminalSnapshot,
  TerminalViewFactResult as PublicTerminalViewFactResult,
  TerminalViewLike as PublicTerminalViewLike
} from '../index'

const BAD = process.env.TV_FACT_IMPL === 'bad'

/**
 * 类型级 `src/index` 导出探针（esbuild 运行期擦除；`tsc --noEmit` 强制解析）：
 * - 六个类型从 `src/index` 可导入；
 * - `src/index` 的 `applyTerminalView` 可被赋给实现（缺导出 / 类型不符即 tsc 红）。
 * 运行期不静态 import `src/index`（会拉入整条 view 链，单进程 RSS 逼近 F40 1024MB 墙）。
 */
type _ExportTypeProbe = [
  PublicTerminalViewLike,
  PublicTerminalSnapshot,
  PublicTerminalApplyResult,
  PublicTerminalFactLike,
  PublicTerminalViewFactResult,
  PublicSessionStateTerminalLike
]
const _typeProbe: _ExportTypeProbe | null = null
void _typeProbe

const _indexValueProbe: (typeof import('../index'))['applyTerminalView'] = deepApplyTerminalView
void _indexValueProbe
const _indexHelperProbe: (typeof import('../index'))['applyTerminalViewToFact'] = product.applyTerminalViewToFact
void _indexHelperProbe

// ============ 反事实实现（仅测试内；不进入生产） ============

const badApply: typeof product.applyTerminalViewToFact = (snapshot, view) => {
  // 反例①：pending/failed/unverified 也当终止（不做 K-11 接受门）
  // 反例②：accepted_at 冒充 confirmed_at
  // 反例③：不复用 seenTerminalIds（重复 terminalId 仍产出）
  const loose = view as PublicSessionStateTerminalLike & { accepted_at?: string | null }
  const terminalId = typeof view?.terminal_id === 'string' && view.terminal_id.length > 0 ? view.terminal_id : null
  const endedAt = loose.accepted_at ?? view?.confirmed_at ?? ''
  if (!terminalId || !endedAt) {
    return { snapshot, fact: null, accepted: false, reason: 'bad:missing' }
  }
  return {
    snapshot: {
      version: (snapshot?.version ?? 0) + 1,
      seenTerminalIds: [...(snapshot?.seenTerminalIds ?? []), terminalId]
    },
    fact: {
      terminalId,
      terminalEventId: view.terminal_event_id ?? null,
      state: view.reason === 'failed' ? 'failed' : 'cancelled',
      endedAt,
      reason: (view.reason ?? 'interrupted') as product.TerminalViewReason
    },
    accepted: true,
    reason: null
  }
}

const apply: typeof product.applyTerminalViewToFact = BAD ? badApply : product.applyTerminalViewToFact

// ============ 装置 ============

const EMPTY: PublicTerminalSnapshot = { version: 0, seenTerminalIds: [] }

const viewOf = (over: Partial<PublicSessionStateTerminalLike> = {}): PublicSessionStateTerminalLike => ({
  status: 'confirmed',
  confirmed: true,
  integrity: 'verified',
  source: 'kernel',
  terminal_id: 't_1',
  terminal_event_id: 'e_1',
  reason: 'failed',
  confirmed_at: '2026-11-16T10:00:00Z',
  ...over
})

// ============ 判据 ============

describe('INT-W13 TerminalView→fact 纯映射', () => {
  it('E1 导出面：domain barrel 绑定 K-11 同一实现 + helper；src/index 保留 `export * from "./domain"`（类型级由 tsc 探针证明）', () => {
    const domainIndex = readFileSync(new URL('../domain/index.ts', import.meta.url), 'utf8')
    expect(domainIndex).toMatch(/export \{ applyTerminalView \} from '\.\/isObjectModel'/)
    expect(domainIndex).toMatch(
      /export type \{\s*TerminalViewLike,\s*TerminalSnapshot,\s*TerminalApplyResult\s*\} from '\.\/isObjectModel'/
    )
    expect(domainIndex).toMatch(/export \{ applyTerminalViewToFact \} from '\.\/terminalViewFact'/)

    const indexSource = readFileSync(new URL('../index.ts', import.meta.url), 'utf8')
    expect(indexSource).toContain("export * from './domain'")

    // 同一实现，不新建平行克隆
    expect(typeof deepApplyTerminalView).toBe('function')
    expect(product.applyTerminalViewToFact).toBeTypeOf('function')
  })

  it('G1 confirmed+verified+kernel+terminal_id(failed) → fact；endedAt 逐字来自 confirmed_at；输入不变', () => {
    const input: PublicTerminalSnapshot = { version: 0, seenTerminalIds: [] }
    const snapshotBefore = JSON.stringify(input)
    const r = apply(input, viewOf())

    expect(r.accepted).toBe(true)
    expect(r.reason).toBeNull()
    expect(r.fact).toEqual({
      terminalId: 't_1',
      terminalEventId: 'e_1',
      state: 'failed',
      endedAt: '2026-11-16T10:00:00Z',
      reason: 'failed'
    })
    expect(r.snapshot.version).toBe(1)
    expect(r.snapshot.seenTerminalIds).toEqual(['t_1'])
    expect(JSON.stringify(input)).toBe(snapshotBefore)
  })

  it('G2 reason=interrupted → cancelled；terminal_event_id 缺失归一为 null', () => {
    const r = apply(EMPTY, viewOf({ reason: 'interrupted', terminal_id: 't_i', terminal_event_id: null }))
    expect(r.accepted).toBe(true)
    expect(r.fact).not.toBeNull()
    expect(r.fact!.state).toBe('cancelled')
    expect(r.fact!.terminalEventId).toBeNull()
    expect(r.fact!.reason).toBe('interrupted')
  })

  it('G3 重复 terminalId → 无新 fact，版本不增（幂等复用 K-11）', () => {
    const first = apply(EMPTY, viewOf())
    expect(first.accepted).toBe(true)

    const duplicate = apply(first.snapshot, viewOf())
    expect(duplicate.accepted).toBe(false)
    expect(duplicate.fact).toBeNull()
    expect(duplicate.reason).toBe('idempotent_duplicate')
    expect(duplicate.snapshot.version).toBe(first.snapshot.version)
    expect(duplicate.snapshot.seenTerminalIds).toEqual(['t_1'])

    const next = apply(first.snapshot, viewOf({ terminal_id: 't_2' }))
    expect(next.accepted).toBe(true)
    expect(next.snapshot.version).toBe(2)
  })

  it('G4 缺 confirmed_at → 不产出 fact，且 snapshot 不推进（保留可重试）；accepted_at 不得冒充', () => {
    const withAcceptedAt = { ...viewOf(), confirmed_at: null, accepted_at: '2026-11-16T09:00:00Z' }
    const r = apply(EMPTY, withAcceptedAt)

    expect(r.accepted).toBe(false)
    expect(r.fact).toBeNull()
    expect(r.reason).toBe('fact_withheld:missing_confirmed_at')
    expect(r.snapshot).toEqual(EMPTY)

    // 同一 terminal_id 稍后补齐 confirmed_at：仍可产出（不被提前记入 seen 毒化）
    const retry = apply(r.snapshot, viewOf())
    expect(retry.accepted).toBe(true)
    expect(retry.snapshot.version).toBe(1)
    expect(retry.fact?.endedAt).toBe('2026-11-16T10:00:00Z')
  })

  it('G5 confirmed_at 形状不符（非 schema timestamp）→ fail-closed 不产出', () => {
    for (const bad of ['2026/11/16 10:00', '2026-11-16T10:00:00', '', '2026-11-16T10:00:00.12345Z']) {
      const r = apply(EMPTY, viewOf({ confirmed_at: bad }))
      expect(r.accepted).toBe(false)
      expect(r.fact).toBeNull()
      expect(r.reason).toBe('fact_withheld:missing_confirmed_at')
      expect(r.snapshot).toEqual(EMPTY)
    }
  })

  it('G6 非确认/非核/非 verified/缺 id → 不产出（reason 与 K-11 对齐）', () => {
    const cases: Array<[string, PublicSessionStateTerminalLike, string]> = [
      [
        'pending',
        viewOf({ status: 'pending', confirmed: false, integrity: 'unverified', terminal_id: null, terminal_event_id: null, reason: null, confirmed_at: null }),
        'pending_is_not_terminal'
      ],
      [
        'status=failed',
        viewOf({ status: 'failed', confirmed: false, integrity: 'unverified', terminal_id: null, terminal_event_id: null, confirmed_at: null }),
        'not_confirmed:failed'
      ],
      ['confirmed=false', viewOf({ confirmed: false }), 'not_confirmed:confirmed'],
      ['unverified', viewOf({ integrity: 'unverified' }), 'unverified_integrity:unverified'],
      ['corrupt', viewOf({ integrity: 'corrupt' }), 'unverified_integrity:corrupt'],
      ['bridge_compat', viewOf({ source: 'bridge_compat' }), 'non_kernel_source:bridge_compat'],
      ['missing terminal_id', viewOf({ terminal_id: null }), 'missing_terminal_id'],
      ['blank terminal_id', viewOf({ terminal_id: '   ' }), 'fact_withheld:missing_terminal_id']
    ]

    for (const [label, view, reason] of cases) {
      const r = apply(EMPTY, view)
      expect(r.accepted, label).toBe(false)
      expect(r.fact, label).toBeNull()
      expect(r.reason, label).toBe(reason)
      expect(r.snapshot, label).toEqual(EMPTY)
    }
  })

  it('G7 reason=completed / null → 不伪装成 cancelled/failed（fail-closed）', () => {
    for (const [reason, code] of [
      ['completed', 'fact_withheld:reason:completed'],
      [null, 'fact_withheld:reason:null']
    ] as const) {
      const r = apply(EMPTY, viewOf({ reason }))
      expect(r.accepted).toBe(false)
      expect(r.fact).toBeNull()
      expect(r.reason).toBe(code)
      expect(r.snapshot).toEqual(EMPTY)
    }
  })

  it('G8 不变量：accepted ⇔ fact 非空；reason===null ⇔ accepted；accepted 才推进版本', () => {
    const views: PublicSessionStateTerminalLike[] = [
      viewOf(),
      viewOf({ reason: 'interrupted', terminal_id: 't_2' }),
      viewOf({ status: 'pending', confirmed: false, terminal_id: null }),
      viewOf({ integrity: 'unverified' }),
      viewOf({ source: 'bridge_compat' }),
      viewOf({ reason: 'completed' }),
      viewOf({ confirmed_at: null })
    ]

    for (const view of views) {
      const r = apply(EMPTY, view)
      expect(r.accepted).toBe(r.fact !== null)
      expect(r.reason === null).toBe(r.accepted)
      expect(r.snapshot.version).toBe(r.accepted ? 1 : 0)
    }
  })

  it('G9 accepted_at 与 confirmed_at 同时存在：endedAt 只能是后者（禁止冒充）', () => {
    const view = { ...viewOf(), accepted_at: '2026-11-16T09:00:00Z' }
    const r = apply(EMPTY, view)
    expect(r.accepted).toBe(true)
    expect(r.fact?.endedAt).toBe('2026-11-16T10:00:00Z')
    expect(r.fact?.endedAt).not.toBe('2026-11-16T09:00:00Z')
  })

  it('G10 纯函数：同输入同输出；不改输入；畸形输入不抛', () => {
    const a = apply(EMPTY, viewOf())
    const b = apply(EMPTY, viewOf())
    expect(a).toEqual(b)
    expect(EMPTY).toEqual({ version: 0, seenTerminalIds: [] })

    expect(() => apply(undefined as unknown as PublicTerminalSnapshot, viewOf())).not.toThrow()
    expect(() => apply(EMPTY, undefined as unknown as PublicSessionStateTerminalLike)).not.toThrow()
  })
})
