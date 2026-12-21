/**
 * EurekaBackendHealthService —— f48 W1 / A1（FC1）。
 *
 * 职责：把「后台真实后端健康」收敛为主进程可消费的橙/灰状态与变更事件，供 A2
 * （TrayService）驱动托盘图标。判据（FC1）：对**解析到的** kernel/bridge baseUrl 各探
 * `GET <base>/healthz`；任一 2xx → `orange`；二者皆不可达（非 2xx / 超时 / 异常）→ `gray`；
 * 仅在状态变化时发事件；切换在 ≤ 一个轮询周期内。
 *
 * base URL 解析链（kernel / bridge 各自独立解析，按优先级取第一个可用）：
 *   ① `EurekaRuntimeManager.handles`（注入的 `resolveHandles()`）；
 *   ② env `EUREKA_KERNEL_BASE_URL` / `EUREKA_BRIDGE_BASE_URL`（start_dev 注入，双保险）；
 *   ③ 运行期事实面：`runtime_ports_<tag>.json`（`ports.kernel` / `ports.bridge`）+ bridge sidecar
 *      （`bridge_instance.json` 实际口）+ 端口谱期望口（portSpectrum；仅最后回退，且 prokaryon
 *      不猜期望口，须由 env / runtime_ports 给出）；
 *   ④ 以上皆无 → 该后端不可达（**绝不默认 200**）。
 *
 * 根因（f48 A1 修复）：此前只依赖 ①；start_dev 启动的实例里 runtime manager 可能 idle/attach、
 * handles 为空，导致 baseUrl 解析不到 → 真实 `/healthz` 200 却误判 gray。本版补齐 ②③ 回退。
 *
 * 边界（topology §九 A1）：
 * - 只做健康轮询，不改 TrayService / 窗口 / 退出；
 * - **不硬编码单一端口**——baseUrl 一律来自解析链；
 * - **不按进程名探活**——只探 healthz。
 *
 * 消费者：A2（后续波）经 `onHealthChange` / `getState` 读取，不在此接 IPC。
 */
import fs from 'node:fs'

import {
  resolveBridgeActualBase,
  resolveInstanceKernelPort,
  resolveRuntimePortsPath,
  resolveServicePort
} from '../apiServer/portSpectrum'
import { eurekaLocalFetch } from './eurekaLocalFetch'

export type BackendHealthState = 'orange' | 'gray'

export interface EurekaBackendHandles {
  kernelBaseUrl?: string
  bridgeBaseUrl?: string
}

/** `runtime_ports_<tag>.json` 读取结果（只取健康解析所需字段）。 */
export interface EurekaRuntimePortsLike {
  instanceTag?: string
  ports?: {
    kernel?: number | null
    bridge?: number | null
  }
}

export interface EurekaBackendHealthSnapshot {
  state: BackendHealthState
  kernelReachable: boolean
  bridgeReachable: boolean
  /** 本次探测完成的时刻（毫秒）。 */
  checkedAt: number
}

export type HealthListener = (state: BackendHealthState, snapshot: EurekaBackendHealthSnapshot) => void

export interface EurekaBackendHealthServiceOptions {
  /** 解析当前实例的 kernel/bridge baseUrl（来自 EurekaRuntimeManager.status().handles）。 */
  resolveHandles: () => EurekaBackendHandles
  /** 可注入的 fetch（默认全局 fetch；测试注入替身）。 */
  fetchImpl?: typeof fetch
  /** 轮询周期（毫秒）。 */
  pollIntervalMs?: number
  /** 单次 healthz 探测超时（毫秒）。 */
  timeoutMs?: number
  /** env 回退源（默认 `process.env`；测试可注入隔离 env）。 */
  env?: Record<string, string | undefined>
  /** `runtime_ports_<tag>.json` 读取器（默认按 portSpectrum 解析路径读盘）。 */
  readRuntimePorts?: () => EurekaRuntimePortsLike | null
  /** bridge 实际 base URL（sidecar；默认 `resolveBridgeActualBase()`）。 */
  readBridgeActualBase?: () => string | null
  /** 端口谱期望核口（最后回退；默认 portSpectrum）。 */
  resolveExpectedKernelBaseUrl?: () => string | null
  /** 端口谱期望桥口（最后回退；默认 portSpectrum）。 */
  resolveExpectedBridgeBaseUrl?: () => string | null
}

