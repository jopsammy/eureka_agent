import { useCallback, useEffect, useRef } from 'react'
import type { RefObject } from 'react'

/**
 * F21 R14 Lane C / 案4（2026-10-11）：吸底自动跟随控制器（useStickToBottom）。
 *
 * 背景与调查（现状红证 / 侦测面实证 / 策略）：test_reports/f21/r14/l5/（REPORT + ANALYSIS）。
 * 变更档：.trae/documents/20261011_模块8_R14C_自动跟随下拉.md。
 *
 * 行为契约（人类决策「新一轮恢复时直接滚到底，其余按 l5 设计」）：
 * - 内容增高侦测 = ResizeObserver(内容外壳) + rAF 合并；follow 态每帧至多一次
 *   `scrollTop = scrollHeight`（浏览器自行 clamp）。
 * - 释放：① wheel 上滚（deltaY < 0）立即释放；② 触摸手势使视口向更早（与 wheel
 *   上滚同构：手指下移）立即释放；③ 滚动条拖拽（pointerdown 命中滚动条带
 *   x >= left + clientWidth）立即释放；④ 未标记的 scrollTop 下降（>2px）→ 释放
 *   （覆盖键盘 / 其他来源）。④ 设四道 clamp 防护（见 onScroll 注释）：程序性标注窗、
 *   挂载安定窗、内容收缩（F4 末页重置/换血 clamp）、容器尺寸变化（resize clamp）、
 *   内容变更后的短期抑制——防把「程序性/布局性下降」误判为用户滚动。
 * - 程序性滚动排除：`WeakMap<Element, ts>` + 时窗标记——本 hook 锚底赋值只会造成
 *   scrollTop 上升（不发生释放判定）；外部（prepend 补位 / 末页重置 / 位置恢复）
 *   经 markProgrammatic() 标注的滚动，窗内不计为释放信号。
 * - 恢复（三条件，口径 = 直接滚到底）：① 发送消息 → recoverToBottom()
 *   ② 切换会话 / remount（组件 key 变化 ⇒ 本 hook 重挂载 ⇒ 默认 follow + 挂载恢复）
 *   ③ 子会话新流 → 消费方在流开启边沿调用 recoverToBottom()。
 *
 * 时序设计（R14C 实证，勿回退）：
 * - ~~**挂载恢复不抢先写**：useScrollPosition 的位置恢复在挂载 +50ms 有一次重试
 *   （scrollTo({top: keyv||0})）；若本 hook 在其前写底，该重试即变为一次真实的
 *   scrollTop 下降 → 打触发消费方「近顶加载更早历史」监听 + 与释放判定互扰。
 *   故挂载路径的第一个写点延迟至 SETTLE_DELAYS_MS[0]=80ms（> 50ms 重试窗）；
 *   挂载安定窗（MOUNT_SETTLE_SUPPRESS_MS）内不判释放。~~
 *   **2026-12-09 修订**：上述「不抢先写」的前提是消费方在挂载时按 keyv 恢复位置。
 *   消费方 AgentSessionMessages 现传 `restore:false`（禁用 useScrollPosition 挂载恢复），
 *   竞争前提解除 ⇒ 允许 RO 在挂载窗内对首次内容增高直接锚底（否则长历史旧会话先显顶部
 *   ~80ms 再跳底）。**保留**：SETTLE_DELAYS_MS=[80,200] 兜底、MOUNT_SETTLE_SUPPRESS_MS
 *   释放判定抑制（onScroll 侧）不变——「remount ⇒ 直接落底」语义不变。
 * - 发送 / 新流恢复（recoverToBottom）保持即时写（用户在场，响应性优先；无 F7 竞态）。
 *
 * 边界（l5 §五登记）：
 * - `:473-478` 末页重置的最小处理 = 消费方在重置时调 markProgrammatic()
 *   （程序性 + 内容活跃刷新）；「重置丢弃已加载页 / 视口跳变」本身不在本批修复范围。
 * - 释放后的「手动滚回底部是否自动吸回」按人类口径不自动恢复（严格三条件）。
 */

/** 距底 ≤80px 视为「吸底」（与 AgentSessionMessages 既有标定一致：≈0.43× 单消息均高 185px） */
export const BOTTOM_FOLLOW_THRESHOLD_PX = 80
/** 程序性滚动标记窗（ms）：窗口内的 scroll 不计为用户释放 */
export const PROGRAMMATIC_WINDOW_MS = 150
/** 挂载安定窗（ms）：挂载后该窗内不判「scrollTop 下降 = 用户释放」（F7 恢复重试等程序性重置） */
export const MOUNT_SETTLE_SUPPRESS_MS = 200
/** 内容变更后的短期抑制（ms）：抑制窗内不判释放（clamp / 布局重排的兜底护栏） */
export const CONTENT_SETTLE_SUPPRESS_MS = 160
/** scroll 下降释放判定的最小位移（px） */
export const RELEASE_DELTA_PX = 2
/** 触摸释放判定的最小手指位移（px，抗抖动） */
export const TOUCH_RELEASE_DELTA_PX = 6
/** 恢复安定窗补锚点（ms）：首个写点 > 50ms（F7 重试窗），第二点覆盖慢内容到场 */
export const SETTLE_DELAYS_MS = [80, 200]

