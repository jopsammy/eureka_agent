/**
 * f27 R9 T1 / REC-R-T 叶：domain parity（本地恢复源 vs 冻结 dist bundle）。
 *
 * 目的（通道 A）：
 * - 断言 `src/domain`（A/B/C 恢复后的真实源）与 `dist/index.js`（RECOVERY_LOCK 冻结基线，
 *   SHA-256 b95bc139…e8732f）在导出面与逐函数行为上等价；
 * - `dist` 为**唯一仲裁者**：任何差分都当作本文件的失败项上报，不在测试里"修正"实现。
 *
 * 边界：
 * - 本文件只做 **R9 子集口径**（≥目标用例数 + 等价判据），**不**宣称 domain 全恢复 / 解冻；
 * - `layoutClusterIso` 由窄 shim 提供（`src/domain/clusterIsoLayout.ts`），仅断言"存在且为函数"，
 *   不在本文件做几何差分（属后置批）。
 * - 已知导出面差异（survey §1.2 #8 / R_A W-1）：`identity.ts` 额外导出 `visualMarkOf` / `colorForRole`，
 *   dist 命名空间无此二值（它们是 src/view/subagentVisual.ts 的同名实现）。属**已知**差异，显式登记。
 *
 * 红先证（AGENTS §4.13 两跑制；判据非恒真）：
 * - 每类差分判据都通过 `expectedGreen()` 收口：`R9_RT_RED=1` 时把期望替换成反事实值，
 *   同一 suite 必须变红（RED 跑），不带环境变量时全绿（GREEN 跑）。
 * - 文件内另有 `mustThrowAssertion()` 反事实用例，证明 AssertionError 可被观测。
 *
 * 运行：
 *   python D:\eureka_agent\run_pnpm.py --dir "D:\eureka_agent\modules\模块12_集群树可视化" \
 *     exec vitest run src/__tests__/domainParity.r9.test.ts
 */
import { describe, expect, it } from 'vitest'

import * as local from '../domain'
import * as dist from '../../dist/index.js'

// ============ 红先证开关（只改期望，不改产品代码） ============

const RED = process.env.R9_RT_RED === '1'

/** GREEN 跑用 green；RED 跑用 red（反事实期望 ⇒ 判据必须失败）。 */
const expectedGreen = <T>(green: T, red: T): T => (RED ? red : green)

const mustThrowAssertion = (fn: () => void): unknown => {
  try {
    fn()
  } catch (error) {
    return error
  }
  throw new Error('反事实断言未抛出（判据恒真）')
}

// ============ 导出面基准（dist/domain/index.d.ts 的 114 个值） ============

const MODULE12_DOMAIN_VALUES = [
  'ARBITRATION_STATUSES', 'ARBITRATION_STATUS_LABELS', 'DEFAULT_ISO_BASE_L', 'ISO_SLOT_FACTOR',
  'ISO_DEPTH_FACTOR', 'DEFAULT_ISO_LEAF_GAP', 'DEFAULT_ISO_DEPTH_GAP', 'DEFAULT_ISO_TOP',
  'DEFAULT_ISO_LEFT', 'DEFAULT_ISO_LABEL_WIDTH', 'DEFAULT_ISO_LEFT_LABEL_WIDTH', 'ISO_LABEL_HEIGHT',
  'baseLForWidth', 'worldLOf', 'betaFor', 'overlaps', 'childrenOf', 'projectClusterIso',
  'buildClusterIsoObstacles', 'layoutClusterIso', 'ClusterTreeError', 'bucketOfState',
  'buildClusterTree', 'partitionClusterTree', 'clusterTreeDiagnostics',
  'CLUSTER_ACTIVITY_DEFAULT_THRESHOLD', 'clusterActivity', 'DEFAULT_CLUSTER_ROW_HEIGHT',
  'DEFAULT_CLUSTER_INDENT', 'layoutClusterTree', 'SubagentTreeError', 'FOREST_VISIBILITY',
  'SubagentForest', 'buildForestDoc', 'deriveEnvelope', 'buildLayeredDelegation',
  'GOVERNANCE_FAMILIES', 'normalizeGovernanceType', 'governanceFamilyOf', 'buildGovernanceGroupVM',
  'ROLES', 'LEGAL_COMBINATIONS', 'AUTHORITIES', 'ORIGINS', 'LEGACY_KIND_TO_AXES',
  'SubagentSpecError', 'normalizeAgentKey', 'isKnownRole', 'isKnownOrigin', 'isKnownAuthority',
  'isLegalCombination', 'deriveMeta', 'isGovernanceRole', 'safeResolve', 'resolveIdentity',
  'LABEL_MAX_FULL', 'LABEL_MAX_FULLSCREEN', 'LABEL_INSET_TOP', 'LABEL_INSET_BOTTOM',
  'LABEL_MAX_PERSISTENT', 'labelCapFor', 'labelBudgetFor', 'LABEL_ANCHORS', 'LABEL_ANCHOR_GAP',
  'LABEL_RAIL_MAX_DISTANCE', 'labelAnchorBox', 'labelRectOverlap', 'labelGapBetween',
  'labelAnchorRect', 'labelLeaderFor', 'placeLabelOnRail', 'solveLabelPlacement', 'NavPathError',
  'validateNavPath', 'isLegalNavPath', 'enumerateNavPath', 'resetNavPath', 'pushNavPath',
  'tryPushNavPath', 'popNavPath', 'navPathSignature', 'resolveSessionView',
  'resolveRootInputIdFromMessages', 'selectRootInputIdFromState', 'SubagentStateError',
  'SUBAGENT_STATES', 'BASE_STATES', 'TERMINAL_STATES', 'deriveProjections', 'stateFromBlockStatus',
  'coerceLegacyState', 'isTerminalState', 'formatClock', 'formatDuration', 'TurnArchiveError',
  'deepFreezeTree', 'createTurnSnapshot', 'buildTurnArchive', 'GOVERNANCE_PUSH_PREFIX',
  'isGovernancePushText', 'firstMainTextContent', 'isGovernanceContinuationMessage',
  'isGovernanceSubagentContinuation', 'messageStartTimeOf', 'selectRootTurnBoundaries',
  'planTurnTimeline', 'buildTurnTimeline', 'currentTreeChildIdSet', 'childIdsOfTurn',
  'sortTurnPlansDesc', 'spanElapsedMs', 'computeWorkBreakdown', 'computeWorkTimeMs',
  'computeTurnWorkTimeMs'
] as const

