/**
 * collector/orchestrator.ts——探针编排器（f9 T4 核心）。
 *
 * 职责（融合稿 §九 + tasks.md T4）：
 * - 节拍三层级机械执行：tier2（链层，恒 500ms，永不降频）与 tier3（面板专属，
 *   面板展开才采样）由宿主定时器驱动；本类只提供 tick 入口，不自持定时器
 *   （保持纯逻辑可测，定时器在 cherry services/blackbox/runtime.ts）。
 * - HTTP 探针并发 ≤3（轮内串行分片）；超时/异常一律落契约 observation 值域。
 * - 电平推送：链帧/快照帧语义签名未变 → 返回 null（不推）；pulse 帧无条件。
 * - 事件缓冲：有界环形 2000（硬要求）；快照帧携带可见窗（≤200）且受
 *   单帧 ≤48KB 哨兵预算裁剪（20260921_模块10_帧预算哨兵值重设计 §一重定标；
 *   超限说明设计跑偏——裁剪最旧者并上报 overBudget 标志，不静默）。
 * - 隐私口径（#9）：所有事件/治理摘要入缓冲前经 sanitizeSummary（路径只留末段）。
 *
 * 链线判定的主进程侧纪律（frames 契约「最终判定在渲染层完成，本字段仅作透传参考」）：
 * 主进程不持有渲染层本地 PULSE AGE → pulseAgeMs 恒 null；state 恒 fail-closed
 * 'broken'（未证实畅通绝不映射为连续——§2.5 异常不映射为正常外观的同原则）。
 * 渲染层收帧后以本地 PULSE AGE 重判覆盖。导出包须含真实 PULSE AGE 的需求
 * 登记为融合稿 §十二 #23（T7 裁决点：ipc exportDiagnostics 请求是否加挂渲染层上报）。
 */

import type { AggregateRow, KernelEventFields } from '../shared/eventPolicy'
import {
  ActivityHistogram,
  HISTOGRAM_BUCKET_MS,
  STREAM_END_KIND,
  STREAM_KIND_LABEL,
  StreamAggregator,
  aggregateRowSummary,
  classifyKernelEvent,
  milestoneSummary,
  shortSession
} from '../shared/eventPolicy'
import {
  CHAIN_SAMPLE_INTERVAL_MS,
  EVENT_BUFFER_MEMORY_LINES,
  FRAME_PAYLOAD_MAX_BYTES,
  GOVERNANCE_FRESH_WINDOW_MS,
  HTTP_PROBE_CONCURRENCY_MAX,
  PULSE_INTERVAL_MS,
  SESSION_RING_ACTIVE_MAX,
  SESSION_RING_WARM_MAX,
  SESSION_RING_WINDOW_MAX,
  SESSION_WARM_WINDOW_MS,
  WATCHER_COALESCE_WINDOW_MS
} from '../shared/cadence'
import { WARM_DECAY_MS } from '../shared/chainGeometry'
import { CHAIN_SEGMENTS, PROBES, THRESHOLDS, resolveEndpointTemplate } from '../shared/probesRegistry'
import { CHAIN_ORDER, PANEL_AREA1_ORDER } from '../shared/spatialOrder'
import type { ChainMember, FiveState, Observation, ProbeKind } from '../shared/types'
import type { ProbeEntry } from '../shared/probesRegistry'
import type {
  AnomaliesSection,
  AnomalyItem,
  BlackboxHost,
  BlackboxSnapshot,
  ChainFrame,
  ChainNodeState,
  DelegationChild,
  DelegationSection,
  EnvelopeMetricsSection,
  EnvelopeTypeRow,
  EventTailItem,
  MalformedRoot,
  ModuleMatrixCell,
  ModuleUnitId,
  PendingListItem,
  ProbeOutcome,
  ProbeResult,
  ProcessBusMember,
  ProcessBusRow,
  PulseFrame,
  RendererProbeSection,
  SnapshotFrame,
  StateTimelineSection,
  StateTransition,
  TreeSection,
  TurnTraceTurn,
  WatcherAuditSection
} from './types'
import { expectStatusMatch, isProbeEnabled, verdictOf } from './verdict'

/** 快照可见事件窗（§九：可见 200 行 / 内存 2000 行有界环形） */
const EVENT_VISIBLE_WINDOW = 200

/** 1.3.0（E29-α P0-C）：governance.pendingList 明细上界（契约 maxItems = 64） */
const GOVERNANCE_PENDING_LIST_MAX = 64

/** 1.3.0（E29-α P0-C）：delegation.children 明细上界（契约 maxItems = 64） */
const DELEGATION_CHILDREN_MAX = 64

/** 1.7.0（E50-d）：watcherAudit.malformedRoots 上界（契约 maxItems = 32）。 */
const WATCHER_AUDIT_MALFORMED_MAX = 32

// ---------- 1.8.0（E57）语义化导出与诊断——容量/词表常量 ----------

/** E57-a：tree.nodes 上界（契约 maxItems = 64；帧预算定标见变更档 §2.3）。 */
const TREE_NODES_MAX = 64

/** E57-b：状态迁移环容量（环形 FIFO，快照投影取尾）。 */
const STATE_TRANSITION_RING = 256

/** E57-b：快照内 transitions 投影上界（契约 maxItems = 128；帧预算收缩）。 */
const STATE_TRANSITION_PROJECTION = 128

/** E57-c：envelopeMetrics 逐类型分布的类型数上界（契约 maxItems = 32）。 */
const ENVELOPE_TYPES_MAX = 32

/** E57-c：每 type 字节样本环容量（分位计算样本量；512 对 p99 足够稳定）。 */
const ENVELOPE_SAMPLES_PER_TYPE = 512

/** E57-c：拉起间隔样本环容量。 */
const SPAWN_SAMPLE_RING = 64

/** E57-d：anomalies.items 上界（契约 maxItems = 64）。 */
const ANOMALIES_ITEMS_MAX = 64

/** E57-d：subagent-start/finish 声称对环容量（越权检定的观测窗）。 */
const CLAIMS_RING = 64

/**
 * E57-d：请示被吞·超龄阈值 = N4 新鲜窗（48h，cadence.ts GOVERNANCE_FRESH_WINDOW_MS，
 * 2026-09-21 人类裁决定标）边界前 1h。
 * 推导：pendingList 条目在新鲜窗内最后 1h 仍未裁决 ⇒ 即将被新鲜窗静默滤除
 * （滤除即请示永久不可见 = 吞实锤）——阈值从既有契约常数推导，非拍脑袋（标定纪律 2）。
 */
const SWALLOW_AGE_THRESHOLD_MS = 172_800_000 - 3_600_000

/**
 * E57-d：会话来源已知词表 = cherry SessionSource 全值域
 * （cherry .../SessionService.ts:47 export type SessionSource；结构性引用不 import cherry 源码——
 * 模块10 AGENTS.md §3.2 依赖边界，值域变更由 e57 契约用例钉同步）。
 */
const KNOWN_SESSION_SOURCES = new Set(['user', 'delegation', 'governance', 'channel', 'test-bridge'])

/**
 * E57-d：治理形态已知词表 = normalizeGovernanceAgentName 值域（SessionService.ts:50-58：
 * GN-004 | Homura | Geass）。Madoka 为桥侧治理消费者，不写入 sessions.governanceType
 * （registerChildSession 的 govName 仅产三族），故不在词表。
 */
const KNOWN_GOVERNANCE_NAMES = new Set(['GN-004', 'Homura', 'Geass'])

/**
 * 1.7.0（E50-d / OB-55 缺口④）：watcher 根形态畸形判定（Windows 参考系——本工程运行
 * 平台；判定于脱敏前执行）。合法绝对根 = 盘符+分隔符（`d:\` / `d:/`）或 UNC（`\\…`）
 * 或根前导（`\…` / `/…`）。
 * - `d:sandbox`（盘符后无分隔符）→ missing_separator——OB-15/OB-35 G6 同族实证形态，
 *   且因 sanitizeSummary 正则不匹配而原样穿透脱敏层（畸形自证）；
 * - 无盘符/UNC/根前导的相对形态（如裸 `eureka_agent`）→ not_absolute；
 * - 空串 → empty。
 * 合法根返回 null（不标注）。
 */
export function classifyMalformedRoot(root: string): 'missing_separator' | 'not_absolute' | 'empty' | null {
  if (root === '') return 'empty'
  // 盘符后紧跟分隔符 = 合法（d:\x 或 d:/x）；盘符后无分隔符 = missing_separator
  if (/^[A-Za-z]:[\\/]/.test(root)) return null
  if (/^[A-Za-z]:/.test(root)) return 'missing_separator'
  // UNC 或根前导 = 合法绝对形态
  if (/^\\\\/.test(root) || /^[\\/]/.test(root)) return null
  return 'not_absolute'
}

/** 1.4.0（E29-β P1-A）：回合作用域环容量 N=32（契约 turnTrace.turns maxItems = 32；超出淘汰最旧）。 */
const TURN_RING_CAPACITY = 32

/** 电平推送签名剔除的易变键（时间戳/延迟类；语义内容不变则不推）——reportAgeMs = 快照时刻派生值，天然单调增长，同列易变 */
const VOLATILE_KEYS = new Set(['capturedAtMs', 'uptimeMs', 'asOfMs', 'sentAtMs', 'pulseAgeMs', 'latencyMs', 'warmthUntilMs', 'reportAgeMs'])

/** #9 隐私口径：路径只留末段文件名（Windows/posix 双形态），其余字符不动。
 * 1.4.0（E29-β P2-B/G9 修正）：盘符分隔符同时接受反斜杠与正斜杠——
 * 原 `[A-Za-z]:\\` 漏判正斜杠盘符路径（`d:/...`），致导出被截为 `d:public`
 * （与 README「只保留末段」声明不符，E29-α §5.1 实测暴露）。 */
export function sanitizeSummary(text: string): string {
  return text.replace(/[A-Za-z]:[\\/][^\s"'|]+|(?:\/[\w.@+-]+){2,}\/?[\w.@+-]*/g, (m) => {
    const tail = m.split(/[\\/]/).filter(Boolean).pop()
    return tail ?? m
  })
}

function frameBytes(frame: unknown): number {
  return new TextEncoder().encode(JSON.stringify(frame)).length
}

// ---------------------------------------------------------------------------
// 1.8.0（E57）纯函数面：信封字节计量 / 会话树重建 / 异常检出
// ---------------------------------------------------------------------------

/** 单字符串的 UTF-8 字节数（逐 code point：≤0x7F=1B / ≤0x7FF=2B / ≤0xFFFF=3B / else 4B）。 */
function utf8BytesOf(s: string): number {
  let n = 0
  for (let i = 0; i < s.length; i++) {
    const c = s.codePointAt(i)!
    n += c <= 0x7f ? 1 : c <= 0x7ff ? 2 : c <= 0xffff ? 3 : 4
    if (c > 0xffff) i++ // 代理对跳 2
  }
  return n
}

/**
 * E57-c（T③ 基线对照）：Python `json.dumps(x, ensure_ascii=False)` 默认分隔符
 * （`", "` / `": "`）的 UTF-8 字节数——与 SB0 M1 基线复算脚本（raw/m1_count.py 的
 * `b(obj)`）逐字同口径，运行期采样与基线表同表可比。
 * 差异边界（如实登记）：字符串转义沿用 JSON.stringify（两语言对引号/反斜杠/控制字符
 * 转义一致；lone surrogate 边缘形态 Python 侧会拒绝而 JS 会转义——M1 基线事件不含）。
 */
export function pythonJsonDumpsBytes(value: unknown): number {
  if (value === null) return 4
  switch (typeof value) {
    case 'boolean':
      return value ? 4 : 5
    case 'number':
      return (Number.isInteger(value) ? String(value) : JSON.stringify(value)).length
    case 'string':
      return utf8BytesOf(JSON.stringify(value))
    case 'object': {
      if (Array.isArray(value)) {
        let n = 2 // [ ]
        for (let i = 0; i < value.length; i++) n += pythonJsonDumpsBytes(value[i]) + (i > 0 ? 2 : 0) // ", " 分隔
        return n
      }
      const entries = Object.entries(value as Record<string, unknown>)
      let n = 2 // { }
      for (let i = 0; i < entries.length; i++) {
        const [k, v] = entries[i]
        n += utf8BytesOf(JSON.stringify(k)) + 2 + pythonJsonDumpsBytes(v) + (i > 0 ? 2 : 0) // ": " 与 ", "
      }
      return n
    }
    default:
      return 4 // undefined 等按 null 计（Python 侧不会出现）
  }
}

/** 分位数（最近邻下取整：idx = min(n-1, floor(p/100 × n))——口径注释钉死，可复算）。 */
function percentileOf(sorted: number[], p: number): number {
  if (sorted.length === 0) return 0
  const idx = Math.min(sorted.length - 1, Math.floor((p / 100) * sorted.length))
  return sorted[idx]
}

/** E57-a：tree 重建输入行（宿主 listSessions 投影的最小面）。 */
export interface TreeRowInput {
  rowId: string
  kernelSessionId: string | null
  parentSessionId: string | null
  origin?: string | null
  agentName?: string | null
  updatedAtMs?: number | null
}

