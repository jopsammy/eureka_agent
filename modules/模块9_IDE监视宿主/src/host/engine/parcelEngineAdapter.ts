/**
 * parcelEngineAdapter.ts——@parcel/watcher@2.5.6 主引擎（I1 EngineAdapter 实现①，
 * G-3a 真身；G-2 = StubEngine 占位）。
 *
 * 硬要求落点（V1 三项裁决 + 增强B 机制级修正）：
 * - N-10 backend 单点（按平台）：subscribe 配置 backend 消费
 *   backendPin.resolveWatcherBackend()（win32=windows / darwin=fs-events /
 *   linux=inotify；未知回落 inotify），禁止字面量直写；
 * - V1① no-glob：subscribe 配置零 glob 字段——ignore 只放绝对路径（wrapper.js
 *   isGlob 分类下绝对路径走 ignorePaths 精确前缀分支，不进 std::regex，#250
 *   崩溃面整体不触达）；过滤语义由 shared/ignoreRules.ts JS 早退 matcher 承担；
 * - V1② 路径形态接缝（watcherPlatform.ts）：订阅 root 入引擎走 toEngineRootPath；
 *   事件出引擎走 stripEngineRootPath；ignorePaths 条目走 joinEnginePath——
 *   win32 下与改前逐字同形（`\\?\` 前缀 + 反斜杠 + 出引擎剥前缀归一化），
 *   posix 下自动切换为正斜杠无前缀（「入引擎形态 / 出引擎无前缀·归一」）；
 * - V1③ 混合过滤：IGNORE_DIR_NAMES 七个位置固定目录以「prefixedRoot\目录名」
 *   绝对路径走引擎级 ignorePaths（同形前缀是硬约束——G-3a 前置实证
 *   ignorepaths_longpath_report.json：条目不带前缀则 C++ 前缀比较永不命中，
 *   过滤静默失效）；文件模式（**\/\*.asar）与嵌套出现留 JS matcher；
 * - S-B7/N-12：进 napi 边界的事件回调整体 try-catch 收编——异常吞转
 *   onFault(callback-exception)，绝不上抛（上抛 = napi_fatal_exception 进程致命）；
 * - N-1：err 回调 "Buffer overflow" → 立即 resubscribe + onFault(engine-overflow)；
 * - N-11：subscribe/unsubscribe 全部经单飞串行队列（#259 数据竞争触发面消除）；
 * - N-13：close 先 unwatchAll 再释放（队列 drain → 逐个 unsubscribe → 清状态）。
 */
import { createRequire } from 'node:module'

import * as parcelWatcher from '@parcel/watcher'

import { IGNORE_DIR_NAMES, shouldIgnoreEarlyExit } from '../../shared/ignoreRules'
import { normalizePath } from '../../shared/pathNorm'
import { noOpProbe, type PerfProbe } from '../../shared/perfProbe'
import type { ConfigPayload, FsEventFrame } from '../../shared/protocol'
import { resolveWatcherBackend } from './backendPin'
import type { EngineAdapter, EngineFault, EngineSelfCheckResult } from './engineAdapter'
import { runEngineSelfCheck } from './engineSelfCheck'
import { joinEnginePath, stripEngineRootPath, toEngineRootPath } from './watcherPlatform'

export interface ParcelEngineAdapterOptions {
  /** 注入式探针（t0_engine 打点 = 事件回调首行；生产缺省 noOp）。 */
  probe?: PerfProbe
  /** 故障出口（runtime 侧转 fault-report；缺省丢弃 = fail-silent 不允许，装配层必接）。 */
  onFault?: (fault: EngineFault) => void
  /** 时钟注入（测试可控）。 */
  now?: () => number
  /** asar 自检注入：原生 .node 的解析路径来源（测试替换为伪 asar 路径）。 */
  resolveNativePath?: () => string
}

/** 平台原生包名（@parcel/watcher-<platform>-<arch>；win32 主目标，公式保持通用）。 */
function platformPackageName(): string {
  return `@parcel/watcher-${process.platform}-${process.arch}`
}

/**
 * 默认原生路径解析：经包入口上下文解析平台包（pnpm/npm 布局均可达）。
 * 解析失败按 fail-visible 处理——返回入口路径兜底，让调用方拿到可诊断文本。
 */
function defaultResolveNativePath(): string {
  const bases: string[] = []
  if (typeof process.argv[1] === 'string') bases.push(process.argv[1])
  bases.push(process.cwd() + '/noop.js')
  let lastErr: unknown = null
  for (const base of bases) {
    try {
      const req = createRequire(base)
      const entry = req.resolve('@parcel/watcher')
      try {
        return createRequire(entry).resolve(platformPackageName())
      } catch {
        return entry // 平台包不可解析时退到包入口（自检仍可判 asar 归属）
      }
    } catch (e) {
      lastErr = e
    }
  }
  throw lastErr instanceof Error ? lastErr : new Error(String(lastErr))
}

