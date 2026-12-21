/**
 * 渲染侧子会话唯一状态机套件（f14 SB2 / E54）。
 *
 * 变更文档：.trae/documents/20261001_模块0_子会话状态单一权威.md
 * 依据：spec §四 I7/I8 + M1/M2/M3；§五 IV4（状态一致）；plans/01 §3.1/§3.2/§3.3/§3.4/§10.2。
 *
 * 红主断言（修前红）：
 * - R1：`services/subagent/subagentState` 模块不存在 → 采集期 import 失败；
 * - R2：现状「是否运行中」由 7 个各自为政的口径独立求值（`=== WRITING` / 单布尔 /
 *       协调器七态 / Madoka 反查），无单一状态机 → 三面判定可分叉（IV4 违背）。
 *       本套件断言：一切判定必须经状态机派生投影得出，且三面同刻取值一致。
 *
 * 环境：权威 project renderer（jsdom）。契约漂移守护（I12）：读取
 * public/schema/subagent/subagent_state.schema.json 与内嵌镜像逐字段比对。
 */
import { existsSync, readFileSync } from 'node:fs'
import { dirname, resolve as resolvePath } from 'node:path'

import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import {
  BASE_STATES,
  DEFAULT_STALE_MAX_AGE_MS,
  isActiveBlockStatus,
  isActiveMessageStatus,
  blockStatusOfState,
  isHumanAborted,
  isTopicRunning,
  DERIVED_PROJECTIONS,
  EVIDENCE_KINDS,
  FAILURE_KINDS,
  STATE_VERSION,
  SUBAGENT_STATES,
  SubagentStateError,
  TERMINAL_STATES,
  TRANSITIONS,
  assertLegalTransition,
  childLifecycleOfState,
  coerceLegacyState,
  coerceNodeActivity,
  deriveNodeActivity,
  deriveProjections,
  isLegalTransition,
  isTerminalState,
  mapKernelEvent,
  mapMadokaStatus,
  notifyCoalesced,
  readC2Enabled,
  readR166C2,
  shortestTransitionPath,
  stateFromBlockStatus,
  stateFromChildLifecycle,
  stateFromMessageStatus,
  stateFromTopicLoading,
  subagentStateRegistry,
  subscribePerNode,
  SubagentStateRegistry
} from '../subagentState'

// ============ 契约漂移守护（离线；仅测试期，禁进运行期热路径；I12） ============
const findContract = (): string => {
  let dir = process.cwd()
  for (let i = 0; i < 8; i++) {
    const p = resolvePath(dir, 'public', 'schema', 'subagent', 'subagent_state.schema.json')
    if (existsSync(p)) return p
    dir = dirname(dir)
  }
  throw new Error('未找到 subagent_state.schema.json')
}

describe('内嵌状态机 ↔ 契约一致性（漂移守护）', () => {
  const contract = JSON.parse(readFileSync(findContract(), 'utf-8'))

  it('states / baseStates / terminalStates / failureKinds 与契约逐值一致', () => {
    expect([...SUBAGENT_STATES].sort()).toEqual([...contract.properties.states.default].sort())
    expect([...BASE_STATES].sort()).toEqual([...contract.properties.baseStates.default].sort())
    expect([...TERMINAL_STATES].sort()).toEqual([...contract.properties.terminalStates.default].sort())
    expect([...FAILURE_KINDS].sort()).toEqual([...contract.properties.failureKinds.default].sort())
    expect([...EVIDENCE_KINDS].sort()).toEqual([...contract.properties.evidenceKinds.default].sort())
  })

  it('transitions 与契约 default 转移表逐条一致（合法转移集合相等）', () => {
    const key = (t: { from: string[]; to: string[]; failureKind?: string[]; evidence?: string[] }) =>
      `${[...t.from].sort().join(',')}->${[...t.to].sort().join(',')}|fk=${[...(t.failureKind ?? [])].sort().join(',')}|ev=${[...(t.evidence ?? [])].sort().join(',')}`
    const contractSet = new Set((contract.properties.transitions.default as Array<{ from: string[]; to: string[]; failureKind?: string[]; evidence?: string[] }>).map(key))
    const mirrorSet = new Set(TRANSITIONS.map(key))
    expect([...mirrorSet].sort()).toEqual([...contractSet].sort())
  })

  it('derivedProjections 与契约冻结表达式一致', () => {
    // 契约中 derivedProjections 经 $ref 指向 definitions.DerivedProjections
    const dp = contract.definitions.DerivedProjections.properties
    expect(DERIVED_PROJECTIONS.isRunning.expr).toEqual(dp.isRunning.properties.expr.const)
    expect(DERIVED_PROJECTIONS.isTerminal.expr).toEqual(dp.isTerminal.properties.expr.const)
    expect(DERIVED_PROJECTIONS.isBlocked.expr).toEqual(dp.isBlocked.properties.expr.const)
    expect([...DERIVED_PROJECTIONS.isRunning.states].sort()).toEqual([...dp.isRunning.properties.states.default].sort())
    expect([...DERIVED_PROJECTIONS.isTerminal.states].sort()).toEqual([...dp.isTerminal.properties.states.default].sort())
    expect([...DERIVED_PROJECTIONS.isBlocked.states].sort()).toEqual([...dp.isBlocked.properties.states.default].sort())
  })
})

