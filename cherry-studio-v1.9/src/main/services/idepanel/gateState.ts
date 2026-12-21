/**
 * E17 状态门控权威求值（S4.5 T14 · Batch 2，设计书 v2 E17——v2 中枢机制）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C2人机协同交互面落地.md §2.4/§3.3。
 *
 * 语义（E17.1 人类 R3 一刀切裁决）：
 * - 锁谓词主进程权威求值，renderer 只消费；非终态即锁（运行中、awaiting_human、
 *   阻塞、未收口一律锁——覆盖一切 agent 形态，不分发起方）；
 * - awaiting_human 算运行（人类明确否决宽松门）；
 * - fail-closed：状态源不可达/未知 → 按锁处理（gateSourceUnavailable——编辑是
 *   特权操作，默认拒绝）；源抛异常同样 fail-closed，绝不 fail-open；
 * - 电平触发：锁态从会话状态连续推导，gate-change 只在翻转时推送，丢事件不会
 *   错锁/错开；轮询 10s 兜底（E17.3 验收③）；
 * - 作用域=root（多 root 独立——E17.1 要点④）；外部目录若非任何会话工作区恒可编辑；
 * - 锁≠停用：锁定期间读功能全开。
 *
 * 状态源契约：快照 sessions = 非终态会话清单（终态会话不进快照——LockReason
 * .sessions 的 schema 语义即「root 下全部非终态会话清单」）。'unknown' 状态不
 * 进终态判定（R-02：走 source_unavailable 独立分支，与 fail-closed 同向）。
 *
 * 接线：生产源由 EurekaAgentService 模块底部 setGateStateSource 注入（会话登记
 * 全量 + 主会话活跃 turn + 治理子会话 busy 查询）；未接线时占位源恒 unavailable
 * （fail-closed 安全方向缺省）。idepanel 模块图保持对 EurekaAgentService 零依赖
 * （测试隔离——T13 §5.1 环境怪癖纪律）。
 *
 * RC-3 止血修复（F7 支线 G-3b，2026-09-11；变更文档
 * .trae/documents/20260911_模块0_RC3门控止血修复.md）：
 * 根因 = 对全部历史治理子会话（52 条只增不减）逐条串行 HTTP 反查，桥死形态
 * 单次求值 52×2.05s ≈ 106s 串行空等。修复四件套（定稿 v1 §2.4）：终态单调性
 * 永久备忘 + Promise.all 并发 + 单条 1s 超时 + TTL 5s 折叠；谓词一字不改
 * （E17.1 fail-closed 保持）。poison 三腿消灭（定稿 v2 §2.4 / 增强B §B3.1
 * 门控备忘行——全 FMEA 唯一 fail-open 方向失效）：①反向断言（活跃会话被备忘
 * 拦截=红，测试承载）②账本对账（collectTerminalMemoPoison）③备忘纯内存
 * 进程重启自愈 + fail-closed 结果不缓存。
 */
import { loggerService } from '@logger'

import { isGovernanceTerminalStatus } from '@ide-panel/governance'
import type { IdePanelGateChangeFrame, IdePanelGateStateResult } from '@ide-panel/governance'

const logger = loggerService.withContext('IdePanelGate')

/** E17.3 验收③：gate-change 推送丢失 → 轮询兜底间隔（10s 收敛）。 */
export const GATE_POLL_INTERVAL_MS = 10_000

/** RC-3 修复：单条治理子会话状态查询超时。
 *
 * F21 R9-2β F7 重标定（2026-10-07，变更档 20261007_模块0_桥过载与实例可用性修复.md）：
 * 1s → 3500ms。标定算式：共享桥（三实例）过载期实测最差代理延迟 2406ms
 * （R9-2α inv §H4：`/api/session/status` 经桥 645~2406ms vs 核直连 58~68ms）×1.46
 * 余量 ⇒ 3500ms。仍 < fetch 侧 GOVERNANCE_HTTP_TIMEOUT_MS=5000（race 保持有效约束面）。
 * 旧 1s 标定按单实例轻载桥（M7 桥死档 ≤1.5s = 1s 截断 + 50% 边际）——共享桥常态延迟
 * 跨 1s ⇒ 间歇性 kernel-busy fail-closed（14:19:51 起 113 次 WARN 实证）。
 * **禁用缓存替代**：busy 腿为特权操作防 fail-open（busy 起止任意时刻，非慢变状态），
 * 重标定是唯一正解（inv P0-3 明确）。 */
export const GATE_QUERY_TIMEOUT_MS = 3_500