/** E57-a：会话树重建选项。 */
export interface RebuildTreeOptions {
  activeKernelIds: string[]
  childStatusOf(kernelSessionId: string): string
  nowMs: number
}

/**
 * E57-a（V 判据载体）：从 sessions 全量行的 parentID 链重建会话树。
 * - 边空间 = cherry 行 id（parent_session_id 的真实载体；sessionRing 的 ses_ 空间与
 *   session_ 空间混用是 OB-34 已知问题，本节单空间）；
 * - depth/rootId 记忆化迭代上溯（步数上界 = 行数 + 1，环必然触界——不死循环）；
 * - 孤儿（父不在集）→ depth/rootId = null 显式（IV3 I3.4 不静默挂根）；环同理（I3.1）；
 * - 截断：**全量重建完成判定后**再按 updatedAtMs 倒序保留 TREE_NODES_MAX（判定不因截断
 *   误判孤儿——父被截断只影响输出视图，totalCount/truncatedCount 显式承载）；
 * - 缺 rowId 的行跳过 + reason 标注（数据面不足不冒充）。
 */
export function rebuildSessionTree(rows: TreeRowInput[], opts: RebuildTreeOptions): {
  nodes: import('./types').TreeNode[]
  totalCount: number
  truncatedCount: number
  reason: string | null
  asOfMs: number
} {
  const valid = rows.filter((r) => typeof r.rowId === 'string' && r.rowId !== '')
  const reason = valid.length < rows.length ? `rows_lack_row_ids:skipped=${rows.length - valid.length}` : null
  const byId = new Map(valid.map((r) => [r.rowId, r]))
  // 重复 rowId：Map 后写覆盖（不崩溃；首次出现序保持——I11 容错）
  const active = new Set(opts.activeKernelIds)
  const depthOf = new Map<string, number | null>()
  const rootOf = new Map<string, string | null>()

  for (const row of valid) {
    if (depthOf.has(row.rowId)) continue
    // 迭代上溯（路径收集 + 环界）
    const path: string[] = []
    const onPath = new Set<string>()
    let cur: TreeRowInput | undefined = row
    let rootId: string | null = null
    let depthBase: number | null = null
    let ancestorReferred = false // 接续已算祖先（虚拟一步：最近祖先 = depthBase−1 所在）
    while (cur !== undefined) {
      if (onPath.has(cur.rowId)) break // 环：触界（链成员 depth 保持 null）
      if (depthOf.has(cur.rowId)) {
        // 接续已算好的祖先
        const d = depthOf.get(cur.rowId)!
        depthBase = d
        rootId = rootOf.get(cur.rowId) ?? null
        ancestorReferred = true
        break
      }
      onPath.add(cur.rowId)
      path.push(cur.rowId)
      if (cur.parentSessionId === null || cur.parentSessionId === '' || cur.parentSessionId === cur.rowId) {
        // 根（parentId 空或自引用按根处理——自引用畸形同时由 detectAnomalies 的环界覆盖）
        rootId = cur.rowId
        depthBase = 0
        break
      }
      cur = byId.get(cur.parentSessionId)
      if (cur === undefined) {
        // 孤儿：父不在集——整条已走路径 depth 不可判（IV3 I3.4）
        rootId = null
        depthBase = null
        break
      }
    }
    // 回填路径（含环情形的 null）：
    // - 到根：path 末位即根（depth 0）→ path[i] 离根 (len-1-i) 步；
    // - 接续祖先：path 末位是祖先直接子 → 离祖先 (len-i) 步（虚拟一步补正）。
    const steps = (i: number) => (ancestorReferred ? path.length - i : path.length - 1 - i)
    for (let i = 0; i < path.length; i++) {
      depthOf.set(path[i], depthBase === null ? null : depthBase + steps(i))
      rootOf.set(path[i], rootId)
    }
  }

  const nodes: import('./types').TreeNode[] = valid.map((r) => {
    const isChild = r.parentSessionId !== null && r.parentSessionId !== ''
    const status = isChild
      ? opts.childStatusOf(r.kernelSessionId ?? '')
      : r.kernelSessionId !== null && active.has(r.kernelSessionId)
        ? 'running'
        : 'idle'
    return {
      id: r.rowId,
      kernelSessionId: r.kernelSessionId,
      parentId: r.parentSessionId === '' ? null : r.parentSessionId,
      depth: depthOf.get(r.rowId) ?? null,
      rootId: rootOf.get(r.rowId) ?? null,
      origin: r.origin ?? null,
      agentName: r.agentName ?? null,
      status,
      updatedAtMs: r.updatedAtMs ?? null
    }
  })
  const totalCount = nodes.length
  let kept = nodes
  if (nodes.length > TREE_NODES_MAX) {
    kept = [...nodes].sort((a, b) => (b.updatedAtMs ?? -1) - (a.updatedAtMs ?? -1)).slice(0, TREE_NODES_MAX)
  }
  return { nodes: kept, totalCount, truncatedCount: totalCount - kept.length, reason, asOfMs: opts.nowMs }
}

/** E57-d：detectAnomalies 输入面（全部当前真实可得字段——E53 四轴落地前不冒充）。 */
export interface AnomalyDetectInput {
  treeNodes: import('./types').TreeNode[]
  claims: Array<{ parentSessionId: string; childSessionId: string; atMs: number; type: string }>
  pendingList?: Array<{ submissionId: string; ageMs?: number | null }> | null
  u6Card?: import('./types').U6CardReading | null
  nowMs: number
}

/**
 * E57-d：五类异常检出（I11 安全容错边界——纯函数、封闭枚举、不冒充已知语义）。
 * 检出器全部建在当前真实可得字段上；数据源缺席由 detectors 三值状态显式登记
 * （absent ≠ 无异常）。畸形输入（空串/自引用/重复 id）不抛穿——各判定分支独立防御。
 */
export function detectAnomalies(input: AnomalyDetectInput): import('./types').AnomaliesSection {
  const items: import('./types').AnomalyItem[] = []
  const nodes = input.treeNodes
  const byId = new Map(nodes.map((n) => [n.id, n]))
  const byKernelId = new Map<string, import('./types').TreeNode>()
  for (const n of nodes) if (n.kernelSessionId) byKernelId.set(n.kernelSessionId, n)
  const push = (item: import('./types').AnomalyItem) => {
    if (items.length < ANOMALIES_ITEMS_MAX) items.push(item)
  }

  // ---- 检出器 1：结构族（unknown_form / orphan / cycle / depth_mismatch）----
  const structuralAbsent = nodes.length === 0
  if (!structuralAbsent) {
    for (const n of nodes) {
      // unknown_form：来源词表外（原值呈现，不映射已知类——I11）
      if (n.origin !== null && !KNOWN_SESSION_SOURCES.has(n.origin)) {
        push({
          kind: 'unknown_form',
          sessionId: n.kernelSessionId,
          rowSessionId: n.id,
          detail: `source_vocabulary_miss: origin="${n.origin}" 不在已知词表 [user|delegation|governance|channel|test-bridge]（原值呈现，不归类）`,
          evidence: 'source_vocabulary_miss',
          detectedAtMs: input.nowMs
        })
      }
      // unknown_form：治理形态签名错配（**live 实测修正口径**：`(@X subagent)` 是 task
      // 委派通用签名（M3 实测 title 即此形态，X=任意核 agent 名如 explore——不可枚举
      // 词表）；仅当 origin='governance'（治理源）却携带词表外 X 的委派签名时才判
      // 形态错配——三重条件防误报，原值呈现不归类）
      const sig = n.agentName !== null ? /\(@(.+?) subagent\)/.exec(n.agentName) : null
      if (sig !== null && n.origin === 'governance' && !KNOWN_GOVERNANCE_NAMES.has(sig[1])) {
        push({
          kind: 'unknown_form',
          sessionId: n.kernelSessionId,
          rowSessionId: n.id,
          detail: `governance_signature_unknown: 治理会话 agentName="${n.agentName}" 签名 (@${sig[1]} subagent) 不在已知治理族 [GN-004|Homura|Geass]（原值呈现，不归类）`,
          evidence: 'governance_signature_unknown',
          detectedAtMs: input.nowMs
        })
      }
      // unknown_form：协调器视野外（status=unknown——I11「降级为只读+局部 unknown」的呈现面）
      if (n.status === 'unknown') {
        push({
          kind: 'unknown_form',
          sessionId: n.kernelSessionId,
          rowSessionId: n.id,
          detail: `status_unknown: 子会话 ses=${n.kernelSessionId ?? 'null'} 在协调器视野外（局部 unknown，只读降级）`,
          evidence: 'status_unknown',
          detectedAtMs: input.nowMs
        })
      }
      // orphan：父不在节点集（IV3 I3.4）
      if (n.parentId !== null && !byId.has(n.parentId)) {
        push({
          kind: 'orphan',
          sessionId: n.kernelSessionId,
          rowSessionId: n.id,
          detail: `parent_not_in_nodes: parentId=${n.parentId} 指向不存在节点（孤儿——不静默挂根，depth=null）`,
          evidence: 'parent_not_in_nodes',
          detectedAtMs: input.nowMs
        })
      }
      // cycle：上溯成环（IV3 I3.1；visited 有界 = 节点数，不死循环）
      const visited = new Set<string>()
      let cur: import('./types').TreeNode | undefined = n
      let cycle = false
      while (cur !== undefined && cur.parentId !== null) {
        if (visited.has(cur.id)) {
          cycle = true // 链上重访 = 成环（本节点在环或指向环——其 depth 均为 null，均如实记）
          break
        }
        visited.add(cur.id)
        cur = byId.get(cur.parentId)
      }
      if (cycle && n.depth === null) {
        const members = [...visited, ...(cur ? [cur.id] : [])].join('→')
        push({
          kind: 'cycle',
          sessionId: n.kernelSessionId,
          rowSessionId: n.id,
          detail: `cycle_members: parent 链成环 [${members}]（深度不可判，depth=null）`,
          evidence: 'cycle_members',
          detectedAtMs: input.nowMs
        })
      }
      // depth_mismatch：IV3 I3.2（父在场且双方 depth 可判时不等式破坏）
      if (n.parentId !== null && n.depth !== null) {
        const p = byId.get(n.parentId)
        if (p !== undefined && p.depth !== null && n.depth !== p.depth + 1) {
          push({
            kind: 'depth_mismatch',
            sessionId: n.kernelSessionId,
            rowSessionId: n.id,
            detail: `depth_mismatch: node.depth=${n.depth} ≠ parent.depth+1=${p.depth + 1}（I3.2 破坏）`,
            evidence: 'depth_inequality',
            detectedAtMs: input.nowMs
          })
        }
      }
    }
  }

  // ---- 检出器 2：越权声称（§5.5 在当前数据面的可得形态）----
  const claimsAbsent = nodes.length === 0
  if (!claimsAbsent) {
    for (const c of input.claims) {
      const childNode = byKernelId.get(c.childSessionId)
      if (childNode === undefined) continue // child 不在树 → 不可判定，不误报
      // id 空间归一（E6/F16 修复，2026-10-05）：claim.parentSessionId 运行期承载核 id
      // （ses_*），childNode.parentId 为行 id（session_*）——跨空间直接比较恒不等 → 恒误报
      // （真实包 blackbox_20261004_231408 32 条批量误报）。核 id 先经 byKernelId 映射为
      // 行 id 再比较；核 id 映射不到（ses_* 前缀但不在树）→ 当前不可判定，skip 不误报
      // （不 fail-open 也不报错）。行 id（含树外行 id）保持原值直接比较——既有行空间
      // 检出能力不丢（e57.test.ts 越权用例 session_evil 仍检出）。
      let claimParentRowId: string
      const mappedParent = byKernelId.get(c.parentSessionId)
      if (mappedParent !== undefined) claimParentRowId = mappedParent.id
      else if (c.parentSessionId.startsWith('ses_')) continue // 核 id 不在树 → 当前不可判定，skip
      else claimParentRowId = c.parentSessionId
      if (childNode.parentId !== null && childNode.parentId !== claimParentRowId) {
        push({
          kind: 'unauthorized_parent_claim',
          sessionId: c.childSessionId,
          rowSessionId: childNode.id,
          detail: `claim_vs_structure: ${c.type} 声称 parent=${c.parentSessionId} 但结构父=${childNode.parentId}（非父冒充父身份——§5.5 越权信号）`,
          evidence: 'claim_vs_structure',
          detectedAtMs: input.nowMs
        })
      }
    }
  }

  // ---- 检出器 3：请示被吞（I6.1/I6.2 当前可得面）----
  const pending = input.pendingList
  const swallowedAbsentReasons = ['route_trace_absent'] // E58 subagent_signal 契约未落地（plans/01 §6.2 表）——结构性缺席常注
  const pendingUnreachable = pending === null || pending === undefined
  if (!pendingUnreachable) {
    if (input.u6Card === null || input.u6Card === undefined) swallowedAbsentReasons.push('u6_card_absent')
    for (const p of pending) {
      // 形态 (i) 双源分叉：账本有待裁决 + 卡在场 + 卡计数 0（结构性分叉，无阈值）
      if (input.u6Card != null && input.u6Card.present && input.u6Card.pendingCount === 0) {
        push({
          kind: 'swallowed_request',
          detail: `pending_divergence: 账本待裁决 ${p.submissionId} 在场但 u6Card.pendingCount=0（账本-卡面分叉，请示未达消费面——I6.1 嫌疑）`,
          evidence: 'pending_divergence',
          detectedAtMs: input.nowMs
        })
        break // 分叉是面级信号（非逐条），一条即可定位
      }
      // 形态 (ii) 超龄：即将被新鲜窗静默滤除 = 请示永久不可见
      const age = typeof p.ageMs === 'number' ? p.ageMs : null
      if (age !== null && age > SWALLOW_AGE_THRESHOLD_MS) {
        push({
          kind: 'swallowed_request',
          detail: `pending_aging_out: ${p.submissionId} age=${(age / 3_600_000).toFixed(1)}h 超阈值 47h（48h 新鲜窗边界前 1h 仍未裁决——即将被静默滤除，I6.1 嫌疑）`,
          evidence: 'pending_aging_out',
          detectedAtMs: input.nowMs
        })
      }
    }
  } else {
    swallowedAbsentReasons.unshift('pending_list_unreachable')
  }

  return {
    items,
    truncated: items.length >= ANOMALIES_ITEMS_MAX ? ANOMALIES_ITEMS_MAX : null,
    detectors: {
      structural: structuralAbsent
        ? { state: 'absent', absentReasons: ['tree_absent'] }
        : { state: 'evaluated' },
      unauthorized_claims: claimsAbsent
        ? { state: 'absent', absentReasons: ['tree_absent'] }
        : { state: 'evaluated' },
      swallowed_request: pendingUnreachable
        ? { state: 'absent', absentReasons: swallowedAbsentReasons }
        : { state: 'evaluated', absentReasons: swallowedAbsentReasons }
    },
    asOfMs: input.nowMs
  }
}