/** 本文件逐函数差分的函数清单（≥ 任务要求的 20 项）。 */
const PARITY_FUNCTIONS = [
  'stateFromBlockStatus',
  'coerceLegacyState',
  'deriveProjections',
  'isTerminalState',
  'normalizeAgentKey',
  'isGovernanceRole',
  'normalizeGovernanceType',
  'governanceFamilyOf',
  'buildGovernanceGroupVM',
  'formatClock',
  'formatDuration',
  'computeWorkTimeMs',
  'computeTurnWorkTimeMs',
  'isGovernancePushText',
  'isGovernanceContinuationMessage',
  'isGovernanceSubagentContinuation',
  'planTurnTimeline',
  'buildTurnTimeline',
  'buildTurnArchive',
  'buildClusterTree',
  'buildForestDoc',
  // 补充（同族纯函数，顺带钉住）
  'spanElapsedMs',
  'computeWorkBreakdown',
  'selectRootTurnBoundaries',
  'createTurnSnapshot'
] as const

// ============ 差分装置 ============

type AnyFn = (...args: any[]) => any

interface ParityCase {
  label: string
  args: unknown[]
}

/** 结果规范化：保留 undefined / NaN / ±Infinity / -0（JSON 会吞掉这些差异）。 */
const norm = (value: unknown): unknown => {
  if (typeof value === 'undefined') return '#undefined'
  if (typeof value === 'number') {
    if (Number.isNaN(value)) return '#NaN'
    if (value === Infinity) return '#Infinity'
    if (value === -Infinity) return '#-Infinity'
    if (Object.is(value, -0)) return '#-0'
    return value
  }
  if (typeof value === 'function') return '#function'
  if (Array.isArray(value)) return value.map(norm)
  if (value !== null && typeof value === 'object') {
    const record = value as Record<string, unknown>
    const out: Record<string, unknown> = {}
    // 键排序：对象字段插入顺序不是契约；数组顺序保持（下方有专门顺序断言）。
    for (const key of Object.keys(record).sort()) out[key] = norm(record[key])
    return out
  }
  return value
}

const call = (fn: AnyFn | undefined, args: unknown[]): unknown => {
  if (typeof fn !== 'function') return { __missing: true }
  try {
    return { ok: true, value: fn(...args) }
  } catch (error) {
    const err = error as Error
    return { ok: false, error: { name: err?.name, message: err?.message } }
  }
}

const localOf = (name: string): AnyFn | undefined =>
  (local as unknown as Record<string, AnyFn>)[name]
const distOf = (name: string): AnyFn | undefined =>
  (dist as unknown as Record<string, AnyFn>)[name]

/** 返回差分描述数组；空数组 = 全等。 */
const diffBetween = (localFn: AnyFn | undefined, distFn: AnyFn | undefined, cases: ParityCase[], label?: string): string[] => {
  const name = label ?? `${localFn?.name || 'local?'}/${distFn?.name || 'dist?'}`
  const diffs: string[] = []
  for (const item of cases) {
    const a = norm(call(localFn, item.args))
    const b = norm(call(distFn, item.args))
    const ja = JSON.stringify(a)
    const jb = JSON.stringify(b)
    if (ja !== jb) diffs.push(`${name} :: ${item.label} :: local=${ja} :: dist=${jb}`)
  }
  return diffs
}

const diffOf = (name: string, cases: ParityCase[]): string[] =>
  diffBetween(localOf(name), distOf(name), cases, name)

/** 统一断言：同一差分判据在 RED 跑下必须报差（反事实）。 */
const expectParity = (name: string, cases: ParityCase[]) => {
  expect(diffOf(name, cases)).toEqual(expectedGreen<string[]>([], [`${name} :: __red_counterfactual__`]))
}

