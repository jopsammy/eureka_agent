/**
 * E57（f14 / F14c / SB7+，人类 2026-09-30 调优 #3 重点项）消费侧测试（cherry blackbox 导出面）。
 *
 * checklist §9.2 E57 行的 cherry 份额：
 * - T① 结构：导出包 v2 四新文件落盘（tree/state-timeline/envelope-metrics/anomalies）+
 *   节缺席降级形态（absent JSON 说明头）+ README v2 段；
 * - T② 异常：五类异常 fixture 经快照 anomalies 节 → anomalies.json 落盘 + README 呈现
 *   （检出器逻辑的机械面在模块10 e57.test.ts；本面钉落盘/脱敏/呈现管线）；
 * - T③ 基线：kernelEventFields 的 envelopeBytes 注入（pythonJsonDumpsBytes 口径——
 *   M1 基线 E2/E3/E4/E9 事件复算）+ 声称对提取（parentSessionId/childSessionId）；
 * - E57-e：app_log_tail 语义分级（E50 去噪之上的 [level][category] ses=- role=- depth=- 前缀）。
 *
 * 红先证（I8）：本文件写在实现前——旧 runDiagnosticsExport 只写五件（无四新文件 → 红）、
 * 旧 kernelEventFields 无三新字段（红）、旧 buildAppLogTail 无语义前缀（红）。
 * 红输出 = evidence/SB7+/e57/red_cherry_e57.txt。
 */
import { mkdtemp, readFile, readdir, rm } from 'node:fs/promises'
import { join } from 'node:path'

import { BlackboxOrchestrator } from '@eureka/blackbox'
import type { AnomaliesSection, BlackboxHost, BlackboxSnapshot, ProbeOutcome, TreeSection } from '@eureka/blackbox'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// index.ts 装配链重依赖替身化（kernelEventFields.test.ts 同款先例——本体为纯函数）
vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))
vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))
vi.mock('../../agents/services/SessionService', () => ({
  sessionService: {
    listGateSessions: vi.fn(async () => []),
    registerChildSession: vi.fn(),
    getKernelSessionMapping: vi.fn(() => null)
  }
}))
vi.mock('@main/services/WindowService', () => ({
  windowService: { getMainWindow: vi.fn(() => null) }
}))
vi.mock('../../ApiServerService', () => ({
  apiServerService: { isRunning: vi.fn(() => false) }
}))
vi.mock('../../agents/services/EurekaAgentService', () => ({
  globalEventStream: { tap: vi.fn(), isConnected: true },
  childSessionCoordinator: { getStatus: vi.fn(() => ({ state: 'unknown' })) },
  sessionRelay: { listActiveKernelSessionIds: vi.fn(() => []) }
}))

import { kernelEventFields } from '../index'
import { BringupRecorder, buildAppLogTail, buildReadmeTxt, buildV2SectionJson, classifyLogLine, runDiagnosticsExport } from '../export'

const T0 = 1_789_760_000_000

/** SB0 M1 基线复算口径的固定 id（m1_count.py:15-20 逐字）。 */
const M1_KID = 'ses_097c2ef94ffedO2KuHnWZL8XoH'
const M1_CID = 'session_1759200000000_abc123def45'
const M1_REF_TASK = 'task_' + M1_KID
const M1_REF_GOV = 'S2:步1'

/** 带三层树的宿主（sessions 源带 rowId/name——1.8.0 数据面）。 */
function makeE57Host(): BlackboxHost {
  return {
    executors: {
      http: async () => ({ ok: true, latencyMs: 5 } as ProbeOutcome),
      tcp: async () => ({ ok: true, latencyMs: 3 } as ProbeOutcome),
      internal: async () => ({ ok: true, latencyMs: 1 } as ProbeOutcome)
    },
    enabledContext: () => ({ mode: 'dev', watcherHostEnabled: true, implemented: true }),
    nowMs: () => T0,
    uptimeMs: () => 2_531_000,
    distMd5: () => ({ blackbox: 'b'.repeat(32), idePanel: null }),
    channelAlive: () => true,
    sessions: {
      listSessions: async () => [
        { agentSessionId: 'ses_main', parentSessionId: null, updatedAtMs: T0 - 100, source: 'user', rowId: 'session_main', name: '主会话' },
        { agentSessionId: 'ses_c1', parentSessionId: 'session_main', updatedAtMs: T0 - 200, source: 'delegation', rowId: 'session_c1', name: '(@Homura subagent)' }
      ],
      listActiveKernelSessionIds: () => [],
      childStatus: () => 'succeeded' as never
    },
    governance: { lockRoot: () => null }
  }
}

