/**
 * fsWatchAdapter.ts——fs.watch recursive 降级引擎（I1 EngineAdapter 实现②；
 * 增强B B1.2 承诺契约的落地形态）。
 *
 * 契约面（B1.2 不保证清单的 JS 层补齐）：
 * - F-1：eventType='rename' 不区分 add/unlink → 惰性 stat 解析（存在=add，
 *   ENOENT=unlink；竞态由电平收敛吸收）；
 * - F-2：溢出无显式 err 信号、filename 可为 null → null 事件计为疑溢出
 *   诊断（onFault engine-overflow），丢事件防线 = 复验地板（G-5 接线）；
 * - F-3：一切原始事件进 JS 线程早退过滤——shouldIgnoreEarlyExit O(1) 段集
 *   （与主引擎同一 matcher，ignoreRules.ts 单真相源）；
 * - F-4：filename 为相对路径 → 拼 root + normalizePath 归一；
 * - F-5：风暴期帧率劣于 parcel → 由子进程内 Debouncer（clocks.DEBOUNCE_MS）
 *   吸收（Debouncer 装配在 pipeline 层，G-5 接线；本适配器只保帧语义正确）。
 *
 * 无 ignorePaths/glob 概念（fs.watch 无过滤配置）——no-glob 裁决天然成立；
 * 长路径：fs.watch 回调相对路径不触 MAX_PATH（路径归一为纯字符串操作）。
 */
import { watch, type FSWatcher } from 'node:fs'
import { stat } from 'node:fs/promises'

import { shouldIgnoreEarlyExit } from '../../shared/ignoreRules'
import { normalizePath } from '../../shared/pathNorm'
import { noOpProbe, type PerfProbe } from '../../shared/perfProbe'
import type { ConfigPayload, FsEventFrame } from '../../shared/protocol'
import type { EngineAdapter, EngineFault, EngineSelfCheckResult } from './engineAdapter'
import { runEngineSelfCheck } from './engineSelfCheck'

export interface FsWatchAdapterOptions {
  probe?: PerfProbe
  onFault?: (fault: EngineFault) => void
  now?: () => number
}

interface WatchRecord {
  root: string
  watcher: FSWatcher
}

export class FsWatchAdapter implements EngineAdapter {
  private readonly watches = new Map<string, WatchRecord>()
  private listener: ((frames: FsEventFrame[]) => void) | null = null
  private closed = false
  private readonly probe: PerfProbe
  private readonly onFault: (fault: EngineFault) => void
  private readonly now: () => number

  constructor(options: FsWatchAdapterOptions = {}) {
    this.probe = options.probe ?? noOpProbe
    this.onFault = options.onFault ?? (() => {})
    this.now = options.now ?? (() => Date.now())
  }

  /** 启动 + 行为侧自检（哨兵写入 → 首事件回环；fs.watch 无 ready 语义）。 */
  async start(_config: Required<ConfigPayload>): Promise<EngineSelfCheckResult> {
    return runEngineSelfCheck('fs-watch-recursive', (dir, onFirstEvent) => {
      const w = watch(dir, { recursive: true }, () => onFirstEvent())
      return Promise.resolve(async () => {
        w.close()
      })
    }, this.now)
  }

  /** 增监听（幂等；fs.watch 挂载同步返回句柄，无单飞队列必要——无 #259 面）。 */
  watchRoots(roots: string[]): void {
    for (const root of roots) {
      const key = normalizePath(root)
      if (this.closed || this.watches.has(key)) continue
      const watcher = watch(key, { recursive: true }, (eventType, filename) =>
        this.onFsEvent(key, eventType, filename)
      )
      watcher.on('error', (e) => {
        this.onFault({ kind: 'engine-overflow', detail: `fs.watch error（root=${key}）：${String(e)}` })
      })
      this.watches.set(key, { root: key, watcher })
    }
  }

  unwatchRoots(roots: string[]): void {
    for (const root of roots) {
      const key = normalizePath(root)
      const rec = this.watches.get(key)
      if (!rec) continue // 幂等：未监听忽略
      this.watches.delete(key)
      rec.watcher.close()
    }
  }

  getWatchedRoots(): string[] {
    return [...this.watches.keys()]
  }

  onFrames(listener: (frames: FsEventFrame[]) => void): void {
    this.listener = listener
  }

  /** 关停：先 close 全部 watcher（unwatchAll）再清状态；幂等。 */
  close(): Promise<void> {
    if (this.closed) return Promise.resolve()
    this.closed = true
    for (const [, rec] of this.watches) {
      try {
        rec.watcher.close()
      } catch (e) {
        this.onFault({ kind: 'callback-exception', detail: `close 期 watcher.close 异常：${String(e)}` })
      }
    }
    this.watches.clear()
    this.listener = null
    return Promise.resolve()
  }

  /** 装配/测试观测面（fs.watch 无异步挂载——恒已落停）。 */
  settled(): Promise<void> {
    return Promise.resolve()
  }

  // -------------------------------------------------------------------------
  // 内部
  // -------------------------------------------------------------------------

  private onFsEvent(root: string, eventType: string, filename: string | null): void {
    this.probe.mark('t0_engine')
    if (filename === null) {
      // F-2：filename null = 疑溢出（无显式信号形态），诊断上报，复验地板兜底
      this.onFault({ kind: 'engine-overflow', detail: `fs.watch filename=null（疑缓冲溢出，F-2 无显式信号）：root=${root}` })
      return
    }
    const abs = normalizePath(`${root}/${String(filename)}`)
    if (shouldIgnoreEarlyExit(abs)) return // F-3 JS 早退
    if (eventType === 'change') {
      this.emit([{ root, path: abs, kind: 'change' }])
      return
    }
    // F-1：rename → 惰性 stat 解析（存在=add / ENOENT=unlink）
    void this.resolveRenameKind(root, abs)
  }

  private async resolveRenameKind(root: string, abs: string): Promise<void> {
    try {
      await stat(abs)
      this.emit([{ root, path: abs, kind: 'add' }])
    } catch (e) {
      if ((e as NodeJS.ErrnoException).code === 'ENOENT') {
        this.emit([{ root, path: abs, kind: 'unlink' }])
      } else {
        this.onFault({ kind: 'callback-exception', detail: `rename stat 解析异常（path=${abs}）：${String(e)}` })
      }
    }
  }

  private emit(frames: FsEventFrame[]): void {
    if (this.closed) return
    try {
      this.listener?.(frames)
    } catch (e) {
      // 引擎出口纪律与 S-B7 同构：listener 异常不得炸引擎线程
      try {
        this.onFault({ kind: 'callback-exception', detail: `帧回调异常已收编：${String(e)}` })
      } catch {
        // 故障出口异常吞没
      }
    }
  }
}
