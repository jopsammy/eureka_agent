/**
 * 主进程侧子会话唯一状态机镜像套件（f14 SB2 / E54）。
 *
 * 变更文档：.trae/documents/20261001_模块0_子会话状态单一权威.md
 * 依据：plans/01 §3.1/§3.2/§3.3/§3.4；spec §五 IV4。
 * 契约漂移守护（I12）：读取 public/schema/subagent/subagent_state.schema.json 与内嵌镜像逐字段比对。
 */
import { fileURLToPath } from 'node:url'

import { describe, expect, it, vi } from 'vitest'

// tests/main.setup.ts 将 node:fs / node:path mock 成空实现；离线契约读取须取真实实现（importActual）。
const realFs = await vi.importActual<typeof import('node:fs')>('node:fs')
const realPath = await vi.importActual<typeof import('node:path')>('node:path')
const { existsSync, readFileSync } = realFs
const { dirname, resolve: resolvePath } = realPath

import {
  BASE_STATES,
  DERIVED_PROJECTIONS,
  FAILURE_KINDS,
  SUBAGENT_STATES,
  TERMINAL_STATES,
  TRANSITIONS,
  assertChildLifecycleLegal,
  childLifecycleOfState,
  deriveProjections,
  failureKindOfReason,
  isLegalPath,
  isTerminalState,
  mapMadokaStatus,
  stateFromChildLifecycle,
  SubagentStateError
} from '../subagentState'

const findContract = (): string => {
  // 契约位于宿主工程根（d:/eureka_agent/public），在 cherry-studio-v1.9 之上：
  // 从测试文件目录向上逐级回溯（cwd 在 forks 池下不稳定，故用 import.meta.url）。
  const tried: string[] = []
  const bases = [dirname(fileURLToPath(import.meta.url)), process.cwd()]
  for (const base of bases) {
    let dir = base
    for (let i = 0; i < 10; i++) {
      const p = resolvePath(dir, 'public', 'schema', 'subagent', 'subagent_state.schema.json')
      tried.push(p)
      if (existsSync(p)) return p
      dir = dirname(dir)
    }
  }
  throw new Error(`未找到 subagent_state.schema.json；candidates=${tried.join(' | ')}`)
}

describe('主进程状态机镜像 ↔ 契约一致性（漂移守护）', () => {
  const contract = JSON.parse(readFileSync(findContract(), 'utf-8'))

  it('状态集与转移表与契约逐值一致', () => {
    expect([...SUBAGENT_STATES].sort()).toEqual([...contract.properties.states.default].sort())
    expect([...BASE_STATES].sort()).toEqual([...contract.properties.baseStates.default].sort())
    expect([...TERMINAL_STATES].sort()).toEqual([...contract.properties.terminalStates.default].sort())
    expect([...FAILURE_KINDS].sort()).toEqual([...contract.properties.failureKinds.default].sort())
    const key = (t: { from: string[]; to: string[]; failureKind?: string[]; evidence?: string[] }) =>
      `${[...t.from].sort().join(',')}->${[...t.to].sort().join(',')}|fk=${[...(t.failureKind ?? [])].sort().join(',')}|ev=${[...(t.evidence ?? [])].sort().join(',')}`
    const contractSet = new Set(
      (contract.properties.transitions.default as Array<{ from: string[]; to: string[]; failureKind?: string[]; evidence?: string[] }>).map(key)
    )
    expect([...new Set(TRANSITIONS.map(key))].sort()).toEqual([...contractSet].sort())
  })

  it('派生投影表达式与契约一致', () => {
    const dp = contract.definitions.DerivedProjections.properties
    expect(DERIVED_PROJECTIONS.isRunning.expr).toEqual(dp.isRunning.properties.expr.const)
    expect(DERIVED_PROJECTIONS.isTerminal.expr).toEqual(dp.isTerminal.properties.expr.const)
    expect(DERIVED_PROJECTIONS.isBlocked.expr).toEqual(dp.isBlocked.properties.expr.const)
  })
})