function semanticSignature(obj: unknown): string {
  return JSON.stringify(obj, (key, value) => (VOLATILE_KEYS.has(key) ? null : value))
}

// ---------------------------------------------------------------------------
// S3/E 区形状助手（对齐桥接真实响应——2026-09-21 实测钉死；fixture 见 collector.test）
// ---------------------------------------------------------------------------

/** 账本补放条数（面板首开：最近 N 条带真实时间戳入流——人类裁决 2026-09-21） */
const LEDGER_BACKFILL_N = 20

interface LedgerRecord {
  seq?: number
  timestamp?: unknown
  event?: { event_type?: unknown; decision?: unknown } | null
}

/** 探针载荷解包（桥接 _send_success 统一包裹 `{data:…}`；harness 直喂未包裹形态兼容） */
function probeBodyData(data: unknown): Record<string, unknown> | null {
  if (data === null || typeof data !== 'object') return null
  const wrapped = (data as { data?: unknown }).data
  if (wrapped !== null && typeof wrapped === 'object' && !Array.isArray(wrapped)) return wrapped as Record<string, unknown>
  return data as Record<string, unknown>
}

function ledgerEventsOf(n3: ProbeResult | null): LedgerRecord[] | null {
  if (n3 === null || !n3.enabled || n3.data === undefined) return null
  const body = probeBodyData(n3.data)
  const evts = body?.events
  return Array.isArray(evts) ? (evts as LedgerRecord[]) : null
}

function pendingListOf(n4: ProbeResult | null): unknown[] | null {
  if (n4 === null || !n4.enabled || n4.data === undefined) return null
  const body = probeBodyData(n4.data)
  const pending = body?.pending
  return Array.isArray(pending) ? pending : null
}

/**
 * N4 待裁决条目新鲜判定（2026-09-21 人类裁决：消费侧 48h 新鲜窗口过滤，症状③根治）：
 * updatedAt 距 now ≤ GOVERNANCE_FRESH_WINDOW_MS 计入；updatedAt 缺失/非文本/解析失败（NaN）
 * 一律计入新鲜——诚实原则：不确定不静默吞，宁多显示不漏（新请示必然新鲜，
 * 窗口只淡出「老而不决」的陈账，绝不抑制新请示显示）。
 */
function isFreshPending(entry: unknown, nowMs: number): boolean {
  if (entry === null || typeof entry !== 'object') return true
  const updatedAt = (entry as { updatedAt?: unknown }).updatedAt
  if (typeof updatedAt !== 'string') return true
  const t = Date.parse(updatedAt)
  if (!Number.isFinite(t)) return true
  return t >= nowMs - GOVERNANCE_FRESH_WINDOW_MS
}

/** 账本时间戳解析（epoch ms 直用 / epoch s ×1000 / ISO 文本 Date.parse；不可解析 → null 不编造） */
function parseLedgerMs(v: unknown): number | null {
  if (typeof v === 'number' && Number.isFinite(v)) return v > 1e12 ? v : v * 1000
  if (typeof v === 'string') {
    const p = Date.parse(v)
    if (Number.isFinite(p)) return p
  }
  return null
}

/**
 * 1.3.0（E29-α P0-C）：N4 pending 原始条目 → 契约 PendingListItem 投影。
 * 只取枚举/id 类字段（#9 隐私：targetTail 直接取末段——不走 sanitizeSummary，
 * 规避其正斜杠盘符路径漏判缺口（设计档 §2.3 P2-B 登记项，本批不扩面）；缺 = null 不伪造）。
 */
function pendingItemOf(entry: unknown, nowMs: number): PendingListItem {
  const e = (entry ?? {}) as Record<string, unknown>
  const str = (v: unknown): string | null => (typeof v === 'string' && v !== '' ? v : null)
  const createdAt = parseLedgerMs(e.createdAt ?? e.created_at ?? e.updatedAt ?? e.submittedAt)
  const target = str(e.target ?? e.targetPath ?? e.path)
  const targetTail = target !== null ? (target.split(/[\\/]/).filter(Boolean).pop() ?? null) : null
  return {
    submissionId: str(e.submissionId ?? e.id) ?? 'unknown',
    ...(str(e.submissionType ?? e.type) !== null ? { submissionType: str(e.submissionType ?? e.type) } : {}),
    ...(str(e.status) !== null ? { status: str(e.status) } : {}),
    targetTail,
    ...(createdAt !== null ? { createdAtMs: createdAt, ageMs: Math.max(0, nowMs - createdAt) } : { createdAtMs: null, ageMs: null })
  }
}

/**
 * F14d/SB8·F-1·D8（probes registry 1.2.0）：解析探针执行目标。
 * - 静态端点（无 endpointTemplate）→ 原样返回；
 * - 参数化端点（endpointTemplate 在场）→ 由宿主 `runtimeParams` 按 params[].source 取值，
 *   经 `resolveEndpointTemplate` 绑定；**任一占位不可解析 → null**（fail-closed：
 *   调用方落 not_instrumented，绝不静默回落静态端点 / 硬编码口）。
 */
function resolveProbeEndpoint(entry: ProbeEntry, host: BlackboxHost): string | null {
  if (!entry.endpointTemplate) return entry.endpoint
  const values: Record<string, string> = {}
  for (const p of entry.params ?? []) {
    const v = host.runtimeParams ? host.runtimeParams(p.source) : null
    if (typeof v === 'string' && v !== '') values[p.name] = v
  }
  return resolveEndpointTemplate(entry.endpointTemplate, values)
}

/** 单探针执行：超时竞速 + 异常归一，全部落契约 observation 值域。 */
async function executeProbe(
  entry: ProbeEntry,
  host: BlackboxHost
): Promise<{ outcome: ProbeOutcome }> {
  const exec = host.executors
  const run = (): Promise<ProbeOutcome> => {
    if (entry.kind === 'http' || entry.kind === 'tcp') {
      const endpoint = resolveProbeEndpoint(entry, host)
      if (endpoint === null) {
        // 运行期参数不可解析（如 sidecar 缺席/未就绪 → 无实际桥口）→ fail-closed。
        return Promise.resolve({ ok: false, observation: 'not_instrumented', latencyMs: null, reason: 'runtime_param_unresolved' })
      }
      return entry.kind === 'http' ? exec.http(endpoint, entry.timeoutMs) : exec.tcp(endpoint, entry.timeoutMs)
    }
    return exec.internal(entry.id, entry.timeoutMs)
  }
  const timeoutObservation: Observation = entry.kind === 'internal' ? 'probe_self_failure' : 'tcp_timeout'
  let timer: ReturnType<typeof setTimeout> | null = null
  try {
    const outcome = await Promise.race([
      run(),
      new Promise<ProbeOutcome>((resolve) => {
        timer = setTimeout(() => resolve({ ok: false, observation: timeoutObservation, latencyMs: null, reason: 'collector_timeout_race' }), entry.timeoutMs + 50)
      })
    ])
    return { outcome }
  } catch (e) {
    return { outcome: { ok: false, observation: 'probe_self_failure', latencyMs: null, reason: String(e) } }
  } finally {
    if (timer) clearTimeout(timer)
  }
}

export class BlackboxOrchestrator {
  private readonly host: BlackboxHost
  private readonly frameBudgetBytes: number

  private pulseSeq = -1
  private eventSeq = -1
  private readonly results = new Map<string, ProbeResult>()
  private readonly activityAt = new Map<ChainMember, number>()
  private readonly warmthUntil = new Map<ChainMember, number>()
  private events: EventTailItem[] = []
  /** watcher 帧聚合态（原位合并的末行锚；null = 无进行中聚合）。
   * 1.4.0（E29-β P1-B）：增 firstAtMs（首帧时刻）与 paths（涉及 path 去重集合）——
   * 原仅 ×N 计数丢失逐帧细节。 */
  private watcherBurst: { seq: number; count: number; lastAtMs: number; firstAtMs: number; paths: Set<string> } | null = null
  /** session.status 同值聚合态（批5 根因③，watcher 帧聚合先例同构；null = 无可合并末行） */
  private statusBurst: { seq: number; sessionId: string | null; status: string; count: number; lastAtMs: number } | null = null
  /** 1.4.0（E29-β P1-B）：抑制组聚合态（SUPPRESSED_TYPES 六类不再完全消失——至少留聚合计数行） */
  private suppressBurst: { seq: number; count: number; lastAtMs: number } | null = null
  /** 1.4.0（E29-β P1-B）丢弃语义计数：内存环驱逐 / 抑制 / 聚合 三类累计。 */
  private droppedEventCount = 0
  private suppressedEventCount = 0
  private aggregatedEventCount = 0
  /** 1.4.0（E29-β P1-A）回合作用域环 + 每会话当前回合（N=32 环形）。 */
  private readonly turnRing: TurnTraceTurn[] = []
  private readonly activeTurn = new Map<string, TurnTraceTurn>()
  private turnCounter = 0
  /**
   * T9-N6c（E29-β P1-A 补）：V1 等价信号派生用——每会话最近一次"派生 admitted"的用户消息 id。
   * 用于抑制同一用户消息的重复 message.updated（避免一提示多回合）。
   */
  private readonly turnPromptMsg = new Map<string, string>()
  /** 事件流策略态（2026-09-21 修正调优轮）：聚合行状态机 + 活动直方图 + 三路差分游标 */
  private readonly aggregator = new StreamAggregator()
  private readonly histogram = new ActivityHistogram()
  /** 活动聚合行在事件缓冲中的 seq（key → seq；定格后出清；缓冲裁剪自然失效） */
  private readonly liveRowSeq = new Map<string, number>()
  /** N3 账本 seq 游标（null = 未首观；首观 = 补放最近 LEDGER_BACKFILL_N 条后建立） */
  private ledgerSeqCursor: number | null = null
  /** 最近一次观测到的账本事件摘要（缺陷② 2026-09-21：消费式账本轮空时保持记忆，E 区"最近"不再恒空） */
  private lastLedgerSummary: string | null = null
  /** S4 阀门差分基线（null = 未首观，首观只建基线不出行） */
  private lastGateLocked: Map<string, boolean> | null = null
  /** S5 会话环差分基线（全量 id→kind:status；null = 未首观） */
  private lastSessionStates: Map<string, string> | null = null
  /** 1.8.0（E57-b）：状态迁移环（三 scope 统一时间序；环形 256）。 */
  private readonly stateRing: StateTransition[] = []
  private droppedTransitionCount = 0
  /** 1.8.0（E57-b）：三 scope 各自的 lastKnown 态（key = `${scope}:${sessionId}`）。 */
  private readonly lastKnownState = new Map<string, string>()
  /** 1.8.0（E57-c）：逐 type 信封字节样本环（容量 512/type；类型上界 32）。 */
  private readonly envelopeSamples = new Map<string, number[]>()
  private envelopeOtherTypeCount = 0
  private envelopeTotalEvents = 0
  /** 1.8.0（E57-c）：task 工具 → subagent-start 拉起间隔样本环（容量 64）。 */
  private readonly spawnSamples: number[] = []
  /** 1.8.0（E57-c）：每会话末次 task 工具调用时刻（拉起间隔起点；消费即清除）。 */
  private readonly lastTaskToolAt = new Map<string, number>()
  /** 1.8.0（E57-d）：subagent-start/finish 声称对环（越权检定观测窗，容量 64）。 */
  private readonly claimsRing: Array<{ parentSessionId: string; childSessionId: string; atMs: number; type: string }> = []
  private panelOpen = false
  private lastChainSignature: string | null = null
  private lastSnapshotSignature: string | null = null
  /** 1.3.0（E29-α P0-A）：末次渲染层上报（blackbox:renderReport 通道；null = 从未上报，快照降级）。 */
  private lastRendererReport: RendererProbeSection | null = null

