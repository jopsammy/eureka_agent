/**
 * ide-panel:file-copy 复制纯逻辑 + fs 执行（2026-12-05 模块8 IDE 文件复制粘贴）。
 *
 * 变更档：.trae/documents/20261205_模块8_IDE文件复制粘贴重命名.md §2.2/第三章。
 *
 * 组级契约（冻结，不得擅改）：
 * - 通道：字面量 'ide-panel:file-copy'（不改 packages/shared/IpcChannel.ts/.js）；
 * - 请求：{ sources: string[]（1..FILE_COPY_MAX_SOURCES）, destDir: string }；
 * - 响应：{ copied: Array<{ source, dest }> }（形状精确，渲染层依赖）；
 * - 门控：evaluateGate(destDir)；locked → GATE_LOCKED（零写入）；
 * - 目标范围：destDir 须在 watchedRoots ∪ trackedRoots 内（大小写/斜杠不敏感）；
 *   两者皆空（watcher 降级）→ warn 允许（不阻断本地复制）；
 * - 校验：destDir 绝对且为存在目录；source 绝对且存在；禁止目录复制进自身/后代；
 * - 重名：自动改名 `名称 - 副本` / `名称 - 副本 (2)`（文件保留扩展名）。
 *
 * 错误码：本文件自带 FileCopyError（不 import idePanelIpc，避免循环依赖），
 * code 字符串值与 idePanelIpc.IDE_PANEL_ERRORS 严格一致；handler 侧再映射为
 * IdePanelError（携带 [CODE] 前缀）。
 */
import type { Stats } from 'node:fs'
import { copyFile, cp, lstat, stat } from 'node:fs/promises'
import { basename, extname, isAbsolute } from 'node:path'

/** 单次复制源数量上限（组级契约：min 1 / max 100）。 */
export const FILE_COPY_MAX_SOURCES = 100

/**
 * fs.constants.COPYFILE_EXCL === 1。以字面量内联（而非 import node:fs 的 constants）
 * 的原因：main 测试全局 mock `node:fs` 未提供 constants，直接引用会在模块求值期
 * 崩图；值 1 为 Node 稳定常量，等价语义。
 */
const COPYFILE_EXCL = 1

/** 错误码（字符串值与 idePanelIpc.IDE_PANEL_ERRORS 逐字一致）。 */
export const FILE_COPY_ERRORS = {
  INVALID_PAYLOAD: 'IDE_PANEL_INVALID_PAYLOAD',
  NOT_FOUND: 'IDE_PANEL_NOT_FOUND',
  IO_ERROR: 'IDE_PANEL_IO_ERROR',
  GATE_LOCKED: 'IDE_PANEL_GATE_LOCKED'
} as const

/** 复制域显式错误（handler 侧 instanceof 判别后映射为 IdePanelError）。 */
export class FileCopyError extends Error {
  constructor(
    public readonly code: string,
    message: string
  ) {
    super(message)
    this.name = 'FileCopyError'
  }
}

/** 重名候选名：index=0 原名；1→`名称 - 副本`；2→`名称 - 副本 (2)`；文件保留扩展名。 */
export function buildConflictName(name: string, isDir: boolean, index: number): string {
  if (index <= 0) return name
  const suffix = index === 1 ? ' - 副本' : ` - 副本 (${index})`
  if (isDir) return `${name}${suffix}`
  const ext = extname(name)
  if (!ext) return `${name}${suffix}`
  const base = name.slice(0, name.length - ext.length)
  return `${base}${suffix}${ext}`
}

/** 统一分隔符拼接（destDir 去尾部分隔符 + '/' + 名称；契约要求 '/' 分隔）。 */
function joinDest(destDir: string, name: string): string {
  return `${destDir.replace(/[\\/]+$/, '')}/${name}`
}

/**
 * 路径归一（比较用）：反斜杠→'/' + 去尾斜杠 + 小写。
 * 保留盘符根形（`D:` → `D:/`），使 startsWith(`${root}/`) 前缀判定正确。
 */
