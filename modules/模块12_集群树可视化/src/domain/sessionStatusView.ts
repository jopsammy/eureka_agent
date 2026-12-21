/**
 * 模块17 #8 · 会话双态视图（生命周期 × 传输标签）—— 纯领域投影。
 *
 * 契约：`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md`
 *   §二 2.1 轴 A（TransportHealth 四值 + comm 四态确定性映射）
 *   §二 2.3 双轴联合显示（冻结 join 表）
 *   §二 B1/B2/B3（transport-never-terminal / 异常是一等非终态 / closed≠dead）
 *   §七 UI 双态。
 * 2026-12-15 canonical 对齐（anyaforger-full-wiring U1b）：
 *   `public/schema/terminal/session_state_view.schema.json` 1.4.0（顶层 6 轴键 + optional `axes`）
 *   `public/schema/session/session_lifecycle.schema.json` 2.0.0（四轴 + `terminal_resumable` 三态）
 *
 * 纪律：纯函数，零 I/O、零时间/随机、不抛、不改入参；可被独立复算。
 *
 * 承重不变量：
 * - INV-3 transport-never-terminal：本模块**只**由生命周期轴决定生命周期徽标；
 *   任何 `transport` 值都**不得**改写为 completed / failed / interrupted。
 * - A1 unknown≠dead：comm `unknown` 只映射 `abnormal`，永不映射 `disconnected_confirmed`。
 * - canonical 消费优先级：`axes` 在场优先（仅接受 canonical 值）→ 顶层 6 键兼容 → 缺失不臆造；
 *   `unknown` = 不可判定（非终态，不压扁为 failed/completed/interrupted）；
 *   `terminal_resumable` 三态 true/false/null 保真（null 不解释为 true/false）。
 * - legacy 兼容投影边界：`SessionLifecycle` 的 `suspended`/`abnormal` 只接受顶层 legacy 路径输入，
 *   canonical `axes` 不产出/不接受 legacy 值（越域归 unknown 非终态）。
 */

/** 轴 A：每通道传输健康（§二 2.1 冻结枚举）。 */
export type TransportHealth = 'normal' | 'reconnecting' | 'abnormal' | 'disconnected_confirmed'

/**
 * 轴 B：每会话/run 生命周期（canonical 5 值 + legacy 兼容值 + unknown 不可判定哨兵）。
 *
 * - canonical 值 = `Lifecycle`（starting/running/completed/failed/interrupted）；
 * - `suspended` / `abnormal` 仅作 legacy 顶层兼容投影（canonical `axes` 不产出）；
 * - `unknown` = 不可判定（非终态；不得压扁为 failed/completed/interrupted）。
 */
export type SessionLifecycle =
  | 'starting'
  | 'running'
  | 'suspended'
  | 'abnormal'
  | 'completed'
  | 'failed'
  | 'interrupted'
  | 'unknown'

/**
 * 四轴 · 生命周期（会话 run 骨架，不含 suspended/stalled/abnormal）。
 * `SessionLifecycle` 为含旧 `suspended` / `abnormal` 的兼容并集；新投影以本类型为准。
 */
export type Lifecycle = 'starting' | 'running' | 'completed' | 'failed' | 'interrupted'

/** 四轴 · 进度子轴（仅 `lifecycle=running` 有意义）：active=推进 / suspended=合法等待 / stalled=真无进展。 */
export type Liveness = 'active' | 'suspended' | 'stalled'

/** 四轴 · 合法等待种类（仅 `liveness=suspended` 有意义）。 */
export type SuspendKind = 'task' | 'question' | 'io' | 'phase'

/** `terminal_resumable` 三态：true=可续 / false=用户显式 stop 永久不可续 / null=不可判定或 legacy 未回填。 */
export type TerminalResumable = boolean | null

/**
 * canonical `axes` 快照（`session_state_view` 1.4.0 `axes` 投影的最小子集 + 容错蛇形/驼峰键）。
 * 在场时优先于顶层 6 键；缺失字段保守归 null/unknown，不臆造。
 */
export interface CanonicalSessionAxes {
  lifecycle?: unknown
  liveness?: unknown
  suspend_kind?: unknown
  suspendKind?: unknown
  transport?: unknown
  terminal_resumable?: unknown
  terminalResumable?: unknown
  resumable?: unknown
  [key: string]: unknown
}

/** comm_health 四态（模块0 单一健康权威）。 */
export type CommState = 'healthy' | 'slow' | 'unknown' | 'dead'

/** 单通道 comm 信号的最小子集（`/healthz.comm.channels[*]`）。 */
export interface CommChannelSignal {
  state?: string | null
  reason?: string | null
  channel_id?: string | null
}

export type CommChannels = Record<string, CommChannelSignal | null | undefined>

