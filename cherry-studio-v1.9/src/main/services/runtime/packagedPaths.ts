/**
 * packagedPaths.ts — 打包态路径 / 环境变量解析（纯函数，无 Electron 依赖）
 *
 * 设计约束：
 * - 纯函数可单测；fs / path / 平台 / env 均可注入。
 * - 不修改 `process.env`（由 packagedBootstrap 的应用层负责写入）。
 * - runtime 根统一 `<resourcesPath>/runtime`（不再使用 `eureka-runtime`）。
 * - 打包态可写数据统一收口到 `<EUREKA_USER_DATA_DIR>/eureka`（不写安装目录）。
 */

import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

export type EnvLike = Record<string, string | undefined>
export type PathApi = typeof path

/** runtime 根目录名（与 electron-builder 布局一致）。 */
export const PACKAGED_RUNTIME_DIR_NAME = 'runtime'

/** 缓存目录环境变量。 */
export const CACHE_DIR_ENV = 'EUREKA_CACHE_DIR'

/** 安装器写入的纯文本缓存目录配置文件（位于可执行文件同级目录）。 */
export const CACHE_DIR_CONFIG_BASENAME = 'eureka-cache-dir.txt'

/** 安装器「使用默认缓存目录」占位值：等同于未配置（走 Electron 默认 userData）。 */
export const CACHE_DIR_DEFAULT_SENTINEL = '__DEFAULT__'

/** 打包态默认用户工程根目录名。 */
export const DEFAULT_PACKAGED_PROJECT_DIR = 'EurekaProjects'

function readTrimmed(env: EnvLike, key: string): string | undefined {
  const value = env[key]
  if (typeof value !== 'string') return undefined
  const trimmed = value.trim()
  return trimmed.length > 0 ? trimmed : undefined
}

/** `<resourcesPath>/runtime`。 */
export function resolvePackagedRuntimeRoot(resourcesPath: string, pathImpl: PathApi = path): string {
  return pathImpl.join(resourcesPath, PACKAGED_RUNTIME_DIR_NAME)
}

/** `<dirname(execPath)>/eureka-cache-dir.txt`。 */
export function resolveCacheDirConfigPath(execPath: string, pathImpl: PathApi = path): string {
  return pathImpl.join(pathImpl.dirname(execPath), CACHE_DIR_CONFIG_BASENAME)
}

export type CacheDirConfigContent = string | Uint8Array

export interface CacheDirConfigReadInput {
  execPath?: string
  pathImpl?: PathApi
  readFileSync?: (file: string) => CacheDirConfigContent
}

function decodeLatin1(bytes: Uint8Array): string {
  let out = ''
  for (const byte of bytes) out += String.fromCharCode(byte)
  return out
}

/**
 * 解码安装器写入的缓存目录配置文件（NSIS FileWrite 为 ANSI/CP_ACP）：
 * UTF-8 BOM / UTF-16LE BOM / UTF-16BE BOM → 对应解码；
 * 否则严格 UTF-8 优先；不可解码时用 GBK（不支持则回退 latin1）。
 */
export function decodeCacheDirConfigContent(content: CacheDirConfigContent): string {
  if (typeof content === 'string') return content
  if (content.length === 0) return ''
  if (content.length >= 3 && content[0] === 0xef && content[1] === 0xbb && content[2] === 0xbf) {
    return new TextDecoder('utf-8').decode(content.subarray(3))
  }
  if (content.length >= 2 && content[0] === 0xff && content[1] === 0xfe) {
    return new TextDecoder('utf-16le').decode(content.subarray(2))
  }
  if (content.length >= 2 && content[0] === 0xfe && content[1] === 0xff) {
    return new TextDecoder('utf-16be').decode(content.subarray(2))
  }
  try {
    return new TextDecoder('utf-8', { fatal: true }).decode(content)
  } catch {
    try {
      return new TextDecoder('gbk').decode(content)
    } catch {
      return decodeLatin1(content)
    }
  }
}

