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

import { canAccessWorkspace, resolveGuardRedirect, shouldBootLand } from './madokaCore'

const MadokaRuntime: FC = () => {
  const { enabled, enter } = useMadokaMode()
  // 本地纯对话降级：仅提示文案（2026-12-04 起不再阻止进入工作区）。
  const { degraded } = useLocalModelFallback()
  // 工作区可达仅由持久启闭态决定；降级态也允许进入（主进程仍降级为 local-chat）。
  const workspaceAccessible = canAccessWorkspace(enabled, degraded)
  const { pathname } = useLocation()
  const navigate = useNavigate()
  const bootHandledRef = useRef(false)

  // 工作区守卫：仅 chatbox 态 → /agents（含子路径）不可达
  useEffect(() => {
    const redirect = resolveGuardRedirect(workspaceAccessible, pathname)
    if (redirect) navigate(redirect, { replace: true })
  }, [workspaceAccessible, pathname, navigate])

  // 持久 ON 首启：一次性落位 + 静默 engage（降级态同样落位）
  useEffect(() => {
    if (bootHandledRef.current) return
    bootHandledRef.current = true
    if (shouldBootLand(workspaceAccessible, pathname, false)) {
      navigate('/agents')
      void enter({ navigate: false })
    }
    // 仅挂载时执行一次（首启语义）
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return null
}

export default MadokaRuntime
