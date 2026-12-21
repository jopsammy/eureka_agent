/**
 * F20 C2-3（2026-10-08，Task 7）：子会话终态帧消费与收口处理器。
 *
 * 变更文档：.trae/documents/20261008_模块0_F20C2终态帧发射与收帧.md（issue_id 模块0-20261008-02）
 * 依据：协同 MD `.trae/documents/20261007_模块0_F20F19_终止语义与集群事件架构协同.md`
 *   §4.2 C2-3（修订版逐文件清单）/ §3.4.1（消费挂点：onChunk 特判、状态类帧不进消息流）/
 *   §9.3-1 + §10.1-1（**写者分权表**：确证级终态写入者可覆 WRITING/UNKNOWN/legacy，
 *   禁 DONE/FAILED——与 restore/直播帧 R2 守卫分权）/ §10.2-5（封装层形态钉死）。
 *
 * 帧链路：主进程 `emitChildTerminalFrame` → sessionStreamBus.publish → sessionStreamIpc 转发
 *   → `AgentSessionMessages.tsx` onChunk 特判分支（位序：会话过滤后、mayConsumeChunk 前）
 *   → 本模块 `handleSubagentTerminal`（状态类帧直处理，不依赖流生命周期、不进消息流物化）。
 *
 * 收口链（唯一口径）：
 *   1. 按 childSessionId 扫 SUBAGENT 块（同身份全量迭代——R2 先例）；
 *   2. 写内存态 `updateOneBlock`（**禁降级**：已 DONE/FAILED 跳过；其余可覆）；
 *   3. 字段级落库 `persistDelegationBlockFields`（只写本站点自有字段，绝不整块回写）；
 *   4. 状态机 `subagentStateRegistry.settleFromEvidence`（终态不可逆/同态幂等；unknown 可覆）；
 *   5. 清 stop intent（半终止态随之撤场）。
 *
 * fail-closed（域外拒绝，零写入）：帧载荷校验不过 ⇒ 不写块、不结算、不清 intent；
 *   terminal/reason 严格取契约既有枚举；failed 必附 reason（契约 failureKinds 纪律）。
 *
 * 与 C1-2 兜底的关系：`delegationAbort.ts` + Inputbar `.then` 保留（幂等兜底）；
 *   **帧为权威路径**（C2-4 登记）——帧先达即收口，兜底重复写同值无副作用。
 */

import { loggerService } from '@logger'
import { flushSync as reactDomFlushSync } from 'react-dom'
import { f02Mark, f02SetTerm } from './f02Probe'
import { enqueueTerminalEvent, flushTerminalEvents } from './terminalEventQueue'
import {
  currentRunIdOf,
  isStaleUnidentifiedFrameForChild
} from './terminalFacts'
// P5 叶 H：store-before-VM —— 事件入口先把已确认终态事实写入 per-node store，
// 随后 registry/VM 变化被 canvas memo 判为「已收敛」（canvas Δ0；目标节点由 per-id 订阅 +1）。
import { applyStoreFirstTerminalFacts } from '../../../../../../modules/模块12_集群树可视化/src/view/nodeFactsStore'
import { subagentStateRegistry, type FailureKind } from '@renderer/services/subagent/subagentState'
import { clearSubagentStopIntent } from '@renderer/store/subagentStopIntent'
import { updateOneBlock } from '@renderer/store/messageBlock'
import {
  MessageBlockStatus,
  MessageBlockType,
  type MessageBlock,
  type SubagentMessageBlock
} from '@renderer/types/newMessage'

const logger = loggerService.withContext('SubagentTerminal')

// ============ 帧型镜像（消费者侧字面表；与主进程生产者侧钉同一表——F19 V3.1 双镜像先例）============
// 漂移守卫：主进程套件 PIN-1 与渲染层套件 PIN-R1 各自钉同一期望数组（任一侧漂移即红）。

export const SUBAGENT_TERMINAL_FRAME_TYPE = 'subagent-terminal' as const
export const SUBAGENT_TERMINAL_VALUES = ['failed', 'succeeded', 'cancelled'] as const
export const SUBAGENT_TERMINAL_REASONS = ['error', 'human_aborted', 'timeout'] as const

export type SubagentTerminalValue = (typeof SUBAGENT_TERMINAL_VALUES)[number]
export type SubagentTerminalReason = (typeof SUBAGENT_TERMINAL_REASONS)[number]

/**
 * 终止记录观察投影（与主进程 `TerminalFrameProjection` 同构镜像）。
 * N13：帧在**目标确认时刻**（先于全量级联 IPC 返回）即携带 record.confirmedAt，
 * 供渲染层立即收敛集群树投影（不再等待第二发 `eureka:cluster-terminal`）。
 */
