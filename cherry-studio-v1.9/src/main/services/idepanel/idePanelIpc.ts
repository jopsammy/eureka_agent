/**
 * ide-panel IPC 命名空间（S4.5 T13 C1 最小集 + T14 Batch 2 C2 增量）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C1工作台面板落地.md §2.2 +
 * 20260902_模块0_C2人机协同交互面落地.md §2.3/§3.3（契约 public/schema/ide_panel 1.0.0）。
 *
 * T13 E1 最小集：readFile / listTree / saveFile（ipcMain.handle，载荷 zod 显式
 * 校验——非法载荷显式错误码）+ fs-event 推送（webContents.send，防抖 + E2
 * 指纹闸门过滤后的电平帧，见 idePanelBridge）。
 *
 * T14 Batch 2 增量（契约 1.0.0 冻结后实现）：
 * - invoke +6：search（E19 rg+降级）/ reveal（E5 三态）/ getGateState（E17）/
 *   sessionDiff（E18 基线比对）/ watchRoots / unwatchRoots（显式化——T13 隐式
 *   生命周期升格为通道，幂等对账）；
 * - saveFile 门控兑现（T13 挂点注释 L148-149 → T14.5 实现）：E17 锁定 →
 *   GateLockedError（IDE_PANEL_GATE_LOCKED）拒绝且零写盘；可选 baseHash 写前
 *   校验（E7 面板侧承载，勘察结论③）→ IDE_PANEL_HASH_MISMATCH 拒绝零写盘；
 *   校验顺序契约：payload → GATE_LOCKED → HASH_MISMATCH → 写盘（两闸门均零写盘）；
 * - 推送 +3：gate-change（E17 电平）/ trace-event / terminal-event（E6 聚合器，
 *   聚合器接线在 EurekaAgentService 底部——本模块只提供 emit 函数）。
 *
 * 错误形态：IdePanelError（code 见 IDE_PANEL_ERRORS）经 ipcMain.handle 抛出，
 * renderer invoke reject 后从 message 提取 `[IDE_PANEL_*]` 错误码。
 */
import { createHash } from 'node:crypto'
import { readFile as fsReadFile, stat } from 'node:fs/promises'
import { writeFile } from 'node:fs/promises'

import type {
  IdePanelRevealResult,
  IdePanelSearchResult,
  IdePanelSessionDiffResult,
  IdePanelWatchRootsResult
} from '@ide-panel/governance'
import { loggerService } from '@logger'
import { windowService } from '@main/services/WindowService'
import { IpcChannel } from '@shared/IpcChannel'
import { ipcMain } from 'electron'
import * as z from 'zod'

import { copyEntries, FileCopyError } from './fileCopy'
import { fingerprintFile, md5OfContent, statSnapshot } from './fileFingerprint'
import type { FileViewGuard } from './fileViewGuard'
import { gateEvaluator } from './gateState'
import {
  HumanTerminalGoneError,
  HumanTerminalInvalidCwdError,
  HumanTerminalLimitError,
  humanTerminalService} from './humanTerminalService'
import type { FsEventFrame } from './idePanelBridge'
import { searchWorkspace } from './ripgrepSearch'
import {
  BaselineNotFoundError,
  getBaselinesDir,
  isLowPriorityBaselineTop,
  readBaseline,
  sessionDiff
} from './sessionBaseline'
import { detectFileEncoding, encodeTextBuffer, readTextFileDecoded, type TextEncodingInfo } from './textEncoding'
import { listTree } from './treeList'
import { createWatcherHostFromEnv, type WatcherHost } from './watcher/client/watcherHost'

const logger = loggerService.withContext('IdePanelIpc')

/** 显式错误码（E1.3 验收①：非法载荷显式错误码；T14 增 GATE_LOCKED/HASH_MISMATCH）。 */
export const IDE_PANEL_ERRORS = {
  INVALID_PAYLOAD: 'IDE_PANEL_INVALID_PAYLOAD',
  FILE_TOO_LARGE: 'IDE_PANEL_FILE_TOO_LARGE',
  NOT_FOUND: 'IDE_PANEL_NOT_FOUND',
  IO_ERROR: 'IDE_PANEL_IO_ERROR',
  /** E17 门控锁定（T14.5 兑现——saveFile 前置拒绝且零写盘）。 */
  GATE_LOCKED: 'IDE_PANEL_GATE_LOCKED',
  /** E7 write-if-unchanged 面板侧承载（勘察结论③：baseHash 不符拒绝零写盘）。 */
  HASH_MISMATCH: 'IDE_PANEL_HASH_MISMATCH',
  /** F21 M4-B2（2026-10-09，契约提案 ipc 1.0.0→1.1.0，Geass 落盘）：人类终端已不存在
   *  （write/resize 目标 terminal_id 未登记或已退出——显式不静默；kill 幂等不报此码）。 */
  TERMINAL_GONE: 'IDE_PANEL_TERMINAL_GONE'
} as const

export class IdePanelError extends Error {
  constructor(
    public readonly code: string,
    message: string
  ) {
    super(`[${code}] ${message}`)
    this.name = 'IdePanelError'
  }
}

/**
 * 降级标记（f13 T9-A.5 · E1 W4 韧性加固）：watcher 宿主构建/存活失败时，
 * readFile/listTree 降级为可读（不 reject 致渲染层白屏），经此**新增可选字段**
 * 显式告知消费侧降级能力面与原因（既有 {content,stat,hash} / {tree} 契约不变，
 * 宿主正常时本字段缺省）。禁止静默降级——主进程侧同时 logger.warn 留锚行。
 */
