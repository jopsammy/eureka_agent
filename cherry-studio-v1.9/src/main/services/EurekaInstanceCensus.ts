/**
 * f48 C1 · EurekaInstanceCensus —— 活实例计数 / isolation / owned-shared 归属发现。
 *
 * 只读：不写 state、不 kill、不按进程名匹配。所有副作用（枚举候选、壳进程存活+身份校验、
 * 端口 owner、runtime_ports）经 `CensusDeps` 注入，核心 `census()` 为可夹具复算的纯逻辑。
 *
 * 口径（与 topology §六(a) / §九 C1 brief 逐字一致）：
 * - `alive` = 该实例 Electron 壳进程 `state.pid` 存活且身份可核验；**不是**端口占用。
 *   残留 child 持端口但壳死 → dead；壳活端口未绑 → alive；身份不可核实 → unverifiable。
 * - `selfIsOnly = (aliveCount==1 && !hasUnverifiable && self∈alive && candidateSetComplete)`
 *   —— 四条件 AND；**禁止仅凭 aliveCount==1 判单实例**。
 * - 任一条件不满足 → `scope='multi'`（失效安全：视作存在其他实例，共享面不入 kill 集）。
 * - `isolation` 主判 = `state.isolation`，env/tag/offset 交叉核对，冲突记 WARN。
 * - `ownership`：`dev` 恒 owned；`bridge/hsg/kernel` 当且仅当 `rec.owned==true` 且 PID 经校验 → owned。
 *
 * 变更档：.eureka/.anchors/specs/f48-gui-tray-lifecycle（C1 / FC14）。
 */
import fs from 'node:fs'
import path from 'node:path'

export type Isolation = 'shared' | 'full'
export type ShellProbeState = 'alive' | 'dead' | 'unverifiable'
export type CensusScope = 'single' | 'multi'
export type ResourceOwnership = 'owned' | 'shared' | 'unverifiable'

/** 实例登记（start_dev_state.json）候选；仅列 census 关心字段，其余原样保留。 */
export interface InstanceRecord {
  tag?: string
  status?: string
  isolation?: string
  offset?: number
  pid?: number | string | null
  ports?: Record<string, number>
  dev?: { pid?: number | string | null; owned?: boolean }
  bridge?: { pid?: number | string | null; owned?: boolean }
  hsg?: { pid?: number | string | null; owned?: boolean; port?: number }
  kernel?: { pid?: number | string | null; owned?: boolean }
  runtimePorts?: string
  [key: string]: unknown
}

/** 候选枚举结果：`complete=false` 表示读取失败 / 权限缺口 / 缺失候选（失效安全）。 */
export interface CandidateEnumeration {
  records: InstanceRecord[]
  complete: boolean
}

/** 壳进程存活 + 身份校验结果。身份校验由注入方负责（PID 复用防护）。 */
export interface ShellProbe {
  state: ShellProbeState
  detail?: string
}

export interface RuntimePortsSnapshot {
  ports?: Record<string, number>
}

export interface OwnershipDescriptor {
  dev: ResourceOwnership
  bridge: ResourceOwnership
  hsg: ResourceOwnership
  kernel: ResourceOwnership
}

export interface CensusResult {
  aliveCount: number
  isolation: Isolation
  ownership: OwnershipDescriptor
  selfIsOnly: boolean
  scope: CensusScope
  /** 诊断字段（供 C2 / 证据复算）：存在 unverifiable 候选。 */
  hasUnverifiable: boolean
  /** 诊断字段：本实例自身壳进程被判 alive。 */
  selfInAlive: boolean
  /** 诊断字段：候选集枚举完整。 */
  candidateSetComplete: boolean
  aliveTags: string[]
  selfTag: string | null
  candidates: Array<{ tag: string | null; shell: ShellProbeState }>
  warnings: string[]
}

export interface CensusDeps {
  /** 枚举实例登记候选（事实面：test_reports/instances/<tag>/start_dev_state.json）。 */
  enumerateCandidates: () => CandidateEnumeration | Promise<CandidateEnumeration>
  /** 壳进程存活 + 身份校验（alive/dead/unverifiable）。 */
  probeShell: (record: InstanceRecord) => ShellProbe | Promise<ShellProbe>
  /** 端口 owner 解析（归属佐证；不用于定存活）。 */
  lookupPortOwner?: (port: number) => number | null | Promise<number | null>
  /** runtime_ports 事实面（可选；与 state.ports 交叉核对归属）。 */
  readRuntimePorts?: (record: InstanceRecord) => RuntimePortsSnapshot | null | Promise<RuntimePortsSnapshot | null>
  /** 本实例 tag（决定 self∈alive）。 */
  selfTag: string
  /** 自身 isolation env（交叉核对，冲突记 WARN；不覆盖 state.isolation）。 */
  envIsolation?: string
  /** 自身 offset（交叉核对）。 */
  offset?: number
}