/** asar 归属判定：路径命中 '<name>.asar/' 段 = asar 包内（'.asar.unpacked/' 不算）。 */
export function isInsideAsar(p: string): boolean {
  return /\.asar[\\/]/.test(p)
}

interface SubscriptionRecord {
  /** 入引擎形态（watcherPlatform.toEngineRootPath：win32=`\\?\` 前缀+反斜杠；posix=正斜杠无前缀）。 */
  dir: string
  sub: parcelWatcher.AsyncSubscription
}

export class ParcelEngineAdapter implements EngineAdapter {
  private readonly subs = new Map<string, SubscriptionRecord>()
  private readonly pending = new Map<string, Promise<void>>()
  private queue: Promise<void> = Promise.resolve()
  private listener: ((frames: FsEventFrame[]) => void) | null = null
  private closed = false
  private readonly probe: PerfProbe
  private readonly onFault: (fault: EngineFault) => void
  private readonly now: () => number
  private readonly resolveNativePath: () => string

  constructor(options: ParcelEngineAdapterOptions = {}) {
    this.probe = options.probe ?? noOpProbe
    this.onFault = options.onFault ?? (() => {})
    this.now = options.now ?? (() => Date.now())
    this.resolveNativePath = options.resolveNativePath ?? defaultResolveNativePath
  }

  /**
   * 启动：①asar 自检（原生 .node 不得从 asar 包内加载——P-5 已证 fork asar 内
   * 入口可行但原生模块须 unpack；失败 fail-visible：ok=false + detail，不抛裸
   * 异常）→ ②行为侧自检（真实订阅 + 哨兵事件回环，scanMs 打点）。
   */
  async start(_config: Required<ConfigPayload>): Promise<EngineSelfCheckResult> {
    const asarProblem = this.checkNativeUnpacked()
    if (asarProblem !== null) {
      return { backend: 'parcel-windows', ok: false, scanMs: 0, detail: asarProblem }
    }
    return runEngineSelfCheck(
      'parcel-windows',
      (dir, onFirstEvent) => this.subscribeRaw(dir, onFirstEvent),
      this.now
    )
  }

  watchRoots(roots: string[]): void {
    for (const root of roots) {
      const key = normalizePath(root)
      if (this.closed || this.subs.has(key) || this.pending.has(key)) continue
      const op = this.enqueue(async () => {
        if (this.closed || this.subs.has(key)) return
        const rec = await this.subscribeRoot(key)
        if (this.closed) {
          // close 抢先在途：到手的订阅立即自拆，不得残留（N-13 退出期干净）
          await rec.sub.unsubscribe()
          return
        }
        this.subs.set(key, rec)
      })
      this.pending.set(key, op)
      void op.finally(() => this.pending.delete(key))
    }
  }

  unwatchRoots(roots: string[]): void {
    for (const root of roots) {
      const key = normalizePath(root)
      if (!this.subs.has(key) && !this.pending.has(key)) continue // 幂等：未监听忽略
      void this.enqueue(async () => {
        await this.pending.get(key)?.catch(() => undefined)
        const rec = this.subs.get(key)
        if (!rec) return
        this.subs.delete(key)
        await rec.sub.unsubscribe()
      })
    }
  }

  getWatchedRoots(): string[] {
    return [...this.subs.keys()]
  }

  onFrames(listener: (frames: FsEventFrame[]) => void): void {
    this.listener = listener
  }

  /** 关停（N-13）：等在途 → 逐个 unsubscribe → 清状态；幂等。 */
  async close(): Promise<void> {
    if (this.closed) return
    this.closed = true
    await this.settled()
    for (const [, rec] of this.subs) {
      try {
        await rec.sub.unsubscribe()
      } catch (e) {
        this.onFault({ kind: 'callback-exception', detail: `close 期 unsubscribe 异常：${String(e)}` })
      }
    }
    this.subs.clear()
    this.listener = null
  }

  /** 装配/测试观测面：全部在途 subscribe/unsubscribe 落停。 */
  async settled(): Promise<void> {
    await this.queue
    await Promise.all([...this.pending.values()].map((p) => p.catch(() => undefined)))
    await this.queue
  }

  // -------------------------------------------------------------------------
  // 内部
  // -------------------------------------------------------------------------

  /** N-11 单飞串行队列：一切 subscribe/unsubscribe 经此链（#259 触发面消除）。 */
  private enqueue(op: () => Promise<void>): Promise<void> {
    const run = this.queue.then(op)
    this.queue = run.catch(() => undefined)
    return run
  }

