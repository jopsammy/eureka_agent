/**
 * f27 WP-D → W1-β R2-1（2026-10-24）：集群树动作 hook（M13 原子终止帧）。
 *
 * 契约真相源：`test_reports/f27/v10_3_contract/m13/contract.md`（CORE-C2 `TerminalRecord`）
 * + G2 组级契约 `test_reports/f27/r2r3/g2/GROUP_CONTRACT.md` §1/§4.1。
 *
 *   `useClusterTreeActions(actorSessionId): { terminateNode(id, scope, options?) }`
 *
 * 纪律：
 * - **单步**：终止 = 一次 IPC（`clusterTerminateNode(id, scope, actorSessionId, options ?? {})`）；
 *   `note/tags/reasonCode/idempotencyKey` 与终态同帧，不再有第二步父留言。
 * - **零父投递**：动作面不含 `sendParentMessage` / `clusterSendParentMessage`，不调 `/prompt`。
 * - **record 驱动**：`result.record` 存在 ⇒ 按其 `state` 经状态机合法路径 `driveTo` 纠偏；
 *   record 缺失 ⇒ 不伪造（`unknown` 不读成已终止）；`ok/cancelled` 允许动作收据纠偏。
 * - **绝不写 `human_aborted`**：人类终止 = `cancelled` + `human_terminated`。
 * - fail-loud：actor 缺失 / preload 面缺失 ⇒ 显式抛错（不静默 no-op）；主进程越权拒绝原样上抛。
 */
import { useCallback, useMemo } from 'react'

import { coerceLegacyState, subagentStateRegistry, type SubagentState } from '../../../services/subagent/subagentState'
import { enqueueTerminalEvent, flushTerminalEvents } from '../../../services/subagent/terminalEventQueue'
import { isStaleTerminalDecision } from '../../../services/subagent/terminalFacts'
import { MessageBlockStatus, MessageBlockType, type SubagentMessageBlock } from '../../../types/newMessage'

import { REASON_LABELS } from '../../../../../../../modules/模块12_集群树可视化/src/view/ReceiptDrawer'
// P5 叶 H：record 路径 store-before-VM —— 在 driveTo 循环前先把已确认终态事实写入 per-node store，
// 使 store 成为 flip 依据（canvas Δ0）；`__eureka_p5_store_first === false` ⇒ 不提前写（逐字旧行为）。
import { applyStoreFirstTerminalFacts } from '../../../../../../../modules/模块12_集群树可视化/src/view/nodeFactsStore'

/** 终止域（C3 冻结载荷 `{sessionId, scope}` 之 scope）：node=单节点 / subtree=自身+后代级联。 */
export type ClusterTerminateScope = 'node' | 'subtree'

/** M13 §2.2.1：record actor 值域。 */
export type TerminalActor = 'human' | 'subagent' | 'system' | 'guard'
/** M13 §2.2.1：record state 值域（terminate 记录）。 */
export type TerminalRecordState = 'cancelled' | 'failed'
/**
 * f34 C-f34-3 / 契约 1.2.0：record 侧终止域投影。
 * 请求侧仍为 `ClusterTerminateScope`（node|subtree，逐字不变）；结果 record 可为根记录 `scope='root'`。
 */
export type TerminalRecordScope = ClusterTerminateScope | 'root'
/** M13 §2.2.1：record cause 值域（与 §2.2.2 联动；共享 TerminalCause 不增 cascade/hung）。 */
export type TerminalCause = 'human_terminated' | 'timeout' | 'arbitrated' | 'failed'
/** f39：run 级受影响终态（run 投影值域）。 */
export type RunAffectState = 'cancelled' | 'failed'
/** f39：run 级受影响原因（后代连带终止固定 cascade；共享 TerminalCause 不增）。 */
export type RunAffectCause = 'human_terminated' | 'arbitrated' | 'hung' | 'timeout' | 'cascade'
/** f39：targetTurnId 来源标签。 */
export type TargetTurnSource = 'origin_input' | 'derived' | 'unassigned'

/** f39：run 级受影响条目（按 `(sessionId,runId)` 去重）。 */
export interface AffectedRun {
  sessionId: string
  runId: string
  turnId?: string | null
  state: RunAffectState
  cause: RunAffectCause
}

