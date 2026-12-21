/**
 * 时间格式化（HUD / 回合元信息）。
 *
 * 恢复来源（R9 REC/R-C）：从冻结 `dist/index.js`（SHA-256 b95bc139…）逐函数反拆，
 * 行为与 bundle 逐字等值；仅补类型，不新增/不修正语义。
 *
 * 既有口径（20261025_模块12_动效工时与筛选文案.md §四残余）：`formatDuration(<1000ms) => null`。
 * 该口径与某测试期望冲突属已知事实，本文件**保持原口径**、不得"修正"。
 *
 * 纯函数：零 I/O、同输入同输出、不改输入。
 */

const pad2 = (value: number): string => String(value).padStart(2, '0')

const toTime = (value: unknown): number | null => {
  if (typeof value !== 'string' || value.trim() === '') return null
  const parsed = Date.parse(value)
  return Number.isFinite(parsed) ? parsed : null
}

/** ISO/日期字符串 → 本地 `HH:mm:ss`；无法解析 → null。 */
export const formatClock = (value: unknown): string | null => {
  const ms = toTime(value)
  if (ms === null) return null
  const date = new Date(ms)
  return `${pad2(date.getHours())}:${pad2(date.getMinutes())}:${pad2(date.getSeconds())}`
}

/**
 * 毫秒 → `mm:ss`（<1h）或 `h:mm:ss`；非数值/非有限/负数/**<1000ms** → null。
 * 注：`ms < 0` 与 `ms < 1e3` 两条判据在 dist 中同时存在，保留以逐字等价。
 */
export const formatDuration = (ms: unknown): string | null => {
  if (typeof ms !== 'number' || !Number.isFinite(ms) || ms < 0 || ms < 1e3) return null
  const totalSeconds = Math.floor(ms / 1e3)
  const hours = Math.floor(totalSeconds / 3600)
  const minutes = Math.floor((totalSeconds % 3600) / 60)
  const seconds = totalSeconds % 60
  return hours > 0 ? `${hours}:${pad2(minutes)}:${pad2(seconds)}` : `${pad2(minutes)}:${pad2(seconds)}`
}