/** RC-3 修复：非终态查询结果 TTL（标定：v3 §六 clocks TTL 5s；折叠同窗重复求值，
 * 失效方向 = 短暂多锁，保守——增强B §B3.1 TTL 行「接受（保守方向）」）。
 * fail-closed 结果（不可达/异常/超时）不缓存，每次真查。 */
export const GATE_STATUS_TTL_MS = 5_000

/** F20 批4 刀2②（P1 风暴根治，2026-10-13）：陈旧行判死无活动窗。
 *  标定：主档 §三 P1 实证治理事务行更新节拍为分钟级（收尾阶梯 13~55s / 全表自然收缩
 *  1582→342 于 ~9min 内 / 出生宽限窗 180s = 85s 假 idle 实测 ×2）× ~10-20 余量覆盖
 *  长审查回合 ⇒ 30min。**失效方向显式登记**：超窗后该行退出扫描候选 ⇒ 不再锁其根
 *  工作区（批4 批准的语义收窄，主档 §五 刀2）；复活面 = 根转活跃（activeTurns ∪
 *  kernel busy）或行 updated_at 刷新。行缺/坏 updated_at ⇒ 不判死（无陈旧证据
 *  不虚构，fail-closed 保持查询——生产行实存该列，此缺省兼顾既有测试固定件形态）。 */
export const GATE_STALE_ROW_DEATH_MS = 30 * 60_000

/** F20 批4 刀2③：单轮残余真查并发帽。标定：共享桥 worker 池 = 24（u0_capacity_params.py
 *  单点定义——本常量为门控侧预算声明，可溯源至该单点，不复制桥参数语义）× 1/3 ⇒ 8：
 *  门控为后台轮询面，不得独占共享桥（主档 §三 P1 案证：无界 Promise.all 并发正是
 *  worker 池饱和放大器，437×10053）。单条超时截断（GATE_QUERY_TIMEOUT_MS）不变 ⇒
 *  最坏单轮延迟 = ceil(N/8)×3.5s 有界。 */
export const GATE_CHILD_QUERY_CONCURRENCY = 8

/** 锁谓词输入：非终态会话快照（root 已按 accessible_paths 展开）。 */
export interface GateSessionSnapshot {
  session_id: string
  agent: string
  status: string
  root: string
}

/**
 * 状态源快照：available=false = 状态源不可达/未知（fail-closed——含 'unknown'
 * 治理应答：桥接不可达时无证据证明收口，按锁处理）。
 */
export type GateStateSnapshot =
  | { available: true; sessions: GateSessionSnapshot[] }
  | { available: false; cause?: string }

export type GateStateSource = () => Promise<GateStateSnapshot>

/** E5.4 路径归一单点（Windows 教训在案）：反斜杠→'/' + 去尾斜杠 + 大小写归一。 */
export function normalizeIdePath(path: string): string {
  let p = path.replaceAll('\\', '/')
  while (p.length > 1 && p.endsWith('/')) p = p.slice(0, -1)
  return p.toLowerCase()
}

/** path 是否位于 root 下（含 root 自身）——归一化后前缀判定。 */
function isPathUnderRoot(path: string, root: string): boolean {
  const p = normalizeIdePath(path)
  const r = normalizeIdePath(root)
  if (p === r) return true
  return p.startsWith(`${r}/`)
}

/**
 * E17.1 锁谓词纯函数（真值表全枚举可测；getGateState 的求值核）。
 * 精确 root 匹配（设计书 workspaceRootOf(s) === root）。
 */
export function evaluateRootLock(root: string, snapshot: GateStateSnapshot): IdePanelGateStateResult {
  if (!snapshot.available) {
    return { locked: true, reason: { kind: 'source_unavailable' } }
  }
  const matching = snapshot.sessions.filter((s) => normalizeIdePath(s.root) === normalizeIdePath(root))
  if (matching.length === 0) {
    return { locked: false, reason: null }
  }
  // 任一非终态会话存活即锁（保守）；reason.sessions 全量呈现（E17.4 逐会话聚焦）
  return {
    locked: true,
    reason: {
      kind: 'sessions',
      sessions: matching.map((s) => ({ session_id: s.session_id, agent: s.agent, status: s.status }))
    }
  }
}

/**
 * saveFile 前置的路径级求值：path 落在任何活跃会话工作区内（root 是 path 的
 * 祖先）即锁——写路径不依赖 watch 集合（watch 是 UI 行为，会话工作区登记才是
 * 锁域权威）；path 在一切会话工作区外 → 可编辑（E14 外部阅读不受限）。
 */
