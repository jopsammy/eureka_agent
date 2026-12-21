/**
 * hostRuntime.ts——watcherHost 薄入口的运行时真身（G-2）。
 *
 * 职责（v3 §一 host 层 + 增强B B3.1 watcherHost 行）：
 * - 协议分发：主→子六型（watch-roots/unwatch-roots/config/heartbeat-ack/
 *   recover-request/shutdown）逐一处理并回 ack；decode 失败（三错误码）→
 *   fault-report(kind=protocol-error) 显式上报，不产生静默丢弃；
 * - 心跳：周期 = config.heartbeatIntervalMs（默认 clocks.HEARTBEAT_INTERVAL_MS），
 *   seq 生命周期内 0 起单调增；载荷携 rss/watchedRoots/lastFrameSeq 三对账面；
 * - 帧出口：engine.onFrames → frame-batch（seq 0 起单调增 + emittedAtMs 打点）；
 * - shutdown：ack → engine.close()（N-13 unwatchAll 先行由引擎承担）→ exit(0)，
 *   graceMs 超时强退；parentPort 'close' 自退为第二保险（增强B P-4）。
 *
 * 引擎为 I1 接口注入（G-2 = StubEngine 占位；G-3a = 真引擎接线 + frameEmitter
 * 装配——postMessage 唯一出口下沉 pipeline/frameEmitter.ts，引擎故障经
 * reportEngineFault → fault-report）。
 * 探针档位经 createHostRuntimeFromEnv 从 env 读取（看门狗失效注入 =
 * WATCHER_HOST_HEARTBEAT_SILENCE_AFTER_MS：到时停发心跳，引擎帧流继续 =
 * 「活着但不报心跳」形态）。
 */
import {
  PROTOCOL_VERSION,
  HostProtocolError,
  applyConfigDefaults,
  decode,
  type ConfigPayload,
  type FsEventFrame,
  type HostMessage,
  type MainToHostMessage
} from '../shared/protocol'
import { SHUTDOWN_GRACE_MS } from '../shared/clocks'
import type { PerfProbe } from '../shared/perfProbe'
import type { EngineAdapter, EngineFault } from './engine/engineAdapter'
import { StubEngine, type StubEngineOptions } from './engine/stubEngine'
import { FsWatchAdapter } from './engine/fsWatchAdapter'
import { ParcelEngineAdapter } from './engine/parcelEngineAdapter'
import { FrameEmitter } from './pipeline/frameEmitter'
import { HostPipeline, type HostPipelineOps } from './pipeline/hostPipeline'

/** parentPort 最小结构面（Electron utilityProcess 注入 process.parentPort）。 */
export interface HostPortLike {
  on(event: 'close' | 'message', listener: (arg?: unknown) => void): void
  postMessage(message: unknown): void
}

/** 可注入依赖（测试假身：exit/now/rss；探针：心跳停滞注入 + PerfProbe）。 */
export interface HostRuntimeDeps {
  exit?: (code: number) => void
  now?: () => number
  rssBytes?: () => number
  /** 到时停发心跳（看门狗失效注入探针；undefined = 不注入）。 */
  heartbeatSilenceAfterMs?: number
  /** 注入式性能探针（frameEmitter t3 打点位；缺省 noOp 零开销）。 */
  probe?: PerfProbe
  /**
   * 1.1.0 新增消息（seed-fingerprint / expect-write）的下游承接面。
   * G-5 接线：缺省取 pipeline.ops（guard + revalidator）；亦可显式注入覆盖。
   * 两者皆缺 = 未接线，此时 dispatchPipelineOp 显式 WARN（不静默丢弃）。
   */
  pipelineOps?: HostPipelineOps
  /**
   * G-5：装配帧管线（engine.onFrames → debouncer → guard → emitter）+ 复验地板
   * + 镜像周期。缺省 **false** = G-2/G-3a 直通路径（既有单测行为等价）；
   * `createHostRuntimeFromEnv` 置 **true** 走生产全链。
   */
  enablePipeline?: boolean
  /** G-5：pipeline 窗口覆盖（测试注入短周期；缺省 clocks 单点）。 */
  pipeline?: {
    debounceMs?: number
    revalidateIntervalMs?: number
    revalidateMaxPaths?: number
    mirrorIntervalMs?: number
    onTruncated?: (total: number, kept: number) => void
  }
  /** G-5：pipeline 异常出口（fail-visible，不静默；缺省 console.error）。 */
  onPipelineError?: (error: unknown, stage: string) => void
}