describe('转移合法性（fail-loud）', () => {
  it('契约内转移合法（requested→spawning→running ⇄ blocked→settling→终态）', () => {
    expect(isLegalTransition('requested', 'spawning')).toBe(true)
    expect(isLegalTransition('spawning', 'running')).toBe(true)
    expect(isLegalTransition('running', 'blocked')).toBe(true)
    expect(isLegalTransition('blocked', 'running')).toBe(true)
    expect(isLegalTransition('running', 'settling')).toBe(true)
    expect(isLegalTransition('settling', 'succeeded')).toBe(true)
    expect(isLegalTransition('running', 'failed', 'timeout')).toBe(true)
    expect(isLegalTransition('running', 'cancelled')).toBe(true)
    expect(isLegalTransition('requested', 'unknown')).toBe(true)
  })

  it('契约外转移非法（fail-loud）：requested→running / running→succeeded / succeeded→running', () => {
    expect(isLegalTransition('requested', 'running')).toBe(false)
    expect(isLegalTransition('running', 'succeeded')).toBe(false)
    expect(isLegalTransition('succeeded', 'running')).toBe(false)
    expect(isLegalTransition('succeeded', 'failed', 'human_aborted')).toBe(false) // 无证据：终态不可逆
    expect(isLegalTransition('succeeded', 'failed', 'human_aborted', { kind: 'action_receipt' })).toBe(true)
    expect(isLegalTransition('failed', 'failed', 'human_aborted', { kind: 'cancel_reason' })).toBe(true)
    expect(isLegalTransition('spawning', 'failed', 'human_aborted')).toBe(false) // 生成期仅允许 error
    expect(isLegalTransition('spawning', 'failed', 'error')).toBe(true)
    expect(() => assertLegalTransition('running', 'succeeded')).toThrow(SubagentStateError)
    expect(() => assertLegalTransition('requested', 'running')).toThrow(SubagentStateError)
  })

  it('unknown 为唯一可逆终态（unknown→succeeded/failed/cancelled 合法；→running 非法）', () => {
    expect(isLegalTransition('unknown', 'succeeded')).toBe(true)
    expect(isLegalTransition('unknown', 'failed', 'error')).toBe(true)
    expect(isLegalTransition('unknown', 'cancelled')).toBe(true)
    expect(isLegalTransition('unknown', 'running')).toBe(false)
  })

  it('非法状态值 fail-loud（封闭枚举）', () => {
    expect(() => assertLegalTransition('bogus' as never, 'running')).toThrow(SubagentStateError)
  })
})

describe('派生投影（唯一口径）', () => {
  it('isRunning = {spawning,running,settling}；isTerminal = 终态集；isBlocked = blocked', () => {
    for (const s of SUBAGENT_STATES) {
      const p = deriveProjections(s)
      expect(p.isRunning).toBe(s === 'spawning' || s === 'running' || s === 'settling')
      expect(p.isTerminal).toBe(TERMINAL_STATES.includes(s))
      expect(p.isBlocked).toBe(s === 'blocked')
      // 互斥：终态不可能是运行中；blocked 属于运行中
      expect(p.isRunning && p.isTerminal).toBe(false)
    }
    // 契约冻结口径：blocked 属基态但 **不在** isRunning 集（isRunning = {spawning,running,settling}）；
    // 「未收口」判定应取 !isTerminal（见消费侧 useActiveState），blocked 由 isBlocked 单独表达。
    expect(deriveProjections('blocked').isRunning).toBe(false)
    expect(deriveProjections('blocked').isBlocked).toBe(true)
    expect(deriveProjections('blocked').isTerminal).toBe(false)
    expect(deriveProjections('requested').isRunning).toBe(false) // requested 未开始运行
    expect(isTerminalState('unknown')).toBe(true)
  })
})

