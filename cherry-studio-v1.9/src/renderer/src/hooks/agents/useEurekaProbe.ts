/**
 * useEurekaProbe — f29 WP1（E1 探测核心 + init 骨架 + renderer hook）
 *
 * 定位：工程根 fast probe（只 stat/access 顶层目录，不递归、不读内容），fail-closed。
 * 载波：renderer 侧无专用 fs 通道，复用既有 `window.api.file.{get,mkdir,write}`（preload/index.ts:282/284/285）；
 *      探测核心本身是**纯函数 + 可注入 fs 适配器**，便于通道 A 单测与将来 IPC 化。
 * 边界：不写 public/schema（跨进程契约仍为开放项，见 f29 spec J4）；不新建 main 进程文件（§4.2.1 D 组未列名）。
 * 机判锚：data-eureka-probe-* / data-eureka-pair-*（见 EurekaProbeButton.tsx）。
 */
import { useCallback, useRef, useState } from 'react'

export const EUREKA_PAIR_KEYS = ['rules', 'skills', 'agents', 'specs', 'config', 'documents'] as const
export const EUREKA_LEGACY_KEYS = ['trae', 'opencode'] as const
export const EUREKA_SKELETON_DIRS = [
  'config',
  'schema',
  'interface_stub',
  'config_template',
  'pre_generated_mock',
  'global_mock',
  'dependencies',
  'test_cases'
] as const
export const EUREKA_SKELETON_MARKER = '.gitkeep'
export const EUREKA_PROBE_DEFAULT_TIMEOUT_MS = 300

export type EurekaPairKey = (typeof EUREKA_PAIR_KEYS)[number]
export type EurekaLegacyKey = (typeof EUREKA_LEGACY_KEYS)[number]
export type EurekaSkeletonDir = (typeof EUREKA_SKELETON_DIRS)[number]
export type EurekaProbeDegraded = 'timeout' | 'permission'
export type EurekaEntryState = 'present' | 'missing'

export interface EurekaProbePairs {
  rules: boolean
  skills: boolean
  agents: boolean
  specs: boolean
  config: boolean
  documents: boolean
}

export interface EurekaProbeLegacy {
  trae: boolean
  opencode: boolean
}

export interface EurekaProbeResult {
  root: string
  exists: boolean
  pairs: EurekaProbePairs
  legacy: EurekaProbeLegacy
  elapsedMs: number
  timedOut: boolean
  /**
   * fail-closed 标记：取值存在时 `exists` 与 `pairs` **不具权威性**，调用方
   * 必须视作「未知」，不得据此触发 init。判定入口统一走 `isEurekaMissing()`。
   */
  degraded?: EurekaProbeDegraded
}

export interface EurekaFsAdapter {
  /** 顶层条目存在性；ENOENT 返回 'missing'，其余异常（EACCES 等）必须 throw。 */
  statEntry(path: string): Promise<EurekaEntryState>
  mkdir?(path: string): Promise<void>
  writeFile?(path: string, data: string): Promise<void>
}

export interface EurekaProbeOptions {
  timeoutMs?: number
  fs?: EurekaFsAdapter
  now?: () => number
}

export interface EurekaSkeletonEntry {
  dir: string
  marker: string
}

export type EurekaInitRefusal = 'unsafe-root' | 'no-write-adapter'

export interface EurekaInitResult {
  ok: boolean
  root: string
  refused?: EurekaInitRefusal
  created: string[]
  failed: Array<{ path: string; reason: string }>
}

export type EurekaProbePhase =
  | 'idle'
  | 'probing'
  | 'ready'
  | 'degraded'
  | 'error'
  | 'initializing'
  | 'initialized'
  | 'declined'

export interface UseEurekaProbeOptions extends EurekaProbeOptions {
  /** 单次探测上限；默认 300ms（f29 spec §四 FC1）。 */
  timeoutMs?: number
}

const TIMEOUT = Symbol('eureka-probe-timeout')

const defaultNow = (): number => Date.now()

const joinPath = (base: string, ...parts: string[]): string => {
  const head = base.replace(/[\\/]+$/, '')
  const tail = parts.map((part) => part.replace(/^[\\/]+/, '')).join('/')
  return tail.length > 0 ? `${head}/${tail}` : head
}

const emptyPairs = (): EurekaProbePairs => ({
  rules: false,
  skills: false,
  agents: false,
  specs: false,
  config: false,
  documents: false
})

const emptyLegacy = (): EurekaProbeLegacy => ({ trae: false, opencode: false })

/**
 * 真适配器：复用既有 preload 通道（File_Get / File_Mkdir / File_Write）。
 * `file.get` 语义：缺失返回 null；存在返回元数据（目录同样成功）；EACCES 抛出。
 */