function normalizeForCompare(path: string): string {
  let p = path.replace(/\\/g, '/')
  while (p.length > 1 && p.endsWith('/')) p = p.slice(0, -1)
  if (/^[a-zA-Z]:$/.test(p)) p = `${p}/`
  return p.toLowerCase()
}

/** target 是否等于 root 或位于 root 之下（归一化前缀判定，大小写/斜杠不敏感）。 */
function isUnderOrEqual(target: string, root: string): boolean {
  const t = normalizeForCompare(target)
  const r = normalizeForCompare(root)
  if (t === r) return true
  const prefix = r.endsWith('/') ? r : `${r}/`
  return t.startsWith(prefix)
}

function errnoCode(error: unknown): string | undefined {
  return (error as NodeJS.ErrnoException)?.code
}

/** 目标名占用探测（lstat——损坏软链也视为占用；ENOENT 即空闲）。 */
async function pathExists(path: string): Promise<boolean> {
  try {
    await lstat(path)
    return true
  } catch (error) {
    if (errnoCode(error) === 'ENOENT') return false
    throw error
  }
}

/** 从 index 0 起探测到第一个不存在的冲突名（有界探测，防无界循环）。 */
export async function resolveConflictFreeDest(
  destDir: string,
  sourceName: string,
  isDir: boolean,
  exists: (p: string) => Promise<boolean>
): Promise<string> {
  const MAX_PROBE = 10_000
  for (let index = 0; index < MAX_PROBE; index += 1) {
    const candidate = joinDest(destDir, buildConflictName(sourceName, isDir, index))
    if (!(await exists(candidate))) return candidate
  }
  throw new FileCopyError(
    FILE_COPY_ERRORS.IO_ERROR,
    `为 ${sourceName} 探测可用目标名超过上限（${MAX_PROBE}）`
  )
}

export interface CopyEntriesOptions {
  sources: string[]
  destDir: string
  watchedRoots: string[]
  trackedRoots: string[]
  evaluateGate: (path: string) => Promise<{ locked: boolean }>
  warn?: (message: string, meta?: unknown) => void
}

/**
 * 复制入口（handler 调用）。顺序：① 数量/类型 → ② destDir 绝对+目录 →
 * ③ 门控 → ④ 目标范围 → ⑤ 逐 source 校验/包含检查 → ⑥ 冲突名 → ⑦ 执行 cp/copyFile
 * → ⑧ 收集 {source,dest}。任一步失败以 FileCopyError 承载 code。
 */