/** f39：连带终止条目（只含有 cherry id 的后代 run；固定 cancelled/cascade）。 */
export interface CascadeEntry {
  sessionId: string
  runId: string
  turnId?: string | null
  kernelSessionId?: string
  state: 'cancelled'
  cause: 'cascade'
  confirmedAt?: string
}

/** M13 G-D4：reasonCode = 4 字面量 + null。 */
export type TerminalReasonCode = 'direction_drift' | 'insufficient_evidence' | 'human_withdrawal' | 'human_note'
/** M13 §2.2.1：evidence.kind = 3 种（task_result 不得作为 evidence.kind）。 */
export type TerminalEvidenceKind = 'action_receipt' | 'idle_confirm' | 'cancel_reason'

export interface TerminalEvidence {
  kind: TerminalEvidenceKind
  id: string
  source: string
  at: string
}

/** f39 run 级可选字段（2.0.0；旧 15 字段记录缺省这些键）。 */
export interface TerminalRecordRunFields {
  targetRunId?: string | null
  targetTurnId?: string | null
  targetTurnSource?: TargetTurnSource
  affectedRuns?: AffectedRun[]
  kernelOnlySessionIds?: string[]
  cascade?: CascadeEntry[]
}

/** M13 CORE-C2：原子终止记录（15 顶层字段 + f39 run 级可选字段）。 */
export interface TerminalRecord extends TerminalRecordRunFields {
  frameId: string
  idempotencyKey: string
  targetSessionId: string
  parentSessionId: string
  scope: ClusterTerminateScope
  affected: string[]
  actor: TerminalActor
  state: TerminalRecordState
  cause: TerminalCause
  requestedAt: string
  confirmedAt: string
  evidence: TerminalEvidence[]
  note: string | null
  tags: string[]
  reasonCode: TerminalReasonCode | null
}

/**
 * f34 C-f34-3 / 契约 1.2.0：eureka 根会话终止记录
 * （`public/schema/subagent/root_terminal_record.schema.json` 1.0.0）。
 * M13 `TerminalRecord` 的同构兄弟，不是对 M13 的修改：
 * - `parentSessionId=null` 是一等根语义（不是缺失/空串/自指）；
 * - `scope='root'` 与 node/subtree 区分；`actor='guard'`、`state='failed'`；
 * - `cause ∈ {arbitrated, hung, timeout}`（根记录专用，不污染 M13 子节点真相源）。
 */
export interface RootTerminalRecord extends TerminalRecordRunFields {
  frameId: string
  idempotencyKey: string
  targetSessionId: string
  parentSessionId: null
  scope: 'root'
  affected: string[]
  actor: 'guard'
  state: 'failed'
  cause: 'arbitrated' | 'hung' | 'timeout'
  requestedAt: string
  confirmedAt: string
  evidence: TerminalEvidence[]
  note: string | null
  tags: string[]
  reasonCode: TerminalReasonCode | null
}

/** 结果 record 投影（契约 1.2.0 `oneOf [TerminalRecord, RootTerminalRecord]`）。 */
export type TerminalRecordLike = TerminalRecord | RootTerminalRecord

/**
 * 终止请求载荷（契约投影：`public/schema/subagent/subagent_cluster_actions.schema.json`
 * `definitions.ClusterTerminateRequest`）。`actorSessionId` 在 schema 中列为可选（与既有
 * interrupt 通道先例一致），但实现层 §5.5 闸门**语义必需**（缺失 ⇒ MISSING_ACTOR fail-loud）。
 */
export interface ClusterTerminateRequest {
  sessionId: string
  scope: ClusterTerminateScope
  actorSessionId?: string
  idempotencyKey?: string
  note?: string | null
  tags?: string[]
  reasonCode?: TerminalReasonCode | null
}

/** 单步终止的同帧选项（note/tags/reasonCode 与终态同 record；idempotencyKey 跨层幂等）。 */
export interface ClusterTerminateOptions {
  note?: string | null
  tags?: string[]
  reasonCode?: TerminalReasonCode | null
  idempotencyKey?: string
  /** f39：target 当前被终止的运行中 run；target 空闲时可缺省/null（activity-scoped）。 */
  targetRunId?: string | null
}

/**
 * 上级留言请求载荷（legacy 类型保留；M13 终止路径禁止调用）。
 * `parentSessionId` 由调用方从 C1 VM `parentId` 解析（I6：只投上级，不投被终止节点自身）。
 */