const STOPPED_STATUSES = new Set(['stopped', 'absent'])

function normalizePid(value: unknown): number | null {
  if (typeof value === 'number' && Number.isInteger(value) && value > 0) return value
  if (typeof value === 'string' && value.trim() !== '') {
    const parsed = Number(value)
    if (Number.isInteger(parsed) && parsed > 0) return parsed
  }
  return null
}

function resolveIsolation(record: InstanceRecord | null, warnings: string[]): Isolation {
  const raw = record?.isolation
  if (raw === 'full') return 'full'
  if (raw === 'shared') return 'shared'
  if (raw !== undefined && raw !== null && raw !== '') {
    warnings.push(`state.isolation 非法值 ${String(raw)}，按 shared 处理`)
  }
  return 'shared'
}

function deriveOffsetFromTag(tag: string | null): number | null {
  if (!tag) return null
  const match = /(?:^|[-_])dev-(\d+)$/.exec(tag) ?? /(?:^|[-_])(\d+)$/.exec(tag)
  if (!match) return null
  const parsed = Number(match[1])
  return Number.isInteger(parsed) ? parsed : null
}

function crossCheckIsolation(record: InstanceRecord | null, deps: CensusDeps, warnings: string[]): void {
  const primary = resolveIsolation(record, warnings)
  if (deps.envIsolation && deps.envIsolation !== primary) {
    warnings.push(`isolation 冲突：state.isolation=${primary} env.EUREKA_ISOLATION=${deps.envIsolation}（以 state 为准）`)
  }
  const tag = record?.tag ?? deps.selfTag
  const tagOffset = deriveOffsetFromTag(tag ?? null)
  const recordOffset = typeof record?.offset === 'number' ? record.offset : null
  if (tagOffset !== null && recordOffset !== null && tagOffset !== recordOffset) {
    warnings.push(`offset 冲突：tag(${tag}) 推导=${tagOffset} state.offset=${recordOffset}`)
  }
  if (typeof deps.offset === 'number' && recordOffset !== null && deps.offset !== recordOffset) {
    warnings.push(`offset 冲突：env offset=${deps.offset} state.offset=${recordOffset}`)
  }
}

async function resolveOwnership(
  record: InstanceRecord | null,
  deps: CensusDeps,
  warnings: string[]
): Promise<OwnershipDescriptor> {
  if (!record) {
    return { dev: 'unverifiable', bridge: 'unverifiable', hsg: 'unverifiable', kernel: 'unverifiable' }
  }
  const verify = async (rec: { pid?: number | string | null; owned?: boolean } | undefined, port: number | undefined): Promise<ResourceOwnership> => {
    if (!rec) return 'shared'
    if (rec.owned !== true) return 'shared'
    const pid = normalizePid(rec.pid)
    if (pid === null) return 'unverifiable'
    if (port === undefined || !deps.lookupPortOwner) return 'unverifiable'
    let owner: number | null
    try {
      owner = await deps.lookupPortOwner(port)
    } catch {
      return 'unverifiable'
    }
    if (owner === null) return 'unverifiable'
    if (owner === pid) return 'owned'
    warnings.push(`归属冲突：port ${port} owner=${owner} != state pid=${pid}，按 unverifiable 处理`)
    return 'unverifiable'
  }

  const ports = record.ports ?? {}
  return {
    dev: 'owned',
    bridge: await verify(record.bridge, ports.bridge),
    hsg: await verify(record.hsg, record.hsg?.port ?? ports.hsg),
    kernel: await verify(record.kernel, ports.kernel)
  }
}

/**
 * 活实例 census（失效安全）：四条件 AND 才判 `selfIsOnly`，否则 `multi`。
 * 枚举异常 → 视为候选集不完整（`candidateSetComplete=false`），绝不退化为单实例全杀。
 */