export function evaluateLockForPath(path: string, snapshot: GateStateSnapshot): IdePanelGateStateResult {
  if (!snapshot.available) {
    return { locked: true, reason: { kind: 'source_unavailable' } }
  }
  const matching = snapshot.sessions.filter((s) => isPathUnderRoot(path, s.root))
  if (matching.length === 0) {
    return { locked: false, reason: null }
  }
  return {
    locked: true,
    reason: {
      kind: 'sessions',
      sessions: matching.map((s) => ({ session_id: s.session_id, agent: s.agent, status: s.status }))
    }
  }
}

/** 未接线占位源：恒不可达（fail-closed 安全方向缺省）。 */
const unavailableSource: GateStateSource = () => Promise.resolve({ available: false, cause: 'gate-source-not-wired' })

let activeSource: GateStateSource | null = null

/** 生产接线入口（EurekaAgentService 模块底部调用）；测试注入/恢复用。 */
export function setGateStateSource(source: GateStateSource): void {
  activeSource = source
}

/** 恢复默认占位源（测试隔离用）。 */
export function resetGateStateSource(): void {
  activeSource = null
}

function currentSource(): GateStateSource {
  return activeSource ?? unavailableSource
}

async function fetchSnapshot(): Promise<GateStateSnapshot> {
  try {
    return await currentSource()()
  } catch (error) {
    // 源异常 = 状态源不可达 → fail-closed（E17.1：绝不 fail-open）
    logger.warn('gate state source failed, failing closed', {
      error: error instanceof Error ? error.message : String(error)
    })
    return { available: false, cause: 'gate-source-threw' }
  }
}

export interface GateEvaluatorOptions {
  source?: GateStateSource
  /** gate-change 推送回调（生产 = webContents.send；电平翻转时调用）。 */
  emit?: (frame: IdePanelGateChangeFrame) => void
  pollMs?: number
}

/**
 * 门控求值器：root 关注登记 + 权威求值 + 电平推送 + 轮询兜底。
 * 单例 gateEvaluator 挂 idePanelService 生命周期（watchRoots/unwatchRoots 联动）。
 */
export class GateEvaluator {
  private readonly source: GateStateSource | undefined
  private emit: (frame: IdePanelGateChangeFrame) => void
  private readonly pollMs: number
  private readonly tracked = new Set<string>()
  private readonly lastStates = new Map<string, IdePanelGateStateResult>()
  private pollTimer: ReturnType<typeof setInterval> | null = null

  constructor(options: GateEvaluatorOptions = {}) {
    this.source = options.source
    this.emit = options.emit ?? (() => undefined)
    this.pollMs = options.pollMs ?? GATE_POLL_INTERVAL_MS
  }

  /**
   * D-B6-E（2026-09-24）：单例构造期无 options，生产 emit 经 wireIdePanelToEureka
   * 单点后注入（webContents.send 接线——gate-change 电平推送此前生产零接线）。
   * null 恢复 no-op（测试隔离还原用）。
   */
  setEmitter(emit: ((frame: IdePanelGateChangeFrame) => void) | null): void {
    this.emit = emit ?? (() => undefined)
  }

  /** root 关注登记（watchRoots 联动）：登记即求值（首帧 gate-change 主动推送）。 */
  trackRoot(root: string): void {
    this.tracked.add(root)
    void this.evaluateNow(root)
  }

  untrackRoot(root: string): void {
    this.tracked.delete(root)
  }

  untrackAll(): void {
    this.tracked.clear()
    this.lastStates.clear()
  }

  trackedRoots(): string[] {
    return [...this.tracked]
  }

  /** 推送缓存（测试断言面）。 */
  getLastState(root: string): IdePanelGateStateResult | undefined {
    return this.lastStates.get(root)
  }

  private async snapshot(): Promise<GateStateSnapshot> {
    if (this.source) {
      try {
        return await this.source()
      } catch (error) {
        logger.warn('gate state source failed, failing closed', {
          error: error instanceof Error ? error.message : String(error)
        })
        return { available: false, cause: 'gate-source-threw' }
      }
    }
    return fetchSnapshot()
  }

  /**
   * 权威求值（拉新快照）：电平比较——锁态翻转才推送 gate-change（同电平重复
   * 求值零推送；丢推送由轮询兜底收敛）。saveFile 前置与 getGateState 共用。
   */
  async evaluateNow(root: string): Promise<IdePanelGateStateResult> {
    const snapshot = await this.snapshot()
    const result = evaluateRootLock(root, snapshot)
    const prev = this.lastStates.get(root)
    if (!prev || prev.locked !== result.locked) {
      this.emit({ root, locked: result.locked, reason: result.reason })
    }
    this.lastStates.set(root, result)
    return result
  }

