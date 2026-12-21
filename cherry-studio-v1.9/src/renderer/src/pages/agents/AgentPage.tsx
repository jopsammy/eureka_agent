import { Navbar, NavbarCenter, NavbarHeader, NavbarRight } from '@renderer/components/app/Navbar'
import { ErrorBoundary } from '@renderer/components/ErrorBoundary'
import { useActiveAgent } from '@renderer/hooks/agents/useActiveAgent'
import { pickDefaultAgentId, useAgents } from '@renderer/hooks/agents/useAgents'
import { useApiServer } from '@renderer/hooks/useApiServer'
import { useRuntime } from '@renderer/hooks/useRuntime'
import { useNavbarPosition, useSettings } from '@renderer/hooks/useSettings'
import { useShortcut } from '@renderer/hooks/useShortcuts'
import { useShowAssistants, useShowTopics } from '@renderer/hooks/useStore'
import { EVENT_NAMES, EventEmitter } from '@renderer/services/EventService'
import { cn } from '@renderer/utils'
import { MIN_WINDOW_HEIGHT, MIN_WINDOW_WIDTH, SECOND_MIN_WINDOW_WIDTH } from '@shared/config/constant'
import { AnimatePresence, motion } from 'motion/react'
import type { PropsWithChildren } from 'react'
import { lazy, Suspense, useEffect } from 'react'
import { useTranslation } from 'react-i18next'

import AgentNavbar from './AgentNavbar'
import InstanceBadge from './components/InstanceBadge'
import { AgentEmpty, AgentServerDisabled, AgentServerStopped } from './components/status'

// f43 S3（2026-12-02）：首屏 shell/navbar 先挂载，重型 chat/内容异步加载（保 HMR）。
const AgentChat = lazy(() => import('./AgentChat'))
const AgentSidePanel = lazy(() => import('./AgentSidePanel'))

// f43 S3 终局提速（2026-12-02）：诚实首屏探针与 `evaluateFirstScreenInteractive` 已迁至
// App.tsx（首屏常驻、与路由无关）；AgentPage 现已由 Router 懒加载，不再承载首屏探针。

const AgentPage = () => {
  const { isLeftNavbar } = useNavbarPosition()
  const { showAssistants, toggleShowAssistants } = useShowAssistants()
  const { showTopics, toggleShowTopics } = useShowTopics()
  const { topicPosition, defaultAgent } = useSettings()
  const { chat } = useRuntime()
  const { activeAgentId } = chat
  const { agents } = useAgents()
  const { setActiveAgentId } = useActiveAgent()
  const { apiServerConfig, apiServerRunning, apiServerLoading } = useApiServer()

  useShortcut('toggle_show_assistants', () => {
    if (topicPosition === 'left') {
      toggleShowAssistants()
      return
    }

    void EventEmitter.emit(EVENT_NAMES.SHOW_ASSISTANTS)
  })

  useShortcut('toggle_show_topics', () => {
    if (topicPosition === 'right') {
      toggleShowTopics()
    } else {
      void EventEmitter.emit(EVENT_NAMES.SHOW_TOPIC_SIDEBAR)
    }
  })

  // 第二批②A / 需求3：默认 agent 确定性选择（不再盲取 agents[0]）。
  // 优先 defaultAgent（命中现有 agent）→ eureka agent（其根=项目根）→ agents[0]。
  useEffect(() => {
    if (activeAgentId || !agents || agents.length === 0) return
    const preferred = pickDefaultAgentId(agents, defaultAgent)
    if (preferred) {
      void setActiveAgentId(preferred)
    }
  }, [activeAgentId, agents, defaultAgent, setActiveAgentId])

  useEffect(() => {
    const canMinimize = topicPosition === 'left' ? !showAssistants : !showAssistants && !showTopics
    void window.api.window.setMinimumSize(canMinimize ? SECOND_MIN_WINDOW_WIDTH : MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
    return () => {
      void window.api.window.resetMinimumSize()
    }
  }, [showAssistants, showTopics, topicPosition])

  if (!apiServerConfig.enabled) {
    return (
      <Container>
        <AgentStatusNavbar />
        <AgentServerDisabled />
      </Container>
    )
  }

  if (!apiServerLoading && !apiServerRunning) {
    return (
      <Container>
        <AgentStatusNavbar />
        <AgentServerStopped />
      </Container>
    )
  }

  if (agents && agents.length === 0) {
    return (
      <Container>
        <AgentStatusNavbar />
        <AgentEmpty />
      </Container>
    )
  }

  return (
    <Container>
      <AgentNavbar />
      <div
        id={isLeftNavbar ? 'content-container' : undefined}
        className="flex min-w-0 flex-1 shrink flex-row overflow-hidden">
        <AnimatePresence initial={false}>
          {showAssistants && (
            <ErrorBoundary>
              <motion.div
                initial={{ width: 0, opacity: 0 }}
                animate={{ width: 'var(--assistants-width)', opacity: 1 }}
                exit={{ width: 0, opacity: 0 }}
                transition={{ duration: 0.3, ease: 'easeInOut' }}
                style={{ overflow: 'hidden' }}>
                <Suspense fallback={null}>
                  <AgentSidePanel />
                </Suspense>
              </motion.div>
            </ErrorBoundary>
          )}
        </AnimatePresence>
        <ErrorBoundary>
          <Suspense fallback={null}>
            <AgentChat />
          </Suspense>
        </ErrorBoundary>
      </div>
    </Container>
  )
}

const Container = ({ children, className }: PropsWithChildren<{ className?: string }>) => {
  return (
    <div id="agent-page" className={cn('flex flex-1 flex-col overflow-hidden', className)}>
      {children}
    </div>
  )
}

/**
 * F21 R8 收尾批 F2（2026-10-07 人类裁决「空态也挂 InstanceBadge」）：
 * 空态/特殊态导航条——与 AgentNavbar 同款双形态（左模式 <Navbar> / top 模式 <NavbarHeader>；
 * top 模式下裸 <Navbar> 按设计静默返回 null，见 components/app/Navbar.tsx:20-22），右区常驻
 * <InstanceBadge />，使 fresh 实例（agents.length===0 / 服务未启用 / 服务未运行）窗口同样可辨
 * 实例与状态。既有空态标题文案（common.agent_one）与主体（AgentStatusScreen）零改动。
 */
const AgentStatusNavbar = () => {
  const { isTopNavbar } = useNavbarPosition()
  const { t } = useTranslation()

  const content = (
    <>
      <NavbarCenter style={{ borderRight: 'none' }}>{t('common.agent_one')}</NavbarCenter>
      <NavbarRight
        className="agent-navbar-right"
        style={{ justifyContent: 'flex-end', flex: 'none', minWidth: 'auto', paddingRight: '15px' }}>
        <InstanceBadge />
      </NavbarRight>
    </>
  )

  return isTopNavbar ? (
    <NavbarHeader className="agent-navbar">{content}</NavbarHeader>
  ) : (
    <Navbar className="agent-navbar">{content}</Navbar>
  )
}

export default AgentPage