/**
 * 会话主通道集合（默认 `cherry_to_bridge` + `bridge_to_kernel`）：
 * 二者构成「渲染层 ↔ 桥 ↔ 核」的根会话主通路。缺失的通道被跳过（未接线 ≠ 故障）。
 */
export const DEFAULT_SESSION_TRANSPORT_CHANNELS = [
  'cherry_to_bridge',
  'bridge_to_kernel'
] as const

const TRANSPORT_TERMINAL = new Set<string>(['completed', 'failed', 'interrupted'])

const isTransportHealth = (value: unknown): value is TransportHealth =>
  value === 'normal' ||
  value === 'reconnecting' ||
  value === 'abnormal' ||
  value === 'disconnected_confirmed'

const TRANSPORT_SEVERITY: Record<TransportHealth, number> = {
  normal: 0,
  reconnecting: 1,
  abnormal: 2,
  disconnected_confirmed: 3
}

/**
 * comm 四态 → TransportHealth 四值（§二 2.1 冻结确定性映射）。
 *
 * A1 承重：`unknown` → `abnormal`；越域/缺席输入保守归 `abnormal`——
 * **绝不**返回 `disconnected_confirmed`（未观测 ≠ 确认断开）。
 */
export function mapCommStateToTransport(state: unknown): TransportHealth {
  switch (state) {
    case 'healthy':
      return 'normal'
    case 'slow':
      return 'reconnecting'
    case 'dead':
      return 'disconnected_confirmed'
    case 'unknown':
    default:
      return 'abnormal'
  }
}

/**
 * 会话主通道聚合：取**在场**通道的最坏 TransportHealth。
 *
 * - 缺席通道跳过（未接线 ≠ 已断开）；
 * - 全部缺席 / 无输入 ⇒ `abnormal`（不可观测，非判死）；
 * - 已映射为 TransportHealth 的输入原样透传。
 */
export function aggregateTransportHealth(
  channels: CommChannels | undefined,
  channelIds: readonly string[] = DEFAULT_SESSION_TRANSPORT_CHANNELS
): TransportHealth {
  if (!channels || typeof channels !== 'object') return 'abnormal'
  let worst: TransportHealth | null = null
  for (const id of channelIds) {
    const signal = channels[id]
    if (!signal) continue
    const mapped = mapCommStateToTransport(signal.state)
    if (worst === null || TRANSPORT_SEVERITY[mapped] > TRANSPORT_SEVERITY[worst]) worst = mapped
  }
  return worst ?? 'abnormal'
}

/** 生命周期徽标文案。`interrupted` 携带可续性三态（§二 2.2）。 */
export function lifecycleLabel(lifecycle: SessionLifecycle, resumable?: boolean | null): string {
  switch (lifecycle) {
    case 'starting':
      return '启动'
    case 'running':
      return '运行中'
    case 'suspended':
      return '等待中（同步 task）'
    case 'abnormal':
      return '异常'
    case 'unknown':
      return '状态不明'
    case 'completed':
      return '完成'
    case 'failed':
      return '失败'
    case 'interrupted':
      if (resumable === true) return '中断（可续）'
      if (resumable === false) return '中断（不可续）'
      return '中断'
    default:
      // 越域输入：保守按 startup（非终态），不得伪造终态。
      return '启动'
  }
}

/** 传输标签文案。 */
export function transportLabel(transport: TransportHealth): string {
  switch (transport) {
    case 'normal':
      return '连接正常'
    case 'reconnecting':
      return '重连中'
    case 'abnormal':
      return '连接异常'
    case 'disconnected_confirmed':
      return '确认断开'
    default:
      return '连接异常'
  }
}

export interface SessionStatusInput {
  /** legacy/top-level 生命周期；`axes` 在场时由 axes 取代。 */
  lifecycle?: SessionLifecycle
  /** legacy 可续别名（仅 `interrupted` 有意义）；等价 `terminal_resumable`。 */
  resumable?: boolean | null
  /** canonical 三态可续（仅 `interrupted` 有意义）；snake_case 同义键兼容。 */
  terminalResumable?: boolean | null
  terminal_resumable?: boolean | null
  transport?: TransportHealth
  /** 四轴 additive：进度子轴（仅 `lifecycle=running` 有意义）；越域输入保守归 null。 */
  liveness?: Liveness | null
  /** 四轴 additive：合法等待种类（仅 `liveness=suspended` 有意义）；越域输入保守归 null。 */
  suspendKind?: SuspendKind | null
  suspend_kind?: SuspendKind | null
  /** canonical `axes` 快照（1.4.0）；在场优先于顶层键；缺失字段不臆造。 */
  axes?: CanonicalSessionAxes | null
  /**
   * 传输轴是否已取得真实观测（additive；缺省 true 保持旧行为）。
   * false = 首屏未观测/读取失败：不以传输轴产生横幅/降级（不伪造 normal，也不误报异常）。
   */
  transportObserved?: boolean
}

