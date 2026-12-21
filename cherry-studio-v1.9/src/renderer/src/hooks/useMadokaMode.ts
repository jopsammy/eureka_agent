/**
 * useMadokaMode —— Madoka 启闭编排（f30 B6 D5b；f43 P4 视觉/事实解耦）。
 *
 * - enter（OFF→ON）：click → `engage()`（IPC → 主进程 `ensureEurekaRuntime({trigger:'click'})`
 *   单飞/合并预热与点击）→ **`eureka_ready` 到达后**才开始 3.15s 转场（900+1200+1050）。
 *   视觉相位 engaging 从 click 立即开始并持续到 ready（cold click 真实 engaging，不假快）；
 *   功能就绪（ready）与视觉时长解耦。
 * - leave（ON→OFF）：落位 /；**机制不停、上下文保留**；相位 leaving→searching→to-chatbox→idle。
 * - 预 warm 事实：由 `eurekaRuntime.status` 只读轮询派生 `data-prewarm`（不改 MadokaPhase、不锁按钮、不播到达）。
 *
 * 时序参数 = D5b_animation_spec §7（S0~S3 / R1~R3 基准时长）。
 */
import { loggerService } from '@logger'
import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { decideToggle } from '@renderer/components/Eureka/madokaCore'
import { useAppDispatch, useAppSelector } from '@renderer/store'
import { setMadokaEnabled } from '@renderer/store/settings'
import { setMadokaPhase } from '@renderer/store/runtime'

import { watchBringupDone } from './useBlackboxBringupWatch'
import { useEurekaEngage } from './useEurekaEngage'
import { useRuntimeStatus } from './useRuntimeStatus'

/** 弧入完成（660ms 入 + 240ms）后最低呼吸节拍（防「一闪而过」；与模块10 T_MIN_MS 同族）。 */
export const MADOKA_MIN_BREATH_MS = 1200
/** 弧入完成时点（S1 末弧 660ms + 240ms）。 */
const ARCS_ENTERED_MS = 900
/** arriving 段（S2）结算时长（圆落 120+520 + 光环 560+420 ≈ 980ms，取 1050ms）。 */
const ARRIVE_SETTLE_MS = 1050
/** 反向三段（spec §4）：leaving 520 / searching 2540 / to-chatbox 700。 */
const LEAVE_MS = 520
const SEARCH_MS = 2540
const TO_CHATBOX_MS = 700
/** 失败回弹可视停留（error 相位）。 */
const ERROR_SETTLE_MS = 1300

const logger = loggerService.withContext('MadokaMode')

/** 2026-12-04 回归修复：chatbox 目标首次挂载强制回落 chatbox，避免持久化 eureka 模式把 bat 直接带进 eureka。 */
let chatboxTargetForced = false

/**
 * 时序参数汇总（只读）——f26 WP6 可测性导出；仅汇总既有常量，不改变默认行为。
 * 失效条件：D5b_animation_spec §7 参数变更时同步（测试 madokaSwitch.wp6.test.ts 钉住）。
 */
export const MADOKA_TIMINGS = Object.freeze({
  ARCS_ENTERED_MS,
  ARRIVE_SETTLE_MS,
  LEAVE_MS,
  SEARCH_MS,
  TO_CHATBOX_MS,
  ERROR_SETTLE_MS,
  MADOKA_MIN_BREATH_MS
})

/** 预 warm 指示（`data-prewarm` 冻结五值；纯视觉，不表示 eureka 功能就绪）。 */
export type PrewarmIndicator = 'idle' | 'prewarming' | 'prewarmed' | 'degraded' | 'blocked'

export interface PrewarmErrorInfo {
  code: string
  message: string
  retryable: boolean
}

/**
 * 由运行时事实（`RuntimeState`）派生 `data-prewarm`（纯函数，可测）。
 * 注意：`ready` → prewarmed 只表达『资源已预热/就绪』，eureka 到达仍只由 MadokaPhase 视觉与真实 ready 决定。
 */
