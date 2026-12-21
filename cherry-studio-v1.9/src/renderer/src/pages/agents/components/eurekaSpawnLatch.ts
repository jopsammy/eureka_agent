/**
 * F21 R8-1a/1b（2026-10-07，人类活测 OOM 连坐事故修复批）：多开/自迭代 spawn 的
 * **跨组件 latch**（模块级小件 + 订阅）——「任一 spawn 进行中，两侧按钮均 disabled/loading
 * 并给『已有实例正在启动…』提示」。
 *
 * 背景：此前 `SpawnInstanceButton` 的 `spawning` 只是本组件态（SelfIterationTrigger 同病），
 * 跨组件零协调——人类 90 秒内连点 3 次 spawn（各自独立 Electron + 核）触发资源风暴 OOM。
 * 主进程侧有 in-flight 守卫（EUREKA_SPAWN_IN_PROGRESS）兜底；本模块是**体验层前置面**：
 * 按钮在点击前即被拦（不发 IPC），并给出可见提示。
 *
 * 状态机（线性）：idle → active（begin；spawn IPC 发出前）→ idle（end；就绪/超时/失败/异常终态）。
 * 就绪跟踪 `trackSpawnReady` 同驻本件：三段式 toast（启动中 → 已就绪 / 启动失败）——spawn IPC
 * 返回仅代表进程已拉，**未就绪不得报「已拉起」**（人类 2026-10-07 反馈②）。
 *
 * 变更档：.trae/documents/20261007_模块0_R8多开自迭代体验与资源优化.md
 */
import { useSyncExternalStore } from 'react'

export interface SpawnLatchState {
  /** true = 有 spawn 流程进行中（spawn IPC 在飞 或 awaitReady 等待中）。 */
  active: boolean
  /** 进行中实例 tag（spawn 返回前为 null）。 */
  tag: string | null
}

let state: SpawnLatchState = { active: false, tag: null }
const listeners = new Set<() => void>()

const emit = (): void => {
  for (const listener of [...listeners]) listener()
}

export const spawnLatch = {
  getState: (): SpawnLatchState => state,
  subscribe: (listener: () => void): (() => void) => {
    listeners.add(listener)
    return () => {
      listeners.delete(listener)
    }
  },
  /** 开启 latch（spawn 确认点击时——先于 IPC，防同帧双触发）。 */
  begin: (tag: string | null = null): void => {
    state = { active: true, tag }
    emit()
  },
  /** 回填 tag（spawn IPC 成功后）。 */
  setTag: (tag: string): void => {
    if (state.active) {
      state = { active: true, tag }
      emit()
    }
  },
  /** 释放 latch（就绪/超时/失败/异常任一终态）。 */
  end: (): void => {
    state = { active: false, tag: null }
    emit()
  }
}

/** React 订阅钩子（useSyncExternalStore——SSR/并发安全；snapshot 为缓存对象，变更才换引用）。 */
export function useSpawnLatch(): SpawnLatchState {
  return useSyncExternalStore(spawnLatch.subscribe, spawnLatch.getState, spawnLatch.getState)
}

/** 固定 toast key：同一次多开流程的三段相位（启动中/就绪/失败）以 key 替换，不叠加。 */
const SPAWN_TOAST_KEY = 'eureka-spawn-status'

interface AwaitReadyDataLike {
  status?: string
  readyPorts?: { vite?: number; api?: number } | null
  error?: string | null
  waitedMs?: number
}

interface AwaitReadyEnvelopeLike {
  success?: boolean
  data?: AwaitReadyDataLike | null
  error?: string
}

/**
 * R8-1b：就绪三段式 toast（启动中 → 已就绪 / 启动失败）。
 *
 * - 「启动中」info（timeout:0 = 不自动关；等待期常驻）；
 * - awaitReady=ready → success「已就绪 {tag}（vite/api 实际口；日志路径）」；
 * - timeout/failed → error「启动失败：{tag}（原因；日志路径）」——不撒谎、不静默；
 * - awaitReady 通道缺席（旧 preload）→ warning「已拉起（就绪未验证）」诚实降级。
 *
 * 调用方负责 finally 释放 spawnLatch（本函数不触碰 latch——职责单一）。
 */
export async function trackSpawnReady(target: { instanceTag: string; logFile: string }): Promise<void> {
  const awaitReady = window.api?.eurekaInstance?.awaitReady
  window.toast?.info?.({
    key: SPAWN_TOAST_KEY,
    title: `启动中 ${target.instanceTag}…`,
    description: `首次构建/引导较慢（可等待）；日志 ${target.logFile}`,
    timeout: 0
  })
  try {
    if (!awaitReady) {
      window.toast?.warning?.({
        key: SPAWN_TOAST_KEY,
        title: `已拉起 ${target.instanceTag}（就绪未验证）`,
        description: `就绪判定通道不可用；请查看日志 ${target.logFile}`
      })
      return
    }
    const res = (await awaitReady(target.instanceTag)) as AwaitReadyEnvelopeLike | undefined
    const d = res?.data
    if (res?.success && d?.status === 'ready') {
      const rp = d.readyPorts
      window.toast?.success?.({
        key: SPAWN_TOAST_KEY,
        title: `已就绪 ${target.instanceTag}`,
        description: `${rp && typeof rp.vite === 'number' && typeof rp.api === 'number' ? `vite ${rp.vite} / api ${rp.api}；` : ''}日志 ${target.logFile}`
      })
      return
    }
    const reason = d?.error ?? res?.error ?? (d?.status === 'timeout' ? '等待就绪超时' : '就绪判定失败')
    window.toast?.error?.({
      key: SPAWN_TOAST_KEY,
      title: `启动失败：${target.instanceTag}`,
      description: `${reason}；日志 ${target.logFile}`
    })
  } catch (e) {
    window.toast?.error?.({
      key: SPAWN_TOAST_KEY,
      title: `启动失败：${target.instanceTag}`,
      description: `${e instanceof Error ? e.message : String(e)}；日志 ${target.logFile}`
    })
  }
}