export interface SubagentTerminalFrameProjection {
  frameId?: string
  targetSessionId?: string
  parentSessionId?: string
  actor?: string
  state?: string
  cause?: string
  confirmedAt?: string
}

/** 终止终态帧载荷（与主进程 `SubagentTerminalRawValue` 同构镜像）。 */
export interface SubagentTerminalRawValue {
  type: typeof SUBAGENT_TERMINAL_FRAME_TYPE
  childSessionId: string
  childKernelSessionId?: string
  parentSessionId?: string
  terminal: SubagentTerminalValue
  reason?: SubagentTerminalReason
  cause: 'stop-confirmed' | 'cascade-complete' | 'natural-settle'
  atMs: number
  decision?: string
  /** M13 V-M9：record 观察投影（可选；仅终止 record 路径携带，add-only）。 */
  terminalProjection?: SubagentTerminalFrameProjection
  scope?: 'node' | 'subtree' | 'set'
  reasonText?: string
  partial?: { ref?: string; summary?: string }
  /**
   * GAP-4（2026-12-15，跨层契约 additive）：主进程可选携带 runId（与 resumed run 一致）；
   * 有值且 ≠ currentRunIdOf(child) ⇒ 旧 run 帧丢弃；缺省时在 resumed 新 run grace 窗内丢弃。
   */
  runId?: string
}

/**
 * N13：把终态帧的 record 投影桥接为宿主终止事实事件。
 *
 * 帧为**目标确认即达**的权威信号（`terminalProjection.confirmedAt` = record.confirmedAt），
 * 而 `terminateNode` 派发的 `eureka:cluster-terminal` 要等整个级联 IPC 返回后才发。
 * 这里在帧到达时（同 tick）先发同一事件，使 `useClusterTerminalFacts` / 集群树投影
 * 立即收敛；后续 IPC 事件同 run 同 endedAt ⇒ `rememberTerminalFact` 幂等，不产生重复。
 *
 * 只桥接 `cancelled` / `failed`（terminalFacts 值域）；`confirmedAt` 非法或缺 projection
 * ⇒ 不桥接（fail-closed，不伪造时刻）。
 */
const bridgeTerminalFrameFact = (
  childSessionId: string,
  terminal: SubagentTerminalValue,
  projection: SubagentTerminalFrameProjection | undefined,
  mode: TerminalFrameBlockMode
): void => {
  if (terminal !== 'cancelled' && terminal !== 'failed') return
  if (!projection || typeof projection.confirmedAt !== 'string') return
  if (!Number.isFinite(Date.parse(projection.confirmedAt))) return
  if (typeof window === 'undefined' || typeof CustomEvent !== 'function') return
  // R17-NOTIFY：同批终态事件合并到一次派发/一次 React commit（事实已在调用点同步收敛）。
  enqueueTerminalEvent('eureka:cluster-terminal', {
    id: childSessionId,
    state: terminal,
    endedAt: projection.confirmedAt,
    frameId: typeof projection.frameId === 'string' ? projection.frameId : null,
    actor: typeof projection.actor === 'string' ? projection.actor : null
  })
  // P5 B_render（第 3 轮）：帧路径只针对**一个** childSessionId（单目标，与 root record 的单目标
  // flush 同口径）。deferred / after-facts 臂下同步 flush，使事实投影不再排队在本帧的聊天渲染之后；
  // inline 臂保持旧行为（只 enqueue，逐字回滚）。block-first 臂同样只 enqueue——其事实事件由
  // `writeTerminalFrameBlock` 在块**同步 commit 之后**立即 flush（先块后事件，消除 race）。
  // P5 叶 E：defer-block 臂同样只 enqueue（**不提前 flush**）——事件由合帧队列在宏任务内派发，
  // 与延后的聊天块一并不进 flip 关键路径。
  if (mode === 'after-facts' || mode === 'deferred') flushTerminalEvents()
}

/**
 * 禁降级保护集（写者分权表 literal）：确证级写入者可覆 **WRITING/UNKNOWN/legacy**，
 * 禁 DONE/FAILED/CANCELLED——保护集为已确证终态；调用方（如集群 record 路径）先收敛的
 * CANCELLED 不得被晚到 failed 帧降级（R9 P0，2026-10-27）。
 * legacy success/error 为 R2 语汇的「污染态」，确证级真终态可修复之（权威路径不弱于 restore 写入者）。
 */
