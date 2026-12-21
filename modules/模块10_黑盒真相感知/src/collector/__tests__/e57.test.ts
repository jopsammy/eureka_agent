/**
 * E57（f14 / F14c / SB7+，人类 2026-09-30 调优 #3 重点项）：blackbox 语义化导出与诊断
 * ——模块10 侧（导出包 v2 四节的组装面 + 检出器纯函数）。
 *
 * 覆盖 checklist §9.2 E57 行的模块10 份额：
 * - T① 结构：v2 各节 schema 承认 + required 零变更（降级容忍）+ 快照组装在场 + 渲染帧剥离；
 * - T② 异常：五类合成 fixture（unknown / 孤儿 / 环 / 越权 / 请示被吞）各被检出 + 可读诊断
 *   + 不崩溃 + 不冒充（I11）；
 * - T③ 基线：pythonJsonDumpsBytes 与 SB0 M1 基线同口径（m1_count.py EVENTS 逐字节复算）；
 * - V 前置：tree 重建（depth/rootId/双 id 空间）。
 *
 * 红先证（I8）：改前 1.7.0 无四节定义 / 无检出函数 → 本文件 import 失败 + 契约断言红
 * （红输出 = evidence/SB7+/e57/red_m10_e57.txt；归因锚 = red_attribution.md）。
 */
import { describe, expect, it } from 'vitest'
import * as fs from 'node:fs'
import * as path from 'node:path'

import { BlackboxOrchestrator, detectAnomalies, pythonJsonDumpsBytes, rebuildSessionTree } from '../orchestrator'
import type { BlackboxHost, ProbeOutcome, U6CardReading } from '../types'

const REPO_ROOT = path.resolve(__dirname, '..', '..', '..', '..', '..')
const SCHEMA_FILE = path.join(REPO_ROOT, 'public', 'schema', 'blackbox', 'snapshot.schema.json')
const schema = JSON.parse(fs.readFileSync(SCHEMA_FILE, 'utf8')) as {
  required?: string[]
  properties: Record<string, { type?: string; required?: string[]; properties?: Record<string, unknown> }>
}

/** 1.7.0 基线（required 零变更判据的对照值——MINOR add-only 不得触碰）。 */
const TOP_REQUIRED_170 = ['meta', 'processBus', 'chainLine', 'sessionRing', 'moduleMatrix', 'governance', 'eventTail', 'selfState']

const T0 = 1_789_720_000_000

/** SB0 M1 基线复算口径的固定 id（m1_count.py:15-20 逐字）。 */
const M1_KID = 'ses_097c2ef94ffedO2KuHnWZL8XoH' // 28
const M1_CID = 'session_1759200000000_abc123def45' // 33
const M1_REF_TASK = 'task_' + M1_KID // 33
const M1_REF_GOV = 'S2:步1' // 6
const M1_REF_SUB = '6a1f3c2e-0d4b-4a7e-9c1f-2b3d4e5f6a7b' // 36

// ---------------------------------------------------------------------------
// host fixture
// ---------------------------------------------------------------------------

interface TreeRowFixture {
  rowId: string
  kernelSessionId: string | null
  parentSessionId: string | null
  origin?: string | null
  agentName?: string | null
  updatedAtMs?: number | null
}

function makeE57Host(opts: {
  rows?: TreeRowFixture[]
  activeIds?: string[]
  childStatus?: (kernelId: string) => string
  delegation?: () => Promise<unknown> | null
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
        return (opts.rows ?? []).map((r) => ({
          agentSessionId: r.kernelSessionId,
          parentSessionId: r.parentSessionId,
          updatedAtMs: r.updatedAtMs ?? T0 - 1_000,
          ...(r.origin !== undefined ? { source: r.origin } : {}),
          rowId: r.rowId,
          name: r.agentName ?? null
        }))
      },
      listActiveKernelSessionIds: () => opts.activeIds ?? [],
      childStatus: (id: string) => (opts.childStatus ? (opts.childStatus(id) as never) : ('unknown' as never))
    },
    governance: { lockRoot: () => null },
    delegation: opts.delegation as never
  } as BlackboxHost
}

