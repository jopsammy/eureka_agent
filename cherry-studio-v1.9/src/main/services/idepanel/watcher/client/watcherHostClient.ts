/**
 * watcherHostClient.ts——宿主薄 facade（cherry 主进程侧，G-2；I2 宿主外观的
 * UtilityProcessHost 实现雏形，G-4 起对 idePanelIpc 暴露）。
 *
 * 职责（v3 §一 WatcherHostClient 行 + 增强B B3.1）：
 * - 收发真编真解（encode/decode 自 '@watcher-host' 契约投影——非法载荷双端拒绝）；
 * - 心跳对账：收 heartbeat → heartbeatLog 格式 in 行 → 回 heartbeat-ack → out 行
 *   （rttMs 打点）；对账日志格式唯一真相源 = 模块9 shared/heartbeatLog.ts；
 * - ack 等待：主→子控制消息（watch-roots/unwatch-roots/config/shutdown）挂起 await
 *   ack，ACK_TIMEOUT_MS 超时 reject（无悬挂 await 是设计约束，schema AckPayload 描述）；
 * - 装配编排：lifecycle 拉起 → spawn 后下发 config（崩溃签名连发后自动切
 *   ignoreMode=js-early-exit，B2.3-R2③）→ 看门狗接管；判挂 → requestRestart；
 * - 方向违例/解码失败显式 log，不静默丢弃。
 *
 * 窗口/阈值常量零本地复制：全部 import 自 '@watcher-host'。
 */
import {
  ACK_TIMEOUT_MS,
  PROTOCOL_VERSION,
  decode,
  encode,
  formatHeartbeatReconcileLine,
  type ConfigPayload,
  type FsEventFrame,
  type HostMessage,
  type HostToMainMessage
} from '@watcher-host'

import { FrameReconciler } from './frameReconciler'
import { HostLifecycle, type HostLifecycleOptions, type HostLifecycleState } from './hostLifecycle'
import { StateMirror } from './stateMirror'
import { HostWatchdog } from './watchdog'

export interface WatcherHostClientEvents {
  /** FsEventFrame 批到达（G-4 起接 idePanelIpc 帧管线）。 */
  onFrames?(frames: FsEventFrame[], seq: number): void
  /** 子进程故障上报（fault-report 五 kind 原样透传）。 */
  onFault?(payload: Extract<HostToMainMessage, { type: 'fault-report' }>['payload']): void
  onStateChange?(state: HostLifecycleState): void
  /** 对账/时间线日志 sink（默认 console.log；G-4 接线 LoggerService）。 */
  log?: (line: string) => void
}

export interface WatcherHostClientOptions {
  lifecycle?: HostLifecycleOptions
  /** 启动装配下发的 config（缺省 = 空对象全默认，schema ConfigPayload 语义）。 */
  config?: ConfigPayload
  now?: () => number
}

interface PendingAck {
  resolve: () => void
  reject: (err: Error) => void
  timer: ReturnType<typeof setTimeout>
}

/**
 * 根路径归一化（1.4.0 E29-β P1-C，生成侧归一化）：统一分隔符为 `/`、盘符小写、
 * 修畸形盘符根（`d:sandbox` → `d:/sandbox`，盘符后缺分隔符）、折叠重复斜杠、去尾部斜杠。
 * 仅用于健康快照投影的字面比较（rootsDiff），**不改 watch-roots 协议载荷语义**。
 */
