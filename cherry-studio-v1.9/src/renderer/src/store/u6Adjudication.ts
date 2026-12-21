/**
 * U6 裁决中心 store（S4.5 T7，F-H 五条设计原则的状态承载层）。
 *
 * 变更文档：.trae/documents/20260901_模块6_U6真升级与裁决中心.md §7.3。
 *
 * F-H 五条原则（2026-08-29 人类裁决锚定）逐条承载：
 * - ①双向同步：对话流内嵌卡与裁决中心队列消费同一份 entry（byQuestionId），
 *   任一侧裁决 dispatch 单一 markDecided → 两侧状态同步镜像（无第二数据源）；
 * - ②不漏：extraReducers 监听 u6SignalActions.signalReceived——question_card 信号
 *   全部入列 pending（含 deadline 挂起态；按 question_id 键级防重，与 u6Signal 的
 *   signal_id 去重构成双保险——补投/重连重放不重复入列）；
 * - ③不留：markDecided / markExpired 后条目脱离 pending，selectPendingEntries
 *   不再返回（已裁决/过期项从中心移除）；
 * - ④简洁：条目只保 context_summary + optionLabels（label 列表）+ signal_id
 *   （详情按 id 召回的锚点键；impact/risk 详情保留在 u6Signal.bySignalId 原信号，
 *   中心条目不展开）；
 * - ⑤状态机 + 重启恢复：pending / decided / expired 三态；本 slice 不入 persist
 *   blacklist（store/index.ts——默认持久化），重启后 pending 恢复待裁决、decided
 *   恢复收口态，两侧一致。防膨胀：order 超上限时淘汰最旧非 pending 条目
 *   （pending 永不淘汰——不漏）。
 *
 * E10 出口拓宽（2026-09-27，变更档 20260927_模块0_E10裁决堆积出口拓宽.md）：
 * - 出口① awaiting 对账核销：awaitingReconciled——lastAwaitingUnresolvedIds diff
 *   （前轮在场、本轮缺席 = 主进程 u6_awaiting_signals 已核销）→ pending 消散，
 *   governance 与 permission_ask 同权（主进程表对两型同键落账）；失败关闭——
 *   仅 pending 可核销、首轮 seed 无 diff、从未在场不猜键；
 * - 出口② 回传失败有界重试 + 死信：submitU6DecisionWithRetry thunk（MAX 3 次，
 *   退避 500/1500ms，标定依据见常量注释）；耗尽 → markSubmitDeadLetter（dead_letter
 *   第四态，可观测、可人工 rearmDeadLetter 再武装 / markIgnored 搁置，非静默吞没）；
 * - 出口③ 批量清理：ignoreAllPending（呈现层忽略，账本不动，D6 语义不变）。
 */
import type { U6Signal } from '@shared/agents/types'
import type { PayloadAction, ThunkAction, UnknownAction } from '@reduxjs/toolkit'
import { createSlice } from '@reduxjs/toolkit'

import { u6SignalActions } from './u6Signal'

/**
 * 裁决条目状态机（F-H 原则⑤：pending → decided | expired | ignored；终态不可逆）。
 * ignored = 人类主动搁置（D6 附加指令 2026-09-24：「裁决这种东西，要存在忽略这种
 * 状态。不能只存在已决策和未决策」）——不批不拒、不再打扰、可从裁决中心折叠桶
 * 找回查看。**忽略是呈现层状态，不是治理裁决**：账本不动（挂起事实仍
 * awaiting_human，wait 超时/外部 reply 语义不变）、不触发 reply 端点、
 * ledgerReconciled 不作用于 ignored 条目（人类已声明不再跟踪）。
 *
 * dead_letter（E10 出口②，2026-09-27）：决策回传有界重试耗尽后的失败关闭态——
 * 可观测（裁决中心死信桶）、可人工处置（rearmDeadLetter 再武装回 pending /
 * markIgnored 搁置），非静默吞没。自动路径不可逆（永不自动复活）；人类显式
 * 再武装是意志行为，与 markIgnored 同权。
 */
