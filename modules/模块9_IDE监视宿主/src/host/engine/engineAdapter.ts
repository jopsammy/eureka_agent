/**
 * engineAdapter.ts——I1 引擎适配接口（v3 §2.8 接口签名四件之一；G-2 落接口 +
 * stub 实现，G-3a 落地 parcel/fs.watch 双真身——入口与 runtime 零改动换引擎）。
 *
 * 契约约束（增强B 机制级修正四项的接口面）：
 * - start 必须先做自检（subscribe 生效后端的行为侧判据，scanMs 打点回传）；
 * - watchRoots/unwatchRoots 幂等（T13 watchRoot 幂等语义；增/删单飞串行化由
 *   实现内承担，N-11）；
 * - 帧只经 onFrames 回调出引擎（frameEmitter 装配在 runtime 侧，postMessage
 *   唯一出口）；
 * - close 必须先 unwatchAll 再释放（N-13 退出期路径）。
 */
import type { ConfigPayload, FsEventFrame } from '../../shared/protocol'

/** 引擎自检结果（engine-self-check 消息的载荷投影，backend/ok/scanMs 三必填）。 */
export interface EngineSelfCheckResult {
  backend: 'parcel-windows' | 'fs-watch-recursive'
  ok: boolean
  scanMs: number
  detail?: string
}

/**
 * 引擎故障上报（fault-report 消息的引擎侧来源；kind 对齐契约 FaultReportPayload.kind
 * 的 engine-overflow / callback-exception 两值——S-B7 回调异常与 N-1 溢出重订阅）。
 */
export interface EngineFault {
  kind: 'engine-overflow' | 'callback-exception'
  detail: string
}

export interface EngineAdapter {
  /** 启动 + 自检（失败也返回 ok=false 而非抛出——fail-visible 由上报链路承担）。 */
  start(config: Required<ConfigPayload>): Promise<EngineSelfCheckResult>
  /** 增监听（幂等：已监听不重复挂载）。 */
  watchRoots(roots: string[]): void
  /** 停监听（幂等：未监听条目忽略）。 */
  unwatchRoots(roots: string[]): void
  /** 当前实际监听 root 清单（heartbeat.watchedRoots 对账载荷的引擎侧来源）。 */
  getWatchedRoots(): string[]
  /** 帧出口（引擎事件 → 帧批的唯一回调口；runtime 侧装配 seq/封送）。 */
  onFrames(listener: (frames: FsEventFrame[]) => void): void
  /** 关停（先 unwatchAll 再释放；幂等）。 */
  close(): Promise<void>
}
