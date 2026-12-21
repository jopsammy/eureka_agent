/**
 * E19 工作区内全局搜索（S4.5 T14 · Batch 2，设计书 v2 E19——R5 阅读器完整性）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C2人机协同交互面落地.md §2.2/§3.3。
 *
 * 引擎：spawn ripgrep（VSCode 同款，二进制随宿主分发——@cherrystudio/ripgrep
 * vendor 实体在盘，R-05 已解除；解析先例 bundledBinaries.resolveBundledRipgrepPath）。
 * --json NDJSON 输出（match 事件带 path.text/line_number/lines.text——无盘符
 * 冒号歧义）。全局截断：命中达 maxHits 即 kill + truncated=true（E19 验收③）。
 *
 * 降级（E19 翻车点）：rg 不可得/启动失败 → Node 递归遍历实现（SearchHit 形态
 * 不变——契约上无 engine 字段，engine 返回值供主进程 log/性能警示接线，不静默慢）。
 *
 * F21 M3-A（2026-10-08，变更档 .trae/documents/20261008_模块8_搜索性能取消与预算.md）：
 * 人类实机反馈（dev-300）「搜一点打几个字母瞬间卡」——测量（test_reports/f21/r10/
 * m3_a_search/measurement_rg.json）证实真实 root 树 317,996 文件、稀疏命中单笔内容
 * 全扫 76.7s~120s+。本批：① per-root in-flight 取消（同 root 新搜索 kill 旧搜索
 * 全部子进程；统一 token，不换 IPC 契约）；② 两通路（filename/content）并发启动，
 * 合并面保「filename 置首 + (path,line) 去重 + 总量 maxHits 封顶」；③ 预算——整体
 * 超时 5s（kill + truncated）、filename 枚举行数上限、Node 降级遍历文件数上限。
 *
 * F21 R11 G-C1（2026-10-10，变更档 .trae/documents/20261010_模块8_R11搜索限线程与防抖加固.md，
 * 调研依据 test_reports/f21/r11/r11_perf_report.md 案1）：M3-A 封的是时长不是 CPU
 * 足迹——5s 预算内 rg 满核跑（基线实例整机饥饿 =「一输入整个 IDE 卡」主诉根源）。
 * 本批：① P1 两处 spawn argv 补 --threads=2 + 内容通路 --max-filesize=2M；
 * ② P2 内容通路最小 2 字符门槛（单字符仅 filename 通路，主进程承载、IPC 契约
 * 零改动）；③ 配套渲染层防抖自适应 + memo（IdeSearchBar.tsx，同变更档）。
 */
import type { ChildProcess } from 'node:child_process'
import { spawn } from 'node:child_process'
import { readdir, stat } from 'node:fs/promises'

import type { IdePanelSearchHit } from '@ide-panel/governance'
import { loggerService } from '@logger'

import {
  decodeTextBuffer,
  detectTextEncoding,
  readTextFileDecoded,
  readTextSample,
  type TextEncodingInfo
} from './textEncoding'
import { TREE_IGNORED_DIRS } from './treeList'

const logger = loggerService.withContext('IdePanelSearch')

export const SEARCH_MAX_HITS_DEFAULT = 1000

/** F21 M3-A：filename 枚举行数预算（防病态全树枚举；超限 kill + truncated）。 */
export const SEARCH_FILENAME_MAX_LINES_DEFAULT = 500_000

/** F21 M3-A：整体超时兜底（覆盖 filename/content/降级遍历；到点 kill + truncated）。 */
export const SEARCH_OVERALL_TIMEOUT_MS_DEFAULT = 5_000

/** F21 M3-A：Node 降级遍历访问文件数预算（每趟独立计）。 */
export const SEARCH_NODE_WALK_MAX_FILES_DEFAULT = 20_000

/**
 * F21 R11 G-C1（2026-10-10，变更档 .trae/documents/20261010_模块8_R11搜索限线程与防抖加固.md）
 * P1——rg 线程上限 = 2。标定理由：单实例搜索是前台交互路径（人正在打字），rg 缺省
 * 占满全部逻辑核——m3_c 实测（live_search.json）双 rg 进程 0.83s→5.2s 满速窗口把
 * 基线实例整机饿死（「一输入整个 IDE 卡」直接根源）；31.8 万文件树上限 2 线程把
 * 夺核从「满核」压到常数——搜索变慢有 5s 预算兜底，夺核饥饿无兜底。
 */