/** 面板兴趣/预期写承接面唯一定义在 pipeline/hostPipeline.ts（防双份漂移，见 HostPipeline.ops）。 */

const MAIN_TO_HOST_TYPES: ReadonlySet<string> = new Set([
  'watch-roots',
  'unwatch-roots',
  'config',
  'heartbeat-ack',
  'recover-request',
  'shutdown',
  'seed-fingerprint',
  'expect-write'
])

export class HostRuntime {
  private config: Required<ConfigPayload> = applyConfigDefaults({})
  private hbSeq = 0
  private hbTimer: ReturnType<typeof setInterval> | null = null
  private silenceTimer: ReturnType<typeof setTimeout> | null = null
  private started = false
  private exited = false
  private lastAckSeq = -1
  private readonly exit: (code: number) => void
  private readonly now: () => number
  private readonly rssBytes: () => number
  /** postMessage 唯一出口（G-3a 装配：seq/编码/分片/t3 打点全在 emitter 内）。 */
  private readonly emitter: FrameEmitter
  /** 1.1.0 新增消息（seed-fingerprint / expect-write）下游承接（G-5 注入；缺省 = 未接线）。 */
  private readonly pipelineOps: HostPipelineOps | undefined
  /**
   * G-5 帧管线真身（enablePipeline=true 时装配；D-2 单例 Guard 归其所有）。
   * false 时 null —— engine 帧直通 emitter（G-2/G-3a 行为）。
   */
  private readonly pipeline: HostPipeline | null

  constructor(
    private readonly port: HostPortLike,
    private readonly engine: EngineAdapter,
    deps: HostRuntimeDeps = {}
  ) {
    this.exit = deps.exit ?? ((code) => process.exit(code))
    this.now = deps.now ?? (() => Date.now())
    this.rssBytes = deps.rssBytes ?? (() => process.memoryUsage().rss)
    this.emitter = new FrameEmitter(port, deps.probe, this.now)
    if (deps.enablePipeline) {
      this.pipeline = new HostPipeline({
        emitter: this.emitter,
        probe: deps.probe,
        now: this.now,
        debounceMs: deps.pipeline?.debounceMs,
        revalidateIntervalMs: deps.pipeline?.revalidateIntervalMs,
        revalidateMaxPaths: deps.pipeline?.revalidateMaxPaths,
        mirrorIntervalMs: deps.pipeline?.mirrorIntervalMs,
        onTruncated: deps.pipeline?.onTruncated,
        onError: deps.onPipelineError ?? ((e, stage) => console.error(`[watcherHost] pipeline ${stage} 异常：${String(e)}`))
      })
      // G-5：ops 缺省取 pipeline 真身；显式注入优先（保留 G-4 注入面）。
      this.pipelineOps = deps.pipelineOps ?? this.pipeline.ops
    } else {
      this.pipeline = null
      this.pipelineOps = deps.pipelineOps
    }
  }

  /** 装配：登记消息/close 监听 → 引擎启动自检 → 上报 engine-self-check → 起心跳。 */
  async start(): Promise<void> {
    if (this.started) return
    this.started = true
    this.port.on('message', (raw) => this.onMessage(raw))
    this.port.on('close', () => this.onParentClose())
    // G-5：装配帧管线时，引擎帧当 raw 事件喂 Debouncer（flush→guard→emitter）；
    // 否则沿用 G-2/G-3a 直通路径（enablePipeline 缺省 false，单测行为等价）。
    this.engine.onFrames((frames) => this.emitFrameBatch(frames))
    const check = await this.engine.start(this.config)
    this.pipeline?.start()
    this.send({
      version: PROTOCOL_VERSION,
      type: 'engine-self-check',
      id: this.nextId(),
      payload: { backend: check.backend, ok: check.ok, scanMs: check.scanMs, detail: check.detail }
    })
    this.startHeartbeat()
  }

