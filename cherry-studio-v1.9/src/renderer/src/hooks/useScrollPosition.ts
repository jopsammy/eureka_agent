import { throttle } from 'lodash'
import { useEffect, useMemo, useRef } from 'react'

import { useTimer } from './useTimer'

interface UseScrollPositionOptions {
  /**
   * 挂载时是否恢复上次保存的滚动位置（默认 true，保持既有消费方行为）。
   * 传 false 时跳过挂载恢复（含 +50ms 重试）——用于滚动落位由其它控制器
   * （如 useStickToBottom 的「remount ⇒ 直接落底」）接管的场景，避免双控制器
   * 在挂载窗内反复改写 scrollTop 造成「闪上下滚」。保存（handleScroll）不受影响。
   */
  restore?: boolean
}

/**
 * A custom hook that manages scroll position persistence for a container element
 * @param key - A unique identifier used to store/retrieve the scroll position
 * @param throttleWait - Throttle wait (ms) for saving the scroll position
 * @param options - restore:false 跳过挂载恢复（默认恢复）
 * @returns An object containing:
 *  - containerRef: React ref for the scrollable container
 *  - handleScroll: Throttled scroll event handler that saves scroll position
 */
export default function useScrollPosition(key: string, throttleWait?: number, options?: UseScrollPositionOptions) {
  const restore = options?.restore ?? true
  const containerRef = useRef<HTMLDivElement>(null)
  const scrollKey = useMemo(() => `scroll:${key}`, [key])
  const scrollKeyRef = useRef(scrollKey)
  const { setTimeoutTimer } = useTimer()

  useEffect(() => {
    scrollKeyRef.current = scrollKey
  }, [scrollKey])

  const handleScroll = throttle(() => {
    const position = containerRef.current?.scrollTop ?? 0
    window.requestAnimationFrame(() => {
      window.keyv.set(scrollKeyRef.current, position)
    })
  }, throttleWait ?? 100)

  useEffect(() => {
    // restore=false：位置落位交由其它控制器接管（如 useStickToBottom 的 mount⇒落底）；
    // 不在此处 scrollTo，避免与吸底控制器在挂载窗内竞争造成视口跳动。
    if (!restore) return
    const scroll = () => containerRef.current?.scrollTo({ top: window.keyv.get(scrollKey) || 0 })
    scroll()
    setTimeoutTimer('scrollEffect', scroll, 50)
  }, [scrollKey, setTimeoutTimer, restore])

  useEffect(() => {
    return () => handleScroll.cancel()
  }, [handleScroll])

  return { containerRef, handleScroll }
}