export type U6AdjudicationStatus = 'pending' | 'decided' | 'expired' | 'ignored' | 'dead_letter'

/**
 * 裁决中心收纳态（E26，2026-09-29，变更档 20260929_模块0_E26裁决卡盯会话与最小化.md）：
 * E9 三态 dot/bar/panel + hidden 第四态（最小化收起——整体不占位，仅恢复把手在场）。
 */
export type U6CenterLevel = 'dot' | 'bar' | 'panel' | 'hidden'

/** question_card 信号来源二分形（pyi 2.0.0 payload.source）。 */
export type U6QuestionSource = 'governance_submission' | 'permission_ask'

/** 人类裁决结果（pyi UserDecision 渲染层形态）。 */
export interface U6UserDecision {
  decision: string
  selected_option: string | null
  comment: string | null
}

/** 裁决中心条目（F-H 原则④：简洁结构——摘要 + 选项 label，不展开详情）。 */
export interface U6AdjudicationEntry {
  /** 回传主键（渲染卡与回传永远同键，T1 §2.5）。 */
  question_id: string
  /** 原信号 id（详情按 id 召回的锚点键）。 */
  signal_id: string
  status: U6AdjudicationStatus
  source: U6QuestionSource
  /** 条目摘要（context_summary，超长由 UI 截断）。 */
  context_summary: string
  /** 选项 label 列表（impact/risk 不入列——详情在 u6Signal.bySignalId）。 */
  optionLabels: string[]
  deadline_if_any: string | null
  created_at: string
  /**
   * 到达频道戳（2026-09-04 F1 跨会话驻留修复）：信号到达的 Cherry 会话 id。
   * Stage0（2026-11-28）：主路径 pull/push/persist 均需打戳；缺省 = 未归属，
   * 裁决中心进「未归属（孤儿）」桶、**不得**当作全会话可见（fail-closed）。
   */
  channel_session_id?: string
  /**
   * 治理上交对账主键（D-B4-B 外部裁决同步，2026-09-23）：governance_submission 型
   * 自 payload.question.submission_id 固化；permission_ask 型 null（不在治理账本
   * 端点范围）。旧持久化条目缺省 undefined = 对账跳过（不猜键）。
   */
  submission_id?: string | null
  /**
   * 核会话寻址键（D-B4-B）：signal.session_id（核会话 id ses_…，账本
   * find_by_session_id 的键——S3b §六教训：Cherry 会话 id 查账本永不匹配）。
   * u6Signal 非持久化，故入列时固化到本持久化条目，重启后仍可发起对账轮询。
   */
  signal_session_id?: string
  decided_at?: string
  decision?: U6UserDecision
  /**
   * 忽略时间戳（D6 忽略第三态 2026-09-24）：pending → ignored 时记。
   * 找回查看（折叠桶）的时序锚；非 ignored 条目缺省 undefined。
   */
  ignored_at?: string
  /**
   * 死信时间戳（E10 出口②）：pending → dead_letter 时记（回传重试耗尽）。
   * 死信桶时序锚；非 dead_letter 条目缺省 undefined。
   */
  dead_letter_at?: string
  /** 死信原因（E10 出口②）：耗尽时末次失败描述（success=false / 异常 message）。 */
  submit_error?: string
  /**
   * 上交类型（E22/D12，2026-09-29）：governance_submission 型自 payload.question.
   * submission_type 固化（contract/anchor/GN-004/advisory）；permission_ask 型与
   * 旧持久化条目缺省 undefined（三类呈现按 standard 回落，不猜键）。
   */
  submission_type?: string
  /**
   * advisory 绑定治理族（E22/D12）：payload.question.bind_agent 单值（悬空=空串）；
   * 仅 submission_type=advisory 时有意义，其余缺省 undefined。
   */
  bind_agent?: string
}