const tone = (label: string, ...args: unknown[]): ParityCase => ({ label, args })
const table = <T>(values: readonly T[], label = (value: T, index: number) => `#${index}:${String(value)}`): ParityCase[] =>
  values.map((value, index) => tone(label(value, index), value))

// ============ 共用 fixture ============

const BLOCKS: Record<string, { type?: unknown; content?: unknown }> = {
  b_push: { type: 'main_text', content: '[治理回传] 会话已恢复' },
  b_push_space: { type: 'main_text', content: '  \n[治理回传] 前置空白' },
  b_text: { type: 'main_text', content: '继续用同一个 subagent' },
  b_text_empty: { type: 'main_text', content: '' },
  b_nonstr: { type: 'main_text', content: 42 },
  b_tool: { type: 'tool', content: '[治理回传] 非 main_text' }
}

const blockOf = (id: unknown) => (typeof id === 'string' ? BLOCKS[id] : undefined)

const IDENTITIES: Record<string, unknown> = {
  root: undefined,
  g_geass: { governance_type: 'geass' },
  g_homura: { governanceType: 'Homura' },
  g_gn004: { governance_type: 'GN-004' },
  g_unknown: { source: 'governance' },
  g_role: { role: 'geass' },
  w_task: { kind: 'task' },
  w_worker: { role: 'worker' },
  d_empty: {}
}

const STATE_OF = (id: string): string =>
  ({
    root: 'running',
    g_geass: 'running',
    g_homura: 'succeeded',
    g_gn004: 'failed',
    g_unknown: 'unknown',
    g_role: 'blocked',
    w_task: 'spawning',
    w_worker: 'settling',
    d_empty: 'cancelled'
  })[id] ?? 'unknown'

const TREE_NODES = [
  { id: 'root', parentId: null, displayName: '主会话' },
  { id: 'g_geass', parentId: 'root', displayName: 'Geass', identity: IDENTITIES.g_geass },
  { id: 'g_role', parentId: 'g_geass', displayName: 'Geass 子', identity: IDENTITIES.g_role },
  { id: 'g_homura', parentId: 'root', displayName: 'Homura', identity: IDENTITIES.g_homura },
  { id: 'g_gn004', parentId: 'root', displayName: 'GN-004', identity: IDENTITIES.g_gn004 },
  { id: 'g_unknown', parentId: 'root', displayName: '未标注治理', identity: IDENTITIES.g_unknown },
  { id: 'w_task', parentId: 'root', displayName: 'worker', identity: IDENTITIES.w_task },
  { id: 'w_worker', parentId: 'root', displayName: 'worker 2', identity: IDENTITIES.w_worker },
  { id: 'd_empty', parentId: 'root', displayName: '无名', identity: IDENTITIES.d_empty }
]

const TREE_INPUT = {
  rootId: 'root',
  nodes: TREE_NODES,
  stateOf: (id: string) => STATE_OF(id)
}

const TREE_VM = (local.buildClusterTree as AnyFn)(TREE_INPUT)

// ============ 1. 导出面 ============

describe('R9 domain parity · 导出面（dist 为仲裁者）', () => {
  it('dist/domain/index.d.ts 的 114 个值名在本地 barrel 全部存在', () => {
    const missing = MODULE12_DOMAIN_VALUES.filter(
      (name) => !Object.prototype.hasOwnProperty.call(local, name)
    )
    expect(missing).toEqual(expectedGreen<string[]>([], ['__missing_value__']))
  })

  it('本地 barrel 相对 dist 命名空间的额外值为空（dist 已随 f39 重建）', () => {
    const extra = Object.keys(local as Record<string, unknown>)
      .filter((name) => !Object.prototype.hasOwnProperty.call(dist, name))
      .sort()
    expect(extra).toEqual(expectedGreen([], ['__extra_value__']))
  })

  it('layoutClusterIso 由窄 shim 提供（存在且为函数，非整面 re-export）', () => {
    const kind = typeof (local as Record<string, unknown>).layoutClusterIso
    expect(kind).toBe(expectedGreen('function', 'undefined'))
    expect((dist as Record<string, unknown>).layoutClusterIso).toBeTypeOf('function')
  })

  it('差分函数清单两侧均为函数', () => {
    const bad = PARITY_FUNCTIONS.filter(
      (name) => typeof localOf(name) !== 'function' || typeof distOf(name) !== 'function'
    )
    expect(bad).toEqual(expectedGreen<string[]>([], ['__non_function__']))
  })
})

// ============ 2. 状态机 ============

