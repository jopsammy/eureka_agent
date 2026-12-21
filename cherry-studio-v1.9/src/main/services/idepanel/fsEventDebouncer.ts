/**
 * fs-event 防抖合并器（S4.5 T13 · E1，设计书 v2 E1.3 验收②/E1.4 翻车点②）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C1工作台面板落地.md §2.2。
 *
 * 语义：chokidar 原始事件按 path 在 100ms 窗口内合并（E1.4：事件风暴——
 * node_modules/构建产物 ignore 之外的残余风暴由本层吸收）；同 path 窗口内
 * 多次变更 → 1 帧；kind 取最新（change→unlink 序列以 unlink 收口）。
 * 零 fs 依赖（纯定时器逻辑，vi.useFakeTimers 可测）。
 */
export type FsEventKind = 'change' | 'add' | 'unlink'

/** chokidar 原始事件（防抖输入）。 */
export interface RawFsEvent {
  root: string
  path: string
  kind: FsEventKind
}

export const FS_EVENT_DEBOUNCE_MS = 100

export class FsEventDebouncer {
  private pending = new Map<string, RawFsEvent>()
  private timer: ReturnType<typeof setTimeout> | null = null

  constructor(
    private readonly windowMs: number = FS_EVENT_DEBOUNCE_MS,
    private readonly onFlush: (events: RawFsEvent[]) => void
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
