/**
 * f43 P1：EurekaRuntimeManager —— 主进程唯一运行时协调器。
 *
 * 职责（EXECUTION_GUIDE §3–§6 / §12）：
 * - 单飞：key = `appInstanceId + configFingerprint`；prewarm 与 click 合并到同一 `operationId`；
 *   点击只提升优先级/请求 activation，不开第二份。
 * - 状态机：idle / prewarming / warming / prewarmed / engaging / ready / degraded / blocked / failed / cancelled。
 *   `warming`（2026-12-07 新增，add-only）= 暖机中（deadline 内、进程存活/有进度），非终态；UI 显示"暖机中"而非 X。
 * - 幂等：每步 memo；已 ready 直接返回；configFingerprint 变化只失效 owned（shared 由 provider 决定 attach/reload，不 kill）。
 * - 事件：主进程写 `eureka-runtime-event/v0.1` JSONL，字段逐字对齐 P0（`runtime_events.py` / `EVENT_CONTRACT.md`）；UI 只读、不补绿。
 * - 资源门：`avail >= 6144MB`；步骤间 `setImmediate` 让出。
 * - 取消：`AbortSignal` 只取消等待/前端；不杀已 owned 的进程；下次点击复用。
 * - provider：显式定义 kernel/bridge provider 接口（P2a/P2b 实现）；P1 默认 provider 一律
 *   `provider_not_implemented` → `blocked`（**不以 prokaryon skip 当启动**）。
 * - `ready` 判据 = activation ok + governance ok，且 governance 必须 `handshake && firstPromptAccepted`。
 * - 默认回滚：`EUREKA_LAZY_RUNTIME` 缺省关闭 = 当前一步全栈行为不变；本 manager 不介入。
 *
 * IPC：`eureka-runtime:ensure/status/events`（字面量通道，先例 `EurekaLocalModelService`；
 * 不写 `packages/shared/IpcChannel.*`、不写 `public/`）。
 *
 * 变更档：.trae/documents/20261203_模块0_f43P1运行时协调器.md
 */
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { loggerService } from '@logger'
import { ipcMain } from 'electron'

const logger = loggerService.withContext('EurekaRuntimeManager')

// ---------------------------------------------------------------------------
// 冻结常量 / 契约
// ---------------------------------------------------------------------------

export const EUREKA_RUNTIME_EVENT_SCHEMA = 'eureka-runtime-event/v0.1'

/** 内部 IPC 通道（字面量，与 preload/index.ts 同值；不复用 IpcChannel.ts/.js）。 */
export const EUREKA_RUNTIME_CHANNELS = {
  ensure: 'eureka-runtime:ensure',
  status: 'eureka-runtime:status',
  events: 'eureka-runtime:events',
  identity: 'eureka-runtime:identity'
} as const

export const RESOURCE_GATE_MB = 3072
export const RESOURCE_WARN_MB = 6144

export const EUREKA_RUNTIME_STATUSES = ['started', 'ok', 'fail', 'skip', 'degraded'] as const
export type RuntimeEventStatus = (typeof EUREKA_RUNTIME_STATUSES)[number]

export const EUREKA_RUNTIME_EVENT_TYPES = [
  'run',
  'chatbox_ready',
  'window_visible',
  'prewarm_started',
  'prewarm_step',
  'prewarm_done',
  'prewarm_degraded',
  'prewarm_skipped',
  'eureka_engage_started',
  'eureka_step',
  'eureka_ready',
  'eureka_hydrated',
  'eureka_error',
  'eureka_cancelled'
] as const
export type RuntimeEventType = (typeof EUREKA_RUNTIME_EVENT_TYPES)[number]

export type RuntimeTrigger = 'prewarm' | 'click' | 'retry' | 'boot'
export type Priority = 'background' | 'foreground'
export type RuntimeState =
  | 'idle'
  | 'prewarming'
  /** 暖机中：deadline 内、进程存活/有进度。非终态，UI 显示"暖机中"而非失败。 */
  | 'warming'
  | 'prewarmed'
  | 'engaging'
  | 'ready'
  | 'degraded'
  | 'blocked'
  | 'failed'
  | 'cancelled'

export type StepName = 'kernel' | 'bridge' | 'api' | 'models' | 'agent' | 'activation' | 'governance'
export const RUNTIME_STEPS: readonly StepName[] = [
  'kernel',
  'bridge',
  'api',
  'models',
  'agent',
  'activation',
  'governance'
]
export const PREWARM_STEPS: readonly StepName[] = ['kernel', 'bridge', 'api', 'models', 'agent']
export const ACTIVATION_STEPS: readonly StepName[] = ['activation', 'governance']

export type StepStatus = 'pending' | 'running' | 'warming' | 'ok' | 'skipped' | 'degraded' | 'failed'

export interface StepResult {
  status: StepStatus
  startedAt?: number
  endedAt?: number
  durationMs?: number
  detail?: string
  evidenceRef?: string
  errorCode?: string
}

export interface RuntimeHandleError {
  code: string
  message: string
  /** 冻结字段名（EXECUTION_GUIDE §5）——承载发生步骤/栈标签。 */
  sack: string
  retryable: boolean
}

/** 资源门分级警告（2026-12-19 人类裁决）：3072MB ≤ avail < 6144MB 不阻断，显式提醒。 */
export interface RuntimeHandleWarning {
  code: 'resource_tight'
  message: string
  availableMemoryMb: number
  totalMemoryMb?: number
  warnBelowMb: number
  blockBelowMb: number
}

export interface RuntimeHandle {
  operationId: string
  state: RuntimeState
  steps: Record<StepName, StepResult>
  handles: { kernelBaseUrl?: string; bridgeBaseUrl?: string; agentId?: string }
  timings: Record<string, number>
  error?: RuntimeHandleError
  warning?: RuntimeHandleWarning
}

export interface EnsureEurekaRuntimeOptions {
  trigger: RuntimeTrigger
  requestId: string
  appInstanceId: string
  configFingerprint: string
  priority?: Priority
  deadlineMs?: number
  allowColdStart?: boolean
  abortSignal?: AbortSignal
}

export interface RuntimeEventRecord {
  schema: typeof EUREKA_RUNTIME_EVENT_SCHEMA
  run_id: string
  seq: number
  ts: string
  elapsed_ms: number
  event: RuntimeEventType
  phase_id: string
  status: RuntimeEventStatus
  detail: string
  evidence_ref: string[]
  terminal: boolean
  error_code?: string
  degraded?: boolean
  degraded_reasons?: string[]
  [extra: string]: unknown
}

export interface RuntimeEventSink {
  emit(event: RuntimeEventRecord): void
}

// ---------------------------------------------------------------------------
// Provider 接口（P2a/P2b 实现真实 kernel/bridge）
// ---------------------------------------------------------------------------

/**
 * 暖机进度（P2 provider → manager 的只读上报，不改变终态语义）。
 * 仅在 provider 仍在等待物理进程就绪时调用；不得把 warming 当作 ok。
 */
export interface RuntimeStepProgress {
  /** 固定 'warming'；保留字段便于消费方断言语义。 */
  phase: 'warming'
  detail: string
  /** 进程存活 / 有可达进度证据；false 或缺省表示仅"等待中"。 */
  warming?: boolean
  /** 结构化进度（如核 pool.n_current/n_target、bridge 端口/pid）。 */
  info?: Record<string, unknown>
  handles?: { kernelBaseUrl?: string; bridgeBaseUrl?: string; agentId?: string }
}

export interface StepContext {
  operationId: string
  trigger: RuntimeTrigger
  priority: Priority
  appInstanceId: string
  configFingerprint: string
  signal: AbortSignal
  handles: { kernelBaseUrl?: string; bridgeBaseUrl?: string; agentId?: string }
  /**
   * f43 robustness3：是否允许 provider 冷启动物理进程。
   * 由 `EnsureEurekaRuntimeOptions.allowColdStart` 透传（prewarm/click）；未显式给出时
   * 保持 undefined，provider 回退 deps/env（向后兼容）。
   */
  allowColdStart?: boolean
  /**
   * 暖机进度上报（可选）。provider 在 deadline 内轮询时调用，manager 据此把步骤/操作
   * 标为 `warming`（非失败）；只有 provider 最终返回 failed 或超 deadline 才失败。
   */
  onProgress?: (progress: RuntimeStepProgress) => void
}

