/**
 * 渲染侧子会话四轴语义模型套件（f14 SB1 / E53）。
 *
 * 变更文档：.trae/documents/20261001_模块0_子会话四轴语义模型.md
 * 依据：spec §四 I7~I12 + M1/M2/M3；§五 IV2；plans/01 §2/§2.3/§2.4/§9/§11。
 *
 * 红主断言（修前红）：
 * - R1：`services/subagent/subagentSpec` 模块不存在 → 采集期 import 失败；
 * - R2：缺省 subagent 载荷被冒充为治理身份（现状 `?? {name:'Homura',kind:'governance'}`）——
 *       修前 `handleSubagentStart` 无载荷时块 kind === 'governance'，本套件断言其必须为中性 unknown。
 *
 * 环境：权威 project renderer（jsdom）。vi.mock 一律用 @renderer/@logger alias 形式（AGENTS.md §4.8）。
 * 契约漂移守护（I12）：读取 public/config_template/subagent_role_registry.schema.json 与内嵌表逐字段比对。
 */
import { existsSync, readFileSync } from 'node:fs'
import { dirname, resolve as resolvePath } from 'node:path'

import { describe, expect, it, vi } from 'vitest'

// ---- 依赖桩（与既有 SubagentOwnershipKeys.test.ts 同源）----
vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), warn: vi.fn(), error: vi.fn(), debug: vi.fn(), silly: vi.fn() })
  }
}))

vi.mock('@renderer/services/EventService', () => ({
  EVENT_NAMES: { NAVIGATE_SUBAGENT: 'NAVIGATE_SUBAGENT', SUBAGENT_MANIFESTED: 'SUBAGENT_MANIFESTED' },
  EventEmitter: { on: vi.fn(() => vi.fn()), emit: vi.fn(), off: vi.fn() }
}))

vi.mock('@renderer/databases', () => ({
  default: { message_blocks: { put: vi.fn().mockResolvedValue(undefined), bulkPut: vi.fn().mockResolvedValue(undefined) } }
}))

import { createSubagentCallbacks } from '@renderer/services/messageStreaming/callbacks/subagentCallbacks'

import {
  AUTHORITIES,
  LEGAL_COMBINATIONS,
  ORIGINS,
  ROLES,
  buildSpec,
  deriveMeta,
  getSubagentKindColor,
  isLegalCombination,
  legacyKindFor,
  ownershipOk,
  resolveIdentity,
  resolveLegacyKind,
  resolveOrigin,
  safeResolve,
  SubagentSpecError,
  toDelegatedView,
  visualMarkOf
} from '../subagentSpec'

// ============ 契约漂移守护（离线；仅测试期，禁进运行期热路径） ============
const findContract = (): string => {
  let dir = process.cwd()
  for (let i = 0; i < 6; i++) {
    const p = resolvePath(dir, 'public', 'config_template', 'subagent_role_registry.schema.json')
    if (existsSync(p)) return p
    dir = dirname(dir)
  }
  throw new Error('未找到 subagent_role_registry.schema.json')
}

describe('内嵌注册表 ↔ 契约一致性（漂移守护）', () => {
  const contract = JSON.parse(readFileSync(findContract(), 'utf-8'))
  const def = contract.properties.defaults.properties

  it('roles 与契约 defaults.roles 逐字段一致（keys + visualMark/defaultAuthority/allowedOrigins）', () => {
    const expected = def.roles.default as Record<string, unknown>
    expect(Object.keys(ROLES).sort()).toEqual(Object.keys(expected).sort())
    for (const key of Object.keys(expected)) {
      const e = expected[key] as Record<string, unknown>
      const a = (ROLES as unknown as Record<string, Record<string, unknown>>)[key]
      expect(a.visualMark).toEqual(e.visualMark)
      expect(a.defaultAuthority).toEqual(e.defaultAuthority)
      expect(a.allowedOrigins).toEqual(e.allowedOrigins)
    }
  })

  it('legalCombinations / authorities / origins 与契约一致', () => {
    expect(LEGAL_COMBINATIONS).toEqual(def.legalCombinations.default)
    expect([...AUTHORITIES].sort()).toEqual([...contract.definitions.authority.enum].sort())
    expect([...ORIGINS].sort()).toEqual([...contract.definitions.origin.enum].sort())
  })
})