export const SEARCH_RG_THREADS = 2

/**
 * F21 R11 G-C1 P1——内容通路单文件大小上限（2M，对齐 Node 降级档 NODE_WALK_MAX_BYTES
 * 与 O-2/E2.4-② 同款 2MB 纪律）。仅内容通路（读文件内容才有大小成本）；filename
 * 枚举（--files）不读内容，不受此限（勿伤文件名枚举语义）。
 */
export const SEARCH_RG_MAX_FILESIZE = '2M'

/**
 * F21 R11 G-C1 P2——内容通路最小字符门槛。单字符是打字中途的高频形态，而稀疏
 * pattern 的全树内容扫描为最坏成本形态（measurement_rg.json：稀疏命中单笔全扫
 * 76.7s~120s+，5s 预算内全程满载）；单字符仅走 filename 通路（枚举便宜 +
 * 「找文件」意图仍可应答）。门槛承载于主进程 searchWorkspace——IPC 契约零改动。
 */
export const SEARCH_CONTENT_MIN_CHARS = 2

/** 降级档文件读取上限（与 O-2 / E2.4-② 同款 2MB 纪律）。 */
const NODE_WALK_MAX_BYTES = 2 * 1024 * 1024

export interface WorkspaceSearchResult {
  hits: IdePanelSearchHit[]
  truncated: boolean
  /** rg=真引擎 / node=降级遍历（性能警示横幅的接线面——渲染层 Batch 3）。 */
  engine: 'rg' | 'node'
  /** F21 M3-A：本搜索被同 root 更新的搜索取代（结果弃置；模块内部字段，不进 IPC 契约）。 */
  superseded?: boolean
}

/** F21 M3-A：搜索预算注入面（缺省 = 生产默认常量；测试注入小值触发预算路径）。 */
export interface SearchLimits {
  filenameMaxLines?: number
  overallTimeoutMs?: number
  nodeWalkMaxFiles?: number
}

export interface SearchDeps {
  /** 测试注入假路径触发降级；缺省 lazy 解析 bundled ripgrep。 */
  rgPath?: string
  /** F21 M3-A：预算注入（缺省用生产默认常量）。 */
  limits?: SearchLimits
}

interface ResolvedLimits {
  filenameMaxLines: number
  overallTimeoutMs: number
  nodeWalkMaxFiles: number
}

/** 单次搜索运行上下文（per-root 取消 token + 子进程统一登记 + 整体 deadline）。 */
interface SearchRun {
  normalizedRoot: string
  /** 被同 root 更新的搜索取代（supersede：kill 子进程 + 结果弃置）。 */
  aborted: boolean
  /** 整体超时到点（kill 子进程 + 结果 truncated 标注）。 */
  timedOut: boolean
  /** filename 通路已吃满 maxHits 预算 → 内容通路无意义，提前取消。 */
  contentCancelled: boolean
  children: Set<ChildProcess>
  timer: ReturnType<typeof setTimeout> | null
}

/** 单趟（filename / content）结果形态。 */
interface PassResult {
  hits: IdePanelSearchHit[]
  truncated: boolean
  aborted: boolean
  /** 仅内容 rg 通路：spawn 失败（走降级判定，同 E19 语义）。 */
  failed?: boolean
}

/** F21 M3-A：per-root 在飞搜索登记（同 root 新搜索取代旧搜索）。 */
const activeSearchByRoot = new Map<string, SearchRun>()

function normalizeRootKey(root: string): string {
  return root.replaceAll('\\', '/').replace(/\/+$/, '').toLowerCase()
}

function killRunChildren(run: SearchRun): void {
  for (const child of run.children) {
    try {
      child.kill()
    } catch {
      /* 已退出——忽略 */
    }
  }
}

function toPosix(p: string): string {
  return p.replaceAll('\\', '/')
}

async function resolveRgPath(): Promise<string> {
  // lazy import：避免 idepanel 模块图静态拉入 @main/utils（测试隔离纪律）
  const { resolveBundledRipgrepPath } = await import('@main/utils/bundledBinaries')
  return resolveBundledRipgrepPath()
}

