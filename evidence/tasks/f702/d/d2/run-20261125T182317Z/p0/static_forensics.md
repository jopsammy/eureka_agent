# D2 P0 static forensics (read-only)
file=EAS lines=10198 bytes=484692
EAS_sha256=97E902B5B057108D971140393C5B5962A8ABEF0E93998F4719A128C06FB1E9CE

## symbol lines
--- DELEGATION_HOT_WATCH_INTERVAL_MS (3 hits) ---
  9528: const DELEGATION_HOT_WATCH_INTERVAL_MS = 1000
  9560: delegationHotWatchTimer = setInterval(tick, DELEGATION_HOT_WATCH_INTERVAL_MS)
  9562: logger.info('delegation hot watch started', { intervalMs: DELEGATION_HOT_WATCH_INTERVAL_MS })
--- setInterval(tick (1 hits) ---
  9560: delegationHotWatchTimer = setInterval(tick, DELEGATION_HOT_WATCH_INTERVAL_MS)
--- listKernelSessionsHot (5 hits) ---
  9257: * R17 K1：热扫专用轻量源（生产 = listKernelSessionsHotFromKernel，单请求首屏）。
  9260: listKernelSessionsHot?: () => Promise<KernelMirrorSessionInfo[]>
  9553: const lister = source.listKernelSessionsHot ?? source.listKernelSessions
  9953: export async function listKernelSessionsHotFromKernel(): Promise<KernelMirrorSessionInfo[]> {
  10158: listKernelSessionsHot: listKernelSessionsHotFromKernel,
--- ensureDelegationHotWatch (3 hits) ---
  1784: ensureDelegationHotWatch()
  9464: // F19 R4c：热扫 deps 落位（subscribeTurn 的 ensureDelegationHotWatch() 无参调用取用）
  9541: export function ensureDelegationHotWatch(deps?: DelegationBackfillDeps): void {
--- stopDelegationHotWatch (3 hits) ---
  9516: stopDelegationHotWatch()
  9549: stopDelegationHotWatch()
  9566: export function stopDelegationHotWatch(): void {
--- delegationHotWatchTimer (7 hits) ---
  9531: let delegationHotWatchTimer: ReturnType<typeof setInterval> | null = null
  9545: if (delegationHotWatchTimer) return
  9560: delegationHotWatchTimer = setInterval(tick, DELEGATION_HOT_WATCH_INTERVAL_MS)
  9561: ;(delegationHotWatchTimer as { unref?: () => void }).unref?.()
  9567: if (delegationHotWatchTimer) {
  9568: clearInterval(delegationHotWatchTimer)
  9569: delegationHotWatchTimer = null
--- runDelegationBackfillOnce (4 hits) ---
  9312: export function runDelegationBackfillOnce(
  9449: /** 导出单测可测面注记：runDelegationBackfillOnce 直接 export（G-1 主动触发路径）。 */
  9467: void runDelegationBackfillOnce(deps.listKernelSessions).catch((error) => {
  9554: void runDelegationBackfillOnce(lister, { hot: true }).catch((error) => {
--- listActiveKernelSessionIds (2 hits) ---
  3217: listActiveKernelSessionIds(): string[] {
  9548: if (sessionRelay.listActiveKernelSessionIds().length === 0) {
--- KERNEL_MIRROR_PAGE_LIMIT (6 hits) ---
  9755: const KERNEL_MIRROR_PAGE_LIMIT: number = parsePositiveIntEnv(
  9756: process.env.EUREKA_KERNEL_MIRROR_PAGE_LIMIT,
  9915: ? `limit=${KERNEL_MIRROR_PAGE_LIMIT}`
  9916: : `limit=${KERNEL_MIRROR_PAGE_LIMIT}&cursor=${encodeURIComponent(cursor)}`
  9956: `${baseUrl}/api/session?limit=${KERNEL_MIRROR_PAGE_LIMIT}`
  9961: return listKernelSessionsLegacy(KERNEL_MIRROR_PAGE_LIMIT)

## cadence quantification
DELEGATION_HOT_WATCH_INTERVAL_MS=1000
steady_state_req_per_s=1.0000 (1 tick = 1 GET /api/session first-screen)
idle_no_active_turn_req_per_s=0.0000 (timer only armed by subscribeTurn; self-stops on empty active set)
rows_per_tick=KERNEL_MIRROR_PAGE_LIMIT(default 200) — full first-screen re-fetch each tick, no since/cursor

## hot fetch URL construction (listKernelSessionsHotFromKernel)
  9944: /**
  9945:  * R17 K1 连带护栏：热扫专用轻量源（委派热扫 1s 节拍消费）——**仅 1 次请求**（v2 首屏按
  9946:  * time_created DESC，新子会话必在首屏；v2 不可用 ⇒ 旧路由单发 limit=页大小）。
  9947:  *
  9948:  * 防「全量分页源被 1s 节拍消费」的请求放大：K1 前热扫每拍 1 GET（默认 100 条）；若热扫
  9949:  * 复用全量分页源，单拍将升级为 ≤60 GET（2927 条约 15 GET）——活跃 turn 期 1s 节拍下
  9950:  * 请求/序列化载荷放大十几倍（§4.16 / §5.5 洪泛教训）。本轻量源保持与 K1 前同阶
  9951:  * （1 GET ≈ 200 条/拍）。冷启动/重连/核就绪的委派差集回填仍用全量源（低频触发）。
  9952:  */
  9953: export async function listKernelSessionsHotFromKernel(): Promise<KernelMirrorSessionInfo[]> {
  9954:   const baseUrl = requireKernelMirrorBaseUrl()
  9955:   const page = await fetchKernelSessionsPageV2(
  9956:     `${baseUrl}/api/session?limit=${KERNEL_MIRROR_PAGE_LIMIT}`
  9957:   )
  9958:   if (page !== null) {
  9959:     return page.rows.map(mapKernelSessionRecord).filter((info): info is KernelMirrorSessionInfo => info !== null)
  9960:   }
  9961:   return listKernelSessionsLegacy(KERNEL_MIRROR_PAGE_LIMIT)
  9962: }
  9963: 
  9964: async function fetchKernelSessionFromKernel(kernelSessionId: string): Promise<KernelMirrorSessionInfo | null> {
  9965:   try {

## frozen-region sha256 (verbatim line ranges)
  mirror_4243_4540 [4243-4540] lines=298 sha256=E733A0B050DA10133AA5D1BBCCC7C7C6AEF080259D83607247E0005F603056B6
  stop_fresh_4573_4765 [4573-4765] lines=193 sha256=9D3F4C7013C74B98ACCB0E1C2EEAFEA57DB37A9A71BD6DFA38ED531452E7E199
  ttl_120ms_4942_4946 [4942-4946] lines=5 sha256=38736B688D0CA4314789529F320D0B3C4343F144EE141AD19AEA90E114499BAC
  stop_governance_6500_6700 [6500-6700] lines=201 sha256=BEAB2911E5F40665C36E37991A316D5089DD452A5EE8FF2D3CF2BB83FA344135

## D1 requireKernelMirrorBaseUrl consumption points (must remain 5, same source)
  8194: const baseUrl = requireKernelMirrorBaseUrl()
  9254: /** 核全量会话源（生产 = listKernelSessionsFromKernel，D1 同源直连，经 requireKernelMirrorBaseUrl() fail-closed）。 */
  9523: // 1s 节拍：直连核 GET /session（D1 只读先例，同 requireKernelMirrorBaseUrl() fail-closed 解析），新子会话 ≤1s
  9707: function requireKernelMirrorBaseUrl(): string {
  9746: return requireKernelMirrorBaseUrl()
  9856: const baseUrl = requireKernelMirrorBaseUrl()
  9889: const baseUrl = requireKernelMirrorBaseUrl()
  9954: const baseUrl = requireKernelMirrorBaseUrl()
  9966: const baseUrl = requireKernelMirrorBaseUrl()

## D1 counters (must not regress)
  9703: let kernelMirrorBaseUrlResolveRejectedCount = 0
  9704: let kernelMirrorBaseUrlResolveSucceededCount = 0
  9710: kernelMirrorBaseUrlResolveRejectedCount++
  9719: kernelMirrorBaseUrlResolveRejectedCount++
  9724: kernelMirrorBaseUrlResolveSucceededCount++
  9735: return { rejected: kernelMirrorBaseUrlResolveRejectedCount, succeeded: kernelMirrorBaseUrlResolveSucceededCount }
  9740: kernelMirrorBaseUrlResolveRejectedCount = 0
  9741: kernelMirrorBaseUrlResolveSucceededCount = 0
