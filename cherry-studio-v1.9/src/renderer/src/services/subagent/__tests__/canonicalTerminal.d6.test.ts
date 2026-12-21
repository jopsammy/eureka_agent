/**
 * F702 面-D · D6（canonical terminal 消费）回归套件。
 *
 * 变更依据：.eureka/specs/F702-kernel-potential-release/zhongda/04-render-consumption
 *   （face-spec §一 交付物 / face-topology §二 D6 / face-checklist §二 D6）。
 * 上游接口（面-B 机制级交付，只读消费）：桥 `GET /api/session/{sid}/state` → V2 SessionStateView；
 *   terminal 视图 = public/schema/terminal/terminal_view.schema.json 1.1.0（14 字段标记）。
 *
 * D6 判据（逐条）：
 *  - 注入 canonical terminal → 状态机进 terminal（**非 settling**，对外投影不停留）；
 *  - runId 门：旧 run 的 terminal 不得把新 run 结算为终态；新 run 证据先于旧 terminal 生效；
 *  - 非法 / 形状漂移（含 12/14 字段）fail-closed，不冒充终态；
 *  - `fast_terminal>0`（canonical terminal 直达计数）。
 *
 * 红先证（反事实断言，见各 `RED` 用例）：期望错误行为必须抛 AssertionError，证明判据非恒真。
 */
import { beforeEach, describe, expect, it } from 'vitest'

import {
  getCanonicalTerminalMetrics,
  ingestCanonicalTerminal,
  mapCanonicalTerminal,
  readCanonicalRunStartSeq,
  resetCanonicalTerminalMetrics,
  subagentStateRegistry,
  SubagentStateRegistry
} from '../subagentState'

// ============ V2 SessionStateView / TerminalView 夹具（形状对齐 public/terminal 1.1.0） ============

const baseTerminal = (overrides: Record<string, unknown> = {}): Record<string, unknown> => ({
  schema_version: '1.1.0',
  session_id: 'ses_d6',
  status: 'confirmed',
  transaction_id: 'tx-d6-1',
  terminal_id: 'term-d6-1',
  terminal_event_id: 'evt-d6-1',
  reason: 'completed',
  cause: null,
  error_code: null,
  forced: false,
  accepted_at: '2026-11-26T09:00:00Z',
  terminal_at: '2026-11-26T09:00:01Z',
  confirmed_at: '2026-11-26T09:00:02Z',
  seq: 7,
  fencing_token: 3,
  run_start_seq: 5,
  scope: {
    kind: 'node',
    digest: 'sha256:abcdef01',
    targets_total: 1,
    confirmed: 1,
    failed: 0,
    missing: 0,
    targets: [{ id: 'n1', status: 'confirmed' }]
  },
  cascade: { policy: 'all_in_scope', ordering: 'independent', complete: true },
  integrity: 'verified',
  confirmed: true,
  source: 'kernel',
  stale: false,
  observed_at: '2026-11-26T09:00:03Z',
  ...overrides
})

const baseView = (
  termOverrides: Record<string, unknown> = {},
  viewOverrides: Record<string, unknown> = {}
): Record<string, unknown> => ({
  schema_version: '1.1.0',
  session_id: 'ses_d6',
  state_seq: 7,
  run_start_seq: 5,
  state: 'terminal',
  active: false,
  active_executor: null,
  last_event_seq: 7,
  last_event_id: 'evt-d6-1',
  terminal: baseTerminal(termOverrides),
  terminal_confirmed: true,
  accepted_at: '2026-11-26T09:00:00Z',
  confirmed_at: '2026-11-26T09:00:02Z',
  fencing_token: 3,
  lease_valid: true,
  unavailable_reason: null,
  source: 'kernel',
  stale: false,
  observed_at: '2026-11-26T09:00:03Z',
  ...viewOverrides
})

const runningView = (runStartSeq: number): Record<string, unknown> =>
  baseView(
    {
      status: 'none',
      confirmed: false,
      integrity: 'unverified',
      reason: null,
      seq: null,
      terminal_id: null,
      terminal_event_id: null,
      transaction_id: null,
      confirmed_at: null,
      run_start_seq: runStartSeq
    },
    { state: 'running', active: true, terminal_confirmed: false, run_start_seq: runStartSeq }
  )

const makeReg = (now = () => 1_000_000) => new SubagentStateRegistry({ now })

