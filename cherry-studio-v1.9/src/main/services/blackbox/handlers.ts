/**
 * services/blackbox/handlers.ts——internal 探针处理器工厂（f9 T4）。
 *
 * 从 index.ts 抽出：全部宿主能力经参数注入（EL 直方图 / API 存活判定 / 主窗口访问器 /
 * getAppMetrics / watcher 健康快照），本文件零服务单例 import——使同一份处理器实现
 * 可在 cherry 生产装配（index.ts）与独立 Electron harness（判据① 真机验证）中复用，
 * 杜绝"生产与验证两套实现漂移"。
 */
import { join } from 'node:path'

import type { ProbeOutcome } from '@eureka/blackbox'

import type { WatcherHostHealthSnapshot } from '../idepanel/watcher/client/watcherHost'

/** N5 依赖：EL 延迟直方图（percentile/reset 最小面）+ API 23334 LISTENING 判定。 */
export interface N5HistogramLike {
  percentile(p: number): number
  reset(): void
}

/** N6 依赖：主窗口最小面 + app.getAppMetrics 最小面（结构化类型，生产 = Electron 真身）。 */
export interface N6WindowLike {
  isDestroyed(): boolean
  webContents: {
    isDestroyed(): boolean
    isLoading(): boolean
    getOSProcessId(): number
  }
}

export interface N6ProcessMetricLike {
  pid: number
  type: string
  memory?: { workingSetSize: number; peakWorkingSetSize?: number; privateBytes?: number }
}

export interface N6Deps {
  getMainWindow(): N6WindowLike | null
  getAppMetrics(): N6ProcessMetricLike[]
}

/** N5：主进程 EL 延迟直方图（滑动窗：读 p50/p99 后 reset）+ API 23334 LISTENING。
 * 1.4.0（E29-β P2-C）：增 apiPort/apiHost（消解 OB-27「端口号不可见」；getApiInfo 缺省
 * 或未就绪 = null 不伪造）。 */
export function makeN5Handler(
  elHistogram: N5HistogramLike,
  isApiListening: () => boolean,
  getApiInfo?: () => { port: number | null; host: string | null }
) {
  return (): ProbeOutcome => {
    const p50Ms = Math.round((elHistogram.percentile(50) / 1e6) * 100) / 100
    const p99Ms = Math.round((elHistogram.percentile(99) / 1e6) * 100) / 100
    elHistogram.reset()
    const apiListening = isApiListening()
    const apiInfo = getApiInfo?.() ?? null
    if (!Number.isFinite(p50Ms) || !Number.isFinite(p99Ms)) {
      return { ok: false, observation: 'field_missing', latencyMs: null, reason: 'el_histogram_nan' }
    }
    return {
      ok: true,
      latencyMs: 0,
      data: { elP50Ms: p50Ms, elP99Ms: p99Ms, apiListening, apiPort: apiInfo?.port ?? null, apiHost: apiInfo?.host ?? null }
    }
  }
}

/**
 * N6：渲染进程存活与内存（#11 裁决：Electron 41 已移除 getProcessMemoryInfo，
 * 等效替代 = webContents.getOSProcessId() + app.getAppMetrics() pid 对账）。
 * 渲染层死亡/自卡是结构性盲区（§2.4）——destroyed/无进程 → field_missing → UNKNOWN（诚实）。
 */
export function makeN6Handler(deps: N6Deps): () => ProbeOutcome {
  return (): ProbeOutcome => {
    const win = deps.getMainWindow()
    if (!win || win.isDestroyed()) {
      return { ok: false, observation: 'field_missing', latencyMs: null, reason: 'main_window_absent' }
    }
    const wc = win.webContents
    if (wc.isDestroyed()) {
      return { ok: false, observation: 'field_missing', latencyMs: null, reason: 'webcontents_destroyed' }
    }
    let memoryKB: Record<string, number> | null = null
    try {
      const pid = wc.getOSProcessId()
      const metric = deps.getAppMetrics().find((m) => m.pid === pid)
      if (metric?.memory) {
        memoryKB = {
          workingSetSizeKB: metric.memory.workingSetSize,
          peakWorkingSetSizeKB: metric.memory.peakWorkingSetSize ?? 0,
          privateBytesKB: metric.memory.privateBytes ?? 0
        }
      }
    } catch (e) {
      return { ok: false, observation: 'probe_self_failure', latencyMs: null, reason: String(e) }
    }
    const rendererCount = deps.getAppMetrics().filter((m) => m.type === 'Tab').length
    return {
      ok: true,
      latencyMs: 0,
      data: { loading: wc.isLoading(), memoryKB, rendererCount }
    }
  }
}

/**
 * WCH-HEARTBEAT：watcher 宿主健康快照（#23 四文件访问器）。
 * 判定口径（fail-closed，观测词表缺口登记 = 融合稿 §十二 #24）：
 * 仅当 RUNNING + 未判挂 + 心跳新鲜（≤hangThresholdMs，看门狗阈值同源）才 ok；
 * 降级/挂起/陈旧 → field_missing + reason 携带真实原因（UNKNOWN，绝不映射为在位）。
 * 1.3.0（E29-α P0-B）detail 增 desiredRoots + rootsDiff（期望 vs 实际对照——监视
 * 漂移可判；add-only，既有四键零变更）。
 */
