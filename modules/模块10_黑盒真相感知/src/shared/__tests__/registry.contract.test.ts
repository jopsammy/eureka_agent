// 契约投影对齐断言（f9 P2）——probesRegistry.ts 只读投影与
// public/schema/blackbox/probes.registry.json @1.0.0（唯一数据源）逐字段钉死对齐。
// 投影漂移即转红；契约变更走 s0601，契约改则投影跟着改。
import { describe, it, expect } from 'vitest'
import * as fs from 'node:fs'
import * as path from 'node:path'
import {
  CHAIN_SEGMENTS,
  MULTI_INSTANCE,
  PRESENTATION,
  PROBES,
  REGISTRY_VERSION,
  RUNTIME_PARAMS,
  STRUCTURAL_WHITELIST,
  THRESHOLDS,
  VERDICT_RULE_SET
} from '../probesRegistry'

const REPO_ROOT = path.resolve(__dirname, '..', '..', '..', '..', '..')
const REGISTRY_PATH = path.join(REPO_ROOT, 'public', 'schema', 'blackbox', 'probes.registry.json')

interface RegistryJson {
  version: string
  thresholds: Record<string, unknown>
  verdictRuleSet: { rules: Array<{ observation: string; verdict: string }> }
  probes: Array<Record<string, unknown>>
  chainSegments: Array<Record<string, unknown>>
  presentation: Record<string, unknown>
  structuralWhitelist: Record<string, unknown>
  multiInstance: Record<string, unknown>
  /** 1.1.0〔E35〕顶层可选节（运行期参数化机制登记）。 */
  runtimeParams?: Record<string, unknown>
}

const registry = JSON.parse(fs.readFileSync(REGISTRY_PATH, 'utf8')) as RegistryJson

describe('registry 契约投影逐字段对齐（唯一数据源 = probes.registry.json）', () => {
  it('version 对齐', () => {
    expect(REGISTRY_VERSION).toBe(registry.version)
  })

  it('thresholds 三阈值对齐（标定依据留在契约侧，不复制）', () => {
    expect(THRESHOLDS.T_MIN_MS).toBe(registry.thresholds.T_min_ms)
    expect(THRESHOLDS.T_IDLE_MS).toBe(registry.thresholds.T_idle_ms)
    expect(THRESHOLDS.T_PATH_OK_MS).toBe(registry.thresholds.T_path_ok_ms)
  })

  it('verdictRuleSet 判定规则集对齐（observation→verdict 全映射）', () => {
    const contractMap: Record<string, string> = {}
    for (const r of registry.verdictRuleSet.rules) contractMap[r.observation] = r.verdict
    expect({ ...VERDICT_RULE_SET }).toEqual(contractMap)
  })

  it('probes 探针清单对齐（数量 + 逐条目逐字段，含 null 语义；1.1.0〔E35〕增四个可选键——旧探针缺省 = 契约侧缺席，toEqual 对 absent/undefined 视为相等）', () => {
    expect(PROBES.length).toBe(registry.probes.length)
    const keys = [
      'id', 'target', 'kind', 'endpoint', 'timeoutMs', 'enabledWhen',
      'T_idle_ms', 'phase', 'chainSegment', 'verdictRules', 'cadenceTier',
      'expectStatus', 'endpointTemplate', 'params', 'discipline'
    ] as const
    registry.probes.forEach((contractProbe, i) => {
      const proj = PROBES[i] as unknown as Record<string, unknown>
      expect(proj.id).toBe(contractProbe.id)
      for (const k of keys) expect(proj[k]).toEqual(contractProbe[k])
    })
  })

  it('chainSegments 链段对齐（positional 按位钉死：位置 = 身份）', () => {
    expect(CHAIN_SEGMENTS.length).toBe(registry.chainSegments.length)
    registry.chainSegments.forEach((seg, i) => {
      expect({ ...CHAIN_SEGMENTS[i] }).toEqual(seg)
    })
  })

  it('presentation 三面呈现契约对齐（compressRange / absent / chainLine）', () => {
    expect(JSON.parse(JSON.stringify(PRESENTATION))).toEqual(registry.presentation)
  })

  it('structuralWhitelist 白名单对齐（T1 #15 收紧项）', () => {
    expect(JSON.parse(JSON.stringify(STRUCTURAL_WHITELIST))).toEqual(registry.structuralWhitelist)
  })

  it('multiInstance 多实例语义对齐（人类裁决 #17，顶层字段）', () => {
    expect(JSON.parse(JSON.stringify(MULTI_INSTANCE))).toEqual(registry.multiInstance)
  })

  it('runtimeParams 运行期参数化机制节对齐（1.1.0〔E35〕四键逐字一致）', () => {
    expect(registry.runtimeParams).toBeDefined()
    expect(JSON.parse(JSON.stringify(RUNTIME_PARAMS))).toEqual(registry.runtimeParams)
  })

  it('verdictRuleSet 冻结六条未随 1.1.0 扩面漂移（五态判读零回归的契约面锚）', () => {
    expect(registry.verdictRuleSet.rules).toHaveLength(6)
    expect(JSON.parse(JSON.stringify(VERDICT_RULE_SET))).toEqual({
      tcp_refused: 'FAILED',
      tcp_timeout: 'UNKNOWN',
      http_5xx: 'FAILED',
      probe_self_failure: 'UNKNOWN',
      field_missing: 'UNKNOWN',
      not_instrumented: 'UNKNOWN'
    })
  })

  it('1.3.0〔问题2〕桥口/核口参数化的必然连带：既有探针中 N1-N4 与 KRL-HEALTH 新增 endpointTemplate/params（endpoint 置 null），其余四条零新增键', () => {
    // 未参数化的既有探针（行为与 1.1.0 逐字一致）：零新增键
    const untouchedOldIds = new Set(['N5', 'N6', 'N7', 'WCH-HEARTBEAT'])
    const oldKeys = new Set([
      'id', 'target', 'kind', 'endpoint', 'timeoutMs', 'enabledWhen',
      'T_idle_ms', 'phase', 'chainSegment', 'verdictRules', 'cadenceTier'
    ])
    for (const p of registry.probes) {
      if (!untouchedOldIds.has(String(p.id))) continue
      for (const k of Object.keys(p)) {
        expect(oldKeys.has(k), `未参数化探针 ${p.id} 出现新增键 ${k}（非 add-only）`).toBe(true)
      }
    }
    // N1-N4（1.2.0〔F-1〕桥口运行期参数化）+ KRL-HEALTH（1.3.0 核口运行期参数化）：
    // endpoint 置 null + endpointTemplate + params
    for (const p of registry.probes) {
      if (!new Set(['N1', 'N2', 'N3', 'N4', 'KRL-HEALTH']).has(String(p.id))) continue
      expect(p.endpoint, `${p.id} 参数化后 endpoint 须为 null`).toBeNull()
      expect(typeof p.endpointTemplate, `${p.id} 须有 endpointTemplate`).toBe('string')
      expect(Array.isArray(p.params), `${p.id} 须有 params`).toBe(true)
    }
  })
})