// ============ 1. 纯映射（reason → 终态目标；fail-closed） ============

describe('D6 mapCanonicalTerminal（V2 terminal → 终态目标；fail-closed）', () => {
  it('reason=completed → succeeded；failed → failed(error)；interrupted → cancelled', () => {
    expect(mapCanonicalTerminal(baseView({ reason: 'completed' }))?.to).toBe('succeeded')

    const failed = mapCanonicalTerminal(baseView({ reason: 'failed' }))
    expect(failed?.to).toBe('failed')
    expect(failed?.failureKind).toBe('error')

    expect(mapCanonicalTerminal(baseView({ reason: 'interrupted' }))?.to).toBe('cancelled')
  })

  it('映射携带 run 身份（rs<run_start_seq>）与 provenance 证据（id=terminal_event_id）', () => {
    const m = mapCanonicalTerminal(baseView())
    expect(m?.runStartSeq).toBe(5)
    expect(m?.runId).toBe('rs5')
    expect(m?.terminalSeq).toBe(7)
    expect(m?.evidence).toMatchObject({ kind: 'action_receipt', id: 'evt-d6-1', source: 'canonical_terminal' })
  })

  it('fail-closed：非 confirmed / compat / reason=null / 缺位 / 形状漂移 → null', () => {
    expect(mapCanonicalTerminal(baseView({ status: 'pending' }))).toBeNull()
    expect(mapCanonicalTerminal(baseView({ confirmed: false }))).toBeNull()
    expect(mapCanonicalTerminal(baseView({ integrity: 'unverified' }))).toBeNull()
    // 契约：bridge_compat 不得声称 confirmed（防第二真相）。
    expect(mapCanonicalTerminal(baseView({ source: 'bridge_compat' }))).toBeNull()
    // reason=null 不是语义终态。
    expect(mapCanonicalTerminal(baseView({ reason: null }))).toBeNull()
    // 缺 terminal / 非对象。
    expect(mapCanonicalTerminal({ ...baseView(), terminal: null })).toBeNull()
    expect(mapCanonicalTerminal(null)).toBeNull()
    expect(mapCanonicalTerminal('nope')).toBeNull()

    // RED 反事实：形状漂移却仍产出终态 ⇒ 本断言必须抛（判据非恒真）。
    const drifted = mapCanonicalTerminal(baseView({ confirmed: false }))
    expect(() => expect(drifted).not.toBeNull()).toThrow()
  })

  it('run_start_seq：顶层优先、终端视图兜底；null 不得当 0', () => {
    expect(readCanonicalRunStartSeq(baseView())).toBe(5)
    expect(readCanonicalRunStartSeq(baseView({}, { run_start_seq: 9 }))).toBe(9)
    // 顶层缺失 → 终端视图兜底
    const noTop = baseView({ run_start_seq: 4 }, { run_start_seq: null })
    expect(readCanonicalRunStartSeq(noTop)).toBe(4)
    // 双缺 → null（不得当 0）
    const missing = baseView({ run_start_seq: null }, { run_start_seq: null })
    expect(readCanonicalRunStartSeq(missing)).toBeNull()
    expect(() => expect(readCanonicalRunStartSeq(missing)).toBe(0)).toThrow()
  })
})

// ============ 2. 注入 terminal → terminal（非 settling） ============

describe('D6 ingestCanonicalTerminal：注入 terminal → 终态（非 settling）', () => {
  it('running + canonical terminal ⇒ succeeded；project().isTerminal=true；isRunning=false', () => {
    const reg = makeReg()
    reg.observeCanonicalRun('c1', 5)
    reg.driveTo('c1', 'running')
    const r = reg.ingestCanonicalTerminal('c1', baseView())
    expect(r.accepted).toBe(true)
    expect(r.reason).toBe('accepted')
    expect(reg.get('c1').state).toBe('succeeded')
    expect(reg.project('c1').isTerminal).toBe(true)
    expect(reg.project('c1').isRunning).toBe(false)
  })

  it('对外投影不发生 settling 停留：订阅者只看得到终态，看不到 settling', () => {
    const reg = makeReg()
    reg.observeCanonicalRun('c1', 5)
    reg.driveTo('c1', 'running')
    const seen: string[] = []
    const off = reg.subscribe((rec) => seen.push(rec.state))
    reg.ingestCanonicalTerminal('c1', baseView())
    off()
    // 器械自检：后继观测确实发生（订阅者收到终态）。
    expect(seen, '器械自检：订阅者必须收到终态通知').toContain('succeeded')
    expect(seen).not.toContain('settling')
    // RED 反事实：若实现把 settling 暴露给订阅者，则本断言必抛。
    expect(() => expect(seen).toContain('settling')).toThrow()
  })

  it('blocked + canonical terminal ⇒ 终态（不暴露 blocked→settling 的中间投影）', () => {
    const reg = makeReg()
    reg.observeCanonicalRun('c1', 5)
    reg.driveTo('c1', 'running')
    reg.driveTo('c1', 'blocked')
    const seen: string[] = []
    const off = reg.subscribe((rec) => seen.push(rec.state))
    reg.ingestCanonicalTerminal('c1', baseView({ reason: 'failed' }))
    off()
    expect(reg.get('c1').state).toBe('failed')
    expect(seen).not.toContain('settling')
  })
})