  constructor(host: BlackboxHost, frameBudgetBytes: number = FRAME_PAYLOAD_MAX_BYTES) {
    this.host = host
    this.frameBudgetBytes = frameBudgetBytes
  }

  // ------------------------------------------------------------------ 注入面

  /** 宿主真实活动注入（事件驱动：SSE 事件 / watcher 帧 / 渲染层 IPC 等真实发生处调用）。 */
  noteActivity(member: ChainMember, atMs: number): void {
    this.activityAt.set(member, atMs)
    this.warmthUntil.set(member, atMs + WARM_DECAY_MS)
  }

  /** 事件注入（三源合流入口：U1 账本轮询 / U0 归一核事件 tap / 聚合 watcher 帧）。 */
  appendEvent(source: string, type: string, summary: string, atMs: number): EventTailItem {
    const item: EventTailItem = { seq: ++this.eventSeq, atMs, source, type, summary: sanitizeSummary(summary) }
    this.events.push(item)
    if (this.events.length > EVENT_BUFFER_MEMORY_LINES) {
      // 1.4.0（E29-β P1-B）：驱逐即计 droppedCount（使 seq 洞可解释，不再静默）
      const drop = this.events.length - EVENT_BUFFER_MEMORY_LINES
      this.droppedEventCount += drop
      this.events = this.events.slice(drop)
    }
    return item
  }

  /**
   * watcher 帧聚合入流（2026-09-20 人类指令，变更档 §2.2）：逐帧入流会以无意义时序
   * 信息刷爆 200 行可见窗（IDE 打开即充满）。改为：窗口内连续帧**原位合并**为一行
   * （×N 计数 + 最近帧摘要，seq 不变）；断流超窗 / 他源事件插入后，下一帧开新行。
   * WCH 活跃真相不由此承载（heartbeat / M9 / noteActivity 三处已覆盖）。
   */
  appendWatcherFrame(kind: string, path: string, atMs: number): void {
    this.noteActivity('WCH', atMs)
    this.histogram.add(atMs, 'watcher') // 强度按帧计（聚合行合并不削强度真相）
    const last = this.events[this.events.length - 1]
    const burst = this.watcherBurst
    if (
      burst !== null &&
      last !== undefined &&
      last.seq === burst.seq &&
      last.type === 'burst' &&
      atMs - burst.lastAtMs <= WATCHER_COALESCE_WINDOW_MS
    ) {
      burst.count += 1
      burst.lastAtMs = atMs
      if (path !== '') burst.paths.add(path)
      this.aggregatedEventCount += 1 // 1.4.0 P1-B：聚合入行的事件计数
      // 原位更新（1.4.0 P1-B：保留首末帧时刻 + 涉及 path 去重集合，而非仅 ×N）
      this.events[this.events.length - 1] = { ...last, atMs, summary: sanitizeSummary(this.watcherBurstSummary(burst, kind)) }
      return
    }
    const item = this.appendEvent(
      'watcher 帧',
      'burst',
      path !== '' ? `×1 ${kind} 首${atMs} 末${atMs} 去重1[${sanitizeSummary(path)}]` : `×1 ${kind} 首${atMs} 末${atMs} 去重0[]`,
      atMs
    )
    const paths = new Set<string>()
    if (path !== '') paths.add(path)
    this.watcherBurst = { seq: item.seq, count: 1, lastAtMs: atMs, firstAtMs: atMs, paths }
  }

  /** watcher burst 摘要（1.4.0 P1-B）：计数 + 首末帧时刻 + 涉及 path 去重集合（列前 5 个末段）。
   * 路径先逐段脱敏再嵌入——保证整串再经 sanitizeSummary 幂等（不产生 `c.ts]` 残尾）。 */
  private watcherBurstSummary(burst: { count: number; firstAtMs: number; lastAtMs: number; paths: Set<string> }, kind: string): string {
    const paths = [...burst.paths].map((p) => sanitizeSummary(p))
    const listed = paths.slice(0, 5).join(',')
    const more = paths.length > 5 ? `…+${paths.length - 5}` : ''
    return `×${burst.count} ${kind} 首${burst.firstAtMs} 末${burst.lastAtMs} 去重${paths.length}[${listed}${more}]`
  }

  /** 抑制组聚合行摘要（1.4.0 P1-B）。 */
  private suppressSummary(count: number): string {
    return `抑制 ×${count}（心跳/簿记/兼容面；仅计直方图，详见 suppressedCount）`
  }

  /**
   * 1.4.0（E29-β P1-A）：回合作用域累积。以 sessionId 分组，admitted/prompted 开新回合，
   * step/tool/ended 累积到当前回合。promptAdmittedAtMs 与 promptModelVisibleAtMs 分列——
   * 二者可分是回答「内核收到但未送模型」（OB-30 候选 b）的前提。
   */
  private trackTurn(f: KernelEventFields): void {
    const t = f.type
    const sid = f.sessionId ?? null
    const key = sid ?? ''
    const openTurn = (init: Omit<TurnTraceTurn, 'turnId'>): TurnTraceTurn => {
      const turn: TurnTraceTurn = { ...init, turnId: `${key}#${++this.turnCounter}`, sessionId: sid }
      this.turnRing.push(turn)
      if (this.turnRing.length > TURN_RING_CAPACITY) this.turnRing.shift()
      this.activeTurn.set(key, turn)
      return turn
    }
    if (t === 'session.next.prompt.admitted') {
      openTurn({ promptAdmittedAtMs: f.atMs })
      return
    }
    if (t === 'session.next.prompted') {
      const cur = this.activeTurn.get(key)
      if (cur) {
        if (cur.promptModelVisibleAtMs == null) cur.promptModelVisibleAtMs = f.atMs
      } else {
        openTurn({ promptModelVisibleAtMs: f.atMs }) // prompted 无前置 admitted → 自成回合（不静默丢）
      }
      return
    }
    // ---- T9-N6c：V1 等价信号派生（近似语义，非内核原义）---------------------------
    // 根因：本工程事件管道消费内核 legacy `GET /event`（V1 事件模型）；内核的
    // `session.next.prompt.admitted` / `session.next.prompted` 只由 SessionV2 路径发布
    // （core/src/session/input.ts:55/225 publish PromptAdmitted/Prompted），而桥接 send_prompt
    // 走 legacy `POST /session/:id/prompt_async`（u0_kernel_adapter.py:393）→ 这两个 type 在本管道
    // 永不出现，trackTurn 恒不触发 → turnTrace 结构性空（E29-β P1-A 观测面失效）。
    // 派生：admitted ≈ message.updated(role=user)（用户消息被内核接纳）；
    //       prompted ≈ session.status(busy)（会话进入执行/模型可见）。
    // 三端 raw 探针实测（kernel_v2_probe.json）不变量：三端点皆无 session.next.* 事件。
    if (t === 'message.updated' && f.role === 'user') {
      const curU = this.activeTurn.get(key)
      if (curU && f.messageId != null && this.turnPromptMsg.get(key) === f.messageId) return // 同消息重复 updated
      if (curU && curU.endedAtMs == null && curU.promptAdmittedAtMs == null) {
        // busy-first 回合回填 admitted（不新开回合，保持单回合）
        curU.promptAdmittedAtMs = f.atMs
        if (f.messageId != null) this.turnPromptMsg.set(key, f.messageId)
        return
      }
      openTurn({ promptAdmittedAtMs: f.atMs })
      if (f.messageId != null) this.turnPromptMsg.set(key, f.messageId)
      return
    }
    if (t === 'session.status' && f.status === 'busy') {
      const curB = this.activeTurn.get(key)
      if (curB) {
        if (curB.promptModelVisibleAtMs == null) curB.promptModelVisibleAtMs = f.atMs
      } else {
        openTurn({ promptModelVisibleAtMs: f.atMs }) // busy 无前置 admitted → 自成回合（近似）
      }
      return
    }
    const cur = this.activeTurn.get(key)
    if (!cur) return
    if (t === 'session.next.step.started') {
      cur.stepCount = (cur.stepCount ?? 0) + 1
      return
    }
    if (t === 'session.next.tool.called' || t === 'session.next.tool.input.started' || t === 'session.next.shell.started') {
      if (cur.firstToolAtMs == null) cur.firstToolAtMs = f.atMs
      return
    }
    if (t === 'session.next.step.ended') {
      cur.endedAtMs = f.atMs
      cur.endReason = f.finish ?? 'completed'
      return
    }
    if (t === 'session.next.step.failed') {
      cur.endedAtMs = f.atMs
      cur.endReason = 'failed'
    }
  }

  /**
   * 核事件入流策略入口（2026-09-21 修正调优轮，eventPolicy 分类权威）：
   * - suppress（心跳/簿记/V1 兼容面）→ 仅计直方图（承载面换位，不减信息）；
   * - stream（delta 族）→ 聚合行原位跳动（▸ 生成中 ×N），ended/超窗定格（▪ ×N · 时长）；
   * - 工具族（input.started→called→progress→success/failed）→ 一行生命周期；
   * - 其余里程碑 + 未知类型默认 → 逐条成行（fail-visible）。
    */

  // ------------------------------------------------------------------ 1.8.0（E57）v2 诊断节的事件驱动累积

  /**
   * E57-b：状态迁移记录（from ≠ to 才记；首见 from = null 显式）。环形 256，淘汰计数。
   * 三 scope 独立状态机记忆（key = `${scope}:${sessionId}`）——同会话可同时有
   * kernel 态与 coordinator 态两条状态线。
   */
  private trackStateTransition(sessionId: string, scope: StateTransition['scope'], to: string, atMs: number, evidence: string): void {
    if (sessionId === '') return
    const key = `${scope}:${sessionId}`
    const from = this.lastKnownState.get(key) ?? null
    if (from === to) return // 同值不是迁移（批5 根因③同哲学）
    this.lastKnownState.set(key, to)
    this.stateRing.push({ sessionId, scope, from, to, asOfMs: atMs, evidence })
    if (this.stateRing.length > STATE_TRANSITION_RING) {
      const drop = this.stateRing.length - STATE_TRANSITION_RING
      this.droppedTransitionCount += drop
      this.stateRing.splice(0, drop)
    }
  }

  /** E57-c：信封字节计量（宿主 tap 处 pythonJsonDumpsBytes 计算注入；缺省不计——降级容忍）。 */
  private trackEnvelopeBytes(f: KernelEventFields): void {
    if (typeof f.envelopeBytes !== 'number' || !Number.isFinite(f.envelopeBytes) || f.envelopeBytes < 0) return
    this.envelopeTotalEvents += 1
    let ring = this.envelopeSamples.get(f.type)
    if (ring === undefined) {
      if (this.envelopeSamples.size >= ENVELOPE_TYPES_MAX) {
        this.envelopeOtherTypeCount += 1
        return
      }
      ring = []
      this.envelopeSamples.set(f.type, ring)
    }
    ring.push(f.envelopeBytes)
    if (ring.length > ENVELOPE_SAMPLES_PER_TYPE) ring.splice(0, ring.length - ENVELOPE_SAMPLES_PER_TYPE)
  }

  /**
   * E57-b/c：lifecycle 事件钩子——subagent-start/finish 的生命周期迁移 + 声称对环 +
   * 拉起间隔；task 工具调用时刻记忆。kernel scope 的 session.status 迁移在
   * handleMilestone 的非聚合分支就近记录（见彼处注释）。
   */
  private trackLifecycleEvent(f: KernelEventFields): void {
    const t = f.type
    if (t === 'subagent-start' || t === 'subagent-finish') {
      const child = f.childSessionId ?? null
      if (child !== null && child !== '') {
        this.trackStateTransition(child, 'lifecycle', t === 'subagent-start' ? 'spawned' : 'finished', f.atMs, t)
      }
      if (f.parentSessionId != null && f.parentSessionId !== '' && child !== null && child !== '') {
        this.claimsRing.push({ parentSessionId: f.parentSessionId, childSessionId: child, atMs: f.atMs, type: t })
        if (this.claimsRing.length > CLAIMS_RING) this.claimsRing.splice(0, this.claimsRing.length - CLAIMS_RING)
      }
      if (t === 'subagent-start' && f.sessionId != null && f.sessionId !== '') {
        const start = this.lastTaskToolAt.get(f.sessionId)
        if (start !== undefined) {
          this.spawnSamples.push(Math.max(0, f.atMs - start))
          if (this.spawnSamples.length > SPAWN_SAMPLE_RING) this.spawnSamples.splice(0, this.spawnSamples.length - SPAWN_SAMPLE_RING)
          this.lastTaskToolAt.delete(f.sessionId) // 消费即清除（一对一配对）
        }
      }
      return
    }
    if (f.toolName === 'task' && f.sessionId != null && f.sessionId !== '') {
      this.lastTaskToolAt.set(f.sessionId, f.atMs)
    }
  }