export async function census(deps: CensusDeps): Promise<CensusResult> {
  const warnings: string[] = []
  let records: InstanceRecord[] = []
  let candidateSetComplete = true

  try {
    const enumeration = await deps.enumerateCandidates()
    records = Array.isArray(enumeration?.records) ? enumeration.records : []
    candidateSetComplete = enumeration?.complete === true
  } catch (error) {
    candidateSetComplete = false
    warnings.push(`候选枚举失败，按候选集不完整处理：${error instanceof Error ? error.message : String(error)}`)
  }

  const candidates: Array<{ tag: string | null; shell: ShellProbeState }> = []
  const aliveTags: string[] = []
  let hasUnverifiable = false
  let selfRecord: InstanceRecord | null = null

  for (const record of records) {
    const tag = typeof record.tag === 'string' && record.tag.trim() !== '' ? record.tag : null
    const pid = normalizePid(record.pid)
    const status = typeof record.status === 'string' ? record.status.toLowerCase() : ''
    if (STOPPED_STATUSES.has(status) || pid === null) {
      continue
    }
    let shell: ShellProbeState
    try {
      const probe = await deps.probeShell(record)
      shell = probe?.state ?? 'unverifiable'
    } catch {
      shell = 'unverifiable'
    }
    candidates.push({ tag, shell })
    if (shell === 'alive') {
      aliveTags.push(tag ?? `<pid:${pid}>`)
      if (tag !== null && tag === deps.selfTag) selfRecord = record
    } else if (shell === 'unverifiable') {
      hasUnverifiable = true
    }
  }

  const aliveCount = candidates.filter((c) => c.shell === 'alive').length
  const selfInAlive = selfRecord !== null
  const selfIsOnly = aliveCount === 1 && !hasUnverifiable && selfInAlive && candidateSetComplete
  const scope: CensusScope = selfIsOnly ? 'single' : 'multi'

  // isolation / ownership 以本实例自身登记为准；self 未判 alive 时仍尽量用同 tag 记录交叉核对。
  const isolationRecord =
    selfRecord ?? records.find((r) => typeof r.tag === 'string' && r.tag === deps.selfTag) ?? null
  const isolation = resolveIsolation(isolationRecord, warnings)
  crossCheckIsolation(isolationRecord, deps, warnings)
  const ownership = await resolveOwnership(isolationRecord, deps, warnings)

  return {
    aliveCount,
    isolation,
    ownership,
    selfIsOnly,
    scope,
    hasUnverifiable,
    selfInAlive,
    candidateSetComplete,
    aliveTags,
    selfTag: deps.selfTag ?? null,
    candidates,
    warnings
  }
}

/**
 * 共享面是否可入 kill 集：仅「单实例 + shared」时成立（J2/J4）。
 * multi 或 SI(full) 下共享面一律不可杀。
 */
export function sharedSurfacesKillable(result: Pick<CensusResult, 'scope' | 'isolation'>): boolean {
  return result.scope === 'single' && result.isolation === 'shared'
}

// ---------------------------------------------------------------------------
// 壳身份校验（默认实现）——进程内可核实、跨平台无外部依赖，不可核实一律 fail-safe
// ---------------------------------------------------------------------------

/** 壳身份校验上下文（可注入，便于夹具复算；默认取本进程）。 */
export interface ShellIdentityContext {
  /** 本进程 pid（Electron 主进程）。 */
  selfPid: number
  /** 本进程父 pid（dev 模式 = electron-vite wrapper，即 state.dev.pid）。 */
  selfPpid?: number
  /** 本实例 tag（env 派生，决定「哪个候选是 self」）。 */
  selfTag: string
}

/**
 * 默认壳身份校验（f48 W4.1，C1 收尾）：判定「本 Electron 壳 PID/与实例 state 匹配」。
 *
 * 进程内可核实的信号（无需读外部 cmdline）：
 * - `record.tag === selfTag` —— 只有 self 候选可在本进程内核实；
 * - `record.dev.pid === selfPid` —— packaged / 直接记录 Electron pid；
 * - `record.dev.pid === selfPpid` —— dev 模式：electron-vite wrapper 是本 Electron 的父进程；
 * - `pid === selfPid / selfPpid` —— 记录直接写的是本进程或其父。
 *
 * **fail-safe**：非 self 候选、或 self 候选的 pid 与本进程/父进程均不匹配 → `false`，
 * 由 `probeShell` 映射为 `unverifiable` → census 判 `multi`（绝不为了 single 而放宽）。
 */
export function defaultVerifyShellIdentity(
  record: InstanceRecord,
  pid: number,
  ctx: ShellIdentityContext
): boolean {
  if (typeof record.tag !== 'string' || record.tag !== ctx.selfTag) return false
  const devPid = normalizePid(record.dev?.pid)
  const matchesSelf = (candidate: number): boolean =>
    candidate === ctx.selfPid || (typeof ctx.selfPpid === 'number' && candidate === ctx.selfPpid)
  // dev.pid 在场 = 权威 Electron 壳 pid（dev 模式 = electron-vite wrapper）。仅以它判定，
  // 避免把数值上等于本进程的 start_dev shell pid 误当 self。
  if (devPid !== null) return matchesSelf(devPid)
  // dev.pid 缺失（packaged / 直接记录 Electron pid）：以记录 shell pid 判定。
  return matchesSelf(pid)
}