export function derivePrewarmIndicator(
  runtimeState: string | null | undefined,
  prev: PrewarmIndicator = 'idle'
): PrewarmIndicator {
  switch (runtimeState) {
    case 'prewarming':
    // warming = 暖机中（deadline 内、进程存活/有进度）；与 prewarming 同显呼吸，不是失败。
    case 'warming':
      return 'prewarming'
    case 'prewarmed':
    case 'ready':
      return 'prewarmed'
    case 'degraded':
    case 'failed':
      return 'degraded'
    case 'blocked':
      return 'blocked'
    case 'engaging':
      return prev === 'idle' ? 'prewarming' : prev
    default:
      return 'idle'
  }
}

export interface MadokaEnterPlan {
  /** 距「弧入完成 + 最低呼吸节拍」的剩余毫秒数（恒 >= 0）。 */
  minRemainMs: number
}

/**
 * 落圆最低呼吸节拍剩余时延（纯函数；f26 WP6 可测性导出）。
 * 与 enter() 内联算式语义一致：max(0, 弧入时点 + 最低呼吸 - 已耗时)。
 * f43 P4：`startedAt` 传入的是 **eureka_ready 到达时刻**（不是 click）。
 */
export function buildEnterPlan(startedAt: number, now: number): MadokaEnterPlan {
  const elapsed = now - startedAt
  return { minRemainMs: Math.max(0, ARCS_ENTERED_MS + MADOKA_MIN_BREATH_MS - elapsed) }
}

