/**
 * services/blackbox/runtime.ts——两级节拍运行时（f9 T4，cherry 主进程侧）。
 *
 * 节拍三层级（融合稿 §九，契约 frames/ipc @1.0.0/1.1.0 承载）：
 * - ① pulse：恒 500ms 常驻定时器，无条件发送（唯一用途 = 渲染层量 PULSE AGE，
 *   不改变任何像素）；面板开合**不改变**它（一变即幂等自破）。
 * - ② 链层采样：恒 500ms 常驻定时器，跑 tier2 探针 + 电平推送 chain 帧；
 *   **永不降频**（链是常驻面，收起面板不得饿死链）。
 * - ③ 面板专属：panelVisibility(open=true) 才起 500ms 定时器跑 tier3 + 电平推送
 *   snapshot 帧；open=false 立即停采（订阅归零释放的是「订阅」不是链层采样）。
 *
 * 本类零 electron import（deps 全注入，vitest fake timers 可测）；
 * 生产装配 = ./index.ts（registerBlackboxRuntime）。
 *
 * 黑盒不进关键路径（§九 / R7）：任何 tick 内异常被捕获并显式 log，绝不抛穿主进程。
 */
import { BlackboxOrchestrator, CHAIN_SAMPLE_INTERVAL_MS, PANEL_SAMPLE_INTERVAL_MS, PULSE_INTERVAL_MS } from '@eureka/blackbox'
import type { BlackboxHost, ChainFrame, PulseFrame, SnapshotFrame } from '@eureka/blackbox'
import { IpcChannel } from '@shared/IpcChannel'

export interface BlackboxRuntimeDeps {
  host: BlackboxHost
  /** 帧发送面（生产 = mainWindow.webContents.send；测试 = 记录数组）。 */
  emitFrame(channel: IpcChannel, frame: PulseFrame | ChainFrame | SnapshotFrame): void
  log(line: string): void
}

export class BlackboxRuntime {
  readonly orchestrator: BlackboxOrchestrator
  private readonly deps: BlackboxRuntimeDeps

  private pulseTimer: ReturnType<typeof setInterval> | null = null
  private chainTimer: ReturnType<typeof setInterval> | null = null
  private panelTimer: ReturnType<typeof setInterval> | null = null
  /** 采样重入闸门：一轮未跑完不叠跑（探针超时上界 300+50ms < 500ms 周期，正常不触发）。 */
  private chainBusy = false
  private panelBusy = false

  constructor(deps: BlackboxRuntimeDeps) {
    this.deps = deps
    this.orchestrator = new BlackboxOrchestrator(deps.host)
  }

  /** 启动常驻双定时器（① pulse + ② 链层采样，均恒 500ms，幂等）。 */
  start(): void {
    if (this.pulseTimer || this.chainTimer) return
    this.pulseTimer = setInterval(() => {
      try {
        this.deps.emitFrame(IpcChannel.Blackbox_Pulse, this.orchestrator.pulseFrame())
      } catch (e) {
        this.deps.log(`[blackbox] pulse tick 异常（不抛穿）：${String(e)}`)
      }
    }, PULSE_INTERVAL_MS)
    this.chainTimer = setInterval(() => {
      if (this.chainBusy) return
      this.chainBusy = true
      this.orchestrator
        .runChainTier()
        .then((frame) => {
          if (frame) this.deps.emitFrame(IpcChannel.Blackbox_Chain, frame)
        })
        .catch((e) => this.deps.log(`[blackbox] chain tick 异常（不抛穿）：${String(e)}`))
        .finally(() => {
          this.chainBusy = false
        })
    }, CHAIN_SAMPLE_INTERVAL_MS)
  }

  /**
   * ③ 面板可见性闸门（blackbox:panelVisibility 驱动，ipc.schema @1.1.0）。
   * open=true → 起面板层 500ms 定时器；open=false → 停采（定时器销毁）。
   * ①② 两常驻定时器在任何分支都不被触碰（恒定性判据的可观测面）。
   */
  handlePanelVisibility(open: boolean): void {
    this.orchestrator.setPanelOpen(open)
    if (open) {
      if (this.panelTimer) return
      this.panelTimer = setInterval(() => {
        if (this.panelBusy) return
        this.panelBusy = true
        this.orchestrator
          .runPanelTier()
          .then((r) => {
            if (r) {
              if (r.overBudget) {
                // 长期自证（2026-09-20 裁决③沉淀）：超帧必带 top 分区——哨兵永远能说出「谁跑偏」，
                // 无需临时插桩；与 orchestrator frameBytes 同口径（JSON.stringify UTF-8 字节）
                this.deps.log(`[blackbox] snapshot 帧超帧预算（${r.bytes}B，设计跑偏信号，不静默；top=${topBudgetSection(r.frame)}）`)
              }
              this.deps.emitFrame(IpcChannel.Blackbox_Snapshot, r.frame)
            }
          })
          .catch((e) => this.deps.log(`[blackbox] panel tick 异常（不抛穿）：${String(e)}`))
          .finally(() => {
            this.panelBusy = false
          })
      }, PANEL_SAMPLE_INTERVAL_MS)
      return
    }
    if (this.panelTimer) {
      clearInterval(this.panelTimer)
      this.panelTimer = null
    }
  }

  /** 定时器快照（§九 恒定性断言的可观测面：pulse/chain 恒 500ms 常驻；panel 随开合存废）。 */
  get timerSnapshot(): { pulse: boolean; chain: boolean; panel: boolean } {
    return { pulse: this.pulseTimer !== null, chain: this.chainTimer !== null, panel: this.panelTimer !== null }
  }

  /** 释放（幂等；app quit 路径）。 */
  stop(): void {
    for (const key of ['pulseTimer', 'chainTimer', 'panelTimer'] as const) {
      if (this[key]) {
        clearInterval(this[key]!)
        this[key] = null
      }
    }
  }
}

// ---------------------------------------------------------------------------
// 超帧长期自证（2026-09-20 裁决③）：仅在 overBudget 上报路径执行，成本可忽略。
// 与 orchestrator frameBytes 同口径（JSON.stringify → UTF-8 字节数）。
// ---------------------------------------------------------------------------
function byteSizeOf(v: unknown): number {
  return new TextEncoder().encode(JSON.stringify(v)).length
}

/** 帧体最大分区名 + 字节数（哨兵自证「谁跑偏」）。 */
function topBudgetSection(frame: SnapshotFrame): string {
  const s = frame.snapshot
  const sections: Array<[string, number]> = [
    ['meta', byteSizeOf(s.meta)],
    ['processBus', byteSizeOf(s.processBus)],
    ['chainLine', byteSizeOf(s.chainLine)],
    ['sessionRing', byteSizeOf(s.sessionRing)],
    ['moduleMatrix', byteSizeOf(s.moduleMatrix)],
    ['governance', byteSizeOf(s.governance)],
    ['eventTail', byteSizeOf(s.eventTail)]
  ]
  sections.sort((a, b) => b[1] - a[1])
  const [name, bytes] = sections[0]
  return `${name}=${bytes}B`
}
