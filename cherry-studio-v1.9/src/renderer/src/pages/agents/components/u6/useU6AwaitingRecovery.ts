/**
 * D-B5-2 awaitingHuman 桶账本反查重建轮询（f13 T7.5 裁决 D6 选项 B，2026-09-24）。
 *
 * 变更文档：.trae/documents/20260924_模块8_awaiting重建与裁决忽略态.md。
 *
 * 缺陷：reload 后 u6Signal.awaitingHuman 桶清空（persist blacklist 瞬态设计）而账本
 * 恒 awaiting_human、中心 pending 经 persist 恢复——awaiting 状态条不重建（分叉，
 * evidence/B5/case37_d_b5_4b_reload_recover/）。
 *
 * 修复：账本反查重建（波普尔三选一之 c 对账收口）——与 D-B4-B 先例
 * useU6GovernanceLedgerReconcile **同型同源**（复用同一账本端点
 * GET /api/governance/session/:sid/submissions + 有界轮询 + store reducer）：
 * 恢复期按中心 pending 条目固化的核会话 id（entry.signal_session_id）拉账本，
 * status=awaiting_human 的挂起请示经 u6SignalActions.awaitingRecovered 重建合成
 * 信号入桶（状态条据 foldAwaitingEntries 折叠呈现）。
 *
 * OB-9 现行口径：重建仅对 UI active 会话呈现——依赖键按 entry.channel_session_id
 * === 当前会话过滤（无 channel 戳旧条目跳过，不猜键；D1 落地后另行重判）。
 *
 * 窗口标定（标定纪律：底噪来源 × 安全系数，可复算——同型同源引用 D-B4-B）：
 * - 轮询间隔 T = 4s——底噪依据：S3b 2026-08-24 x6 实测「submissions 轮询每 4s
 *   稳定 200」，端点往返实测 8-40ms（20260824_模块0_S3b可见性三缺口修复.md §十/§十三）；
 * - 重建窗口 N = T + 往返 + React 一帧 ≈ 4.1s（首拍立即）；消散窗口 N = 2T = 8s
 *   （最坏相位 ×2 覆盖单拍 fetch 失败重试一次）；
 * - 单轮 fetch 超时 5s = 往返最坏 40ms ×125（保守上界），不阻塞下一拍。
 *
 * 有界性（双停摆条件）：①无匹配 pending 条目（空集/会话不匹配/无键）→ 停；
 * ②桶内无合成前缀信号 → 停。悬挂自愈：桶内合成信号在场（即使中心已收口）→
 * 轮询不停 → 账本离开挂起态即移除 → 收敛停摆。unmount 清理。
 */
import { loggerService } from '@logger'
import { useEffect } from 'react'

import { useBridgeBaseUrlSync } from '@renderer/hooks/useBridgeBaseUrlSync'
import { useAppDispatch, useAppSelector } from '@renderer/store'
import { u6SignalActions, AWAITING_RECOVERED_SIGNAL_PREFIX } from '@renderer/store/u6Signal'

const logger = loggerService.withContext('useU6AwaitingRecovery')

// F14d/SB8·F-1（D3）：桥接 base URL **不再**硬编码 8770——改经主进程 IPC
// （`ApiServer_GetStatus` 的 `bridgeBaseURL` → runtime store 瞬态字段）取**本实例实际口**。
// store 未回填/不可解析（null）→ 失败关闭（当轮不请求，下轮重试）。渲染层不直接读文件。

/** 轮询间隔（ms）——标定依据见文件头窗口标定注释。 */
const POLL_INTERVAL_MS = 4_000

/** 单轮 fetch 超时（ms）——标定依据见文件头窗口标定注释。 */
const FETCH_TIMEOUT_MS = 5_000

/** 单会话一轮反查：拉账本投影 → ok 才交 reducer（失败/异常当轮放弃，下轮重试）。
 *  `bridgeBaseURL` 为本实例实际口（经主进程 IPC 回填）；调用方保证非空。 */