export function createWindowApiFsAdapter(): EurekaFsAdapter {
  return {
    async statEntry(path: string): Promise<EurekaEntryState> {
      const meta = await window.api.file.get(path)
      return meta ? 'present' : 'missing'
    },
    async mkdir(path: string): Promise<void> {
      await window.api.file.mkdir(path)
    },
    async writeFile(path: string, data: string): Promise<void> {
      await window.api.file.write(path, data)
    }
  }
}

/**
 * fail-closed 判定：只有「探测成功完成 + 明确缺失」才可视为需要 init。
 * degraded（timeout / permission）一律不得当作缺失。
 */
export const isEurekaMissing = (result: EurekaProbeResult): boolean =>
  result.degraded === undefined && result.timedOut === false && result.exists === false

const isAuthoritative = (result: EurekaProbeResult): boolean => result.degraded === undefined && !result.timedOut

interface ProbeSettled {
  exists: boolean
  pairs: EurekaProbePairs
  legacy: EurekaProbeLegacy
  degraded?: EurekaProbeDegraded
}

const settleProbe = async (
  root: string,
  fs: EurekaFsAdapter
): Promise<ProbeSettled> => {
  const pairs = emptyPairs()
  const legacy = emptyLegacy()

  let rootState: EurekaEntryState | 'error'
  try {
    rootState = await fs.statEntry(root)
  } catch {
    rootState = 'error'
  }
  // 根不可读：既不能断言 .eureka 缺失，也不能断言存在 -> fail-closed。
  if (rootState !== 'present') {
    return { exists: false, pairs, legacy, degraded: 'permission' }
  }

  let eurekaState: EurekaEntryState | 'error'
  try {
    eurekaState = await fs.statEntry(joinPath(root, '.eureka'))
  } catch {
    eurekaState = 'error'
  }
  if (eurekaState === 'error') {
    return { exists: false, pairs, legacy, degraded: 'permission' }
  }

  const exists = eurekaState === 'present'
  const targets: Array<{ group: 'pairs' | 'legacy'; key: EurekaPairKey | EurekaLegacyKey; path: string }> = []

  if (exists) {
    for (const key of EUREKA_PAIR_KEYS) {
      targets.push({ group: 'pairs', key, path: joinPath(root, '.eureka', key) })
    }
  }
  for (const key of EUREKA_LEGACY_KEYS) {
    targets.push({ group: 'legacy', key, path: joinPath(root, key) })
  }

  const states = await Promise.all(
    targets.map(async (target) => {
      try {
        return await fs.statEntry(target.path)
      } catch {
        return 'error' as const
      }
    })
  )

  let degraded: EurekaProbeDegraded | undefined
  targets.forEach((target, index) => {
    const state = states[index]
    const present = state === 'present'
    if (state === 'error') {
      degraded = 'permission'
    }
    if (target.group === 'pairs') {
      pairs[target.key as EurekaPairKey] = present
    } else {
      legacy[target.key as EurekaLegacyKey] = present
    }
  })

  return { exists, pairs, legacy, degraded }
}

/**
 * 工程根 fast probe。只检查 `.eureka` + 六对标物 + 两个 legacy 目录的**顶层存在性**。
 * 单次调用受 timeoutMs 约束；超时 -> timedOut + degraded:'timeout'。
 */
export async function probeEureka(
  root: string,
  options: EurekaProbeOptions = {}
): Promise<EurekaProbeResult> {
  const {
    timeoutMs = EUREKA_PROBE_DEFAULT_TIMEOUT_MS,
    fs = createWindowApiFsAdapter(),
    now = defaultNow
  } = options

  const startedAt = now()
  const work = settleProbe(root, fs)
  let timer: ReturnType<typeof setTimeout> | undefined
  const timed = new Promise<typeof TIMEOUT>((resolve) => {
    timer = setTimeout(() => resolve(TIMEOUT), timeoutMs)
  })

  let settled: ProbeSettled | typeof TIMEOUT
  try {
    settled = await Promise.race([work, timed])
  } catch {
    settled = { exists: false, pairs: emptyPairs(), legacy: emptyLegacy(), degraded: 'permission' }
  } finally {
    if (timer !== undefined) {
      clearTimeout(timer)
    }
  }
  // 落败分支必须自行消化，避免 unhandled rejection。
  void work.catch(() => undefined)

  const elapsedMs = Math.max(0, now() - startedAt)

  if (settled === TIMEOUT) {
    return {
      root,
      exists: false,
      pairs: emptyPairs(),
      legacy: emptyLegacy(),
      elapsedMs,
      timedOut: true,
      degraded: 'timeout'
    }
  }

  return {
    root,
    exists: settled.exists,
    pairs: settled.pairs,
    legacy: settled.legacy,
    elapsedMs,
    timedOut: false,
    ...(settled.degraded ? { degraded: settled.degraded } : {})
  }
}

const isSafeRoot = (root: string): boolean => {
  if (!root || root.includes('\0')) {
    return false
  }
  if (root.split(/[\\/]+/).includes('..')) {
    return false
  }
  return /^[a-zA-Z]:[\\/]/.test(root) || root.startsWith('/')
}

