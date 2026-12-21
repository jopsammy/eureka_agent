/**
 * blackboxHost.ts——黑盒真相感知渲染层挂点（f9 T5 链/演出 + T6 面板接线；
 * add-only 触点，拓扑 v4 §六；反向 depDag allowlist 显式条目，模块10 AGENTS.md §3.2）。
 *
 * 职责（只装配，不含判定逻辑——全部真值判定在 @eureka/blackbox dist 内）：
 * - 帧源装配：preload blackbox 面（onPulse/onChain/getSnapshot/panelVisibility）
 *   → BlackboxFrameSource；
 * - 一次性 deadline 调度面注入（判据⑤口径：仅一次性 setTimeout 包装——非
 *   setInterval/rAF 常驻；脉冲缺席检测由模块内 ChainModel 以 arm/disarm 驱动）；
 * - T6 面板接线（spec §八 T5-3 登记的接线点）：onOpenPanel（链点击/演出跳过 →
 *   打开面板）+ BlackboxPanel/PanelModel 挂载；snapshot 电平帧订阅随面板开合
 *   存废（§九 层级③：展开订阅、收起归零；pulse/chain 常驻订阅不被动碰）；
 * - tier③ 闸门协调（T5-3）：createVisibilityGate 租约制 OR——corner 的
 *   panelVisibility(open) 映射为 bringup 租约，面板挂载期持 panel 租约；
 *   两处写者同义（面板级数据可见面活跃），OR 收敛无时序/优先级冲突；
 * - [EXPORT]：selectFolder → exportDiagnostics → noteExportDone/noteExportFailed；
 *   脱敏进度帧 → model.ingestExportProgress（#19 一次性事件驱动三态；严格真实
 *   驱动，无乐观预置——用户取消选目录 = 零状态变化）；
 * - 区 1 末行 PULSE AGE：经 chainModelOut 出口取常驻 ChainModel 的渲染层本地
 *   计时读数（I5 同源——面板与链共用一份时钟，不各起一套）。
 *
 * 纪律：黑盒不进关键路径——preload 面缺失/异常时组件内部按 A3 诚实呈现
 * （链 UNKNOWN 暗格 / 面板「尚无快照」空态），不抛穿顶栏。
 */
import { createElement, useEffect, useMemo, useRef, useState } from 'react'
import type { FC } from 'react'

import { BlackboxCorner, BlackboxGuard, BlackboxPanel, PanelModel, createRendererReporter, createVisibilityGate, readClusterTree } from '@eureka/blackbox'
import type { BlackboxFrameSource, ChainLineState, ChainModel, DeadlineScheduler } from '@eureka/blackbox'
// P0-B（f13 T9-N6b）：M8 真相面——import 模块8 IDE 活动面计数器（反向 allowlist 唯一渲染层
// 文件；模块10 与模块8 零依赖边，故接线必须在本挂点：计数器快照经 readIdeActivity 注入上报器）。
// f43 S3（2026-12-02）：改为按需动态加载 @ide-panel（528KB dist）——首屏 eager 图不再拉整包；
// 上报器首次读活动面时才触发加载（失败则诚实 null，不阻塞、不编造）。
interface IdeActivitySnapshotLike {
  revealRequests: number
  treeNodesLoaded: number
  editorOpenCount: number
  lastRevealPathTail: string | null
  lastRevealSource: string | null
}
let _ideActivityProbe: { snapshot: () => IdeActivitySnapshotLike } | null = null
function getIdeActivityProbe(): { snapshot: () => IdeActivitySnapshotLike } | null {
  if (!_ideActivityProbe && typeof window !== 'undefined') {
    void import('@ide-panel')
      .then((m) => {
        _ideActivityProbe = (m as { ideActivityProbe?: { snapshot: () => IdeActivitySnapshotLike } }).ideActivityProbe ?? null
      })
      .catch(() => {
        /* 加载失败 → 活动面诚实缺席（readIdeActivity 返回 null），不影响首屏 */
      })
  }
  return _ideActivityProbe
}
// E29-β T9-N6d（#1/#4）：渲染层状态真值源——读 cherry 既有 store 切片（activeSessionId/
// 消息计数 / U6 裁决卡卡态），不新增跨模块依赖边（模块10 与模块8 仍零依赖；本文件为反向
// allowlist 唯一渲染层文件）。`@renderer/utils/agentSession` 与 AgentSessionMessages 同源。
import { useAppStore } from '@renderer/store'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
// f13 E31（snapshot 1.6.0）：prompt 提交意图/结果三值——提交管线事件驱动记录的快照
// 经 readPromptSubmit 随 1Hz 上报帧携带（未提交 = probe 无记录 → 不写键，诚实降级）。
import { promptSubmitProbe } from '@renderer/utils/promptSubmitProbe'
// F21 E5（2026-10-05，K7 定稿·add-only 触点）：Blackbox 面板藏式暗红按钮（E61 自迭代产品内入口）。
// 组件内部门控 panelOpen（面板关 = 零渲染）；定位经 [data-blackbox="panel"] rect 测量，不动模块10。
// 变更档：20261005_模块0_E5自迭代藏式入口.md
import SelfIterationTrigger from './components/SelfIterationTrigger'
// [f9 T8 诊断插桩 · 临时] 观测通道：渲染层 loggerService → window.api.logToMain → app.log（已验证落盘）
import { loggerService as __bbLogger } from '@renderer/services/LoggerService'