export interface U6AdjudicationState {
  /** question_id → 条目（①双向同步的唯一数据源）。 */
  byQuestionId: Record<string, U6AdjudicationEntry>
  /** 到达顺序（②不漏的队列基础；最新在后）。 */
  order: string[]
  /**
   * 前轮 awaiting 对账拉取的未核销 question_id 集（E10 出口①：lastSeen diff 的
   * 「前轮」一侧）。入持久化 slice——跨重启 diff 同样生效（重启后首拉即可核销
   * 重启前已核销的条目）。旧持久化态缺省 undefined 时 reducer 以空集兜底
   * （首轮 seed 语义：无 diff 不核销）。
   */
  lastAwaitingUnresolvedIds: string[]
  /**
   * 裁决中心收纳态按会话键控（E26，2026-09-29）：Cherry 会话 id → 收纳 level
   * （dot/bar/panel/hidden）。add-only 扩展——旧持久化态缺省 undefined，读取侧以
   * 'dot' 兜底（不猜键）；随 slice 默认持久化（store/index.ts 不在 blacklist），
   * 跨重启保持「切回会话恢复其上次形态」。无 sessionId 路径（兼容渲染）不经本字段。
   */
  centerLevelBySessionId?: Record<string, U6CenterLevel>
}

/** 条目容量上限（防持久化膨胀；超限淘汰最旧非 pending 条目，pending 不淘汰）。 */
const MAX_ENTRIES = 128

/**
 * 治理账本终态集（D-B4-B 外部裁决对账）：与桥接侧 `_TERMINAL_SUBMISSION_STATUSES`
 * （modules/模块0_核适配层/u0_governance_consumer.py L1269）对齐——
 * {rejected, execution_succeeded, execution_failed}。仅账本明确给出终态时收口
 * （失败关闭：非终态/键不匹配/无键一律不动，账本空 ≠ 已裁决）。
 */
export const LEDGER_TERMINAL_STATUSES: ReadonlySet<string> = new Set([
  'rejected',
  'execution_succeeded',
  'execution_failed'
])

/** 账本投影最小形状（list_submissions_by_session 返回项的消费方视角）。 */
export interface LedgerSubmissionItem {
  submission_id?: unknown
  status?: unknown
}

const initialState: U6AdjudicationState = {
  byQuestionId: {},
  order: [],
  lastAwaitingUnresolvedIds: []
}

/** 从 question_card 信号提取裁决条目（提取失败返回 null = 不入列防御）。 */
export function entryFromSignal(signal: U6Signal): U6AdjudicationEntry | null {
  const payload = signal?.payload
  if (!payload || typeof payload !== 'object') return null
  const source = (payload as Record<string, unknown>).source
  const question = (payload as Record<string, unknown>).question
  if (typeof source !== 'string') return null
  if (!question || typeof question !== 'object') return null
  const q = question as Record<string, unknown>
  const questionId = q.question_id
  if (typeof questionId !== 'string' || !questionId) return null
  const options = Array.isArray(q.options) ? q.options : []
  return {
    question_id: questionId,
    signal_id: signal.signal_id,
    status: 'pending',
    source: source as U6QuestionSource,
    // F1：抄录到达频道戳（渲染层内部元数据，非契约字段；无戳为 undefined）
    channel_session_id: (signal as U6Signal & { channel_session_id?: string }).channel_session_id,
    // D-B4-B：固化对账键——submission_id（governance 型；permission_ask 型 null）
    // + signal_session_id（核会话 id）。u6Signal 非持久化，不固化则重启后无从对账。
    submission_id: typeof q.submission_id === 'string' ? (q.submission_id as string) : null,
    signal_session_id: signal.session_id,
    context_summary: typeof q.context_summary === 'string' ? (q.context_summary as string) : '',
    optionLabels: options
      .map((opt) => (opt && typeof opt === 'object' ? (opt as Record<string, unknown>).label : null))
      .filter((label): label is string => typeof label === 'string'),
    deadline_if_any: typeof q.deadline_if_any === 'string' ? (q.deadline_if_any as string) : null,
    created_at: signal.created_at,
    // E22/D12（2026-09-29）：治理上交超集字段固化（SubmissionQuestion 超集，
    // Madoka 组装透传）——三类呈现数据源；旧信号/permission_ask 缺省 undefined。
    submission_type: typeof q.submission_type === 'string' ? (q.submission_type as string) : undefined,
    bind_agent: typeof q.bind_agent === 'string' ? (q.bind_agent as string) : undefined
  }
}

