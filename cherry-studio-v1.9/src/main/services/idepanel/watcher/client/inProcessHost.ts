/**
 * inProcessHost.ts——I2 进程内假身（cherry 主进程侧，G-4；增强C §C2.2
 * client/inProcessHost「组合既有 chokidar 路径，B3 seam 用」）。
 *
 * 口径（D2）：复用 cherry 既有进程内路径——把原 IdePanelService（E-C1 装配巨石）
 * 的 chokidar 装配 + createFsEventPipeline 管道整体搬入本文件，使既有 192 项行为等价。
 * - 幂等：watchers Map 保证「重复 watch 同 root 不重复实例化 chokidar」；
 * - 帧出口：pipeline 产帧 → onFrame 订阅集合（IdePanelService 订阅后再经
 *   emitIdePanelPush 分发到 renderer + onFrameEmitted 监听者，E6 聚合器旁路）；
 * - seed/expectWrite：进程内等价——均以磁盘现值重建指纹基线（readFile 首载 =
 *   seed；saveFile 前后 = expectWrite）。「预期写窗口」语义的真身在模块9
 *   host/pipeline guard（G-5 子进程侧接线），本轮主进程侧不复制窗口逻辑。
 *
 * 未换模块9 Debouncer（D2 可选项否决）：签名差异（OV-4 适配债务）会污染既有
 * idePanelBridge 断言面——延至 G-5 与 pipeline 全链接线一并处置（变更文档登记）。
 *
 * 依赖方向（C2.8）：本文件属 client/，只组合 cherry idepanel 内部件
 * （../fileViewGuard、../idePanelBridge、../treeList）+ chokidar；不 import 模块9
 * host/ 内部实现（守 host↔client 仅 MessagePort 纪律）。
 */
import chokidar, { type FSWatcher } from 'chokidar'
import type { FsEventFrame } from '@watcher-host'

import { createFsEventPipeline, type FsEventPipeline } from '../../idePanelBridge'
import { FileViewGuard } from '../../fileViewGuard'
import { TREE_IGNORED_DIRS } from '../../treeList'
import type { WatcherHealthEvent, WatcherHost } from './watcherHost'

export interface InProcessHostDeps {
  /** 注入指纹闸门（缺省自建；测试可注入以观测 seed/expectWrite 行为）。 */
  guard?: FileViewGuard
}

/** 进程内宿主：I2 实现 + 测试兼容访问面 `guard`（非生产接口，见下）。 */
export interface InProcessHost extends WatcherHost {
  /**
   * 测试兼容访问面（非生产接口）：面板 readFile/saveFile 的指纹闸门实例。
   * 既有 idePanelIpc.test.ts「saveFile 后闸门指纹一致→零重建」断言经此访问。
   */
  readonly guard: FileViewGuard
}

export function createInProcessHost(deps: InProcessHostDeps = {}): InProcessHost {
  const guard = deps.guard ?? new FileViewGuard()
  const watchers = new Map<string, FSWatcher>()
  const pipelines = new Map<string, FsEventPipeline>()
  const frameSubs = new Set<(frame: FsEventFrame) => void>()
  /** F7 §七：进程内假身无子进程生命周期 → 健康事件订阅可达但零发射（kill-switch 形态）。 */
  const healthSubs = new Set<(event: WatcherHealthEvent) => void>()

  const emitFrame = (frame: FsEventFrame): void => {
    for (const cb of frameSubs) cb(frame)
  }

  return {
    guard,

    async watchRoots(roots: readonly string[]): Promise<readonly string[]> {
      for (const root of roots) {
        if (watchers.has(root)) continue // 幂等：已监听不重复实例化
        const pipeline = createFsEventPipeline(guard, emitFrame)
        const watcher = chokidar.watch(root, {
          ignored: [...TREE_IGNORED_DIRS].map((name) => `**/${name}/**`),
          ignoreInitial: true,
          awaitWriteFinish: false
        })
        watcher
          .on('add', (path) => pipeline.onRawEvent({ root, path: path.replaceAll('\\', '/'), kind: 'add' }))
          .on('change', (path) => pipeline.onRawEvent({ root, path: path.replaceAll('\\', '/'), kind: 'change' }))
          .on('unlink', (path) => pipeline.onRawEvent({ root, path: path.replaceAll('\\', '/'), kind: 'unlink' }))
        watchers.set(root, watcher)
        pipelines.set(root, pipeline)
      }
      return [...watchers.keys()]
    },

    async unwatchRoots(roots: readonly string[]): Promise<readonly string[]> {
      for (const root of roots) {
        const watcher = watchers.get(root)
        if (watcher) void watcher.close()
        watchers.delete(root)
        pipelines.get(root)?.dispose()
        pipelines.delete(root)
      }
      return [...watchers.keys()]
    },

    onFrame(cb: (frame: FsEventFrame) => void): void {
      frameSubs.add(cb)
    },

    onHealth(cb: (event: WatcherHealthEvent) => void): void {
      // 进程内假身无子进程生命周期（无 fork/退避/看门狗）→ 无健康/降级事件可发射。
      // 订阅面保持可达（与 I2 双形态同接口），kill-switch 形态下降级可见性天然为静默。
      healthSubs.add(cb)
    },

    seedFingerprint(path: string): Promise<void> {
      // readFile 首载：建指纹基线（>2MB 走 stat-only 档，语义见 fileViewGuard）。
      return guard.seedFingerprint(path).then(() => undefined)
    },

    expectWrite(path: string): Promise<void> {
      // saveFile 前登记：进程内等价 = 以写后磁盘重建基线（吸收面板自身写事件）。
      return guard.seedFingerprint(path).then(() => undefined)
    },

    async dispose(): Promise<void> {
      // 同步清容器（未 await 调用时复位即时生效）→ 异步关 watcher。
      const closing = [...watchers.values()]
      watchers.clear()
      for (const pipeline of pipelines.values()) pipeline.dispose()
      pipelines.clear()
      for (const watcher of closing) await watcher.close().catch(() => undefined)
    }
  }
}