async function rgPathExists(rgPath: string): Promise<boolean> {
  try {
    await stat(rgPath)
    return true
  } catch {
    return false
  }
}

// ---- F21 R6：文件名优先匹配通路 -----------------------------------------------------
// 人类活测缺陷（2026-10-06）：搜文件名（如 README.md）只有内容单通路可应答——目标
// 文件自身命中（需内容自引用）排在海量引用型命中之后被 maxHits 截断丢弃；不自引用
// 则完全不出现。修复 = 文件名命中 {path, line:1, text:''} 置首 + (path,line) 去重。
// text='' 为契约内形态（types.schema.json SearchHit 的 text 无 minLength 约束——UI
// 以 text==='' 判「文件名匹配」chip）。F21 M3-A 起 filename/content 并发，合并面
// 保序去重（见 searchWorkspace）。

/** 文件名命中固定行号（1 起始——点击跳转走 reveal 同链路）。 */
const FILENAME_HIT_LINE = 1

/** (path,line) 去重键（文件名命中与内容命中合并判据）。 */
const hitKey = (path: string, line: number): string => `${path}:${line}`

/** pattern → basename 匹配器；JS RegExp 不支持的 rg 语法返回 null（本通路优雅
 * 跳过，不失败整个搜索——内容通路照常）。大小写不敏感：「找文件」意图 + Windows
 * 文件系统本身大小写不敏感。 */
function filenameMatcher(pattern: string): RegExp | null {
  try {
    return new RegExp(pattern, 'i')
  } catch {
    return null
  }
}

/** rg --files 流式枚举 + basename 匹配（同 ignore 规则与 glob 过滤；达 limit 或
 * 行数预算即 kill——与内容通路同截断纪律）。枚举失败 → 空结果（本通路降级不阻塞
 * 内容搜索）。F21 M3-A：接入 run token（取消/超时统一 kill）。 */
function filenameHitsWithRipgrep(
  run: SearchRun,
  rgPath: string,
  root: string,
  matcher: RegExp,
  glob: string | undefined,
  limit: number,
  maxLines: number
): Promise<PassResult> {
  return new Promise((resolve) => {
    const args = [
      // F21 R11 G-C1 P1：限线程（SEARCH_RG_THREADS 标定——rg 缺省满核夺核）。
      // --sort=path：确定性枚举序（rg 单线程执行）——根层文件先出，R6「搜文件名
      // 须命中目标文件本身」契约不受并行 walk 完成序影响（bisect 实证：--threads=2
      // 并行序下真实仓 318K 树 root README.md 可跌出前 200 filename 命中窗）。
      `--threads=${SEARCH_RG_THREADS}`,
      '--sort=path',
      ...[...TREE_IGNORED_DIRS].flatMap((d) => ['--glob', `!**/${d}/**`]),
      ...(glob ? ['--glob', glob] : []),
      '--files',
      root
    ]
    const child = spawn(rgPath, args, { windowsHide: true })
    run.children.add(child)
    const hits: IdePanelSearchHit[] = []
    let truncated = false
    let aborted = false
    let lines = 0
    let buffer = ''
    let settled = false
    const settle = (): void => {
      if (settled) return
      settled = true
      resolve({ hits, truncated, aborted })
    }
    child.stdout.on('data', (chunk: Buffer) => {
      if (settled || truncated) return
      buffer += chunk.toString('utf-8')
      let sep = buffer.indexOf('\n')
      while (sep !== -1) {
        const line = buffer.slice(0, sep).replace(/\r$/, '')
        buffer = buffer.slice(sep + 1)
        lines += 1
        if (lines > maxLines) {
          // F21 M3-A：行数预算——病态全树枚举不无界
          truncated = true
          child.kill()
          settle()
          return
        }
        const path = toPosix(line)
        const name = path.split('/').pop() ?? path
        if (path && matcher.test(name)) {
          hits.push({ path, line: FILENAME_HIT_LINE, text: '' })
          if (hits.length >= limit) {
            truncated = true
            child.kill()
            settle()
            return
          }
        }
        sep = buffer.indexOf('\n')
      }
    })
    child.on('error', () => settle())
    child.on('close', () => {
      run.children.delete(child)
      if (run.aborted) aborted = true
      if (run.timedOut) truncated = true
      settle()
    })
    if (run.aborted) child.kill()
  })
}

