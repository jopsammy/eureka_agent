/**
 * hostPipeline.ts——host 侧帧管线全链装配（G-5；H1-H3/H5/H6）。
 *
 * 全链（H1）：engine.onFrames(FsEventFrame[]) → FsEventDebouncer.push → flush →
 * 逐条：unlink → guard.forget + 出 unlink 帧；否则 guard.maybeRefresh → reloaded:true
 * 才出帧（带 content/hash）→ FrameEmitter.emitFrames。
 *
 * D-2 同源约束（结构化）：本类自建**唯一** FileViewGuard 实例，InterestRevalidator
 * 经构造注入同一实例——复验差异与常规事件帧必然走同一 Guard 管线，本类不暴露任何
 * 获取第二个 Guard 的路径。
 *
 * H2：ops（seedFingerprint / expectWrite）= hostRuntime.pipelineOps 的真身
 * （seed → guard 建基线 + revalidator 纳兴趣集；expectWrite → guard 登记预期写窗）。
 * H3：revalidator.onDifference → 复用同一 guard 结果产帧 → 同一 emitter 出口。
 * H5：recover(mirror) → 重建当前指纹集 ∪ 兴趣集 → diffFingerprintMirror → 补帧。
 * H6：emitMirrorNow() → fingerprint-mirror（stat 双键，禁全文）。
 *
 * 出帧唯一出口纪律：本文件零 postMessage（经注入 emitter，见 frameEmitter.ts）；
 * 静态断言见 host/__tests__/frameOutlet.assert.test.ts。
 */
import {
  FINGERPRINT_MIRROR_SNAPSHOT_INTERVAL_MS,
  REVALIDATE_INTERVAL_MS,
  REVALIDATE_MAX_PATHS
} from '../../shared/clocks'
import { FsEventDebouncer, type RawFsEvent } from '../../shared/debouncer'
import { diffFingerprintMirror, type FingerprintEntry } from '../../shared/fingerprint'
import { isUnderRoot, normalizePath } from '../../shared/pathNorm'
import { noOpProbe, type PerfProbe } from '../../shared/perfProbe'
import { PROTOCOL_VERSION, type FsEventFrame } from '../../shared/protocol'
import { fingerprintFileEntry, statSnapshotEntry } from './fileFingerprint'
import { FileViewGuard, type MaybeRefreshResult } from './fileViewGuard'
import type { FrameEmitter } from './frameEmitter'
import { InterestRevalidator, type RevalidateDifference } from './interestRevalidator'

/** 1.1.0 新增消息（seed-fingerprint / expect-write）的下游承接面（契约 payload 语义）。 */
export interface HostPipelineOps {
  /** 面板打开文件（readFile 首载）：建指纹基线 + 纳入复验兴趣集（幂等）。 */
  seedFingerprint(path: string): void | Promise<void>
  /** 面板自身写盘前（saveFile）：登记预期写窗口（幂等覆盖）。 */
  expectWrite(path: string): void
}

export interface HostPipelineOptions {
  /** postMessage 唯一出口（hostRuntime 注入其 FrameEmitter）。 */
  emitter: FrameEmitter
  /** 注入 Guard（缺省自建；注入仅供测试观测——正常装配自建以保证 D-2 单例）。 */
  guard?: FileViewGuard
  probe?: PerfProbe
  now?: () => number
  /** 防抖窗（缺省 shared/clocks.DEBOUNCE_MS；测试可缩短）。 */
  debounceMs?: number
  revalidateIntervalMs?: number
  revalidateMaxPaths?: number
  /** 指纹镜像周期（缺省 clocks.FINGERPRINT_MIRROR_SNAPSHOT_INTERVAL_MS）。 */
  mirrorIntervalMs?: number
  onTruncated?: (total: number, kept: number) => void
  /** 异常出口（fail-visible，不静默：flush/revalidate/mirror 三阶段）。 */
  onError?: (error: unknown, stage: string) => void
}

export class HostPipeline {
  /** D-2：唯一 Guard 实例（revalidator 构造注入同一实例）。 */
  readonly guard: FileViewGuard
  private readonly emitter: FrameEmitter
  private readonly revalidator: InterestRevalidator
  private readonly debouncer: FsEventDebouncer
  private readonly now: () => number
  private readonly mirrorIntervalMs: number
  private readonly onError: (error: unknown, stage: string) => void
  /** 当前监听 root 集（心跳 watchedRoots 同源；用于帧 root 归属与镜像 roots）。 */
  private readonly roots: string[] = []
  private mirrorTimer: ReturnType<typeof setInterval> | null = null
  private started = false
  private readonly _ops: HostPipelineOps