export const SUBAGENT_TERMINAL_PROTECTED_STATUSES: ReadonlySet<MessageBlockStatus> = new Set([
  MessageBlockStatus.DONE,
  MessageBlockStatus.FAILED,
  // R9 P0：取消已是独立终态（与 DONE/FAILED 同级），failed 帧不得覆写。
  MessageBlockStatus.CANCELLED
])

// ============ 载荷校验（fail-closed）============

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null

const includesString = (table: readonly string[], value: unknown): value is string =>
  typeof value === 'string' && table.includes(value)

/**
 * 帧载荷校验（消费端 fail-closed 第一道）：
 * - `type` = 帧型；`childSessionId` 非空串；`terminal` ∈ 值域；`atMs` 有限数；
 * - `reason` 仅 terminal='failed' 时合法且必附（契约「仅 state=failed 时附，必填」）；
 *   terminal≠'failed' 携带 reason ⇒ 拒绝。
 * 任一不过 ⇒ false（调用方零行为，不写块）。
 */
export function isSubagentTerminalRawValue(raw: unknown): raw is SubagentTerminalRawValue {
  if (!isRecord(raw)) return false
  if (raw.type !== SUBAGENT_TERMINAL_FRAME_TYPE) return false
  if (typeof raw.childSessionId !== 'string' || raw.childSessionId.trim() === '') return false
  if (!includesString(SUBAGENT_TERMINAL_VALUES, raw.terminal)) return false
  if (typeof raw.atMs !== 'number' || !Number.isFinite(raw.atMs)) return false
  if (raw.terminal === 'failed') {
    if (!includesString(SUBAGENT_TERMINAL_REASONS, raw.reason)) return false
  } else if (raw.reason !== undefined) {
    return false
  }
  // GAP-4：optional runId 若出现必须为 string（类型漂移 fail-closed 拒绝）。
  if (raw.runId !== undefined && typeof raw.runId !== 'string') return false
  return true
}

/**
 * 终态 → 块状态（R9 P0，2026-10-27：统一取消词汇表）：
 * succeeded ⇒ DONE；cancelled ⇒ CANCELLED；failed ⇒ FAILED。三面同 token。
 */
const terminalBlockStatus = (terminal: SubagentTerminalValue): MessageBlockStatus => {
  if (terminal === 'succeeded') return MessageBlockStatus.DONE
  if (terminal === 'cancelled') return MessageBlockStatus.CANCELLED
  return MessageBlockStatus.FAILED
}

/** 逐块 changes 构造（终态 + 可选 failureReason/decision；纯函数，批量/串行两路径共用）。 */
function buildTerminalChanges(
  terminal: SubagentTerminalValue,
  reason: SubagentTerminalReason | undefined,
  decision: string | undefined
): Partial<SubagentMessageBlock> {
  const changes: Partial<SubagentMessageBlock> = { status: terminalBlockStatus(terminal) }
  // failureReason 块字段值域 = {error, human_aborted}（types/newMessage）——timeout 仅落状态
  if (terminal === 'failed' && (reason === 'error' || reason === 'human_aborted')) {
    changes.failureReason = reason
  }
  if (decision !== undefined) {
    changes.decision = decision
  }
  return changes
}

/**
 * 受理串行回退开关（W3-phase2，2026-10-09；默认关 = 批量去串行路径）：
 * `EUREKA_TERMINAL_FRAME_SERIAL=on`（或全局 `__f20_term_serial=true` / `__f20_term_batch=false`）
 * ⇒ **旧逐块串行**（消融 / 运行时回退用）。**每帧求值**（非模块级）⇒ page 内可即时 A/B、无需 reload。
 */
export function isTerminalFrameSerial(): boolean {
  const g = globalThis as unknown as Record<string, unknown>
  if (g.__f20_term_serial === true) return true
  if (g.__f20_term_batch === false) return true
  if (g.EUREKA_TERMINAL_FRAME_SERIAL === 'on') return true
  try {
    const proc = (globalThis as { process?: { env?: Record<string, string | undefined> } }).process
    if (proc?.env?.EUREKA_TERMINAL_FRAME_SERIAL === 'on') return true
  } catch {
    // renderer 无 node process ⇒ 保持批量路径
  }
  return false
}

// R8（F02 R8）：flushSync 门控（默认 OFF）落在零依赖模块，便于快速单测。
export { isTerminalFlushSyncEnabled, isTerminalFactsFlushSyncEnabled } from './terminalFlushSync'
export { f02Mark } from './f02Probe'

// ============ 收口处理器 ============