let tmpDir: string

beforeEach(async () => {
  // main.setup.ts 的 node:os mock 无 tmpdir 出口 → 取真实 os 模块（export.test.ts 先例）
  const realOs = await vi.importActual<typeof import('node:os')>('node:os')
  tmpDir = await mkdtemp(join(realOs.tmpdir(), 'e57-export-'))
})

afterEach(async () => {
  await rm(tmpDir, { recursive: true, force: true })
})

// ------------------------------------------------------------------ T①：导出包 v2 结构

describe('E57 T①：导出包 v2 四新文件落盘（runDiagnosticsExport）', () => {
  it('红（旧导出只有五件）→ 绿：tree/state-timeline/envelope-metrics/anomalies 四文件在场且为合法 JSON', async () => {
    const orch = new BlackboxOrchestrator(makeE57Host())
    const result = await runDiagnosticsExport(
      {
        getSnapshot: () => orch.getSnapshot(),
        bringup: new BringupRecorder(T0),
        nowMs: () => T0,
        emitProgress: () => {},
        
      },
      tmpDir
    )
    const files = await readdir(result.exportPath)
    for (const f of ['tree.json', 'state-timeline.json', 'envelope-metrics.json', 'anomalies.json']) {
      expect(files, `导出包缺 ${f}`).toContain(f) // 旧实现五件 → 红
      const parsed = JSON.parse(await readFile(join(result.exportPath, f), 'utf8'))
      expect(parsed).toBeTruthy()
    }
  })

  it('tree.json 内容 = 快照 tree 节（结构可判：三层节点 + depth/rootId）；snapshot.json 同刻含四节', async () => {
    const orch = new BlackboxOrchestrator(makeE57Host())
    const result = await runDiagnosticsExport(
      { getSnapshot: () => orch.getSnapshot(), bringup: new BringupRecorder(T0), nowMs: () => T0, emitProgress: () => {},  },
      tmpDir
    )
    const treeFile = JSON.parse(await readFile(join(result.exportPath, 'tree.json'), 'utf8')) as TreeSection
    expect(treeFile.nodes.map((n) => n.id)).toEqual(['session_main', 'session_c1'])
    expect(treeFile.nodes[1]).toMatchObject({ depth: 1, rootId: 'session_main', kernelSessionId: 'ses_c1', origin: 'delegation' })
    const snap = JSON.parse(await readFile(join(result.exportPath, 'snapshot.json'), 'utf8')) as BlackboxSnapshot
    expect(snap.tree).toBeDefined()
    expect(snap.stateTimeline).toBeDefined()
    expect(snap.envelopeMetrics).toBeDefined()
    expect(snap.anomalies).toBeDefined()
    expect(snap.meta.schemaVersion).toBe('1.10.0')
  })

  it('节缺席降级：buildV2SectionJson(undefined) → absent JSON 说明头（不静默空文件）', () => {
    const out = buildV2SectionJson(undefined, 'tree')
    const parsed = JSON.parse(out) as { absent: boolean; reason: string }
    expect(parsed.absent).toBe(true)
    expect(parsed.reason).toContain('tree')
  })

  it('隐私 #9：tree 节 agentName 含路径时导出面只留末段（deepSanitizeExport 统一收口）', async () => {
    const orch = new BlackboxOrchestrator(makeE57Host())
    // 经 runDiagnosticsExport 的脱敏管道（deepSanitizeExport）——在快照源注入路径形态 name
    const snap = await orch.getSnapshot()
    ;(snap.tree as TreeSection).nodes[0].agentName = 'd:\\secret\\path\\会话A'
    const result = await runDiagnosticsExport(
      { getSnapshot: async () => snap, bringup: new BringupRecorder(T0), nowMs: () => T0, emitProgress: () => {},  },
      tmpDir
    )
    const treeFile = await readFile(join(result.exportPath, 'tree.json'), 'utf8')
    expect(treeFile).not.toContain('d:\\\\secret') // 完整路径不进导出物
    expect(treeFile).toContain('会话A') // 末段保留（可读性）
  })
})

// ------------------------------------------------------------------ T②：异常呈现管线

