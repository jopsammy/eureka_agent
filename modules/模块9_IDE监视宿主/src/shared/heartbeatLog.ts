/**
 * heartbeatLog.ts——心跳对账日志格式单点（G-2 定型；cherry 看门狗与 sandbox
 * 探针共用同一格式函数，防双份漂移）。
 *
 * 格式（单行，键值对，机器可复算）：
 *   [host-hb] ts=<ISO8601> dir=in  seq=<n> rss=<MB> watched=<n> lastFrameSeq=<n>
 *   [host-hb] ts=<ISO8601> dir=out ackSeq=<n> rttMs=<n>
 * dir=in  = 子→主 heartbeat 到达；dir=out = 主→子 heartbeat-ack 发出。
 * 时间线证据链要求（G-2 闭合判据）：ts 序列须可由第三方复算判挂/恢复窗口。
 */

/** 对账条目（in 方向携带 heartbeat 载荷摘要；out 方向携带 ack 关联与处理耗时）。 */
export interface HeartbeatReconcileEntry {
  /** 墙钟时刻（Unix 毫秒）。 */
  atMs: number
  /** in = 子→主心跳到达；out = 主→子应答发出。 */
  dir: 'in' | 'out'
  /** 心跳序号（dir=out 时为回执的 ackSeq）。 */
  seq: number
  /** 子进程 RSS（字节，仅 in）。 */
  rssBytes?: number
  /** 子进程当前监听 root 数（仅 in）。 */
  watchedCount?: number
  /** 子进程最近已发出的 frame-batch seq（仅 in）。 */
  lastFrameSeq?: number
  /** 处理耗时（毫秒，仅 out：自收到心跳到发出 ack）。 */
  rttMs?: number
}

/** 单行格式化（纯函数；ISO 时间戳 + 固定键序，第三方可逐行复算时间线）。 */
export function formatHeartbeatReconcileLine(entry: HeartbeatReconcileEntry): string {
  const ts = new Date(entry.atMs).toISOString()
  if (entry.dir === 'in') {
    const rssMb = entry.rssBytes === undefined ? '?' : (entry.rssBytes / 1024 / 1024).toFixed(1)
    return (
      `[host-hb] ts=${ts} dir=in seq=${entry.seq} rss=${rssMb}MB ` +
      `watched=${entry.watchedCount ?? '?'} lastFrameSeq=${entry.lastFrameSeq ?? '?'}`
    )
  }
  return `[host-hb] ts=${ts} dir=out ackSeq=${entry.seq} rttMs=${entry.rttMs ?? 0}`
}