/** 三层树 fixture：main → child → grandchild（健康形态）。 */
function healthyRows(): TreeRowFixture[] {
  return [
    { rowId: 'session_main', kernelSessionId: 'ses_main', parentSessionId: null, origin: 'user', agentName: '主会话', updatedAtMs: T0 - 100 },
    { rowId: 'session_c1', kernelSessionId: 'ses_c1', parentSessionId: 'session_main', origin: 'delegation', agentName: '(@Homura subagent)', updatedAtMs: T0 - 200 },
    { rowId: 'session_g1', kernelSessionId: 'ses_g1', parentSessionId: 'session_c1', origin: 'delegation', agentName: '(@GN-004 subagent)', updatedAtMs: T0 - 300 }
  ]
}

// ---------------------------------------------------------------------------
// T① 契约面（改前红：1.7.0 无四节 / const 1.7.0）
// ---------------------------------------------------------------------------

describe('E57 T①：契约面——snapshot.schema.json 1.8.0 四可选节 add-only', () => {
  it('meta.schemaVersion const = 1.10.0（契约面 + orchestrator 产出同步）', async () => {
    expect(schema.properties.meta.properties?.schemaVersion).toMatchObject({ const: '1.10.0' })
    const o = new BlackboxOrchestrator(makeE57Host({}))
    const s = await o.getSnapshot()
    expect(s.meta.schemaVersion).toBe('1.10.0')
  })

  it('四 v2 节在 schema properties 在场（改前红：1.7.0 无定义 → additionalProperties:false 下拒收）', () => {
    expect(schema.properties.tree).toBeDefined()
    expect(schema.properties.stateTimeline).toBeDefined()
    expect(schema.properties.envelopeMetrics).toBeDefined()
    expect(schema.properties.anomalies).toBeDefined()
  })

  it('required 零变更：顶层 required 与 1.7.0 基线逐字一致（旧消费者/旧导出包降级不破）', () => {
    expect(schema.required ?? []).toEqual(TOP_REQUIRED_170)
    for (const k of ['tree', 'stateTimeline', 'envelopeMetrics', 'anomalies']) {
      expect(schema.required ?? []).not.toContain(k)
    }
  })

  it('anomalies.kind 枚举钉死（六类，I11 不得冒充已知语义）', () => {
    const items = schema.properties.anomalies.properties?.items as { items: { properties: { kind: { enum: string[] } } } }
    expect(items.items.properties.kind.enum).toEqual([
      'unknown_form',
      'orphan',
      'cycle',
      'depth_mismatch',
      'unauthorized_parent_claim',
      'swallowed_request'
    ])
  })
})

// ---------------------------------------------------------------------------
// V 前置：tree 重建
// ---------------------------------------------------------------------------