/** node 遍历降级档的文件名通路（复用 walkFiles——同深度与 ignore 纪律）。
 * F21 M3-A：文件数预算 + 取消/超时检查。 */
async function filenameHitsWithNodeWalk(
  run: SearchRun,
  root: string,
  matcher: RegExp,
  glob: string | undefined,
  limit: number,
  maxFiles: number
): Promise<PassResult> {
  const nameFilter = glob ? globToRegExp(glob.replace(/\*\*\//g, '')) : null
  const hits: IdePanelSearchHit[] = []
  let truncated = false
  let visited = 0
  for await (const file of walkFiles(root, 8)) {
    if (run.aborted) return { hits: [], truncated: false, aborted: true }
    visited += 1
    if (visited > maxFiles || run.timedOut) {
      truncated = true
      break
    }
    const name = file.split('/').pop() ?? file
    if (matcher.test(name) && (!nameFilter || nameFilter.test(name))) {
      hits.push({ path: toPosix(file), line: FILENAME_HIT_LINE, text: '' })
      if (hits.length >= limit) {
        truncated = true
        break
      }
    }
  }
  return { hits, truncated, aborted: false }
}

interface RgJsonLine {
  type?: string
  data?: {
    path?: { text?: string; bytes?: string }
    line_number?: number
    lines?: { text?: string; bytes?: string }
  }
}

/**
 * rg match 中间形态（2026-12-05，变更档 20261205_模块0_IDE面板文件编码鲁棒性.md）：
 * 非 UTF-8 命中行 rg 只给 `lines.bytes`（base64 原始字节）→ bytes 命中需按该文件
 * 编码异步解码，故先收集原始命中、close 后统一解码。
 */
type RawRgHit =
  | { kind: 'text'; path: string; line: number; text: string }
  | { kind: 'bytes'; path: string; line: number; bytesB64: string }

function stripTrailingNewline(text: string): string {
  return text.replace(/\r?\n$/, '')
}

/** rg --json match 事件 → 中间命中（sync；bytes 命中留待 close 后解析）。 */
function rgLineToRawHit(line: string): RawRgHit | null {
  let parsed: RgJsonLine
  try {
    parsed = JSON.parse(line) as RgJsonLine
  } catch {
    return null
  }
  if (parsed.type !== 'match') return null
  const d = parsed.data
  // path 优先 text；无 text 时 bytes 按 utf-8 解（path 自身非 UTF-8 的罕见形态）
  const pathText = d?.path?.text ?? (d?.path?.bytes ? Buffer.from(d.path.bytes, 'base64').toString('utf-8') : undefined)
  const lineNo = d?.line_number
  if (!pathText || typeof lineNo !== 'number') return null
  const path = toPosix(pathText)
  if (d?.lines?.text !== undefined) {
    return { kind: 'text', path, line: lineNo, text: stripTrailingNewline(d.lines.text) }
  }
  if (d?.lines?.bytes) {
    return { kind: 'bytes', path, line: lineNo, bytesB64: d.lines.bytes }
  }
  return { kind: 'text', path, line: lineNo, text: '' }
}

/** 每文件编码信息缓存（每次 search 独立 Map；有界：命中数 ≤ maxHits，采样每次 ≤64KB）。 */
type EncodingCache = Map<string, TextEncodingInfo>

async function encodingForPath(path: string, cache: EncodingCache): Promise<TextEncodingInfo> {
  const cached = cache.get(path)
  if (cached) return cached
  const sample = await readTextSample(path)
  // rg 已将命中行判定为非 UTF-8（lines.bytes）；采样失败默认 GB18030 兜底
  const info = sample ? detectTextEncoding(sample) : { encoding: 'GB18030', bom: null }
  cache.set(path, info)
  return info
}

/** 中间命中 → SearchHit（bytes 命中按文件编码解码）。 */
async function resolveRawHits(raws: RawRgHit[], cache: EncodingCache): Promise<IdePanelSearchHit[]> {
  const hits: IdePanelSearchHit[] = []
  for (const raw of raws) {
    if (raw.kind === 'text') {
      hits.push({ path: raw.path, line: raw.line, text: raw.text })
      continue
    }
    const info = await encodingForPath(raw.path, cache)
    const body = Buffer.from(raw.bytesB64, 'base64')
    const { text } = decodeTextBuffer(body, info)
    hits.push({ path: raw.path, line: raw.line, text: stripTrailingNewline(text) })
  }
  return hits
}

/** 内容通路（rg）。F21 M3-A：接入 run token；(path,line) 去重在合并面统一执行。 */
function searchWithRipgrep(
  run: SearchRun,
  rgPath: string,
  root: string,
  pattern: string,
  glob: string | undefined,
  maxHits: number
): Promise<PassResult> {
  return new Promise((resolve) => {
    const args = [
      '--json',
      '--no-messages',
      // F21 R11 G-C1 P1：限线程 + 单文件大小上限（均内容通路成本面；max-filesize
      // 不进 filename 枚举通路——枚举不读内容）
      `--threads=${SEARCH_RG_THREADS}`,
      `--max-filesize=${SEARCH_RG_MAX_FILESIZE}`,
      // ignore 规则与树枚举一致（E1.4-②：node_modules/构建产物——rg 不读
      // .gitignore（tmp/无版本库目录无该文件），须显式负向 glob 注入）
      ...[...TREE_IGNORED_DIRS].flatMap((d) => ['--glob', `!**/${d}/**`]),
      ...(glob ? ['--glob', glob] : []),
      '-e',
      pattern,
      root
    ]
    const child = spawn(rgPath, args, { windowsHide: true })
    run.children.add(child)
    const rawHits: RawRgHit[] = []
    const encodingCache: EncodingCache = new Map()
    let truncated = false
    let aborted = false
    let buffer = ''
    let settled = false

    // 2026-12-05：bytes 命中需按文件编码异步解码——先收集原始命中，close/截断后
    // 统一解析再 resolve（有界：rawHits ≤ maxHits，每文件采样 ≤64KB 且按 path 缓存）。
    const finalize = async (failed?: boolean): Promise<void> => {
      if (settled) return
      settled = true
      if (failed) {
        resolve({ hits: [], truncated, aborted, failed: true })
        return
      }
      const hits = await resolveRawHits(rawHits, encodingCache)
      resolve({ hits, truncated, aborted })
    }

    child.stdout.on('data', (chunk: Buffer) => {
      if (settled || truncated) return
      buffer += chunk.toString('utf-8')
      let sep = buffer.indexOf('\n')
      while (sep !== -1) {
        const line = buffer.slice(0, sep)
        buffer = buffer.slice(sep + 1)
        const raw = rgLineToRawHit(line)
        if (raw) {
          rawHits.push(raw)
          if (rawHits.length >= maxHits) {
            // 全局截断：达 maxHits 即收——kill 子进程 + truncated 标注（E19 验收③）
            truncated = true
            child.kill()
            void finalize()
            return
          }
        }
        sep = buffer.indexOf('\n')
      }
    })
    child.stderr.on('data', () => {
      /* --no-messages：rg 自身静默；启动失败经 error 事件走降级 */
    })
    child.on('error', (error) => {
      logger.warn('ripgrep spawn failed', { error: error.message })
      void finalize(true)
    })
    child.on('close', () => {
      run.children.delete(child)
      if (run.aborted) aborted = true
      if (run.timedOut || run.contentCancelled) truncated = true
      void finalize()
    })
    if (run.aborted || run.contentCancelled) child.kill()
  })
}

// ---- Node 遍历降级实现 -------------------------------------------------------------

/** 简单 glob → RegExp（支持 * ? 与字面；** 视为跨段通配——常用子集，非完整 glob 语法）。 */
function globToRegExp(glob: string): RegExp {
  let re = ''
  for (const ch of glob) {
    if (ch === '*') re += '[^/]*'
    else if (ch === '?') re += '[^/]'
    else re += ch.replace(/[.+^${}()|[\]\\]/g, '\\$&')
  }
  return new RegExp(`^${re}$`)
}

async function* walkFiles(dir: string, depth: number): AsyncGenerator<string> {
  if (depth < 1) return
  const entries = await readdir(dir, { withFileTypes: true })
  for (const entry of entries) {
    const child = `${dir}/${entry.name}`
    if (entry.isDirectory()) {
      if (TREE_IGNORED_DIRS.has(entry.name)) continue
      yield* walkFiles(child, depth - 1)
    } else if (entry.isFile()) {
      yield child
    }
  }
}

/** 内容通路（Node 降级遍历）。F21 M3-A：文件数预算 + 取消/超时检查。 */
async function searchWithNodeWalk(
  run: SearchRun,
  root: string,
  pattern: string,
  glob: string | undefined,
  maxHits: number,
  maxFiles: number
): Promise<PassResult> {
  let regex: RegExp
  try {
    // rg pattern 为 Rust regex 语法——JS RegExp 覆盖其常用子集（降级档接受；
    // 不支持的语法抛错上抛为 IO_ERROR，不静默返回空）
    regex = new RegExp(pattern)
  } catch (error) {
    throw new Error(`搜索 pattern 不受支持: ${String(error)}`)
  }
  const nameFilter = glob ? globToRegExp(glob.replace(/\*\*\//g, '')) : null
  const hits: IdePanelSearchHit[] = []
  let truncated = false
  let visited = 0
  for await (const file of walkFiles(root, 8)) {
    if (run.aborted) return { hits: [], truncated: false, aborted: true }
    if (run.contentCancelled || run.timedOut) return { hits, truncated: true, aborted: false }
    visited += 1
    if (visited > maxFiles) {
      truncated = true
      break
    }
    const name = file.split('/').pop() ?? ''
    if (nameFilter && !nameFilter.test(name)) continue
    const snap = await stat(file)
    if (snap.size > NODE_WALK_MAX_BYTES) continue
    let content: string
    try {
      // 2026-12-05：按探测编码解码（GBK 等非 UTF-8 内容不再变替换符）
      content = (await readTextFileDecoded(file)).text
    } catch {
      continue
    }
    if (content.includes('\0')) continue // 二进制跳过（rg 默认智能过滤的降级近似）
    const lines = content.split('\n')
    for (let i = 0; i < lines.length; i++) {
      if (regex.test(lines[i])) {
        hits.push({ path: toPosix(file), line: i + 1, text: lines[i].replace(/\r$/, '') })
        if (hits.length >= maxHits) {
          truncated = true
          return { hits, truncated, aborted: false }
        }
      }
    }
  }
  return { hits, truncated, aborted: false }
}

/**
 * 工作区搜索（E19 + F21 R6 + F21 M3-A）：rg 引擎优先，缺失/失败降级 Node 遍历
 * （SearchHit 形态不变）。F21 R6 起为双通路：文件名匹配（pattern 对 basename）命中
 * 置首，内容匹配随后；两路 (path,line) 去重——「搜文件名找文件」意图（人类活测
 * 2026-10-06）与内容搜索单通路 maxHits 截断淹没缺陷的对症修复。
 *
 * F21 M3-A：两通路并发启动（延迟 ≈ max 而非 sum）；per-root 取消（同 root 新搜索
 * kill 旧搜索全部子进程，旧调用以 superseded 收敛）；整体超时 5s 兜底（kill +
 * truncated）；filename/content/降级遍历各自行数/文件数预算。取消在 main 内部实现，
 * IPC 契约与 schema 不变（superseded 不进响应面）。
 */
export async function searchWorkspace(
  root: string,
  pattern: string,
  opts: { glob?: string; maxHits?: number } = {},
  deps: SearchDeps = {}
): Promise<WorkspaceSearchResult> {
  const maxHits = opts.maxHits ?? SEARCH_MAX_HITS_DEFAULT
  const limits: ResolvedLimits = {
    filenameMaxLines: deps.limits?.filenameMaxLines ?? SEARCH_FILENAME_MAX_LINES_DEFAULT,
    overallTimeoutMs: deps.limits?.overallTimeoutMs ?? SEARCH_OVERALL_TIMEOUT_MS_DEFAULT,
    nodeWalkMaxFiles: deps.limits?.nodeWalkMaxFiles ?? SEARCH_NODE_WALK_MAX_FILES_DEFAULT
  }
  const rgPath = deps.rgPath ?? (await resolveRgPath().catch(() => ''))
  const hasRg = Boolean(rgPath && (await rgPathExists(rgPath)))
  if (!hasRg) {
    logger.warn('ripgrep binary not found, degrading to node walk', { rgPath })
  }

  // F21 M3-A：per-root 取消——同 root 新搜索取代（kill）旧搜索全部子进程。
  const run: SearchRun = {
    normalizedRoot: normalizeRootKey(root),
    aborted: false,
    timedOut: false,
    contentCancelled: false,
    children: new Set(),
    timer: null
  }
  const prev = activeSearchByRoot.get(run.normalizedRoot)
  if (prev) {
    prev.aborted = true
    killRunChildren(prev)
  }
  activeSearchByRoot.set(run.normalizedRoot, run)
  run.timer = setTimeout(() => {
    run.timedOut = true
    killRunChildren(run)
  }, limits.overallTimeoutMs)

  const engine: 'rg' | 'node' = hasRg ? 'rg' : 'node'
  const matcher = filenameMatcher(pattern)
  try {
    // 通路一（F21 R6）：文件名匹配置首。matcher 为 null（JS 不支持的 rg 语法）→ 跳过。
    const filenamePass: Promise<PassResult> = matcher
      ? hasRg
        ? filenameHitsWithRipgrep(run, rgPath, root, matcher, opts.glob, maxHits, limits.filenameMaxLines)
        : filenameHitsWithNodeWalk(run, root, matcher, opts.glob, maxHits, limits.nodeWalkMaxFiles)
      : Promise.resolve({ hits: [], truncated: false, aborted: false })

    // 通路二（F21 M3-A 起与通路一并发）：内容匹配。F21 R11 G-C1 P2：最小字符门槛
    // ——单字符（打字中途高频形态）仅走 filename 通路，不起内容全树扫描（rg 与
    // Node 降级档同门槛）。
    const skipContent = pattern.trim().length < SEARCH_CONTENT_MIN_CHARS
    const contentPass: Promise<PassResult> = skipContent
      ? Promise.resolve({ hits: [], truncated: false, aborted: false })
      : hasRg
        ? searchWithRipgrep(run, rgPath, root, pattern, opts.glob, maxHits)
        : searchWithNodeWalk(run, root, pattern, opts.glob, maxHits, limits.nodeWalkMaxFiles)
    // 异常路径防未处理拒绝（filename 通路先抛时 content 异常仍需有人接）
    void contentPass.catch(() => undefined)

    const fn = await filenamePass
    if (run.aborted) {
      return { hits: [], truncated: false, engine, superseded: true }
    }
    if (fn.hits.length >= maxHits) {
      // filename 已吃满预算：内容通路无意义，提前取消（合并面不会收它）
      run.contentCancelled = true
      killRunChildren(run)
    }

    let content = await contentPass
    if (run.aborted) {
      return { hits: [], truncated: false, engine, superseded: true }
    }
    if (hasRg && content.failed) {
      logger.warn('ripgrep unavailable, degrading to node walk', { rgPath })
      content = await searchWithNodeWalk(run, root, pattern, opts.glob, maxHits, limits.nodeWalkMaxFiles)
      if (run.aborted) {
        return { hits: [], truncated: false, engine: 'node', superseded: true }
      }
    }
    const effectiveEngine: 'rg' | 'node' = hasRg && !content.failed ? 'rg' : 'node'

    // 合并（F21 M3-A）：filename 命中置首 + (path,line) 去重 + 总量 maxHits 封顶。
    const merged: IdePanelSearchHit[] = [...fn.hits]
    const seen = new Set(merged.map((h) => hitKey(h.path, h.line)))
    let truncated = fn.truncated || content.truncated || run.timedOut
    for (const hit of content.hits) {
      if (merged.length >= maxHits) {
        truncated = true
        break
      }
      const key = hitKey(hit.path, hit.line)
      if (seen.has(key)) continue
      seen.add(key)
      merged.push(hit)
    }
    return { hits: merged, truncated, engine: effectiveEngine }
  } finally {
    if (run.timer) clearTimeout(run.timer)
    if (activeSearchByRoot.get(run.normalizedRoot) === run) {
      activeSearchByRoot.delete(run.normalizedRoot)
    }
    // 异常路径残余子进程一并收拾（幂等；正常路径 children 已随 close 清空）
    killRunChildren(run)
  }
}
