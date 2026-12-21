/**
 * madokaActivity —— f26 W4-M1c（C5）主进程侧启闭门控读取面。
 *
 * 定位
 * ----
 * 单一状态源 = 模块3 `madoka_state`（Python）持久化的 `madoka_state.json`。本模块**只读**
 * 该状态，不复制启闭语义、不自行造开关；主进程各 eureka 特有面入口在放行前调用本模块。
 *
 * 为什么读文件而不是 IPC / renderer store
 * ----
 * - renderer 的 `settings.madokaEnabled` 只在渲染进程（Redux persist）；主进程无法直接读取。
 * - 模块3 是唯一状态源；桥（`u0_http_bridge`）的 `GET/POST /api/madoka/state` 也读写它。
 *   主进程读同一文件即与桥/治理层保持一致（UI 切换经 F3-A IPC → 桥 → 状态文件）。
 *
 * 优先级与跨实例安全
 * ----
 * 1. **本进程内存覆盖**（`setMadokaEnabledOverride`）——F3-A IPC 在 UI 切换时设置，**per-instance**；
 * 2. `EUREKA_MADOKA_ENABLED` 显式覆盖（`0/false/off` = off，`1/true/on` = on）；
 * 3. **显式状态文件**：仅当 `EUREKA_MADOKA_STATE_PATH` 被显式设置（或测试注入 `readFile`）时读取；
 *    **默认不读工程级 `modules/模块3/.../madoka_state.json`**——该落点是全机共享文件，多实例下
 *    任一实例切换会污染其他实例（§4.15 跨实例安全）；共享桥的全局状态由桥侧自行判定。
 *
 * 诚实边界
 * ----
 * - 无任何显式来源 ⇒ 返回 `true`（向后兼容；不因状态缺失而把既有 eureka 实例打掉）。
 * - 本模块**不承担**桥侧治理端点门控；桥侧仍消费 Python `madoka_state`（共享桥，全局）。
 */

import fs from 'node:fs'
import path from 'node:path'

/** chat 态统一结构化拒绝码（与桥 / 模块0 的 `madoka_inactive` 同值）。 */
export const MADOKA_INACTIVE_CODE = 'madoka_inactive'

/** 单测注入面（生产默认真 fs / process.env / 工程根）。 */
export interface MadokaActivityDeps {
  env?: NodeJS.ProcessEnv
  readFile?: (file: string) => string
  projectRoot?: string
}

/** chat 态拒绝错误（带 capability 归属，供调用方与 WP7 清单对账）。 */
export class MadokaInactiveError extends Error {
  readonly code = MADOKA_INACTIVE_CODE
  readonly capability: string

  constructor(capability: string) {
    super(`madoka 未生效（chatbox）：${capability} 不可达；请先在 UI 拨到 eureka 再重试`)
    this.name = 'MadokaInactiveError'
    this.capability = capability
  }
}

/** 本进程 per-instance 覆盖（F3-A IPC 设置；null = 未设置）。 */
let _runtimeOverride: boolean | null = null

/** 设置 / 清除 per-instance 启闭覆盖（UI 切换即写；跨实例隔离，不落共享文件）。 */
export function setMadokaEnabledOverride(enabled: boolean | null): void {
  _runtimeOverride = typeof enabled === 'boolean' ? enabled : null
}

/** 读取当前 per-instance 覆盖（测试/诊断用）。 */
export function getMadokaEnabledOverride(): boolean | null {
  return _runtimeOverride
}

/** 状态文件落点：显式 env > 工程根推导（与模块3 `_DEFAULT_STATE_PATH` 同源）。 */
export function resolveMadokaStatePath(deps: MadokaActivityDeps = {}): string {
  const env = deps.env ?? process.env
  const explicit = env.EUREKA_MADOKA_STATE_PATH
  if (typeof explicit === 'string' && explicit.trim() !== '') return explicit.trim()
  const root = deps.projectRoot ?? env.EUREKA_PROJECT_ROOT ?? process.cwd()
  return path.join(root, 'modules', '模块3_控制面闸门', 'data', 'logs', 'madoka_state.json')
}

/**
 * 读取 madoka 是否生效（True = eureka；False = 纯 chatbox）。
 *
 * 优先级：per-instance 内存覆盖 > `EUREKA_MADOKA_ENABLED` > 显式 per-instance 状态文件 > 默认 true。
 * 未知形状 / 读取失败 ⇒ true（向后兼容）；默认不读工程级共享文件（跨实例安全）。
 */
export function readMadokaEnabled(deps: MadokaActivityDeps = {}): boolean {
  if (_runtimeOverride !== null) return _runtimeOverride

  const env = deps.env ?? process.env
  const override = env.EUREKA_MADOKA_ENABLED
  if (override === '0' || override === 'false' || override === 'off') return false
  if (override === '1' || override === 'true' || override === 'on') return true

  // 跨实例安全：默认不读工程级共享状态文件（会被他实例切换污染，§4.15）。
  // 仅显式指定 per-instance 状态文件 / 测试注入 readFile 时才读。
  const explicitPath =
    typeof env.EUREKA_MADOKA_STATE_PATH === 'string' && env.EUREKA_MADOKA_STATE_PATH.trim() !== ''
  if (!explicitPath && !deps.readFile) return true

  const readFile = deps.readFile ?? ((file: string) => fs.readFileSync(file, 'utf-8'))
  let raw = ''
  try {
    raw = readFile(resolveMadokaStatePath(deps))
  } catch {
    return true
  }
  try {
    const data = JSON.parse(raw) as { enabled?: unknown; state?: { enabled?: unknown } }
    const value = data?.enabled ?? data?.state?.enabled
    if (typeof value === 'boolean') return value
  } catch {
    /* 解析失败 ⇒ 向后兼容 */
  }
  return true
}

/** 语义别名（与模块0 `u0_madoka_gate.is_madoka_enabled` 同名习惯）。 */
export function isMadokaEnabled(deps: MadokaActivityDeps = {}): boolean {
  return readMadokaEnabled(deps)
}

/** eureka 特有面入口守卫：chat 态抛 `MadokaInactiveError`（带理由，不静默拒绝）。 */
export function assertMadokaEnabled(capability: string, deps: MadokaActivityDeps = {}): void {
  if (!readMadokaEnabled(deps)) throw new MadokaInactiveError(capability)
}

/** IPC 面结构化失败载荷（不抛错场景，如多开 spawn）。 */
export function madokaInactiveResult(capability: string): {
  success: false
  code: string
  error: string
} {
  return {
    success: false,
    code: MADOKA_INACTIVE_CODE,
    error: `madoka 未生效（chatbox）：${capability} 不可达；请先在 UI 拨到 eureka 再重试`
  }
}