export interface ClusterParentMessageRequest {
  parentSessionId: string
  text: string
  actorSessionId?: string
}

/**
 * 终止结果（IPC 响应）。`ok` = 已确证终态；`record` = M13 唯一事实源投影
 * （缺失 ⇒ 不伪造，UI 显示 unknown）。
 */
export interface ClusterTerminateResult {
  ok: boolean
  state: string
  reason?: string
  scope: ClusterTerminateScope
  record?: TerminalRecordLike | null
}

/** 留言投递结果（legacy 类型保留；reason：empty=空留言短路 / unresolved=不可解析 / bridge-error=桥失败）。 */
export interface ClusterParentMessageResult {
  delivered: boolean
  reason?: 'empty' | 'unresolved' | 'bridge-error'
}

/** M13 冻结导出面：动作面键只有 `terminateNode`。 */
export interface ClusterTreeActions {
  /** 终止节点 `id`（scope=node/subtree）；越权/缺 actor ⇒ reject（fail-loud）。 */
  terminateNode: (
    id: string,
    scope: ClusterTerminateScope,
    options?: ClusterTerminateOptions
  ) => Promise<ClusterTerminateResult>
}

/** preload `agentSessionStream` 集群动作面（结构子集；与 preload/index.ts 声明一致）。 */
interface ClusterStreamApi {
  clusterTerminateNode: (
    sessionId: string,
    scope: ClusterTerminateScope,
    actorSessionId?: string,
    options?: ClusterTerminateOptions
  ) => Promise<ClusterTerminateResult>
  /** f39 W7-3：main→renderer record 推送（可选；旧 preload 无此面时 bridge 不安装）。 */
  onTerminalRecord?: (callback: (record: unknown) => void) => () => void
}

/** 接口缺失 ⇒ 显式抛错（不静默 no-op——终止是显式用户动作，静默成功是伪造）。 */
function resolveStreamApi(): ClusterStreamApi {
  const api = (window as { api?: { agentSessionStream?: Partial<ClusterStreamApi> } }).api?.agentSessionStream
  if (!api || typeof api.clusterTerminateNode !== 'function') {
    throw new Error('[f27] agentSessionStream cluster actions unavailable（preload 未加载或版本过旧）')
  }
  return api as ClusterStreamApi
}

/** §5.5 入场：缺 actor fail-loud（与主进程 MISSING_ACTOR 同口径，双闸前移）。 */
function assertActorSessionId(actorSessionId: string): void {
  if (typeof actorSessionId !== 'string' || actorSessionId.trim() === '') {
    throw new Error('[f27] useClusterTreeActions: 缺少 actorSessionId（fail-loud，不得 fail-open）')
  }
}

/** record.confirmedAt（ISO8601）→ 证据时刻（ms）；解析失败回退当前时刻。 */
function evidenceAt(confirmedAt: string | undefined): number {
  const parsed = typeof confirmedAt === 'string' ? Date.parse(confirmedAt) : NaN
  return Number.isFinite(parsed) ? parsed : Date.now()
}

/** 终止向上级传递的摘要：这一条就是父会话应看到的 `decision`，不得用 generic 文案覆盖。 */
export function terminalDecisionOf(record: TerminalRecordLike | null, fallbackState?: string): string {
  if (!record) return fallbackState === 'failed' ? '执行失败' : '人类终止（未提供终止记录）'
  const reason = record.reasonCode ? REASON_LABELS[record.reasonCode] : null
  const note = typeof record.note === 'string' && record.note.trim() !== '' ? record.note.trim() : null
  const detail = [reason, note].filter((part): part is string => Boolean(part)).join(' · ')
  if (record.state === 'cancelled') return detail ? `人类终止 · ${detail}` : '人类终止（未提供理由）'
  return detail ? `执行失败 · ${detail}` : '执行失败'
}

interface ParentBlockStore {
  getState: () => { messageBlocks: { entities: Record<string, SubagentMessageBlock | undefined> } }
  dispatch: (action: unknown) => void
}

/**
 * 终止成功时同步父会话块：主会话琥珀条、子代理卡、集群树详情都读同一条块状态。
 * 只收敛非终态块；已有真实终态（DONE/FAILED）不被终止记录反写。
 * 经 `window.store`（store/index.ts 启动即挂）取点击时点快照，避免静态引 store 图。
 */