  /** saveFile 前置路径级求值（不写推送缓存——写路径非关注面）。 */
  async evaluateForPath(path: string): Promise<IdePanelGateStateResult> {
    const snapshot = await this.snapshot()
    return evaluateLockForPath(path, snapshot)
  }

  /** 轮询兜底（E17.3 验收③）：对全部 tracked root 周期重求值，幂等启动。 */
  startPolling(): void {
    if (this.pollTimer) return
    this.pollTimer = setInterval(() => {
      for (const root of this.tracked) void this.evaluateNow(root)
    }, this.pollMs)
  }

  stopPolling(): void {
    if (this.pollTimer) clearInterval(this.pollTimer)
    this.pollTimer = null
  }

  /** D-B6-E：轮询生命周期可观测面（watchRoot/unwatchRoot 联动断言用）。 */
  isPolling(): boolean {
    return this.pollTimer !== null
  }
}

/**
 * 面板共享单例。emit 由 idePanelWiring.wireIdePanelToEureka 经 setEmitter 后注入
 * （D-B6-E 修复：此前单例无 options 构造 → emit no-op，gate-change 推送生产零接线）；
 * 轮询由 idePanelIpc watchRoot/unwatchRoot 生命周期挂载。
 */
export const gateEvaluator = new GateEvaluator()

// ---- 生产状态源工厂（由 EurekaAgentService 底部接线调用） -------------------------

export interface SessionRegistryGateDeps {
  /** 会话登记全量读取（含治理子会话——E17.4 主进程登记唯一权威）。 */
  loadGateSessions(): Promise<
    Array<{
      id: string
      name: string
      agent_session_id: string | null
      parent_session_id: string | null
      accessible_paths: string[]
      /**
       * F20 批4 刀2②：行最近更新时刻（ISO）——陈旧行判死判据输入。生产源
       * （sessionService.listGateSessions）行实存该列；可选声明兼顾既有测试固定件
       * 5 字段形态（缺失 ⇒ 不判死，fail-closed 保持查询）。
       */
      updated_at?: string
    }>
  >
  /** 主会话活跃 turn 集合（kernelSessionId——invoke 进行中）。 */
  listActiveKernelSessions(): string[]
  /**
   * D-B6-F（2026-09-24）：核真相 busy 会话 id 全集（核 GET /session/status 派生——
   * 与驱动方无关，覆盖桥接直驱回合）。缺省不查（既有测试/接线兼容）。
   * 任何失败（不可达/超时/异常）由 createSessionRegistryGateSource 内部转整体
   * fail-closed（与本注释下方 queryChildStatus 的无证据语义同向）。
   */
  listKernelBusySessionIds?(): Promise<string[]>
  /**
   * 治理子会话状态查询（OV-1 补修后口径，2026-09-14）：
   * - `{ ok:false, error.code:'NOT_FOUND' }` = 内核**明确答无此会话** → 判终态（不入快照、不锁）；
   * - `{ ok:false }` **其余一切形态**（`KERNEL_UNREACHABLE` / `STATUS_UNKNOWN` / code 缺失）= **无证据**
   *   → fail-closed（保守锁，编辑特权默认拒绝）；
   * - `{ status:'unknown' }`（契约遗留面）→ fail-closed；
   * - 终态（R-02 五枚举）→ 不进快照；非终态 → 入快照（status 原样呈现）。
   */
  queryChildStatus(
    kernelSessionId: string
  ): Promise<{ ok: boolean; status?: string; error?: { code?: string } }>
}

/** RC-3 修复可调参数（测试注入用；生产全取默认值）。 */
export interface GateSourceTuning {
  /** 单条子会话查询超时（默认 GATE_QUERY_TIMEOUT_MS）。 */
  queryTimeoutMs?: number
  /** 非终态结果 TTL（默认 GATE_STATUS_TTL_MS）。 */
  statusTtlMs?: number
  /** 时钟注入（可控时钟测试用；默认 Date.now）。 */
  now?: () => number
  /** F20 批4 刀2②：陈旧行判死无活动窗（默认 GATE_STALE_ROW_DEATH_MS；Infinity = 关闭判死）。 */
  staleRowDeathMs?: number
  /** F20 批4 刀2③：单轮子会话真查并发帽（默认 GATE_CHILD_QUERY_CONCURRENCY；≤0 视为 1）。 */
  maxConcurrentChildQueries?: number
}

// T9-M（OB-24）：补 error 形状（OV-1 补修 2026-09-14 起 :508/:521 按 error.code 三路
// 分流 NOT_FOUND/KERNEL_UNREACHABLE/STATUS_UNKNOWN——契约源 GovernanceChildStatusResult
// 〔@shared/agents/types.ts:154〕早含此字段，本地窄化欠账）；duck-typed 局部窄化维持
// （gateState 不 import shared 契约面），code 放宽为 string 以保持结构兼容。
type ChildStatusResult = { ok: boolean; status?: string; error?: { code?: string } }