  /**
   * 每个到达的核事件一律计直方图 +1（强度真相）并注 KRL/BRG 活动温热。
   */
  appendKernelEvent(f: KernelEventFields): void {
    const atMs = f.atMs
    this.noteActivity('BRG', atMs)
    this.noteActivity('KRL', atMs)
    this.histogram.add(atMs, 'kernel')
    // 1.8.0（E57）：v2 诊断节的事件驱动钩子（先于分类——对全类型事件求值）
    this.trackEnvelopeBytes(f)
    this.trackLifecycleEvent(f)
    this.trackTurn(f) // 1.4.0（E29-β P1-A）：回合作用域环累积（先于分类——admitted/prompted/step 皆须入环）
    const cls = classifyKernelEvent(f.type)
    if (cls === 'suppress') {
      // 1.4.0（E29-β P1-B）：抑制组不再完全消失——至少留聚合计数行（计数 + 单个原位更新行）
      this.suppressedEventCount += 1
      const last = this.events[this.events.length - 1]
      const burst = this.suppressBurst
      if (
        burst !== null &&
        last !== undefined &&
        last.seq === burst.seq &&
        last.type === 'suppressed' &&
        atMs - burst.lastAtMs <= WATCHER_COALESCE_WINDOW_MS
      ) {
        const seq = ++this.eventSeq
        burst.count += 1
        burst.lastAtMs = atMs
        burst.seq = seq
        this.events[this.events.length - 1] = { ...last, seq, atMs, summary: sanitizeSummary(this.suppressSummary(burst.count)) }
        return
      }
      const item = this.appendEvent('核', 'suppressed', this.suppressSummary(1), atMs)
      this.suppressBurst = { seq: item.seq, count: 1, lastAtMs: atMs }
      return
    }
    if (cls === 'stream') {
      const kindLabel = STREAM_KIND_LABEL[f.type] ?? '流'
      let row = this.aggregator.liveStream(kindLabel, f.sessionId, atMs)
      if (row === null) {
        row = this.aggregator.openStream(kindLabel, f.sessionId, atMs)
        const item = this.appendEvent('核', 'stream', '', atMs)
        this.liveRowSeq.set(row.key, item.seq)
        // 新流开启 → 同类其余 live 行补齐 ·多会话 标注（在跳的行都要说真话）
        for (const r of this.aggregator.liveStreamsOfKind(kindLabel)) this.refreshAggregateRow(r)
      }
      row.count += 1
      row.lastAtMs = atMs
      this.aggregatedEventCount += 1 // 1.4.0 P1-B：delta 聚合入流行的事件计数
      this.refreshAggregateRow(row)
      return
    }
    if (cls === 'streamEnd') {
      const kindLabel = STREAM_END_KIND[f.type] ?? ''
      const row = this.aggregator.freezeStream(kindLabel, f.sessionId, atMs, 'ended')
      if (row !== null) {
        this.refreshAggregateRow(row)
        // 一流收尾 → 剩余同类 live 行可能回落单会话，同步重标注
        for (const r of this.aggregator.liveStreamsOfKind(kindLabel)) this.refreshAggregateRow(r)
      }
      return
    }
    this.handleMilestone(f)
  }

  /** 里程碑与工具行生命周期（行内容 = eventPolicy.milestoneSummary；缺字段如实缺） */
  private handleMilestone(f: KernelEventFields): void {
    const t = f.type
    // 工具行族（callId 在场即路由工具行；缺 callId 落普通里程碑行）
    if (f.callId !== null && f.callId !== undefined && f.callId !== '') {
      const callId = f.callId
      if (t === 'session.next.tool.input.started' || t === 'session.next.tool.called' || t === 'session.next.shell.started') {
        const running = t !== 'session.next.tool.input.started'
        const name = f.toolName ?? '工具'
        const hadSeq = this.aggregator.liveTool(callId, f.atMs) !== null
        const row = this.aggregator.ensureTool(callId, name, f.atMs, running)
        if (!hadSeq) {
          const item = this.appendEvent('核', 'tool', '', f.atMs)
          this.liveRowSeq.set(row.key, item.seq)
        }
        this.refreshAggregateRow(row)
        return
      }
      if (t === 'session.next.tool.input.delta') {
        // 碎片无行可归（错过 started）→ 只计强度，不开行（诚实：该次调用的叙事已残）
        const row = this.aggregator.liveTool(callId, f.atMs)
        if (row !== null) {
          row.count += 1
          row.lastAtMs = f.atMs
          this.refreshAggregateRow(row)
        }
        return
      }
      if (t === 'session.next.tool.input.ended' || t === 'session.next.tool.progress') {
        const row = this.aggregator.liveTool(callId, f.atMs)
        if (row !== null) {
          if (t === 'session.next.tool.progress') row.count += 1
          row.lastAtMs = f.atMs
          this.refreshAggregateRow(row)
        }
        return
      }
      if (t === 'session.next.tool.success' || t === 'session.next.tool.failed' || t === 'session.next.shell.ended') {
        const row = this.aggregator.freezeTool(callId, f.atMs, t === 'session.next.tool.failed' ? 'fail' : 'ok', f.errorName ?? undefined)
        if (row !== null) this.refreshAggregateRow(row)
        return
      }
    }
    // 批5 根因③（P1：事件流原子单位 = 有意义的变化，同值重复不是变化）：session.status
    // 同 sessionId 同 status 且距该行 ≤ WATCHER_COALESCE_WINDOW_MS（watcher 3s 窗先例
    // 同构语义）→ 原位更新缓冲末行（×N 并入 summary、atMs/seq 取最新）；status 为空
    // 不合并（fail-visible：缺值行逐条可见）。实证：2026-09-21 导出包同值背靠背连续
    // 多条（222/223/241/242/243）。
    const hasStatus = f.status !== null && f.status !== undefined && f.status !== ''
    if (t === 'session.status' && hasStatus) {
      // 1.8.0（E57-b）：kernel scope 状态迁移入环（先于同值聚合判定——trackStateTransition
      // 内部自判 from===to 跳过，聚合分支与迁移环互不干扰）
      if (f.sessionId != null && f.sessionId !== '') {
        this.trackStateTransition(f.sessionId, 'kernel', f.status as string, f.atMs, 'session.status')
      }
      const last = this.events[this.events.length - 1]
      const burst = this.statusBurst
      if (
        burst !== null &&
        last !== undefined &&
        last.seq === burst.seq &&
        last.type === 'session.status' &&
        burst.sessionId === (f.sessionId ?? null) &&
        burst.status === f.status &&
        f.atMs - burst.lastAtMs <= WATCHER_COALESCE_WINDOW_MS
      ) {
        const seq = ++this.eventSeq
        burst.count += 1
        burst.lastAtMs = f.atMs
        burst.seq = seq
        this.aggregatedEventCount += 1 // 1.4.0 P1-B：同值 status 聚合入行
        // 原位更新：summary 携带真实计数；atMs/seq = 最新（该行代表持续同值状态）
        this.events[this.events.length - 1] = {
          ...last,
          seq,
          atMs: f.atMs,
          summary: sanitizeSummary(`状态 ${f.status} ×${burst.count}`)
        }
        return
      }
    }
    const item = this.appendEvent('核', t, sanitizeSummary(milestoneSummary(f)), f.atMs)
    if (t === 'session.status' && hasStatus) {
      this.statusBurst = { seq: item.seq, sessionId: f.sessionId ?? null, status: f.status, count: 1, lastAtMs: f.atMs }
    }
  }

  /** 聚合行文案回写缓冲（live = 演出在跳；frozen = 事实定格；liveRowSeq 出清） */
  private refreshAggregateRow(row: AggregateRow): void {
    const seq = this.liveRowSeq.get(row.key)
    if (seq === undefined) return
    const multi = row.kind === 'stream' && this.aggregator.isMultiSession(row.label)
    const summary = sanitizeSummary(aggregateRowSummary(row, multi))
    if (row.frozen) this.liveRowSeq.delete(row.key)
    this.updateEventBySeq(seq, row.lastAtMs, summary)
  }

  /** 按 seq 原位更新缓冲行（聚合行可能不在末位——他源事件可后插；自尾向头找，缓冲有界 2000） */
  private updateEventBySeq(seq: number, atMs: number, summary: string): void {
    for (let i = this.events.length - 1; i >= 0; i -= 1) {
      if (this.events[i].seq === seq) {
        this.events[i] = { ...this.events[i], atMs, summary }
        return
      }
    }
  }

  /** 悬挂行收尾（每帧快照前：超窗 live 行定格「未收尾」——I2 空闲即静止） */
  private sweepExpiredRows(nowMs: number): void {
    for (const row of this.aggregator.freezeExpired(nowMs)) this.refreshAggregateRow(row)
  }

  setPanelOpen(open: boolean): void {
    this.panelOpen = open
  }

  /**
   * 1.3.0（E29-α P0-A）：渲染层健康上报接收面（ipc blackbox:renderReport → IPC handler 直调）。
   * 只存末次值（观测非关键路径——异常载荷不抛穿，非法对象静默拒收）；链帧判定权仍在
   * 渲染层（I5），主进程快照组装时以本值填充 rendererProbe 节与 chainLine.pulseAgeMs。
   */
  ingestRendererReport(report: RendererProbeSection): void {
    if (report === null || typeof report !== 'object' || typeof report.asOfMs !== 'number' || !Number.isFinite(report.asOfMs)) {
      return // 契约 required asOfMs：非法载荷拒收（fail-visible 由渲染层 reportAgeMs 缺席自证）
    }
    this.lastRendererReport = report
  }

  get isPanelOpen(): boolean {
    return this.panelOpen
  }

  /** 当前内存事件缓冲长度（有界断言消费面）。 */
  get eventBufferLength(): number {
    return this.events.length
  }

  // ------------------------------------------------------------------ ① pulse

  /** ① pulse 节拍帧（不可见；唯一用途 = 渲染层量 PULSE AGE；不驱动画）。 */
  pulseFrame(): PulseFrame {
    return { kind: 'pulse', seq: ++this.pulseSeq, sentAtMs: this.host.nowMs() }
  }

  // -------------------------------------------------------------- 探针执行

  /** 按节拍层级筛选探针（registry cadenceTier 契约驱动，不另起分组）。 */
  private probesOfTier(tier: 2 | 3): readonly ProbeEntry[] {
    return PROBES.filter((p) => p.cadenceTier === tier)
  }

  private async runProbe(entry: ProbeEntry, nowMs: number): Promise<ProbeResult> {
    const ctx = this.host.enabledContext()
    if (!isProbeEnabled(entry.enabledWhen, ctx)) {
      // 未启用：不执行。链成员永不为 ABSENT（§2.5）——链面映射 UNKNOWN 在组帧处完成
      return { probeId: entry.id, enabled: false, state: 'ABSENT', latencyMs: null, asOfMs: nowMs, reason: entry.enabledWhen }
    }
    const { outcome } = await executeProbe(entry, this.host)
    const member = entry.chainSegment === null ? null : (CHAIN_SEGMENTS.find((s) => s.position === entry.chainSegment)?.member as ChainMember)
    const activity = member ? (this.activityAt.get(member) ?? null) : null
    const state = verdictOf(entry, outcome, activity, nowMs)
    const base: ProbeResult = { probeId: entry.id, enabled: true, state, latencyMs: outcome.latencyMs, asOfMs: nowMs }
    if (!outcome.ok) {
      base.observation = outcome.observation
      base.reason = outcome.reason ?? outcome.observation
      // 1.1.0〔E35〕expectStatus 期望匹配注记：原始观测（http_5xx）保留，判定（ACTIVE）附匹配
      // 说明——两层真相并排，导出/面板可读「502 = 分支确证存活」而非误读为矛盾。
      if (expectStatusMatch(entry, outcome)) {
        base.reason = `${base.reason} expect_status_match`
      }
    } else if (entry.expectStatus && entry.expectStatus.length > 0) {
      // 1.1.0〔E35〕expectStatus 探针的 ok（2xx）路径 = fail-open 形态（verdictOf 判 FAILED）：
      // observation 词表无 2xx 对应观测（六条观测不含 http_2xx），以 reason 显式指明形态。
      base.reason = `http_${outcome.status ?? '?'}_outside_expectStatus`
    } else if (outcome.data !== undefined) {
      base.data = outcome.data
    }
    return base
  }

  /** 一轮探针：HTTP 并发 ≤3 串行分片（§九），其余种类同片内并行。 */
  private async runRound(entries: readonly ProbeEntry[]): Promise<void> {
    const nowMs = this.host.nowMs()
    const chunks: ProbeEntry[][] = []
    let httpBuffer: ProbeEntry[] = []
    const flushHttp = () => {
      if (httpBuffer.length > 0) {
        chunks.push(httpBuffer)
        httpBuffer = []
      }
    }
    for (const e of entries) {
      if (e.kind === 'http') {
        httpBuffer.push(e)
        if (httpBuffer.length >= HTTP_PROBE_CONCURRENCY_MAX) flushHttp()
      } else {
        flushHttp()
        chunks.push([e])
      }
    }
    flushHttp()
    for (const chunk of chunks) {
      const rs = await Promise.all(chunk.map((e) => this.runProbe(e, nowMs)))
      for (const r of rs) this.results.set(r.probeId, r)
    }
  }