const DEFAULT_POLL_INTERVAL_MS = 3000
const DEFAULT_TIMEOUT_MS = 1000
const HEALTHZ_PATH = 'healthz'

function positiveNumber(value: number | undefined, fallback: number): number {
  return typeof value === 'number' && Number.isFinite(value) && value > 0 ? value : fallback
}

function graySnapshot(): EurekaBackendHealthSnapshot {
  return { state: 'gray', kernelReachable: false, bridgeReachable: false, checkedAt: 0 }
}

/** baseUrl 归一化：trim + 去尾部斜杠；空串 / 非字符串 → undefined。 */
function normalizeBase(value: unknown): string | undefined {
  if (typeof value !== 'string') return undefined
  const trimmed = value.trim().replace(/\/+$/, '')
  return trimmed === '' ? undefined : trimmed
}

/** 数字端口 → baseUrl；非法 / 缺失 → undefined。 */
function portToBase(port: unknown): string | undefined {
  const value = typeof port === 'string' ? Number(port) : port
  if (typeof value === 'number' && Number.isFinite(value) && value > 0) {
    return `http://127.0.0.1:${Math.trunc(value)}`
  }
  return undefined
}

function firstBase(...values: Array<string | null | undefined>): string | undefined {
  for (const value of values) {
    const normalized = normalizeBase(value)
    if (normalized) return normalized
  }
  return undefined
}

/**
 * 纯解析：按优先级把各来源合成 kernel/bridge baseUrl（kernel 与 bridge 各自独立）。
 * 顺序：handles → env → runtime_ports / bridge sidecar → 端口谱期望口 → 缺失。
 */
export function resolveBackendBaseUrls(input: {
  handles?: EurekaBackendHandles
  env?: Record<string, string | undefined>
  runtimePorts?: EurekaRuntimePortsLike | null
  bridgeActualBase?: string | null
  expectedKernelBaseUrl?: string | null
  expectedBridgeBaseUrl?: string | null
}): EurekaBackendHandles {
  const handles = input.handles ?? {}
  const env = input.env ?? {}
  const runtimePorts = input.runtimePorts ?? null

  const kernelBaseUrl = firstBase(
    normalizeBase(handles.kernelBaseUrl),
    normalizeBase(env.EUREKA_KERNEL_BASE_URL),
    portToBase(runtimePorts?.ports?.kernel),
    normalizeBase(input.expectedKernelBaseUrl)
  )

  const bridgeBaseUrl = firstBase(
    normalizeBase(handles.bridgeBaseUrl),
    normalizeBase(env.EUREKA_BRIDGE_BASE_URL),
    normalizeBase(input.bridgeActualBase),
    portToBase(runtimePorts?.ports?.bridge),
    normalizeBase(input.expectedBridgeBaseUrl)
  )

  return { kernelBaseUrl, bridgeBaseUrl }
}

/** 默认 runtime_ports 读取：path 由 portSpectrum 解析（含 `EUREKA_RUNTIME_PORTS_FILE` 覆盖）。 */
function readRuntimePortsFromDisk(): EurekaRuntimePortsLike | null {
  try {
    const raw = fs.readFileSync(resolveRuntimePortsPath(), 'utf-8')
    const parsed = JSON.parse(raw) as unknown
    if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
      return parsed as EurekaRuntimePortsLike
    }
    return null
  } catch {
    return null
  }
}