/** 单条查询 outcome：超时/抛异常与正常应答区分（超时 = 桥死形态截断，fail-closed）。 */
type ChildQueryOutcome = { kind: 'ok'; result: ChildStatusResult } | { kind: 'timeout' } | { kind: 'threw' }

/**
 * 单条子会话查询 + 超时截断（Promise.race 形态）。无法真取消下穿
 * getGovernanceChildStatus（轨C 写边界外），race 在门控侧达成延迟上界；
 * 被截断的悬挂请求由桥侧自身 AbortSignal 超时回收，门控侧零共享状态泄漏。
 */
function queryChildWithTimeout(
  query: (kernelSessionId: string) => Promise<ChildStatusResult>,
  kernelSessionId: string,
  timeoutMs: number
): Promise<ChildQueryOutcome> {
  return new Promise<ChildQueryOutcome>((resolve) => {
    const timer = setTimeout(() => resolve({ kind: 'timeout' }), timeoutMs)
    query(kernelSessionId).then(
      (result) => {
        clearTimeout(timer)
        resolve({ kind: 'ok', result })
      },
      () => {
        clearTimeout(timer)
        resolve({ kind: 'threw' })
      }
    )
  })
}

/**
 * F20 批4 刀2③：有界并发映射（结果保持原序；帽内工作池——替代无界 Promise.all，
 * 主档 §三 P1：无界并发是桥 worker 池饱和放大器）。limit ≤0 视为 1；items 空即返。
 */
async function mapWithConcurrencyLimit<T, R>(
  items: T[],
  limit: number,
  fn: (item: T) => Promise<R>
): Promise<R[]> {
  const results = new Array<R>(items.length)
  let next = 0
  const workerCount = Math.max(1, Math.min(limit, items.length))
  await Promise.all(
    Array.from({ length: workerCount }, async () => {
      while (next < items.length) {
        const index = next++
        results[index] = await fn(items[index])
      }
    })
  )
  return results
}

/**
 * poison 腿②（账本对账入口，增强B §B3.1 门控备忘行）：桥接账本
 * submission_events.jsonl 的终态集合是终态备忘合法性的第二证据源——备忘中的
 * kernelSessionId 必须全部落在账本终态集合内。返回不在账本终态集合中的
 * poison 条目（空数组 = 对账通过）。生产对账接线属运维侧（进程内定期/手动
 * 触发后清备忘），本函数是对账机制的纯函数载体与测试断言面。
 */
export function collectTerminalMemoPoison(
  memoKernelIds: Iterable<string>,
  ledgerTerminalKernelIds: ReadonlySet<string>
): string[] {
  return [...memoKernelIds].filter((id) => !ledgerTerminalKernelIds.has(id))
}

/**
 * 组合源：SessionService 登记（root=accessible_paths 展开）+ 主会话活跃 turn
 * （SessionRelay）+ 治理子会话 busy 查询（桥接）。任一查询不可达 → 整体
 * fail-closed（保守方向与 E17.1 一致）。
 *
 * RC-3 修复（2026-09-11，四件套）：
 * ① 终态单调性永久备忘——终态五枚举不可逆（T10.5 收口保证），备忘命中零网络
 *    查询；kernelSessionId 重登记（同 kernelId 出现在新登记行）→ 备忘作废重查；
 * ② 残余真查 Promise.all 并发——总延迟 = 尾延迟而非 Σ（52 串行 106s → 并发 ~2s）
 *   （F20 批4 刀2③ 起：并发面升级为**帽内工作池** GATE_CHILD_QUERY_CONCURRENCY——
 *   无界 Promise.all 是 P1 桥饱和放大器，见下）；
 * ③ 单条 1s 超时截断——桥死（悬挂/慢应答）形态单次求值 ≤1.5s（M7 桥死档）；
 * ④ 非终态结果 TTL 5s 折叠同窗重复求值；fail-closed 结果不缓存（每次真查——
 *    错写不可能偏向锁定侧）。
 * 谓词与 fail-closed 语义一字不改：超时/异常/unknown 一律整体 fail-closed。
 */