// ===== [f9 T8 诊断插桩 · 临时 · 观测完整体移除] =====
// 变更文档：.trae/documents/20260919_模块10_黑盒渲染层挂载观测插桩.md
// 目的：为「黑盒不可见」建立渲染层可落盘观测面（pathname / DOM 存在性 / 尺寸 / api 面），
// 把候选假设 H1–H5 分流为可归因结论。不改动任何判定逻辑、不改变既有行为。
// 用 error 级：绕过 dev 下渲染层 level 过滤（LoggerService.ts:126-133），保证「被捕获」。
const __bbLog = (tag: string, payload: Record<string, unknown>): void => {
  __bbLogger.withContext('bb-probe').error(`[bb-probe] ${tag} ${JSON.stringify(payload)}`)
}

const __bbSnapshot = (tag: string): void => {
  const el = document.querySelector('[data-blackbox="chain"]') as HTMLElement | null
  const r = el?.getBoundingClientRect()
  const cs = el ? getComputedStyle(el) : null
  __bbLog(tag, {
    path: location.pathname + location.hash,
    nav: !!document.querySelector('.agent-navbar'),
    navRight: !!document.querySelector('.agent-navbar-right'),
    bbNodes: document.querySelectorAll('[data-blackbox]').length,
    // 空文本 = 生命链在位；含 OFFLINE 文本 = Guard 墓碑（分流「正常」与「失败关闭」）
    bbText: el?.textContent?.slice(0, 24) ?? null,
    chainRect: r ? [Math.round(r.width), Math.round(r.height), Math.round(r.left), Math.round(r.top)] : null,
    chainStyle: cs ? `${cs.display}/${cs.visibility}/${cs.opacity}` : null,
    api: typeof (window as unknown as { api?: unknown }).api,
    bbApi: typeof (window as unknown as { api?: { blackbox?: unknown } }).api?.blackbox
  })
}

if (typeof window !== 'undefined') {
  // f43 S3（2026-12-02）：此处原为 `module-top` 打点（模块求值期），会被 start_dev 误当「首屏可交互」。
  // 现降级为纯诊断 tag（不含 module-top），真实首屏可交互信号由 AgentPage 的诚实探针发出。
  __bbLog('module-eval', { path: location.pathname + location.hash })
  window.addEventListener('error', (e) => __bbLog('window.error', { message: String(e.message) }))
  window.addEventListener('unhandledrejection', (e) =>
    __bbLog('unhandledrejection', { reason: String((e as PromiseRejectionEvent).reason) })
  )
  setTimeout(() => __bbSnapshot('t+1500ms'), 1500)
  setTimeout(() => __bbSnapshot('t+5000ms'), 5000)
}
// ===== [/f9 T8 诊断插桩] =====

/** tier③ 闸门（T5-3 协调结论：两处写者经租约 OR 收敛，真实 IPC 仅在翻转时发出）。 */
const gate = createVisibilityGate((open) => window.api.blackbox.panelVisibility(open))