/**
 * 校验并规范化缓存目录路径（H6 安全契约）：
 * - 只接受绝对路径：盘符绝对 `X:\...` 或 UNC `\\server\share\...`；
 * - 拒绝空值 / `__DEFAULT__` / 相对路径 / 根目录（`X:\`、UNC 共享根）/ 含 NUL 的非法值；
 * - 返回去尾斜杠的规范路径；非法返回 undefined（规则 undefined → 回退默认 userData）。
 */
export function normalizeCacheDirPath(raw: string | undefined, pathImpl: PathApi = path): string | undefined {
  const trimmed = (raw ?? '').trim()
  if (!trimmed) return undefined
  if (trimmed.toUpperCase() === CACHE_DIR_DEFAULT_SENTINEL) return undefined
  if (trimmed.includes('\0')) return undefined
  const normalized = pathImpl.normalize(trimmed)
  if (!pathImpl.isAbsolute(normalized)) return undefined
  const stripped = normalized.replace(/[\\/]+$/, '')
  const rootStripped = pathImpl.parse(normalized).root.replace(/[\\/]+$/, '')
  if (!stripped || stripped === rootStripped) return undefined
  if (pathImpl.sep === '\\') {
    const isDriveAbsolute = /^[A-Za-z]:\\[^\\]/.test(normalized)
    const isUnc = /^\\\\[^\\]+\\[^\\]+\\[^\\]/.test(normalized)
    if (!isDriveAbsolute && !isUnc) return undefined
  } else if (!normalized.startsWith(pathImpl.sep)) {
    return undefined
  }
  return stripped
}

/**
 * 读取安装根目录的缓存目录配置文件；缺失 / 空白 / 不可读 / 非法值 → undefined。
 * 文件内容按编码探测解码后 trim；仅接受绝对非根路径（相对/根/`__DEFAULT__` → undefined）。
 */
export function readCacheDirFromConfigFile(input: CacheDirConfigReadInput = {}): string | undefined {
  const execPath = (input.execPath ?? '').trim()
  if (!execPath) return undefined
  const p = input.pathImpl ?? path
  const readFileSync = input.readFileSync ?? ((file: string) => fs.readFileSync(file) as Uint8Array)
  try {
    const raw = decodeCacheDirConfigContent(readFileSync(resolveCacheDirConfigPath(execPath, p)))
    const trimmed = raw.trim()
    if (!trimmed) return undefined
    // 安装器第二批：默认值占位 `__DEFAULT__` = 未配置（走 Electron 默认 userData）。
    return normalizeCacheDirPath(trimmed, p)
  } catch {
    return undefined
  }
}

export interface CacheDirResolveInput extends CacheDirConfigReadInput {
  env?: EnvLike
}

/**
 * 缓存目录解析：`EUREKA_CACHE_DIR`（env）> 安装根配置文件 > `undefined`（保持 Electron 默认 userData）。
 * 两个来源均做绝对路径 / 非根 / 非 `__DEFAULT__` 安全校验；非法值视为缺失并继续下一来源/回退默认。
 */
export function resolveCacheDir(input: CacheDirResolveInput = {}): string | undefined {
  const env = input.env ?? {}
  const p = input.pathImpl ?? path
  const fromEnv = normalizeCacheDirPath(readTrimmed(env, CACHE_DIR_ENV), p)
  if (fromEnv) return fromEnv
  return readCacheDirFromConfigFile(input)
}

export interface DefaultProjectRootInput {
  documentsPath?: string
  homedir?: string
  pathImpl?: PathApi
}

/**
 * 打包态默认用户工程根：
 * `<documentsPath>/EurekaProjects`；documentsPath 缺失时回退 `<homedir>/Documents/EurekaProjects`。
 *
 * 平台说明（调用方 `packagedBootstrap` 传 `app.getPath('documents')`）：
 * - Windows：documents 通常为 `C:\Users\<user>\Documents`（行为不变）；
 * - macOS：Electron 的 `documents` 解析为 `~/Documents`；若为空回退同为 `~/Documents`；
 * - Linux：`documents` 取决于 XDG user-dirs（`$XDG_CONFIG_HOME/user-dirs.dirs` 的 `XDG_DOCUMENTS_DIR`），
 *   未配置时多为 `~/Documents`；回退值与 Linux 桌面惯例一致，故保持现状不分支。
 */