/**
 * 端口谱期望核口（最后回退）：显式 `EUREKA_KERNEL_PORT` 优先；prokaryon 不猜（须由 env /
 * runtime_ports 提供实际口，避免用 opencode 谱口 4096+offset 误探）；否则走 portSpectrum
 * `resolveInstanceKernelPort`（lease/canonical 或 SI base+offset）。
 */
function expectedKernelBaseFromSpectrum(env: Record<string, string | undefined>): string | null {
  const explicit = portToBase(env.EUREKA_KERNEL_PORT)
  if (explicit) return explicit
  if ((env.EUREKA_KERNEL_BACKEND ?? '').trim().toLowerCase() === 'prokaryon') return null
  try {
    return portToBase(resolveInstanceKernelPort()) ?? null
  } catch {
    return null
  }
}

/** 端口谱期望桥口（最后回退）：`EUREKA_BRIDGE_PORT` 或 base(+offset)。 */
function expectedBridgeBaseFromSpectrum(): string | null {
  try {
    return portToBase(resolveServicePort('bridge')) ?? null
  } catch {
    return null
  }
}

export class EurekaBackendHealthService {
  private readonly resolveHandles: () => EurekaBackendHandles
  private readonly fetchImpl: typeof fetch
  private readonly pollIntervalMs: number
  private readonly timeoutMs: number
  private readonly env: Record<string, string | undefined>
  private readonly readRuntimePorts: () => EurekaRuntimePortsLike | null
  private readonly readBridgeActualBase: () => string | null
  private readonly resolveExpectedKernelBaseUrl: () => string | null
  private readonly resolveExpectedBridgeBaseUrl: () => string | null
  private readonly listeners = new Set<HealthListener>()

  private state: BackendHealthState = 'gray'
  private snapshot: EurekaBackendHealthSnapshot = graySnapshot()
  private timer: ReturnType<typeof setInterval> | null = null
  private generation = 0
  private inFlight = false

  constructor(options: EurekaBackendHealthServiceOptions) {
    this.resolveHandles = options.resolveHandles
    this.fetchImpl = options.fetchImpl ?? eurekaLocalFetch
    this.pollIntervalMs = positiveNumber(options.pollIntervalMs, DEFAULT_POLL_INTERVAL_MS)
    this.timeoutMs = positiveNumber(options.timeoutMs, DEFAULT_TIMEOUT_MS)
    this.env = options.env ?? process.env
    this.readRuntimePorts = options.readRuntimePorts ?? readRuntimePortsFromDisk
    this.readBridgeActualBase = options.readBridgeActualBase ?? (() => resolveBridgeActualBase())
    this.resolveExpectedKernelBaseUrl =
      options.resolveExpectedKernelBaseUrl ?? (() => expectedKernelBaseFromSpectrum(this.env))
    this.resolveExpectedBridgeBaseUrl =
      options.resolveExpectedBridgeBaseUrl ?? (() => expectedBridgeBaseFromSpectrum())
  }

  /** 启动轮询（幂等）：先立即探一次，随后按 `pollIntervalMs` 周期探测。 */
  start(): void {
    if (this.timer !== null) return
    this.generation += 1
    const generation = this.generation
    void this.tick(generation)
    this.timer = setInterval(() => {
      void this.tick(generation)
    }, this.pollIntervalMs)
  }

  /** 停止轮询（幂等）；已在途的探测结果在 stop 后不再生效。 */
  stop(): void {
    this.generation += 1
    if (this.timer !== null) {
      clearInterval(this.timer)
      this.timer = null
    }
  }

  getState(): BackendHealthState {
    return this.state
  }

  getSnapshot(): EurekaBackendHealthSnapshot {
    return { ...this.snapshot }
  }

  /** 订阅 health 变更；返回取消订阅函数。 */
  on(event: 'health', listener: HealthListener): () => void {
    if (event !== 'health') return () => {}
    this.listeners.add(listener)
    return () => {
      this.listeners.delete(listener)
    }
  }