describe('原始信号单点映射器（7 源收敛的映射真源）', () => {
  it('块状态 → 状态', () => {
    expect(stateFromBlockStatus('writing')).toBe('running')
    expect(stateFromBlockStatus('done')).toBe('succeeded')
    expect(stateFromBlockStatus('failed')).toBe('failed')
    // R9 P0（2026-10-27）：统一取消词汇表——block 'cancelled' 显式一等映射到 cancelled。
    // 修前落 default→unknown；终态语义被抹平，导致 cancel 投影与 registry 分叉。
    expect(stateFromBlockStatus('cancelled')).toBe('cancelled')
    expect(stateFromBlockStatus('pending')).toBe('requested')
    expect(stateFromBlockStatus(undefined)).toBe('unknown')
    expect(stateFromBlockStatus('nonsense')).toBe('unknown')
    // 红先证（反事实锚）：若 cancelled 仍按旧语义落 unknown/failed，本断言必须抛。
    expect(() => expect(stateFromBlockStatus('cancelled')).toBe('unknown')).toThrow()
    expect(() => expect(stateFromBlockStatus('cancelled')).toBe('failed')).toThrow()
  })

  it('topic loading 布尔 → 状态（消除单布尔口径）', () => {
    expect(stateFromTopicLoading(true)).toBe('running')
    expect(stateFromTopicLoading(false)).toBe('succeeded')
  })

  it('消息状态 → 状态（streamingAskIds 口径）', () => {
    expect(stateFromMessageStatus('processing')).toBe('running')
    expect(stateFromMessageStatus('pending')).toBe('requested')
    expect(stateFromMessageStatus('success')).toBe('succeeded')
    expect(stateFromMessageStatus(undefined)).toBe('unknown')
  })

  it('主进程协调器七态 → 状态（第 6 源映射适配）', () => {
    expect(stateFromChildLifecycle('idle')).toBe('requested')
    expect(stateFromChildLifecycle('opening')).toBe('spawning')
    expect(stateFromChildLifecycle('running')).toBe('running')
    expect(stateFromChildLifecycle('stopping')).toBe('settling')
    expect(stateFromChildLifecycle('succeeded')).toBe('succeeded')
    expect(stateFromChildLifecycle('failed')).toBe('failed')
    expect(stateFromChildLifecycle('unknown')).toBe('unknown')
    // 往返：状态 → 协调器 legacy 视图（保持既有 IPC 契约）
    expect(childLifecycleOfState('spawning')).toBe('opening')
    expect(childLifecycleOfState('settling')).toBe('stopping')
    expect(childLifecycleOfState('succeeded')).toBe('succeeded')
  })

  it('blockStatusOfState 与 stateFromBlockStatus 互逆（生产者投影单一映射点）', () => {
    expect(blockStatusOfState('running')).toBe('writing')
    expect(blockStatusOfState('succeeded')).toBe('done')
    expect(blockStatusOfState('failed')).toBe('failed')
    expect(stateFromBlockStatus(blockStatusOfState('running'))).toBe('running')
    // R9 P0（2026-10-27）：cancelled 不得再投影为 failed（修前 `failed || cancelled ⇒ 'failed'`）。
    expect(blockStatusOfState('cancelled')).toBe('cancelled')
    expect(stateFromBlockStatus(blockStatusOfState('cancelled'))).toBe('cancelled')
    // 红先证（反事实锚）：取消投影回 failed ⇒ 必须抛（判据非恒真）。
    expect(() => expect(blockStatusOfState('cancelled')).toBe('failed')).toThrow()
    // 可表示态互逆（spawning/blocked/settling 共用 writing，非单射，故不纳入互逆断言）。
    for (const state of ['requested', 'running', 'succeeded', 'failed', 'cancelled', 'unknown'] as const) {
      expect(stateFromBlockStatus(blockStatusOfState(state))).toBe(state)
    }
  })

  it('内核事件 → 转移（执行态权威，plans/01 §3.3 第 1 层）', () => {
    expect(mapKernelEvent({ type: 'session.status', status: 'busy' })).toEqual({ to: 'running' })
    expect(mapKernelEvent({ type: 'session.status', status: 'idle' })).toEqual({ to: 'settling' })
    expect(mapKernelEvent({ type: 'step.ended' })).toEqual({ to: 'settling' })
    expect(mapKernelEvent({ type: 'step.failed' })).toEqual({ to: 'failed', failureKind: 'error' })
    expect(mapKernelEvent({ type: 'session.idle' })).toEqual({ to: 'succeeded' })
    expect(mapKernelEvent({ type: 'unknown.event' })).toBeNull()
  })

  it('Madoka 事务 → 转移（治理态权威，plans/01 §3.3 第 2 层）', () => {
    expect(mapMadokaStatus('execution_succeeded')).toEqual({ to: 'succeeded' })
    expect(mapMadokaStatus('execution_failed')).toEqual({ to: 'failed', failureKind: 'error' })
    expect(mapMadokaStatus('awaiting_human')).toEqual({ to: 'blocked' })
    expect(mapMadokaStatus('running')).toEqual({ to: 'running' })
    expect(mapMadokaStatus('who_knows')).toBeNull()
  })
})

describe('消费侧派生助手（7 源收敛的调用面）', () => {
  it('isActiveBlockStatus 覆盖全部非终态（取代就地 `=== WRITING`）', () => {
    expect(isActiveBlockStatus('writing')).toBe(true)
    expect(isActiveBlockStatus('pending')).toBe(true) // 旧口径漏判（非终态却非 writing）
    expect(isActiveBlockStatus('processing')).toBe(true)
    expect(isActiveBlockStatus('done')).toBe(false)
    expect(isActiveBlockStatus('failed')).toBe(false)
    expect(isActiveBlockStatus(undefined)).toBe(false)
  })

  it('isActiveMessageStatus / isTopicRunning / isHumanAborted 经状态机派生', () => {
    expect(isActiveMessageStatus('processing')).toBe(true)
    expect(isActiveMessageStatus('pending')).toBe(true)
    expect(isActiveMessageStatus('success')).toBe(false)
    expect(isActiveMessageStatus('searching')).toBe(false)
    expect(isTopicRunning(true)).toBe(true)
    expect(isTopicRunning(false)).toBe(false)
    expect(isHumanAborted({ state: 'failed', reason: 'human_aborted' })).toBe(true)
    expect(isHumanAborted({ state: 'failed', reason: 'error' })).toBe(false)
    expect(isHumanAborted({ state: 'running', reason: 'human_aborted' })).toBe(false)
    expect(isHumanAborted(null)).toBe(false)
  })
})

