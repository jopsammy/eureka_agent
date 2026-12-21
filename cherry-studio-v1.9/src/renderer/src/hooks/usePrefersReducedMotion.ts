import { useEffect, useState } from 'react'

const REDUCED_MOTION_QUERY = '(prefers-reduced-motion: reduce)'

/**
 * F21 R14 E（2026-10-11）：系统「减弱动态效果」偏好订阅（案2 工作态演出 + 案6 运行标识共用）。
 *
 * 语义：`true` ⇒ 装饰性动画一律降级为静态形态（动画停 + 固定文案/静态点）。
 * 初始值同步取（组件首帧即正确降级，避免动画先闪后停）；不支持 matchMedia 的环境 fail-static。
 */
export const usePrefersReducedMotion = (): boolean => {
  const [reduced, setReduced] = useState<boolean>(() =>
    typeof window !== 'undefined' && typeof window.matchMedia === 'function'
      ? window.matchMedia(REDUCED_MOTION_QUERY).matches
      : false
  )

  useEffect(() => {
    if (typeof window.matchMedia !== 'function') return
    const mq = window.matchMedia(REDUCED_MOTION_QUERY)
    const onChange = () => setReduced(mq.matches)
    onChange()
    mq.addEventListener?.('change', onChange)
    return () => mq.removeEventListener?.('change', onChange)
  }, [])

  return reduced
}

export default usePrefersReducedMotion