export interface IdePanelDegraded {
  /** 被降级的宿主能力面：fingerprint-seed=指纹基线未建（伪变更闸门吸收缺失）；watch=目录监听未挂（无 fs-event 推送，需手动刷新） */
  capability: 'fingerprint-seed' | 'watch'
  /** 宿主失败原因（原始错误 String），供渲染层提示与日志对账 */
  reason: string
}

/** E1.4 翻车点①：>2MB 拒绝全文读取（提示用搜索/外部编辑器——T13 直接错误码拒绝）。 */
export const READ_FILE_MAX_BYTES = 2 * 1024 * 1024

/** PDF 浏览二进制通道（'ide-panel:read-file-binary'）单次读取上限：64MB。 */
export const READ_FILE_BINARY_MAX_BYTES = 64 * 1024 * 1024

const readFileSchema = z.object({ path: z.string().min(1) })
const readFileBinarySchema = z.object({ path: z.string().min(1) })
const listTreeSchema = z.object({
  root: z.string().min(1),
  depth: z.number().int().min(1).max(8).optional()
})
const saveFileSchema = z.object({
  path: z.string().min(1),
  content: z.string(),
  baseHash: z.string().min(1).optional()
})
const searchSchema = z.object({
  root: z.string().min(1),
  pattern: z.string().min(1),
  opts: z
    .object({ glob: z.string().min(1).optional(), maxHits: z.number().int().min(1).optional() })
    .optional()
})
const revealSchema = z.object({
  path: z.string().min(1),
  line: z.number().int().min(1),
  lineEnd: z.number().int().min(1).optional()
})
const getGateStateSchema = z.object({ root: z.string().min(1) })
const sessionDiffSchema = z.object({ sessionId: z.string().min(1) })
const watchRootsSchema = z.object({ roots: z.array(z.string().min(1)).min(1) })
const unwatchRootsSchema = z.object({ roots: z.array(z.string().min(1)) })
// F21 M4-B2：人类终端四 handler 载荷（契约提案 §3.5 逐字段——cols 20..500 / rows 5..200 /
// data 1..65536；terminal_id 非空串。cwd 校验在主进程 service 层（绝对路径 + 存在目录））。
const terminalSpawnSchema = z.object({
  cols: z.number().int().min(20).max(500),
  rows: z.number().int().min(5).max(200),
  cwd: z.string().min(1).optional()
})
const terminalWriteSchema = z.object({ terminal_id: z.string().min(1), data: z.string().min(1).max(65536) })
const terminalResizeSchema = z.object({
  terminal_id: z.string().min(1),
  cols: z.number().int().min(20).max(500),
  rows: z.number().int().min(5).max(200)
})
const terminalKillSchema = z.object({ terminal_id: z.string().min(1) })
// 2026-12-05 IDE 文件复制：字面量通道 'ide-panel:file-copy'（组级契约：1..100 源 + 目标目录）。
// .strict()：载荷形状冻结，携带未知字段 → 显式 INVALID_PAYLOAD（防字段漂移静默吞入）。
const fileCopySchema = z
  .object({
    sources: z.array(z.string().min(1)).min(1).max(100),
    destDir: z.string().min(1)
  })
  .strict()

function parseOrThrow<T extends z.ZodTypeAny>(schema: T, payload: unknown, channel: string): z.output<T> {
  const parsed = schema.safeParse(payload)
  if (!parsed.success) {
    throw new IdePanelError(IDE_PANEL_ERRORS.INVALID_PAYLOAD, `${channel} 载荷校验失败: ${parsed.error.message}`)
  }
  return parsed.data
}

/**
 * 二进制通道 mime 判定（PDF 浏览）：`.pdf` → application/pdf，其余 → application/octet-stream。
 * 大小写不敏感；先剥离查询串/片段（path 侧防御 ?/# 后缀）。
 */