describe('E57 V 前置：rebuildSessionTree（cherry 行 id 空间 + 双 id + depth/rootId）', () => {
  it('健康三层树：depth 0/1/2、rootId=根、节点 id=rowId、kernelSessionId 并排', () => {
    const { nodes } = rebuildSessionTree(healthyRows().map(toRow), {
      activeKernelIds: ['ses_main'],
      childStatusOf: () => 'succeeded',
      nowMs: T0
    })
    expect(nodes.map((n) => n.id)).toEqual(['session_main', 'session_c1', 'session_g1'])
    const byId = new Map(nodes.map((n) => [n.id, n]))
    expect(byId.get('session_main')).toMatchObject({ depth: 0, rootId: 'session_main', kernelSessionId: 'ses_main', status: 'running' })
    expect(byId.get('session_c1')).toMatchObject({ depth: 1, rootId: 'session_main', origin: 'delegation', status: 'succeeded' })
    expect(byId.get('session_g1')).toMatchObject({ depth: 2, rootId: 'session_main' })
  })

  it('孤儿：parentId 指向不存在行 → depth/rootId = null（不静默挂根，IV3 I3.4）', () => {
    const rows = [
      { rowId: 'session_main', kernelSessionId: 'ses_main', parentSessionId: null },
      { rowId: 'session_orphan', kernelSessionId: 'ses_orphan', parentSessionId: 'session_ghost' }
    ]
    const { nodes } = rebuildSessionTree(rows, { activeKernelIds: [], childStatusOf: () => 'idle', nowMs: T0 })
    const byId = new Map(nodes.map((n) => [n.id, n]))
    expect(byId.get('session_orphan')).toMatchObject({ depth: null, rootId: null })
  })

  it('环：A→B→A → 环上节点 depth=null（迭代上溯有界，不死循环）', () => {
    const rows = [
      { rowId: 'session_a', kernelSessionId: 'ses_a', parentSessionId: 'session_b' },
      { rowId: 'session_b', kernelSessionId: 'ses_b', parentSessionId: 'session_a' }
    ]
    const { nodes } = rebuildSessionTree(rows, { activeKernelIds: [], childStatusOf: () => 'idle', nowMs: T0 })
    for (const n of nodes) expect(n.depth).toBeNull()
  })

  it('截断有界：节点超上界 → truncatedCount 显式（totalCount = 全量真相）', () => {
    const rows: Array<{ rowId: string; kernelSessionId: string; parentSessionId: string | null }> = []
    for (let i = 0; i < 70; i++) {
      rows.push({ rowId: `session_${i}`, kernelSessionId: `ses_${i}`, parentSessionId: i === 0 ? null : `session_${i - 1}` })
    }
    const r = rebuildSessionTree(rows, { activeKernelIds: [], childStatusOf: () => 'idle', nowMs: T0 })
    expect(r.totalCount).toBe(70)
    expect(r.truncatedCount).toBe(70 - r.nodes.length)
    expect(r.nodes.length).toBeLessThanOrEqual(64)
  })

  it('缺 rowId 的旧行：跳过 + reason 标注（数据面不足不冒充）', () => {
    const r = rebuildSessionTree(
      [
        { rowId: '', kernelSessionId: 'ses_x', parentSessionId: null },
        { rowId: 'session_ok', kernelSessionId: 'ses_ok', parentSessionId: null }
      ],
      { activeKernelIds: [], childStatusOf: () => 'idle', nowMs: T0 }
    )
    expect(r.nodes.map((n) => n.id)).toEqual(['session_ok'])
    expect(r.reason).toContain('row_id')
  })
})

function toRow(f: TreeRowFixture): { rowId: string; kernelSessionId: string | null; parentSessionId: string | null; origin: string | null; agentName: string | null; updatedAtMs: number | null } {
  return {
    rowId: f.rowId,
    kernelSessionId: f.kernelSessionId,
    parentSessionId: f.parentSessionId,
    origin: f.origin ?? null,
    agentName: f.agentName ?? null,
    updatedAtMs: f.updatedAtMs ?? null
  }
}

// ---------------------------------------------------------------------------
// T② 五类异常检出（合成 fixture；改前红：无检出函数）
// ---------------------------------------------------------------------------