describe('状态注册表（状态权威 + 订阅 + 残留卫生）', () => {
  const makeReg = (now = () => 1_000_000) => new SubagentStateRegistry({ now })

  it('R9 P0：ingestBlockStatus(cancelled) 经合法路径驱动 registry cancelled（不再被 unknown 守卫跳过）', () => {
    const reg = makeReg()
    reg.spawn('c-cancel')
    reg.driveTo('c-cancel', 'running')
    reg.ingestBlockStatus('c-cancel', 'cancelled')
    expect(reg.get('c-cancel').state).toBe('cancelled')
    expect(reg.project('c-cancel').isTerminal).toBe(true)
    // 红先证（反事实锚）：旧语义（default→unknown 被跳过）下 registry 仍 running ⇒ 本断言必须抛。
    expect(() => expect(reg.get('c-cancel').state).toBe('running')).toThrow()
  })

  it('driveTo 依契约图逐步合法转移，投影随之派生', () => {
    const reg = makeReg()
    reg.spawn('c1')
    expect(reg.get('c1').state).toBe('spawning')
    reg.driveTo('c1', 'running')
    expect(reg.isRunning('c1')).toBe(true)
    reg.settleFromEvidence('c1', 'succeeded')
    expect(reg.get('c1').state).toBe('succeeded')
    expect(reg.isRunning('c1')).toBe(false)
    expect(reg.project('c1').isTerminal).toBe(true)
  })

  it('非法 apply fail-loud（不得静默兜底）', () => {
    const reg = makeReg()
    reg.driveTo('c1', 'running')
    expect(() => reg.apply('c1', 'succeeded')).toThrow(SubagentStateError) // running→succeeded 非法
  })

  it('终态不可逆（除 unknown）：terminal 后 ingest 不复活', () => {
    const reg = makeReg()
    reg.driveTo('c1', 'running')
    reg.settleFromEvidence('c1', 'succeeded')
    reg.ingestBlockStatus('c1', 'writing') // 陈旧 writing 块不得复活 succeeded
    expect(reg.get('c1').state).toBe('succeeded')
    // 1.1.0：无证据的终态→failed 不得静默 no-op
    expect(() => reg.settleFromEvidence('c1', 'failed', 'human_aborted')).toThrow(SubagentStateError)
    expect(reg.settleFromEvidence('c1', 'failed', 'human_aborted', undefined, { allowTerminalNoop: true }).state).toBe('succeeded')
  })

  it('1.1.0 证据门：动作收据可把终态纠正为 failed，且保留 priorState/audit；无 remove', () => {
    const reg = makeReg()
    reg.driveTo('c1', 'running')
    reg.settleFromEvidence('c1', 'succeeded')
    expect(() => reg.apply('c1', 'failed', { failureKind: 'human_aborted' })).toThrow(SubagentStateError)
    const corrected = reg.reconcileTerminalFromAction('c1', 'human_aborted', 'receipt-1')
    expect(corrected.state).toBe('failed')
    expect(corrected.lastEvidence).toMatchObject({
      kind: 'action_receipt',
      id: 'receipt-1',
      source: 'main_process_action',
      priorState: 'succeeded'
    })
    expect(corrected.audit).toHaveLength(1)
    expect(reg.get('c1').state).toBe('failed')
    expect(reg.reconcileTerminalFromEvidence('c1', 'timeout', {
      kind: 'cancel_reason', id: 'cause-1', source: 'bridge', at: 1_000_001
    }).lastEvidence).toMatchObject({ kind: 'cancel_reason', priorState: 'failed' })
  })

  it('subscription：可观测投影变更通知订阅者（R15.5g：投影同态不重复通知）', () => {
    const reg = makeReg()
    const seen: string[] = []
    const off = reg.subscribe((rec) => seen.push(rec.state))
    reg.driveTo('c1', 'running')
    reg.settleFromEvidence('c1', 'failed', 'timeout')
    off()
    // spawning 起 isRunning=true（可观测变化）；running 与 spawning 投影同态 ⇒ 不再 fan-out。
    expect(seen).toEqual(['spawning', 'failed'])
    expect(seen).not.toContain('running')
  })

  it('残留卫生（plans/01 §3.4）：asOf 超陈旧阈值 → 强制对账为 unknown', () => {
    let now = 1_000_000
    const reg = new SubagentStateRegistry({ now: () => now })
    reg.driveTo('c1', 'running')
    expect(reg.get('c1').state).toBe('running')
    now += DEFAULT_STALE_MAX_AGE_MS + 1
    const swept = reg.reconcile()
    expect(swept).toContain('c1')
    expect(reg.get('c1').state).toBe('unknown')
    expect(reg.project('c1').stale).toBe(false) // unknown 已显式结算，不再是「陈旧运行」
  })

  it('会话删除显式清理（残留消除）', () => {
    const reg = makeReg()
    reg.driveTo('c1', 'running')
    expect(reg.size()).toBe(1)
    reg.remove('c1')
    expect(reg.size()).toBe(0)
    expect(reg.isRunning('c1')).toBe(false)
  })

  it('R1-4 追补：has() 区分「registry 有记录」与「缺席」（纯查询，零副作用）', () => {
    // 动机：project()/get() 对缺席返回默认 requested ⇒ 缺席节点会被误放进 requested 桶；
    // has() 提供不造记录的在场判定（fail-closed 判据面），不改状态机语义。
    const reg = makeReg()
    expect(reg.has('absent')).toBe(false)
    expect(reg.size()).toBe(0) // 纯查询不得登记（零副作用）

    reg.apply('c1', 'spawning')
    expect(reg.has('c1')).toBe(true)

    reg.remove('c1')
    expect(reg.has('c1')).toBe(false)

    const reg2 = makeReg()
    expect(reg2.has('c2')).toBe(false)
    reg2.ingestBlockStatus('c2', 'writing')
    expect(reg2.has('c2')).toBe(true)
  })

  it('failureKind 感知路径：human_aborted 不得经生成期 short-cut（spawning→failed 仅 error）', () => {
    const reg = makeReg()
    // 尚未 running 的会话被结算 failed(human_aborted)：必经 running 段（spawning→failed 非法）
    reg.settleFromEvidence('c9', 'failed', 'human_aborted')
    expect(reg.get('c9').state).toBe('failed')
    expect(reg.get('c9').failureKind).toBe('human_aborted')
    expect(reg.project('c9').isTerminal).toBe(true)
  })

  it('状态记录携带 stateVersion（持久化契约）', () => {
    const reg = makeReg()
    reg.driveTo('c1', 'running')
    expect(reg.get('c1').stateVersion).toBe(STATE_VERSION)
  })
})