describe('协调器生命周期 ↔ 统一状态映射', () => {
  it('双射正确', () => {
    expect(stateFromChildLifecycle('idle')).toBe('requested')
    expect(stateFromChildLifecycle('stopping')).toBe('settling')
    expect(childLifecycleOfState('spawning')).toBe('opening')
    expect(childLifecycleOfState('settling')).toBe('stopping')
    expect(isTerminalState(stateFromChildLifecycle('succeeded'))).toBe(true)
    expect(deriveProjections(stateFromChildLifecycle('running')).isRunning).toBe(true)
  })

  it('路径合法性守卫：合法变更放行，不可达跳变 fail-loud', () => {
    // 合法：running→succeeded（经 settling）、idle→opening、running→failed(error)
    expect(() => assertChildLifecycleLegal('running', 'succeeded')).not.toThrow()
    expect(() => assertChildLifecycleLegal('idle', 'opening')).not.toThrow()
    expect(() => assertChildLifecycleLegal('running', 'failed', 'error')).not.toThrow()
    // 非法：succeeded→running（终态不可复活）、failed→succeeded（终态不可逆）
    expect(() => assertChildLifecycleLegal('succeeded', 'running')).toThrow(SubagentStateError)
    expect(() => assertChildLifecycleLegal('failed', 'succeeded')).toThrow(SubagentStateError)
    expect(isLegalPath('requested', 'running')).toBe(true)
    expect(isLegalPath('succeeded', 'running')).toBe(false)
    // 1.1.0：终态→failed 无证据非法；携带证据才合法
    expect(isLegalPath('succeeded', 'failed', 'human_aborted')).toBe(false)
    expect(isLegalPath('succeeded', 'failed', 'human_aborted', 'action_receipt')).toBe(true)
    expect(() => assertChildLifecycleLegal('succeeded', 'failed', 'human_aborted')).toThrow(SubagentStateError)
    expect(() => assertChildLifecycleLegal('succeeded', 'failed', 'human_aborted', 'cancel_reason')).not.toThrow()
  })

  it('P1-1 cancelled 双向映射 + stopping→cancelled 合法（H1=A）', () => {
    expect(stateFromChildLifecycle('cancelled')).toBe('cancelled')
    expect(childLifecycleOfState('cancelled')).toBe('cancelled')
    expect(() => assertChildLifecycleLegal('stopping', 'cancelled')).not.toThrow()
  })

  it('failureKind 映射', () => {
    expect(failureKindOfReason('human_aborted')).toBe('human_aborted')
    expect(failureKindOfReason('error')).toBe('error')
    expect(failureKindOfReason(undefined)).toBeUndefined()
  })
})