function applyTerminalToParentBlocks(
  targetId: string,
  record: TerminalRecordLike | null,
  fallbackState?: string
): { missing: string[] } {
  const store = (window as unknown as { store?: ParentBlockStore }).store
  if (!store) return { missing: [] }
  const state = record?.state ?? (fallbackState === 'failed' ? 'failed' : 'cancelled')
  const decision = terminalDecisionOf(record, state)
  // f39 activity-scoped：受影响面以 record.affected（session 投影，已含目标当且仅当目标有运行 run）
  // 为准；target 空闲时不得把 target 块伪造成已终止。record 缺失 ⇒ 只能确证 target 自身。
  const ids = new Set<string>(record ? (record.affected ?? []) : [targetId])
  // legacy `scope=node` 记录（affected 为空）仍按旧口径收敛 target（兼容，不是产品路径）。
  if (record && ids.size === 0 && record.scope === 'node') ids.add(targetId)
  const entities = store.getState().messageBlocks.entities
  const found = new Set<string>()
  for (const block of Object.values(entities)) {
    if (!block || block.type !== MessageBlockType.SUBAGENT) continue
    const childId = block.childSessionId
    if (!childId || !ids.has(childId)) continue
    found.add(childId)
    const current = coerceLegacyState(block.status)
    if (current === 'succeeded' || current === 'failed' || current === 'cancelled') continue
    const changes: Partial<SubagentMessageBlock> = {
      // R9 P0（2026-10-27）：块状态写面统一走枚举（去裸串 'cancelled' cast）——与 terminal frame /
      // finish 三面同一 token，避免消费侧两套词汇表。
      status: state === 'failed' ? MessageBlockStatus.FAILED : MessageBlockStatus.CANCELLED
    }
    // R7：已有真实/部分向上汇报不得被终止摘要覆盖；只清 stale authority 文本或补空。
    if (!block.decision || isStaleTerminalDecision(block.decision)) {
      changes.decision = decision
    }
    if (state === 'failed' && record?.cause === 'human_terminated') {
      changes.failureReason = 'human_aborted'
    }
    store.dispatch({ type: 'messageBlocks/updateOneBlock', payload: { id: block.id, changes } })
  }
  // R8-E2：受影响面中存在但当前 store 无对应块（跨会话视图 / kernel-only）⇒ 显式留痕，
  // 不静默丢弃（checklist §4「缺失映射要显式留痕」）。
  return { missing: Array.from(ids).filter((id) => !found.has(id)) }
}

/**
 * R8-E2：终止影响面中存在、但当前块 store 无映射的 id 必须显式留痕（不静默丢弃）。
 * 留痕只说明「该 id 的块不在当前视图」，不影响 registry/fact/事件已经收敛的终态。
 */
function traceMissingTerminalBlocks(missing: string[], targetId: string, frameId: string | null): void {
  for (const missingId of missing) {
    try {
      console.warn('[f27 R8-E2] terminal block mapping missing', { id: missingId, targetId, frameId })
    } catch {
      /* console unavailable */
    }
    window.dispatchEvent(
      new CustomEvent('eureka:cluster-terminal-unmapped', {
        detail: { id: missingId, targetId, frameId }
      })
    )
  }
}

function terminalEventDetail(
  id: string,
  state: SubagentState,
  record: TerminalRecordLike | null,
  endedAt: string
): Record<string, unknown> {
  return {
    id,
    state,
    endedAt,
    frameId: record?.frameId,
    reasonCode: record?.reasonCode ?? null,
    note: record?.note ?? null,
    actor: record?.actor,
    scope: record?.scope
  }
}

/** P5 B_render：父块投影顺序的运行期开关（字符串；缺省/未知值按 `'deferred'`）。 */
const TERMINAL_BLOCK_MODE_FLAG = '__eureka_terminal_block_mode'
type TerminalBlockMode = 'inline' | 'after-facts' | 'deferred'

/**
 * P5 B_render（dev-77）：读运行期模式。
 * - `'inline'`：旧顺序（父块 dispatch 在事件前）——对照/回滚臂；
 * - `'after-facts'`：事件先入队，再 inline 父块投影；
 * - `'deferred'`（默认）：事件先入队（单目标同步 flush），父块投影延后一个宏任务。
 */