export async function copyEntries(
  opts: CopyEntriesOptions
): Promise<Array<{ source: string; dest: string }>> {
  const { sources, destDir, watchedRoots, trackedRoots, evaluateGate, warn } = opts

  // ① sources 数量 + 元素类型
  if (!Array.isArray(sources) || sources.length < 1 || sources.length > FILE_COPY_MAX_SOURCES) {
    const actual = Array.isArray(sources) ? String(sources.length) : '非数组'
    throw new FileCopyError(
      FILE_COPY_ERRORS.INVALID_PAYLOAD,
      `sources 数量须在 1..${FILE_COPY_MAX_SOURCES}，收到 ${actual}`
    )
  }
  for (const source of sources) {
    if (typeof source !== 'string' || source.length === 0) {
      throw new FileCopyError(FILE_COPY_ERRORS.INVALID_PAYLOAD, 'sources 元素须为非空字符串')
    }
  }

  // ② destDir 绝对 + 存在且为目录
  if (typeof destDir !== 'string' || destDir.length === 0 || !isAbsolute(destDir)) {
    throw new FileCopyError(
      FILE_COPY_ERRORS.INVALID_PAYLOAD,
      `destDir 须为绝对路径: ${String(destDir)}`
    )
  }
  let destStat: Stats
  try {
    destStat = await stat(destDir)
  } catch (error) {
    if (errnoCode(error) === 'ENOENT') {
      throw new FileCopyError(FILE_COPY_ERRORS.NOT_FOUND, `destDir 不存在: ${destDir}`)
    }
    throw new FileCopyError(FILE_COPY_ERRORS.IO_ERROR, `destDir 访问失败: ${String(error)}`)
  }
  if (!destStat.isDirectory()) {
    throw new FileCopyError(FILE_COPY_ERRORS.NOT_FOUND, `destDir 不是目录: ${destDir}`)
  }

  // ③ 门控（locked → 零写入）
  let gate: { locked: boolean }
  try {
    gate = await evaluateGate(destDir)
  } catch (error) {
    throw new FileCopyError(FILE_COPY_ERRORS.IO_ERROR, `门控求值失败: ${String(error)}`)
  }
  if (gate.locked) {
    throw new FileCopyError(FILE_COPY_ERRORS.GATE_LOCKED, `目标目录已锁定，禁止复制: ${destDir}`)
  }

  // ④ 目标范围（watched ∪ tracked；皆空 → watcher 降级，warn 允许）
  const scopeRoots = [...watchedRoots, ...trackedRoots].filter(
    (root) => typeof root === 'string' && root.length > 0
  )
  if (scopeRoots.length === 0) {
    warn?.('ide-panel fileCopy: no watched/tracked roots, allowing local copy', { destDir })
  } else if (!scopeRoots.some((root) => isUnderOrEqual(destDir, root))) {
    throw new FileCopyError(
      FILE_COPY_ERRORS.INVALID_PAYLOAD,
      `destDir 不在已监听/受管根目录内: ${destDir}`
    )
  }

  // ⑤-⑧ 逐 source
  const copied: Array<{ source: string; dest: string }> = []
  for (const source of sources) {
    if (!isAbsolute(source)) {
      throw new FileCopyError(FILE_COPY_ERRORS.INVALID_PAYLOAD, `source 须为绝对路径: ${source}`)
    }
    let sourceStat: Stats
    try {
      sourceStat = await lstat(source)
    } catch (error) {
      if (errnoCode(error) === 'ENOENT') {
        throw new FileCopyError(FILE_COPY_ERRORS.NOT_FOUND, `source 不存在: ${source}`)
      }
      throw new FileCopyError(FILE_COPY_ERRORS.IO_ERROR, `source 访问失败: ${String(error)}`)
    }
    const isDir = sourceStat.isDirectory()

    // 禁止目录复制进自身/后代
    if (isDir && isUnderOrEqual(destDir, source)) {
      throw new FileCopyError(
        FILE_COPY_ERRORS.INVALID_PAYLOAD,
        `禁止把目录复制进自身或其后代: ${source} -> ${destDir}`
      )
    }

    const sourceName = basename(source)
    // 文件名守卫（2026-12-05 叶 M2 加固）：source 以 '.' / '..' 结尾或指向盘根时
    // basename 退化为 '' / '.' / '..'——此类名拼入 destDir 会越出目标目录或指向目标
    // 自身，必须在冲突探测/写盘前显式拒绝（属非法载荷，非 IO 错误）。
    if (sourceName === '' || sourceName === '.' || sourceName === '..') {
      throw new FileCopyError(
        FILE_COPY_ERRORS.INVALID_PAYLOAD,
        `source 缺少有效文件名（basename=${JSON.stringify(sourceName)}）: ${source}`
      )
    }
    const dest = await resolveConflictFreeDest(destDir, sourceName, isDir, pathExists)

    try {
      if (isDir) {
        await cp(source, dest, { recursive: true, force: false, errorOnExist: true })
      } else {
        await copyFile(source, dest, COPYFILE_EXCL)
      }
    } catch (error) {
      if (errnoCode(error) === 'ENOENT') {
        throw new FileCopyError(FILE_COPY_ERRORS.NOT_FOUND, `复制源在复制过程中消失: ${source}`)
      }
      throw new FileCopyError(FILE_COPY_ERRORS.IO_ERROR, `复制失败: ${String(error)}`)
    }
    copied.push({ source, dest })
  }

  return copied
}