/** 最小依赖面（测试可注入；生产由 AgentSessionMessages 传 dispatch + store.getState）。 */
export interface SubagentTerminalDeps {
  dispatch: (action: unknown) => unknown
  getState: () => { messageBlocks: { entities: Record<string, MessageBlock | undefined> } }
  /**
   * P1-b（F02 R8）：可选同步提交通道（react-dom `flushSync`）。
   * 缺省或抛错 ⇒ 回退普通 dispatch（向后兼容）。
   */
  flushSync?: (fn: () => void) => void
}

export interface SubagentTerminalHandleResult {
  /** 载荷校验通过（fail-closed 拒绝时为 false，且零写入） */
  accepted: boolean
  matched: number
  written: number
  skipped: number
}

/**
 * P1-b（F02 R8）：逐块 dispatch 的立即提交。
 *
 * 提供 `deps.flushSync` 时在同步刷新内落 store（终态不再排队到批次末尾的 React commit）；
 * 未提供 ⇒ 普通 dispatch（旧调用方零变化）。flushSync 抛错且回调尚未执行 ⇒ 回退普通
 * dispatch；回调已执行（即 dispatch 自身抛错）则原样抛出，保持既有错误传播语义。
 */
function commitDispatch(deps: SubagentTerminalDeps, action: unknown): void {
  const flush = deps.flushSync
  if (typeof flush !== 'function') {
    deps.dispatch(action)
    return
  }
  let ran = false
  try {
    flush(() => {
      ran = true
      deps.dispatch(action)
    })
  } catch (error) {
    if (ran) throw error
    deps.dispatch(action)
  }
}

/**
 * P5 B_render（第 4 轮）`'block-first'`：块的**同步提交**。
 *
 * 优先用调用方注入的 `deps.flushSync`（生产可 A/B 控制）；未注入时回退到 react-dom 的
 * `flushSync`（renderer 里 React 已单实例，静态导入成本可忽略）。调用包 try/catch：
 * `flushSync` 尚未执行回调即抛错 ⇒ 普通 dispatch（零丢失）；回调已执行（dispatch 自身
 * 抛错）⇒ 原样抛出，保持既有错误传播语义。
 */
function commitBlockFirst(deps: SubagentTerminalDeps, action: unknown): void {
  if (typeof deps.flushSync === 'function') {
    commitDispatch(deps, action)
    return
  }
  const flush = typeof reactDomFlushSync === 'function' ? reactDomFlushSync : null
  if (!flush) {
    deps.dispatch(action)
    return
  }
  let ran = false
  try {
    flush(() => {
      ran = true
      deps.dispatch(action)
    })
  } catch (error) {
    if (ran) throw error
    deps.dispatch(action)
  }
}

// ============ P5 B_render（第 3 轮）：块提交时机门控（与父块投影同一运行期模式）============
// 背景（postpaint-20261121T231056）：同一次终止被提交两次——帧路径的块 dispatch 立刻触发聊天
// 重渲染，把随后由事件驱动的 facts 提交压在后面（`evt` +259~324ms）。本模块把**帧路径的块写入**
// 延后一个宏任务（deferred 臂），并让事实事件在帧到达时同步 flush（bridge），使 facts 先行。

const TERMINAL_FRAME_BLOCK_MODE_FLAG = '__eureka_terminal_frame_block_mode'
type TerminalFrameBlockMode = 'inline' | 'after-facts' | 'deferred' | 'block-first' | 'defer-block'

/**
 * 读取帧路径运行期模式（**独立开关**，与 record 路径 `__eureka_terminal_block_mode` 分离）：
 * - `'inline'`（**默认**，逐字旧行为）：块 dispatch 在事件前，bridge 只 enqueue 不 flush；
 * - `'after-facts'`：事件先同步 flush、块仍 inline；
 * - `'deferred'`：事件先 flush、块提交延后一个宏任务；
 * - `'block-first'`：块先**同步 commit**（`deps.flushSync` 优先，否则 react-dom `flushSync`），
 *   随后立即 flush 终态事实事件 ⇒ 消除「块渲染与终态事件同一提交」的慢峰 race；
 * - `'defer-block'`（P5 叶 E，n=23）：**块延后一个宏任务、事件不提前 flush**（只 enqueue）⇒
 *   registry 渲染先提交（flip 小），事件与聊天块随后，二者都不进 flip 关键路径。
 *
 * 默认回退（2026-11-22 P5 afterfix n=21）：`after-facts` 的 B_render p50 = 437ms，
 * 劣于 `inline` 的 242.9ms（更优基线）⇒ 默认回退 `'inline'`（逐字旧行为）。
 * 历史：`deferred` 把 registry 帧提交 + facts 并成一次大提交，B_render 变差 ⇒ 不用。
 * `__eureka_terminal_frame_block_mode` 保留为回滚/复验开关。
 */
