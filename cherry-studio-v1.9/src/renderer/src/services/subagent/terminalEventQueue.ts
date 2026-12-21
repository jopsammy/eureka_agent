/**
 * R17-NOTIFY（2026-11-20）：终态窗口事件「同帧合并派发」。
 *
 * 背景（.trae/documents/20261120_模块0_R17NOTIFY终端事件合帧.md）：
 * 一次人类停止会同时产生 N 个 sibling 终态帧 + 1 条 root record。R17-CLEAN2 证据显示
 * 每个 `eureka:cluster-terminal` 都在自己的 task 里同步触发 `setFacts` → 集群树 vm 重建 →
 * label 全量重解/重测（每周期 ~140–350ms），N 个事件串行提交，root 被排到最后
 * ⇒ `notify_gap` p50 ≈ 749ms（占 B_render ~89%）。
 *
 * 本模块只合并「窗口事件通知」：事实写入（`rememberTerminalFact`）、registry `driveTo`、
 * 父块收敛仍在调用点同步完成；同批事件被推迟到**一个宏任务**内一次性派发，使 React 把
 * 多次 `setFacts` 批处理为一次 commit（不改变任何事实语义 / 不丢事件 / 保序）。
 *
 * 纪律：
 * - 只读派发面；不写产品状态、不 await、不抛。
 * - 回滚：`globalThis.__eureka_terminal_event_batch = false` ⇒ 逐字回退同步派发（A/B 臂）。
 * - 上限 `MAX_PENDING`：异常洪泛时先 flush 再入队（有界，不无界增长）。
 */

export type TerminalEventName = 'eureka:cluster-terminal' | 'eureka:session-terminal'

interface QueuedTerminalEvent {
  name: string
  detail: unknown
}

const BATCH_FLAG = '__eureka_terminal_event_batch'
const MAX_PENDING = 256

const pending: QueuedTerminalEvent[] = []
let scheduled = false
let epoch = 0
let channel: MessageChannel | null = null

const isBatchEnabled = (): boolean => {
  try {
    const value = (globalThis as Record<string, unknown>)[BATCH_FLAG]
    return value !== false
  } catch {
    return true
  }
}

const dispatchNow = (name: string, detail: unknown): void => {
  try {
    if (typeof window === 'undefined' || typeof CustomEvent !== 'function') return
    window.dispatchEvent(new CustomEvent(name, { detail }))
  } catch {
    /* 事件派发 best-effort：事实已在调用点收敛，失败不反向破坏收口链。 */
  }
}

const flushNow = (): void => {
  scheduled = false
  if (pending.length === 0) return
  const batch = pending.splice(0, pending.length)
  for (const item of batch) dispatchNow(item.name, item.detail)
}

const schedule = (): void => {
  if (scheduled) return
  scheduled = true
  const token = epoch
  try {
    if (typeof MessageChannel === 'function') {
      if (!channel) {
        channel = new MessageChannel()
        channel.port1.onmessage = () => {
          // 测试隔离：reset 后旧 token 的消息必须被忽略，避免跨用例提前 flush。
          if (token !== epoch) return
          flushNow()
        }
      }
      channel.port2.postMessage(0)
      return
    }
  } catch {
    /* 回退到宏任务定时器 */
  }
  setTimeout(() => {
    if (token !== epoch) return
    flushNow()
  }, 0)
}

/**
 * 入队一个终态窗口事件。开关关闭（`__eureka_terminal_event_batch === false`）时同步派发。
 */
export const enqueueTerminalEvent = (name: TerminalEventName, detail: unknown): void => {
  if (!isBatchEnabled()) {
    dispatchNow(name, detail)
    return
  }
  if (pending.length >= MAX_PENDING) flushNow()
  pending.push({ name, detail })
  schedule()
}

/** 测试用：立即冲掉当前批次（生产路径不调用）。 */
export const __flushTerminalEventsForTests = (): void => {
  flushNow()
}

/**
 * 立即冲掉当前批次（生产路径：root record 投影后调用）。
 *
 * 动机（R17-NOTIFY live A/B）：若 root 事实也被推迟到宏任务，已排队的 sibling IPC 任务
 * 会先跑（各 ~200ms 面板 commit），root 反而更晚。root 记录到达时同步 flush 可把
 * 「已入队的 sibling + root」并入**同一 task**（一次 commit），且不把 root 排在兄弟任务之后。
 */
export const flushTerminalEvents = (): void => {
  flushNow()
}

/** 测试用：当前待派发条数。 */
export const __pendingTerminalEventCountForTests = (): number => pending.length

/** 测试用：清空队列并作废旧 token（不触碰已派发事件）。 */
export const __resetTerminalEventQueueForTests = (): void => {
  pending.length = 0
  scheduled = false
  epoch += 1
}