const source: BlackboxFrameSource = {
  onPulse: (cb) => window.api.blackbox.onPulse(cb),
  onChain: (cb) => window.api.blackbox.onChain(cb),
  getSnapshot: () => window.api.blackbox.getSnapshot(),
  // corner（T5 演出期）的写闸动作映射为 bringup 租约；面板租约见 BlackboxHostRoot
  panelVisibility: (open) => (open ? gate.acquire('bringup') : gate.release('bringup'))
}

/** 一次性 deadline 绑定（非周期：每次 arm 产生一个独立定时器，返回解除函数）。 */
const scheduler: DeadlineScheduler = {
  arm: (delayMs, cb) => {
    const t = setTimeout(cb, delayMs)
    return () => clearTimeout(t)
  }
}

/** E29-α（1.3.0）：渲染层黑盒挂点求值时刻（hydration 代理，上报帧 hydratedAtMs 用）。 */
const HYDRATED_AT_MS = typeof Date !== 'undefined' ? Date.now() : 0

/** 链 + 演出 + 面板的组合根（面板 = 自由浮窗，2026-09-20 人类指令；位置跨开合记忆）。 */
function BlackboxHostRoot() {
  const [open, setOpen] = useState(false)
  const [full, setFull] = useState(false)
  // 浮窗位置（变更文档 20260920 §2.3）：宿主持有 → 跨开合记忆；null = 面板默认位
  const [panelPos, setPanelPos] = useState<{ x: number; y: number } | null>(null)
  const model = useMemo(() => new PanelModel(), [])
  const chainModelRef = useRef<ChainModel | null>(null)
  // E29-β T9-N6d：渲染层 store（会话上下文 / U6 卡态真值源；getState 现读，勿新造数据源）
  const appStore = useAppStore()

  // 面板期生命周期（§九 层级③）：snapshot/导出进度订阅随开合存废；panel 租约
  // 配对持/释（含卸载路径）；首帧按需 getSnapshot 拉一次（订阅建立前无电平帧，非周期）
  useEffect(() => {
    if (!open) return undefined
    void gate.acquire('panel').catch(() => {
      // 闸门上报失败只影响 tier③ 采样（面板区诚实 UNKNOWN），不影响链面
    })
    const offSnap = window.api.blackbox.onSnapshot((f) => model.ingestSnapshot(f.snapshot))
    const offProg = window.api.blackbox.onExportProgress((f) => model.ingestExportProgress(f.stage, f.atMs))
    window.api.blackbox
      .getSnapshot()
      .then((r) => model.ingestSnapshot(r.snapshot))
      .catch(() => {
        // 快照不可得 → 面板「尚无快照」诚实空态（A3：不补假数据）
      })
    return () => {
      offSnap()
      offProg()
      void gate.release('panel').catch(() => {})
    }
  }, [open, model])

  useEffect(() => () => model.dispose(), [model])

  // F21 R9-1a（2026-10-07 人类裁决）：来源实例标识——与 R8-3 顶栏徽标同源 IPC
  // （window.api.eurekaInstance.getInfo，不新增通道/第二真相源）；实例身份进程内
  // 不变，挂载拉取一次即定；失败/缺席/形状不合 = null（面板顶栏不渲染，诚实缺席）。
  const [instanceTag, setInstanceTag] = useState<string | null>(null)
  useEffect(() => {
    let cancelled = false
    const inst = (window as unknown as { api?: { eurekaInstance?: { getInfo?: () => Promise<unknown> } } }).api
      ?.eurekaInstance
    if (!inst?.getInfo) return undefined
    inst
      .getInfo()
      .then((raw) => {
        const tag = (raw as { instanceTag?: unknown } | null)?.instanceTag
        if (!cancelled && typeof tag === 'string' && tag.length > 0) setInstanceTag(tag)
      })
      .catch(() => {
        /* 失败静默：面板不显示实例标识（A3 诚实缺席，不炸 UI） */
      })
    return () => {
      cancelled = true
    }
  }, [])

  // E29-α P0-A（1.3.0）：渲染层健康上报——blackbox:renderReport 通道，1Hz 节流。
  // 节拍 = 常驻 pulse 帧（500ms）到达事件驱动（判据⑤零周期定时器纪律：本文件与模块10
  // 全 src 禁 setInterval/rAF 标识符）；send = fire-and-forget invoke，失败即弃不重试
  // 不阻塞（卡顿红线）；渲染层卡死 → pulse 帧不达 → 上报停 → 主进程 reportAgeMs 增大
  // （通道活性自证）。挂载期常驻（组件生命周期 = 页面生命周期），卸载即停。
  useEffect(() => {
    const bb = (window as unknown as { api?: { blackbox?: { renderReport?: (r: unknown) => Promise<unknown> } } }).api?.blackbox
    if (!bb?.renderReport) return undefined // preload 面缺失 → 上报面缺席（快照 rendererProbe 缺席，诚实降级）
    const reporter = createRendererReporter({
      send: (report) => {
        void bb.renderReport!(report).catch(() => {
          // 上报是观测非关键路径：失败即弃（主进程重启窗口等瞬态不重试）
        })
      },
      nowMs: () => Date.now(),
      readPulse: () => {
        const m = chainModelRef.current
        if (!m) return null // 链模型缺席 → pulseAgeMs null（尚未收到节拍，诚实）
        const v = m.view()
        return { pulseAgeMs: v.pulseAgeMs, line: v.line }
      },
      getVisibility: () => (typeof document !== 'undefined' ? document.visibilityState : null),
      probeBlankSuspected: () => {
        if (typeof document === 'undefined') return null
        // 白屏嫌疑 = 导航容器与链节点同时缺席（低频 DOM 存在性探测，1Hz 一次）
        return document.querySelector('.agent-navbar') === null && document.querySelector('[data-blackbox]') === null
      },
      hydratedAtMs: HYDRATED_AT_MS,
      // P0-B（f13 T9-N6b）：IDE 活动面五指标（模块8 计数器快照）随本帧上报 → 主进程
      // rendererProbe 节 → M8 真相面/导出包。事件驱动计数（无轮询），此处仅读快照。
      readIdeActivity: () => getIdeActivityProbe()?.snapshot() ?? null,
      // f13 E31：prompt 提交意图/结果三值（probe 快照现读；null = 观测窗内无提交 → 不写键）
      readPromptSubmit: () => promptSubmitProbe.snapshot(),
      // 2026-10-25：集群树 UI 观测面——只读模块12 add-only DOM 机判锚（零依赖边）；
      // 锚点完全缺席 = null（不写键），面板关闭 = open:false + 零计数（不伪造节点）。
      readClusterTree: () => (typeof document !== 'undefined' ? readClusterTree(document) : null),
      // E29-β T9-N6d #1：会话上下文（activeSessionId / messageCount）——读 store 既有切片
      readSessionContext: () => {
        const st = appStore.getState()
        const chat = st.runtime.chat
        const activeAgentId = chat.activeAgentId
        const sid = activeAgentId ? (chat.activeSessionIdMap[activeAgentId] ?? null) : null
        const topicId = sid ? buildAgentSessionTopicId(sid) : null
        const count = topicId ? (st.messages.messageIdsByTopic[topicId]?.length ?? null) : null
        return { activeSessionId: sid, messageCount: count }
      },
      // E29-β T9-N6d #1：会话历史不可用提示条 DOM 真值（AgentSessionMessages data-testid）
      // false = 新会话确证无历史（不误报）；true = 真丢失（映射缺失）——供黑盒判「新会话是否被误报」
      probeHistoryUnavailableBanner: () =>
        typeof document !== 'undefined'
          ? document.querySelector('[data-testid="history-unavailable-banner"]') !== null
          : null,
      // E29-β T9-N6d #4：U6 裁决卡卡态——在场/收纳态取 U6 中心 DOM 真值（E26 dot/bar/panel/hidden），
      // 归属会话与待裁决计数取 u6Adjudication store（与 U6AdjudicationCenter 同口径过滤，只读不改其行为）
      readU6Card: () => {
        const st = appStore.getState()
        const chat = st.runtime.chat
        const activeAgentId = chat.activeAgentId
        const sid = activeAgentId ? (chat.activeSessionIdMap[activeAgentId] ?? null) : null
        const u6State = st.u6Adjudication
        const pendingCount = u6State.order.filter((id) => {
          const e = u6State.byQuestionId[id]
          return !!e && e.status === 'pending' && (!sid || !e.channel_session_id || e.channel_session_id === sid)
        }).length
        const el =
          typeof document !== 'undefined' ? document.querySelector('[data-testid="u6-adjudication-center"]') : null
        if (!el) {
          return { present: false, sessionId: sid, level: null, hidden: false, pendingCount }
        }
        const level = el.querySelector('[data-testid="u6-adjudication-restore"]')
          ? ('hidden' as const)
          : el.querySelector('[data-testid="u6-adjudication-dot"]')
            ? ('dot' as const)
            : el.querySelector('[data-testid="u6-adjudication-queue"]')
              ? ('panel' as const)
              : ('bar' as const)
        return { present: true, sessionId: sid, level, hidden: level === 'hidden', pendingCount }
      },
      observeLongTask: (onDuration) => {
        try {
          const po = new PerformanceObserver((list) => {
            for (const e of list.getEntries()) onDuration(e.duration)
          })
          po.observe({ entryTypes: ['longtask'] })
          return () => po.disconnect()
        } catch {
          return null // 环境不支持（旧 Chromium/禁用）→ longTask 面缺席，不编造
        }
      }
    })
    const offPulse = window.api.blackbox.onPulse(() => reporter.onBeat())
    return () => {
      offPulse()
      reporter.stop()
    }
  }, [appStore])

  const onExport = (): void => {
    void (async () => {
      const dir = await window.api.file.selectFolder()
      if (!dir) return // 用户取消 = 零状态变化（不伪造进度）
      try {
        const r = await window.api.blackbox.exportDiagnostics(dir)
        model.noteExportDone(r.exportPath)
      } catch (e) {
        model.noteExportFailed(String(e)) // fail-visible：显式「导出失败」
      }
    })()
  }

  const chainLive = (): { pulseAgeMs: number | null; line: ChainLineState } => {
    const m = chainModelRef.current
    if (!m) return { pulseAgeMs: null, line: 'broken' } // 链模型缺席 → 保守 broken（fail-closed）
    const v = m.view()
    return { pulseAgeMs: v.pulseAgeMs, line: v.line }
  }

  return createElement(
    'span',
    { style: { position: 'relative', display: 'inline-flex', alignItems: 'center' } },
    createElement(BlackboxCorner, {
      source,
      scheduler,
      nowMs: () => Date.now(),
      onOpenPanel: () => setOpen(true), // T6 接线点：链点击 → 开面板（跳过不再开面板——2026-09-20 修订）
      chainModelOut: chainModelRef
    }),
    open
      ? // M11 两级 Guard 之内级：面板崩 → 仅面板位立 OFFLINE 墓碑（链不受连坐）；
        // [关闭] = 卸载（Guard 随 open=false 状态清零）→ 从链重开 = 全新实例（复活路径）
        createElement(
          BlackboxGuard,
          {
            variant: 'panel',
            onClosePanel: () => {
              setOpen(false)
              setFull(false)
            }
          },
          createElement(BlackboxPanel, {
            model,
            full,
            onClose: () => {
              setOpen(false)
              setFull(false)
            },
            onToggleFull: () => setFull((f) => !f),
            onExport,
            chainLive,
            // F21 R9-1a：来源实例标识下传（null = 面板顶栏不渲染，诚实缺席）
            instanceTag,
            // 浮窗（2026-09-20）：位置状态 + 拖拽回写；未拖过 = null → 面板默认位
            position: panelPos,
            onMove: (x, y) => setPanelPos({ x, y })
          })
        )
      : null,
    // F21 E5（2026-10-05，K7 定稿·add-only 触点）：藏式暗红钮 = 面板挂载 wrapper 兄弟元素
    // （面板内右下角；组件按 open 门控，面板关 = 零渲染；K7 六点见组件头注）。
    createElement(SelfIterationTrigger, { panelOpen: open, full, panelPos })
  )
}

/**
 * 生命链 + 启动演出 + 黑盒面板挂载点（AgentNavbar 右侧 HStack：UpdateAppButton
 * 之后、搜索图标之前——融合稿 §3.1 挂载点）。
 * M11 两级 Guard 之外级：常驻小仪表（链+演出角标）崩 → 链原位立 OFFLINE 墓碑
 * （点击 = 手动重挂载复活），爆炸半径锁在黑盒内部，不拖垮顶栏（纪律 6）。
 */
export const BlackboxCornerMount: FC = () =>
  createElement(BlackboxGuard, { variant: 'chain' }, createElement(BlackboxHostRoot))