// ---------------------------------------------------------------------------
// 默认依赖（生产接线由 C2 / 执行期补 lookupPortOwner）
// ---------------------------------------------------------------------------

export interface FileSystemCensusDepsOptions {
  selfTag: string
  instancesDir?: string
  runtimePortsPath?: string
  envIsolation?: string
  offset?: number
  /**
   * 壳进程身份校验；缺省用 `defaultVerifyShellIdentity`（self 进程/父进程匹配）。
   * 显式返回 false / 默认不可核实 → probeShell 映射为 unverifiable（fail-safe）。
   */
  verifyShellIdentity?: (record: InstanceRecord, pid: number) => boolean
  lookupPortOwner?: (port: number) => number | null
}

function defaultInstancesDir(): string {
  return path.resolve(process.cwd(), 'runtime', 'instances')
}

function readStateFile(dir: string): InstanceRecord | null {
  const file = path.join(dir, 'start_dev_state.json')
  try {
    return JSON.parse(fs.readFileSync(file, 'utf8')) as InstanceRecord
  } catch {
    return null
  }
}

/**
 * 基于文件系统的默认依赖。
 * - 候选枚举：`runtime/instances/<tag>/start_dev_state.json`；任一目录读取失败 → complete=false。
 * - 壳存活：`process.kill(pid, 0)`；身份校验缺省用 `defaultVerifyShellIdentity`（本进程/父进程匹配）；
 *   不可核实 → unverifiable（绝不把「PID 存在」当 alive）。
 * - 端口 owner / runtime_ports：由调用方注入（跨平台解析不在本单元内固化）。
 */
export function createDefaultCensusDeps(options: FileSystemCensusDepsOptions): CensusDeps {
  const instancesDir = options.instancesDir ?? defaultInstancesDir()
  const selfTag = options.selfTag
  // f48 W4.1：未注入身份校验时用默认实现（使 self∈alive 可在可核实时成立；不可核实仍 fail-safe）。
  const verifyShellIdentity =
    options.verifyShellIdentity ??
    ((record: InstanceRecord, pid: number): boolean =>
      defaultVerifyShellIdentity(record, pid, {
        selfPid: process.pid,
        selfPpid: process.ppid,
        selfTag
      }))
  return {
    selfTag: options.selfTag,
    envIsolation: options.envIsolation,
    offset: options.offset,
    enumerateCandidates: (): CandidateEnumeration => {
      let entries: fs.Dirent[]
      try {
        entries = fs.readdirSync(instancesDir, { withFileTypes: true })
      } catch {
        return { records: [], complete: false }
      }
      const records: InstanceRecord[] = []
      let complete = true
      for (const entry of entries) {
        if (!entry.isDirectory()) continue
        const record = readStateFile(path.join(instancesDir, entry.name))
        if (record === null) {
          complete = false
          continue
        }
        if (typeof record.tag !== 'string' || record.tag.trim() === '') record.tag = entry.name
        records.push(record)
      }
      return { records, complete }
    },
    probeShell: (record): ShellProbe => {
      const pid = normalizePid(record.pid)
      if (pid === null) return { state: 'unverifiable', detail: 'no pid' }
      try {
        process.kill(pid, 0)
      } catch (error) {
        const code = (error as NodeJS.ErrnoException).code
        if (code === 'ESRCH') return { state: 'dead', detail: 'ESRCH' }
        if (code === 'EPERM') {
          // 进程存在但无权限读取；身份无法核实 → fail-safe unverifiable。
          return { state: verifyShellIdentity(record, pid) ? 'alive' : 'unverifiable' }
        }
        return { state: 'unverifiable', detail: code ?? 'probe error' }
      }
      return verifyShellIdentity(record, pid)
        ? { state: 'alive' }
        : { state: 'unverifiable', detail: 'identity mismatch' }
    },
    lookupPortOwner: options.lookupPortOwner,
    readRuntimePorts: (record): RuntimePortsSnapshot | null => {
      const file = record.runtimePorts ?? options.runtimePortsPath
      if (!file) return null
      try {
        return JSON.parse(fs.readFileSync(file, 'utf8')) as RuntimePortsSnapshot
      } catch {
        return null
      }
    }
  }
}