export function makeWatcherHandler(
  getSnapshot: () => WatcherHostHealthSnapshot | null,
  hangThresholdMs: number
): () => ProbeOutcome {
  return (): ProbeOutcome => {
    const snap = getSnapshot()
    if (!snap) {
      return { ok: false, observation: 'field_missing', latencyMs: null, reason: 'watcher_host_not_started' }
    }
    const now = Date.now()
    const heartbeatFresh = snap.lastHeartbeatAtMs !== null && now - snap.lastHeartbeatAtMs <= hangThresholdMs
    const healthy = snap.state === 'RUNNING' && !snap.isHung && heartbeatFresh
    // E29-α P0-B + E29-β P1-C：roots 对照（期望 desiredRoots vs 实际 heartbeat.watchedRoots）。
    // 1.4.0 P1-C：优先用宿主快照已归一化算出的 rootsDiff（生成侧归一化——分隔符/畸形根统一）；
    // 宿主旧形态无 rootsDiff 时回退本地计算（进程内假身容错）。
    const desired = snap.desiredRoots ?? null
    const watched = snap.lastHeartbeat?.watchedRoots ?? null
    const rootsDiff =
      snap.rootsDiff !== undefined
        ? snap.rootsDiff
        : desired !== null && watched !== null
          ? {
              missing: desired.filter((r) => !watched.includes(r)),
              extra: watched.filter((r) => !desired.includes(r))
            }
          : null
    const detail = {
      lifecycleState: snap.state,
      isHung: snap.isHung,
      lastHeartbeatAtMs: snap.lastHeartbeatAtMs,
      heartbeat: snap.lastHeartbeat,
      ...(desired !== null ? { desiredRoots: desired } : {}),
      ...(rootsDiff !== null ? { rootsDiff } : {})
    }
    if (!healthy) {
      const reason = snap.isHung
        ? 'watchdog_hung'
        : snap.state !== 'RUNNING'
          ? `lifecycle_${snap.state}`
          : 'heartbeat_stale'
      return { ok: false, observation: 'field_missing', latencyMs: null, reason, data: detail } as ProbeOutcome
    }
    return { ok: true, latencyMs: 0, data: detail }
  }
}

/**
 * CUI-PRODUCER：崔判官 checkpoint producer 存活/状态（probes registry 1.4.0，madoka 子部分）。
 *
 * producer（`模块0_核适配层/u0_cui_producer.py::_write_status`）与 start_dev watchdog 原子写
 * `<dataDir>/f1_status.json`。本 handler 只读该文件，不重启/不触碰 producer（观察者语义）。
 *
 * 判定口径（fail-closed，绝不以「在位」冒充「未知」）：
 * - stat/read ENOENT（文件缺席）→ field_missing(cui_status_absent) → UNKNOWN；
 * - JSON 解析失败 / 非对象 → field_missing(cui_status_unparsable) → UNKNOWN；
 * - mtime 过期（ageMs > staleMs，默认 120000）→ field_missing(cui_status_stale) → UNKNOWN
 *   （producer 每 10s 重写，长时不更新即视为不可信；陈旧是「未知」而非「不在/失败」）；
 * - 正常 → ok + status（status/state 回退，皆缺 = null）+ ageMs + watchdog + restartCount
 *   （watchdog / restart_count 为 start_dev watchdog 写入的字段，producer 原样保留）；
 * - stat/read 其它异常（非 ENOENT）→ probe_self_failure → UNKNOWN（不抛穿编排层）。
 */
export interface CuiHandlerDeps {
  readFile(path: string): string
  statMtimeMs(path: string): number
  now(): number
  resolveDataDir(): string
  /** 陈旧阈值（默认 120000ms = 2min = producer 12 个写入周期）。 */
  staleMs?: number
}

function isEnoent(e: unknown): boolean {
  return typeof e === 'object' && e !== null && (e as { code?: unknown }).code === 'ENOENT'
}

export function makeCuiHandler(deps: CuiHandlerDeps): () => ProbeOutcome {
  const staleMs = deps.staleMs ?? 120_000
  return (): ProbeOutcome => {
    const statusPath = join(deps.resolveDataDir(), 'f1_status.json')

    let mtimeMs: number
    try {
      mtimeMs = deps.statMtimeMs(statusPath)
    } catch (e) {
      if (isEnoent(e)) {
        return { ok: false, observation: 'field_missing', latencyMs: null, reason: 'cui_status_absent' }
      }
      return { ok: false, observation: 'probe_self_failure', latencyMs: null, reason: String(e) }
    }

    let raw: string
    try {
      raw = deps.readFile(statusPath)
    } catch (e) {
      if (isEnoent(e)) {
        return { ok: false, observation: 'field_missing', latencyMs: null, reason: 'cui_status_absent' }
      }
      return { ok: false, observation: 'probe_self_failure', latencyMs: null, reason: String(e) }
    }

    let payload: Record<string, unknown>
    try {
      const parsed: unknown = JSON.parse(raw)
      if (parsed === null || typeof parsed !== 'object' || Array.isArray(parsed)) {
        return { ok: false, observation: 'field_missing', latencyMs: null, reason: 'cui_status_unparsable' }
      }
      payload = parsed as Record<string, unknown>
    } catch {
      return { ok: false, observation: 'field_missing', latencyMs: null, reason: 'cui_status_unparsable' }
    }

    const ageMs = deps.now() - mtimeMs
    if (ageMs > staleMs) {
      return { ok: false, observation: 'field_missing', latencyMs: null, reason: 'cui_status_stale' }
    }

    return {
      ok: true,
      latencyMs: 0,
      data: {
        status: payload.status ?? payload.state ?? null,
        ageMs,
        watchdog: payload.watchdog ?? null,
        restartCount: payload.restart_count ?? null
      }
    }
  }
}