  /** 心跳停滞注入生效时刻（探针观测用；undefined = 未注入/未触发）。 */
  get heartbeatSilencedAtMs(): number | undefined {
    return this.silencedAt
  }
  private silencedAt: number | undefined

  private startHeartbeat(): void {
    this.stopHeartbeat()
    this.hbTimer = setInterval(() => this.tickHeartbeat(), this.config.heartbeatIntervalMs)
    const silenceMs = this.depsHeartbeatSilenceAfterMs
    if (silenceMs !== undefined) {
      this.silenceTimer = setTimeout(() => {
        this.silencedAt = this.now()
        this.stopHeartbeat()
      }, silenceMs)
    }
  }
  private depsHeartbeatSilenceAfterMs: number | undefined

  setHeartbeatSilenceAfterMs(ms: number | undefined): void {
    this.depsHeartbeatSilenceAfterMs = ms
  }

  private stopHeartbeat(): void {
    if (this.hbTimer !== null) clearInterval(this.hbTimer)
    if (this.silenceTimer !== null) clearTimeout(this.silenceTimer)
    this.hbTimer = null
    this.silenceTimer = null
  }

  private tickHeartbeat(): void {
    this.send({
      version: PROTOCOL_VERSION,
      type: 'heartbeat',
      id: this.nextId(),
      payload: {
        seq: this.hbSeq++,
        rssBytes: this.rssBytes(),
        watchedRoots: this.engine.getWatchedRoots(),
        // lastFrameSeq 语义：无帧时为当前编号基线（schema HeartbeatPayload 描述）。
        lastFrameSeq: Math.max(0, this.emitter.lastFrameSeq)
      }
    })
  }

  /**
   * 引擎帧入口（G-5 分流）：
   * - pipeline 装配时 → 当 raw 事件喂 Debouncer（H1 全链：debounce→guard→emitter）；
   * - 否则 → 直通 emitter（G-2/G-3a 行为等价）。
   */
  private emitFrameBatch(frames: FsEventFrame[]): void {
    if (this.pipeline) {
      this.pipeline.onEngineFrames(frames)
      return
    }
    this.emitter.emitFrames(frames)
  }

  private onMessage(raw: unknown): void {
    if (this.exited) return
    // Electron parentPort 'message' 事件载荷为 MessageEvent 形态 { data, ports }——
    // 与 utilityProcess 侧（直传 message）不对称（G-2 探针红证据：子进程收到
    // {data,ports} 包装致 decode 全炸 fault-report）。此处先剥壳再 decode。
    const unwrapped =
      raw !== null && typeof raw === 'object' && 'data' in raw && !('version' in raw) && !('type' in raw)
        ? (raw as { data: unknown }).data
        : raw
    let msg: HostMessage
    try {
      msg = decode(unwrapped)
    } catch (e) {
      const err =
        e instanceof HostProtocolError
          ? e
          : new HostProtocolError('IDE_PANEL_HOST_INVALID_PAYLOAD', `decode 异常：${String(e)}`)
      this.reportFault('protocol-error', { error: err.toShape(), detail: err.message })
      return
    }
    if (!MAIN_TO_HOST_TYPES.has(msg.type)) {
      // 方向违例：子→主类型不该到达 host（契约方向约定），显式上报不静默。
      this.reportFault('protocol-error', {
        error: { code: 'IDE_PANEL_HOST_INVALID_PAYLOAD', message: `[IDE_PANEL_HOST_INVALID_PAYLOAD] 方向违例：${msg.type} 非主→子类型` },
        detail: `方向违例：${msg.type}`
      })
      return
    }
    this.dispatch(msg as MainToHostMessage)
  }