describe('R9 parity · state（stateFromBlockStatus / coerceLegacyState / deriveProjections / isTerminalState）', () => {
  const BLOCK_STATUSES = [
    undefined, null, '', 'pending', 'processing', 'streaming', 'writing', 'paused',
    'success', 'done', 'error', 'failed', 'unknown', 'PENDING', 'weird', 0, false
  ]

  it('stateFromBlockStatus：全词表 + 非法输入差分', () => {
    expectParity('stateFromBlockStatus', table(BLOCK_STATUSES))
  })

  it('stateFromBlockStatus：关键映射取值（钉住语义，不只对等）', () => {
    const l = (s: unknown) => (local.stateFromBlockStatus as AnyFn)(s)
    expect(l('pending')).toBe('requested')
    expect(l('writing')).toBe(expectedGreen('running', 'spawning'))
    expect(l('done')).toBe('succeeded')
    expect(l('error')).toBe('failed')
    expect(l('paused')).toBe('blocked')
    expect(l('nope')).toBe('unknown')
  })

  it('coerceLegacyState：9 态原样 / 块状态降级 / 非法 → unknown 差分', () => {
    expectParity(
      'coerceLegacyState',
      table([
        undefined, null, '', 'requested', 'spawning', 'running', 'blocked', 'settling',
        'succeeded', 'failed', 'cancelled', 'unknown', 'done', 'pending', 'paused',
        'PENDING', 'running ', 123, {}, 'streaming'
      ])
    )
  })

  it('deriveProjections：9 态全量 + 非法态抛错（错误名/消息对等）', () => {
    expectParity('deriveProjections', table([...(local.SUBAGENT_STATES as string[]), 'bogus', '']))
  })

  it('deriveProjections：running 口径（spawning/running/settling）', () => {
    const l = (s: string) => (local.deriveProjections as AnyFn)(s)
    for (const state of ['spawning', 'running', 'settling']) expect(l(state).isRunning).toBe(true)
    for (const state of ['requested', 'blocked', 'succeeded', 'failed', 'cancelled', 'unknown']) {
      expect(l(state).isRunning).toBe(expectedGreen(false, true))
    }
  })

  it('isTerminalState：9 态 + 非字符串差分', () => {
    expectParity(
      'isTerminalState',
      table([...(local.SUBAGENT_STATES as string[]), '', 'RUNNING', null, undefined, 0, {}])
    )
  })
})

// ============ 3. 身份 / 治理族 ============

describe('R9 parity · identity + governanceGroup', () => {
  it('normalizeAgentKey：大小写 / 分隔符 / 空白 / 非字符串差分', () => {
    expectParity(
      'normalizeAgentKey',
      table(['geass', 'Geass', ' GN-004 ', 'gn_004', '', '   ', 'homura', 'GN004', 'foo bar', 'Ａ', null, 42])
    )
  })

  it('isGovernanceRole：ROLES 全量 + 非法 role 差分', () => {
    const roles = [...Object.keys((local.ROLES as Record<string, unknown>) ?? {}), 'unknown', '', 'Geass', 'GN-004']
    expectParity('isGovernanceRole', table(roles))
  })

  it('normalizeGovernanceType：三族别名 + unknown 差分', () => {
    expectParity(
      'normalizeGovernanceType',
      table([
        'geass', 'Geass', ' GEASS ', 'homura', 'Homura', 'gn004', 'GN-004', 'gn_004',
        ' GN004 ', 'GN 004', 'unknown', 'worker', '', null, undefined, 42
      ])
    )
  })

  it('governanceFamilyOf：显式 governance_type / source / role 优先级差分', () => {
    const identities: unknown[] = [
      null, undefined, 42, 'geass', [],
      {}, { source: 'governance' }, { source: 'delegation' },
      { role: 'geass' }, { role: 'homura' }, { role: 'worker' }, { role: 'unknown' },
      { governance_type: 'Geass' }, { governance_type: 'GN-004' }, { governanceType: 'homura' },
      { governance_type: '  ' }, { governance_type: 42 }, { governance_type: 'weird' },
      { kind: 'governance' }, { kind: 'task' },
      { governance_type: 'geass', source: 'delegation' },
      { role: 'reviewer' }
    ]
    expectParity('governanceFamilyOf', identities.map((identity, index) => tone(`#${index}`, identity)))
  })

  it('governanceFamilyOf：unknown 绝不回退 homura（三族 + unknown 计数）', () => {
    const l = (v: unknown) => (local.governanceFamilyOf as AnyFn)(v)
    expect(l({ governance_type: 'geass' })).toBe('geass')
    expect(l({ governance_type: 'GN-004' })).toBe('gn004')
    expect(l({ source: 'governance' })).toBe(expectedGreen('unknown', 'homura'))
    expect(l({ kind: 'task' })).toBe(null)
  })

  it('buildGovernanceGroupVM：identityOf / classify 两路差分（含非法族名归一）', () => {
    const cases: ParityCase[] = [
      tone('identityOf', { vm: TREE_VM, identityOf: (id: string) => IDENTITIES[id] }),
      tone('classify', {
        vm: TREE_VM,
        classify: (id: string) => (id === 'g_geass' ? 'geass' : id === 'g_homura' ? 'illegal-family' : null)
      }),
      tone('classify+identity', {
        vm: TREE_VM,
        identityOf: (id: string) => IDENTITIES[id],
        classify: (id: string) => (id === 'w_task' ? 'homura' : undefined)
      }),
      tone('empty', { vm: (local.buildClusterTree as AnyFn)({ rootId: 'root', nodes: [] }) })
    ]
    expectParity('buildGovernanceGroupVM', cases)
  })
})