describe('E57 T②：detectAnomalies 五类异常检出（I11：不崩溃/不冒充）', () => {
  const baseRows = (): TreeRowFixture[] => [
    { rowId: 'session_main', kernelSessionId: 'ses_main', parentSessionId: null, origin: 'user', agentName: 'main', updatedAtMs: T0 },
    { rowId: 'session_c1', kernelSessionId: 'ses_c1', parentSessionId: 'session_main', origin: 'delegation', agentName: 'c1', updatedAtMs: T0 }
  ]

  function detectWith(
    rows: TreeRowFixture[],
    extra?: {
      claims?: Array<{ parentSessionId: string; childSessionId: string; atMs: number; type: string }>
      pendingList?: Array<{ submissionId: string; submissionType?: string; status?: string; targetTail?: string; createdAtMs?: number; ageMs?: number | null }>
      u6Card?: U6CardReading | null
      childStatus?: (k: string) => string
    }
  ) {
    const tree = rebuildSessionTree(rows.map(toRow), { activeKernelIds: [], childStatusOf: extra?.childStatus ?? (() => 'succeeded'), nowMs: T0 })
    return detectAnomalies({
      treeNodes: tree.nodes,
      claims: extra?.claims ?? [],
      pendingList: extra?.pendingList,
      u6Card: extra?.u6Card,
      nowMs: T0
    })
  }

  it('unknown（未知来源形态）：origin=x-federation → unknown_form 检出，原值呈现不映射已知类', () => {
    const rows = baseRows()
    rows[1] = { ...rows[1], origin: 'x-federation' }
    const { items } = detectWith(rows)
    const hits = items.filter((i) => i.kind === 'unknown_form')
    expect(hits.length).toBe(1)
    expect(hits[0].sessionId).toBe('ses_c1')
    expect(hits[0].detail).toContain('x-federation')
  })

  it('unknown（未知治理形态）：治理源 + 词表外签名 (@X-Federation subagent) → unknown_form（live 修正口径：delegation 源的 (@explore subagent) 通用委派签名不触发）', () => {
    // 治理源 + 词表外签名 → 检出
    const govRows = baseRows()
    govRows[1] = { ...govRows[1], origin: 'governance', agentName: '(@X-Federation subagent)' }
    const { items } = detectWith(govRows)
    expect(items.some((i) => i.kind === 'unknown_form' && i.detail.includes('X-Federation'))).toBe(true)
    // task 委派源（delegation）+ 任意 agent 签名 → 不触发（通用签名，X=核 agent 名不可枚举——live 实测 @explore 6 条误报的修正）
    const taskRows = baseRows()
    taskRows[1] = { ...taskRows[1], origin: 'delegation', agentName: '(@explore subagent)' }
    const { items: taskItems } = detectWith(taskRows)
    expect(taskItems.some((i) => i.kind === 'unknown_form' && i.evidence === 'governance_signature_unknown')).toBe(false)
  })

  it('unknown（协调器视野外）：status=unknown → unknown_form（detail 注 status_unknown）', () => {
    const { items } = detectWith(baseRows(), { childStatus: () => 'unknown' })
    expect(items.some((i) => i.kind === 'unknown_form' && i.detail.includes('status_unknown'))).toBe(true)
  })

  it('孤儿：parentId 指向不存在节点 → orphan 检出（detail 可读）', () => {
    const rows = baseRows()
    rows.push({ rowId: 'session_orphan', kernelSessionId: 'ses_orphan', parentSessionId: 'session_ghost', origin: 'delegation', agentName: 'orphan' })
    const { items } = detectWith(rows)
    const hit = items.find((i) => i.kind === 'orphan')
    expect(hit).toBeDefined()
    expect(hit?.rowSessionId).toBe('session_orphan')
    expect(hit?.detail).toContain('session_ghost')
  })

  it('环：A→B→A → 环上每节点各一条 cycle（detail 列环成员）', () => {
    const rows = [
      { rowId: 'session_a', kernelSessionId: 'ses_a', parentSessionId: 'session_b', origin: 'delegation', agentName: 'a' },
      { rowId: 'session_b', kernelSessionId: 'ses_b', parentSessionId: 'session_a', origin: 'delegation', agentName: 'b' }
    ]
    const { items } = detectWith(rows)
    const cycles = items.filter((i) => i.kind === 'cycle')
    expect(cycles.length).toBe(2)
    expect(cycles[0].detail).toContain('session_a')
    expect(cycles[0].detail).toContain('session_b')
  })

  it('越权：事件声称父 ≠ 结构父 → unauthorized_parent_claim；child 不在树 → 不误报', () => {
    const claims = [
      // 声称 ses_c1 的父是 session_evil（真实父 = session_main）→ 检出
      { parentSessionId: 'session_evil', childSessionId: 'ses_c1', atMs: T0 - 50, type: 'subagent-start' },
      // child 不在树（ses_unknown_child）→ 不可判定，不误报
      { parentSessionId: 'session_main', childSessionId: 'ses_unknown_child', atMs: T0 - 60, type: 'subagent-start' },
      // 声称与结构一致 → 不检出
      { parentSessionId: 'session_main', childSessionId: 'ses_c1', atMs: T0 - 70, type: 'subagent-start' }
    ]
    const { items } = detectWith(baseRows(), { claims })
    const hits = items.filter((i) => i.kind === 'unauthorized_parent_claim')
    expect(hits.length).toBe(1)
    expect(hits[0].detail).toContain('session_evil')
  })

  // E6（F16 批 A）：越权检出器跨 id 空间归一——claim.parentSessionId 运行期承载核 id
  // （ses_*），childNode.parentId 为行 id（session_*）；跨空间直接比较恒不等 → 恒误报
  // （真实包 blackbox_20261004_231408 32 条批量误报）。红先证（I8 两跑制）：
  // 改前 R1/R3 红（误报）、R2 绿；修复后全绿；消融（还原修复）R1 回红；fail-open
  // 消融（核 id 一律 skip）R2 回红。证据 = test_reports/f16_live/e6_i8_redgreen.md。
  it('越权·R1（跨空间零误报）：claim parent = 真父的核 id（ses_main）→ 不误报', () => {
    const claims = [
      // child ses_c1 结构父行 = session_main；claim 声称父 = ses_main（真父但核空间）
      { parentSessionId: 'ses_main', childSessionId: 'ses_c1', atMs: T0 - 50, type: 'subagent-start' }
    ]
    const { items } = detectWith(baseRows(), { claims })
    const hits = items.filter((i) => i.kind === 'unauthorized_parent_claim')
    expect(hits.length).toBe(0)
  })

  it('越权·R2（真越权仍检出）：claim parent = 他会话核 id（ses_other，树内可映射）→ 检出', () => {
    const rows = baseRows()
    rows.push({ rowId: 'session_other', kernelSessionId: 'ses_other', parentSessionId: 'session_main', origin: 'delegation', agentName: 'other', updatedAtMs: T0 })
    const claims = [
      // ses_other 在树内（映射到 session_other ≠ session_main）→ 真越权，仍须检出
      { parentSessionId: 'ses_other', childSessionId: 'ses_c1', atMs: T0 - 50, type: 'subagent-start' }
    ]
    const { items } = detectWith(rows, { claims })
    const hits = items.filter((i) => i.kind === 'unauthorized_parent_claim')
    expect(hits.length).toBe(1)
    expect(hits[0].detail).toContain('ses_other')
  })

  it('越权·R3（当前不可判定）：claim parent 核 id 不在树（ses_ghost）→ skip 不误报', () => {
    const claims = [
      { parentSessionId: 'ses_ghost', childSessionId: 'ses_c1', atMs: T0 - 50, type: 'subagent-start' }
    ]
    const { items } = detectWith(baseRows(), { claims })
    const hits = items.filter((i) => i.kind === 'unauthorized_parent_claim')
    expect(hits.length).toBe(0)
  })

  it('请示被吞·分叉形态：pendingList 非空 + u6Card 在场 + 卡计数 0 → swallowed_request', () => {
    const pending = [{ submissionId: 'sub_1', submissionType: 'contract_write', status: 'awaiting_human', targetTail: 'x.json', createdAtMs: T0 - 3_600_000, ageMs: 3_600_000 }]
    const u6: U6CardReading = { present: true, sessionId: null, level: 'panel', hidden: false, pendingCount: 0 }
    const { items } = detectWith(baseRows(), { pendingList: pending, u6Card: u6 })
    const hit = items.find((i) => i.kind === 'swallowed_request')
    expect(hit).toBeDefined()
    expect(hit?.detail).toContain('sub_1')
  })

  it('请示被吞·超龄形态：age 47.5h（> 48h 新鲜窗 − 1h）→ swallowed_request（即将被新鲜窗静默滤除）', () => {
    const age = 47.5 * 3_600_000
    const pending = [{ submissionId: 'sub_old', submissionType: 'contract_write', status: 'awaiting_human', targetTail: 'y.json', createdAtMs: T0 - age, ageMs: age }]
    const { items } = detectWith(baseRows(), { pendingList: pending, u6Card: undefined })
    const hit = items.find((i) => i.kind === 'swallowed_request')
    expect(hit).toBeDefined()
    expect(hit?.detail).toContain('sub_old')
    expect(hit?.detail).toContain('47.5')
  })

  it('请示被吞·正常形态不误报：age 30min + 卡计数一致 → 无 swallowed_request', () => {
    const pending = [{ submissionId: 'sub_new', submissionType: 'contract_write', status: 'awaiting_human', targetTail: 'z.json', createdAtMs: T0 - 1_800_000, ageMs: 1_800_000 }]
    const u6: U6CardReading = { present: true, sessionId: null, level: 'bar', hidden: false, pendingCount: 1 }
    const { items } = detectWith(baseRows(), { pendingList: pending, u6Card: u6 })
    expect(items.some((i) => i.kind === 'swallowed_request')).toBe(false)
  })

  it('detectors 三值：数据源缺席（pendingList=null / 树为空）→ absent 显式登记，不当作无异常；route_trace 面登记 E58 缺席', () => {
    const { detectors } = detectAnomalies({ treeNodes: [], claims: [], pendingList: null, u6Card: null, nowMs: T0 })
    expect(detectors.structural.state).toBe('absent')
    expect(detectors.swallowed_request.state).toBe('absent')
    expect(detectors.swallowed_request.absentReasons).toContain('route_trace_absent')
  })

  it('I11 容错：畸形 fixture（重复 rowId / 空 agentName / null 字段）不抛穿，检出面照常产出', () => {
    const rows = [
      { rowId: 'session_dup', kernelSessionId: 'ses_dup', parentSessionId: null, origin: null, agentName: null },
      { rowId: 'session_dup', kernelSessionId: 'ses_dup2', parentSessionId: 'session_dup', origin: 'delegation', agentName: '' }
    ]
    expect(() => detectWith(rows)).not.toThrow()
    const { items } = detectWith(rows)
    expect(Array.isArray(items)).toBe(true)
  })
})