export function resolveDefaultPackagedProjectRoot(input: DefaultProjectRootInput = {}): string {
  const p = input.pathImpl ?? path
  const docs = (input.documentsPath ?? '').trim()
  const base = docs || p.join((input.homedir || '').trim() || os.homedir(), 'Documents')
  return p.normalize(p.join(base, DEFAULT_PACKAGED_PROJECT_DIR))
}

export interface BootstrapProjectRootInput extends DefaultProjectRootInput {
  env?: EnvLike
  isPackaged: boolean
}

/**
 * 启动期工程根：显式 `EUREKA_PROJECT_ROOT` 优先；
 * 打包态未设 → `Documents/EurekaProjects`；dev 未设 → `undefined`（保持现有仓库根语义）。
 */
export function resolveBootstrapProjectRoot(input: BootstrapProjectRootInput): string | undefined {
  const fromEnv = readTrimmed(input.env ?? {}, 'EUREKA_PROJECT_ROOT')
  if (fromEnv) return fromEnv
  if (input.isPackaged) return resolveDefaultPackagedProjectRoot(input)
  return undefined
}

/** 值本身是目录（而非文件）的 env 键集合（mkdir 时直接创建），其余键创建其 dirname。 */
export const RUNTIME_DIR_ENV_KEYS: readonly string[] = [
  'EUREKA_BRIDGE_LOG_DIR',
  'EUREKA_BRIDGE_ANCHORS_DIR',
  'EUREKA_ANCHORS_STATE_DIR',
  'EUREKA_B7_ANCHORS',
  'EUREKA_CUI_DATA_DIR',
  'EUREKA_HSG_DATA_DIR',
  'EUREKA_LOCAL_MODEL_LOG_DIR',
  'EUREKA_RUNTIME_EVENT_DIR',
  'EUREKA_INDEX_DIR',
  'EUREKA_ANCHOR_INDEX_DIR',
  'EUREKA_MCP_ARTIFACTS_DIR',
  'EUREKA_B7_DIR',
  'EUREKA_B7_LOG_DIR',
  'EUREKA_KERNEL_BIRTH_DIR'
]

export interface PackagedRuntimeEnvOptions {
  projectRoot?: string
  userDataDir?: string
  /** 显式锚点状态目录（优先于 projectRoot 默认 `<projectRoot>/.eureka/.anchors/state`）。 */
  anchorsStateDir?: string
}

/**
 * 打包态运行期可写数据 env 映射（大多位于 `dataBase = <EUREKA_USER_DATA_DIR>/eureka` 下）。
 * 键集合 = 统一契约键 + 已存在的 guard/aux/AEP 路径键（扫描主进程 / Python 读点补齐）。
 * 锚点状态目录跟随当前工程仓 `<EUREKA_PROJECT_ROOT>/.eureka/.anchors/state`；
 * agents.db 位于 `<EUREKA_USER_DATA_DIR>/Data/agents.db`。
 */