// ============ 4. 时间 / 工时（边界 0 / 999 / 1000 / 负数 / 非法） ============

describe('R9 parity · time + workTime（边界时间口径）', () => {
  const CLOCK_INPUTS = [
    '2026-10-26T15:44:05.414Z',
    '2026-10-26T00:00:00.000Z',
    '1970-01-01T00:00:00.000Z',
    '2026-10-26T15:49:51.688+08:00',
    '2026-10-26',
    '2026-10-26T15:44',
    '2026-10-26 15:44:05',
    'not-a-date',
    '',
    '   ',
    null,
    undefined,
    0,
    '9999-12-31T23:59:59.999Z'
  ]

  const DURATION_INPUTS = [
    0, 1, 999, 999.9, 1000, 1001, 1999, 59999, 60000, 61000, 3599999, 3600000,
    3661000, 86400000, -1, -0.5, Number.NaN, Infinity, -Infinity, '1000', null, undefined, true
  ]

  it('formatClock：合法 / 非法 / 仅日期 / 带时区差分', () => {
    expectParity('formatClock', table(CLOCK_INPUTS))
  })

  it('formatDuration：0 / 999 / 1000 / 负数 / 非数差分（<1000ms ⇒ null 原口径）', () => {
    expectParity('formatDuration', table(DURATION_INPUTS))
  })

  it('formatDuration：<1000 ⇒ null、1000 ⇒ 00:01、60s ⇒ 01:00、1h ⇒ 1:00:00', () => {
    const l = (v: unknown) => (local.formatDuration as AnyFn)(v)
    expect(l(999)).toBe(null)
    expect(l(0)).toBe(expectedGreen(null, '00:00'))
    expect(l(1000)).toBe('00:01')
    expect(l(60000)).toBe('01:00')
    expect(l(3600000)).toBe('1:00:00')
    expect(l(-1)).toBe(null)
  })

  const WORK_INPUTS: unknown[] = [
    {},
    { rootElapsedMs: 0 },
    { rootElapsedMs: 999 },
    { rootElapsedMs: 1000 },
    { rootElapsedMs: -1 },
    { rootElapsedMs: Number.NaN },
    { rootElapsedMs: '1000' },
    { rootElapsedMs: 346274 },
    { rootElapsedMs: 346274, children: [] },
    {
      rootElapsedMs: 346274,
      children: [{ startedAt: '2026-10-26T15:44:28.634Z', endedAt: '2026-10-26T15:44:35.000Z' }]
    },
    {
      rootElapsedMs: 346274,
      children: [
        { startedAt: '2026-10-26T15:44:28.634Z', endedAt: '2026-10-26T15:44:35.000Z' },
        { startedAt: '2026-10-26T15:44:30.538Z', endedAt: '2026-10-26T15:44:40.000Z' }
      ]
    },
    {
      rootElapsedMs: 346274,
      children: [{ startedAt: '2026-10-26T15:44:28.634Z', running: true }],
      now: Date.parse('2026-10-26T15:44:38.634Z')
    },
    { rootElapsedMs: 346274, children: [{ startedAt: '2026-10-26T15:44:28.634Z' }] },
    { rootElapsedMs: 346274, children: [{ endedAt: '2026-10-26T15:44:28.634Z' }] },
    {
      rootElapsedMs: 346274,
      children: [{ startedAt: '2026-10-26T15:44:40.000Z', endedAt: '2026-10-26T15:44:30.000Z' }]
    },
    { rootElapsedMs: 346274, children: 'not-an-array' },
    { rootElapsedMs: 0, children: [{ startedAt: '2026-10-26T15:44:28.634Z', endedAt: '2026-10-26T15:44:28.634Z' }] }
  ]

  it('computeWorkBreakdown：任一 span 缺源 ⇒ 整体 null 差分', () => {
    expectParity('computeWorkBreakdown', WORK_INPUTS.map((input, index) => tone(`#${index}`, input)))
  })

  it('computeWorkTimeMs：totalMs > 0 口径差分', () => {
    expectParity('computeWorkTimeMs', WORK_INPUTS.map((input, index) => tone(`#${index}`, input)))
  })

  it('computeTurnWorkTimeMs：childMs <= 0 ⇒ null 口径差分', () => {
    expectParity('computeTurnWorkTimeMs', WORK_INPUTS.map((input, index) => tone(`#${index}`, input)))
  })

  it('computeTurnWorkTimeMs：无有效子工时 ⇒ null（真实跨回合窗口）', () => {
    const l = (input: unknown) => (local.computeTurnWorkTimeMs as AnyFn)(input)
    expect(l({ rootElapsedMs: 346274, children: [] })).toBe(expectedGreen(null, 346274))
    expect(
      l({
        rootElapsedMs: 346274,
        children: [{ startedAt: '2026-10-26T15:44:28.634Z', endedAt: '2026-10-26T15:44:35.000Z' }]
      })
    ).toBe(346274 + 6366)
  })
})

// ============ 5. 回合续接 ============