  constructor(opts: HostPipelineOptions) {
    this.emitter = opts.emitter
    this.now = opts.now ?? (() => Date.now())
    this.onError = opts.onError ?? (() => {})
    this.mirrorIntervalMs = opts.mirrorIntervalMs ?? FINGERPRINT_MIRROR_SNAPSHOT_INTERVAL_MS
    // D-2：Guard 唯一来源 = 本构造（revalidator 拿不到第二个 Guard）。
    this.guard = opts.guard ?? new FileViewGuard({ probe: opts.probe ?? noOpProbe, now: this.now })
    this.debouncer = new FsEventDebouncer((events) => this.onFlush(events), opts.debounceMs)
    this.revalidator = new InterestRevalidator(this.guard, {
      intervalMs: opts.revalidateIntervalMs ?? REVALIDATE_INTERVAL_MS,
      maxPaths: opts.revalidateMaxPaths ?? REVALIDATE_MAX_PATHS,
      onDifference: (diffs) => this.onDifference(diffs),
      onTruncated: opts.onTruncated,
      onError: (e) => this.onError(e, 'revalidate')
    })
    this._ops = {
      seedFingerprint: (path: string) => this.seedInterest(path),
      expectWrite: (path: string) => this.guard.expectWrite(path)
    }
  }

  /** H2：hostRuntime 注入的 pipelineOps 真身。 */
  get ops(): HostPipelineOps {
    return this._ops
  }

  /** 增监听 root（runtime watch-roots 时同步；幂等）。 */
  noteRoots(roots: readonly string[]): void {
    for (const r of roots) {
      const k = normalizePath(r)
      if (!this.roots.includes(k)) this.roots.push(k)
    }
  }

  /** 停监听 root（幂等）。 */
  removeRoots(roots: readonly string[]): void {
    for (const r of roots) {
      const k = normalizePath(r)
      const i = this.roots.indexOf(k)
      if (i >= 0) this.roots.splice(i, 1)
    }
  }

  getRoots(): string[] {
    return [...this.roots]
  }

  /**
   * H1：引擎帧入口（快：仅入防抖器；IO/闸门在 flush 异步段）。
   * root 归一（与 noteRoots/resolveRoot 同口径）：帧 root 全链一致，避免
   * 引擎源（raw）与复验源（resolveRoot 归一）产出的 root 大小写/斜杠形态漂移。
   */
  onEngineFrames(frames: readonly FsEventFrame[]): void {
    for (const f of frames) {
      this.debouncer.push({ root: normalizePath(f.root), path: f.path, kind: f.kind })
    }
  }

  /** 周期复验起表（H3，随 runtime 生命周期）；幂等。 */
  start(): void {
    if (this.started) return
    this.started = true
    this.revalidator.start()
    this.mirrorTimer = setInterval(() => {
      void this.emitMirrorNow().catch((e) => this.onError(e, 'mirror'))
    }, this.mirrorIntervalMs)
  }

  /** 停表（幂等）。 */
  stop(): void {
    this.revalidator.stop()
    if (this.mirrorTimer !== null) clearInterval(this.mirrorTimer)
    this.mirrorTimer = null
    this.started = false
  }

  dispose(): void {
    this.stop()
    this.debouncer.dispose()
  }

  /** H4：即时全量复验入口（N-1 溢出链；复用周期同一实现）。 */
  async revalidateNow(): Promise<RevalidateDifference[]> {
    return this.revalidator.revalidateOnce()
  }

  /** 测试观测面：兴趣集快照。 */
  getInterest(): string[] {
    return this.revalidator.getInterest()
  }

  /**
   * H5：recover 真身——用陈旧镜像重建当前指纹集并产出补帧（不直接出帧，交 runtime 经 emitter）。
   * 扫描口径 = 镜像路径 ∪ 兴趣集路径，逐路径 stat-only；ENOENT → 视为 removed
   * （保守方向：镜像陈旧只多补不漏补，增强B P-3）。
   */
  async recover(mirror: readonly FingerprintEntry[]): Promise<{ frames: FsEventFrame[]; scanMs: number }> {
    const t0 = this.now()
    const current = await this.buildSnapshot(mirror)
    const diff = diffFingerprintMirror(mirror, current)
    const frames: FsEventFrame[] = []
    for (const e of diff.added) frames.push(await this.buildRecoverFrame(e, 'add'))
    for (const e of diff.changed) frames.push(await this.buildRecoverFrame(e, 'change'))
    for (const p of diff.removed) {
      const path = normalizePath(p)
      this.guard.forget(path)
      frames.push({ root: this.resolveRoot(path), path, kind: 'unlink' })
    }
    return { frames, scanMs: Math.max(0, this.now() - t0) }
  }

