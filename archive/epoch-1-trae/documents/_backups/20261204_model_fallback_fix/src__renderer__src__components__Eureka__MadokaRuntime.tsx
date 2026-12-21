/**
 * MadokaRuntime —— Madoka 路由守卫 + 启动落位（f30 B6 D5b）。
 *
 * 挂载：Router 两布局共享位（NavigationHandler 旁；两分支各一处）。
 * - OFF 态：工作区不可达——/agents（含子路径）→ 重定向 /（覆盖 hash 直达/历史回退）
 * - 持久 ON 首启：一次性落位 /agents + 静默 engage（物理开关语义：开关开着，机器就运转）
 *
 * 主进程深链（cherrystudio://navigate/agents）不走渲染层守卫——机制层门控归 f26 WP7（登记项）。
 */
import type { FC } from 'react'
import { useEffect, useRef } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'

import { useLocalModelFallback } from '@renderer/hooks/useLocalModelFallback'
import { useMadokaMode } from '@renderer/hooks/useMadokaMode'

import { resolveGuardRedirect, shouldBootLand } from './madokaCore'

const MadokaRuntime: FC = () => {
  const { enabled, enter } = useMadokaMode()
  // 本地纯对话降级：冻结 eureka 工作区（/agents 不可达），常驻横幅另行显式提示。
  const { degraded } = useLocalModelFallback()
  const { pathname } = useLocation()
  const navigate = useNavigate()
  const bootHandledRef = useRef(false)

  // 工作区守卫：chatbox 或本地降级态 → /agents（含子路径）不可达
  useEffect(() => {
    const redirect = resolveGuardRedirect(enabled && !degraded, pathname)
    if (redirect) navigate(redirect, { replace: true })
  }, [enabled, degraded, pathname, navigate])

  // 持久 ON 首启：一次性落位 + 静默 engage（降级态不落位）
  useEffect(() => {
    if (bootHandledRef.current) return
    bootHandledRef.current = true
    if (shouldBootLand(enabled && !degraded, pathname, false)) {
      navigate('/agents')
      void enter({ navigate: false })
    }
    // 仅挂载时执行一次（首启语义）
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return null
}

export default MadokaRuntime