describe('R9 parity · turnContinuation', () => {
  it('isGovernancePushText：前缀 / 前导空白 / 非字符串差分', () => {
    expectParity(
      'isGovernancePushText',
      table([
        '[治理回传] 收到', '  \n[治理回传]', '[治理回传]', 'x[治理回传]', '',
        '【治理回传】', null, undefined, 0
      ])
    )
  })

  const MESSAGES = [
    { role: 'user', blocks: ['b_push'] },
    { role: 'user', blocks: ['b_push_space'] },
    { role: 'user', blocks: ['b_text'] },
    { role: 'user', blocks: ['b_text_empty'] },
    { role: 'user', blocks: ['b_nonstr'] },
    { role: 'user', blocks: ['b_tool'] },
    { role: 'assistant', blocks: ['b_push'] },
    { role: 'user' },
    {},
    null,
    undefined
  ]

  it('isGovernanceContinuationMessage：user + [治理回传] ⇒ 续接差分', () => {
    expectParity(
      'isGovernanceContinuationMessage',
      MESSAGES.map((message, index) => tone(`#${index}`, message, blockOf))
    )
  })

  it('isGovernanceContinuationMessage：无 blockOf 时不误判', () => {
    expectParity(
      'isGovernanceContinuationMessage',
      MESSAGES.map((message, index) => tone(`no-lookup#${index}`, message))
    )
  })

  it('isGovernanceSubagentContinuation：治理族身份 ⇒ 续接差分', () => {
    expectParity(
      'isGovernanceSubagentContinuation',
      Object.keys(IDENTITIES).map((id) => tone(id, IDENTITIES[id]))
    )
  })
})

// ============ 6. 回合时间线 ============

const T1 = '2026-10-26T15:44:05.414Z'
const T2 = '2026-10-26T15:49:51.688Z'
const T3 = '2026-10-26T16:14:49.148Z'

const BOUNDARIES = [
  { originInputId: 'msg_t1', startedAt: T1, summary: '首个回合' },
  { originInputId: 'msg_t2', startedAt: T2, summary: '终止，我要继续用同一个subagent' },
  { originInputId: 'msg_t3', startedAt: T3, summary: null }
]

const CHILDREN = [
  { id: 'child_A', createdAt: '2026-10-26T15:44:28.634Z' },
  { id: 'child_B', createdAt: '2026-10-26T15:44:30.538Z' },
  { id: 'child_C', createdAt: '2026-10-26T15:46:44.133Z' },
  { id: 'child_D', createdAt: '2026-10-26T15:45:11.534Z' }
]

const TIMELINE_CASES: ParityCase[] = [
  tone('empty', [], []),
  tone('no-children', BOUNDARIES, []),
  tone('single-turn', [BOUNDARIES[0]], CHILDREN),
  tone('real-two-turn-reuse', BOUNDARIES, CHILDREN),
  tone('last-boundary-null-start', [{ originInputId: 'msg_x', startedAt: null, summary: null }], CHILDREN),
  tone('before-first', BOUNDARIES, [{ id: 'child_pre', createdAt: '2026-10-26T15:40:00.000Z' }]),
  tone(
    'ambiguous-middle',
    [
      { originInputId: 'msg_t1', startedAt: T1, summary: null },
      { originInputId: 'msg_t2', startedAt: null, summary: null },
      { originInputId: 'msg_t3', startedAt: T3, summary: null }
    ],
    CHILDREN
  ),
  tone('invalid-child-time', BOUNDARIES, [{ id: 'child_bad', createdAt: 'not-a-date' }]),
  tone('missing-child-time', BOUNDARIES, [{ id: 'child_null', createdAt: null }]),
  tone('duplicate-children', BOUNDARIES, [...CHILDREN, CHILDREN[0]]),
  tone('bad-ids', BOUNDARIES, [{ id: '', createdAt: T1 }, { id: '  ', createdAt: T1 }] as never),
  tone('dup-boundary-origin', [BOUNDARIES[0], BOUNDARIES[0]], CHILDREN)
]