// ============ C 封闭枚举（非法值 fail-loud） ============
describe('注册表封闭性（非法值 fail-loud）', () => {
  it('合法四轴通过且 meta 派生', () => {
    const s = buildSpec({ id: 'ses', parentId: 'p', origin: 'governance', role: 'governor', authority: 'advisory' })
    expect(s.role).toBe('governor')
    expect(s.meta.visualMark.startsWith('mark:')).toBe(true)
    expect(s.meta.displayName).toBeTruthy()
  })

  it('非法 role / authority / origin 一律 fail-loud', () => {
    expect(() => buildSpec({ id: 'x', parentId: null, origin: 'subagent', role: 'bogus', authority: 'none' })).toThrow(
      SubagentSpecError
    )
    expect(() => buildSpec({ id: 'x', parentId: null, origin: 'governance', role: 'reviewer', authority: 'root' })).toThrow(
      SubagentSpecError
    )
    expect(() => buildSpec({ id: 'x', parentId: null, origin: 'hacker', role: 'worker', authority: 'none' })).toThrow(
      SubagentSpecError
    )
  })

  it('越权组合 fail-loud：(user, reviewer, adjudicative)', () => {
    expect(isLegalCombination('user', 'reviewer', 'adjudicative')).toBe(false)
    expect(() =>
      buildSpec({ id: 'x', parentId: 'p', origin: 'user', role: 'reviewer', authority: 'adjudicative' })
    ).toThrow(SubagentSpecError)
  })

  it('非法 legacy kind fail-loud', () => {
    expect(() => resolveLegacyKind('bogus_kind')).toThrow(SubagentSpecError)
  })
})

// ============ U unknown 语义真空 ============
describe('unknown 一等值 + 语义真空', () => {
  it('unknown 可登记且中性视觉，不冒充已知类别', () => {
    const s = safeResolve({ id: 'u', parentId: 'p', role: 'unknown', authority: 'unknown', origin: 'unknown' })
    expect(s.meta.visualMark).toBe('mark:neutral')
    expect(s.meta.visualMark).not.toContain('governance')
  })

  it('unknown 不享治理权限（门控不升级）', () => {
    expect(resolveIdentity({}).authority).toBe('unknown')
  })
})

// ============ M 遗留迁移 ============
describe('遗留迁移（kind/source → 四轴；name 仅 displayName）', () => {
  it('kind 映射与往返稳定', () => {
    expect(resolveLegacyKind('task')).toEqual({ origin: 'subagent', role: 'worker', authority: 'none' })
    expect(resolveLegacyKind('governance')).toEqual({ origin: 'governance', role: 'governor', authority: 'advisory' })
    expect(resolveLegacyKind('authority')).toEqual({ origin: 'governance', role: 'authorizer', authority: 'contract-writer' })
    expect(resolveLegacyKind('independent')).toEqual({ origin: 'governance', role: 'reviewer', authority: 'adjudicative' })
    for (const k of ['task', 'governance', 'authority', 'independent'] as const) {
      const ax = resolveLegacyKind(k)
      expect(legacyKindFor(ax.origin, ax.role, ax.authority)).toBe(k)
    }
  })

  it('source → origin', () => {
    expect(resolveOrigin('delegation')).toBe('subagent')
    expect(resolveOrigin('test-bridge')).toBe('internal')
    expect(() => resolveOrigin('hacker')).toThrow(SubagentSpecError)
  })

  it('name 仅作 displayName，绝不参与 role 判定', () => {
    const s = resolveIdentity({ name: 'Homura', governance_type: 'homura' })
    expect(s.role).toBe('governor')
    expect(s.meta.displayName).toBe('Homura')
    expect(resolveIdentity({ name: 'GN-004' }).role).not.toBe('reviewer')
  })
})