  // ------------------------------------------------------------------ ② 链层

  /** ② 链层采样 tick（恒 500ms 由宿主驱动，面板开合不改变）。电平：语义未变返回 null。 */
  async runChainTier(): Promise<ChainFrame | null> {
    await this.runRound(this.probesOfTier(2))
    const frame = this.buildChainFrame()
    const sig = semanticSignature({ nodes: frame.nodes.map((n) => [n.member, n.state, n.warmthUntilMs]), line: frame.chainLine.state })
    if (sig === this.lastChainSignature) return null
    this.lastChainSignature = sig
    return frame
  }

  private buildChainFrame(): ChainFrame {
    const nowMs = this.host.nowMs()
    const nodes = CHAIN_ORDER.map((member) => {
      const probeId = CHAIN_SEGMENTS.find((s) => s.member === member)!.probeId
      const r = this.results.get(probeId)
      const warmth = this.warmthUntil.get(member)
      const warmthUntilMs = warmth !== undefined && warmth >= nowMs ? warmth : null
      if (warmth !== undefined && warmth < nowMs) this.warmthUntil.delete(member)
      // 链成员永不为 ABSENT（§2.5）：未启用（如 watcher 未启用）在链面落 UNKNOWN
      const state: ChainNodeState = !r ? 'UNKNOWN' : r.state === 'ABSENT' ? 'UNKNOWN' : r.state
      return { member, state, warmthUntilMs, asOfMs: r?.asOfMs ?? nowMs }
    })
    return {
      kind: 'chain',
      nodes,
      // 主进程侧无判定权：pulseAgeMs 恒 null + fail-closed broken（见文件头纪律）
      chainLine: { state: 'broken', pulseAgeMs: null },
      sentAtMs: nowMs
    }
  }

  // ------------------------------------------------------------------ ③ 面板

  /** ③ 面板层采样 tick（仅面板展开期由宿主驱动）。电平：语义未变返回 null。 */
  async runPanelTier(): Promise<{ frame: SnapshotFrame; bytes: number; overBudget: boolean } | null> {
    if (!this.panelOpen) return null
    await this.runRound(this.probesOfTier(3))
    const snapshot = await this.buildSnapshot()
    // 1.8.0（E57 帧预算纪律）：渲染帧剥离 v2 四节——渲染层（面板/生命链）不消费
    // tree/stateTimeline/envelopeMetrics/anomalies（诊断面，消费方 = 导出包/ring/按需
    // getSnapshot）；剥离使 48KB 渲染帧哨兵对四节零增量（契约四节 optional，帧内
    // 缺席合法——降级容忍同向成立）。剥离先于预算裁剪与签名计算（v2 节变化不触发
    // 无谓帧推送）。
    delete snapshot.tree
    delete snapshot.stateTimeline
    delete snapshot.envelopeMetrics
    delete snapshot.anomalies
    // S3/S4 差分入流（tier3 驱动 = 面板开期；面板关闭期不入流——变更档 §四已登记限制；
    // 账本首观 = 补放最近 LEDGER_BACKFILL_N 条（人类裁决），行带真实账本时间戳）
    this.diffLedgerIntoFlow(snapshot.meta.capturedAtMs)
    this.diffGateIntoFlow(snapshot.meta.capturedAtMs)
    // 预算裁剪（2026-09-21 缺陷①追修：预算内最大保留）：超限时二分找最大可保留尾窗 K
    // （保最新、吃满预算——原砍半循环粒度过粗，8KB 帧只带出 2-4 行，爆发期中间行永久
    // 漏达渲染层；渲染层 PanelModel 按 seq 合并后，帧利用率即瀑布完整度）。哨兵语义不变：
    // 事件窗裁空仍超 → overBudget 标志上报（不静默）+ 二级裁会话环（下段）。
    let events = snapshot.eventTail.events
    let frame: SnapshotFrame = { kind: 'snapshot', snapshot, sentAtMs: this.host.nowMs() }
    let bytes = frameBytes(frame)
    if (bytes > this.frameBudgetBytes && events.length > 0) {
      let lo = 0
      let hi = events.length
      while (lo < hi) {
        const mid = Math.ceil((lo + hi) / 2)
        const candidate = { ...snapshot, eventTail: { ...snapshot.eventTail, events: events.slice(-mid) } }
        if (frameBytes({ kind: 'snapshot', snapshot: candidate, sentAtMs: frame.sentAtMs }) <= this.frameBudgetBytes) {
          lo = mid
        } else {
          hi = mid - 1
        }
      }
      if (lo !== events.length) {
        events = lo === 0 ? [] : events.slice(-lo)
        snapshot.eventTail = { ...snapshot.eventTail, events }
        frame = { kind: 'snapshot', snapshot, sentAtMs: frame.sentAtMs }
        bytes = frameBytes(frame)
      }
    }
    // 结构性保险（1.1.0 裁决③）：事件窗裁空仍超 → 二级裁会话环尾部（组合序 A→B→C，
    // 尾部即低优先层先出），omittedCount 同步——哨兵永远在，但任何未来增长都裁得动，
    // 「裁不动」卡死态在结构上不再可能。n=1 时砍半不变长 → 直接清空（O-R2-1 边界，
    // 防单条超限/其余区膨胀场景下 while 永真挂死 tick）
    while (bytes > this.frameBudgetBytes && snapshot.sessionRing.sessions.length > 0) {
      const ring = snapshot.sessionRing
      const keep = Math.ceil(ring.sessions.length / 2)
      ring.sessions = keep === ring.sessions.length ? [] : ring.sessions.slice(0, keep)
      if (typeof ring.totalCount === 'number') {
        ring.omittedCount = ring.totalCount - ring.sessions.length
      }
      frame = { kind: 'snapshot', snapshot, sentAtMs: frame.sentAtMs }
      bytes = frameBytes(frame)
    }
    const overBudget = bytes > this.frameBudgetBytes
    const sig = semanticSignature(snapshot)
    if (!overBudget && sig === this.lastSnapshotSignature) return null
    this.lastSnapshotSignature = sig
    return { frame, bytes, overBudget }
  }

  /** blackbox:getSnapshot 按需拉取（不经电平闸门，消费方自负频率）。 */
  async getSnapshot(): Promise<BlackboxSnapshot> {
    return this.buildSnapshot()
  }

  // ------------------------------------------------------------------ 快照组装

  /** 1.1.0〔E35〕探针级结果访问（原 private resultOf 公开——测试/诊断消费面，add-only；
   * 快照不因新增探针改变既有分区，两条错误语义探针的读数经本访问器获取）。 */
  resultOf(probeId: string): ProbeResult | null {
    return this.results.get(probeId) ?? null
  }

  private async buildSnapshot(): Promise<BlackboxSnapshot> {
    const nowMs = this.host.nowMs()
    this.sweepExpiredRows(nowMs)
    // 1.8.0（E57-a）：rows/activeIds 单次拉取——sessionRing 与 tree 共享（零新增查询；
    // 源抛错 → rows=null → sessionRing 走原降级路径 + tree 节缺席，双重消费一致）
    let rows: Awaited<ReturnType<BlackboxHost['sessions']['listSessions']>> | null = null
    let activeIds: string[] = []
    try {
      rows = await this.host.sessions.listSessions()
      activeIds = this.host.sessions.listActiveKernelSessionIds()
    } catch {
      rows = null
    }
    const [processBus, delegation, watcherAudit] = await Promise.all([
      this.buildProcessBus(nowMs),
      this.buildDelegation(nowMs),
      this.buildWatcherAudit(nowMs)
    ])
    const sessionRing = this.buildSessionRing(rows, activeIds, nowMs)
    // 1.3.0（E29-α P0-A）：渲染层上报真值填充——chainLine.pulseAgeMs 消解恒 null。
    // fail-closed 不变：无上报 / lineState 缺失 → null + broken（未证实畅通绝不映射连续）。
    const report = this.lastRendererReport
    const pulseAgeMs = report?.pulseAgeMs ?? null
    const lineState: 'continuous' | 'broken' = report?.lineState === 'continuous' ? 'continuous' : 'broken'
    // 1.4.0（E29-β P1-B）：可见事件窗 + 丢弃语义四字段（首行 seq / 驱逐 / 抑制 / 聚合）
    const visibleEvents = this.events.slice(-EVENT_VISIBLE_WINDOW)
    // 1.8.0（E57）：v2 四节组装（顺序 = tree → anomalies〔依赖 tree〕；timeline/metrics 独立）
    const tree = this.buildTreeSection(rows, activeIds, nowMs)
    const governance = this.buildGovernance(nowMs)
    const anomalies = this.buildAnomaliesSection(tree, governance, nowMs)
    return {
      meta: {
        capturedAtMs: nowMs,
        uptimeMs: this.host.uptimeMs(),
        schemaVersion: '1.10.0',
        distMd5: this.host.distMd5()
      },
      processBus,
      chainLine: { pulseAgeMs, state: lineState, T_path_ok_ms: THRESHOLDS.T_PATH_OK_MS, asOfMs: nowMs },
      sessionRing,
      moduleMatrix: this.buildModuleMatrix(nowMs),
      governance,
      eventTail: {
        events: visibleEvents,
        seqCursor: this.eventSeq >= 0 ? this.eventSeq : null,
        channelAlive: this.host.channelAlive(),
        firstSeq: visibleEvents.length > 0 ? visibleEvents[0].seq : null,
        droppedCount: this.droppedEventCount,
        suppressedCount: this.suppressedEventCount,
        aggregatedCount: this.aggregatedEventCount,
        asOfMs: nowMs
      },
      activityHistogram: { bucketMs: HISTOGRAM_BUCKET_MS, buckets: this.histogram.snapshot(nowMs) },
      ...(report !== null ? { rendererProbe: { ...report, reportAgeMs: Math.max(0, nowMs - report.asOfMs) } } : {}),
      ...(delegation !== undefined ? { delegation } : {}),
      ...(watcherAudit !== undefined ? { watcherAudit } : {}),
      ...(tree !== undefined ? { tree } : {}),
      stateTimeline: this.buildStateTimelineSection(nowMs),
      envelopeMetrics: this.buildEnvelopeMetricsSection(nowMs),
      ...(anomalies !== undefined ? { anomalies } : {}),
      turnTrace: { turns: this.turnRing.map((t) => ({ ...t })), asOfMs: nowMs },
      selfState: { blackboxOnline: true }
    }
  }

  /**
   * 1.8.0（E57-a）：tree 节组装。rows=null（源不可达）→ 节缺席（消费方降级，与
   * delegation 先例同语义）；行缺 rowId → rebuildSessionTree 跳过 + reason 标注。
   */
  private buildTreeSection(
    rows: Awaited<ReturnType<BlackboxHost['sessions']['listSessions']>> | null,
    activeIds: string[],
    nowMs: number
  ): TreeSection | undefined {
    if (rows === null) return undefined
    return rebuildSessionTree(
      rows.map((r) => ({
        rowId: r.rowId ?? '',
        kernelSessionId: r.agentSessionId,
        parentSessionId: r.parentSessionId,
        origin: r.source ?? null,
        agentName: r.name ?? null,
        updatedAtMs: r.updatedAtMs
      })),
      {
        activeKernelIds: activeIds,
        childStatusOf: (kernelId) => this.host.sessions.childStatus(kernelId),
        nowMs
      }
    )
  }

  /** 1.8.0（E57-b）：stateTimeline 节（环形 256 → 投影最近 128 + 淘汰/截断合并计数）。 */
  private buildStateTimelineSection(nowMs: number): StateTimelineSection {
    // droppedTransitions = 环形淘汰累计 + 本窗投影截断（二者都是「未入投影的迁移」——合并使截断可解释）
    const dropped =
      this.droppedTransitionCount + Math.max(0, this.stateRing.length - STATE_TRANSITION_PROJECTION)
    return {
      transitions: this.stateRing.slice(-STATE_TRANSITION_PROJECTION).map((t) => ({ ...t })),
      droppedTransitions: dropped,
      asOfMs: nowMs
    }
  }

  /** 1.8.0（E57-c）：envelopeMetrics 节（分位 = 最近邻下取整口径，percentileOf 注释）。 */
  private buildEnvelopeMetricsSection(nowMs: number): EnvelopeMetricsSection {
    const byType: EnvelopeTypeRow[] = []
    for (const [type, samples] of this.envelopeSamples) {
      const sorted = [...samples].sort((a, b) => a - b)
      byType.push({
        type,
        count: samples.length,
        minBytes: sorted[0] ?? 0,
        p50Bytes: percentileOf(sorted, 50),
        p99Bytes: percentileOf(sorted, 99),
        maxBytes: sorted[sorted.length - 1] ?? 0
      })
    }
    const spawnSorted = [...this.spawnSamples].sort((a, b) => a - b)
    return {
      byteMetric: {
        measurement: 'python_json_dumps_utf8_bytes',
        byType,
        totalEvents: this.envelopeTotalEvents,
        otherTypesCount: this.envelopeOtherTypeCount > 0 ? this.envelopeOtherTypeCount : null
      },
      spawnLatency:
        spawnSorted.length > 0
          ? {
              basis: 'task_tool_to_subagent_start',
              samples: spawnSorted.length,
              p50Ms: percentileOf(spawnSorted, 50),
              p95Ms: percentileOf(spawnSorted, 95),
              maxMs: spawnSorted[spawnSorted.length - 1]
            }
          : null,
      baselineRef: {
        m1: 'evidence/SB0/baseline/m1_envelope_bytes.md',
        m3: 'evidence/SB0/baseline/m3_latency_baseline.md'
      },
      asOfMs: nowMs
    }
  }