// ============ F19 批次1 Task 1（E3）：状态词表三源统一（主进程侧钉定） ============
// 变更文档：.trae/documents/20261005_模块0_F19E3状态词表三源统一.md
// 主进程 T-03 反查口径（EurekaAgentService.startChildStreamBridge）经本模块
// mapMadokaStatus 消费——与渲染侧 subagentState.ts 同一映射表（双镜像钉同一字面表，
// 漂移由两侧套件各自比对同一张表守护）。
describe('E3 词表三源统一（F19 Task 1，主进程侧）', () => {
  const MADOKA_STATUS_TABLE: Array<{ token: string; to: string; failureKind?: string }> = [
    { token: 'running', to: 'running' },
    { token: 'awaiting_human', to: 'blocked' },
    // 2026-12-15（W1b 词表镜像）：恢复待处理 = 非运行、非终态（与 renderer 侧逐字同表）
    { token: 'recovery_required', to: 'blocked' },
    // GAP-5：合法治理中间态（未进入执行）→ blocked（非运行、非终态；与 renderer 侧逐字同表）
    { token: 'submitted', to: 'blocked' },
    { token: 'decision_approved', to: 'blocked' },
    { token: 'succeeded', to: 'succeeded' },
    { token: 'execution_succeeded', to: 'succeeded' },
    { token: 'failed', to: 'failed', failureKind: 'error' },
    { token: 'execution_failed', to: 'failed', failureKind: 'error' },
    // A3（2026-12-10 round 2）治理上交状态（本端点真实返回）：中间态 → running；rejected → cancelled
    { token: 'human_approved', to: 'running' },
    { token: 'dispatching', to: 'running' },
    { token: 'executing', to: 'running' },
    { token: 'rejected', to: 'cancelled' },
    // A3 防御性（核 terminal_reason；当前治理端点不返回，语义明确故一并映射，防他源静默 no-op）
    { token: 'completed', to: 'succeeded' },
    { token: 'done', to: 'succeeded' },
    { token: 'cancelled', to: 'cancelled' },
    { token: 'execution_cancelled', to: 'cancelled' },
    { token: 'interrupted', to: 'cancelled' }
  ]

  it('V3.1/V3.2 主进程 Madoka 词表与统一语义态同表（含裸值归一）', () => {
    for (const row of MADOKA_STATUS_TABLE) {
      const mapped = mapMadokaStatus(row.token)
      expect(mapped).not.toBeNull()
      expect(mapped!.to).toBe(row.to)
      if (row.failureKind) expect(mapped!.failureKind).toBe(row.failureKind)
    }
    expect(mapMadokaStatus('bogus')).toBeNull()
    expect(mapMadokaStatus(undefined)).toBeNull()
  })

  it('GAP-5：submitted / decision_approved → blocked（合法中间态，非运行非终态）', () => {
    expect(mapMadokaStatus('submitted')).toEqual({ to: 'blocked' })
    expect(mapMadokaStatus('decision_approved')).toEqual({ to: 'blocked' })
  })

  it('R1-RED 反事实（主进程侧）：裸值归一判据非恒真', () => {
    expect(() => expect(mapMadokaStatus('succeeded')).toBeNull()).toThrow()
    expect(() => expect(mapMadokaStatus('failed')).toBeNull()).toThrow()
  })

  it('V3.1 协调器七态 → 统一语义态（全表钉定）', () => {
    const CHILD_LIFECYCLE_TABLE: Array<[string, string]> = [
      ['idle', 'requested'],
      ['opening', 'spawning'],
      ['running', 'running'],
      ['stopping', 'settling'],
      ['succeeded', 'succeeded'],
      ['failed', 'failed'],
      ['unknown', 'unknown']
    ]
    for (const [token, expected] of CHILD_LIFECYCLE_TABLE) {
      expect(stateFromChildLifecycle(token)).toBe(expected)
    }
  })
})

// ============ F19 批次2 Task 2.8（E1）：V3.4 第三态入词表（主进程侧双侧钉定） ============
// 变更文档：.trae/documents/20261005_模块0_F19E1委派误显第三态.md
// 定稿：第三态（状态机层）= 契约既有第九态 'unknown'（public/schema 9 值冻结 ⇒ 不可新增
// 成员；契约 unknown = 「证据不足显式终态（一等值）+ 唯一可逆终态」即 E1 第三态语义）。
// 主进程侧**零功能改动**（'unknown' 早已一等收录）；本块钉定其词表一等性与可逆性，
// 与渲染侧 subagentState.test.ts「E1 V3.4」块构成双侧同表守护（漂移任一侧即红）。
describe('E1 V3.4 第三态入词表（F19 Task 2.8，主进程侧双侧钉定）', () => {
  it('V3.4-主-a 词表一等：unknown ∈ SUBAGENT_STATES ∧ ∈ TERMINAL_STATES（非缺省兜底）', () => {
    expect(SUBAGENT_STATES).toContain('unknown')
    expect(TERMINAL_STATES).toContain('unknown')
    expect(deriveProjections('unknown')).toEqual({ isRunning: false, isTerminal: true, isBlocked: false })
  })

  it('V3.4-主-b 可逆终态（C4 状态机接缝）：unknown → succeeded/failed/cancelled 合法路径在场', () => {
    expect(isLegalPath('unknown', 'succeeded')).toBe(true)
    expect(isLegalPath('unknown', 'failed')).toBe(true)
    expect(isLegalPath('unknown', 'cancelled')).toBe(true)
    // 真终态不可逆（不因第三态放宽）：succeeded → unknown 非法
    expect(isLegalPath('succeeded', 'unknown')).toBe(false)
  })

  it('V3.4-主-c fail-closed 不放宽：Madoka 词表外 token 仍 null（第三态不经词表冒充已知态）', () => {
    expect(mapMadokaStatus('unknown')).toBeNull() // unknown 非 Madoka 事务词表 token——不得冒充
    expect(mapMadokaStatus('restored')).toBeNull()
    expect(mapMadokaStatus('bogus')).toBeNull()
  })
})