// ---------------------------------------------------------------------------
// T③ 基线对照：pythonJsonDumpsBytes 与 SB0 M1 同口径
// ---------------------------------------------------------------------------

describe('E57 T③：pythonJsonDumpsBytes——与 SB0 M1 基线同口径（m1_count.py 逐字节复算）', () => {
  it('分隔符口径：Python json.dumps 默认 ", "/": "（JS JSON.stringify 无空格 → 须补偿）', () => {
    // 期望值 = Python 实测（json.dumps(..., ensure_ascii=False).encode('utf-8') 长度）
    expect(pythonJsonDumpsBytes({ a: 1 })).toBe(8) // {"a": 1}
    expect(pythonJsonDumpsBytes({ a: { b: 2 } })).toBe(15) // {"a": {"b": 2}}
    expect(pythonJsonDumpsBytes([1, 2])).toBe(6) // [1, 2]
    expect(pythonJsonDumpsBytes({})).toBe(2)
    expect(pythonJsonDumpsBytes([])).toBe(2)
  })

  it('UTF-8 字节口径：CJK 每字符 3B（ensure_ascii=False 不转义；裸字符串序列化含引号对）', () => {
    expect(pythonJsonDumpsBytes({ x: '你' })).toBe(12) // {"x": "你"} = 9 ASCII + 3B(你)
    expect(pythonJsonDumpsBytes('你')).toBe(5) // "你" = 引号对 2B + 3B（Python json.dumps 同口径）
    expect(pythonJsonDumpsBytes(null)).toBe(4)
    expect(pythonJsonDumpsBytes(true)).toBe(4)
  })

  it('M1 基线复算：E2/E3/E4/E9 四类确定字段事件逐字节 = 基线表值（254/292/251/174 B）', () => {
    // E2 subagent-finish(task)：m1_count.py:50-57
    expect(
      pythonJsonDumpsBytes({
        type: 'subagent-finish',
        ref: M1_REF_TASK,
        childSessionId: M1_KID,
        parentSessionId: M1_CID,
        status: 'completed',
        sessionID: M1_CID
      })
    ).toBe(254)
    // E3 subagent-start(Homura)：m1_count.py:61-69
    expect(
      pythonJsonDumpsBytes({
        type: 'subagent-start',
        subagent: { name: 'Homura', kind: 'governance' },
        ref: M1_REF_GOV,
        childSessionId: M1_KID,
        parentSessionId: M1_CID,
        task: '写治理锚点: S2:步1',
        sessionID: M1_CID
      })
    ).toBe(292)
    // E4 subagent-finish(Homura)：m1_count.py:73-81
    expect(
      pythonJsonDumpsBytes({
        type: 'subagent-finish',
        ref: M1_REF_GOV,
        anchorPath: 'D:/eureka_agent/.anchors/S2_步1.json',
        status: '已闭合',
        decision: '通过',
        parentSessionId: M1_CID,
        sessionID: M1_CID
      })
    ).toBe(251)
    // E9 renderer finish：m1_count.py:138-147
    expect(
      pythonJsonDumpsBytes({
        type: 'raw',
        rawValue: {
          type: 'subagent-finish',
          ref: M1_REF_GOV,
          anchorPath: 'D:/eureka_agent/.anchors/S2_步1.json',
          status: '已闭合',
          decision: '通过'
        }
      })
    ).toBe(174)
  })
})