// ============ 3. runId 门（旧 run 不封新 run） ============

describe('D6 runId 门：旧 run 的 terminal 不得封新 run', () => {
  it('新 run 证据先生效 ⇒ 旧 run terminal 被拒（state 保持 running）', () => {
    const reg = makeReg()
    // 先注入新 run 证据（run_start_seq=5，state=running）——只登记 run，不结算。
    const obs = reg.ingestCanonicalTerminal('c1', runningView(5))
    expect(obs.reason).toBe('not_terminal')
    expect(reg.observedRunStartSeq('c1')).toBe(5)
    reg.driveTo('c1', 'running')

    // 旧 run 的 terminal（run_start_seq=3，seq=3）迟到 ⇒ runId 门拒绝。
    const old = reg.ingestCanonicalTerminal(
      'c1',
      baseView({ run_start_seq: 3, seq: 3, terminal_event_id: 'evt-old' }, { run_start_seq: 3 })
    )
    expect(old.accepted).toBe(false)
    expect(old.reason).toBe('rejected_old_run')
    expect(reg.get('c1').state).toBe('running')
    expect(reg.project('c1').isTerminal).toBe(false)

    // RED 反事实：旧 run 把新 run 结算为终态 ⇒ 必须抛。
    expect(() => expect(reg.get('c1').state).toBe('succeeded')).toThrow()

    // 新 run 的 terminal（run_start_seq=5）⇒ 接受。
    const fresh = reg.ingestCanonicalTerminal('c1', baseView({ run_start_seq: 5, seq: 7 }))
    expect(fresh.accepted).toBe(true)
    expect(reg.get('c1').state).toBe('succeeded')
  })

  it('同视图内 terminal.seq < run_start_seq（旧 run 残留）⇒ rejected_stale_seq', () => {
    const reg = makeReg()
    reg.observeCanonicalRun('c1', 8)
    reg.driveTo('c1', 'running')
    const stale = reg.ingestCanonicalTerminal(
      'c1',
      // run 起点 8，但 terminal.seq=6（落在上一 run）
      baseView({ run_start_seq: 8, seq: 6 }, { run_start_seq: 8 })
    )
    expect(stale.accepted).toBe(false)
    expect(stale.reason).toBe('rejected_stale_seq')
    expect(reg.get('c1').state).toBe('running')
  })

  it('只有旧 terminal（先到）⇒ 作为当时当前 run 接受（runId 门只拒已过时 run）', () => {
    const reg = makeReg()
    reg.driveTo('c1', 'running')
    const first = reg.ingestCanonicalTerminal(
      'c1',
      baseView({ run_start_seq: 3, seq: 3, terminal_event_id: 'evt-r3' }, { run_start_seq: 3 })
    )
    expect(first.accepted).toBe(true)
    expect(reg.get('c1').state).toBe('succeeded')
  })
})

// ============ 4. run 标识缺失 → fail-closed ============

describe('D6 缺 run 标识：fail-closed（不得静默放行）', () => {
  it('run_start_seq 全缺 ⇒ rejected_missing_run；不结算（保持 running）', () => {
    const reg = makeReg()
    reg.driveTo('c1', 'running')
    const r = reg.ingestCanonicalTerminal('c1', baseView({ run_start_seq: null }, { run_start_seq: null }))
    expect(r.accepted).toBe(false)
    expect(r.reason).toBe('rejected_missing_run')
    expect(reg.get('c1').state).toBe('running')
    expect(reg.canonicalTerminalMetrics().rejectedMissingRun).toBe(1)
  })
})

