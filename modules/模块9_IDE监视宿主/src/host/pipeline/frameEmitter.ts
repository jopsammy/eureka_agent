/**
 * frameEmitter.ts——postMessage 唯一出口 + 帧批分片（v3 §一 host/pipeline 三件之三；
 * 增强C §C2.5 注入式探针 t3 打点位）。
 *
 * 职责：
 * - 唯一出口：host 侧一切 postMessage 经本类（帧批/心跳/ack/fault 同口），
 *   静态断言钉死（host/__tests__/frameOutlet.assert.test.ts）；
 * - 发送侧契约校验：encode() 在本侧炸坏消息，不推上 MessagePort（G-2 语义原样）；
 * - t3 打点：frame-batch postMessage 处 mark('t3_post') + frames_emitted 计数
 *   （生产 noOp/Counting 零开销；测试 FullProbe 全量）；
 * - 2MB 大帧封送策略（clocks.FRAME_BATCH_MAX_BYTES）：超限**分片**——按帧序切块，
 *   每块独立 frame-batch（seq 单调连续）；零截断、零丢帧；单帧自身超上限时
 *   独占一批（内容闸门 FRAME_CONTENT_MAX_BYTES 在更上游，此处不重复拦截）。
 */
import { FRAME_BATCH_MAX_BYTES } from '../../shared/clocks'
import { noOpProbe, type PerfProbe } from '../../shared/perfProbe'
import { PROTOCOL_VERSION, encode, type FsEventFrame, type HostMessage } from '../../shared/protocol'

/** parentPort 最小结构面（与 hostRuntime.HostPortLike 同形，避免循环依赖）。 */
export interface EmitterPortLike {
  postMessage(message: unknown): void
}

export class FrameEmitter {
  private frameSeq = 0
  private msgSeq = 0
  private readonly probe: PerfProbe
  private readonly now: () => number

  constructor(
    private readonly port: EmitterPortLike,
    probe: PerfProbe = noOpProbe,
    now: () => number = () => Date.now()
  ) {
    this.probe = probe
    this.now = now
  }

  /** 协议消息唯一出口（发送侧 encode 校验后 postMessage）。 */
  send(msg: HostMessage): void {
    this.port.postMessage(encode(msg))
  }

  /** 消息 id 发生器（ack 关联键；生命周期内单调）。 */
  nextId(): string {
    return `h${this.msgSeq++}`
  }

  /**
   * 帧出口：帧批 → frame-batch（2MB 分片策略）。
   * 分片判据 = JSON 序列化字节数（结构化克隆成本的保守上界代理）。
   * 返回已发出的批数（观测面）。
   */
  emitFrames(frames: FsEventFrame[]): number {
    if (frames.length === 0) return 0
    const chunks = chunkFrames(frames, FRAME_BATCH_MAX_BYTES)
    for (const chunk of chunks) {
      this.probe.mark('t3_post')
      this.send({
        version: PROTOCOL_VERSION,
        type: 'frame-batch',
        id: this.nextId(),
        payload: { seq: this.frameSeq++, frames: chunk, emittedAtMs: this.now() }
      })
      this.probe.increment('frames_emitted')
    }
    return chunks.length
  }

  /** 最近已发出的 frame-batch seq（heartbeat lastFrameSeq 对账面；无帧时 -1）。 */
  get lastFrameSeq(): number {
    return this.frameSeq - 1
  }
}

/**
 * 分片纯函数（可独立断言）：保持帧序，逐帧估算 JSON 字节，累计超 maxBytes 即切批；
 * 单帧超 maxBytes → 独占一批（显式策略：不截断、不丢弃）。
 */
export function chunkFrames(frames: readonly FsEventFrame[], maxBytes: number): FsEventFrame[][] {
  const chunks: FsEventFrame[][] = []
  let current: FsEventFrame[] = []
  let currentBytes = 0
  for (const frame of frames) {
    const bytes = Buffer.byteLength(JSON.stringify(frame), 'utf8')
    if (current.length > 0 && currentBytes + bytes > maxBytes) {
      chunks.push(current)
      current = []
      currentBytes = 0
    }
    current.push(frame)
    currentBytes += bytes
  }
  if (current.length > 0) chunks.push(current)
  return chunks
}