  /**
   * H6：指纹镜像快照上报（stat 双键为主，禁全文——增强C stateMirror 明文纪律）。
   * seq 取 emitter.lastFrameSeq（契约：与 frame-batch 同编号空间，反映该 seq 时刻磁盘态）。
   */
  async emitMirrorNow(): Promise<void> {
    const entries = await this.snapshotInterest()
    this.emitter.send({
      version: PROTOCOL_VERSION,
      type: 'fingerprint-mirror',
      id: this.emitter.nextId(),
      payload: { seq: Math.max(0, this.emitter.lastFrameSeq), roots: [...this.roots], entries }
    })
  }

  // -------------------------------------------------------------------------

  private async seedInterest(path: string): Promise<void> {
    await this.guard.seedFingerprint(path)
    this.revalidator.addInterest(path)
  }

  private onFlush(events: RawFsEvent[]): void {
    if (events.length === 0) return
    void this.processEvents(events)
  }

  private async processEvents(events: readonly RawFsEvent[]): Promise<void> {
    const out: FsEventFrame[] = []
    for (const ev of events) {
      const path = normalizePath(ev.path)
      try {
        if (ev.kind === 'unlink') {
          this.guard.forget(path)
          out.push({ root: ev.root, path, kind: 'unlink' })
          continue
        }
        const r = await this.guard.maybeRefresh(path)
        if (!r.reloaded) continue
        out.push(this.frameFrom({ root: ev.root, path, kind: ev.kind }, r))
      } catch (e) {
        this.onError(e, 'flush')
      }
    }
    if (out.length > 0) this.emitter.emitFrames(out)
  }

  /** H3：复验差异经同一 guard 结果产帧（D-2 不新建第二条出帧路径）。 */
  private onDifference(diffs: RevalidateDifference[]): void {
    const out: FsEventFrame[] = []
    for (const d of diffs) {
      const path = normalizePath(d.path)
      out.push(this.frameFrom({ root: this.resolveRoot(path), path, kind: 'change' }, d.result))
    }
    if (out.length > 0) this.emitter.emitFrames(out)
  }

  /** 契约约束：content 与 hash 同现；unlink 禁 content/hash（本函数不产 unlink）。 */
  private frameFrom(
    base: { root: string; path: string; kind: FsEventFrame['kind'] },
    r: MaybeRefreshResult
  ): FsEventFrame {
    if (r.content !== undefined && r.hash) {
      return { root: base.root, path: base.path, kind: base.kind, content: r.content, hash: r.hash }
    }
    if (r.hash) return { root: base.root, path: base.path, kind: base.kind, hash: r.hash }
    return { root: base.root, path: base.path, kind: base.kind }
  }

  /** 补帧（H5）：以磁盘现值建/刷新 Guard 基线；>2MB stat-only 无内容帧。 */
  private async buildRecoverFrame(entry: FingerprintEntry, kind: 'add' | 'change'): Promise<FsEventFrame> {
    const path = normalizePath(entry.path)
    const root = this.resolveRoot(path)
    try {
      const seeded = await this.guard.seedFingerprint(path)
      if (!seeded.hash) return { root, path, kind }
      const { content } = await fingerprintFileEntry(path)
      return { root, path, kind, content, hash: seeded.hash }
    } catch {
      // 竞态（重扫与删除并发）：退化为无内容帧
      return { root, path, kind }
    }
  }

  private async buildSnapshot(mirror: readonly FingerprintEntry[]): Promise<FingerprintEntry[]> {
    const paths = new Set<string>()
    for (const e of mirror) paths.add(normalizePath(e.path))
    for (const p of this.revalidator.getInterest()) paths.add(normalizePath(p))
    const out: FingerprintEntry[] = []
    for (const p of paths) {
      try {
        out.push(await statSnapshotEntry(p))
      } catch {
        // ENOENT → 不入 current → 被视为 removed（保守方向）
      }
    }
    return out
  }

  private async snapshotInterest(): Promise<FingerprintEntry[]> {
    const out: FingerprintEntry[] = []
    for (const p of this.revalidator.getInterest()) {
      try {
        out.push(await statSnapshotEntry(normalizePath(p)))
      } catch {
        // 兴趣集内文件暂不可 stat → 跳过（下一周期镜像自然收敛）
      }
    }
    return out
  }

  /** 帧 root 归属：取覆盖该路径的最长已知 root；缺省退到路径父目录。 */
  private resolveRoot(path: string): string {
    const p = normalizePath(path)
    let best: string | undefined
    for (const r of this.roots) {
      if (isUnderRoot(r, p) && (best === undefined || r.length > best.length)) best = r
    }
    if (best !== undefined) return best
    const idx = p.lastIndexOf('/')
    return idx > 0 ? p.slice(0, idx) : p
  }
}