export interface StepOutcome {
  status: 'ok' | 'skipped' | 'degraded' | 'failed'
  detail?: string
  evidenceRef?: string
  errorCode?: string
  retryable?: boolean
  handles?: { kernelBaseUrl?: string; bridgeBaseUrl?: string; agentId?: string }
  /** governance 步骤必须显式声明；两者都为 true 才可判 ready。 */
  handshake?: boolean
  firstPromptAccepted?: boolean
}

export interface RuntimeStepProvider {
  readonly id: string
  ensure(ctx: StepContext): Promise<StepOutcome>
  /** 配置指纹变化 / 释放时调用；shared attach 的 provider 应自行 no-op（不 kill 共享核/桥）。 */
  disposeOwned?(): void | Promise<void>
}

export interface KernelRuntimeProvider extends RuntimeStepProvider {
  readonly kind: 'kernel'
}
export interface BridgeRuntimeProvider extends RuntimeStepProvider {
  readonly kind: 'bridge'
}

export interface RuntimeProviders {
  kernel: KernelRuntimeProvider
  bridge: BridgeRuntimeProvider
  api: RuntimeStepProvider
  models: RuntimeStepProvider
  agent: RuntimeStepProvider
  activation: RuntimeStepProvider
  governance: RuntimeStepProvider
}

// ---------------------------------------------------------------------------
// 环境开关 / 回退（§12）
// ---------------------------------------------------------------------------

export type RuntimeTarget = 'chatbox' | 'eureka' | 'full'

export interface RuntimeFlags {
  lazy: boolean
  target: RuntimeTarget
  prewarm: boolean
  bridgeOnDemand: boolean
  kernelOnDemand: boolean
}

function isOn(value: string | undefined): boolean {
  const v = (value ?? '').trim().toLowerCase()
  return v === '1' || v === 'true' || v === 'on' || v === 'yes'
}

function isOff(value: string | undefined): boolean {
  const v = (value ?? '').trim().toLowerCase()
  return v === '0' || v === 'false' || v === 'off' || v === 'no'
}

/** `EUREKA_LAZY_RUNTIME` 缺省关闭（= 当前一步全栈行为不变）。 */
export function isLazyRuntimeEnabled(env: Record<string, string | undefined> = process.env): boolean {
  return isOn(env.EUREKA_LAZY_RUNTIME)
}

export function resolveRuntimeFlags(env: Record<string, string | undefined> = process.env): RuntimeFlags {
  const rawTarget = (env.EUREKA_TARGET ?? 'full').trim().toLowerCase()
  const target: RuntimeTarget = rawTarget === 'chatbox' || rawTarget === 'eureka' ? rawTarget : 'full'
  return {
    lazy: isLazyRuntimeEnabled(env),
    target,
    // prewarm / on-demand 缺省开启（仅在 lazy 开启时才有意义）；显式 =0 回退。
    prewarm: !isOff(env.EUREKA_PREWARM),
    bridgeOnDemand: !isOff(env.EUREKA_BRIDGE_ON_DEMAND),
    kernelOnDemand: !isOff(env.EUREKA_KERNEL_ON_DEMAND)
  }
}

// ---------------------------------------------------------------------------
// 冷启动产品化判定（dev 恒允许；packaged 以随带运行时探测为准）
// ---------------------------------------------------------------------------

export interface BundledRuntimeProbe {
  available: boolean
  runtimeRoot?: string
  python?: string
  modulesRoot?: string
  detail?: string
}

/**
 * 探测随带运行时（packaged 用）：`<EUREKA_RUNTIME_ROOT>/python/...` + `modules/模块0_核适配层`。
 * 纯函数（exists/platform 可注入），供 index.ts 与单测共用。dev 不依赖本函数。
 */
export function detectBundledRuntime(
  env: Record<string, string | undefined>,
  exists: (filePath: string) => boolean,
  platform: NodeJS.Platform = process.platform
): BundledRuntimeProbe {
  const runtimeRoot = (env.EUREKA_RUNTIME_ROOT ?? '').trim()
  const explicitModules = (env.EUREKA_MODULES_DIR ?? '').trim()
  const modulesRoot = explicitModules || (runtimeRoot ? path.join(runtimeRoot, 'modules') : '')
  const python =
    (env.EUREKA_KERNEL_PYTHON ?? '').trim() ||
    (env.EUREKA_BRIDGE_PYTHON ?? '').trim() ||
    (env.EUREKA_PYTHON ?? '').trim() ||
    (runtimeRoot
      ? path.join(runtimeRoot, 'python', platform === 'win32' ? 'python.exe' : path.join('bin', 'python3'))
      : '')

  if (!runtimeRoot && !explicitModules) {
    return { available: false, detail: 'EUREKA_RUNTIME_ROOT missing (packaged runtime not bundled)' }
  }
  if (!python) return { available: false, detail: 'bundled python path unresolved' }
  if (!exists(python)) return { available: false, detail: `bundled python missing: ${python}`, python, modulesRoot }
  if (!modulesRoot) return { available: false, detail: 'bundled modules root unresolved', python }
  const moduleDir = path.join(modulesRoot, '模块0_核适配层')
  if (!exists(moduleDir)) {
    return { available: false, detail: `bundled kernel modules missing: ${moduleDir}`, python, modulesRoot }
  }
  return { available: true, runtimeRoot: runtimeRoot || undefined, python, modulesRoot }
}

/**
 * 冷启动许可：dev 恒允许；packaged 以随带运行时可用为准。
 * 若 packaged 且运行时不可用，provider 会以 `packaged_runtime_missing` 精确失败（不假绿）。
 */
export function resolveAllowColdStart(input: {
  isPackaged: boolean
  bundledRuntimeAvailable: boolean
}): boolean {
  return !input.isPackaged || input.bundledRuntimeAvailable
}

// ---------------------------------------------------------------------------
// 单飞 identity（P5b：主进程权威，prewarm 与 click 必须落到同一 key）
// ---------------------------------------------------------------------------

export interface RuntimeIdentity {
  appInstanceId: string
  configFingerprint: string
}

/**
 * 主进程权威 identity：prewarm（index.ts）与 click（IPC ensure）都必须由此派生，
 * 否则 renderer/localStorage 与主进程各算一套 → 单飞 key 不等 → 点击另起 operation。
 * 只依赖 env（两侧同源），不含 renderer 侧随机值；env 变化即指纹变化（仅失效 owned，不 kill shared）。
 */
export function resolveRuntimeIdentity(env: Record<string, string | undefined> = process.env): RuntimeIdentity {
  const appInstanceId = (env.EUREKA_RUNTIME_TAG ?? '').trim() || `app-${process.pid}`
  const configFingerprint = [
    env.EUREKA_KERNEL_BASE_URL ?? '',
    env.EUREKA_BRIDGE_BASE_URL ?? '',
    env.EUREKA_TARGET ?? '',
    env.EUREKA_RUNTIME_CONFIG_VERSION ?? 'v1'
  ].join('|')
  return { appInstanceId, configFingerprint }
}

/**
 * 把调用方（renderer）给的 identity 归一化为主进程权威值，保证 prewarm/click 合并同一 operation。
 * 纯函数：便于单测红先证（变异为原样返回 → 两 key → 两 operationId）。
 */
export function canonicalizeEnsureOptions(
  opts: EnsureEurekaRuntimeOptions,
  env: Record<string, string | undefined> = process.env
): EnsureEurekaRuntimeOptions {
  const identity = resolveRuntimeIdentity(env)
  return { ...opts, appInstanceId: identity.appInstanceId, configFingerprint: identity.configFingerprint }
}

// ---------------------------------------------------------------------------
// 事件写者（JSONL，fail-open）
// ---------------------------------------------------------------------------

export interface JsonlEventSinkOptions {
  dir: string
  runId: string
  tag: string
}

