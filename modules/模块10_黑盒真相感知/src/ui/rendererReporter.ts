/**
 * ui/rendererReporter.ts——渲染层健康上报器（f9 E29-α P0-A，snapshot 1.3.0 rendererProbe 面）。
 *
 * 设计纪律（任务书 E29-α 卡顿红线 + 模块10 判据⑤）：
 * - **零周期定时器**：节拍 = blackbox:pulse 帧到达事件（500ms 常驻帧 → 内部节流 1Hz 上报），
 *   本模块不含 setInterval/rAF 标识符（noPeriodicTimer 静态断言扫描全 src）；
 * - **不阻塞主线程**：send 经注入（渲染层接线处包 fire-and-forget invoke，不 await 业务效果，
 *   失败即弃不重试）；采样源零轮询——visibility 读 document、longTask 经 PerformanceObserver
 *   事件缓冲（注入）、blankSuspected 每 tick 一次 DOM 存在性探测（1Hz 低频）；
 * - **通道活性自证**：渲染层卡死/崩 → pulse 帧不达 → onBeat 不触发 → 上报停 →
 *   主进程快照 rendererProbe.reportAgeMs 增大（>2×周期 = 断流可判）——I5 通路不可伪造；
 * - 未接线的面（monacoReady）不采样不编造（I3 未知即未知）。
 */
import type { ClusterTreeReading, PromptSubmitReading, RendererProbeSection, U6CardReading } from '../collector/types'
import type { ChainLineState } from '../shared/types'

/** longtask duration 样本环容量（窗口分位数用；有界防膨胀）。 */
const LONGTASK_SAMPLE_MAX = 120

/**
 * IDE 活动面读数（P0-B，E29-β M8 真相面）。
 *
 * 依赖边界（模块10 AGENTS.md §3.2）：模块10 与模块8 **零依赖边**——本类型在模块10 内
 * 独立定义（与模块8 `IdeActivitySnapshot` 同形但不 import）；运行时读数由 cherry 渲染层
 * `blackboxHost.ts` import 模块8 计数器后经本 dep 注入（无模块10↔模块8 直连）。
 */
export interface IdeActivityReading {
  revealRequests: number
  treeNodesLoaded: number
  editorOpenCount: number
  lastRevealPathTail: string | null
  lastRevealSource: string | null
}

export interface RendererReporterDeps {
  /** 上报出口（接线处 = window.api.blackbox.renderReport，fire-and-forget）。 */
  send(report: RendererProbeSection): void
  nowMs(): number
  /** 渲染层本地 PULSE AGE 读数（ChainModel 同源；null = 链模型缺席/尚未收到节拍）。 */
  readPulse(): { pulseAgeMs: number | null; line: ChainLineState } | null
  /** 页面可见性（document.visibilityState）。 */
  getVisibility(): string | null
  /** 白屏嫌疑探测（DOM 存在性；null = 未探测）。 */
  probeBlankSuspected(): boolean | null
  /** 渲染层挂点求值时刻（hydration 代理）。 */
  hydratedAtMs: number
  /** longtask 观察器注入（返回退订；null/缺省 = 环境不支持，longTask 面缺席）。 */
  observeLongTask?(onDuration: (durationMs: number) => void): (() => void) | null
  /**
   * IDE 活动面读数注入（P0-B，E29-β M8 真相面；缺省/返回 null = 五指标不写键，诚实降级）。
   * 接线处 = cherry 渲染层 blackboxHost.ts：import 模块8 ideActivityProbe.snapshot() 注入。
   */
  readIdeActivity?(): IdeActivityReading | null
  /**
   * 会话上下文读数注入（E29-β T9-N6d #1；缺省/返回 null = 两键不写，诚实降级）。
   * 接线处 = cherry 渲染层 blackboxHost.ts：读 store runtime.chat.activeSessionIdMap
   * + messages.messageIdsByTopic 计数。activeSessionId 遵守 #9（只留 id 形态）。
   */
  readSessionContext?(): { activeSessionId: string | null; messageCount: number | null } | null
  /**
   * 会话历史不可用提示条 DOM 在场探测（E29-β T9-N6d #1；缺省/返回 null = 不写键）。
   * 接线处 = blackboxHost.ts document.querySelector('[data-testid="history-unavailable-banner"]')。
   */
  probeHistoryUnavailableBanner?(): boolean | null
  /**
   * U6 裁决卡卡态读数注入（E29-β T9-N6d #4；缺省/返回 null = 不写键，诚实降级）。
   * 接线处 = cherry 渲染层 blackboxHost.ts：U6 中心 DOM（在场/收纳态）+ u6Adjudication store（计数）。
   */
  readU6Card?(): U6CardReading | null
  /**
   * prompt 提交意图/结果三值读数注入（f13 E31 / snapshot 1.6.0；缺省/返回 null = 不写键，诚实降级）。
   * 接线处 = cherry 渲染层 blackboxHost.ts：promptSubmitProbe.snapshot()（提交管线
   * 事件驱动单例——输入栏意图点 + agent API server 提交结果点；未提交 = 无记录 null）。
   */
  readPromptSubmit?(): PromptSubmitReading | null
  /**
   * 集群树 UI 观测面注入（2026-10-25；缺省/返回 null = 不写键，诚实降级）。
   * 接线处 = cherry 渲染层 blackboxHost.ts：readClusterTree(document)——只读模块12
   * add-only DOM 机判锚（不 import 模块12，零依赖边）。
   */
  readClusterTree?(): ClusterTreeReading | null
  /** 节流窗（ms；缺省 1000 = 1Hz）。 */
  throttleMs?: number
}

