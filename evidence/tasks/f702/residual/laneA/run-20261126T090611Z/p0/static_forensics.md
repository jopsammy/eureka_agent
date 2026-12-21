# Lane-A P0 static forensics

```
==== R-10 hot-watch safety sweep (current 5s fixed) [9522-9622] ====
// ---- D2（W4-01，2026-11-26）：热扫改「事件驱动 + 增量」；1Hz 固定轮询移除 ------------------
// 背景：F19 R4c 原以 1000ms setInterval 直连核 GET /session 覆盖「事件投递腿淤塞 ~11.6s」窗口
// （e8nest live 实证：核 created 16:41:32.610 → cherry 送达 16:41:44.174）。该固定 1Hz 轮询在
// 活跃 turn 稳态下恒发 1 req/s（200 行首屏整表重拉），即使无新子会话 —— D2 以此为病灶。
//
// 新形态（保持 F19 R4c 覆盖语义，不回归投递淤塞）：
//   · 事件驱动主路：GES tap 观察 `session.created`（新子会话信号）⇒ 立即触发一次热扫；
//   · 低频安全扫兜底：`DELEGATION_HOT_SAFETY_SWEEP_INTERVAL_MS`（默认 5s，env 可覆写）固定节拍，
//     仅兜住漏收/淤塞窗口；节拍远低于原 1s，且仅在活跃 turn 存在时运行（无活跃 turn ⇒ 自停/不武装）。
//   · 增量：首屏（无 `start`）拉 200 行后以 `time_updated` 游标推进，后续仅请求 `start=<cursor>`
//     增量（核 v2 `/api/session` `start` = time_updated 下界；旧路由 `/session` 同义），不再整表重拉。
// 幂等原语不变：runDelegationBackfillOnce 单飞 + registerChildSession 查重 + delegationBackfilledIds
// ⇒ 保 D1 口径（K2C=0）与 R2 禁降级终序。
const DELEGATION_HOT_SAFETY_SWEEP_INTERVAL_MS: number = parsePositiveMsEnv(
  process.env.EUREKA_DELEGATION_HOT_SAFETY_MS,
  5000
)

let delegationHotWatchDeps: DelegationBackfillDeps | null = null
let delegationHotWatchSource: DelegationBackfillDeps | null = null
let delegationHotWatchTimer: ReturnType<typeof setInterval> | null = null
let delegationHotWatchUntap: (() => void) | null = null
/** 增量游标（毫秒，`time_updated` 下界）：null ⇒ 首屏（无 start）；否则下一拍仅拉 `start=cursor`。 */
let delegationHotSinceMs: number | null = null

/** 执行一次热扫（事件驱动 + 安全扫共用；单飞由 runDelegationBackfillOnce 保证）。
 *
 * 游标推进 = 覆盖区间 [prevCursor, nowAtSweepStart) 后前移（无缝隙、不重拉）；仅增量源且成功
 * （result !== null）时推进——源不可达（fail-closed 返回 null）时保持游标，下一拍重试该区间。 */
function runDelegationHotSweep(source: DelegationBackfillDeps): void {
  if (sessionRelay.listActiveKernelSessionIds().length === 0) {
    stopDelegationHotWatch()
    return
  }
  const sinceMs = delegationHotSinceMs
  const nextSinceMs = Date.now()
  const incremental = typeof source.listKernelSessionsHot === 'function'
  const lister = incremental
    ? () => source.listKernelSessionsHot!(sinceMs ?? undefined)
    : source.listKernelSessions
  void runDelegationBackfillOnce(lister, { hot: true })
    .then((result) => {
      if (result !== null && incremental) delegationHotSinceMs = nextSinceMs
    })
    .catch((error) => {
      logger.warn('delegation hot watch sweep error', {
        error: error instanceof Error ? error.message : String(error)
      })
    })
}

/**
 * 确保热扫在跑的接线入口（幂等）。
 *
 * - 生产：subscribeTurn 在登记活动 turn 后调用（无参 = 取 startDelegationPresentationBackfill
 *   落位的 deps）；deps 未接线（madoka 关/未启动）⇒ 零动作。
 * - 测试：显式传 deps 驱动（VITEST 无参守卫=零自动接线，与回填器自动接线守卫同款）。
 * - 事件驱动：注册 GES tap 观察 `session.created`（新子会话）⇒ 触发一次增量热扫；stop 时注销。
 * - 兜底：低频安全扫（≤ 1 次/安全间隔）；无活跃 turn ⇒ 自停；`unref` 不持进程。
 */
export function ensureDelegationHotWatch(deps?: DelegationBackfillDeps): void {
  if (!deps && process.env.VITEST) return
  const source = deps ?? delegationHotWatchDeps
  if (!source) return
  if (!delegationPresentationEnabled()) return
  if (delegationHotWatchTimer) {
    delegationHotWatchSource = source
    return
  }
  delegationHotWatchSource = source
  delegationHotSinceMs = null // 新 turn 窗口：首拍走首屏，其后增量
  delegationHotWatchTimer = setInterval(() => {
    const active = delegationHotWatchSource
    if (active) runDelegationHotSweep(active)
  }, DELEGATION_HOT_SAFETY_SWEEP_INTERVAL_MS)
  ;(delegationHotWatchTimer as { unref?: () => void }).unref?.()
  // 事件驱动主路：session.created（新子会话信号）⇒ 立即增量热扫（单飞，突发合并）。
  delegationHotWatchUntap = globalEventStream.tap((event) => {
    if ((event as { type?: unknown } | null)?.type !== 'session.created') return
    const active = delegationHotWatchSource
    if (active) runDelegationHotSweep(active)
  })
  logger.info('delegation hot watch started', {
    mode: 'event-driven+lowfreq-safety',
    safetyIntervalMs: DELEGATION_HOT_SAFETY_SWEEP_INTERVAL_MS
  })
}

/** 停止热扫（幂等；关停/测试隔离用）。 */
export function stopDelegationHotWatch(): void {
  if (delegationHotWatchTimer) {
    clearInterval(delegationHotWatchTimer)
    delegationHotWatchTimer = null
  }
  if (delegationHotWatchUntap) {
    delegationHotWatchUntap()
    delegationHotWatchUntap = null
  }
  delegationHotWatchSource = null
  delegationHotSinceMs = null
}

==== R-2 legacy list (current single-shot) [9940-9990] ====
/** 旧路由降级（v2 不可用时的有界兜底；显式 limit——绝不落回核默认 100）。
 *  limit 可覆写：K1 主回填默认 LEGACY_LIMIT；热扫轻量源用 PAGE_LIMIT（单请求有界）。 */
async function listKernelSessionsLegacy(
  limit: number = KERNEL_MIRROR_LEGACY_LIMIT,
  sinceMs?: number
): Promise<KernelMirrorSessionInfo[]> {
  const baseUrl = requireKernelMirrorBaseUrl()
  // D2：旧路由 `start` 亦为 time_updated 下界（仅更新方向）——增量游标同义透传。
  const sinceQuery =
    typeof sinceMs === 'number' && Number.isFinite(sinceMs) ? `&start=${Math.floor(sinceMs)}` : ''
  // D1-FIX（2026-11-26）：prokaryon 旧路由硬上限 200；默认 3000 必 400 ⇒ 首请求即夹上限。
  let effectiveLimit = clampLegacyListLimit(limit)
  const requestList = (): Promise<Response> =>
    fetch(`${baseUrl}/session?limit=${effectiveLimit}${sinceQuery}`, {
      signal: AbortSignal.timeout(GOVERNANCE_HTTP_TIMEOUT_MS)
    })
  let response = await requestList()
  // 对「limit 越界」400 做一次降级重试（解析服务端上限后 clamp 重发）；其余失败仍 fail-closed。
  if (!response.ok && response.status === 400) {
    const bodyText = await readResponseTextSafely(response)
    const serverMax = parseKernelSessionListLimitRangeMax(bodyText)
    if (serverMax !== null && serverMax < effectiveLimit) {
      logger.warn('kernel mirror legacy list limit rejected; retrying with server max', {
        requested: effectiveLimit,
        serverMax
      })
      effectiveLimit = serverMax
      response = await requestList()
    }
  }
  if (!response.ok) throw new Error(`kernel session list HTTP ${response.status}`)
  const body = (await response.json().catch(() => null)) as unknown
  // R17-FIX R-PANEL：与 v2 共用形状解析（旧路由真实信封 {sessions,next_cursor} + 行键
  // session_id；保留 Array / {data} 旧形）。形状彻底非法仍 fail-closed，不得静默空。
  const parsed = parseKernelSessionListPayload(body)
  if (parsed === null) throw new Error('kernel session list payload shape invalid')
  const rows = parsed.rows
  if (parsed.nextCursor) {
    logger.warn('kernel mirror legacy list has next_cursor (single-shot fallback; older sessions not fetched)', {
      listed: rows.length,
      effectiveLimit
    })
  } else if (rows.length >= effectiveLimit) {
    logger.warn('kernel mirror legacy list hit limit (possibly truncated; v2 /api/session unavailable)', {
      listed: rows.length,
      effectiveLimit
    })
  }
  return rows.map(mapKernelSessionRecord).filter((info): info is KernelMirrorSessionInfo => info !== null)
}


==== R-2 full mirror fallback [10042-10058] ====
    if (!page.nextCursor) return collected
    cursor = page.nextCursor
  }
  if (v2Unavailable) {
    logger.warn('kernel mirror list: v2 /api/session unavailable, fallback to legacy /session?limit', {
      legacyLimit: KERNEL_MIRROR_LEGACY_LIMIT,
      effectiveLimit: clampLegacyListLimit(KERNEL_MIRROR_LEGACY_LIMIT)
    })
    return listKernelSessionsLegacy()
  }
  logger.warn('kernel mirror list: page cap reached (bounded partial list returned)', {
    pages,
    listed: collected.length,
    maxPages: KERNEL_MIRROR_MAX_PAGES
  })
  return collected
}

==== R-7 entry f4 seed (stopGovernanceChild) [6517-6527] ====
  // R15 round3 · F4（面-A leader 裁决 / 人类方案）：**user stop 语义点**——进入 coordinator.stop（含 interrupt）
  // 之前，独立入口先发一次**有界 fresh**（复用 E11 `readKernelBusyFreshBounded`：`?fresh=1`、bypass
  // 120ms/500ms、500ms 超时、单在途），结果 **seed 进等待循环首拍（跳过首拍）**：
  // - seed===false（入口已 idle）⇒ 首拍直接 false，无需等被饿死的拍即结算（消除 T1/T3 尾于“入口已闲”场景）；
  // - seed===true（入口忙，正常）⇒ 首拍直接 true（跳过首拍自身 probe，少一次多余 poll），随后按原拍循环；
  // - seed==='unknown'（超时/不可达）⇒ **不注入**，回落原拍循环（绝不当 idle；T-13 口径不变）。
  // 幂等：`f4SeedConsumed` 一次性消费。N1 不受影响（N1 走 probeKernelBusyForStop 默认入口 + 测试自接默认
  // pollBusy，不经本生产 stopPollBusy 的 seed 路径）。成本：每次停止 +1 次本地 HTTP（受 500ms 超时/单在途约束）。
  const f4SeedBusy: boolean | 'unknown' = await readKernelBusyFreshBounded(kernelSessionId)
  let f4SeedConsumed = false
  const stopBusyState = createStopBusyProbeState()

```