  /** `on('health', listener)` 的语义别名。 */
  onHealthChange(listener: HealthListener): () => void {
    return this.on('health', listener)
  }

  private async tick(generation: number): Promise<void> {
    if (this.inFlight) return
    this.inFlight = true
    try {
      const snapshot = await this.probeAll()
      if (generation !== this.generation) return
      this.applySnapshot(snapshot)
    } finally {
      this.inFlight = false
    }
  }

  private async probeAll(): Promise<EurekaBackendHealthSnapshot> {
    const handles = this.resolveBackendHandles()
    const [kernelReachable, bridgeReachable] = await Promise.all([
      handles.kernelBaseUrl ? this.probe(handles.kernelBaseUrl) : Promise.resolve(false),
      handles.bridgeBaseUrl ? this.probe(handles.bridgeBaseUrl) : Promise.resolve(false)
    ])
    return {
      state: kernelReachable || bridgeReachable ? 'orange' : 'gray',
      kernelReachable,
      bridgeReachable,
      checkedAt: Date.now()
    }
  }

  /** 依次尝试 ① handles ② env ③ runtime_ports / sidecar / 端口谱期望口，合成可探测 baseUrl。 */
  private resolveBackendHandles(): EurekaBackendHandles {
    const handles = this.safeResolveHandles()

    let runtimePortsLoaded = false
    let runtimePorts: EurekaRuntimePortsLike | null = null
    const runtimePortsOnce = (): EurekaRuntimePortsLike | null => {
      if (!runtimePortsLoaded) {
        runtimePorts = this.safeResolve(() => this.readRuntimePorts(), null)
        runtimePortsLoaded = true
      }
      return runtimePorts
    }

    const kernelBaseUrl =
      firstBase(
        handles.kernelBaseUrl,
        this.env.EUREKA_KERNEL_BASE_URL,
        portToBase(runtimePortsOnce()?.ports?.kernel)
      ) ??
      portToBase(this.safeResolve(() => this.resolveExpectedKernelBaseUrl(), null))

    const bridgeBaseUrl =
      firstBase(
        handles.bridgeBaseUrl,
        this.env.EUREKA_BRIDGE_BASE_URL,
        this.safeResolve(() => this.readBridgeActualBase(), null),
        portToBase(runtimePortsOnce()?.ports?.bridge)
      ) ?? portToBase(this.safeResolve(() => this.resolveExpectedBridgeBaseUrl(), null))

    return { kernelBaseUrl, bridgeBaseUrl }
  }

  private safeResolveHandles(): EurekaBackendHandles {
    return this.safeResolve(() => this.resolveHandles(), {}) ?? {}
  }

  private safeResolve<T>(fn: () => T, fallback: T): T {
    try {
      const value = fn()
      return value ?? fallback
    } catch {
      return fallback
    }
  }

  private async probe(baseUrl: string): Promise<boolean> {
    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), this.timeoutMs)
    try {
      const response = await this.fetchImpl(this.healthzUrl(baseUrl), {
        method: 'GET',
        signal: controller.signal
      })
      return response.ok === true
    } catch {
      return false
    } finally {
      clearTimeout(timer)
    }
  }

  private healthzUrl(baseUrl: string): string {
    const trimmed = baseUrl.trim()
    const withTrailingSlash = trimmed.endsWith('/') ? trimmed : `${trimmed}/`
    return new URL(HEALTHZ_PATH, withTrailingSlash).toString()
  }

  private applySnapshot(next: EurekaBackendHealthSnapshot): void {
    const changed = next.state !== this.state
    this.state = next.state
    this.snapshot = next
    if (!changed) return
    for (const listener of Array.from(this.listeners)) {
      try {
        listener(next.state, next)
      } catch {
        // 订阅方异常不得中断轮询；健康状态仍以 getState() 为准。
      }
    }
  }
}