async function recoverSession(
  dispatch: ReturnType<typeof useAppDispatch>,
  bridgeBaseURL: string,
  sessionId: string
): Promise<void> {
  try {
    const res = await fetch(`${bridgeBaseURL}/api/governance/session/${encodeURIComponent(sessionId)}/submissions`, {
      signal: AbortSignal.timeout(FETCH_TIMEOUT_MS)
    })
    if (!res.ok) {
      logger.warn('awaiting 反查 HTTP 非 2xx，当轮放弃', { sessionId, status: res.status })
      return
    }
    const json = (await res.json()) as { data?: { ok?: unknown; submissions?: unknown }; ok?: unknown; submissions?: unknown }
    // 桥接成功响应形如 {data:{ok,submissions}}（_send_success 信封）；双形态兼容
    const data = json?.data ?? json
    if (!data || (data as { ok?: unknown }).ok !== true) {
      logger.warn('awaiting 反查返回 ok!=true，当轮放弃', { sessionId })
      return
    }
    const submissions = Array.isArray((data as { submissions?: unknown }).submissions)
      ? ((data as { submissions?: unknown[] }).submissions as { submission_id?: unknown; status?: unknown }[])
      : []
    dispatch(u6SignalActions.awaitingRecovered({ sessionId, submissions }))
  } catch (error) {
    // 失败关闭：桥接不可达/超时不动桶（不伪造挂起也不清空），下轮自然重试
    logger.warn('awaiting 反查轮失败（下轮重试）', { sessionId, error: String(error) })
  }
}

/**
 * awaitingHuman 桶账本反查重建轮询（挂载于 AgentChat 主会话视图——状态条呈现位
 * 在场即组件挂载即轮询，与 D-B4-B「badge 在场=组件挂载=轮询」同型）。
 *
 * @param channelSessionId 当前 UI active 的 cherry 会话 id（OB-9 口径过滤键；
 * null/undefined（子会话只读视图/无激活会话）→ 零轮询。
 */
export function useU6AwaitingRecovery(channelSessionId?: string | null): void {
  const dispatch = useAppDispatch()
  // F14d/SB8·F-1 批4（D3 残余 U-6/U-7）：周期经 IPC 刷新桥实际 base URL（桥崩/口变后收敛新口）。
  useBridgeBaseUrlSync()
  // F14d/SB8·F-1（D3）：本实例桥实际 base URL（经主进程 IPC 回填；null = 未回填/不可解析 → 失败关闭）
  const bridgeBaseURL = useAppSelector((state) => state.runtime?.bridgeBaseURL ?? null)
  // 依赖键 = 中心 pending governance 条目（channel 匹配当前 UI 会话）的核会话 id
  // 去重集 ∪ 桶内合成前缀信号的核会话集（悬挂自愈）——稳定字符串避免每 dispatch 重建
  const sessionKey = useAppSelector((state) => {
    const ids = new Set<string>()
    const active = typeof channelSessionId === 'string' && channelSessionId ? channelSessionId : null
    for (const id of state.u6Adjudication.order) {
      const entry = state.u6Adjudication.byQuestionId[id]
      // OB-9：仅 UI active 会话的挂起条目参与重建（无 channel 戳旧条目跳过——不猜键）
      if (
        entry &&
        entry.status === 'pending' &&
        entry.source === 'governance_submission' &&
        entry.signal_session_id &&
        active !== null &&
        entry.channel_session_id === active
      ) {
        ids.add(entry.signal_session_id)
      }
    }
    // 悬挂自愈：桶内合成前缀信号在场（轮询驱动的消散通道）——跨会话清理悬挂
    for (const signalId of state.u6Signal.awaitingHuman) {
      if (!signalId.startsWith(AWAITING_RECOVERED_SIGNAL_PREFIX)) continue
      const signal = state.u6Signal.bySignalId[signalId]
      if (signal?.session_id) ids.add(signal.session_id)
    }
    return [...ids].sort().join(',')
  })

  useEffect(() => {
    if (!sessionKey) return
    // 失败关闭：桥实际 base URL 未回填/不可解析 → 当轮不请求（不 fail-open 打错口），下轮重试
    if (!bridgeBaseURL) {
      logger.warn('桥实际 base URL 未回填（主进程 IPC）——本轮跳过反查，下轮重试', { sessionKey })
      return
    }
    const sessionIds = sessionKey.split(',')
    // 首拍立即反查（reload 后首窗口尽早重建），此后按 T 周期
    for (const sid of sessionIds) void recoverSession(dispatch, bridgeBaseURL, sid)
    const timer = setInterval(() => {
      for (const sid of sessionIds) void recoverSession(dispatch, bridgeBaseURL, sid)
    }, POLL_INTERVAL_MS)
    return () => clearInterval(timer)
  }, [sessionKey, dispatch, bridgeBaseURL])
}

export default useU6AwaitingRecovery
