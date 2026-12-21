/**
 * D-B4-B 外部裁决对账轮询（f13-infra-sweep B4 批末，2026-09-23）。
 *
 * 变更文档：.trae/documents/20260923_模块0_U6裁决卡外部裁决同步修复.md。
 *
 * 缺陷：经桥接 reply 端点（HTTP 直连）裁决后账本终态，但 u6Adjudication 纯本地
 * store 无外部同步——「N 项待裁决」badge/请示卡永不消散（ledger/20 D-B4-B）。
 *
 * 修复：对账收口（波普尔三选一之 c）——存在 governance 型 pending 条目时，按其
 * 固化的核会话 id（entry.signal_session_id）有界轮询桥接备置端点
 * GET /api/governance/session/:sid/submissions（S3b 2026-08-24 渲染层轮询数据源，
 * v1.9 重写后未接线——本 hook 补接，纯 renderer：webSecurity:false 下直连不受
 * CORS 拦截，WindowService.ts:99），结果 dispatch ledgerReconciled 由 reducer
 * 按终态集收口（失败关闭语义见 store）。
 *
 * 窗口标定（标定纪律：底噪来源 × 安全系数，可复算）：
 * - 轮询间隔 T = 4s——底噪依据：S3b 2026-08-24 人类批准节奏 + x6 实测「父会话
 *   submissions 轮询每 4s 稳定 200」（20260824_模块0_S3b可见性三缺口修复.md §十），
 *   端点往返实测 8-40ms（同档 §十三 24 采样）；
 * - 消散窗口 N = 2×T = 8s——最坏相位（裁决恰落在轮询拍后）需等完整一拍 4s，
 *   ×2 覆盖单拍内 fetch 失败重试一次的余量；
 * - 单轮 fetch 超时 5s = 往返最坏 40ms ×125（保守上界），不阻塞下一拍。
 *
 * 有界性：无 governance 型 pending 条目（或全部无核会话键）→ 轮询停；unmount 清理。
 */
import { loggerService } from '@logger'
import { useEffect } from 'react'

import { useBridgeBaseUrlSync } from '@renderer/hooks/useBridgeBaseUrlSync'
import { useAppDispatch, useAppSelector } from '@renderer/store'
import { u6AdjudicationActions } from '@renderer/store/u6Adjudication'

const logger = loggerService.withContext('useU6GovernanceLedgerReconcile')

// F14d/SB8·F-1（D3）：桥接 base URL **不再**硬编码 8770——改经主进程 IPC
// （`ApiServer_GetStatus` 的 `bridgeBaseURL` → runtime store 瞬态字段）取**本实例实际口**。
// store 未回填/不可解析（null）→ 失败关闭（当轮不请求，下轮重试）。渲染层不直接读文件。

/** 轮询间隔（ms）——标定依据见文件头窗口标定注释。 */
const POLL_INTERVAL_MS = 4_000

/** 单轮 fetch 超时（ms）——标定依据见文件头窗口标定注释。 */
const FETCH_TIMEOUT_MS = 5_000

/** 单会话一轮对账：拉账本投影 → ok 才交 reducer（失败/异常当轮放弃，下轮重试）。
 *  `bridgeBaseURL` 为本实例实际口（经主进程 IPC 回填）；调用方保证非空。 */
async function reconcileSession(
  dispatch: ReturnType<typeof useAppDispatch>,
  bridgeBaseURL: string,
  sessionId: string
): Promise<void> {
  try {
    const res = await fetch(`${bridgeBaseURL}/api/governance/session/${encodeURIComponent(sessionId)}/submissions`, {
      signal: AbortSignal.timeout(FETCH_TIMEOUT_MS)
    })
    if (!res.ok) {
      logger.warn('治理账本对账 HTTP 非 2xx，当轮放弃', { sessionId, status: res.status })
      return
    }
    const json = (await res.json()) as { data?: { ok?: unknown; submissions?: unknown }; ok?: unknown; submissions?: unknown }
    // 桥接成功响应形如 {data:{ok,submissions}}（_send_success 信封）；双形态兼容
    const data = json?.data ?? json
    if (!data || (data as { ok?: unknown }).ok !== true) {
      logger.warn('治理账本对账返回 ok!=true，当轮放弃', { sessionId })
      return
    }
    const submissions = Array.isArray((data as { submissions?: unknown }).submissions)
      ? ((data as { submissions?: unknown[] }).submissions as { submission_id?: unknown; status?: unknown }[])
      : []
    dispatch(u6AdjudicationActions.ledgerReconciled({ submissions }))
  } catch (error) {
    // 失败关闭：桥接不可达/超时不动任何条目（不 fail-open 清空），下轮自然重试
    logger.warn('治理账本对账轮失败（下轮重试）', { sessionId, error: String(error) })
  }
}

/**
 * 外部裁决对账轮询（挂载于 U6AdjudicationCenter——badge 在场即组件挂载即轮询）。
 * pending 治理条目集变化时重建循环；空集自然停摆。
 */
export function useU6GovernanceLedgerReconcile(): void {
  const dispatch = useAppDispatch()
  // F14d/SB8·F-1 批4（D3 残余 U-6/U-7）：周期经 IPC 刷新桥实际 base URL（桥崩/口变后收敛新口）。
  useBridgeBaseUrlSync()
  // F14d/SB8·F-1（D3）：本实例桥实际 base URL（经主进程 IPC 回填；null = 未回填/不可解析 → 失败关闭）
  const bridgeBaseURL = useAppSelector((state) => state.runtime?.bridgeBaseURL ?? null)
  // 依赖键：governance 型 pending 条目的核会话 id 去重集（稳定字符串，避免每 dispatch 重建）
  const sessionKey = useAppSelector((state) => {
    const ids = new Set<string>()
    for (const id of state.u6Adjudication.order) {
      const entry = state.u6Adjudication.byQuestionId[id]
      if (entry && entry.status === 'pending' && entry.source === 'governance_submission' && entry.signal_session_id) {
        ids.add(entry.signal_session_id)
      }
    }
    return [...ids].sort().join(',')
  })

  useEffect(() => {
    if (!sessionKey) return
    // 失败关闭：桥实际 base URL 未回填/不可解析 → 当轮不请求（不 fail-open 打错口），下轮重试
    if (!bridgeBaseURL) {
      logger.warn('桥实际 base URL 未回填（主进程 IPC）——本轮跳过对账，下轮重试', { sessionKey })
      return
    }
    const sessionIds = sessionKey.split(',')
    // 首拍立即对账（裁决后首窗口尽早收敛），此后按 T 周期
    for (const sid of sessionIds) void reconcileSession(dispatch, bridgeBaseURL, sid)
    const timer = setInterval(() => {
      for (const sid of sessionIds) void reconcileSession(dispatch, bridgeBaseURL, sid)
    }, POLL_INTERVAL_MS)
    return () => clearInterval(timer)
  }, [sessionKey, dispatch, bridgeBaseURL])
}

export default useU6GovernanceLedgerReconcile