  private dispatch(msg: MainToHostMessage): void {
    switch (msg.type) {
      case 'watch-roots':
        this.engine.watchRoots(msg.payload.roots)
        // G-5：帧 root 归属 + 镜像 roots 同源（幂等）。
        this.pipeline?.noteRoots(msg.payload.roots)
        this.ack(msg.id, true)
        break
      case 'unwatch-roots':
        this.engine.unwatchRoots(msg.payload.roots)
        this.pipeline?.removeRoots(msg.payload.roots)
        this.ack(msg.id, true)
        break
      case 'config':
        // 运行期变更整体重发（幂等覆盖语义，schema ConfigPayload 描述）。
        this.config = applyConfigDefaults(msg.payload)
        this.startHeartbeat()
        this.ack(msg.id, true)
        break
      case 'heartbeat-ack':
        this.lastAckSeq = msg.payload.seq
        break
      case 'recover-request': {
        // G-5：真重放——重扫 roots 指纹 → diffFingerprintMirror → 差异补帧（H5/D4）。
        // 未装配 pipeline（单测直通路）时保持 G-2 零补帧占位语义（schema 合规）。
        this.ack(msg.id, true)
        const t0 = this.now()
        const fromSeq = msg.payload.sinceSeq + 1
        if (!this.pipeline) {
          this.send({
            version: PROTOCOL_VERSION,
            type: 'recover-report',
            id: this.nextId(),
            payload: { fromSeq, toSeq: fromSeq, replayedFrames: 0, scanMs: this.now() - t0 }
          })
          break
        }
        const pipeline = this.pipeline
        void pipeline
          .recover(msg.payload.mirror)
          .then(({ frames, scanMs }) => {
            if (frames.length > 0) this.emitter.emitFrames(frames)
            const replayed = frames.length
            // toSeq = 补帧后 emitter 的 lastFrameSeq（契约：与 frame-batch 同编号空间）；
            // 无补帧时退化 fromSeq（保守：不虚报推进）。
            const toSeq = replayed > 0 ? Math.max(fromSeq, this.emitter.lastFrameSeq) : fromSeq
            this.send({
              version: PROTOCOL_VERSION,
              type: 'recover-report',
              id: this.nextId(),
              payload: { fromSeq, toSeq, replayedFrames: replayed, scanMs }
            })
          })
          .catch((e) => {
            // fail-visible：recover 失败不得静默（补帧缺席由消费即读盘兜底）。
            this.reportEngineFault({ kind: 'callback-exception', detail: `recover 重放失败：${String(e)}` })
          })
        break
      }
      case 'shutdown': {
        this.ack(msg.id, true)
        this.gracefulShutdown(msg.payload.graceMs ?? SHUTDOWN_GRACE_MS)
        break
      }
      case 'seed-fingerprint':
      case 'expect-write':
        // 1.1.0 新增（契约 §SeedFingerprintPayload/ExpectWritePayload）：ack = 登记已受理。
        this.dispatchPipelineOp(msg.type, msg.payload.path)
        this.ack(msg.id, true)
        break
    }
  }

  /**
   * 1.1.0 新增消息的承接分发：经注入的 pipelineOps 下发（G-5 真实实现）。
   * 缺省（pipeline 装配 = G-5）显式 WARN——协议层已受理（ack 已回），但不静默丢弃。
   */
  private dispatchPipelineOp(op: 'seed-fingerprint' | 'expect-write', path: string): void {
    const ops = this.pipelineOps
    if (!ops) {
      console.warn(`[watcherHost] ${op} path=${path} 未接线（pipeline 承接 = G-5）`)
      return
    }
    try {
      if (op === 'seed-fingerprint') {
        void Promise.resolve(ops.seedFingerprint(path)).catch((e) =>
          console.error(`[watcherHost] seed-fingerprint 承接失败：${String(e)}`)
        )
      } else {
        ops.expectWrite(path)
      }
    } catch (e) {
      console.error(`[watcherHost] ${op} 承接异常：${String(e)}`)
    }
  }