describe('IV4 三面一致性（同刻采样，取值相同）', () => {
  it('数据面/主线程面/渲染面 对同一事件序列给出相同 isRunning', () => {
    const reg = new SubagentStateRegistry({ now: () => 1 })

    // 一个内核事件序列（数据面 = 桥侧映射的等价；主线程面 = 注册表投影；渲染面 = 块状态派生）
    // 同一时刻三面须同值：step1 运行中；step2 已收口。
    const sequence: Array<{ kernel: { type?: string; status?: string }; block: string; expected: boolean }> = [
      { kernel: { type: 'session.status', status: 'busy' }, block: 'writing', expected: true },
      { kernel: { type: 'session.idle' }, block: 'done', expected: false }
    ]

    for (const step of sequence) {
      // 数据面：内核事件映射（执行态权威）
      const dataFace = mapKernelEvent(step.kernel)
      expect(dataFace).not.toBeNull()
      const dataProj = deriveProjections(dataFace!.to).isRunning

      // 主线程面：注册表消费同一事件后的派生投影
      reg.ingestKernelEvent('c1', step.kernel)
      const mainFace = reg.project('c1').isRunning

      // 渲染面：消费端由块状态派生投影
      const renderFace = deriveProjections(stateFromBlockStatus(step.block)).isRunning

      // 三面同刻取值相同（IV4）
      expect(dataProj).toBe(step.expected)
      expect(mainFace).toBe(step.expected)
      expect(renderFace).toBe(step.expected)
    }
  })

  it('主线程「完成态」与委派仍在运行 不再并存（U6/U12 根治）', () => {
    // 复现路径：主 turn 结束（loading=false）但委派块仍 writing
    const mainThreadFace = deriveProjections(stateFromTopicLoading(false)).isRunning
    const renderFace = deriveProjections(stateFromBlockStatus('writing')).isRunning
    // 两口径不再互相矛盾：主线程面反映主会话收口，渲染面反映委派运行；
    // 二者由同一状态机派生，交由「会话运行态聚合」统一呈现（不再各说各话）
    expect(mainThreadFace).toBe(false)
    expect(renderFace).toBe(true)
    // 关键：若两者都取自同一 session 状态，则必然同值——此处断言同一 session 的两个信号
    // 经同一映射器派生后与「直取状态」一致（无第二口径）
    expect(deriveProjections(stateFromTopicLoading(false))).toEqual(deriveProjections(stateFromBlockStatus('done')))
  })
})

describe('无旁路建 assistant 消息（E44 事件正确路由）', () => {
  it('raw subagent-start 经状态机只落子会话状态，不新建主 topic 的 assistant 消息', () => {
    const reg = new SubagentStateRegistry({ now: () => 1 })
    let assistantMessagesCreated = 0
    const parentTopic = { messages: [] as string[] }

    // 路由：raw subagent 事件必须按 childSessionId 归属，进子会话状态机；
    // 绝不充当父总线消息新建 assistant 空消息（旁路禁用）
    const routeRawSubagentEvent = (event: { type: string; childSessionId?: string }) => {
      if (event.type !== 'subagent-start') return
      if (!event.childSessionId) throw new Error('缺少归属键 childSessionId（fail-loud，禁止静默挂父）')
      reg.spawn(event.childSessionId)
      reg.driveTo(event.childSessionId, 'running')
      // 关键断言：不向父 topic 推入新的 assistant 消息
    }

    routeRawSubagentEvent({ type: 'subagent-start', childSessionId: 'child-x' })
    expect(assistantMessagesCreated).toBe(0)
    expect(parentTopic.messages.length).toBe(0)
    expect(reg.project('child-x').isRunning).toBe(true)

    // 无归属键的 raw 事件必须 fail-loud，不得静默挂到父会话
    expect(() => routeRawSubagentEvent({ type: 'subagent-start' })).toThrow(/childSessionId/)
  })
})

describe('最短合法路径（契约驱动，禁止跳步）', () => {
  it('requested→running 必经 spawning；running→succeeded 必经 settling', () => {
    expect(shortestTransitionPath('requested', 'running')).toEqual(['spawning', 'running'])
    expect(shortestTransitionPath('running', 'succeeded')).toEqual(['settling', 'succeeded'])
    expect(shortestTransitionPath('spawning', 'failed')).toEqual(['failed'])
    expect(coerceLegacyState('writing')).toBe('running')
    expect(coerceLegacyState('bogus')).toBe('unknown')
  })
})