/** 纯规划：init 骨架目录与占位文件路径（不落盘）。 */
export function planEurekaSkeleton(root: string): EurekaSkeletonEntry[] {
  return EUREKA_SKELETON_DIRS.map((name) => {
    const dir = joinPath(root, '.eureka', name)
    return { dir, marker: joinPath(dir, EUREKA_SKELETON_MARKER) }
  })
}

/**
 * 建 init 骨架（仅目录 + .gitkeep）。拒绝路径时**零落盘**（不调用任何适配器写方法）。
 * 不创建 `.eureka/specs` / `.eureka/documents`（f25 并行在建，避免双写）。
 */
export async function initEurekaSkeleton(
  root: string,
  options: { fs?: EurekaFsAdapter; dryRun?: boolean } = {}
): Promise<EurekaInitResult> {
  const { fs = createWindowApiFsAdapter(), dryRun = false } = options
  const plan = planEurekaSkeleton(root)
  const result: EurekaInitResult = { ok: false, root, created: [], failed: [] }

  if (!isSafeRoot(root)) {
    return { ...result, refused: 'unsafe-root' }
  }
  if (!dryRun && (!fs.mkdir || !fs.writeFile)) {
    return { ...result, refused: 'no-write-adapter' }
  }

  if (dryRun) {
    return { ...result, ok: true, created: plan.map((entry) => entry.dir) }
  }

  for (const entry of plan) {
    try {
      await fs.mkdir!(entry.dir)
      await fs.writeFile!(entry.marker, '')
      result.created.push(entry.dir)
    } catch (error) {
      result.failed.push({ path: entry.dir, reason: (error as Error)?.message ?? 'unknown' })
    }
  }

  return { ...result, ok: result.failed.length === 0 }
}

export interface UseEurekaProbeReturn {
  phase: EurekaProbePhase
  result: EurekaProbeResult | null
  initResult: EurekaInitResult | null
  error: string | null
  probe: () => Promise<EurekaProbeResult | null>
  initSkeleton: () => Promise<EurekaInitResult | null>
  decline: () => void
}

/**
 * renderer hook：调用探测、管理 loading/error/result，暴露 probe() 与 initSkeleton()。
 * init 仅在建目录；非权威缺失（degraded / 已知存在）一律拒绝且零落盘。
 */
export function useEurekaProbe(root: string, options: UseEurekaProbeOptions = {}): UseEurekaProbeReturn {
  const [phase, setPhase] = useState<EurekaProbePhase>('idle')
  const [result, setResult] = useState<EurekaProbeResult | null>(null)
  const [initResult, setInitResult] = useState<EurekaInitResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const adapterRef = useRef<EurekaFsAdapter | null>(null)
  const inFlightRef = useRef(false)

  const getAdapter = useCallback((): EurekaFsAdapter => {
    if (options.fs) {
      return options.fs
    }
    if (!adapterRef.current) {
      adapterRef.current = createWindowApiFsAdapter()
    }
    return adapterRef.current
  }, [options.fs])

  const runProbe = useCallback(async (): Promise<EurekaProbeResult | null> => {
    if (inFlightRef.current) {
      return null
    }
    inFlightRef.current = true
    setError(null)
    setPhase('probing')
    try {
      const next = await probeEureka(root, {
        timeoutMs: options.timeoutMs,
        fs: getAdapter(),
        now: options.now
      })
      setResult(next)
      setPhase(isAuthoritative(next) ? 'ready' : 'degraded')
      return next
    } catch (cause) {
      setError((cause as Error)?.message ?? 'probe failed')
      setPhase('error')
      return null
    } finally {
      inFlightRef.current = false
    }
  }, [root, options.timeoutMs, options.now, getAdapter])

  const runInit = useCallback(async (): Promise<EurekaInitResult | null> => {
    if (!result || !isEurekaMissing(result)) {
      setError('init refused: probe result is not an authoritative missing state')
      return null
    }
    setError(null)
    setPhase('initializing')
    try {
      const outcome = await initEurekaSkeleton(root, { fs: getAdapter() })
      setInitResult(outcome)
      if (!outcome.ok) {
        setError(outcome.refused ?? 'init failed')
        setPhase('error')
        return outcome
      }
      const next = await probeEureka(root, {
        timeoutMs: options.timeoutMs,
        fs: getAdapter(),
        now: options.now
      })
      setResult(next)
      setPhase('initialized')
      return outcome
    } catch (cause) {
      setError((cause as Error)?.message ?? 'init failed')
      setPhase('error')
      return null
    }
  }, [root, result, options.timeoutMs, options.now, getAdapter])

  const decline = useCallback(() => {
    setPhase('declined')
  }, [])

  return {
    phase,
    result,
    initResult,
    error,
    probe: runProbe,
    initSkeleton: runInit,
    decline
  }
}

export default useEurekaProbe