// ============ K 元规则自证三断言 + I10 抽象隔离 ============
describe('元规则自证（三断言）与 I10 抽象隔离', () => {
  const ext = {
    roles: {
      ...ROLES,
      federation: { visualMark: 'mark:federation', defaultAuthority: 'federated', allowedOrigins: ['internal'], description: 'federation' }
    } as typeof ROLES & Record<string, { visualMark: string; defaultAuthority: string; allowedOrigins: string[]; description: string }>,
    legal: [...LEGAL_COMBINATIONS, { origin: 'internal', role: 'federation', authority: 'federated' }],
    authorities: [...AUTHORITIES, 'federated']
  }

  it('断言3 / I10 红：未注册时 fail-loud', () => {
    expect(() => buildSpec({ id: 'x', parentId: 'p', origin: 'internal', role: 'federation', authority: 'federated' })).toThrow(
      SubagentSpecError
    )
  })

  it('断言2 / I10 绿：仅注册数据（不改判定代码）四层生效', () => {
    // 呈现层
    expect(deriveMeta('federation', 'federated', ext.roles).visualMark).toBe('mark:federation')
    // 门控层（合法组合矩阵）
    expect(isLegalCombination('internal', 'federation', 'federated', ext.legal)).toBe(true)
    // 审计层（审计投影：role 由注册表派生）
    const s = buildSpec({ id: 'ses', parentId: 'p', origin: 'internal', role: 'federation', authority: 'federated' }, ext)
    expect(ownershipOk(s, ext)).toEqual([true, []])
    // 聚合层
    expect(s.role).toBe('federation')
  })
})

// ============ I11 安全容错 ============
describe('I11 安全容错边界（未知 role / 畸形 parentId → 降级只读 + 局部 unknown）', () => {
  it('未知 role → 降级 unknown + readOnly，不崩溃不冒充', () => {
    const s = safeResolve({ id: 'ses', parentId: 'p', role: 'nonexistent', authority: 'none', origin: 'subagent' })
    expect(s.role).toBe('unknown')
    expect(s.readOnly).toBe(true)
    expect(s.degraded).toBe(true)
  })

  it('畸形 parentId → 显式降级，不静默挂根', () => {
    for (const bad of [123, { x: 1 }, '   '] as unknown[]) {
      const s = safeResolve({ id: 'ses', parentId: bad, role: 'worker', authority: 'none', origin: 'subagent' })
      expect(s.degraded).toBe(true)
      expect(s.readOnly).toBe(true)
    }
  })

  it('缺省载荷 → 中性 unknown（不得冒充 Homura/governance）', () => {
    const s = safeResolve({})
    expect(s.role).toBe('unknown')
    expect(s.authority).toBe('unknown')
    expect(s.meta.visualMark).toBe('mark:neutral')
  })
})

// ============ IV2 归属唯一 ============
describe('IV2 归属唯一（四轴非空且合法）', () => {
  it('合法 spec → ok', () => {
    const s = buildSpec({ id: 'ses', parentId: 'p', origin: 'subagent', role: 'worker', authority: 'none' })
    expect(ownershipOk(s)[0]).toBe(true)
  })

  it('缺轴 / 非法轴 → not ok 且给出原因', () => {
    const [ok, reasons] = ownershipOk({ id: '', parentId: null, origin: 'subagent', role: '', authority: 'bogus' })
    expect(ok).toBe(false)
    expect(reasons.length).toBeGreaterThan(0)
  })
})

// ============ 缺省映射冒充（现状缺陷复现，R2） ============
describe('缺省映射冒充（现状缺陷复现）', () => {
  it('subagent-start 无 subagent 载荷时，块身份必须中性 unknown（修前为 governance=红）', () => {
    const handleBlockTransition = vi.fn().mockResolvedValue(undefined)
    const callbacks = createSubagentCallbacks({
      blockManager: {
        hasInitialPlaceholder: false,
        initialPlaceholderBlockId: null,
        handleBlockTransition,
        smartBlockUpdate: vi.fn()
      } as never,
      assistantMsgId: 'msg-1',
      topicId: 'topic-1',
      getState: () => ({ messageBlocks: { entities: {} } }) as never
    })

    callbacks.onRawData({ type: 'subagent-start', ref: 'r1', task: 't' })

    const block = handleBlockTransition.mock.calls[0][0] as { subagent: { name: string; kind: string } }
    expect(block.subagent.kind).toBe('unknown')
    expect(block.subagent.name).not.toBe('Homura')
  })

  it('toDelegatedView 缺 kind 时必须中性 unknown（修前为 governance=红）', () => {
    const view = toDelegatedView({
      childSessionId: 'c',
      ref: 'r',
      subagent: { name: '', kind: '' },
      status: 'success'
    } as never)
    expect(view.kind).toBe('unknown')
  })

  it('视觉取值经注册表查表（非法 kind 不得冒充治理琥珀）', () => {
    const neutral = getSubagentKindColor('bogus_kind')
    expect(visualMarkOf('unknown')).toBe('mark:neutral')
    expect(neutral).not.toBe('#d4a017')
  })
})