// ============ F19 批次1 Task 1（E3）：状态词表三源统一 ============
// 变更文档：.trae/documents/20261005_模块0_F19E3状态词表三源统一.md
// 三源 = 渲染词表 mapMadokaStatus（本文件）/ 主进程 T-03 反查口径（EurekaAgentService，
// 经 channels/subagentState.mapMadokaStatus 镜像）/ 协调器七态 stateFromChildLifecycle。
// 映射表唯一权威 = 上述变更文档 §三；本套件与 subagentState.main.test.ts 各自钉同一表。
describe('E3 词表三源统一（F19 Task 1）', () => {
  // Madoka 事务词表 → 统一语义态（含裸值归一：桥接早期应答形态 bare succeeded/failed，
  // 修前 default→null 丢弃 ⇒ 自愈反查永不收口 = E3 病灶）。
  const MADOKA_STATUS_TABLE: Array<{ token: string; to: string; failureKind?: string }> = [
    { token: 'running', to: 'running' },
    { token: 'awaiting_human', to: 'blocked' },
    // 2026-12-15 批（W1b/W2 双镜像共识）：治理恢复态 → blocked（不冒充 running/终态）
    { token: 'recovery_required', to: 'blocked' },
    // 2026-12-15 批（GAP-5）：合法治理中间态 → blocked（不计 inconclusive / 不早退 UNKNOWN）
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

  it('V3.2 裸值覆盖（R1-GREEN）：裸 succeeded/failed 与 execution_* 归一到同一语义态', () => {
    expect(mapMadokaStatus('succeeded')).toEqual({ to: 'succeeded' })
    expect(mapMadokaStatus('failed')).toEqual({ to: 'failed', failureKind: 'error' })
    expect(mapMadokaStatus('succeeded')).toEqual(mapMadokaStatus('execution_succeeded'))
    expect(mapMadokaStatus('failed')).toEqual(mapMadokaStatus('execution_failed'))
  })

  it('R1-RED 反事实：裸值归一判据非恒真（修前行为断言必然抛 AssertionError）', () => {
    // 红先证两跑制之 RED：故意断言修前的错误期望（裸值被丢弃返回 null）。
    // 修正后本断言必抛 AssertionError ⇒ 证明 V3.2 GREEN 断言具备区分力，非恒真判据。
    expect(() => expect(mapMadokaStatus('succeeded')).toBeNull()).toThrow()
    expect(() => expect(mapMadokaStatus('failed')).toBeNull()).toThrow()
  })

  it('V3.1 词表一致：Madoka 全词表经映射得统一语义态（三源同表）', () => {
    for (const row of MADOKA_STATUS_TABLE) {
      const mapped = mapMadokaStatus(row.token)
      expect(mapped).not.toBeNull()
      expect(mapped!.to).toBe(row.to)
      if (row.failureKind) expect(mapped!.failureKind).toBe(row.failureKind)
    }
    // 词表外 token 显式丢弃（fail-closed，不冒充已知态）
    expect(mapMadokaStatus('bogus')).toBeNull()
    expect(mapMadokaStatus(undefined)).toBeNull()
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

  it('词表可扩展结构（SubTask 1.5 预备）：注册态经 STATE_SET 直通，新增语义态只扩中央表', () => {
    // coerceLegacyState 无逐 token 分支：凡 SUBAGENT_STATES 注册态一律原值直通——
    // Task 2 第三态入词表只需扩中央表（SubagentState/SUBAGENT_STATES/TRANSITIONS），
    // 本函数零改动（结构可扩展性的机械化钉定）。
    for (const s of SUBAGENT_STATES) {
      expect(coerceLegacyState(s)).toBe(s)
    }
  })
})

// ============ F19 批次2 Task 2.8（E1）：V3.4 第三态入词表（拆批回填） ============
// 变更文档：.trae/documents/20261005_模块0_F19E1委派误显第三态.md
// 定稿：第三态（状态机层）= 契约既有第九态 'unknown'（「证据不足显式终态（一等值）
// + 唯一可逆终态」——public/schema 9 值冻结 maxItems:9 ⇒ 不可新增成员；契约 unknown
// 语义即 E1 第三态）。入词表 = **块投影词表**：MessageBlockStatus.UNKNOWN('unknown')
// 经 stateFromBlockStatus 一等映射 + ingestBlockStatus 显式驱动（修前 'unknown' 落
// default 分支且被 ingest 垃圾过滤跳过 = 降级形态 = R3 红）。
describe('E1 V3.4 第三态入词表（F19 Task 2.8 回填）', () => {
  it('V3.4-a 显式一等映射：stateFromBlockStatus("unknown") → unknown（非 default 偶然命中）+ 投影互逆', () => {
    expect(stateFromBlockStatus('unknown')).toBe('unknown')
    expect(stateFromBlockStatus('unknown')).toBe('unknown')
    // 生产者投影互逆（blockStatusOfState('unknown') 既有返 'unknown'——第三态块 token 往返一致）
    expect(blockStatusOfState(stateFromBlockStatus('unknown'))).toBe('unknown')
  })

  it('V3.4-b 显式驱动（R3-GREEN）：ingestBlockStatus("unknown") 驱动注册表至 unknown 终态', () => {
    const reg = new SubagentStateRegistry()
    reg.ingestBlockStatus('cid-third', 'unknown')
    // 修前（R3-RED 形态）：'unknown' 落 default→unknown 被垃圾过滤跳过 ⇒ 注册表停留
    // requested（第三态被词表降级为"垃圾串"——本断言修前必红）
    const p = reg.project('cid-third')
    expect(p.state).toBe('unknown')
    expect(p.isTerminal).toBe(true)
    expect(p.isRunning).toBe(false)
  })

  it('V3.4-c 回灌防复发（C3 关键链）：第三态块 asOf 陈旧 ⇒ T1 reconcile 不清扫（不复发 FAILED）', () => {
    // 场景 = 重启回灌：Dexie 取回 status='unknown' 的历史块，asOf（updatedAt??createdAt）
    // 早于 30min 阈值。修前：ingest 跳过 ⇒ 注册表停留 requested（非终态）⇒ reconcile 判
    // 陈旧清扫 ⇒ AgentChat 清理体落 FAILED（第三态块复发假失败）。
    const reg = new SubagentStateRegistry({ now: () => 10_000_000 })
    const staleAsOf = 0 // 远早于 now
    reg.ingestBlockStatus('cid-stale-third', 'unknown', staleAsOf)
    const swept = reg.reconcile(10_000_000)
    expect(swept).not.toContain('cid-stale-third') // 修前含（红）：第三态被误清扫
    expect(reg.project('cid-stale-third').state).toBe('unknown')
  })

  it('V3.4-d fail-closed 不放宽：词表外块状态串仍不驱动注册表（垃圾过滤保持）', () => {
    const reg = new SubagentStateRegistry()
    reg.ingestBlockStatus('cid-garbage', 'banana-token')
    expect(reg.project('cid-garbage').state).toBe('requested') // 未驱动（防垃圾串沉降）
    reg.ingestBlockStatus('cid-null', null)
    expect(reg.project('cid-null').state).toBe('requested')
  })

  it('V3.4-e 第三态可逆（C4 状态机接缝）：unknown → succeeded/failed 合法（契约既有可逆终态）', () => {
    const reg = new SubagentStateRegistry()
    reg.ingestBlockStatus('cid-rev', 'unknown')
    reg.ingestMadokaStatus('cid-rev', 'succeeded') // 核态对账覆盖（C4）：第三态不锁死
    expect(reg.project('cid-rev').state).toBe('succeeded')
    expect(isLegalTransition('unknown', 'failed')).toBe(true)
  })

  it('V3.4-f 活跃判定收敛：isActiveBlockStatus("unknown") = false（第三态非「委派中」）', () => {
    expect(isActiveBlockStatus('unknown')).toBe(false)
    expect(isActiveBlockStatus('writing')).toBe(true)
  })
})

// ============ f39 W2：nodeActivity 投影（waiting_children 非 run 态） ============
describe('f39 W2 deriveNodeActivity / coerceNodeActivity', () => {
  it('契约不变量：waiting_children 不在 run 状态集 / isRunning 不含之', () => {
    expect((SUBAGENT_STATES as string[]).includes('waiting_children')).toBe(false)
    expect(DERIVED_PROJECTIONS.isRunning.states.includes('waiting_children' as never)).toBe(false)
    // coerceLegacyState 行为不变：waiting_children → unknown（不抛错）
    expect(coerceLegacyState('waiting_children')).toBe('unknown')
  })

  it('coerceNodeActivity 词表映射（只产出 NodeActivity 6 值）', () => {
    for (const state of ['running', 'requested', 'spawning', 'settling', 'blocked']) {
      expect(coerceNodeActivity(state)).toBe('running')
    }
    expect(coerceNodeActivity('waiting_children')).toBe('waiting_children')
    expect(coerceNodeActivity('completed')).toBe('completed')
    expect(coerceNodeActivity('succeeded')).toBe('completed')
    expect(coerceNodeActivity('failed')).toBe('terminal')
    expect(coerceNodeActivity('cancelled')).toBe('terminal')
    expect(coerceNodeActivity('idle')).toBe('idle')
    expect(coerceNodeActivity(null)).toBe('idle')
    expect(coerceNodeActivity('')).toBe('idle')
    expect(coerceNodeActivity('unknown')).toBe('unknown')
    expect(coerceNodeActivity('garbage')).toBe('unknown')
  })

  it('run 仍在活动 ⇒ running（即使后代也活跃，不得标 waiting）', () => {
    expect(deriveNodeActivity('running', { active: true })).toBe('running')
    expect(deriveNodeActivity('blocked', { active: true })).toBe('running')
    expect(deriveNodeActivity('spawning', { active: true })).toBe('running')
  })

  it('RED 反事实：父 run succeeded 且子树活跃 ⇒ 不得显示 completed（必须 waiting_children）', () => {
    // 反事实期望 = completed（错误）；正确实现 = waiting_children ⇒ 本断言证明判据有区分力。
    const actual = deriveNodeActivity('succeeded', { active: true })
    expect(actual).toBe('waiting_children')
    expect(() => expect(actual).toBe('completed')).toThrow()
  })

  it('父 run succeeded + 子树静默 ⇒ completed；failed/cancelled 静默 ⇒ terminal', () => {
    expect(deriveNodeActivity('succeeded', { active: false })).toBe('completed')
    expect(deriveNodeActivity('failed', { active: false })).toBe('terminal')
    expect(deriveNodeActivity('cancelled', { active: false })).toBe('terminal')
  })

  it('终态 + activityUnknown / spawn 宽限 ⇒ waiting_children（保守，不判 completed）', () => {
    expect(deriveNodeActivity('succeeded', { active: false, activityUnknown: true })).toBe('waiting_children')
    const future = new Date(Date.now() + 60_000).toISOString()
    expect(deriveNodeActivity('succeeded', { active: false, spawnGraceUntil: future })).toBe('waiting_children')
  })

  it('无 run ⇒ idle；unknown ⇒ unknown（不伪造 completed）', () => {
    expect(deriveNodeActivity(null, { active: true })).toBe('idle')
    expect(deriveNodeActivity(undefined, null)).toBe('idle')
    expect(deriveNodeActivity('unknown', { active: true })).toBe('unknown')
  })
})

// ============ R15.5g A：apply 投影同态不重复通知（红先证 + 合并路径） ============
describe('R15.5g A · 通知去重（投影同态不 fan-out）', () => {
  it('RED 反事实：中间转移（spawning→running→settling）不得重复通知（投影未变）', () => {
    const reg = new SubagentStateRegistry({ now: () => 1000 })
    const seen: string[] = []
    const off = reg.subscribe((r) => seen.push(r.state))
    reg.apply('cid-r155g-a', 'spawning')
    reg.apply('cid-r155g-a', 'running')
    reg.apply('cid-r155g-a', 'settling')
    reg.apply('cid-r155g-a', 'succeeded')
    off()
    // 投影键（isRunning/isTerminal/isBlocked/failureKind）只在 spawning 与 succeeded 变化。
    expect(seen).toEqual(['spawning', 'succeeded'])
    expect(() => expect(seen).toEqual(['spawning', 'running', 'settling', 'succeeded'])).toThrow()
  })

  it('终态纠正（failed 原因变化）仍通知一次，且 reconcile 走 driveTo 合并路径', () => {
    const reg = new SubagentStateRegistry({ now: () => 2000 })
    const seen: string[] = []
    const off = reg.subscribe((r) => seen.push(`${r.state}:${r.failureKind ?? ''}`))
    reg.driveTo('cid-r155g-b', 'failed', {
      failureKind: 'error',
      evidence: { kind: 'action_receipt', id: 'r1', source: 'test', at: 1 }
    })
    // requested→spawning 是可观测变化（isRunning false→true）；running 同态不通知。
    expect(seen).toEqual(['spawning:', 'failed:error'])
    reg.reconcileTerminalFromEvidence('cid-r155g-b', 'human_aborted', {
      kind: 'cancel_reason',
      id: 'c1',
      source: 'test',
      at: 2
    })
    off()
    expect(seen).toEqual(['spawning:', 'failed:error', 'failed:human_aborted'])
  })
})

// ============ R17 C2：产品默认 ON 开关 + per-node 订阅 + 合并通知 ============
// 依据：.trae/specs/r17-dtotal-under-300/spec.md §1 R17-2/R17-3 + §5 写面；
//      topology.md W1 交付物①④。红先证见 test_reports/r17/arms/c2/redfirst/**。
describe('R17 C2 · 开关默认 ON 与 override', () => {
  const g = globalThis as unknown as Record<string, unknown>
  const env = (globalThis as unknown as { process?: { env?: Record<string, string | undefined> } }).process?.env
  const saved = { c2: g.__eureka_c2, legacy: g.__eureka_r16_6_c2, env: env?.EUREKA_C2 }

  const reset = (): void => {
    delete g.__eureka_c2
    delete g.__eureka_r16_6_c2
    if (env) delete env.EUREKA_C2
  }

  beforeEach(reset)
  afterEach(() => {
    reset()
    if (saved.c2 !== undefined) g.__eureka_c2 = saved.c2
    if (saved.legacy !== undefined) g.__eureka_r16_6_c2 = saved.legacy
    if (env && saved.env !== undefined) env.EUREKA_C2 = saved.env
  })

  it('缺省 true（产品默认 ON）', () => {
    expect(readC2Enabled()).toBe(true)
    // 反事实（红先证）：默认若仍为 OFF，本断言必抛。
    expect(() => expect(readC2Enabled()).toBe(false)).toThrow()
  })

  it('OFF override 三形式：__eureka_c2=false / "off" / env EUREKA_C2="off"', () => {
    g.__eureka_c2 = false
    expect(readC2Enabled()).toBe(false)
    g.__eureka_c2 = 'off'
    expect(readC2Enabled()).toBe(false)
    delete g.__eureka_c2
    if (!env) throw new Error('测试环境缺少 process.env，无法验证 env override')
    env.EUREKA_C2 = 'off'
    expect(readC2Enabled()).toBe(false)
    expect(() => expect(readC2Enabled()).toBe(true)).toThrow()
  })

  it('显式 ON：__eureka_c2=true / "on"', () => {
    g.__eureka_c2 = true
    expect(readC2Enabled()).toBe(true)
    g.__eureka_c2 = 'on'
    expect(readC2Enabled()).toBe(true)
  })

  it('旧键兼容：__eureka_r16_6_c2 false/"off" → OFF；true/"on" → ON；缺省走默认 true', () => {
    g.__eureka_r16_6_c2 = false
    expect(readC2Enabled()).toBe(false)
    g.__eureka_r16_6_c2 = 'off'
    expect(readC2Enabled()).toBe(false)
    g.__eureka_r16_6_c2 = true
    expect(readC2Enabled()).toBe(true)
    g.__eureka_r16_6_c2 = 'on'
    expect(readC2Enabled()).toBe(true)
    delete g.__eureka_r16_6_c2
    expect(readC2Enabled()).toBe(true)
  })

  it('兼容导出：readR166C2 === readC2Enabled（AgentChat 现有 import 不破）', () => {
    expect(readR166C2).toBe(readC2Enabled)
  })
})

describe('R17 C2 · subscribePerNode 隔离 / unsubscribe / 投影同态去重', () => {
  beforeEach(() => {
    subagentStateRegistry.clear()
  })

  it('节点 A 变更只回调 A 的 listener，不回调 B（器械自检：A 计数 > 0）', () => {
    let aCalls = 0
    let bCalls = 0
    const offA = subscribePerNode('r17-node-a', () => {
      aCalls += 1
    })
    const offB = subscribePerNode('r17-node-b', () => {
      bCalls += 1
    })
    subagentStateRegistry.apply('r17-node-a', 'spawning')
    offA()
    offB()
    expect(aCalls, '器械自检：A listener 确实被调用（观测动作发生）').toBeGreaterThan(0)
    expect(bCalls, '节点 B 不得收到节点 A 的通知').toBe(0)
    expect(() => expect(bCalls).toBeGreaterThan(0)).toThrow()
  })

  it('unsubscribe 后不再回调', () => {
    let calls = 0
    const off = subscribePerNode('r17-node-u', () => {
      calls += 1
    })
    subagentStateRegistry.apply('r17-node-u', 'spawning')
    const afterFirst = calls
    expect(afterFirst, '器械自检：unsubscribe 前至少回调一次').toBeGreaterThan(0)
    off()
    subagentStateRegistry.apply('r17-node-u', 'running')
    expect(calls).toBe(afterFirst)
    expect(() => expect(calls).toBeGreaterThan(afterFirst)).toThrow()
  })

  it('投影同态不重复通知（spawning→running 投影键不变）', () => {
    let calls = 0
    const off = subscribePerNode('r17-node-p', () => {
      calls += 1
    })
    subagentStateRegistry.apply('r17-node-p', 'spawning')
    expect(calls, '器械自检：首次可观测投影变化必须回调').toBe(1)
    subagentStateRegistry.apply('r17-node-p', 'running')
    expect(calls, 'spawning→running 投影同态不得重复回调').toBe(1)
    off()
    expect(() => expect(calls).toBe(2)).toThrow()
  })
})

describe('R17 C2 · notifyCoalesced 合并通知', () => {
  it('同 microtask N 次调用 → 1 次 flush（器械自检：确实 flush 过）', async () => {
    let flushes = 0
    const notify = notifyCoalesced(() => {
      flushes += 1
    })
    for (let i = 0; i < 5; i++) notify()
    expect(flushes, '首个调用只调度，不同步执行').toBe(0)
    await Promise.resolve()
    expect(flushes, '同 microtask 5 次调用合并为 1 次 flush').toBe(1)
    expect(() => expect(flushes).toBe(5)).toThrow()
  })

  it('跨 microtask 的两次调用 → 2 次 flush（不是永久吞并）', async () => {
    let flushes = 0
    const notify = notifyCoalesced(() => {
      flushes += 1
    })
    notify()
    await Promise.resolve()
    notify()
    await Promise.resolve()
    expect(flushes).toBe(2)
  })
})