export function readFileBinaryMime(path: string): string {
  const clean = path.split(/[?#]/)[0] ?? ''
  const dot = clean.lastIndexOf('.')
  if (dot === -1) return 'application/octet-stream'
  return clean.slice(dot + 1).toLowerCase() === 'pdf' ? 'application/pdf' : 'application/octet-stream'
}

/** main → renderer 推送统一出口（fs-event / gate-change / trace / terminal 共用）。 */
export function emitIdePanelPush(channel: IpcChannel, frame: unknown): void {
  const mainWindow = windowService.getMainWindow()
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send(channel, frame)
  }
}

// ---- F21 R11 G-C2（2026-10-10，#7-A3）：sessionDiff 主进程缓存 ----------------------------
//
// 变更档：.trae/documents/20261010_模块8_R11会话改动缓存与轮次diff.md。
// 背景：sessionDiff = BFS ≤2000 文件串行 stat + 变更文件全读 MD5（sessionBaseline.ts
// walkFiles/fingerprintForDiff）——隔离实例实测 2.23s/次、基线 3-8s；原 handler 无缓存
// 直调 ⇒ 「会话改动」每次点击全价重算。
//
// 失效矩阵（防陈旧，分层兜底）：
// ① fs 事件标脏（主路径）：watcher 帧经 idePanelService.emitFrame → onFrameEmitted 订阅
//    （本文件 registerIdePanelIpc 接线）→ 帧 root 命中缓存条目 root（posix + 大小写
//    不敏感——Windows 盘符大小写漂移容忍）即删除该会话缓存 ⇒ 下次调用真值重算；
// ② TTL 兜底 60s（watcher 亡 / root 未 watch / 帧丢失时窗——有界陈旧）；
// ③ 错误不缓存（BaselineNotFoundError/IO 每次重试——不固化瞬态错误）；
// ④ LRU 容量 8（computedAt 最旧淘汰——防跨日长会话膨胀）。
// 零契约：payload {sessionId} 与响应 {changed, baselineId} 形状不变（无新增通道/字段）。
//
// 已知边界（如实登记）：fs 帧只在「root 已被 watch 且 watcher 宿主存活」时到达（面板
// 打开期 roots effect watchRoots 挂载）；面板长期关闭期间的磁盘变更靠 ② TTL 收敛。

interface SessionDiffCacheEntry {
  result: IdePanelSessionDiffResult
  /** 会话工作区 root（posix——fs 帧标脏匹配键）。 */
  root: string
  computedAt: number
}

/** TTL 兜底窗（毫秒）。导出常量供测试锚定；测试缝 setSessionDiffCacheTtlForTest 可覆写。 */
export const SESSION_DIFF_CACHE_TTL_MS = 60_000
/** LRU 容量（会话数）。 */
const SESSION_DIFF_CACHE_MAX = 8

let sessionDiffCacheTtlMs = SESSION_DIFF_CACHE_TTL_MS
const sessionDiffCache = new Map<string, SessionDiffCacheEntry>()
const sessionDiffInflight = new Map<string, Promise<IdePanelSessionDiffResult>>()
let sessionDiffDirtyUnsub: (() => void) | null = null

/** 测试隔离（生产不调用）。 */
export function resetSessionDiffCacheForTest(): void {
  sessionDiffCache.clear()
  sessionDiffInflight.clear()
  sessionDiffCacheTtlMs = SESSION_DIFF_CACHE_TTL_MS
}

/** 测试缝：TTL 覆写（0 = 恒过期——每调用重算）。 */
export function setSessionDiffCacheTtlForTest(ms: number): void {
  sessionDiffCacheTtlMs = ms
}

/**
 * fs 帧标脏：帧 root 命中会话 root → 删缓存（大小写不敏感——Windows 盘符形态容忍）。
 * 2026-11-27 GUI-116：低优先目录（test_reports / sandbox / 参考仓等）的持续写入
 * 不再击穿缓存——否则 486k 文件的证据目录每秒钟都在制造冷算（R12 已登记）。
 */
function invalidateSessionDiffCacheByRoot(root: string, changedPath?: string): void {
  if (sessionDiffCache.size === 0) return
  const norm = root.replaceAll('\\', '/').toLowerCase()
  const changed = changedPath?.replaceAll('\\', '/').toLowerCase()
  for (const [sessionId, entry] of sessionDiffCache) {
    const entryRoot = entry.root.replaceAll('\\', '/').toLowerCase()
    if (entryRoot !== norm) continue
    if (changed) {
      const rel = changed.startsWith(`${entryRoot}/`) ? changed.slice(entryRoot.length + 1) : null
      const top = rel?.split('/')[0]
      if (top && isLowPriorityBaselineTop(top)) continue
    }
    sessionDiffCache.delete(sessionId)
  }
}

/** 缓存包装（handler 唯一取数口）：命中且未过期 → 直返；在飞共享同 Promise；否则重算。 */
async function sessionDiffCached(sessionId: string): Promise<IdePanelSessionDiffResult> {
  const hit = sessionDiffCache.get(sessionId)
  if (hit && Date.now() - hit.computedAt <= sessionDiffCacheTtlMs) {
    return hit.result
  }
  const inflight = sessionDiffInflight.get(sessionId)
  if (inflight) return inflight
  const compute = (async () => {
    try {
      // root 取自基线清单（fs 标脏匹配键）；清单不存在 → BaselineNotFoundError 原样抛（不缓存错误）
      const manifest = await readBaseline(getBaselinesDir(), sessionId)
      const result = await sessionDiff(getBaselinesDir(), sessionId)
      sessionDiffCache.set(sessionId, {
        result,
        root: manifest.root.replaceAll('\\', '/'),
        computedAt: Date.now()
      })
      while (sessionDiffCache.size > SESSION_DIFF_CACHE_MAX) {
        let oldestKey: string | null = null
        let oldestAt = Infinity
        for (const [sid, entry] of sessionDiffCache) {
          if (entry.computedAt < oldestAt) {
            oldestKey = sid
            oldestAt = entry.computedAt
          }
        }
        if (oldestKey === null) break
        sessionDiffCache.delete(oldestKey)
      }
      return result
    } finally {
      sessionDiffInflight.delete(sessionId)
    }
  })()
  sessionDiffInflight.set(sessionId, compute)
  return compute
}

/**
 * 面板共享单例（G-4 瘦身：watcher 三件套 → 单一 `host: WatcherHost` 成员）。
 *
 * 职责（增强C §C2.2 idePanelIpc 行）：IPC handler + zod 校验 + 错误码映射 + E17 门控
 * 登记联动；watcher 装配/帧管线/指纹闸门全部下沉 host（I2 双形态实现）。
 */
export class IdePanelService {
  /**
   * G-7a：host **惰性构建**——模块求值期不得 fork。
   *
   * 本文件 L203 单例经 index.ts 顶层 import 在 `app.whenReady()` 之前求值；生产缺省
   * `UtilityProcessHost` 的构造会即时 `utilityProcess.fork()`，而 Electron 禁止 ready 前
   * 创建 utilityProcess（`TypeError: utilityProcess cannot be created before app is ready.`）
   * → 主进程 load 崩溃。惰性化后 host 推迟到首次 host 访问（IPC 调用期）构建，与既有设计
   * 语义「首次 listTree(root)/watchRoots 时按需启动 watcher」对齐。见变更文档
   * 20260913_模块0_修复watcher宿主早于appReady创建.md。
   */
  private host: WatcherHost | null = null
  private readonly hostFactory: () => WatcherHost
  private readonly frameListeners = new Set<(frame: FsEventFrame) => void>()
  /** 最近一次 host 返回的 watching 全量（幂等对账视图缓存，语义同现行 IPC）。 */
  private watching: string[] = []

  constructor(host?: WatcherHost) {
    // 显式注入（测试/DI）保持 eager 语义；缺省走惰性工厂。
    this.hostFactory = host ? () => host : createWatcherHostFromEnv
    if (host) this.attachHost(host)
  }

  /** 装配 host + 帧出口订阅（host 帧 → emitFrame，emitFrame 内再分发 onFrameEmitted 监听者）。 */
  private attachHost(host: WatcherHost): WatcherHost {
    this.host = host
    host.onFrame((frame) => this.emitFrame(frame))
    // F7 §七 降级可见性（H2 出口）：宿主健康/降级事件 → IdePanel_WatcherHealth 推送
    //（与 IdePanel_TraceEvent/IdePanel_TerminalEvent 同构；既有 13 通道零改动）。
    host.onHealth((event) => emitIdePanelPush(IpcChannel.IdePanel_WatcherHealth, event))
    return host
  }

  /** 惰性获取 host：首次访问才构建（app ready 后）；已建则复用。 */
  private ensureHost(): WatcherHost {
    return this.host ?? this.attachHost(this.hostFactory())
  }

  /**
   * 测试兼容访问面（**非生产接口**）：仅当 host 为 InProcessHost 时委托其 guard。
   * 生产（UtilityProcessHost）指纹闸门在子进程内，主进程无此面——显式抛错不静默。
   * 既有 idePanelIpc.test.ts「saveFile 后闸门指纹一致→零重建」断言经此访问。
   */
  get guard(): FileViewGuard {
    // 结构化探测（不 import client/ 内部实现类型——守 C2.3 方向纪律；GN-004 OV-3）
    const g = (this.ensureHost() as { guard?: FileViewGuard }).guard
    if (!g) {
      throw new Error('[idePanelIpc] guard 访问面仅 InProcessHost 可用（测试兼容，非生产接口）')
    }
    return g
  }

  emitFrame(frame: FsEventFrame): void {
    emitIdePanelPush(IpcChannel.IdePanel_FsEvent, frame)
    for (const cb of this.frameListeners) cb(frame)
  }

  /** 受支持的帧出口订阅面（替代 monkey-patch emitFrame——idePanelWiring E6 聚合器旁路）。 */
  onFrameEmitted(cb: (frame: FsEventFrame) => void): () => void {
    this.frameListeners.add(cb)
    return () => {
      this.frameListeners.delete(cb)
    }
  }

  /**
   * f9-blackbox #23（2026-09-18 人类授权 add-only，四文件访问器末端）：
   * watcher 宿主健康只读快照（主进程侧消费面 = services/blackbox WCH-HEARTBEAT 探针）。
   * host 未建（惰性，面板从未打开）→ null；进程内假身无访问器 → null。
   * 只读，零行为变更；**不触发 host 惰性构建**（观测不得惊动被观测者）。
   */
  getWatcherHealthSnapshot(): import('./watcher/client/watcherHost').WatcherHostHealthSnapshot | null {
    return this.host?.getHealthSnapshot?.() ?? null
  }

  /** 首次 listTree(root)/watchRoots 时按需启动 watcher（幂等由 host 侧保证）。 */
  async watchRoot(root: string): Promise<void> {
    const wasWatching = this.watching.includes(root)
    this.watching = [...(await this.ensureHost().watchRoots([root]))]
    gateEvaluator.trackRoot(root)
    // D-B6-E（E17.3 验收③接线）：有 tracked root 即开轮询兜底（幂等）——丢 gate-change
    // 推送 / 重启 fail-closed 收敛后呈现自愈依赖此周期求值
    gateEvaluator.startPolling()
    if (!wasWatching) logger.info('ide-panel root watcher started', { root })
  }

  /** T14：单 root 停止监听（unwatchRoots 通道承载；host 与门控登记同步清）。 */
  async unwatchRoot(root: string): Promise<void> {
    this.watching = [...(await this.ensureHost().unwatchRoots([root]))]
    gateEvaluator.untrackRoot(root)
    // D-B6-E：最后一个 root 移除 → 停轮询（面板无关注面时零周期开销）
    if (gateEvaluator.trackedRoots().length === 0) gateEvaluator.stopPolling()
  }

  /** 当前监听中 root 全量清单（幂等对账视图）。 */
  listWatchedRoots(): string[] {
    return [...this.watching]
  }

  /**
   * 复位（保留方法名——既有测试 beforeEach/afterEach 调用）：清门控登记 + host dispose。
   * 同步段（untrackAll/watching 清）先执行，未 await 调用时既有同步断言仍即时成立。
   */
  async unwatchAll(): Promise<void> {
    gateEvaluator.untrackAll()
    // D-B6-E：复位同时停轮询（tracked 清空 = 无关注面）
    gateEvaluator.stopPolling()
    this.watching = []
    // host 未建则无需 dispose（惰性化后本方法可早于任何 host 访问被调用）。
    if (this.host) await this.host.dispose()
  }

  /** readFile 首载：宿主建指纹基线（D1 seed 语义）。 */
  async seedFingerprint(path: string): Promise<void> {
    await this.ensureHost().seedFingerprint(path)
  }

  /** saveFile 前：宿主登记预期写（D1 expectWrite 语义，与 seed 分叉）。 */
  async expectWrite(path: string): Promise<void> {
    await this.ensureHost().expectWrite(path)
  }
}

export const idePanelService = new IdePanelService()

function errnoCode(error: unknown): string | undefined {
  return (error as NodeJS.ErrnoException)?.code
}

/** saveFile 的 GATE_LOCKED（E17）+ HASH_MISMATCH（E7）双闸门——顺序契约钉死（ipc.schema）。 */
async function assertSaveFileAllowed(path: string, baseHash?: string): Promise<void> {
  // 闸门 1（先）：E17 门控——锁定/fail-closed 拒绝且零写盘（GateLockedError 语义
  // 由 IDE_PANEL_GATE_LOCKED 错误码承载，T13 错误形态约定原样）
  const gate = await gateEvaluator.evaluateForPath(path)
  if (gate.locked) {
    const cause =
      gate.reason?.kind === 'sessions'
        ? `会话运行中（${gate.reason.sessions.map((s) => `${s.agent}:${s.status}`).join(', ')}）`
        : '会话状态源不可达（fail-closed）'
    throw new IdePanelError(IDE_PANEL_ERRORS.GATE_LOCKED, `编辑已锁定: ${cause}`)
  }
  // 闸门 2：baseHash 写前校验（提供且与磁盘现状 MD5 不符 → 拒绝零写盘；
  // 缺省 = T13 兼容无校验。写路径读全文算 MD5 与保存成本同级，不受 2MB 阅读阈值约束）
  if (baseHash) {
    try {
      const { fingerprint } = await fingerprintFile(path)
      if (fingerprint.hash !== baseHash) {
        throw new IdePanelError(IDE_PANEL_ERRORS.HASH_MISMATCH, `磁盘内容已变化（baseHash 不匹配）: ${path}`)
      }
    } catch (error) {
      if (error instanceof IdePanelError) throw error
      if (errnoCode(error) === 'ENOENT') {
        throw new IdePanelError(IDE_PANEL_ERRORS.NOT_FOUND, `保存目标不存在: ${path}`)
      }
      throw error
    }
  }
}

export function registerIdePanelIpc(): void {
  // F21 M4-B2：人类终端帧出口接线（单例 emit 注入——gateEvaluator.setEmitter 先例；
  // 重复注册 = 同式覆盖转发，幂等无害）。
  humanTerminalService.setEmitter((frame) =>
    emitIdePanelPush(IpcChannel.IdePanel_HumanTerminalEvent, frame)
  )
  // F21 R11 G-C2（#7-A3）：fs 帧标脏接线（重复注册先退订旧订阅——幂等）。
  sessionDiffDirtyUnsub?.()
  sessionDiffDirtyUnsub = idePanelService.onFrameEmitted((frame: FsEventFrame) =>
    invalidateSessionDiffCacheByRoot(frame.root, frame.path)
  )
  ipcMain.handle(IpcChannel.IdePanel_ReadFile, async (_event, payload: unknown) => {
    const { path } = parseOrThrow(readFileSchema, payload, 'ide-panel:readFile')
    try {
      const snap = await statSnapshot(path)
      if (snap.size > READ_FILE_MAX_BYTES) {
        throw new IdePanelError(IDE_PANEL_ERRORS.FILE_TOO_LARGE, `文件超过 2MB 上限（${snap.size}B）: ${path}`)
      }
      const { content, fingerprint } = await fingerprintFile(path)
      // W4 韧性：宿主构建/存活失败不阻断阅读——降级为可读（指纹基线未建，伪变更
      // 闸门吸收缺失），显式 degraded 标记 + warn 锚行，禁静默降级
      let degraded: IdePanelDegraded | undefined
      try {
        await idePanelService.seedFingerprint(path)
      } catch (seedError) {
        logger.warn('ide-panel readFile degraded: watcher host unavailable, fingerprint seed skipped', {
          path,
          error: String(seedError)
        })
        degraded = { capability: 'fingerprint-seed', reason: String(seedError) }
      }
      return {
        content,
        stat: { mtimeMs: fingerprint.mtimeMs, size: fingerprint.size },
        hash: fingerprint.hash,
        ...(degraded ? { degraded } : {})
      }
    } catch (error) {
      if (error instanceof IdePanelError) throw error
      const code = errnoCode(error)
      if (code === 'ENOENT') {
        throw new IdePanelError(IDE_PANEL_ERRORS.NOT_FOUND, `文件不存在: ${path}`)
      }
      throw new IdePanelError(IDE_PANEL_ERRORS.IO_ERROR, `读取失败: ${String(error)}`)
    }
  })

  // ---- PDF 浏览二进制通道（2026-12-05）：字面量通道 'ide-panel:read-file-binary'
  //（组级契约冻结：不复用 IpcChannel、不改 IpcChannel.ts）。顺序 stat → 超 64MB 拒绝
  //（FILE_TOO_LARGE，不读文件）→ readFile 原始 Buffer → base64；hash = MD5(Buffer)
  //（与 md5OfContent 同为 md5 hex 口径，输入为 Buffer 非 string）；mime 按扩展名。
  ipcMain.handle('ide-panel:read-file-binary', async (_event, payload: unknown) => {
    const { path } = parseOrThrow(readFileBinarySchema, payload, 'ide-panel:read-file-binary')
    try {
      const snap = await stat(path)
      if (snap.size > READ_FILE_BINARY_MAX_BYTES) {
        throw new IdePanelError(
          IDE_PANEL_ERRORS.FILE_TOO_LARGE,
          `文件超过 64MB 上限（${snap.size}B）: ${path}`
        )
      }
      const buffer = await fsReadFile(path)
      return {
        dataBase64: buffer.toString('base64'),
        mime: readFileBinaryMime(path),
        stat: { mtimeMs: snap.mtimeMs, size: snap.size },
        hash: createHash('md5').update(buffer).digest('hex')
      }
    } catch (error) {
      if (error instanceof IdePanelError) throw error
      if (errnoCode(error) === 'ENOENT') {
        throw new IdePanelError(IDE_PANEL_ERRORS.NOT_FOUND, `文件不存在: ${path}`)
      }
      throw new IdePanelError(IDE_PANEL_ERRORS.IO_ERROR, `二进制读取失败: ${String(error)}`)
    }
  })

  ipcMain.handle(IpcChannel.IdePanel_ListTree, async (_event, payload: unknown) => {
    const { root, depth } = parseOrThrow(listTreeSchema, payload, 'ide-panel:listTree')
    try {
      const tree = await listTree(root, depth)
      // W4 韧性：watcher 宿主不可用不阻断目录树——降级为可读（无 fs-event 推送，
      // 消费侧按 degraded 提示手动刷新），显式标记 + warn 锚行，禁静默降级
      let degraded: IdePanelDegraded | undefined
      try {
        await idePanelService.watchRoot(root)
      } catch (watchError) {
        logger.warn('ide-panel listTree degraded: watcher host unavailable, watch skipped', {
          root,
          error: String(watchError)
        })
        degraded = { capability: 'watch', reason: String(watchError) }
      }
      return { tree, ...(degraded ? { degraded } : {}) }
    } catch (error) {
      const code = errnoCode(error)
      if (code === 'ENOENT' || code === 'ENOTDIR') {
        throw new IdePanelError(IDE_PANEL_ERRORS.NOT_FOUND, `root 不可枚举: ${root}`)
      }
      throw new IdePanelError(IDE_PANEL_ERRORS.IO_ERROR, `枚举失败: ${String(error)}`)
    }
  })

  ipcMain.handle(IpcChannel.IdePanel_SaveFile, async (_event, payload: unknown) => {
    const { path, content, baseHash } = parseOrThrow(saveFileSchema, payload, 'ide-panel:saveFile')
    // E17 挂点（T13 注释预留）→ T14.5 兑现：GATE_LOCKED → HASH_MISMATCH → 写盘
    await assertSaveFileAllowed(path, baseHash)
    try {
      // 2026-12-05（变更档 20261205_模块0_IDE面板文件编码鲁棒性.md）：保持原编码回写。
      // round2 F3：写前探测原文件；若有损解码（含非法字节 / U+FFFD）→ 拒绝保存，
      // 避免把替换符静默写盘造成不可逆数据丢失（不新增错误码，复用 IO_ERROR）。
      const detection = await detectFileEncoding(path)
      if (detection?.lossy) {
        throw new IdePanelError(
          IDE_PANEL_ERRORS.IO_ERROR,
          '原文件编码无法可靠解码（含非法字节），已拒绝保存以避免数据丢失；请先另存或转换为 UTF-8 后再保存'
        )
      }
      // 文件不存在（null）→ UTF-8；否则按原编码 + 原 BOM 回写（roundtrip 校验见 encodeTextBuffer）
      const encodingInfo: TextEncodingInfo = detection?.info ?? { encoding: 'UTF-8', bom: null }
      await writeFile(path, encodeTextBuffer(content, encodingInfo))
      // 指纹同步：面板自身写入不产生伪 fs-event 推送（宿主侧吸收——I2 expectWrite，
      // 与 readFile 的 seedFingerprint 语义分叉；G-5 生产跨进程时经 expect-write 消息）
      await idePanelService.expectWrite(path)
      return { hash: md5OfContent(content) }
    } catch (error) {
      if (error instanceof IdePanelError) throw error
      const code = errnoCode(error)
      if (code === 'ENOENT') {
        throw new IdePanelError(IDE_PANEL_ERRORS.NOT_FOUND, `保存目标不存在: ${path}`)
      }
      throw new IdePanelError(IDE_PANEL_ERRORS.IO_ERROR, `写入失败: ${String(error)}`)
    }
  })

  // ---- T14 Batch 2：契约 1.0.0 增量 handler（search/reveal/getGateState/
  // sessionDiff/watchRoots/unwatchRoots） ------------------------------------------

  ipcMain.handle(IpcChannel.IdePanel_Search, async (_event, payload: unknown) => {
    const { root, pattern, opts } = parseOrThrow(searchSchema, payload, 'ide-panel:search')
    try {
      const snap = await stat(root)
      if (!snap.isDirectory()) {
        throw new IdePanelError(IDE_PANEL_ERRORS.NOT_FOUND, `root 不可枚举: ${root}`)
      }
    } catch (error) {
      if (error instanceof IdePanelError) throw error
      if (errnoCode(error) === 'ENOENT') {
        throw new IdePanelError(IDE_PANEL_ERRORS.NOT_FOUND, `root 不可枚举: ${root}`)
      }
      throw new IdePanelError(IDE_PANEL_ERRORS.IO_ERROR, `root 访问失败: ${String(error)}`)
    }
    try {
      const result = await searchWorkspace(root, pattern, opts ?? {})
      if (result.engine === 'node') {
        logger.warn('ide-panel search degraded to node walk (rg unavailable)', { root })
      }
      const response: IdePanelSearchResult = { hits: result.hits, truncated: result.truncated }
      return response
    } catch (error) {
      if (error instanceof IdePanelError) throw error
      throw new IdePanelError(IDE_PANEL_ERRORS.IO_ERROR, `搜索失败: ${String(error)}`)
    }
  })

  ipcMain.handle(IpcChannel.IdePanel_Reveal, async (_event, payload: unknown) => {
    const { path, line } = parseOrThrow(revealSchema, payload, 'ide-panel:reveal')
    // E5.1 三态：missing 是响应态不是错误（文件缺失 → toast + 保留当前视图）
    let content: string | null = null
    try {
      const snap = await stat(path)
      if (!snap.isFile()) {
        const result: IdePanelRevealResult = { status: 'missing', opened: false }
        return result
      }
      if (snap.size <= READ_FILE_MAX_BYTES) {
        // 2026-12-05：按探测编码解码（仅为算行数——GBK 等非 UTF-8 文件行数与文本对齐）
        content = (await readTextFileDecoded(path)).text
      }
      // >2MB 不精读行数——status='ok'（渲染层 revealLineInCenter 自然 clamp；登记权衡）
    } catch (error) {
      if (errnoCode(error) === 'ENOENT') {
        const result: IdePanelRevealResult = { status: 'missing', opened: false }
        return result
      }
      throw new IdePanelError(IDE_PANEL_ERRORS.IO_ERROR, `读取失败: ${String(error)}`)
    }

    let status: IdePanelRevealResult['status'] = 'ok'
    if (content !== null) {
      const lineCount = content.split('\n').length
      if (line > lineCount) status = 'clamped'
    }
    // opened 语义（E5.1/E14）：目标不在任何已 watch root 下 → 挂载其父目录
    const roots = idePanelService.listWatchedRoots()
    const covered = roots.some((r) => path.replaceAll('\\', '/').startsWith(`${r.replaceAll('\\', '/')}/`))
    let opened = false
    // T9-A.8（GN-004 O-3 同法加固，与 readFile/listTree A.5 降级同模式）：watcher 宿主死
    // 不阻断 reveal——降级为「仅揭示不监听」，显式 degraded 标记 + warn 锚行，禁静默降级
    let degraded: IdePanelDegraded | undefined
    if (!covered) {
      const parent = path.replaceAll('\\', '/').split('/').slice(0, -1).join('/')
      if (parent) {
        try {
          await idePanelService.watchRoot(parent)
          opened = true
        } catch (watchError) {
          logger.warn('ide-panel reveal degraded: watcher host unavailable, watch skipped', {
            path,
            error: String(watchError)
          })
          degraded = { capability: 'watch', reason: String(watchError) }
          opened = true // 语义保留：目标文件可被打开揭示（仅无 fs-event 监听增强）
        }
      }
    }
    const result: IdePanelRevealResult & { degraded?: IdePanelDegraded } = {
      status,
      opened,
      ...(degraded ? { degraded } : {})
    }
    return result
  })

  ipcMain.handle(IpcChannel.IdePanel_GetGateState, async (_event, payload: unknown) => {
    const { root } = parseOrThrow(getGateStateSchema, payload, 'ide-panel:getGateState')
    return gateEvaluator.evaluateNow(root)
  })

  ipcMain.handle(IpcChannel.IdePanel_SessionDiff, async (_event, payload: unknown) => {
    const { sessionId } = parseOrThrow(sessionDiffSchema, payload, 'ide-panel:sessionDiff')
    try {
      // F21 R11 G-C2（#7-A3）：经缓存包装（fs 标脏 + TTL 60s + LRU——零契约：载荷/响应形状不变）
      const result: IdePanelSessionDiffResult = await sessionDiffCached(sessionId)
      return result
    } catch (error) {
      if (error instanceof BaselineNotFoundError) {
        throw new IdePanelError(IDE_PANEL_ERRORS.NOT_FOUND, `基线清单不存在: ${sessionId}`)
      }
      throw new IdePanelError(IDE_PANEL_ERRORS.IO_ERROR, `比对失败: ${String(error)}`)
    }
  })

  ipcMain.handle(IpcChannel.IdePanel_WatchRoots, async (_event, payload: unknown) => {
    const { roots } = parseOrThrow(watchRootsSchema, payload, 'ide-panel:watchRoots')
    for (const root of roots) {
      try {
        const snap = await stat(root)
        if (!snap.isDirectory()) {
          throw new IdePanelError(IDE_PANEL_ERRORS.NOT_FOUND, `root 不可枚举: ${root}`)
        }
      } catch (error) {
        if (error instanceof IdePanelError) throw error
        if (errnoCode(error) === 'ENOENT' || errnoCode(error) === 'ENOTDIR') {
          throw new IdePanelError(IDE_PANEL_ERRORS.NOT_FOUND, `root 不可枚举: ${root}`)
        }
        throw new IdePanelError(IDE_PANEL_ERRORS.IO_ERROR, `root 访问失败: ${String(error)}`)
      }
    }
    for (const root of roots) await idePanelService.watchRoot(root)
    // 幂等对账：返回调用后全量监听清单（gate 轮询兜底随 tracked root 生效）
    const result: IdePanelWatchRootsResult = { watching: idePanelService.listWatchedRoots() }
    return result
  })

  ipcMain.handle(IpcChannel.IdePanel_UnwatchRoots, async (_event, payload: unknown) => {
    const { roots } = parseOrThrow(unwatchRootsSchema, payload, 'ide-panel:unwatchRoots')
    // 未监听条目幂等忽略（unwatchRoot 对缺失 root 无操作）
    for (const root of roots) await idePanelService.unwatchRoot(root)
    const result: IdePanelWatchRootsResult = { watching: idePanelService.listWatchedRoots() }
    return result
  })

  // ---- F21 M4-B2 人类终端：契约提案 ipc 1.0.0→1.1.0（4 handler + TERMINAL_GONE）--------
  // 治理语义：人类直操面——不经 agent 治理链（见 humanTerminalService 头注 / 变更档第四章）。

  ipcMain.handle(IpcChannel.IdePanel_TerminalSpawn, async (event, payload: unknown) => {
    const input = parseOrThrow(terminalSpawnSchema, payload, 'ide-panel:terminal-spawn')
    const ownerWebContentsId = event?.sender?.id ?? -1
    try {
      return humanTerminalService.spawn(ownerWebContentsId, input)
    } catch (error) {
      if (error instanceof HumanTerminalLimitError || error instanceof HumanTerminalInvalidCwdError) {
        throw new IdePanelError(IDE_PANEL_ERRORS.INVALID_PAYLOAD, error.message)
      }
      throw new IdePanelError(IDE_PANEL_ERRORS.IO_ERROR, `终端创建失败: ${String(error)}`)
    }
  })

  ipcMain.handle(IpcChannel.IdePanel_TerminalWrite, async (_event, payload: unknown) => {
    const { terminal_id, data } = parseOrThrow(terminalWriteSchema, payload, 'ide-panel:terminal-write')
    try {
      humanTerminalService.write(terminal_id, data)
    } catch (error) {
      if (error instanceof HumanTerminalGoneError) {
        throw new IdePanelError(IDE_PANEL_ERRORS.TERMINAL_GONE, error.message)
      }
      throw new IdePanelError(IDE_PANEL_ERRORS.IO_ERROR, `终端写入失败: ${String(error)}`)
    }
    return { applied: true }
  })

  ipcMain.handle(IpcChannel.IdePanel_TerminalResize, async (_event, payload: unknown) => {
    const { terminal_id, cols, rows } = parseOrThrow(terminalResizeSchema, payload, 'ide-panel:terminal-resize')
    try {
      humanTerminalService.resize(terminal_id, cols, rows)
    } catch (error) {
      if (error instanceof HumanTerminalGoneError) {
        throw new IdePanelError(IDE_PANEL_ERRORS.TERMINAL_GONE, error.message)
      }
      throw new IdePanelError(IDE_PANEL_ERRORS.IO_ERROR, `终端 resize 失败: ${String(error)}`)
    }
    return { applied: true }
  })

  ipcMain.handle(IpcChannel.IdePanel_TerminalKill, async (_event, payload: unknown) => {
    const { terminal_id } = parseOrThrow(terminalKillSchema, payload, 'ide-panel:terminal-kill')
    // 幂等：已不存在 → { killed: false }（关闭可重复触发——契约 §3.5）
    return { killed: humanTerminalService.kill(terminal_id) }
  })

  // ---- 2026-12-05 IDE 文件复制/粘贴（字面量通道 'ide-panel:file-copy'，组级契约冻结）------
  // 拷贝实体到 destDir：门控（evaluateForPath）→ 目标范围（watched∪tracked，皆空 warn 允许）
  // → 逐源校验 + 冲突改名 + fs.cp/copyFile。FileCopyError 映射为 IdePanelError（保留 code）。
  ipcMain.handle('ide-panel:file-copy', async (_event, payload: unknown) => {
    const { sources, destDir } = parseOrThrow(fileCopySchema, payload, 'ide-panel:file-copy')
    try {
      const copied = await copyEntries({
        sources,
        destDir,
        watchedRoots: idePanelService.listWatchedRoots(),
        trackedRoots: gateEvaluator.trackedRoots(),
        evaluateGate: (path) => gateEvaluator.evaluateForPath(path),
        warn: (message, meta) => logger.warn(message, meta)
      })
      return { copied }
    } catch (error) {
      if (error instanceof FileCopyError) throw new IdePanelError(error.code, error.message)
      if (error instanceof IdePanelError) throw error
      throw new IdePanelError(IDE_PANEL_ERRORS.IO_ERROR, `复制失败: ${String(error)}`)
    }
  })
}