export interface SessionStatusView {
  lifecycleKind: SessionLifecycle
  lifecycleLabel: string
  /** 终态仅来自生命周期轴（run 显式事件）；传输永不产生终态。 */
  lifecycleTerminal: boolean
  transportKind: TransportHealth
  transportLabel: string
  /** 传输轴是否已取得真实观测（false = 未观测/检测中；UI 不得显示连接异常/连接正常）。 */
  transportObserved: boolean
  /** 非终态时的进度/传输/不可观测横幅；终态一律 null（终态徽标优先）。 */
  banner: string | null
  /** 是否存在传输/可观测性降级（用于视觉强调）。 */
  degraded: boolean
  canResume: boolean
  /** canonical 三态：仅 `interrupted` 有意义（true/false/null）；其余 lifecycle 恒 null。 */
  terminalResumable: TerminalResumable
  /** 四轴 additive：进度子轴投影（仅 `lifecycle=running` 且输入合法时非 null）。 */
  livenessKind: Liveness | null
  /** 四轴 additive：合法等待种类投影（仅 `liveness=suspended` 且输入合法时非 null）。 */
  suspendKind: SuspendKind | null
  /** 四轴 additive：等待种类中文标签（无合法 suspendKind 时 null，不伪造）。 */
  suspendLabel: string | null
}

interface ResolvedStatusAxes {
  lifecycle: SessionLifecycle
  liveness: Liveness | null
  suspendKind: SuspendKind | null
  transport: TransportHealth
  terminalResumable: TerminalResumable
}

const isRecord = (value: unknown): value is Record<string, unknown> =>
  value !== null && typeof value === 'object' && !Array.isArray(value)

const isCanonicalLifecycle = (value: unknown): value is Lifecycle =>
  value === 'starting' ||
  value === 'running' ||
  value === 'completed' ||
  value === 'failed' ||
  value === 'interrupted'

/**
 * canonical 轴解析（内部统一入口）：
 * 1. `axes` 在场 ⇒ 仅消费 axes（canonical 5 值；缺失/越域 ⇒ unknown/null，不回退顶层、不臆造）；
 * 2. 否则消费顶层 6 键（兼容 snake_case 与 camelCase；越域消费既有保守回退）；
 * 3. 规范化：liveness 仅 running；suspend_kind 仅 suspended；terminal_resumable 仅 interrupted；
 *    transport 越域/缺失 ⇒ abnormal（不可观测，绝不 disconnected_confirmed）。
 */
function resolveStatusAxes(input: SessionStatusInput | null | undefined): ResolvedStatusAxes {
  const raw: SessionStatusInput = isRecord(input) ? input : {}
  const rawAxes = isRecord(raw.axes) ? raw.axes : null
  const hasAxes = rawAxes !== null

  let lifecycle: SessionLifecycle
  if (hasAxes) {
    lifecycle = isCanonicalLifecycle(rawAxes!.lifecycle) ? rawAxes!.lifecycle : 'unknown'
  } else {
    lifecycle = isLifecycle(raw.lifecycle) ? raw.lifecycle : 'starting'
  }

  let liveness: Liveness | null = null
  if (lifecycle === 'running') {
    const rawLiveness = hasAxes ? rawAxes!.liveness : raw.liveness
    liveness = isLiveness(rawLiveness) ? rawLiveness : null
  }

  let suspendKind: SuspendKind | null = null
  if (lifecycle === 'running' && liveness === 'suspended') {
    const rawKind = hasAxes
      ? rawAxes!.suspend_kind !== undefined
        ? rawAxes!.suspend_kind
        : rawAxes!.suspendKind
      : raw.suspendKind !== undefined
        ? raw.suspendKind
        : raw.suspend_kind
    suspendKind = isSuspendKind(rawKind) ? rawKind : null
  }

  const rawTransport = hasAxes ? rawAxes!.transport : raw.transport
  const transport: TransportHealth = isTransportHealth(rawTransport) ? rawTransport : 'abnormal'

  // terminal_resumable 三态仅 lifecycle=interrupted 有意义。
  let terminalResumable: TerminalResumable = null
  if (lifecycle === 'interrupted') {
    if (hasAxes) {
      const axesValue =
        rawAxes!.terminal_resumable !== undefined
          ? rawAxes!.terminal_resumable
          : rawAxes!.terminalResumable !== undefined
            ? rawAxes!.terminalResumable
            : rawAxes!.resumable
      terminalResumable = typeof axesValue === 'boolean' ? axesValue : null
    } else if (raw.terminal_resumable !== undefined) {
      terminalResumable = typeof raw.terminal_resumable === 'boolean' ? raw.terminal_resumable : null
    } else if (raw.terminalResumable !== undefined) {
      terminalResumable = typeof raw.terminalResumable === 'boolean' ? raw.terminalResumable : null
    } else if (typeof raw.resumable === 'boolean') {
      terminalResumable = raw.resumable
    } else {
      terminalResumable = null
    }
  }

  return { lifecycle, liveness, suspendKind, transport, terminalResumable }
}