export const useMadokaMode = () => {
  const dispatch = useAppDispatch()
  const navigate = useNavigate()
  const enabled = useAppSelector((s) => s.settings.madokaEnabled)
  const phase = useAppSelector((s) => s.runtime.madoka.phase)
  const { engage } = useEurekaEngage()
  const timersRef = useRef<Array<ReturnType<typeof setTimeout>>>([])
  const [prewarm, setPrewarm] = useState<PrewarmIndicator>('idle')
  const [prewarmError, setPrewarmError] = useState<PrewarmErrorInfo | null>(null)

  // 现读现用（防闭包过期；toggle/enter/leave 可能从事件回调进入）
  const enabledRef = useRef(enabled)
  enabledRef.current = enabled
  const phaseRef = useRef(phase)
  phaseRef.current = phase

  const clearTimers = useCallback((): void => {
    for (const t of timersRef.current) clearTimeout(t)
    timersRef.current = []
  }, [])
  useEffect(() => () => clearTimers(), [clearTimers])

  const later = useCallback((ms: number, fn: () => void): void => {
    timersRef.current.push(setTimeout(fn, ms))
  }, [])

  /**
   * f26 W4-M1c：把启闭同步到模块3 单一状态源（主进程读令牌 → POST /api/madoka/state）。
   * 渲染层 toggle 仍是主门控；同步失败只记录（桥侧治理门可能暂未关，登记残余），不阻断启闭视觉。
   */
  const syncMadokaEnabled = useCallback(async (next: boolean): Promise<void> => {
    try {
      await window.api?.eurekaSetMadokaEnabled?.(next)
    } catch (error) {
      logger.warn('madoka enable sync failed', { error: error instanceof Error ? error.message : String(error) })
    }
  }, [])

  // 启动即把持久化的启闭状态同步到主进程（per-instance 覆盖），保证主进程门控与 UI 一致。
  useEffect(() => {
    const env =
      (window as unknown as { electron?: { process?: { env?: Record<string, string> } } }).electron?.process?.env || {}
    const target =
      (window as unknown as { eurekaTarget?: string }).eurekaTarget || env.EUREKA_TARGET
    // 2026-12-04 回归修复：EUREKA_TARGET=chatbox 时，首次挂载强制 chatbox，不恢复上次 eureka；
    // 用户点击 eureka 仍走 enter()（override=true）。full 目标保持原恢复语义。
    if (target === 'chatbox') {
      // chatbox 目标：首次强制回落 false；之后任何挂载都不得自动同步持久化的 true。
      // 用户点击 eureka 走 enter() 显式 syncMadokaEnabled(true)，不受此处影响。
      if (!chatboxTargetForced) {
        chatboxTargetForced = true
        dispatch(setMadokaEnabled(false))
        void syncMadokaEnabled(false)
      }
      return
    }
    void syncMadokaEnabled(enabledRef.current)
  }, [dispatch, syncMadokaEnabled])

  // 预 warm 事实：统一由 useRuntimeStatus 单例轮询提供（呼吸灯与 switch 共享同一份，
  // 不再各自 setInterval 调 status()）。只读旁路失败保持上一次可信值（不补绿）。
  const runtimeStatus = useRuntimeStatus()
  useEffect(() => {
    const handle = runtimeStatus.handle
    if (!handle) return
    setPrewarm((prev) => derivePrewarmIndicator(handle.state, prev))
    setPrewarmError(
      handle.error
        ? {
            code: handle.error.code ?? '',
            message: handle.error.message ?? '',
            retryable: Boolean(handle.error.retryable)
          }
        : null
    )
  }, [runtimeStatus])

  /**
   * 进入 eureka（未开则先 engage）。opts.navigate=false 时由调用方自行落位（boot/任务跳转）。
   * 3.15s 转场从 `eureka_ready`（engage resolve）起算，不从 click。
   */
  const enter = useCallback(
    async (opts?: { navigate?: boolean; trigger?: 'click' | 'retry' }): Promise<boolean> => {
      if (phaseRef.current !== 'idle') return false
      const shouldNavigate = opts?.navigate !== false
      const trigger = opts?.trigger ?? 'click'
      if (enabledRef.current) {
        if (shouldNavigate) navigate('/agents')
        return true
      }
      dispatch(setMadokaPhase('engaging'))
      // f26 W4-M1c：engage 前先同步启闭（SI 核配置投影读状态；桥通常 boot 时已拉起），
      // engage 后再确认一次（冷启动桥可能晚于首次同步就绪；set_enabled 幂等）。
      await syncMadokaEnabled(true)
      try {
        await engage(trigger)
      } catch {
        void syncMadokaEnabled(false)
        dispatch(setMadokaPhase('error'))
        later(ERROR_SETTLE_MS, () => dispatch(setMadokaPhase('idle')))
        return false
      }
      // f43 P4：engage 成功返回 = `eureka_ready` 已到达；视觉 3.15s 从这里起算。
      const readyAt = Date.now()
      setPrewarm((prev) => (prev === 'blocked' || prev === 'degraded' ? prev : 'prewarmed'))
      await syncMadokaEnabled(true)
      dispatch(setMadokaEnabled(true))
      if (shouldNavigate) navigate('/agents')
      // 落圆触发：黑box 演出完毕（G-A 观测/兜底）且满足最低呼吸节拍（从 readyAt 起算）。
      const { minRemainMs } = buildEnterPlan(readyAt, Date.now())
      await Promise.all([
        watchBringupDone(),
        new Promise<void>((resolve) => later(minRemainMs, resolve))
      ])
      dispatch(setMadokaPhase('arriving'))
      later(ARRIVE_SETTLE_MS, () => dispatch(setMadokaPhase('idle')))
      return true
    },
    [dispatch, engage, later, navigate, syncMadokaEnabled]
  )

  /** 退出 eureka：OFF + 落位 /（机制不停、上下文保留）。 */
  const leave = useCallback((): void => {
    if (phaseRef.current !== 'idle') return
    dispatch(setMadokaEnabled(false))
    void syncMadokaEnabled(false)
    dispatch(setMadokaPhase('leaving'))
    navigate('/')
    later(LEAVE_MS, () => dispatch(setMadokaPhase('searching')))
    later(LEAVE_MS + SEARCH_MS, () => dispatch(setMadokaPhase('to-chatbox')))
    later(LEAVE_MS + SEARCH_MS + TO_CHATBOX_MS, () => dispatch(setMadokaPhase('idle')))
  }, [dispatch, later, navigate, syncMadokaEnabled])

  /** 单击 = 翻转 + 落位（过渡期锁定）。 */
  const toggle = useCallback((): void => {
    const decision = decideToggle(enabledRef.current, phaseRef.current)
    if (decision === 'locked') return
    if (decision === 'engage') {
      void enter()
    } else {
      leave()
    }
  }, [enter, leave])

  return { enabled, phase, prewarm, prewarmError, enter, leave, toggle }
}
