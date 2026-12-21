/**
 * perfProbe.ts——注入式性能探针（增强C §C2.5 原样落地；增强A §A2.2「不新建
 * perf 日志通道」——探针不是总线，无跨进程回传）。
 *
 * 挂点纪律（红线）：打点只允许出现在组件边界回调（引擎 onEvent 首行=t0、
 * debouncer flush 回调=t1、guard 返回处=t2、frameEmitter postMessage 处=t3、
 * renderer 收帧=t4），禁止进入业务分支内部。组件构造函数接收 probe 参数缺省
 * noOpProbe；测试形态换 FullProbe 即全量——被测代码路径与生产逐字相同。
 *
 * t0/t3 口径：契约 FrameBatchPayload.emittedAtMs 描述「frameEmitter t3 打点——
 * 注入式 PerfProbe 边界回调位」即本文件 t3_post。
 */

/** 打点位（组件边界回调五点位）。 */
export type ProbePoint = 't0_engine' | 't1_debounce' | 't2_guard' | 't3_post' | 't4_recv'

/** 计数器键（生产常态只留这两个计数——增强C §C2.5 createCountingProbe 口径）。 */
export type ProbeCounter = 'frames_emitted' | 'frames_received'

/** FullProbe 全量记录（测试形态 sink 载荷）。 */
export interface ProbeRecord {
  readonly point: ProbePoint
  readonly atMs: number
  readonly path?: string
}

export interface PerfProbe {
  mark(point: ProbePoint, path?: string): void
  increment(counter: ProbeCounter): void
}

/** 生产缺省：零开销（v8 内联空函数）。 */
export const noOpProbe: PerfProbe = {
  mark: () => {},
  increment: () => {}
}

/**
 * 生产常态：只留计数器（frames_emitted/frames_received），mark 为 no-op。
 * 计数快照经 snapshot() 拉取（心跳载荷/日志采样消费）。
 */
export interface CountingProbe extends PerfProbe {
  snapshot(): Readonly<Record<ProbeCounter, number>>
}

export function createCountingProbe(): CountingProbe {
  const counts: Record<ProbeCounter, number> = { frames_emitted: 0, frames_received: 0 }
  return {
    mark: () => {},
    increment(counter) {
      counts[counter] += 1
    },
    snapshot() {
      return { ...counts }
    }
  }
}

/** 测试形态：t0-t4 全量打点经 sink 外送（sink 由测试侧提供，探针本身零 IO）。 */
export function createFullProbe(sink: (rec: ProbeRecord) => void): PerfProbe {
  return {
    mark(point, path) {
      sink({ point, atMs: Date.now(), ...(path !== undefined ? { path } : {}) })
    },
    increment: () => {}
  }
}