const u6AdjudicationSlice = createSlice({
  name: 'u6Adjudication',
  initialState,
  reducers: {
    /**
     * 条目裁决（①双向同步的单一入口：对话流内嵌卡与裁决中心共用）。
     * pending → decided（记 decided_at + 决策）；已 decided/expired 条目幂等跳过
     * （防双击/两侧同时提交的重复回传）。
     */
    markDecided(state, action: PayloadAction<{ question_id: string; decision: U6UserDecision }>) {
      const { question_id, decision } = action.payload
      const entry = state.byQuestionId[question_id]
      if (!entry || entry.status !== 'pending') return
      entry.status = 'decided'
      entry.decided_at = new Date().toISOString()
      entry.decision = decision
    },
    /** 条目过期（pending → expired；deadline 判定由 UI 惰性触发——原则⑤）。 */
    markExpired(state, action: PayloadAction<{ question_id: string }>) {
      const entry = state.byQuestionId[action.payload.question_id]
      if (!entry || entry.status !== 'pending') return
      entry.status = 'expired'
    },
    /**
     * 条目忽略（D6 附加指令 2026-09-24：「裁决这种东西，要存在忽略这种状态。不能
     * 只存在已决策和未决策」）：pending → ignored（记 ignored_at）。
     *
     * **忽略是呈现层状态，不是治理裁决**——账本不动（挂起事实仍 awaiting_human）、
     * 不触发 reply 端点、ledgerReconciled 不作用于 ignored 条目（其对账循环只取
     * status==='pending' 条目，ignored 天然排除，人类已声明不再跟踪）。
     *
     * 幂等保护：非 pending（decided / expired / ignored）条目一律跳过——意志行为不
     * 覆盖已发生的裁决事实（齐 markDecided/markExpired 的 pending 守卫）。
     *
     * E10 出口②连带：输入域扩宽至 dead_letter——人类主动搁置死信（死信桶「忽略」
     * 操作）。decided / expired / ignored 跳过语义不变（既有断言不动，属缺陷修复
     * 必然连带而非放宽——Guardrail ⑥ 论证见变更档 §二风险评估）。
     */
    markIgnored(state, action: PayloadAction<{ question_id: string }>) {
      const entry = state.byQuestionId[action.payload.question_id]
      if (!entry || (entry.status !== 'pending' && entry.status !== 'dead_letter')) return
      entry.status = 'ignored'
      entry.ignored_at = new Date().toISOString()
    },
    /**
     * 账本对账收口（D-B4-B 外部裁决同步，2026-09-23）：对 pending 且
     * source=governance_submission 且固化了 submission_id 的条目，若账本投影
     * （GET /api/governance/session/:sid/submissions，轮询驱动）给出该键的终态
     * （LEDGER_TERMINAL_STATUSES），则与本地 markDecided 同权收口为 decided
     * （decision.decision='external'，comment 记账本终态——外部 reply 裁决与本
     * UI 点击路径对「不留」原则等价）。
     *
     * 失败关闭：非终态 / 键不匹配 / permission_ask 型 / 无固化键旧条目一律不动
     * （账本空 ≠ 已裁决）；已 decided/expired 条目幂等跳过（首结算为准）。
     */
    ledgerReconciled(state, action: PayloadAction<{ submissions: LedgerSubmissionItem[] }>) {
      for (const item of action.payload.submissions ?? []) {
        const submissionId = item?.submission_id
        const status = item?.status
        if (typeof submissionId !== 'string' || typeof status !== 'string') continue
        if (!LEDGER_TERMINAL_STATUSES.has(status)) continue
        for (const id of state.order) {
          const entry = state.byQuestionId[id]
          if (!entry || entry.status !== 'pending') continue
          if (entry.source !== 'governance_submission') continue
          if (entry.submission_id !== submissionId) continue
          entry.status = 'decided'
          entry.decided_at = new Date().toISOString()
          entry.decision = {
            decision: 'external',
            selected_option: null,
            comment: `外部裁决对账：账本终态 ${status}`
          }
        }
      }
    },
    /**
     * awaiting 对账核销（E10 出口①，2026-09-27）：渲染层消费主进程
     * u6_awaiting_signals 持久化真相的「消散方向」（DK-2 只接了「未核销重投」
     * 方向）。每轮对账拉取（useU6AwaitingPull）携带本轮未核销 question_id 集，
     * 与 lastAwaitingUnresolvedIds（前轮集）diff——**前轮在场、本轮缺席 = 主进程
     * 已核销**（resolved_at 仅由 markResolved/markResolvedBySubmissionId 置位：
     * 决策回传落账 / awaiting_human clear / submission_id 双键），对应 pending
     * 条目收口为 decided（decision='external'，与 ledgerReconciled 同权留痕）。
     *
     * governance 与 permission_ask 同权（主进程表对两型同键落账）。
     *
     * 失败关闭：仅 status==='pending' 条目核销（decided/expired/ignored/dead_letter
     * 不动）；首轮 seed 无 diff（lastSeen 空 → 无缺席判定，首轮缺席 ≠ 已核销）；
     * 从未进入 lastSeen 的旧残留条目不猜键不动；IPC 失败轮由 hook 侧不 dispatch
     * 兜底（失败 ≠ 空集）。diff 后 lastSeen 刷新为本轮集。
     */
    awaitingReconciled(state, action: PayloadAction<{ unresolvedQuestionIds: string[] }>) {
      const current = new Set(
        (action.payload.unresolvedQuestionIds ?? []).filter((id): id is string => typeof id === 'string' && !!id)
      )
      const previous = state.lastAwaitingUnresolvedIds ?? []
      for (const id of previous) {
        if (current.has(id)) continue
        const entry = state.byQuestionId[id]
        if (!entry || entry.status !== 'pending') continue
        entry.status = 'decided'
        entry.decided_at = new Date().toISOString()
        entry.decision = {
          decision: 'external',
          selected_option: null,
          comment: 'awaiting 对账核销：主进程侧已核销（决策回传落账/已失效）'
        }
      }
      state.lastAwaitingUnresolvedIds = [...current]
    },
    /**
     * 回传失败死信标记（E10 出口②）：submitU6DecisionWithRetry 有界重试耗尽后
     * pending → dead_letter（记 dead_letter_at + submit_error）。失败关闭：非
     * pending 跳过（已 decided/ignored 的条目不被迟到失败翻转——首结算为准）。
     */
    markSubmitDeadLetter(state, action: PayloadAction<{ question_id: string; error: string }>) {
      const entry = state.byQuestionId[action.payload.question_id]
      if (!entry || entry.status !== 'pending') return
      entry.status = 'dead_letter'
      entry.dead_letter_at = new Date().toISOString()
      entry.submit_error = action.payload.error
    },
    /**
     * 死信再武装（E10 出口②）：人类显式操作 dead_letter → pending（清错误留痕），
     * 此后可重新提交（重走 thunk）。非 dead_letter 跳过——自动路径永不复活死信。
     */
    rearmDeadLetter(state, action: PayloadAction<{ question_id: string }>) {
      const entry = state.byQuestionId[action.payload.question_id]
      if (!entry || entry.status !== 'dead_letter') return
      entry.status = 'pending'
      delete entry.dead_letter_at
      delete entry.submit_error
    },
    /**
     * 批量清理通道（E10 出口③）：全部 pending → ignored（记 ignored_at）。
     * 呈现层忽略语义不变（账本不动、不触发 reply）；非 pending 不动。
     */
    ignoreAllPending(state) {
      const now = new Date().toISOString()
      for (const id of state.order) {
        const entry = state.byQuestionId[id]
        if (!entry || entry.status !== 'pending') continue
        entry.status = 'ignored'
        entry.ignored_at = now
      }
    },
    /** 清空（测试用）。 */
    clearAll(state) {
      state.byQuestionId = {}
      state.order = []
      state.lastAwaitingUnresolvedIds = []
    },
    /**
     * 收纳态键控写入（E26，2026-09-29）：session_id → level（dot/bar/panel/hidden）。
     * add-only——不改既有 state 字段与 reducer 语义；空 session_id 防御跳过；
     * 旧持久化态无本字段时惰性初始化。clearAll 不清新字段（测试 beforeEach 重建
     * store，无跨用例泄漏；收纳记忆属 UI 偏好非条目状态机）。
     */
    setCenterLevel(state, action: PayloadAction<{ session_id: string; level: U6CenterLevel }>) {
      if (!action.payload.session_id) return
      if (!state.centerLevelBySessionId) state.centerLevelBySessionId = {}
      state.centerLevelBySessionId[action.payload.session_id] = action.payload.level
    }
  },
  extraReducers: (builder) => {
    // ②不漏：question_card 信号到达即入列（与 u6Signal 分桶同一 action，原子更新）
    builder.addCase(u6SignalActions.signalReceived, (state, action) => {
      const signal = action.payload
      if (!signal || signal.signal_type !== 'question_card') return
      const entry = entryFromSignal(signal)
      if (!entry) return
      // 键级防重（补投/重连重放同 question_id 二次到达幂等跳过）
      // Stage0 按会话隔离修复（2026-11-28）：先去者可能来自无戳主路径（pull/push/
      // persist 早于 kernel→cherry 映射可用），后到者带戳时必须回填既有条目——
      // 否则该条永久落「未归属」桶，无法归入其会话（旧行为：直接 return 不补戳）。
      const existing = state.byQuestionId[entry.question_id]
      if (existing) {
        if (!existing.channel_session_id && entry.channel_session_id) {
          existing.channel_session_id = entry.channel_session_id
        }
        return
      }
      state.byQuestionId[entry.question_id] = entry
      state.order.push(entry.question_id)
      // 防膨胀：超限淘汰最旧非 pending 条目（pending 永不淘汰——②不漏）
      while (state.order.length > MAX_ENTRIES) {
        const evictId = state.order.find(
          (id) => state.byQuestionId[id] && state.byQuestionId[id].status !== 'pending'
        )
        if (evictId === undefined) break
        delete state.byQuestionId[evictId]
        state.order = state.order.filter((id) => id !== evictId)
      }
    })
  }
})