  /**
   * 1.8.0（E57-d）：anomalies 节组装。tree 缺席 → structural/unauthorized 检出器
   * absent（不当作无异常）；swallowed 数据源 = governance.pendingList + 渲染层
   * u6Card。I11：检出器抛错（畸形数据防御失败的理论残余）由 try-catch 收口为
   * absent + reason，不崩溃导出主流程。
   */
  private buildAnomaliesSection(
    tree: TreeSection | undefined,
    governance: BlackboxSnapshot['governance'],
    nowMs: number
  ): AnomaliesSection | undefined {
    try {
      return detectAnomalies({
        treeNodes: tree?.nodes ?? [],
        claims: this.claimsRing.map((c) => ({ ...c })),
        pendingList: governance.pendingList ?? null,
        u6Card: this.lastRendererReport?.u6Card ?? null,
        nowMs
      })
    } catch {
      // I11 兜底：畸形数据不崩溃导出——检出面整体降级 absent
      return {
        items: [],
        detectors: {
          structural: { state: 'absent', absentReasons: ['detector_error'] },
          unauthorized_claims: { state: 'absent', absentReasons: ['detector_error'] },
          swallowed_request: { state: 'absent', absentReasons: ['detector_error', 'route_trace_absent'] }
        },
        asOfMs: nowMs
      }
    }
  }

  private buildProcessBus(nowMs: number): ProcessBusRow[] {
    const probeOf = (member: ProcessBusMember): string => {
      if (member === 'DEV') return 'N7'
      return CHAIN_SEGMENTS.find((s) => s.member === member)!.probeId
    }
    return PANEL_AREA1_ORDER.map((member) => {
      const entry = PROBES.find((p) => p.id === probeOf(member))!
      const r = this.resultOf(entry.id)
      const row: ProcessBusRow = {
        member,
        state: r ? r.state : 'UNKNOWN',
        latencyMs: r?.latencyMs ?? null,
        asOfMs: r?.asOfMs ?? nowMs
      }
      if (r?.state === 'ABSENT') row.enabledWhen = entry.enabledWhen
      if (r?.data && typeof r.data === 'object') row.detail = r.data as Record<string, unknown>
      if (r && !r.enabled) {
        row.state = 'ABSENT'
        row.enabledWhen = entry.enabledWhen
      }
      return row
    })
  }

  /**
   * 会话环（1.1.0 活跃分层有界视图，2026-09-20 人类裁决）：
   * - A 在跑：主会话有活跃核映射 / 子会话 opening|running|stopping —— 全带，上界 64（溢出计入 omitted）；
   * - B 余温：非 A 且 updatedAtMs 距今 ≤5min —— 上界 16；
   * - C 沉睡：其余，按最近活动倒序补足总窗 30。
   * 计数是全量真相（totalCount/activeCount/omittedCount），sessions 行只是窗口视图——
   * 帧体量与真实会话数解耦（176 条历史会话吃 23KB 击穿上界预算的实证根因，见
   * .trae/documents/20260920_模块10_黑盒快照帧超预算归因.md）。
   *
   * canonical 词汇边界（2026-12-15 anyaforger-full-wiring U1b）：
   * - 这里产出的 `status` 是黑盒**观测域** `SessionStatus`（主会话 active→running/idle；
   *   子会话取 ChildSessionCoordinator 八态原值，`cancelled`/`unknown` 原样透传不折叠）；
   * - 黑盒仅观察/非关键路径：不参与运行期防呆、不判死、不构成死亡证据源、不写会话终态；
   *   与 canonical 四轴/`terminal_resumable` 的对应仅在词汇映射层（`collector/types.ts`
   *   `mapSessionStatusToCanonicalAxes`）成文，不改变本编排器任何探针执行/快照契约行为。
   */
  private buildSessionRing(
    rows: Awaited<ReturnType<BlackboxHost['sessions']['listSessions']>> | null,
    activeIds: string[],
    nowMs: number
  ): BlackboxSnapshot['sessionRing'] {
    try {
      if (rows === null) throw new Error('listSessions_unreachable')
      const active = new Set(activeIds)
      const all = rows
        // 批5 根因④：truthy 过滤挡 null+空串——agents.db 存量 5 行 agent_session_id=''
        // 历史遗留「未命名」行（原 `!== null` 放过空串，2026-09-21 导出实证 2 条空 ID 入环）
        .filter((r) => r.agentSessionId)
        .map((r, idx) => {
          const sid = r.agentSessionId as string
          const isChild = r.parentSessionId !== null
          const status = isChild ? this.host.sessions.childStatus(sid) : active.has(sid) ? ('running' as const) : ('idle' as const)
          const inFlight = isChild ? status === 'opening' || status === 'running' || status === 'stopping' : status === 'running'
          const warm = !inFlight && r.updatedAtMs !== null && nowMs - r.updatedAtMs <= SESSION_WARM_WINDOW_MS
          return {
            entry: {
              sessionId: sid,
              parentSessionId: r.parentSessionId,
              kind: (isChild ? 'child' : 'main') as 'child' | 'main',
              status,
              // 1.3.0（E29-α）：source 投影（数据源回传才写键——缺省缺席，optional 语义）
              ...(r.source !== undefined ? { source: r.source } : {}),
              asOfMs: nowMs
            },
            updatedAtMs: r.updatedAtMs,
            idx,
            layer: inFlight ? 0 : warm ? 1 : 2
          }
        })
      // S5 会话环差分入流（全量 id 集，非窗口视图——避免 omitted 会话被误判消失）；
      // 主会话 running/idle 不diff（与核 session.status 同事实，防双行重复）
      this.diffSessionsIntoFlow(
        all.map((s) => ({ id: s.entry.sessionId, kind: s.entry.kind, status: s.entry.status })),
        nowMs
      )
      // 层内按最近活动倒序（null 沉底），同刻按原始序稳定
      const byRecency = (a: (typeof all)[number], b: (typeof all)[number]) =>
        (b.updatedAtMs ?? -1) - (a.updatedAtMs ?? -1) || a.idx - b.idx
      const layerA = all.filter((s) => s.layer === 0).sort(byRecency)
      const layerB = all.filter((s) => s.layer === 1).sort(byRecency)
      const layerC = all.filter((s) => s.layer === 2).sort(byRecency)
      const picked = [...layerA.slice(0, SESSION_RING_ACTIVE_MAX), ...layerB.slice(0, SESSION_RING_WARM_MAX), ...layerC].slice(
        0,
        SESSION_RING_WINDOW_MAX
      )
      return {
        sessions: picked.map((s) => s.entry),
        totalCount: all.length,
        activeCount: layerA.length,
        omittedCount: all.length - picked.length,
        asOfMs: nowMs
      }
    } catch {
      return { sessions: [], asOfMs: nowMs }
    }
  }

  /** 模块矩阵（§2.3 N2 落法表 + snapshot 契约单元枚举；U-2：未埋点 Unit 诚实 UNKNOWN）。 */
  private buildModuleMatrix(nowMs: number): BlackboxSnapshot['moduleMatrix'] {
    const n2 = this.resultOf('N2')
    // 2026-09-21 缺陷③：N2 实际形状 {"data":{"units":[…]}}（桥接 _send_success 统一包裹）——
    // 必须经 probeBodyData 解包取内层（N3/N4 同法；未包裹形态兼容）。解包后无 units 键 →
    // 空 Map → 各单元 not_instrumented（语义与解包前一致，n2Down / field_missing 分支不动）
    const n2Body =
      n2 !== null && n2.enabled && n2.state !== 'UNKNOWN' && n2.state !== 'FAILED' && n2.data !== undefined
        ? probeBodyData(n2.data)
        : null
    const unitsRaw =
      n2Body !== null && Array.isArray(n2Body.units)
        ? (n2Body.units as Array<{ unitId: string; lastActivityAtMs: number | null }>)
        : []
    const units = new Map<string, number | null>(unitsRaw.map((u) => [u.unitId, u.lastActivityAtMs]))
    const n2Down = !n2 || n2.state === 'FAILED' || n2.state === 'UNKNOWN'
    const t2Entry = PROBES.find((p) => p.id === 'N2')!

    const instrumented: ModuleUnitId[] = ['U0', 'U1', 'U2', 'U3', 'U6']
    const cells: ModuleMatrixCell[] = []
    const push = (cell: ModuleMatrixCell) => cells.push(cell)

    for (const id of instrumented) {
      if (n2Down) {
        push({ unitId: id, state: 'UNKNOWN', lastActivityAtMs: null, reason: n2?.reason ?? 'probe_not_run' })
        continue
      }
      if (!units.has(id)) {
        // not_instrumented → UNKNOWN（§2.1：尚未埋点 ≠ 不存在）
        push({ unitId: id, state: 'UNKNOWN', lastActivityAtMs: null, reason: 'not_instrumented' })
        continue
      }
      const last = units.get(id) ?? null
      if (last === null) {
        push({ unitId: id, state: 'UNKNOWN', lastActivityAtMs: null, reason: 'field_missing' })
        continue
      }
      push({ unitId: id, state: nowMs - last <= (t2Entry.T_idle_ms ?? 0) ? 'ACTIVE' : 'IDLE', lastActivityAtMs: last })
    }
    // U4/U5：已实现在线但尚无真相面 → UNKNOWN（§2.3 N2 落法表）
    for (const id of ['U4', 'U5'] as const) {
      push({ unitId: id, state: 'UNKNOWN', lastActivityAtMs: null, reason: 'no_truth_surface_yet' })
    }
    // U7/U5p：无独立实现 → ABSENT（须带 enabledWhen）
    push({ unitId: 'U7', state: 'ABSENT', lastActivityAtMs: null, enabledWhen: 'S5 首次启用' })
    push({ unitId: 'U5p', state: 'ABSENT', lastActivityAtMs: null, enabledWhen: 'S5 首次启用' })
    // M8/M9：由 cherry 主进程观测（§2.3 落法表）。M9 = watcher 帧活动；
    // M8（1.3.0 E29-α P0-B）= 宿主 m8 真相面（watcher 状态/心跳）→ 真实态，
    // 消除恒 UNKNOWN/no_activity_truth_surface_yet；无数据源 → UNKNOWN 诚实降级不变
    const m9Activity = this.activityAt.get('WCH') ?? null
    if (m9Activity !== null) {
      push({ unitId: 'M9', state: nowMs - m9Activity <= (t2Entry.T_idle_ms ?? 0) ? 'ACTIVE' : 'IDLE', lastActivityAtMs: m9Activity })
    } else {
      push({ unitId: 'M9', state: 'UNKNOWN', lastActivityAtMs: null, reason: 'no_heartbeat_surface_yet' })
    }
    const m8src = this.host.m8?.() ?? null
    if (m8src !== null) {
      const last = m8src.lastFrameAtMs ?? m8src.lastHeartbeatAtMs
      const running = m8src.watcherState === 'RUNNING' && m8src.isHung !== true
      if (last === null) {
        push({
          unitId: 'M8',
          state: 'UNKNOWN',
          lastActivityAtMs: null,
          reason: 'm8_source_no_activity_observed'
        })
      } else {
        push({
          unitId: 'M8',
          state: running ? (nowMs - last <= (t2Entry.T_idle_ms ?? 0) ? 'ACTIVE' : 'IDLE') : 'IDLE',
          lastActivityAtMs: last,
          ...(running ? {} : { reason: `m8_watcher_${m8src.watcherState.toLowerCase()}` })
        })
      }
    } else {
      // P0-B（T9-N6b）：M8 真相面第二源 = 渲染层 IDE 活动面（rendererProbe 五指标）。
      // watcher 源缺席（面板从未打开 → watcher host 未建）时，渲染层上报帧仍携 IDE 活动
      // 真值（reveal/editor/tree 计数）——据此判 M8 态，消除恒 UNKNOWN/no_activity_truth_surface_yet。
      // 诚实口径：五指标为累计计数（非时间戳），lastActivityAtMs 取上报帧时刻（观测时刻）；
      // 有 IDE 活动 → ACTIVE，否则 IDLE（渲染层已在上报 = M8 面在场的弱活动）。
      const ide = this.lastRendererReport
      if (ide !== null) {
        const ideActivity = (ide.revealRequests ?? 0) + (ide.editorOpenCount ?? 0) + (ide.treeNodesLoaded ?? 0)
        push({ unitId: 'M8', state: ideActivity > 0 ? 'ACTIVE' : 'IDLE', lastActivityAtMs: ide.asOfMs })
      } else {
        push({ unitId: 'M8', state: 'UNKNOWN', lastActivityAtMs: null, reason: 'no_activity_truth_surface_yet' })
      }
    }
    // madoka 子部分存活（snapshot 1.10.0）：HSG = 模块13 锚点星轨 serve.py liveness；
    // CUI = 模块0/14 崔判官 checkpoint producer 存活。状态一律取探针结果本身
    // （200→ACTIVE / refused·5xx→FAILED / timeout·absent·stale→UNKNOWN），不伪造 ACTIVE。
    // lastActivityAtMs：CUI 由状态文件 ageMs 反推真实活动时刻（asOfMs−ageMs）；
    // HSG 是 liveness 探针，探活时刻 ≠ 业务活动，落 null（不冒充活动）。
    const pushSubpart = (unitId: 'HSG' | 'CUI', probeId: string): void => {
      const r = this.results.get(probeId)
      if (r === undefined) {
        push({ unitId, state: 'UNKNOWN', lastActivityAtMs: null, reason: 'probe_not_run' })
        return
      }
      if (!r.enabled) {
        push({ unitId, state: 'UNKNOWN', lastActivityAtMs: null, reason: r.reason ?? 'probe_disabled' })
        return
      }
      let lastActivityAtMs: number | null = null
      if (unitId === 'CUI' && r.data !== null && typeof r.data === 'object') {
        const age = (r.data as { ageMs?: unknown }).ageMs
        if (typeof age === 'number' && Number.isFinite(age)) lastActivityAtMs = r.asOfMs - age
      }
      push({ unitId, state: r.state, lastActivityAtMs, reason: r.reason ?? null })
    }
    pushSubpart('HSG', 'HSG-HEALTH')
    pushSubpart('CUI', 'CUI-PRODUCER')
    return { cells, asOfMs: nowMs }
  }

