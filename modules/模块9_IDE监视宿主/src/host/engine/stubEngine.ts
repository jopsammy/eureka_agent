/**
 * stubEngine.ts——G-2 占位引擎（I1 EngineAdapter 的 stub 实现）。
 *
 * 定位：进程生命周期闭环（G-2）只需要契约合法的帧面与可控的活性信号，真实
 * 文件监视是 G-3a 的事。本 stub：
 * - start 自检恒 ok（scanMs = 装配实测耗时，非引擎语义）；
 * - 可选模拟帧（契约合法帧经 onFrames 出引擎，走 runtime 的 seq/封送真路径）；
 * - 探针行为档位由构造参数注入（watcherHost 装配层从 env 读取，见
 *   hostRuntime.createHostRuntimeFromEnv）：
 *   · emitFrameOnWatch——watchRoots 后对新 root 发一帧（验证 frame-batch 路径）；
 *   · periodicFrameMs——周期性模拟帧（看门狗失效注入探针：心跳停滞但帧流
 *     正常 = 子进程健康的行为证据）；
 *   · silenceAfterMs——到时后停发一切帧（探针第二臂：转入全静默 → 看门狗
 *     应判挂）。
 */
import type { ConfigPayload, FsEventFrame } from '../../shared/protocol'
import type { EngineAdapter, EngineSelfCheckResult } from './engineAdapter'

export interface StubEngineOptions {
  emitFrameOnWatch?: boolean
  periodicFrameMs?: number
  silenceAfterMs?: number
}

export class StubEngine implements EngineAdapter {
  private readonly watched = new Set<string>()
  private listener: ((frames: FsEventFrame[]) => void) | null = null
  private periodicTimer: ReturnType<typeof setInterval> | null = null
  private silenceTimer: ReturnType<typeof setTimeout> | null = null

  constructor(private readonly options: StubEngineOptions = {}) {}

  start(config: Required<ConfigPayload>): Promise<EngineSelfCheckResult> {
    const t0 = Date.now()
    if (this.options.periodicFrameMs !== undefined) {
      this.periodicTimer = setInterval(() => this.emitSynthetic(), this.options.periodicFrameMs)
    }
    if (this.options.silenceAfterMs !== undefined) {
      this.silenceTimer = setTimeout(() => this.stopPeriodic(), this.options.silenceAfterMs)
    }
    return Promise.resolve({
      backend: config.backend,
      ok: true,
      scanMs: Date.now() - t0,
      detail: 'stub engine（G-2 seam 占位；真引擎 G-3a 接线，入口/runtime 零改动）'
    })
  }

  watchRoots(roots: string[]): void {
    for (const root of roots) {
      if (this.watched.has(root)) continue
      this.watched.add(root)
      if (this.options.emitFrameOnWatch) {
        this.emit([{ root, path: `${root}/.g2-stub-watch`, kind: 'add' }])
      }
    }
  }

  unwatchRoots(roots: string[]): void {
    for (const root of roots) this.watched.delete(root)
  }

  onFrames(listener: (frames: FsEventFrame[]) => void): void {
    this.listener = listener
  }

  getWatchedRoots(): string[] {
    return [...this.watched]
  }

  close(): Promise<void> {
    this.stopPeriodic()
    this.watched.clear()
    return Promise.resolve()
  }

  private stopPeriodic(): void {
    if (this.periodicTimer !== null) clearInterval(this.periodicTimer)
    if (this.silenceTimer !== null) clearTimeout(this.silenceTimer)
    this.periodicTimer = null
    this.silenceTimer = null
  }

  /** 周期模拟帧：对每个已监听 root 发一帧（无 root 时对占位 root 发——活性证据不依赖 watch 装配）。 */
  private emitSynthetic(): void {
    const roots = this.watched.size > 0 ? [...this.watched] : ['stub-unwatched']
    this.emit(roots.map((root) => ({ root, path: `${root}/.g2-stub-tick`, kind: 'change' as const })))
  }

  private emit(frames: FsEventFrame[]): void {
    this.listener?.(frames)
  }
}