describe('E57 T②：五类异常经导出管线落盘 + README 呈现', () => {
  const anomalySnap = (): BlackboxSnapshot => {
    const base = {
      meta: { capturedAtMs: T0, uptimeMs: 1_000, schemaVersion: '1.10.0', distMd5: { blackbox: null, idePanel: null } },
      processBus: [],
      chainLine: { pulseAgeMs: 420, state: 'continuous', T_path_ok_ms: 1500, asOfMs: T0 },
      sessionRing: { sessions: [], asOfMs: T0 },
      moduleMatrix: { cells: [], asOfMs: T0 },
      governance: { pendingCount: 1, lockRoot: null, lastEventSummary: null, asOfMs: T0 },
      eventTail: { events: [], seqCursor: 3, channelAlive: true, firstSeq: 1, droppedCount: 0, suppressedCount: 0, aggregatedCount: 0, asOfMs: T0 },
      selfState: { blackboxOnline: true }
    }
    const anomalies: AnomaliesSection = {
      items: [
        { kind: 'unknown_form', sessionId: 'ses_c1', rowSessionId: 'session_c1', detail: 'source_vocabulary_miss: origin="x-federation" 不在已知词表（原值呈现，不归类）', evidence: 'source_vocabulary_miss', detectedAtMs: T0 },
        { kind: 'orphan', sessionId: 'ses_o', rowSessionId: 'session_o', detail: 'parent_not_in_nodes: parentId=session_ghost 指向不存在节点', evidence: 'parent_not_in_nodes', detectedAtMs: T0 },
        { kind: 'cycle', sessionId: 'ses_a', rowSessionId: 'session_a', detail: 'cycle_members: parent 链成环 [session_a→session_b→session_a]', evidence: 'cycle_members', detectedAtMs: T0 },
        { kind: 'unauthorized_parent_claim', sessionId: 'ses_c1', rowSessionId: 'session_c1', detail: 'claim_vs_structure: subagent-start 声称 parent=session_evil 但结构父=session_main', evidence: 'claim_vs_structure', detectedAtMs: T0 },
        { kind: 'swallowed_request', detail: 'pending_divergence: 账本待裁决 sub_1 在场但 u6Card.pendingCount=0', evidence: 'pending_divergence', detectedAtMs: T0 }
      ],
      detectors: {
        structural: { state: 'evaluated' },
        unauthorized_claims: { state: 'evaluated' },
        swallowed_request: { state: 'evaluated', absentReasons: ['route_trace_absent'] }
      },
      asOfMs: T0
    }
    return { ...base, anomalies } as unknown as BlackboxSnapshot
  }

  it('五类 fixture（unknown/孤儿/环/越权/请示被吞）各一条 → anomalies.json 落盘且 kind 齐全', async () => {
    const result = await runDiagnosticsExport(
      { getSnapshot: async () => anomalySnap(), bringup: new BringupRecorder(T0), nowMs: () => T0, emitProgress: () => {},  },
      tmpDir
    )
    const ano = JSON.parse(await readFile(join(result.exportPath, 'anomalies.json'), 'utf8')) as AnomaliesSection
    expect(ano.items.map((i) => i.kind)).toEqual(['unknown_form', 'orphan', 'cycle', 'unauthorized_parent_claim', 'swallowed_request'])
    // I11 呈现面：unknown 原值呈现（x-federation 不被映射为已知类）
    expect(ano.items[0].detail).toContain('x-federation')
    // detectors 三值在场：route_trace_absent（E58 契约未落地的结构性缺席）显式登记
    expect(ano.detectors.swallowed_request.absentReasons).toContain('route_trace_absent')
  })

  it('README 异常段：五类各占行 + 检出器状态行 + 「absent ≠ 无异常」提示', () => {
    const readme = buildReadmeTxt(anomalySnap(), new BringupRecorder(T0))
    expect(readme).toContain('[unknown_form]')
    expect(readme).toContain('[orphan]')
    expect(readme).toContain('[cycle]')
    expect(readme).toContain('[unauthorized_parent_claim]')
    expect(readme).toContain('[swallowed_request]')
    expect(readme).toContain('检出器状态')
    expect(readme).toContain('route_trace_absent')
  })

  it('零异常 + absent 检出器：items=0 行呈现「须与检出器状态并读」（不冒充无异常）', () => {
    const snap = anomalySnap()
    snap.anomalies!.items = []
    snap.anomalies!.detectors.structural = { state: 'absent', absentReasons: ['tree_absent'] }
    const readme = buildReadmeTxt(snap, new BringupRecorder(T0))
    expect(readme).toContain('异常条目: 0（须与检出器状态并读')
    expect(readme).toContain('tree_absent')
  })
})