  /** 优雅退出：先 engine.close()（unwatchAll，N-13）再 exit；graceMs 超时强退。 */
  private gracefulShutdown(graceMs: number): void {
    if (this.exited) return
    this.exited = true
    this.stopHeartbeat()
    // G-5：停复验/镜像定时器 + 清防抖挂起（幂等）。
    this.pipeline?.dispose()
    const force = setTimeout(() => this.exit(0), graceMs)
    void Promise.resolve()
      .then(() => this.engine.close())
      .catch(() => undefined)
      .finally(() => {
        clearTimeout(force)
        this.exit(0)
      })
  }

  /** parentPort 'close' 自退（增强B P-4 第二保险：不假设平台收尸行为）。 */
  private onParentClose(): void {
    this.gracefulShutdown(SHUTDOWN_GRACE_MS)
  }

  private ack(ackTo: string, ok: boolean): void {
    this.send({ version: PROTOCOL_VERSION, type: 'ack', id: this.nextId(), payload: { ackTo, ok } })
  }

  private reportFault(
    kind: 'protocol-error',
    extra: { error: { code: 'IDE_PANEL_HOST_INVALID_PAYLOAD' | 'IDE_PANEL_HOST_UNKNOWN_TYPE' | 'IDE_PANEL_HOST_VERSION_INCOMPATIBLE'; message: string }; detail: string }
  ): void {
    this.send({
      version: PROTOCOL_VERSION,
      type: 'fault-report',
      id: this.nextId(),
      payload: { kind, atMs: this.now(), error: extra.error, detail: extra.detail }
    })
  }

  /**
   * 引擎故障出口（S-B7 callback-exception / N-1 engine-overflow 经 fault-report
   * 上报；引擎构造期经工厂闭包接线，见 createHostRuntimeFromEnv）。
   */
  reportEngineFault(fault: EngineFault): void {
    this.send({
      version: PROTOCOL_VERSION,
      type: 'fault-report',
      id: this.nextId(),
      payload: { kind: fault.kind, atMs: this.now(), detail: fault.detail }
    })
    if (fault.kind === 'engine-overflow') {
      // G-6a 承接（tasks.md L72）：子→主 seq-gap 发射点——引擎溢出 = 覆盖断档，
      // 子进程自知断档主动上报（schema SeqGapPayload 双保险语义；主进程被动对账之外）。
      // expected/actual 口径 = G-5 设计档 §2.3 显式约定：溢出丢事件内容非编号（seq 不跳号），
      // expectedSeq = max(0, lastFrameSeq)（最近已发连续基线），
      // actualSeq = max(0, lastFrameSeq+1)（resubscribe 后补帧将发出的下一 seq）。
      // 发射不依赖 pipeline 装配（直通形态同样丢事件），callback-exception 不发。
      const last = this.emitter.lastFrameSeq
      this.send({
        version: PROTOCOL_VERSION,
        type: 'seq-gap',
        id: this.nextId(),
        payload: {
          expectedSeq: Math.max(0, last),
          actualSeq: Math.max(0, last + 1),
          cause: 'buffer-overflow'
        }
      })
    }
    // G-5/N-1：引擎溢出 = 丢事件窗口 → 立即全量复验（复用周期同一实现；
    // 差异经同一 Guard（D-2）→ 同一 emitter 出真帧）。fail-visible。
    if (fault.kind === 'engine-overflow' && this.pipeline) {
      void this.pipeline
        .revalidateNow()
        .catch((e) => console.error(`[watcherHost] N-1 即时复验失败：${String(e)}`))
    }
  }

  private send(msg: HostMessage): void {
    // encode 发送侧校验在 emitter 内：非法载荷在本侧即炸，不把坏消息推上 MessagePort。
    this.emitter.send(msg)
  }

  private nextId(): string {
    return this.emitter.nextId()
  }

  /** 测试观测面。 */
  get observedLastAckSeq(): number {
    return this.lastAckSeq
  }

  /** 测试观测面：G-5 帧管线真身（未装配时 null）。 */
  get observedPipeline(): HostPipeline | null {
    return this.pipeline
  }
}