function readTerminalFrameBlockMode(): TerminalFrameBlockMode {
  try {
    const value = (globalThis as Record<string, unknown>)[TERMINAL_FRAME_BLOCK_MODE_FLAG]
    if (
      value === 'inline' ||
      value === 'after-facts' ||
      value === 'deferred' ||
      value === 'block-first' ||
      value === 'defer-block'
    ) {
      return value
    }
    return 'inline'
  } catch {
    return 'inline'
  }
}

/** 帧块模式是否被显式设置（显式设置 = 运行期 A/B 开关，store-first 不覆盖它）。 */
function isTerminalFrameBlockModeExplicit(): boolean {
  try {
    const value = (globalThis as Record<string, unknown>)[TERMINAL_FRAME_BLOCK_MODE_FLAG]
    return (
      value === 'inline' ||
      value === 'after-facts' ||
      value === 'deferred' ||
      value === 'block-first' ||
      value === 'defer-block'
    )
  } catch {
    return false
  }
}

/**
 * 帧块延后提交队列——模块级单队列 + 单 timer，有界、不 await、不抛（不阻塞 onChunk 链）。
 * 异常洪泛时先 drain 再入队（不无界增长）。
 */
const MAX_DEFERRED_FRAME_BLOCKS = 256
const deferredFrameBlockJobs: Array<() => void> = []
let deferredFrameBlockTimer: ReturnType<typeof setTimeout> | null = null

/**
 * 已入队但尚未执行的块终态（禁降级判定的第二参照）：延后提交期间内存块仍是旧状态，
 * 若后续帧只看 `block.status` 会重复/降级写入 ⇒ 以「已排队的终态」按保护集同口径判定。
 */
const pendingFrameBlockStatuses = new Map<string, MessageBlockStatus>()

function drainDeferredFrameBlocks(): void {
  if (deferredFrameBlockTimer !== null) {
    const timer = deferredFrameBlockTimer
    deferredFrameBlockTimer = null
    clearTimeout(timer)
  }
  if (deferredFrameBlockJobs.length === 0) return
  const jobs = deferredFrameBlockJobs.splice(0, deferredFrameBlockJobs.length)
  for (const job of jobs) {
    try {
      job()
    } catch {
      /* 块提交 best-effort：延后任务不抛、不外溢到 IPC / 事实链。 */
    }
  }
}

function scheduleDeferredFrameBlock(blockId: string, status: MessageBlockStatus, job: () => void): void {
  if (deferredFrameBlockJobs.length >= MAX_DEFERRED_FRAME_BLOCKS) drainDeferredFrameBlocks()
  pendingFrameBlockStatuses.set(blockId, status)
  deferredFrameBlockJobs.push(() => {
    try {
      job()
    } finally {
      pendingFrameBlockStatuses.delete(blockId)
    }
  })
  if (deferredFrameBlockTimer !== null) return
  deferredFrameBlockTimer = setTimeout(() => {
    deferredFrameBlockTimer = null
    drainDeferredFrameBlocks()
  }, 0)
}

/** 测试钩子：立即执行已排队的延后块提交。 */
export function __flushDeferredTerminalFrameBlocksForTests(): void {
  drainDeferredFrameBlocks()
}

/** 测试钩子：清空延后队列 + 待定终态 + 作废 timer（防跨用例泄漏）。 */
export function __resetTerminalFrameBlockDeferForTests(): void {
  deferredFrameBlockJobs.length = 0
  pendingFrameBlockStatuses.clear()
  if (deferredFrameBlockTimer !== null) {
    clearTimeout(deferredFrameBlockTimer)
    deferredFrameBlockTimer = null
  }
}

/**
 * 块写入（唯一的提交时机门控点）：
 * - `deferred` ⇒ 排入延后队列（执行时机后移一个宏任务，语义位置不变）；
 * - `defer-block` ⇒ 排入同一延后队列（块后移一个宏任务），但**不**在 commit 后 flush 事件
 *   ——事件保持 enqueue，由合帧队列独立派发；
 * - `block-first` ⇒ 先**同步 commit**（`deps.flushSync` 优先，否则 react-dom `flushSync`），
 *   随后立即 `onBlockFirstCommit?.()`——由调用方以**同一帧一次**的局部 boolean 保护，保证
 *   「块渲染落地 → 再派发终态事实」的顺序；
 * - `inline` / `after-facts` ⇒ 立即提交（逐字旧行为 / 事件已先行 flush）。
 */