// ------------------------------------------------------------------ T③：kernelEventFields 注入面 + 基线口径

describe('E57 T③：kernelEventFields 三新字段（envelopeBytes / 声称对）——M1 基线同口径', () => {
  it('E2 事件（task 合成器 subagent-finish）→ envelopeBytes = 254（M1 基线表值，Python 复算）', () => {
    const event = {
      type: 'subagent-finish',
      ref: M1_REF_TASK,
      childSessionId: M1_KID,
      parentSessionId: M1_CID,
      status: 'completed',
      sessionID: M1_CID
    }
    const f = kernelEventFields(event, T0)
    expect(f.envelopeBytes).toBe(254) // m1_count.py E2 行 json_bytes
  })

  it('E3 事件（Homura subagent-start）→ envelopeBytes = 292（M1 基线表值）', () => {
    const event = {
      type: 'subagent-start',
      subagent: { name: 'Homura', kind: 'governance' },
      ref: M1_REF_GOV,
      childSessionId: M1_KID,
      parentSessionId: M1_CID,
      task: '写治理锚点: S2:步1',
      sessionID: M1_CID
    }
    const f = kernelEventFields(event, T0)
    expect(f.envelopeBytes).toBe(292) // m1_count.py E3 行
  })

  it('声称对提取：扁平 subagent-start 的 parentSessionId/childSessionId 注入（越权检定输入面）', () => {
    const event = {
      type: 'subagent-start',
      subagent: { name: 'Homura', kind: 'governance' },
      ref: M1_REF_GOV,
      childSessionId: M1_KID,
      parentSessionId: M1_CID,
      sessionID: M1_CID
    }
    const f = kernelEventFields(event, T0)
    expect(f.parentSessionId).toBe(M1_CID)
    expect(f.childSessionId).toBe(M1_KID)
  })

  it('核 v2 嵌套事件（无声称对键）→ parentSessionId/childSessionId = null 诚实（不伪造）', () => {
    const event = { type: 'session.status', data: { sessionID: M1_KID, status: 'busy' }, id: 'evt_1' }
    const f = kernelEventFields(event, T0)
    expect(f.parentSessionId).toBeNull()
    expect(f.childSessionId).toBeNull()
    expect(f.envelopeBytes).toBeGreaterThan(0)
  })
})

// ------------------------------------------------------------------ E57-e：log-tail 语义分级

describe('E57-e：app_log_tail 语义分级（E50 去噪之上）', () => {
  it('红（旧无前缀）→ 绿：信息行带 [level][category] ses=- role=- depth=- 前缀', () => {
    const input = [`{"level":"info","message":"Child sessions listed for ses_abc123","timestamp":"t1"}`]
    const out = buildAppLogTail({ lines: input, rawTailCount: 2, noiseFiltered: 1 })
    expect(out).toMatch(/\[info\]\[session\] ses=ses_abc123 role=- depth=-/) // 旧实现无前缀 → 红
  })

  it('分类窄规则：治理词 → governance；SSE/kernel 词 → kernel；未命中 → unknown（不冒充）', () => {
    expect(classifyLogLine('{"level":"info","message":"Homura 已拉起写锚点"}').category).toBe('governance')
    expect(classifyLogLine('{"level":"info","message":"SSE event forwarded"}').category).toBe('kernel')
    expect(classifyLogLine('not a json line').category).toBe('unknown')
  })

  it('同 (prefix, 原文) 连续重复聚合 ×N + 分级透明统计头（semantic 行）', () => {
    const dup = `{"level":"debug","message":"Listing child sessions","timestamp":"t1"}`
    const out = buildAppLogTail({ lines: [dup, dup, dup], rawTailCount: 3, noiseFiltered: 0 })
    expect(out).toContain('×3')
    expect(out).toContain('# semantic（1.8.0 E57-e 分级透明）')
    expect(out).toContain('session=3')
  })

  it('role/depth 语义边界：前缀显式 `-`（F14a 四轴字段未落地，不冒充）', () => {
    const out = buildAppLogTail({ lines: [`{"level":"info","message":"x"}`], rawTailCount: 1, noiseFiltered: 0 })
    expect(out).toMatch(/role=- depth=-/)
    expect(out).toContain('role/depth 当前不可得，显式 -')
  })
})