export const u6AdjudicationActions = u6AdjudicationSlice.actions

// ---- E10 出口②：决策回传有界重试 + 耗尽死信（thunk，2026-09-27） ------------------

/**
 * 提交尝试上限（首次 + 2 次重试）。标定依据（可复算）：桥端往返实测 8–40ms
 *（useU6GovernanceLedgerReconcile.ts 文件头窗口标定，24 采样，20260824_模块0_
 * S3b可见性三缺口修复.md §十三）；失败形态 = 桥接重启/瞬时拒绝（秒级窗口）；
 * 3 次覆盖单次瞬时抖动的有界收敛，总窗 worst ≈ 40ms×3 + 500 + 1500 ≈ 2.1s
 * < 4s 对账轮询拍——不与轮询竞争、不显著拖延人类交互。
 */
export const U6_SUBMIT_MAX_ATTEMPTS = 3
/** 重试退避序列（ms，第 i 次失败后等待 backoff[i] 再试；标定依据同上）。 */
export const U6_SUBMIT_RETRY_BACKOFF_MS: readonly number[] = [500, 1500]

const defaultSleep = (ms: number): Promise<void> => new Promise((resolve) => setTimeout(resolve, ms))

/**
 * 决策回传编排 thunk（E10 出口②）：有界重试 + 耗尽死信。
 *
 * - 幂等守卫：条目非 pending（已被对账/他侧裁决收口）→ 不再回传（transport 0 次）；
 * - 成功 → markDecided（与 useU6DecisionSubmit 既有收口同权同构）；
 * - 失败（success=false 或异常）→ 退避重试至 U6_SUBMIT_MAX_ATTEMPTS 次；
 * - 耗尽 → markSubmitDeadLetter（失败关闭：死信可观测、可人工处置，非静默吞没）。
 *
 * transport 注入（store 层不反向依赖页面层提交函数）；sleep 可注入（测试免时钟）。
 * 返回是否成功收口（decided）。
 */
