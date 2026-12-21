/**
 * E50（f14 / F14c / SB7+ / OB-55）：blackbox 导出增强四缺口——模块10 侧红先证。
 *
 * 四子项的模块10 面：
 * - E50-a：delegation.sampledFrom 口径透传（回退采样实现侧在 cherry，本面钉契约与透传）；
 * - E50-d：watcherAudit 节组装 + 畸形根机械判定 classifyMalformedRoot（脱敏前）；
 * - E50-b/c：纯 cherry 导出模板面（模块10 无实现），本文件钉契约承认面。
 *
 * 红先证（I8）：
 * - 契约红：改前 1.6.0 无 watcherAudit 节 / 无 delegation.sampledFrom → additionalProperties:false
 *   下消费方拒收（先例 = blackboxHostPromptSubmitWiring.test.ts E31）；
 * - 运行期红：SA0 导出包实物（blackbox_20260930_124505）delegation.children=[] +
 *   reason=no_active_parent、无 watcherAudit 节（evidence/SA0_recon/00 §4）。
 * 绿：1.7.0 契约 + orchestrator 组装透传。
 */
import { describe, expect, it } from 'vitest'
import * as fs from 'node:fs'
import * as path from 'node:path'

import { BlackboxOrchestrator, classifyMalformedRoot } from '../orchestrator'
import type { BlackboxHost, DelegationChild } from '../types'
import type { M8TruthSource } from '../types'
import type { ProbeOutcome } from '../types'

const REPO_ROOT = path.resolve(__dirname, '..', '..', '..', '..', '..')
const SCHEMA_FILE = path.join(REPO_ROOT, 'public', 'schema', 'blackbox', 'snapshot.schema.json')

/** 1.6.0 基线（required 零变更判据的对照值——MINOR add-only 不得触碰）。 */
const TOP_REQUIRED_160 = ['meta', 'processBus', 'chainLine', 'sessionRing', 'moduleMatrix', 'governance', 'eventTail', 'selfState']
const DELEGATION_REQUIRED_160 = ['children', 'asOfMs']

const T0 = 1_789_720_000_000

function makeE50Host(overrides: {
  delegation?: () => Promise<{ children: DelegationChild[]; sampledFrom: 'active_turns' | 'recent_main_fallback' | null } | null>
  m8?: () => M8TruthSource | null
}): BlackboxHost {
  return {
    executors: {
      async http() {
        return { ok: true, latencyMs: 12 } as ProbeOutcome
      },
      async tcp() {
        return { ok: true, latencyMs: 8 } as ProbeOutcome
      },
      async internal() {
        return { ok: true, latencyMs: 5 } as ProbeOutcome
      }
    },
    enabledContext: () => ({ mode: 'dev', watcherHostEnabled: true, implemented: true }),
    nowMs: () => T0,
    uptimeMs: () => 2_531_000,
    distMd5: () => ({ blackbox: 'b'.repeat(32), idePanel: 'a'.repeat(32) }),
    runtimeParams: (source: string) => (source === 'runtime.bridgeActualBase' ? 'http://127.0.0.1:8770' : null),
    channelAlive: () => true,
    sessions: {
      async listSessions() {
        return [
          { agentSessionId: 'ses_main_1', parentSessionId: null, updatedAtMs: T0 - 1_000 },
          { agentSessionId: 'ses_child_1', parentSessionId: 'ses_main_1', updatedAtMs: T0 - 2_000 }
        ]
      },
      listActiveKernelSessionIds: () => [],
      childStatus: () => 'unknown'
    },
    governance: { lockRoot: () => null },
    delegation: overrides.delegation,
    m8: overrides.m8
  } as BlackboxHost
}

// ------------------------------------------------------------------ E50-d：classifyMalformedRoot

describe('E50-d：畸形根机械判定（classifyMalformedRoot，Windows 参考系，脱敏前执行）', () => {
  it('d:sandbox（盘符无分隔符——OB-15/OB-35 G6 实证形态）→ missing_separator', () => {
    expect(classifyMalformedRoot('d:sandbox')).toBe('missing_separator')
  })
  it('盘符+反斜杠/正斜杠 = 合法（不标注）', () => {
    expect(classifyMalformedRoot('d:\\eureka_agent')).toBeNull()
    expect(classifyMalformedRoot('d:/eureka_agent')).toBeNull()
    expect(classifyMalformedRoot('D:\\Ws\\A')).toBeNull()
  })
  it('UNC 与根前导 = 合法', () => {
    expect(classifyMalformedRoot('\\\\server\\share')).toBeNull()
    expect(classifyMalformedRoot('\\root')).toBeNull()
    expect(classifyMalformedRoot('/root')).toBeNull()
  })
  it('相对形态（裸目录名）→ not_absolute；空串 → empty', () => {
    expect(classifyMalformedRoot('eureka_agent')).toBe('not_absolute')
    expect(classifyMalformedRoot('')).toBe('empty')
  })
})

