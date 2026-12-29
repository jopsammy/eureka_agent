// src/main/apiServer/portSpectrum.ts
// E59（F14d / SB8 · L1）：端口谱集中解析器（唯一真相源 = 同目录 port_spectrum.json）。
//
// 设计约束：
//  - 纯 Node（不 import electron），可被 tsx/单测直接执行（对端 = 端口选取 / 数据落点求值）。
//  - 全同步：`resolvePort('cdp')` 必须在 `app.commandLine.appendSwitch` 之前完成（index.ts 模块顶层）。
//  - 优先级：专用 env > offset + base；数据落点：专用 env > default。
//  - 可用口选取：free_scan 服务跳过 Windows TCP 保留段与在占口（netstat 快照，短 TTL 缓存）。
//
// 变更文档：.trae/documents/20261002_模块0_端口谱集中化与可偏移E59.md

import { execFileSync, execSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import spectrum from './port_spectrum.json'

export interface ServiceSpec {
  base: number
  env: string
  pick: 'sequential' | 'free_scan' | 'external' | 'canonical'
  avoid_reserved?: boolean
  scan_limit?: number
  fallback_limit?: number
  canonical?: number
  mode?: string
  preferred?: string
  fallback?: {
    order?: string
    from?: number
    to?: number
    scan_limit?: number
    only_when?: string
    owner?: string
  }
}

/** f36 W6：`ports.kernel` 投影来源（只读投影自证；消费方**不得**据此反推寻址）。 */
export type KernelProjectionSource = 'lease' | 'si' | 'absent'

export interface RuntimePorts {
  instanceTag: string
  pid: number
  asOf: string
  mode: 'dev' | 'self-iteration'
  appVersion?: string
  spectrumOffset: number
  /**
   * f36 W6：kernel 投影来源——`lease`（W2 租约投影）/ `si`（自迭代独占谱口）/ `absent`（无有效租约）。
   * 该字段**只描述本文件的投影来源**，不是第二寻址源；寻址权威仍是 lease（`resolveInstanceKernelPort`）。
   */
  source?: KernelProjectionSource
  ports: {
    vite: number
    cdp: number | null
    api: number | null
    // D15（f36 W8）：kernel 是 **lease 的只读投影**。lease 不可用 ⇒ null + WARN（不猜、不扫描）。
    kernel: number | null
    bridge: number | null
  }
}

const SERVICES = spectrum.services as Record<string, ServiceSpec>

/** 项目根：env 优先；否则自 __dirname 向上寻找同时含 modules/ 与 public/ 的目录。 */
export function getProjectRoot(): string {
  const envRoot = process.env[spectrum.project_root_env]
  if (envRoot) return envRoot
  let dir = __dirname
  for (let i = 0; i < 8; i++) {
    try {
      if (fs.existsSync(path.join(dir, 'modules')) && fs.existsSync(path.join(dir, 'public'))) {
        return dir
      }
    } catch {
      /* ignore */
    }
    const parent = path.dirname(dir)
    if (parent === dir) break
    dir = parent
  }
  return process.cwd()
}

export function isSelfIteration(): boolean {
  return process.env[spectrum.self_iteration.env] === '1'
}

/** 整体偏移：EUREKA_SPECTRUM_OFFSET 优先；自迭代模式 = 20000 + suffix*100；否则 default_offset。 */
export function getOffset(): number {
  const raw = process.env[spectrum.offset_env]
  if (raw !== undefined && raw !== '' && !Number.isNaN(Number(raw))) return Number(raw)
  if (isSelfIteration()) {
    const suffix = Number(process.env[spectrum.self_iteration.suffix_env] || '0')
    const extra = Number.isNaN(suffix) ? 0 : suffix
    return spectrum.self_iteration.offset + extra * 100
  }
  return spectrum.default_offset
}

export function instanceTag(): string {
  const envTag = process.env[spectrum.instance_tag_env]
  if (envTag) return envTag
  const offset = getOffset()
  if (isSelfIteration()) return `self-iteration-${offset}`
  return offset === 0 ? 'dev-default' : `dev-${offset}`
}

/** 端口解析（仅 env > offset+base，不做可用口扫描）。 */
export function resolvePort(name: string): number {
  const svc = SERVICES[name]
  if (!svc) throw new Error(`[portSpectrum] unknown service '${name}'`)
  const envVal = process.env[svc.env]
  if (envVal !== undefined && envVal !== '' && !Number.isNaN(Number(envVal))) return Number(envVal)
  return svc.base + getOffset()
}

// ---- 占用口 / 保留段快照（同步，带 TTL 缓存） ------------------------------------
let _usedCache: { at: number; ports: Set<number> } | null = null
let _reservedCache: { at: number; ranges: Array<[number, number]> } | null = null
const USED_TTL_MS = 2000
const RESERVED_TTL_MS = 60_000

function listeningPorts(): Set<number> {
  const now = Date.now()
  if (_usedCache && now - _usedCache.at < USED_TTL_MS) return _usedCache.ports
  const ports = new Set<number>()
  try {
    const out = execSync('netstat -ano', { encoding: 'utf8', windowsHide: true })
    for (const line of out.split(/\r?\n/)) {
      const t = line.trim()
      if (!t.toLowerCase().includes('listen')) continue
      const parts = t.split(/\s+/)
      const local = parts[1] || ''
      const m = local.match(/:(\d+)$/)
      if (m) ports.add(Number(m[1]))
    }
  } catch {
    /* netstat 不可用时视为空集（fail-open 于扫描，bind 仍由消费者 fail-loud） */
  }
  _usedCache = { at: now, ports }
  return ports
}

/** Windows TCP 保留段（netsh excludedportrange）。绑定保留段必 WinError 10013 静默失败。 */
function reservedPortRanges(): Array<[number, number]> {
  const now = Date.now()
  if (_reservedCache && now - _reservedCache.at < RESERVED_TTL_MS) return _reservedCache.ranges
  const ranges: Array<[number, number]> = []
  try {
    const out = execSync('netsh int ipv4 show excludedportrange protocol=tcp', {
      encoding: 'utf8',
      windowsHide: true
    })
    for (const line of out.split(/\r?\n/)) {
      const m = line.trim().match(/^(\d+)\s+(\d+)(\s|$)/)
      if (m) ranges.push([Number(m[1]), Number(m[2])])
    }
  } catch {
    /* 非 Windows / netsh 不可用：无保留段信息 */
  }
  _reservedCache = { at: now, ranges }
  return ranges
}

function isReserved(port: number, ranges: Array<[number, number]>): boolean {
  return ranges.some(([s, e]) => port >= s && port <= e)
}

/** free_scan：自 startCandidate 起顺序 +1 探测，跳过保留段与在占口；全占 = fail-loud。 */
export function pickFreePortSync(name: string, startCandidate: number): number {
  const svc = SERVICES[name]
  if (!svc) throw new Error(`[portSpectrum] unknown service '${name}'`)
  const limit = svc.scan_limit ?? 20
  const used = listeningPorts()
  const reserved = svc.avoid_reserved ? reservedPortRanges() : []
  for (let p = startCandidate; p <= startCandidate + limit; p++) {
    if (isReserved(p, reserved)) continue
    if (used.has(p)) continue
    return p
  }
  throw new Error(
    `[portSpectrum] no free port for '${name}' in [${startCandidate}, ${startCandidate + limit}] (fail-loud)`
  )
}

/** 服务最终口：sequential 直接返回解析值；free_scan 选可用口；external 返回期望口（非寻址用）。 */
export function resolveServicePort(name: string): number {
  const cand = resolvePort(name)
  const pick = SERVICES[name].pick
  if (pick === 'free_scan') return pickFreePortSync(name, cand)
  if (pick === 'external') {
    // F14d/SB8·F-1（C1）：external = 由**外部绑定者**决定实际口（桥由 Python 侧先绑）。
    // 本函数仅返回**期望口**，结果**非寻址用**；实际口权威在 sidecar——
    // 寻址请用 resolveBridgeActualBase()（读 sidecar）。
    return cand
  }
  return cand
}

// ---- D15 核地址解析（f36 W8）：lease 唯一权威 + canonical 单次探测 ------------------
//
// 依据：`.trae/specs/f36-kernel-independence/ledger/D15_canonical_lease_ports.md` §2.4 / §2.7。
// 消费方**永不扫描、永不自行计算端口**：
//   1. lease（`kernel_instance.json`，kind="kernel_lease"）健康校验通过 → actualPort；
//   2. lease 缺失/失效 → 仅探测 canonical 4096 **一次**（附身份谓词；身份不可判定 ⇒ 不采用）；
//   3. 仍失败 → 显式错误 / null（不扫描、不读 runtime_ports 旧值）。
// runtime_ports.json 降为 lease 的只读投影，**不得**反向成为寻址依据。
//
// 旧链（R8-2c：runtime_ports.ports.kernel → base 兜底）随 D15 作废；原文保真：
// 「解析链（只读，不 spawn/kill——共享守卫在 OpenCodeKernelManager）：① dev-default
//  `test_reports/runtime_ports.json` 的 `ports.kernel`（运行时权威…）；② 缺席 / 损坏 /
//  非正整数 → 谱期望口 base（4096）兜底」。

export interface KernelLease {
  schemaVersion?: string
  kind?: string
  leaseSchemaRev?: string
  leaseId?: string
  guardPid?: number
  pid?: number
  kernelPid?: number
  canonicalPort?: number
  actualPort?: number
  state?: string
  adopted?: boolean
  fallback?: { used?: boolean; reason?: string | null; from?: number | null }
  [key: string]: unknown
}

/** 消费方解析注入面（测试/诊断用；生产默认走真实 fs / curl / netstat）。 */
export interface KernelResolveDeps {
  /** 文件读取替身（返回 null = 文件缺席/不可读）。 */
  readFile?: (file: string) => string | null
  /** PID 存活判定替身。 */
  isPidAlive?: (pid: number) => boolean
  /** `/api/health` 200 判定替身（同步）。 */
  isHealthOk?: (port: number) => boolean
  /** 端口 LISTENING owner PID 列表替身（用于 lease.pid 与 owner 一致性校验）。 */
  listenerPids?: (port: number) => number[]
  /** canonical 单次探测的身份谓词替身（W-6；默认为出生证 exePath 比对）。 */
  identityOk?: (port: number, listenerPids: number[]) => boolean
}

/** D15 消费方显式解析失败（不猜口、不扫描；调用方须 fail-loud）。 */
export class KernelAddressResolutionError extends Error {
  readonly code = 'KERNEL_ADDRESS_UNRESOLVED'
  constructor(message: string) {
    super(message)
    this.name = 'KernelAddressResolutionError'
  }
}

const DEFAULT_READ_FILE = (file: string): string | null => {
  try {
    return fs.readFileSync(file, 'utf-8')
  } catch {
    return null
  }
}

/** lease 路径：env 优先（测试/编排覆盖），否则 W2 默认落点。 */
export function resolveKernelLeasePath(): string {
  const envPath = process.env.EUREKA_KERNEL_LEASE_PATH
  if (envPath && envPath.trim() !== '') return envPath
  return path.join(getProjectRoot(), 'modules', '模块0_核适配层', 'data', 'logs', 'kernel_instance.json')
}

function defaultIsPidAlive(pid: number): boolean {
  if (!Number.isInteger(pid) || pid <= 0) return false
  try {
    // signal 0 = 仅探测存在性；Windows 下 Node 亦支持（不发送真实信号）。
    process.kill(pid, 0)
    return true
  } catch (error) {
    // EPERM = 进程存在但无权限（仍视为存活）；ESRCH = 不存在。
    return (error as NodeJS.ErrnoException).code === 'EPERM'
  }
}

const CURL_BIN = process.platform === 'win32' ? 'curl.exe' : 'curl'
const CURL_NULL = process.platform === 'win32' ? 'NUL' : '/dev/null'

let _kernelHealthCache: { at: number; port: number; ok: boolean } | null = null
const KERNEL_HEALTH_TTL_MS = 1000

/** canonical / lease 健康 = `GET /api/health` 200（短超时；同步实现，供模块顶层解析）。 */
function defaultKernelHealthOk(port: number, timeoutMs = 1500): boolean {
  const now = Date.now()
  if (_kernelHealthCache && _kernelHealthCache.port === port && now - _kernelHealthCache.at < KERNEL_HEALTH_TTL_MS) {
    return _kernelHealthCache.ok
  }
  let ok = false
  try {
    const out = execFileSync(
      CURL_BIN,
      ['-s', '-o', CURL_NULL, '-w', '%{http_code}', '-m', String(Math.max(1, Math.ceil(timeoutMs / 1000))),
        `http://127.0.0.1:${port}/api/health`],
      { encoding: 'utf8', windowsHide: true, timeout: timeoutMs + 500, stdio: ['ignore', 'pipe', 'ignore'] }
    )
    const code = Number(String(out).trim().split(/\r?\n/).pop())
    ok = code === 200
  } catch {
    ok = false
  }
  _kernelHealthCache = { at: now, port, ok }
  return ok
}

function isProkaryonKernel(): boolean {
  return (process.env.EUREKA_KERNEL_BACKEND ?? '').trim().toLowerCase() === 'prokaryon'
}

/**
 * opencode 发布资产的平台/架构目录名（单点 helper；portSpectrum 与 OpenCodeKernelManager 共用）。
 * 2026-12-29 review #43：原先两处各写死一份（linux-x64 / darwin-arm64 / windows-x64）——
 * 抽成单点，arch 按传入值派生。
 * 说明：仓库只验证过 linux-x64 / win32-x64 资产；arm64 资产未在仓库/未验证（按 darwin-arm64 /
 * linux-arm64 目录名派生，仅名称推导，不承诺资产存在）。
 */
export function opencodeArchDir(platform: NodeJS.Platform, arch: NodeJS.Architecture | string): string {
  const os = platform === 'win32' ? 'windows' : platform === 'darwin' ? 'darwin' : 'linux'
  const a =
    arch === 'arm64' ? 'arm64' : arch === 'x64' ? 'x64' : arch === 'ia32' ? 'ia32' : String(arch)
  return `opencode-${os}-${a}`
}

/** 本工程核期望可执行路径（env 优先；否则由工程根派生，不写死盘符）。 */
function expectedKernelBin(): string {
  const explicit = (process.env.EUREKA_KERNEL_BIN ?? '').trim()
  if (explicit) return explicit
  // prokaryon 核不是 opencode 二进制：不以 opencode 出生证路径作为 canonical 身份依据（lease 为权威）。
  if (isProkaryonKernel()) return ''
  const projectRoot = (process.env.EUREKA_PROJECT_ROOT ?? '').trim() || getProjectRoot()
  const binName = process.platform === 'win32' ? 'opencode.exe' : 'opencode'
  const archDir = opencodeArchDir(process.platform, process.arch)
  return path.join(projectRoot, 'opencode', 'packages', 'opencode', 'dist', archDir, 'bin', binName)
}

const _normPath = (value: string): string => path.normalize(value).toLowerCase()

/**
 * canonical 单次探测的**身份谓词**（W-6）：healthz 200 不足以采用。
 * TS 侧取 W2 出生证 `runtime/kernel_birth/<pid>.json` 的 exePath（F1）比对；
 * 出生证缺失 / 不可读 / 不匹配 ⇒ 不可判定 ⇒ **不采用**（fail-closed）。
 * 完整 F1/F2/F3 三态矩阵在 W2 guard 内（`B0_design.md` §4.9），本处只做消费侧否决。
 */
function defaultIdentityOk(_port: number, listenerPids: number[]): boolean {
  if (listenerPids.length === 0) return false
  const expectedBinary = expectedKernelBin()
  // prokaryon（或未配置期望二进制）：无 opencode 出生证形态，身份谓词不适用；
  // 正常路径走 lease（kind=kernel_lease + pid/health 校验），canonical 仅回退。
  if (!expectedBinary) return true
  const birthDir =
    (process.env.EUREKA_KERNEL_BIRTH_DIR ?? '').trim() || path.join(getProjectRoot(), 'runtime', 'kernel_birth')
  const expected = _normPath(expectedBinary)
  for (const pid of listenerPids) {
    try {
      const raw = fs.readFileSync(path.join(birthDir, `${pid}.json`), 'utf-8')
      const cert = JSON.parse(raw) as { exePath?: unknown }
      const exePath = typeof cert.exePath === 'string' ? cert.exePath : ''
      if (exePath && _normPath(exePath) === expected) return true
    } catch {
      /* 无出生证 / 损坏 → 继续（最终判不可判定） */
    }
  }
  return false
}

function normalizeDeps(deps?: KernelResolveDeps): Required<Omit<KernelResolveDeps, 'readFile'>> & {
  readFile: (file: string) => string | null
} {
  return {
    readFile: deps?.readFile ?? DEFAULT_READ_FILE,
    isPidAlive: deps?.isPidAlive ?? defaultIsPidAlive,
    isHealthOk: (port) => (deps?.isHealthOk ?? defaultKernelHealthOk)(port),
    listenerPids: deps?.listenerPids ?? findPortListenerPids,
    identityOk: deps?.identityOk ?? defaultIdentityOk
  }
}

/** 读 lease；缺席 / 损坏 / 非 `kind:"kernel_lease"` → null（不伪造）。 */
export function readKernelLease(deps?: KernelResolveDeps): KernelLease | null {
  const readFile = deps?.readFile ?? DEFAULT_READ_FILE
  const raw = readFile(resolveKernelLeasePath())
  if (!raw) return null
  try {
    const parsed: unknown = JSON.parse(raw)
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return null
    const lease = parsed as KernelLease
    if (lease.kind !== 'kernel_lease') return null
    return lease
  } catch {
    return null
  }
}

/**
 * lease 健康校验（D15 §2.4）：`state=ready ∧ pid 活 ∧ (owner 可观则 pid==owner) ∧ healthz 200`。
 * 返回 actualPort；任一不满足 → null（不采用，进入 canonical 单次探测）。
 */
export function validateKernelLease(lease: KernelLease | null, deps?: KernelResolveDeps): number | null {
  if (!lease) return null
  if (lease.kind !== 'kernel_lease') return null
  if (lease.state !== 'ready') return null
  const pid = typeof lease.pid === 'number' ? lease.pid : lease.kernelPid
  if (typeof pid !== 'number' || !Number.isInteger(pid) || pid <= 0) return null
  const port = lease.actualPort
  if (typeof port !== 'number' || !Number.isInteger(port) || port <= 0) return null
  const d = normalizeDeps(deps)
  if (!d.isPidAlive(pid)) return null
  // owner 一致性：netstat 可观时（非空）必须命中 lease.pid；不可观（空）不据此否决。
  const listeners = d.listenerPids(port)
  if (listeners.length > 0 && !listeners.includes(pid)) return null
  if (!d.isHealthOk(port)) return null
  return port
}

/** lease 投影（**只用 lease**，不回落 canonical）：供 `buildRuntimePorts` 使用。 */
export function resolveLeaseKernelPort(deps?: KernelResolveDeps): number | null {
  return validateKernelLease(readKernelLease(deps), deps)
}

/** canonical 单次探测（含身份谓词）；不采用 → null。**不做任何端口枚举**。 */
let _canonicalProbeCache: { at: number; port: number | null } | null = null
const CANONICAL_PROBE_TTL_MS = 2000

export function resolveCanonicalKernelPort(deps?: KernelResolveDeps): number | null {
  if (!deps && _canonicalProbeCache && Date.now() - _canonicalProbeCache.at < CANONICAL_PROBE_TTL_MS) {
    return _canonicalProbeCache.port
  }
  const d = normalizeDeps(deps)
  const port = Number(SERVICES.kernel.canonical ?? SERVICES.kernel.base)
  const result = (() => {
    if (!d.isHealthOk(port)) return null
    const listeners = d.listenerPids(port)
    if (!d.identityOk(port, listeners)) {
      console.warn(
        '[portSpectrum] canonical 核口健康但身份不可判定 → 不采用（fail-closed；不把未知进程当核）',
        { port, listenerPids: listeners }
      )
      return null
    }
    console.warn('[portSpectrum] lease 缺失/失效 → 采用 canonical 单次探测结果（临时地址，由 guardian 归位）', {
      port
    })
    return port
  })()
  if (!deps) _canonicalProbeCache = { at: Date.now(), port: result }
  return result
}

/**
 * D15 统一解析：lease（健康校验）→ canonical 单次探测 → null。
 * 不读 runtime_ports、不扫描、不猜。
 */
export function tryResolveSharedKernelPort(deps?: KernelResolveDeps): number | null {
  const leasePort = resolveLeaseKernelPort(deps)
  if (leasePort !== null) return leasePort
  return resolveCanonicalKernelPort(deps)
}

/**
 * shared 核地址**预览/展示**解析（W-2：`EurekaInstanceLauncher` 等残留消费方经此继承）。
 *
 * - **lease 优先 + 健康校验**（`resolveLeaseKernelPort`）；命中 → actualPort；
 * - lease 不可用 → **canonical 单次探测（健康 + 身份谓词）**；命中 → 4096；
 * - 两者皆不可用 → 返回 **谱声明 canonical 期望口**并 WARN——**仅供预览/展示，不得作为寻址依据**
 *   （preview/getInstanceInfo 的显示值；寻址权威 = `resolveInstanceKernelPort`，失败必须 fail-loud）。
 * - 本函数**绝不**无校验直读 `runtime_ports`（D15 W-2 禁止项）；
 *   f36 W6 收紧：租约缺失时先走健康/身份校验的 canonical 单次探测，再落预览值。
 */
export function resolveSharedKernelPort(deps?: KernelResolveDeps): number {
  const resolved = tryResolveSharedKernelPort(deps)
  if (resolved !== null) return resolved
  const preview = Number(SERVICES.kernel.canonical ?? SERVICES.kernel.base)
  console.warn(
    '[portSpectrum] 共享核 lease 不可用且 canonical 单次探测未通过 → resolveSharedKernelPort 返回 canonical 期望口用于**预览/展示**；' +
      '不得作为寻址依据（寻址请走 resolveInstanceKernelPort，缺失即 fail-loud）',
    { port: preview, lease: resolveKernelLeasePath() }
  )
  return preview
}

/**
 * 本实例**核口**解析（D15，寻址权威）：baseline（offset=0）与 offset 实例**同一入口**——
 * lease 优先，失效 → canonical 单次探测；仍失败 → 显式错误。自迭代（SI）保持 `base+offset` 独占。
 */
export function resolveInstanceKernelPort(deps?: KernelResolveDeps): number {
  // SI（自迭代）保持既有语义：base+offset 独占，从该口起 free_scan（不接 lease/guard）。
  if (isSelfIteration()) return pickFreePortSync('kernel', resolvePort('kernel'))
  const port = tryResolveSharedKernelPort(deps)
  if (port === null) {
    throw new KernelAddressResolutionError(
      `共享核地址不可解析：lease 缺失/失效（${resolveKernelLeasePath()}）且 canonical 4096 单次探测失败/身份不可判定。` +
        `请先启动 kernel guardian（STARTUP.md §二）。不得扫描端口或读取 runtime_ports 旧值。`
    )
  }
  return port
}

/** 监听某端口的 PID 列表（netstat 实时快照）。 */
export function findPortListenerPids(port: number): number[] {
  const pids = new Set<number>()
  try {
    const out = execSync('netstat -ano', { encoding: 'utf8', windowsHide: true })
    for (const line of out.split(/\r?\n/)) {
      const t = line.trim()
      if (!t.toLowerCase().includes('listen')) continue
      const parts = t.split(/\s+/)
      const local = parts[1] || ''
      if (!local.endsWith(`:${port}`)) continue
      const pid = Number(parts[parts.length - 1])
      if (Number.isFinite(pid) && pid !== 0) pids.add(pid)
    }
  } catch {
    /* ignore */
  }
  return [...pids]
}

// ---- 数据落点解析 --------------------------------------------------------------
export interface ResolveOpts {
  userData?: string
}

function expandDefault(tpl: string, opts?: ResolveOpts): string {
  if (tpl.startsWith('<home>/') || tpl.startsWith('~/')) {
    return path.join(os.homedir(), tpl.slice(tpl.startsWith('<home>/') ? 7 : 2))
  }
  if (tpl.startsWith('<userData>')) {
    if (!opts?.userData) {
      throw new Error('[portSpectrum] resolveDataRoot needs opts.userData for <userData> default')
    }
    return opts.userData + tpl.slice('<userData>'.length)
  }
  if (tpl.startsWith('<projectRoot>/')) {
    return path.join(getProjectRoot(), tpl.slice('<projectRoot>/'.length))
  }
  if (path.isAbsolute(tpl)) return tpl
  return path.join(getProjectRoot(), tpl)
}

/** 数据落点解析：专用 env > default（支持 ~ / <home> / <userData> / <projectRoot> / 相对项目根）。 */
export function resolveDataRoot(key: string, opts?: ResolveOpts): string {
  const spec = (spectrum.data_roots as Record<string, { env: string; default: string }>)[key]
  if (!spec) throw new Error(`[portSpectrum] unknown data root '${key}'`)
  const envVal = process.env[spec.env]
  if (envVal) return envVal
  return expandDefault(spec.default, opts)
}

/** 自迭代模式下的数据根基址（E61 深隔离；E59 提供能力位）。 */
export function selfIterationDataBase(): string {
  return path.join(getProjectRoot(), '.eureka-self-iteration', instanceTag())
}

/**
 * E61（F14d/SB8·L3，2026-10-02）：「自迭代模式」数据落点**进程内自应用**。
 *
 * 背景：`start_dev.py --self-iteration` 只覆盖 **dev 编排路径**；**发行版（打包实例）不经
 * 该脚本** ⇒ 仅设 `EUREKA_SELF_ITERATION=1` 时 userData / opencode config / 账本 / 日志
 * 未重定向（撞单例锁 / 交叉写）。本函数让「自迭代模式」在**任意启动路径**下都完整两套。
 *
 * 幂等：仅对**未显式设置**的 env 赋值（不覆盖 `start_dev.py` 已注入值）；非自迭代模式为空操作。
 * 时序：须早于 `config.ts` 的 userData 重定向与各消费方模块读取 env（见 index.ts 导入顺序）。
 *
 * @returns 实际赋值的 env 映射（供日志/证据；空对象 = 非自迭代或全已设置）
 */
export function ensureSelfIterationEnv(): Record<string, string> {
  const applied: Record<string, string> = {}
  if (!isSelfIteration()) return applied
  const base = selfIterationDataBase()
  const mapping: Record<string, string> = {
    EUREKA_DEV_USER_DATA: path.join(base, 'userData'),
    // F21 M2（2026-10-08）：fixf 对齐——核实际读取 <XDG_CONFIG_HOME>/opencode/opencode.json
    // （opencode core/global.ts:13）；原 <base>/opencode.json 只覆盖 start_dev 路径
    // （start_dev.py:486-488 fixf），packaged 纯 env 路径复现「核读不到 provider/agent
    // ⇒ 回合必败」症状（F21 M1 A-3）。与 XDG_CONFIG_HOME 同步推导（双源不漂移）。
    // 变更档：.trae/documents/20261008_模块0_自迭代隔离补口与STARTUP多开指引.md。
    EUREKA_KERNEL_CONFIG_PATH: path.join(base, 'opencode-config', 'opencode', 'opencode.json'),
    // F21 M2（2026-10-08）：治理锚点目录收口——SI 桥独占写 <base>/.anchors（dev 由
    // start_dev 注入同键；packaged 由主进程代管桥继承本 env）。目录名带点 = 核内
    // Homura 写权限「中段 .anchors 通配」allow 变体（Madoka 编译展开）的兼容键。
    // 非 SI 空操作（基线/浅隔离保持共享 <root>/.anchors 单写者）。
    EUREKA_BRIDGE_ANCHORS_DIR: path.join(base, '.anchors'),
    // F14d/SB8/L3 U-4b 乙+ 批2：核数据落点用 opencode **实际读取**的 XDG_DATA_HOME（global.ts:11），
    // 取代原无效的 OPENCODE_DATA_DIR（源码零命中）。仅自迭代模式赋值 ⇒ shared 模式不隔离（共用全局核 DB）。
    XDG_DATA_HOME: path.join(base, 'opencode-data'),
    // F14d/SB8/L3 U-4b 乙+ 批4（人类 2026-10-04 裁决甲+）：补齐 opencode 另三 XDG 根
    // cache/config/state（global.ts:12-14）——批2 仅隔离 data ⇒ cache/config/state 仍共享
    // （GN-004 F14a_77 S-1）；state 另承载全局 flock（global.ts:33 + util/flock.ts:19-22）。
    XDG_CACHE_HOME: path.join(base, 'opencode-cache'),
    XDG_CONFIG_HOME: path.join(base, 'opencode-config'),
    XDG_STATE_HOME: path.join(base, 'opencode-state'),
    EUREKA_LEDGER_PATH: path.join(base, 'events.jsonl'),
    EUREKA_SUBMISSION_LEDGER_PATH: path.join(base, 'submission_events.jsonl'),
    EUREKA_BRIDGE_LOG_DIR: path.join(base, 'logs'),
    EUREKA_BRIDGE_STDERR_PATH: path.join(base, 'bridge_stderr.log'),
    EUREKA_BRIDGE_GUARDIAN_EVENTS: path.join(base, 'bridge_guardian_events.log')
  }
  for (const [key, value] of Object.entries(mapping)) {
    if (!process.env[key]) {
      process.env[key] = value
      applied[key] = value
    }
  }
  if (Object.keys(applied).length > 0) {
    try {
      fs.mkdirSync(base, { recursive: true })
    } catch {
      /* 落点创建失败不阻断（消费方自身 fail-loud） */
    }
  }
  return applied
}

// ---- 实际端口可发现落点 --------------------------------------------------------
export function resolveRuntimePortsPath(): string {
  const envPath = process.env[spectrum.discovery.runtime_ports_file.env]
  if (envPath) return envPath
  // packaged：缺省落用户数据根（不写安装目录 / 工程根 test_reports）。
  const packaged =
    (process.env.EUREKA_IS_PACKAGED ?? process.env.EUREKA_PACKAGED ?? '').trim() === '1'
  if (packaged) {
    const userData = (process.env.EUREKA_USER_DATA_DIR ?? '').trim()
    if (userData) return path.join(userData, 'eureka', 'runtime_ports.json')
  }
  const def = expandDefault(spectrum.discovery.runtime_ports_file.default)
  if (instanceTag() === 'dev-default') return def
  return def.replace(/runtime_ports\.json$/, `runtime_ports_${instanceTag()}.json`)
}

/** 合并写 runtime_ports.json（部分写不覆盖既有键；供 server.ts / index.ts 各自补齐）。 */
export function writeRuntimePorts(
  partial: Omit<Partial<RuntimePorts>, 'ports'> & { ports?: Partial<RuntimePorts['ports']> }
): string {
  const p = resolveRuntimePortsPath()
  let cur: Partial<RuntimePorts> = {}
  try {
    cur = JSON.parse(fs.readFileSync(p, 'utf-8')) as Partial<RuntimePorts>
  } catch {
    /* 首写 */
  }
  const merged: Partial<RuntimePorts> = {
    ...cur,
    ...partial,
    ports: { ...(cur.ports || {}), ...(partial.ports || {}) } as RuntimePorts['ports']
  }
  fs.mkdirSync(path.dirname(p), { recursive: true })
  fs.writeFileSync(p, JSON.stringify(merged, null, 2), 'utf-8')
  return p
}

// ---- 桥实际口真相源：sidecar（bridge_instance.json） --------------------------
// F14d/SB8·F-1（C1/C2）：桥由 Python 绑定者写 sidecar（实际口 + ready + pid + boundAtMs）。
// 路径 env `EUREKA_BRIDGE_SIDECAR_PATH` 优先（写方与读方共读）；缺省 =
// `<EUREKA_BRIDGE_LOG_DIR or <projectRoot>/modules/模块0_核适配层/data/logs>/bridge_instance.json`。

export interface BridgeSidecar {
  schemaVersion?: string
  ready?: boolean
  instanceTag?: string
  pid?: number
  bridgeHost?: string
  bridgePort?: number
  boundAtMs?: number
  [key: string]: unknown
}

/** 解析 sidecar 路径（与 Python `resolve_sidecar_path()` 共读同一 env，绝对路径）。 */
export function resolveBridgeSidecarPath(): string {
  const envPath = process.env.EUREKA_BRIDGE_SIDECAR_PATH
  if (envPath) return envPath
  const logDir = process.env.EUREKA_BRIDGE_LOG_DIR
  if (logDir) return path.join(logDir, 'bridge_instance.json')
  return path.join(getProjectRoot(), 'modules', '模块0_核适配层', 'data', 'logs', 'bridge_instance.json')
}

/** 读 sidecar；缺席 / 损坏 / 非对象 = null（不伪造，调用方按 fail-loud 处理）。 */
export function readBridgeSidecar(): BridgeSidecar | null {
  try {
    const raw = fs.readFileSync(resolveBridgeSidecarPath(), 'utf-8')
    const obj = JSON.parse(raw) as unknown
    if (obj && typeof obj === 'object' && !Array.isArray(obj)) return obj as BridgeSidecar
    return null
  } catch {
    return null
  }
}

/**
 * F14d/SB8·F-1（C1）：桥**实际** base URL（寻址专用）——读 sidecar 实际口。
 * sidecar 就绪（ready=true 且 bridgePort 为数字）才返回 `http://host:port`；
 * 缺席 / 未就绪 / 无口 → **null**（不伪造、不回退 base+1；消费方按 fail-loud 处理）。
 */
export function resolveBridgeActualBase(): string | null {
  const sc = readBridgeSidecar()
  if (!sc || sc.ready !== true) return null
  const host = typeof sc.bridgeHost === 'string' && sc.bridgeHost ? sc.bridgeHost : '127.0.0.1'
  const port = typeof sc.bridgePort === 'number' ? sc.bridgePort : null
  if (port === null) return null
  return `http://${host}:${port}`
}

/** F14d/SB8·F-1（D2）：桥**实际**口（数字）——供核内 checkpoint URL 插值；未就绪/无口 → null。 */
export function resolveBridgeActualPort(): number | null {
  const sc = readBridgeSidecar()
  if (!sc || sc.ready !== true) return null
  return typeof sc.bridgePort === 'number' ? sc.bridgePort : null
}

/**
 * F14d/SB8·F-1（D1）：桥口解析失败——sidecar 缺席/未就绪且不可安全回退（fail-loud typed error）。
 * 消费方必须显式处理（失败关闭），**不得**静默回退默认口。
 */
export class BridgeAddressResolutionError extends Error {
  readonly code = 'BRIDGE_SIDECAR_MISSING'
  constructor(message: string) {
    super(message)
    this.name = 'BridgeAddressResolutionError'
  }
}

/**
 * F14d/SB8·F-1（D1/D7）：桥 base URL 的**运行时**解析（禁止模块顶层缓存/固化）。
 *
 * 解析链（对应 plans/03 §三.4 D1，**不静默回退硬编码 8770**）：
 *   ① env `EUREKA_BRIDGE_BASE_URL`（start_dev 注入，双保险）；
 *   ② sidecar **实际口**（权威运行时事实，`resolveBridgeActualBase()`）；
 *   ③ 谱**期望口**（仅**单实例基线** offset=0 允许回退，且 **WARN 显式**，非静默）；
 *   ④ 非基线（多开/自迭代）且 sidecar 缺席 → **fail-loud**（`BridgeAddressResolutionError`）。
 *
 * 单实例基线允许回退的用途：dev 冷启动窗口内 sidecar 尚未落盘时，期望口=base=8770 即实际口
 * （无顺延），且与既有单测/裸起场景等价；offset≠0 下期望口不可信（桥可能顺延），故 fail-loud。
 */
export function resolveBridgeBaseUrl(): string {
  const envBase = process.env.EUREKA_BRIDGE_BASE_URL
  if (envBase && envBase.trim() !== '') return envBase.trim().replace(/\/+$/, '')
  const actual = resolveBridgeActualBase()
  if (actual) return actual
  if (getOffset() === 0) {
    const port = resolveServicePort('bridge')
    console.warn('[portSpectrum] bridge sidecar 缺席/未就绪 → 回退谱期望口（显式 WARN，非静默硬编码 8770）', {
      port,
      sidecar: resolveBridgeSidecarPath()
    })
    return `http://127.0.0.1:${port}`
  }
  throw new BridgeAddressResolutionError(
    `bridge sidecar 缺席/未就绪且非单实例基线（offset=${getOffset()}）——不得回退默认口（fail-loud）。` +
      `请确认桥已启动并写出 sidecar：${resolveBridgeSidecarPath()}`
  )
}

/**
 * 组装本实例运行时端口记录。
 * cdp / api 仅在调用方显式提供（真实绑定/复验后）才纳入——避免「后写者把已落盘的实际口覆盖为 null」。
 *
 * F14d/SB8·F-1（C2，方向甲）：
 * - `bridge` 字段改为**同步读 sidecar 镜像**（消除「观察者 free_scan → base+1」第三个数）；
 *   sidecar 就绪 → 写**实际口**；缺席 → `null`（**不伪造、不 base+1**）。
 * - `api` 为**期望值**语义——实际口以 server.ts 落盘为准（见 port_spectrum.json api @comment）。
 */
export function buildRuntimePorts(
  opts?: {
    appVersion?: string
    cdp?: number | null
    api?: number | null
  },
  kernelDeps?: KernelResolveDeps
): RuntimePorts {
  const sidecar = readBridgeSidecar()
  const bridge: number | null =
    sidecar && sidecar.ready === true && typeof sidecar.bridgePort === 'number' ? sidecar.bridgePort : null
  if (bridge === null) {
    // sidecar 缺席/未就绪：如实记 null（消费方 fail-loud），绝不伪造 base+1。
    console.warn('[portSpectrum] bridge sidecar 缺席/未就绪 → runtime_ports.bridge=null（不伪造、不 base+1）', {
      path: resolveBridgeSidecarPath()
    })
  }
  // D15（f36 W8/W6）：shared 的 kernel 只写 **lease 投影**（缺失/失效 ⇒ null + WARN，不猜、不扫描）；
  // 自迭代（SI）核口为 base+offset 独占（无 guard/lease），保持既有语义。
  const si = isSelfIteration()
  const kernel: number | null = si ? pickFreePortSync('kernel', resolvePort('kernel')) : resolveLeaseKernelPort(kernelDeps)
  if (!si && kernel === null) {
    console.warn('[portSpectrum] kernel lease 缺失/失效 → runtime_ports.ports.kernel=null（不伪造、不扫描）', {
      lease: resolveKernelLeasePath()
    })
  }
  const source: KernelProjectionSource = si ? 'si' : kernel === null ? 'absent' : 'lease'
  const ports: RuntimePorts['ports'] = {
    vite: resolveServicePort('vite'),
    cdp: null,
    api: null,
    kernel,
    bridge
  }
  if (opts && 'cdp' in opts) ports.cdp = opts.cdp ?? null
  if (opts && 'api' in opts) ports.api = opts.api ?? null
  return {
    instanceTag: instanceTag(),
    pid: process.pid,
    asOf: new Date().toISOString(),
    mode: si ? 'self-iteration' : 'dev',
    appVersion: opts?.appVersion,
    spectrumOffset: getOffset(),
    source,
    ports
  }
}

export const PORT_SPECTRUM = spectrum