/** env 探针档位读取（createHostRuntimeFromEnv——stubEngine.ts 头注约定名）。 */
function readEnvInt(name: string): number | undefined {
  const raw = process.env[name]
  if (raw === undefined || raw === '') return undefined
  const n = Number(raw)
  return Number.isFinite(n) && n >= 0 ? Math.floor(n) : undefined
}

/**
 * 引擎选型（G-3a 真引擎接线点——入口/runtime 其余零改动）：
 * - 缺省 = ParcelEngineAdapter（主引擎，backend:'windows' 钉死）；
 * - WATCHER_HOST_ENGINE=fswatch → FsWatchAdapter（降级形态手动切换）；
 * - WATCHER_HOST_ENGINE=stub，或任一 WATCHER_HOST_STUB_* 探针env 在场而未显式
 *   指定 → StubEngine（G-2 探针脚本复跑保真——探针env 语义不静默漂移）。
 * 引擎故障出口（S-B7/N-1）经闭包接线到 runtime.reportEngineFault → fault-report。
 */
function createEngineFromEnv(onFault: (fault: EngineFault) => void): EngineAdapter {
  const explicit = process.env.WATCHER_HOST_ENGINE
  const stubProbeTouched =
    process.env.WATCHER_HOST_STUB_PERIODIC_FRAME_MS !== undefined ||
    process.env.WATCHER_HOST_STUB_SILENCE_AFTER_MS !== undefined ||
    process.env.WATCHER_HOST_STUB_EMIT_FRAME_ON_WATCH !== undefined
  const kind = explicit ?? (stubProbeTouched ? 'stub' : 'parcel')
  if (kind === 'stub') {
    const stubOpts: StubEngineOptions = {
      periodicFrameMs: readEnvInt('WATCHER_HOST_STUB_PERIODIC_FRAME_MS'),
      silenceAfterMs: readEnvInt('WATCHER_HOST_STUB_SILENCE_AFTER_MS'),
      emitFrameOnWatch: process.env.WATCHER_HOST_STUB_EMIT_FRAME_ON_WATCH === '1'
    }
    return new StubEngine(stubOpts)
  }
  if (kind === 'fswatch') return new FsWatchAdapter({ onFault })
  return new ParcelEngineAdapter({ onFault })
}

/**
 * 装配委托工厂真身：引擎按 createEngineFromEnv 选型（G-3a 真引擎接线）+ env 探针档位。
 * env 清单（探针专用，生产零设置）：
 * - WATCHER_HOST_ENGINE=parcel|fswatch|stub：引擎选型（缺省 parcel）；
 * - WATCHER_HOST_STUB_PERIODIC_FRAME_MS：周期模拟帧（活着的行为证据，stub 档）；
 * - WATCHER_HOST_STUB_SILENCE_AFTER_MS：到时停发一切帧（全静默臂，stub 档）；
 * - WATCHER_HOST_STUB_EMIT_FRAME_ON_WATCH=1：watchRoots 后发一帧（stub 档）；
 * - WATCHER_HOST_HEARTBEAT_SILENCE_AFTER_MS：到时停发心跳（看门狗失效注入）。
 */
export function createHostRuntimeFromEnv(port: HostPortLike, deps: HostRuntimeDeps = {}): HostRuntime {
  let runtimeRef: HostRuntime | null = null
  const onEngineFault = (fault: EngineFault): void => runtimeRef?.reportEngineFault(fault)
  // G-5：生产装配默认启用帧管线（engine→debouncer→guard→emitter + 复验地板 +
  // 镜像周期 + recover 真实现 + N-1）。deps.enablePipeline 显式覆盖（测试可关）。
  const runtime = new HostRuntime(port, createEngineFromEnv(onEngineFault), {
    enablePipeline: true,
    ...deps
  })
  runtimeRef = runtime
  runtime.setHeartbeatSilenceAfterMs(readEnvInt('WATCHER_HOST_HEARTBEAT_SILENCE_AFTER_MS'))
  return runtime
}