function readTerminalBlockMode(): TerminalBlockMode {
  try {
    const value = (globalThis as Record<string, unknown>)[TERMINAL_BLOCK_MODE_FLAG]
    if (value === 'inline' || value === 'after-facts') return value
    return 'deferred'
  } catch {
    return 'deferred'
  }
}

/**
 * P5 B_render：父块延后投影队列——模块级单队列 + 单 timer，有界、不 await、不抛。
 * 每个调用点只排一次；异常洪泛时先 drain 再入队（不无界增长）。
 */
const MAX_DEFERRED_TERMINAL_BLOCKS = 256
const deferredTerminalBlocks: Array<() => void> = []
let deferredTerminalBlocksTimer: ReturnType<typeof setTimeout> | null = null

function drainDeferredTerminalBlocks(): void {
  if (deferredTerminalBlocksTimer !== null) {
    const timer = deferredTerminalBlocksTimer
    deferredTerminalBlocksTimer = null
    clearTimeout(timer)
  }
  if (deferredTerminalBlocks.length === 0) return
  const jobs = deferredTerminalBlocks.splice(0, deferredTerminalBlocks.length)
  for (const job of jobs) {
    try {
      job()
    } catch {
      /* 父块投影 best-effort：延后任务不抛、不外溢到 IPC / 事实链。 */
    }
  }
}

function scheduleDeferredTerminalBlocks(job: () => void): void {
  if (deferredTerminalBlocks.length >= MAX_DEFERRED_TERMINAL_BLOCKS) drainDeferredTerminalBlocks()
  deferredTerminalBlocks.push(job)
  if (deferredTerminalBlocksTimer !== null) return
  deferredTerminalBlocksTimer = setTimeout(() => {
    deferredTerminalBlocksTimer = null
    drainDeferredTerminalBlocks()
  }, 0)
}

/** 测试钩子：立即执行已排队的延后父块投影。 */
export function __flushDeferredTerminalBlocksForTests(): void {
  drainDeferredTerminalBlocks()
}

/** 测试钩子：清空延后队列并作废 timer（防跨用例泄漏）。 */
export function __resetTerminalBlockDeferForTests(): void {
  deferredTerminalBlocks.length = 0
  if (deferredTerminalBlocksTimer !== null) {
    clearTimeout(deferredTerminalBlocksTimer)
    deferredTerminalBlocksTimer = null
  }
}

/**
 * f39 W7-3：把一条 `TerminalRecord | RootTerminalRecord` 投影到 renderer。
 *
 * 单一事实源仍是 main record；本函数只做投影（registry / 块 / terminalFacts 事件），
 * 供两条路径共用：
 *  - `terminateNode` 的 IPC 返回（既有路径）；
 *  - main 推送的 root human / 非根 record（新增投递通道）。
 *
 * root 例外：根目标由记录顶层承载（affected 不含根），故 root 记录显式补 root 自身；
 * 后代 run 一律从 `affectedRuns` 取（activity-scoped 权威）。
 *
 * P5 B_render（dev-77）：事实写入（driveTo / enqueueTerminalEvent）的语义不变；仅父块投影
 * 的提交时机由 `__eureka_terminal_block_mode` 决定（默认延后一个宏任务，避开聊天渲染热路径）。
 */
function __eurekaRecordTiming(hop: string, startMs: number, extra?: Record<string, unknown>): void {
  try {
    const now =
      typeof performance !== 'undefined' && typeof performance.now === 'function' ? performance.now() : Date.now()
    const origin =
      typeof performance !== 'undefined' && typeof performance.timeOrigin === 'number' ? performance.timeOrigin : 0
    const w = window as unknown as { __eurekaTiming?: Array<Record<string, unknown>> }
    if (!w.__eurekaTiming) w.__eurekaTiming = []
    w.__eurekaTiming.push({ hop, ms: now - startMs, epochMs: origin ? origin + now : 0, ...(extra ?? {}) })
    if (w.__eurekaTiming.length > 512) w.__eurekaTiming.splice(0, w.__eurekaTiming.length - 512)
  } catch {
    /* observation only */
  }
}