// ------------------------------------------------------------------ E50-d：watcherAudit 组装

describe('E50-d：watcherAudit 节组装（desiredRoots vs watchedRoots 对照 + 畸形标注）', () => {
  const m8WithMalformed = (): M8TruthSource => ({
    watcherState: 'RUNNING',
    isHung: false,
    lastHeartbeatAtMs: T0 - 500,
    lastFrameAtMs: T0 - 500,
    watchedRoots: ['d:\\eureka_agent', 'd:sandbox', 'eureka_agent'],
    desiredRoots: ['d:\\eureka_agent', 'd:\\sandbox']
  })

  it('红（改前无节）→ 绿：快照含 watcherAudit 且对照齐全', async () => {
    const o = new BlackboxOrchestrator(makeE50Host({ m8: m8WithMalformed }))
    const s = await o.getSnapshot()
    expect(s.watcherAudit).toBeDefined() // 改前：undefined → 红
    const wa = s.watcherAudit!
    expect(wa.desiredRoots).toEqual(['d:\\eureka_agent', 'd:\\sandbox'])
    expect(wa.watchedRoots).toEqual(['d:\\eureka_agent', 'd:sandbox', 'eureka_agent'])
    expect(wa.rootsDiff).toEqual({ missing: ['d:\\sandbox'], extra: ['d:sandbox', 'eureka_agent'] })
    expect(wa.watchedCount).toBe(3)
    expect(wa.asOfMs).toBe(T0)
  })

  it('畸形根标注：d:sandbox→missing_separator（watched 侧）、eureka_agent→not_absolute（watched 侧）、desired 侧全合法零标注', async () => {
    const o = new BlackboxOrchestrator(makeE50Host({ m8: m8WithMalformed }))
    const s = await o.getSnapshot()
    const mf = s.watcherAudit!.malformedRoots
    expect(mf).toHaveLength(2)
    expect(mf).toContainEqual({ root: 'd:sandbox', issue: 'missing_separator', scope: 'watched' })
    expect(mf).toContainEqual({ root: 'eureka_agent', issue: 'not_absolute', scope: 'watched' })
  })

  it('同根两侧畸形各记一条（desired 与 watched 都含 d:sandbox）', async () => {
    const o = new BlackboxOrchestrator(
      makeE50Host({
        m8: () => ({
          watcherState: 'RUNNING',
          isHung: false,
          lastHeartbeatAtMs: T0,
          watchedRoots: ['d:sandbox'],
          desiredRoots: ['d:sandbox']
        })
      })
    )
    const s = await o.getSnapshot()
    expect(s.watcherAudit!.malformedRoots).toEqual([
      { root: 'd:sandbox', issue: 'missing_separator', scope: 'desired' },
      { root: 'd:sandbox', issue: 'missing_separator', scope: 'watched' }
    ])
  })

  it('降级容忍：宿主未注入 m8 → watcherAudit 节缺席（消费方判降级，与 M8 UNKNOWN 同源）', async () => {
    const o = new BlackboxOrchestrator(makeE50Host({}))
    const s = await o.getSnapshot()
    expect(s.watcherAudit).toBeUndefined()
  })

  it('降级容忍：desiredRoots 缺席（宿主旧形态）→ null 不伪造 + rootsDiff null', async () => {
    const o = new BlackboxOrchestrator(
      makeE50Host({
        m8: () => ({ watcherState: 'RUNNING', isHung: false, lastHeartbeatAtMs: T0, watchedRoots: ['d:\\a'] })
      })
    )
    const s = await o.getSnapshot()
    expect(s.watcherAudit!.desiredRoots).toBeNull()
    expect(s.watcherAudit!.rootsDiff).toBeNull()
    expect(s.watcherAudit!.watchedRoots).toEqual(['d:\\a'])
  })
})

// ------------------------------------------------------------------ E50-a：sampledFrom 透传