// ---------------------------------------------------------------------------
// 1.2.0〔F-1〕probes.schema.json ↔ probes.registry.json 一致性自证（防再漂移）
//
// 权威实例 = probes.registry.json；schema 的每处 per-instance const 必须与其一致——
// 任一侧漂移即转红。等价于 evidence
// batch3p/verify_schema_registry_consistency.py 的机械断言（Draft7 执行级 + 字段级）。
// ---------------------------------------------------------------------------
const SCHEMA_PATH = path.join(REPO_ROOT, 'public', 'schema', 'blackbox', 'probes.schema.json')

interface ProbesSchemaJson {
  properties: {
    version: { const: string }
    probes: { allOf: Array<{ contains: { properties: Record<string, { const: unknown }> } }> }
    chainSegments: { items: Array<{ allOf: Array<{ properties?: Record<string, { const: unknown }> }> }> }
  }
  definitions: {
    Probe: { properties: { params: { items: { properties: { source: { enum: string[] } } } } } }
  }
}

const schema = JSON.parse(fs.readFileSync(SCHEMA_PATH, 'utf8')) as ProbesSchemaJson
// 运行期参数化探针（1.2.0〔F-1〕六条桥口 + 1.3.0 核口 KRL-HEALTH）——schema per-instance 必须钉死其 endpoint/endpointTemplate/params。
const BRG_SIX = ['N1', 'N2', 'N3', 'N4', 'BRG-HIST-ERRSEM', 'BRG-ABORT-ERRSEM'] as const
const PARAM_PROBES = [...BRG_SIX, 'KRL-HEALTH'] as const

describe('probes.schema.json ↔ probes.registry.json 一致性（1.2.0 同步自证，防再漂移）', () => {
  const schemaContainsById = new Map<string, Record<string, { const: unknown }>>()
  for (const c of schema.properties.probes.allOf) {
    const id = c.contains.properties.id?.const
    if (typeof id === 'string') schemaContainsById.set(id, c.contains.properties)
  }
  const registryById = new Map(registry.probes.map((p) => [String(p.id), p]))

  it('version：schema const 与 registry.version 一致', () => {
    expect(schema.properties.version.const).toBe(registry.version)
  })

  it('参数化探针 per-instance 钉死：endpoint / endpointTemplate / params 的 schema const == registry 值（桥口六条 + 核口 KRL-HEALTH）', () => {
    for (const id of PARAM_PROBES) {
      const props = schemaContainsById.get(id)
      const probe = registryById.get(id)
      expect(props, `${id} 未在 schema per-instance 钉死`).toBeDefined()
      expect(probe, `${id} 未在 registry 在册`).toBeDefined()
      for (const k of ['endpoint', 'endpointTemplate', 'params'] as const) {
        expect(props![k], `${id}.${k} 未被 schema 钉死（缺 const）`).toBeDefined()
        expect(props![k].const, `${id}.${k} schema const 与 registry 不一致`).toEqual(probe![k])
      }
    }
  })

  it('chainSegments positional label：schema const 逐位 == registry（BRG 段「桥接」去写死端口）', () => {
    const labels = schema.properties.chainSegments.items.map((it) => it.allOf[1].properties?.label.const)
    expect(labels).toEqual(registry.chainSegments.map((s) => s.label))
    expect(labels[2]).toBe('桥接')
  })

  it('Probe.params.source 词表覆盖 registry 全部实际使用值（含 runtime.bridgeActualBase / runtime.kernelActualBase）', () => {
    const enumVals = schema.definitions.Probe.properties.params.items.properties.source.enum
    const used = new Set<string>()
    for (const p of registry.probes) {
      const params = p.params as Array<{ source: string }> | undefined
      for (const prm of params ?? []) used.add(prm.source)
    }
    expect([...used].sort()).toEqual(['runtime.bridgeActualBase', 'runtime.kernelActualBase'])
    for (const s of used) expect(enumVals, `source ${s} 不在 schema 词表`).toContain(s)
  })
})