export function createJsonlEventSink(options: JsonlEventSinkOptions): RuntimeEventSink {
  const { dir, runId, tag } = options
  let ready = false
  const ensureReady = (): void => {
    if (ready) return
    try {
      fs.mkdirSync(dir, { recursive: true })
      const currentPath = path.join(dir, 'current.json')
      const tmp = `${currentPath}.tmp`
      fs.writeFileSync(
        tmp,
        JSON.stringify(
          {
            schema: EUREKA_RUNTIME_EVENT_SCHEMA,
            run_id: runId,
            tag,
            events: path.join(dir, `${runId}.jsonl`).replace(/\\/g, '/'),
            producer_pid: process.pid,
            created_at: new Date().toISOString()
          },
          null,
          2
        ),
        'utf8'
      )
      fs.renameSync(tmp, currentPath)
      ready = true
    } catch (error) {
      logger.warn('runtime event sink 初始化失败（fail-open，不阻断）', { error: errMsg(error) })
    }
  }
  const eventsPath = path.join(dir, `${runId}.jsonl`)
  return {
    emit(event: RuntimeEventRecord): void {
      try {
        ensureReady()
        fs.appendFileSync(eventsPath, `${JSON.stringify(event)}\n`, 'utf8')
      } catch (error) {
        logger.warn('runtime event 写入失败（fail-open，不阻断）', { error: errMsg(error) })
      }
    }
  }
}

/** 主进程默认落点：env `EUREKA_RUNTIME_EVENT_DIR` 覆盖，否则系统临时目录（dev 证据由 start_dev/适配器另行注入）。 */
export function createDefaultEventSink(tag: string, runId: string): RuntimeEventSink {
  const dir = process.env.EUREKA_RUNTIME_EVENT_DIR || path.join(os.tmpdir(), 'eureka-runtime-events', tag)
  return createJsonlEventSink({ dir, runId, tag })
}

// ---------------------------------------------------------------------------
// 默认 provider（P1：接口占位，真实启动留 P2a/P2b）
// ---------------------------------------------------------------------------

export function createUnavailableProviders(detail?: string): RuntimeProviders {
  const reason = detail ?? 'provider not implemented in P1; P2a/P2b will wire real kernel/bridge'
  const make = (id: StepName): RuntimeStepProvider => ({
    id,
    ensure: () =>
      Promise.resolve({
        status: 'failed' as const,
        errorCode: 'provider_not_implemented',
        detail: `${id}: ${reason}`,
        retryable: false
      })
  })
  return {
    kernel: { ...make('kernel'), kind: 'kernel' },
    bridge: { ...make('bridge'), kind: 'bridge' },
    api: make('api'),
    models: make('models'),
    agent: make('agent'),
    activation: make('activation'),
    governance: make('governance')
  }
}

// ---------------------------------------------------------------------------
// P5：activation / governance 真实 provider（注入式；生产 deps 由 index.ts 提供）
// ---------------------------------------------------------------------------

export interface ActivationProviderDeps {
  /** 等待延后主进程服务就绪（api/agents/channels）。 */
  awaitReady?: () => Promise<void>
  /** 解析 eureka agent；返回 agentId 即激活成功。 */
  resolveAgent: () => Promise<{ agentId?: string; detail?: string }>
}

/**
 * activation：延后主进程服务就绪 + 解析 eureka agent。
 * 缺 agent → degraded（不 ready）；服务失败 → failed。**不伪造** ok。
 */
export function createActivationRuntimeProvider(deps: ActivationProviderDeps): RuntimeStepProvider {
  return {
    id: 'activation',
    async ensure() {
      if (deps.awaitReady) {
        try {
          await deps.awaitReady()
        } catch (error) {
          return {
            status: 'failed',
            errorCode: 'deferred_services_failed',
            detail: `activation: deferred main services failed: ${errMsg(error)}`,
            retryable: true
          }
        }
      }
      try {
        const resolved = await deps.resolveAgent()
        if (resolved.agentId) {
          return {
            status: 'ok',
            detail: `eureka agent active (${resolved.agentId})`,
            handles: { agentId: resolved.agentId },
            evidenceRef: `activation:agent:${resolved.agentId}`
          }
        }
        return {
          status: 'degraded',
          errorCode: 'no_eureka_agent',
          detail: resolved.detail ?? 'no eureka agent resolved after bootstrap',
          retryable: true
        }
      } catch (error) {
        return {
          status: 'failed',
          errorCode: 'activation_failed',
          detail: `activation: resolve agent threw: ${errMsg(error)}`,
          retryable: true
        }
      }
    }
  }
}

export interface GovernanceProviderDeps {
  /** 治理握手（真实：madoka 单一状态源 enabled + 治理层健康）。 */
  handshake: (signal?: AbortSignal) => Promise<{ ok: boolean; detail?: string }>
  /** 首 prompt 受理（真实：桥 create session + send prompt 2xx）。 */
  firstPrompt: (signal?: AbortSignal) => Promise<{ accepted: boolean; detail?: string }>
}

/**
 * governance：handshake + firstPrompt 双真才 ok，并显式置 handshake/firstPromptAccepted；
 * 任一失败 → degraded（manager 会因 flags 不全再硬化，绝不假 ready）。
 */
export function createGovernanceRuntimeProvider(deps: GovernanceProviderDeps): RuntimeStepProvider {
  return {
    id: 'governance',
    async ensure(ctx) {
      let hs: { ok: boolean; detail?: string }
      try {
        hs = await deps.handshake(ctx?.signal)
      } catch (error) {
        return {
          status: 'failed',
          errorCode: 'governance_handshake_threw',
          detail: `governance handshake threw: ${errMsg(error)}`,
          retryable: true
        }
      }
      if (!hs.ok) {
        return {
          status: 'degraded',
          errorCode: 'governance_handshake_failed',
          detail: hs.detail ?? 'governance handshake not ok',
          retryable: true
        }
      }
      let fp: { accepted: boolean; detail?: string }
      try {
        fp = await deps.firstPrompt(ctx?.signal)
      } catch (error) {
        return {
          status: 'degraded',
          errorCode: 'first_prompt_threw',
          detail: `first prompt probe threw: ${errMsg(error)}`,
          retryable: true
        }
      }
      if (!fp.accepted) {
        return {
          status: 'degraded',
          errorCode: 'first_prompt_rejected',
          detail: fp.detail ?? 'first prompt not accepted',
          retryable: true
        }
      }
      return {
        status: 'ok',
        detail: `governance handshake + first prompt accepted (${fp.detail ?? 'accepted'})`,
        handshake: true,
        firstPromptAccepted: true,
        evidenceRef: 'governance:handshake+firstPrompt'
      }
    }
  }
}

// ---------------------------------------------------------------------------
// 内部辅助
// ---------------------------------------------------------------------------