describe('E50-a：delegation.sampledFrom 口径透传（回退采样实现侧在 cherry）', () => {
  const child = (sid: string): DelegationChild => ({
    sessionId: sid,
    rowSessionId: `row_${sid}`,
    parentSessionId: 'ses_main_recent',
    kind: 'child',
    governanceType: null,
    source: 'delegation',
    status: 'succeeded',
    registeredAtMs: null
  })

  it('红（改前无字段）→ 绿：回退口径 sampledFrom=recent_main_fallback 透传', async () => {
    const o = new BlackboxOrchestrator(
      makeE50Host({
        delegation: async () => ({ children: [child('ses_c1')], sampledFrom: 'recent_main_fallback' })
      })
    )
    const s = await o.getSnapshot()
    expect(s.delegation).toBeDefined()
    expect(s.delegation!.children).toHaveLength(1) // 委派观测面可用（SA0 红：恒空）
    expect(s.delegation!.sampledFrom).toBe('recent_main_fallback') // 改前：无此键 → 红
  })

  it('active 口径透传：sampledFrom=active_turns', async () => {
    const o = new BlackboxOrchestrator(
      makeE50Host({
        delegation: async () => ({ children: [child('ses_c2')], sampledFrom: 'active_turns' })
      })
    )
    const s = await o.getSnapshot()
    expect(s.delegation!.sampledFrom).toBe('active_turns')
  })

  it('源返回 null（回退后仍无子会话）→ children 空 + reason=no_active_parent + sampledFrom null（三值互证）', async () => {
    const o = new BlackboxOrchestrator(makeE50Host({ delegation: async () => null }))
    const s = await o.getSnapshot()
    expect(s.delegation!.children).toEqual([])
    expect(s.delegation!.reason).toBe('no_active_parent')
    expect(s.delegation!.sampledFrom).toBeNull()
  })

  it('截断标注保持：children 超 64 → reason=truncated_at_64', async () => {
    const many: DelegationChild[] = Array.from({ length: 70 }, (_, i) => child(`ses_c${i}`))
    const o = new BlackboxOrchestrator(
      makeE50Host({ delegation: async () => ({ children: many, sampledFrom: 'recent_main_fallback' }) })
    )
    const s = await o.getSnapshot()
    expect(s.delegation!.children).toHaveLength(64)
    expect(s.delegation!.reason).toBe('truncated_at_64')
  })
})

// ------------------------------------------------------------------ 契约承认面（1.7.0）

describe('E50：契约承认面 + required 零变更基线（消费侧降级证明）', () => {
  const schema = JSON.parse(fs.readFileSync(SCHEMA_FILE, 'utf8')) as {
    properties: {
      meta: { properties: { schemaVersion: { const: string } } }
      delegation: { required?: string[]; properties: Record<string, unknown> }
      watcherAudit: { required?: string[]; properties: Record<string, unknown> }
    }
    required?: string[]
  }

  it('红（改前 1.6.0 无定义 → additionalProperties:false 下消费方拒收）→ 绿：1.7.0 承认 watcherAudit 节与 delegation.sampledFrom', () => {
    expect(schema.properties.meta.properties.schemaVersion.const).toBe('1.10.0')
    expect(schema.properties.watcherAudit).toBeDefined()
    expect(schema.properties.delegation.properties.sampledFrom).toBeDefined()
  })

  it('required 零变更：顶层与 delegation 的 required 与 1.6.0 基线逐字一致（旧消费者降级不破）', () => {
    expect(schema.required ?? []).toEqual(TOP_REQUIRED_160)
    expect(schema.properties.delegation.required ?? []).toEqual(DELEGATION_REQUIRED_160)
  })

  it('watcherAudit 节形态：required 仅 asOfMs + malformedRoots.issue/scope 枚举钉死', () => {
    const wa = schema.properties.watcherAudit
    expect(wa.required ?? []).toEqual(['asOfMs'])
    const mf = wa.properties.malformedRoots as { maxItems?: number; items: { properties: { issue: { enum: string[] }; scope: { enum: string[] } } } }
    expect(mf.maxItems).toBe(32)
    expect(mf.items.properties.issue.enum).toEqual(['missing_separator', 'not_absolute', 'empty'])
    expect(mf.items.properties.scope.enum).toEqual(['desired', 'watched'])
  })

  it('sampledFrom 枚举钉死（active_turns | recent_main_fallback | null）', () => {
    const sf = schema.properties.delegation.properties.sampledFrom as { enum: (string | null)[] }
    expect(sf.enum).toEqual(['active_turns', 'recent_main_fallback', null])
  })

  it('快照版本演进：meta.schemaVersion=1.10.0（orchestrator 产出）', async () => {
    const o = new BlackboxOrchestrator(makeE50Host({}))
    const s = await o.getSnapshot()
    expect(s.meta.schemaVersion).toBe('1.10.0')
  })
})