/**
 * 双轴联合显示（§二 2.3 冻结 join）。
 *
 * 关键：生命周期徽标**只**取生命周期轴；`transport` 只影响传输标签与横幅，
 * 即便 `disconnected_confirmed` 也不得把非终态生命周期渲染成 failed/dead（INV-3）。
 *
 * canonical 消费（2026-12-15）：
 * - `axes` 在场优先；顶层 6 键兼容；缺失不臆造；
 * - `liveness` 仅 `lifecycle=running` 有效，越域归 null；`suspendKind` 仅 `liveness=suspended` 有效；
 * - `terminal_resumable` 仅 `interrupted` 有意义（`canResume` = interrupted ∧ true；三态见 `terminalResumable`）；
 * - `unknown` = 不可判定（非终态，不压扁）；legacy `suspended`/`abnormal` 仅顶层兼容路径。
 */
export function computeSessionStatusView(input: SessionStatusInput): SessionStatusView {
  const resolved = resolveStatusAxes(input)
  const { lifecycle, liveness, suspendKind, transport, terminalResumable } = resolved
  const transportObserved = !(isRecord(input) && input.transportObserved === false)
  const lifecycleTerminal = TRANSPORT_TERMINAL.has(lifecycle)
  const canResume = lifecycle === 'interrupted' && terminalResumable === true
  const livenessKind: Liveness | null = liveness
  const suspendLabel: string | null = suspendKind ? suspendKindLabel(suspendKind) : null

  let banner: string | null = null
  if (!lifecycleTerminal) {
    const transportBanner = transportObserved ? transportBannerFor(transport) : null
    if (lifecycle === 'unknown') {
      // 不可判定：显式告知状态不明，绝不压扁为终态/失败（unknown≠dead）。
      banner = '状态不明（不可判定）'
    } else if (lifecycle === 'running') {
      // 进度横幅优先于传输横幅：合法等待不得被传输波动掩盖，也不得判卡死/失败。
      if (livenessKind === 'suspended') {
        banner = suspendLabel ? `等待中：${suspendLabel}` : '等待中'
      } else if (livenessKind === 'stalled') {
        banner = '无进展，即将收口为中断'
      } else {
        // active / 未提供 liveness：无新增进度横幅，回退原传输横幅（legacy 行为不变）。
        banner = transportBanner
      }
    } else {
      // legacy starting / suspended / abnormal：保持原传输/不可观测横幅语义。
      banner = transportBanner ?? (lifecycle === 'abnormal' ? '不可观测，恢复中…' : null)
    }
  }

  return {
    lifecycleKind: lifecycle,
    lifecycleLabel: lifecycleLabel(lifecycle, terminalResumable),
    lifecycleTerminal,
    transportKind: transport,
    transportLabel: transportLabel(transport),
    transportObserved,
    banner,
    degraded:
      (transportObserved && transport !== 'normal') || lifecycle === 'abnormal' || lifecycle === 'unknown',
    canResume,
    terminalResumable,
    livenessKind,
    suspendKind,
    suspendLabel
  }
}

function transportBannerFor(transport: TransportHealth): string | null {
  switch (transport) {
    case 'reconnecting':
      return '连接波动，正在重连…'
    case 'abnormal':
      return '连接异常，正在恢复…'
    case 'disconnected_confirmed':
      return '连接断开，重连中…'
    default:
      return null
  }
}

function suspendKindLabel(kind: SuspendKind): string {
  switch (kind) {
    case 'task':
      return '同步等待子任务'
    case 'question':
      return '等待人工确认'
    case 'io':
      return '等待外部 IO'
    case 'phase':
      return '阶段等待'
  }
}

const LIFECYCLE_VALUES: readonly SessionLifecycle[] = [
  'starting',
  'running',
  'suspended',
  'abnormal',
  'completed',
  'failed',
  'interrupted',
  'unknown'
]

function isLifecycle(value: unknown): value is SessionLifecycle {
  return typeof value === 'string' && (LIFECYCLE_VALUES as readonly string[]).includes(value)
}

const LIVENESS_VALUES: readonly Liveness[] = ['active', 'suspended', 'stalled']
const SUSPEND_KIND_VALUES: readonly SuspendKind[] = ['task', 'question', 'io', 'phase']

function isLiveness(value: unknown): value is Liveness {
  return typeof value === 'string' && (LIVENESS_VALUES as readonly string[]).includes(value)
}

function isSuspendKind(value: unknown): value is SuspendKind {
  return typeof value === 'string' && (SUSPEND_KIND_VALUES as readonly string[]).includes(value)
}