export interface RendererReporter {
  /** 节拍入口（pulse 帧到达时调用；内部节流——距上次发送 ≥ throttleMs 才真正上报）。 */
  onBeat(): void
  /** 立即组一帧（不节流——导出前主动拉取面；测试与调试用）。 */
  report(): RendererProbeSection
  /** 停止（退订 observer；幂等）。 */
  stop(): void
}

function percentile(sortedAsc: number[], p: number): number | null {
  if (sortedAsc.length === 0) return null
  const idx = Math.min(sortedAsc.length - 1, Math.max(0, Math.ceil((p / 100) * sortedAsc.length) - 1))
  return Math.round(sortedAsc[idx])
}

/**
 * 创建上报器。用法（渲染层接线）：
 * const r = createRendererReporter(deps); window.api.blackbox.onPulse(() => r.onBeat())
 */
export function createRendererReporter(deps: RendererReporterDeps): RendererReporter {
  const throttleMs = deps.throttleMs ?? 1000
  let longTaskCount = 0
  let longTaskSamples: number[] = []
  let stopped = false
  const stopObserver = deps.observeLongTask?.((durationMs) => {
    longTaskCount += 1
    longTaskSamples.push(Math.round(durationMs))
    if (longTaskSamples.length > LONGTASK_SAMPLE_MAX) longTaskSamples = longTaskSamples.slice(-LONGTASK_SAMPLE_MAX)
  }) ?? null

  const buildReport = (): RendererProbeSection => {
    const pulse = deps.readPulse()
    const sorted = [...longTaskSamples].sort((a, b) => a - b)
    // P0-B（T9-N6b）：IDE 活动面五指标注入（缺省/返回 null = 不写键——optional 缺席即诚实）
    const ide = deps.readIdeActivity?.() ?? null
    // E29-β T9-N6d（#1/#4）：会话上下文 / banner 位 / U6 卡态——缺省或返回 null 即不写键（诚实降级）
    const session = deps.readSessionContext?.() ?? null
    const banner = deps.probeHistoryUnavailableBanner?.() ?? null
    const u6 = deps.readU6Card?.() ?? null
    // f13 E31（snapshot 1.6.0）：prompt 提交意图/结果三值——缺省或返回 null 即不写键（诚实降级）
    const promptSubmit = deps.readPromptSubmit?.() ?? null
    // 2026-10-25：集群树 UI 观测面——缺省或锚点缺席（null）即不写键（诚实降级）
    const clusterTree = deps.readClusterTree?.() ?? null
    const report: RendererProbeSection = {
      asOfMs: deps.nowMs(),
      visibility: deps.getVisibility(),
      pulseAgeMs: pulse?.pulseAgeMs ?? null,
      lineState: pulse?.line ?? null,
      longTaskCount,
      longTaskMaxMs: sorted.length > 0 ? sorted[sorted.length - 1] : null,
      elDelayP50Ms: percentile(sorted, 50),
      elDelayP99Ms: percentile(sorted, 99),
      hydratedAtMs: deps.hydratedAtMs,
      blankSuspected: deps.probeBlankSuspected(),
      // 未接线面（I3 不编造）：monacoReady 不写键——契约 optional 缺席即诚实
      ...(longTaskCount === 0 ? { longTaskMaxMs: null, elDelayP50Ms: null, elDelayP99Ms: null } : {}),
      // E29-β T9-N6d #1：会话上下文（activeSessionId/messageCount，P0-A 既有契约位补接线）
      ...(session !== null ? { activeSessionId: session.activeSessionId, messageCount: session.messageCount } : {}),
      // E29-β T9-N6d #1：历史不可用提示条 DOM 真值（false=新会话不误报；true=真丢失）
      ...(banner !== null ? { historyUnavailableBannerPresent: banner } : {}),
      // E29-β T9-N6d #4：U6 裁决卡卡态（在场/归属/收纳态/最小化/待裁决计数）
      ...(u6 !== null ? { u6Card: u6 } : {}),
      // f13 E31：prompt 提交意图/结果三值（未提交 = probe 无记录 → 不写键，与「提交失败/成功」可分）
      ...(promptSubmit !== null ? { promptSubmit } : {}),
      // 2026-10-25：集群树 UI 观测面（锚点缺席 = 不写键；面板关闭 = open:false + 零计数）
      ...(clusterTree !== null ? { clusterTree } : {}),
      ...(ide !== null
        ? {
            revealRequests: ide.revealRequests,
            treeNodesLoaded: ide.treeNodesLoaded,
            editorOpenCount: ide.editorOpenCount,
            lastRevealPathTail: ide.lastRevealPathTail,
            lastRevealSource: ide.lastRevealSource
          }
        : {})
    }
    return report
  }

  let lastSentAtMs: number | null = null
  return {
    onBeat(): void {
      if (stopped) return
      const now = deps.nowMs()
      if (lastSentAtMs !== null && now - lastSentAtMs < throttleMs) return // 500ms 帧 → 1Hz 节流
      lastSentAtMs = now
      try {
        deps.send(buildReport())
      } catch {
        // 上报是观测非关键路径：send 异常即弃（接线处已 fire-and-forget，此处兜底不抛穿）
      }
    },
    report: buildReport,
    stop(): void {
      if (stopped) return
      stopped = true
      stopObserver?.()
    }
  }
}