export function applyTerminalRecordToRenderer(record: TerminalRecordLike): void {
  // F702 面-E F2（add-only）：store-update 进程内区间时长（renderer 本地 clock）。
  const __f2t0 =
    typeof performance !== 'undefined' && typeof performance.now === 'function' ? performance.now() : Date.now()
  const targetId = record.targetSessionId
  const terminalBySession = new Map<string, TerminalRecordState>()
  const runIdBySession = new Map<string, string | null>()
  for (const run of record.affectedRuns ?? []) {
    if (!run || typeof run.sessionId !== 'string' || run.sessionId === '') continue
    terminalBySession.set(run.sessionId, run.state)
    if (typeof run.runId === 'string' && run.runId !== '') runIdBySession.set(run.sessionId, run.runId)
  }
  for (const sessionId of record.affected ?? []) {
    if (typeof sessionId !== 'string' || sessionId === '') continue
    if (!terminalBySession.has(sessionId)) terminalBySession.set(sessionId, record.state)
  }
  // root 记录顶层 = 根自身终止（affected 不含根是契约 root 例外）。
  if (record.scope === 'root') {
    terminalBySession.set(targetId, record.state)
  }
  if (typeof record.targetRunId === 'string' && record.targetRunId !== '') {
    runIdBySession.set(targetId, record.targetRunId)
    if (!terminalBySession.has(targetId)) terminalBySession.set(targetId, record.state)
  }
  // legacy `scope=node` 且无 run 级字段 ⇒ 目标自身收敛（兼容旧记录）。
  if (terminalBySession.size === 0 && record.scope === 'node') terminalBySession.set(targetId, record.state)
  const terminalIds = Array.from(terminalBySession.keys())
  // P5 叶 H：**store-before-VM**（`__eureka_p5_store_first` 默认 ON）：driveTo/块投影/事件之前先写
  // per-node 事实 store，使随后的 VM 变化在 canvas memo 中判为「已收敛」（canvas Δ0；目标节点 +1）。
  // 只写 cancelled/failed（record.state 值域）+ 合法 confirmedAt；不伪造 confirmed。
  applyStoreFirstTerminalFacts(
    terminalIds.map((id) => ({
      id,
      terminalState: terminalBySession.get(id) ?? record.state,
      terminalId: record.frameId,
      confirmedAt: record.confirmedAt
    }))
  )
  for (const terminalId of terminalIds) {
    const terminalState = terminalBySession.get(terminalId) ?? record.state
    try {
      subagentStateRegistry.driveTo(terminalId, terminalState, {
        failureKind: terminalState === 'failed' ? 'error' : undefined,
        evidence: {
          kind: 'action_receipt',
          id: record.frameId,
          source: 'main_process_action',
          at: evidenceAt(record.confirmedAt)
        }
      })
    } catch {
      /* already terminal: the main-process record remains authoritative */
    }
  }
  // runtime scope：root record 的后代/根事实落为 subtree（receipt 仍读 record 原 scope）。
  const factScope: 'node' | 'subtree' = record.scope === 'node' ? 'node' : 'subtree'
  // R17-NOTIFY：root 目标先派发（只调同批派发顺序，不跳过任何 id），避免根节点 flip 排在 sibling 之后。
  const orderedTerminalIds =
    record.scope === 'root' && terminalBySession.has(targetId)
      ? [targetId, ...terminalIds.filter((id) => id !== targetId)]
      : terminalIds

  const enqueueTerminalEvents = (): void => {
    for (const terminalId of orderedTerminalIds) {
      const terminalState = terminalBySession.get(terminalId) ?? record.state
      const base = terminalEventDetail(terminalId, terminalState, record, record.confirmedAt)
      const detail = { ...base, scope: factScope, runId: runIdBySession.get(terminalId) ?? null }
      // R17-NOTIFY：同批终态事件合并到一次派发/一次 React commit（事实已在上方同步收敛）。
      enqueueTerminalEvent('eureka:cluster-terminal', detail)
      enqueueTerminalEvent('eureka:session-terminal', detail)
    }
  }
  const applyParentBlocks = (): void => {
    const { missing } = applyTerminalToParentBlocks(targetId, record)
    traceMissingTerminalBlocks(missing, targetId, record.frameId)
  }
  const flushRootNow = (): void => {
    // R17-NOTIFY：root record 是本 KPI 的终态主信号——同步 flush，避免被已排队的 sibling IPC 任务推迟。
    if (record.scope === 'root') flushTerminalEvents()
  }

  const mode = readTerminalBlockMode()
  if (mode === 'inline') {
    // 对照/回滚臂：逐字保留旧顺序（父块 dispatch 在事件入队前）。
    applyParentBlocks()
    enqueueTerminalEvents()
    flushRootNow()
    __eurekaRecordTiming('store-update', __f2t0, { targetId, scope: record.scope, frameId: record.frameId, mode: 'inline' })
    return
  }
  if (mode === 'after-facts') {
    // 对照臂：事件先入队（root 仍同步 flush），再做 inline 父块投影。
    enqueueTerminalEvents()
    flushRootNow()
    applyParentBlocks()
    __eurekaRecordTiming('store-update', __f2t0, { targetId, scope: record.scope, frameId: record.frameId, mode: 'after-facts' })
    return
  }
  // 'deferred'（默认）：事件先入队；单目标 child-stop 同步 flush（不额外等一个宏任务）；
  // 父块投影延后到下一个宏任务，让聊天渲染 / facts 提交先走出热路径。
  enqueueTerminalEvents()
  if (record.scope === 'root' || orderedTerminalIds.length <= 1) flushTerminalEvents()
  scheduleDeferredTerminalBlocks(applyParentBlocks)
  __eurekaRecordTiming('store-update', __f2t0, { targetId, scope: record.scope, frameId: record.frameId, mode: 'deferred' })
}