export function submitU6DecisionWithRetry(args: {
  transport: () => Promise<{ success: boolean }>
  question_id: string
  decision: U6UserDecision
  sleep?: (ms: number) => Promise<void>
}): ThunkAction<Promise<boolean>, { u6Adjudication: U6AdjudicationState }, unknown, UnknownAction> {
  const { transport, question_id, decision } = args
  const sleep = args.sleep ?? defaultSleep
  return async (dispatch, getState): Promise<boolean> => {
    const entry = getState().u6Adjudication.byQuestionId[question_id]
    if (!entry || entry.status !== 'pending') return false
    let lastError = 'submit returned success=false'
    for (let attempt = 0; attempt < U6_SUBMIT_MAX_ATTEMPTS; attempt++) {
      if (attempt > 0) await sleep(U6_SUBMIT_RETRY_BACKOFF_MS[attempt - 1])
      try {
        const result = await transport()
        if (result?.success) {
          dispatch(u6AdjudicationActions.markDecided({ question_id, decision }))
          return true
        }
        lastError = 'submit returned success=false'
      } catch (error) {
        lastError = error instanceof Error ? error.message : String(error)
      }
    }
    dispatch(u6AdjudicationActions.markSubmitDeadLetter({ question_id, error: lastError }))
    return false
  }
}

