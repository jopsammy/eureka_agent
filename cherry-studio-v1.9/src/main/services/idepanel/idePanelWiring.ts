/**
 * C2 面板主进程 wiring（S4.5 T14 · Batch 2，2026-09-02）——生产单点接线入口。
 *
 * 变更文档：.trae/documents/20260902_模块0_C2人机协同交互面落地.md §2.4/§3.3。
 *
 * 接线三项（由 main/index.ts 启动序列在 registerIdePanelIpc() 之后调用）：
 * ① E17 门控状态源：SessionService 全量登记（listGateSessions——含治理子会话）
 *    + 主会话活跃 turn（SessionRelay.listActiveKernelSessionIds）+ 治理子会话
 *    状态（getGovernanceChildStatus 桥接反查；'unknown'/不可达 → fail-closed）；
 * ② E18 基线前置：idePanelBaselineWiring 注册 invoke 前置 handler（挂点在
 *    EurekaAgentService.runInvocation 的 sendKernelPrompt 之前——先落清单再发
 *    首指令，E18 验收①）；
 * ③ E6 聚合器：globalEventStream.tap（R-07）→ trace-event/terminal-event 推送
 *    + idePanelService.onFrameEmitted 订阅（chokidar 双源，G-4 起为受支持订阅面）。
 *
 * 隔离设计：本文件是唯一 import EurekaAgentService 的 idepanel 侧文件——不进
 * 任何测试模块图（timing/governance 测试的 resetModules 动态加载因此不拉入
 * 真实 WindowService，T13 §5.1 rolldown 环境怪癖纪律）。未接线时 idepanel 侧
 * gate source = 占位 unavailable → fail-closed 全锁（安全方向缺省）。
 */
import { IpcChannel } from '@shared/IpcChannel'

import {
  getGovernanceChildStatus,
  getKernelBusySessionIds,
  globalEventStream,
  sessionRelay
} from '@main/services/agents/services/EurekaAgentService'
import { sessionService } from '@main/services/agents/services/SessionService'

import { createSessionRegistryGateSource, gateEvaluator, setGateStateSource } from './gateState'
import { emitIdePanelPush, idePanelService } from './idePanelIpc'
import { idePanelBaselineWiring } from './sessionBaseline'
import { TraceAggregator } from './traceAggregator'

/** E6 agent 名解析：sessions 表反查 + 进程级缓存（tool 事件不带 agent 名——勘察 §1.7 登记项）。 */
function buildIdePanelAgentResolver(): (sessionId: string) => string {
  const cache = new Map<string, string>()
  return (sessionId: string): string => {
    const cached = cache.get(sessionId)
    if (cached) return cached
    // 异步反查回填缓存；命中前用中性标签（不阻塞事件流——首帧降级呈现）
    void sessionService
      .listGateSessions()
      .then((rows) => {
        const row = rows.find((r) => r.agent_session_id === sessionId)
        if (row) cache.set(sessionId, row.name)
      })
      .catch(() => undefined)
    return 'main'
  }
}

export function wireIdePanelToEureka(): void {
  // ① E17 门控状态源（主进程权威求值数据面）
  setGateStateSource(
    createSessionRegistryGateSource({
      loadGateSessions: () => sessionService.listGateSessions(),
      listActiveKernelSessions: () => sessionRelay.listActiveKernelSessionIds(),
      // D-B6-F（2026-09-24）：核真相 busy 腿——桥接直驱回合（与产品 sendKernelPrompt
      // 同端点）不经渲染层 relay，核 GET /session/status 派生集是驱动方无关权威
      listKernelBusySessionIds: () => getKernelBusySessionIds(),
      queryChildStatus: (kernelSessionId) => getGovernanceChildStatus(kernelSessionId)
    })
  )
  // D-B6-E（2026-09-24）：gate-change 电平推送接线——单例 emit 此前生产零接线
  // （no-op），渲染层 onGateChange 订阅在场但上游无帧；电平翻转帧经本出口直达
  // webContents.send（轮询兜底由 idePanelIpc watchRoot 生命周期挂载）
  gateEvaluator.setEmitter((frame) => emitIdePanelPush(IpcChannel.IdePanel_GateChange, frame))
  // ② E18 基线前置（invoke 首指令前捕获，幂等）
  idePanelBaselineWiring()
  // ③ E6 聚合器（agent 事件流 tap + chokidar 旁路双源）
  const aggregator = new TraceAggregator({
    subscribeKernelEvents: (listener) => globalEventStream.tap(listener),
    emitTrace: (event) => emitIdePanelPush(IpcChannel.IdePanel_TraceEvent, event),
    emitTerminal: (event) => emitIdePanelPush(IpcChannel.IdePanel_TerminalEvent, event),
    resolveAgent: buildIdePanelAgentResolver()
  })
  // E6 聚合器旁路：受支持的帧出口订阅面（G-4 起替代 monkey-patch emitFrame，
  // 语义不变——chokidar 帧双源喂入 TraceAggregator）
  idePanelService.onFrameEmitted((frame) => aggregator.onFsFrame(frame))
  aggregator.start()
}