// ============ 5. 形状漂移（12/14 字段）→ fail-closed ============

describe('D6 形状漂移（12/14 字段）→ fail-closed（不冒充终态）', () => {
  it('缺失 2 个必需字段 ⇒ parse_failed，状态不变', () => {
    const reg = makeReg()
    reg.driveTo('c1', 'running')
    // 从完整 14 字段标记集移除 2 个（transaction_id + fencing_token）→ 12/14。
    const r = reg.ingestCanonicalTerminal('c1', baseView({ transaction_id: null, fencing_token: null }))
    expect(r.accepted).toBe(false)
    expect(r.reason).toBe('parse_failed')
    expect(reg.get('c1').state).toBe('running')
    expect(reg.canonicalTerminalMetrics().parseFailed).toBe(1)
    // RED 反事实：形状漂移却仍落终态 ⇒ 必须抛。
    expect(() => expect(reg.get('c1').state).toBe('succeeded')).toThrow()
  })
})

// ============ 6. fast_terminal 指标 ============

describe('D6 fast_terminal 指标（canonical terminal 直达计数）', () => {
  let reg: SubagentStateRegistry
  beforeEach(() => {
    reg = makeReg()
    reg.resetCanonicalTerminalMetrics()
  })

  it('接受 canonical terminal 后 fastTerminal>0；拒绝分桶各自计数', () => {
    reg.observeCanonicalRun('ok', 5)
    reg.driveTo('ok', 'running')
    reg.ingestCanonicalTerminal('ok', baseView())

    reg.driveTo('old', 'running')
    reg.observeCanonicalRun('old', 9)
    reg.ingestCanonicalTerminal('old', baseView({ run_start_seq: 4, seq: 4 }, { run_start_seq: 4 }))

    reg.driveTo('missing', 'running')
    reg.ingestCanonicalTerminal('missing', baseView({ run_start_seq: null }, { run_start_seq: null }))

    const m = reg.canonicalTerminalMetrics()
    expect(m.fastTerminal).toBe(1)
    expect(m.rejectedOldRun).toBe(1)
    expect(m.rejectedMissingRun).toBe(1)
    // 器械自检 + 反事实：fast_terminal 必须 > 0。
    expect(m.fastTerminal).toBeGreaterThan(0)
    expect(() => expect(m.fastTerminal).toBe(0)).toThrow()
  })

  it('模块级单例导出可用（生产读取面）且计数可复位', () => {
    subagentStateRegistry.clear()
    resetCanonicalTerminalMetrics()
    subagentStateRegistry.observeCanonicalRun('singleton-d6', 5)
    subagentStateRegistry.driveTo('singleton-d6', 'running')
    const r = ingestCanonicalTerminal('singleton-d6', baseView())
    expect(r.accepted).toBe(true)
    expect(getCanonicalTerminalMetrics().fastTerminal).toBe(1)
    expect(subagentStateRegistry.get('singleton-d6').state).toBe('succeeded')
    subagentStateRegistry.clear()
  })
})

// ============ 7. 幂等 / 歧义 ============

describe('D6 幂等与终态纠歧', () => {
  it('重复投递同一 canonical terminal 幂等（保持终态，不抛）', () => {
    const reg = makeReg()
    reg.observeCanonicalRun('c1', 5)
    reg.driveTo('c1', 'running')
    expect(reg.ingestCanonicalTerminal('c1', baseView()).accepted).toBe(true)
    expect(reg.ingestCanonicalTerminal('c1', baseView()).accepted).toBe(true)
    expect(reg.get('c1').state).toBe('succeeded')
  })

  it('终态自 succeeded 收到 failed/interrupted 冲突（无合法重置边）⇒ terminal_conflict', () => {
    const reg = makeReg()
    reg.observeCanonicalRun('c1', 5)
    reg.driveTo('c1', 'running')
    reg.ingestCanonicalTerminal('c1', baseView({ reason: 'completed' }))
    const conflict = reg.ingestCanonicalTerminal(
      'c1',
      baseView({ reason: 'interrupted', terminal_event_id: 'evt-d6-2' })
    )
    expect(conflict.accepted).toBe(false)
    expect(conflict.reason).toBe('terminal_conflict')
    expect(reg.get('c1').state).toBe('succeeded')
  })
})