export interface StickToBottomController {
  /** 标注程序性滚动窗（默认 PROGRAMMATIC_WINDOW_MS；同时刷新内容活跃时间） */
  markProgrammatic: (durationMs?: number) => void
  /** 恢复：follow=true + 直接滚到底（即时）+ 安定窗补锚（发送消息 / 新流边沿消费方调用） */
  recoverToBottom: () => void
  /** 当前是否处于吸底跟随态（诊断 / 测试用） */
  isFollowing: () => boolean
  /** 当前是否在吸底阈值内（诊断 / 测试用） */
  isAtBottom: () => boolean
}

export function useStickToBottom(
  containerRef: RefObject<HTMLElement | null>,
  contentRef?: RefObject<HTMLElement | null>,
  options?: { recoverOnMount?: boolean }
): StickToBottomController {
  const recoverOnMount = options?.recoverOnMount ?? true

  const followRef = useRef(true)
  const lastScrollTopRef = useRef(0)
  const lastScrollHeightRef = useRef(0)
  const lastClientHeightRef = useRef(0)
  const lastContentChangeAtRef = useRef(0)
  const mountSuppressUntilRef = useRef(0)
  const programmaticUntilByElRef = useRef<WeakMap<Element, number>>(new WeakMap())
  const rafRef = useRef(0)
  const settleTimerRefs = useRef<number[]>([])

  const now = useCallback(() => performance.now(), [])

  const markProgrammatic = useCallback(
    (durationMs?: number) => {
      const el = containerRef.current
      const ts = now()
      if (el) {
        const map = programmaticUntilByElRef.current
        map.set(el, Math.max(map.get(el) ?? 0, ts + (durationMs ?? PROGRAMMATIC_WINDOW_MS)))
      }
      lastContentChangeAtRef.current = ts
    },
    [containerRef, now]
  )

  const clearSettle = useCallback(() => {
    for (const t of settleTimerRefs.current) window.clearTimeout(t)
    settleTimerRefs.current = []
  }, [])

  const setBottomNow = useCallback(() => {
    const el = containerRef.current
    if (!el) return
    el.scrollTop = el.scrollHeight
    lastScrollTopRef.current = el.scrollTop
  }, [containerRef])

  const release = useCallback(() => {
    followRef.current = false
    clearSettle()
  }, [clearSettle])

  const scheduleSettle = useCallback(() => {
    clearSettle()
    for (const delay of SETTLE_DELAYS_MS) {
      settleTimerRefs.current.push(
        window.setTimeout(() => {
          if (followRef.current) setBottomNow()
        }, delay)
      )
    }
  }, [clearSettle, setBottomNow])

  const recoverToBottom = useCallback(() => {
    followRef.current = true
    setBottomNow()
    scheduleSettle()
  }, [scheduleSettle, setBottomNow])

  const isFollowing = useCallback(() => followRef.current, [])
  const isAtBottom = useCallback(() => {
    const el = containerRef.current
    if (!el) return true
    return el.scrollTop >= el.scrollHeight - el.clientHeight - BOTTOM_FOLLOW_THRESHOLD_PX
  }, [containerRef])

  const controllerRef = useRef<StickToBottomController | null>(null)
  if (controllerRef.current === null) {
    controllerRef.current = { markProgrammatic, recoverToBottom, isFollowing, isAtBottom }
  }

  useEffect(() => {
    const el = containerRef.current
    if (!el) return
    const content = contentRef?.current ?? el
    const startedAt = now()
    mountSuppressUntilRef.current = startedAt + MOUNT_SETTLE_SUPPRESS_MS
    lastScrollTopRef.current = el.scrollTop
    lastScrollHeightRef.current = el.scrollHeight
    lastClientHeightRef.current = el.clientHeight

    const scheduleAnchor = () => {
      if (rafRef.current) return
      rafRef.current = window.requestAnimationFrame(() => {
        rafRef.current = 0
        if (!followRef.current) return
        // 2026-12-09 UI「闪上下滚」修复：去竞争后挂载窗内亦允许 RO 锚底。
        // 原文（保留可回溯）：「挂载窗内不写：避与 useScrollPosition 的 50ms 恢复重试竞态…
        // 窗内增长由 settle 定时器（80/200ms）兜底。」——该竞态的前提（消费方在挂载时按
        // keyv 恢复位置 + 50ms 重试）已由消费方 AgentSessionMessages 传 `restore:false`
        // 解除；若仍在挂载窗内抑制首次内容增高的锚底，长历史旧会话会先看到顶部 ~80ms
        // 再跳底（旧「闪上下滚」）。故此处不再按挂载窗抑制；80/200ms settle 仍作兜底，
        // 释放判定侧（onScroll 的挂载安定窗）保持不变。
        const c = containerRef.current
        if (!c) return
        if (c.scrollTop < c.scrollHeight - c.clientHeight) setBottomNow()
      })
    }

    // 内容增高侦测（流式文本 / markdown 重排 / 图片加载 / prepend / 重置均已覆盖）
    const contentRo = new ResizeObserver(() => {
      lastContentChangeAtRef.current = now()
      if (followRef.current) scheduleAnchor()
    })
    contentRo.observe(content)

    // 容器尺寸变化（窗口 / 面板 resize / 折叠）：follow 态同样锚底
    const containerRo = new ResizeObserver(() => {
      if (followRef.current) scheduleAnchor()
    })
    containerRo.observe(el)

    const onScroll = () => {
      const top = el.scrollTop
      const sh = el.scrollHeight
      const ch = el.clientHeight
      const prev = lastScrollTopRef.current
      const shPrev = lastScrollHeightRef.current
      const chPrev = lastClientHeightRef.current
      lastScrollTopRef.current = top
      lastScrollHeightRef.current = sh
      lastClientHeightRef.current = ch
      if (top >= prev - RELEASE_DELTA_PX) return // 上升/持平：非释放候选
      // 四道 clamp 防护（程序性/布局性下降不得误判为用户释放）：
      if ((programmaticUntilByElRef.current.get(el) ?? 0) > now()) return // ① 程序性标注窗
      if (now() < mountSuppressUntilRef.current) return // ② 挂载安定窗（F7 恢复重试）
      if (sh < shPrev) return // ③ 内容收缩 clamp（F4 末页重置 / 换血）
      if (ch !== chPrev) return // ④ 容器尺寸变化 clamp（resize / 折叠）
      if (now() - lastContentChangeAtRef.current < CONTENT_SETTLE_SUPPRESS_MS) return // ⑤ 布局重排兜底
      release()
    }

    const onWheel = (e: WheelEvent) => {
      if (e.deltaY < 0) release()
    }

    const onPointerDown = (e: PointerEvent) => {
      if (e.button !== 0) return
      const rect = el.getBoundingClientRect()
      if (e.clientX >= rect.left + el.clientWidth) release()
    }

    let touchLastY: number | null = null
    const onTouchStart = (e: TouchEvent) => {
      touchLastY = e.touches[0]?.clientY ?? null
    }
    const onTouchMove = (e: TouchEvent) => {
      const y = e.touches[0]?.clientY
      if (y == null || touchLastY == null) {
        touchLastY = y ?? null
        return
      }
      // 手指下移 = 视口向更早方向滚动（与 wheel 上滚同构）⇒ 立即释放
      const moved = y - touchLastY
      touchLastY = y
      if (moved > TOUCH_RELEASE_DELTA_PX) release()
    }

    el.addEventListener('wheel', onWheel, { passive: true })
    el.addEventListener('pointerdown', onPointerDown)
    el.addEventListener('touchstart', onTouchStart, { passive: true })
    el.addEventListener('touchmove', onTouchMove, { passive: true })
    el.addEventListener('scroll', onScroll, { passive: true })

    if (recoverOnMount) {
      // 挂载恢复（条件②/初次）：follow=true + 安定窗补锚——不即时写（避免与
      // useScrollPosition 的 50ms 恢复重试竞态制造程序性下降事件，见头注「时序设计」）。
      followRef.current = true
      scheduleSettle()
    }

    return () => {
      el.removeEventListener('wheel', onWheel)
      el.removeEventListener('pointerdown', onPointerDown)
      el.removeEventListener('touchstart', onTouchStart)
      el.removeEventListener('touchmove', onTouchMove)
      el.removeEventListener('scroll', onScroll)
      contentRo.disconnect()
      containerRo.disconnect()
      if (rafRef.current) {
        window.cancelAnimationFrame(rafRef.current)
        rafRef.current = 0
      }
      clearSettle()
    }
  }, [containerRef, contentRef, recoverOnMount, now, setBottomNow, release, scheduleSettle, clearSettle])

  return controllerRef.current
}

export default useStickToBottom
