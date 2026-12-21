/**
 * watcherHost.ts——I2 宿主外观接口 + 环境选型工厂（cherry 主进程侧，G-4）。
 *
 * 设计真相源（增强C §C2.4-I2 + D1 补齐 seed）：
 * - idePanelIpc 只见本接口，不见 chokidar / pipeline / guard / MessagePort 实现
 *   （C2.3 禁止方向：idePanelIpc 不得 import engine/ 与 client/ 内部实现）；
 * - 双形态同接口：createInProcessHost（进程内假身/过渡态）与
 *   createUtilityProcessHost（跨进程真身）——行为漂移由双形态契约套件封死
 *   （增强C C3-② 机械化判别）。
 *
 * FsEventFrame 真相源纪律（C-越5）：类型自 '@watcher-host'（模块9 shared/protocol.ts
 * 投影 public/schema/ide_panel/frames.schema.json）取，**不经模块8 @ide-panel/governance
 * 转引**——模块9↔模块8 零依赖边，公共契约为唯一交汇点。
 *
 * 选型（D3，G-5 生产跃迁）：
 * - 缺省 = createUtilityProcessHost()（**生产真身**：utilityProcess 隔离 + 复验地板 +
 *   stateMirror/frameReconciler；F7 收益真正生效）；
 * - WATCHER_HOST_CLIENT=inprocess → createInProcessHost()（**kill-switch 即时回退**
 *   过渡形态；亦供双形态套件/无 Electron 上下文测试）。
 * 生产行为跃迁，真机验证窗口 = G-6a 压测 / G-7b 联合活测；回退 = 置该 env（见变更文档 §2.4）。
 */
import type { FsEventFrame } from '@watcher-host'

import { createInProcessHost } from './inProcessHost'
import { createUtilityProcessHost } from './utilityProcessHost'

/**
 * 宿主健康/降级事件（F7 §七 降级可见性；add-only）。
 *
 * 注意：本载荷为**新增 ad-hoc IPC 载荷**，未落 `public/schema/`（public/ 受保护，
 * 契约化需走 s0601 提请人类授权）——见变更文档
 * .trae/documents/20260914_模块8_watcher降级可见性.md §未闭合项。
 */
export type WatcherHealthState = 'STOPPED' | 'RUNNING' | 'BACKOFF' | 'QUIESCED'

/** 事件来源分类：state-change = 生命周期状态翻转；fault = 子进程 fault-report；recovered = 降级后恢复。 */
export type WatcherHealthKind = 'state-change' | 'fault' | 'recovered'

export interface WatcherHealthEvent {
  /** 事件时刻的宿主生命周期状态（hostLifecycle.ts:44 同域）。 */
  state: WatcherHealthState
  kind: WatcherHealthKind
  /** fault 透传 detail（或 kind）；其余为空。 */
  detail?: string
  /** 事件时刻毫秒时间戳。 */
  atMs: number
}

/**
 * f9-blackbox #23（2026-09-18 人类授权 add-only，四文件访问器之一）：
 * 宿主健康只读快照——生命周期状态 + 看门狗挂起标志 + 末次心跳（seq/rssBytes/
 * watchedRoots/lastFrameSeq，宿主协议 heartbeat 载荷原样投影）。
 * 黑盒 WCH-HEARTBEAT 探针的读取面；只读，零行为变更。
 */
export interface WatcherHostHealthSnapshot {
  state: WatcherHealthState
  isHung: boolean
  lastHeartbeatAtMs: number | null
  lastHeartbeat: { seq: number; rssBytes: number; watchedRoots: readonly string[]; lastFrameSeq: number } | null
  /**
   * 期望监听根全量（1.3.0 E29-α P0-B，add-only 可选）：stateMirror 只读投影——
   * 与 lastHeartbeat.watchedRoots（实际）并排即监视漂移可判（设计档 §1.6 #5：
   * 已采集被拦截面）。缺省（宿主无 mirror 面，如进程内假身）= null，不编造。
   */
  desiredRoots?: readonly string[] | null
  /**
   * 期望 vs 实际根差集（1.4.0 E29-β P1-C，add-only 可选）：desiredRoots 与
   * lastHeartbeat.watchedRoots 在**归一化后**（分隔符/盘符/畸形根统一）字面比较的差集。
   * 缺省（无心跳或无 mirror 面）= null，不编造。
   */
  rootsDiff?: { missing: readonly string[]; extra: readonly string[] } | null
}

