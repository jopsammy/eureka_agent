/**
 * debouncer.ts——fs-event 防抖合并器（trailing 合并语义）。
 *
 * 搬迁自 cherry src/main/services/idepanel/fsEventDebouncer.ts（E-C5 自证
 * 「零 fs 依赖（纯定时器逻辑）」，天然可跨进程共享），逐字语义保持：
 * - 同 path 窗口内多次变更 → 1 帧；kind 取最新（change→unlink 序列以 unlink 收口）；
 * - 窗口到期 trailing flush；插入序稳定（Map 保持首插入顺序，同 path 覆盖不换位）；
 * - 纯定时器逻辑，vi.useFakeTimers 可测。
 *
 * 差异仅两点（语义零变更）：①窗口缺省值改引 clocks.ts 单点（DEBOUNCE_MS）；
 * ②构造参数顺序调整为 (onFlush, windowMs)——必填回调前置（cherry 原为
 * (windowMs, onFlush)，搬迁后 cherry 侧调用点由 G-3a pipeline 接线时适配）。
 */
import { DEBOUNCE_MS } from './clocks'

export type FsEventKind = 'change' | 'add' | 'unlink'

/** 引擎原始事件（防抖输入）。 */
export interface RawFsEvent {
  root: string
  path: string
  kind: FsEventKind
}

export class FsEventDebouncer {
  private pending = new Map<string, RawFsEvent>()
  private timer: ReturnType<typeof setTimeout> | null = null

  constructor(
    private readonly onFlush: (events: RawFsEvent[]) => void,
    private readonly windowMs: number = DEBOUNCE_MS
  ) {}

  push(ev: RawFsEvent): void {
    this.pending.set(ev.path, ev)
    if (this.timer === null) {
      this.timer = setTimeout(() => this.flush(), this.windowMs)
    }
  }

  /** 窗口到期输出合并帧（插入序稳定：Map 保持首插入顺序，同 path 覆盖不换位）。 */
  flush(): RawFsEvent[] {
    if (this.timer !== null) {
      clearTimeout(this.timer)
      this.timer = null
    }
    const events = Array.from(this.pending.values())
    this.pending.clear()
    this.onFlush(events)
    return events
  }

  dispose(): void {
    if (this.timer !== null) {
      clearTimeout(this.timer)
      this.timer = null
    }
    this.pending.clear()
  }
}