  /** 引擎级 ignorePaths：固定目录以「引擎形态 root+分隔符+目录名」绝对路径下发（同形前缀硬约束；分隔符按平台）。 */
  private engineIgnorePaths(engineDir: string): string[] {
    return [...IGNORE_DIR_NAMES].map((name) => joinEnginePath(engineDir, name))
  }

  /** 真实订阅（生产唯一路径；自检回路同路径复用）。 */
  private async subscribeRoot(key: string): Promise<SubscriptionRecord> {
    const dir = toEngineRootPath(key) // 入引擎形态（平台接缝；win32=`\\?\` 前缀）
    const sub = await parcelWatcher.subscribe(
      dir,
      (err, events) => this.onParcelEvents(key, err, events),
      { backend: resolveWatcherBackend(), ignore: this.engineIgnorePaths(dir) }
    )
    return { dir, sub }
  }

  /** 自检回路入口：与生产同形（入引擎形态 + ignorePaths + backend 单点 + no-glob）。 */
  private async subscribeRaw(dir: string, onFirstEvent: () => void): Promise<() => Promise<void>> {
    const prefixed = toEngineRootPath(dir) // 入引擎形态（平台接缝；win32=`\\?\` 前缀）
    const sub = await parcelWatcher.subscribe(prefixed, () => onFirstEvent(), {
      backend: resolveWatcherBackend(),
      ignore: this.engineIgnorePaths(prefixed)
    })
    return () => sub.unsubscribe()
  }

  /**
   * 事件回调（S-B7：整体 try-catch——此函数经 napi TSFN 被原生线程触发，
   * 任何上抛 = napi_fatal_exception 进程级崩溃，不可 catch）。
   */
  private onParcelEvents(root: string, err: Error | null, events: parcelWatcher.Event[]): void {
    try {
      this.probe.mark('t0_engine')
      if (err) {
        this.onEngineError(root, err)
        return
      }
      const frames: FsEventFrame[] = []
      for (const e of events) {
        // 出引擎剥前缀 + 归一（V1② 出引擎无前缀；平台接缝：win32=剥前缀+normalizePath，posix=normalizePath）
        const path = stripEngineRootPath(String(e.path))
        // V1① no-glob：JS 早退 matcher 承担过滤（文件模式 + 嵌套目录）
        if (shouldIgnoreEarlyExit(path)) continue
        frames.push({ root, path, kind: toFrameKind(e.type) })
      }
      if (frames.length > 0) this.listener?.(frames)
    } catch (e) {
      this.safeFault({ kind: 'callback-exception', detail: `事件回调异常已收编（S-B7）：${String(e)}` })
    }
  }

  /** N-1：溢出 = 订阅已被引擎拆除 → 立即 resubscribe + fault（engine-overflow）。 */
  private onEngineError(root: string, err: Error): void {
    const text = String(err && err.message ? err.message : err)
    if (!/buffer overflow/i.test(text)) {
      this.safeFault({ kind: 'engine-overflow', detail: `引擎 err 回调（非溢出形态）：${text}` })
      return
    }
    this.safeFault({ kind: 'engine-overflow', detail: `Buffer overflow——订阅已被拆除，立即 resubscribe（N-1）：root=${root}` })
    void this.enqueue(async () => {
      if (this.closed) return
      const rec = this.subs.get(root)
      if (rec) {
        this.subs.delete(root)
        await rec.sub.unsubscribe().catch(() => undefined)
      }
      const fresh = await this.subscribeRoot(root)
      if (this.closed) {
        await fresh.sub.unsubscribe().catch(() => undefined)
        return
      }
      this.subs.set(root, fresh)
    })
  }

  /** onFault 自身亦不得抛出（回调边界纪律延伸到故障出口）。 */
  private safeFault(fault: EngineFault): void {
    try {
      this.onFault(fault)
    } catch {
      // 故障出口异常吞没——不允许在 napi 回调边界上抛
    }
  }

  /** asar 自检：原生 .node 必须从非 asar（asarUnpack/extraResources）路径加载。 */
  private checkNativeUnpacked(): string | null {
    let p: string
    try {
      p = this.resolveNativePath()
    } catch (e) {
      return `原生模块路径解析失败：${e instanceof Error ? e.message : String(e)}`
    }
    if (isInsideAsar(p)) {
      return `原生模块命中 asar 包内路径（electron-builder 须配置 asarUnpack/extraResources）：${p}`
    }
    return null
  }
}

/** parcel 事件类型 → 契约 FsEventFrame.kind（create/update/delete → add/change/unlink）。 */
function toFrameKind(t: parcelWatcher.Event['type']): FsEventFrame['kind'] {
  switch (t) {
    case 'create':
      return 'add'
    case 'update':
      return 'change'
    default:
      return 'unlink'
  }
}