  /**
   * E 区治理数据面（2026-09-21 形状对齐实测真相——此前双层错配致恒 null）：
   * - N4 实际形状 `{data:{pending:[…]}}`（桥接 _send_success 包裹 + 清单数组）→
   *   pendingCount = 48h 新鲜窗内条数（2026-09-21 人类裁决方案A：updatedAt 超
   *   GOVERNANCE_FRESH_WINDOW_MS 的陈账不计——历史遗留无消账出口，不过滤则顶栏
   *   「待裁决」被陈账顶成恒值只增不减；缺失/非法计入新鲜，宁多显示不漏）；
   * - N3 实际形状 `{data:{events:[{seq,event:{event_type,decision,…}}]}}` →
   *   lastEventSummary = event_type + decision 投影；
   * - reason 兜底区分「探针未跑」与「取到了但形状不符」（原一律 probe_not_run 失真）。
   * 真实形状由 collector.test 真桥接 fixture 钉死，防再漂移。
   */
  private buildGovernance(nowMs: number): BlackboxSnapshot['governance'] {
    const n4 = this.resultOf('N4')
    const n3 = this.resultOf('N3')
    const pendingArr = pendingListOf(n4)
    // 2026-09-21 人类裁决（症状③方案A：消费侧新鲜窗口过滤）：按 updatedAt 过滤再计数，
    // 陈账（超 48h 窗）不再顶起顶栏「待裁决 N」；pendingArr null（探针未跑/形状不符）语义不变
    const pendingCount =
      pendingArr !== null ? pendingArr.filter((p) => isFreshPending(p, nowMs)).length : null
    const ledgerEvents = ledgerEventsOf(n3) ?? []
    const last = ledgerEvents.length > 0 ? ledgerEvents[ledgerEvents.length - 1] : null
    const currentSummary = last !== null && last.event ? `${String(last.event.event_type ?? '')} ${String(last.event.decision ?? '')}`.trim() : null
    // 缺陷②（2026-09-21）：N3 账本为消费式语义（读走即空）——本轮末条拼出非空摘要时更新
    // 记忆，输出投影记忆值（"最近一次观测到的账本事件"，而非"本轮末条"）
    if (currentSummary !== null && currentSummary !== '') this.lastLedgerSummary = currentSummary
    const reason =
      pendingCount !== null
        ? null
        : n4 === null
          ? 'probe_not_run'
          : n4.enabled === false
            ? n4.reason ?? 'probe_disabled'
            : n4.observation !== undefined
              ? n4.reason ?? n4.observation
              : n4.data === undefined
                ? 'probe_no_data'
                : 'payload_shape_mismatch'
    // 1.3.0（E29-α P0-C）：待裁决明细——与 pendingCount 同源同 48h 新鲜窗过滤；
    // null = 与 pendingCount 同因不可达（探针未跑/形状不符），显式 null 不省略不伪造
    const pendingList: Array<PendingListItem> | null =
      pendingArr !== null
        ? pendingArr.filter((p) => isFreshPending(p, nowMs)).slice(0, GOVERNANCE_PENDING_LIST_MAX).map((p) => pendingItemOf(p, nowMs))
        : null
    return {
      pendingCount,
      pendingList,
      lockRoot: this.host.governance.lockRoot(),
      lastEventSummary: this.lastLedgerSummary !== null && this.lastLedgerSummary !== '' ? sanitizeSummary(this.lastLedgerSummary) : null,
      ...(reason ? { reason } : {}),
      asOfMs: nowMs
    }
  }

  /**
   * 1.3.0（E29-α P0-C）：委派明细节组装。口径 = active 主会话的直接子会话
   * （宿主源内做核→cherry 行映射）；有界上界 64（契约 maxItems）。
   * 分层语义：宿主无源 → 节缺席（undefined，消费方降级）；源返回 null → 无 active
   * 主会话且回退后亦无子会话（children 空数组 + reason=no_active_parent，不缺席不伪造）；
   * 源抛错 → data_source_error（children 空，fail-visible）。
   * 1.7.0（E50-a）：透传宿主采样口径 sampledFrom（active_turns / recent_main_fallback /
   * null）——回退口径显式可判，不冒充 active。
   */
  private async buildDelegation(nowMs: number): Promise<DelegationSection | undefined> {
    const src = this.host.delegation
    if (src === null || src === undefined) return undefined
    try {
      const result = await src()
      if (result === null) return { children: [], reason: 'no_active_parent', sampledFrom: null, asOfMs: nowMs }
      const children: DelegationChild[] = result.children.slice(0, DELEGATION_CHILDREN_MAX)
      return {
        children,
        sampledFrom: result.sampledFrom,
        ...(children.length < result.children.length ? { reason: `truncated_at_${DELEGATION_CHILDREN_MAX}` } : {}),
        asOfMs: nowMs
      }
    } catch {
      return { children: [], reason: 'data_source_error', asOfMs: nowMs }
    }
  }

  /**
   * 1.7.0（E50-d / OB-55 缺口④）：watcher 自激对照节组装。数据源 = 既有 host.m8()
   * 真相面（原始未脱敏值；#9 脱敏由导出侧统一执行——畸形根判定必须在脱敏前做，
   * 正常根被截为末段后不可判）。宿主未注入 m8 或 m8 返回 null（host 未建）→ 节
   * 缺席（消费方判降级，与 moduleMatrix.M8 的 UNKNOWN 语义同源）；desiredRoots /
   * watchedRoots 单侧缺席 = null 不伪造。不改 watcher 本体（治理超 E50 写面）。
   */
  private buildWatcherAudit(nowMs: number): WatcherAuditSection | undefined {
    const m8src = this.host.m8?.() ?? null
    if (m8src === null) return undefined
    const desired = m8src.desiredRoots !== undefined && m8src.desiredRoots !== null ? [...m8src.desiredRoots] : null
    const watched = m8src.watchedRoots !== null && m8src.watchedRoots !== undefined ? [...m8src.watchedRoots] : null
    const rootsDiff =
      desired !== null && watched !== null
        ? {
            missing: desired.filter((r) => !watched.includes(r)),
            extra: watched.filter((r) => !desired.includes(r))
          }
        : null
    // 畸形根机械标注（脱敏前；同根在两集合各记一条，上界 32 = 契约 maxItems）
    const malformedRoots: MalformedRoot[] = []
    if (desired !== null) {
      for (const root of desired) {
        const issue = classifyMalformedRoot(root)
        if (issue !== null) malformedRoots.push({ root, issue, scope: 'desired' })
      }
    }
    if (watched !== null) {
      for (const root of watched) {
        const issue = classifyMalformedRoot(root)
        if (issue !== null) malformedRoots.push({ root, issue, scope: 'watched' })
      }
    }
    malformedRoots.splice(WATCHER_AUDIT_MALFORMED_MAX)
    return {
      desiredRoots: desired,
      watchedRoots: watched,
      rootsDiff,
      malformedRoots,
      watchedCount: watched !== null ? watched.length : null,
      asOfMs: nowMs
    }
  }

  // ------------------------------------------------------------------ S3/S4/S5 差分入流

  /** S3 治理账本差分（N3 seq 游标；首观 = 补放最近 N 条，行带真实账本时间戳） */
  private diffLedgerIntoFlow(nowMs: number): void {
    const evts = ledgerEventsOf(this.resultOf('N3'))
    if (evts === null || evts.length === 0) return
    const lastSeq = evts[evts.length - 1].seq
    if (typeof lastSeq !== 'number') return
    if (this.ledgerSeqCursor === null) {
      for (const rec of evts.slice(-LEDGER_BACKFILL_N)) this.appendLedgerRow(rec, nowMs)
      this.ledgerSeqCursor = lastSeq
      return
    }
    for (const rec of evts) {
      if (typeof rec.seq === 'number' && rec.seq > this.ledgerSeqCursor) this.appendLedgerRow(rec, nowMs)
    }
    this.ledgerSeqCursor = Math.max(this.ledgerSeqCursor, lastSeq)
  }

  private appendLedgerRow(rec: LedgerRecord, fallbackAtMs: number): void {
    const ev = rec.event ?? {}
    const type = typeof ev.event_type === 'string' && ev.event_type !== '' ? ev.event_type : '账本事件'
    const decision = typeof ev.decision === 'string' ? ev.decision : ''
    const atMs = parseLedgerMs(rec.timestamp) ?? fallbackAtMs
    this.histogram.add(atMs, 'governance')
    this.appendEvent('治', type, sanitizeSummary(`${type} ${decision}`.trim()), atMs)
  }

  /** S4 阀门迁移差分（首观建基线不出行；lockRoot 快照由 E 区承载，此处只记迁移史） */
  private diffGateIntoFlow(nowMs: number): void {
    const states = this.host.governance.gateStates?.()
    if (states === null || states === undefined) {
      this.lastGateLocked = null
      return
    }
    const cur = new Map<string, boolean>()
    for (const s of states) cur.set(s.root, s.locked)
    if (this.lastGateLocked !== null) {
      for (const [root, locked] of cur) {
        const prev = this.lastGateLocked.get(root)
        if (prev === undefined || prev === locked) continue
        const tail = sanitizeSummary(root)
        this.histogram.add(nowMs, 'gate')
        this.appendEvent('阀', 'gate', locked ? `锁定 ${tail}` : `解锁 ${tail}`, nowMs)
      }
    }
    this.lastGateLocked = cur
  }

  /** S5 会话环迁移差分（出现/消失/子会话七态；主会话 idle↔running 由核 session.status 承载） */
  private diffSessionsIntoFlow(all: Array<{ id: string; kind: 'main' | 'child'; status: string }>, nowMs: number): void {
    const cur = new Map<string, string>()
    for (const s of all) cur.set(s.id, s.kind === 'child' ? `child:${s.status}` : 'main')
    if (this.lastSessionStates !== null) {
      for (const [id, st] of cur) {
        const prev = this.lastSessionStates.get(id)
        if (prev === undefined) {
          this.histogram.add(nowMs, 'session')
          this.appendEvent('环', 'session', `会话出现 ses_${shortSession(id)}`, nowMs)
          continue
        }
        if (prev === st) continue
        if (!st.startsWith('child:')) continue // 主会话仅出现/消失成行
        // 1.8.0（E57-b）：coordinator scope 七态迁移入环（结构化时间线——文本行只是呈现面）
        this.trackStateTransition(id, 'coordinator', st.slice('child:'.length), nowMs, 'coordinator.diff')
        this.histogram.add(nowMs, 'session')
        this.appendEvent('环', 'session', `子会话 ses_${shortSession(id)} ${prev.split(':')[1] ?? '?'}→${st.split(':')[1] ?? '?'}`, nowMs)
      }
      for (const [id] of this.lastSessionStates) {
        if (!cur.has(id)) {
          this.histogram.add(nowMs, 'session')
          this.appendEvent('环', 'session', `会话消失 ses_${shortSession(id)}`, nowMs)
        }
      }
    }
    // 1.8.0（E57-b）：coordinator 态基线同步预填（含首观——否则首观后第一次迁移 from=null 丢失真实前态）
    for (const [id, st] of cur) {
      if (st.startsWith('child:')) this.lastKnownState.set(`coordinator:${id}`, st.slice('child:'.length))
    }
    this.lastSessionStates = cur
  }
}

// ---------------------------------------------------------------------------
// 预算常量再导出（断言与宿主运行时的单一消费点）
// ---------------------------------------------------------------------------
export { PULSE_INTERVAL_MS, CHAIN_SAMPLE_INTERVAL_MS, FRAME_PAYLOAD_MAX_BYTES, HTTP_PROBE_CONCURRENCY_MAX }
export type { ProbeKind }