describe('R9 parity · turnTimeline', () => {
  it('planTurnTimeline：空 / 单回合 / 跨回合复用 / 边界缺失差分', () => {
    expectParity('planTurnTimeline', TIMELINE_CASES)
  })

  it('planTurnTimeline：数组顺序敏感（history 按消息顺序，childIds 按输入序）', () => {
    const plan = (local.planTurnTimeline as AnyFn)(BOUNDARIES, CHILDREN)
    expect(plan.boundaries.map((b: { originInputId: string }) => b.originInputId)).toEqual(
      expectedGreen(['msg_t1', 'msg_t2', 'msg_t3'], ['msg_t3', 'msg_t2', 'msg_t1'])
    )
    expect(plan.history[0].childIds).toEqual(
      expectedGreen(['child_A', 'child_B', 'child_C', 'child_D'], ['child_D'])
    )
    expect(plan.currentChildIds).toEqual([])
    expect(plan.currentWindowKnown).toBe(expectedGreen(true, false))
  })

  const ROOT_MESSAGES = [
    { id: 'msg_t1', role: 'user', createdAt: T1, blocks: ['b_text'] },
    { id: 'msg_a1', role: 'assistant', createdAt: '2026-10-26T15:44:06.000Z', blocks: ['b_text'] },
    { id: 'msg_t2', role: 'user', createdAt: T2, blocks: ['b_text'] },
    { id: 'msg_p1', role: 'user', createdAt: '2026-10-26T16:15:43.224Z', blocks: ['b_push'] },
    { id: 'msg_t3', role: 'user', createdAt: T3, blocks: ['b_text_empty'] },
    { id: 'msg_t3', role: 'user', createdAt: T3, blocks: ['b_text'] }
  ]

  it('buildTurnTimeline：治理回传不新开回合、同 id 去重差分', () => {
    expectParity('buildTurnTimeline', [
      tone('real-messages', ROOT_MESSAGES, CHILDREN, blockOf),
      tone('real-messages-no-lookup', ROOT_MESSAGES, CHILDREN),
      tone('empty', [], [], blockOf)
    ])
  })

  it('selectRootTurnBoundaries：跳过 [治理回传] 且保持消息顺序', () => {
    const boundaries = (local.selectRootTurnBoundaries as AnyFn)(ROOT_MESSAGES, blockOf)
    expect(boundaries.map((b: { originInputId: string }) => b.originInputId)).toEqual(
      expectedGreen(['msg_t1', 'msg_t2', 'msg_t3'], ['msg_p1', 'msg_t1'])
    )
    expect(boundaries[0].summary).toBe('继续用同一个 subagent')
  })
})

// ============ 7. 集群树 / 森林 / 回合归档 ============

const FOREST_NODES = [
  { id: 'root', parentId: null },
  { id: 'a', parentId: 'root' },
  { id: 'b', parentId: 'root' },
  { id: 'b1', parentId: 'b' }
]

const TREE_CASES: ParityCase[] = [
  tone('empty-nodes', { rootId: 'root', nodes: [] }),
  tone('single-node', { rootId: 'root', nodes: [{ id: 'root', parentId: null }] }),
  tone('minimal-multi', { rootId: 'root', nodes: FOREST_NODES }),
  tone('fixture-with-states', TREE_INPUT),
  tone('duplicate-ids', {
    rootId: 'root',
    nodes: [...FOREST_NODES, { id: 'a', parentId: 'b' }]
  }),
  tone('blank-parent', { rootId: 'root', nodes: [{ id: 'root', parentId: null }, { id: 'x', parentId: '' }] }),
  tone('invalid-id-skipped', { rootId: 'root', nodes: [{ id: '', parentId: null }, { id: 'ok', parentId: 'root' }] }),
  tone('orphan', { rootId: 'root', nodes: [{ id: 'root', parentId: null }, { id: 'o', parentId: 'ghost' }] }),
  tone('cycle', {
    rootId: 'root',
    nodes: [
      { id: 'root', parentId: null },
      { id: 'x', parentId: 'y' },
      { id: 'y', parentId: 'x' }
    ]
  }),
  tone('origin-root-input', {
    ...TREE_INPUT,
    rootInputId: 'msg_t2',
    originOf: (id: string) =>
      id === 'g_geass'
        ? { originInputId: 'msg_t1', originSource: 'derived', evidenceId: 'msg_root' }
        : id === 'w_task'
          ? { originInputId: null, originSource: 'unassigned' }
          : undefined
  }),
  tone('root-synthetic', { ...TREE_INPUT, rootSyntheticContinuation: true })
]