export function buildPackagedRuntimeEnvMap(
  dataBase: string,
  pathImpl: PathApi = path,
  options: PackagedRuntimeEnvOptions = {}
): Record<string, string> {
  const j = (...parts: string[]): string => pathImpl.join(dataBase, ...parts)
  const projectRoot = (options.projectRoot ?? '').trim()
  const explicitAnchorsStateDir = (options.anchorsStateDir ?? '').trim()
  const anchorsStateDir = explicitAnchorsStateDir
    ? explicitAnchorsStateDir
    : projectRoot
      ? pathImpl.join(projectRoot, '.eureka', '.anchors', 'state')
      : j('anchors', 'state')
  const userDataDir = (options.userDataDir ?? '').trim() || pathImpl.dirname(dataBase)
  const agentsDbPath = pathImpl.join(userDataDir, 'Data', 'agents.db')
  const ledgerPath = j('ledger', 'events.jsonl')
  const f34ActionPath = j('f34', 'f34e_main_action.json')
  const env: Record<string, string> = {
    // ---- 统一契约键 ----
    EUREKA_BRIDGE_SIDECAR_PATH: j('bridge', 'bridge_instance.json'),
    EUREKA_BRIDGE_LOG_DIR: j('bridge', 'logs'),
    EUREKA_BRIDGE_STDERR_PATH: j('bridge', 'logs', 'bridge_stderr.log'),
    EUREKA_BRIDGE_ANCHORS_DIR: anchorsStateDir,
    EUREKA_ANCHORS_STATE_DIR: anchorsStateDir,
    EUREKA_KERNEL_LEASE_PATH: j('kernel', 'kernel_instance.json'),
    EUREKA_TRUTH_DB: j('kernel', 'truth_eureka.db'),
    EUREKA_TERMINAL_TXN_DB: j('kernel', 'terminal_txn.db'),
    EUREKA_KERNEL_LOCK_PATH: j('kernel', 'kernel.lock'),
    EUREKA_LEDGER_PATH: ledgerPath,
    EUREKA_SUBMISSION_LEDGER_PATH: j('ledger', 'submission_events.jsonl'),
    EUREKA_CAPABILITY_LEDGER_PATH: j('ledger', 'capability_ledger.jsonl'),
    EUREKA_PROMPT_SEGMENT_PATH: j('prompt_segments', 'active.md'),
    EUREKA_MADOKA_STATE_PATH: j('madoka', 'madoka_state.json'),
    EUREKA_MODE_TOKEN_PATH: j('mode', 'bridge_mode_token'),
    EUREKA_MODE_AUDIT_PATH: j('mode', 'mode_switch.jsonl'),
    EUREKA_MODE_STATE_PATH: j('mode', 'bridge_mode.json'),
    EUREKA_CUI_DATA_DIR: j('cui'),
    EUREKA_LOCAL_MODEL_LOG_DIR: j('model', 'logs'),
    EUREKA_RUNTIME_EVENT_DIR: j('events'),
    EUREKA_INDEX_DIR: j('search-index'),
    EUREKA_ANCHOR_INDEX_DIR: j('anchor-index'),
    EUREKA_MCP_ARTIFACTS_DIR: j('mcp_artifacts'),
    EUREKA_DEGRADED_TOOL_AUDIT_PATH: j('audit', 'degraded_tools.jsonl'),
    EUREKA_RUNTIME_PORTS_FILE: j('runtime_ports.json'),
    EUREKA_F34_ACTION_PATH: f34ActionPath,
    EUREKA_F34_MAIN_ACTION_SIDECAR_PATH: f34ActionPath,
    EUREKA_AGENTS_DB: agentsDbPath,
    EUREKA_F34_AGENTS_DB: agentsDbPath,
    EUREKA_HSG_DATA_DIR: j('hsg'),
    EUREKA_B7_DIR: j('b7'),
    EUREKA_B7_LOG_DIR: j('b7', 'logs'),
    EUREKA_B7_LEDGER: ledgerPath,
    EUREKA_B7_ANCHORS: anchorsStateDir,

    // ---- 核 guard / 运行时日志（Python guardian_config 读点）----
    EUREKA_KERNEL_STANDALONE_GUARD_PATH: j('kernel', 'kernel_standalone_guard.json'),
    EUREKA_KERNEL_LAUNCH_LOCK_PATH: j('kernel', 'kernel_launch.lock'),
    EUREKA_KERNEL_RESET_FLAG_PATH: j('kernel', 'kernel_guard_reset.flag'),
    EUREKA_KERNEL_EVENTS_PATH: j('kernel', 'kernel_guardian_events.log'),
    EUREKA_KERNEL_BIRTH_DIR: j('kernel', 'birth'),
    EUREKA_KERNEL_STDOUT_PATH: j('kernel', 'kernel_stdout.log'),
    EUREKA_KERNEL_STDERR_PATH: j('kernel', 'kernel_stderr.log'),
    EUREKA_KERNEL_GUARD_STDOUT_PATH: j('kernel', 'kernel_guardian_stdout.log'),
    EUREKA_KERNEL_GUARD_STDERR_PATH: j('kernel', 'kernel_guardian_stderr.log'),

    // ---- 桥 guard / 日志 ----
    EUREKA_BRIDGE_STANDALONE_GUARD_PATH: j('bridge', 'bridge_standalone_guard.json'),
    EUREKA_BRIDGE_STANDALONE_EVENTS: j('bridge', 'bridge_standalone_events.log'),
    EUREKA_BRIDGE_STANDALONE_STDOUT: j('bridge', 'bridge_standalone_stdout.log'),
    EUREKA_BRIDGE_STANDALONE_STDERR: j('bridge', 'bridge_standalone_stderr.log'),
    EUREKA_BRIDGE_GUARDIAN_EVENTS: j('bridge', 'bridge_guardian_events.log'),

    // ---- madoka 审计 / AEP settings ----
    EUREKA_MADOKA_AUDIT_PATH: j('madoka', 'madoka_state_events.jsonl'),
    EUREKA_AEP_SETTINGS_PATH: j('aep', 'settings.json'),

    // ---- F34 guard / 审计 ----
    EUREKA_F34_GUARD_PIDFILE_PATH: j('f34', 'eureka_guard.pid'),
    EUREKA_F34_GUARD_HEARTBEAT_PATH: j('f34', 'heartbeat.json'),
    EUREKA_F34_GUARD_EVENTS_PATH: j('f34', 'events.jsonl'),
    EUREKA_F34_GUARD_LOG_PATH: j('f34', 'eureka_guard.log'),
    EUREKA_F34_GUARD_SHARED_LOCK_PATH: j('f34', 'f34_shared.lock'),
    EUREKA_TIME_WALL_GRANT_PATH: j('f34', 'time_wall_grants.json'),
    EUREKA_BASH_KILL_AUDIT_PATH: j('bash_kills.jsonl'),

    // ---- HSG 守护 ----
    EUREKA_HSG_GUARD_PATH: j('hsg', 'hsg_standalone_guard.json'),
    EUREKA_HSG_GUARD_LOCK_PATH: j('hsg', 'hsg_standalone.lock'),
    EUREKA_HSG_GUARD_LAUNCH_LOCK_PATH: j('hsg', 'hsg_launch.lock'),
    EUREKA_HSG_GUARD_EVENTS_PATH: j('hsg', 'hsg_guardian_events.log'),
    EUREKA_HSG_WARD_STDOUT_PATH: j('hsg', 'hsg_ward_stdout.log'),
    EUREKA_HSG_WARD_STDERR_PATH: j('hsg', 'hsg_ward_stderr.log'),
    EUREKA_HSG_GUARD_STDOUT_PATH: j('hsg', 'hsg_guardian_stdout.log'),
    EUREKA_HSG_GUARD_STDERR_PATH: j('hsg', 'hsg_guardian_stderr.log'),

    // ---- CUI 守护 ----
    EUREKA_CUI_GUARD_PATH: j('cui', 'cui_standalone_guard.json'),
    EUREKA_CUI_GUARD_LOCK_PATH: j('cui', 'cui_standalone.lock'),
    EUREKA_CUI_GUARD_LAUNCH_LOCK_PATH: j('cui', 'cui_launch.lock'),
    EUREKA_CUI_GUARD_EVENTS_PATH: j('cui', 'cui_guardian_events.log'),
    EUREKA_CUI_WARD_STDOUT_PATH: j('cui', 'cui_ward_stdout.log'),
    EUREKA_CUI_WARD_STDERR_PATH: j('cui', 'cui_ward_stderr.log'),
    EUREKA_CUI_GUARD_STDOUT_PATH: j('cui', 'cui_guardian_stdout.log'),
    EUREKA_CUI_GUARD_STDERR_PATH: j('cui', 'cui_guardian_stderr.log')
  }
  return env
}

/** 需要创建的全部目录（dataBase + 每个目录型 env 值 + 每个文件型 env 值的 dirname），去重。 */
export function collectRuntimeDataDirs(
  dataBase: string,
  pathImpl: PathApi = path,
  options: PackagedRuntimeEnvOptions = {}
): string[] {
  const p = pathImpl
  const map = buildPackagedRuntimeEnvMap(dataBase, p, options)
  const dirs = new Set<string>([p.normalize(dataBase)])
  for (const [key, value] of Object.entries(map)) {
    if (RUNTIME_DIR_ENV_KEYS.includes(key)) dirs.add(p.normalize(value))
    else dirs.add(p.normalize(p.dirname(value)))
  }
  return [...dirs]
}
