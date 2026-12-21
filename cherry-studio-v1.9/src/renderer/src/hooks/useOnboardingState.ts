import { useCallback, useEffect, useState } from 'react'

export const ONBOARDING_COMPLETED_KEY = 'onboarding-completed'
/**
 * F21 R4-B（2026-10-06）：配置 seed 导入完成事件（ConfigSeedService 派发）。
 * 用途：新实例首启 seed 经 IPC 读取是异步的，可能晚于本钩子 useState 初始化——
 * 监听该事件使 onboarding 门在 seed 应用后闭合（Router 重渲染跳过引导页）。
 * 变更档：.trae/documents/20261006_模块0_多开配置seed迁移.md
 */
export const SEED_IMPORTED_EVENT = 'eureka:config-seed-imported'

export function useOnboardingState() {
  const [onboardingCompleted, setOnboardingCompleted] = useState(
    () => localStorage.getItem(ONBOARDING_COMPLETED_KEY) === 'true'
  )

  // R4-B：seed 导入晚于首帧时按 localStorage 真值闭合（一次性，仅 seed 在场时发生）
  useEffect(() => {
    const onSeedImported = () => {
      setOnboardingCompleted(localStorage.getItem(ONBOARDING_COMPLETED_KEY) === 'true')
    }
    window.addEventListener(SEED_IMPORTED_EVENT, onSeedImported)
    return () => window.removeEventListener(SEED_IMPORTED_EVENT, onSeedImported)
  }, [])

  const completeOnboarding = useCallback(() => {
    localStorage.setItem(ONBOARDING_COMPLETED_KEY, 'true')
    setOnboardingCompleted(true)
  }, [])

  return {
    onboardingCompleted,
    completeOnboarding
  }
}