export function createSessionRegistryGateSource(
  deps: SessionRegistryGateDeps,
  tuning: GateSourceTuning = {}
): GateStateSource {
  const timeoutMs = tuning.queryTimeoutMs ?? GATE_QUERY_TIMEOUT_MS
  const ttlMs = tuning.statusTtlMs ?? GATE_STATUS_TTL_MS
  const now = tuning.now ?? (() => Date.now())
  // F20 批4 刀2②③（P1 风暴根治）：判死窗 + 并发帽（标定依据见常量注释）。
  const staleRowDeathMs = tuning.staleRowDeathMs ?? GATE_STALE_ROW_DEATH_MS
  const concurrencyLimit = Math.max(1, tuning.maxConcurrentChildQueries ?? GATE_CHILD_QUERY_CONCURRENCY)
  // poison 腿③：备忘与缓存纯内存（闭包 Map，不持久化）——进程重启自愈。
  // 终态备忘：kernelSessionId -> 登记行 id（存行 id 以识别 kernelSessionId 重登记）。
  const terminalMemo = new Map<string, string>()
  // 非终态 TTL 缓存：仅缓存成功应答的非终态状态；失败（不可达/异常/超时）永不写入。
  const statusCache = new Map<string, { rowId: string; status: string; expiresAt: number }>()
  // F20 批4 刀2②：判死标记（纯内存，进程重启自愈——terminalMemo 同纪律）：rowId → 判死时
  // 行 updated_at 快照；**资格每轮由行数据确定性重算**，标记仅观测/免重复日志用（复活即删）。
  const deathMarks = new Map<string, string>()

  // wave-2A（2026-12-10）：fail-closed 日志**状态边沿**（行为语义一字不改，仅日志频率）——
  // 由可达→不可达 / 原因变化时 warn 记一次；持续同因不可达降 debug；恢复时记一次 info。
  // 原因：门控每 10s 轮询，桥持续不可达会每轮 warn（~2.8k 行刷屏），但 fail-closed 行为
  // （特权编辑无证据→保守锁）是既有决策必须保留。
  let lastFailClosedCause: string | null = null
  const logFailClosed = (cause: string, message: string, meta: Record<string, unknown> = {}): void => {
    if (lastFailClosedCause === cause) {
      logger.debug(message, meta)
    } else {
      lastFailClosedCause = cause
      logger.warn(message, meta)
    }
  }
  const noteGateRecovered = (): void => {
    if (lastFailClosedCause !== null) {
      logger.info('governance gate status recovered', { priorCause: lastFailClosedCause })
      lastFailClosedCause = null
    }
  }

  return async () => {
    let rows: Awaited<ReturnType<typeof deps.loadGateSessions>>
    try {
      rows = await deps.loadGateSessions()
    } catch (error) {
      logFailClosed('session-registry-unreachable', 'gate session registry load failed, failing closed', {
        error: error instanceof Error ? error.message : String(error)
      })
      return { available: false, cause: 'session-registry-unreachable' }
    }
    // D-B6-F（2026-09-24）：核真相 busy 腿——单次查询取全集（与驱动方无关），
    // 复用 RC-3 单条超时 race 形态截断；失败/超时/异常 → 整体 fail-closed（E17.1
    // 无证据即保守锁，与治理子会话查询不可达同向）。**不缓存任何结果**：写路径
    // （saveFile 前置）是特权操作，每次求值取新鲜真相——杜绝「idle 结果缓存窗口
    // 内开回合」fail-open 缝（busy 会话起止时刻任意，非慢变状态）。
    let kernelBusy = new Set<string>()
    if (deps.listKernelBusySessionIds) {
      const busyIds = await new Promise<string[] | null>((resolve) => {
        const timer = setTimeout(() => resolve(null), timeoutMs)
        deps.listKernelBusySessionIds!().then(
          (ids) => {
            clearTimeout(timer)
            resolve(ids)
          },
          () => {
            clearTimeout(timer)
            resolve(null)
          }
        )
      })
      if (busyIds === null) {
        logFailClosed('kernel-busy-status-unreachable', 'kernel busy status unreachable, failing closed', {
          cause: 'kernel-busy-status-unreachable'
        })
        return { available: false, cause: 'kernel-busy-status-unreachable' }
      }
      kernelBusy = new Set(busyIds)
    }
    const active = new Set(deps.listActiveKernelSessions())
    // F20 批4 刀2①②（P1 风暴根治，主档 §三 P1 / §五 刀2）：扫描候选集收窄到激活根子树 +
    // 陈旧行判死清账。候选资格（满足任一）：
    //   (a) 行属**激活根子树**（root ∈ active ∪ kernelBusy——agents.db parent 链上溯至根，
    //       深度帽 64 防脏环；本轮 rows 自映射，零新增请求）；
    //   (b) 行近期有活动（updated_at 距今 ≤ GATE_STALE_ROW_DEATH_MS；缺失/不可解析 ⇒ 恒真
    //       ——无陈旧证据不判死，fail-closed）；
    //   (c) 行自身在核 busy 集（真在执行的子会话不判死——保守 conjunct）。
    // 三项皆无 ⇒ 判死移出候选并标记（**不删数据行**；复活 = 根转活跃 / 行刷新，下轮资格
    // 重算自愈——非永久拉黑）。谓词与 fail-closed 语义（E17.1）一字不改。
    const rowById = new Map(rows.map((row) => [row.id, row] as const))
    const isKernelActive = (kernelId: string): boolean => active.has(kernelId) || kernelBusy.has(kernelId)
    const rootKernelIdOf = (row: (typeof rows)[number]): string | null => {
      let current: (typeof rows)[number] | undefined = row
      for (let depth = 0; current && depth < 64; depth += 1) {
        if (!current.parent_session_id) return current.agent_session_id || ''
        current = rowById.get(current.parent_session_id)
      }
      return null
    }
    const recentlyActiveRow = (row: (typeof rows)[number]): boolean => {
      const updatedMs = Date.parse(row.updated_at ?? '')
      return !Number.isFinite(updatedMs) || now() - updatedMs <= staleRowDeathMs
    }
    let deathMarked = 0
    let revived = 0
    const isScanCandidate = (row: (typeof rows)[number]): boolean => {
      const kernelId = row.agent_session_id || ''
      if (kernelId && kernelBusy.has(kernelId)) {
        revived += deathMarks.delete(row.id) ? 1 : 0
        return true // (c)
      }
      const rootKernelId = rootKernelIdOf(row)
      if (rootKernelId && isKernelActive(rootKernelId)) {
        revived += deathMarks.delete(row.id) ? 1 : 0
        return true // (a)
      }
      if (recentlyActiveRow(row)) {
        revived += deathMarks.delete(row.id) ? 1 : 0
        return true // (b)
      }
      if (!deathMarks.has(row.id)) {
        deathMarks.set(row.id, row.updated_at ?? '')
        deathMarked += 1
      }
      return false
    }
    const sessions: GateSessionSnapshot[] = []
    // 第一遍（按原行序）：主会话就地展开；治理子会话按 备忘/候选资格/TTL缓存/待真查 分类。
    const pendingQuery: Array<{ row: (typeof rows)[number]; kernelId: string }> = []
    const resolvedChildStatus = new Map<string, string>()
    for (const row of rows) {
      const kernelId = row.agent_session_id || ''
      if (row.parent_session_id) {
        // 治理子会话（GN-004/Homura/Geass）：核端事务状态为权威
        if (!kernelId) continue
        const memoRowId = terminalMemo.get(kernelId)
        if (memoRowId !== undefined) {
          if (memoRowId === row.id) continue // 终态备忘命中：零网络查询
          // kernelSessionId 重登记 → 备忘作废重查（poison 腿①结构面：
          // 备忘绝不拦截一个登记关系已变化的新会话）
          terminalMemo.delete(kernelId)
          statusCache.delete(kernelId)
        }
        if (!isScanCandidate(row)) continue // F20 批4 刀2：判死/非候选移出本轮扫描集
        const cached = statusCache.get(kernelId)
        if (cached && cached.rowId === row.id && now() < cached.expiresAt) {
          resolvedChildStatus.set(kernelId, cached.status) // TTL 折叠：零网络
          continue
        }
        pendingQuery.push({ row, kernelId })
      } else {
        // 主会话：invoke 活跃 turn（渲染层 relay）**或核 busy 真相**（D-B6-F——桥接
        // 直驱回合不经 relay，核状态表是驱动方无关的唯一权威）即运行中；idle = 会话间隙，不锁
        if (kernelId && (active.has(kernelId) || kernelBusy.has(kernelId))) {
          for (const root of row.accessible_paths) {
            sessions.push({ session_id: row.id, agent: row.name, status: 'running', root })
          }
        }
      }
    }
    // 第二遍：残余真查**有界并发**发出（F20 批4 刀2③——无界 Promise.all 是 P1 桥饱和
    // 放大器）+ 单条超时截断。
    const outcomes = await mapWithConcurrencyLimit(
      pendingQuery,
      concurrencyLimit,
      async ({ row, kernelId }) => ({
        row,
        kernelId,
        outcome: await queryChildWithTimeout(deps.queryChildStatus, kernelId, timeoutMs)
      })
    )
    if (deathMarked > 0 || revived > 0) {
      // 判死/复活可观测面（F20 批4）：一轮一次汇总，不打逐行日志。
      logger.info('gate scan candidate set narrowed (F20 b4 knife-2)', {
        deathMarked,
        revived,
        pendingQueries: pendingQuery.length
      })
    }
    // 成功应答先落备忘/缓存（终态是单调真理，同批他条失败不影响其合法性——
    // 缩小下次求真集）；随后统一 fail-closed 判定。
    let unreachable = false
    // 取证插桩（2026-09-14，变更文档 .trae/documents/20260914_模块0_状态源不可达取证插桩.md）：
    // 仅收集命中不可达的条目供日志归因，不参与任何判定、不入备忘/缓存、不改返回值。
    const unreachableEntries: Array<{
      kernelSessionId: string
      kind: ChildQueryOutcome['kind']
      ok?: boolean
      status?: string
    }> = []
    for (const { row, kernelId, outcome } of outcomes) {
      // D-2 修复（2026-09-14，变更文档 .trae/documents/20260914_模块0_修复门控状态源误判永久锁.md）：
      // 三类结果**语义分流**——只有「内核没答上来」（抛异常/超时/unknown）才是**无证据**，才 fail-closed；
      // 「内核明确答无此会话」（ok:false）是**有证据的结论**，按终态处理（见下），不得拖垮整个状态源。
      if (outcome.kind !== 'ok' || outcome.result.status === 'unknown') {
        // R-02：unknown 不进终态枚举——无证据证明收口，fail-closed（不缓存失败结果）
        unreachable = true
        unreachableEntries.push({
          kernelSessionId: kernelId,
          kind: outcome.kind,
          ok: outcome.kind === 'ok' ? outcome.result.ok : undefined,
          status: outcome.kind === 'ok' ? outcome.result.status : undefined
        })
        continue
      }
      if (outcome.result.ok === false) {
        // OV-1 补修（2026-09-14，GN-004 警示放行后）：必须按 **error.code** 分流——首版对全部 ok:false
        // 判终态，使「桥接不可达（KERNEL_UNREACHABLE）」「桥接答 unknown（STATUS_UNKNOWN）」也被判终态
        // = fail-open（编辑是特权操作，无证据时必须保守锁）。
        if (outcome.result.error?.code === 'NOT_FOUND') {
          // 内核/桥接**明确答无此记录** → 有证据的结论 → 终态单调真理，入终态备忘
          // （满足 RC-3「终态二次求值零网络」），不入 statusCache/快照、不置 unreachable。
          terminalMemo.set(kernelId, row.id)
          statusCache.delete(kernelId)
          continue
        }
        // 其余（KERNEL_UNREACHABLE / STATUS_UNKNOWN / code 缺失或未知）→ 无证据 → fail-closed（缺省安全方向）。
        unreachable = true
        unreachableEntries.push({
          kernelSessionId: kernelId,
          kind: outcome.kind,
          ok: false,
          status: outcome.result.error?.code ?? '(no-code)'
        })
        continue
      }
      const status = outcome.result.status ?? ''
      if (!status) continue
      if (isGovernanceTerminalStatus(status)) {
        terminalMemo.set(kernelId, row.id)
        statusCache.delete(kernelId)
      } else {
        statusCache.set(kernelId, { rowId: row.id, status, expiresAt: now() + ttlMs })
      }
      resolvedChildStatus.set(kernelId, status)
    }
    if (unreachable) {
      // 取证插桩（2026-09-14）：该 fail-closed 分支原先静默，无法从日志取证「红」。
      // 补一条日志锚（cause + 命中条目前5 + 命中数/总数）；判定语义、返回值、备忘/缓存一字未改。
      // wave-2A（2026-12-10）：改为状态边沿——持续不可达不再每轮 warn（见 logFailClosed）。
      logFailClosed('governance-child-status-unreachable', 'governance child status unreachable, failing closed', {
        cause: 'governance-child-status-unreachable',
        unreachableCount: unreachableEntries.length,
        totalCount: outcomes.length,
        entries: unreachableEntries.slice(0, 5)
      })
      return { available: false, cause: 'governance-child-status-unreachable' }
    }
    // 第三遍（按原行序）：非终态子会话入快照；终态与备忘命中跳过。
    for (const row of rows) {
      if (!row.parent_session_id) continue
      const kernelId = row.agent_session_id || ''
      if (!kernelId) continue
      const status = resolvedChildStatus.get(kernelId)
      if (!status) continue // 终态备忘命中 / 空状态
      if (isGovernanceTerminalStatus(status)) continue
      for (const root of row.accessible_paths) {
        sessions.push({ session_id: row.id, agent: row.name, status, root })
      }
    }
    // 恢复到可用：若上轮处于 fail-closed 边沿，记一次 info 并复位边沿。
    noteGateRecovered()
    return { available: true, sessions }
  }
}