export function normalizeRoot(root: string): string {
  let r = root.trim().replace(/\\/g, '/')
  r = r.replace(/^([A-Za-z]):(?!\/)/, '$1:/') // 畸形盘符：d:sandbox → d:/sandbox
  r = r.replace(/\/{2,}/g, '/')
  r = r.replace(/^\/([A-Za-z]):\//, (_m, d: string) => `${d.toLowerCase()}:/`)
  r = r.replace(/^([A-Za-z]):/, (_m, d: string) => `${d.toLowerCase()}:`)
  if (r.length > 3 && r.endsWith('/')) r = r.slice(0, -1)
  return r
}

export class WatcherHostClient {
  private readonly lifecycle: HostLifecycle
  private readonly watchdog: HostWatchdog
  private readonly log: (line: string) => void
  private readonly now: () => number
  private readonly baseConfig: ConfigPayload
  private msgSeq = 0
  private childGeneration = -1
  private healthyGeneration = -1
  private pendingAcks = new Map<string, PendingAck>()
  /** 崩溃签名连发后的 ignoreMode 覆盖（B2.3-R2③ 自动切 js-early-exit）。 */
  private ignoreModeOverride: ConfigPayload['ignoreMode'] | undefined
  /** G-5：帧 seq 对账/gap/resync（D5）。 */
  private readonly reconciler: FrameReconciler
  /** G-5：desiredRoots + 指纹镜像（D4/D6）。 */
  private readonly mirror = new StateMirror()

  constructor(
    private readonly events: WatcherHostClientEvents = {},
    opts: WatcherHostClientOptions = {}
  ) {
    this.log = events.log ?? ((line) => console.log(line))
    this.now = opts.now ?? (() => Date.now())
    this.baseConfig = opts.config ?? {}
    this.reconciler = new FrameReconciler({
      onGap: (info) => this.onSeqGap(info.expectedSeq, info.actualSeq)
    })
    this.watchdog = new HostWatchdog({
      onHang: (silenceMs) => {
        this.log(`[host-wd] ts=${new Date(this.now()).toISOString()} HANG silenceMs=${silenceMs}`)
        this.lifecycle.requestRestart('watchdog-hang')
      },
      onRecovered: () => {
        this.log(`[host-wd] ts=${new Date(this.now()).toISOString()} RECOVERED`)
      }
    })
    this.lifecycle = new HostLifecycle(
      {
        onChildSpawn: (child, generation) => this.assembleChild(child, generation),
        onChildExit: () => {
          this.watchdog.stop()
          this.rejectAllPending('child exited')
        },
        onStateChange: (state) => this.events.onStateChange?.(state),
        onCrashSignatureSwitch: (count) => {
          this.ignoreModeOverride = 'js-early-exit'
          this.log(
            `[host-lc] ts=${new Date(this.now()).toISOString()} crash-signature streak=${count} → ignoreMode 自动切 js-early-exit（B2.3-R2③）`
          )
        },
        onTimeline: (line) => this.log(line)
      },
      opts.lifecycle ?? {}
    )
  }

  start(): void {
    this.lifecycle.start()
  }

  /** 优雅停机：发 shutdown（graceMs）→ lifecycle 宽限后 kill 兜底。 */
  async stop(): Promise<void> {
    try {
      await this.sendControl('shutdown', {})
    } catch {
      // 停机路径的 ack 失败不阻断（子进程可能已死）——lifecycle.stop 兜底 kill。
    }
    this.lifecycle.stop()
    this.watchdog.stop()
  }

  watchRoots(roots: string[]): Promise<void> {
    // G-5：ack 后同步 desiredRoots 镜像（崩溃恢复 replay 依据；send 失败不回写）。
    return this.sendControl('watch-roots', { roots }).then(() => this.mirror.addRoots(roots))
  }

  unwatchRoots(roots: string[]): Promise<void> {
    return this.sendControl('unwatch-roots', { roots }).then(() => this.mirror.removeRoots(roots))
  }

  /** G-5：desiredRoots 全量（stateMirror 为唯一真相源）。 */
  get desiredRoots(): string[] {
    return this.mirror.getRoots()
  }

  /**
   * 面板打开文件（readFile 首载）：经协议下发 seed-fingerprint（1.1.0 新增，
   * 载荷 { path }）——宿主建指纹基线 + 纳入复验兴趣集。ack 等待沿用 sendControl。
   */
  seedFingerprint(path: string): Promise<void> {
    return this.sendControl('seed-fingerprint', { path })
  }

  /**
   * 面板自身写盘（saveFile）前：经协议下发 expect-write（1.1.0 新增，载荷 { path }）
   * ——宿主登记预期写窗口（窗口内首 fs-event 被吸收，不造成重建回环）。
   */
  expectWrite(path: string): Promise<void> {
    return this.sendControl('expect-write', { path })
  }

  /** 运行期 config 整体重发（幂等覆盖语义，schema ConfigPayload 描述）。 */
  sendConfig(config: ConfigPayload): Promise<void> {
    return this.sendControl('config', config)
  }

  get state(): HostLifecycleState {
    return this.lifecycle.currentState
  }

  /** f9-blackbox #23（2026-09-18 人类授权 add-only）：末次心跳载荷缓存（健康快照数据源）。 */
  private lastHeartbeatPayload: { seq: number; rssBytes: number; watchedRoots: readonly string[]; lastFrameSeq: number } | null =
    null

  /**
   * f9-blackbox #23（add-only）：宿主健康只读快照——生命周期 + 看门狗 + 末次心跳 +
   * 期望根（1.3.0 E29-α P0-B 增 desiredRoots：mirror 只读投影，零行为变更——
   * 写论证 = 设计档 §1.6 #5「已采集被拦截在导出之外」，本批以最小 add-only 放出）。
   * 黑盒 WCH-HEARTBEAT 探针读取面；只读，零行为变更。
   */
  get healthSnapshot(): import('./watcherHost').WatcherHostHealthSnapshot {
    // 1.4.0（E29-β P1-C）：desired/watched 双方归一化后字面比较 → rootsDiff；
    // 畸形根（d:sandbox）在生成侧归一化，分隔符形态差不再造成假差异（E29-α §5.1 实测）。
    const desired = this.mirror.getRoots().map(normalizeRoot)
    const watched = this.lastHeartbeatPayload !== null ? this.lastHeartbeatPayload.watchedRoots.map(normalizeRoot) : null
    const rootsDiff =
      watched === null
        ? null
        : {
            missing: desired.filter((r) => !watched.includes(r)),
            extra: watched.filter((r) => !desired.includes(r))
          }
    return {
      state: this.lifecycle.currentState,
      isHung: this.watchdog.isHung,
      lastHeartbeatAtMs: this.watchdog.lastHeartbeatAtMs,
      lastHeartbeat:
        this.lastHeartbeatPayload !== null
          ? { ...this.lastHeartbeatPayload, watchedRoots: watched ?? this.lastHeartbeatPayload.watchedRoots }
          : null,
      desiredRoots: desired,
      rootsDiff
    }
  }

  // -------------------------------------------------------------------------

  /** spawn 后装配：登记消息监听 + 看门狗起表 + config 下发（含崩溃签名切换覆盖）。 */
  private assembleChild(child: import('./hostLifecycle').HostChildHandle, generation: number): void {
    this.childGeneration = generation
    child.on('message', (raw) => this.onChildMessage(raw))
    this.watchdog.start()
    const config: ConfigPayload = { ...this.baseConfig, ...(this.ignoreModeOverride ? { ignoreMode: this.ignoreModeOverride } : {}) }
    this.sendControl('config', config).catch((e) => this.log(`[watcherHostClient] config ack 失败：${String(e)}`))
  }

  private onChildMessage(raw: unknown): void {
    let msg: HostMessage
    try {
      msg = decode(raw)
    } catch (e) {
      // 显式 log 不静默（schema：错误 log ERROR + 时间线条目）。
      this.log(`[watcherHostClient] decode 失败：${String(e)}`)
      return
    }
    switch (msg.type) {
      case 'heartbeat': {
        const atMs = this.now()
        const p = msg.payload
        // f9-blackbox #23（add-only）：缓存末次心跳载荷（健康快照数据源；投影不 mutate）
        this.lastHeartbeatPayload = {
          seq: p.seq,
          rssBytes: p.rssBytes,
          watchedRoots: [...p.watchedRoots],
          lastFrameSeq: p.lastFrameSeq
        }
        this.log(
          formatHeartbeatReconcileLine({
            atMs,
            dir: 'in',
            seq: p.seq,
            rssBytes: p.rssBytes,
            watchedCount: p.watchedRoots.length,
            lastFrameSeq: p.lastFrameSeq
          })
        )
        this.watchdog.noteHeartbeat(atMs)
        if (this.healthyGeneration !== this.childGeneration) {
          // 首心跳 = 健康确认（spawn 成功 ≠ 健康，#250 形态防线）：复位熔断计数。
          this.healthyGeneration = this.childGeneration
          this.lifecycle.noteHealthy()
        }
        this.postToChild({ version: PROTOCOL_VERSION, type: 'heartbeat-ack', id: this.nextId(), payload: { seq: p.seq } })
        this.log(formatHeartbeatReconcileLine({ atMs: this.now(), dir: 'out', seq: p.seq, rttMs: this.now() - atMs }))
        break
      }
      case 'ack': {
        const pending = this.pendingAcks.get(msg.payload.ackTo)
        if (pending) {
          this.pendingAcks.delete(msg.payload.ackTo)
          clearTimeout(pending.timer)
          if (msg.payload.ok) pending.resolve()
          else pending.reject(new Error(msg.payload.error?.message ?? 'ack ok=false 无 error（契约违例）'))
        }
        break
      }
      case 'frame-batch': {
        // G-5/D5：seq 对账先行——gap 成立时 reconciler.onGap 已触发 onSeqGap
        // （log ERROR + recover-request resync）；帧照常下发（内容有效，仅可能有洞）。
        this.reconciler.ingest(msg.payload.seq)
        this.events.onFrames?.(msg.payload.frames, msg.payload.seq)
        break
      }
      case 'fault-report':
        this.log(`[watcherHostClient] fault-report kind=${msg.payload.kind} detail=${msg.payload.detail ?? '-'} atMs=${msg.payload.atMs}`)
        this.events.onFault?.(msg.payload)
        break
      case 'engine-self-check':
        this.log(
          `[watcherHostClient] engine-self-check backend=${msg.payload.backend} ok=${msg.payload.ok} scanMs=${msg.payload.scanMs}`
        )
        break
      case 'seq-gap':
        // 子→主 seq-gap（当前子侧无发射点，契约既有）；收到即按缺口处理发起 resync。
        this.onSeqGap(msg.payload.expectedSeq, msg.payload.actualSeq)
        break
      case 'fingerprint-mirror': {
        // G-5/D6：整体刷新指纹镜像（seq 单调；迟到旧快照被拒）。
        const accepted = this.mirror.ingestMirror(msg.payload)
        this.log(
          `[watcherHostClient] fingerprint-mirror seq=${msg.payload.seq} entries=${msg.payload.entries.length} roots=${msg.payload.roots.length}${accepted ? '' : '（旧快照被拒）'}`
        )
        break
      }
      case 'recover-report':
        // G-5/D4：补帧闭合回报——校正期望 seq（单调前进）。
        this.reconciler.noteRecovered(msg.payload.toSeq)
        this.log(
          `[watcherHostClient] recover-report from=${msg.payload.fromSeq} to=${msg.payload.toSeq} replayed=${msg.payload.replayedFrames} scanMs=${msg.payload.scanMs}`
        )
        break
      default: {
        // 主→子类型回流 = 方向违例，显式 log。
        this.log(`[watcherHostClient] 方向违例消息：${(msg as HostMessage).type}`)
      }
    }
  }

  /**
   * G-5/D5：seq gap（对账缺口或子→主 seq-gap 消息）→ log ERROR + 发起 resync。
   * resync = 发 recover-request（mirror 取 stateMirror 当前快照，sinceSeq 取 expected-1）。
   * ack 失败仅 log（resync 是补救路径，不阻断帧下发）。
   */
  private onSeqGap(expectedSeq: number, actualSeq: number): void {
    this.log(
      `[watcherHostClient] seq-gap ts=${new Date(this.now()).toISOString()} expected=${expectedSeq} actual=${actualSeq} → recover-request resync`
    )
    const sinceSeq = Math.max(0, expectedSeq - 1)
    void this.sendControl('recover-request', { sinceSeq, mirror: this.mirror.snapshot() }).catch((e) =>
      this.log(`[watcherHostClient] recover-request 失败（resync 未遂，不静默）：${String(e)}`)
    )
  }

  /** 控制消息发送 + ack 挂起等待（ACK_TIMEOUT_MS 超时 reject，无悬挂 await）。 */
  private sendControl(
    type:
      | 'watch-roots'
      | 'unwatch-roots'
      | 'config'
      | 'shutdown'
      | 'seed-fingerprint'
      | 'expect-write'
      | 'recover-request',
    payload: unknown
  ): Promise<void> {
    const child = this.lifecycle.currentChild
    if (!child) return Promise.reject(new Error('[watcherHostClient] 子进程不在运行态'))
    const id = this.nextId()
    const message = { version: PROTOCOL_VERSION, type, id, payload } as HostMessage
    return new Promise<void>((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pendingAcks.delete(id)
        reject(new Error(`[watcherHostClient] ack 超时（${ACK_TIMEOUT_MS}ms）type=${type} id=${id}`))
      }, ACK_TIMEOUT_MS)
      this.pendingAcks.set(id, { resolve, reject, timer })
      this.postToChild(message)
    })
  }

  private postToChild(message: HostMessage): void {
    const child = this.lifecycle.currentChild
    if (!child) return
    child.postMessage(encode(message))
  }

  private rejectAllPending(reason: string): void {
    for (const [, p] of this.pendingAcks) {
      clearTimeout(p.timer)
      p.reject(new Error(`[watcherHostClient] ${reason}`))
    }
    this.pendingAcks.clear()
  }

  private nextId(): string {
    return `m${this.msgSeq++}`
  }

  /** 测试观测面：当前装配的子进程 generation。 */
  get observedGeneration(): number {
    return this.childGeneration
  }

  /** 测试观测面：期望 seq（G-5 对账）。 */
  get observedExpectedSeq(): number {
    return this.reconciler.expectedSeq
  }

  /** 测试观测面：指纹镜像快照（G-5）。 */
  observedMirrorSnapshot(): Array<{ path: string; mtimeMs: number; size: number }> {
    return this.mirror.snapshot().map((e) => ({ path: e.path, mtimeMs: e.mtimeMs, size: e.size }))
  }
}