// ---------------------------------------------------------------------------
// E57-b/c：stateTimeline 与 envelopeMetrics 的组装面（经 orchestrator 事件驱动）
// ---------------------------------------------------------------------------

describe('E57-b：stateTimeline 组装（三 scope，事件驱动）', () => {
  it('kernel scope：session.status busy→idle 迁移入环（首见 from=null；同值不产生迁移）', async () => {
    const o = new BlackboxOrchestrator(makeE57Host({}))
    o.appendKernelEvent({ type: 'session.status', atMs: T0, sessionId: 'ses_a', status: 'busy' })
    o.appendKernelEvent({ type: 'session.status', atMs: T0 + 10, sessionId: 'ses_a', status: 'busy' }) // 同值
    o.appendKernelEvent({ type: 'session.status', atMs: T0 + 20, sessionId: 'ses_a', status: 'idle' })
    const s = await o.getSnapshot()
    const tl = s.stateTimeline
    expect(tl).toBeDefined()
    const kernel = tl!.transitions.filter((t) => t.scope === 'kernel')
    expect(kernel.length).toBe(2) // null→busy, busy→idle（同值不记）
    expect(kernel[0]).toMatchObject({ sessionId: 'ses_a', from: null, to: 'busy' })
    expect(kernel[1]).toMatchObject({ sessionId: 'ses_a', from: 'busy', to: 'idle' })
  })

  it('lifecycle scope：subagent-start/finish → spawned/finished（evidence = 事件 type）', async () => {
    const o = new BlackboxOrchestrator(makeE57Host({}))
    o.appendKernelEvent({ type: 'subagent-start', atMs: T0, sessionId: 'ses_parent', childSessionId: 'ses_c1', parentSessionId: 'session_main' })
    o.appendKernelEvent({ type: 'subagent-finish', atMs: T0 + 5_000, sessionId: 'ses_parent', childSessionId: 'ses_c1', parentSessionId: 'session_main' })
    const s = await o.getSnapshot()
    const life = s.stateTimeline!.transitions.filter((t) => t.scope === 'lifecycle')
    expect(life.map((t) => t.to)).toEqual(['spawned', 'finished'])
    expect(life[0].sessionId).toBe('ses_c1')
  })

  it('coordinator scope：两次快照间子会话七态变化 → 迁移入环（evidence=coordinator.diff）', async () => {
    let status = 'running'
    const o = new BlackboxOrchestrator(makeE57Host({ rows: healthyRows(), childStatus: () => status }))
    await o.getSnapshot() // 首观建基线
    status = 'succeeded'
    await o.getSnapshot() // 迁移
    const coord = (await o.getSnapshot()).stateTimeline!.transitions.filter((t) => t.scope === 'coordinator')
    // healthyRows 含两个子会话（c1 + g1）——七态同变即两条（逐节点结构化，非文本摘要的单行聚合）
    expect(coord.length).toBe(2)
    expect(coord.find((t) => t.sessionId === 'ses_c1')).toMatchObject({ sessionId: 'ses_c1', from: 'running', to: 'succeeded', evidence: 'coordinator.diff' })
    expect(coord.find((t) => t.sessionId === 'ses_g1')).toMatchObject({ from: 'running', to: 'succeeded' })
  })

  it('投影有界：transitions ≤ 128 + droppedTransitions 显式', async () => {
    const o = new BlackboxOrchestrator(makeE57Host({}))
    for (let i = 0; i < 130; i++) {
      o.appendKernelEvent({ type: 'session.status', atMs: T0 + i, sessionId: `ses_${i % 5}`, status: i % 2 === 0 ? 'busy' : 'idle' })
    }
    const tl = (await o.getSnapshot()).stateTimeline!
    expect(tl.transitions.length).toBeLessThanOrEqual(128)
    expect(tl.droppedTransitions).toBeGreaterThan(0)
  })
})

