/**
 * utilityProcessHost.ts——I2 跨进程真身（cherry 主进程侧，G-4；D4 口径）。
 *
 * 包装既有 watcherHostClient.ts 的 WatcherHostClient：
 * - watchRoots/unwatchRoots：调 client 同名方法（client 现返回 Promise<void>）——
 *   本地维护 `desiredRoots` 集合以返回 watching 全量（该集合在 **G-5 升级为
 *   stateMirror**（崩溃恢复 replay），本轮仅承载返回语义，显式登记）；
 * - onFrame：client 的 events.onFrames 订阅；
 * - seedFingerprint/expectWrite：经协议发 `seed-fingerprint`/`expect-write` 控制
 *   消息（复用 sendControl 的 ack 等待/ACK_TIMEOUT_MS）；失败显式 log 不静默。
 *   两路失败语义分叉（T9-A.6b）：seedFingerprint 失败 **rethrow 透传**——readFile 首载
 *   依赖 idePanelIpc 降级 catch 产出 degraded 标记 + warn 锚行（A.5 MDLT 判据2/3）；
 *   expectWrite 失败吞掉不抛——saveFile 写盘成功在 expectWrite 之前且无降级分支，
 *   透传会把已写盘成功反转为 IO_ERROR；
 * - dispose：client.stop()（幂等）。
 *
 * 依赖纪律（D4）：**不 import 模块9 host/ 内部实现**——只经 '@watcher-host'
 * shared 投影 + MessagePort 消息协议（host↔client 仅 MessagePort）。
 *
 * 生产选型：createWatcherHostFromEnv() 缺省仍 InProcessHost；生产切本实现 = G-5。
 */
import type { FsEventFrame } from '@watcher-host'

import type { WatcherHealthEvent, WatcherHost } from './watcherHost'
import { WatcherHostClient, type WatcherHostClientOptions } from './watcherHostClient'

export interface UtilityProcessHostDeps {
  lifecycle?: WatcherHostClientOptions['lifecycle']
  config?: WatcherHostClientOptions['config']
  /** 对账/时间线日志 sink（缺省 console.log；G-5 接线 LoggerService）。 */
  log?: (line: string) => void
  /** 是否自动 start（缺省 true；测试可显式控制装配时序）。 */
  autoStart?: boolean
}

export function createUtilityProcessHost(deps: UtilityProcessHostDeps = {}): WatcherHost {
  const frameSubs = new Set<(frame: FsEventFrame) => void>()
  /** F7 §七 降级可见性：宿主健康/降级事件订阅集合（add-only，与帧出口并列）。 */
  const healthSubs = new Set<(event: WatcherHealthEvent) => void>()
  /** 日志 sink 缺省 console.log（GN-004 OV-2：失败必须显式留痕，不静默吞）。 */
  const log = deps.log ?? ((line: string) => console.log(line))
  // G-5：desiredRoots 收敛到 WatcherHostClient 的 stateMirror（唯一真相源，
  // 崩溃恢复 replay 依据）；本文件不再自持第二份 roots 状态。
  let disposed = false
  /** 降级标志：BACKOFF/QUIESCED/STOPPED 后回到 RUNNING → 归一为 recovered（首次健康启动不误报）。 */
  let degraded = false

  const emitHealth = (event: WatcherHealthEvent): void => {
    for (const cb of healthSubs) cb(event)
  }

  const client = new WatcherHostClient(
    {
      onFrames: (frames) => {
        for (const frame of frames) for (const cb of frameSubs) cb(frame)
      },
      // H1 修复：生产装配此前只接 onFrames/log，onStateChange/onFault 两事件面无人订阅
      // → 降级态在此层被丢弃（死寂）。此处归一为单一「watcher 健康/降级事件」经 onHealth 上抛。
      onStateChange: (state) => {
        const atMs = Date.now()
        if (state === 'RUNNING') {
          // 健康启动（degraded=false）不产噪条目；仅「曾降级」后归一出 recovered。
          if (degraded) {
            degraded = false
            emitHealth({ state, kind: 'recovered', atMs })
          }
          return
        }
        if (state === 'BACKOFF' || state === 'QUIESCED' || state === 'STOPPED') degraded = true
        emitHealth({ state, kind: 'state-change', atMs })
      },
      onFault: (payload) => {
        degraded = true
        emitHealth({
          state: client.state,
          kind: 'fault',
          // 五 kind 子类型透传（不丢病因）：detail 缺省时以子类型兜底。
          detail: payload.detail ? `${payload.kind}: ${payload.detail}` : payload.kind,
          atMs: payload.atMs
        })
      },
      log
    },
    { lifecycle: deps.lifecycle, config: deps.config }
  )

  if (deps.autoStart !== false) client.start()

  return {
    async watchRoots(roots: readonly string[]): Promise<readonly string[]> {
      if (disposed) throw new Error('[utilityProcessHost] 已 dispose，拒绝 watchRoots（fail-visible）')
      await client.watchRoots([...roots])
      return client.desiredRoots
    },

    async unwatchRoots(roots: readonly string[]): Promise<readonly string[]> {
      if (disposed) throw new Error('[utilityProcessHost] 已 dispose，拒绝 unwatchRoots（fail-visible）')
      await client.unwatchRoots([...roots])
      return client.desiredRoots
    },

    onFrame(cb: (frame: FsEventFrame) => void): void {
      frameSubs.add(cb)
    },

    onHealth(cb: (event: WatcherHealthEvent) => void): void {
      healthSubs.add(cb)
    },

    /** f9-blackbox #23（2026-09-18 人类授权 add-only）：宿主健康只读快照，委托 client。 */
    getHealthSnapshot() {
      return client.healthSnapshot
    },

    seedFingerprint(path: string): void | Promise<void> {
      if (disposed) return
      // T9-A.6b 修复（A.5 MDLT 判据2/3 红）：log 留痕后 rethrow——失败必须可透传到
      // idePanelIpc readFile 的降级 catch（degraded={capability:'fingerprint-seed'} +
      // warn 锚行）；此前吞掉 rejection 使降级路径在生产层断裂（假闭合面）。
      return client.seedFingerprint(path).catch((e) => {
        log(`[utilityProcessHost] seed-fingerprint 失败（不静默）：${String(e)}`)
        throw e
      })
    },

    expectWrite(path: string): void | Promise<void> {
      if (disposed) return
      return client.expectWrite(path).catch((e) => {
        log(`[utilityProcessHost] expect-write 失败（不静默）：${String(e)}`)
      })
    },

    async dispose(): Promise<void> {
      if (disposed) return
      disposed = true
      await client.stop()
    }
  }
}