function writeTerminalFrameBlock(
  deps: SubagentTerminalDeps,
  blockId: string,
  status: MessageBlockStatus,
  action: unknown,
  mode: TerminalFrameBlockMode,
  onBlockFirstCommit?: () => void
): void {
  if (mode === 'deferred' || mode === 'defer-block') {
    scheduleDeferredFrameBlock(blockId, status, () => commitDispatch(deps, action))
    return
  }
  if (mode === 'block-first') {
    commitBlockFirst(deps, action)
    onBlockFirstCommit?.()
    return
  }
  commitDispatch(deps, action)
}

/**
 * 禁降级判定（含延后提交参照）：已确证终态或**已排队**的确证终态都不得被覆盖
 * （与 inline 臂「第二帧看到块已终态 ⇒ 跳过」同语义）。
 */
function isFrameBlockProtected(block: SubagentMessageBlock, mode: TerminalFrameBlockMode): boolean {
  if (SUBAGENT_TERMINAL_PROTECTED_STATUSES.has(block.status)) return true
  if (mode !== 'deferred' && mode !== 'defer-block') return false
  const pending = pendingFrameBlockStatuses.get(block.id)
  return pending !== undefined && SUBAGENT_TERMINAL_PROTECTED_STATUSES.has(pending)
}

export async function handleSubagentTerminal(
  raw: unknown,
  deps: SubagentTerminalDeps
): Promise<SubagentTerminalHandleResult> {
  const result: SubagentTerminalHandleResult = { accepted: false, matched: 0, written: 0, skipped: 0 }
  if (!isSubagentTerminalRawValue(raw)) {
    logger.warn('F20 terminal frame rejected (payload out of domain — fail-closed, no write)', {
      rawType: isRecord(raw) ? raw.type : typeof raw,
      terminal: isRecord(raw) ? raw.terminal : undefined,
      reason: isRecord(raw) ? raw.reason : undefined
    })
    return result
  }
  result.accepted = true
  const { childSessionId, terminal, reason, decision } = raw

  // matched 扫描为纯读（无副作用）：提前到 store-first / run 门之前（stale 早退也回填 matched）。
  const entities = deps.getState().messageBlocks.entities
  const matched = Object.values(entities).filter(
    (block): block is SubagentMessageBlock =>
      !!block && block.type === MessageBlockType.SUBAGENT && block.childSessionId === childSessionId
  )
  result.matched = matched.length

  // GAP-4（2026-12-15）run 身份门 —— 必须在 store-first / 块写入 / registry settle / fact bridge 之前：
  //  - 帧带 runId：currentRunIdOf(child) 存在且 ≠ 帧 runId ⇒ 旧 run 乱序帧，丢弃；
  //  - 帧无 runId：resumed 新 run 有界 grace 窗内 ⇒ 视为可能的旧在途帧，丢弃（窗过后照常）。
  const frameRunId = typeof raw.runId === 'string' && raw.runId.trim() !== '' ? raw.runId : null
  const activeRunId = currentRunIdOf(childSessionId)
  const staleByRunId = frameRunId !== null && activeRunId !== null && activeRunId !== frameRunId
  const staleUnidentified = frameRunId === null && isStaleUnidentifiedFrameForChild(childSessionId)
  if (staleByRunId || staleUnidentified) {
    result.written = 0
    result.skipped = matched.length
    logger.info('subagent-terminal frame ignored (stale run gate)', {
      childSessionId,
      terminal,
      frameRunId,
      activeRunId,
      gate: staleByRunId ? 'run_id_mismatch' : 'resumed_grace_unidentified',
      matched: matched.length
    })
    return result
  }

  // P5 叶 H：**store-before-VM**（`__eureka_p5_store_first` 默认 ON）：
  // 事件入口先把已确认终态事实写入 per-node store（早于 bridge / registry settle / 块写入），
  // 使 store 成为 flip 依据；随后 VM 变化被 `canvasVmEqual` 判为「已收敛」⇒ canvas Δ0。
  // 仅 cancelled / failed + 合法 confirmedAt 才写（不伪造确认）；succeeded 走既有非 facts 通路。
  // store-first 生效且模式未被显式设置时，帧块强制 `defer-block` 语义（块 setTimeout(0)、事件只
  // enqueue 不提前 flush）——避免聊天块抢在 store flip 前提交。
  // F702 面-E F2（add-only）：SSE 终态帧→facts-store 快路径真实首更新点计时（renderer 本地 clock）。
  const __f2t0 =
    typeof performance !== 'undefined' && typeof performance.now === 'function' ? performance.now() : Date.now()
  const storeFirstWrote = applyStoreFirstTerminalFacts([
    {
      id: childSessionId,
      terminalState: terminal,
      terminalId: raw.terminalProjection?.frameId,
      confirmedAt: raw.terminalProjection?.confirmedAt
    }
  ])
  // F702 面-E F2（add-only）：store-update 快路径打点（不改语义；sse-fast = 真实首更新）。
  try {
    const __nw =
      typeof performance !== 'undefined' && typeof performance.now === 'function' ? performance.now() : Date.now()
    const __org =
      typeof performance !== 'undefined' && typeof performance.timeOrigin === 'number' ? performance.timeOrigin : 0
    const __w = (globalThis as unknown as { window?: { __eurekaTiming?: Array<Record<string, unknown>> } }).window
    if (__w) {
      if (!__w.__eurekaTiming) __w.__eurekaTiming = []
      __w.__eurekaTiming.push({
        hop: 'store-update',
        targetId: childSessionId,
        frameId: raw.terminalProjection?.frameId,
        mode: 'sse-fast',
        wrote: storeFirstWrote,
        ms: __nw - __f2t0,
        epochMs: __org ? __org + __nw : 0
      })
      if (__w.__eurekaTiming.length > 512) __w.__eurekaTiming.splice(0, __w.__eurekaTiming.length - 512)
    }
  } catch {
    /* observation only */
  }
  // 每帧求值（page 内可即时 A/B，无需 reload）；缺省 / 未知 = inline（见 readTerminalFrameBlockMode）。
  const mode: TerminalFrameBlockMode =
    storeFirstWrote && !isTerminalFrameBlockModeExplicit() ? 'defer-block' : readTerminalFrameBlockMode()
  f02Mark('handle', childSessionId)
  f02SetTerm(childSessionId)

  // persistDelegationBlockFields 为**按需动态导入**：避免本模块静态拖入 `@renderer/databases`
  // （Dexie 全图 → `@renderer/types` 桶）——AgentSessionMessages 的模块图保持轻量，不污染
  // 既有组件测试的 mock 面（§4.8 链接期纪律）；帧低频，导入缓存后零额外成本。
  // F2（R15.5d）：先发起导入（不 await），批量路径的同步收敛段不再被 import 等待切开。
  const persistModulePromise: Promise<typeof import('@renderer/services/delegationAbort') | null> =
    matched.length > 0
      ? import('@renderer/services/delegationAbort').catch((error) => {
          logger.warn('F20 terminal frame persist module unavailable (memory state kept)', { error })
          return null
        })
      : Promise.resolve(null)

  const serial = isTerminalFrameSerial()

  // `block-first`：同一帧只 flush 一次终态事实（首个块同步 commit 之后立即派发；N 块不重复 flush）。
  let frameFactsFlushed = false
  const flushFrameFactsAfterBlock = (): void => {
    if (frameFactsFlushed) return
    frameFactsFlushed = true
    flushTerminalEvents()
  }

  if (serial) {
    // ===== 旧串行路径：逐字保留（bridge 先发；await import；逐块 await persist；settle/clear 在 persist 之后）=====
    // N13：终态帧到达即桥接到宿主终止事实（record→UI 由「目标确认」驱动，不等全量 IPC）。
    bridgeTerminalFrameFact(childSessionId, terminal, raw.terminalProjection, mode)
    f02Mark('bridge', childSessionId)
    const persistFields = (await persistModulePromise)?.persistDelegationBlockFields ?? null
    for (const block of matched) {
      // 禁降级（写者分权表）：确证级终态写入者禁覆 DONE/FAILED（原始 token 保护集 + 已排队终态）
      if (isFrameBlockProtected(block, mode)) {
        result.skipped += 1
        continue
      }
      const changes = buildTerminalChanges(terminal, reason, decision)
      const action = updateOneBlock({ id: block.id, changes })
      // 批量 dispatch 先行：全部块在同一同步 tick 落 store（合并进同一 React commit）——仍走
      // `updateOneBlock`（同一 store action），未绕过订阅（P1-b：提供 deps.flushSync 时经其立即提交）。
      // P5 B_render：deferred 臂下本提交排入延后队列（执行时机后移一个宏任务）；**语义位置不变**
      // ——它仍是本块写入点，`persistFields` 紧随其后发起（persist 只写本次 changes/块快照，不读
      // store 内存态，故与提交时机无顺序耦合）。
      writeTerminalFrameBlock(deps, block.id, terminalBlockStatus(terminal), action, mode, flushFrameFactsAfterBlock)
      result.written += 1
      if (persistFields) {
        try {
          // 字段级写入：只写本站点本次拥有的字段，绝不整块回写
          await persistFields(block.id, changes, block)
        } catch (error) {
          logger.warn('F20 terminal frame block persist failed (memory state kept)', { blockId: block.id, error })
        }
      }
    }

    try {
      // 状态机结算（终态不可逆/同态幂等；unknown 可覆——契约 unknown→终态合法路径）
      subagentStateRegistry.settleFromEvidence(
        childSessionId,
        terminal,
        terminal === 'failed' ? (reason as FailureKind) : undefined,
        undefined,
        { allowTerminalNoop: true }
      )
      f02Mark('settle', childSessionId)
    } catch (error) {
      // 非法转移 fail-loud 已由状态机自身抛出（异常不得炸 onChunk 链；记 warn 不静默）
      logger.warn('F20 terminal frame registry settle failed', {
        childSessionId,
        terminal,
        error: error instanceof Error ? error.message : String(error)
      })
    }

    // 清 stop intent（半终止态撤场；幂等）——串行路径下排队于全部 persist 之后
    clearSubagentStopIntent(childSessionId)

    logger.info('F20 terminal frame consumed', {
      childSessionId,
      terminal,
      reason,
      matched: result.matched,
      written: result.written,
      skipped: result.skipped
    })
    return result
  }

  // ===== 批量路径：单次同步收敛段（bridge → 块 dispatch → settle → clear，无 await）=====
  const written: Array<{ block: SubagentMessageBlock; changes: Partial<SubagentMessageBlock> }> = []
  const converge = (): void => {
    // N13：终态帧到达即桥接到宿主终止事实（record→UI 由「目标确认」驱动，不等全量 IPC）。
    bridgeTerminalFrameFact(childSessionId, terminal, raw.terminalProjection, mode)
    f02Mark('bridge', childSessionId)
    for (const block of matched) {
      // 禁降级（写者分权表）：确证级终态写入者禁覆 DONE/FAILED（原始 token 保护集 + 已排队终态）
      if (isFrameBlockProtected(block, mode)) {
        result.skipped += 1
        continue
      }
      const changes = buildTerminalChanges(terminal, reason, decision)
      // 批量 dispatch 先行：全部块在同一同步 tick 落 store（合并进同一 React commit）——仍走
      // `updateOneBlock`（同一 store action），未绕过订阅（P1-b：提供 deps.flushSync 时经其立即提交）。
      // P5 B_render：deferred 臂下本提交排入延后队列（执行时机后移一个宏任务）；settle / clear 仍在
      // 本同步段内完成（registry / stop-intent 不读 messageBlocks，与块提交时机无顺序耦合）。
      writeTerminalFrameBlock(
        deps,
        block.id,
        terminalBlockStatus(terminal),
        updateOneBlock({ id: block.id, changes }),
        mode,
        flushFrameFactsAfterBlock
      )
      written.push({ block, changes })
      result.written += 1
    }
    try {
      // 状态机结算（终态不可逆/同态幂等；unknown 可覆——契约 unknown→终态合法路径）
      subagentStateRegistry.settleFromEvidence(
        childSessionId,
        terminal,
        terminal === 'failed' ? (reason as FailureKind) : undefined,
        undefined,
        { allowTerminalNoop: true }
      )
      f02Mark('settle', childSessionId)
    } catch (error) {
      // 非法转移 fail-loud 已由状态机自身抛出（异常不得炸 onChunk 链；记 warn 不静默）
      logger.warn('F20 terminal frame registry settle failed', {
        childSessionId,
        terminal,
        error: error instanceof Error ? error.message : String(error)
      })
    }
    // 清 stop intent（半终止态撤场；幂等）——与 dispatch 同 tick，组收敛不再排队于 persist 之后
    clearSubagentStopIntent(childSessionId)
  }
  converge()

  // ===== 异步持久化段：只写实际写入（非 protected）的块；changes 与 dispatch 同一份 =====
  const persistFields = (await persistModulePromise)?.persistDelegationBlockFields ?? null
  if (persistFields) {
    await Promise.all(
      written.map(({ block, changes }) =>
        persistFields(block.id, changes, block).catch((error) => {
          logger.warn('F20 terminal frame block persist failed (memory state kept)', { blockId: block.id, error })
        })
      )
    )
  }

  logger.info('F20 terminal frame consumed', {
    childSessionId,
    terminal,
    reason,
    matched: result.matched,
    written: result.written,
    skipped: result.skipped
  })
  return result
}