describe('E57-c：envelopeMetrics 组装（信封字节 + spawn 间隔）', () => {
  it('byType：tap 附带 envelopeBytes → per-type count/min/max/p50（M1 口径键）', async () => {
    const o = new BlackboxOrchestrator(makeE57Host({}))
    for (const bytes of [100, 200, 300, 400, 500]) {
      o.appendKernelEvent({ type: 'subagent-start', atMs: T0, sessionId: 'ses_p', envelopeBytes: bytes })
    }
    const em = (await o.getSnapshot()).envelopeMetrics!
    expect(em.byteMetric.measurement).toBe('python_json_dumps_utf8_bytes')
    const row = em.byteMetric.byType.find((r) => r.type === 'subagent-start')
    expect(row).toMatchObject({ count: 5, minBytes: 100, maxBytes: 500, p50Bytes: 300 })
    expect(em.baselineRef.m1).toContain('m1_envelope_bytes')
    expect(em.baselineRef.m3).toContain('m3_latency_baseline')
  })

  it('spawnLatency：task 工具 → subagent-start 间隔（basis 显式，M3 L-A 口径差异声明在契约）', async () => {
    const o = new BlackboxOrchestrator(makeE57Host({}))
    o.appendKernelEvent({ type: 'session.next.tool.called', atMs: T0, sessionId: 'ses_parent', toolName: 'task', callId: 'call_1' })
    o.appendKernelEvent({ type: 'subagent-start', atMs: T0 + 1_200, sessionId: 'ses_parent', childSessionId: 'ses_c1' })
    const em = (await o.getSnapshot()).envelopeMetrics!
    expect(em.spawnLatency).not.toBeNull()
    expect(em.spawnLatency!.basis).toBe('task_tool_to_subagent_start')
    expect(em.spawnLatency!.samples).toBe(1)
    expect(em.spawnLatency!.p50Ms).toBe(1_200)
  })
})

// ---------------------------------------------------------------------------
// T① 组装面：getSnapshot 含四节 + runPanelTier 渲染帧剥离（帧预算口径）
// ---------------------------------------------------------------------------

describe('E57 帧预算：渲染帧剥离四 v2 节（getSnapshot/ring/导出保留）', () => {
  it('getSnapshot 含四节；runPanelTier 帧 snapshot 无四节（渲染帧 48KB 哨兵零增量）', async () => {
    const o = new BlackboxOrchestrator(makeE57Host({ rows: healthyRows() }))
    const full = await o.getSnapshot()
    expect(full.tree).toBeDefined()
    expect(full.stateTimeline).toBeDefined()
    expect(full.envelopeMetrics).toBeDefined()
    expect(full.anomalies).toBeDefined()

    o.setPanelOpen(true)
    const r = await o.runPanelTier()
    expect(r).not.toBeNull()
    const frameSnap = r!.frame.snapshot
    expect(frameSnap.tree).toBeUndefined()
    expect(frameSnap.stateTimeline).toBeUndefined()
    expect(frameSnap.envelopeMetrics).toBeUndefined()
    expect(frameSnap.anomalies).toBeUndefined()
  })
})