/**
 * I2 宿主外观接口（idePanelIpc 的唯一暴露面）。
 *
 * 注：seedFingerprint/expectWrite 声明为 `void | Promise<void>`——设计档 D1 原文为
 * 纯 void；本轮实现态返回 Promise，调用侧统一 await（否则读取器返回前的
 * 「saveFile 后零重建」确定性断言会与异步 seed 竞态）。语义零收窄，见变更文档 §2.3。
 */
export interface WatcherHost {
  /** 建立监听（幂等对账：返回调用后 watching 全量，同现行 IPC 契约语义）。 */
  watchRoots(roots: readonly string[]): Promise<readonly string[]>
  /** 解除监听（对未监听项幂等；返回调用后 watching 全量）。 */
  unwatchRoots(roots: readonly string[]): Promise<readonly string[]>
  /** 帧出口订阅（帧逐字 = 公共契约 FsEventFrame，seq 信封已剥离；可多次注册）。 */
  onFrame(cb: (frame: FsEventFrame) => void): void
  /**
   * 宿主健康/降级事件订阅（F7 §七 降级可见性，add-only，可多次注册）。
   *
   * 归一自 WatcherHostClient 的 onStateChange + onFault：生命周期状态翻转
   * （BACKOFF/QUIESCED/STOPPED）+ 子进程 fault-report + 降级后恢复（RUNNING →
   * kind='recovered'）合成单一事件面。进程内假身无子进程生命周期 → 订阅可达但零发射。
   */
  onHealth(cb: (event: WatcherHealthEvent) => void): void
  /**
   * f9-blackbox #23（add-only，可选方法）：宿主健康只读快照。
   * 跨进程真身（UtilityProcessHost）实现；进程内假身无子进程生命周期 → 不实现
   * （undefined，消费方按 field_missing → UNKNOWN 处理，与契约判定口径一致）。
   */
  getHealthSnapshot?(): WatcherHostHealthSnapshot
  /** 面板打开文件（readFile 首载）→ 宿主建指纹基线 + 入复验兴趣集（D1 新增）。 */
  seedFingerprint(path: string): void | Promise<void>
  /** 面板自身写盘（saveFile）前登记预期写（D1，对应契约 expect-write）。 */
  expectWrite(path: string): void | Promise<void>
  /** 释放（幂等）：停监听/停子进程，不再产帧。 */
  dispose(): Promise<void>
}

/** 工厂可注入面（测试 D3 选型判据；缺省 = 两个真实现）。 */
export interface WatcherHostFactories {
  inProcess?: () => WatcherHost
  utility?: () => WatcherHost
}

/**
 * 环境选型工厂（D3）：缺省跨进程真身（生产）；WATCHER_HOST_CLIENT=inprocess 走
 * 进程内 kill-switch 回退形态。
 *
 * `factories` 仅供单测注入桩以断言选型判据（生产不传 = 真实现）。
 * 主进程单测环境经 vitest `test.env.WATCHER_HOST_CLIENT=inprocess` 钉过渡形态
 * （全局 electron mock 无 utilityProcess；真机验证窗口 = G-6a/G-7b）。
 */
export function createWatcherHostFromEnv(
  env: NodeJS.ProcessEnv = process.env,
  factories: WatcherHostFactories = {}
): WatcherHost {
  const makeInProcess = factories.inProcess ?? createInProcessHost
  const makeUtility = factories.utility ?? createUtilityProcessHost
  return env.WATCHER_HOST_CLIENT === 'inprocess' ? makeInProcess() : makeUtility()
}
