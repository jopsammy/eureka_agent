import { loggerService } from '@logger'
import { useAppDispatch, useAppStore } from '@renderer/store'
import { setBridgeBaseURLAction } from '@renderer/store/runtime'
import { useEffect } from 'react'

const logger = loggerService.withContext('useBridgeBaseUrlSync')

/**
 * F14d/SB8·F-1 批4（D3 残余 U-6/U-7）：桥 base URL 周期性收敛。
 *
 * 背景（批3 O-1，ledger/F14a_70）：`runtime.bridgeBaseURL` 仅由 `useApiServer.checkApiServerStatus`
 * 在页面挂载 / `ApiServer_Ready` 时回填——桥崩重启（F-5）/ 桥口顺延（B1）后渲染层 store 陈旧，
 * U6 治理对账/awaiting 反查下轮仍打旧口（Fail-open 打旧口）。本 hook 以固定周期经**既有** IPC
 * `ApiServer_GetStatus`（主进程经 sidecar 解析**实际口**）刷新 store，使桥口变化后 **≤1 拍收敛到新口**。
 *
 * 窗口标定（标定纪律：底噪来源 × 安全系数）：SYNC_INTERVAL=4s——与 U6 消费方轮询同拍
 * （`useU6GovernanceLedgerReconcile` / `useU6AwaitingRecovery` 的 POLL_INTERVAL_MS=4s，
 * 底噪依据见其头注 S3b 2026-08-24 x6 实证），故口变后最坏 = 消费方一拍（4s）内收敛，
 * 与「消散窗口 N=2T=8s」同量级；单次 IPC 往返 << 端点往返 8-40ms。取 4s 即「同拍」安全值。
 *
 * 失败关闭：IPC 异常 → 保留旧值（消费方 null/失败分支兜底，不 fail-open 清空），下轮重试。
 */
export const BRIDGE_BASE_URL_SYNC_INTERVAL_MS = 4_000

export function useBridgeBaseUrlSync(intervalMs = BRIDGE_BASE_URL_SYNC_INTERVAL_MS): void {
  const dispatch = useAppDispatch()
  const store = useAppStore()

  useEffect(() => {
    let cancelled = false

    const tick = async (): Promise<void> => {
      try {
        const status = await window.api.apiServer.getStatus()
        if (!cancelled) {
          const next = status.bridgeBaseURL ?? null
          // F17 R6-St2b（2026-10-07）：no-op 门控——同值不派发。原实现每 4s 无条件派发 ⇒
          // runtime slice 新对象 ⇒ 全体 useRuntime 订阅者随拍重渲染（渲染成本攻坚批实证项）。
          if (store.getState().runtime.bridgeBaseURL !== next) {
            dispatch(setBridgeBaseURLAction(next))
          }
        }
      } catch (error) {
        // 失败关闭：IPC 不可达 → 保留旧值（消费方失败分支兜底），下轮重试
        logger.warn('桥 base URL 周期刷新失败（保留旧值，下轮重试）', { error: String(error) })
      }
    }

    const timer = setInterval(() => void tick(), intervalMs)
    return () => {
      cancelled = true
      clearInterval(timer)
    }
  }, [dispatch, store, intervalMs])
}

export default useBridgeBaseUrlSync