describe('R9 parity · clusterTree + forest', () => {
  it('buildClusterTree：空 / 单节点 / 多级 / 重复 id / 孤儿 / 环 / 原点差分', () => {
    expectParity('buildClusterTree', TREE_CASES)
  })

  it('buildForestDoc：最小 fixture / 空 / 孤儿 / 环差分', () => {
    expectParity('buildForestDoc', [
      tone('minimal', FOREST_NODES),
      tone('empty', []),
      tone('orphan', [{ id: 'o', parentId: 'ghost' }]),
      tone('cycle', [
        { id: 'x', parentId: 'y' },
        { id: 'y', parentId: 'x' }
      ])
    ])
  })

  it('buildClusterTree：stats 子会话口径（root 不计入）', () => {
    const vm = (local.buildClusterTree as AnyFn)({
      rootId: 'root',
      nodes: [
        { id: 'root', parentId: null },
        { id: 'a', parentId: 'root' },
        { id: 'b', parentId: 'a' }
      ],
      stateOf: (id: string) => (id === 'a' ? 'running' : id === 'b' ? 'failed' : 'running')
    })
    expect(vm.stats).toEqual(
      expectedGreen(
        { total: 2, running: 1, blocked: 0, requested: 0, completed: 0, terminated: 1, unknown: 0 },
        { total: 3, running: 2, blocked: 0, requested: 0, completed: 0, terminated: 1, unknown: 0 }
      )
    )
  })

  const historyVm = (local.buildClusterTree as AnyFn)({
    rootId: 'root',
    nodes: [
      { id: 'root', parentId: null },
      { id: 'h1', parentId: 'root' }
    ],
    rootInputId: 'msg_t1',
    stateOf: () => 'succeeded'
  })

  const currentVm = (local.buildClusterTree as AnyFn)({
    rootId: 'root',
    nodes: [
      { id: 'root', parentId: null },
      { id: 'c1', parentId: 'root' }
    ],
    rootInputId: 'msg_t2',
    stateOf: () => 'running'
  })

  const historyRecord = {
    originInputId: 'msg_t1',
    rootInputSummary: '首个回合',
    createdAt: T1,
    nodeIds: ['root', 'h1'],
    snapshot: historyVm
  }

  it('buildTurnArchive：当前回合 / 历史 / 未分配 / 回放差分', () => {
    expectParity('buildTurnArchive', [
      tone('base', { vm: currentVm }),
      tone('root-input-id', { vm: currentVm, rootInputId: 'msg_t2' }),
      tone('with-history', { vm: currentVm, history: [historyRecord] }),
      tone('history-sorted', {
        vm: currentVm,
        history: [
          { ...historyRecord, createdAt: null },
          { ...historyRecord, createdAt: T1 }
        ]
      }),
      tone('replay', { vm: currentVm, replayOf: historyVm }),
      tone('created-at-of', { vm: currentVm, createdAtOf: () => T2, createdAt: T3 }),
      tone('unassigned', {
        vm: (local.buildClusterTree as AnyFn)({
          rootId: 'root',
          nodes: [
            { id: 'root', parentId: null },
            { id: 'u1', parentId: 'root' }
          ],
          rootInputId: 'msg_t2',
          originOf: (id: string) =>
            id === 'u1' ? { originInputId: null, originSource: 'unassigned' } : undefined,
          stateOf: () => 'unknown'
        })
      })
    ])
  })

  it('buildTurnArchive：同 origin / 跨原点交集 ⇒ 两侧同抛 TurnArchiveError', () => {
    expectParity('buildTurnArchive', [
      tone('same-origin-history', { vm: currentVm, history: [{ ...historyRecord, originInputId: 'msg_t2' }] }),
      tone('overlapping-business-ids', {
        vm: currentVm,
        history: [{ ...historyRecord, nodeIds: ['root', 'c1'], snapshot: currentVm }]
      }),
      tone('history-overlap', {
        vm: currentVm,
        history: [
          historyRecord,
          { ...historyRecord, originInputId: 'msg_t0', createdAt: '2026-10-26T15:40:00.000Z' }
        ]
      })
    ])
  })

  it('createTurnSnapshot / deepFreezeTree：快照冻结且不与输入共享引用', () => {
    expectParity('createTurnSnapshot', [
      tone('with-origin', { vm: currentVm, originInputId: 'msg_t2', rootInputSummary: 'x', createdAt: T2 }),
      tone('null-origin', { vm: currentVm, originInputId: null }),
      tone('unknown-origin', { vm: currentVm, originInputId: 'msg_missing' })
    ])
    const snapshot = local.createTurnSnapshot({ vm: currentVm, originInputId: 'msg_t2' })
    expect(Object.isFrozen(snapshot)).toBe(expectedGreen(true, false))
    expect(Object.isFrozen(snapshot.snapshot)).toBe(true)
    expect(snapshot.snapshot).not.toBe(currentVm)
    expect(snapshot.snapshot.nodes.root).not.toBe(currentVm.nodes.root)
  })
})

// ============ 8. 判据自检（非恒真） ============

describe('R9 parity · 器械自检（红先证两跑制）', () => {
  it('反事实：故意错期望必须抛 AssertionError', () => {
    const error = mustThrowAssertion(() => expect(1).toBe(2))
    expect((error as Error).name).toBe('AssertionError')
  })

  it('差分判据非恒真：相同值判等、不同值判差', () => {
    const judge = (a: unknown, b: unknown) => JSON.stringify(norm(a)) === JSON.stringify(norm(b))
    expect(judge({ v: 1 }, { v: 1 })).toBe(true)
    expect(judge({ v: 1 }, { v: 2 })).toBe(expectedGreen(false, true))
    expect(judge([1, 2], [2, 1])).toBe(expectedGreen(false, true))
    expect(judge({ v: Number.NaN }, { v: null })).toBe(expectedGreen(false, true))
    expect(judge({ v: undefined }, {})).toBe(expectedGreen(false, true))
  })

  it('差分管线非恒真：把 dist 侧换成另一函数 ⇒ 必须报差（且同函数对同函数报等）', () => {
    const cases = table([0, 999, 1000, 60000])
    expect(diffBetween(localOf('formatDuration'), distOf('formatDuration'), cases).length).toBe(0)
    const crossed = diffBetween(localOf('formatDuration'), distOf('formatClock'), cases)
    expect(crossed.length > 0).toBe(expectedGreen(true, false))
    // 缺函数不能被静默判等（导出面判据的守卫）
    expect(diffBetween(undefined, distOf('formatDuration'), cases).length > 0).toBe(true)
  })

  it('RED 开关本身可观测（GREEN 跑必须关闭）', () => {
    expect(RED).toBe(expectedGreen(false, true))
  })
})