function errMsg(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

function emptySteps(): Record<StepName, StepResult> {
  const steps = {} as Record<StepName, StepResult>
  for (const name of RUNTIME_STEPS) steps[name] = { status: 'pending' }
  return steps
}

function cloneSteps(steps: Record<StepName, StepResult>): Record<StepName, StepResult> {
  const out = {} as Record<StepName, StepResult>
  for (const name of RUNTIME_STEPS) out[name] = { ...steps[name] }
  return out
}

function blockedErrorCodes(): Set<string> {
  return new Set([
    'resource_gate',
    'resource_gate_unmeasurable',
    'packaged_runtime_missing',
    'auth',
    'port_unavailable',
    'provider_not_implemented',
    'provider_unavailable'
  ])
}

function toStepStatus(status: StepOutcome['status']): StepStatus {
  if (status === 'skipped') return 'skipped'
  if (status === 'degraded') return 'degraded'
  if (status === 'failed') return 'failed'
  return 'ok'
}

function stepEventStatus(status: StepStatus): RuntimeEventStatus {
  if (status === 'ok') return 'ok'
  if (status === 'skipped') return 'skip'
  if (status === 'degraded') return 'degraded'
  if (status === 'failed') return 'fail'
  // warming 是进度态：事件层沿用既有 'started'，另以 extra.warming 标出，契约 add-only。
  return 'started'
}

interface PhaseResult {
  blocked?: boolean
  failed?: boolean
  degraded?: boolean
  cancelled?: boolean
  step?: StepName
  error?: RuntimeHandleError
  /** f43 robustness3：prewarm 精确降级原因（step:errorCode），供 UI 显示真实步骤。 */
  degradedReasons?: string[]
}

interface RuntimeWaiter {
  kind: 'prewarm' | 'engage'
  resolve: (handle: RuntimeHandle) => void
}

interface ResourceGateResult {
  ok: boolean
  code: string
  message: string
  avail: number | null
  warning?: RuntimeHandleWarning
}

interface InternalOperation {
  operationId: string
  key: string
  appInstanceId: string
  configFingerprint: string
  handle: RuntimeHandle
  priority: Priority
  lastTrigger: RuntimeTrigger
  /** f43 robustness3：由 ensure 选项透传给 provider（undefined = provider 回退 deps/env）。 */
  allowColdStart?: boolean
  prewarmRequested: boolean
  activationRequested: boolean
  prewarmComplete: boolean
  activationAttempted: boolean
  engagingStarted: boolean
  cancelled: boolean
  running: boolean
  disposed: boolean
  waiters: RuntimeWaiter[]
  abortCleanups: Array<() => void>
  abortController: AbortController
}

export interface EurekaRuntimeManagerDeps {
  providers?: RuntimeProviders
  eventSink?: RuntimeEventSink
  getAvailableMemoryMb?: () => number | null
  getTotalMemoryMb?: () => number | null
  yieldToEventLoop?: () => Promise<void>
  now?: () => number
  generateOperationId?: () => string
  generateRunId?: (tag: string) => string
  env?: () => Record<string, string | undefined>
  logger?: { info: (m: string, meta?: Record<string, unknown>) => void; warn: (m: string, meta?: Record<string, unknown>) => void; error: (m: string, meta?: Record<string, unknown>) => void }
  resourceGateMb?: number
  resourceWarnMb?: number
  eventsCap?: number
  tag?: string
}

export type EurekaRuntimeIpcEnvelope<T> = { success: true; data: T } | { success: false; error: string }

// ---------------------------------------------------------------------------
// 协调器
// ---------------------------------------------------------------------------

export class EurekaRuntimeManager {
  private providers: RuntimeProviders
  private readonly eventSink: RuntimeEventSink | undefined
  private readonly getAvailableMemoryMb: () => number | null
  private readonly getTotalMemoryMb: () => number | null
  private readonly yieldToEventLoop: () => Promise<void>
  private readonly nowFn: () => number
  private readonly generateOperationId: () => string
  private readonly generateRunId: (tag: string) => string
  private readonly envFn: () => Record<string, string | undefined>
  private readonly log: NonNullable<EurekaRuntimeManagerDeps['logger']>
  private readonly resourceGateMb: number
  private readonly resourceWarnMb: number
  private readonly eventsCap: number
  private readonly tag: string

  private readonly ops = new Map<string, InternalOperation>()
  private readonly latestByApp = new Map<string, string>()
  private readonly recentEvents: RuntimeEventRecord[] = []
  private seq = 0
  private runId: string | null = null
  private runStartedAt = 0
  private sink: RuntimeEventSink | null = null
  private opCounter = 0
  private handlersRegistered = false

  constructor(deps: EurekaRuntimeManagerDeps = {}) {
    this.providers = deps.providers ?? createUnavailableProviders()
    this.eventSink = deps.eventSink
    this.getAvailableMemoryMb = deps.getAvailableMemoryMb ?? defaultAvailableMemoryMb
    this.getTotalMemoryMb = deps.getTotalMemoryMb ?? defaultTotalMemoryMb
    this.yieldToEventLoop = deps.yieldToEventLoop ?? defaultYield
    this.nowFn = deps.now ?? (() => Date.now())
    this.generateOperationId =
      deps.generateOperationId ?? (() => `op_${this.nowFn().toString(36)}_${(this.opCounter += 1).toString(36)}`)
    this.tag = deps.tag ?? (deps.env?.().EUREKA_RUNTIME_TAG ?? process.env.EUREKA_RUNTIME_TAG ?? 'main')
    this.generateRunId = deps.generateRunId ?? defaultRunId
    this.envFn = deps.env ?? (() => process.env)
    this.log = deps.logger ?? (logger as unknown as NonNullable<EurekaRuntimeManagerDeps['logger']>)
    this.resourceGateMb = deps.resourceGateMb ?? RESOURCE_GATE_MB
    this.resourceWarnMb = deps.resourceWarnMb ?? RESOURCE_WARN_MB
    this.eventsCap = deps.eventsCap ?? 512
  }

  // -- 公开入口 ------------------------------------------------------------
  /**
   * P3 接线（2026-12-03）：注入/覆盖 provider。默认 `createUnavailableProviders()` 占位；
   * P3 在 lazy 模式下注入 P2 kernel/bridge，并以「等待延后主进程服务」的委托 provider
   * 覆盖 api/models/agent。仅接线，不改单飞/幂等/资源门语义。
   */
  setProviders(providers: Partial<RuntimeProviders>): void {
    Object.assign(this.providers, providers)
  }

  ensureEurekaRuntime(opts: EnsureEurekaRuntimeOptions): Promise<RuntimeHandle> {
    if (!isLazyRuntimeEnabled(this.envFn())) {
      return Promise.resolve(this.disabledHandle(opts))
    }
    if (!opts || !opts.appInstanceId || !opts.configFingerprint) {
      return Promise.resolve({
        operationId: '',
        state: 'blocked',
        steps: emptySteps(),
        handles: {},
        timings: {},
        error: { code: 'invalid_options', message: 'appInstanceId/configFingerprint required', sack: 'ensure', retryable: false }
      })
    }

    const key = `${opts.appInstanceId}::${opts.configFingerprint}`
    let op = this.ops.get(key)

    // retry on a settled failed/blocked op → 新 operation
    if (op && opts.trigger === 'retry' && (op.handle.state === 'failed' || op.handle.state === 'blocked')) {
      this.invalidateOwned(op)
      this.ops.delete(key)
      op = undefined
    }

    if (op && op.handle.state === 'ready' && !op.cancelled) {
      this.linkAbort(op, opts.abortSignal)
      return Promise.resolve(this.snapshot(op))
    }

    if (!op) {
      this.invalidateOtherKeys(opts.appInstanceId, key)
      op = this.createOperation(opts, key)
      this.ops.set(key, op)
      this.latestByApp.set(opts.appInstanceId, key)
    }

    op.lastTrigger = opts.trigger
    if (opts.priority) op.priority = opts.priority
    if (typeof opts.allowColdStart === 'boolean') op.allowColdStart = opts.allowColdStart
    if (opts.trigger === 'click' || opts.trigger === 'retry') op.activationRequested = true
    if (opts.trigger === 'prewarm' || opts.trigger === 'boot') op.prewarmRequested = true
    this.linkAbort(op, opts.abortSignal)

    if (op.cancelled) return Promise.resolve(this.snapshot(op))

    // 幂等：预热已完成且无新的 activation 要求 → 直接回快照。
    if (op.prewarmComplete && !op.activationRequested) {
      return Promise.resolve(this.snapshot(op))
    }

    const kind: RuntimeWaiter['kind'] = op.activationRequested ? 'engage' : 'prewarm'
    const waiter = new Promise<RuntimeHandle>((resolve) => op!.waiters.push({ kind, resolve }))
    void this.drive(op)
    return waiter
  }

  /** 渲染层首屏可交互信号（主进程 owner）。 */
  recordChatboxReady(input?: { tsRenderer?: string; elapsedMs?: number }): void {
    if (!isLazyRuntimeEnabled(this.envFn())) return
    this.ensureRun()
    const extra: Record<string, unknown> = {}
    if (input?.tsRenderer) extra.ts_renderer = input.tsRenderer
    this.emitEvent(
      'chatbox_ready',
      'chatbox',
      'ok',
      'chatbox 首屏可交互（honest first-screen probe）',
      ['probe:first-screen'],
      { extra, elapsed_ms: input?.elapsedMs }
    )
  }

  /** f43 无缝交接：chatbox_ready 后主窗口已真实 show/focus（消除 splash→chatbox 空档）。 */
  recordWindowVisible(input?: { detail?: string }): void {
    if (!isLazyRuntimeEnabled(this.envFn())) return
    this.ensureRun()
    this.emitEvent(
      'window_visible',
      'chatbox',
      'ok',
      input?.detail ?? '主窗口已显示并聚焦',
      ['probe:window-visible']
    )
  }

  status(appInstanceId?: string): RuntimeHandle {
    let op: InternalOperation | undefined
    if (appInstanceId) {
      const key = this.latestByApp.get(appInstanceId)
      op = key ? this.ops.get(key) : undefined
    } else {
      for (const candidate of this.ops.values()) op = candidate
    }
    return op ? this.snapshot(op) : this.idleHandle()
  }

  /**
   * f48 C1（M4）只读描述：解析后的 kernel/bridge baseUrl（来自当前 operation handles）。
   * 仅供 census / orchestrator 读取，不改生命周期语义。
   */
  resolvedUrl(): { kernelBaseUrl?: string; bridgeBaseUrl?: string } {
    const handle = this.status()
    const out: { kernelBaseUrl?: string; bridgeBaseUrl?: string } = {}
    if (handle.handles.kernelBaseUrl) out.kernelBaseUrl = handle.handles.kernelBaseUrl
    if (handle.handles.bridgeBaseUrl) out.bridgeBaseUrl = handle.handles.bridgeBaseUrl
    return out
  }

  /**
   * f48 C1（M4）只读描述：当前 operation 的 appInstanceId / state / handles 快照。
   * owned/shared 归属由 `EurekaInstanceCensus` 结合 state/runtime_ports 计算，此处不伪造。
   */
  describeOwnership(): {
    appInstanceId: string
    operationId: string
    state: RuntimeState
    handles: { kernelBaseUrl?: string; bridgeBaseUrl?: string; agentId?: string }
  } {
    const identity = this.identity()
    const handle = this.status()
    return {
      appInstanceId: identity.appInstanceId,
      operationId: handle.operationId,
      state: handle.state,
      handles: { ...handle.handles }
    }
  }

  /** 主进程权威 identity（prewarm 与 click 共用；renderer 可经 IPC 读取以对齐 status 轮询）。 */
  identity(): RuntimeIdentity {
    return resolveRuntimeIdentity(this.envFn())
  }

  events(limit?: number): RuntimeEventRecord[] {
    if (typeof limit === 'number' && Number.isFinite(limit) && limit >= 0) {
      return this.recentEvents.slice(Math.max(0, this.recentEvents.length - Math.floor(limit)))
    }
    return [...this.recentEvents]
  }

  /** 收口：释放 owned（shared 由 provider 决定是否动作），并写 run terminal。 */
  async shutdown(): Promise<void> {
    for (const op of this.ops.values()) await this.disposeOwned(op)
    this.ops.clear()
    this.latestByApp.clear()
    if (this.runId && !this.terminalSent) {
      this.emitEvent('run', 'run', 'ok', 'run closeout', ['runtime:closeout'], { terminal: true })
    }
  }

  registerIpcHandlers(): void {
    if (this.handlersRegistered) return
    this.handlersRegistered = true
    ipcMain.handle(EUREKA_RUNTIME_CHANNELS.ensure, (_event, opts: EnsureEurekaRuntimeOptions) =>
      this.envelope(() => this.ensureEurekaRuntime(canonicalizeEnsureOptions(opts, this.envFn())))
    )
    ipcMain.handle(EUREKA_RUNTIME_CHANNELS.status, (_event, appInstanceId?: string) =>
      this.ok(this.status(appInstanceId))
    )
    ipcMain.handle(EUREKA_RUNTIME_CHANNELS.events, (_event, limit?: number) => this.ok(this.events(limit)))
    ipcMain.handle(EUREKA_RUNTIME_CHANNELS.identity, () => this.ok(this.identity()))
  }

  // -- 事件 ----------------------------------------------------------------
  private terminalSent = false

  private ensureRun(): void {
    if (this.runId) return
    this.runStartedAt = this.nowFn()
    this.runId = this.generateRunId(this.tag)
    this.emitEvent('run', 'run', 'started', `run started tag=${this.tag}`, [`producer:${this.tag}`])
  }

  private getSink(): RuntimeEventSink {
    if (!this.sink) this.sink = this.eventSink ?? createDefaultEventSink(this.tag, this.runId ?? 'run')
    return this.sink
  }

  private emitEvent(
    event: RuntimeEventType,
    phaseId: string,
    status: RuntimeEventStatus,
    detail: string,
    evidenceRef: string[],
    options: {
      terminal?: boolean
      errorCode?: string
      degraded?: boolean
      degradedReasons?: string[]
      extra?: Record<string, unknown>
      elapsed_ms?: number
    } = {}
  ): RuntimeEventRecord {
    this.ensureRun()
    if (!EUREKA_RUNTIME_STATUSES.includes(status)) status = 'fail'
    const refs = (evidenceRef ?? []).filter((r) => typeof r === 'string' && r.trim().length > 0)
    const record: RuntimeEventRecord = {
      schema: EUREKA_RUNTIME_EVENT_SCHEMA,
      run_id: this.runId as string,
      seq: (this.seq += 1),
      ts: new Date().toISOString(),
      elapsed_ms:
        typeof options.elapsed_ms === 'number'
          ? Math.max(0, Math.round(options.elapsed_ms))
          : Math.max(0, Math.round(this.nowFn() - this.runStartedAt)),
      event,
      phase_id: phaseId,
      status,
      detail: String(detail ?? '').slice(0, 500) || `${event} ${status}`,
      evidence_ref: refs.length > 0 ? refs : [`runtime:${event}`],
      terminal: Boolean(options.terminal)
    }
    if (options.errorCode) record.error_code = options.errorCode
    if (options.degraded) {
      record.degraded = true
      if (options.degradedReasons?.length) record.degraded_reasons = options.degradedReasons.map(String)
    }
    if (options.extra) {
      for (const [k, v] of Object.entries(options.extra)) {
        if (v !== undefined) record[k] = v
      }
    }
    if (record.terminal) this.terminalSent = true
    this.recentEvents.push(record)
    while (this.recentEvents.length > this.eventsCap) this.recentEvents.shift()
    try {
      this.getSink().emit(record)
    } catch (error) {
      this.log.warn('runtime event sink emit failed (fail-open)', { error: errMsg(error) })
    }
    return record
  }

  // -- 状态机驱动 ----------------------------------------------------------
  private async drive(op: InternalOperation): Promise<void> {
    if (op.running || op.cancelled) return
    op.running = true
    try {
      if (!op.prewarmComplete) {
        const gate = this.checkResourceGate()
        if (!gate.ok) {
          this.settle(op, 'blocked', {
            code: gate.code,
            message: gate.message,
            sack: 'prewarm',
            retryable: true
          })
          this.emitEvent('prewarm_skipped', 'prewarm', 'fail', gate.message, ['runtime:prewarm:blocked'], {
            errorCode: gate.code
          })
          this.resolveAll(op)
          return
        }
        this.applyResourceWarning(op, gate)
        op.handle.state = 'prewarming'
        this.emitEvent(
          'prewarm_started',
          'prewarm',
          'started',
          `prewarm started (avail=${gate.avail ?? 'unknown'}MB)`,
          ['runtime:prewarm'],
          {
            extra: {
              resource_snapshot: { avail_mb: gate.avail ?? null, warning: gate.warning ?? null },
              resource_warning: gate.warning ?? null
            }
          }
        )
        const prewarm = await this.runPrewarmPhase(op)
        if (prewarm.cancelled) return
        op.prewarmComplete = true
        if (prewarm.blocked) {
          this.settle(op, 'blocked', prewarm.error)
          this.emitEvent('prewarm_skipped', 'prewarm', 'fail', prewarm.error?.message ?? 'prewarm blocked', ['runtime:prewarm:blocked'], {
            errorCode: prewarm.error?.code,
            degradedReasons: prewarm.degradedReasons
          })
          this.resolveAll(op)
          return
        }
        if (prewarm.failed) {
          this.settle(op, 'failed', prewarm.error)
          this.emitEvent('prewarm_degraded', 'prewarm', 'fail', prewarm.error?.message ?? 'prewarm failed', ['runtime:prewarm:failed'], {
            errorCode: prewarm.error?.code,
            degradedReasons: prewarm.degradedReasons
          })
          this.resolveAll(op)
          return
        }
        if (prewarm.degraded) {
          op.handle.state = 'degraded'
          const reasons = prewarm.degradedReasons ?? ['see step results']
          this.emitEvent('prewarm_degraded', 'prewarm', 'degraded', `prewarm completed with degradation: ${reasons.join(', ')}`, ['runtime:prewarm'], {
            degraded: true,
            degradedReasons: reasons
          })
        } else {
          op.handle.state = 'prewarmed'
          this.emitEvent('prewarm_done', 'prewarm', 'ok', 'prewarm done', ['runtime:prewarm'], {
            extra: { resource_warning: op.handle.warning ?? null }
          })
        }
        this.resolveWaiters(op, 'prewarm')
      }

      if (!op.activationRequested) return

      // activation 阶段（点击 / retry / 冷启动）
      op.activationAttempted = true
      op.handle.state = 'engaging'
      if (!op.engagingStarted) {
        op.engagingStarted = true
        this.emitEvent(
          'eureka_engage_started',
          'engage',
          'started',
          `eureka engage started (prewarm=${op.prewarmComplete ? 'complete' : 'incomplete'})`,
          ['runtime:engage'],
          {
            extra: {
              click_ts: new Date().toISOString(),
              prewarm_state: op.handle.state
            }
          }
        )
      }
      // f43 robustness3：click 也会冷启——若 prewarm 时 kernel/bridge 未 ok（如冷启瞬时失败），
      // 在激活前重试这两步（不阻断；失败仍由 governance 硬化）。
      if (op.activationRequested && op.prewarmComplete) {
        const retry = await this.retryPrewarmDependencies(op)
        if (retry.cancelled) return
      }
      const activation = await this.runSteps(op, ACTIVATION_STEPS, 'eureka_step')
      if (activation.cancelled) return
      const gov = op.handle.steps.governance
      const act = op.handle.steps.activation
      const readyOk = gov?.status === 'ok' && act?.status === 'ok' && !activation.degraded
      if (activation.blocked) {
        this.settle(op, 'blocked', activation.error)
        this.emitEvent('eureka_error', 'engage', 'fail', activation.error?.message ?? 'engage blocked', ['runtime:engage:blocked'], {
          errorCode: activation.error?.code
        })
      } else if (activation.failed) {
        this.settle(op, 'failed', activation.error)
        this.emitEvent('eureka_error', 'engage', 'fail', activation.error?.message ?? 'engage failed', ['runtime:engage:failed'], {
          errorCode: activation.error?.code
        })
      } else if (!readyOk) {
        this.settle(op, 'degraded', {
          code: activation.error?.code ?? 'governance_incomplete',
          message: activation.error?.message ?? 'activation reached without governance handshake + first prompt accepted',
          sack: activation.error?.sack ?? 'governance',
          retryable: true
        })
        this.emitEvent('eureka_error', 'governance', 'degraded', op.handle.error?.message ?? 'runtime degraded', ['runtime:ready:denied'], {
          errorCode: op.handle.error?.code,
          degraded: true,
          degradedReasons: [op.handle.error?.message ?? 'governance incomplete']
        })
      } else {
        op.handle.state = 'ready'
        this.emitEvent('eureka_ready', 'governance', 'ok', 'eureka ready (handshake + first prompt accepted)', ['runtime:ready'], {
          extra: { handshake_ts: new Date().toISOString(), agent_id: op.handle.handles.agentId, resource_warning: op.handle.warning ?? null }
        })
        this.emitEvent('eureka_hydrated', 'hydrate', 'ok', 'history/mirror hydrated (non-blocking)', ['runtime:hydrated'])
      }
      this.resolveAll(op)
    } catch (error) {
      if (!op.cancelled) {
        this.settle(op, 'failed', {
          code: 'runtime_exception',
          message: errMsg(error),
          sack: 'runtime',
          retryable: true
        })
        this.emitEvent('eureka_error', 'runtime', 'fail', errMsg(error), ['runtime:exception'], {
          errorCode: 'runtime_exception'
        })
      }
      this.resolveAll(op)
    } finally {
      op.running = false
      if (op.activationRequested && !op.activationAttempted && !op.cancelled && !isSettledState(op.handle.state)) {
        void this.drive(op)
      }
    }
  }

  private async runSteps(
    op: InternalOperation,
    steps: readonly StepName[],
    eventKind: 'prewarm_step' | 'eureka_step'
  ): Promise<PhaseResult> {
    let degraded = false
    for (const name of steps) {
      if (op.cancelled) return { cancelled: true, degraded }
      await this.yieldToEventLoop()
      if (op.cancelled) return { cancelled: true, degraded }
      const gate = this.checkResourceGate()
      if (!gate.ok) {
        return { blocked: true, degraded, step: name, error: { code: gate.code, message: gate.message, sack: name, retryable: true } }
      }
      this.applyResourceWarning(op, gate)
      const outcome = await this.runStep(op, name, eventKind)
      if (op.cancelled) return { cancelled: true, degraded }
      if (outcome.status === 'failed') {
        const blocking = blockedErrorCodes().has(outcome.errorCode ?? '')
        return {
          ...(blocking ? { blocked: true } : { failed: true }),
          degraded,
          step: name,
          error: {
            code: outcome.errorCode ?? 'step_failed',
            message: outcome.detail ?? `${name} failed`,
            sack: name,
            retryable: outcome.retryable ?? true
          }
        }
      }
      if (outcome.status === 'degraded') degraded = true
    }
    return { degraded }
  }

  /**
   * f43 robustness3 + 2026-12-04 并发化：prewarm 依赖先行策略。
   *
   * kernel 与 bridge 是并列的基础依赖（无数据依赖），**并发起跑**（Promise.allSettled），
   * 二者**都必须尝试**且都等待落定——一个失败不得短路另一个的诊断，取消时也不遗留悬挂 promise。
   * 两者都 ok 才继续 api/models/agent；任一失败则：
   * - 命中硬阻断码（provider_not_implemented / packaged_runtime_missing / resource_gate /
   *   port_unavailable / auth）→ blocked（仍带精确 reasons）；
   * - 其余（provider_unavailable / kernel_start_timeout / bridge_* 等冷启/运行期失败）→
   *   degraded（prewarm_degraded），供 UI 显示真实失败步骤。
   */
  private async runPrewarmPhase(op: InternalOperation): Promise<PhaseResult> {
    const dependencySteps: StepName[] = ['kernel', 'bridge']
    const downstreamSteps: StepName[] = ['api', 'models', 'agent']
    const dependencyFailures: Array<{ step: StepName; outcome: StepOutcome }> = []
    let degraded = false
    let blockedError: RuntimeHandleError | null = null

    if (op.cancelled) return { cancelled: true }
    await this.yieldToEventLoop()
    if (op.cancelled) return { cancelled: true }

    // 并发前统一资源门一次：kernel/bridge 同时起跑，故不存在「步骤间门」。
    const gate = this.checkResourceGate()
    if (!gate.ok) {
      const name = dependencySteps[0]
      return {
        blocked: true,
        step: name,
        error: { code: gate.code, message: gate.message, sack: name, retryable: true }
      }
    }
    this.applyResourceWarning(op, gate)

    // kernel / bridge 无数据依赖 → 并发起跑。Promise.allSettled 保证两步都尝试且都等待落定：
    // 一个失败不短路另一个，也不遗留未处理拒绝；取消时同样等两者落定后再返回。
    const settled = await Promise.allSettled(dependencySteps.map((name) => this.runStep(op, name, 'prewarm_step')))
    if (op.cancelled) return { cancelled: true }

    // 按依赖顺序（kernel,bridge）归并，保证 blocked 判定与 degradedReasons 确定性，不随完成先后抖动。
    for (let index = 0; index < dependencySteps.length; index += 1) {
      const name = dependencySteps[index]
      const entry = settled[index]
      const outcome: StepOutcome =
        entry.status === 'rejected'
          ? // runStep 内部已捕获 provider 异常；此处仅防御性归一，不掩盖失败。
            { status: 'failed', errorCode: 'step_threw', detail: `${name}: ${errMsg(entry.reason)}`, retryable: true }
          : entry.value
      if (outcome.status === 'failed') {
        dependencyFailures.push({ step: name, outcome })
        // prewarm 冷启失败（provider_unavailable）应降级而非硬阻断：桥/kernel 冷启是运行期可重试失败。
        if (!blockedError && this.isPrewarmHardBlock(outcome.errorCode)) {
          blockedError = {
            code: outcome.errorCode ?? 'step_failed',
            message: outcome.detail ?? `${name} failed`,
            sack: name,
            retryable: outcome.retryable ?? true
          }
        }
      }
      if (outcome.status === 'degraded') degraded = true
    }

    if (dependencyFailures.length > 0) {
      const reasons = dependencyFailures.map((f) => `${f.step}:${f.outcome.errorCode ?? 'failed'}`)
      const summary = `upstream unavailable (${dependencyFailures.map((f) => f.step).join(',')})`
      for (const name of downstreamSteps) {
        if (!op.handle.steps[name] || op.handle.steps[name].status === 'pending') {
          this.markStepSkipped(op, name, summary)
        }
      }
      if (blockedError) {
        return { blocked: true, degraded: true, step: blockedError.sack as StepName, error: blockedError, degradedReasons: reasons }
      }
      return { degraded: true, degradedReasons: reasons }
    }

    const rest = await this.runSteps(op, downstreamSteps, 'prewarm_step')
    return {
      ...rest,
      degraded: rest.degraded || degraded,
      degradedReasons: rest.degradedReasons
    }
  }

  private isPrewarmHardBlock(errorCode: string | undefined): boolean {
    if (!errorCode) return false
    if (errorCode === 'provider_unavailable') return false
    return blockedErrorCodes().has(errorCode)
  }

  private markStepSkipped(op: InternalOperation, name: StepName, detail: string): void {
    const at = this.nowFn()
    op.handle.steps[name] = { status: 'skipped', startedAt: at, endedAt: at, durationMs: 0, detail }
    op.handle.timings[name] = 0
    this.emitEvent('prewarm_step', name, 'skip', detail, [`runtime:prewarm_step:${name}`], {
      extra: { step: name, duration_ms: 0 }
    })
  }

  /** click 冷启：prewarm 后 kernel/bridge 未 ok 时重试（runStep 对 failed/degraded 会重跑）。 */
  private async retryPrewarmDependencies(op: InternalOperation): Promise<{ cancelled?: boolean }> {
    for (const name of ['kernel', 'bridge'] as StepName[]) {
      if (op.cancelled) return { cancelled: true }
      const status = op.handle.steps[name]?.status
      // warming = 暖机仍在进行（非终态）；不重跑，等待其自然落定。
      if (status === 'ok' || status === 'skipped' || status === 'warming') continue
      await this.yieldToEventLoop()
      if (op.cancelled) return { cancelled: true }
      const gate = this.checkResourceGate()
      if (!gate.ok) return {}
      this.applyResourceWarning(op, gate)
      await this.runStep(op, name, 'prewarm_step')
      if (op.cancelled) return { cancelled: true }
    }
    return {}
  }

  private async runStep(
    op: InternalOperation,
    name: StepName,
    eventKind: 'prewarm_step' | 'eureka_step'
  ): Promise<StepOutcome> {
    const existing = op.handle.steps[name]
    if (existing && (existing.status === 'ok' || existing.status === 'skipped')) {
      return {
        status: existing.status === 'skipped' ? 'skipped' : 'ok',
        detail: existing.detail,
        evidenceRef: existing.evidenceRef,
        errorCode: existing.errorCode
      }
    }
    const provider = this.providers[name]
    const startedAt = this.nowFn()
    op.handle.steps[name] = { status: 'running', startedAt }
    let settled = false
    let lastWarmingDetail: string | null = null
    const onProgress = (progress: RuntimeStepProgress): void => {
      if (settled || op.cancelled) return
      const detail = String(progress.detail ?? `${name} warming`).slice(0, 500)
      if (progress.handles) Object.assign(op.handle.handles, progress.handles)
      const current = op.handle.steps[name]
      if (!current || (current.status !== 'running' && current.status !== 'warming')) return
      op.handle.steps[name] = { ...current, status: 'warming', detail }
      // 暖机期操作级状态 = warming（非 failed）；终态由下方 outcome 覆盖。
      if (op.handle.state === 'prewarming') op.handle.state = 'warming'
      if (detail !== lastWarmingDetail) {
        lastWarmingDetail = detail
        this.emitEvent(eventKind, name, 'started', detail, [`runtime:${eventKind}:${name}:warming`], {
          extra: {
            step: name,
            warming: progress.warming !== false,
            phase: 'warming',
            progress_info: progress.info
          }
        })
      }
    }
    let outcome: StepOutcome
    try {
      outcome = await provider.ensure(this.buildContext(op, onProgress))
    } catch (error) {
      outcome = { status: 'failed', errorCode: 'step_threw', detail: `${name}: ${errMsg(error)}`, retryable: true }
    }
    settled = true
    // ready 判据硬化：governance 必须显式 handshake + first prompt accepted。
    if (name === 'governance' && outcome.status === 'ok' && (outcome.handshake !== true || outcome.firstPromptAccepted !== true)) {
      outcome = {
        ...outcome,
        status: 'failed',
        errorCode: 'governance_incomplete',
        detail: outcome.detail ?? 'governance handshake and/or first prompt acceptance missing'
      }
    }
    const endedAt = this.nowFn()
    const result: StepResult = {
      status: toStepStatus(outcome.status),
      startedAt,
      endedAt,
      durationMs: Math.max(0, endedAt - startedAt),
      detail: outcome.detail,
      evidenceRef: outcome.evidenceRef,
      errorCode: outcome.errorCode
    }
    op.handle.steps[name] = result
    op.handle.timings[name] = result.durationMs ?? 0
    if (outcome.handles) Object.assign(op.handle.handles, outcome.handles)
    this.emitEvent(
      eventKind,
      name,
      stepEventStatus(result.status),
      result.detail ?? `${name} ${result.status}`,
      result.evidenceRef ? [result.evidenceRef] : [`runtime:${eventKind}:${name}`],
      {
        errorCode: result.errorCode,
        degraded: result.status === 'degraded',
        degradedReasons: result.status === 'degraded' ? [result.detail ?? 'degraded'] : undefined,
        extra: { step: name, duration_ms: result.durationMs ?? 0 }
      }
    )
    return outcome
  }

  private buildContext(op: InternalOperation, onProgress?: (progress: RuntimeStepProgress) => void): StepContext {
    return {
      operationId: op.operationId,
      trigger: op.lastTrigger,
      priority: op.priority,
      appInstanceId: op.appInstanceId,
      configFingerprint: op.configFingerprint,
      signal: op.abortController.signal,
      handles: { ...op.handle.handles },
      allowColdStart: op.allowColdStart,
      onProgress
    }
  }

  private checkResourceGate(): ResourceGateResult {
    let avail: number | null = null
    try {
      avail = this.getAvailableMemoryMb()
    } catch {
      avail = null
    }
    if (avail === null || !Number.isFinite(avail)) {
      return {
        ok: false,
        code: 'resource_gate_unmeasurable',
        message: 'available memory could not be measured (fail-closed)',
        avail: null
      }
    }
    if (avail < this.resourceGateMb) {
      return {
        ok: false,
        code: 'resource_gate',
        message: `available memory ${Math.round(avail)}MB < ${this.resourceGateMb}MB`,
        avail
      }
    }
    if (avail < this.resourceWarnMb) {
      const warning: RuntimeHandleWarning = {
        code: 'resource_tight',
        message: `系统内存偏紧，可继续启动，但规模化推进可能受限（可用内存 ${Math.round(avail)}MB < ${this.resourceWarnMb}MB）`,
        availableMemoryMb: Math.round(avail),
        warnBelowMb: this.resourceWarnMb,
        blockBelowMb: this.resourceGateMb
      }
      const total = this.readTotalMemoryMb()
      if (total !== null) warning.totalMemoryMb = total
      return { ok: true, code: 'ok', message: 'ok', avail, warning }
    }
    return { ok: true, code: 'ok', message: 'ok', avail }
  }

  private readTotalMemoryMb(): number | null {
    try {
      const total = this.getTotalMemoryMb()
      if (typeof total !== 'number' || !Number.isFinite(total)) return null
      return Math.round(total)
    } catch {
      return null
    }
  }

  private applyResourceWarning(op: InternalOperation, gate: ResourceGateResult): void {
    if (!gate.ok) return
    if (gate.warning) {
      const prev = op.handle.warning
      op.handle.warning = { ...gate.warning }
      if (
        !prev ||
        prev.code !== gate.warning.code ||
        prev.availableMemoryMb !== gate.warning.availableMemoryMb
      ) {
        this.log.warn(gate.warning.message, {
          operationId: op.operationId,
          availableMemoryMb: gate.warning.availableMemoryMb,
          totalMemoryMb: gate.warning.totalMemoryMb,
          warnBelowMb: gate.warning.warnBelowMb,
          blockBelowMb: gate.warning.blockBelowMb
        })
      }
      return
    }
    if (op.handle.warning) delete op.handle.warning
  }

  // -- 操作 / 快照 ---------------------------------------------------------
  private createOperation(opts: EnsureEurekaRuntimeOptions, key: string): InternalOperation {
    const abortController = new AbortController()
    const operationId = this.generateOperationId()
    return {
      operationId,
      key,
      appInstanceId: opts.appInstanceId,
      configFingerprint: opts.configFingerprint,
      handle: {
        operationId,
        state: 'idle',
        steps: emptySteps(),
        handles: {},
        timings: {}
      },
      priority: opts.priority ?? (opts.trigger === 'click' ? 'foreground' : 'background'),
      lastTrigger: opts.trigger,
      allowColdStart: typeof opts.allowColdStart === 'boolean' ? opts.allowColdStart : undefined,
      prewarmRequested: false,
      activationRequested: false,
      prewarmComplete: false,
      activationAttempted: false,
      engagingStarted: false,
      cancelled: false,
      running: false,
      disposed: false,
      waiters: [],
      abortCleanups: [],
      abortController
    }
  }

  private snapshot(op: InternalOperation): RuntimeHandle {
    const handle: RuntimeHandle = {
      operationId: op.handle.operationId,
      state: op.handle.state,
      steps: cloneSteps(op.handle.steps),
      handles: { ...op.handle.handles },
      timings: { ...op.handle.timings }
    }
    if (op.handle.error) handle.error = { ...op.handle.error }
    if (op.handle.warning) handle.warning = { ...op.handle.warning }
    return handle
  }

  private idleHandle(): RuntimeHandle {
    return { operationId: '', state: 'idle', steps: emptySteps(), handles: {}, timings: {} }
  }

  private disabledHandle(opts: EnsureEurekaRuntimeOptions): RuntimeHandle {
    return {
      operationId: '',
      state: 'blocked',
      steps: emptySteps(),
      handles: {},
      timings: {},
      error: {
        code: 'lazy_runtime_disabled',
        message:
          'EUREKA_LAZY_RUNTIME=0 → legacy full-stack path; EurekaRuntimeManager not engaged (set EUREKA_LAZY_RUNTIME=1 to enable)',
        sack: opts?.trigger ?? 'ensure',
        retryable: false
      }
    }
  }

  private settle(op: InternalOperation, state: RuntimeState, error?: RuntimeHandleError): void {
    if (op.handle.state === 'cancelled') return
    op.handle.state = state
    if (error) op.handle.error = error
  }

  private resolveWaiters(op: InternalOperation, kind: RuntimeWaiter['kind']): void {
    if (!op.waiters.length) return
    const remaining: RuntimeWaiter[] = []
    for (const waiter of op.waiters) {
      if (waiter.kind === kind) waiter.resolve(this.snapshot(op))
      else remaining.push(waiter)
    }
    op.waiters = remaining
  }

  private resolveAll(op: InternalOperation): void {
    if (!op.waiters.length) return
    const snap = this.snapshot(op)
    for (const waiter of op.waiters) waiter.resolve(snap)
    op.waiters = []
  }

  // -- 取消 / 失效 ---------------------------------------------------------
  private linkAbort(op: InternalOperation, signal?: AbortSignal): void {
    if (!signal) return
    const onAbort = (): void => this.cancelOperation(op)
    if (signal.aborted) {
      onAbort()
      return
    }
    signal.addEventListener('abort', onAbort, { once: true })
    op.abortCleanups.push(() => signal.removeEventListener('abort', onAbort))
  }

  private cancelOperation(op: InternalOperation): void {
    if (op.cancelled || isSettledState(op.handle.state)) return
    op.cancelled = true
    op.handle.state = 'cancelled'
    op.handle.error = {
      code: 'cancelled',
      message: 'operation cancelled by caller (owned runtime kept; not killed)',
      sack: 'runtime',
      retryable: true
    }
    try {
      op.abortController.abort()
    } catch {
      /* ignore */
    }
    this.emitEvent('eureka_cancelled', 'runtime', 'skip', 'operation cancelled (owned runtime kept)', ['runtime:cancelled'])
    this.resolveAll(op)
  }

  private invalidateOtherKeys(appInstanceId: string, keepKey: string): void {
    for (const [key, op] of this.ops) {
      if (op.appInstanceId === appInstanceId && key !== keepKey) {
        this.invalidateOwned(op)
        this.ops.delete(key)
      }
    }
  }

  private invalidateOwned(op: InternalOperation): void {
    for (const cleanup of op.abortCleanups) {
      try {
        cleanup()
      } catch {
        /* ignore */
      }
    }
    op.abortCleanups = []
    void this.disposeOwned(op)
  }

  private async disposeOwned(op: InternalOperation): Promise<void> {
    if (op.disposed) return
    op.disposed = true
    for (const name of RUNTIME_STEPS) {
      const provider = this.providers[name]
      if (provider?.disposeOwned) {
        try {
          await provider.disposeOwned()
        } catch (error) {
          this.log.warn(`provider disposeOwned failed (${name})`, { error: errMsg(error) })
        }
      }
    }
  }

  // -- IPC 辅助 ------------------------------------------------------------
  private ok<T>(data: T): EurekaRuntimeIpcEnvelope<T> {
    return { success: true, data }
  }

  private async envelope<T>(action: () => Promise<T> | T): Promise<EurekaRuntimeIpcEnvelope<T>> {
    try {
      return { success: true, data: await action() }
    } catch (error) {
      return { success: false, error: errMsg(error) }
    }
  }
}

function isSettledState(state: RuntimeState): boolean {
  return state === 'ready' || state === 'blocked' || state === 'failed' || state === 'cancelled'
}

function defaultAvailableMemoryMb(): number | null {
  try {
    const freemem = (os as unknown as { freemem?: () => number }).freemem
    if (typeof freemem !== 'function') return null
    return Math.round(freemem() / (1024 * 1024))
  } catch {
    return null
  }
}

function defaultTotalMemoryMb(): number | null {
  try {
    const totalmem = (os as unknown as { totalmem?: () => number }).totalmem
    if (typeof totalmem !== 'function') return null
    return Math.round(totalmem() / (1024 * 1024))
  } catch {
    return null
  }
}

function defaultYield(): Promise<void> {
  return new Promise<void>((resolve) => {
    if (typeof setImmediate === 'function') setImmediate(resolve)
    else setTimeout(resolve, 0)
  })
}

function defaultRunId(tag: string): string {
  const now = new Date()
  const stamp = now.toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z')
  return `${tag}@${stamp}-${process.pid}`
}

export const eurekaRuntimeManager = new EurekaRuntimeManager()