/**
 * f39 W7-3：安装 main→renderer record 推送订阅（root human stop 的投递入口）。
 * 返回退订函数；preload 无该面（旧版本）⇒ 空退订（不伪造投递）。
 */
export function installTerminalRecordBridge(): () => void {
  const api = (window as { api?: { agentSessionStream?: Partial<ClusterStreamApi> } }).api?.agentSessionStream
  if (!api || typeof api.onTerminalRecord !== 'function') return () => {}
  return api.onTerminalRecord((record: unknown) => {
    if (!record || typeof record !== 'object') return
    try {
      applyTerminalRecordToRenderer(record as TerminalRecordLike)
    } catch {
      /* record 投影失败不得影响取消 UI / 其他 listener */
    }
  })
}

export function useClusterTreeActions(actorSessionId: string): ClusterTreeActions {
  const terminateNode = useCallback(
    async (
      id: string,
      scope: ClusterTerminateScope,
      options?: ClusterTerminateOptions
    ): Promise<ClusterTerminateResult> => {
      assertActorSessionId(actorSessionId)
      // f39：产品路径恒 activity-scoped（subtree）；legacy `scope=node` 只做兼容收敛，
      // 不恢复「仅该节点」执行分支（T1 红线）。
      const effectiveScope: ClusterTerminateScope = scope === 'node' ? 'subtree' : scope
      const result = await resolveStreamApi().clusterTerminateNode(id, effectiveScope, actorSessionId, options ?? {})

      const record = result.record ?? null
      if (record) {
        // M13 / M10：record 是唯一事实源；registry/块/facts 统一由投影函数收敛
        // （与 main 推送路径共用，避免两套投影逻辑漂移）。
        applyTerminalRecordToRenderer(record)
      } else if (result.ok && result.state === 'cancelled') {
        // record 缺失：不伪造 record；仅以回执事实覆盖 UI 终态。
        try {
          subagentStateRegistry.driveTo(id, 'cancelled', {
            evidence: {
              kind: 'action_receipt',
              id: `cluster-terminate:${id}:${Date.now()}`,
              source: 'main_process_action',
              at: Date.now()
            }
          })
        } catch {
          /* already terminal or illegal edge: the confirmed result still wins over stale block status */
        }
        const endedAt = new Date().toISOString()
        const { missing } = await applyTerminalToParentBlocks(id, null, 'cancelled')
        traceMissingTerminalBlocks(missing, id, null)
        const detail = terminalEventDetail(id, 'cancelled', null, endedAt)
        enqueueTerminalEvent('eureka:cluster-terminal', detail)
        enqueueTerminalEvent('eureka:session-terminal', detail)
      }
      return result
    },
    [actorSessionId]
  )

  return useMemo(() => ({ terminateNode }), [terminateNode])
}