// ---- selectors（④简洁视图源：中心与内嵌卡共用） --------------------------------

export const selectPendingEntries = (state: { u6Adjudication: U6AdjudicationState }): U6AdjudicationEntry[] =>
  state.u6Adjudication.order
    .map((id) => state.u6Adjudication.byQuestionId[id])
    .filter((entry): entry is U6AdjudicationEntry => !!entry && entry.status === 'pending')

export const selectPendingCount = (state: { u6Adjudication: U6AdjudicationState }): number =>
  selectPendingEntries(state).length

/** 已忽略条目（D6 忽略态找回口径：裁决中心折叠桶数据源；不计入待裁决计数）。 */
export const selectIgnoredEntries = (state: { u6Adjudication: U6AdjudicationState }): U6AdjudicationEntry[] =>
  state.u6Adjudication.order
    .map((id) => state.u6Adjudication.byQuestionId[id])
    .filter((entry): entry is U6AdjudicationEntry => !!entry && entry.status === 'ignored')

/** 死信条目（E10 出口②可观测面：裁决中心死信桶数据源；不计入待裁决计数，但保持 Center 在场）。 */
export const selectDeadLetterEntries = (state: { u6Adjudication: U6AdjudicationState }): U6AdjudicationEntry[] =>
  state.u6Adjudication.order
    .map((id) => state.u6Adjudication.byQuestionId[id])
    .filter((entry): entry is U6AdjudicationEntry => !!entry && entry.status === 'dead_letter')

export const selectEntryByQuestionId = (
  state: { u6Adjudication: U6AdjudicationState },
  questionId: string
): U6AdjudicationEntry | undefined => state.u6Adjudication.byQuestionId[questionId]

export default u6AdjudicationSlice.reducer
